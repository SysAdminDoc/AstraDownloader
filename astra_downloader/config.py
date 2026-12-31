"""Configuration boundary for Astra Downloader.

Exports still owned by the legacy composition module resolve on first access.
Importing this boundary itself is dependency-light and never imports GUI/server
frameworks, which lets config tooling and tests run without PyQt or Flask.
"""

import os
import ctypes
import ipaddress
import json
import math
import re
import re._constants  # noqa: F401  (the title filter compiler reads both)
import re._parser  # noqa: F401
import shutil
import threading
import time
import uuid
from datetime import date as _calendar_date
from pathlib import Path
from urllib.parse import urlparse

try:
    from ._compat import make_legacy_resolver
except ImportError:  # Flat source-path compatibility.
    from _compat import make_legacy_resolver

try:
    from .companion_ports import PORT_FALLBACKS, SERVER_PORT
except ImportError:  # Flat source-path compatibility.
    from companion_ports import PORT_FALLBACKS, SERVER_PORT

try:
    from .sites import SITE_PROFILES as _SITE_PROFILES
except ImportError:  # Flat source-path compatibility.
    from sites import SITE_PROFILES as _SITE_PROFILES

# Every registrable domain the site registry knows, its aliases included.
_SITE_REGISTRY_HOSTS = frozenset(
    {key for key in _SITE_PROFILES}
    | {alias for profile in _SITE_PROFILES.values() for alias in profile["aliases"]}
)


__all__ = (
    "APP_NAME", "APP_VERSION", "SERVICE_ID", "SERVICE_API_VERSION",
    "SERVER_PORT", "PORT_FALLBACKS", "MAX_CONCURRENT", "MAX_QUEUED_TOTAL",
    "DEFAULT_CONFIG", "INSTALL_DIR", "CONFIG_PATH", "HISTORY_PATH",
    "CONFIG_SCHEMA_VERSION", "HISTORY_RETENTION_DEFAULT",
    "HISTORY_RETENTION_MIN", "HISTORY_RETENTION_MAX",
    "default_download_path",
    "CORS_MAX_AGE_SECONDS", "RATE_LIMIT_DOWNLOAD_MAX",
    "RATE_LIMIT_DOWNLOAD_WINDOW_SECONDS", "MAX_REQUEST_BYTES",
    "MAX_RESPONSE_BYTES", "HELPER_DOWNLOAD_MAX_BYTES", "sanitize_config",
    "normalize_url", "normalize_output_dir", "normalize_download_section",
    "normalize_playlist_items", "normalize_output_name",
    "MAX_OUTPUT_NAME_LENGTH",
    "parse_wininet_proxy_server", "resolve_effective_proxy", "redact_proxy_url",
    "media_url_block_reason", "is_supported_media_url",
    "describe_media_url_block", "looks_like_media_link",
    "MEDIA_URL_BLOCK_MESSAGES", "MEDIA_HOST_HINTS",
    "validate_download_request_body",
    "allowed_output_roots", "clean_text", "clean_path_text", "coerce_bool",
    "clamp_int", "normalize_rate_limit", "normalize_proxy",
    "normalize_force_ip_version", "normalize_source_address", "normalize_xff",
    "normalize_webhook_url",
    "normalize_audio_language", "AUDIO_LANGUAGE_ORIGINAL",
    "normalize_site_profile_domain", "normalize_site_profiles",
    "normalize_managed_binary_pins", "MANAGED_BINARY_PIN_NAMES",
    "validate_site_profiles", "SITE_PROFILE_OVERRIDE_KEYS",
    "output_template_preview", "truncate_utf8_bytes", "WINDOWS_MAX_PATH",
    "normalize_sublangs", "normalize_subtitle_sleep",
    "normalize_sponsorblock_categories", "SPONSORBLOCK_CATEGORIES", "SPONSORBLOCK_NO_CATEGORIES",
    "normalize_impersonate_target",
    "normalize_subtitle_mode", "normalize_subtitle_format",
    "SUBTITLE_MODES", "SUBTITLE_FORMATS", "JAVASCRIPT_RUNTIME_CHOICES",
    "TRANSCRIPTION_MODEL_CHOICES",
    "SUBSCRIPTION_VIDEO_FORMATS", "SUBSCRIPTION_AUDIO_FORMATS",
    "SUBSCRIPTION_QUALITY_CHOICES", "sanitize_subscription_delivery",
    "build_settings_bundle", "read_settings_bundle", "describe_bundle_changes",
    "SETTINGS_BUNDLE_SCHEMA", "SETTINGS_BUNDLE_VERSION", "BUNDLE_EXCLUDED_SETTINGS",
    "write_persistent_log", "get_recent_log_entries", "log_crash",
    "atomic_write_json", "download_file_atomic", "load_json_file",
    "backup_corrupt_file", "sanitize_history_entries", "query_history_entries",
    "lookup_history_url", "history_url_index", "history_url_key",
    "quarantined_state_files", "restore_quarantined_file",
    "record_quarantined_file", "forget_quarantined_file",
    "verify_file_sha256", "fetch_expected_sha256", "cleanup_stale_cookie_jars",
    "write_cookies_netscape", "RateLimiter", "Config", "History",
    "DOWNLOAD_REQUEST_ALLOWED_FIELDS", "DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS",
    "ConfigStore", "HistoryStore", "DurableUndoStore",
)

_OWNED_EXPORTS = {
    "clean_text", "clean_path_text", "coerce_bool", "clamp_int",
    "normalize_rate_limit", "normalize_proxy",
    "normalize_force_ip_version", "normalize_source_address", "normalize_xff",
    "normalize_webhook_url",
    "normalize_audio_language", "AUDIO_LANGUAGE_ORIGINAL",
    "normalize_site_profile_domain", "normalize_site_profiles",
    "normalize_managed_binary_pins", "MANAGED_BINARY_PIN_NAMES",
    "validate_site_profiles", "SITE_PROFILE_OVERRIDE_KEYS",
    "output_template_preview", "truncate_utf8_bytes", "WINDOWS_MAX_PATH",
    "normalize_sublangs", "normalize_subtitle_sleep",
    "normalize_sponsorblock_categories", "SPONSORBLOCK_CATEGORIES",
    "normalize_subtitle_mode", "normalize_subtitle_format",
    "SUBTITLE_MODES", "SUBTITLE_FORMATS", "JAVASCRIPT_RUNTIME_CHOICES",
    "TRANSCRIPTION_MODEL_CHOICES",
    "SUBSCRIPTION_VIDEO_FORMATS", "SUBSCRIPTION_AUDIO_FORMATS",
    "SUBSCRIPTION_QUALITY_CHOICES", "sanitize_subscription_delivery",
    "build_settings_bundle", "read_settings_bundle", "describe_bundle_changes",
    "SETTINGS_BUNDLE_SCHEMA", "SETTINGS_BUNDLE_VERSION", "BUNDLE_EXCLUDED_SETTINGS",
    "bound_output_template_fields",
    "normalize_output_template", "normalize_output_name",
    "MAX_OUTPUT_NAME_LENGTH",
    "parse_wininet_proxy_server", "resolve_effective_proxy", "redact_proxy_url",
    "normalize_url", "normalize_download_section", "normalize_playlist_items",
    "media_url_block_reason", "is_supported_media_url",
    "describe_media_url_block", "looks_like_media_link",
    "MEDIA_URL_BLOCK_MESSAGES", "MEDIA_HOST_HINTS",
    "validate_download_request_body",
    "normalize_output_dir", "allowed_output_roots",
    "DEFAULT_CONFIG", "sanitize_config",
    "CONFIG_SCHEMA_VERSION",
    "HISTORY_RETENTION_DEFAULT", "HISTORY_RETENTION_MIN", "HISTORY_RETENTION_MAX",
    "default_download_path",
    "ConfigStore", "HistoryStore", "DurableUndoStore", "atomic_write_json", "load_json_file",
    "backup_corrupt_file", "sanitize_history_entries", "lookup_history_url",
    "history_url_index", "history_url_key",
    "quarantined_state_files", "restore_quarantined_file",
    "record_quarantined_file", "forget_quarantined_file",
    "DOWNLOAD_REQUEST_ALLOWED_FIELDS", "DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS",
}
_resolve_legacy = make_legacy_resolver(
    name for name in __all__ if name not in _OWNED_EXPORTS
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")
_MAX_TEXT_FIELD = 500
_MAX_PATH_FIELD = 2048
MAX_LOCAL_JSON_BYTES = 16 * 1024 * 1024

# History is a durable user-facing record, not a small UI cache. Keep a
# bounded fallback for malformed or runaway settings, but make the bound
# large enough that ordinary users do not silently lose older downloads.
HISTORY_RETENTION_DEFAULT = 5000
HISTORY_RETENTION_MIN = 100
HISTORY_RETENTION_MAX = 100000
DOWNLOAD_REQUEST_ALLOWED_FIELDS = frozenset({
    "url", "audioOnly", "format", "quality", "outputDir", "title",
    "referer", "cookies", "section", "playlistItems", "videoPassword",
    "outputName", "notBeforeUtc", "audioLanguage",
})
_MAX_VIDEO_PASSWORD_BYTES = 4096
DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS = frozenset({
    "args", "argv", "flags", "extraArgs", "extractorArgs",
    "postprocessorArgs", "postprocessor_args", "externalDownloaderArgs",
    "ytDlpArgs", "ytdlpArgs", "yt_dlp_args",
})


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    lowered = str(value).strip().lower()
    if lowered in {"1", "true", "yes", "on"}:
        return True
    if lowered in {"0", "false", "no", "off"}:
        return False
    return default


# The JavaScript runtimes a user may store. "auto" walks the rest in
# yt-dlp's own priority order; the probe half lives in health.py and a test
# pins the two vocabularies together.
JAVASCRIPT_RUNTIME_CHOICES = frozenset({"auto", "deno", "node", "quickjs"})

# The soft format preferences a user can express. This is the schema half:
# the mapping from these tokens to yt-dlp `--format-sort` fields lives in
# download.py, which owns argv, and a test pins the two vocabularies together
# so neither can gain a value the other does not know.
FORMAT_SORT_VIDEO_CODECS = frozenset({"auto", "h264", "vp9", "av1"})
FORMAT_SORT_AUDIO_CODECS = frozenset({"auto", "aac", "opus"})
FORMAT_SORT_FRAME_RATES = (0, 30, 60)

# The on-disk config is intentionally versioned separately from the settings
# bundle. Unknown top-level keys are retained so an older build can be opened
# after a newer build without erasing settings it does not understand.
CONFIG_SCHEMA_VERSION = 1


def _known_folder_path_windows():
    """Return the user's Windows Videos folder, or ``None`` on failure."""
    if os.name != "nt":
        return None
    try:
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", wintypes.BYTE * 8),
            ]

        folder_id = GUID(
            0x18989B1D,
            0x99B5,
            0x455B,
            (wintypes.BYTE * 8)(0x84, 0x1C, 0xAB, 0x7C, 0x74, 0xE4, 0xDD, 0xFC),
        )
        shell32 = ctypes.WinDLL("shell32", use_last_error=True)
        shell32.SHGetKnownFolderPath.argtypes = [
            ctypes.POINTER(GUID),
            wintypes.DWORD,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_wchar_p),
        ]
        shell32.SHGetKnownFolderPath.restype = ctypes.c_long
        ole32 = ctypes.WinDLL("ole32", use_last_error=True)
        ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
        ole32.CoTaskMemFree.restype = None
        path_ptr = ctypes.c_wchar_p()
        result = shell32.SHGetKnownFolderPath(
            ctypes.byref(folder_id), 0, None, ctypes.byref(path_ptr)
        )
        try:
            if result != 0 or not path_ptr.value:
                return None
            return Path(path_ptr.value)
        finally:
            ole32.CoTaskMemFree(ctypes.cast(path_ptr, ctypes.c_void_p))
    except (AttributeError, OSError, TypeError, ValueError):
        return None


def default_download_path():
    """Return the user's Videos folder without rewriting saved settings."""
    return str(_known_folder_path_windows() or (Path.home() / "Videos"))


DEFAULT_CONFIG = {
    "DownloadPath": default_download_path(),
    "AudioDownloadPath": "",
    "HistoryRetentionLimit": HISTORY_RETENTION_DEFAULT,
    "ServerPort": SERVER_PORT,
    "ServerToken": "",
    "LegacyHealthTokenEcho": _env_bool("ASTRA_LEGACY_HEALTH_TOKEN_ECHO", False),
    "LegacyHealthTokenOrigins": os.environ.get("ASTRA_LEGACY_HEALTH_TOKEN_ORIGINS", ""),
    "EmbedMetadata": True,
    "EmbedThumbnail": True,
    "EmbedChapters": True,
    "EmbedSubs": False,
    # Local Whisper transcription is opt-in. When enabled, a successful
    # media download with no subtitle track is followed by an SRT sidecar.
    "GenerateSubtitles": False,
    # Which pinned Whisper model local transcription uses. Choosing one only
    # saves the setting. Setup fetches it, and the model in use stays until
    # the new file is verified.
    "TranscriptionModel": "tiny",
    # Archive sidecars and chapter/live capture are opt-in. They write beside
    # the finished media and deliberately do not alter the existing embed
    # switches above.
    "WriteInfoJson": False,
    "WriteNfo": False,
    "WriteDescription": False,
    "WriteThumbnail": False,
    "SplitChapters": False,
    "LiveFromStart": False,
    "WaitForVideoSeconds": 0,
    # Downloads stage .part / .f### / .ytdl files in a private per-download
    # directory and sweep it after a terminal result. Turn this on to stage
    # them beside the output and keep them when diagnosing a merge problem.
    "KeepIntermediateFiles": False,
    # Verify a chosen format is actually downloadable before committing to it.
    # Off by default: it costs an extra request per candidate format.
    "VerifyFormats": False,
    # Soft audio richness/original-language, codec, and frame-rate preferences,
    # compiled into --format-sort. The container choice is a hard constraint
    # and still wins: MP4 forces H.264 + AAC so an editor imports the result
    # without transcoding. "auto" leaves codec and frame-rate ordering alone;
    # channels and original-language audio remain the safe default preference.
    "VideoCodecPreference": "auto",
    "AudioCodecPreference": "auto",
    # Preferred frame rate, as a target rather than a cap: 60 puts 60fps
    # first and falls back rather than failing. 0 expresses no preference.
    "PreferredFrameRate": 0,
    # YouTube serves AI-upscaled renditions alongside the creator's own
    # upload, and they sort above it on resolution alone. yt-dlp marks them
    # "AI-upscaled" in format_note (2026.08.19 onwards). On, the selector
    # tries the genuine source first and only falls back to an upscale when
    # nothing else fits; off restores plain resolution ordering.
    "PreferOriginalOverUpscaled": True,
    # Bounds for a playlist or channel download. A pasted playlist otherwise
    # queues every item it contains. These apply only to a run that walks a
    # playlist — a single video is never filtered by them. 0 and "" disable
    # each independently.
    #
    # Deliberately NOT --download-archive: the archive-key mechanism in
    # subscriptions.py is this project's answer to "already seen", and a
    # second one would make a re-download report "already downloaded".
    "PlaylistMaxItems": 0,
    # An absolute YYYYMMDD, or a yt-dlp relative date like "today-30days".
    "PlaylistDateAfter": "",
    "PlaylistMinDurationSeconds": 0,
    "PlaylistMaxDurationSeconds": 0,
    # Browser TLS/HTTP fingerprint to imitate, from the targets the installed
    # yt-dlp reports. Empty is off. The standard remedy for a Cloudflare or
    # fingerprint 403 — but it can itself provoke a 429 on some sites, so it
    # is opt-in rather than a default.
    "ImpersonateTarget": "",
    # Below this rate yt-dlp assumes the CDN is throttling and re-extracts the
    # video rather than crawling to the stall watchdog. Empty disables it.
    "ThrottledRate": "",
    # 0 leaves yt-dlp's own defaults in place for both of these.
    "SocketTimeoutSeconds": 0,
    "ExtractorRetries": 0,
    # Request pacing. A bandwidth cap does not stop a 429; spacing the
    # requests does. 0 disables each independently.
    "SleepIntervalSeconds": 0,
    "MaxSleepIntervalSeconds": 0,
    "SleepRequestsSeconds": 0,
    # Randomise host backoffs and the yt-dlp sleep range by this percentage.
    # Zero keeps the historical fixed pacing behaviour.
    "PacingJitterPercent": 0,
    "SubLangs": "en",
    # Subtitle endpoints are commonly rate-limited. One second between track
    # requests is a small default delay and can be disabled or raised.
    "SubtitleSleepSeconds": 1.0,
    # Creator-written captions, the machine transcript, or the former with the
    # latter as fallback (which is what this app has always done).
    "SubtitleMode": "prefer-manual",
    # Normalise every fetched track to one format. Empty keeps the site's.
    "SubtitleFormat": "",
    "SponsorBlock": False,
    "SponsorBlockAction": "remove",
    # Which SponsorBlock categories to act on. Empty means every category,
    # which is what the app used to send unconditionally — enabling it to skip
    # sponsors also stripped intros, outros and self-promo.
    "SponsorBlockCategories": "sponsor,selfpromo,interaction",
    "ConcurrentFragments": 4,
    # How many downloads run at once (was the hardcoded MAX_CONCURRENT=3).
    "MaxConcurrentDownloads": 3,
    # yt-dlp --retries / --fragment-retries. 10 matches yt-dlp's own default,
    # so the shipped value preserves current behavior while letting users on
    # flaky networks raise it.
    "DownloadRetries": 10,
    # "auto" walks deno, then node, then the QuickJS build the app can fetch
    # for itself, which is yt-dlp's own priority order.
    "JavaScriptRuntime": "auto",
    "AutoUpdateYtDlp": True,
    # Ask GitHub about 90 seconds after start and every six hours whether a
    # newer Astra Downloader is out. Off, the app never asks on its own;
    # Check for app updates in Settings still works.
    "CheckForAppUpdates": True,
    # Install a release that check finds when the queue is idle. Off still
    # checks (while CheckForAppUpdates is on), and only offers the update.
    "AutoUpdateApp": True,
    # Any browser extension or userscript manager on this PC may pair without
    # opening a pairing window first. Web pages can never pair either way.
    "OpenExtensionPairing": True,
    # yt-dlp release channel the self-updater tracks. Nightly is yt-dlp's own
    # recommendation for regular users: the monthly stable channel lags YouTube
    # breakage by weeks, while nightly ships same-day extractor fixes.
    "YtDlpUpdateChannel": "nightly",
    "RateLimit": "",
    "Proxy": "",
    # Off by default: inheriting a machine's proxy is a routing decision the
    # user should make, and a silent inherit would change where traffic goes
    # on an upgrade. An explicitly typed Proxy always wins over the
    # detected one.
    "UseSystemProxy": False,
    # Network-path workarounds are opt-in. A whole-session proxy remains the
    # broad control; these target dual-stack routing and geo verification only
    # when a site or network actually needs them.
    "ForceIPVersion": "",
    "SourceAddress": "",
    "Xff": "",
    "GeoVerificationProxy": "",
    # Optional endpoint told about finished, failed and subscription-captured
    # downloads. Empty is off, which is the default.
    "WebhookUrl": "",
    # Named per-domain defaults. Secrets deliberately do not belong here:
    # cookies and credentials remain in SiteLoginStore, scoped by site.
    "SiteProfiles": [],
    # Freeze a managed binary at the version installed now. An auto-update is
    # survival for yt-dlp and it also silently breaks working setups, so this
    # is the way out of one. Empty means "follow the published release".
    "ManagedBinaryPins": {},
    # The default follows the operating system's light/dark preference. An
    # explicit choice is kept in settings so the GUI can switch immediately
    # and restore the same presentation on the next launch.
    "Theme": "system",
    "Language": "system",
    "StartMinimized": False,
    "CloseToTray": True,
    "NotifyOnComplete": True,
    "NotifyOnFailure": True,
    # Window state is local to this machine. It is deliberately excluded from
    # settings bundles below: a geometry valid on one monitor layout should
    # never strand the window off-screen on another machine.
    "WindowGeometry": "",
    "WindowMaximized": False,
    "LastPage": "Download",
    # New installs confirm the destination once from the Download page. The
    # launcher flips this to false only when it creates the first config, so
    # older installs that predate the marker are not shown onboarding again.
    "FirstRunComplete": True,
    # Privacy-sensitive clipboard monitoring is opt-in. Matching links are
    # staged in the GUI and never enqueued without an explicit user action.
    "ClipboardLinkGrabber": False,
    # A YouTube account warning is shown after the first stored sign-in. Keep
    # the acknowledgement durable so repeated imports do not turn useful risk
    # guidance into routine noise.
    "YouTubeSignInRiskNoticeShown": False,
    "LastYtDlpUpdateCheck": "",
    "LastYtDlpUpdateAttempt": "",
    "LastYtDlpUpdateFailure": "",
    "ExtraOutputRoots": [],
    "LastFfmpegCheck": "",
    "MaxFileSizeMB": 0,
    # yt-dlp output template (filename + optional subdirs), relative to the
    # download root. Empty = the built-in default. Validated against a field
    # allowlist so a template can never drive the output path with arbitrary
    # fields/traversal (CVE-2024-38519 posture).
    "OutputTemplate": "",
    "WindowsFilenames": True,
    "NativeChromeExtensionIds": os.environ.get("ASTRA_NATIVE_CHROME_EXTENSION_IDS", ""),
    "NativeFirefoxExtensionIds": os.environ.get(
        "ASTRA_NATIVE_FIREFOX_EXTENSION_IDS",
        "ytkit@sysadmindoc.github.io",
    ),
}


