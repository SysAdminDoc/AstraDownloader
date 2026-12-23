"""Keep downloads and the tools behind them working without anyone stepping in.

Three independent pieces, all free of Qt and all given what they need by the
caller:

* the retry policy: which failures deserve another attempt, how long to wait
  and what to change on the next one;
* a completeness check for a file yt-dlp delivered while also reporting an
  error;
* ``ToolMaintainer``, which runs each managed tool and replaces one that is
  missing or won't start.
"""

import statistics
import subprocess
import threading
import time
from pathlib import Path


# ── Retry policy ──
# Seconds to wait before each automatic attempt, by failure code. The length
# of a tuple is how many extra attempts that failure gets. A code that isn't
# listed is never retried on its own: the site said the video is gone, or the
# fix is something only the user can do (sign in, free disk space).
#
# '' is a failure the classifier could not name.
AUTO_RETRY_DELAYS = {
    'blocked-by-site': (4, 20, 90),
    'incomplete-media': (3, 15, 60),
    'network-unreachable': (10, 60, 300, 900),
    # The host pause decides when a throttled site may be asked again.
    'rate-limited': (0, 0),
    'sabr-limited': (5, 30),
    'po-token-required': (5, 30),
    'po-provider-stale': (5, 30),
    # YouTube reports an ordinary video as encrypted to some player clients.
    'drm-protected': (5,),
    'ffmpeg-missing-or-stale': (3, 30),
    'ytdlp-unusable': (3, 30),
    'deno-runtime-missing': (3, 30),
    'deno-runtime-unsupported': (3, 30),
    'js-runtime-missing': (3, 30),
    'js-runtime-unsupported': (3, 30),
    'js-runtime-unverified': (3, 30),
    'ejs-runtime-not-ready': (3, 30),
    '': (5, 30),
}

# Failures a broken or missing tool can be behind. The tools are run and
# repaired before the next attempt; an unnamed failure is included because a
# damaged yt-dlp.exe dies without saying anything the classifier knows.
TOOL_RELATED_FAILURES = frozenset({
    'ffmpeg-missing-or-stale', 'ytdlp-unusable', 'incomplete-media',
    'deno-runtime-missing', 'deno-runtime-unsupported',
    'js-runtime-missing', 'js-runtime-unsupported',
    'js-runtime-unverified', 'ejs-runtime-not-ready', '',
})

# Failures a newer yt-dlp often fixes, because the site changed something. One
# of these asks for an update check without waiting out the usual interval.
UPDATE_RELATED_FAILURES = frozenset({
    'blocked-by-site', 'sabr-limited', 'po-token-required',
    'po-provider-stale', 'drm-protected', 'ytdlp-unusable', '',
})

# Wording that means a second attempt would end the same way.
_PERMANENT_FAILURE_MARKERS = (
    'unsupported url', 'is not a valid url', 'video is private',
    'http error 400',
    'http error 401', 'http error 404', 'http error 410',
    'no video could be found', 'no media found', 'there is no video',
    'no space left', 'not enough space', 'permission denied',
    'access is denied', 'live event will begin', 'premieres in',
    'live event has ended', 'no such option',
)

RETRY_DEFAULT_CLIENTS = 'default-clients'
RETRY_PREFER_HLS = 'prefer-hls'
RETRY_IMPERSONATE = 'impersonate'


def automatic_retry_delay(error_code, attempts_used, message=''):
    """Seconds before the next automatic attempt, or None to give up."""
    delays = AUTO_RETRY_DELAYS.get(str(error_code or ''))
    if delays is None or attempts_used >= len(delays):
        return None
    text = str(message or '').lower()
    if any(marker in text for marker in _PERMANENT_FAILURE_MARKERS):
        return None
    return delays[max(0, int(attempts_used))]


def automatic_retry_limit(error_code):
    return len(AUTO_RETRY_DELAYS.get(str(error_code or ''), ()))


def retry_adjustments(error_code, attempt, *, youtube):
    """What an automatic attempt does differently from the one before it.

    The first repeat of a refused or cut-short YouTube download changes
    nothing, because a fresh extraction gets fresh media URLs and that is
    usually the whole fix. Later ones stop relying on whatever just failed.
    """
    if attempt <= 0:
        return frozenset()
    changes = set()
    if youtube:
        if attempt >= 2 or error_code in (
            'sabr-limited', 'po-token-required', 'po-provider-stale',
            'drm-protected',
        ):
            changes.add(RETRY_DEFAULT_CLIENTS)
        if attempt >= 3 and error_code == 'blocked-by-site':
            changes.add(RETRY_PREFER_HLS)
    elif error_code == 'blocked-by-site':
        changes.add(RETRY_IMPERSONATE)
    return frozenset(changes)


# ── Delivered file check ──
# yt-dlp prints an error and exits 1 over one empty media segment, and still
# merges and moves the finished file. The segment is often padding past the
# end of the video, so the file is whole; when it isn't, the hole is several
# seconds long. These bounds separate the two.
MEDIA_END_TOLERANCE_SECONDS = 2.5
MEDIA_AUDIO_GAP_SECONDS = 0.5
MEDIA_VIDEO_GAP_SECONDS = 2.0
MEDIA_CHECK_TIMEOUT_SECONDS = 180


