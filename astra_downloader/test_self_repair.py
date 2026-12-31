"""Tests for automatic retries, the finished-file check and tool repair."""

import importlib
import os
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import zipfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest import mock

import astra_downloader as ad

try:
    from .testing_support import *  # noqa: F401,F403
except ImportError:  # Flat source-path compatibility.
    from testing_support import *  # noqa: F401,F403

download_module = importlib.import_module("download")

YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
CLIENT_ARGS = ["--extractor-args", "youtube:player_client=visionos,tv,web_embedded"]
REFUSED = "ERROR: unable to download video data: HTTP Error 403: Forbidden"
# What yt-dlp printed for a video that was saved whole and still reported as
# "ffmpeg is missing": one empty segment, then a harmless metadata warning.
EMPTY_SEGMENT_TAIL = [
    "ERROR: Did not get any data blocks",
    '[Merger] Merging formats into "clip.mp4"',
    "WARNING: Unable to extract metadata: ffprobe not found. Please install "
    "or provide the path using --ffmpeg-location",
]


class FailureNamingTests(unittest.TestCase):
    def test_a_metadata_warning_is_not_a_missing_ffmpeg(self):
        self.assertEqual(
            download_module.classify_download_failure(
                EMPTY_SEGMENT_TAIL[0], EMPTY_SEGMENT_TAIL
            ),
            "incomplete-media",
        )

    def test_a_real_missing_ffmpeg_is_still_named(self):
        line = (
            "ERROR: You have requested merging of multiple formats but ffmpeg "
            "is not installed. Aborting due to --abort-on-error"
        )
        self.assertEqual(
            download_module.classify_download_failure(line, [line]),
            "ffmpeg-missing-or-stale",
        )

    def test_a_drm_warning_does_not_name_an_unrelated_failure(self):
        lines = [
            "WARNING: [youtube] Some tv client https formats have been "
            "skipped as they are DRM protected",
            EMPTY_SEGMENT_TAIL[0],
        ]
        self.assertEqual(
            download_module.classify_download_failure(EMPTY_SEGMENT_TAIL[0], lines),
            "incomplete-media",
        )


class FakeRun:
    """One yt-dlp process: its output, exit code and the file it leaves."""

    def __init__(self, lines, code, path=None, content=b"", before=None):
        if path is not None:
            Path(path).write_bytes(content)
            lines = [*lines, "MDLP_FILEPATH " + ad.json.dumps(str(path))]
        if before is not None:
            before()
        self.stdout = iter([line + "\n" for line in lines])
        self.returncode = code
        self._waited = False

    def wait(self, *_args, **_kwargs):
        self._waited = True
        return self.returncode

    def poll(self):
        return self.returncode if self._waited else None

    def terminate(self):
        return None

    kill = terminate