def clean_text(value, default="", max_len=_MAX_TEXT_FIELD):
    if value is None:
        return default
    cleaned = _CONTROL_CHARS_RE.sub("", str(value)).strip()
    return cleaned[:max_len].rstrip() if len(cleaned) > max_len else cleaned


def clean_path_text(value):
    return clean_text(value, "", _MAX_PATH_FIELD)


def _normalize_long_text(value, default="", max_len=_MAX_TEXT_FIELD):
    if value is None:
        return default, False
    cleaned = _CONTROL_CHARS_RE.sub("", str(value)).strip()
    return (cleaned, True) if len(cleaned) > max_len else (cleaned, False)


def coerce_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        lowered = value.strip().lower()
        if lowered in {"1", "true", "yes", "on"}:
            return True
        if lowered in {"0", "false", "no", "off"}:
            return False
    return default


def clamp_int(value, default, minimum, maximum):
    try:
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite integer")
        parsed = int(value)
    except (TypeError, ValueError, OverflowError):
        parsed = default
    return max(minimum, min(maximum, parsed))


def _contains_nonfinite_number(value):
    """Return True when a decoded JSON value contains NaN or infinity."""
    if isinstance(value, float):
        return not math.isfinite(value)
    if isinstance(value, dict):
        return any(
            _contains_nonfinite_number(key) or _contains_nonfinite_number(item)
            for key, item in value.items()
        )
    if isinstance(value, (list, tuple)):
        return any(_contains_nonfinite_number(item) for item in value)
    return False


def normalize_rate_limit(value):
    cleaned = clean_text(value, "", 32).upper()
    return cleaned if re.fullmatch(r"\d+[KMG]?", cleaned) else ""


def normalize_playlist_date(value):
    """Accept an absolute YYYYMMDD or a yt-dlp relative date, else nothing.

    This lands in a subprocess argument, so the grammar is allow-listed
    rather than sanitised: an unparseable value would make yt-dlp reject the
    whole download instead of the one setting the user got wrong.
    """
    cleaned = clean_text(value, "", 32).lower().replace(" ", "")
    if re.fullmatch(r"\d{8}", cleaned):
        return cleaned
    if re.fullmatch(
        r"(now|today)[-+]\d{1,4}(microsecond|second|minute|hour|day|week|month|year)s?",
        cleaned,
    ):
        return cleaned
    return ""


def normalize_impersonate_target(value):
    """Accept a `Client-Version` target shape, else nothing.

    Shape only — this module never runs yt-dlp, so it cannot know which
    targets the installed binary actually has. The argv builder gates on the
    probed list, because yt-dlp aborts the whole download with an unhandled
    exception when given a target it does not support.
    """
    cleaned = clean_text(value, "", 40)
    return cleaned if re.fullmatch(r"[A-Za-z][A-Za-z0-9]*-[0-9][A-Za-z0-9.]*", cleaned) else ""


def normalize_proxy(value):
    cleaned = clean_text(value, "", 512)
    if not cleaned:
        return ""
    try:
        parsed = urlparse(cleaned)
    except ValueError:
        return ""
    schemes = {"http", "https", "socks", "socks4", "socks4a", "socks5", "socks5h"}
    return cleaned if parsed.scheme.lower() in schemes and parsed.netloc else ""


def redact_proxy_url(value):
    """Return a proxy URL safe to show, log, persist or hand to the extension.

    `normalize_proxy` accepts userinfo, so `http://user:secret@host:3128` is a
    valid setting. Anything that names the proxy back to the user therefore has
    to drop the credentials first: a failure message reaches `dl.error`, which
    is written into the queue and history files and returned over the local
    API. Scheme, host and port are what makes the message useful, and none of
    them is a secret.
    """
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        parsed = urlparse(text)
    except ValueError:
        return "[redacted proxy]"
    if not parsed.hostname:
        # Not a shape this app would have accepted; say nothing about it
        # rather than guess which half was the password.
        return "[redacted proxy]"
    # `hostname` lowercases and strips the brackets an IPv6 literal needs, so
    # putting them back is not cosmetic: without them the result is not a
    # parseable URL and the port reads as a final hextet, in a string that
    # lands on the download card and in a diagnostics bundle.
    host = parsed.hostname
    authority = f"[{host}]" if ":" in host else host
    if parsed.port:
        authority = f"{authority}:{parsed.port}"
    scheme = parsed.scheme.lower()
    return f"{scheme}://{authority}" if scheme else authority


def normalize_force_ip_version(value):
    cleaned = clean_text(value, "", 8).lower()
    return cleaned if cleaned in {"", "ipv4", "ipv6"} else ""


def normalize_source_address(value):
    """Accept one literal local address for yt-dlp's source bind option."""
    cleaned = clean_text(value, "", 64)
    if not cleaned:
        return ""
    try:
        return str(ipaddress.ip_address(cleaned))
    except ValueError:
        return ""


def normalize_xff(value):
    """Accept yt-dlp's safe X-Forwarded-For geo selector vocabulary."""
    cleaned = clean_text(value, "", 64)
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if lowered in {"default", "never"}:
        return lowered
    if re.fullmatch(r"[a-zA-Z]{2}", cleaned):
        return cleaned.upper()
    try:
        return str(ipaddress.ip_network(cleaned, strict=False))
    except ValueError:
        return ""


SITE_PROFILE_OVERRIDE_KEYS = (
    "ImpersonateTarget", "Proxy", "RateLimit", "ThrottledRate",
    "ForceIPVersion", "SourceAddress", "Xff", "GeoVerificationProxy",
    "SocketTimeoutSeconds", "ExtractorRetries", "SleepIntervalSeconds",
    "MaxSleepIntervalSeconds", "PacingJitterPercent", "SleepRequestsSeconds",
)
_SITE_PROFILE_MAX = 32
_SITE_PROFILE_NAME_MAX = 80
_SITE_PROFILE_DOMAIN_MAX = 253
_SITE_PROFILE_DOWNLOAD_TYPES = frozenset({"", "video", "audio", "subtitles"})
_SITE_PROFILE_VIDEO_FORMATS = frozenset({"", "mp4", "mkv", "webm"})
_SITE_PROFILE_AUDIO_FORMATS = frozenset({"", "mp3", "m4a", "opus", "flac", "wav"})
_SITE_PROFILE_QUALITY = frozenset({"", "best", "2160", "1440", "1080", "720", "480"})
# A profile's own concurrency cap. It can only narrow the global limit, whose
# ceiling is the same number.
_SITE_PROFILE_CONCURRENCY_MAX = 10
_SITE_PROFILE_FOLDER_MAX = 200
_SITE_PROFILE_FOLDER_PART_MAX = 100
# The free space a profile folder must have on save. It matches the reserve
# every download keeps on its output volume.
_SITE_PROFILE_FOLDER_MIN_FREE_BYTES = 32 * 1024 * 1024
# Network identity a profile can carry that belongs to one machine or route.
# A settings bundle leaves these out for the same reason it leaves out the
# global settings they override, and an import keeps the local values.
SITE_PROFILE_MACHINE_KEYS = ("Proxy", "GeoVerificationProxy", "SourceAddress", "Xff")

# Subscription delivery uses the same format vocabulary as site profiles.
# It lives at the configuration boundary so settings bundles and the durable
# subscription store cannot drift while sanitizing the same document shape.
SUBSCRIPTION_VIDEO_FORMATS = _SITE_PROFILE_VIDEO_FORMATS
SUBSCRIPTION_AUDIO_FORMATS = _SITE_PROFILE_AUDIO_FORMATS
SUBSCRIPTION_QUALITY_CHOICES = _SITE_PROFILE_QUALITY
_SUBSCRIPTION_CLEAN_TEXT = clean_text
_SUBSCRIPTION_COERCE_BOOL = coerce_bool


# Explicit audio-language choice. Empty is automatic (yt-dlp's own ranking,
# which already prefers the original track softly). "original" asks for the
# track the site marks as the original language. Anything else is a BCP 47
# style code as yt-dlp reports it in a format's `language` field.
AUDIO_LANGUAGE_ORIGINAL = "original"
_AUDIO_LANGUAGE_RE = re.compile(r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,2}")
_AUDIO_LANGUAGE_ERROR = (
    "Use automatic, original or a language code such as en or es-419 for the "
    "audio language."
)


def normalize_audio_language(value):
    """Return ``(choice, error)``: "", "original" or a canonical language code.

    Codes are canonicalised the way yt-dlp writes them (es-US, zh-Hant, es-419)
    because its format filter compares the text exactly.
    """
    if value is None:
        return "", None
    if not isinstance(value, str):
        return None, _AUDIO_LANGUAGE_ERROR
    text = value.strip()
    if not text or text.lower() in {"auto", "automatic"}:
        return "", None
    if text.lower() == AUDIO_LANGUAGE_ORIGINAL:
        return AUDIO_LANGUAGE_ORIGINAL, None
    if len(text) > 20 or not _AUDIO_LANGUAGE_RE.fullmatch(text.replace("_", "-")):
        return None, _AUDIO_LANGUAGE_ERROR
    parts = text.replace("_", "-").split("-")
    canonical = [parts[0].lower()]
    for part in parts[1:]:
        if len(part) == 2 and part.isalpha():
            canonical.append(part.upper())
        elif len(part) == 4 and part.isalpha():
            canonical.append(part.title())
        else:
            canonical.append(part)
    return "-".join(canonical), None


def sanitize_subscription_delivery(raw, *, clean_text=None, coerce_bool=None):
    """Reduce a delivery override to the fields a subscription may carry.

    Empty values mean "use the global setting". A format that does not match
    the chosen kind is dropped instead of being changed into a different media
    type that nobody requested.
    """
    clean = clean_text or _SUBSCRIPTION_CLEAN_TEXT
    boolean = coerce_bool or _SUBSCRIPTION_COERCE_BOOL
    raw = raw if isinstance(raw, dict) else {}
    audio_only = boolean(raw.get("audioOnly"), False)
    fmt = clean(raw.get("format"), "", 16).lower()
    allowed = (
        SUBSCRIPTION_AUDIO_FORMATS
        if audio_only
        else SUBSCRIPTION_VIDEO_FORMATS
    )
    if fmt not in allowed:
        fmt = ""
    quality = clean(raw.get("quality"), "", 8).lower()
    if quality not in SUBSCRIPTION_QUALITY_CHOICES:
        quality = ""
    audio_language, language_error = normalize_audio_language(raw.get("audioLanguage"))
    if language_error:
        audio_language = ""
    return {
        "outputDir": clean(raw.get("outputDir"), "", 4096),
        "format": fmt,
        "quality": quality,
        "outputTemplate": clean(raw.get("outputTemplate"), "", 300),
        "audioOnly": audio_only,
        # This costs a metadata fetch for each archived video during a scan,
        # so it remains an explicit opt-in.
        "upgradeIfBetter": boolean(raw.get("upgradeIfBetter"), False),
        "audioLanguage": audio_language,
    }


# Schema-3 subscription filters. Like delivery, they are sanitised here so the
# durable store and the settings bundle cannot disagree about what is valid.
SUBSCRIPTION_FILTER_FIELDS = ("includeTitleRegex", "excludeTitleRegex", "uploadedAfter")
SUBSCRIPTION_FILTER_REGEX_MAX = 200
_SUBSCRIPTION_FILTER_LABELS = {
    "includeTitleRegex": "include",
    "excludeTitleRegex": "exclude",
}

# Title filters run against uploader-controlled titles on the scheduler
# thread, so Python's backtracking matcher can't be trusted with them:
# "^(\w+\s?)*$" spends most of a second on a 25-character title and doubles
# with each extra character, and even a flat "\w*\w*\w*!" takes seconds on a
# long one. A filter is parsed with the re module's own parser, then run on a
# small Thompson NFA whose cost is the title length times the program size,
# whatever the pattern. A pattern the NFA can't express (backreferences,
# lookarounds, possessive and atomic groups, scoped flags, (?a), a program
# too large to keep that product small) is still accepted exactly as Python's
# re accepts it: it runs under re in a worker process with a time budget per
# title, and a title that runs out of budget is skipped, never queued.
TITLE_FILTER_PROGRAM_LIMIT = 256
TITLE_FILTER_TIME_BUDGET_SECONDS = 1.0
# Starting the worker is not part of any title's budget; a spawned interpreter
# can take seconds on a busy machine.
_TITLE_FILTER_WORKER_START_SECONDS = 60.0
# Each timeout kills and respawns the worker, so a pattern that runs out of
# time on most titles would cost a second plus a spawn per title, and a worker
# that can't start up to a minute per title. After this many timeouts in a
# row on one pattern, or one failed start, titles fail fast as filter-timeout
# until the cooldown ends. It's shorter than the shortest scan interval, so
# the next scan always tries the pattern again.
_TITLE_FILTER_STRIKES = 3
_TITLE_FILTER_COOLDOWN_SECONDS = 120.0
# A channel lists its videos in the same order every scan, so three slow
# titles near the top would trip the cooldown every time and nothing after
# them would ever be decided. A title that ran out of time on a pattern is
# remembered instead: it fails fast for a day, then gets one real try, and a
# timeout on a title already known slow never counts toward the cooldown.
_TITLE_FILTER_SLOW_RETRY_SECONDS = 24 * 3600.0
_TITLE_FILTER_SLOW_TITLES_MAX = 1024
_RE = re._constants
_TITLE_FILTER_ANCHORS = frozenset({
    _RE.AT_BEGINNING, _RE.AT_BEGINNING_STRING, _RE.AT_END, _RE.AT_END_STRING,
    _RE.AT_BOUNDARY, _RE.AT_NON_BOUNDARY,
})
_TITLE_FILTER_CATEGORIES = {
    _RE.CATEGORY_DIGIT: lambda ch: ch.isdecimal(),
    _RE.CATEGORY_NOT_DIGIT: lambda ch: not ch.isdecimal(),
    _RE.CATEGORY_SPACE: lambda ch: ch.isspace(),
    _RE.CATEGORY_NOT_SPACE: lambda ch: not ch.isspace(),
    _RE.CATEGORY_WORD: lambda ch: ch.isalnum() or ch == "_",
    _RE.CATEGORY_NOT_WORD: lambda ch: not (ch.isalnum() or ch == "_"),
    _RE.CATEGORY_LINEBREAK: lambda ch: ch == "\n",
    _RE.CATEGORY_NOT_LINEBREAK: lambda ch: ch != "\n",
}


class TitleFilterError(ValueError):
    """A title pattern Python's re refuses; the text completes
    "The include title pattern ..."."""


class TitleFilterTimeout(Exception):
    """A backtracking pattern ran out of time on one title. The caller fails
    closed: the candidate is skipped, never queued."""


class _LinearUnsupported(Exception):
    """The pattern needs the backtracking evaluator."""


def _title_filter_worker(conn):
    """Child process: answer ``(pattern, title)`` with re.search, nothing else."""
    cache = {}
    try:
        conn.send(("ready", None))
    except (OSError, ValueError):
        return
    while True:
        try:
            pattern, title = conn.recv()
        except (EOFError, OSError):
            return
        try:
            compiled = cache.get(pattern)
            if compiled is None:
                if len(cache) > 64:
                    cache.clear()
                compiled = cache[pattern] = re.compile(pattern, re.IGNORECASE)
            reply = ("ok", compiled.search(title) is not None)
        except Exception as error:  # noqa: BLE001
            reply = ("error", str(error)[:200])
        try:
            conn.send(reply)
        except (OSError, ValueError):
            return


class _JobBasicLimits(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", ctypes.c_uint32),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", ctypes.c_uint32),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", ctypes.c_uint32),
        ("SchedulingClass", ctypes.c_uint32),
    ]


class _JobExtendedLimits(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobBasicLimits),
        ("IoInfo", ctypes.c_ulonglong * 6),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9
_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
_PROCESS_SET_QUOTA_AND_TERMINATE = 0x0100 | 0x0001
# Held open, never closed, for the life of this process. When the process
# ends, however it ends, Windows closes the last handle and kills every
# member: a worker caught in a runaway re.search can't outlive the app and
# keep AstraDownloader.exe locked against the self-update's os.replace.
_title_filter_job = None


def _tie_to_this_process(pid):
    """Put ``pid`` in a kill-on-close Job object owned by this process.

    Returns whether it worked. Windows only; elsewhere the worker is a
    daemon process and nothing more is done.
    """
    global _title_filter_job
    if os.name != "nt":
        return False
    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateJobObjectW.restype = ctypes.c_void_p
        kernel32.CreateJobObjectW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        kernel32.SetInformationJobObject.argtypes = [
            ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
        ]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
        kernel32.AssignProcessToJobObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        if _title_filter_job is None:
            job = kernel32.CreateJobObjectW(None, None)
            if not job:
                return False
            limits = _JobExtendedLimits()
            limits.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if not kernel32.SetInformationJobObject(
                job, _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                ctypes.byref(limits), ctypes.sizeof(limits),
            ):
                kernel32.CloseHandle(job)
                return False
            _title_filter_job = job
        process = kernel32.OpenProcess(_PROCESS_SET_QUOTA_AND_TERMINATE, False, int(pid))
        if not process:
            return False
        try:
            return bool(kernel32.AssignProcessToJobObject(_title_filter_job, process))
        finally:
            kernel32.CloseHandle(process)
    except (OSError, AttributeError, ValueError, TypeError):
        # reason: an untied worker still runs; it is only not killed with us
        return False