def media_check_args(ffprobe, path):
    return [
        str(ffprobe), '-v', 'error',
        '-show_entries',
        'stream=index,codec_type:stream_disposition=attached_pic'
        ':packet=stream_index,pts_time',
        '-of', 'csv=p=1', str(path),
    ]


def evaluate_media_packets(output, expected_seconds=0):
    """Judge ffprobe's packet listing: ``(whole, reason)``.

    ``whole`` is True, False, or None when the listing can't settle it.
    """
    kinds = {}
    times = {}
    for line in str(output or '').splitlines():
        parts = [part.strip() for part in line.split(',')]
        if parts[0] == 'packet' and len(parts) >= 3:
            try:
                times.setdefault(int(parts[1]), []).append(float(parts[2]))
            except ValueError:
                # A packet with no timestamp says nothing about a gap.
                continue
        elif parts[0] == 'stream' and len(parts) >= 3:
            try:
                index = int(parts[1])
            except ValueError:
                continue
            cover = len(parts) >= 4 and parts[3] == '1'
            if parts[2] in ('video', 'audio') and not cover:
                kinds[index] = parts[2]
    if not kinds:
        return None, 'no audio or video stream was listed'
    ends = {}
    for index, kind in kinds.items():
        stamps = sorted(times.get(index, ()))
        if len(stamps) < 2:
            return False, f'the {kind} track is empty'
        steps = [after - before for before, after in zip(stamps, stamps[1:])]
        usual = statistics.median(steps)
        floor = (
            MEDIA_AUDIO_GAP_SECONDS if kind == 'audio'
            else MEDIA_VIDEO_GAP_SECONDS
        )
        widest = max(steps)
        if widest > max(floor, usual * 8):
            return False, f'the {kind} track has a {widest:.1f} s hole'
        ends[kind] = stamps[-1] - stamps[0] + usual
    try:
        expected = max(0.0, float(expected_seconds or 0))
    except (TypeError, ValueError):
        expected = 0.0
    target = max(expected, *ends.values())
    for kind, end in ends.items():
        if target - end > MEDIA_END_TOLERANCE_SECONDS:
            return False, (
                f'the {kind} track stops at {end:.1f} s of {target:.1f} s'
            )
    return True, ''


def check_delivered_media(path, ffprobe, *, expected_seconds=0,
                          runner=subprocess.run, creationflags=0,
                          timeout=MEDIA_CHECK_TIMEOUT_SECONDS):
    """Whether a delivered file plays from start to end: ``(whole, reason)``."""
    try:
        if not Path(path).is_file() or Path(path).stat().st_size <= 0:
            return False, 'the file is missing or empty'
        if not Path(ffprobe).is_file():
            return None, 'ffprobe is not installed'
        result = runner(
            media_check_args(ffprobe, path), stdin=subprocess.DEVNULL,
            capture_output=True, text=True, encoding='utf-8',
            errors='replace', timeout=timeout, creationflags=creationflags,
        )
    except subprocess.TimeoutExpired:
        return None, 'the check took too long'
    except OSError as error:
        return None, f'the check could not run: {error}'
    if result.returncode != 0:
        return False, 'ffprobe could not read the file'
    return evaluate_media_packets(result.stdout, expected_seconds)


# ── Tool maintenance ──
TOOL_NAMES = ('yt-dlp', 'ffmpeg', 'ffprobe')
TOOL_MAINTENANCE_FIRST_DELAY_SECONDS = 45
TOOL_MAINTENANCE_INTERVAL_SECONDS = 6 * 3600
# After a failed pass (no network, a file still in use) look again sooner.
TOOL_MAINTENANCE_RETRY_SECONDS = 15 * 60
# A failed fetch is not repeated for every download that fails after it.
TOOL_REPAIR_BACKOFF_SECONDS = 120
# A tool that ran this recently is not started again just to see it run.
TOOL_CHECK_TTL_SECONDS = 60
FFMPEG_REFRESH_DAYS = 30

_REQUIRED_MAINTAINER_DEPENDENCIES = frozenset({
    'tool_paths', 'run_tool', 'rollback_path', 'copy_verified',
    'install_ytdlp', 'install_ffmpeg', 'tool_changed', 'log',
})