class AutomaticRetryTests(unittest.TestCase):
    WAIT_SECONDS = 20.0

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.spawned = []
        self.repairs = []
        self.updates = []
        self.verdicts = {}
        self.history = FakeHistory()
        # The number of attempts is the behavior; the waiting is not.
        self.enterContext(automatic_retries(delay=0))

    def manager(self, runs, runtime_args=(), **config):
        manager = ad.DownloadManager(FakeConfig({
            "DownloadPath": str(self.folder),
            "AudioDownloadPath": str(self.folder), **config,
        }), self.history)
        runs = iter(runs)

        def spawn(args, **_kwargs):
            self.spawned.append(list(args))
            run = next(runs)
            if isinstance(run, Exception):
                raise run
            return run() if callable(run) else run

        manager._dependencies.update({
            "spawn_ytdlp": spawn,
            "terminate_process_tree": lambda process: process.terminate(),
            "probe_po_token_provider": lambda *_a, **_k: None,
            "probe_javascript_runtime": lambda **_kwargs: {},
            "probe_impersonate_targets": lambda *_a, **_k: [],
            "build_javascript_runtime_args": lambda *_a, **_k: list(runtime_args),
            # The real builder: which clients an attempt gets now depends on
            # the runtime, the sign-in and the retry, all decided in there.
            "build_youtube_extractor_args": ad.build_youtube_extractor_args,
            "check_download_disk_space": lambda *_a, **_k: None,
            "write_persistent_log": lambda _message: None,
            "repair_tools": self.repairs.append,
            "check_delivered_media": self.check,
            "maybe_auto_update_ytdlp": lambda *_a, **kwargs: self.updates.append(kwargs),
        })
        return manager

    def check(self, path, _expected):
        return self.verdicts.get(Path(path).read_bytes(), (True, ""))

    def enqueue(self, manager, **fields):
        dl = ad.Download("dl_retry", YOUTUBE, output_dir=str(self.folder))
        for name, value in fields.items():
            setattr(dl, name, value)
        dl.status = "pending"
        with manager._lock:
            manager.downloads[dl.id] = dl
        manager._schedule()
        return dl

    def settle(self, manager, dl):
        """Wait for the final result and for the worker to let go of it."""
        done = wait_for(
            lambda: dl.status in ad.DOWNLOAD_TERMINAL_STATES
            and dl.id not in manager._running_ids and self.history.entries,
            give_up=self.WAIT_SECONDS,
        )
        self.assertTrue(done, f"still {dl.status} after {len(self.spawned)} runs")

    def test_a_whole_file_is_a_success_whatever_the_exit_code_says(self):
        clip = self.folder / "clip.mp4"
        manager = self.manager([
            lambda: FakeRun(EMPTY_SEGMENT_TAIL, 1, clip, b"whole"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual((dl.status, dl.error), ("complete", ""))
        self.assertEqual(len(self.spawned), 1)
        self.assertEqual([row["status"] for row in self.history.entries], ["complete"])

    def test_a_file_with_a_hole_is_fetched_again_from_the_start(self):
        clip = self.folder / "clip.mp4"
        self.verdicts[b"holed"] = (False, "the audio track has a 4.0 s hole")
        manager = self.manager([
            lambda: FakeRun(EMPTY_SEGMENT_TAIL, 1, clip, b"holed"),
            lambda: FakeRun([], 0, clip, b"whole"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        self.assertEqual(clip.read_bytes(), b"whole")
        self.assertEqual(len(self.spawned), 2)
        self.assertIn("--force-overwrites", self.spawned[1])

    def test_an_uncheckable_file_leaves_the_verdict_to_ytdlp(self):
        clip = self.folder / "clip.mp4"
        self.verdicts[b"clip"] = (None, "ffprobe is not installed")
        manager = self.manager([
            lambda: FakeRun(["ERROR: [vimeo] 1: This video is private"], 1, clip, b"clip"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "failed")
        self.assertIn("private", dl.error)
        self.assertEqual(len(self.repairs), 1, "ffprobe is put back before giving up")

    def test_a_refused_download_is_repeated_and_then_changes_approach(self):
        clip = self.folder / "clip.mp4"
        manager = self.manager([
            FakeRun([REFUSED], 1), FakeRun([REFUSED], 1), FakeRun([REFUSED], 1),
            lambda: FakeRun([], 0, clip, b"whole"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        has_client = [CLIENT_ARGS[1] in args for args in self.spawned]
        self.assertEqual(has_client, [True, True, False, False])
        self.assertEqual(
            ["res,proto:m3u8" in args for args in self.spawned],
            [False, False, False, True],
        )

    def test_with_a_runtime_yt_dlp_picks_the_clients_until_a_retry_switches(self):
        clip = self.folder / "clip.mp4"
        manager = self.manager([
            FakeRun([REFUSED], 1), FakeRun([REFUSED], 1), FakeRun([REFUSED], 1),
            lambda: FakeRun([], 0, clip, b"whole"),
        ], runtime_args=["--no-js-runtimes", "--js-runtimes", "deno:C:/deno.exe"])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        clients = [
            [arg for arg in args if arg.startswith("youtube:player_client=")]
            for args in self.spawned
        ]
        self.assertEqual(clients, [[], [], [CLIENT_ARGS[1]], [CLIENT_ARGS[1]]])

    def test_one_failure_is_recorded_once_every_attempt_is_used(self):
        manager = self.manager([FakeRun([REFUSED], 1) for _ in range(4)])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(len(self.spawned), 4)
        self.assertEqual((dl.status, dl.error_code), ("failed", "blocked-by-site"))
        self.assertEqual([row["status"] for row in self.history.entries], ["failed"])

    def test_a_rejected_resume_point_starts_over(self):
        clip = self.folder / "clip.mp4"
        progress = 'MDLP_JSON {"downloaded_bytes": 5, "total_bytes": 10}'
        manager = self.manager([
            FakeRun([progress, REFUSED], 1),
            FakeRun([progress, "ERROR: unable to download video data: HTTP Error "
                     "416: Requested range not satisfiable"], 1),
            lambda: FakeRun([], 0, clip, b"whole"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        self.assertEqual(
            ["--force-overwrites" in args for args in self.spawned],
            [True, False, True],
        )

    def test_a_final_answer_from_the_site_is_not_asked_for_again(self):
        manager = self.manager([
            FakeRun(["ERROR: [youtube] abc: Private video. Sign in if you've "
                     "been granted access to this video"], 1),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual((dl.status, len(self.spawned)), ("failed", 1))
        # Nothing yt-dlp could learn would change that answer.
        self.assertTrue(wait_for(lambda: self.updates, give_up=self.WAIT_SECONDS))
        self.assertEqual(self.updates, [{}])

    def test_tools_are_repaired_before_the_next_attempt(self):
        clip = self.folder / "clip.mp4"
        seen = []
        manager = self.manager([
            FakeRun(["ERROR: ffmpeg not found. Please install or provide the "
                     "path using --ffmpeg-location"], 1),
            lambda: FakeRun([], 0, clip, b"whole",
                            before=lambda: seen.extend(self.repairs)),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        self.assertEqual(seen, ["ffmpeg-missing-or-stale"])

    def test_a_ytdlp_that_will_not_start_is_repaired(self):
        clip = self.folder / "clip.mp4"
        manager = self.manager([
            OSError(193, "%1 is not a valid Win32 application"),
            lambda: FakeRun([], 0, clip, b"whole"),
        ])
        dl = self.enqueue(manager)
        self.settle(manager, dl)
        self.assertEqual((dl.status, self.repairs), ("complete", ["ytdlp-unusable"]))

    def test_a_password_is_kept_for_the_retry_and_dropped_after_it(self):
        clip = self.folder / "clip.mp4"
        manager = self.manager([
            FakeRun([REFUSED], 1), lambda: FakeRun([], 0, clip, b"whole"),
        ])
        dl = self.enqueue(manager, _video_password="hunter2")
        self.settle(manager, dl)
        self.assertEqual(dl.status, "complete")
        self.assertTrue(all("--video-password" in args for args in self.spawned))
        self.assertEqual(dl._video_password, "")
        self.assertIsNone(dl._credentials)
        self.assertFalse(getattr(dl, "_retry_cookies", None))

    def test_a_waiting_download_says_so_and_can_be_cancelled(self):
        delays = importlib.import_module("self_repair").AUTO_RETRY_DELAYS
        with mock.patch.dict(delays, {"blocked-by-site": (600,)}):
            manager = self.manager([FakeRun([REFUSED], 1)])
            dl = self.enqueue(manager)
            self.assertTrue(wait_for(
                lambda: dl.is_waiting_to_retry() and dl.id not in manager._running_ids,
                give_up=self.WAIT_SECONDS,
            ))
            payload = dl.to_dict()
            self.assertTrue(payload["retrying"])
            self.assertEqual(payload["retryAttempt"], 1)
            self.assertEqual(self.history.entries, [])
            # A site that changed is often fixed by a yt-dlp already published.
            self.assertTrue(wait_for(lambda: self.updates, give_up=self.WAIT_SECONDS))
            self.assertEqual(self.updates, [{"after_failure": True}])
            self.assertEqual(manager.waiting_retry_count(), 1)
            manager.cancel(dl.id)
            self.assertEqual(manager.waiting_retry_count(), 0)
        self.assertEqual((dl.status, len(self.spawned)), ("cancelled", 1))
        self.assertFalse(dl.is_waiting_to_retry())

    def test_a_failed_download_again_gives_back_the_file_it_replaced(self):
        clip = self.folder / "clip.mp4"
        clip.write_bytes(b"first copy")
        self.history.entries.append({
            "url": YOUTUBE, "status": "complete", "audioOnly": False,
            "filename": str(clip),
        })
        manager = self.manager([
            lambda: FakeRun(["ERROR: [youtube] abc: Private video"], 1, before=clip.unlink),
        ])
        dl = self.enqueue(manager)
        self.assertTrue(wait_for(
            lambda: len(self.history.entries) == 2, give_up=self.WAIT_SECONDS,
        ))
        self.assertEqual(dl.status, "failed")
        self.assertEqual(clip.read_bytes(), b"first copy")
        self.assertEqual([item.name for item in self.folder.glob("clip*")], ["clip.mp4"])


def packets(kind_times):
    lines = []
    for index, (kind, times) in enumerate(kind_times):
        lines.append(f"stream,{index},{kind},0")
        lines += [f"packet,{index},{stamp:.6f}" for stamp in times]
    return "\n".join(lines)


def steady(end, step, skip=(0, 0)):
    count = int(round(end / step))
    return [
        i * step for i in range(count)
        if not skip[0] <= i * step < skip[1]
    ]


class DeliveredFileTests(unittest.TestCase):
    def judge(self, video, audio, expected=20):
        module = importlib.import_module("self_repair")
        return module.evaluate_media_packets(
            packets([("video", video), ("audio", audio)]), expected
        )[0]

    def test_whole_and_damaged_files_are_told_apart(self):
        video, audio = steady(20, 1 / 30), steady(20, 0.0232)
        self.assertIs(self.judge(video, audio), True)
        self.assertIs(self.judge(video, steady(20, 0.0232, (8, 12))), False)
        self.assertIs(self.judge(steady(20, 1 / 30, (8, 12)), audio), False)
        self.assertIs(self.judge(video, steady(16, 0.0232)), False)
        self.assertIs(self.judge(steady(12, 1 / 30), steady(12, 0.0232)), False)
        # Without a known length the tracks are still held against each other.
        self.assertIs(self.judge(steady(12, 1 / 30), steady(12, 0.0232), 0), True)

    def test_a_missing_ffprobe_settles_nothing(self):
        module = importlib.import_module("self_repair")
        with tempfile.TemporaryDirectory() as folder:
            clip = Path(folder) / "clip.mp4"
            clip.write_bytes(b"clip")
            self.assertIsNone(
                module.check_delivered_media(clip, Path(folder) / "ffprobe.exe")[0]
            )


class ToolMaintainerTests(unittest.TestCase):
    """A tool "runs" when its file starts with b'good'."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.now = 1000.0
        self.installs = []
        self.changed = []
        self.offline = False
        self.new_build = b"good new"
        self.paths = {
            name: self.folder / f"{name}.exe"
            for name in ("yt-dlp", "ffmpeg", "ffprobe")
        }
        for path in self.paths.values():
            path.write_bytes(b"good old")
        self.maintainer = ad.ToolMaintainer({
            "tool_paths": lambda: self.paths,
            "run_tool": self.run_tool,
            "rollback_path": lambda name: (
                None if name == "ffprobe" else self.folder / f"{name}.previous"
            ),
            "copy_verified": lambda source, target: Path(target).write_bytes(
                Path(source).read_bytes()
            ),
            "install_ytdlp": lambda: self.install("yt-dlp"),
            "install_ffmpeg": lambda ffprobe_only: self.install(
                *(("ffprobe",) if ffprobe_only else ("ffmpeg", "ffprobe"))
            ),
            "tool_changed": self.changed.append,
            "log": lambda _message: None,
        }, clock=lambda: self.now, sleep=lambda _seconds: None)

    def run_tool(self, args):
        content = Path(args[0]).read_bytes()
        if content.startswith(b"slow"):
            raise subprocess.TimeoutExpired(args, 60)
        if not content.startswith(b"good"):
            raise OSError(193, "not a valid Win32 application")
        return 0, "version 1"

    def install(self, *names):
        self.installs.append(names)
        if self.offline:
            raise RuntimeError("no network")
        for name in names:
            self.paths[name].write_bytes(self.new_build)

    def test_a_broken_ffmpeg_is_left_to_the_repair_and_not_backed_up(self):
        self.paths["ffmpeg"].write_bytes(b"broken")
        self.assertFalse(self.maintainer.refresh_ffmpeg())
        self.assertEqual(self.installs, [])

    def test_healthy_tools_are_left_alone(self):
        self.assertTrue(self.maintainer.repair("check")["ok"])
        self.assertEqual((self.installs, self.changed), ([], []))

    def test_a_missing_ffprobe_does_not_replace_ffmpeg(self):
        self.paths["ffprobe"].unlink()
        self.assertEqual(self.maintainer.repair("check")["repaired"], ["ffprobe"])
        self.assertEqual(self.installs, [("ffprobe",)])
        self.assertEqual(self.paths["ffmpeg"].read_bytes(), b"good old")

    def test_missing_ffmpeg_and_ffprobe_come_from_one_download(self):
        self.paths["ffmpeg"].unlink()
        self.paths["ffprobe"].unlink()
        report = self.maintainer.repair("check")
        self.assertEqual(report["repaired"], ["ffmpeg", "ffprobe"])
        self.assertEqual(self.installs, [("ffmpeg", "ffprobe")])

    def test_the_previous_copy_is_used_before_the_network(self):
        self.paths["yt-dlp"].write_bytes(b"damaged")
        (self.folder / "yt-dlp.previous").write_bytes(b"good previous")
        self.assertTrue(self.maintainer.repair("check")["ok"])
        self.assertEqual(self.paths["yt-dlp"].read_bytes(), b"good previous")
        self.assertEqual((self.installs, self.changed), ([], ["yt-dlp"]))

    def test_a_damaged_previous_copy_is_not_restored(self):
        self.paths["yt-dlp"].write_bytes(b"damaged")
        (self.folder / "yt-dlp.previous").write_bytes(b"damaged too")
        self.assertTrue(self.maintainer.repair("check")["ok"])
        self.assertEqual(self.paths["yt-dlp"].read_bytes(), b"good new")

    def test_a_failed_download_is_not_repeated_at_once(self):
        self.paths["yt-dlp"].unlink()
        self.offline = True
        self.assertEqual(self.maintainer.repair("check")["failed"], ["yt-dlp"])
        self.assertEqual(self.maintainer.repair("check")["failed"], ["yt-dlp"])
        self.assertEqual(len(self.installs), 1)
        self.offline = False
        self.now += 121
        self.assertEqual(self.maintainer.repair("check")["repaired"], ["yt-dlp"])

    def test_a_slow_start_is_not_a_broken_tool(self):
        self.paths["ffmpeg"].write_bytes(b"slow")
        self.assertTrue(self.maintainer.repair("check")["ok"])
        self.assertEqual(self.installs, [])

    def test_a_new_ffmpeg_that_will_not_run_is_taken_back(self):
        (self.folder / "ffmpeg.previous").write_bytes(b"good previous")
        self.new_build = b"needs a newer Windows"
        self.assertFalse(self.maintainer.refresh_ffmpeg())
        self.assertEqual(self.paths["ffmpeg"].read_bytes(), b"good previous")


class ArchiveInstallTests(unittest.TestCase):
    def install(self, members, **kwargs):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        ffmpeg, ffprobe = root / "ffmpeg.exe", root / "ffprobe.exe"
        ffmpeg.write_bytes(b"installed ffmpeg")

        def fetch(_worker, destination):
            with zipfile.ZipFile(destination, "w") as archive:
                for name in members:
                    archive.writestr(f"build/bin/{name}", b"new " + name.encode())

        with mock.patch.object(ad, "INSTALL_DIR", root), \
             mock.patch.object(ad, "FFMPEG_PATH", ffmpeg), \
             mock.patch.object(ad, "FFPROBE_PATH", ffprobe), \
             mock.patch.object(ad, "check_download_disk_space", return_value=None), \
             mock.patch.object(ad, "write_persistent_log"), \
             mock.patch.object(ad.SetupWorker, "_fetch_ffmpeg_archive", fetch):
            try:
                ad.SetupWorker()._install_ffmpeg(**kwargs)
            finally:
                self.leftovers = [p.name for p in root.iterdir() if p.suffix == ".zip"]
        return ffmpeg.read_bytes(), ffprobe.read_bytes() if ffprobe.exists() else None

    def test_one_archive_installs_both(self):
        self.assertEqual(
            self.install(["ffmpeg.exe", "ffprobe.exe"]),
            (b"new ffmpeg.exe", b"new ffprobe.exe"),
        )
        self.assertEqual(self.leftovers, [])

    def test_ffprobe_alone_leaves_ffmpeg_in_place(self):
        self.assertEqual(
            self.install(["ffmpeg.exe", "ffprobe.exe"], ffprobe_only=True),
            (b"installed ffmpeg", b"new ffprobe.exe"),
        )

    def test_an_archive_without_ffprobe_still_installs_ffmpeg(self):
        self.assertEqual(self.install(["ffmpeg.exe"]), (b"new ffmpeg.exe", None))
        with self.assertRaises(RuntimeError):
            self.install(["ffmpeg.exe"], ffprobe_only=True)
        self.assertEqual(self.leftovers, [])


class MaintenancePassTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.ffmpeg = Path(folder.name) / "ffmpeg.exe"
        self.ffmpeg.write_bytes(b"x" * (ad.MANAGED_BINARY_MIN_BYTES + 1))
        self.maintainer = mock.Mock()
        self.maintainer.repair.return_value = {
            "ok": True, "checked": {}, "repaired": [], "failed": [],
        }
        self.maintainer.refresh_ffmpeg.return_value = True
        self.integrations = mock.Mock()
        self.update = mock.Mock()
        for name, value in {
            "FFMPEG_PATH": self.ffmpeg,
            "tool_maintainer": lambda: self.maintainer,
            "ensure_javascript_runtime": mock.Mock(return_value="ready"),
            "ensure_system_integrations": self.integrations,
            "maybe_auto_update_ytdlp": self.update,
            "is_portable_mode": lambda: False,
            "check_ffmpeg_capabilities": lambda *_a, **_k: {"current": True},
            "get_ffmpeg_version": lambda *_a, **_k: "N-126277",
            "write_persistent_log": lambda _message: None,
        }.items():
            patcher = mock.patch.object(ad, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def age_ffmpeg(self, days):
        stamp = (datetime.now() - timedelta(days=days)).timestamp()
        os.utime(self.ffmpeg, (stamp, stamp))

    def test_one_failing_step_does_not_stop_the_rest(self):
        self.integrations.side_effect = RuntimeError("registry is locked")
        self.maintainer.repair.side_effect = RuntimeError("boom")
        report = ad.run_self_maintenance(FakeConfig(), lambda: 0)
        self.assertEqual(report["failed"], ["download tools", "browser connection"])
        self.assertFalse(report["ok"])
        self.update.assert_called_once()

    def test_an_old_ffmpeg_is_refreshed_only_while_idle(self):
        self.age_ffmpeg(ad.FFMPEG_REFRESH_DAYS + 1)
        config = FakeConfig()
        ad.run_self_maintenance(config, lambda: 1)
        self.maintainer.refresh_ffmpeg.assert_not_called()
        self.assertEqual(
            ad.run_self_maintenance(config, lambda: 0)["repaired"], ["ffmpeg"]
        )
        self.assertTrue(config.get("LastFfmpegCheck"))

    def test_a_recent_or_pinned_ffmpeg_stays(self):
        self.age_ffmpeg(ad.FFMPEG_REFRESH_DAYS - 1)
        self.assertFalse(ad.ffmpeg_refresh_due(FakeConfig()))
        self.age_ffmpeg(ad.FFMPEG_REFRESH_DAYS + 1)
        self.assertTrue(ad.ffmpeg_refresh_due(FakeConfig()))
        with mock.patch.object(ad, "managed_binary_pin_for", return_value="N-126277"):
            self.assertFalse(ad.ffmpeg_refresh_due(FakeConfig()))

    def test_a_source_run_never_repairs_anything(self):
        ad.repair_download_tools(FakeConfig(), "ffmpeg-missing-or-stale")
        self.maintainer.repair.assert_not_called()
        with mock.patch.object(ad, "is_frozen_app", return_value=True), \
             mock.patch.object(sys, "argv", ["AstraDownloader.exe"]):
            ad.repair_download_tools(FakeConfig(), "ffmpeg-missing-or-stale")
        self.maintainer.repair.assert_called_once_with("ffmpeg-missing-or-stale")


class UpdateAfterFailureTests(unittest.TestCase):
    def test_a_failure_shortens_the_wait_for_a_new_ytdlp(self):
        started = threading.Event()
        checked = datetime.now() - timedelta(hours=2)
        config = FakeConfig({
            "AutoUpdateYtDlp": True,
            "LastYtDlpUpdateCheck": checked.strftime("%Y-%m-%d %H:%M:%S"),
        })
        with tempfile.TemporaryDirectory() as folder:
            ytdlp = Path(folder) / "yt-dlp.exe"
            ytdlp.write_bytes(b"x")
            with mock.patch.object(ad, "YTDLP_PATH", ytdlp), \
                 mock.patch.object(ad, "write_persistent_log"), \
                 mock.patch.object(ad, "_run_ytdlp_self_update",
                                   lambda *_a, **_k: started.set()):
                ad.maybe_auto_update_ytdlp(config, lambda: 0)
                self.assertFalse(started.wait(0.3))
                ad.maybe_auto_update_ytdlp(config, lambda: 0, after_failure=True)
                self.assertTrue(started.wait(10))


class YtdlpFolderCopyTests(unittest.TestCase):
    """Each yt-dlp copy has its own folder, so going back is a switch."""

    def test_repair_switches_to_the_copy_before_and_startup_keeps_only_two(self):
        names = ('2026.11.01-aaaaaaaa', '2026.12.01-bbbbbbbb', '2026.12.12-cccccccc')
        with tempfile.TemporaryDirectory() as folder:
            install = Path(folder)
            root = install / 'yt-dlp'
            for name in names:
                (root / name / '_internal').mkdir(parents=True)
                (root / name / 'yt-dlp.exe').write_bytes(name.encode())
            (install / 'yt-dlp.exe').write_bytes(b'onefile')
            (install / ad.YTDLP_ROLLBACK_FILENAME).write_bytes(b'older onefile')
            ad.ytdlp_dist.write_pointer(root, names[2], names[1])
            active = root / names[2] / 'yt-dlp.exe'
            with mock.patch.object(ad, 'INSTALL_DIR', install), \
                    mock.patch.object(ad, 'YTDLP_PATH', active), \
                    mock.patch.object(ad, 'write_persistent_log'):
                backup = ad.managed_binary_rollback_path('yt-dlp')
                self.assertEqual(backup, root / names[1] / 'yt-dlp.exe')
                # What ToolMaintainer._restore_previous hands the kept copy to.
                ad._restore_tool_copy(backup, active)
                self.assertEqual(ad.YTDLP_PATH, backup)
                self.assertEqual(active.read_bytes(), names[2].encode(),
                                 'the broken copy is switched away from, not overwritten')
                self.assertEqual(ad.ytdlp_dist.read_pointer(root),
                                 {'active': names[1], 'previous': names[2]})
                removed = ad.prune_ytdlp_copies()

            self.assertEqual(sorted(p.name for p in root.iterdir()),
                             [names[1], names[2], 'active.json'])
            self.assertIn(names[0], removed)
            self.assertFalse((install / 'yt-dlp.exe').exists(),
                             'two folder copies leave the onefile one with no job')
            self.assertFalse((install / ad.YTDLP_ROLLBACK_FILENAME).exists())


class ServerWatchTests(unittest.TestCase):
    def window(self, **fields):
        core = gui_module_for_tests().MainWindowCore
        window = types.SimpleNamespace(
            _setup_running=False, _server_starting=False, server_running=False,
            server_thread=None, server_start_time=time.time(),
            _server_wanted=False, _server_failures=0, _server_retry_at=0.0,
            _append_log=lambda _message: None, calls=[],
        )
        window._start_server = lambda: window.calls.append("start")
        window._stop_server = lambda: window.calls.append("stop")
        for name in ("_watch_server", "_note_server_failure", "_toggle_server"):
            setattr(window, name, types.MethodType(getattr(core, name), window))
        for name, value in fields.items():
            setattr(window, name, value)
        return window

    def test_a_server_that_died_is_started_again(self):
        dead = threading.Thread(target=lambda: None)
        dead.start()
        dead.join()
        window = self.window(server_running=True, server_thread=dead, _server_wanted=True)
        window._watch_server()
        self.assertEqual(window.calls, ["stop", "start"])

    def test_a_running_server_is_left_alone(self):
        window = self.window(
            server_running=True, server_thread=threading.current_thread(),
            _server_wanted=True,
        )
        window._watch_server()
        self.assertEqual(window.calls, [])

    def test_a_server_the_user_stopped_stays_stopped(self):
        window = self.window(server_running=True, _server_wanted=True)
        window._toggle_server()
        window.server_running = False
        window._watch_server()
        self.assertEqual(window.calls, ["stop"])

    def test_a_failed_start_is_repeated_after_a_growing_wait(self):
        window = self.window(_server_wanted=True)
        window._note_server_failure()
        window._watch_server()
        self.assertEqual(window.calls, [])
        first = window._server_retry_at - time.monotonic()
        window._note_server_failure()
        self.assertGreater(window._server_retry_at - time.monotonic(), first + 5)
        window._server_retry_at = time.monotonic()
        window._watch_server()
        self.assertEqual(window.calls, ["start"])


class RetryDisplayTests(unittest.TestCase):
    def test_a_waiting_download_reads_as_trying_again(self):
        gui = gui_module_for_tests()
        dl = ad.Download("dl_wait", YOUTUBE)
        dl.status = "pending"
        dl.auto_attempts = 1
        dl.retry_at = time.time() + 90
        dl.error = "That attempt didn't work. Trying again automatically (1 of 3)."
        window = types.SimpleNamespace(
            _value=lambda name: getattr(ad, name),
            _download_host_backoff_seconds=lambda _dl: 0,
        )
        self.assertEqual(
            gui.human_status(gui.MainWindowCore._download_display_status(dl)),
            "Trying again",
        )
        text = gui.MainWindowCore._download_meta_text(window, dl)
        self.assertRegex(text, r"Next one in 1m \d+s")
        self.assertNotIn("1 of 3", text)


if __name__ == "__main__":
    unittest.main()