class _TitleFilterWorker:
    """One reusable worker process for the patterns the NFA can't run.

    A thread can't stop a runaway re.search, which holds the GIL for seconds
    at a time, so the match runs in a child process the caller can kill when
    the budget is spent. The next title starts a fresh one.
    """

    def __init__(self, clock=time.monotonic):
        self._lock = threading.Lock()
        self._process = None
        self._conn = None
        self._clock = clock
        # Timeouts in a row per pattern, and when titles may reach the worker
        # again per pattern (None for a worker that failed to start).
        self._strikes = {}
        self._cooling = {}
        # (pattern, title) that ran out of time -> when it gets a real try
        # again. Oldest first, so the oldest is dropped past the cap.
        self._slow = {}

    def search(self, pattern, title, budget):
        # Checked before the lock too, so a title that fails fast does so at
        # once even while another title holds the worker.
        self._refuse_fast(pattern, title)
        with self._lock:
            self._refuse_fast(pattern, title)
            conn = self._connection()
            if conn is None:
                self._cool_down(None)
                raise TitleFilterTimeout("the filter worker could not start")
            reply = None
            try:
                conn.send((pattern, title))
                if conn.poll(budget):
                    reply = conn.recv()
            except (EOFError, OSError, ValueError, TypeError):
                reply = None
            if reply is None:
                self._stop()
                key = (pattern, title)
                known = self._slow.pop(key, None) is not None
                self._slow[key] = self._clock() + _TITLE_FILTER_SLOW_RETRY_SECONDS
                if len(self._slow) > _TITLE_FILTER_SLOW_TITLES_MAX:
                    del self._slow[next(iter(self._slow))]
                if not known:
                    strikes = self._strikes.pop(pattern, 0) + 1
                    if strikes >= _TITLE_FILTER_STRIKES:
                        self._cool_down(pattern)
                    else:
                        self._strikes[pattern] = strikes
                raise TitleFilterTimeout("the filter ran out of time on this title")
            self._strikes.pop(pattern, None)
            self._slow.pop((pattern, title), None)
        kind, value = reply
        if kind != "ok":
            raise TitleFilterError(f"is not a valid regular expression: {value}")
        return bool(value)

    def _refuse_fast(self, pattern, title):
        now = self._clock()
        cooling = self._cooling
        for key in (None, pattern):
            until = cooling.get(key)
            if until is not None and now < until:
                raise TitleFilterTimeout("the filter is resting after repeated timeouts")
        retry = self._slow.get((pattern, title))
        if retry is not None and now < retry:
            raise TitleFilterTimeout("the filter ran out of time on this title before")

    def _cool_down(self, key):
        # Called under the lock. Rebuilt rather than edited, so a reader
        # outside the lock always sees a whole dict, and ended cooldowns
        # don't pile up.
        now = self._clock()
        cooling = {k: until for k, until in self._cooling.items() if until > now}
        cooling[key] = now + _TITLE_FILTER_COOLDOWN_SECONDS
        self._cooling = cooling

    def _connection(self):
        if self._process is not None and self._process.is_alive():
            return self._conn
        self._stop()
        import multiprocessing

        context = multiprocessing.get_context("spawn")
        parent, child = context.Pipe()
        process = context.Process(
            target=_title_filter_worker, args=(child,),
            name="astra-title-filter", daemon=True,
        )
        try:
            process.start()
        except Exception:  # noqa: BLE001
            # reason: search() turns a worker that can't start into filter-timeout
            parent.close()
            child.close()
            return None
        child.close()
        self._process, self._conn = process, parent
        _tie_to_this_process(process.pid)
        try:
            if parent.poll(_TITLE_FILTER_WORKER_START_SECONDS) and parent.recv()[0] == "ready":
                return parent
        except (EOFError, OSError, ValueError, TypeError, IndexError):
            # reason: a worker that died before saying ready is stopped below
            pass
        self._stop()
        return None

    def _stop(self):
        process, conn = self._process, self._conn
        self._process = self._conn = None
        if conn is not None:
            conn.close()
        if process is not None:
            if process.is_alive():
                process.kill()
            process.join(timeout=5)


_TITLE_FILTER_WORKER = _TitleFilterWorker()


class _BacktrackingTitleFilter:
    """A pattern only Python's re can run, evaluated off-thread with a budget."""

    __slots__ = ("pattern",)

    def __init__(self, pattern):
        self.pattern = pattern

    def search(self, text):
        return _TITLE_FILTER_WORKER.search(
            self.pattern, str(text or ""), TITLE_FILTER_TIME_BUDGET_SECONDS,
        )


def _title_char_forms(ch):
    # re.IGNORECASE compares simple case mappings, so a character matches
    # through itself or a one-character lower or upper form.
    forms = {ch}
    for form in (ch.lower(), ch.upper()):
        if len(form) == 1:
            forms.add(form)
    return forms


class _TitleFilterProgram:
    """The compiled program. ``search`` answers whether the pattern matches
    anywhere in the text, as ``re.search`` does, in linear time."""

    __slots__ = ("pattern", "_program", "_multiline", "_dotall")

    def __init__(self, pattern, program, flags):
        self.pattern = pattern
        self._program = program
        self._multiline = bool(flags & re.MULTILINE)
        self._dotall = bool(flags & re.DOTALL)

    def search(self, text):
        text = str(text or "")
        program = self._program
        threads, seen = [], set()
        for position in range(len(text) + 1):
            # Unanchored, like re.search: a fresh thread starts at every
            # position. Each instruction runs at most once per position.
            if self._follow(0, position, text, threads, seen):
                return True
            if position == len(text):
                return False
            char = text[position]
            forms = _title_char_forms(char)
            following, following_seen = [], set()
            for pc in threads:
                if self._consumes(program[pc], char, forms) and self._follow(
                    pc + 1, position + 1, text, following, following_seen,
                ):
                    return True
            threads, seen = following, following_seen
        return False

    def _follow(self, pc, position, text, out, seen):
        program = self._program
        stack = [pc]
        while stack:
            pc = stack.pop()
            if pc in seen:
                continue
            seen.add(pc)
            op = program[pc]
            kind = op[0]
            if kind == "match":
                return True
            if kind == "jmp":
                stack.append(op[1])
            elif kind == "split":
                stack.append(op[2])
                stack.append(op[1])
            elif kind == "at":
                if self._at(op[1], position, text):
                    stack.append(pc + 1)
            else:
                out.append(pc)
        return False

    def _consumes(self, op, char, forms):
        kind = op[0]
        if kind == "char":
            return not forms.isdisjoint(op[1])
        if kind == "notchar":
            return forms.isdisjoint(op[1])
        if kind == "any":
            return self._dotall or char != "\n"
        negate, chars, ranges, categories = op[1:]
        hit = (
            not forms.isdisjoint(chars)
            or any(low <= ord(form) <= high for form in forms for low, high in ranges)
            or any(test(char) for test in categories)
        )
        return hit != negate

    def _at(self, anchor, position, text):
        size = len(text)
        if anchor is _RE.AT_BEGINNING_STRING:
            return position == 0
        if anchor is _RE.AT_BEGINNING:
            return position == 0 or (self._multiline and text[position - 1] == "\n")
        if anchor is _RE.AT_END_STRING:
            return position == size
        if anchor is _RE.AT_END:
            return (
                position == size
                or (position == size - 1 and text[position] == "\n")
                or (self._multiline and position < size and text[position] == "\n")
            )

        def word(index):
            return 0 <= index < size and (text[index].isalnum() or text[index] == "_")

        boundary = word(position - 1) != word(position)
        if anchor is _RE.AT_BOUNDARY:
            return boundary
        # Python before 3.14 never matches \B in an empty string.
        return bool(size) and not boundary


def _title_filter_zero_width(items):
    """True when these parsed items can only ever match the empty string."""
    for op, av in items:
        if op is _RE.AT:
            continue
        if op is _RE.SUBPATTERN:
            _group, add_flags, del_flags, body = av
            if add_flags or del_flags or not _title_filter_zero_width(body):
                return False
        elif op is _RE.BRANCH:
            if not all(_title_filter_zero_width(branch) for branch in av[1]):
                return False
        elif op is _RE.MAX_REPEAT or op is _RE.MIN_REPEAT:
            # x{0} never runs its body, so it matches only the empty string
            # whatever the body is, and emits nothing.
            if av[1] != 0 and not _title_filter_zero_width(av[2]):
                return False
        else:
            return False
    return True


def _emit_title_filter(items, program, scale=1):
    """Append the program for ``items``. ``scale`` is how many copies of these
    items the enclosing repeats ask for in all, so the copy budget holds for
    the product across nesting levels and not only one level at a time."""
    for op, av in items:
        if len(program) > TITLE_FILTER_PROGRAM_LIMIT:
            raise _LinearUnsupported
        if op is _RE.LITERAL:
            program.append(("char", frozenset(_title_char_forms(chr(av)))))
        elif op is _RE.NOT_LITERAL:
            program.append(("notchar", frozenset(_title_char_forms(chr(av)))))
        elif op is _RE.ANY:
            program.append(("any",))
        elif op is _RE.IN:
            negate, chars, ranges, categories = False, set(), [], []
            for item, value in av:
                if item is _RE.NEGATE:
                    negate = True
                elif item is _RE.LITERAL:
                    chars |= _title_char_forms(chr(value))
                elif item is _RE.RANGE:
                    ranges.append(value)
                elif item is _RE.CATEGORY and value in _TITLE_FILTER_CATEGORIES:
                    categories.append(_TITLE_FILTER_CATEGORIES[value])
                else:
                    raise _LinearUnsupported
            program.append(
                ("set", negate, frozenset(chars), tuple(ranges), tuple(categories))
            )
        elif op is _RE.AT and av in _TITLE_FILTER_ANCHORS:
            program.append(("at", av))
        elif op is _RE.SUBPATTERN:
            _group, add_flags, del_flags, body = av
            if add_flags or del_flags:
                raise _LinearUnsupported
            _emit_title_filter(body, program, scale)
        elif op is _RE.BRANCH:
            alternatives = av[1]
            exits = []
            for index, alternative in enumerate(alternatives):
                if index == len(alternatives) - 1:
                    _emit_title_filter(alternative, program, scale)
                    break
                split = len(program)
                program.append(None)
                _emit_title_filter(alternative, program, scale)
                exits.append(len(program))
                program.append(None)
                program[split] = ("split", split + 1, len(program))
            for position in exits:
                program[position] = ("jmp", len(program))
        elif op is _RE.MAX_REPEAT or op is _RE.MIN_REPEAT:
            # Greedy and lazy match the same titles; only the span differs,
            # and a filter asks only whether there is a match.
            low, high, body = av
            if high == 0:
                # x{0} matches the empty string and never runs its body.
                # Counted as a full body, (?:(?:(?:a{0}){256}){256}){256}
                # walked 16 million empty copies (10 s) and one more level
                # never finished.
                continue
            if _title_filter_zero_width(body):
                # A body that can only match empty text passes or fails the
                # same way on every pass at one position, so zero passes
                # (always true) or one pass says everything. Expanding
                # (?:){4294967294} copy by copy never finished.
                if low:
                    _emit_title_filter(body, program, scale)
                continue
            # Counted before expanding, and multiplied through every
            # enclosing repeat: each copy of a body that isn't zero-width
            # adds at least one instruction, so a product over the limit
            # would overflow the program anyway, only much later. Siblings
            # don't multiply each other, so a{200}b{2} still fits.
            inner = scale * (low + (1 if high == _RE.MAXREPEAT else high - low))
            if inner > TITLE_FILTER_PROGRAM_LIMIT:
                raise _LinearUnsupported
            for _copy in range(low):
                _emit_title_filter(body, program, inner)
            if high == _RE.MAXREPEAT:
                loop = len(program)
                program.append(None)
                _emit_title_filter(body, program, inner)
                program.append(("jmp", loop))
                program[loop] = ("split", loop + 1, len(program))
            else:
                for _copy in range(high - low):
                    split = len(program)
                    program.append(None)
                    _emit_title_filter(body, program, inner)
                    program[split] = ("split", split + 1, len(program))
        else:
            # Backreferences, lookarounds, possessive and atomic groups.
            raise _LinearUnsupported
    if len(program) > TITLE_FILTER_PROGRAM_LIMIT:
        raise _LinearUnsupported


def compile_title_filter(pattern):
    """Compile a case-insensitive title pattern, or raise TitleFilterError.

    Accepts exactly what ``re.compile(pattern, re.IGNORECASE)`` accepts. The
    result's ``search(title)`` returns a bool, or raises TitleFilterTimeout
    for a backtracking pattern that ran out of time on that title.
    """
    text = str(pattern or "")
    try:
        re.compile(text, re.IGNORECASE)
        parsed = re._parser.parse(text, re.IGNORECASE)
    except (re.error, OverflowError, RecursionError) as error:
        raise TitleFilterError(f"is not a valid regular expression: {error}") from None
    flags = parsed.state.flags
    try:
        if flags & re.ASCII:
            raise _LinearUnsupported
        program = []
        _emit_title_filter(parsed, program)
    except _LinearUnsupported:
        return _BacktrackingTitleFilter(text)
    program.append(("match",))
    return _TitleFilterProgram(text, tuple(program), flags)


def sanitize_subscription_filters(raw):
    """Return ``(filters, error)`` for a subscription's title and date filters.

    Patterns are Python regular expressions matched case-insensitively
    anywhere in the title, stored exactly as typed. ``uploadedAfter`` accepts YYYY-MM-DD or YYYYMMDD,
    means "on or after" (yt-dlp's --dateafter reads the same way) and is
    stored as YYYYMMDD. Empty means no filter. An invalid value is an error,
    not a silent blank, because a dropped include filter would queue the
    whole channel.
    """
    raw = raw if isinstance(raw, dict) else {}
    filters = {}
    for key, label in _SUBSCRIPTION_FILTER_LABELS.items():
        value = raw.get(key)
        # Stripped only to tell a blank one apart: " live " and "live"
        # match different titles.
        pattern = "" if value is None else str(value)
        if not pattern.strip():
            pattern = ""
        if len(pattern) > SUBSCRIPTION_FILTER_REGEX_MAX:
            return None, (
                f"The {label} title pattern is too long. Keep it under "
                f"{SUBSCRIPTION_FILTER_REGEX_MAX} characters."
            )
        if pattern:
            try:
                compile_title_filter(pattern)
            except TitleFilterError as error:
                return None, f"The {label} title pattern {error}."
        filters[key] = pattern
    value = raw.get("uploadedAfter")
    text = "" if value is None else str(value).strip()
    if text:
        digits = text.replace("-", "")
        valid = bool(re.fullmatch(r"\d{8}", digits)) and (
            len(text) == 8 or re.fullmatch(r"\d{4}-\d{2}-\d{2}", text)
        )
        if valid:
            try:
                _calendar_date(int(digits[:4]), int(digits[4:6]), int(digits[6:]))
            except ValueError:
                valid = False
        if not valid:
            return None, "Use a date such as 2026-01-31 for uploaded after."
        text = digits
    filters["uploadedAfter"] = text
    return filters, None


def normalize_site_profile_domain(value):
    """Return a safe hostname root for a named site profile.

    Profiles only select settings for a URL that is already accepted by the
    public-media policy. Keeping the field to a hostname root prevents a
    profile from smuggling a path or credentials into matching logic and
    makes subdomain matching deterministic.
    """
    raw = clean_text(value, "", _SITE_PROFILE_DOMAIN_MAX)
    if not raw:
        return ""
    try:
        if "://" in raw:
            parsed = urlparse(raw)
            if parsed.scheme.lower() not in {"http", "https"}:
                return ""
            if parsed.username or parsed.password or parsed.query or parsed.fragment:
                return ""
            if parsed.path not in {"", "/"}:
                return ""
            host = parsed.hostname or ""
        else:
            if any(character in raw for character in "/?#@"):
                return ""
            host = raw
        host = host.strip().strip(".").lower()
    except (TypeError, ValueError):
        return ""
    if host.startswith("www."):
        host = host[4:]
    if not host or len(host) > _SITE_PROFILE_DOMAIN_MAX:
        return ""
    labels = host.split(".")
    if len(labels) < 2 or any(
        not label or len(label) > 63
        or not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
        for label in labels
    ):
        return ""
    if len(labels[-1]) < 2:
        return ""
    return host


def _site_profile_value(item, key, default=None):
    wanted = key.casefold()
    for candidate, value in item.items():
        if str(candidate).casefold() == wanted:
            return value
    return default


def _site_profile_choice(item, key, allowed, index):
    raw = _site_profile_value(item, key, "")
    cleaned = clean_text(raw, "", 32).lower()
    if cleaned not in allowed and cleaned:
        return None, f"Site profile {index} has an invalid {key}."
    return cleaned, None


def _site_profile_int(item, key, maximum, index):
    raw = _site_profile_value(item, key, 0)
    if raw in (None, ""):
        return 0, None
    try:
        parsed = int(raw)
    except (TypeError, ValueError, OverflowError):
        return None, f"Site profile {index} has an invalid {key}."
    return max(0, min(maximum, parsed)), None


def normalize_site_profile_folder(value, download_root=None):
    """Return a profile DownloadFolder relative to the download root.

    "" means the profile names no folder and None means the value is not
    allowed. A profile folder always sits inside the configured download root,
    the bound every other output path in the app has, so it is stored
    relative to it. An absolute path is accepted only when ``download_root``
    is known and the path resolves inside it, and is stored relative; that
    resolve is also what refuses a junction or symlink pointing back out.
    """
    raw = clean_text(value, "", 4096).strip()
    if not raw:
        return ""
    text = raw.replace("\\", "/")
    if text.startswith("/") or re.match(r"^[A-Za-z]:", text):
        if not download_root:
            return None
        try:
            root = Path(download_root).expanduser().resolve()
            candidate = Path(raw).expanduser()
            if not candidate.is_absolute():
                return None
            text = candidate.resolve().relative_to(root).as_posix()
        except (OSError, RuntimeError, ValueError):
            return None
    parts = [part for part in text.split("/") if part]
    if not parts:
        return None
    for part in parts:
        if (
            part in (".", "..")
            or len(part) > _SITE_PROFILE_FOLDER_PART_MAX
            or re.search(r'[<>:"|?*\x00-\x1f]', part)
            or part != part.rstrip(" .")
            or _windows_reserved_output_component(part)
        ):
            return None
    folder = "/".join(parts)
    if len(folder) > _SITE_PROFILE_FOLDER_MAX:
        return None
    return folder


def check_site_profile_folder(download_root, folder, output_template=""):
    """Run the download root's preflight on a profile folder; "" when it passes.

    The folder must resolve inside the root (so a junction cannot carry the
    downloads elsewhere), exist or be creatable, accept a write, have the
    reserve every download keeps free, and leave room under the Windows path
    limit for the file names the output template renders.
    """
    try:
        root = Path(download_root).expanduser().resolve()
    except (OSError, RuntimeError):
        return "the download folder could not be resolved."
    resolved, error = normalize_output_dir(
        str(root / folder), str(root), allowed_roots=[root],
    )
    if error:
        return error
    probe = Path(resolved) / f".astra-write-probe-{os.getpid()}"
    try:
        with open(probe, "wb"):
            pass
    except OSError:
        return "that folder does not accept new files."
    finally:
        try:
            probe.unlink()
        except OSError:
            # reason: the probe file never existed, or something else removed it
            pass
    try:
        free = int(shutil.disk_usage(resolved).free)
    except (OSError, ValueError):
        return "the free space on that drive could not be read."
    if free < _SITE_PROFILE_FOLDER_MIN_FREE_BYTES:
        return "that drive has less than 32 MB free."
    report = output_template_preview(output_template or "", resolved)
    if report.get("valid") and report.get("too_long"):
        return "file names in that folder would pass the Windows path limit."
    return ""