class ToolMaintainer:
    """Run the managed tools, and put back any that won't."""

    def __init__(self, dependencies, clock=time.monotonic, sleep=time.sleep):
        missing = sorted(_REQUIRED_MAINTAINER_DEPENDENCIES - set(dependencies))
        if missing:
            raise ValueError('Missing maintainer dependencies: ' + ', '.join(missing))
        self._dependencies = dict(dependencies)
        self._clock = clock
        self._sleep = sleep
        self._lock = threading.Lock()
        self._verified = {}
        self._failed_at = {}

    def _path(self, name):
        return Path(self._dependencies['tool_paths']()[name])

    @staticmethod
    def _fingerprint(path):
        try:
            stat = path.stat()
        except OSError:
            return None
        return stat.st_size, stat.st_mtime_ns

    def _start(self, path, name):
        """'ok', 'broken', or 'unknown' when a slow PC leaves it unsettled."""
        argument = '--version' if name == 'yt-dlp' else '-version'
        try:
            code, output = self._dependencies['run_tool']([str(path), argument])
        except subprocess.TimeoutExpired:
            return 'unknown'
        except OSError:
            return 'broken'
        return 'ok' if code == 0 and str(output or '').strip() else 'broken'

    def state(self, name, *, path=None):
        """'ok', 'missing', 'broken' or 'unknown' for one tool."""
        own = path is None
        path = self._path(name) if own else Path(path)
        fingerprint = self._fingerprint(path)
        if fingerprint is None or not path.is_file():
            return 'missing'
        if own:
            seen = self._verified.get(name)
            if (
                seen and seen[0] == fingerprint
                and self._clock() - seen[1] < TOOL_CHECK_TTL_SECONDS
            ):
                return 'ok'
        result = self._start(path, name)
        if result == 'broken':
            # An antivirus scan holds a file for a moment after it's written.
            # Replacing a healthy tool over that would be the real damage.
            self._sleep(2)
            result = self._start(path, name)
        if own:
            if result == 'ok':
                self._verified[name] = (fingerprint, self._clock())
            else:
                self._verified.pop(name, None)
        return result

    def _restore_previous(self, name):
        backup = self._dependencies['rollback_path'](name)
        if backup is None or self.state(name, path=backup) != 'ok':
            return False
        self._dependencies['copy_verified'](backup, self._path(name))
        return self.state(name) == 'ok'

    def _install(self, name, broken):
        if name == 'yt-dlp':
            self._dependencies['install_ytdlp']()
        else:
            # One archive carries both. With ffmpeg healthy only ffprobe is
            # taken from it, so a pinned ffmpeg stays where it was put.
            self._dependencies['install_ffmpeg'](
                ffprobe_only='ffmpeg' not in broken
            )

    def repair(self, reason, *, wait=True):
        """Check every tool and replace the ones that can't run.

        Returns ``{'ok', 'checked', 'repaired', 'failed'}``. Never raises: a
        repair that can't happen must not turn into a second failure.
        """
        if not self._lock.acquire(blocking=wait):
            return {'ok': False, 'busy': True, 'checked': {}, 'repaired': [], 'failed': []}
        try:
            return self._repair_locked(reason)
        finally:
            self._lock.release()

    def _repair_locked(self, reason):
        log = self._dependencies['log']
        checked = {name: self.state(name) for name in TOOL_NAMES}
        broken = [name for name in TOOL_NAMES if checked[name] in ('missing', 'broken')]
        repaired, failed = [], []
        for name in broken:
            if self.state(name) == 'ok':
                # ffmpeg's archive just brought ffprobe with it.
                repaired.append(name)
                self._dependencies['tool_changed'](name)
                continue
            last_failure = self._failed_at.get(name)
            if (
                last_failure is not None
                and self._clock() - last_failure < TOOL_REPAIR_BACKOFF_SECONDS
            ):
                failed.append(name)
                continue
            log(f'Self-repair ({reason}): {name} is {checked[name]}; putting it back.')
            how = ''
            try:
                if self._restore_previous(name):
                    how = 'the previous working copy was restored'
            except Exception as error:  # noqa: BLE001
                log(f'Self-repair: the previous {name} could not be restored: {error}')
            if not how:
                try:
                    self._install(name, [item for item in broken if item not in repaired])
                    if self.state(name) == 'ok':
                        how = 'a fresh verified copy was installed'
                except Exception as error:  # noqa: BLE001
                    log(f'Self-repair: {name} could not be downloaded: {error}')
            if how:
                self._failed_at.pop(name, None)
                repaired.append(name)
                self._dependencies['tool_changed'](name)
                log(f'Self-repair: {name} works again; {how}.')
            else:
                self._failed_at[name] = self._clock()
                failed.append(name)
                log(
                    f'Self-repair: {name} still does not work. It will be tried '
                    'again on its own. If this repeats, antivirus software may be '
                    'removing it.'
                )
        return {
            'ok': not failed, 'checked': checked,
            'repaired': repaired, 'failed': failed,
        }

    def refresh_ffmpeg(self):
        """Replace a working ffmpeg with the current build, or keep the old one."""
        log = self._dependencies['log']
        with self._lock:
            if self.state('ffmpeg') in ('missing', 'broken'):
                # The install keeps the copy it replaces for a rollback, and a
                # broken one would push out the good copy. repair() handles it.
                return False
            try:
                self._dependencies['install_ffmpeg'](ffprobe_only=False)
                self._verified.pop('ffmpeg', None)
                if self.state('ffmpeg') in ('ok', 'unknown'):
                    self._dependencies['tool_changed']('ffmpeg')
                    log('FFmpeg was refreshed to the current build.')
                    return True
                log('The new FFmpeg build does not run here; going back to the previous one.')
                self._restore_previous('ffmpeg')
                self._dependencies['tool_changed']('ffmpeg')
            except Exception as error:  # noqa: BLE001
                log(f'FFmpeg refresh skipped; the installed copy stays: {error}')
        return False