def validate_site_profiles(value, download_root=None, output_template="", preflight=True):
    """Validate and normalize the editable named-profile document.

    The GUI uses the error text to keep malformed JSON or a bad profile from
    being silently discarded. The config loader calls ``normalize_site_profiles``
    below, which fails closed for hand-edited or legacy state files. Given a
    ``download_root`` (the Settings save does), each DownloadFolder also runs
    the same filesystem preflight the root itself gets, which creates the
    folder; ``preflight=False`` skips that and touches nothing on disk.
    """
    if value in (None, ""):
        raw_profiles = []
    elif isinstance(value, str):
        text = value.strip()
        if len(text.encode("utf-8", errors="replace")) > 64 * 1024:
            return None, "Site profiles are too large. Keep them under 64 KB."
        try:
            raw_profiles = json.loads(text) if text else []
        except (TypeError, ValueError):
            return None, "Site profiles must be valid JSON."
    else:
        raw_profiles = value
    if not isinstance(raw_profiles, list):
        return None, "Site profiles must be a JSON array."
    if len(raw_profiles) > _SITE_PROFILE_MAX:
        return None, f"Use at most {_SITE_PROFILE_MAX} site profiles."

    profiles = []
    names = set()
    for index, item in enumerate(raw_profiles, 1):
        if not isinstance(item, dict):
            return None, f"Site profile {index} must be a JSON object."
        name = clean_text(_site_profile_value(item, "Name"), "", _SITE_PROFILE_NAME_MAX)
        domain = normalize_site_profile_domain(_site_profile_value(item, "Domain"))
        if not name:
            return None, f"Site profile {index} needs a name."
        if not domain:
            return None, f"Site profile {index} needs a valid domain such as youtube.com."
        if name.casefold() in names:
            return None, f"Site profile names must be unique: {name}."
        names.add(name.casefold())
        entry = {"Name": name, "Domain": domain}

        for key, allowed in (
            ("DownloadType", _SITE_PROFILE_DOWNLOAD_TYPES),
            ("VideoFormat", _SITE_PROFILE_VIDEO_FORMATS),
            ("AudioFormat", _SITE_PROFILE_AUDIO_FORMATS),
            ("Quality", _SITE_PROFILE_QUALITY),
        ):
            normalized, error = _site_profile_choice(item, key, allowed, index)
            if error:
                return None, error
            if normalized:
                entry[key] = normalized
        audio_language, language_error = normalize_audio_language(
            _site_profile_value(item, "AudioLanguage", "") or ""
        )
        if language_error:
            return None, f"Site profile {index} has an invalid AudioLanguage."
        if audio_language:
            entry["AudioLanguage"] = audio_language

        for key, normalizer in (
            ("ImpersonateTarget", normalize_impersonate_target),
            ("Proxy", normalize_proxy),
            ("RateLimit", normalize_rate_limit),
            ("ThrottledRate", normalize_rate_limit),
            ("ForceIPVersion", normalize_force_ip_version),
            ("SourceAddress", normalize_source_address),
            ("Xff", normalize_xff),
            ("GeoVerificationProxy", normalize_proxy),
        ):
            raw = _site_profile_value(item, key, "")
            normalized = normalizer(raw)
            if clean_text(raw, "", 512) and not normalized:
                return None, f"Site profile {index} has an invalid {key}."
            if normalized:
                entry[key] = normalized

        for key, maximum in (
            ("SocketTimeoutSeconds", 300),
            ("ExtractorRetries", 20),
            ("SleepIntervalSeconds", 600),
            ("MaxSleepIntervalSeconds", 600),
            ("PacingJitterPercent", 100),
            ("SleepRequestsSeconds", 60),
        ):
            normalized, error = _site_profile_int(item, key, maximum, index)
            if error:
                return None, error
            if normalized:
                entry[key] = normalized
        if (
            entry.get("MaxSleepIntervalSeconds", 0)
            and entry.get("MaxSleepIntervalSeconds", 0)
            < entry.get("SleepIntervalSeconds", 0)
        ):
            entry["MaxSleepIntervalSeconds"] = entry["SleepIntervalSeconds"]

        folder = normalize_site_profile_folder(
            _site_profile_value(item, "DownloadFolder", ""), download_root,
        )
        if folder is None:
            return None, (
                f"Site profile {index} has an invalid DownloadFolder. Use a "
                "folder inside the download folder, such as Music/YouTube."
            )
        if folder:
            entry["DownloadFolder"] = folder
        cap, error = _site_profile_int(
            item, "MaxConcurrent", _SITE_PROFILE_CONCURRENCY_MAX, index,
        )
        if error:
            return None, error
        if cap:
            entry["MaxConcurrent"] = cap
        profiles.append(entry)
    if download_root and preflight:
        for index, entry in enumerate(profiles, 1):
            if not entry.get("DownloadFolder"):
                continue
            problem = check_site_profile_folder(
                download_root, entry["DownloadFolder"], output_template,
            )
            if problem:
                return None, (
                    f"Site profile {index} cannot use DownloadFolder "
                    f"{entry['DownloadFolder']}: {problem}"
                )
    return profiles, None


def merge_imported_site_profiles(imported, current):
    """Apply a bundle's portable profiles over this machine's own.

    A profile with the same name keeps this machine's network identity
    fields, which the bundle never carries. Profiles the bundle does not
    name are kept rather than deleted. The result can pass the profile
    limit; the caller refuses that rather than dropping profiles.
    """
    local = {}
    for profile in normalize_site_profiles(current):
        local[profile["Name"].casefold()] = profile
    merged = []
    seen = set()
    for profile in imported or ():
        key = profile["Name"].casefold()
        seen.add(key)
        entry = {
            name: value for name, value in profile.items()
            if name not in SITE_PROFILE_MACHINE_KEYS
        }
        for name in SITE_PROFILE_MACHINE_KEYS:
            if name in local.get(key, {}):
                entry[name] = local[key][name]
        merged.append(entry)
    merged.extend(profile for key, profile in local.items() if key not in seen)
    return merged


def normalize_site_profiles(value):
    """Fail closed when loading named profiles from local or imported state."""
    profiles, _error = validate_site_profiles(value)
    return profiles if profiles is not None else []


# The managed binaries a user can freeze. config.py owns the schema — which
# names exist and what a version may look like — and health.py owns the
# security floors that decide whether a given version may be pinned at all. A
# test keeps the two name lists identical.
MANAGED_BINARY_PIN_NAMES = ("yt-dlp", "ffmpeg", "deno", "quickjs", "whisper")
# yt-dlp ships `2026.08.19`, FFmpeg `8.1.2` and snapshots `N-125875-g0a1b2c3`,
# Deno `2.8.1`. One shape covers all of them and admits no path, flag or
# argument, because this value reaches an argv.
_MANAGED_BINARY_PIN_RE = re.compile(r"^[0-9A-Za-z][0-9A-Za-z.+_-]{0,63}$")


def normalize_managed_binary_pins(value):
    """Keep only well-shaped pins for binaries this app actually manages."""
    pins = {}
    if not isinstance(value, dict):
        return pins
    for name in MANAGED_BINARY_PIN_NAMES:
        version = clean_text(value.get(name), "", 64)
        if version and _MANAGED_BINARY_PIN_RE.fullmatch(version):
            pins[name] = version
    return pins


def normalize_sublangs(value):
    cleaned = clean_text(value, "en", 80)
    cleaned = re.sub(r"[^a-zA-Z0-9,_\-]", "", cleaned)
    parts = []
    for part in cleaned.split(","):
        part = part.strip()
        if not part or part.lstrip("-").casefold() == "live_chat":
            continue
        parts.append(part)
    if any(part.casefold() == "all" for part in parts):
        return "all,-live_chat"
    return ",".join(parts) or "en"


# Which subtitle tracks to ask for.
#
# Measured against the installed yt-dlp on 2026-08-06 with a fixture carrying
# a manual EN track, an auto EN track and an auto ES track: passing
# --write-subs and --write-auto-subs together does NOT fetch both English
# tracks. yt-dlp merges them per language and the manual one wins, so "both"
# already means prefer-manual-else-auto. What was missing is the ability to
# ask for one kind only — a viewer who wants nothing but human-written
# captions, or one who specifically wants the machine transcript.
SUBTITLE_MODES = ("prefer-manual", "manual", "auto")
# The Whisper models Settings offers. The composition root pins each one by
# repository revision, file name and SHA-256 in WHISPER_MODELS.
TRANSCRIPTION_MODEL_CHOICES = ("tiny", "base")

# --convert-subs targets. Empty leaves the site's own format alone.
SUBTITLE_FORMATS = ("", "srt", "vtt", "ass", "lrc")


def normalize_subtitle_mode(value):
    cleaned = clean_text(value, "", 20).lower()
    return cleaned if cleaned in SUBTITLE_MODES else "prefer-manual"


def normalize_subtitle_format(value):
    cleaned = clean_text(value, "", 8).lower()
    return cleaned if cleaned in SUBTITLE_FORMATS else ""


def normalize_subtitle_sleep(value):
    """Return a finite yt-dlp subtitle-request delay between 0 and 60 seconds."""
    if isinstance(value, bool):
        return 0.0
    try:
        seconds = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    if not math.isfinite(seconds) or seconds < 0:
        return 0.0
    return round(min(seconds, 60.0), 2)


# yt-dlp's SponsorBlock category names. An unknown name is dropped rather than
# passed through: these reach a subprocess argument.
SPONSORBLOCK_CATEGORIES = (
    "sponsor", "intro", "outro", "selfpromo", "preview", "filler",
    "interaction", "music_offtopic", "hook", "poi_highlight", "chapter",
)
# The saved value for "act on no category", since "" already means every one.
SPONSORBLOCK_NO_CATEGORIES = "none"


def normalize_sponsorblock_categories(value):
    """Return a comma-joined subset of the known SponsorBlock categories.

    An empty result means "all", which is what the app used to send
    unconditionally — enabling SponsorBlock to skip sponsors also removed
    intros, outros and self-promo with no way to say otherwise. Only nothing
    at all, or the word "all", means that: a list that names categories but
    none this app knows (a typo, a name from a newer yt-dlp) falls back to the
    default ones, never to every category.
    """
    if isinstance(value, (list, tuple, set)):
        raw = ",".join(str(item) for item in value)
    else:
        raw = clean_text(value, "", 240)
    if raw.strip().lower() == "all":
        return ""
    # Every box unticked. Saving "" for that turned it into every category.
    if raw.strip().lower() == SPONSORBLOCK_NO_CATEGORIES:
        return SPONSORBLOCK_NO_CATEGORIES
    known = []
    for name in raw.split(","):
        name = re.sub(r"[^a-z_]", "", name.strip().lower())
        if name in SPONSORBLOCK_CATEGORIES and name not in known:
            known.append(name)
    if not known and raw.strip(" ,"):
        return DEFAULT_CONFIG["SponsorBlockCategories"]
    return ",".join(known)


# Every allowlisted field is in exactly one of these two sets, and the split
# is what keeps a rendered path bounded: a long-text field is rewritten to a
# byte-bounded expansion that shares _OUTPUT_TEXT_BUDGET, and a short field
# expands to an id, number, date or fixed name that cannot grow with the
# uploader's text.
#
# Free-text fields whose expansion is attacker/uploader controlled in length.
_LONG_TEXT_OUTPUT_FIELDS = frozenset({
    "title", "uploader", "uploader_id", "channel", "channel_id",
    "playlist_title", "playlist",
    # Music library naming.
    "artist", "album", "album_artist", "track", "genre",
    # Series naming.
    "series", "season", "episode",
})
_SHORT_OUTPUT_FIELDS = frozenset({
    "id", "ext", "upload_date", "release_date", "playlist_index",
    "resolution", "height", "width", "fps", "format_id", "autonumber", "epoch",
    "duration_string", "season_number", "episode_number", "view_count",
    "like_count", "track_number", "disc_number", "release_year",
    # The extractor's own short name ("youtube", "soundcloud"), never page text.
    "extractor",
})
# Fields whose value can be a lone digit: a short playlist's index, a first
# season, a video with under ten views, a five second duration, a site with
# small numeric ids. "LPT%(playlist_index)s" names a folder LPT1 on them.
_DIGIT_OUTPUT_FIELDS = frozenset({
    "playlist_index", "autonumber", "season_number", "episode_number",
    "track_number", "disc_number", "view_count", "like_count", "fps",
    "height", "width", "duration_string", "id", "format_id",
})
_SAFE_OUTPUT_FIELDS = _LONG_TEXT_OUTPUT_FIELDS | _SHORT_OUTPUT_FIELDS
_OUTPUT_FIELD_RE = re.compile(r"%\((\w+)")
# yt-dlp writes the text after "|" verbatim when the field is missing, in
# place of its "NA" placeholder, and ignores the token's width and precision
# when it does. One fallback per token, and only text yt-dlp's filename
# sanitizer leaves alone: it starts with a letter or digit, ends with one (or
# "]"), and has no separator, percent, parenthesis, "|", "," or "&". Those
# last three are yt-dlp's own default, alternate and replacement syntax.
_OUTPUT_FALLBACK_MAX_CHARS = 40
_OUTPUT_FALLBACK_PATTERN = (
    r"[A-Za-z0-9](?:[A-Za-z0-9 ._\-\[\]]{0,%d}[A-Za-z0-9\]])?"
    % (_OUTPUT_FALLBACK_MAX_CHARS - 2)
)
_OUTPUT_TOKEN_RE = re.compile(
    r"%\((\w+)(?:\|(" + _OUTPUT_FALLBACK_PATTERN + r"))?\)"
    r"(0?\d+)?(?:\.(\d+))?([sdBjlqDSU])"
)
# Total bytes the free-text parts of a rendered template may consume. Windows
# MAX_PATH is 260, so a template must leave room for the download root, the
# separators, and the extension.
_OUTPUT_TEXT_BUDGET = 200
_OUTPUT_TEXT_FLOOR = 40


# Windows caps a path component at 255, and the free-text budget below is
# stated in bytes because that is what yt-dlp's `B` conversion counts. A
# four-byte emoji therefore fills a component three times faster than the
# character count suggests, which is why a character-based bound is not a
# bound at all for the titles this program actually sees.
_WINDOWS_MAX_COMPONENT_BYTES = 255


def truncate_utf8_bytes(value, limit):
    """Cut a string to at most ``limit`` UTF-8 bytes without splitting a rune.

    Mirrors yt-dlp's `B` conversion. Doing this by character count instead is
    the bug: `"🎬" * 60` is 60 characters and 240 bytes.
    """
    text_value = str(value or "")
    limit = max(0, int(limit))
    encoded = text_value.encode("utf-8")
    if len(encoded) <= limit:
        return text_value
    return encoded[:limit].decode("utf-8", "ignore")


def bound_output_template_fields(template):
    """Cap every free-text expansion in an already-validated template.

    The built-in templates bound their fields (`%(title).200B`); a custom
    `%(uploader)s/%(title)s.%(ext)s` did not, so a 200+ character title under a
    deep DownloadPath rendered past MAX_PATH and failed with an opaque file
    error. Unbounded text fields gain a byte bound and over-generous explicit
    bounds are clamped, with the budget split across the fields the template
    actually uses. Idempotent: re-normalizing a saved template is a no-op.
    """
    # `%%` is a literal percent, so `%%(title)s` is literal text and must not
    # be rewritten. Split it out and rewrite only real expansion segments.
    segments = template.split("%%")
    tokens = [
        match
        for segment in segments
        for match in _OUTPUT_TOKEN_RE.finditer(segment)
        if match.group(1) in _LONG_TEXT_OUTPUT_FIELDS
    ]
    if not tokens:
        return template
    budget = max(_OUTPUT_TEXT_FLOOR, _OUTPUT_TEXT_BUDGET // len(tokens))

    def rewrite(match):
        field, fallback, pad, precision, conversion = match.groups()
        if field not in _LONG_TEXT_OUTPUT_FIELDS or conversion not in ("s", "B"):
            return match.group(0)
        limit = min(int(precision), budget) if precision else budget
        # Every free-text field becomes byte-bounded, including one the user
        # gave an explicit `.Ns`. A character precision is not a bound on a
        # title made of emoji, and the budget this splits is counted in bytes.
        # A fallback needs no share of it: it is capped at
        # _OUTPUT_FALLBACK_MAX_CHARS, which is no more than the floor.
        key = field if fallback is None else f"{field}|{fallback}"
        return f"%({key}){pad or ''}.{limit}B"

    return "%%".join(_OUTPUT_TOKEN_RE.sub(rewrite, segment) for segment in segments)


def _percent_inside_output_token(template):
    """True when a "%" sits between a token's "%(" and its closing ")".

    Scans the way yt-dlp does: "%%" is an escaped percent, so the "%(" in
    "%%(title)s" opens nothing.
    """
    index = 0
    while index < len(template):
        if template.startswith("%%", index):
            index += 2
        elif template.startswith("%(", index):
            close = template.find(")", index + 2)
            if close < 0:
                return False  # unclosed; the printf check refuses it
            if "%" in template[index + 2:close]:
                return True
            index = close + 1
        else:
            index += 1
    return False


def _output_token_renders(match):
    """The two things one token can write, as far as reserved names go: a
    stand-in for a present value and the fallback (or "NA") for a missing
    one, which yt-dlp writes without the token's width or precision."""
    field, fallback, pad, precision, conversion = match.groups()
    # No reserved name contains "_". A field that can hold a lone digit is a
    # digit, shaped by the token the way yt-dlp shapes it.
    value = "1" if field in _DIGIT_OUTPUT_FIELDS else "_"
    if conversion == "s" and not pad and not precision:
        value = value.rjust(_OUTPUT_TEMPLATE_STRING_WIDTHS.get(field, 1), "0")
    if precision:
        value = (
            value.rjust(int(precision), "0") if conversion == "d"
            else value[:int(precision)]
        )
    if pad:
        value = value.rjust(int(pad), "0" if pad.startswith("0") else " ")
    return (value, "NA" if fallback is None else fallback)


def _reserved_name_state(text):
    """The start of a path component cut down to what decides whether more
    text can still make it a reserved name, or None when nothing can."""
    head, dot, rest = text.upper().partition(".")
    stem = head.rstrip(" ")
    spaced = stem + (" " if stem != head else "")
    if dot:
        if stem not in _WINDOWS_RESERVED_NAMES:
            return None
        # The stem is settled. What follows only matters while it's all dots
        # and spaces, which the trailing strip removes.
        return spaced + "." + ("X" if rest.strip(" .") else "")
    if not any(name.startswith(stem) for name in _WINDOWS_RESERVED_NAMES):
        return None
    return spaced


def _output_template_forms_reserved_name(segments):
    """True when any mix of present and missing fields renders a component
    of the template (already split on %%) as a name Windows reserves.

    Every mix is tried, but only the renderings that can still become a
    reserved name are carried forward, so the work stays small however many
    tokens a component has.
    """
    pieces = []
    for index, segment in enumerate(segments):
        if index:
            pieces.append(("%",))
        position = 0
        for match in _OUTPUT_TOKEN_RE.finditer(segment):
            pieces.append((segment[position:match.start()],))
            pieces.append(_output_token_renders(match))
            position = match.end()
        pieces.append((segment[position:],))
    # None stands for a component that can no longer be reserved; a "/" in
    # a later literal still starts a fresh one. Tokens never contain "/".
    states = {""}
    for piece in pieces:
        following = set()
        for state in states:
            for text in piece:
                parts = text.split("/")
                current = None if state is None else _reserved_name_state(state + parts[0])
                if len(parts) > 1:
                    if current is not None and _windows_reserved_output_component(current):
                        return True
                    if any(_windows_reserved_output_component(part) for part in parts[1:-1]):
                        return True
                    current = _reserved_name_state(parts[-1])
                following.add(current)
        states = following
    return any(
        state is not None and _windows_reserved_output_component(state) for state in states
    )


def normalize_output_template(value):
    """Return a safe yt-dlp output template (relative to the download root) or
    "" when empty/invalid. Rejects absolute paths, `..` traversal, unsafe
    characters, and any field outside the allowlist; requires `%(ext)s` so the
    extension is always preserved. This keeps a user-supplied template from
    driving the output path with arbitrary fields (CVE-2024-38519 posture).
    A token may carry one literal fallback, `%(album|Singles)s`, which yt-dlp
    writes instead of "NA" when the field is missing."""
    tpl = clean_text(value, "", 300).strip()
    if not tpl:
        return ""
    norm = tpl.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or ".." in norm.split("/"):
        return ""
    if not re.fullmatch(r"[A-Za-z0-9 %()._\-/\[\]$|]+", norm):
        return ""
    if "%(ext)s" not in norm:
        return ""
    fields = _OUTPUT_FIELD_RE.findall(norm)
    if not fields or any(f not in _SAFE_OUTPUT_FIELDS for f in fields):
        return ""
    # Checked on the raw text, before %% is stripped below: yt-dlp reads
    # "%(title|x%%)s" as one token, and so would the check after stripping,
    # but bound_output_template_fields splits on %% and would never see it,
    # leaving the title unbounded.
    if _percent_inside_output_token(norm):
        return ""
    # Printf-syntax check: after removing literal %% and every well-formed
    # %(field[|fallback])[pad][.prec]conv token, no stray % may remain. Without
    # this an unclosed "%(title" or a lone "50%" passed the charset/field
    # checks and then failed EVERY download at yt-dlp startup with an opaque
    # "Invalid output template" error. A fallback the token pattern refuses
    # (a separator, a second "|", a stray percent) leaves its "%" behind too.
    # Tokens are matched between the %% escapes, never across them: deleting
    # %% first glued "%(title)%%s" into a valid-looking "%(title)s", which
    # yt-dlp then rejected on every download.
    segments = norm.split("%%")
    stripped = "".join(_OUTPUT_TOKEN_RE.sub("", segment) for segment in segments)
    if "%" in stripped:
        return ""
    # "|" only means something inside a token. Outside one it is a literal
    # Windows cannot store in a file name.
    if "|" in stripped:
        return ""
    # A fallback is a path component when its field is missing, so it gets
    # the same traversal rule as the template itself.
    for segment in segments:
        for match in _OUTPUT_TOKEN_RE.finditer(segment):
            if ".." in (match.group(2) or ""):
                return ""
    # No component may render as a name Windows reserves (CON, NUL, COM1):
    # Explorer can't open or delete a folder called that. Literal parts,
    # fallbacks glued to them ("%(playlist_title|CO)sN") and fields that can
    # be a lone digit ("LPT%(playlist_index)s" on a short playlist) all
    # count, in any mix of present and missing fields.
    if _output_template_forms_reserved_name(segments):
        return ""
    return bound_output_template_fields(norm)


def parse_wininet_proxy_server(raw, *, scheme="http"):
    """Turn a WinINET ``ProxyServer`` value into one yt-dlp ``--proxy`` URL.

    WinINET stores either a bare ``host:port`` that applies to every protocol,
    or a per-protocol list like ``http=proxy:8080;https=proxy:8443;ftp=…``.
    yt-dlp takes a single proxy, so the per-protocol form is resolved by
    preference (https, then http, then socks) rather than by taking whichever
    entry happened to be first.

    Returns "" for anything that does not normalize to a proxy this app would
    have accepted had the user typed it, so a malformed registry value cannot
    reach the subprocess boundary.
    """
    text = clean_text(raw, "", 512).strip()
    if not text:
        return ""
    entries = {}
    bare = ""
    for chunk in text.split(";"):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" in chunk:
            protocol, _, value = chunk.partition("=")
            entries[protocol.strip().lower()] = value.strip()
        elif not bare:
            bare = chunk
    candidate = ""
    for protocol in ("https", "http", "socks"):
        if entries.get(protocol):
            candidate = entries[protocol]
            if protocol == "socks" and "://" not in candidate:
                candidate = f"socks5://{candidate}"
            break
    if not candidate:
        candidate = bare
    if not candidate:
        return ""
    if "://" not in candidate:
        # A proxy is host[:port]. `ProxyServer` read back as a REG_DWORD gives
        # a bare integer, which would otherwise become the hostname
        # `http://12345` and be accepted by normalize_proxy.
        host = candidate.split("/", 1)[0]
        if ":" not in host and "." not in host and host.lower() != "localhost":
            return ""
        candidate = f"{scheme}://{candidate}"
    return normalize_proxy(candidate)


def resolve_effective_proxy(config_get, detected=""):
    """Return the proxy a download should use.

    An explicitly typed proxy always wins: turning the system option on must
    never silently override a value the user entered. The detected proxy is
    only consulted when the option is on and no explicit proxy is set.
    """
    explicit = str(config_get("Proxy", "") or "").strip()
    if explicit:
        return explicit
    if not coerce_bool(config_get("UseSystemProxy", False), False):
        return ""
    return str(detected or "").strip()


MAX_OUTPUT_NAME_LENGTH = 180


def normalize_output_name(value):
    """Return a safe single-file output stem, or "" when empty/invalid.

    This is a *name*, never a template and never a path: the whole point is
    that a user can say "call this file X" for one download without learning
    yt-dlp's template language. So every path-ish construct is rejected rather
    than sanitized, because silently rewriting `../../evil` into `evil` teaches
    the caller that traversal was accepted.

    Open Video Downloader shipped a path-traversal fix in v3.1.2 for exactly
    this feature. A title is attacker-influenced whenever the name is derived
    from remote metadata or posted through the loopback API, so the rules here
    are deliberately stricter than the Windows filesystem requires: no
    separators, no drive letters, no `..`, no yt-dlp field syntax (a `%` would
    make the stem a template again), no control characters, and no Windows
    reserved device name. `_run_download` additionally proves the resolved
    path stays inside the output directory before it is used.
    """
    # Checked before clean_text, which strips control characters: a name
    # carrying one was built by something other than a person typing, and
    # quietly deleting the byte would hand that caller a usable name back.
    if re.search(r"[\x00-\x1f]", str(value or "")):
        return ""
    name = clean_text(value, "", MAX_OUTPUT_NAME_LENGTH).strip()
    if not name:
        return ""
    if "/" in name or "\\" in name or re.match(r"^[A-Za-z]:", name):
        return ""
    if name in {".", ".."} or ".." in name:
        return ""
    if "%" in name:
        return ""
    if re.search(r"[<>:\"|?*\x00-\x1f]", name):
        return ""
    # Windows silently drops a trailing dot or space, so a name that is only
    # those characters resolves to nothing at all.
    trimmed = name.rstrip(" .")
    if not trimmed:
        return ""
    if _windows_reserved_output_component(trimmed):
        return ""
    return trimmed


WINDOWS_MAX_PATH = 260
_WINDOWS_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "CONIN$", "CONOUT$",
    "COM0", "LPT0",
    *(f"COM{index}" for index in range(1, 10)),
    *(f"LPT{index}" for index in range(1, 10)),
})
_OUTPUT_TEMPLATE_PREVIEW_DEFAULT = "%(title).200B.%(ext)s"
# The example is a single video, because the configured template names single
# downloads as well as playlist entries. A single video has no playlist, so
# those fields are missing and render the way yt-dlp renders them: as "NA",
# or as the token's fallback. Showing "1" for %(playlist_index)s here hid
# exactly the NA a single download wrote to disk.
_OUTPUT_TEMPLATE_PREVIEW_ABSENT = frozenset({
    "playlist_title", "playlist", "playlist_index",
})
_OUTPUT_TEMPLATE_NA_PLACEHOLDER = "NA"
_OUTPUT_TEMPLATE_PREVIEW_VALUES = {
    "title": "Example video",
    "id": "abc123",
    "ext": "mp4",
    "uploader": "Astra channel",
    "uploader_id": "astra",
    "channel": "Astra channel",
    "channel_id": "astra",
    "upload_date": "20260809",
    "release_date": "20260809",
    "resolution": "1920x1080",
    "height": "1080",
    "width": "1920",
    "fps": "30",
    "format_id": "137",
    "autonumber": "1",
    "epoch": "1786300000",
    # yt-dlp rebuilds duration_string with "-" in place of ":" when it is
    # naming a file, so "12:34" here never matched what reached the disk.
    "duration_string": "12-34",
    "season_number": "1",
    "episode_number": "1",
    "view_count": "1234",
    "like_count": "123",
    "artist": "Example artist",
    "album": "Example album",
    "album_artist": "Example artist",
    "track": "Example track",
    "track_number": "1",
    "disc_number": "1",
    "genre": "Pop",
    "release_year": "2026",
    "series": "Example series",
    "season": "Season 1",
    "episode": "Episode 1",
    "extractor": "youtube",
}
# yt-dlp widens a bare %(autonumber)s to five zero-padded digits.
_OUTPUT_TEMPLATE_STRING_WIDTHS = {"autonumber": 5}


def _render_output_template_preview(template):
    literal_percent = "\x00ASTRA_PERCENT\x00"

    # yt-dlp consumes %% as one literal percent before it expands fields.
    # Mask it first; replacing %% with % up front turns a literal
    # ``%%(title)s`` into a real title field in the preview.
    template = template.replace("%%", literal_percent)

    def replace(match):
        field, fallback, pad, precision, conversion = match.groups()
        value = (
            None if field in _OUTPUT_TEMPLATE_PREVIEW_ABSENT
            else _OUTPUT_TEMPLATE_PREVIEW_VALUES.get(field)
        )
        if value is None or value == "":
            # A missing field is written as the fallback or the placeholder,
            # as plain text: yt-dlp drops the width and precision for it.
            return _OUTPUT_TEMPLATE_NA_PLACEHOLDER if fallback is None else fallback
        value = str(value)
        if conversion == "s" and not pad and not precision:
            width = _OUTPUT_TEMPLATE_STRING_WIDTHS.get(field)
            if width:
                value = value.rjust(width, "0")
        if precision:
            # `B` counts bytes, `s` counts characters. Reporting the character
            # cut for a byte-bounded field told the user a path was short
            # enough when yt-dlp was about to write a longer one.
            value = (
                truncate_utf8_bytes(value, int(precision))
                if conversion == "B" else value[:int(precision)]
            )
        # The pad was parsed and thrown away, and yt-dlp honours it: it is a
        # minimum width, so it can only ever lengthen the component.
        # `%(title)200.5B` renders five characters here and two hundred on
        # disk, which is exactly how the length, oversizedComponents and
        # too_long this preview feeds came to promise a path that fits.
        if pad:
            try:
                width = int(pad)
            except (TypeError, ValueError):
                width = 0
            if width > 0:
                value = (
                    value.rjust(width, "0")
                    if pad.startswith("0") and conversion == "d"
                    else value.rjust(width)
                )
        return value

    return _OUTPUT_TOKEN_RE.sub(replace, template).replace(literal_percent, "%")


def _windows_reserved_output_component(component):
    stem = str(component or "").rstrip(" .").split(".", 1)[0].upper()
    return stem if stem in _WINDOWS_RESERVED_NAMES else ""


def _sanitize_windows_preview_path(relative):
    """Approximate yt-dlp's --windows-filenames result for the preview."""
    components = []
    for component in str(relative or "").replace("/", "\\").split("\\"):
        clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", component)
        clean = clean.rstrip(" .") or "_"
        if _windows_reserved_output_component(clean):
            clean = "_" + clean
        components.append(clean)
    return "\\".join(components)


def output_template_preview(template, output_dir="", *, max_path=WINDOWS_MAX_PATH,
                            windows_filenames=False, staging_prefix=""):
    """Render a safe example and report Windows path hazards before saving."""
    raw = clean_text(template, "", 300)
    if raw:
        normalized = normalize_output_template(raw)
        if not normalized:
            return {
                "valid": False, "normalized": "", "relative": "", "path": "",
                "length": 0, "max_path": int(max_path),
                "reserved": (), "too_long": False,
                "oversizedComponents": (),
                "maxComponentBytes": _WINDOWS_MAX_COMPONENT_BYTES,
                "stagingLength": 0, "stagingPath": "",
                "windowsFilenames": bool(windows_filenames),
            }
    else:
        normalized = _OUTPUT_TEMPLATE_PREVIEW_DEFAULT
    relative = _render_output_template_preview(normalized).replace("/", "\\")
    if windows_filenames:
        relative = _sanitize_windows_preview_path(relative)
    root = clean_path_text(output_dir) or "C:\\Videos"
    path = root.rstrip("\\/") + "\\" + relative
    staging_root = clean_path_text(staging_prefix)
    staging_path = (
        staging_root.rstrip("\\/") + "\\" + relative
        if staging_root else ""
    )
    reserved = []
    if not windows_filenames:
        for component in relative.split("\\"):
            name = _windows_reserved_output_component(component)
            if name and name not in reserved:
                reserved.append(name)
    # Every segment is limited, not just the filename. A folder named from a
    # channel title hits the same 255-byte wall the file does, and the total
    # path length check above cannot see which component is the problem.
    oversized = tuple(
        component for component in relative.split("\\")
        if len(component.encode("utf-8")) > _WINDOWS_MAX_COMPONENT_BYTES
    )
    length = len(path)
    staging_length = len(staging_path)
    return {
        "valid": True,
        "normalized": normalized,
        "relative": relative,
        "path": path,
        "length": length,
        "max_path": int(max_path),
        "reserved": tuple(reserved),
        "stagingPath": staging_path,
        "stagingLength": staging_length,
        "oversizedComponents": oversized,
        "maxComponentBytes": _WINDOWS_MAX_COMPONENT_BYTES,
        "too_long": (
            length > int(max_path)
            or bool(staging_path and staging_length > int(max_path))
            or bool(oversized)
        ),
        "windowsFilenames": bool(windows_filenames),
    }


# Why normalize_url refused a value. Like MEDIA_URL_BLOCK_MESSAGES below, these
# stay English in logs and API responses. The GUI translates a reason where it
# shows one, and scripts/extract_companion_strings.py reads both tables by
# name, so every reason has a catalogue entry to translate from.
_URL_INPUT_MESSAGES = {
    "too-long": "URL is too long to download safely.",
    "invalid-url": "Enter a valid http or https URL.",
}


def normalize_url(value):
    url, too_long = _normalize_long_text(value, "", 4096)
    if too_long:
        return None, _URL_INPUT_MESSAGES["too-long"]
    if not url or any(character.isspace() for character in url):
        return None, _URL_INPUT_MESSAGES["invalid-url"]
    parsed = urlparse(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None, _URL_INPUT_MESSAGES["invalid-url"]
    return url, None


# ── Media source policy ───────────────────────────────────────────────────
# Astra Downloader accepts any public http(s) media URL yt-dlp can extract
# (YouTube, Reddit, X/Twitter, TikTok, Vimeo, Twitch clips, …). Until v1.8.0
# the HTTP boundary enforced a YouTube-only host allowlist; that allowlist was
# never about YouTube, it was the SSRF control — yt-dlp fetches, follows, and
# retries whatever URL it is handed, so a caller holding the loopback token
# could otherwise aim it (and any attached cookie jar) at LAN services or the
# cloud-metadata endpoint. Widening the capability therefore replaces the
# allowlist with an explicit private-network denylist rather than removing the
# check. Cookie jars, PO tokens, and the JS-runtime gate stay YouTube-scoped.
MEDIA_URL_BLOCK_MESSAGES = {
    "invalid-url": "Enter a valid http or https URL.",
    "credentials-in-url": (
        "URLs that embed a username or password are not accepted. "
        "Paste the plain video link instead."
    ),
    "private-host": (
        "That address is on a private, loopback, or link-local network. "
        "Astra Downloader only downloads from public sites."
    ),
    "non-public-host": (
        "That host is not a public internet address. "
        "Paste a normal video link such as https://www.reddit.com/r/…"
    ),
}
# Hostname forms that never belong to a public media site. `.internal` also
# covers metadata.google.internal; 169.254.169.254 is caught as link-local.
_BLOCKED_MEDIA_HOSTS = frozenset({
    "localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback",
})
_BLOCKED_MEDIA_HOST_SUFFIXES = (
    ".local", ".localdomain", ".internal", ".intranet", ".lan", ".home.arpa",
)
# Hosts a paste-anything clipboard grabber should stage without being asked
# twice. Purely a UX hint — it never gates a download.
#
# Derived from the site registry rather than hand-listed beside it. The two
# lists had already drifted once: the registry knew about hosts the grabber
# stayed silent on, because adding a site meant remembering to edit a tuple in
# a different module. Anything the downloader knows something about is worth
# staging, so the registry is the one place a site gets added.
_EXTRA_MEDIA_HOST_HINTS = (
    # Recognisable media hosts that carry no fact worth a registry row: the
    # grabber should still stage them, but yt-dlp needs no help with them.
    "t.co", "pscp.tv", "periscope.tv", "dai.ly", "redd.it", "fb.watch",
    "b23.tv", "youtu.be", "youtube-nocookie.com", "x.com",
)
MEDIA_HOST_HINTS = tuple(sorted({
    *_SITE_REGISTRY_HOSTS,
    *_EXTRA_MEDIA_HOST_HINTS,
}))
_MEDIA_PATH_HINTS = (
    "/watch", "/video", "/videos", "/v/", "/embed/", "/clip", "/clips/",
    "/shorts/", "/reel", "/status/", "/comments/", "/playlist", "/episode",
    "/media/", "/stream", "/live/",
)
_MEDIA_EXTENSION_HINTS = (
    ".mp4", ".webm", ".mkv", ".mov", ".m4v", ".avi", ".flv", ".m3u8", ".mpd",
    ".ts", ".mp3", ".m4a", ".opus", ".ogg", ".wav", ".flac",
)


def _media_url_host(url):
    """Return the bare lowercase host of a URL (no port, no brackets, no dot)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return None, None
    host = parsed.hostname  # already strips userinfo, port, and [] on IPv6
    if not host:
        return None, parsed
    return host.strip().rstrip(".").lower(), parsed


def _ip_is_public(address):
    """Reject every non-globally-routable literal, including IPv4-mapped v6."""
    mapped = getattr(address, "ipv4_mapped", None)
    if mapped is not None:
        address = mapped
    sixtofour = getattr(address, "sixtofour", None)
    if sixtofour is not None:
        address = sixtofour
    return not (
        address.is_private or address.is_loopback or address.is_link_local
        or address.is_multicast or address.is_reserved or address.is_unspecified
    )


def media_url_block_reason(url):
    """Return why a URL must not be handed to yt-dlp, or None when it is fine.

    Deliberately literal-only: no DNS resolution happens here, because a name
    that resolves privately at validation time can resolve publicly a
    millisecond later (and vice versa). The residual — a public DNS name
    pointed at a private address — is an accepted property recorded in
    SECURITY.md ("URL policy is literal-only"): resolving at validation time
    proves nothing about resolution when yt-dlp actually connects, so the
    check refuses what it can see and accepts that DNS itself is not a
    boundary the local user account model defends.
    """
    normalized, error = normalize_url(url)
    if error or not normalized:
        return "invalid-url"
    host, parsed = _media_url_host(normalized)
    if not host:
        return "invalid-url"
    if parsed.username or parsed.password or "@" in (parsed.netloc or ""):
        return "credentials-in-url"
    try:
        return None if _ip_is_public(ipaddress.ip_address(host)) else "private-host"
    except ValueError:
        # reason: not an IP literal — the hostname rules below decide
        pass
    if host in _BLOCKED_MEDIA_HOSTS or host.endswith(_BLOCKED_MEDIA_HOST_SUFFIXES):
        return "private-host"
    labels = host.split(".")
    if len(labels) < 2 or not all(labels):
        # Single-label names are intranet hosts ("nas", "router", "localhost").
        return "private-host"
    tld = labels[-1]
    # A public suffix is alphabetic (or punycode). Requiring that rejects the
    # obfuscated loopback literals urlparse does not recognise as IPs —
    # "127.1", "0x7f.0.0.1", "2130706433" — without touching real domains,
    # including internationalized ones.
    if not (tld.isalpha() or (tld.startswith("xn--") and len(tld) > 4)):
        return "non-public-host"
    return None


WEBHOOK_URL_MAX = 2048


def normalize_webhook_url(value):
    """Return ``(url, error)`` for the optional download-event webhook.

    Empty is ``("", None)``, which leaves the feature off. Anything else
    passes the same literal-only policy as a download target, so the webhook
    cannot be aimed at loopback, link-local or private ranges, and user names
    and passwords in the address are refused.
    """
    text = "" if value is None else str(value).strip()
    if not text:
        return "", None
    if len(text) > WEBHOOK_URL_MAX:
        return None, "That webhook address is too long."
    normalized, error = normalize_url(text)
    if error or not normalized:
        return None, "Enter a full http or https webhook address, or leave this blank."
    reason = media_url_block_reason(normalized)
    if reason == "credentials-in-url":
        return None, (
            "A webhook address cannot carry a user name and password. Use the "
            "token the service puts in the address instead."
        )
    if reason:
        return None, (
            "A webhook must be a public internet address. Local and private "
            "network addresses are refused."
        )
    return normalized, None


def is_supported_media_url(url):
    """True when yt-dlp may be pointed at this URL."""
    return media_url_block_reason(url) is None


def describe_media_url_block(reason):
    """Map a block reason onto user-facing copy."""
    return MEDIA_URL_BLOCK_MESSAGES.get(
        reason, MEDIA_URL_BLOCK_MESSAGES["invalid-url"]
    )


def looks_like_media_link(url):
    """UX-only heuristic for the clipboard grabber: does this copied link look
    like something worth staging? Never used to allow or deny a download —
    `is_supported_media_url` owns that decision."""
    if not is_supported_media_url(url):
        return False
    host, parsed = _media_url_host(url)
    if not host:
        return False
    if any(host == hint or host.endswith("." + hint) for hint in MEDIA_HOST_HINTS):
        return True
    path = (parsed.path or "").lower()
    if any(marker in path for marker in _MEDIA_PATH_HINTS):
        return True
    return path.endswith(_MEDIA_EXTENSION_HINTS)


def _parse_section_timestamp(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        seconds = float(value)
    elif isinstance(value, str):
        raw = value.strip()
        if not raw:
            return None
        parts = raw.split(":")
        if len(parts) > 3:
            return None
        try:
            values = [float(part) for part in parts]
        except (TypeError, ValueError, OverflowError):
            return None
        if any(part < 0 for part in values):
            return None
        if len(values) > 1 and any(part >= 60 for part in values[1:]):
            return None
        seconds = sum(
            part * (60 ** (len(values) - index - 1))
            for index, part in enumerate(values)
        )
    else:
        return None
    if not math.isfinite(seconds) or seconds < 0 or seconds > 86400:
        return None
    return round(seconds, 3)


def normalize_download_section(value):
    """Normalize a positive re-cut range or a yt-dlp native clip selector."""
    if value in (None, ""):
        return None, None
    if not isinstance(value, dict):
        return None, "Section must contain start and end timestamps."
    unknown = sorted(str(key) for key in value if str(key) not in {"start", "end"})
    if unknown:
        return None, "Unsupported section field(s): {}.".format(", ".join(unknown))
    raw_start = str(value.get("start") or "").strip().lower()
    raw_end = str(value.get("end") or "").strip().lower()
    if raw_start == "*from-url" and raw_end == "inf":
        return {"start": "*from-url", "end": "inf"}, None
    if raw_end == "inf" and re.fullmatch(r"\*-\d+(?:\.\d+)?", raw_start):
        try:
            tail_seconds = float(raw_start[2:])
        except (TypeError, ValueError, OverflowError):
            tail_seconds = 0.0
        if math.isfinite(tail_seconds) and 0 < tail_seconds <= 86400:
            return {"start": raw_start, "end": "inf"}, None
    start = _parse_section_timestamp(value.get("start"))
    end = _parse_section_timestamp(value.get("end"))
    if start is None or end is None:
        return None, "Section start and end must be timestamps between 0:00 and 24:00:00."
    if end <= start:
        return None, "Section end must be later than its start."
    if end - start < 0.1:
        return None, "Section must be at least 0.1 seconds long."
    return {"start": start, "end": end}, None


def normalize_playlist_items(value):
    """Return a bounded, deduplicated list of positive yt-dlp playlist indexes."""
    if value in (None, ""):
        return None, None
    if not isinstance(value, (list, tuple)):
        return None, "Playlist items must be an array of item numbers."
    if not value:
        return None, "Select at least one playlist item."
    if len(value) > 200:
        return None, "Select no more than 200 playlist items at once."
    items = []
    seen = set()
    for raw in value:
        if isinstance(raw, bool):
            return None, "Playlist item numbers must be positive integers."
        if isinstance(raw, int):
            item = raw
        elif isinstance(raw, str) and re.fullmatch(r"\d+", raw.strip()):
            item = int(raw.strip())
        else:
            return None, "Playlist item numbers must be positive integers."
        if item < 1 or item > 100000:
            return None, "Playlist item numbers must be between 1 and 100000."
        if item not in seen:
            items.append(item)
            seen.add(item)
    if not items:
        return None, "Select at least one playlist item."
    return sorted(items), None


def validate_download_request_body(body):
    """Reject unreviewed client fields before any queue or process side effect."""
    if not isinstance(body, dict) or not body.get("url"):
        return None, "Missing download URL.", None
    keys = {str(key) for key in body}
    forbidden = sorted(keys & DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS)
    if forbidden:
        return (
            None,
            "Client-supplied yt-dlp flags are not allowed. The companion builds yt-dlp arguments server-side.",
            "unsupported-ytdlp-flags",
        )
    unknown = sorted(keys - DOWNLOAD_REQUEST_ALLOWED_FIELDS)
    if unknown:
        return (
            None,
            "Unsupported /download field(s): {}.".format(", ".join(unknown)),
            "unsupported-download-fields",
        )
    if "format" in body and not isinstance(body["format"], str):
        return None, "Download format must be a string.", "invalid-download-format"
    if "quality" in body and not isinstance(body["quality"], str):
        return None, "Download quality must be a string.", "invalid-download-quality"
    if "audioLanguage" in body:
        _language, language_error = normalize_audio_language(body["audioLanguage"])
        if language_error:
            return None, language_error, "invalid-audio-language"
    # The time itself is parsed at the queue boundary, which every entry
    # point shares. Here only the shape is refused, with its own code.
    if "notBeforeUtc" in body and not (
        body["notBeforeUtc"] is None or isinstance(body["notBeforeUtc"], str)
    ):
        return (
            None,
            "notBeforeUtc must be an ISO 8601 time with a time zone, such as "
            "2026-10-07T03:00:00Z.",
            "invalid-not-before",
        )
    if "videoPassword" in body:
        video_password = body["videoPassword"]
        if not isinstance(video_password, str):
            return None, "Video password must be a string.", "invalid-video-password"
        try:
            password_bytes = len(video_password.encode("utf-8"))
        except UnicodeError:
            password_bytes = _MAX_VIDEO_PASSWORD_BYTES + 1
        if "\x00" in video_password or (
            video_password and password_bytes > _MAX_VIDEO_PASSWORD_BYTES
        ):
            return (
                None,
                "Video password must be between 1 and 4096 UTF-8 bytes.",
                "invalid-video-password",
            )
    if "section" in body:
        section, section_error = normalize_download_section(body.get("section"))
        if section_error:
            return None, section_error, "invalid-download-section"
        body = dict(body)
        body["section"] = section
    if "playlistItems" in body:
        playlist_items, items_error = normalize_playlist_items(body.get("playlistItems"))
        if items_error:
            return None, items_error, "invalid-playlist-items"
        body = dict(body)
        body["playlistItems"] = playlist_items
    return body, None, None


def allowed_output_roots(config):
    """Return unique, resolved directories that downloads may target."""
    raw_roots = []
    for key in ("DownloadPath", "AudioDownloadPath"):
        value = config.get(key, "") if config else ""
        if value:
            raw_roots.append(value)
    extra = (config.get("ExtraOutputRoots", []) if config else []) or []
    if isinstance(extra, list):
        raw_roots.extend(str(value) for value in extra if isinstance(value, str) and value)

    resolved = []
    seen = set()
    for raw in raw_roots:
        try:
            path = Path(raw).expanduser()
            if not path.is_absolute():
                continue
            candidate = path.resolve()
        except (OSError, RuntimeError):
            continue
        if candidate in seen:
            continue
        seen.add(candidate)
        resolved.append(candidate)
    return resolved


def normalize_output_dir(value, default_dir=None, allowed_roots=None):
    """Validate, confine, create, and return an absolute output directory."""
    raw, too_long = _normalize_long_text(value, "", _MAX_PATH_FIELD)
    if too_long:
        return None, "Output folder path is too long."
    if not raw:
        raw, too_long = _normalize_long_text(default_dir, "", _MAX_PATH_FIELD)
        if too_long:
            return None, "Default output folder path is too long."
    if not raw:
        raw = default_download_path()
    try:
        path = Path(raw).expanduser()
        if not path.is_absolute():
            return None, "Choose an absolute output folder."
        if allowed_roots:
            try:
                resolved = path.resolve()
            except (OSError, RuntimeError):
                return None, "Output folder path could not be resolved."
            if not any(_is_path_under(resolved, root) for root in allowed_roots):
                return None, "Output folder is outside the configured download locations."
        path.mkdir(parents=True, exist_ok=True)
        if not path.is_dir():
            return None, "Output path is not a folder."
        return str(path), None
    except (OSError, RuntimeError) as error:
        return None, f"Cannot use output folder: {error}"


def _is_path_under(child, root):
    try:
        child.resolve().relative_to(root)
        return True
    except (ValueError, OSError, RuntimeError):
        return False


# ---------------------------------------------------------------------------
# Settings bundle: moving an install to another machine, and getting a
# corrupted config back without hand-editing JSON.

SETTINGS_BUNDLE_SCHEMA = "astra-downloader-settings"
SETTINGS_BUNDLE_VERSION = 2

# Settings deliberately left out of an exported bundle.
#
# ServerToken is the shared secret the browser extension authenticates with.
# Carrying it into a bundle would put a working credential in a file users
# email to themselves, and copying one machine's token to another lets either
# drive the other's queue. The importing install keeps its own.
#
# The legacy health-token settings are read from environment variables at
# startup, so exporting them would write a value the target machine is about
# to overwrite anyway — an import that appears to do nothing is worse than
# one that does not claim to.
#
# Proxy URLs may contain a username and password, and SiteProfiles can carry
# the same credential-bearing proxy values. SourceAddress/Xff/GeoVerificationProxy
# are machine- and route-specific network settings rather than portable
# preferences. ExtraOutputRoots is an API write allow-list: importing it would
# silently widen the directories the loopback service may write to.
BUNDLE_EXCLUDED_SETTINGS = frozenset({
    "ServerToken",
    "LegacyHealthTokenEcho",
    "LegacyHealthTokenOrigins",
    "NativeChromeExtensionIds",
    "NativeFirefoxExtensionIds",
    "WindowGeometry",
    "WindowMaximized",
    "LastPage",
    "FirstRunComplete",
    "Proxy",
    "UseSystemProxy",
    "GeoVerificationProxy",
    "SourceAddress",
    "Xff",
    "SiteProfiles",
    "ExtraOutputRoots",
    # Webhook addresses usually carry their secret in the path or query
    # (Slack, Discord, ntfy), so the address itself is a credential.
    "WebhookUrl",
})

# Subscription fields that describe one machine's scan history rather than
# the subscription itself. A bundle carries what to watch and how often, not
# when this particular install last looked.
_BUNDLE_SUBSCRIPTION_FIELDS = (
    "id", "url", "title", "intervalMinutes", "enabled",
)
_BUNDLE_SUBSCRIPTION_DELIVERY_FIELDS = (
    "outputDir", "format", "quality", "outputTemplate",
    "audioOnly", "upgradeIfBetter", "audioLanguage",
)


def build_settings_bundle(config, subscriptions=(), site_logins=(), *,
                          app_version="", now=None):
    """Build the portable bundle: settings, subscriptions, sign-in names.

    Sign-ins are named but never carried. `SiteLoginStore` states that cookie
    values never leave the jar files, and a bundle is precisely the kind of
    file that gets emailed around, so the export records which sites had a
    sign-in and leaves the user to add them again on the other machine. That
    is also why there is no opt-in to include them: an option to break that
    rule is still a way to break it.
    """
    # get_persisted, not get: a session override is a fact about this run of
    # this machine, and the one that exists is the fallback ServerPort chosen
    # when the configured port was busy at startup. Exported through `get`,
    # that transient port is written into the bundle as the user's setting,
    # and importing it makes it permanent. Every other settings read in the
    # GUI already uses get_persisted; this one did not.
    read = getattr(config, "get_persisted", None) or getattr(config, "get", None)
    settings = {}
    if callable(read):
        for key in sorted(DEFAULT_CONFIG):
            if key in BUNDLE_EXCLUDED_SETTINGS:
                continue
            settings[key] = read(key, DEFAULT_CONFIG[key])
    exported_subscriptions = []
    for record in subscriptions or ():
        if not isinstance(record, dict):
            continue
        exported = {
            field: record.get(field) for field in _BUNDLE_SUBSCRIPTION_FIELDS
            if field in record
        }
        delivery = sanitize_subscription_delivery(record)
        exported["delivery"] = {
            field: delivery[field]
            for field in _BUNDLE_SUBSCRIPTION_DELIVERY_FIELDS
        }
        filters, _filter_error = sanitize_subscription_filters(record)
        if filters and any(filters.values()):
            exported["filters"] = filters
        exported_subscriptions.append(exported)
    names = []
    for entry in site_logins or ():
        site = entry.get("site") if isinstance(entry, dict) else entry
        site = clean_text(site, "", 253)
        if site and site not in names:
            names.append(site)
    # SiteProfiles stays an excluded setting because a profile can carry a
    # proxy with a password in it. The rest of each profile is portable
    # preference (formats, pacing, folder, concurrency) and travels here.
    exported_profiles = [
        {
            name: value for name, value in profile.items()
            if name not in SITE_PROFILE_MACHINE_KEYS
        }
        for profile in normalize_site_profiles(
            read("SiteProfiles", []) if callable(read) else []
        )
    ]
    return {
        "schema": SETTINGS_BUNDLE_SCHEMA,
        "schemaVersion": SETTINGS_BUNDLE_VERSION,
        "appVersion": str(app_version or ""),
        "exportedAt": float(now if now is not None else 0.0),
        "settings": settings,
        "subscriptions": exported_subscriptions,
        "siteProfiles": exported_profiles,
        "excludedSettings": sorted(BUNDLE_EXCLUDED_SETTINGS),
        # Names only — see the docstring.
        "siteLoginSites": names,
    }


def read_settings_bundle(payload, current_site_profiles=None):
    """Validate a bundle. Returns (bundle, error); never both.

    Fails closed on anything that is not recognisably one of ours: an import
    overwrites every setting, so guessing at a malformed file is how a user
    ends up with a config they cannot explain. ``current_site_profiles`` is
    this machine's profile list, so imported profiles keep its network fields.
    """
    if not isinstance(payload, dict):
        return None, "That file is not an Astra Downloader settings bundle."
    if _contains_nonfinite_number(payload):
        return None, "That bundle contains a non-finite number."
    if payload.get("schema") != SETTINGS_BUNDLE_SCHEMA:
        return None, "That file is not an Astra Downloader settings bundle."
    raw_version = payload.get("schemaVersion")
    # int(True) is 1, so a bool would pass as a version. ConfigStore refuses
    # one for the same field; a version marker is a number, not a flag.
    if isinstance(raw_version, bool):
        return None, "That bundle does not declare a version."
    try:
        version = int(raw_version)
    except (TypeError, ValueError, OverflowError):
        return None, "That bundle does not declare a version."
    if version > SETTINGS_BUNDLE_VERSION:
        return None, (
            f"That bundle was written by a newer version (format {version}; "
            f"this build reads {SETTINGS_BUNDLE_VERSION}). Update Astra "
            "Downloader and try again."
        )
    raw_settings = payload.get("settings")
    if not isinstance(raw_settings, dict):
        return None, "That bundle has no settings in it."
    # Everything goes through the same normaliser the live config uses, so a
    # hand-edited bundle cannot introduce a value the app would not accept
    # from its own config file.
    merged = {key: value for key, value in raw_settings.items()
              if key in DEFAULT_CONFIG and key not in BUNDLE_EXCLUDED_SETTINGS}
    settings = sanitize_config(merged)
    for key in BUNDLE_EXCLUDED_SETTINGS:
        settings.pop(key, None)
    subscriptions = []
    warnings = []
    incoming_roots = allowed_output_roots(settings)
    for record in (payload.get("subscriptions") or []):
        if not isinstance(record, dict):
            continue
        url, url_error = normalize_url(record.get("url"))
        if url_error or not url:
            continue
        title = clean_text(record.get("title"), "", 300)
        imported = {
            "url": url,
            "title": title,
            "intervalMinutes": clamp_int(record.get("intervalMinutes"), 60, 1, 40320),
            "enabled": coerce_bool(record.get("enabled"), True),
        }
        if version >= 2:
            delivery = sanitize_subscription_delivery(record.get("delivery"))
            output_dir = delivery.get("outputDir", "")
            if output_dir:
                candidate = None
                try:
                    candidate = Path(output_dir).expanduser()
                    resolved = candidate.resolve()
                except (OSError, RuntimeError):
                    resolved = None
                if (
                    resolved is None
                    or candidate is None
                    or not candidate.is_absolute()
                    or not any(
                        _is_path_under(resolved, root)
                        for root in incoming_roots
                    )
                ):
                    delivery["outputDir"] = ""
                    if len(warnings) < 5:
                        label = title or url
                        warnings.append(
                            f'The output folder for subscription "{label}" '
                            "was not imported because it is outside the "
                            "bundle's download folders"
                        )
                else:
                    delivery["outputDir"] = str(resolved)
            imported["delivery"] = delivery
        if record.get("filters") is not None:
            filters, filter_error = sanitize_subscription_filters(record.get("filters"))
            if filter_error:
                if len(warnings) < 5:
                    warnings.append(
                        f'The filters for subscription "{title or url}" were '
                        f"not imported: {filter_error}"
                    )
            else:
                imported["filters"] = filters
        subscriptions.append(imported)
    raw_profiles = payload.get("siteProfiles")
    if raw_profiles is not None:
        portable = raw_profiles
        if isinstance(raw_profiles, list):
            portable = [
                {
                    name: value for name, value in item.items()
                    if name not in SITE_PROFILE_MACHINE_KEYS
                } if isinstance(item, dict) else item
                for item in raw_profiles
            ]
        download_root = settings.get("DownloadPath") or None
        # Checked without touching the disk first. The folder preflight
        # creates each DownloadFolder, and a bundle refused for having too
        # many profiles used to leave those folders behind.
        imported_profiles, profile_error = validate_site_profiles(
            portable, download_root=download_root, preflight=False,
        )
        if not profile_error:
            merged_profiles = merge_imported_site_profiles(
                imported_profiles, current_site_profiles,
            )
            if len(merged_profiles) > _SITE_PROFILE_MAX:
                # Refused whole: trimming the list would delete this
                # computer's own profiles without a word.
                return None, (
                    f"Importing this bundle would leave {len(merged_profiles)} "
                    f"site profiles, more than the {_SITE_PROFILE_MAX} allowed. "
                    "Remove some on this computer or from the bundle, then "
                    "import again."
                )
            # The Settings save's preflight, against the download folder this
            # import puts in effect: each profile folder has to sit inside it,
            # take a write, have free space and leave room under the path limit.
            _checked, profile_error = validate_site_profiles(
                portable,
                download_root=download_root,
                output_template=settings.get("OutputTemplate") or "",
            )
        if profile_error:
            warnings.append(f"Site profiles were not imported: {profile_error}")
        else:
            settings["SiteProfiles"] = merged_profiles
    sites = []
    for site in (payload.get("siteLoginSites") or []):
        site = clean_text(site, "", 253)
        if site and site not in sites:
            sites.append(site)
    return {
        "schemaVersion": version,
        "appVersion": clean_text(payload.get("appVersion"), "", 40),
        "settings": settings,
        "subscriptions": subscriptions,
        "excludedSettings": sorted(BUNDLE_EXCLUDED_SETTINGS),
        "siteLoginSites": sites,
        "warnings": warnings,
    }, None


def describe_bundle_changes(current, bundle):
    """Say what importing this bundle would actually change.

    An import that reports "done" tells the user nothing about whether it did
    what they wanted; this is what the confirmation says instead.
    """
    # The same source build_settings_bundle exports from. Reading through
    # `get` here while the bundle was built from `get_persisted` made a
    # session-only value (the fallback ServerPort) look like a pending change
    # when you re-imported your own export.
    read = getattr(current, "get_persisted", None) or getattr(current, "get", None)
    changed = []
    if callable(read):
        for key in sorted(bundle.get("settings") or {}):
            incoming = bundle["settings"][key]
            if read(key, DEFAULT_CONFIG.get(key)) != incoming:
                changed.append(key)
    return {
        "settings": changed,
        "subscriptions": len(bundle.get("subscriptions") or []),
        "excludedSettings": list(
            bundle.get("excludedSettings") or sorted(BUNDLE_EXCLUDED_SETTINGS)
        ),
        "siteLoginSites": list(bundle.get("siteLoginSites") or []),
        "warnings": list(bundle.get("warnings") or []),
    }


# Native-host identity lives here rather than in the composition root so
# sanitize_config can normalise these fields with the same rule that
# registration enforces. A config edited by hand used to keep IDs the
# registrar would silently drop.
CHROME_EXTENSION_ID_RE = re.compile(r'^[a-p]{32}$')
# A Gecko ID is email-like or a braced UUID, the two forms Firefox accepts.
FIREFOX_EXTENSION_ID_RE = re.compile(
    r'^(?:[A-Za-z0-9][A-Za-z0-9._%+@-]{0,127}'
    r'|\{[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\})$'
)


def is_valid_native_extension_id(value, browser='chrome'):
    """Return whether an ID is safe for a browser native-host manifest."""
    text = str(value or '').strip()
    browser = str(browser or '').strip().lower()
    if browser == 'chrome':
        return bool(CHROME_EXTENSION_ID_RE.fullmatch(text.lower()))
    if browser == 'firefox':
        return bool(FIREFOX_EXTENSION_ID_RE.fullmatch(text))
    return bool(text and len(text) <= 128 and not any(
        ord(char) < 0x20 or char in '/\\<>' for char in text
    ))


def parse_native_extension_ids(value, fallback=(), browser=None):
    """Split, deduplicate, and optionally validate native-host IDs.

    ``browser=None`` keeps the generic parser useful for legacy origin
    settings. Registration and manifest construction always pass the target
    browser so untrusted text cannot become an ``allowed_origins`` entry.
    """
    if isinstance(value, (list, tuple)):
        raw = value
    elif isinstance(value, str):
        raw = re.split(r'[\s,;]+', value)
    else:
        raw = []
    out = []
    for item in raw:
        text = str(item or '').strip()
        if not text:
            continue
        if browser and not is_valid_native_extension_id(text, browser):
            continue
        if str(browser or '').lower() == 'chrome':
            text = text.lower()
        if text not in out:
            out.append(text)
    if out:
        return out
    for item in fallback or ():
        text = str(item or '').strip()
        if not text or (browser and not is_valid_native_extension_id(text, browser)):
            continue
        if str(browser or '').lower() == 'chrome':
            text = text.lower()
        if text not in out:
            out.append(text)
    return out


def sanitize_config(raw):
    """Return the bounded, schema-known companion configuration."""
    source = raw if isinstance(raw, dict) else {}
    data = {
        key: source.get(key, value)
        for key, value in DEFAULT_CONFIG.items()
    }
    data["DownloadPath"] = clean_path_text(data.get("DownloadPath")) or DEFAULT_CONFIG["DownloadPath"]
    data["AudioDownloadPath"] = clean_path_text(data.get("AudioDownloadPath"))
    data["HistoryRetentionLimit"] = clamp_int(
        data.get("HistoryRetentionLimit"),
        HISTORY_RETENTION_DEFAULT,
        HISTORY_RETENTION_MIN,
        HISTORY_RETENTION_MAX,
    )
    data["ServerPort"] = clamp_int(data.get("ServerPort"), SERVER_PORT, 1024, 65535)
    token = clean_text(data.get("ServerToken"), "", 128)
    data["ServerToken"] = token if re.fullmatch(r"[A-Za-z0-9_\-]{16,128}", token) else uuid.uuid4().hex
    for key in (
        "EmbedMetadata", "EmbedThumbnail", "EmbedChapters", "EmbedSubs",
        "GenerateSubtitles",
        "WriteInfoJson", "WriteNfo", "WriteDescription", "WriteThumbnail",
        "SplitChapters", "LiveFromStart",
        "WindowsFilenames",
        "KeepIntermediateFiles", "VerifyFormats",
        "PreferOriginalOverUpscaled",
        "SponsorBlock", "AutoUpdateYtDlp", "CheckForAppUpdates", "AutoUpdateApp",
        "StartMinimized", "CloseToTray",
        "OpenExtensionPairing", "UseSystemProxy",
        "NotifyOnComplete", "NotifyOnFailure", "ClipboardLinkGrabber",
        "WindowMaximized",
        "FirstRunComplete", "LegacyHealthTokenEcho",
        "YouTubeSignInRiskNoticeShown",
    ):
        data[key] = coerce_bool(data.get(key), DEFAULT_CONFIG[key])
    data["WindowGeometry"] = clean_text(data.get("WindowGeometry"), "", 8192)
    page = clean_text(data.get("LastPage"), "Download", 80)
    data["LastPage"] = page if page in {
        "Download", "History", "Sign-ins", "Subscriptions",
        "Browser extension", "Settings",
    } else "Download"
    data["SubLangs"] = normalize_sublangs(data.get("SubLangs"))
    data["SubtitleSleepSeconds"] = normalize_subtitle_sleep(
        data.get("SubtitleSleepSeconds")
    )
    data["SubtitleMode"] = normalize_subtitle_mode(data.get("SubtitleMode"))
    data["SubtitleFormat"] = normalize_subtitle_format(data.get("SubtitleFormat"))
    transcription_model = clean_text(data.get("TranscriptionModel"), "tiny", 16).lower()
    data["TranscriptionModel"] = (
        transcription_model
        if transcription_model in TRANSCRIPTION_MODEL_CHOICES else "tiny"
    )
    data["SponsorBlockAction"] = "mark" if data.get("SponsorBlockAction") == "mark" else "remove"
    data["SponsorBlockCategories"] = normalize_sponsorblock_categories(
        data.get("SponsorBlockCategories")
    )
    data["ConcurrentFragments"] = clamp_int(data.get("ConcurrentFragments"), 4, 1, 32)
    data["MaxConcurrentDownloads"] = clamp_int(data.get("MaxConcurrentDownloads"), 3, 1, 10)
    data["DownloadRetries"] = clamp_int(data.get("DownloadRetries"), 10, 0, 50)
    runtime = clean_text(data.get("JavaScriptRuntime"), "auto", 16).lower()
    data["JavaScriptRuntime"] = runtime if runtime in JAVASCRIPT_RUNTIME_CHOICES else "auto"
    channel = clean_text(data.get("YtDlpUpdateChannel"), "nightly", 16).lower()
    data["YtDlpUpdateChannel"] = channel if channel in {"stable", "nightly"} else "nightly"
    data["RateLimit"] = normalize_rate_limit(data.get("RateLimit"))
    data["ThrottledRate"] = normalize_rate_limit(data.get("ThrottledRate"))
    data["SocketTimeoutSeconds"] = clamp_int(data.get("SocketTimeoutSeconds"), 0, 0, 300)
    data["ExtractorRetries"] = clamp_int(data.get("ExtractorRetries"), 0, 0, 20)
    video_codec = clean_text(data.get("VideoCodecPreference"), "auto", 16).lower()
    data["VideoCodecPreference"] = (
        video_codec if video_codec in FORMAT_SORT_VIDEO_CODECS else "auto"
    )
    audio_codec = clean_text(data.get("AudioCodecPreference"), "auto", 16).lower()
    data["AudioCodecPreference"] = (
        audio_codec if audio_codec in FORMAT_SORT_AUDIO_CODECS else "auto"
    )
    frame_rate = clamp_int(data.get("PreferredFrameRate"), 0, 0, 120)
    data["PreferredFrameRate"] = (
        frame_rate if frame_rate in FORMAT_SORT_FRAME_RATES else 0
    )
    data["PlaylistMaxItems"] = clamp_int(data.get("PlaylistMaxItems"), 0, 0, 1000)
    data["PlaylistDateAfter"] = normalize_playlist_date(data.get("PlaylistDateAfter"))
    data["PlaylistMinDurationSeconds"] = clamp_int(
        data.get("PlaylistMinDurationSeconds"), 0, 0, 86400)
    data["PlaylistMaxDurationSeconds"] = clamp_int(
        data.get("PlaylistMaxDurationSeconds"), 0, 0, 86400)
    # A maximum below the minimum matches nothing at all, which reads as a
    # broken download rather than a filter the user got wrong.
    if data["PlaylistMaxDurationSeconds"] and (
            data["PlaylistMaxDurationSeconds"] < data["PlaylistMinDurationSeconds"]):
        data["PlaylistMaxDurationSeconds"] = data["PlaylistMinDurationSeconds"]
    data["SleepIntervalSeconds"] = clamp_int(data.get("SleepIntervalSeconds"), 0, 0, 600)
    data["MaxSleepIntervalSeconds"] = clamp_int(data.get("MaxSleepIntervalSeconds"), 0, 0, 600)
    # yt-dlp rejects a maximum below the minimum, so the pair is normalised
    # here rather than at the argv, where it would fail the whole download.
    if data["MaxSleepIntervalSeconds"] and (
            data["MaxSleepIntervalSeconds"] < data["SleepIntervalSeconds"]):
        data["MaxSleepIntervalSeconds"] = data["SleepIntervalSeconds"]
    data["SleepRequestsSeconds"] = clamp_int(data.get("SleepRequestsSeconds"), 0, 0, 60)
    data["WaitForVideoSeconds"] = clamp_int(
        data.get("WaitForVideoSeconds"), 0, 0, 3600
    )
    data["PacingJitterPercent"] = clamp_int(
        data.get("PacingJitterPercent"), 0, 0, 100
    )
    data["ImpersonateTarget"] = normalize_impersonate_target(data.get("ImpersonateTarget"))
    data["Proxy"] = normalize_proxy(data.get("Proxy"))
    data["ForceIPVersion"] = normalize_force_ip_version(data.get("ForceIPVersion"))
    data["SourceAddress"] = normalize_source_address(data.get("SourceAddress"))
    data["Xff"] = normalize_xff(data.get("Xff"))
    data["GeoVerificationProxy"] = normalize_proxy(data.get("GeoVerificationProxy"))
    webhook_url, _webhook_error = normalize_webhook_url(data.get("WebhookUrl"))
    data["WebhookUrl"] = webhook_url or ""
    data["SiteProfiles"] = normalize_site_profiles(data.get("SiteProfiles"))
    data["ManagedBinaryPins"] = normalize_managed_binary_pins(
        data.get("ManagedBinaryPins"))
    theme = clean_text(data.get("Theme"), "system", 16).lower()
    data["Theme"] = theme if theme in {"system", "light", "dark"} else "system"
    language = clean_text(data.get("Language"), "system", 16).replace("-", "_")
    allowed_languages = {
        "system", "ar", "de", "en", "es", "fr", "it", "ja", "ko",
        "pt_BR", "ru", "zh_CN",
    }
    data["Language"] = language if language in allowed_languages else "system"
    data["LastYtDlpUpdateCheck"] = clean_text(data.get("LastYtDlpUpdateCheck"), "", 40)
    data["LastYtDlpUpdateAttempt"] = clean_text(data.get("LastYtDlpUpdateAttempt"), "", 40)
    data["LastYtDlpUpdateFailure"] = clean_text(data.get("LastYtDlpUpdateFailure"), "", 40)
    data["LastFfmpegCheck"] = clean_text(data.get("LastFfmpegCheck"), "", 40)
    data["MaxFileSizeMB"] = clamp_int(data.get("MaxFileSizeMB"), 0, 0, 102400)
    data["OutputTemplate"] = normalize_output_template(data.get("OutputTemplate"))
    # Store only what the registrar would accept. clean_text alone let an
    # invalid ID sit in the field looking configured while registration
    # dropped it, so the Extension page reported IDs that were never paired.
    data["NativeChromeExtensionIds"] = " ".join(parse_native_extension_ids(
        clean_text(data.get("NativeChromeExtensionIds"), "", 2048), browser="chrome",
    ))
    data["NativeFirefoxExtensionIds"] = " ".join(parse_native_extension_ids(
        clean_text(data.get("NativeFirefoxExtensionIds"), "", 2048), browser="firefox",
    ))
    data["LegacyHealthTokenOrigins"] = clean_text(data.get("LegacyHealthTokenOrigins"), "", 2048)
    extra = data.get("ExtraOutputRoots")
    if not isinstance(extra, list):
        extra = []
    data["ExtraOutputRoots"] = [
        cleaned
        for item in extra[:16]
        if isinstance(item, str) and (cleaned := clean_path_text(item))
    ]
    return data


def _replace_file(source, destination, *, durable=False):
    """Atomically replace a file, optionally flushing the rename to storage."""
    source = str(source)
    destination = str(destination)
    if not durable:
        os.replace(source, destination)
        return
    if os.name == "nt":
        move_file_ex = ctypes.WinDLL("kernel32", use_last_error=True).MoveFileExW
        move_file_ex.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
        move_file_ex.restype = ctypes.c_bool
        flags = 0x00000001 | 0x00000008  # MOVEFILE_REPLACE_EXISTING | WRITE_THROUGH
        if not move_file_ex(source, destination, flags):
            raise ctypes.WinError(ctypes.get_last_error())
        return
    os.replace(source, destination)
    try:
        directory_fd = os.open(str(Path(destination).parent), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def atomic_write_json(path, data, *, durable=False):
    """Durably replace a JSON document without exposing partial contents.

    ``durable`` is reserved for recovery markers and other state whose loss
    after a successful replacement would make the next launch ambiguous.
    Normal application state keeps the lighter atomic-visibility path.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(temporary, 'w', encoding='utf-8') as handle:
            json.dump(data, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        _replace_file(temporary, path, durable=durable)
    finally:
        try:
            if temporary.exists():
                temporary.unlink()
        except OSError:
            # reason: JSON scratch cleanup is best-effort after replacement or failure
            pass


def backup_corrupt_file(path, timestamp=None):
    """Move malformed state aside for support and recovery."""
    path = Path(path)
    if not path.exists():
        return None
    if timestamp is None:
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    backup = path.with_name(f"{path.name}.corrupt-{timestamp}")
    try:
        path.replace(backup)
        return backup
    except OSError:
        return None


_QUARANTINE_LOCK = threading.Lock()
_quarantined_state_files = []


def record_quarantined_file(path, backup):
    """Remember that a state file was set aside, so someone can be told.

    Quarantine is silent by design at the read site — the caller gets its
    fallback and carries on. But a config.json set aside here regenerates the
    server token, which breaks extension pairing, and a queue set aside here
    is indistinguishable from an empty one. The original bytes are still on
    disk beside the replacement; this is the record that says so.
    """
    entry = {'path': str(path), 'backup': str(backup)}
    with _QUARANTINE_LOCK:
        if entry not in _quarantined_state_files:
            _quarantined_state_files.append(entry)
    return entry


def quarantined_state_files():
    with _QUARANTINE_LOCK:
        return [dict(entry) for entry in _quarantined_state_files]


def forget_quarantined_file(backup):
    backup = str(backup)
    with _QUARANTINE_LOCK:
        remaining = [e for e in _quarantined_state_files if e['backup'] != backup]
        removed = len(remaining) != len(_quarantined_state_files)
        _quarantined_state_files[:] = remaining
    return removed


def restore_quarantined_file(backup):
    """Put a quarantined file back where it came from.

    Returns the restored path, or None. The caller reloads: this only moves
    bytes, and every store in this program reads its file once at construction.
    """
    backup = str(backup)
    with _QUARANTINE_LOCK:
        entry = next(
            (e for e in _quarantined_state_files if e['backup'] == backup), None)
    if entry is None:
        return None
    source = Path(entry['backup'])
    target = Path(entry['path'])
    if not source.exists():
        forget_quarantined_file(backup)
        return None
    try:
        source.replace(target)
    except OSError:
        return None
    forget_quarantined_file(backup)
    return target


def load_json_file(path, fallback, *, backup=backup_corrupt_file,
                   max_bytes=MAX_LOCAL_JSON_BYTES):
    """Read bounded JSON state, quarantining malformed files before fallback."""
    path = Path(path)
    if not path.exists():
        return fallback
    try:
        if path.stat().st_size > max_bytes:
            saved = backup(path)
            if saved:
                record_quarantined_file(path, saved)
            return fallback
        with open(path, 'r', encoding='utf-8') as handle:
            return json.load(handle)
    except (OSError, ValueError, TypeError):
        saved = backup(path)
        if saved:
            record_quarantined_file(path, saved)
        return fallback


def sanitize_history_entries(raw, limit=500):
    """Normalize bounded download history from local or imported state."""
    if not isinstance(raw, list):
        return []
    entries = []
    for item in raw[-max(1, int(limit)):]:
        if not isinstance(item, dict):
            continue
        section, _section_error = normalize_download_section(item.get("section"))
        entry = {
            "id": clean_text(item.get("id"), "", 120),
            "url": clean_text(item.get("url"), "", 4096),
            "title": clean_text(item.get("title"), "(untitled)", 500) or "(untitled)",
            "filename": clean_path_text(item.get("filename")),
            "format": clean_text(item.get("format"), "", 16),
            "quality": clean_text(item.get("quality"), "", 16),
            "audioOnly": coerce_bool(item.get("audioOnly"), False),
            "date": clean_text(item.get("date"), "", 40),
            "duration": max(0, clamp_int(item.get("duration"), 0, 0, 60 * 60 * 24 * 30)),
            "status": clean_text(item.get("status"), "complete", 32) or "complete",
            "errorCode": clean_text(
                item.get("errorCode") or item.get("error_code"), "", 80
            ),
            "error": clean_text(
                item.get("error") or item.get("errorText"), "", 1000
            ),
        }
        if section:
            entry["section"] = section
        requested_language, _language_error = normalize_audio_language(
            item.get("audioLanguage")
        )
        if requested_language:
            entry["audioLanguage"] = requested_language
        delivered_language = clean_text(item.get("deliveredLanguage"), "", 40)
        if delivered_language and re.fullmatch(r"[A-Za-z0-9+-]{2,40}", delivered_language):
            entry["deliveredLanguage"] = delivered_language
        entries.append(entry)
    return entries


def _history_url_key(value):
    """Compare stored URLs without changing path or query semantics."""
    raw = clean_text(value, "", 4096)
    if not raw:
        return ""
    try:
        parsed = urlparse(raw)
        return parsed._replace(
            scheme=parsed.scheme.lower(),
            netloc=parsed.netloc.lower(),
        ).geturl()
    except (AttributeError, TypeError, ValueError):
        return raw


def _archive_entry_date(entry):
    for field in ("completedAt", "updatedAt", "createdAt"):
        try:
            timestamp = float(entry.get(field))
        except (AttributeError, TypeError, ValueError, OverflowError):
            continue
        if not math.isfinite(timestamp) or timestamp <= 0:
            continue
        try:
            return time.strftime("%Y-%m-%d", time.gmtime(timestamp))
        except (OverflowError, OSError, ValueError):
            continue
    return ""


def _subscription_history_entries(archive_entries):
    """Project subscription archive records into the History row shape."""
    if not isinstance(archive_entries, dict):
        return []
    rows = []
    for raw_key, raw_entry in archive_entries.items():
        if not isinstance(raw_entry, dict):
            continue
        url = clean_text(raw_entry.get("url"), "", 4096)
        if not url:
            continue
        archive_key = clean_text(raw_key, "", 430)
        status = clean_text(raw_entry.get("status"), "failed", 16).lower()
        if status == "reserved":
            status = "queued"
        elif status == "skipped":
            # The archive's word for a download the user cancelled.
            status = "cancelled"
        if status not in {"queued", "complete", "cancelled", "failed"}:
            status = "failed"
        row_id = clean_text(
            f"subscription:{archive_key}" if archive_key else f"subscription:{url}",
            "subscription",
            120,
        )
        rows.append({
            "id": row_id,
            "url": url,
            "title": clean_text(raw_entry.get("title"), "(untitled)", 500) or "(untitled)",
            "filename": "",
            "format": "",
            "quality": "",
            "audioOnly": False,
            "date": _archive_entry_date(raw_entry),
            "duration": 0,
            "status": status,
            "errorCode": "subscription-scan" if status == "failed" else "",
            "error": clean_text(raw_entry.get("lastError"), "", 1000),
            "source": "subscription",
            "subscriptionId": clean_text(raw_entry.get("subscriptionId"), "", 120),
            "archiveKey": archive_key,
        })
    return rows


def _history_entries_with_archive(entries, archive_entries=None):
    combined = list(entries) if isinstance(entries, list) else []
    if not isinstance(archive_entries, dict):
        return combined
    history_urls = {
        _history_url_key(entry.get("url"))
        for entry in combined
        if isinstance(entry, dict) and _history_url_key(entry.get("url"))
    }
    for archive_entry in _subscription_history_entries(archive_entries):
        key = _history_url_key(archive_entry.get("url"))
        if key and key in history_urls:
            continue
        combined.append(archive_entry)
        if key:
            history_urls.add(key)
    return combined


def lookup_history_url(entries, url, *, archive_entries=None):
    """Return whether a URL exists in downloads or the subscription archive."""
    target = clean_text(url, "", 4096)
    target_key = _history_url_key(target)
    matches = [
        entry for entry in _history_entries_with_archive(entries, archive_entries)
        if isinstance(entry, dict) and target_key
        and _history_url_key(entry.get("url")) == target_key
    ]
    return {
        "url": target,
        "found": bool(matches),
        "count": len(matches),
        "matches": matches,
    }


def history_url_key(value):
    """The key History matches URLs on (scheme and host lowercased)."""
    return _history_url_key(value)


def history_url_index(entries, *, archive_entries=None):
    """Completed History and archive rows by URL key, the newest kept.

    Built once, so checking a paste of many links costs one pass over History
    rather than one per link. Failed and cancelled rows are left out: a hit
    has to mean the file was delivered.
    """
    index = {}
    for entry in _history_entries_with_archive(entries, archive_entries):
        if not isinstance(entry, dict) or entry.get("status") != "complete":
            continue
        key = _history_url_key(entry.get("url"))
        if not key:
            continue
        previous = index.get(key)
        if previous is None or str(entry.get("date") or "") >= str(previous.get("date") or ""):
            index[key] = entry
    return index


def normalize_history_date(value):
    """Return one history date bound in the form the rows are stored in.

    The filter compares dates as text, because text is what a history row
    carries, so a bound only means what the person typing it meant once it is
    zero-padded: `2026-8-1` sorts after `2026-08-22`, and used as a lower
    bound it hides everything. Returns "" for an empty bound and None for a
    string that is not a date at all.
    """
    raw = str(value or "").strip()
    if not raw:
        return ""
    try:
        parsed = time.strptime(raw, "%Y-%m-%d")
    except (TypeError, ValueError):
        return None
    return f"{parsed.tm_year:04d}-{parsed.tm_mon:02d}-{parsed.tm_mday:02d}"


def query_history_entries(entries, *, query="", status="", fmt="",
                          date_from="", date_to="", sort="newest",
                          offset=0, limit=50, archive_entries=None):
    """Filter, sort, and page a bounded sanitized history collection."""
    entries = _history_entries_with_archive(entries, archive_entries)
    query = str(query or "").strip().casefold()
    status = str(status or "").strip().casefold()
    fmt = str(fmt or "").strip().casefold()
    # A bound nobody can read is dropped and named, never applied. Applied,
    # it compares as text against every row and silently empties the page.
    unreadable_dates = []
    date_from = normalize_history_date(date_from)
    if date_from is None:
        unreadable_dates.append("from")
        date_from = ""
    date_to = normalize_history_date(date_to)
    if date_to is None:
        unreadable_dates.append("to")
        date_to = ""
    sort = "oldest" if sort == "oldest" else "newest"
    try:
        offset = max(0, int(offset))
    except (TypeError, ValueError, OverflowError):
        offset = 0
    try:
        limit = max(1, min(500, int(limit)))
    except (TypeError, ValueError, OverflowError):
        limit = 50

    indexed = []
    for index, entry in enumerate(entries if isinstance(entries, list) else []):
        if not isinstance(entry, dict):
            continue
        entry_status = str(entry.get("status") or "complete").strip().casefold()
        entry_format = str(entry.get("format") or "").strip().casefold()
        entry_date = str(
            entry.get("date") or entry.get("completedAt") or entry.get("timestamp") or ""
        )[:10]
        haystack = "\n".join((
            str(entry.get("title") or ""),
            str(entry.get("filename") or ""),
            str(entry.get("url") or ""),
        )).casefold()
        if query and query not in haystack:
            continue
        if status and status != "all" and entry_status != status:
            continue
        if fmt and fmt != "all" and entry_format != fmt:
            continue
        if date_from and (not entry_date or entry_date < date_from):
            continue
        if date_to and (not entry_date or entry_date > date_to):
            continue
        indexed.append((entry_date, index, entry))

    indexed.sort(
        key=lambda item: (item[0], item[1]),
        reverse=sort == "newest",
    )
    filtered_total = len(indexed)
    page = [item[2] for item in indexed[offset:offset + limit]]
    return {
        "history": page,
        "count": len(page),
        "total": len(entries),
        "filteredTotal": filtered_total,
        "offset": offset,
        "limit": limit,
        "hasMore": offset + len(page) < filtered_total,
        "sort": sort,
        "dateFrom": date_from,
        "dateTo": date_to,
        "unreadableDates": unreadable_dates,
    }


class ConfigStore:
    """Transactional config persistence with explicit filesystem dependencies."""

    def __init__(self, *, install_dir, path, sanitizer, loader, writer, logger,
                 read_only=False, schema_version=None, undo_path=None):
        self._install_dir = install_dir
        self._path = path
        self._sanitizer = sanitizer
        self._loader = loader
        self._writer = writer
        self._logger = logger
        self._read_only = bool(read_only)
        self._schema_version_current = (
            int(schema_version) if schema_version is not None else None
        )
        self._stored_schema_version = self._schema_version_current
        self._unknown_data = {}
        self._lock = threading.RLock()
        self._undo = DurableUndoStore(
            path=undo_path or (
                lambda: Path(self._resolve(self._path)).with_name(
                    f".{Path(self._resolve(self._path)).name}.undo"
                )
            ),
            loader=loader,
            writer=writer,
            logger=logger,
        )
        # Session-only overrides (e.g. a fallback ServerPort after a bind
        # conflict): visible through get()/data so the running process uses
        # them, but never serialized — save()/update() persist _data only.
        self._session_overrides = {}
        self._resolve(self._install_dir).mkdir(parents=True, exist_ok=True)
        self._data = self._load_and_sanitize()
        self._persisted_data = dict(self._data)
        if not self._read_only:
            self.save()

    @staticmethod
    def _resolve(value):
        return value() if callable(value) else value

    def _load_and_sanitize(self):
        path = self._resolve(self._path)
        raw = self._loader(path, {})
        if not isinstance(raw, dict):
            raw = {}
        quarantined = False
        try:
            data = self._sanitizer(raw)
        except Exception as error:  # noqa: BLE001
            saved = backup_corrupt_file(Path(path))
            if saved:
                record_quarantined_file(path, saved)
            self._logger(f"Config file was quarantined: {error}")
            raw = {}
            quarantined = True
            data = self._sanitizer(raw)
        if self._schema_version_current is not None:
            version = raw.get("schemaVersion")
            if isinstance(version, bool):
                version = None
            try:
                version = int(version)
            except (TypeError, ValueError, OverflowError):
                version = self._schema_version_current
            self._stored_schema_version = max(
                self._schema_version_current, version
            )
            if version > self._schema_version_current:
                self._logger(
                    "Config was written by a newer version "
                    f"(schema {version}); preserving unknown settings."
                )
        else:
            self._stored_schema_version = None
        self._unknown_data = (
            {
                key: value
                for key, value in raw.items()
                if key != "schemaVersion" and key not in data
            }
            if not quarantined and isinstance(data, dict)
            else {}
        )
        return data

    def get(self, key, default=None):
        with self._lock:
            if key in self._session_overrides:
                return self._session_overrides[key]
            return self._data.get(key, default)

    def reload(self):
        """Re-read the file from disk, discarding in-memory state.

        Used after a quarantined config is restored: the store read its file
        once, at construction, and by then the replacement had already been
        written with a fresh server token.
        """
        with self._lock:
            self._data = self._load_and_sanitize()
            self._persisted_data = dict(self._data)
            self._session_overrides.clear()
            return True

    def get_persisted(self, key, default=None):
        """The durable value, ignoring any session-only override."""
        with self._lock:
            return self._data.get(key, default)

    def set(self, key, value):
        with self._lock:
            self._data[key] = value

    def set_session(self, key, value):
        """Override a key for this process lifetime without persisting it."""
        with self._lock:
            self._session_overrides[key] = value

    def load_undo(self, key):
        return self._undo.get(key)

    def save_undo(self, key, value):
        return self._undo.set(key, value)

    def clear_undo(self, key):
        return self._undo.clear(key)

    def update(self, mapping):
        with self._lock:
            if self._read_only:
                return False
            candidate = dict(self._data)
            candidate.update(mapping)
            saved = self._save_candidate_unlocked(candidate)
            if saved:
                # An explicit write re-asserts these keys; a session override
                # must not keep shadowing the user's new value.
                for key in mapping:
                    self._session_overrides.pop(key, None)
            return saved

    def save(self):
        with self._lock:
            if self._read_only:
                return False
            return self._save_candidate_unlocked(self._data)

    def _save_candidate_unlocked(self, candidate):
        candidate = self._sanitizer(candidate)
        payload = dict(self._unknown_data)
        payload.update(candidate)
        if self._schema_version_current is not None:
            payload["schemaVersion"] = self._stored_schema_version
        try:
            self._writer(self._resolve(self._path), payload)
        except Exception as error:
            self._data = dict(self._persisted_data)
            self._logger(f"Config save failed: {error}")
            return False
        self._data = candidate
        self._persisted_data = dict(candidate)
        self._unknown_data = {
            key: value
            for key, value in payload.items()
            if key != "schemaVersion" and key not in candidate
        }
        return True

    @property
    def data(self):
        with self._lock:
            merged = dict(self._data)
            merged.update(self._session_overrides)
            return merged


class DurableUndoStore:
    """Small adjacent journal for one-step recovery snapshots.

    The journal is intentionally separate from the state document it protects:
    a failed or interrupted undo never makes the primary config, history, or
    subscription file unreadable. Values are JSON-shaped by contract, and the
    injected writer gives application stores the same atomic replacement path
    as their primary documents.
    """

    SCHEMA_VERSION = 1

    def __init__(self, *, path, loader, writer, logger):
        self._path = path
        self._loader = loader
        self._writer = writer
        self._logger = logger
        self._lock = threading.RLock()

    def _resolve_path(self):
        return Path(self._path() if callable(self._path) else self._path)

    @staticmethod
    def _clone(value):
        try:
            return json.loads(json.dumps(value, ensure_ascii=False))
        except (TypeError, ValueError, OverflowError):
            return None

    def _read_unlocked(self):
        try:
            raw = self._loader(self._resolve_path(), {})
        except Exception as error:  # noqa: BLE001
            self._logger(f"Undo journal read failed: {error}")
            return {}
        if not isinstance(raw, dict):
            return {}
        version = raw.get("schemaVersion")
        try:
            version = int(version)
        except (TypeError, ValueError, OverflowError):
            version = self.SCHEMA_VERSION
        if version > self.SCHEMA_VERSION:
            self._logger(
                f"Undo journal schema {version} is newer than this build; ignoring it."
            )
            return {}
        records = raw.get("records")
        return dict(records) if isinstance(records, dict) else {}

    def _write_unlocked(self, records):
        payload = {
            "schemaVersion": self.SCHEMA_VERSION,
            "records": records,
        }
        try:
            result = self._writer(self._resolve_path(), payload)
            if result is False:
                raise OSError("undo journal writer reported failure")
            return True
        except Exception as error:  # noqa: BLE001
            self._logger(f"Undo journal save failed: {error}")
            return False

    def get(self, key, default=None):
        with self._lock:
            records = self._read_unlocked()
            if key not in records:
                return default
            value = self._clone(records[key])
            return default if value is None else value

    def set(self, key, value):
        value = self._clone(value)
        if value is None:
            return False
        with self._lock:
            records = self._read_unlocked()
            records[str(key)] = value
            return self._write_unlocked(records)

    def clear(self, key):
        with self._lock:
            records = self._read_unlocked()
            if str(key) not in records:
                return True
            records.pop(str(key), None)
            return self._write_unlocked(records)


class HistoryStore:
    """Bounded history persistence with explicit serialization dependencies."""

    def __init__(self, *, path, sanitizer, loader, writer, logger, limit=500,
                 limit_reader=None, undo_path=None):
        self._path = path
        self._sanitizer = sanitizer
        self._loader = loader
        self._writer = writer
        self._logger = logger
        self._limit = max(1, int(limit))
        self._limit_reader = limit_reader
        self._lock = threading.Lock()
        self._undo = DurableUndoStore(
            path=undo_path or (
                lambda: Path(self._resolve_path()).with_name(
                    f".{Path(self._resolve_path()).name}.undo"
                )
            ),
            loader=loader,
            writer=writer,
            logger=logger,
        )
        if not self._resolve_path().exists():
            self._write([])

    def _resolve_path(self):
        return self._path() if callable(self._path) else self._path

    def revision(self):
        """A cheap token that changes whenever the history file does, or None."""
        try:
            stat = Path(self._resolve_path()).stat()
        except (OSError, TypeError, ValueError):
            return None
        return stat.st_mtime_ns, stat.st_size

    def retention_limit(self):
        """Return the current effective cap, including live config changes."""
        value = self._limit
        if callable(self._limit_reader):
            try:
                value = self._limit_reader()
            except Exception as error:  # noqa: BLE001
                self._logger(f"History retention setting could not be read: {error}")
                value = self._limit
        try:
            return max(1, int(value))
        except (TypeError, ValueError, OverflowError):
            return self._limit

    def _sanitize(self, data):
        if self._limit_reader is not None:
            return self._sanitizer(data, limit=self.retention_limit())
        return self._sanitizer(data)

    def load(self):
        with self._lock:
            return self._sanitize(self._loader(self._resolve_path(), []))

    def load_undo(self, key):
        return self._undo.get(key)

    def save_undo(self, key, value):
        return self._undo.set(key, value)

    def clear_undo(self, key):
        return self._undo.clear(key)

    def add(self, entry):
        with self._lock:
            data = self._sanitize(self._loader(self._resolve_path(), []))
            data.append(entry)
            return self._write_unlocked(data[-self.retention_limit():])

    def clear(self):
        with self._lock:
            return self._write_unlocked([])

    def replace(self, entries):
        with self._lock:
            return self._write_unlocked(entries)

    def _write(self, data):
        with self._lock:
            return self._write_unlocked(data)

    def _write_unlocked(self, data):
        try:
            self._writer(self._resolve_path(), self._sanitize(data)[-self.retention_limit():])
            return True
        except Exception as error:
            self._logger(f"History save failed: {error}")
            return False


def __getattr__(name):
    return _resolve_legacy(name)


def __dir__():
    return sorted((*globals(), *__all__))
