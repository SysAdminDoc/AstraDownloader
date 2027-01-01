#!/usr/bin/env python3
"""
Astra Downloader — Desktop GUI + HTTP API server for Astra Deck.
Manages yt-dlp downloads with a PySide6 GUI, system tray, and REST API on port 9751.

First run auto-downloads yt-dlp + ffmpeg. No separate installer needed.
"""

import multiprocessing
multiprocessing.freeze_support()

import sys, os, json, time, re, uuid, subprocess, threading, socket, shutil, traceback, hmac, hashlib, struct, math, stat
import queue
import atexit
import faulthandler
import http.client
import urllib.error
import urllib.request
import weakref
from pathlib import Path, PureWindowsPath
from datetime import datetime, timezone
from urllib.parse import unquote, urlparse

try:
    from .visual_review import prepare_review, run_review
except ImportError:  # Flat source and frozen entry point.
    from visual_review import prepare_review, run_review

# Review setup precedes Qt imports and state-path constants. It can never use
# a caller's real profile or the portable package's existing data directory.
REVIEW_ROOT = prepare_review(sys.argv[1:]) if __name__ == '__main__' else None

# requirements.txt declares a Python 3.11 floor. Every pinned wheel would
# still install on 3.10 — the floor is a policy choice, because CPython 3.10
# reaches end of life in October 2026 and nothing here is tested on it. That
# means this guard, not the pip resolve, is what a 3.10 user actually hits, so
# the message has to say why rather than blame the dependency graph. Packaged
# builds carry their own interpreter and build.py already restricts them to
# 3.13.
_MIN_PYTHON = (3, 11)
if sys.version_info < _MIN_PYTHON:
    sys.stderr.write(
        f"[Astra Downloader] Python {_MIN_PYTHON[0]}.{_MIN_PYTHON[1]}+ "
        f"required (you're on "
        f"{sys.version_info.major}.{sys.version_info.minor}). CPython "
        f"3.10 reaches end of life in October 2026 and this program is not "
        f"tested on it.\n"
    )
    sys.exit(1)

# Source imports are deliberately side-effect free: dependency installation is
# an explicit virtual-environment setup step, never an import-time mutation.
REQUIREMENTS_PATH = Path(__file__).with_name("requirements.txt")


def source_dependency_error(error):
    missing = getattr(error, "name", None) or type(error).__name__
    return (
        f"Astra Downloader source dependencies are missing or unusable ({missing}). "
        "The application will not install packages during import. Create a virtual "
        "environment with `py -3.13 -m venv .venv`, then run "
        f"`.\\.venv\\Scripts\\python.exe -m pip install --require-virtualenv -r \"{REQUIREMENTS_PATH}\"`."
    )


try:
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
        QLabel, QPushButton, QTabWidget, QScrollArea, QFrame, QCheckBox, QLineEdit,
        QFileDialog, QSystemTrayIcon, QMenu, QProgressBar, QTextEdit,
        QSpinBox, QComboBox, QGraphicsOpacityEffect, QStyle, QDialog,
        QDialogButtonBox
    )
    from PySide6.QtCore import Qt, QTimer, Signal, QObject, QThread, QSize, QPropertyAnimation, QEasingCurve
    from PySide6.QtGui import QColor, QIcon, QFont, QPalette, QTextCursor
    import requests as http_requests
except ImportError as exc:
    raise ImportError(source_dependency_error(exc)) from exc

try:
    from .installer import (
        InstallationError, InstallLockHolder, InstallResult, install_verified_copy,
    )
    from .install_processes import canonical_path, running_image_paths, stop_existing_installation
    from .routes import (
        RateLimiter, _ServerAdapter, _build_wsgi_server,
        create_api as _owned_create_api,
    )
    from .config import (
        DEFAULT_CONFIG, CONFIG_SCHEMA_VERSION, ConfigStore, DOWNLOAD_REQUEST_ALLOWED_FIELDS,
        DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS,
        HISTORY_RETENTION_DEFAULT, HISTORY_RETENTION_MIN, HISTORY_RETENTION_MAX,
        HistoryStore, PORT_FALLBACKS, SERVER_PORT,
        default_download_path,
        allowed_output_roots, atomic_write_json, backup_corrupt_file, clamp_int,
        MEDIA_HOST_HINTS, MEDIA_URL_BLOCK_MESSAGES,
        clean_path_text, clean_text, coerce_bool, describe_media_url_block,
        is_supported_media_url, load_json_file, looks_like_media_link,
        media_url_block_reason,
        normalize_download_section, normalize_playlist_items, normalize_output_dir,
        normalize_output_name, MAX_OUTPUT_NAME_LENGTH,
        parse_wininet_proxy_server, redact_proxy_url, resolve_effective_proxy,
        is_valid_native_extension_id, normalize_output_template, normalize_proxy,
        parse_native_extension_ids,
        output_template_preview,
        normalize_force_ip_version, normalize_source_address, normalize_xff,
        normalize_webhook_url, normalize_audio_language,
        validate_site_profiles,
        normalize_rate_limit, normalize_sponsorblock_categories,
        normalize_playlist_date,
        normalize_impersonate_target,
        normalize_sublangs, normalize_subtitle_sleep,
        normalize_subtitle_format, normalize_subtitle_mode,
        SUBTITLE_MODES, SUBTITLE_FORMATS, JAVASCRIPT_RUNTIME_CHOICES,
        build_settings_bundle, read_settings_bundle, describe_bundle_changes,
        SETTINGS_BUNDLE_SCHEMA, SETTINGS_BUNDLE_VERSION, BUNDLE_EXCLUDED_SETTINGS,
        normalize_url, sanitize_config, MANAGED_BINARY_PIN_NAMES,
        SPONSORBLOCK_CATEGORIES,
        FORMAT_SORT_VIDEO_CODECS, FORMAT_SORT_AUDIO_CODECS,
        FORMAT_SORT_FRAME_RATES,
        lookup_history_url, normalize_history_date, query_history_entries,
        history_url_index, history_url_key,
        sanitize_history_entries,
        quarantined_state_files, restore_quarantined_file,
        validate_download_request_body,
    )
    from .download import (
        ALLOWED_COOKIE_DOMAINS, DOWNLOAD_ACTIVE_STATES, DOWNLOAD_FAILURE_RECOVERY,
        DOWNLOAD_PENDING_STATES, DOWNLOAD_RETRYABLE_ERROR_CODES,
        DOWNLOAD_SUBTITLE_RETRYABLE_ERROR_CODES,
        DOWNLOAD_RUNNING_STATES, DOWNLOAD_STALL_TIMEOUT_SECONDS,
        DOWNLOAD_INTERMEDIATE_DIRNAME,
        DOWNLOAD_TERMINAL_STATES, DOWNLOAD_WATCHDOG_POLL_SECONDS,
        DOWNLOAD_QUEUE_SCHEMA_VERSION, MAX_CONCURRENT, MAX_QUEUED_TOTAL,
        SCHEDULE_RECHECK_SECONDS, parse_not_before_utc, format_not_before_utc,
        HOST_BACKOFF_BASE_SECONDS, HOST_BACKOFF_MAX_SECONDS,
        HOST_BACKOFF_MAX_ENTRIES, parse_retry_after_seconds,
        MAX_SITE_LOGIN_COOKIES, MAX_SITE_LOGIN_TEXT_BYTES, MAX_SITE_LOGINS,
        PLAYLIST_PREVIEW_LIMIT,
        SITE_LOGIN_BROWSERS, SITE_LOGIN_DIRNAME, SITE_LOGIN_INDEX_NAME,
        SITE_LOGIN_TEST_TIMEOUT_SECONDS,
        SiteLoginStore,
        build_browser_cookie_args,
        cookie_domain_in_site, describe_browser_cookie_failure,
        describe_browser_cookie_readiness,
        parse_netscape_cookies, registrable_domain, site_login_key,
        select_site_profile,
        Download, DownloadManagerCore,
        DownloadQueueStore, YTDLPActivityRegistry, flush_all_persistence,
        PO_PROVIDER_NUDGE, PO_PROVIDER_NUDGE_CODES, po_provider_nudge_advice,
        apply_download_failure_classification, build_video_format_args,
        build_audio_format_selector, describe_audio_language_outcome,
        build_format_sort_args, group_playlist_selection,
        check_download_disk_space, estimate_download_bytes,
        RESUME_ROLLBACK_FIELDS, RETRY_ROLLBACK_FIELDS,
        snapshot_download_fields, restore_download_fields,
        build_playlist_bound_args,
        build_impersonate_args,
        build_network_workaround_args,
        build_subtitle_args, build_download_section_args,
        build_local_subtitle_args, local_subtitle_output_path,
        build_whisper_audio_args, build_whisper_transcription_args,
        local_subtitle_sidecar_exists, should_generate_local_subtitles,
        subtitle_language_for_transcription, escape_ffmpeg_filter_value,
        build_media_server_nfo, build_tvshow_nfo, build_season_nfo,
        write_media_server_nfo, write_media_server_sidecars,
        NFO_MAX_TEXT_CHARS,
        parse_whisper_progress, TRANSCRIPTION_WAV_BYTES_PER_SECOND,
        TRANSCRIPTION_FALLBACK_DURATION_SECONDS, estimate_transcription_wav_bytes,
        SUBTITLE_WRITE_FLAGS, SUBTITLE_CONVERT_FORMATS, SUBTITLE_WRITTEN_RE,
        FORMAT_SORT_VIDEO_FIELDS, FORMAT_SORT_AUDIO_FIELDS,
        build_subprocess_env as _owned_build_subprocess_env,
        classify_download_failure, summarize_ytdlp_formats, summarize_ytdlp_playlist,
        cleanup_stale_cookie_jars as _owned_cleanup_stale_cookie_jars,
        download_error_payload, is_playlist_url,
        QUALITY_LADDER, probed_video_heights, quality_choices_for_heights,
        SABR_LIMITED_NOTICE, describe_sabr_voided_options, sabr_only_formats,
        terminate_process_tree as _owned_terminate_process_tree,
        write_cookies_netscape as _owned_write_cookies_netscape,
        format_redacted_command_args, DOWNLOAD_PIPELINE_STEPS,
    )
    from .native_sources import NATIVE_SOURCE_MAX_BYTES, resolve_native_source
    from .update_trust import UpdateTrustError, check_update_trust, classify_running_copy
    from . import ytdlp_dist
    from .self_repair import (
        FFMPEG_REFRESH_DAYS, TOOL_MAINTENANCE_FIRST_DELAY_SECONDS,
        TOOL_MAINTENANCE_INTERVAL_SECONDS, TOOL_MAINTENANCE_RETRY_SECONDS,
        ToolMaintainer, check_delivered_media as _owned_check_delivered_media,
    )
    from .health import (
        DENO_MIN_VERSION, DENO_SECURITY_MIN_VERSION, NODE_MIN_VERSION,
        QUICKJS_MIN_VERSION, JS_RUNTIMES,
        ExecutableVersionProbe, FfmpegCapabilitiesProbe,
        ImpersonateTargetsProbe, parse_impersonate_targets,
        ExtractorListProbe, EXTRACTOR_LIST_TIMEOUT_SECONDS,
        YTDLP_EXTERNAL_RUNTIME_CUTOFF,
        _compare_semver, _parse_ytdlp_release_date, evaluate_sabr_support,
        _run_captured as _owned_run_captured,
        build_javascript_runtime_args, build_youtube_extractor_args,
        evaluate_javascript_runtime as _owned_evaluate_javascript_runtime,
        is_youtube_url,
        DownloadedExecutableIntegrityError, verify_adjacent_release_sidecar,
        MANAGED_BINARY_ANTIVIRUS_ADVICE, MANAGED_BINARY_MIN_BYTES,
        managed_binary_state, managed_binary_usable,
        javascript_runtime_supported as _owned_javascript_runtime_supported,
        javascript_runtime_security_supported as _owned_javascript_runtime_security_supported,
        parse_ffmpeg_major, parse_ffmpeg_snapshot_date, parse_ffmpeg_version_output,
        parse_javascript_runtime_version as _owned_parse_javascript_runtime_version,
        parse_ytdlp_version_output,
        probe_whisper_runtime,
        probe_javascript_execution as _owned_probe_javascript_execution,
        ytdlp_needs_external_runtime, missing_ffmpeg_filters,
        REQUIRED_FFMPEG_FILTERS, evaluate_preflight_checks,
        probe_output_folder, probe_state_location,
        measure_system_clock_offset, parse_http_date_epoch,
        MANAGED_BINARY_NAMES, MANAGED_BINARY_SECURITY_FLOORS,
        YTDLP_SECURITY_MIN_VERSION,
        evaluate_managed_binary_pin, filter_managed_binary_pins,
        managed_binary_pin,
    )
    from .i18n import (
        SUPPORTED_LOCALES, install_companion_translator,
        normalize_companion_locale,
    )
    from .subscriptions import (
        SUBSCRIPTION_MAX_INTERVAL_MINUTES,
        SUBSCRIPTION_MAX_ARCHIVE_ATTEMPTS,
        SUBSCRIPTION_RETRY_BASE_SECONDS,
        SUBSCRIPTION_MIN_INTERVAL_MINUTES,
        SUBSCRIPTION_SCHEMA_VERSION,
        SubscriptionManager,
        SubscriptionStore,
        normalize_subscription_candidate,
        subscription_archive_key,
    )
    from .gui import (
        FolderPickerService as _OwnedFolderPickerService,
        MainWindowCore,
        PlaylistStagingDialog,
        SubscriptionDeliveryDialog, SubscriptionArchiveDialog,
        ReadinessProbe as _OwnedReadinessProbe,
        SetupWorkerCore,
        download_status_tone, format_duration, human_status, make_card,
        make_divider, make_empty_state, make_label, make_line_icon,
        make_section_label, make_stat, make_status_badge, refresh_line_icons,
        set_gui_theme, set_line_icon, repolish,
    )
except ImportError:  # Direct script / flat source-path compatibility.
    from installer import (
        InstallationError, InstallLockHolder, InstallResult, install_verified_copy,
    )
    from install_processes import canonical_path, running_image_paths, stop_existing_installation
    from routes import (
        RateLimiter, _ServerAdapter, _build_wsgi_server,
        create_api as _owned_create_api,
    )
    from config import (
        DEFAULT_CONFIG, CONFIG_SCHEMA_VERSION, ConfigStore, DOWNLOAD_REQUEST_ALLOWED_FIELDS,
        DOWNLOAD_REQUEST_FORBIDDEN_YTDLP_ARG_FIELDS,
        HISTORY_RETENTION_DEFAULT, HISTORY_RETENTION_MIN, HISTORY_RETENTION_MAX,
        HistoryStore, PORT_FALLBACKS, SERVER_PORT,
        default_download_path,
        allowed_output_roots, atomic_write_json, backup_corrupt_file, clamp_int,
        MEDIA_HOST_HINTS, MEDIA_URL_BLOCK_MESSAGES,
        clean_path_text, clean_text, coerce_bool, describe_media_url_block,
        is_supported_media_url, load_json_file, looks_like_media_link,
        media_url_block_reason,
        normalize_download_section, normalize_playlist_items, normalize_output_dir,
        normalize_output_name, MAX_OUTPUT_NAME_LENGTH,
        parse_wininet_proxy_server, redact_proxy_url, resolve_effective_proxy,
        is_valid_native_extension_id, normalize_output_template, normalize_proxy,
        parse_native_extension_ids,
        output_template_preview,
        normalize_force_ip_version, normalize_source_address, normalize_xff,
        normalize_webhook_url, normalize_audio_language,
        validate_site_profiles,
        normalize_rate_limit, normalize_sponsorblock_categories,
        normalize_playlist_date,
        normalize_impersonate_target,
        normalize_sublangs, normalize_subtitle_sleep,
        normalize_subtitle_format, normalize_subtitle_mode,
        SUBTITLE_MODES, SUBTITLE_FORMATS, JAVASCRIPT_RUNTIME_CHOICES,
        build_settings_bundle, read_settings_bundle, describe_bundle_changes,
        SETTINGS_BUNDLE_SCHEMA, SETTINGS_BUNDLE_VERSION, BUNDLE_EXCLUDED_SETTINGS,
        normalize_url, sanitize_config, MANAGED_BINARY_PIN_NAMES,
        SPONSORBLOCK_CATEGORIES,
        FORMAT_SORT_VIDEO_CODECS, FORMAT_SORT_AUDIO_CODECS,
        FORMAT_SORT_FRAME_RATES,
        lookup_history_url, normalize_history_date, query_history_entries,
        history_url_index, history_url_key,
        sanitize_history_entries,
        quarantined_state_files, restore_quarantined_file,
        validate_download_request_body,
    )
    from download import (
        ALLOWED_COOKIE_DOMAINS, DOWNLOAD_ACTIVE_STATES, DOWNLOAD_FAILURE_RECOVERY,
        DOWNLOAD_PENDING_STATES, DOWNLOAD_RETRYABLE_ERROR_CODES,
        DOWNLOAD_SUBTITLE_RETRYABLE_ERROR_CODES,
        DOWNLOAD_RUNNING_STATES, DOWNLOAD_STALL_TIMEOUT_SECONDS,
        DOWNLOAD_INTERMEDIATE_DIRNAME,
        DOWNLOAD_TERMINAL_STATES, DOWNLOAD_WATCHDOG_POLL_SECONDS,
        DOWNLOAD_QUEUE_SCHEMA_VERSION, MAX_CONCURRENT, MAX_QUEUED_TOTAL,
        SCHEDULE_RECHECK_SECONDS, parse_not_before_utc, format_not_before_utc,
        HOST_BACKOFF_BASE_SECONDS, HOST_BACKOFF_MAX_SECONDS,
        HOST_BACKOFF_MAX_ENTRIES, parse_retry_after_seconds,
        MAX_SITE_LOGIN_COOKIES, MAX_SITE_LOGIN_TEXT_BYTES, MAX_SITE_LOGINS,
        PLAYLIST_PREVIEW_LIMIT,
        SITE_LOGIN_BROWSERS, SITE_LOGIN_DIRNAME, SITE_LOGIN_INDEX_NAME,
        SITE_LOGIN_TEST_TIMEOUT_SECONDS,
        SiteLoginStore,
        build_browser_cookie_args,
        cookie_domain_in_site, describe_browser_cookie_failure,
        describe_browser_cookie_readiness,
        parse_netscape_cookies, registrable_domain, site_login_key,
        select_site_profile,
        Download, DownloadManagerCore,
        DownloadQueueStore, YTDLPActivityRegistry, flush_all_persistence,
        PO_PROVIDER_NUDGE, PO_PROVIDER_NUDGE_CODES, po_provider_nudge_advice,
        apply_download_failure_classification, build_video_format_args,
        build_audio_format_selector, describe_audio_language_outcome,
        build_format_sort_args, group_playlist_selection,
        check_download_disk_space, estimate_download_bytes,
        RESUME_ROLLBACK_FIELDS, RETRY_ROLLBACK_FIELDS,
        snapshot_download_fields, restore_download_fields,
        build_playlist_bound_args,
        build_impersonate_args,
        build_network_workaround_args,
        build_subtitle_args, build_download_section_args,
        build_local_subtitle_args, local_subtitle_output_path,
        build_whisper_audio_args, build_whisper_transcription_args,
        local_subtitle_sidecar_exists, should_generate_local_subtitles,
        subtitle_language_for_transcription, escape_ffmpeg_filter_value,
        build_media_server_nfo, build_tvshow_nfo, build_season_nfo,
        write_media_server_nfo, write_media_server_sidecars,
        NFO_MAX_TEXT_CHARS,
        parse_whisper_progress, TRANSCRIPTION_WAV_BYTES_PER_SECOND,
        TRANSCRIPTION_FALLBACK_DURATION_SECONDS, estimate_transcription_wav_bytes,
        SUBTITLE_WRITE_FLAGS, SUBTITLE_CONVERT_FORMATS, SUBTITLE_WRITTEN_RE,
        FORMAT_SORT_VIDEO_FIELDS, FORMAT_SORT_AUDIO_FIELDS,
        build_subprocess_env as _owned_build_subprocess_env,
        classify_download_failure, summarize_ytdlp_formats, summarize_ytdlp_playlist,
        cleanup_stale_cookie_jars as _owned_cleanup_stale_cookie_jars,
        download_error_payload, is_playlist_url,
        QUALITY_LADDER, probed_video_heights, quality_choices_for_heights,
        SABR_LIMITED_NOTICE, describe_sabr_voided_options, sabr_only_formats,
        terminate_process_tree as _owned_terminate_process_tree,
        write_cookies_netscape as _owned_write_cookies_netscape,
        format_redacted_command_args, DOWNLOAD_PIPELINE_STEPS,
    )
    from native_sources import NATIVE_SOURCE_MAX_BYTES, resolve_native_source
    from update_trust import UpdateTrustError, check_update_trust, classify_running_copy
    import ytdlp_dist
    from self_repair import (
        FFMPEG_REFRESH_DAYS, TOOL_MAINTENANCE_FIRST_DELAY_SECONDS,
        TOOL_MAINTENANCE_INTERVAL_SECONDS, TOOL_MAINTENANCE_RETRY_SECONDS,
        ToolMaintainer, check_delivered_media as _owned_check_delivered_media,
    )
    from health import (
        DENO_MIN_VERSION, DENO_SECURITY_MIN_VERSION, NODE_MIN_VERSION,
        QUICKJS_MIN_VERSION, JS_RUNTIMES,
        ExecutableVersionProbe, FfmpegCapabilitiesProbe,
        ImpersonateTargetsProbe, parse_impersonate_targets,
        ExtractorListProbe, EXTRACTOR_LIST_TIMEOUT_SECONDS,
        YTDLP_EXTERNAL_RUNTIME_CUTOFF,
        _compare_semver, _parse_ytdlp_release_date, evaluate_sabr_support,
        _run_captured as _owned_run_captured,
        build_javascript_runtime_args, build_youtube_extractor_args,
        evaluate_javascript_runtime as _owned_evaluate_javascript_runtime,
        is_youtube_url,
        DownloadedExecutableIntegrityError, verify_adjacent_release_sidecar,
        MANAGED_BINARY_ANTIVIRUS_ADVICE, MANAGED_BINARY_MIN_BYTES,
        managed_binary_state, managed_binary_usable,
        javascript_runtime_supported as _owned_javascript_runtime_supported,
        javascript_runtime_security_supported as _owned_javascript_runtime_security_supported,
        parse_ffmpeg_major, parse_ffmpeg_snapshot_date, parse_ffmpeg_version_output,
        parse_javascript_runtime_version as _owned_parse_javascript_runtime_version,
        parse_ytdlp_version_output,
        probe_whisper_runtime,
        probe_javascript_execution as _owned_probe_javascript_execution,
        ytdlp_needs_external_runtime, missing_ffmpeg_filters,
        REQUIRED_FFMPEG_FILTERS, evaluate_preflight_checks,
        probe_output_folder, probe_state_location,
        measure_system_clock_offset, parse_http_date_epoch,
        MANAGED_BINARY_NAMES, MANAGED_BINARY_SECURITY_FLOORS,
        YTDLP_SECURITY_MIN_VERSION,
        evaluate_managed_binary_pin, filter_managed_binary_pins,
        managed_binary_pin,
    )
    from i18n import (
        SUPPORTED_LOCALES, install_companion_translator,
        normalize_companion_locale,
    )
    from subscriptions import (
        SUBSCRIPTION_MAX_INTERVAL_MINUTES,
        SUBSCRIPTION_MAX_ARCHIVE_ATTEMPTS,
        SUBSCRIPTION_RETRY_BASE_SECONDS,
        SUBSCRIPTION_MIN_INTERVAL_MINUTES,
        SUBSCRIPTION_SCHEMA_VERSION,
        SubscriptionManager,
        SubscriptionStore,
        normalize_subscription_candidate,
        subscription_archive_key,
    )
    from gui import (
        FolderPickerService as _OwnedFolderPickerService,
        MainWindowCore,
        PlaylistStagingDialog,
        SubscriptionDeliveryDialog, SubscriptionArchiveDialog,
        ReadinessProbe as _OwnedReadinessProbe,
        SetupWorkerCore,
        download_status_tone, format_duration, human_status, make_card,
        make_divider, make_empty_state, make_label, make_line_icon,
        make_section_label, make_stat, make_status_badge, refresh_line_icons,
        set_gui_theme, set_line_icon, repolish,
    )

# ══════════════════════════════════════════════════════════════
# CONSTANTS
# ══════════════════════════════════════════════════════════════
APP_NAME = "Astra Downloader"
APP_VERSION = "2.21.0"
PORTABLE_MARKER_NAME = ".astradownloader-portable"
INSTANCE_CONTROL_PORT_DEFAULT = 9752
INSTANCE_LOCK_PORT_DEFAULT = 9753


def default_install_dir(localappdata=None):
    """Return the per-user install/state root used by packaged launches."""
    base = localappdata
    if base is None:
        base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = Path.home() / "AppData" / "Local"
    return Path(base) / "AstraDownloader"


def _launch_executable_path(executable=None):
    if executable is not None:
        return Path(executable).expanduser().resolve()
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    return Path(__file__).resolve()


def portable_marker_path(executable=None):
    return _launch_executable_path(executable).parent / PORTABLE_MARKER_NAME


def _path_is_within(path, root):
    try:
        Path(path).resolve().relative_to(Path(root).resolve())
        return True
    except (OSError, RuntimeError, ValueError):
        return False


def portable_mode_requested(argv=None, *, executable=None, install_dir=None,
                            frozen=None):
    """Return whether this launch must keep application state beside itself.

    A packaged one-folder distribution carries ``PORTABLE_MARKER_NAME`` beside
    its executable. The marker is ignored inside the managed install root so a
    copied or unpacked install cannot accidentally switch another install to a
    portable state root. ``--portable`` remains an explicit override for a
    one-file copy; ``--install`` is the corresponding installed-mode override.
    Source runs retain their historical AppData default unless explicitly
    requested portable.
    """
    args = sys.argv[1:] if argv is None else list(argv)
    normalized_args = {str(arg).strip().lower() for arg in args}
    if "--install" in normalized_args:
        return False
    if any(str(arg).strip().lower() == "--portable" for arg in args):
        return True
    if str(os.environ.get("ASTRA_PORTABLE", "")).strip().lower() in {
        "1", "true", "yes", "on",
    }:
        return True
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))
    if not frozen:
        return False
    executable_path = _launch_executable_path(executable)
    managed_root = Path(install_dir or default_install_dir()).resolve()
    return (
        not _path_is_within(executable_path.parent, managed_root)
        and portable_marker_path(executable_path).is_file()
    )


PORTABLE_STATE_DIRNAME = "data"
# The files whose presence beside the executable means an install predates the
# `data` subdirectory. Only the ones a user would lose: a stray managed binary
# proves nothing, because the first run downloads those anyway.
_LEGACY_PORTABLE_STATE_MARKERS = (
    "config.json", "history.json", "download-queue.json", "subscriptions.json",
    "site-logins",
)


def portable_state_dir(executable_dir):
    """Choose where a portable launch keeps its state.

    New portable installs put everything in one `data` subdirectory rather
    than loose beside the executable, because that is the only shape a Scoop
    package can actually keep. Scoop persists a single file as a hard link and
    a directory as a junction, and every state file here is written by
    replacing it — `atomic_write_json` and `atomic_copy_verified` both
    `os.replace`, which drops the link and leaves the persisted copy empty.
    Writes *inside* a junctioned directory land in the persist directory, so
    one directory survives where fifteen files did not.

    An install that already has state beside the executable keeps using it.
    Moving a user's queue and sign-ins on an update is a risk that buys
    nothing: the layout only matters to a package manager, and any install old
    enough to have loose state was not made by one.
    """
    root = Path(executable_dir)
    if any((root / name).exists() for name in _LEGACY_PORTABLE_STATE_MARKERS):
        return root
    return root / PORTABLE_STATE_DIRNAME


def runtime_state_dir(portable=None):
    """Choose the state root without letting a portable launch touch AppData."""
    if REVIEW_ROOT is not None:
        return REVIEW_ROOT / 'profile' / 'LocalAppData' / 'AstraDownloader'
    if portable is None:
        portable = PORTABLE_MODE
    if portable:
        return portable_state_dir(_launch_executable_path().parent)
    return default_install_dir()


def instance_ports_for_root(root, installed_root=None):
    """Return deterministic control/lock ports isolated by the state root."""
    resolved = Path(root).resolve()
    managed_root = Path(installed_root or default_install_dir()).resolve()
    if resolved == managed_root:
        return INSTANCE_CONTROL_PORT_DEFAULT, INSTANCE_LOCK_PORT_DEFAULT
    digest = hashlib.sha256(os.path.normcase(str(resolved)).encode("utf-8")).digest()
    base = 20000 + (int.from_bytes(digest[:4], "big") % 20000)
    if base % 2:
        base += 1
    return base, base + 1


def instance_namespace_for_root(root=None):
    """Return the stable suffix used by the per-root instance mutex."""
    resolved = Path(root or INSTALL_DIR).resolve()
    managed_root = Path(default_install_dir()).resolve()
    if resolved == managed_root:
        return "installed"
    return hashlib.sha256(
        os.path.normcase(str(resolved)).encode("utf-8")
    ).hexdigest()[:16]


PORTABLE_MODE = portable_mode_requested()
SERVICE_ID = "astra-downloader"
# SERVICE_API_VERSION is the wire-schema version. 1.2.0 adds /health fields
# (ytDlpVersion, ffmpegVersion, rateLimit); 1.4.0 adds the compatibility
# /health.poTokenProvider field; 1.5.0 adds
# /health.denoRuntime for the external JS runtime that yt-dlp >= 2026.04
# requires on YouTube extractions. Older clients ignore unknown keys, so
# the major version stayed at 2 (additive, backward-compatible).
#
# 3 is the first build that answers Astra Deck's endpoint challenge, over both
# the native channel and GET /identity. Astra Deck refuses to attach YouTube
# cookies to a download below this version, so a companion that cannot prove
# which program is on the port simply downloads without a session instead.
SERVICE_API_VERSION = 3
# The oldest client wire version this build still answers. Astra Deck and this
# program version independently and share only a port catalogue, so without a
# floor there is nothing to compare an old extension against: it just gets
# increasingly wrong answers. A client that sends X-MDL-Api below this is told
# so by name; one that sends nothing is served exactly as before, because the
# shipped extension does not send it yet.
SERVICE_API_MINIMUM_CLIENT = 1
INSTANCE_CONTROL_HOST = '127.0.0.1'
DIAGNOSTIC_LOG_ENTRY_LIMIT = 30
# Redacted yt-dlp command lines carried in the diagnostics bundle. Few and
# short: the value is "what argv did the failing job run", not a full history.
DIAGNOSTIC_COMMAND_ENTRY_LIMIT = 5
DIAGNOSTIC_COMMAND_MAX_CHARS = 2000
DIAGNOSTIC_TEXT_LIMIT = 600
# Stall watchdog for the download subprocess. `for line in proc.stdout` blocks
# forever if yt-dlp wedges on a dead socket — there is no other timeout on the
# download path, so a hung process permanently consumes one of MAX_CONCURRENT
# slots and leaks an OS process. A download making any progress streams output
# constantly (resetting the timer), so only a genuinely wedged process — zero
# output for this long — is killed. Deliberately generous so a slow ffmpeg merge
# of a large file (which can be silent for minutes) is never false-killed.
INSTALL_DIR = runtime_state_dir()
INSTANCE_CONTROL_PORT, INSTANCE_LOCK_PORT = instance_ports_for_root(INSTALL_DIR)
CONFIG_PATH = INSTALL_DIR / 'config.json'
HISTORY_PATH = INSTALL_DIR / 'history.json'
DOWNLOAD_QUEUE_PATH = INSTALL_DIR / 'download-queue.json'
SUBSCRIPTIONS_PATH = INSTALL_DIR / 'subscriptions.json'
LOG_PATH = INSTALL_DIR / 'server.log'
CRASH_LOG_PATH = INSTALL_DIR / 'crash.log'
# The onefile yt-dlp.exe older versions installed. It stays the copy in use
# until the first unpacked build replaces it, then the rollback copy until a
# second one does (see ytdlp_dist).
YTDLP_LEGACY_NAME = 'yt-dlp.exe'
# Reassigned by _set_ytdlp_path() whenever another copy becomes active. Every
# caller reads it at spawn time, so a running yt-dlp keeps its own folder.
YTDLP_PATH = ytdlp_dist.resolve_exe(
    ytdlp_dist.dist_root(INSTALL_DIR), INSTALL_DIR / YTDLP_LEGACY_NAME,
)
FFMPEG_PATH = INSTALL_DIR / 'ffmpeg.exe'
FFPROBE_PATH = INSTALL_DIR / 'ffprobe.exe'
WHISPER_MODEL_NAME = 'ggml-tiny-q5_1.bin'
WHISPER_MODEL_PATH = INSTALL_DIR / WHISPER_MODEL_NAME
# The multilingual tiny quantized model keeps the opt-in feature practical
# on CPU-only machines while covering languages beyond English. The size floor
# is intentionally much higher than the helper-executable floor: a truncated
# model can look present and fail only after a user waits for transcription.
WHISPER_MODEL_MIN_BYTES = 16 * 1024 * 1024
# Hugging Face's ``main`` branch is mutable. Pin the model to the reviewed
# repository revision so the digest and the bytes fetched by setup cannot
# silently drift between releases.
WHISPER_MODEL_REVISION = '5359861c739e955e79d9a303bcbc70fb988958b1'
WHISPER_MODEL_URL = (
    'https://huggingface.co/ggerganov/whisper.cpp/resolve/'
    f'{WHISPER_MODEL_REVISION}/'
    f'{WHISPER_MODEL_NAME}?download=true'
)
WHISPER_MODEL_SHA256 = (
    '818710568da3ca15689e31a743197b520007872ff9576237bda97bd1b469c3d7'
)
# The models Settings offers, keyed by the TranscriptionModel setting. Each is
# pinned the way tiny always was: the repository revision above, its file
# name and its SHA-256. ``bytes`` is the published size, which Settings and
# the readiness row show. Base is the one larger choice: roughly twice tiny's
# CPU time, which keeps a long recording inside the two-hour transcription
# limit where small (about six times tiny) would not.
WHISPER_MODELS = {
    'tiny': {
        'name': WHISPER_MODEL_NAME,
        'sha256': WHISPER_MODEL_SHA256,
        'bytes': 32_152_673,
    },
    'base': {
        'name': 'ggml-base-q5_1.bin',
        'sha256': (
            '422f1ae452ade6f30a004d7e5c6a43195e4433bc370bf23fac9cc591f01a8898'
        ),
        'bytes': 59_707_625,
    },
}
# FFmpeg-Builds removed its Whisper filter from the security-floor archive.
# Keep the media tool on that floor and provision the small, CPU-only
# whisper.cpp CLI separately instead. The release asset is pinned by both tag
# and digest; the archive contains the CLI and its colocated DLLs.
#
# Since v1.9.3 the vX.Y.Z tags carry no files. The binaries hang off the
# rolling `bNNNN` prerelease tags instead, so the version names the release
# and WHISPER_BIN_BUILD names the tag that holds its zip. b5907 is v1.9.6's
# parent: the one commit between them reverts a ggml CMake check for linking
# libm, which the Windows build never does, so whisper's own sources match.
WHISPER_BIN_VERSION = '1.9.6'
WHISPER_BIN_BUILD = 'b5907'
WHISPER_BIN_DIR = INSTALL_DIR / 'whisper'
WHISPER_BIN_PATH = WHISPER_BIN_DIR / 'whisper-cli.exe'
WHISPER_BIN_MIN_BYTES = 128 * 1024
WHISPER_BIN_URL = (
    'https://github.com/ggml-org/whisper.cpp/releases/download/'
    f'{WHISPER_BIN_BUILD}/whisper-bin-x64.zip'
)
WHISPER_BIN_SHA256 = (
    'ecca07b277d943e9b9f4712856a144b857271a6b333104e511e1988e80db582b'
)
# whisper-cli doesn't report its release, so setup writes the version it
# installed beside the CLI. The version probe, the upgrade check and Roll
# back all read it; a runtime without one counts as an unknown version.
WHISPER_BIN_VERSION_STAMP = 'astra-whisper-version.txt'
ICON_PATH = INSTALL_DIR / 'AstraDownloader.ico'
# Scheduled subscriptions keep their archive in the schema-checked
# subscriptions.json document. Normal downloads still always re-run.

FFMPEG_URL = "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
DENO_DIR = INSTALL_DIR / 'deno'
DENO_PATH = DENO_DIR / 'deno.exe'
NATIVE_HOST_DIR = INSTALL_DIR / 'native-hosts'
DEFAULT_FIREFOX_EXTENSION_IDS = ("ytkit@sysadmindoc.github.io",)
# The Chrome ID Astra Deck releases are signed for (its signing-keys doc). It
# pairs over loopback on its own whatever the settings say. Any other ID,
# including an unpacked install whose ID comes from its folder, pairs on its
# own only while OpenExtensionPairing is on (the default); with it off the
# user has to open extension pairing first.
PUBLISHED_CHROME_EXTENSION_IDS = ("lgbiefafhjdbplelniclnflbbilennlg",)
# Pairing requests run on the API's threads and each rewrites the saved list.
_EXTENSION_ID_SAVE_LOCK = threading.Lock()
# Chromium-family browsers all read a Chrome-style ``allowed_origins`` host
# manifest, but each browser has its own per-user HKCU registry root.
CHROMIUM_NATIVE_MESSAGING_REGISTRY_ROOTS = (
    'Software\\Google\\Chrome\\NativeMessagingHosts',
    'Software\\Microsoft\\Edge\\NativeMessagingHosts',
    'Software\\BraveSoftware\\Brave-Browser\\NativeMessagingHosts',
    'Software\\Vivaldi\\NativeMessagingHosts',
    'Software\\Opera Software\\Opera Stable\\NativeMessagingHosts',
    'Software\\Chromium\\NativeMessagingHosts',
)
FIREFOX_NATIVE_MESSAGING_REGISTRY_ROOT = (
    'Software\\Mozilla\\NativeMessagingHosts'
)
# Chrome extension IDs are hashes encoded in exactly 32 characters from a-p.
# Gecko IDs are commonly email-shaped, but may also be generated opaque IDs;
# reject separators, control characters, and URL-like values without imposing
# Chrome's alphabet on Firefox.
DENO_ZIP_URL = "https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip"
DENO_SHA256_URL = DENO_ZIP_URL + ".sha256sum"
DENO_SHA256_ASSET = Path(urlparse(DENO_ZIP_URL).path).name
# QuickJS, the fallback runtime. yt-dlp accepts deno, node, quickjs and bun;
# quickjs is by far the smallest, which is what makes it the one this app can
# fetch on its own rather than telling the user to go and install something.
#
# Pinned to an exact release with the digest in source rather than fetched
# from a sidecar: quickjs-ng publishes no checksum asset, and a digest that
# ships with the code cannot be moved by whoever controls the release.
# Verified 2026-12-31 against yt-dlp nightly 2026.12.22.232701: a YouTube
# format listing solves its JS challenge with quickjs as the only runtime.
QUICKJS_VERSION = "0.19.0"
QUICKJS_DIR = INSTALL_DIR / 'quickjs'
QUICKJS_PATH = QUICKJS_DIR / 'qjs.exe'
QUICKJS_EXE_URL = (
    "https://github.com/quickjs-ng/quickjs/releases/download/"
    f"v{QUICKJS_VERSION}/qjs-windows-x86_64.exe"
)
QUICKJS_SHA256 = "b1315b129faab4fd7fa466946289f33446917476e86cbb5ad523124318e6628c"
ICON_URL = "https://raw.githubusercontent.com/SysAdminDoc/AstraDownloader/main/AstraDownloader.ico"
# The published Release is the only thing an update can actually install, so it
# is also what decides whether one is available. Reading `main` meant a version
# bump with no published release drove the update logic (branch trust).
# The release's tag is its version; nothing else is fetched to learn it.
COMPANION_UPDATE_RELEASE_API_URL = "https://api.github.com/repos/SysAdminDoc/AstraDownloader/releases/latest"
COMPANION_UPDATE_EXE_URL = "https://github.com/SysAdminDoc/AstraDownloader/releases/latest/download/AstraDownloader.exe"
COMPANION_UPDATE_SHA256_URL = "https://github.com/SysAdminDoc/AstraDownloader/releases/latest/download/AstraDownloader.exe.sha256"
# The release check already talks to GitHub anonymously. Keep the most recent
# rate-limit headers so the readiness panel can name an exhausted API budget
# without adding another network request to every /health poll.
_GITHUB_API_BUDGET_LOCK = threading.Lock()
_GITHUB_API_BUDGET = {
    'remaining': None,
    'limit': None,
    'resetAt': None,
    'source': 'not-observed',
}
COMPANION_UPDATE_TIMEOUT_SECONDS = 120
COMPANION_UPDATE_MIN_BYTES = 1024
YTDLP_ROLLBACK_FILENAME = '.yt-dlp.last-known-good.exe'
COMPANION_ROLLBACK_FILENAME = '.AstraDownloader.last-known-good.exe'
# Hard ceiling for any single helper download (companion exe, yt-dlp, ffmpeg
# zip, icon). The largest legitimate asset (the ffmpeg archive) is well under
# 200 MB; a misbehaving CDN, truncating proxy, or endless redirect body must
# not be able to fill the disk before the SHA-256 check ever runs.
HELPER_DOWNLOAD_MAX_BYTES = 500 * 1024 * 1024  # 500 MB
# Checksum sidecars should contain only a small text manifest.  Bound these
# separately from binary downloads so a compromised mirror cannot make the
# process allocate an arbitrarily large response before verification begins.
CHECKSUM_SIDECAR_MAX_BYTES = 64 * 1024  # 64 KiB


# v1.2.0: rate-limit for /download. Token-bucket sliding window — tuned so a
# legitimate user spamming the download button hits MAX_CONCURRENT long before
# this kicks in, but a compromised extension can't queue 10k /download calls
# in a burst.
RATE_LIMIT_DOWNLOAD_MAX = 30
RATE_LIMIT_DOWNLOAD_WINDOW_SECONDS = 60
RATE_LIMIT_PICKFOLDER_MAX = 5
RATE_LIMIT_PICKFOLDER_WINDOW_SECONDS = 60
# Health is read-only, but it still runs executable capability probes. Keep a
# small polling budget so a local client cannot turn a cold cache into a probe
# storm while normal extension polling remains comfortably below the ceiling.
RATE_LIMIT_HEALTH_MAX = 30
RATE_LIMIT_HEALTH_WINDOW_SECONDS = 60
# Companion release checks hit both GitHub's API and a raw source endpoint.
# Keep a small legitimate retry allowance while preventing a broken release
# from turning one impatient click into a repeated multi-megabyte download.
RATE_LIMIT_UPDATE_MAX = 3
RATE_LIMIT_UPDATE_WINDOW_SECONDS = 60
COMPANION_UPDATE_FAILURE_BACKOFF_SECONDS = 300
# Pairing writes a native-host allowlist entry. Keep it well below health
# polling so a compromised local page cannot flood registry writes.
RATE_LIMIT_PAIR_MAX = 8
RATE_LIMIT_PAIR_WINDOW_SECONDS = 60
# Scheduled scans only need the newest bounded window. The archive store is
# the authority for dedupe; this cap keeps one slow channel from monopolizing
# a waitress worker or filling the local state document.
SUBSCRIPTION_PROBE_LIMIT = 50
SUBSCRIPTION_PROBE_TIMEOUT_SECONDS = 60
# v1.2.0: CORS preflight cache horizon — keeps browsers from re-asking OPTIONS
# for every POST /download during a multi-video session.
CORS_MAX_AGE_SECONDS = 600
# v1.5.1 / RESEARCH_FEATURE_PLAN EI12: bounds on the HTTP surface so the
# Flask process can't be OOM'd by either side of an oversized payload.
#
# Incoming: 1 MB caps the body of POST /download / /config / /pick-folder.
# Real payloads are <2 KB (a yt-dlp URL + flags); 1 MB is a generous
# defensive margin that still blocks "POST a 1 GB blob" memory blowups.
# Flask honours this via app.config['MAX_CONTENT_LENGTH'] and emits 413
# itself before any handler sees the body.
#
# Outgoing: 10 MB caps the jsonify'd payload from cors_response. /history
# already caps to 500 entries (each ~500 bytes), /health is small,
# /config is bounded — but a future endpoint that streams logs or
# format-listings could blow past. cors_response checks the serialised
# body length and swaps oversized payloads for a 413 error response so
# the wire never carries the bloated content.
MAX_REQUEST_BYTES = 1 * 1024 * 1024
MAX_RESPONSE_BYTES = 10 * 1024 * 1024
# v1.2.0: upstream publishes per-release checksum sidecars. Executable helper
# downloads must fail closed when their sidecar is missing or malformed; using
# an unverified yt-dlp/ffmpeg binary is worse than a blocked first-run setup.
# yt-dlp_win.zip is about 24 MB and unpacks to about 42 MB (2026-12). The cap
# covers the download and, separately, what it unpacks to.
YTDLP_DIST_MAX_BYTES = 200 * 1024 * 1024
FFMPEG_SHA256_URL = "https://github.com/yt-dlp/FFmpeg-Builds/releases/download/latest/checksums.sha256"
FFMPEG_SHA256_ASSET = Path(urlparse(FFMPEG_URL).path).name
# v1.2.0: stamp we write under HKCU so shortcut/protocol/task/uninstall
# registration is skipped on subsequent launches at the same version.
INTEGRATIONS_STAMP_KEY = r'Software\Classes\AstraDownloader'
INTEGRATIONS_STAMP_VALUE = 'IntegrationsVersion'

# v1.4.0 (N1): the old bgutil-ytdlp-pot-provider integration is retained only
# as a compatibility-shaped health field. yt-dlp is always launched with
# --no-plugin-dirs, so no external plugin can affect a download. The actual
# path is the verified token-exempt client chain in health.py; advertising a
# reachable bgutil process as usable would be misleading.
PO_TOKEN_PROVIDER_PROBE_TIMEOUT = 1.0

# yt-dlp >= 2026.04 ships an `external n/sig solver` for YouTube
# (upstream PR #14157). Without an installed JavaScript runtime — Deno is
# the documented option — the `web` and `web_safari` clients return empty
# format lists on a growing share of videos. The /health endpoint surfaces
# Deno presence so the downloadHealthPanel can render a "Deno: missing"
# pill when the bundled yt-dlp.exe is recent enough to need it but Deno
# is absent from the system PATH.
#
# Cutoff is the first nightly that flipped the dep from optional to
# load-bearing — pinned conservatively at 2026.04.01 so newer-than-cutoff
# yt-dlps are flagged; older ones (the in-field-stable pre-Deno line)
# don't false-positive on a misconfigured PATH.
DENO_RUNTIME_PROBE_TIMEOUT = 1.5
_DENO_RUNTIME_CACHE_TTL_SECONDS = 60
JS_RUNTIME_CAPABILITY_MARKER = "ASTRA_EJS_RUNTIME_OK"

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def system32_command(name):
    """Absolute path for a Windows system binary, immune to CWD/PATH shadowing.

    CreateProcess resolves a bare argv[0] through the process's current
    working directory before %PATH%, so `powershell` or `schtasks` invoked by
    name can be shadowed by a file dropped where the app happens to run.
    Every managed binary here is already absolute; system binaries must be
    too. PowerShell lives one level deeper than the rest of System32.
    """
    root = Path(os.environ.get('SystemRoot', r'C:\Windows'))
    if name.lower().startswith('powershell'):
        return str(root / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe')
    if not name.lower().endswith('.exe'):
        name = f'{name}.exe'
    return str(root / 'System32' / name)
CREATE_NEW_PROCESS_GROUP = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
CONTROL_CHARS_RE = re.compile(r'[\x00-\x1f\x7f]')
MAX_TEXT_FIELD = 500
MAX_PATH_FIELD = 2048
LOG_MAX_BYTES = 1024 * 1024
_LOG_LOCK = threading.Lock()
# The Qt main thread calls write_persistent_log from _append_log, and the call
# does mkdir + stat + open + write while holding a lock every worker thread
# also wants. One writer thread drains this queue so the GUI never blocks on
# the disk, and a single FIFO keeps the file in the order the lines were
# produced. Bounded so a log storm cannot grow without limit; a full queue
# falls back to writing inline rather than dropping a diagnostic.
_LOG_QUEUE = queue.Queue(maxsize=2048)
_LOG_WRITER_LOCK = threading.Lock()
_LOG_WRITER = None
# One source: the ring has to hold at least what a diagnostics bundle claims
# to include, or the bundle quietly ships fewer entries than it advertises.
_LOG_RING_MAX = DIAGNOSTIC_LOG_ENTRY_LIMIT
_log_ring = __import__('collections').deque(maxlen=_LOG_RING_MAX)
YTDLP_FORBIDDEN_LINK_FLAGS = frozenset({
    # Shortcut files written from remote metadata — CVE-2026-55404.
    '--write-link',
    '--write-url-link',
    '--write-desktop-link',
    '--write-webloc-link',
    # Command execution driven by extractor output — GHSA-69qj-pvh9-c5wg.
    '--exec',
    '--exec-before-download',
    # Credential files and credential-producing commands —
    # GHSA-g3gw-q23r-pgqm.
    '--netrc',
    '--netrc-cmd',
    '--netrc-location',
    # Handing the transfer to an external downloader. Astra Downloader never
    # offers one, and 2026 brought code-execution advisories against two of
    # the common choices (CVE-2026-50574, CVE-2026-50019).
    '--downloader',
    '--external-downloader',
    '--downloader-args',
    '--external-downloader-args',
})


# Applied to every yt-dlp spawn, not to any single builder.
#
# --ignore-config stops configuration *files*; yt-dlp's plugin directories are
# a separate mechanism with their own defaults, so without --no-plugin-dirs
# arbitrary Python under %APPDATA%\yt-dlp\plugins is imported — and executed —
# inside the process this program spawns. Verified 2026-08-06: a marker plugin
# ran under exactly the flags used here, and the debug line read
# "Plugin directories: <path>"; with --no-plugin-dirs it reads
# "none (disabled)". Refusing --exec and the external downloaders at this same
# boundary while leaving that path open would be decorative.
#
# --no-remote-components is belt-and-braces: official builds, which is what
# this program downloads and manages, do not fetch remote components anyway.
#
# Both options require a current yt-dlp. That is already this program's floor:
# requirements.txt pins 2026.12.12 and YouTube extraction needs a build newer
# than YTDLP_EXTERNAL_RUNTIME_CUTOFF regardless.
YTDLP_HARDENING_FLAGS = ('--no-plugin-dirs', '--no-remote-components')


def validate_ytdlp_spawn_args(args):
    """Fail closed if an out-of-policy flag reaches the process boundary.

    Request fields and persisted settings are allowlisted earlier, but this
    final guard also catches future builder regressions and yt-dlp's accepted
    long-option abbreviations. Everything in the denylist either creates files
    or runs commands from remote metadata, or hands the transfer to a process
    this program does not control; each entry names its advisory above.

    This is also where the hardening flags are added, so a yt-dlp invocation
    added later cannot forget them.
    """
    safe_args = list(args)
    for raw_arg in safe_args[1:]:
        if not isinstance(raw_arg, str):
            continue
        option = raw_arg.strip().split('=', 1)[0].casefold()
        if option.startswith('--') and any(
                forbidden.startswith(option) for forbidden in YTDLP_FORBIDDEN_LINK_FLAGS):
            raise ValueError(f'Refusing unsafe yt-dlp flag: {option}')
    missing = [flag for flag in YTDLP_HARDENING_FLAGS if flag not in safe_args]
    return safe_args[:1] + missing + safe_args[1:]


_YTDLP_ACTIVITY = YTDLPActivityRegistry()


def spawn_ytdlp(args, **kwargs):
    """Launch yt-dlp only after applying final process-boundary policy."""
    token = _YTDLP_ACTIVITY.reserve()
    try:
        process = subprocess.Popen(validate_ytdlp_spawn_args(args), **kwargs)
    except Exception:
        _YTDLP_ACTIVITY.release(token)
        raise
    if callable(getattr(process, 'poll', None)):
        _YTDLP_ACTIVITY.attach(token, process)
    else:
        # Test doubles and unusual launch adapters without poll() cannot be
        # observed safely; do not leave a permanent busy marker behind.
        _YTDLP_ACTIVITY.release(token)
    return process


def probe_subscription_uploads(
    url,
    timeout=SUBSCRIPTION_PROBE_TIMEOUT_SECONDS,
    configured_runtime='auto',
    identity_builder=None,
):
    """Read a bounded flat upload listing without downloading media."""
    normalized, error = normalize_url(url)
    if error or not normalized or not is_youtube_url(normalized):
        return [], "Subscriptions must use a YouTube channel or playlist URL."
    args = [
        str(YTDLP_PATH), '--ignore-config', '--color', 'no_color', '--no-warnings',
        '--flat-playlist', '--dump-single-json', '--skip-download',
        # One more than the limit on purpose: the scheduler decides whether a
        # scan saw the WHOLE source by comparing the count against the limit,
        # and asking for exactly the limit makes "the source has 50 uploads"
        # and "the source has 500 and we saw 50" the same observation.
        '--playlist-end', str(SUBSCRIPTION_PROBE_LIMIT + 1),
    ]
    runtime_args = build_javascript_runtime_args(
        probe_javascript_runtime(configured_runtime=configured_runtime)
    )
    identity_args = []
    identity_cleanup = None
    if identity_builder is not None:
        try:
            identity_args, identity_cleanup = identity_builder(normalized)
        except Exception as exc:  # noqa: BLE001
            return [], f"Could not prepare the subscription identity: {exc}"
    args += build_youtube_extractor_args(
        normalized,
        js_runtime_ready=bool(runtime_args),
        signed_in='--cookies' in identity_args,
    )
    args += runtime_args
    args += list(identity_args)
    args.append(normalized)
    try:
        proc = spawn_ytdlp(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding='utf-8',
            errors='replace',
            creationflags=CREATE_NO_WINDOW,
            env=_build_subprocess_env(),
        )
    except Exception as exc:  # noqa: BLE001
        if identity_cleanup:
            identity_cleanup()
        return [], f"Could not start yt-dlp: {exc}"
    try:
        output, error_output = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:
            terminate_process_tree(proc)
        except Exception as error:
            write_persistent_log(
                f"WARNING: subscription probe termination failed: {error}"
            )
        return [], "Timed out while scanning the subscription."
    finally:
        if identity_cleanup:
            identity_cleanup()
        _YTDLP_ACTIVITY.release_process(proc)
    if proc.returncode != 0:
        lines = [line.strip() for line in (error_output or '').splitlines() if line.strip()]
        return [], (lines[-1] if lines else "yt-dlp could not scan the subscription.")[:240]
    try:
        info = json.loads(output or '{}')
    except (TypeError, ValueError):
        return [], "Could not parse yt-dlp output while scanning the subscription."
    if not isinstance(info, dict):
        return [], "yt-dlp returned an invalid subscription listing."
    entries = info.get('entries')
    if not isinstance(entries, list):
        entries = [info] if info.get('id') or info.get('url') else []
    return entries[:SUBSCRIPTION_PROBE_LIMIT + 1], None


def spawn_media_process(args, **kwargs):
    """Launch a server-built media helper command without accepting client flags."""
    return subprocess.Popen(list(args), **kwargs)


def _write_log_record(target, ts, message):
    """Do the actual file work for one line. Never raises."""
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with _LOG_LOCK:
            if target.exists() and target.stat().st_size > LOG_MAX_BYTES:
                backup = target.with_suffix(target.suffix + ".1")
                try:
                    if backup.exists():
                        backup.unlink()
                    target.replace(backup)
                except Exception:
                    # reason: log rotation is optional and the active log remains usable
                    pass
            with open(target, 'a', encoding='utf-8') as f:
                f.write(f"{ts} {message}\n")
    except Exception:
        # reason: persistent diagnostics are best-effort and must never mask application work
        pass


class _LogFlushMarker:
    """Queued behind the pending lines so a waiter learns when they landed."""

    __slots__ = ('event',)

    def __init__(self):
        self.event = threading.Event()


def _drain_log_queue():
    while True:
        record = _LOG_QUEUE.get()
        try:
            if record is None:
                return
            if isinstance(record, _LogFlushMarker):
                record.event.set()
                continue
            _write_log_record(*record)
        finally:
            _LOG_QUEUE.task_done()


def start_log_writer():
    """Start the background log writer once. Returns the thread."""
    global _LOG_WRITER
    with _LOG_WRITER_LOCK:
        if _LOG_WRITER is not None and _LOG_WRITER.is_alive():
            return _LOG_WRITER
        _LOG_WRITER = threading.Thread(
            target=_drain_log_queue, name='astra-log-writer', daemon=True,
        )
        _LOG_WRITER.start()
        return _LOG_WRITER


def flush_persistent_log(timeout=5.0):
    """Wait for queued log lines to reach the file.

    Shutdown and the tests both need a point where the log is on disk; without
    it a daemon writer can be killed with lines still in hand.
    """
    with _LOG_WRITER_LOCK:
        writer = _LOG_WRITER
    if writer is None or not writer.is_alive():
        return True
    marker = _LogFlushMarker()
    try:
        _LOG_QUEUE.put(marker, timeout=timeout)
    except queue.Full:
        return False
    return marker.event.wait(timeout)


def write_persistent_log(message, path=None, *, synchronous=False):
    """Best-effort disk log for diagnostics when the windowed exe has no console.

    ``path`` binds LOG_PATH late so the test suite can redirect the module
    global to a temp file — unit runs used to interleave fabricated failure
    lines ("updater exploded", "disk full") into the REAL
    %LOCALAPPDATA%/AstraDownloader/server.log, poisoning support reads.

    The in-memory ring is updated on the calling thread because the GUI reads
    it immediately; only the file write is handed to the writer thread. Pass
    ``synchronous=True`` where the line has to be on disk before the caller
    continues — the crash handler is the case that matters, since the process
    is about to end.
    """
    try:
        target = Path(LOG_PATH if path is None else path)
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with _LOG_LOCK:
            _log_ring.append({'ts': ts, 'msg': message[:MAX_TEXT_FIELD]})
        if synchronous:
            _write_log_record(target, ts, message)
            return
        writer = start_log_writer()
        if writer is None or not writer.is_alive():
            _write_log_record(target, ts, message)
            return
        try:
            _LOG_QUEUE.put_nowait((target, ts, message))
        except queue.Full:
            # A dropped diagnostic is worse than a slow one.
            _write_log_record(target, ts, message)
    except Exception:
        # reason: persistent diagnostics are best-effort and must never mask application work
        pass


def seed_log_ring(path=None):
    """Restore the bounded in-memory log view from the persisted log tail."""
    try:
        target = Path(LOG_PATH if path is None else path)
        if not target.is_file():
            return 0
        with open(target, 'rb') as stream:
            stream.seek(0, os.SEEK_END)
            size = stream.tell()
            stream.seek(max(0, size - LOG_MAX_BYTES), os.SEEK_SET)
            raw = stream.read()
        lines = raw.decode('utf-8', errors='replace').splitlines()
        entries = []
        for line in lines[-_LOG_RING_MAX:]:
            match = re.match(r'^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s(.*)$', line)
            if match:
                timestamp, message = match.groups()
            else:
                timestamp, message = '', line
            if message:
                entries.append({'ts': timestamp, 'msg': message[:MAX_TEXT_FIELD]})
        with _LOG_LOCK:
            _log_ring.clear()
            _log_ring.extend(entries)
        return len(entries)
    except Exception:
        # reason: a corrupt or locked historical log must not prevent startup
        return 0


def get_recent_log_entries():
    with _LOG_LOCK:
        return list(_log_ring)


def redact_diagnostic_text(value, secrets=None):
    """Return bounded support text without paths, URLs, or secret-shaped values."""
    text = str(value or '')[:DIAGNOSTIC_TEXT_LIMIT]
    for secret in secrets or ():
        secret = str(secret or '')
        if secret:
            text = text.replace(secret, '[redacted secret]')

    replacements = (
        (str(INSTALL_DIR), '%LOCALAPPDATA%\\AstraDownloader'),
        (str(Path.home()), '%USERPROFILE%'),
    )
    for raw, replacement in replacements:
        if raw:
            text = re.sub(re.escape(raw), lambda _match: replacement, text, flags=re.IGNORECASE)

    # Support bundles do not need user/video URLs. Removing the whole value also
    # avoids leaking query tokens, video IDs, channel handles, and local callback
    # parameters while retaining the surrounding failure message.
    text = re.sub(r'https?://[^\s\]\[(){}<>"\']+', '[redacted URL]', text, flags=re.IGNORECASE)
    # Any remaining absolute Windows path is private even when it lives outside
    # the default install/home roots. Stop at common log delimiters.
    text = re.sub(r'(?<![A-Za-z0-9_])[A-Za-z]:\\[^\r\n\t,;]+', '[redacted path]', text)
    text = re.sub(
        r'(?i)\b(authorization|bearer|cookie|set-cookie|token|api[-_ ]?key)\b\s*[:=]?\s*[^\s,;]+',
        lambda match: f"{match.group(1)}=[redacted]",
        text,
    )
    # Long opaque hex/base64url values cover server tokens, API keys, cookie
    # fragments, request IDs, and download UUIDs. Keep short hashes/versions.
    text = re.sub(r'(?i)\b[a-f0-9]{24,}\b', '[redacted identifier]', text)
    text = re.sub(r'\b[A-Za-z0-9_-]{32,}\b', '[redacted identifier]', text)
    return text


def build_diagnostics_bundle(server_running=False, endpoint='', active_downloads=0,
                             completed_downloads=0, recent_logs=None, secrets=None,
                             recent_commands=None):
    """Build the allowlisted, redacted diagnostics payload shown before copy."""
    safe_commands = []
    for entry in list(recent_commands or [])[-DIAGNOSTIC_COMMAND_ENTRY_LIMIT:]:
        if not isinstance(entry, dict):
            continue
        command = redact_diagnostic_text(entry.get('command', ''), secrets=secrets)
        if not command:
            continue
        safe_commands.append({
            'status': clean_text(entry.get('status'), '', 24),
            'command': command[:DIAGNOSTIC_COMMAND_MAX_CHARS],
        })
    safe_logs = []
    for entry in list(recent_logs or [])[-DIAGNOSTIC_LOG_ENTRY_LIMIT:]:
        if not isinstance(entry, dict):
            continue
        message = redact_diagnostic_text(entry.get('msg', ''), secrets=secrets)
        if not message:
            continue
        safe_logs.append({
            'timestamp': clean_text(entry.get('ts'), '', 32),
            'message': message,
        })
    return {
        'schemaVersion': 1,
        'application': {
            'name': APP_NAME,
            'version': APP_VERSION,
        },
        'service': {
            'state': 'running' if server_running else 'stopped',
            'endpoint': clean_text(endpoint, '', 128),
            'activeDownloads': max(0, int(active_downloads or 0)),
            'completedThisSession': max(0, int(completed_downloads or 0)),
        },
        'dependencies': {
            'ytDlpInstalled': managed_binary_usable(YTDLP_PATH),
            'ffmpegInstalled': managed_binary_usable(FFMPEG_PATH),
            'denoInstalled': DENO_PATH.exists() or bool(shutil.which('deno')),
        },
        'recentLog': safe_logs,
        'recentCommands': safe_commands,
    }


def log_crash(context="Unhandled exception"):
    try:
        write_persistent_log(
            f"{context}\n{traceback.format_exc()}", CRASH_LOG_PATH, synchronous=True,
        )
    except Exception:
        # reason: crash logging must not replace the original unhandled exception
        pass


_native_crash_log = None
_native_trace_path = None
NATIVE_TRACE_PREFIX = 'native-trace-'


def _carry_over_native_traces(crash_log):
    """Move what a run that died left in its native trace into the crash log.

    A copy that is still running holds its trace open, and Windows won't
    rename an open file, so a second launch leaves the live copy's alone.
    """
    for trace in sorted(crash_log.parent.glob(f'{NATIVE_TRACE_PREFIX}*.log')):
        claimed = trace.with_name(f'.{trace.name}.{uuid.uuid4().hex}.claim')
        try:
            os.replace(trace, claimed)
        except OSError:
            # reason: a running copy still holds this trace open
            continue
        try:
            text = claimed.read_text(encoding='utf-8', errors='replace').strip()
            if text:
                stamp = datetime.fromtimestamp(claimed.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')
                with open(crash_log, 'a', encoding='utf-8') as out:
                    out.write(
                        f'Native fault in a run that ended without exiting normally '
                        f'(trace last written {stamp}):\n{text}\n\n'
                    )
        except OSError as error:
            write_persistent_log(f'Could not move a native crash trace into the crash log: {error}')
            try:
                os.replace(claimed, trace)
            except OSError:
                # reason: the claimed copy stays beside the log; losing the trace is the one outcome to avoid
                pass
            continue
        claimed.unlink(missing_ok=True)


def enable_native_crash_trace(path=None):
    """Keep every thread's Python stack for a native fault.

    An access violation inside Python or Qt ends a windowed build with no
    traceback anywhere; Windows Error Reporting keeps only a module name and
    an offset. CPython's handler also writes up exceptions their own code goes
    on to handle: on 2026-12-15 COM's 0x8001010D put "Windows fatal exception"
    in crash.log while the app kept running. So the stacks go to a trace file
    of this process's own, a run that exits normally deletes it, and the next
    start moves a dead run's trace into the crash log.
    """
    global _native_crash_log, _native_trace_path
    if _native_crash_log is not None:
        return True
    target = Path(path or CRASH_LOG_PATH)
    trace = target.with_name(f'{NATIVE_TRACE_PREFIX}{os.getpid()}.log')
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        _carry_over_native_traces(target)
        handle = open(trace, 'w', encoding='utf-8')
    except OSError as error:
        write_persistent_log(f'Native crash tracing is off: {error}')
        return False
    faulthandler.enable(file=handle, all_threads=True)
    _native_crash_log = handle
    _native_trace_path = trace
    atexit.register(discard_native_trace)
    return True


def discard_native_trace():
    """End native tracing for a run that is exiting on purpose.

    Anything the trace caught was handled, or the process wouldn't be here.
    """
    global _native_crash_log, _native_trace_path
    handle, trace = _native_crash_log, _native_trace_path
    if handle is None:
        return
    _native_crash_log = _native_trace_path = None
    try:
        faulthandler.disable()
        handle.close()
        trace.unlink(missing_ok=True)
    except OSError:
        # reason: a trace left behind is carried into the crash log at the next start, the safe direction
        pass


def report_fatal_error(context="Fatal startup error"):
    """Tell the user a windowed build died, then leave a non-zero exit code.

    A packaged build has no console. Without this, a startup failure means
    double-clicking the icon does nothing at all, forever, with the only
    evidence in a log file the user has no reason to know exists.
    """
    log_crash(context)
    message = (
        f"{APP_NAME} could not start.\n\n{context}\n\n"
        f"Details were written to:\n{CRASH_LOG_PATH}"
    )
    if sys.platform == 'win32':
        try:
            import ctypes

            # MB_OK | MB_ICONERROR | MB_SETFOREGROUND
            ctypes.windll.user32.MessageBoxW(None, message, APP_NAME, 0x10 | 0x10000)
        except Exception:
            # reason: the crash log is already written; a failed dialog must
            # not replace the original error
            pass
    else:
        sys.stderr.write(message + "\n")


def install_unhandled_exception_hooks(notify=None):
    """Route exceptions that escape a slot to the crash log and the user.

    Qt calls slots from C++, so an exception raised inside one unwinds into
    the event loop and, since Qt 6, aborts the process. Without a hook there
    is no traceback anywhere — not even in the log.
    """
    previous = sys.excepthook

    def hook(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            previous(exc_type, exc_value, exc_traceback)
            return
        try:
            # Synchronous: the process is about to end and a daemon writer
            # dies with lines still in hand.
            write_persistent_log(
                "Unhandled exception\n"
                + "".join(traceback.format_exception(exc_type, exc_value, exc_traceback)),
                CRASH_LOG_PATH,
                synchronous=True,
            )
        except Exception:
            # reason: reporting must never replace the exception being reported
            pass
        if callable(notify):
            try:
                notify(f"{exc_type.__name__}: {exc_value}")
            except Exception:
                # reason: the in-app notice is best effort
                pass
        previous(exc_type, exc_value, exc_traceback)

    sys.excepthook = hook
    # PyQt routes slot exceptions through sys.excepthook only when this is
    # left alone; assigning it explicitly keeps the behaviour if a future
    # PyQt release changes the default.
    threading.excepthook = lambda args: hook(
        args.exc_type, args.exc_value, args.exc_traceback
    )
    return hook


# Windows refuses to replace a file while anything holds it open, and an
# antivirus scanner opens a freshly written executable to scan it. Those holds
# clear within a second or two, so a replace that meets one is tried again
# before it counts as a failed update (the yt-dlp rollback copy hit this on
# 2026-11-26 and 2026-12-12, and the next day's attempt went through untouched).
_FILE_IN_USE_WINERRORS = (5, 32)  # ERROR_ACCESS_DENIED, ERROR_SHARING_VIOLATION
_FILE_IN_USE_RETRY_DELAYS = (0.1, 0.25, 0.5, 1.0, 2.0)


def _retry_while_file_in_use(action):
    """Run ``action``, trying again while Windows reports the file held open."""
    for delay in (*_FILE_IN_USE_RETRY_DELAYS, None):
        try:
            return action()
        except OSError as exc:
            if delay is None or getattr(exc, 'winerror', None) not in _FILE_IN_USE_WINERRORS:
                raise
            time.sleep(delay)


def _durable_replace(source, destination):
    """Replace a file and flush the rename when it carries update state."""
    source = Path(source)
    destination = Path(destination)
    if os.name == 'nt':
        import ctypes
        move_file_ex = ctypes.WinDLL('kernel32', use_last_error=True).MoveFileExW
        move_file_ex.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
        move_file_ex.restype = ctypes.c_bool
        flags = 0x00000001 | 0x00000008  # MOVEFILE_REPLACE_EXISTING | WRITE_THROUGH

        def move():
            if not move_file_ex(str(source), str(destination), flags):
                raise ctypes.WinError(ctypes.get_last_error())

        _retry_while_file_in_use(move)
        return
    os.replace(source, destination)
    try:
        directory_fd = os.open(str(destination.parent), os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)


def atomic_copy_verified(source, destination):
    """Copy one file through a sibling temporary and verify byte identity.

    Update recovery depends on the backup remaining usable after a crash.  A
    normal ``copy2`` can leave a truncated destination, so copy, fsync, hash,
    and only then atomically replace the retained backup.
    """
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    source_digest = _compute_sha256(source)
    if not source_digest:
        raise RuntimeError(f'Could not verify source file {source.name}.')
    tmp = destination.with_name(f'.{destination.name}.{uuid.uuid4().hex}.tmp')
    try:
        with open(source, 'rb') as src, open(tmp, 'wb') as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        copied_digest = _compute_sha256(tmp)
        if copied_digest != source_digest:
            raise RuntimeError(f'Backup verification failed for {source.name}.')
        _retry_while_file_in_use(lambda: os.replace(tmp, destination))
        return source_digest
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            # reason: atomic-copy scratch cleanup is best-effort after replacement or failure
            pass


def download_file_atomic(url, path, timeout=60, chunk_size=65536, progress_cb=None,
                         max_bytes=HELPER_DOWNLOAD_MAX_BYTES):
    """Download with atomic replacement.

    progress_cb(downloaded_bytes, total_bytes_or_None) is fired roughly each
    chunk when supplied. It MUST be cheap and thread-safe — the caller is
    responsible for marshaling back to Qt.

    max_bytes caps the stream (audit fix): the byte count is checked while
    streaming so a server that lies about (or omits) content-length cannot
    fill the disk; on breach the partial temp file is removed and a
    RuntimeError raised before any SHA-256 verification would run.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.download")
    try:
        with first_party_http_get(url, stream=True, timeout=timeout) as r:
            r.raise_for_status()
            total = None
            try:
                total = int(r.headers.get('content-length', '') or 0) or None
            except (TypeError, ValueError):
                total = None
            if max_bytes and total and total > max_bytes:
                raise RuntimeError(
                    f"Download too large: server advertises {total} bytes "
                    f"(limit {max_bytes})"
                )
            downloaded = 0
            last_cb = 0.0
            with open(tmp, 'wb') as f:
                for chunk in r.iter_content(chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if max_bytes and downloaded > max_bytes:
                            raise RuntimeError(
                                f"Download exceeded the {max_bytes} byte limit; aborted"
                            )
                        if progress_cb is not None:
                            now = time.monotonic()
                            # Throttle to ~10 Hz so very fast downloads don't
                            # flood the Qt event loop with progress signals.
                            if now - last_cb > 0.1:
                                last_cb = now
                                try:
                                    progress_cb(downloaded, total)
                                except Exception:
                                    # reason: progress reporting must never
                                    # abort a successful download.
                                    pass
                f.flush()
                os.fsync(f.fileno())
            if progress_cb is not None:
                try:
                    progress_cb(downloaded, total)
                except Exception:
                    # reason: the final progress notification is advisory after bytes are durable
                    pass
        if tmp.stat().st_size <= 0:
            raise RuntimeError("Downloaded file was empty")
        os.replace(tmp, path)
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except Exception:
            # reason: atomic-download scratch cleanup is best-effort after replacement or failure
            pass


def copy_stream_limited(source, destination, max_bytes, chunk_size=1024 * 1024):
    """Copy a binary stream while enforcing a hard byte ceiling."""
    if not isinstance(max_bytes, int) or isinstance(max_bytes, bool) or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    copied = 0
    while True:
        # Read at most one byte beyond the remaining allowance so an
        # over-limit stream is detected without buffering an oversized chunk.
        chunk = source.read(min(chunk_size, max_bytes - copied + 1))
        if not chunk:
            return copied
        copied += len(chunk)
        if copied > max_bytes:
            raise RuntimeError(f"Extracted file exceeded the {max_bytes} byte limit")
        destination.write(chunk)


def extract_archive_executable_atomic(archive_path, destination, executable_name,
                                      max_bytes=HELPER_DOWNLOAD_MAX_BYTES):
    """Extract one exact executable basename through an atomic temporary.

    Release archives are verified by their callers before this function runs,
    but their expanded size and member layout remain untrusted.  Requiring one
    exact basename prevents suffix lookalikes and ambiguity; checking both the
    declared and streamed sizes prevents compressed archive expansion from
    filling the disk.
    """
    import zipfile

    archive_path = Path(archive_path)
    destination = Path(destination)
    expected_name = str(executable_name).casefold()
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(f".{destination.name}.{uuid.uuid4().hex}.extract")
    try:
        with zipfile.ZipFile(archive_path) as zf:
            candidates = []
            for info in zf.infolist():
                normalized = info.filename.replace('\\', '/').rstrip('/')
                basename = normalized.rsplit('/', 1)[-1].casefold()
                if not info.is_dir() and basename == expected_name:
                    candidates.append(info)
            if not candidates:
                raise RuntimeError(f"{executable_name} was not found in the downloaded archive")
            if len(candidates) != 1:
                raise RuntimeError(
                    f"Downloaded archive contains multiple {executable_name} entries"
                )
            member = candidates[0]
            if member.file_size <= 0:
                raise RuntimeError(f"{executable_name} in archive was empty")
            if member.file_size > max_bytes:
                raise RuntimeError(
                    f"{executable_name} expands to {member.file_size} bytes "
                    f"(limit {max_bytes})"
                )
            with zf.open(member) as src, open(tmp, 'wb') as dst:
                copied = copy_stream_limited(src, dst, max_bytes=max_bytes)
                dst.flush()
                os.fsync(dst.fileno())
            if copied <= 0:
                raise RuntimeError(f"{executable_name} in archive was empty")
        os.replace(tmp, destination)
        return destination
    finally:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            # reason: archive scratch cleanup is best-effort after replacement or failure
            pass


def extract_archive_directory_atomic(archive_path, destination,
                                     executable_name,
                                     max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
                                     allow_empty_files=False):
    """Install a verified runtime archive while retaining its sibling DLLs.

    ``extract_archive_executable_atomic`` is intentionally limited to one
    file, which is right for ffmpeg and Deno. whisper.cpp ships a CLI beside
    several DLLs, so extract the one directory containing the named CLI. The
    archive is still treated as untrusted: traversal, absolute names,
    symlinks, ambiguous executables, and expanded-size abuse are rejected
    before the live runtime directory is replaced.
    """
    import zipfile

    archive_path = Path(archive_path)
    destination = Path(destination)
    expected_name = str(executable_name).casefold()
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp_root = destination.parent / f'.{destination.name}.{uuid.uuid4().hex}.extract'
    backup = destination.parent / f'.{destination.name}.{uuid.uuid4().hex}.old'
    candidates = []
    expanded = 0
    moved_old = False
    try:
        with zipfile.ZipFile(archive_path) as zf:
            for info in zf.infolist():
                raw_name = str(info.filename or '').replace('\\', '/')
                if (
                    not raw_name or raw_name.startswith('/')
                    or re.match(r'^[A-Za-z]:', raw_name)
                ):
                    raise RuntimeError('Downloaded runtime archive contained an absolute path')
                parts = tuple(part for part in raw_name.split('/') if part not in ('', '.'))
                if not parts or '..' in parts:
                    raise RuntimeError('Downloaded runtime archive contained a traversal path')
                target = tmp_root.joinpath(*parts)
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                mode = (int(info.external_attr) >> 16) & 0xFFFF
                if stat.S_ISLNK(mode):
                    raise RuntimeError('Downloaded runtime archive contained a symlink')
                if info.file_size <= 0 and not allow_empty_files:
                    raise RuntimeError(f'Runtime archive member {raw_name} was empty')
                member_size = int(info.file_size)
                if expanded + member_size > max_bytes:
                    raise RuntimeError(
                        f'Runtime archive expands beyond the {max_bytes} byte limit'
                    )
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info) as source, open(target, 'wb') as stream:
                    copied = copy_stream_limited(
                        source, stream, max_bytes=max_bytes - expanded
                    )
                    stream.flush()
                    os.fsync(stream.fileno())
                if copied != member_size:
                    raise RuntimeError(f'Runtime archive member {raw_name} was truncated')
                expanded += member_size
                if target.name.casefold() == expected_name:
                    candidates.append(target)
        if len(candidates) != 1:
            raise RuntimeError(
                f'Downloaded runtime archive must contain exactly one {executable_name}'
            )
        source_dir = candidates[0].parent
        if destination.exists():
            os.replace(destination, backup)
            moved_old = True
        os.replace(source_dir, destination)
        if moved_old:
            shutil.rmtree(backup, ignore_errors=True)
            moved_old = False
        return destination / executable_name
    except Exception:
        if moved_old and not destination.exists() and backup.exists():
            try:
                os.replace(backup, destination)
                moved_old = False
            except OSError:
                # reason: recovery is best-effort; the old verified runtime
                # is preferable to leaving a half-extracted directory
                pass
        raise
    finally:
        shutil.rmtree(tmp_root, ignore_errors=True)
        if not moved_old:
            shutil.rmtree(backup, ignore_errors=True)


def replace_directory_with_copy(source, destination):
    """Copy one folder over another, swapping the copy in whole.

    The whisper.cpp runtime is a CLI plus the DLLs it was built with, so its
    rollback copy is the folder rather than one executable. The copy is
    staged beside the destination and swapped in with renames, the way
    ``extract_archive_directory_atomic`` installs it, so a failure leaves
    the previous folder in place.
    """
    source = Path(source)
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    staged = destination.parent / f'.{destination.name}.{uuid.uuid4().hex}.extract'
    backup = destination.parent / f'.{destination.name}.{uuid.uuid4().hex}.old'
    moved_old = False
    try:
        shutil.copytree(source, staged)
        if destination.exists():
            os.replace(destination, backup)
            moved_old = True
        os.replace(staged, destination)
        if moved_old:
            shutil.rmtree(backup, ignore_errors=True)
            moved_old = False
        return destination
    except Exception:
        if moved_old and not destination.exists() and backup.exists():
            try:
                os.replace(backup, destination)
                moved_old = False
            except OSError:
                # reason: recovery is best-effort; the previous folder stays
                # under its .old name rather than being deleted
                pass
        raise
    finally:
        shutil.rmtree(staged, ignore_errors=True)
        if not moved_old:
            shutil.rmtree(backup, ignore_errors=True)


# ── v1.2.0 helpers: SHA-256 verification, path confinement, rate limiting ──
def _compute_sha256(path, chunk_size=65536):
    """Return lowercase hex SHA-256 of a file's contents, or None on error."""
    import hashlib
    try:
        h = hashlib.sha256()
        with open(path, 'rb') as f:
            for chunk in iter(lambda: f.read(chunk_size), b''):
                h.update(chunk)
        return h.hexdigest().lower()
    except Exception as e:
        write_persistent_log(f"SHA-256 compute failed for {path}: {e}")
        return None


def _parse_sha256_sums(body, target_asset=None):
    """Parse a SHA256SUMS-style document.

    Supports these formats:
      <hex>  <filename>
      <hex> *<filename>
      <hex>
      a PowerShell Get-FileHash block: Algorithm / Hash / Path lines

    Deno publishes the last one. Without it the digest for
    deno-x86_64-pc-windows-msvc.zip could not be read at all, so verification
    refused the runtime and Deno could never be provisioned.

    Returns the hex digest for target_asset, or the single digest if the file
    contains exactly one entry with no filename and no asset selector was
    supplied.
    """
    if not body:
        return None
    body = body.strip()
    if not body:
        return None
    # Single-line "<hex>" sidecar (some ffmpeg-builds assets ship this form).
    # A bare digest cannot prove which asset it belongs to, so it is only
    # safe when the caller has no asset selector to enforce.
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    if len(lines) == 1 and re.fullmatch(r'[0-9A-Fa-f]{64}', lines[0]):
        return None if target_asset else lines[0].lower()
    for line in lines:
        # Tolerate "<hex>  <name>" and "<hex> *<name>" variants.
        m = re.match(r'^([0-9A-Fa-f]{64})\s+\*?(.+)$', line)
        if not m:
            continue
        digest, name = m.group(1).lower(), m.group(2).strip()
        if target_asset and Path(name).name != target_asset:
            continue
        return digest
    return _parse_get_filehash_block(lines, target_asset)


def _parse_get_filehash_block(lines, target_asset=None):
    """Read a PowerShell Get-FileHash sidecar.

    Deno's `<asset>.zip.sha256sum` is the console rendering of that cmdlet, so
    the digest and the filename arrive on separate lines and the path is a
    Windows build-agent path. Pairs are built per block — a Path line closes
    the Hash line above it — because a sidecar covering two assets would
    otherwise let a last-wins scan hand one asset's digest to the other.
    """
    pairs = []
    pending = None
    for line in lines:
        match = re.match(r'^Hash\s*:\s*([0-9A-Fa-f]{64})$', line)
        if match:
            pending = match.group(1).lower()
            continue
        match = re.match(r'^Path\s*:\s*(.+)$', line)
        if match and pending:
            pairs.append((pending, PureWindowsPath(match.group(1).strip()).name))
            pending = None
    if not pairs:
        return None
    if not target_asset:
        # No selector to enforce, so a single unambiguous block is the answer
        # and anything else cannot be resolved.
        return pairs[0][0] if len(pairs) == 1 else None
    for digest, named in pairs:
        if named == target_asset:
            return digest
    return None


def fetch_expected_sha256(sidecar_url, target_asset=None, timeout=15):
    """Best-effort checksum fetch. Returns None when the sidecar is missing,
    malformed, or the request fails — caller decides whether to hard-fail."""
    try:
        with first_party_http_get(sidecar_url, stream=True, timeout=timeout) as r:
            if r.status_code != 200:
                return None
            try:
                advertised = int(r.headers.get('content-length', '') or 0)
            except (TypeError, ValueError):
                advertised = 0
            if advertised > CHECKSUM_SIDECAR_MAX_BYTES:
                return None
            body = bytearray()
            for chunk in r.iter_content(4096):
                if not chunk:
                    continue
                body.extend(chunk)
                if len(body) > CHECKSUM_SIDECAR_MAX_BYTES:
                    return None
            text = body.decode('utf-8', errors='replace')
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            if (
                target_asset
                and len(lines) == 1
                and re.fullmatch(r'[0-9A-Fa-f]{64}', lines[0])
            ):
                # A URL-specific .sha256/.sha256sum sidecar can identify its
                # payload by filename; a generic manifest cannot.
                sidecar_name = Path(urlparse(sidecar_url).path).name
                for suffix in ('.sha256sum', '.sha256', '.sha256.txt'):
                    if sidecar_name.endswith(suffix):
                        sidecar_name = sidecar_name[:-len(suffix)]
                        break
                if sidecar_name != target_asset:
                    return None
                return lines[0].lower()
            return _parse_sha256_sums(text, target_asset=target_asset)
    except Exception:
        # reason: a best-effort checksum fetch; the caller decides whether a missing digest is fatal
        return None


def verify_file_sha256(path, expected_hex):
    """Raise RuntimeError on mismatch, return True on success, False when
    expected_hex is missing so callers can decide whether to fail closed."""
    if not expected_hex:
        return False
    expected = expected_hex.strip().lower()
    if not re.fullmatch(r'[0-9a-f]{64}', expected):
        return False
    actual = _compute_sha256(path)
    if actual is None:
        raise RuntimeError(f"Could not hash {path} for integrity verification")
    if actual != expected:
        raise RuntimeError(
            f"SHA-256 mismatch for {Path(path).name}: "
            f"expected {expected[:12]}…, got {actual[:12]}…. "
            "Delete the downloaded file and retry setup."
        )
    return True


def download_verified_file_atomic(url, path, expected_hex, **download_kwargs):
    """Download, verify, and activate a managed file transactionally.

    ``download_file_atomic`` makes a complete download durable, but its
    destination is still live before a caller can perform integrity checks.
    Managed binaries therefore download into a fresh sibling staging path;
    only a successful digest check can replace the installed file.  If the
    fetch or verification fails, an existing installed file is untouched.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name(f'.{path.name}.{uuid.uuid4().hex}.verified')
    try:
        download_file_atomic(url, staged, **download_kwargs)
        if not verify_file_sha256(staged, expected_hex):
            raise RuntimeError(
                f"Could not verify downloaded file {path.name}; refusing to install it."
            )
        _durable_replace(staged, path)
        return path
    finally:
        try:
            staged.unlink(missing_ok=True)
        except OSError:
            # reason: failed staging cleanup may race with antivirus
            pass


def cleanup_stale_cookie_jars(older_than_seconds=300):
    return _owned_cleanup_stale_cookie_jars(
        INSTALL_DIR,
        older_than_seconds=older_than_seconds,
        clock=time.time,
    )


def _run_captured(args, timeout=5):
    return _owned_run_captured(
        args,
        timeout=timeout,
        runner=subprocess.run,
        creationflags=CREATE_NO_WINDOW,
    )


_ytdlp_version_probe = ExecutableVersionProbe(
    path=lambda: YTDLP_PATH,
    args=('--version',),
    parser=parse_ytdlp_version_output,
    runner=lambda args: _run_captured(args),
    clock=lambda: time.time(),
)
_ffmpeg_version_probe = ExecutableVersionProbe(
    path=lambda: FFMPEG_PATH,
    args=('-version',),
    parser=parse_ffmpeg_version_output,
    runner=lambda args: _run_captured(args),
    clock=lambda: time.time(),
)


def get_ytdlp_version(force=False):
    return _ytdlp_version_probe.get(force=force)


_impersonate_targets_probe = ImpersonateTargetsProbe(
    path=lambda: YTDLP_PATH,
    runner=lambda args: _run_captured(args, timeout=20),
    clock=lambda: time.time(),
)


def probe_impersonate_targets(force=False):
    """Browser fingerprints the installed yt-dlp can actually imitate."""
    return _impersonate_targets_probe.get(force=force)


# Listing every extractor is far slower than listing impersonation targets, so
# this one gets a long timeout and a long TTL: the answer only changes when
# yt-dlp itself is replaced.
_extractor_list_probe = ExtractorListProbe(
    path=lambda: YTDLP_PATH,
    runner=lambda args: _run_captured(args, timeout=EXTRACTOR_LIST_TIMEOUT_SECONDS),
    clock=lambda: time.time(),
)


def probe_extractor_list(force=False):
    """Every site the installed yt-dlp has an extractor for."""
    return _extractor_list_probe.get(force=force)


def reset_extractor_list_cache():
    """Forget the extractor list after the yt-dlp binary is replaced."""
    _extractor_list_probe.reset()


def reset_impersonate_targets_cache():
    _impersonate_targets_probe.reset()


def probe_po_token_provider(force=False, timeout=PO_TOKEN_PROVIDER_PROBE_TIMEOUT):
    """Return no usable provider while yt-dlp plugin loading is disabled."""
    return None


def reset_po_token_provider_cache():
    # Kept as a no-op for callers that reset all readiness probes between
    # tests or after a setup run. There is no network probe to cache anymore.
    return None


# Deno (or other external JS runtime) presence probe + cutoff
# evaluation for the bundled yt-dlp.exe.
_deno_runtime_cache = {'value': None, 'checked_at': 0.0}
_DENO_RUNTIME_CACHE_LOCK = threading.Lock()


class DenoProvisionError(RuntimeError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


_last_deno_provision_error = {'code': None, 'message': ''}


def _set_deno_provision_error(code=None, message=''):
    _last_deno_provision_error['code'] = code
    _last_deno_provision_error['message'] = str(message or '')


def get_last_deno_provision_error():
    return dict(_last_deno_provision_error)


def _parse_deno_version(output):
    return _owned_parse_javascript_runtime_version('deno', output)


def _is_deno_version_supported(version):
    return _owned_javascript_runtime_supported(
        'deno', version, deno_min=DENO_MIN_VERSION, node_min=NODE_MIN_VERSION
    ) and _owned_javascript_runtime_security_supported(
        'deno', version, deno_security_min=DENO_SECURITY_MIN_VERSION,
    )


def _deno_version_floor_reason(version):
    if not _owned_javascript_runtime_supported(
        'deno', version, deno_min=DENO_MIN_VERSION, node_min=NODE_MIN_VERSION
    ):
        return 'runtime'
    if not _owned_javascript_runtime_security_supported(
        'deno', version, deno_security_min=DENO_SECURITY_MIN_VERSION,
    ):
        return 'security'
    return None


def _probe_deno_binary_version(deno_path):
    output = _run_captured([str(deno_path), '--version'], timeout=DENO_RUNTIME_PROBE_TIMEOUT)
    return _parse_deno_version(output)


def _parse_javascript_runtime_version(runtime, output):
    return _owned_parse_javascript_runtime_version(runtime, output)


def _javascript_runtime_supported(runtime, version):
    return _owned_javascript_runtime_supported(
        runtime, version, deno_min=DENO_MIN_VERSION, node_min=NODE_MIN_VERSION
    )


def _probe_javascript_execution(runtime, executable):
    return _owned_probe_javascript_execution(
        runtime,
        executable,
        runner=lambda args, timeout: _run_captured(args, timeout=timeout),
        marker=JS_RUNTIME_CAPABILITY_MARKER,
        timeout=DENO_RUNTIME_PROBE_TIMEOUT,
    )


def _javascript_runtime_candidates(configured_runtime):
    candidates = []
    if configured_runtime in {'auto', 'deno'}:
        if DENO_PATH.exists():
            candidates.append(('deno', str(DENO_PATH), 'bundled'))
        system_deno = shutil.which('deno')
        if system_deno and all(path != system_deno for _runtime, path, _source in candidates):
            candidates.append(('deno', system_deno, 'system'))
    if configured_runtime in {'auto', 'node'}:
        system_node = shutil.which('node')
        if system_node:
            candidates.append(('node', system_node, 'system'))
    if configured_runtime in {'auto', 'quickjs'}:
        # Last, matching yt-dlp's own priority (deno > node > quickjs). Only
        # the copy this app provisioned is offered: it is pinned to a digest
        # and verified end-to-end, which nothing on PATH is.
        if managed_binary_usable(QUICKJS_PATH):
            candidates.append(('quickjs', str(QUICKJS_PATH), 'bundled'))
    return candidates


def _evaluate_javascript_runtime(runtime, path, source):
    return _owned_evaluate_javascript_runtime(
        runtime,
        path,
        source,
        runner=lambda args, timeout: _run_captured(args, timeout=timeout),
        marker=JS_RUNTIME_CAPABILITY_MARKER,
        timeout=DENO_RUNTIME_PROBE_TIMEOUT,
        deno_min=DENO_MIN_VERSION,
        node_min=NODE_MIN_VERSION,
        deno_security_min=DENO_SECURITY_MIN_VERSION,
    )


def provision_deno(config=None):
    """Download Deno into DENO_DIR if not already present.

    Returns the path to the provisioned deno.exe, or None on failure.
    Follows the same atomic-download pattern as yt-dlp and ffmpeg.
    """
    _set_deno_provision_error()
    if DENO_PATH.exists():
        version = _probe_deno_binary_version(DENO_PATH)
        floor_reason = _deno_version_floor_reason(version)
        if floor_reason is None:
            return str(DENO_PATH)
        if version and managed_binary_pin_for(config, 'deno') == version:
            # A pin cannot hold a runtime below the security floor — the pin
            # setter refuses that — so reaching here means the *floor* moved
            # after the pin was stored. Say so and keep the user's choice
            # rather than silently replacing what they froze.
            write_persistent_log(
                f"Deno {version} is pinned and now below the "
                f"{floor_reason} floor; not replacing it."
            )
            return str(DENO_PATH)
        floor_label = 'security' if floor_reason == 'security' else 'runtime'
        write_persistent_log(
            f"Bundled Deno {version or 'unknown'} is below the {floor_label} floor; refreshing"
        )
    retain_managed_binary_rollback('deno')
    DENO_DIR.mkdir(parents=True, exist_ok=True)
    tmp_zip = DENO_DIR / f'.deno.{uuid.uuid4().hex}.zip'
    try:
        expected_hash = fetch_expected_sha256(DENO_SHA256_URL, target_asset=DENO_SHA256_ASSET)
        if not expected_hash:
            raise DenoProvisionError(
                'deno-sha256-sidecar-missing',
                'Deno checksum sidecar was missing or malformed; refusing to extract an unverified runtime.',
            )
        with first_party_http_get(DENO_ZIP_URL, stream=True, timeout=120) as r:
            r.raise_for_status()
            total_bytes = 0
            with open(tmp_zip, 'wb') as f:
                for chunk in r.iter_content(65536):
                    if chunk:
                        f.write(chunk)
                        total_bytes += len(chunk)
                        if total_bytes > HELPER_DOWNLOAD_MAX_BYTES:
                            raise RuntimeError('Deno archive exceeded size limit')
                f.flush()
                os.fsync(f.fileno())
        if tmp_zip.stat().st_size <= 0:
            raise RuntimeError('Downloaded Deno archive was empty')
        try:
            verify_file_sha256(tmp_zip, expected_hash)
        except RuntimeError as e:
            try:
                tmp_zip.unlink(missing_ok=True)
            except OSError:
                # reason: failed archive cleanup may race with antivirus or another recovery pass
                pass
            raise DenoProvisionError('deno-sha256-verification-failed', str(e))
        extract_archive_executable_atomic(
            tmp_zip, DENO_PATH, 'deno.exe', max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
        )
        installed_version = _probe_deno_binary_version(DENO_PATH)
        floor_reason = _deno_version_floor_reason(installed_version)
        if floor_reason is not None:
            try:
                DENO_PATH.unlink(missing_ok=True)
            except OSError:
                # reason: invalid provisioned runtime cleanup is best-effort before reporting failure
                pass
            raise DenoProvisionError(
                'deno-runtime-unsupported',
                (
                    f"Provisioned Deno {installed_version or 'unknown'} is below "
                    f"the {floor_reason} floor."
                ),
            )
        reset_deno_runtime_cache()
        return str(DENO_PATH)
    except DenoProvisionError as e:
        _set_deno_provision_error(e.code, str(e))
        write_persistent_log(f"Deno provisioning failed: {e}")
        return None
    except Exception as e:
        _set_deno_provision_error('deno-provision-failed', str(e))
        write_persistent_log(f"Deno provisioning failed: {e}")
        return None
    finally:
        try:
            tmp_zip.unlink(missing_ok=True)
        except OSError:
            # reason: temporary runtime archive cleanup is best-effort during every exit path
            pass


def provision_quickjs():
    """Fetch the pinned QuickJS build into QUICKJS_DIR if it is not there.

    Returns the path to a verified qjs.exe, or None. This is the runtime the
    app can obtain on its own: a 2 MB executable against Deno's 40 MB
    archive, so it is what "YouTube works without installing anything" rests
    on. Deno stays the preferred runtime when it is present.

    Unlike Deno's, the expected digest is pinned in source rather than read
    from a published sidecar — quickjs-ng ships no checksum asset, and a
    digest that travels with the code is not something the release host can
    change. The consequence is that bumping QUICKJS_VERSION requires bumping
    QUICKJS_SHA256 in the same commit; a test refuses a mismatched pair.
    """
    if managed_binary_usable(QUICKJS_PATH):
        version = _probe_quickjs_binary_version(QUICKJS_PATH)
        if version and _compare_semver(version, QUICKJS_MIN_VERSION) >= 0:
            return str(QUICKJS_PATH)
        write_persistent_log(
            f"Provisioned QuickJS {version or 'unknown'} is below required "
            f"{QUICKJS_MIN_VERSION}; refreshing"
        )
    QUICKJS_DIR.mkdir(parents=True, exist_ok=True)
    retain_managed_binary_rollback('quickjs')
    try:
        download_verified_file_atomic(
            QUICKJS_EXE_URL, QUICKJS_PATH, QUICKJS_SHA256,
            timeout=120, max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
        )
    except Exception as error:
        write_persistent_log(f"QuickJS provisioning failed: {error}")
        return None
    reset_deno_runtime_cache()
    return str(QUICKJS_PATH)


def chosen_whisper_model(config=None):
    """The model key picked in Settings, or tiny for anything unknown."""
    getter = getattr(config, 'get', None)
    key = str(getter('TranscriptionModel', 'tiny') if callable(getter) else 'tiny')
    return key if key in WHISPER_MODELS else 'tiny'


def whisper_model_file(key):
    """Where one offered model lives. Tiny keeps its historical path."""
    if key == 'tiny' or key not in WHISPER_MODELS:
        return WHISPER_MODEL_PATH
    return WHISPER_MODEL_PATH.with_name(WHISPER_MODELS[key]['name'])


def whisper_model_url(key):
    """The pinned download URL for one offered model."""
    if key == 'tiny' or key not in WHISPER_MODELS:
        return WHISPER_MODEL_URL
    return (
        'https://huggingface.co/ggerganov/whisper.cpp/resolve/'
        f"{WHISPER_MODEL_REVISION}/{WHISPER_MODELS[key]['name']}?download=true"
    )


def usable_whisper_model(config=None):
    """The model transcription runs with.

    The chosen one once it is on disk, otherwise whichever pinned model is
    still there, so a switch whose fetch failed keeps transcribing with the
    model it was meant to replace.
    """
    chosen = chosen_whisper_model(config)
    for key in [chosen] + [key for key in WHISPER_MODELS if key != chosen]:
        if managed_binary_state(whisper_model_file(key), WHISPER_MODEL_MIN_BYTES) == 'ok':
            return key
    return chosen


def whisper_model_status(config=None):
    """Which model is present and which was chosen, for the readiness row."""
    chosen = chosen_whisper_model(config)
    model = usable_whisper_model(config)
    return {
        'state': managed_binary_state(
            whisper_model_file(model), WHISPER_MODEL_MIN_BYTES
        ),
        'model': model,
        'chosen': chosen,
        'bytes': WHISPER_MODELS[model]['bytes'],
        'file': WHISPER_MODELS[model]['name'],
    }


def _retire_other_whisper_models(keep):
    """Remove the models a verified switch replaced.

    Only called once ``keep`` is on disk and has matched its digest. A file
    that is locked (a transcription still reading it) stays for the next
    setup run rather than failing this one.
    """
    for key in WHISPER_MODELS:
        if key == keep:
            continue
        try:
            whisper_model_file(key).unlink(missing_ok=True)
        except OSError as error:
            write_persistent_log(
                f'Could not remove the replaced Whisper model {key}: {error}'
            )


def provision_whisper_model(progress_cb=None, model='tiny'):
    """Fetch and verify the chosen Whisper model, then retire the old one.

    The new file is fetched beside the old one and checked against its
    pinned digest before anything is removed, so a failed or interrupted
    fetch leaves the model already in use working.
    """
    key = model if model in WHISPER_MODELS else 'tiny'
    spec = WHISPER_MODELS[key]
    path = whisper_model_file(key)
    state = managed_binary_state(path, WHISPER_MODEL_MIN_BYTES)
    if state == 'ok':
        try:
            verify_file_sha256(path, spec['sha256'])
            _retire_other_whisper_models(key)
            return str(path)
        except RuntimeError as error:
            write_persistent_log(f'Whisper model checksum failed; refreshing: {error}')
            try:
                path.unlink(missing_ok=True)
            except OSError:
                # reason: a quarantined or locked model will be replaced if
                # the next fetch can acquire the destination
                pass

    space_failure = check_download_disk_space(
        INSTALL_DIR, max(WHISPER_MODEL_MIN_BYTES, spec['bytes']),
    )
    if space_failure:
        write_persistent_log(
            'Whisper model provisioning skipped: '
            f"{space_failure.get('error', 'insufficient disk space')}"
        )
        return None
    try:
        download_verified_file_atomic(
            whisper_model_url(key),
            path,
            spec['sha256'],
            timeout=120,
            chunk_size=65536,
            progress_cb=progress_cb,
            max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
        )
        if managed_binary_state(path, WHISPER_MODEL_MIN_BYTES) != 'ok':
            raise RuntimeError('Downloaded Whisper model was smaller than expected.')
        _retire_other_whisper_models(key)
        return str(path)
    except Exception as error:
        write_persistent_log(f'Whisper model provisioning failed: {error}')
        return None


def _whisper_runtime_rollback_dir():
    """Where the previous whisper.cpp runtime folder is kept.

    Beside the runtime folder, not inside it: an install swaps that whole
    folder out, and a copy kept inside went with it.
    """
    return WHISPER_BIN_DIR.with_name(f'.{WHISPER_BIN_DIR.name}.last-known-good')


def _whisper_runtime_version(cli_path):
    """The release a whisper.cpp runtime folder was installed from, or ''."""
    try:
        text = (Path(cli_path).parent / WHISPER_BIN_VERSION_STAMP).read_text(
            encoding='utf-8'
        )
    except (OSError, ValueError):
        return ''
    version = text.strip()
    return version if re.fullmatch(r'\d+\.\d+\.\d+', version) else ''


def _is_whisper_setup_temp_name(name):
    """Whether a name is a download, archive or extraction a Whisper setup
    writes and removes again.

    Each carries the uuid4 hex its writer added, so nothing a user saved
    can match.
    """
    hex32 = '[0-9a-f]{32}'
    models = '|'.join(re.escape(spec['name']) for spec in WHISPER_MODELS.values())
    runtime = re.escape(WHISPER_BIN_DIR.name)
    folders = f'{runtime}|{re.escape(_whisper_runtime_rollback_dir().name)}'
    name = str(name)
    return bool(
        re.fullmatch(rf'\.\.?{runtime}\.{hex32}\.zip(?:\.{hex32}\.download)?', name)
        or re.fullmatch(
            rf'\.\.?(?:{models})\.{hex32}\.verified(?:\.{hex32}\.download)?', name
        )
        or re.fullmatch(rf'\.(?:{folders})\.{hex32}\.extract', name)
    )


def _whisper_swapped_out_folder(name):
    """The runtime folder a ``.old`` leftover was swapped out of, or None."""
    for folder in (WHISPER_BIN_DIR, _whisper_runtime_rollback_dir()):
        if re.fullmatch(rf'\.{re.escape(folder.name)}\.[0-9a-f]{{32}}\.old', str(name)):
            return folder
    return None


def sweep_whisper_setup_leftovers():
    """Remove what an interrupted Whisper setup left in the install folder.

    Closing the app stops setup after five seconds, which can leave a
    partial model or runtime download, the runtime archive, or a half
    extracted runtime folder, and nothing else ever removes them. Runs at
    startup, before setup can start again. A swapped-out ``.old`` folder
    goes only while the folder it came from exists: a crash between a
    swap's two renames leaves it the only copy.
    """
    root = Path(INSTALL_DIR)
    try:
        children = list(root.iterdir())
    except OSError:
        return
    for child in children:
        if not _is_whisper_setup_temp_name(child.name):
            swapped_from = _whisper_swapped_out_folder(child.name)
            if swapped_from is None or not swapped_from.is_dir():
                continue
        try:
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink(missing_ok=True)
        except OSError as error:
            write_persistent_log(
                f'Could not remove the Whisper setup leftover {child.name}: {error}'
            )


def whisper_runtime_is_current(config=None):
    """Whether the installed whisper.cpp stamp names the release to keep.

    That is the release this build pins, or the one a rollback pinned. Only
    the stamp is read, so the startup check can ask this without running the
    CLI a second time.
    """
    installed_version = _whisper_runtime_version(WHISPER_BIN_PATH)
    return bool(installed_version) and installed_version in (
        WHISPER_BIN_VERSION, managed_binary_pin_for(config, 'whisper'),
    )


def provision_whisper_runtime(progress_cb=None, config=None):
    """Fetch the pinned whisper.cpp CLI and its runtime DLLs atomically.

    A working runtime stays only when its stamp names the release this build
    pins, or the one a rollback pinned. Anything else, including a runtime
    installed before stamps existed, is replaced, and the folder it replaces
    is kept for Roll back.
    """
    current = probe_whisper_runtime(
        WHISPER_BIN_PATH, WHISPER_BIN_MIN_BYTES,
    )
    if current.get('usable'):
        if whisper_runtime_is_current(config):
            return str(WHISPER_BIN_PATH)
        installed_version = _whisper_runtime_version(WHISPER_BIN_PATH)
        write_persistent_log(
            f"whisper.cpp runtime {installed_version or 'of unknown version'} "
            f'is not the pinned {WHISPER_BIN_VERSION}; refreshing'
        )

    space_failure = check_download_disk_space(INSTALL_DIR, HELPER_DOWNLOAD_MAX_BYTES)
    if space_failure:
        write_persistent_log(
            'Whisper runtime provisioning skipped: '
            f"{space_failure.get('error', 'insufficient disk space')}"
        )
        return None

    tmp_zip = INSTALL_DIR / f'.whisper.{uuid.uuid4().hex}.zip'
    installed = False
    try:
        download_file_atomic(
            WHISPER_BIN_URL,
            tmp_zip,
            timeout=120,
            chunk_size=65536,
            progress_cb=progress_cb,
            max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
        )
        verify_file_sha256(tmp_zip, WHISPER_BIN_SHA256)
        if current.get('usable'):
            # Every managed binary the pin UI offers a Roll back for has to
            # keep the copy it is about to replace. Only one that runs is worth
            # returning to: a damaged runtime used to overwrite the good copy.
            retain_managed_binary_rollback('whisper')
        extracted = extract_archive_directory_atomic(
            tmp_zip,
            WHISPER_BIN_DIR,
            'whisper-cli.exe',
            max_bytes=HELPER_DOWNLOAD_MAX_BYTES,
        )
        installed = True
        result = probe_whisper_runtime(extracted, WHISPER_BIN_MIN_BYTES)
        if not result.get('usable'):
            raise RuntimeError(
                'Downloaded whisper.cpp runtime did not expose its SRT capability.'
            )
        try:
            (Path(extracted).parent / WHISPER_BIN_VERSION_STAMP).write_text(
                WHISPER_BIN_VERSION, encoding='utf-8'
            )
        except OSError as error:
            # The runtime works. Unstamped, the next setup fetches it again.
            write_persistent_log(
                f'Could not record the whisper.cpp runtime version: {error}'
            )
        return str(extracted)
    except Exception as error:
        if installed:
            shutil.rmtree(WHISPER_BIN_DIR, ignore_errors=True)
        if installed or not current.get('usable'):
            # Nothing that runs is in place now, so the last runtime that did
            # comes back rather than leaving none.
            try:
                previous = managed_binary_rollback_path('whisper')
                if probe_whisper_runtime(previous, WHISPER_BIN_MIN_BYTES).get('usable'):
                    replace_directory_with_copy(previous.parent, WHISPER_BIN_DIR)
            except Exception as restore_error:  # noqa: BLE001
                write_persistent_log(
                    'Could not restore the previous whisper.cpp runtime: '
                    f'{restore_error}'
                )
        write_persistent_log(f'Whisper runtime provisioning failed: {error}')
        return None
    finally:
        try:
            tmp_zip.unlink(missing_ok=True)
        except OSError:
            # reason: cleanup is best-effort after a verified extraction
            pass


def _probe_quickjs_binary_version(path):
    try:
        output = _run_captured(
            [str(path), '--version'], timeout=DENO_RUNTIME_PROBE_TIMEOUT
        )
    except Exception:
        # reason: an unrunnable binary is treated as an unusable one by the
        # caller, which re-fetches rather than reporting a version
        return None
    return _parse_javascript_runtime_version('quickjs', output)


def probe_deno_runtime(force=False, configured_runtime='auto'):
    """Probe the configured yt-dlp JavaScript runtime capability.

    The historical function name remains for wire compatibility. The result
    now distinguishes version support from actual JavaScript execution and can
    select Node 22+ when configured. Unknown and exception states fail closed.
    """
    preference = str(configured_runtime or 'auto').strip().lower()
    if preference not in {'auto', 'deno', 'node', 'quickjs'}:
        preference = 'auto'
    with _DENO_RUNTIME_CACHE_LOCK:
        cache = _deno_runtime_cache
        now = time.time()
        if (not force
                and cache.get('preference') == preference
                and (now - cache['checked_at']) < _DENO_RUNTIME_CACHE_TTL_SECONDS):
            return cache['value']
    # Runtime discovery includes yt-dlp and up to two subprocess probes per
    # candidate. Keep all of that work outside the cache lock so a cold or
    # stalled runtime cannot serialize health, readiness, and download calls.
    ytdlp_version = get_ytdlp_version()
    parsed_ytdlp_version = _parse_ytdlp_release_date(ytdlp_version or '')
    # A present binary whose version cannot be verified is not evidence of
    # the pre-runtime line. Treat it as runtime-required; first-run remains
    # quiet because there is no binary yet.
    needs_runtime = (
        ytdlp_needs_external_runtime(ytdlp_version or '')
        if parsed_ytdlp_version is not None
        else YTDLP_PATH.exists()
    )
    evaluated = [
        _evaluate_javascript_runtime(runtime, path, source)
        for runtime, path, source in _javascript_runtime_candidates(preference)
    ]
    selected = next((item for item in evaluated if item['ejsReady']), None)
    if selected is None and evaluated:
        selected = evaluated[0]
    if selected is None:
        selected = {
            'runtime': preference if preference != 'auto' else None,
            'version': None,
            'path': None,
            'source': None,
            'supported': False,
            'ejsReady': False,
            'minVersion': {
                'node': NODE_MIN_VERSION, 'quickjs': QUICKJS_MIN_VERSION,
            }.get(preference, DENO_MIN_VERSION),
            'securityMinVersion': (
                DENO_SECURITY_MIN_VERSION
                if preference in {'auto', 'deno'} else None
            ),
            'reason': 'runtime-not-installed',
        }

    installed = selected['path'] is not None
    ready = selected['supported'] and selected['ejsReady']
    runtime_label = (selected.get('runtime') or 'JavaScript runtime').title()
    advice = ''
    if needs_runtime and selected['reason'] == 'runtime-not-installed':
        advice = (
            'No configured JavaScript runtime was found. Select Auto or Deno and click '
            'Provision Deno, or select Node after installing Node 22 or newer.'
        )
    elif needs_runtime and selected['reason'] == 'runtime-version-below-security-floor':
        advice = (
            f"{runtime_label} {selected.get('version') or 'unknown'} is below the "
            f"security floor {selected.get('securityMinVersion') or DENO_SECURITY_MIN_VERSION}. "
            'Update it, then retry.'
        )
    elif needs_runtime and selected['reason'] == 'runtime-version-unsupported':
        advice = (
            f"{runtime_label} {selected.get('version') or 'unknown'} is below the required "
            f"{selected['minVersion']} runtime floor. Update it, then retry."
        )
    elif needs_runtime and selected['reason'] in {'runtime-version-unparseable', 'runtime-probe-failed'}:
        advice = (
            f"Astra Downloader could not verify the configured {runtime_label} version. "
            'Repair or replace the runtime, then retry.'
        )
    elif needs_runtime and not ready:
        advice = (
            f"{runtime_label} reported a supported version but failed the JavaScript "
            'execution probe required by yt-dlp EJS. Repair or replace it, then retry.'
        )
    result = {
        **selected,
        'installed': installed,
        'stale': bool(installed and not ready),
        'configuredRuntime': preference,
        'canProvisionDeno': preference in {'auto', 'deno'},
        'ytdlpNeedsRuntime': needs_runtime,
        'advice': advice,
    }
    with _DENO_RUNTIME_CACHE_LOCK:
        cache = _deno_runtime_cache
        cache['value'] = result
        cache['checked_at'] = time.time()
        cache['preference'] = preference
        return result


probe_javascript_runtime = probe_deno_runtime


def reset_deno_runtime_cache():
    """Test hook + manual recheck path — clears the cached probe result."""
    with _DENO_RUNTIME_CACHE_LOCK:
        _deno_runtime_cache['value'] = None
        _deno_runtime_cache['checked_at'] = 0.0
        _deno_runtime_cache['preference'] = None


def get_ffmpeg_version(force=False):
    return _ffmpeg_version_probe.get(force=force)


# v1.4.0 (NX10): ffmpeg 8.0 dropped OpenSSL <=1.1.0; 8.1.1 removed the
# legacy HLS protocol handler (HLS is still supported via the demuxer
# path that yt-dlp typically uses, but the old `hls://` URL form is
# gone). Both releases also flipped TLS peer-cert verification ON by
# default. We don't read ffmpeg's capabilities directly anywhere — yt-dlp
# handles invocation — but we can audit ffmpeg's reported major version
# at bootstrap and warn if it's stale. The check runs once per Astra
# Downloader launch (cached) and the result lands on /health.
_FFMPEG_MIN_MAJOR = 9  # the exact floor below is a 9.0 release.
# Exact security floor. FFmpeg 9.0 fixes CVE-2026-12706, -30997, -30998,
# -66038, -70629 and -70631, none of which ffmpeg.org lists for 8.1.2, and
# 9.0.3 fixes CVE-2026-125180 (EXIF memory exhaustion in 8.1 through 9.0.2,
# reachable through thumbnails). 8.1.4 has the EXIF fix too, but nobody has
# checked it for the 9.0 set, so the 8.1 line stays below the floor. A stale
# ffmpeg on PATH that reports a tagged version below this is flagged on
# /health. Master snapshots use their embedded build date against the dated
# security floor below.
_FFMPEG_MIN_VERSION = "9.0.3"
# Master snapshots have no semver, so compare their embedded build date to
# the day after CVE-2026-125180's fix reached master (30fff47, 2026-11-06
# UTC). A snapshot from before this date is re-fetched through the same
# verified bootstrap as a stale release.
_FFMPEG_MIN_SNAPSHOT_DATE = "2026-11-07"
_ffmpeg_capabilities_probe = FfmpegCapabilitiesProbe(
    version_getter=lambda: get_ffmpeg_version(),
    clock=lambda: time.time(),
    minimum_major=_FFMPEG_MIN_MAJOR,
    minimum_version=_FFMPEG_MIN_VERSION,
    minimum_snapshot_date=_FFMPEG_MIN_SNAPSHOT_DATE,
    ttl_seconds=3600,
)


def check_ffmpeg_capabilities(force=False):
    return _ffmpeg_capabilities_probe.check(force=force)


_ffmpeg_filter_probe_lock = threading.Lock()
_ffmpeg_filter_probe_value = None
_ffmpeg_filter_probe_checked_at = 0.0
_FFMPEG_FILTER_PROBE_TTL_SECONDS = 3600


def probe_ffmpeg_filters(force=False):
    """Check the small filter surface used by local transcription.

    A missing executable is reported as unchecked rather than as a false
    positive. The subprocess is only started for the managed executable and
    the result is cached so readiness and /health cannot create a probe storm.
    """
    global _ffmpeg_filter_probe_value, _ffmpeg_filter_probe_checked_at
    path = Path(FFMPEG_PATH)
    if not path.is_file():
        return {
            'filterCheck': False,
            'missingFilters': [],
            'filterReason': 'ffmpeg-not-installed',
        }
    with _ffmpeg_filter_probe_lock:
        now = time.time()
        if (
            not force and _ffmpeg_filter_probe_value is not None
            and now - _ffmpeg_filter_probe_checked_at < _FFMPEG_FILTER_PROBE_TTL_SECONDS
        ):
            return dict(_ffmpeg_filter_probe_value)
    output = _run_captured(
        [str(path), '-hide_banner', '-filters'], timeout=5,
    )
    if not output:
        result = {
            'filterCheck': False,
            'missingFilters': [],
            'filterReason': 'filter-probe-failed',
        }
    else:
        result = {
            'filterCheck': True,
            'missingFilters': missing_ffmpeg_filters(output),
            'filterReason': 'ready',
        }
    with _ffmpeg_filter_probe_lock:
        _ffmpeg_filter_probe_value = dict(result)
        _ffmpeg_filter_probe_checked_at = time.time()
    return result


def get_preflight_ffmpeg_capabilities(force=False):
    """Return the cached security-floor result plus filter capability data."""
    result = dict(check_ffmpeg_capabilities(force=force) or {})
    result.update(probe_ffmpeg_filters(force=force))
    return result


def reset_ffmpeg_capabilities_cache():
    global _ffmpeg_filter_probe_value, _ffmpeg_filter_probe_checked_at
    _ffmpeg_capabilities_probe.reset()
    with _ffmpeg_filter_probe_lock:
        _ffmpeg_filter_probe_value = None
        _ffmpeg_filter_probe_checked_at = 0.0


# health.py declares the floors it knows about, including yt-dlp's; ffmpeg's
# lives here beside the capability probe that also uses it. One merged table so
# a pin and a capability check can never disagree about what "too old" means.
MANAGED_BINARY_FLOORS = {
    **MANAGED_BINARY_SECURITY_FLOORS,
    'ffmpeg': _FFMPEG_MIN_VERSION,
}
# FFmpeg-Builds ships master snapshots with no semver, so the pin is measured
# against the same dated floor the capability probe uses.
MANAGED_BINARY_SNAPSHOT_FLOORS = {'ffmpeg': _FFMPEG_MIN_SNAPSHOT_DATE}


def _probe_ffmpeg_binary_version(path):
    output = _run_captured([str(path), '-version'], timeout=10)
    return parse_ffmpeg_version_output(output or '') or ''


def _probe_whisper_binary_version(path):
    # A copy that can't show its SRT switch is not one worth naming, so the
    # stamp counts only beside a CLI that runs.
    if not (probe_whisper_runtime(path, WHISPER_BIN_MIN_BYTES) or {}).get('usable'):
        return ''
    return _whisper_runtime_version(path)


def _managed_binary_min_bytes(name):
    """The size below which one managed binary is treated as damaged."""
    # whisper-cli.exe is small; the weight of that runtime is in its DLLs.
    return WHISPER_BIN_MIN_BYTES if name == 'whisper' else MANAGED_BINARY_MIN_BYTES


def managed_binary_paths():
    """Map each pinnable binary to the file a pin or rollback acts on."""
    return {
        'yt-dlp': YTDLP_PATH,
        'ffmpeg': FFMPEG_PATH,
        'deno': DENO_PATH,
        'quickjs': QUICKJS_PATH,
        'whisper': WHISPER_BIN_PATH,
    }


_MANAGED_BINARY_PROBES = {
    'yt-dlp': lambda path: _probe_ytdlp_binary(path),
    'ffmpeg': _probe_ffmpeg_binary_version,
    'deno': _probe_deno_binary_version,
    'quickjs': _probe_quickjs_binary_version,
    'whisper': _probe_whisper_binary_version,
}


def probe_managed_binary_version(name, path=None):
    """Return the version one managed binary reports, or ''."""
    name = str(name or '').strip().lower()
    probe = _MANAGED_BINARY_PROBES.get(name)
    if probe is None:
        return ''
    target = Path(path) if path is not None else managed_binary_paths().get(name)
    if target is None or not managed_binary_usable(
        target, _managed_binary_min_bytes(name)
    ):
        return ''
    try:
        return str(probe(target) or '')
    except Exception:
        # reason: an unprobeable binary reports no version, which every caller already renders
        return ''


def managed_binary_rollback_path(name):
    """Return where the previous copy of one managed binary is retained."""
    name = str(name or '').strip().lower()
    if name == 'yt-dlp':
        root = _ytdlp_dist_root()
        if ytdlp_dist.has_pointer(root):
            previous = ytdlp_dist.read_pointer(root)['previous']
            return ytdlp_dist.folder_exe(root, previous) if previous else _ytdlp_legacy_path()
        # A onefile install that hasn't moved to the unpacked build yet.
        return INSTALL_DIR / YTDLP_ROLLBACK_FILENAME
    if name == 'whisper':
        # The CLI inside a copy of its whole folder, DLLs and stamp included.
        return _whisper_runtime_rollback_dir() / WHISPER_BIN_PATH.name
    path = managed_binary_paths().get(name)
    return None if path is None else path.with_name(f'.{path.name}.last-known-good')


def retain_managed_binary_rollback(name):
    """Copy the installed binary aside before something replaces it.

    Without this a rollback has nothing to roll back to. Best-effort by
    design: failing to retain a copy must not stop a security refresh, it
    only means this particular version cannot be returned to.
    """
    name = str(name or '').strip().lower()
    if name == 'yt-dlp' and ytdlp_dist.has_pointer(_ytdlp_dist_root()):
        # The previous folder is the kept copy already; copying the active
        # exe over its exe would mix two releases in one folder.
        return ''
    path = managed_binary_paths().get(name)
    backup = managed_binary_rollback_path(name)
    if path is None or backup is None or not managed_binary_usable(
        path, _managed_binary_min_bytes(name)
    ):
        return ''
    try:
        if name == 'whisper':
            # whisper-cli only runs with the DLLs it shipped with, so the
            # whole folder is kept.
            replace_directory_with_copy(path.parent, backup.parent)
            return _compute_sha256(backup) or ''
        return atomic_copy_verified(path, backup) or ''
    except Exception as exc:  # noqa: BLE001
        write_persistent_log(f'Could not retain a rollback copy of {name}: {exc}')
        return ''


def evaluate_binary_pin(name, version):
    return evaluate_managed_binary_pin(
        name, version, floors=MANAGED_BINARY_FLOORS,
        snapshot_floors=MANAGED_BINARY_SNAPSHOT_FLOORS,
    )


def active_managed_binary_pins(config):
    """Return the stored pins that would still be accepted today."""
    try:
        raw = config.get('ManagedBinaryPins', {}) if config is not None else {}
    except AttributeError:
        raw = {}
    return filter_managed_binary_pins(
        raw, floors=MANAGED_BINARY_FLOORS,
        snapshot_floors=MANAGED_BINARY_SNAPSHOT_FLOORS,
        logger=write_persistent_log,
    )


def managed_binary_pin_for(config, name):
    return managed_binary_pin(active_managed_binary_pins(config), name)


def set_managed_binary_pin(config, name, version):
    """Pin or unpin one managed binary, naming the reason when refused."""
    decision = evaluate_binary_pin(name, version)
    if not decision['ok']:
        return decision
    pins = active_managed_binary_pins(config)
    if decision['version']:
        pins[decision['name']] = decision['version']
    else:
        pins.pop(decision['name'], None)
    try:
        written = config.update({'ManagedBinaryPins': pins})
    except Exception as exc:  # noqa: BLE001
        write_persistent_log(f'Could not store the {name} pin: {exc}')
        written = False
    if written is False:
        return {
            **decision, 'ok': False, 'reason': 'pin-not-saved',
            'message': 'The pin could not be written to settings.',
        }
    write_persistent_log(
        f"{decision['name']} pinned to {decision['version']}"
        if decision['version'] else f"{decision['name']} pin cleared"
    )
    return decision


def rollback_managed_binary(config, name):
    """Restore the retained previous copy of one binary and pin to it.

    A rollback that left the binary free to auto-update again would be undone
    within a day, so restoring and pinning are one action.
    """
    name = str(name or '').strip().lower()
    path = managed_binary_paths().get(name)
    backup = managed_binary_rollback_path(name)
    if path is None or backup is None:
        return {
            'ok': False, 'name': name, 'version': '',
            'reason': 'unknown-managed-binary',
            'message': f"{name or 'That tool'} is not a managed binary.",
        }
    if not managed_binary_usable(backup, _managed_binary_min_bytes(name)):
        return {
            'ok': False, 'name': name, 'version': '',
            'reason': 'no-retained-copy',
            'message': (
                f'No previous {name} was retained, so there is nothing to roll '
                'back to yet.'
            ),
        }
    retained_version = probe_managed_binary_version(name, backup)
    if not retained_version:
        return {
            'ok': False, 'name': name, 'version': '',
            'reason': 'retained-copy-unverified',
            'message': f'The retained {name} could not report its version.',
        }
    # Before the copy, not after. Asking set_managed_binary_pin about it once
    # the binary is already live refuses only the pin: the below-floor build is
    # running, and the result still reported ok, which the Settings page paints
    # green. A floor that blocks naming an old release but not installing one
    # is not a floor.
    # Any refusal, not one reason string. `pin-version-unreadable` reaches the
    # same place: the retained copy reports a version the shape rule rejects,
    # the rollback proceeds, the binary goes live, and only the pin is refused
    # at the end — which is the exact shape this guard exists to prevent.
    decision = evaluate_binary_pin(name, retained_version)
    if not decision['ok']:
        write_persistent_log(
            f'{name} rollback refused ({decision["reason"]}): '
            f'{decision["message"]}'
        )
        return {
            'ok': False, 'name': name, 'version': retained_version,
            'floor': decision.get('floor', ''),
            'reason': 'rollback-refused',
            'message': (
                f'The retained {name} {retained_version} was not restored: '
                f'{decision["message"]} The installed {name} is unchanged.'
            ),
        }
    try:
        if name == 'whisper':
            replace_directory_with_copy(backup.parent, path.parent)
        elif name == 'yt-dlp' and ytdlp_dist.has_pointer(_ytdlp_dist_root()):
            # Each copy has its own folder, so going back is a switch.
            with _YTDLP_UPDATE_LOCK:
                path = switch_ytdlp_to_previous()
        else:
            atomic_copy_verified(backup, path)
    except Exception as exc:  # noqa: BLE001
        write_persistent_log(f'{name} rollback failed: {exc}')
        return {
            'ok': False, 'name': name, 'version': retained_version,
            'reason': 'rollback-failed',
            'message': f'The retained {name} could not be put back.',
        }
    restored_version = probe_managed_binary_version(name, path)
    if restored_version != retained_version:
        return {
            'ok': False, 'name': name, 'version': restored_version,
            'reason': 'rollback-verification-failed',
            'message': (
                f'{name} was restored but reports {restored_version or "no version"} '
                f'rather than {retained_version}.'
            ),
        }
    if name == 'yt-dlp':
        _ytdlp_version_probe.prime(restored_version)
    elif name == 'ffmpeg':
        reset_ffmpeg_capabilities_cache()
    elif name in ('deno', 'quickjs'):
        reset_deno_runtime_cache()
    pinned = set_managed_binary_pin(config, name, restored_version)
    write_persistent_log(f'{name} rolled back to {restored_version}.')
    return {
        'ok': True, 'name': name, 'version': restored_version,
        'reason': '' if pinned['ok'] else pinned['reason'],
        'message': (
            f'{name} was rolled back to {restored_version} and pinned there.'
            if pinned['ok'] else
            f'{name} was rolled back to {restored_version}, but the pin was not '
            'stored, so it may update again.'
        ),
    }


def _managed_binary_below_floor(name, installed):
    """Whether an installed managed binary sits under its declared floor.

    Reuses the pin decision rather than comparing here, so the page that
    reports it and the setter that refuses it can never disagree about what
    "too old" means, including for a snapshot-shaped ffmpeg version that
    carries no semver at all.
    """
    if not installed or not MANAGED_BINARY_FLOORS.get(name):
        return False
    decision = evaluate_binary_pin(name, installed)
    return not decision['ok'] and decision['reason'] == 'pin-below-security-floor'


def managed_binary_inventory(config):
    """Report every managed binary's installed version, pin and rollback.

    A pinned entry also carries the digest of the bytes on disk. A pin is a
    claim about which release is running, and the licence inventory records
    version *and* digest for exactly that reason — a version string on its own
    names a release, not the file. Only pinned binaries are hashed: the
    unpinned ones move on their own, so a digest for them expires immediately
    and costs 40 MB of reading to produce.
    """
    pins = active_managed_binary_pins(config)
    paths = managed_binary_paths()
    inventory = []
    for name in MANAGED_BINARY_NAMES:
        backup = managed_binary_rollback_path(name)
        pinned = pins.get(name, '')
        path = paths.get(name)
        installed = probe_managed_binary_version(name)
        inventory.append({
            'name': name,
            'installed': installed,
            'pinned': pinned,
            # Only when the installed binary IS the pinned one. A pin is
            # stored the moment it is chosen and the binary moves later, or
            # never if the update that would fetch it fails, so hashing
            # whatever is on disk would publish a digest for a release the
            # row does not name.
            'sha256': (
                _compute_sha256(path) or ''
                if pinned and installed == pinned and path is not None
                and managed_binary_usable(path, _managed_binary_min_bytes(name))
                else ''
            ),
            'floor': MANAGED_BINARY_FLOORS.get(name, ''),
            # Decided here rather than in the interface: this is the module
            # that owns the floors and the comparison, and a snapshot-shaped
            # ffmpeg version has no semver for the caller to compare.
            'belowFloor': _managed_binary_below_floor(name, installed),
            'rollback': (
                probe_managed_binary_version(name, backup)
                if backup is not None and managed_binary_usable(
                    backup, _managed_binary_min_bytes(name)
                ) else ''
            ),
        })
    return inventory


# ── v1.2.0: throttled yt-dlp auto-update helpers ──
# v1.5.4: 24h -> 12h. The check now fires on the download path (initiation +
# queue-idle), not just at the rare server restart, so a shorter throttle keeps
# yt-dlp fresh — important when YouTube breaks older builds and yt-dlp ships a
# same-day fix — while still bounding GitHub release checks to at most twice a
# day per user.
_YTDLP_UPDATE_INTERVAL_HOURS = 12
_YTDLP_UPDATE_FAILURE_BACKOFF_HOURS = 1
# A download that just failed the way a site change makes it fail doesn't
# wait out the ordinary interval.
_YTDLP_UPDATE_AFTER_FAILURE_HOURS = 1
_YTDLP_UPDATE_LOCK = threading.Lock()
_COMPANION_UPDATE_LOCK = threading.Lock()


def _ytdlp_update_state_path():
    return INSTALL_DIR / 'yt-dlp-update-state.json'


def _companion_update_state_path():
    return INSTALL_DIR / 'companion-update-state.json'


_UPDATE_SCRATCH_PREFIXES = (
    '.AstraDownloader.update.',
    '..AstraDownloader.update.',
    '.AstraDownloader.apply-update.',
    '.yt-dlp.update.',
    '..yt-dlp.update.',
)


def cleanup_update_scratch_files():
    """Remove update artifacts left behind by a killed updater process."""
    root = Path(INSTALL_DIR)
    try:
        children = list(root.iterdir())
    except OSError:
        return 0
    removed = 0
    for child in children:
        if not any(child.name.startswith(prefix) for prefix in _UPDATE_SCRATCH_PREFIXES):
            continue
        try:
            if child.is_symlink() or not child.is_file():
                continue
            child.unlink(missing_ok=True)
            removed += 1
        except OSError as error:
            write_persistent_log(f'Could not remove stale update scratch {child}: {error}')
    if removed:
        write_persistent_log(f'Removed {removed} stale update scratch file(s) at startup.')
    return removed


def _read_update_state(path):
    data = load_json_file(path, {})
    return data if isinstance(data, dict) else {}


def _utc_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z')


def _parse_update_timestamp(value):
    """Parse current UTC markers and legacy local-naive markers safely."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        stamp = datetime.fromisoformat(text.replace('Z', '+00:00'))
    except ValueError:
        try:
            stamp = datetime.strptime(text, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            return None
    if stamp.tzinfo is None:
        # State written before UTC markers used the machine's local wall clock.
        # Attach the local zone before comparing it with an aware UTC value.
        stamp = stamp.astimezone()
    return stamp.astimezone(timezone.utc)


def _write_update_state(path, **fields):
    state = _read_update_state(path)
    state.update(fields)
    state['updated_at'] = _utc_timestamp()
    atomic_write_json(path, state, durable=True)
    return state


def _reconcile_stale_companion_activation():
    """Turn an abandoned restart marker into a visible failed attempt."""
    path = _companion_update_state_path()
    state = _read_update_state(path)
    if state.get('status') != 'activation-pending':
        return state
    stamp = _parse_update_timestamp(state.get('updated_at'))
    stale = stamp is None or (
        datetime.now(timezone.utc) - stamp
    ).total_seconds() > COMPANION_UPDATE_TIMEOUT_SECONDS
    if not stale:
        return state
    reconciled = _write_update_state(
        path,
        status='activation-failed',
        active_version=str(state.get('active_version') or APP_VERSION)[:32],
        rollback_version=str(state.get('rollback_version') or '')[:32],
        active_sha256='',
        error_code='activation-timeout',
    )
    write_persistent_log(
        'Companion update activation was left pending past its timeout; '
        'marked the attempt failed so a later update can retry.'
    )
    return reconciled


def read_update_recovery_status():
    """Return the allowlisted, path-free updater state exposed by /health."""
    result = {}
    for wire_name, path in (
        ('ytDlp', _ytdlp_update_state_path()),
        ('companion', _companion_update_state_path()),
    ):
        state = _read_update_state(path)
        if not state:
            continue
        public = {}
        for source, target in (
            ('status', 'status'),
            ('active_version', 'activeVersion'),
            ('rollback_version', 'rollbackVersion'),
            ('error_code', 'errorCode'),
            ('updated_at', 'updatedAt'),
        ):
            value = state.get(source)
            if isinstance(value, str) and value:
                public[target] = value[:80]
        # A plain install records the build as app_version and never runs the
        # activation helper that writes active_version, which left the log and
        # /health saying the active version was unknown.
        recorded = state.get('app_version')
        if ('activeVersion' not in public and state.get('status') == 'active'
                and isinstance(recorded, str) and recorded):
            public['activeVersion'] = recorded[:80]
        if public:
            result[wire_name] = public
    return result


def log_update_recovery_status():
    for product, state in read_update_recovery_status().items():
        write_persistent_log(
            f'Update recovery {product}: status {state.get("status", "unknown")}; '
            f'active {state.get("activeVersion", "unknown")}; '
            f'rollback {state.get("rollbackVersion", "not retained")}.'
        )


def _probe_ytdlp_binary(path, timeout=15):
    """Return a strict yt-dlp version only when the candidate can execute."""
    try:
        result = subprocess.run(
            [str(path), '--version'],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
    except Exception:
        # reason: an unprobeable binary is reported as no version, which the readiness row already names
        return ''
    if result.returncode != 0:
        return ''
    output = ((result.stdout or '') + (result.stderr or '')).strip()
    version = output.splitlines()[0].strip() if output else ''
    return version[:32] if re.fullmatch(r'\d{4}\.\d{1,2}\.\d{1,2}(?:[.\w+-]*)?', version) else ''


def _parse_iso_like(value):
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return None


def should_check_ytdlp_update(config, interval_hours=_YTDLP_UPDATE_INTERVAL_HOURS):
    if not config:
        return True
    now = datetime.now()
    failure = _parse_iso_like(config.get("LastYtDlpUpdateFailure", ""))
    if failure is not None:
        failure_age = (now - failure).total_seconds()
        if failure_age <= _YTDLP_UPDATE_FAILURE_BACKOFF_HOURS * 3600:
            return False
    success = _parse_iso_like(config.get("LastYtDlpUpdateCheck", ""))
    if success is None:
        return True
    return (now - success).total_seconds() > interval_hours * 3600


def mark_ytdlp_update_attempt(config, *, succeeded):
    """Persist a short failure backoff or the normal successful throttle."""
    if not config:
        return
    try:
        stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        fields = {
            "LastYtDlpUpdateAttempt": stamp,
            "LastYtDlpUpdateFailure": "" if succeeded else stamp,
        }
        if succeeded:
            fields["LastYtDlpUpdateCheck"] = stamp
        if isinstance(config, dict):
            config.update(fields)
        else:
            for key, value in fields.items():
                config.set(key, value)
            config.save()
    except Exception as e:
        write_persistent_log(f"Could not persist yt-dlp update timestamp: {e}")


def mark_ytdlp_update_check(config):
    mark_ytdlp_update_attempt(config, succeeded=True)


def _downloads_may_be_running_ytdlp(active_count_fn):
    """True while a download may hold yt-dlp.exe open; unknown counts as busy."""
    if active_count_fn is None:
        return False
    try:
        return int(active_count_fn() or 0) > 0
    except Exception:  # noqa: BLE001
        # reason: an unreadable queue is treated as busy, so ffmpeg is not replaced under a download
        return True


def _ytdlp_dist_root():
    return ytdlp_dist.dist_root(INSTALL_DIR)


def _ytdlp_legacy_path():
    return INSTALL_DIR / YTDLP_LEGACY_NAME


def _ytdlp_folder_in_use(folder):
    """True while a yt-dlp.exe from ``folder`` runs, or when that can't be told.

    A running yt-dlp loads parts of ``_internal`` only when it needs them, so
    its folder must stay where it is until it exits.
    """
    try:
        running = running_image_paths(ytdlp_dist.DIST_EXE)
    except OSError:
        # reason: an unreadable process list counts as in use, so the update waits
        return True
    return canonical_path(Path(folder) / ytdlp_dist.DIST_EXE) in running


def _set_ytdlp_path(path):
    """Send every later yt-dlp spawn to ``path`` and forget the old copy's answers."""
    global YTDLP_PATH
    YTDLP_PATH = Path(path)
    _managed_tool_changed('yt-dlp')


def _ytdlp_channel(config):
    try:
        channel = str((config.get('YtDlpUpdateChannel', 'nightly') if config else 'nightly') or 'nightly').lower()
    except Exception:
        # reason: an unreadable channel setting falls back to the shipped default rather than blocking the update
        channel = 'nightly'
    return channel if channel in ytdlp_dist.CHANNEL_REPOS else 'nightly'


def _fetch_small_text(url, timeout=15):
    """A small release asset as text, or None when the release doesn't have it."""
    with first_party_http_get(url, stream=True, timeout=timeout) as response:
        if response.status_code == 404:
            return None
        response.raise_for_status()
        body = bytearray()
        for chunk in response.iter_content(4096):
            body.extend(chunk or b'')
            if len(body) > CHECKSUM_SIDECAR_MAX_BYTES:
                raise RuntimeError(f'{url} is larger than a release text file should be.')
    text = body.decode('utf-8', errors='replace')
    if '<!DOCTYPE html>' in text[:512]:
        # GitHub can answer a missing asset with an error page and status 200.
        raise RuntimeError(f'GitHub answered {url} with a web page.')
    return text


def fetch_latest_ytdlp_tag(repo, timeout=15):
    """The newest release tag of ``repo``, read from GitHub's redirect.

    github.com/<repo>/releases/latest redirects to the release's tag page.
    Reading that uses none of the 60 API calls an hour GitHub allows a PC
    without a token, which other people on the same network share.
    """
    url = f'https://github.com/{repo}/releases/latest'
    with first_party_http_get(url, timeout=timeout, allow_redirects=False, stream=True) as response:
        location = str(response.headers.get('Location') or '')
    match = re.search(r'/releases/tag/([^/?#]+)$', location)
    tag = match.group(1) if match else ''
    if not re.fullmatch(r'\d{4}\.\d{1,2}\.\d{1,2}(?:\.\d+)?', tag):
        raise RuntimeError(f'Could not read the latest yt-dlp release from {repo}.')
    return tag


def resolve_ytdlp_release(config):
    """Pick the yt-dlp release to install: ``{'repo', 'tag', 'channel', 'pinned'}``.

    Follows the update channel and any pin, then yt-dlp's own lock lines in
    ``_update_spec``, the way its updater would. The zip build has no
    updater to apply them. The lines are checked for this build and for the
    onefile one, so a lock written for one Windows build reaches the other.
    Raises when the release is refused or can't be read.
    """
    channel = _ytdlp_channel(config)
    repo = ytdlp_dist.CHANNEL_REPOS[channel]
    pin = managed_binary_pin_for(config, 'yt-dlp') if config is not None else ''
    resolved = pin or fetch_latest_ytdlp_tag(repo)
    spec = _fetch_small_text(ytdlp_dist.latest_asset_url(repo, '_update_spec'))
    if spec is None and pin:
        spec = _fetch_small_text(ytdlp_dist.release_asset_url(repo, pin, '_update_spec'))
    if spec is None:
        raise RuntimeError(f'yt-dlp {resolved} has no update rules to check it against.')
    targets = []
    for variant in (ytdlp_dist.DIST_VARIANT, 'win_exe'):
        target = ytdlp_dist.apply_update_spec(
            spec, repo, resolved, exact=bool(pin),
            identifier=ytdlp_dist.system_identifier(variant),
        )
        if not target:
            raise RuntimeError(
                f'yt-dlp {resolved} does not support this version of Windows, so it was not installed.'
            )
        targets.append(target)
    tag = targets[0] if ytdlp_dist.version_at_least(targets[1], targets[0]) else targets[1]
    return {'repo': repo, 'tag': tag, 'channel': channel, 'pinned': bool(pin)}


def install_ytdlp_runtime(config=None, *, release=None, progress_cb=None):
    """Download yt-dlp's unpacked build into the spare slot and switch to it.

    Callers hold _YTDLP_UPDATE_LOCK. The copy becomes active only after its
    zip matched the release's SHA2-256SUMS and the unpacked yt-dlp.exe
    reported the expected version, so a failure anywhere leaves the copy in
    use as it was. Returns ``{'version', 'folder', 'previous'}``.
    """
    release = release or resolve_ytdlp_release(config)
    repo, tag = release['repo'], release['tag']
    root = _ytdlp_dist_root()
    root.mkdir(parents=True, exist_ok=True)
    expected = fetch_expected_sha256(
        ytdlp_dist.release_asset_url(repo, tag, 'SHA2-256SUMS'),
        target_asset=ytdlp_dist.DIST_ASSET,
    )
    if not expected:
        raise RuntimeError(f'yt-dlp {tag} lists no SHA-256 for {ytdlp_dist.DIST_ASSET}, so it was not installed.')
    staging = ytdlp_dist.partial_folder(root)
    archive = staging.with_name(staging.name + '.zip')
    try:
        download_file_atomic(
            ytdlp_dist.release_asset_url(repo, tag, ytdlp_dist.DIST_ASSET), archive,
            timeout=60, chunk_size=65536, progress_cb=progress_cb,
            max_bytes=YTDLP_DIST_MAX_BYTES,
        )
        verify_file_sha256(archive, expected)
        exe = extract_archive_directory_atomic(
            archive, staging, ytdlp_dist.DIST_EXE,
            max_bytes=YTDLP_DIST_MAX_BYTES, allow_empty_files=True,
        )
        # A fresh unpack is scanned by antivirus on its first start.
        version = _probe_ytdlp_binary(exe, timeout=60)
        if version != tag:
            raise RuntimeError(
                f'The downloaded yt-dlp reports {version or "no version"} instead of {tag}.'
            )
        pointer = ytdlp_dist.read_pointer(root)
        current = pointer['active']
        current_exe = ytdlp_dist.folder_exe(root, current) if current else _ytdlp_legacy_path()
        # A broken copy being repaired doesn't push out the working one before it.
        previous = current if _probe_ytdlp_binary(current_exe) else pointer['previous']
        name = ytdlp_dist.slot_for_update(previous)
        target = root / name
        if target.exists():
            if _ytdlp_folder_in_use(target):
                raise RuntimeError(
                    f'yt-dlp is still running from its {name} folder, so the update '
                    'waits until that finishes.'
                )
            retired = ytdlp_dist.partial_folder(root)
            os.replace(target, retired)
            shutil.rmtree(retired, ignore_errors=True)
        os.replace(staging, target)
    finally:
        try:
            archive.unlink(missing_ok=True)
        except OSError:
            # reason: a leftover download is swept by the next startup prune
            pass
        shutil.rmtree(staging, ignore_errors=True)
    ytdlp_dist.write_pointer(root, name, previous)
    _set_ytdlp_path(ytdlp_dist.folder_exe(root, name))
    if previous:
        kept = f'the copy in the {previous} folder'
    elif _ytdlp_legacy_path().is_file():
        kept = 'the onefile yt-dlp.exe'
    else:
        # A fresh install has nothing older to fall back to.
        kept = 'nothing yet'
    write_persistent_log(
        f'yt-dlp {version} ({release["channel"]}) is active from the {name} folder. '
        f'Kept for rollback: {kept}.'
    )
    return {'version': version, 'folder': name, 'previous': previous}


def switch_ytdlp_to_previous():
    """Make the kept previous copy active again. Returns the exe now in use.

    Callers hold _YTDLP_UPDATE_LOCK. Without folder copies there's nothing
    to switch to, and this returns None.
    """
    root = _ytdlp_dist_root()
    if not ytdlp_dist.has_pointer(root):
        return None
    pointer = ytdlp_dist.read_pointer(root)
    ytdlp_dist.write_pointer(root, pointer['previous'], pointer['active'])
    path = ytdlp_dist.resolve_exe(root, _ytdlp_legacy_path())
    _set_ytdlp_path(path)
    write_persistent_log(f'yt-dlp switched back to {pointer["previous"] or "the onefile yt-dlp.exe"}.')
    return path


def prune_ytdlp_copies():
    """Delete yt-dlp copies other than the active one and the one before it.

    Runs at startup, before anything can start yt-dlp, so no download is
    using an old folder. Once two folder copies exist, the onefile copy an
    older version installed isn't the rollback target any more and goes too.
    """
    root = _ytdlp_dist_root()
    if not root.is_dir():
        return []
    pointer = ytdlp_dist.read_pointer(root)
    removed = ytdlp_dist.prune(root, (pointer['active'], pointer['previous']))
    if ytdlp_dist.has_pointer(root) and pointer['active'] and pointer['previous']:
        for legacy in (_ytdlp_legacy_path(), INSTALL_DIR / YTDLP_ROLLBACK_FILENAME):
            try:
                if legacy.exists():
                    legacy.unlink()
                    removed.append(legacy.name)
            except OSError:
                # reason: a file still open is left for the next startup
                pass
    if removed:
        write_persistent_log(f'Removed older yt-dlp copies: {", ".join(removed)}.')
    return removed


def _run_ytdlp_self_update(config, source_tag):
    """Install the release the channel, pin and lock lines pick, in the spare slot.

    The copy in use is never written to. The release is downloaded, checked
    against SHA2-256SUMS, unpacked and run once, then moved into the slot
    folder that isn't in use (once no yt-dlp runs from it) before active.json
    points at it. If it then fails from the active path,
    the previous copy is switched back. A onefile install moves to the
    unpacked build on its first update, even when its version is current.
    """
    if not _YTDLP_UPDATE_LOCK.acquire(blocking=False):
        return {
            'ok': False, 'exit_code': -1, 'stdout': '', 'stderr': '',
            'error': 'A yt-dlp update is already in progress.',
            'error_code': 'update-in-progress',
            'version_before': get_ytdlp_version() or '',
            'version_after': get_ytdlp_version() or '',
            'source': source_tag,
        }

    version_before = _probe_ytdlp_binary(YTDLP_PATH)
    base = {
        'exit_code': -1,
        'stdout': '',
        'stderr': '',
        'version_before': version_before,
        'version_after': version_before,
        'rollback_version': '',
        'rolled_back': False,
        'source': source_tag,
    }
    update_succeeded = False
    try:
        if not version_before:
            return {
                **base, 'ok': False,
                'error': 'The installed yt-dlp could not pass --version; update was not started.',
                'error_code': 'active-version-unverified',
            }
        try:
            release = resolve_ytdlp_release(config)
        except Exception as exc:  # noqa: BLE001
            write_persistent_log(f'yt-dlp {source_tag} update check failed: {exc}')
            return {
                **base, 'ok': False,
                'error': f'Could not check for a yt-dlp update: {exc}',
                'error_code': 'update-check-failed',
            }

        on_folder_copy = bool(ytdlp_dist.owning_folder(_ytdlp_dist_root(), YTDLP_PATH))
        if release['tag'] == version_before and on_folder_copy:
            mark_ytdlp_update_check(config)
            update_succeeded = True
            rollback_path = managed_binary_rollback_path('yt-dlp')
            rollback_version = _probe_ytdlp_binary(rollback_path) if rollback_path.exists() else ''
            _write_update_state(
                _ytdlp_update_state_path(), status='current',
                active_version=version_before, rollback_version=rollback_version,
                active_sha256=_compute_sha256(YTDLP_PATH) or '', error_code='',
            )
            write_persistent_log(
                f'yt-dlp {source_tag} update checked: active {version_before}; '
                f'rollback {rollback_version or "not retained yet"}.'
            )
            return {**base, 'ok': True, 'exit_code': 0, 'rollback_version': rollback_version}

        try:
            installed = install_ytdlp_runtime(config, release=release)
        except Exception as exc:  # noqa: BLE001
            write_persistent_log(f'yt-dlp {source_tag} update to {release["tag"]} failed: {exc}')
            return {
                **base, 'ok': False,
                'error': f'Could not install yt-dlp {release["tag"]}: {exc} The copy in use was kept.',
                'error_code': 'install-failed',
            }

        active_version = _probe_ytdlp_binary(YTDLP_PATH)
        if active_version != installed['version']:
            switch_ytdlp_to_previous()
            restored_version = _probe_ytdlp_binary(YTDLP_PATH)
            rollback_ok = restored_version == version_before
            error_code = 'post-update-health-failed' if rollback_ok else 'rollback-verification-failed'
            _write_update_state(
                _ytdlp_update_state_path(),
                status='rolled-back' if rollback_ok else 'rollback-failed',
                active_version=restored_version, rollback_version=installed['version'],
                active_sha256=_compute_sha256(YTDLP_PATH) or '', error_code=error_code,
            )
            write_persistent_log(
                f'yt-dlp {source_tag} {installed["version"]} failed from its folder; '
                f'{version_before} {"restored" if rollback_ok else "could not be verified"}.'
            )
            return {
                **base, 'ok': False, 'version_after': restored_version,
                'rollback_version': version_before, 'rolled_back': rollback_ok,
                'error': (
                    f'Updated yt-dlp failed its first run; '
                    f'{"restored " + version_before if rollback_ok else "the previous copy could not be verified"}.'
                ),
                'error_code': error_code,
            }

        mark_ytdlp_update_check(config)
        update_succeeded = True
        _ytdlp_version_probe.prime(active_version)
        _write_update_state(
            _ytdlp_update_state_path(), status='active',
            active_version=active_version, rollback_version=version_before,
            active_sha256=_compute_sha256(YTDLP_PATH) or '', error_code='',
        )
        write_persistent_log(
            f'yt-dlp {source_tag} update active {active_version}; '
            f'last-known-good rollback {version_before} retained.'
        )
        return {
            **base, 'ok': True, 'exit_code': 0,
            'version_after': active_version, 'rollback_version': version_before,
        }
    finally:
        if not update_succeeded:
            mark_ytdlp_update_attempt(config, succeeded=False)
        _YTDLP_UPDATE_LOCK.release()

def maybe_auto_update_ytdlp(config, *, after_failure=False):
    """Check for a yt-dlp update in the background once the interval passed.

    Fire-and-forget in a daemon thread so startup isn't blocked. The result
    is logged.

    Running downloads don't hold the update back. It goes into a new
    folder, so a download keeps the copy it started with and only later
    spawns use the new one.

    ``after_failure`` shortens the interval, because the fix for a site that
    changed is usually a yt-dlp build published since the last check.

    v4.47.0 NF18: the subprocess runner was extracted into
    ``_run_ytdlp_self_update`` so the on-demand ``/update-ytdlp`` endpoint
    can share the same logging + version-cache + throttle-marker semantics.
    """
    if not YTDLP_PATH.exists():
        return
    if not config.get("AutoUpdateYtDlp", True):
        return
    pinned_version = managed_binary_pin_for(config, 'yt-dlp')
    if pinned_version and get_ytdlp_version() == pinned_version:
        # Already where the user asked it to stay. Running the updater would
        # spawn a process, stage a copy and hash it to conclude nothing.
        return
    interval_hours = (
        _YTDLP_UPDATE_AFTER_FAILURE_HOURS if after_failure
        else _YTDLP_UPDATE_INTERVAL_HOURS
    )
    if not should_check_ytdlp_update(config, interval_hours):
        return
    threading.Thread(
        target=lambda: _run_ytdlp_self_update(config, source_tag='auto'),
        daemon=True,
    ).start()


# ── v4.47.0 NF6: companion self-update helpers ──
def parse_companion_release_tag(payload):
    """Return the release tag from a GitHub release payload, or ''.

    The tag names the version an update is checked against, so it is
    validated against the repository's own tag shape rather than trusted
    verbatim.
    """
    if not isinstance(payload, dict):
        return ''
    tag = str(payload.get('tag_name') or '').strip()
    if payload.get('draft') or payload.get('prerelease'):
        return ''
    return tag if re.fullmatch(r'v\d+\.\d+\.\d+', tag) else ''


def _header_int(headers, name):
    try:
        value = headers.get(name)
        return int(value) if value is not None and str(value).strip() else None
    except (AttributeError, TypeError, ValueError, OverflowError):
        return None


def observe_github_api_budget(response):
    """Record anonymous GitHub rate-limit headers without retaining a token."""
    headers = getattr(response, 'headers', {}) or {}
    remaining = _header_int(headers, 'X-RateLimit-Remaining')
    limit = _header_int(headers, 'X-RateLimit-Limit')
    reset_at = _header_int(headers, 'X-RateLimit-Reset')
    observe_system_clock(response)
    if remaining is None and limit is None and reset_at is None:
        return get_github_api_budget()
    snapshot = {
        'remaining': max(0, remaining) if remaining is not None else None,
        'limit': max(0, limit) if limit is not None else None,
        'resetAt': max(0, reset_at) if reset_at is not None else None,
        'source': 'github-api',
    }
    with _GITHUB_API_BUDGET_LOCK:
        _GITHUB_API_BUDGET.update(snapshot)
        return dict(_GITHUB_API_BUDGET)


def get_github_api_budget():
    with _GITHUB_API_BUDGET_LOCK:
        return dict(_GITHUB_API_BUDGET)


_SYSTEM_CLOCK_LOCK = threading.Lock()
_SYSTEM_CLOCK_STATE = {'measured': False, 'offsetSeconds': 0}


def observe_system_clock(response):
    """Compare the local clock against a server's `Date` header, for free.

    A machine whose clock is far out fails TLS validation and expires stored
    cookies early, and both look like a broken site rather than a broken
    clock. Every HTTP response the app already makes carries the reference,
    so no extra request is needed to see it.
    """
    headers = getattr(response, 'headers', {}) or {}
    try:
        measured = measure_system_clock_offset(headers.get('Date'))
    except (AttributeError, TypeError):
        # reason: a response double without a mapping header set is not a clock reading
        return get_system_clock_state()
    if not measured:
        return get_system_clock_state()
    with _SYSTEM_CLOCK_LOCK:
        _SYSTEM_CLOCK_STATE.update(measured)
        return dict(_SYSTEM_CLOCK_STATE)


def get_system_clock_state():
    with _SYSTEM_CLOCK_LOCK:
        return dict(_SYSTEM_CLOCK_STATE)


def get_preflight_output_folder(config):
    """Probe the folder the next download would be written into."""
    try:
        path = config.get('DownloadPath', '')
    except AttributeError:
        path = ''
    return probe_output_folder(path)


def get_preflight_state_location():
    """Probe where this launch keeps settings, queue and history."""
    return probe_state_location(INSTALL_DIR, portable=is_portable_mode())


def fetch_latest_companion_release_tag(timeout=15):
    """Resolve the newest published Release tag for this repository."""
    with first_party_http_get(
        COMPANION_UPDATE_RELEASE_API_URL,
        timeout=timeout,
        headers={'Accept': 'application/vnd.github+json'},
    ) as response:
        observe_github_api_budget(response)
        response.raise_for_status()
        try:
            payload = response.json()
        except Exception as exc:  # noqa: BLE001
            raise RuntimeError('Could not read the latest Astra Downloader release.') from exc
    tag = parse_companion_release_tag(payload)
    if not tag:
        raise RuntimeError('No published Astra Downloader release is available.')
    return tag


def fetch_latest_companion_version(timeout=15):
    """Return the version of the newest published Release, read from its tag.

    Releases are tagged ``v<APP_VERSION>``, and a downloaded update has to
    report this exact version in its staged health check before it replaces
    anything, so a tag that misnames its asset fails closed there.

    This used to read APP_VERSION out of this file at the tag, capped at
    256 KiB. The file passed that size in 2.9.0, so from then through 2.18.1
    every check ended in "exceeded its size limit" and no build could find
    an update. Never from a branch either: a bump that has not been released
    must not advertise one.
    """
    return fetch_latest_companion_release_tag(timeout=timeout)[1:]


def validate_companion_update_binary(path):
    """Cheap integrity sanity check before scheduling an exe replacement."""
    path = Path(path)
    if not path.exists():
        raise RuntimeError('Downloaded Astra Downloader update is missing.')
    if path.stat().st_size < COMPANION_UPDATE_MIN_BYTES:
        raise RuntimeError('Downloaded Astra Downloader update is too small to trust.')
    with open(path, 'rb') as fh:
        header = fh.read(2)
    if header != b'MZ':
        raise RuntimeError('Downloaded Astra Downloader update is not a Windows executable.')
    return True


def verify_companion_update_trust(path, expected_version):
    """Refuse a staged update whose signature or version resource doesn't fit.

    Runs before anything executes the staged file, and reads the version from
    the file's resource rather than by running it. Raises UpdateTrustError.
    A source checkout counts as an unsigned running copy and never inspects
    python.exe.
    """
    running = classify_running_copy(current_executable_path(), is_frozen_app())
    staged = check_update_trust(
        path,
        expected_version=expected_version,
        running_version=APP_VERSION,
        compare_versions=_compare_semver,
        running=running,
    )
    signer = f" by {staged.signer}" if staged.signer else ''
    write_persistent_log(
        f"Companion update trust check passed: update {staged.state}{signer}, "
        f"running copy {running.state}."
    )
    return staged


def probe_companion_update_binary(path, expected_version, timeout=30):
    """Run the staged companion's non-GUI startup check in the background."""
    expected_version = str(expected_version or '').strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?', expected_version):
        return False
    try:
        result = subprocess.run(
            [str(path), '--update-health-check', str(expected_version)],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
            env=fresh_app_child_env(),
        )
    except Exception as exc:  # noqa: BLE001
        write_persistent_log(f'Companion staged health check could not launch: {exc}')
        return False
    return result.returncode == 0


# Audit fix (version-skew loop): "update available" is decided by parsing
# APP_VERSION from the repo's main branch, but the artifact comes from
# releases/latest. When main is bumped before the release asset is published,
# releases/latest still serves the binary we're already running — every
# /update cycle would download the same exe, pass MZ/size/SHA validation,
# schedule a replace, restart, and report update_available again, forever.
# We persist the SHA-256 of the last update this install scheduled and refuse
# to schedule a replace whose digest matches it (or matches the running
# frozen binary). A genuinely newer release has a different digest, so it
# still installs normally.
def read_last_installed_update_sha256():
    """Lowercase hex digest of the last successfully activated update, or None."""
    data = load_json_file(_companion_update_state_path(), {})
    if not isinstance(data, dict):
        return None
    # Older state files had no status and are still valid. Once the recovery
    # helper has written a status, only an active install may suppress a retry;
    # activation and rollback failures must leave the release available again.
    status = str(data.get('status') or '').strip().lower()
    if status and status != 'active':
        return None
    value = data.get('sha256')
    if isinstance(value, str):
        value = value.strip().lower()
        if re.fullmatch(r'[0-9a-f]{64}', value):
            return value
    return None


def record_last_installed_update_sha256(digest, *, status='active', app_version=None,
                                        active_version=None, rollback_version=None):
    """Persist an update digest with an explicit activation status.

    The detached helper changes ``activation-pending`` to ``active`` only
    after replacement and a post-activation health probe. Recording the
    verified digest before detaching keeps one state writer in the normal
    production path without making a merely scheduled update suppress a
    retry. ``app_version`` names the build that digest belongs to; the
    downgrade guard reads the pair, so a self-update passes the release's
    version rather than the running one.

    A plain install passes ``active_version`` too. It replaces the whole
    record of what runs, because the fields an earlier update helper wrote
    describe the copy that was just replaced (installing 2.19.1 over a
    self-updated 2.19.0 kept reporting "active 2.19.0").
    """
    fields = {
        'sha256': str(digest).strip().lower(),
        'status': str(status or 'active').strip().lower(),
        'recorded_at': _utc_timestamp(),
        'app_version': str(app_version or APP_VERSION),
    }
    if active_version is not None:
        fields.update(
            active_version=str(active_version)[:32],
            rollback_version=str(rollback_version or '')[:32],
            error_code='',
        )
    try:
        _write_update_state(_companion_update_state_path(), **fields)
    except Exception as e:  # noqa: BLE001
        write_persistent_log(f"Could not persist companion update state: {e}")


def _safe_update_paths(update_path, target_path=None):
    install_root = INSTALL_DIR.resolve()
    update = Path(update_path).resolve()
    target = Path(target_path or install_target_exe()).resolve()
    if target.name != 'AstraDownloader.exe':
        raise RuntimeError(f'Refusing to update unexpected target: {target}')
    if target.parent != install_root:
        raise RuntimeError(f'Refusing to update outside install dir: {target}')
    if update.parent != install_root or not update.name.startswith('.AstraDownloader.update.'):
        raise RuntimeError(f'Refusing to apply untrusted update path: {update}')
    return update, target


def schedule_companion_update_restart(
    update_path, target_path=None, restart_args=None, pid=None,
    expected_sha256=None, expected_version='', previous_version='',
):
    """Schedule after-exit replacement and relaunch of AstraDownloader.exe.

    The running PyInstaller executable cannot be overwritten in-place on
    Windows. A detached helper waits for this PID to exit, re-verifies the
    staged binary's SHA-256 and startup check, retains one verified backup,
    atomically replaces the managed executable, repeats the startup check, and
    restores the backup before relaunch if post-activation health fails.
    """
    update, target = _safe_update_paths(update_path, target_path)
    # An empty list is a real choice (relaunch with the window open); only
    # None means the background default.
    restart_args = ['--start-server'] if restart_args is None else list(restart_args)
    current_pid = int(pid or os.getpid())
    expected_digest = str(expected_sha256 or '').strip().lower()
    expected_version = str(expected_version or '').strip()[:32]
    previous_version = str(previous_version or '').strip()[:32]
    if not re.fullmatch(r'[0-9a-f]{64}', expected_digest):
        raise RuntimeError('A verified SHA-256 is required to schedule the companion update.')
    version_pattern = r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?'
    if not re.fullmatch(version_pattern, expected_version) or not re.fullmatch(version_pattern, previous_version):
        raise RuntimeError('Both active and target companion versions are required for rollback.')
    backup = INSTALL_DIR / COMPANION_ROLLBACK_FILENAME
    state_path = _companion_update_state_path()
    INSTALL_DIR.mkdir(parents=True, exist_ok=True)

    if sys.platform == 'win32':
        script = INSTALL_DIR / f".AstraDownloader.apply-update.{uuid.uuid4().hex}.ps1"
        script.write_text(r'''
param(
    [int] $ProcessId,
    [string] $SourcePath,
    [string] $TargetPath,
    [string] $BackupPath,
    [string] $StatePath,
    [string] $RestartArgs,
    [string] $ExpectedSHA256,
    [string] $ExpectedVersion,
    [string] $PreviousVersion
)
$ErrorActionPreference = 'Stop'
# A parent shell can prepend incompatible modules to PSModulePath.
Import-Module "$PSHOME\Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1" -Force
Import-Module "$PSHOME\Modules\CimCmdlets\CimCmdlets.psd1" -Force
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class AstraDeckMoveFile {
    [DllImport("kernel32.dll", SetLastError=true, CharSet=CharSet.Unicode)]
    public static extern bool MoveFileEx(string existingFileName, string newFileName, int flags);
}
'@
$MOVEFILE_REPLACE_EXISTING = 0x1
$MOVEFILE_WRITE_THROUGH = 0x8
$flags = $MOVEFILE_REPLACE_EXISTING -bor $MOVEFILE_WRITE_THROUGH

function Move-Replace([string] $Source, [string] $Destination) {
    $ok = [AstraDeckMoveFile]::MoveFileEx($Source, $Destination, $flags)
    if (-not $ok) {
        $err = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
        throw "MoveFileEx failed with Win32 error $err"
    }
}

function Copy-Verified([string] $Source, [string] $Destination) {
    $temp = "$Destination.$([Guid]::NewGuid().ToString('N')).tmp"
    Copy-Item -LiteralPath $Source -Destination $temp -Force
    $sourceHash = (Get-FileHash -LiteralPath $Source -Algorithm SHA256).Hash.ToLower()
    $copyHash = (Get-FileHash -LiteralPath $temp -Algorithm SHA256).Hash.ToLower()
    if ($sourceHash -ne $copyHash) { throw 'Retained backup digest mismatch' }
    Move-Replace $temp $Destination
    return $sourceHash
}

function Test-Companion([string] $Path, [string] $Version) {
    $probe = Start-Process -FilePath $Path -ArgumentList @('--update-health-check', $Version) -WindowStyle Hidden -PassThru
    $probeFinished = $false
    try {
        # A very short health probe can exit between Start-Process and
        # Wait-Process. In that race Wait-Process reports "process not found"
        # even though the probe completed successfully. Read live state first
        # and re-check it after any wait failure before declaring a bad build.
        $probe.Refresh()
        if ($probe.HasExited) {
            $probeFinished = $true
        } else {
            Wait-Process -Id $probe.Id -Timeout 30 -ErrorAction Stop | Out-Null
            $probe.Refresh()
            $probeFinished = $probe.HasExited
        }
    } catch {
        try {
            $probe.Refresh()
            $probeFinished = $probe.HasExited
        } catch {
            # The process object can lose its handle after a fast exit. A
            # missing live process is still a completed probe; its ExitCode
            # remains available on the original Process object when possible.
            $probeFinished = $null -eq (Get-Process -Id $probe.Id -ErrorAction SilentlyContinue)
        }
    }
    if (-not $probeFinished) {
        try { Stop-Process -Id $probe.Id -Force -ErrorAction SilentlyContinue } catch {}
        return $false
    }
    return $probe.ExitCode -eq 0
}

function Write-RecoveryState([string] $Status, [string] $ActiveVersion, [string] $RollbackVersion, [string] $ErrorCode) {
    $state = [ordered]@{
        sha256 = if ($Status -eq 'active') { $ExpectedSHA256.ToLower() } else { '' }
        app_version = $ExpectedVersion
        status = $Status
        active_version = $ActiveVersion
        rollback_version = $RollbackVersion
        error_code = $ErrorCode
        updated_at = [DateTime]::UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'")
    }
    $temp = "$StatePath.$([Guid]::NewGuid().ToString('N')).tmp"
    $json = $state | ConvertTo-Json
    $encoding = New-Object Text.UTF8Encoding($false)
    $bytes = $encoding.GetBytes($json + [Environment]::NewLine)
    $stream = [IO.File]::Open($temp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        $stream.Write($bytes, 0, $bytes.Length)
        $stream.Flush($true)
    } finally {
        $stream.Dispose()
    }
    Move-Replace $temp $StatePath
}

function Get-OwnedProcess($Process, [long] $ExpectedStartTicks = -1, [string] $ExpectedPath = '') {
    try {
        if ($Process.HasExited -or $Process.Id -eq $PID -or $Process.SessionId -ne $helperSession) { return $null }
        $path = [IO.Path]::GetFullPath($Process.Path)
        if ($ExpectedPath -and -not [string]::Equals($path, $ExpectedPath, [StringComparison]::OrdinalIgnoreCase)) { return $null }
        # Keep the process handle open so a reused PID cannot redirect Kill().
        $null = $Process.Handle
        $started = $Process.StartTime.ToUniversalTime().Ticks
        if ($ExpectedStartTicks -ge 0 -and $started -ne $ExpectedStartTicks) { return $null }
        $record = Get-CimInstance -ClassName Win32_Process -Filter "ProcessId = $($Process.Id)" -ErrorAction Stop
        $owner = Invoke-CimMethod -InputObject $record -MethodName GetOwnerSid -ErrorAction Stop
        if ($owner.ReturnValue -ne 0 -or $owner.Sid -ne $helperOwner) { return $null }
        if ($Process.HasExited) { return $null }
        return [pscustomobject]@{
            Process = $Process; StartTicks = $started; Path = $path
            ParentId = [int] $record.ParentProcessId; Depth = 0
        }
    } catch {
        # Exited, inaccessible, or unidentifiable processes are never force-stopped.
        return $null
    }
}

function Get-OwnedTargetProcess($Process, [long] $ExpectedStartTicks = -1) {
    return Get-OwnedProcess $Process $ExpectedStartTicks $targetFullPath
}

function Get-TargetProcesses {
    foreach ($candidate in (Get-Process)) {
        $owned = Get-OwnedTargetProcess $candidate
        if ($null -ne $owned) { $owned } else { $candidate.Dispose() }
    }
}

function Update-CompanionProcesses([hashtable] $Tracked) {
    foreach ($root in (Get-TargetProcesses)) {
        $key = "$($root.Process.Id):$($root.StartTicks)"
        if ($Tracked.ContainsKey($key)) { $root.Process.Dispose() } else { $Tracked[$key] = $root }
    }
    $pending = New-Object Collections.Queue
    foreach ($known in $Tracked.Values) { $pending.Enqueue($known) }
    $visited = @{}
    $runtimeNames = @('yt-dlp.exe', 'ffmpeg.exe', 'ffprobe.exe', 'deno.exe', 'node.exe',
        'quickjs.exe', 'qjs.exe', 'whisper-cli.exe', 'python.exe', 'pythonw.exe')
    while ($pending.Count -gt 0) {
        $parent = $pending.Dequeue()
        $parentKey = "$($parent.Process.Id):$($parent.StartTicks)"
        if ($visited.ContainsKey($parentKey)) { continue }
        $visited[$parentKey] = $true
        $children = Get-CimInstance -ClassName Win32_Process -Filter "ParentProcessId = $($parent.Process.Id)" -ErrorAction Stop
        foreach ($record in $children) {
            $child = Get-Process -Id $record.ProcessId -ErrorAction SilentlyContinue
            if ($null -eq $child) { continue }
            $owned = Get-OwnedProcess $child
            $isCompanion = [string]::Equals($parent.Path, $targetFullPath, [StringComparison]::OrdinalIgnoreCase)
            if ($null -eq $owned -or $owned.ParentId -ne $parent.Process.Id -or $owned.StartTicks -lt $parent.StartTicks -or
                ($parent.Process.HasExited -and $owned.StartTicks -gt $parent.Process.ExitTime.ToUniversalTime().Ticks) -or
                ($isCompanion -and $runtimeNames -notcontains [IO.Path]::GetFileName($owned.Path).ToLowerInvariant() -and
                    -not [string]::Equals($owned.Path, $targetFullPath, [StringComparison]::OrdinalIgnoreCase))) {
                $child.Dispose()
                continue
            }
            # Retain identities after a parent exits. Its exit time bounds
            # child creation and prevents a reused parent PID joining this tree.
            $key = "$($child.Id):$($owned.StartTicks)"
            if ($Tracked.ContainsKey($key)) {
                $child.Dispose()
                $owned = $Tracked[$key]
            } else {
                $Tracked[$key] = $owned
            }
            $owned.Depth = [Math]::Max($owned.Depth, $parent.Depth + 1)
            $pending.Enqueue($owned)
        }
    }
}

function Wait-CompanionExit([double] $GraceSeconds = 45) {
    $initiator = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    $deadline = [DateTime]::UtcNow.AddSeconds($GraceSeconds)
    $tracked = @{}
    try {
        do {
            Update-CompanionProcesses $tracked
            $remaining = @($tracked.Values | Where-Object { -not $_.Process.HasExited })
            $initiatorRunning = $null -ne $initiator -and -not $initiator.HasExited
            if ($remaining.Count -eq 0 -and -not $initiatorRunning) { return }
            if ([DateTime]::UtcNow -ge $deadline) { break }
            Start-Sleep -Milliseconds 250
        } while ($true)
        # Hang-only. Each kill already waits at most 5 s and there are three
        # passes. The scans in between ask WMI about every tracked process,
        # about 1 to 2 s each on a PC running 1,200 processes, and a 15 s limit
        # ran out before the first kill was even tried (2026-12-18).
        $forceDeadline = [DateTime]::UtcNow.AddSeconds(90)
        for ($attempt = 0; $attempt -lt 3; $attempt++) {
            Update-CompanionProcesses $tracked
            foreach ($snapshot in ($tracked.Values | Sort-Object Depth -Descending)) {
                if ($snapshot.Process.HasExited) { continue }
                if ([DateTime]::UtcNow -ge $forceDeadline) { throw 'Companion child shutdown timed out' }
                $live = Get-Process -Id $snapshot.Process.Id -ErrorAction SilentlyContinue
                if ($null -eq $live) { continue }
                try {
                    $verified = Get-OwnedProcess $live $snapshot.StartTicks $snapshot.Path
                    if ($null -eq $verified -or $verified.ParentId -ne $snapshot.ParentId) {
                        if ($snapshot.Process.HasExited) { continue }
                        throw 'Companion process identity changed before shutdown'
                    }
                    try { $verified.Process.Kill() } catch {
                        if ($verified.Process.HasExited) { continue }
                        throw
                    }
                    if (-not $verified.Process.WaitForExit(5000)) { throw 'Companion process did not exit after shutdown' }
                } finally { $live.Dispose() }
            }
            Update-CompanionProcesses $tracked
            if (@($tracked.Values | Where-Object { -not $_.Process.HasExited }).Count -eq 0) { break }
        }
        if (@($tracked.Values | Where-Object { -not $_.Process.HasExited }).Count -gt 0 -or
            ($null -ne $initiator -and -not $initiator.HasExited)) {
            throw 'Companion processes are still running; executable was not replaced'
        }
    } finally {
        foreach ($snapshot in $tracked.Values) { $snapshot.Process.Dispose() }
        if ($null -ne $initiator) { $initiator.Dispose() }
    }
}

function Enter-InstallLock([double] $TimeoutSeconds = 90) {
    $lockPath = Join-Path ([IO.Path]::GetDirectoryName($TargetPath)) '.AstraDownloader.install.lock'
    $stream = [IO.File]::Open($lockPath, [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::ReadWrite)
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    try {
        do {
            try {
                if ($stream.Length -eq 0) {
                    $stream.WriteByte(0)
                    $stream.Flush($true)
                }
                $stream.Lock(0, 1)
                return $stream
            } catch [IO.IOException] {
                if ([DateTime]::UtcNow -ge $deadline) { throw 'Another Astra Downloader installation is still running' }
                Start-Sleep -Milliseconds 250
            }
        } while ($true)
    } catch {
        $stream.Dispose()
        throw
    }
}

function Write-TargetSidecar([string] $Digest) {
    if (-not $refreshSidecar) { return }
    $expectedText = "$Digest  $([IO.Path]::GetFileName($TargetPath))"
    if ([IO.File]::ReadAllText($targetSidecar).Trim() -eq $expectedText) { return }
    $temp = "$targetSidecar.$([Guid]::NewGuid().ToString('N')).tmp"
    $bytes = [Text.Encoding]::ASCII.GetBytes($expectedText + "`n")
    $stream = [IO.File]::Open($temp, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try {
        $stream.Write($bytes, 0, $bytes.Length)
        $stream.Flush($true)
    } finally {
        $stream.Dispose()
    }
    try { Move-Replace $temp $targetSidecar }
    finally { Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue }
}

$targetFullPath = [IO.Path]::GetFullPath($TargetPath)
$helperSession = (Get-Process -Id $PID).SessionId
$helperOwner = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$targetSidecar = "$TargetPath.sha256"
$refreshSidecar = $false
$installLock = $null
$activated = $false
$stopped = $false
$restartVerified = $false
$failureCode = 'staged-health-failed'
try {
    $installLock = Enter-InstallLock
    $refreshSidecar = Test-Path -LiteralPath $targetSidecar -PathType Leaf
    $sourceHash = (Get-FileHash -LiteralPath $SourcePath -Algorithm SHA256).Hash.ToLower()
    if ($sourceHash -ne $ExpectedSHA256.ToLower()) { throw 'Staged update digest changed before activation' }
    if (-not (Test-Companion $SourcePath $ExpectedVersion)) { throw 'Staged update health check failed' }
    if (-not (Test-Path -LiteralPath $TargetPath)) { throw 'Managed companion target is missing' }
    $failureCode = 'installed-version-changed'
    if (-not (Test-Companion $TargetPath $PreviousVersion)) { throw 'Installed companion changed while the update waited' }
    $failureCode = 'process-shutdown-failed'
    Wait-CompanionExit
    $stopped = $true
    $failureCode = 'backup-verification-failed'
    $rollbackHash = Copy-Verified $TargetPath $BackupPath
    $failureCode = 'activation-failed'
    Move-Replace $SourcePath $TargetPath
    $activated = $true
    $targetHash = (Get-FileHash -LiteralPath $TargetPath -Algorithm SHA256).Hash.ToLower()
    if ($targetHash -ne $ExpectedSHA256.ToLower() -or -not (Test-Companion $TargetPath $ExpectedVersion)) {
        throw 'Post-update companion health check failed'
    }
    Write-TargetSidecar $targetHash
    $restartVerified = $true
    Write-RecoveryState 'active' $ExpectedVersion $PreviousVersion ''
} catch {
    $restartVerified = $false
    # Never overwrite shared recovery state while another installer holds it.
    if ($null -eq $installLock) { throw }
    if ($activated) {
        try {
            if (-not (Test-Path -LiteralPath $BackupPath)) { throw 'Companion rollback backup is missing' }
            $restoredHash = Copy-Verified $BackupPath $TargetPath
            if (-not (Test-Companion $TargetPath $PreviousVersion)) { throw 'Restored companion health check failed' }
            Write-TargetSidecar $restoredHash
            $restartVerified = $true
            Write-RecoveryState 'rolled-back' $PreviousVersion $PreviousVersion 'post-update-health-failed'
        } catch {
            $restartVerified = $false
            Write-RecoveryState 'rollback-failed' '' $PreviousVersion 'rollback-verification-failed'
        }
    } else {
        # The app closes on its own once it schedules this helper, so a failure
        # before the swap still has to bring the unchanged copy back. If it
        # can't be stopped it is still running and needs no relaunch.
        if (-not $stopped -and $failureCode -ne 'process-shutdown-failed') {
            try {
                Wait-CompanionExit
                $stopped = $true
            } catch {
                $stopped = $false
            }
        }
        # A failed copy can leave the unchanged old executable healthy.
        if ($stopped -and (Test-Path -LiteralPath $TargetPath)) {
            $restartVerified = Test-Companion $TargetPath $PreviousVersion
        }
        Write-RecoveryState 'activation-failed' $PreviousVersion $PreviousVersion $failureCode
    }
} finally {
    try {
        if ($restartVerified) {
            Start-Process -FilePath $TargetPath -ArgumentList $RestartArgs -WindowStyle Hidden
        }
    } finally {
        if ($null -ne $installLock) {
            try { $installLock.Unlock(0, 1) } finally { $installLock.Dispose() }
        }
        Remove-Item -LiteralPath $SourcePath -Force -ErrorAction SilentlyContinue
        Remove-Item -LiteralPath $MyInvocation.MyCommand.Path -Force -ErrorAction SilentlyContinue
    }
}
'''.lstrip(), encoding='utf-8')
        args = [
            system32_command('powershell'), '-NoProfile', '-ExecutionPolicy', 'Bypass',
            '-File', str(script),
            '-ProcessId', str(current_pid),
            '-SourcePath', str(update),
            '-TargetPath', str(target),
            '-BackupPath', str(backup),
            '-StatePath', str(state_path),
            '-RestartArgs', command_line(restart_args),
            '-ExpectedSHA256', expected_digest,
            '-ExpectedVersion', expected_version,
            '-PreviousVersion', previous_version,
        ]
        # The helper's probes and relaunch inherit this environment.
        subprocess.Popen(args, creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP,
                         env=fresh_app_child_env())
    else:
        script = INSTALL_DIR / f".AstraDownloader.apply-update.{uuid.uuid4().hex}.py"
        script.write_text('''\
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone

pid = int(sys.argv[1])
source = sys.argv[2]
target = sys.argv[3]
backup = sys.argv[4]
state_path = sys.argv[5]
expected_sha256 = sys.argv[6]
expected_version = sys.argv[7]
previous_version = sys.argv[8]
restart_args = sys.argv[9:]

def digest(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest().lower()

def durable_replace(source_path, destination_path):
    os.replace(source_path, destination_path)
    try:
        directory_fd = os.open(os.path.dirname(destination_path) or '.', os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(directory_fd)
    finally:
        os.close(directory_fd)

def atomic_copy(source_path, destination_path):
    temp = destination_path + '.' + uuid.uuid4().hex + '.tmp'
    shutil.copyfile(source_path, temp)
    if digest(source_path) != digest(temp):
        raise RuntimeError('Retained backup digest mismatch')
    durable_replace(temp, destination_path)

def healthy(path, version):
    return subprocess.run(
        [path, '--update-health-check', version],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30,
    ).returncode == 0

def write_state(status, active_version, rollback_version, error_code):
    payload = {
        'sha256': expected_sha256 if status == 'active' else '',
        'app_version': expected_version,
        'status': status, 'active_version': active_version,
        'rollback_version': rollback_version, 'error_code': error_code,
        'updated_at': datetime.now(timezone.utc).isoformat(timespec='seconds').replace('+00:00', 'Z'),
    }
    temp = state_path + '.' + uuid.uuid4().hex + '.tmp'
    with open(temp, 'w', encoding='utf-8') as stream:
        json.dump(payload, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    durable_replace(temp, state_path)

deadline = time.time() + 45
while time.time() < deadline:
    try:
        os.kill(pid, 0)
    except OSError:
        break
    time.sleep(0.25)
activated = False
try:
    if digest(source) != expected_sha256.lower() or not healthy(source, expected_version):
        raise RuntimeError('Staged companion verification failed')
    atomic_copy(target, backup)
    durable_replace(source, target)
    activated = True
    if digest(target) != expected_sha256.lower() or not healthy(target, expected_version):
        raise RuntimeError('Post-update companion health check failed')
    write_state('active', expected_version, previous_version, '')
except Exception:
    if activated and os.path.exists(backup):
        try:
            atomic_copy(backup, target)
            if not healthy(target, previous_version):
                raise RuntimeError('Restored companion health check failed')
            write_state('rolled-back', previous_version, previous_version, 'post-update-health-failed')
        except Exception:
            write_state('rollback-failed', '', previous_version, 'rollback-verification-failed')
    else:
        write_state('activation-failed', previous_version, previous_version, 'staged-health-failed')
finally:
    if os.path.exists(target):
        subprocess.Popen([target] + restart_args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        os.remove(source)
    except OSError:
        # reason: the source may already be removed after the replacement handoff
        pass
    try:
        os.remove(__file__)
    except OSError:
        # reason: self-delete is best-effort after the updater process has detached
        pass
''', encoding='utf-8')
        subprocess.Popen([
            sys.executable, str(script), str(current_pid), str(update), str(target),
            str(backup), str(state_path), expected_digest, expected_version,
            previous_version,
        ] + restart_args, env=fresh_app_child_env())
    return {
        'scheduled': True, 'target': str(target), 'source': str(update),
        'rollback': str(backup), 'active_version': expected_version,
        'rollback_version': previous_version,
    }


def schedule_companion_process_exit(delay=0.6):
    """Exit after the HTTP response has a chance to flush."""
    def _exit_later():
        time.sleep(delay)
        write_persistent_log('Exiting for Astra Downloader self-update.')
        # os._exit skips atexit, and this exit is on purpose.
        discard_native_trace()
        os._exit(0)

    threading.Thread(target=_exit_later, daemon=True, name='AstraDownloaderSelfUpdateExit').start()


APP_UPDATE_FIRST_CHECK_DELAY_SECONDS = 90
APP_UPDATE_CHECK_INTERVAL_SECONDS = 6 * 60 * 60
APP_UPDATE_RETRY_SECONDS = 5 * 60


def companion_self_update_supported():
    """Whether this copy can replace itself with a GitHub release.

    True for the installed one-file app and a portable one-file copy. A source
    run has no exe to replace, a portable one-folder build has to be
    re-extracted, and a downloaded copy installs itself instead.
    """
    if not is_frozen_app():
        return False
    if is_onedir_build():
        return False
    if is_portable_mode():
        return True
    try:
        return current_executable_path() == install_target_exe().resolve()
    except OSError:
        return False


def check_companion_update(timeout=15):
    """Ask GitHub for the newest release without downloading it."""
    try:
        latest = fetch_latest_companion_version(timeout=timeout)
    except Exception as error:  # noqa: BLE001
        write_persistent_log(f'App update check failed: {error}')
        return {
            'ok': False, 'update_available': False,
            'current_version': APP_VERSION, 'latest_version': '',
        }
    return {
        'ok': True,
        'update_available': _compare_semver(latest, APP_VERSION) > 0,
        'current_version': APP_VERSION,
        'latest_version': latest,
    }


def _run_companion_self_update(restart=True, dl_manager=None, restart_args=None):
    if not _COMPANION_UPDATE_LOCK.acquire(blocking=False):
        return {
            'ok': False,
            'error': 'An Astra Downloader update is already in progress.',
            'error_code': 'update-in-progress',
            'current_version': APP_VERSION,
            'latest_version': '',
        }
    # TOCTOU guard: the /update route checks active_count() once at entry, but
    # the version fetch + exe download + SHA fetch + staged health probe below
    # can take minutes. Pause download intake for the duration so a /download
    # or /queue/resume accepted on another waitress thread cannot spawn a
    # yt-dlp tree that os._exit(0) would orphan; resume on every outcome that
    # leaves this process running.
    intake_was_paused = True
    intake_paused_here = False
    if dl_manager is not None:
        intake_was_paused = bool(getattr(dl_manager, 'intake_paused', False))
        if not intake_was_paused:
            if dl_manager.pause_intake():
                intake_paused_here = True
            else:
                write_persistent_log(
                    'Companion update: could not pause download intake; '
                    'relying on the pre-restart in-flight re-check.'
                )
    try:
        result = _run_companion_self_update_unlocked(
            restart=restart, dl_manager=dl_manager, restart_args=restart_args,
        )
        if (intake_paused_here and restart and result.get('ok')
                and result.get('status') == 'restart_scheduled'):
            # This process is about to os._exit(0): keep the live intake pause
            # so nothing can spawn yt-dlp in the exit window, but persist the
            # user's pre-update flag so the relaunched companion doesn't come
            # up silently paused.
            intake_paused_here = False
            try:
                dl_manager.persist_intake_flag(intake_was_paused)
            except Exception as e:  # noqa: BLE001
                write_persistent_log(f"Companion update: could not persist the pre-update intake flag: {e}")
        return result
    finally:
        try:
            if intake_paused_here:
                dl_manager.resume_intake()
        finally:
            _COMPANION_UPDATE_LOCK.release()


def _run_companion_self_update_unlocked(restart=True, dl_manager=None, restart_args=None):
    current_version = APP_VERSION
    if is_portable_mode() and is_onedir_build():
        return {
            'ok': False,
            'error': (
                'The one-folder portable build cannot replace only its executable. '
                'Download the next one-folder archive to update it.'
            ),
            'error_code': 'portable-onedir-update-unsupported',
            'current_version': current_version,
            'latest_version': '',
        }
    try:
        latest_version = fetch_latest_companion_version()
    except Exception as e:  # noqa: BLE001
        write_persistent_log(f"Companion update version check failed: {e}")
        return {
            'ok': False,
            'error': 'Could not check latest Astra Downloader version. Check Astra Downloader logs for details.',
            'error_code': 'version-check-failed',
            'current_version': current_version,
            'latest_version': '',
        }

    if _compare_semver(latest_version, current_version) <= 0:
        return {
            'ok': True,
            'update_available': False,
            'status': 'current',
            'current_version': current_version,
            'latest_version': latest_version,
        }

    update_path = INSTALL_DIR / f".AstraDownloader.update.{uuid.uuid4().hex}.exe"
    try:
        download_file_atomic(
            COMPANION_UPDATE_EXE_URL,
            update_path,
            timeout=COMPANION_UPDATE_TIMEOUT_SECONDS,
            chunk_size=65536,
        )
        validate_companion_update_binary(update_path)
        expected_hash = fetch_expected_sha256(
            COMPANION_UPDATE_SHA256_URL,
            target_asset='AstraDownloader.exe',
            timeout=15,
        )
        if not expected_hash:
            write_persistent_log("Companion update refused: the release has no SHA-256 sidecar.")
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: failed update cleanup may already have been completed by recovery
                pass
            return {
                'ok': False,
                'error': 'Could not install Astra Downloader update: SHA-256 sidecar unavailable.',
                'error_code': 'sha256-sidecar-missing',
                'current_version': current_version,
                'latest_version': latest_version,
            }
        try:
            verify_file_sha256(update_path, expected_hash)
        except Exception as e:  # noqa: BLE001
            write_persistent_log(f"Companion update SHA-256 verification failed: {e}")
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: failed hash cleanup is best-effort before returning the verification error
                pass
            return {
                'ok': False,
                'error': 'Could not install Astra Downloader update: SHA-256 verification failed.',
                'error_code': 'sha256-verification-failed',
                'current_version': current_version,
                'latest_version': latest_version,
            }
        # The hash and the EXE come from the same release, so the hash alone
        # can't tell a hijacked release from a real one. Nothing has run the
        # staged file yet, and nothing will unless this passes.
        try:
            verify_companion_update_trust(update_path, latest_version)
        except UpdateTrustError as e:
            write_persistent_log(f"Companion update refused ({e.code}): {e}")
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: refused-update cleanup is best-effort before returning the trust error
                pass
            return {
                'ok': False,
                'error': f'Could not install Astra Downloader update: {e}',
                'error_code': e.code,
                'current_version': current_version,
                'latest_version': latest_version,
            }
        if not probe_companion_update_binary(update_path, latest_version):
            write_persistent_log(
                f"Companion update refused: the staged copy failed its startup check for {latest_version}."
            )
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: staged health-check cleanup is best-effort before returning the failure
                pass
            return {
                'ok': False,
                'error': 'Downloaded Astra Downloader update failed its staged startup check.',
                'error_code': 'staged-health-check-failed',
                'current_version': current_version,
                'latest_version': latest_version,
            }
        # Version-skew guard (see read_last_installed_update_sha256): the
        # artifact digest equals expected_hash — verify_file_sha256 just
        # proved it — so compare that against the running frozen binary and
        # the last update this install activated. A match means the
        # releases/latest asset has not actually changed (main's APP_VERSION
        # was bumped ahead of the release), and installing it again can only
        # loop, never advance the version.
        downloaded_digest = str(expected_hash).strip().lower()
        same_as_running = False
        if is_frozen_app():
            try:
                same_as_running = _compute_sha256(current_executable_path()) == downloaded_digest
            except Exception:
                # reason: a missing or changing running binary simply cannot prove digest equality
                same_as_running = False
        if same_as_running or downloaded_digest == read_last_installed_update_sha256():
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: duplicate-release cleanup is best-effort after the digest comparison
                pass
            write_persistent_log(
                f"Companion update skipped: releases/latest asset (sha256 "
                f"{downloaded_digest[:12]}...) matches the installed binary; the "
                f"release for {latest_version} is not published yet."
            )
            return {
                'ok': True,
                'update_available': False,
                'status': 'release-pending',
                'current_version': current_version,
                'latest_version': latest_version,
            }
        # Re-check in-flight work immediately before committing to the
        # restart. The route's entry check ran minutes ago (download +
        # verification above); anything accepted since then would be
        # orphaned by schedule_companion_process_exit's os._exit(0).
        if dl_manager is not None:
            in_flight = dl_manager.active_count()
            if in_flight > 0:
                try:
                    update_path.unlink(missing_ok=True)
                except Exception:
                    # reason: in-flight update cleanup is best-effort before returning the guard error
                    pass
                write_persistent_log(
                    f"Companion update aborted: {in_flight} download(s) started "
                    f"while the update was being prepared."
                )
                active_downloads = (
                    f"{in_flight} download is"
                    if in_flight == 1
                    else f"{in_flight} downloads are"
                )
                return {
                    'ok': False,
                    'error': f"{active_downloads} still in flight. Wait for them to finish, then try again. "
                             f"The companion update must restart Astra Downloader after atomically replacing the executable.",
                    'error_code': 'downloads-in-flight',
                    'inFlight': in_flight,
                    'current_version': current_version,
                    'latest_version': latest_version,
                }
        _write_update_state(
            _companion_update_state_path(), status='activation-pending',
            active_version=current_version, rollback_version=current_version,
            active_sha256='', rollback_sha256='', error_code='',
        )
        restart_args = ['--start-server'] if restart_args is None else list(restart_args)
        if is_portable_mode() and '--portable' not in restart_args:
            restart_args.append('--portable')
        try:
            schedule = schedule_companion_update_restart(
                update_path, install_target_exe(), restart_args,
                expected_sha256=downloaded_digest,
                expected_version=latest_version,
                previous_version=current_version,
            )
            # The detached helper is still authoritative for the final
            # ``active`` state, but production records the verified digest
            # before it exits so an interrupted handoff is diagnosable and
            # cannot be mistaken for an already-installed release.
            record_last_installed_update_sha256(
                downloaded_digest, status='activation-pending',
                app_version=latest_version,
            )
            if restart:
                schedule_companion_process_exit()
        except Exception as schedule_error:  # noqa: BLE001
            write_persistent_log(f"Companion update scheduling failed: {schedule_error}")
            try:
                _write_update_state(
                    _companion_update_state_path(), status='activation-failed',
                    active_version=current_version, rollback_version=current_version,
                    active_sha256='', rollback_sha256='', error_code='schedule-failed',
                )
            except Exception as state_error:  # noqa: BLE001
                write_persistent_log(
                    f"Could not persist failed companion update scheduling state: {state_error}"
                )
            try:
                update_path.unlink(missing_ok=True)
            except Exception:
                # reason: failed scheduling cleanup is best-effort after the terminal state is recorded
                pass
            return {
                'ok': False,
                'error': 'Could not schedule Astra Downloader to restart for the update.',
                'error_code': 'schedule-failed',
                'current_version': current_version,
                'latest_version': latest_version,
            }
        write_persistent_log(
            f"Companion update scheduled ({current_version} -> {latest_version}) via {update_path}"
        )
        return {
            'ok': True,
            'update_available': True,
            'status': 'restart_scheduled',
            'current_version': current_version,
            'latest_version': latest_version,
            'active_version': latest_version,
            'rollback_version': current_version,
            'restart': bool(restart),
            'target': schedule.get('target'),
        }
    except Exception as e:  # noqa: BLE001
        write_persistent_log(f"Companion update failed: {e}")
        try:
            update_path.unlink(missing_ok=True)
        except Exception:
            # reason: failed update cleanup is best-effort after the primary error is recorded
            pass
        return {
            'ok': False,
            'error': 'Could not install Astra Downloader update. Check Astra Downloader logs for details.',
            'error_code': 'install-failed',
            'current_version': current_version,
            'latest_version': latest_version,
        }


# ── v1.2.0: integrations stamp (idempotent shortcut/protocol/task registration) ──
_SYSTEM_PROXY_INTERNET_SETTINGS_KEY = (
    r'Software\Microsoft\Windows\CurrentVersion\Internet Settings'
)


def detect_system_proxy():
    """Return the machine's configured proxy as a yt-dlp `--proxy` URL, or "".

    Read from the per-user WinINET configuration in HKCU, which is what the
    Windows "Proxy" settings page writes and what most desktop applications
    honour. HKCU keeps this unelevated and per-user, matching every other
    integration this app touches.

    `ProxyEnable` being 0 means the user turned the proxy off, so a stale
    `ProxyServer` string left in the registry is deliberately ignored rather
    than treated as configuration. Parsing and validation live in config.py so
    a malformed registry value is refused by exactly the rules a typed proxy
    would face.
    """
    if sys.platform != 'win32':
        return ""
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _SYSTEM_PROXY_INTERNET_SETTINGS_KEY
        )
        try:
            try:
                enabled, _ = winreg.QueryValueEx(key, 'ProxyEnable')
            except FileNotFoundError:
                return ""
            if not int(enabled or 0):
                return ""
            try:
                server, _ = winreg.QueryValueEx(key, 'ProxyServer')
            except FileNotFoundError:
                return ""
        finally:
            winreg.CloseKey(key)
    except OSError as error:
        # reason: an unreadable Internet Settings key means "no detectable
        # proxy", which is the same answer as a disabled one. It must not stop
        # a download or a settings page from rendering.
        write_persistent_log(f'Could not read the system proxy configuration: {error}')
        return ""
    except (TypeError, ValueError):
        return ""
    return parse_wininet_proxy_server(server)


# ── first-party network policy ───────────────────────────────────────────────
#
# Downloads have always honoured the configured proxy and network identity,
# because those reach yt-dlp as argv. Everything this program fetches for
# itself did not: the managed binary downloads, their checksum sidecars, the
# Deno archive, the GitHub release API, the version source and the Kick
# resolver all went out on the default route. On a network where the proxy is
# the only way out, that is a silent half-outage — the downloads work and the
# bootstrap, the updater and Kick do not, and Kick reports
# `network-unreachable`, which names the wrong cause.
#
# `requests` reads only HTTP_PROXY/HTTPS_PROXY from the environment. It never
# sees the WinINET value `detect_system_proxy` parses, nor the Proxy field the
# user typed into Settings, which is why turning either on changed nothing
# here.
_FIRST_PARTY_NETWORK_LOCK = threading.Lock()
_FIRST_PARTY_NETWORK_POLICY = {'proxy': '', 'bind': None}


def resolve_first_party_bind_address(force_ip_version='', source_address=''):
    """Return the local `(address, port)` a first-party socket must bind to.

    A bound source address forces the address family with it: `create_connection`
    walks the `getaddrinfo` candidates and a bind of the wrong family fails on
    that candidate and moves to the next. Binding the wildcard of one family is
    therefore how "force IPv4" is expressed to a socket, and it needs no
    monkeypatching of the resolver, which would be process-wide and would not
    stay put across threads.

    An explicit source address already carries its own family, so it wins over
    the version toggle rather than being combined with it.
    """
    address = str(source_address or '').strip()
    if address:
        return (address, 0)
    version = str(force_ip_version or '').strip().lower()
    if version == 'ipv4':
        return ('0.0.0.0', 0)
    if version == 'ipv6':
        return ('::', 0)
    return None


# Proxy schemes the first-party transports can actually speak. `requests`
# needs PySocks for a SOCKS proxy and raises InvalidSchema without it, and
# `urllib.request.ProxyHandler` treats every scheme as an HTTP proxy, so a
# SOCKS URL there sends a plaintext HTTP request into a SOCKS socket. yt-dlp
# handles SOCKS natively, so the setting stays valid for downloads; only these
# fetches fall back to the direct route they used before the policy existed.
FIRST_PARTY_PROXY_SCHEMES = frozenset({'http', 'https'})


def first_party_proxy_or_direct(proxy, logger=None):
    """Return the proxy these transports can use, or "" to go direct."""
    text = str(proxy or '').strip()
    if not text:
        return ''
    scheme = urlparse(text).scheme.lower()
    if scheme in FIRST_PARTY_PROXY_SCHEMES:
        return text
    if logger:
        logger(
            f'{scheme or "that"} proxies are not supported for Astra\'s own '
            'requests; setup and update traffic will go direct. Downloads '
            'still use the configured proxy.'
        )
    return ''


def set_first_party_network_policy(config_get, detected=None):
    """Resolve the network policy every first-party request will use.

    Called once at startup and again whenever settings are saved, so the
    resolution rules stay in one place instead of being re-derived at each of
    the six call sites that used to pass nothing at all.
    """
    try:
        proxy = first_party_proxy_or_direct(
            resolve_effective_proxy(
                config_get,
                detect_system_proxy() if detected is None else detected,
            ),
            logger=write_persistent_log,
        )
        bind = resolve_first_party_bind_address(
            config_get('ForceIPVersion', ''), config_get('SourceAddress', ''),
        )
    except Exception as error:  # noqa: BLE001
        # reason: an unreadable setting must not stop the app from starting;
        # the default route is the same answer the app gave before this existed
        write_persistent_log(f'Could not resolve the network policy: {error}')
        proxy, bind = '', None
    with _FIRST_PARTY_NETWORK_LOCK:
        _FIRST_PARTY_NETWORK_POLICY['proxy'] = proxy
        _FIRST_PARTY_NETWORK_POLICY['bind'] = bind
    return {'proxy': proxy, 'bind': bind}


def first_party_network_policy():
    """Return a snapshot of the resolved policy."""
    with _FIRST_PARTY_NETWORK_LOCK:
        return dict(_FIRST_PARTY_NETWORK_POLICY)


class _BoundSourceAdapter(http_requests.adapters.HTTPAdapter):
    """An adapter that binds every connection it opens to one local address."""

    def __init__(self, bind, *args, **kwargs):
        self._bind = bind
        super().__init__(*args, **kwargs)

    def init_poolmanager(self, *args, **kwargs):
        kwargs['source_address'] = self._bind
        return super().init_poolmanager(*args, **kwargs)

    def proxy_manager_for(self, proxy, **kwargs):
        kwargs['source_address'] = self._bind
        return super().proxy_manager_for(proxy, **kwargs)


_FIRST_PARTY_CA_BUNDLE_LOCK = threading.Lock()
_FIRST_PARTY_CA_BUNDLE_REPORTED = set()


def _first_party_ca_bundle():
    """Return the CA bundle these requests should verify against.

    An environment bundle is honoured only when the path exists; an unusable
    value falls back to the certificates shipped with requests. The complaint
    is logged once per distinct value rather than once per request, because a
    session is built for every fetch.
    """
    for variable in ('REQUESTS_CA_BUNDLE', 'CURL_CA_BUNDLE'):
        candidate = str(os.environ.get(variable) or '').strip()
        if not candidate:
            continue
        try:
            usable = Path(candidate).exists()
        except OSError:
            usable = False
        if usable:
            return candidate
        with _FIRST_PARTY_CA_BUNDLE_LOCK:
            seen = (variable, candidate) in _FIRST_PARTY_CA_BUNDLE_REPORTED
            _FIRST_PARTY_CA_BUNDLE_REPORTED.add((variable, candidate))
        if not seen:
            write_persistent_log(
                f'{variable} names a path that does not exist ({candidate}); '
                'using the bundled certificates instead.'
            )
    return http_requests.certs.where()


def build_first_party_session(policy=None):
    """Return a `requests.Session` carrying the resolved network policy.

    A session per call rather than one shared object: these fetches run on
    setup and update worker threads, `requests.Session` is not documented as
    thread-safe, and the traffic is a handful of requests per launch.
    """
    resolved = policy if policy is not None else first_party_network_policy()
    session = http_requests.Session()
    proxy = str(resolved.get('proxy') or '')
    # `verify` is resolved here on every path, not only the proxied one.
    # requests reads REQUESTS_CA_BUNDLE and CURL_CA_BUNDLE itself, but only
    # while `trust_env` is on and only when `verify` is still True or None, so
    # setting it explicitly serves both cases at once: it keeps a corporate
    # bundle that clearing `trust_env` would have discarded, and it stops a
    # leftover variable naming a deleted file from raising "Could not find a
    # suitable TLS CA certificate bundle" on a route with no proxy at all —
    # which is the bootstrap, the one path with no download to explain it.
    session.verify = _first_party_ca_bundle()
    if proxy:
        session.proxies.update({'http': proxy, 'https': proxy})
        # A configured proxy is the route, not a suggestion. Without this an
        # environment NO_PROXY entry could still send a host direct.
        session.trust_env = False
    bind = resolved.get('bind')
    if bind:
        adapter = _BoundSourceAdapter(bind)
        session.mount('http://', adapter)
        session.mount('https://', adapter)
    return session


def first_party_http_get(url, **kwargs):
    """GET on this program's own behalf, through the configured network.

    Returns the response with its session attached so `with ... as r` still
    closes both. Every managed-binary fetch, checksum read, release-API call
    and version probe goes through here.
    """
    session = build_first_party_session()
    try:
        response = session.get(url, **kwargs)
    except BaseException:
        session.close()
        raise
    # The override must not capture `response`, or the closure the response
    # holds would hold the response back and refcounting would never reclaim
    # either — a leak that only a cyclic GC pass clears. A weak reference
    # closes the loop, and the finalizer covers a caller that never closes at
    # all, which the injected `http_get` dependency makes possible.
    reference = weakref.ref(response)

    def _close_both():
        held = reference()
        if held is not None:
            http_requests.Response.close(held)
        session.close()

    response.close = _close_both
    weakref.finalize(response, session.close)
    return response


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Hand a 3xx back to the caller instead of following it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def first_party_native_fetch(url, *, data=None, headers=None, timeout=20,
                             follow_redirects=True):
    """The `fetch` a native source resolver runs on, policy included.

    `native_sources` is a stdlib-only leaf module and stays that way: it
    receives this opener through the same dependency injection that hands it
    to `download.py`, rather than learning what a proxy is.
    """
    policy = first_party_network_policy()
    handlers = []
    proxy = str(policy.get('proxy') or '')
    if proxy:
        # Pin the route, exactly as the requests path does by clearing
        # trust_env.
        handlers.append(
            urllib.request.ProxyHandler({'http': proxy, 'https': proxy})
        )
    # With no configured proxy, install nothing: urllib's default handler
    # reads the environment, which is what the requests path does too when
    # trust_env is left on. An empty ProxyHandler here would have disabled
    # environment proxies on this transport alone, so the two disagreed about
    # the route out whenever HTTP_PROXY was set and Settings was not.
    bind = policy.get('bind')
    if bind:
        class _BoundHTTPConnection(http.client.HTTPConnection):
            def __init__(self, *args, **kwargs):
                kwargs['source_address'] = bind
                super().__init__(*args, **kwargs)

        class _BoundHTTPSConnection(http.client.HTTPSConnection):
            def __init__(self, *args, **kwargs):
                kwargs['source_address'] = bind
                super().__init__(*args, **kwargs)

        class _BoundHTTPHandler(urllib.request.HTTPHandler):
            def http_open(self, req):
                return self.do_open(_BoundHTTPConnection, req)

        class _BoundHTTPSHandler(urllib.request.HTTPSHandler):
            def https_open(self, req):
                return self.do_open(_BoundHTTPSConnection, req)

        handlers += [_BoundHTTPHandler(), _BoundHTTPSHandler()]
    if not follow_redirects:
        # The webhook address was checked against the private-network policy;
        # a redirect would send the event somewhere that never was.
        handlers.append(_NoRedirectHandler())
    opener = urllib.request.build_opener(*handlers)
    request = urllib.request.Request(url, data=data, headers=dict(headers or {}))
    try:
        with opener.open(request, timeout=timeout) as response:
            return response.status, response.read(NATIVE_SOURCE_MAX_BYTES)
    except urllib.error.HTTPError as error:
        try:
            body = error.read(NATIVE_SOURCE_MAX_BYTES)
        except Exception:  # noqa: BLE001
            # reason: the status is the answer; an unreadable body adds nothing
            body = b""
        return error.code, body
    except urllib.error.URLError as error:
        # The resolver turns every transport failure into "could not be
        # reached", and urllib's message names no host. Through a proxy that
        # is the wrong cause: the site may be fine and the route is not. Name
        # the route so the failure points where the fix is.
        if proxy:
            # Never the raw value: this message becomes dl.error, which is
            # written into the queue and history files and returned over the
            # local API, and a configured proxy may carry userinfo.
            raise urllib.error.URLError(
                f'{error.reason} (through the configured proxy '
                f'{redact_proxy_url(proxy)})'
            ) from error
        raise


def _get_integrations_stamp():
    if sys.platform != 'win32':
        return None
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, INTEGRATIONS_STAMP_KEY)
        try:
            value, _ = winreg.QueryValueEx(key, INTEGRATIONS_STAMP_VALUE)
            return value
        finally:
            winreg.CloseKey(key)
    except FileNotFoundError:
        return None
    except Exception:
        # reason: an absent or unreadable stamp means the integrations have not been written yet
        return None


def _set_integrations_stamp():
    if sys.platform != 'win32':
        return
    try:
        import winreg
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, INTEGRATIONS_STAMP_KEY, 0, winreg.KEY_WRITE)
        try:
            winreg.SetValueEx(key, INTEGRATIONS_STAMP_VALUE, 0, winreg.REG_SZ, APP_VERSION)
        finally:
            winreg.CloseKey(key)
    except Exception as e:
        write_persistent_log(f"Could not persist integrations stamp: {e}")


def normalize_long_text(value, default="", max_len=MAX_TEXT_FIELD):
    if value is None:
        return default, False
    value = CONTROL_CHARS_RE.sub("", str(value)).strip()
    if len(value) > max_len:
        return value, True
    return value, False


def ps_single_quote(value):
    return "'" + str(value).replace("'", "''") + "'"


def write_cookies_netscape(cookies, target_path):
    return _owned_write_cookies_netscape(
        cookies,
        target_path,
        logger=write_persistent_log,
    )


def is_frozen_app():
    return bool(getattr(sys, "frozen", False))


def fresh_app_child_env(environ=None):
    """Environment for starting a copy of this app as its own process.

    A PyInstaller one-file parent hands every child _PYI_* variables that name
    its archive and unpack folder. A child started from the same executable
    path reads them as its own, skips unpacking and runs from the parent's
    folder. That folder is deleted when the parent exits, so the update
    helper's health probes and relaunch hung on a bootloader error once the
    app had closed for the swap. Dropping the variables and setting
    PyInstaller's reset switch makes every self-launch unpack for itself.
    """
    source = os.environ if environ is None else environ
    env = {key: value for key, value in source.items() if not key.upper().startswith('_PYI_')}
    env['PYINSTALLER_RESET_ENVIRONMENT'] = '1'
    return env


def is_portable_mode():
    """Return whether this process must avoid per-user installation state."""
    return bool(PORTABLE_MODE)


def current_executable_path():
    if is_frozen_app():
        return Path(sys.executable).resolve()
    return Path(__file__).resolve()


def is_onedir_build():
    """Return whether the running frozen app needs sibling files to start."""
    if not is_frozen_app():
        return False
    executable = current_executable_path()
    return (executable.parent / "_internal").is_dir()


def install_target_exe():
    if is_portable_mode():
        return current_executable_path()
    return INSTALL_DIR / "AstraDownloader.exe"


def _probe_companion_version(path, timeout=15):
    """Read a frozen companion's version without opening its GUI."""
    try:
        result = subprocess.run(
            [str(path), '--version'],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            creationflags=CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ''
    if result.returncode != 0:
        return ''
    version_pattern = r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?'
    for line in (result.stdout or '').splitlines():
        value = line.strip()
        if re.fullmatch(version_pattern, value):
            return value
    return ''


_SEMVER_PATTERN = r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?'


def _read_exe_version_resource(path):
    """ProductVersion from an exe's Windows version resource, without running it.

    Builds after 2.18.1 carry one (build.py writes it). Older builds don't,
    and the answer is then '' so the caller falls back to other evidence.
    """
    if os.name != 'nt':
        return ''
    try:
        import ctypes
        from ctypes import wintypes
        library = ctypes.WinDLL('version')
        size_fn = library.GetFileVersionInfoSizeW
        size_fn.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
        size_fn.restype = wintypes.DWORD
        info_fn = library.GetFileVersionInfoW
        info_fn.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        info_fn.restype = wintypes.BOOL
        query_fn = library.VerQueryValueW
        query_fn.argtypes = [
            ctypes.c_void_p, wintypes.LPCWSTR,
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT),
        ]
        query_fn.restype = wintypes.BOOL
        ignored = wintypes.DWORD(0)
        size = size_fn(str(path), ctypes.byref(ignored))
        if not size:
            return ''
        buffer = ctypes.create_string_buffer(size)
        if not info_fn(str(path), 0, size, buffer):
            return ''
        pointer = ctypes.c_void_p()
        length = wintypes.UINT(0)
        tables = []
        if query_fn(buffer, '\\VarFileInfo\\Translation', ctypes.byref(pointer), ctypes.byref(length)):
            words = ctypes.cast(pointer, ctypes.POINTER(ctypes.c_ushort))
            for index in range(0, length.value // 2 - 1, 2):
                tables.append(f'{words[index]:04x}{words[index + 1]:04x}')
        tables.append('040904b0')
        for table in tables:
            key = f'\\StringFileInfo\\{table}\\ProductVersion'
            if query_fn(buffer, key, ctypes.byref(pointer), ctypes.byref(length)) and length.value:
                value = ctypes.wstring_at(pointer, length.value).rstrip(chr(0)).strip()
                if re.fullmatch(_SEMVER_PATTERN, value):
                    return value
    except (OSError, AttributeError, ValueError):
        return ''
    return ''


def _recorded_install_versions():
    """(version, sha256) pairs the update state says this installation held."""
    state = _read_update_state(_companion_update_state_path())
    pairs = []
    for version_key, digest_key in (('app_version', 'sha256'), ('active_version', 'active_sha256')):
        version = str(state.get(version_key) or '').strip()
        digest = str(state.get(digest_key) or '').strip().lower()
        if re.fullmatch(_SEMVER_PATTERN, version):
            pairs.append((version, digest))
    return pairs


def _installed_version_floor():
    """Newest version the update state records for this installation, or ''."""
    versions = [version for version, _digest in _recorded_install_versions()]
    if not versions:
        return ''
    newest = versions[0]
    for version in versions[1:]:
        if _compare_semver(version, newest) > 0:
            newest = version
    return newest


def _installed_companion_version(path):
    """The installed app's version for the downgrade guard.

    A ``--version`` probe has to unpack a one-file build first and can time out
    under load; on 2026-11-23 that empty answer let a stale v2.16.0 download
    replace v2.18.1. Static evidence comes first: the version resource, then
    the update state when its digest matches the file on disk.
    """
    version = _read_exe_version_resource(path)
    if version:
        return version
    digest = _compute_sha256(path)
    if digest:
        for recorded, recorded_digest in _recorded_install_versions():
            if recorded_digest == digest:
                return recorded
    return _probe_companion_version(path) or _probe_companion_version(path, timeout=60)


def _install_managed_executable(*, allow_downgrade=False, progress=None):
    """Replace an older managed app only after verification and shutdown."""
    current = current_executable_path()
    if not is_frozen_app() or is_portable_mode() or is_onedir_build():
        return InstallResult(current)
    target = install_target_exe().resolve()
    if Path(current).resolve() == target:
        # The installed copy asking for its own path (shortcuts, browser
        # hosts). Sending the release below made it drop its own install
        # lock on every integration refresh, so the lock never held.
        return InstallResult(target)
    report = progress or write_persistent_log
    # A running installed copy holds the install lock and lets go only for
    # a setup that isn't older than itself. Nothing running, or a copy from
    # before the lock, ignores this.
    send_instance_command(f'release-install-lock {APP_VERSION}', attempts=1)
    try:
        result = install_verified_copy(
            current, target, APP_VERSION,
            probe_version=_installed_companion_version, compare_versions=_compare_semver,
            health_check=probe_companion_update_binary, copy_verified=atomic_copy_verified,
            digest=_compute_sha256, allow_downgrade=allow_downgrade, progress=report,
            version_floor=_installed_version_floor,
            stop_running=lambda: stop_existing_installation(
                target, control_port=INSTANCE_CONTROL_PORT, timeout=20,
                request_shutdown=lambda: send_instance_command('shutdown', attempts=2, delay=0.1),
                progress=report,
            ),
        )
        if result.changed:
            record_last_installed_update_sha256(
                _compute_sha256(target), active_version=APP_VERSION,
                rollback_version=result.previous_version,
            )
            write_persistent_log(f'Installed executable updated: {target}')
        return result
    except InstallationError as error:
        write_persistent_log(f'Installation failed: {error}')
        if error.restart_previous:
            _launch_managed_executable(target, ['--background'])
        raise


INSTALL_LOCK_HOLDER = None


def hold_install_lock():
    """Hold the install lock for as long as the installed app runs.

    Only the managed copy in the install folder does: a portable or onedir
    copy, or one run from source, has no install to protect. See
    InstallLockHolder for why this stops an older setup safely.
    """
    global INSTALL_LOCK_HOLDER
    if not is_frozen_app() or is_portable_mode() or is_onedir_build():
        return None
    try:
        if current_executable_path().resolve() != install_target_exe().resolve():
            return None
    except OSError:
        return None
    holder = InstallLockHolder(install_target_exe().parent)
    if not holder.acquire():
        write_persistent_log('Setup is using the install folder; holding its lock once it finishes.')
        holder.keep_trying()
    INSTALL_LOCK_HOLDER = holder
    return holder


def release_install_lock_for(requester_version):
    """Let a setup of ``requester_version`` in, unless it is older than this copy."""
    holder = INSTALL_LOCK_HOLDER
    if holder is None:
        return True
    released = holder.release_for(requester_version, APP_VERSION, _compare_semver)
    if released:
        write_persistent_log(f'Setup for version {requester_version} asked to replace this copy; letting it in.')
    else:
        write_persistent_log(
            f'Refused setup from version {requester_version or "unknown"}, older than this '
            f'copy ({APP_VERSION}). It will stop without changing anything.'
        )
    return released


def _enable_shutdown_privilege():
    """Turn on SeShutdownPrivilege for this process, which sleep needs.

    Every interactive account holds the privilege, but a process starts with
    it switched off. Raises OSError when the account lacks it.
    """
    import ctypes
    from ctypes import wintypes

    class LUID(ctypes.Structure):
        _fields_ = [('LowPart', wintypes.DWORD), ('HighPart', wintypes.LONG)]

    class LUID_AND_ATTRIBUTES(ctypes.Structure):
        _fields_ = [('Luid', LUID), ('Attributes', wintypes.DWORD)]

    class TOKEN_PRIVILEGES(ctypes.Structure):
        _fields_ = [('PrivilegeCount', wintypes.DWORD), ('Privileges', LUID_AND_ATTRIBUTES * 1)]

    token_adjust_privileges, token_query, privilege_enabled = 0x20, 0x8, 0x2
    advapi32 = ctypes.WinDLL('advapi32', use_last_error=True)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    advapi32.OpenProcessToken.argtypes = [wintypes.HANDLE, wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE)]
    advapi32.OpenProcessToken.restype = wintypes.BOOL
    advapi32.LookupPrivilegeValueW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.POINTER(LUID)]
    advapi32.LookupPrivilegeValueW.restype = wintypes.BOOL
    advapi32.AdjustTokenPrivileges.argtypes = [
        wintypes.HANDLE, wintypes.BOOL, ctypes.POINTER(TOKEN_PRIVILEGES),
        wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
    ]
    advapi32.AdjustTokenPrivileges.restype = wintypes.BOOL
    token = wintypes.HANDLE()
    if not advapi32.OpenProcessToken(
        kernel32.GetCurrentProcess(), token_adjust_privileges | token_query, ctypes.byref(token)
    ):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        luid = LUID()
        if not advapi32.LookupPrivilegeValueW(None, 'SeShutdownPrivilege', ctypes.byref(luid)):
            raise ctypes.WinError(ctypes.get_last_error())
        privileges = TOKEN_PRIVILEGES(1, (LUID_AND_ATTRIBUTES * 1)(LUID_AND_ATTRIBUTES(luid, privilege_enabled)))
        ctypes.set_last_error(0)
        if not advapi32.AdjustTokenPrivileges(token, False, ctypes.byref(privileges), 0, None, None):
            raise ctypes.WinError(ctypes.get_last_error())
        # AdjustTokenPrivileges succeeds without granting a privilege the
        # account lacks; only the last error (1300) says so.
        error = ctypes.get_last_error()
        if error:
            raise ctypes.WinError(error)
    finally:
        kernel32.CloseHandle(token)


def _set_suspend_state():
    """Sleep now (hibernation off, wake timers kept). Returns once the PC wakes."""
    import ctypes

    suspend = ctypes.WinDLL('powrprof', use_last_error=True).SetSuspendState
    suspend.argtypes = [ctypes.c_ubyte, ctypes.c_ubyte, ctypes.c_ubyte]
    suspend.restype = ctypes.c_ubyte
    if not suspend(0, 0, 0):
        raise ctypes.WinError(ctypes.get_last_error())


def _run_shutdown_command():
    """Ask Windows for a normal shutdown, the one the Start menu gives."""
    system_root = os.environ.get('SystemRoot') or 'C:/Windows'
    completed = subprocess.run(
        [os.path.join(system_root, 'System32', 'shutdown.exe'), '/s', '/t', '0'],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30,
        creationflags=CREATE_NO_WINDOW,
    )
    if completed.returncode:
        detail = (completed.stderr or completed.stdout or '').strip()
        raise OSError(detail or f'shutdown.exe exited with code {completed.returncode}')


def request_power_action(action):
    """Sleep or shut down the PC once the queue has finished. Returns (ok, error).

    Sleep returns only after the PC wakes, so the window calls this from a
    worker thread.
    """
    if os.name != 'nt':
        return False, 'Sleep and shut down work on Windows only.'
    try:
        if action == 'sleep':
            _enable_shutdown_privilege()
            _set_suspend_state()
        elif action == 'shutdown':
            _run_shutdown_command()
        else:
            return False, f'Unknown power action: {action}'
    except (OSError, subprocess.SubprocessError) as error:
        return False, str(error)
    return True, ''


def ensure_installed_executable(*, allow_downgrade=False):
    """Return a verified managed path; never register a failed download copy."""
    return _install_managed_executable(allow_downgrade=allow_downgrade).target


def _launch_managed_executable(target, args):
    subprocess.Popen(
        [str(target), *args], cwd=str(Path(target).parent),
        creationflags=CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP,
        env=fresh_app_child_env(),
    )


def install_managed_application(progress=None):
    report = progress or write_persistent_log
    result = _install_managed_executable(progress=report)
    if not result.previous_version or _compare_semver(result.previous_version, APP_VERSION) <= 0:
        report('Updating shortcuts and browser connections...')
        try:
            _register_system_integrations(str(result.target), [], force=True)
        except Exception:
            if result.stopped:
                _launch_managed_executable(result.target, ['--background'])
            raise
    return result


# The two automatic GitHub calls an install can switch off before the app
# first starts: the install window's privacy page for a fresh install, these
# flags for `--install`. Each names the setting it turns off.
INSTALL_PRIVACY_FLAGS = {
    '--no-update-check': 'CheckForAppUpdates',
    '--no-ytdlp-updates': 'AutoUpdateYtDlp',
}


def install_privacy_choices_from_args(args):
    """The settings a silent install's flags turn off, and only those."""
    given = {str(arg).strip().lower() for arg in args}
    return {key: False for flag, key in INSTALL_PRIVACY_FLAGS.items() if flag in given}


def apply_install_privacy_choices(choices):
    """Write install-time privacy switches into the installed copy's settings."""
    allowed = set(INSTALL_PRIVACY_FLAGS.values())
    values = {key: bool(value) for key, value in dict(choices or {}).items() if key in allowed}
    if not values:
        return True
    return bool(Config().update(values))


def managed_install_startup_exit_code(argv=None):
    """Downloaded one-file releases finish setup before normal instance routing."""
    args = list(sys.argv[1:] if argv is None else argv)
    if (not is_frozen_app() or is_portable_mode() or is_onedir_build()
            or '--visual-smoke' in args
            or current_executable_path() == install_target_exe().resolve()):
        return None
    background = any(arg in ('-Background', '--background', '--start-server') for arg in args)
    try:
        if background:
            result = install_managed_application()
        else:
            try:
                from .setup_dialog import run_setup_dialog
            except ImportError:
                from setup_dialog import run_setup_dialog
            fresh_install = not install_target_exe().exists()
            result = run_setup_dialog(
                install_managed_application,
                title='Installing Astra Downloader' if fresh_install else 'Updating Astra Downloader',
                version=APP_VERSION,
                icon_path=ICON_PATH if ICON_PATH.exists() else (
                    Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parents[1]))
                    / 'AstraDownloader.ico'
                ),
                ask_privacy=fresh_install,
                on_privacy_choices=apply_install_privacy_choices,
            )
        _launch_managed_executable(result.target, args)
        return 0
    except Exception as error:
        write_persistent_log(f'Setup could not finish: {error}')
        write_cli_output(f'Setup could not finish: {error}\n')
        return 1


def launch_command_parts(prefer_installed=True):
    if is_frozen_app():
        exe = ensure_installed_executable() if prefer_installed else current_executable_path()
        return str(exe), []
    return sys.executable, [str(Path(__file__).resolve())]


def command_line(parts):
    return subprocess.list2cmdline([str(p) for p in parts])


PROTOCOL_SCHEMES = ('ytdl://', 'mediadl://')


def download_url_from_protocol_argv(argv=None):
    """The URL a `ytdl://` or `mediadl://` launch is asking us to download.

    The handlers are registered as `<exe> "%1"`, so the browser hands over the
    whole link. Returns '' for a bare `ytdl://start`, which means "just bring
    the app up", and for anything the URL policy rejects.
    """
    args = sys.argv[1:] if argv is None else list(argv)
    for arg in args:
        raw = str(arg).strip()
        lowered = raw.lower()
        for scheme in PROTOCOL_SCHEMES:
            if not lowered.startswith(scheme):
                continue
            payload = raw[len(scheme):].strip()
            if not payload or payload.strip('/').lower() == 'start':
                return ''
            payload = unquote(payload)
            if '://' not in payload:
                # A bare word is one of the legacy "just open the app" forms
                # (ytdl://start, ytdl://download), not a host.
                host = payload.lstrip('/').split('/', 1)[0].split('?', 1)[0]
                if '.' not in host:
                    return ''
                payload = 'https://' + payload.lstrip('/')
            normalized, error = normalize_url(payload)
            return '' if error else normalized
    return ''


def startup_command_from_argv(argv=None):
    args = sys.argv[1:] if argv is None else list(argv)
    # Opens the userscript pairing window. Checked before the loop: it brings
    # the window up on purpose, so a --start-server anywhere on the same
    # command line must not turn it into a silent background start.
    if any(str(arg).strip().lower() in ('--pair-userscript', 'pair-userscript') for arg in args):
        return 'pair-userscript'
    for arg in args:
        value = str(arg).strip().lower()
        if value in ('--start-server', '-start-server', 'start'):
            # A launch asking for the server is a background start, and that
            # outranks a jump task riding along on the same command line:
            # reading the jump instead would pop a window nobody asked for.
            return 'start'
        if value.startswith(PROTOCOL_SCHEMES):
            url = download_url_from_protocol_argv([arg])
            # A protocol link naming a video is a request to download it; the
            # handler used to map every one of them to 'start', so clicking a
            # ytdl:// link launched the app and queued nothing.
            return f'download {url}' if url else 'start'
    jump_task = jump_list_command_from_argv(args)
    if jump_task:
        # Delegating means the running window acts on it; without this a
        # jump-list click on a running app starts a second process that the
        # single-instance guard then throws away, doing nothing at all.
        return f'jump {jump_task}'
    # The sign-in Run entry and the installer's relaunch pass a background
    # flag. Delegated as '' they became 'show', so a background launch while
    # Astra was already running opened its window.
    if any(str(arg).strip().lower() in ('-background', '--background') for arg in args):
        return 'start'
    return ''


def instance_control_token():
    """Shared secret for the loopback instance-control port.

    The only legitimate senders are a second copy of this program and the
    uninstaller, and both can read the config the running instance wrote. No
    other local process can, which is the point: without a secret, anything
    running as this user could send `shutdown` and kill a download in flight.
    """
    try:
        return str(Config(read_only=True).get("ServerToken") or '')
    except Exception as error:
        write_persistent_log(f"Could not read the instance control token: {error}")
        return ''


def send_instance_command(command, host=INSTANCE_CONTROL_HOST, port=INSTANCE_CONTROL_PORT,
                          attempts=5, delay=0.2, token=None):
    command = str(command or '').strip()
    # Keep in step with the listener's allowlist in gui.py; a verb missing
    # here is dropped before it is ever sent.
    if command.lower() in {'show', 'start', 'shutdown', 'pair-userscript'}:
        command = command.lower()
    elif command.lower().startswith(('jump ', 'release-install-lock ')):
        command = command.lower()
    elif not command.lower().startswith('download '):
        # A download command carries a URL, whose case must survive.
        return False
    if token is None:
        token = instance_control_token()
    payload = (f"{token} {command}" + '\n').encode('ascii', errors='ignore')
    for attempt in range(max(1, int(attempts))):
        try:
            with socket.create_connection((host, int(port)), timeout=0.5) as conn:
                conn.sendall(payload)
            return True
        except OSError as e:
            last_err = e
            if attempt < attempts - 1:
                time.sleep(delay)
    write_persistent_log(f"Could not send instance command '{command}': {last_err}")
    return False


SHORTCUT_NAME = "Astra Downloader.lnk"
SHORTCUT_DESCRIPTION = "Astra Deck Download Server"


def start_menu_programs_dir():
    """Return the per-user Start Menu Programs folder.

    Per-user rather than all-users: the companion installs into LOCALAPPDATA
    without elevation, so an entry under ProgramData would be a shortcut the
    installing user cannot remove.
    """
    appdata = os.environ.get('APPDATA')
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs"


def build_shortcut_command(lnk_path, target, base_args, description=SHORTCUT_DESCRIPTION):
    """Return the PowerShell that writes one .lnk via WScript.Shell."""
    ico = str(ICON_PATH) if ICON_PATH.exists() else ""
    arguments = command_line(base_args)
    workdir = str(Path(target).parent if Path(target).parent.exists() else INSTALL_DIR)
    return (
        f'$ws = New-Object -ComObject WScript.Shell; '
        f'$sc = $ws.CreateShortcut({ps_single_quote(lnk_path)}); '
        f'$sc.TargetPath = {ps_single_quote(target)}; '
        f'$sc.WorkingDirectory = {ps_single_quote(workdir)}; '
        f'$sc.Arguments = {ps_single_quote(arguments)}; '
        + (f'$sc.IconLocation = {ps_single_quote(ico)}; ' if ico else '')
        + f'$sc.Description = {ps_single_quote(description)}; '
        f'$sc.Save()'
    )


def _write_shortcut(lnk_path, target, base_args, label):
    lnk_path = Path(lnk_path)
    lnk_path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [system32_command('powershell'), '-NoProfile', '-Command',
         "$ErrorActionPreference = 'Stop'; " + build_shortcut_command(lnk_path, target, base_args)],
        capture_output=True,
        creationflags=CREATE_NO_WINDOW,
        timeout=60,
    )
    if result.returncode != 0:
        detail = result.stderr.decode(errors='replace') if isinstance(result.stderr, bytes) else str(result.stderr or '')
        raise RuntimeError(f'{label} shortcut could not be updated. {detail.strip()}')
    if not lnk_path.exists():
        write_persistent_log(f"{label} shortcut was not created at {lnk_path}")
        return False
    # Windows keys a jump list to the shortcut's AppUserModelID, so a .lnk
    # without one gets no jump list however the process identifies itself.
    stamp_shortcut_app_user_model_id(lnk_path)
    return True


def register_desktop_shortcut(target, base_args):
    try:
        return _write_shortcut(Path.home() / "Desktop" / SHORTCUT_NAME,
                               target, base_args, "Desktop")
    except Exception as e:
        write_persistent_log(f"Shortcut registration failed: {e}")
        return False


def register_start_menu_shortcut(target, base_args):
    """Publish the companion in the Start Menu so it is searchable by name.

    The companion is otherwise reachable only from the tray, a desktop icon,
    or the logon task, so a user who closes it has no obvious way to start it
    again. Written on the same version-stamped path as the other integrations,
    which means an upgrade refreshes the target automatically.
    """
    try:
        return _write_shortcut(start_menu_programs_dir() / SHORTCUT_NAME,
                               target, base_args, "Start Menu")
    except Exception as e:
        write_persistent_log(f"Start Menu registration failed: {e}")
        return False


STARTUP_RUN_KEY = 'Software\\Microsoft\\Windows\\CurrentVersion\\Run'
STARTUP_RUN_VALUE = 'AstraDownloader'
LEGACY_STARTUP_TASK = 'AstraDownloader'


def startup_command(target, base_args):
    return command_line([target] + list(base_args) + ['-Background'])


def remove_legacy_startup_task():
    """Delete the logon task 2.18.1 and older created, when Windows allows it.

    A task created from an elevated process can't be changed or removed by the
    user's normal token, and it kept launching whichever copy it was created
    from. Returns False only when the task exists and couldn't be removed.
    """
    try:
        result = subprocess.run(
            [system32_command('schtasks'), '/Delete', '/TN', LEGACY_STARTUP_TASK, '/F'],
            capture_output=True, creationflags=CREATE_NO_WINDOW, timeout=60,
        )
    except Exception as error:
        write_persistent_log(f'Could not remove the old startup task: {error}')
        return False
    if result.returncode == 0:
        write_persistent_log('Removed the startup task left by an older version.')
        return True
    detail = result.stderr.decode(errors='replace') if isinstance(result.stderr, bytes) else str(result.stderr or '')
    if 'access is denied' in detail.lower():
        write_persistent_log(
            'The startup task left by an older version could not be removed without '
            'administrator rights. It may start an old copy at sign-in. Remove it from an '
            f'administrator prompt with: schtasks /Delete /TN {LEGACY_STARTUP_TASK} /F'
        )
        return False
    # reason: any other refusal means there is no such task to remove
    return True


def register_startup_task(target, base_args):
    """Start the installed app at sign-in through the per-user Run key.

    The Run key needs no elevation and has no battery conditions, and Task
    Manager's Startup apps page can switch it off without this app's help.
    """
    try:
        import winreg
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, STARTUP_RUN_KEY, 0, winreg.KEY_WRITE)
        try:
            winreg.SetValueEx(key, STARTUP_RUN_VALUE, 0, winreg.REG_SZ, startup_command(target, base_args))
        finally:
            winreg.CloseKey(key)
    except Exception as e:
        write_persistent_log(f"Startup registration failed: {e}")
        return False
    remove_legacy_startup_task()
    return True


def _read_hkcu_value(path, name=''):
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
        try:
            value, _kind = winreg.QueryValueEx(key, name)
        finally:
            winreg.CloseKey(key)
    except (ImportError, OSError):
        return None
    return value if isinstance(value, str) else None


def integration_drift(target, base_args):
    """Names of registered integrations that point at another copy or version.

    Registration is stamped per version, so an older copy that re-registered
    itself (a stale download, a portable folder) would otherwise keep the
    browser link handlers and sign-in start until the next version change.
    Registry reads only: this runs on every launch of the installed app.
    """
    if sys.platform != 'win32':
        return []
    expected_open = command_line([target] + list(base_args)) + ' "%1"'
    checks = [
        ('startup', STARTUP_RUN_KEY, STARTUP_RUN_VALUE, startup_command(target, base_args)),
        ('video link handlers', 'Software\\Classes\\mediadl\\shell\\open\\command', '', expected_open),
        ('video link handlers', 'Software\\Classes\\ytdl\\shell\\open\\command', '', expected_open),
        ('Apps & Features entry', 'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AstraDownloader',
         'UninstallString', command_line([target] + list(base_args) + ['--uninstall'])),
        ('Apps & Features entry', 'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AstraDownloader',
         'DisplayVersion', APP_VERSION),
    ]
    drift = []
    for label, path, name, expected in checks:
        actual = _read_hkcu_value(path, name)
        if (actual or '').strip().casefold() != expected.strip().casefold() and label not in drift:
            drift.append(label)
    return drift


def register_protocol_handlers(target, base_args):
    try:
        import winreg
        open_cmd = command_line([target] + list(base_args)) + ' "%1"'
        for proto in ('ytdl', 'mediadl'):
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, f'Software\\Classes\\{proto}', 0, winreg.KEY_WRITE)
            try:
                winreg.SetValueEx(key, '', 0, winreg.REG_SZ, f'URL:{proto} Protocol')
                winreg.SetValueEx(key, 'URL Protocol', 0, winreg.REG_SZ, '')
            finally:
                winreg.CloseKey(key)
            cmd_key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, f'Software\\Classes\\{proto}\\shell\\open\\command', 0, winreg.KEY_WRITE)
            try:
                winreg.SetValueEx(cmd_key, '', 0, winreg.REG_SZ, open_cmd)
            finally:
                winreg.CloseKey(cmd_key)
        return True
    except Exception as e:
        write_persistent_log(f"Protocol registration failed: {e}")
        return False


def register_uninstall_entry(target, base_args):
    try:
        import winreg
        uninstall_cmd = command_line([target] + list(base_args) + ['--uninstall'])
        key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, 'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AstraDownloader', 0, winreg.KEY_WRITE)
        try:
            winreg.SetValueEx(key, 'DisplayName', 0, winreg.REG_SZ, APP_NAME)
            winreg.SetValueEx(key, 'DisplayVersion', 0, winreg.REG_SZ, APP_VERSION)
            winreg.SetValueEx(key, 'Publisher', 0, winreg.REG_SZ, 'SysAdminDoc')
            winreg.SetValueEx(key, 'InstallLocation', 0, winreg.REG_SZ, str(INSTALL_DIR))
            if ICON_PATH.exists():
                winreg.SetValueEx(key, 'DisplayIcon', 0, winreg.REG_SZ, f'{ICON_PATH},0')
            winreg.SetValueEx(key, 'UninstallString', 0, winreg.REG_SZ, uninstall_cmd)
            winreg.SetValueEx(key, 'NoModify', 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(key, 'NoRepair', 0, winreg.REG_DWORD, 1)
        finally:
            winreg.CloseKey(key)
        return True
    except Exception as e:
        write_persistent_log(f"Uninstall registration failed: {e}")
        return False


def normalize_extension_origin(origin):
    try:
        parsed = urlparse(str(origin or "").strip().rstrip("/"))
    except Exception:
        # reason: an origin that will not parse is not an origin this program accepts
        return ""
    scheme = (parsed.scheme or "").lower()
    host = (parsed.netloc or "").strip().lower()
    if scheme not in {"chrome-extension", "moz-extension"} or not host:
        return ""
    return f"{scheme}://{host}"


def is_extension_origin_shape(origin):
    """True when Origin is a well-formed extension identity, paired or not.

    Used by the one-shot pairing route so Astra Deck can introduce its Chrome
    ID before that ID is in the native-host allowlist. The host still has to
    be a Chrome a-p ID or a Firefox UUID; arbitrary web Origins never match.
    """
    normalized = normalize_extension_origin(origin)
    if not normalized:
        return False
    parsed = urlparse(normalized)
    host = (parsed.netloc or "").strip().lower()
    if parsed.scheme == "chrome-extension":
        return is_valid_native_extension_id(host, "chrome")
    if parsed.scheme == "moz-extension":
        return bool(re.fullmatch(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            host,
        ))
    return False


def parse_legacy_health_token_origins(value):
    origins = []
    for item in parse_native_extension_ids(value):
        normalized = normalize_extension_origin(item)
        if not normalized and re.fullmatch(r"[a-z]{8,64}", item.strip().lower()):
            normalized = normalize_extension_origin(f"chrome-extension://{item.strip().lower()}")
        if normalized and normalized not in origins:
            origins.append(normalized)
    return origins


def paired_extension_origin_allowlist(config):
    """Origins that completed the loopback pairing handshake.

    Pairing already grants an extension the strongest credential this program
    issues: `pair_browser_extension` writes the ID into the native-host
    allowlist, so the paired extension can read the session token over the
    native channel. Echoing that same token back to a paired Origin therefore
    widens nothing — it only removes the requirement that native messaging be
    reachable, which enterprise policy and unpacked installs routinely break.

    Chrome only. A Firefox Origin host is a per-profile UUID that has no
    relationship to the configured Gecko ID, so a moz-extension Origin can
    never be matched against `NativeFirefoxExtensionIds`; Firefox keeps using
    the native channel (or an explicit LegacyHealthTokenOrigins entry).
    """
    origins = []
    for chrome_id in parse_native_extension_ids(
        config.get("NativeChromeExtensionIds", ""), browser="chrome"
    ):
        normalized = normalize_extension_origin(f"chrome-extension://{chrome_id.strip().lower()}")
        if normalized and normalized not in origins:
            origins.append(normalized)
    return frozenset(origins)


def legacy_health_token_origin_allowlist(config):
    origins = []
    for chrome_id in parse_native_extension_ids(config.get("NativeChromeExtensionIds", "")):
        normalized = normalize_extension_origin(f"chrome-extension://{chrome_id.strip().lower()}")
        if normalized and normalized not in origins:
            origins.append(normalized)
    for origin in parse_legacy_health_token_origins(config.get("LegacyHealthTokenOrigins", "")):
        if origin not in origins:
            origins.append(origin)
    return frozenset(origins)


def register_native_host_registry_value(key_path, manifest_path):
    import winreg
    key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_WRITE)
    try:
        winreg.SetValueEx(key, '', 0, winreg.REG_SZ, str(manifest_path))
    finally:
        winreg.CloseKey(key)


def _is_astra_native_host_manifest(value, manifest_path):
    """True when a host key's default value names a manifest Astra wrote.

    That's this copy's manifest, or one with the same file name in another
    copy's ``native-hosts`` folder (a moved or older install), which still
    carries an allowlist Astra means to revoke.
    """
    if not isinstance(value, str) or not value.strip():
        return False
    current = os.path.normcase(os.path.normpath(value.strip().strip('"')))
    expected = os.path.normcase(os.path.normpath(str(manifest_path)))
    if current == expected:
        return True
    return (
        os.path.basename(current) == os.path.basename(expected)
        and os.path.basename(os.path.dirname(current)) == os.path.normcase(NATIVE_HOST_DIR.name)
    )


def unregister_native_host_registry_value(key_path, manifest_path):
    """Remove a native-host registry pointer when its allowlist is cleared.

    The key goes only if its default value still points at an Astra
    manifest; another program that took the host name keeps its
    registration.
    """
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path) as key:
            current, _kind = winreg.QueryValueEx(key, '')
    except FileNotFoundError:
        # reason: no key, or a key with no default value, isn't Astra's to remove
        return True
    except OSError as error:
        write_persistent_log(
            f"Native messaging host registry check failed for {key_path}: {error}"
        )
        return False
    if not _is_astra_native_host_manifest(current, manifest_path):
        write_persistent_log(
            f"Left native messaging host key {key_path} in place: it points at "
            f"{current!r}, not an Astra manifest."
        )
        return True
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key_path)
    except FileNotFoundError:
        # reason: revocation is idempotent when the pointer is already absent
        pass
    except OSError as error:
        write_persistent_log(
            f"Native messaging host registry cleanup failed for {key_path}: {error}"
        )
        return False
    return True


def _revoke_native_messaging_host(manifest_path, registry_key):
    removed = True
    try:
        Path(manifest_path).unlink(missing_ok=True)
    except OSError as error:
        write_persistent_log(
            f"Native messaging manifest cleanup failed for {manifest_path}: {error}"
        )
        removed = False
    return unregister_native_host_registry_value(registry_key, manifest_path) is not False and removed


def _cmd_file_path_argument(path):
    """Quote a path for a line of a .cmd file.

    Inside double quotes cmd.exe takes ``&``, ``^``, ``|``, ``<``, ``>`` and
    parentheses literally, and delayed expansion is turned off, so only ``%``
    still expands and gets doubled. A Windows path can't hold a double quote.
    """
    text = str(Path(path))
    if any(char in text for char in '"\r\n'):
        raise ValueError(f"A cmd launcher can't hold the path {text!r}.")
    return '"' + text.replace('%', '%%') + '"'


def write_native_host_launcher(python_exe, script_path, dest):
    """Write a Windows cmd wrapper so source runs can be native-messaging hosts.

    Chrome's host manifest has a path and no argv. A frozen install points that
    path at the exe; a source run has to launch Python with this file and
    ``--native-host`` instead.

    cmd.exe reads a batch file in the console code page, so a path like
    ``C:\\Users\\José`` only survives after ``chcp 65001``, and cmd re-reads
    each line after that in UTF-8. Nothing may reach stdout: it carries the
    native-messaging frames.
    """
    dest = Path(dest)
    command = " ".join((
        _cmd_file_path_argument(python_exe),
        "-u",
        _cmd_file_path_argument(script_path),
        "--native-host",
        "%*",
    ))
    dest.parent.mkdir(parents=True, exist_ok=True)
    body = "\r\n".join((
        "@echo off",
        "setlocal DisableDelayedExpansion",
        # By full path: a PATH without System32 would skip it silently.
        '"%SystemRoot%\\System32\\chcp.com" 65001 >nul 2>&1',
        command,
        "",
    )).encode("utf-8")
    # cmd re-reads a running batch file at a byte offset after each command,
    # so a host still running from this file would resume inside the new
    # one. Registration runs often and the content rarely changes.
    try:
        if dest.read_bytes() == body:
            return dest
    except OSError:
        # reason: no launcher yet, or one that can't be read; write it fresh
        pass
    # A name of its own, so two registrations at once can't swap in each
    # other's half-written file.
    tmp = dest.with_name(f"{dest.name}.{uuid.uuid4().hex}.tmp")
    try:
        # Bytes, not text mode, so the CRLFs aren't doubled into CR CR LF.
        tmp.write_bytes(body)
        tmp.replace(dest)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            # reason: the original error matters more than a stray temp file
            pass
        raise
    return dest


def native_host_executable(target, base_args):
    """Return the path the native-host manifest should launch."""
    if not base_args:
        return str(target)
    script = Path(base_args[0]).resolve() if base_args else Path(__file__).resolve()
    return str(write_native_host_launcher(
        target,
        script,
        NATIVE_HOST_DIR / f"{NATIVE_HOST_NAME}.cmd",
    ))


def register_native_messaging_hosts(target, base_args, config):
    if sys.platform != 'win32':
        return True
    chrome_ids = parse_native_extension_ids(
        config.get("NativeChromeExtensionIds", ""), browser="chrome"
    )
    firefox_ids = parse_native_extension_ids(
        config.get("NativeFirefoxExtensionIds", ""), browser="firefox"
    )
    chrome_manifest = NATIVE_HOST_DIR / f"{NATIVE_HOST_NAME}.chrome.json"
    firefox_manifest = NATIVE_HOST_DIR / f"{NATIVE_HOST_NAME}.firefox.json"
    chrome_registry_keys = tuple(
        f"{root}\\{NATIVE_HOST_NAME}"
        for root in CHROMIUM_NATIVE_MESSAGING_REGISTRY_ROOTS
    )
    firefox_registry_key = (
        f"{FIREFOX_NATIVE_MESSAGING_REGISTRY_ROOT}\\{NATIVE_HOST_NAME}"
    )

    def revoke_chromium_host():
        removed = True
        try:
            chrome_manifest.unlink(missing_ok=True)
        except OSError as error:
            write_persistent_log(
                f"Native messaging manifest cleanup failed for {chrome_manifest}: {error}"
            )
            removed = False
        for registry_key in chrome_registry_keys:
            removed = unregister_native_host_registry_value(registry_key, chrome_manifest) is not False and removed
        return removed

    if not chrome_ids and not firefox_ids:
        chromium_ok = revoke_chromium_host()
        firefox_ok = _revoke_native_messaging_host(firefox_manifest, firefox_registry_key)
        write_persistent_log("Native messaging host registration disabled: no extension IDs configured.")
        return chromium_ok and firefox_ok
    try:
        NATIVE_HOST_DIR.mkdir(parents=True, exist_ok=True)
        host_path = native_host_executable(target, base_args)
        chromium_ok = firefox_ok = True
        if chrome_ids:
            atomic_write_json(chrome_manifest, build_native_host_manifest(host_path, chrome_ids, browser="chrome"))
            for registry_key in chrome_registry_keys:
                register_native_host_registry_value(registry_key, chrome_manifest)
        else:
            chromium_ok = revoke_chromium_host()
        if firefox_ids:
            atomic_write_json(firefox_manifest, build_native_host_manifest(host_path, firefox_ids, browser="firefox"))
            register_native_host_registry_value(
                firefox_registry_key,
                firefox_manifest,
            )
        else:
            firefox_ok = _revoke_native_messaging_host(firefox_manifest, firefox_registry_key)
        return chromium_ok and firefox_ok
    except Exception as e:
        write_persistent_log(f"Native messaging host registration failed: {e}")
        return False


def refresh_native_messaging_registration(config=None):
    """Re-run browser native-host registration for the current install layout.

    The GUI and the pairing route call this when Chrome/Edge extension IDs
    change so the registry pointers and manifest follow immediately instead of
    waiting for the next launch. Returns False only for portable copies, which
    deliberately register no browser hosts. Source runs write a cmd wrapper
    that launches this file with ``--native-host``.
    """
    if is_portable_mode():
        return False
    target, base_args = launch_command_parts(prefer_installed=True)
    register_native_messaging_hosts(target, base_args, config or Config())
    return True


MAX_PAIRED_CHROME_EXTENSION_IDS = 24


def open_pairing_enabled(config):
    """Whether any local extension or userscript may pair without a window.

    On by default: an unpacked Astra Deck gets an ID from its folder, so every
    copy, every browser profile and every reinstall is a new ID. Web pages
    can't pair either way; they send an http(s) Origin, which is refused.
    """
    try:
        return coerce_bool(config.get("OpenExtensionPairing", True), True)
    except Exception:
        # reason: a config that can't be read keeps the stricter behavior
        return False


def _trim_paired_chrome_ids(ids, keep):
    """Newest IDs win once the list is full; published IDs always stay.

    Native messaging needs every ID listed in the host manifest, and with
    open pairing a test harness or a reinstall adds one each time.
    """
    published = [value for value in ids if value in PUBLISHED_CHROME_EXTENSION_IDS]
    others = [value for value in ids if value not in PUBLISHED_CHROME_EXTENSION_IDS]
    room = max(0, keep - len(published))
    kept = set(published) | set(others[-room:] if room else [])
    return [value for value in ids if value in kept]


def save_chrome_extension_ids(config, ids, shown=None):
    """Save the Browser extension page's Chrome and Edge ID list.

    The page saves the whole list its field holds, but a pairing route may
    have saved an ID since the field was filled. Under the route's lock, a
    saved ID the field never showed is kept, so Register can't drop it.
    ``shown`` is the list the field was filled with; None means the saved
    list. Returns ``(saved, ids_as_stored)``.
    """
    key = "NativeChromeExtensionIds"
    ids = list(ids)
    with _EXTENSION_ID_SAVE_LOCK:
        current = parse_native_extension_ids(config.get(key, ""), browser="chrome")
        seen = set(current if shown is None else shown)
        stored = ids + [value for value in current if value not in seen and value not in ids]
        update = getattr(config, "update", None)
        saved = callable(update) and bool(update({key: ", ".join(stored)}))
    return saved, stored


class ExtensionConnections:
    """Extensions that joined the allowlist this session, newest last.

    With open pairing on, a new extension ID joins the native-host allowlist
    and can collect the token with nothing on screen. The pairing route
    records each new ID here; the window polls ``since`` and names it in a
    notification and on the Browser extension page.
    """

    MAX_RECENT = 10

    def __init__(self):
        self._lock = threading.Lock()
        self._events = []
        self._generation = 0

    def record(self, browser, extension_id, now=None):
        with self._lock:
            self._generation += 1
            self._events = [
                event for event in self._events if event["id"] != extension_id
            ][-(self.MAX_RECENT - 1):]
            self._events.append({
                "browser": browser,
                "id": extension_id,
                "at": time.time() if now is None else now,
                "generation": self._generation,
            })

    def forget(self, extension_id):
        with self._lock:
            self._events = [event for event in self._events if event["id"] != extension_id]

    def since(self, generation):
        """``(current_generation, events recorded after generation)``."""
        with self._lock:
            return self._generation, [
                dict(event) for event in self._events if event["generation"] > generation
            ]

    def recent(self):
        with self._lock:
            return [dict(event) for event in reversed(self._events)]


EXTENSION_CONNECTIONS = ExtensionConnections()


def remove_browser_extension(config, browser, extension_id, refresh=None):
    """Drop one extension ID from the allowlist and re-register the host.

    Shares the pairing route's lock, so a removal and a pairing at the same
    moment both land. An extension that already collected the token keeps it
    until the token is regenerated, and open pairing lets it pair again.
    """
    browser = "firefox" if browser == "firefox" else "chrome"
    key = "NativeFirefoxExtensionIds" if browser == "firefox" else "NativeChromeExtensionIds"
    extension_id = str(extension_id or "").strip()
    with _EXTENSION_ID_SAVE_LOCK:
        current = parse_native_extension_ids(config.get(key, ""), browser=browser)
        if extension_id not in current:
            EXTENSION_CONNECTIONS.forget(extension_id)
            return {"ok": True, "removed": False, "id": extension_id}
        stored = [value for value in current if value != extension_id]
        update = getattr(config, "update", None)
        if not (callable(update) and update({key: ", ".join(stored)})):
            return {"ok": False, "removed": False, "code": "save-failed", "id": extension_id}
    EXTENSION_CONNECTIONS.forget(extension_id)
    refresh_fn = refresh_native_messaging_registration if refresh is None else refresh
    registered = bool(refresh_fn(config) if refresh is None else refresh_fn())
    write_persistent_log(
        f"Removed browser extension {extension_id} ({browser}; native-host={'yes' if registered else 'no'})"
    )
    return {"ok": True, "removed": True, "id": extension_id, "nativeHostRegistered": registered}


def pair_browser_extension(config, origin, requested_id="", refresh=None, window=None):
    """Persist a loopback extension identity and refresh native-host registration.

    Returns a dict. Never includes the session token. Chrome Origins bind the
    ID (the host *is* the 32-letter ID). Firefox Origins use a profile UUID, so
    the body must name the known Astra Deck Gecko ID.

    A paired Chrome ID can read the session token, and any installed
    extension can send this request. With ``OpenExtensionPairing`` off, a
    Chrome ID that isn't published and isn't already paired is saved only
    while the user has extension pairing open on the Browser extension page,
    and that window pairs one ID. With it on (the default) any extension
    Origin pairs, because an unpacked copy's ID changes with its folder.
    """
    normalized_origin = normalize_extension_origin(origin)
    if not normalized_origin or not is_extension_origin_shape(origin):
        return {"ok": False, "paired": False, "code": "invalid-origin"}
    parsed = urlparse(normalized_origin)
    claimed = str(requested_id or "").strip()

    if parsed.scheme == "chrome-extension":
        extension_id = parsed.netloc.lower()
        if claimed:
            claimed = claimed.lower()
            if claimed != extension_id:
                return {"ok": False, "paired": False, "code": "id-mismatch"}
        key = "NativeChromeExtensionIds"
        browser = "chrome"
    else:
        claimed = claimed or DEFAULT_FIREFOX_EXTENSION_IDS[0]
        if not is_valid_native_extension_id(claimed, "firefox"):
            return {"ok": False, "paired": False, "code": "invalid-id"}
        allowed = set(parse_native_extension_ids(
            config.get("NativeFirefoxExtensionIds", ""),
            fallback=DEFAULT_FIREFOX_EXTENSION_IDS,
            browser="firefox",
        ))
        if claimed not in allowed and not open_pairing_enabled(config):
            return {"ok": False, "paired": False, "code": "unknown-firefox-id"}
        extension_id = claimed
        key = "NativeFirefoxExtensionIds"
        browser = "firefox"

    # Read and write the saved list as one step: two pairings between the
    # read and the write each saved a list without the other's ID.
    with _EXTENSION_ID_SAVE_LOCK:
        existing = parse_native_extension_ids(config.get(key, ""), browser=browser)
        already = extension_id in existing
        consumed = None
        if (browser == "chrome" and not already
                and extension_id not in PUBLISHED_CHROME_EXTENSION_IDS):
            window = EXTENSION_PAIRING if window is None else window
            # An open window is spent either way, so the Browser extension
            # page names the ID that paired. Open pairing only stops a closed
            # one from being a refusal.
            if window.consume(extension_id):
                consumed = window
            elif not open_pairing_enabled(config):
                return {
                    "ok": False,
                    "paired": False,
                    "code": "extension-pairing-closed",
                    "id": extension_id,
                }
        if not already:
            updated = existing + [extension_id]
            if browser == "chrome":
                updated = _trim_paired_chrome_ids(updated, MAX_PAIRED_CHROME_EXTENSION_IDS)
            joined = ", ".join(updated)
            update = getattr(config, "update", None)
            if callable(update):
                saved = bool(update({key: joined}))
            else:
                setter = getattr(config, "set", None)
                if callable(setter):
                    setter(key, joined)
                saved = callable(setter)
            if not saved:
                # The page would otherwise report a pairing that didn't stick.
                if consumed is not None:
                    consumed.fail()
                return {"ok": False, "paired": False, "code": "save-failed"}
            # Inside the lock, so a removal racing this pairing can't forget
            # the event before it's recorded.
            EXTENSION_CONNECTIONS.record(browser, extension_id)

    refresh_fn = refresh_native_messaging_registration if refresh is None else refresh
    registered = bool(refresh_fn(config) if refresh is None else refresh_fn())
    write_persistent_log(
        f"Paired browser extension {extension_id} "
        f"({'already-present' if already else 'saved'}; native-host={'yes' if registered else 'no'})"
    )
    return {
        "ok": True,
        "paired": True,
        "alreadyPaired": already,
        "id": extension_id,
        "nativeHostRegistered": registered,
        "service": SERVICE_ID,
        "api": SERVICE_API_VERSION,
    }


# The Astra Deck userscript has no extension Origin to pair and no native
# messaging channel, so neither path above can ever reach it. It collects the
# session token once, through a window the user opens here, and keeps it in
# its userscript manager's private storage. Regenerating the token in
# Settings unpairs it.
USERSCRIPT_CLIENT_ID = "astra-deck-userscript"
USERSCRIPT_PAIRING_WINDOW_SECONDS = 120


class UserscriptPairingWindow:
    """A short, single-use window in which the userscript may take the token.

    Requests from userscript managers arrive without an Origin header, which
    any other extension or userscript allowed to reach 127.0.0.1 could send
    too. The window is what turns "some local client asked" into "the user
    asked for this, just now": it opens only from the companion itself and
    closes on the first pairing it grants. `EXTENSION_PAIRING` is a second
    one, for a Chrome extension ID that isn't a published Astra Deck ID.
    """

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = threading.Lock()
        self._until = 0.0
        self._granted = False
        self._failed = False
        self._client = ""

    def open(self, seconds=USERSCRIPT_PAIRING_WINDOW_SECONDS):
        with self._lock:
            self._until = self._clock() + max(1, int(seconds))
            self._granted = False
            self._failed = False
            self._client = ""
        return self.remaining()

    def close(self):
        with self._lock:
            self._until = 0.0
            self._granted = False
            self._failed = False
            self._client = ""

    def client(self):
        """Who the grant went to (an extension ID or Origin), so the page can name it."""
        with self._lock:
            return self._client if self._granted or self._failed else ""

    def fail(self):
        """The grant was taken but didn't stick (the ID couldn't be saved)."""
        with self._lock:
            if self._granted:
                self._granted = False
                self._failed = True

    def state(self):
        """'idle', 'open', 'paired', 'failed' or 'expired', for the Browser extension page."""
        with self._lock:
            if self._granted:
                return 'paired'
            if self._failed:
                return 'failed'
            if not self._until:
                return 'idle'
            return 'open' if self._clock() < self._until else 'expired'

    def remaining(self):
        with self._lock:
            return max(0, int(round(self._until - self._clock())))

    def consume(self, client=""):
        with self._lock:
            if self._clock() >= self._until:
                return False
            self._until = 0.0
            self._granted = True
            self._client = str(client or "")
            return True


USERSCRIPT_PAIRING = UserscriptPairingWindow()
EXTENSION_PAIRING = UserscriptPairingWindow()


def pair_userscript(config, origin="", window=None):
    """Hand the session token to the Astra Deck userscript, once.

    Accepted only while the pairing window is open, and only from a request
    with no Origin (Violentmonkey and Tampermonkey in Firefox) or an extension
    Origin (a manager's own pages in Chromium). A web page always sends its
    Origin, or "null" from a sandboxed frame, so it is refused before the
    window is spent.
    """
    window = USERSCRIPT_PAIRING if window is None else window
    origin = str(origin or "").strip()
    if origin and not is_extension_origin_shape(origin):
        return {"ok": False, "paired": False, "code": "invalid-origin"}
    # Any extension can claim the window, so the page names the Origin that
    # took it: a manager's own ID is expected, anything else isn't.
    through = normalize_extension_origin(origin) if origin else ""
    # With open pairing the window is still consumed when it's open, so the
    # Browser extension page reports who paired.
    if not window.consume(through) and not open_pairing_enabled(config):
        return {"ok": False, "paired": False, "code": "userscript-pairing-closed"}
    token = str(config.get("ServerToken") or "")
    if not token:
        window.fail()
        return {"ok": False, "paired": False, "code": "token-unavailable"}
    write_persistent_log(
        "Paired the Astra Deck userscript"
        + (f" through {through}" if through else "")
        + ". Regenerate the token in Settings to unpair it."
    )
    return {
        "ok": True,
        "paired": True,
        "userscript": True,
        "token": token,
        "service": SERVICE_ID,
        "api": SERVICE_API_VERSION,
    }


def ensure_system_integrations(prefer_installed=True, force=False):
    """Register shortcut / startup task / protocol handlers / uninstall entry.

    v1.2.0: idempotent — writes a version stamp to HKCU after success and
    short-circuits on subsequent launches when the stamp matches APP_VERSION.
    Previously fired a PowerShell process + 3 winreg writes + schtasks on
    every launch, even when nothing had changed.
    """
    if is_portable_mode():
        # Portable copies are intentionally self-contained. Registering a
        # shortcut, protocol handler, scheduled task, or native host would
        # make an otherwise movable folder depend on this machine.
        return launch_command_parts(prefer_installed=False)
    target, base_args = launch_command_parts(prefer_installed=prefer_installed)
    return _register_system_integrations(target, base_args, force=force)


def _register_system_integrations(target, base_args, force=False):
    """Register only the executable selected by the completed install step."""
    first_launch = not CONFIG_PATH.exists()
    config = Config()
    if first_launch and not config.update({'FirstRunComplete': False}):
        raise RuntimeError('Could not save first-run settings. Check the installation folder permissions and retry.')
    failures = []
    startup_ok = True
    needs_registration = force or _get_integrations_stamp() != APP_VERSION
    if not needs_registration:
        drifted = integration_drift(target, base_args)
        if drifted:
            write_persistent_log('Repairing integrations that point elsewhere: ' + ', '.join(drifted))
            needs_registration = True
    if needs_registration:
        for label, register in (
            ('desktop shortcut', register_desktop_shortcut),
            ('Start Menu shortcut', register_start_menu_shortcut),
            ('video link handlers', register_protocol_handlers),
            ('Apps & Features entry', register_uninstall_entry),
        ):
            if register(target, base_args) is False:
                failures.append(label)
        # Starting at sign-in is optional and must not turn an otherwise
        # usable per-user installation into a failure.
        startup_ok = register_startup_task(target, base_args) is not False
    if register_native_messaging_hosts(target, base_args, config) is False:
        failures.append('browser connections')
    if failures or not startup_ok:
        # A forced repair may have started with a current stamp. Clear it so
        # the next normal launch retries every incomplete integration.
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, INTEGRATIONS_STAMP_KEY, 0, winreg.KEY_WRITE)
            try:
                winreg.DeleteValue(key, INTEGRATIONS_STAMP_VALUE)
            finally:
                winreg.CloseKey(key)
        except FileNotFoundError:
            # reason: an absent stamp already requests a retry on next launch
            pass
        except (ImportError, OSError) as error:
            write_persistent_log(f'Could not clear incomplete integrations stamp: {error}')
        if failures:
            message = (
                'Astra was installed, but setup could not register ' + ', '.join(failures)
                + '. Check access to your user folders and Windows user registry, then run setup again.'
            )
            write_persistent_log(message)
            if force:
                raise RuntimeError(message)
    elif needs_registration:
        _set_integrations_stamp()
    return target, base_args

# ── Dark theme stylesheet ──
# One visual system: a single type scale, one spacing rhythm, and separators
# in place of nested cards. Two superseded layers used to sit above this one
# and were discarded by this very assignment; they only made the live palette
# harder to find.
STYLESHEET = """
QMainWindow, QWidget {
    background-color: #101318;
    color: #f2f0ed;
    font-size: 14px;
}
QLabel { color: #f2f0ed; background: transparent; }
QLabel[class="brandFallback"] {
    background: #ff6552;
    color: #170806;
    border-radius: 8px;
    font-size: 18px;
    font-weight: 800;
}
QLabel[class="brandTitle"] {
    color: #fff8f4;
    font-size: 12px;
    font-weight: 750;
    letter-spacing: .35px;
}
QLabel[class="brandVersion"] { color: #8d97a4; font-size: 11px; }
QLabel[class="settingsStatus"] { font-size: 13px; }
QLabel[class="settingsStatus"][tone="neutral"] { color: #9ca5b0; }
QLabel[class="settingsStatus"][tone="success"] { color: #75dcb1; }
QLabel[class="settingsStatus"][tone="warning"] { color: #edbd76; }
QLabel[class="settingsStatus"][tone="danger"] { color: #ff8d82; }
QLabel[class="title"] { font-size: 34px; font-weight: 700; color: #fbf8f5; }
QLabel[class="subtitle"] { color: #9da6b2; font-size: 14px; }
QLabel[class="muted"] { color: #8d97a4; }
QLabel[class="secondary"] { color: #c5cbd3; font-size: 13px; }
QLabel[class="section"], QLabel[class="panelTitle"] {
    color: #f1eeea;
    font-size: 14px;
    font-weight: 650;
    letter-spacing: 0;
}
QLabel[class="settingsSection"] {
    color: #b8c0ca;
    font-size: 16px;
    font-weight: 650;
}
QLabel[class="fieldLabel"] { color: #f1eeea; font-size: 14px; font-weight: 600; }
QLabel[class="fieldHint"] { color: #8d97a4; font-size: 13px; }
/* Status labels carry a tone so a refusal is visibly different from a hint.
   These mirror the settingsStatus palette — one convention for every status
   surface; the old `state` property had no rule behind it at all. */
QLabel[class="fieldHint"][tone="neutral"] { color: #9ca5b0; }
QLabel[class="fieldHint"][tone="success"] {
    color: #75dcb1;
    background: #0d1218;
    border-left: 2px solid #3f8b70;
    padding: 7px 10px;
}
QLabel[class="fieldHint"][tone="warning"] {
    color: #edbd76;
    background: #11161d;
    border-left: 2px solid #f1b45e;
    padding: 7px 10px;
}
QLabel[class="fieldHint"][tone="danger"] {
    color: #ffb7b0;
    background: #1c1315;
    border-left: 2px solid #b65a53;
    padding: 7px 10px;
}
QLabel[class="toolbarMeta"][tone="neutral"] { color: #9ca5b0; }
QLabel[class="toolbarMeta"][tone="success"] { color: #75dcb1; }
QLabel[class="toolbarMeta"][tone="warning"] { color: #edbd76; }
QLabel[class="toolbarMeta"][tone="danger"] { color: #ff8d82; }
QLabel[class="toolbarMeta"], QLabel[class="columnLabel"], QLabel[class="tableValue"] {
    color: #aab2bd;
    font-size: 13px;
}
QLabel[class="metricLabel"] { color: #aab2bd; font-size: 13px; }
QLabel[class="metricValue"] { color: #f8f5f1; font-size: 26px; font-weight: 700; }
QLabel[class="metricValue"][tone="accent"] { color: #ff6a57; }
QLabel[class="heroTitle"] { color: #faf7f3; font-size: 22px; font-weight: 650; }
QLabel[class="downloadTitle"] { color: #f1eeea; font-size: 16px; font-weight: 600; }
QLabel[class="emptyGlyph"] { color: #788391; font-size: 42px; font-weight: 300; }
QLabel[class="emptyTitle"] { color: #f4f1ee; font-size: 19px; font-weight: 650; }
QLabel[class="emptyBody"] { color: #98a1ad; font-size: 13px; }
QLabel[class="stateDot"] { font-size: 13px; }
QLabel[class="stateDot"][tone="success"] { color: #55d69f; }
QLabel[class="stateDot"][tone="warning"] { color: #f1b45e; }
QLabel[class="stateDot"][tone="danger"] { color: #ff7568; }
QLabel[class="stateDot"][tone="neutral"] { color: #747f8d; }
QLabel[class="stateLabel"] { font-size: 12px; font-weight: 600; }
QLabel[class="stateLabel"][tone="success"] { color: #75dcb1; }
QLabel[class="stateLabel"][tone="warning"] { color: #edbd76; }
QLabel[class="stateLabel"][tone="danger"] { color: #ff8d82; }
QLabel[class="stateLabel"][tone="info"] { color: #85bee8; }
QLabel[class="stateLabel"][tone="neutral"] { color: #9ca5b0; }
QLabel[class="readinessValue"] { color: #d9dde2; font-size: 12px; font-weight: 600; }
QLabel[class="readinessDot"] { font-size: 12px; }
QLabel[class="readinessDot"][tone="success"] { color: #55d69f; }
QLabel[class="readinessDot"][tone="warning"] { color: #f1b45e; }
QLabel[class="readinessDot"][tone="danger"] { color: #ff7568; }
QLabel[class="readinessDot"][tone="neutral"] { color: #747f8d; }
QLabel[class="badge"] { background: transparent; border: none; padding: 0; font-size: 12px; font-weight: 600; }
QLabel[class="badge"][tone="success"] { color: #75dcb1; }
QLabel[class="badge"][tone="warning"] { color: #edbd76; }
QLabel[class="badge"][tone="danger"] { color: #ff8d82; }
QLabel[class="badge"][tone="info"] { color: #85bee8; }
QLabel[class="badge"][tone="neutral"] { color: #9ca5b0; }
QLabel[class="errorCallout"] {
    color: #ffb7b0;
    background: #1c1315;
    border-left: 2px solid #b65a53;
    padding: 9px 11px;
    font-size: 12px;
}

QPushButton {
    background-color: transparent;
    color: #d8dde3;
    border: 1px solid #607080;
    border-radius: 6px;
    padding: 7px 13px;
    min-height: 24px;
    font-size: 14px;
    font-weight: 600;
}
QPushButton:hover { background-color: #171d25; border-color: #718092; color: #fffaf6; }
QPushButton:pressed { background-color: #11161d; }
QPushButton:focus { border-color: #ff7664; }
QPushButton:disabled { color: #606a77; background: transparent; border-color: #607080; }
QPushButton[class="primary"] {
    background-color: #ff6552;
    color: #170806;
    border-color: #ff6552;
    font-weight: 700;
}
QPushButton[class="primary"]:hover { background-color: #ff7867; border-color: #ff7867; }
QPushButton[class="secondary"] { background: transparent; color: #d8dde3; border-color: #607080; }
QPushButton[class="danger"] { background: transparent; color: #ef9b93; border-color: #c9675f; }
QPushButton[class="ghost"] { background-color: #11161d; border-color: #607080; color: #aeb6c1; padding-left: 9px; padding-right: 9px; }
QPushButton[class="ghost"]:hover { background-color: #171d25; border-color: #718092; color: #f2f0ed; }
QPushButton[class="ghost"]:checked { background-color: #202630; border-color: #718092; color: #fff8f4; }
/* Keyboard focus. The bare QPushButton:focus rule above is the same
   specificity as every QPushButton[class="…"] rule, so those later rules won
   the cascade and focus rendered no pixels at all on ghost, primary,
   secondary and danger buttons. Each variant restates the ring after its own
   class rule. #ffb2a5 holds 11.3:1 against the window (#0a0d12) and 9.8:1
   against the hover fill (#171d25). The primary button is filled, so the ring
   the eye compares against is its own #ff6552 face — a light ring only reaches
   1.7:1 there, so it takes the dark #170806 (6.7:1) instead. */
QPushButton[class="ghost"]:focus { border-color: #ffb2a5; background-color: #171d25; }
QPushButton[class="ghost"]:checked:focus { border-color: #ffb2a5; background-color: #242b35; }
QPushButton[class="primary"]:focus { border-color: #170806; }
QPushButton[class="secondary"]:focus { border-color: #ffb2a5; }
QPushButton[class="danger"]:focus { border-color: #ffb2a5; }
QPushButton[class="nav"] {
    color: #a6afba;
    background: transparent;
    border: none;
    border-left: 3px solid transparent;
    border-radius: 4px;
    text-align: left;
    padding: 10px 12px;
    margin: 0 12px 5px 12px;
    min-height: 36px;
    font-size: 15px;
    font-weight: 550;
}
QPushButton[class="nav"]:hover { background-color: #151a21; color: #f2f0ed; }
QPushButton[class="nav"][active="true"] {
    color: #fff8f4;
    background-color: #202630;
    border-left-color: #ff6552;
    font-weight: 650;
}
QPushButton[class="nav"]:focus { background-color: #171d25; border-left-color: #697482; }
QPushButton[class="nav"][active="true"]:focus { background-color: #242b35; border-left-color: #ff6552; }
QFrame[class="sidebar"][spacious="true"] QPushButton[class="nav"] { min-height: 48px; font-size: 16px; }
QFrame[class="sidebar"][spacious="true"] QLabel[class="brandTitle"] { font-size: 13px; }

/* Keep a combo's popup a list view on every base style; a menu-style popup
   ignores the ::item rules below. Its own block, ahead of the shared one. */
QComboBox { combobox-popup: 0; }
QLineEdit, QSpinBox, QComboBox {
    background-color: #11161d;
    color: #f0eeeb;
    border: 1px solid #607080;
    border-radius: 6px;
    padding: 7px 10px;
    min-height: 24px;
    font-size: 14px;
}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus { border-color: #ff7664; background: #151b23; }
QLineEdit[state="error"], QSpinBox[state="error"], QTextEdit[state="error"] { border-color: #c9675f; background: #1a1214; }
/* Same cascade trap as heroUrl: the error attribute outranks :focus, so a
   highlighted field would otherwise lose its keyboard ring. */
QLineEdit[state="error"]:focus, QSpinBox[state="error"]:focus, QTextEdit[state="error"]:focus { border-color: #ff7664; background: #1a1214; }
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled { color: #687381; background: #0e1319; border-color: #607080; }
/* The paste box is the product's front door, so it is sized like one.
   An attribute selector outranks a pseudo-class in Qt's CSS2 cascade, so
   the focus state has to be restated here or the hero field would render
   no focus ring at all (the same trap the nav buttons hit). */
QLineEdit[class="heroUrl"] {
    font-size: 15px;
    min-height: 46px;
    padding: 10px 14px;
    border-color: #687381;
}
QLineEdit[class="heroUrl"]:focus { border-color: #ff7664; background: #151b23; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox QAbstractItemView {
    background: #11161d;
    color: #f0eeeb;
    border: 1px solid #607080;
    selection-background-color: #242b35;
    selection-color: #fff8f4;
    padding: 4px;
}
/* selection-background-color alone left the keyboard row inside an open
   combo to the platform's own highlight over this custom background. The
   rows get their own rules (combobox-popup: 0 above is what lets ::item
   apply). The left bar is the indicator, so it is measured like a focus
   ring. */
QComboBox QAbstractItemView::item { min-height: 26px; padding: 2px 8px; border-left: 3px solid transparent; }
QComboBox QAbstractItemView::item:hover { background: #171d25; }
QComboBox QAbstractItemView::item:selected { background: #242b35; color: #fff8f4; border-left-color: #ff7664; }
QSpinBox::up-button, QSpinBox::down-button { width: 18px; border: none; background: transparent; }
QCheckBox { color: #d7dce2; font-size: 14px; spacing: 10px; min-height: 26px; }
QCheckBox::indicator { width: 17px; height: 17px; border-radius: 4px; border: 1px solid #607080; background: transparent; }
QCheckBox::indicator:hover { border-color: #718092; }
QCheckBox::indicator:checked { background: #ff6552; border-color: #ff6552; }
/* A styled indicator suppresses Qt's native focus rect, so the checked and
   unchecked focus states have to draw their own. */
QCheckBox::indicator:focus { border-color: #ffb2a5; }
/* Checked, the indicator is filled, so the ring the eye compares against is
   the fill and not the page. The light ring reaches 1.5:1 there; the same
   dark ring the primary button takes for the same reason reaches 7.6:1. */
QCheckBox::indicator:checked:focus { border-color: #170806; background: #ff7867; }
QCheckBox:focus { color: #fff8f4; }
QCheckBox:disabled { color: #687381; }
/* Checked but disabled, the accent fill read as a live switch next to its
   greyed label, so the fill takes the disabled text colour. */
QCheckBox::indicator:checked:disabled { background: #687381; border-color: #687381; }

QFrame[class="sidebar"] { background-color: #15191f; border-right: 1px solid #252c35; }
QFrame[class="composer"] { background: transparent; border: none; }
QWidget[class="formFields"] { background: transparent; border: none; }
QFrame[class="listPanel"] { background: #0d1218; border: 1px solid #252d37; border-radius: 8px; }
QFrame[class="siteRow"] { background: transparent; border: none; border-bottom: 1px solid #252d37; border-radius: 0; }
QFrame[class="siteRow"]:hover { background: #19212c; }
QLabel[class="sectionHeading"] { color: #f1eeea; font-size: 18px; font-weight: 650; }
QFrame[class="healthSummary"] {
    background: transparent;
    border-top: 1px solid #29313b;
    border-bottom: 1px solid #29313b;
    border-radius: 0;
}
QPushButton[class="settingsCategory"] {
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    color: #aeb6c1;
    padding: 8px 10px;
}
QPushButton[class="settingsCategory"]:hover { background: #171d25; color: #fff8f4; }
QPushButton[class="settingsCategory"]:checked { background: #202630; color: #fff8f4; border-left: 3px solid #ff6552; }
QPushButton[class="settingsCategory"]:focus { border-color: #ffb2a5; }
QPushButton[class="settingsCategory"]:checked:focus { border-color: #ffb2a5; }
QLabel[class="settingsCategoryHint"] { color: #8d97a4; font-size: 12px; }
QLabel[class="settingsCategoryTitle"] { color: #fbf8f5; font-size: 20px; font-weight: 650; }
QFrame[class="settingsCategoryRail"] { background: transparent; border: none; border-right: 1px solid #29313b; }
QFrame[class="card"] {
    background: #0d1218;
    border: 1px solid #252d37;
    border-radius: 10px;
}
QFrame[class="firstRun"] {
    background: #11161d;
    border: 1px solid #252d37;
    border-left: 3px solid #ff6552;
    border-radius: 10px;
}
QFrame[class="serverControl"], QFrame[class="readiness"] {
    background: #0d1218;
    border: 1px solid #252d37;
    border-radius: 10px;
}
QFrame[class="readinessRow"] { background: transparent; border: none; }
QFrame[class="stat"] {
    background: transparent;
    border: none;
    border-right: 1px solid #2b333d;
    border-radius: 0;
}
QFrame[class="stat"][last="true"] { border-right: none; }
QFrame[class="empty"] { background: transparent; border: none; border-radius: 0; }
QFrame[class="settingsGroup"] {
    background: #0d1218;
    border: 1px solid #252d37;
    border-radius: 10px;
}
QFrame[class="settingsSaveBar"] {
    background: #11161d;
    border: none;
    border-top: 1px solid #2b333d;
}
QFrame[class="filterBar"] {
    background: #0d1218;
    border: 1px solid #252d37;
    border-radius: 10px;
}
QFrame[class="playlistRow"] {
    background: #0d1218;
    border: 1px solid #252d37;
    border-radius: 8px;
}
QFrame[class="playlistRow"]:hover { background: #19212c; border-color: #607080; }
QFrame[class="listHeader"] { background: transparent; border: none; border-bottom: 1px solid #2a323c; }
QFrame[class="historyRow"], QFrame[class="download"] {
    background: transparent;
    border: none;
    border-bottom: 1px solid #252d37;
    border-radius: 0;
}
QFrame[class="historyRow"]:hover { background: #19212c; }
QFrame[class="download"][state="failed"] { background: #151113; border-left: 2px solid #b65a53; }
QFrame[class="download"][state="complete"] { background: transparent; border-left: 2px solid #3f8b70; }
/* Cancelled and skipped are terminal too. _update_download_card sets the
   property for all four, and two of them used to style nothing. */
QFrame[class="download"][state="cancelled"], QFrame[class="download"][state="skipped"] { background: transparent; border-left: 2px solid #607080; }
/* After the state rules, not before them. A state selector and a
   pseudo-class selector on the same class carry the same weight in Qt's
   CSS2 cascade, so whichever is written last wins, and a card that had a
   state stopped answering the mouse. These set only the surface, so the
   left border a state paints survives being hovered or focused. */
QFrame[class="download"]:hover { background: #19212c; }
QFrame[class="download"]:focus { background: #19212c; border-bottom-color: #ff7664; }
QFrame[class="divider"] { background: #29313b; border: none; min-height: 1px; max-height: 1px; }
QFrame[class="verticalDivider"] { background: #2b333d; border: none; min-width: 1px; max-width: 1px; }

QTextEdit {
    background-color: #0d1218;
    color: #b4bcc6;
    border: 1px solid #607080;
    border-radius: 6px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12px;
    padding: 12px;
}
QTextEdit:focus { border-color: #ff7664; background: #151b23; }
QTextEdit[class="monospaceLog"] { background: #080b0f; color: #d8dde3; }
/* A scroll area takes keyboard focus to scroll, so it needs a ring like any
   other focus target. The border is always there, transparent, so focusing
   one doesn't shift its content by a pixel. */
QScrollArea { border: 1px solid transparent; background: transparent; }
QScrollArea:focus { border-color: #ff7664; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; border: none; margin: 2px; }
QScrollBar::handle:vertical { background: #394350; border-radius: 4px; min-height: 28px; }
QScrollBar::handle:vertical:hover { background: #718092; }
QProgressBar { background: #151b22; border: none; border-radius: 4px; height: 6px; }
QProgressBar::chunk { background: #ff6552; border-radius: 4px; }
QTabWidget::pane { border: none; }
QTabBar { background: transparent; }
QTabBar::tab { height: 0; width: 0; }
QMenu { background: #11161d; color: #f0eeeb; border: 1px solid #607080; padding: 5px; }
QMenu::item { padding: 7px 22px 7px 10px; border-radius: 4px; }
QMenu::item:selected { background: #242b35; }
QMenu::separator { height: 1px; background: #2b333d; margin: 5px 8px; }
QToolTip { background: #11161d; color: #f0eeeb; border: 1px solid #607080; padding: 6px 8px; }
"""

# Qt stylesheets do not have variables. Keeping the authored dark sheet as
# the source of truth and deriving its light counterpart from a complete
# token map prevents one-off controls from quietly retaining the old dark
# surface when the user changes schemes.
_LIGHT_THEME_COLOR_REPLACEMENTS = {
    "#101318": "#f6f8fb",
    "#15191f": "#e8edf3",
    "#080b0f": "#e8edf3",
    "#0a0d12": "#f6f8fb",
    "#0d1218": "#ffffff",
    "#0e1319": "#eef2f6",
    "#11161d": "#ffffff",
    "#151113": "#fff0ee",
    "#151a21": "#e9eef4",
    "#151b22": "#e6ebf1",
    "#151b23": "#f2f5f8",
    "#170806": "#1d0805",
    "#171d25": "#edf1f5",
    "#19212c": "#e3eaf2",
    "#1a1214": "#fff1ef",
    "#1c1315": "#fff1ef",
    "#202630": "#dce5ee",
    "#242b35": "#d2dce6",
    "#252c35": "#cbd5df",
    "#252d37": "#d2dce6",
    "#29313b": "#c2ccd6",
    "#2a323c": "#cbd5df",
    "#2b333d": "#c5d0da",
    "#394350": "#718092",
    "#3f8b70": "#2f8a68",
    "#55d69f": "#07734d",
    "#606a77": "#697785",
    "#607080": "#738294",
    "#687381": "#697785",
    "#697482": "#526272",
    "#718092": "#526272",
    "#747f8d": "#5c6c7b",
    "#75dcb1": "#07734d",
    "#788391": "#5c6c7b",
    "#85bee8": "#1769aa",
    "#8d97a4": "#536273",
    "#98a1ad": "#536273",
    "#9ca5b0": "#536273",
    "#9da6b2": "#445466",
    "#a6afba": "#445466",
    "#aab2bd": "#445466",
    "#aeb6c1": "#445466",
    "#b4bcc6": "#445466",
    "#b65a53": "#a83930",
    "#b8c0ca": "#344251",
    "#c5cbd3": "#344251",
    "#c9675f": "#a83930",
    "#d7dce2": "#253343",
    "#d8dde3": "#253343",
    "#d9dde2": "#253343",
    "#edbd76": "#8a5700",
    "#ef9b93": "#a83930",
    "#f0eeeb": "#18212b",
    "#f1b45e": "#8a5700",
    "#f1eeea": "#18212b",
    "#f2f0ed": "#18212b",
    "#f4f1ee": "#18212b",
    "#f8f5f1": "#18212b",
    "#faf7f3": "#18212b",
    "#fbf8f5": "#18212b",
    "#ff6552": "#d94c3b",
    "#ff6a57": "#c43f2e",
    "#ff7568": "#b52f25",
    "#ff7664": "#a83b30",
    "#ff7867": "#e05b49",
    "#ff8d82": "#b52f25",
    "#ffb2a5": "#8f251e",
    "#ffb7b0": "#a83930",
    "#fff8f4": "#18212b",
    "#fffaf6": "#18212b",
}
# One pass. Replacing colour by colour let an earlier row's output match a
# later row's key: #394350 -> #718092 -> #526272 collapsed the light
# scrollbar handle onto its own hover colour.
_LIGHT_THEME_COLOR_PATTERN = re.compile(
    "|".join(
        re.escape(colour)
        for colour in sorted(_LIGHT_THEME_COLOR_REPLACEMENTS, key=len, reverse=True)
    )
)
LIGHT_STYLESHEET = _LIGHT_THEME_COLOR_PATTERN.sub(
    lambda match: _LIGHT_THEME_COLOR_REPLACEMENTS[match.group(0)], STYLESHEET
)


def stylesheet_for_theme(theme):
    """Return the authored stylesheet for an already-resolved scheme."""
    return LIGHT_STYLESHEET if str(theme or "").strip().lower() == "light" else STYLESHEET


# Windows contrast themes (Settings > Accessibility > Contrast themes) hand
# every app a few system colours and expect them used as given. Both authored
# sheets are fixed hex values, so while a contrast theme is on the sheet is
# rebuilt from the live palette instead: each colour in STYLESHEET becomes the
# system colour its rule plays (text, field, button, selection, focus,
# disabled), and no authored colour is left to override it. A contrast theme
# has no green or amber to spare, so the status bars beside a tone switch to
# line styles that tell the tones apart without colour.
_CONTRAST_HEX_PATTERN = re.compile(r"#[0-9a-fA-F]{3,8}\b")
_CONTRAST_RULE_PATTERN = re.compile(r"([^{}]+)\{([^{}]*)\}")
_CONTRAST_FIELD_TYPES = (
    "QLineEdit", "QSpinBox", "QComboBox", "QTextEdit", "QAbstractItemView",
)
# Rules that paint a filled, chosen state: a selection, a checked box, a
# pressed button, the primary action, the active page and progress.
_CONTRAST_FILLED_MARKERS = (
    ":selected", ":checked", ":pressed", "::chunk",
    'class="primary"', '[active="true"]', 'class="brandFallback"',
)
# Rules that draw a line with their background colour.
_CONTRAST_LINE_MARKERS = (
    'class="divider"', 'class="verticalDivider"', "::separator",
)
# The bar beside a status. Severity widens it and changes its style, so the
# tone still reads when every tone is drawn in the same text colour.
_CONTRAST_TONE_BARS = (
    (('tone="danger"', 'state="failed"', 'class="errorCallout"'), "4px double"),
    (('tone="warning"',), "3px dashed"),
    (('tone="success"', 'state="complete"'), "2px solid"),
    (('state="cancelled"', 'state="skipped"'), "2px dotted"),
)


def system_prefers_contrast():
    """Whether Windows is in a contrast theme, as Qt reports it."""
    if QApplication.instance() is None:
        return False
    hints = QApplication.styleHints()
    accessibility = getattr(hints, "accessibility", None)
    if accessibility is None:
        return False
    return accessibility().contrastPreference() == Qt.ContrastPreference.HighContrast


def contrast_tokens(palette):
    """The system colours a contrast theme publishes, as #rrggbb strings."""
    roles = QPalette.ColorRole
    active, disabled = QPalette.ColorGroup.Active, QPalette.ColorGroup.Disabled
    return {
        "window": palette.color(active, roles.Window).name(),
        "text": palette.color(active, roles.WindowText).name(),
        "base": palette.color(active, roles.Base).name(),
        "base_text": palette.color(active, roles.Text).name(),
        "button": palette.color(active, roles.Button).name(),
        "button_text": palette.color(active, roles.ButtonText).name(),
        "highlight": palette.color(active, roles.Highlight).name(),
        "highlight_text": palette.color(active, roles.HighlightedText).name(),
        # Windows' GrayText, which Qt reports as disabled window text.
        "disabled_text": palette.color(disabled, roles.WindowText).name(),
        "tooltip": palette.color(active, roles.ToolTipBase).name(),
        "tooltip_text": palette.color(active, roles.ToolTipText).name(),
    }


def _contrast_role(prop, selector):
    """The contrast token a colour declaration takes, from what its rule draws."""
    filled = any(marker in selector for marker in _CONTRAST_FILLED_MARKERS)
    field = any(name in selector for name in _CONTRAST_FIELD_TYPES)
    button = "QPushButton" in selector
    tooltip = "QToolTip" in selector
    if prop == "selection-color":
        return "highlight_text"
    if prop == "selection-background-color":
        return "highlight"
    if prop == "color":
        if filled:
            return "highlight_text"
        if ":disabled" in selector:
            return "disabled_text"
        if tooltip:
            return "tooltip_text"
        return "base_text" if field else "button_text" if button else "text"
    if prop in ("background", "background-color"):
        if filled:
            return "highlight"
        if "::handle" in selector:
            # The scrollbar thumb: text coloured, highlighted under the mouse.
            return "highlight" if ":hover" in selector else "text"
        if any(marker in selector for marker in _CONTRAST_LINE_MARKERS):
            return "text"
        if tooltip:
            return "tooltip"
        return "base" if field else "button" if button else "window"
    # Borders. A focus ring takes the highlight, except around a filled
    # control, where the highlight is the fill and the ring takes the text.
    if ":focus" in selector:
        return "text" if filled else "highlight"
    if ":disabled" in selector:
        return "disabled_text"
    return "highlight" if filled else "text"


def contrast_stylesheet(tokens):
    """Rebuild STYLESHEET from a contrast theme's colours (see contrast_tokens).

    Sizes, padding and fonts stay as authored, so nothing reflows when the
    theme changes. Only the colours differ, plus the line style of the bars
    that mark a status.
    """
    source = re.sub(r"/\*.*?\*/", "", STYLESHEET, flags=re.S)
    rules = []
    for match in _CONTRAST_RULE_PATTERN.finditer(source):
        selector = " ".join(match.group(1).split())
        bar = next(
            (style for markers, style in _CONTRAST_TONE_BARS
             if any(marker in selector for marker in markers)),
            None,
        )
        declarations = []
        properties = set()
        for declaration in match.group(2).split(";"):
            prop, colon, value = declaration.partition(":")
            prop, value = prop.strip().lower(), value.strip()
            if not colon or not prop:
                continue
            properties.add(prop)
            if _CONTRAST_HEX_PATTERN.search(value):
                colour = tokens[_contrast_role(prop, selector)]
                if prop == "border-left" and bar:
                    value = f"{bar} {colour}"
                else:
                    value = _CONTRAST_HEX_PATTERN.sub(colour, value)
            declarations.append(f"{prop}: {value};")
        filled = any(marker in selector for marker in _CONTRAST_FILLED_MARKERS)
        if filled and "color" not in properties and (
                properties & {"background", "background-color"}):
            # A filled state that kept its parent's text colour would draw
            # text on the highlight in the highlight's neighbour colour.
            declarations.append(f"color: {tokens['highlight_text']};")
        if 'state="error"' in selector and "border-color" in properties:
            # A rejected field gets the heavy double line of the danger bar.
            declarations.append("border-width: 3px; border-style: double;")
        rules.append(f"{selector} {{ {' '.join(declarations)} }}")
    return "\n".join(rules) + "\n"


def resolve_theme(theme="system", color_scheme=None):
    """Resolve a stored theme preference to ``light`` or ``dark``."""
    normalized = str(theme or "system").strip().lower()
    if normalized in {"light", "dark"}:
        return normalized
    if color_scheme is None:
        application = QApplication.instance()
        if application is not None:
            try:
                color_scheme = QApplication.styleHints().colorScheme()
            except Exception:
                # reason: the platform colour scheme is optional; the configured theme decides when Qt cannot answer
                color_scheme = None
    schemes = getattr(Qt, "ColorScheme", None)
    if schemes is not None and color_scheme == getattr(schemes, "Light", object()):
        return "light"
    return "dark"


def set_window_title_bar_theme(window, theme):
    """Ask Windows' DWM to use the same scheme as the client area."""
    if window is None or os.name != "nt":
        return False
    try:
        import ctypes

        value = ctypes.c_int(1 if str(theme).strip().lower() == "dark" else 0)
        hwnd = int(window.winId())
        dwm = ctypes.windll.dwmapi
        # Attribute 20 is the current name; 19 is used by older Windows 10
        # builds. Trying both keeps packaged installs aligned across systems.
        for attribute in (20, 19):
            result = dwm.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                return True
    except Exception:
        # The title bar is cosmetic and DWM is unavailable on non-Desktop
        # Windows hosts. The stylesheet remains the reliable fallback.
        # reason: the title bar is cosmetic and DWM is absent on non-Desktop hosts; the stylesheet is the fallback
        return False
    return False


def _watch_contrast_theme(application, hints):
    """Re-apply the theme when Windows enters, leaves or swaps a contrast theme."""
    if getattr(application, "_astra_contrast_watched", False):
        return
    application._astra_contrast_watched = True

    def reapply(*_args):
        apply_application_theme(getattr(application, "_astra_theme_setting", "system"))

    def palette_changed(*_args):
        # Moving from one contrast theme to another (Night sky to Desert)
        # leaves the preference alone and changes only the palette.
        if getattr(application, "_astra_contrast_active", False) or system_prefers_contrast():
            reapply()

    accessibility = getattr(hints, "accessibility", None)
    if accessibility is not None:
        accessibility().contrastPreferenceChanged.connect(reapply)
    application.paletteChanged.connect(palette_changed)


def apply_application_theme(theme="system", *, windows=None):
    """Apply a stored theme preference to the live Qt application.

    A Windows contrast theme outranks the stored preference while it is on:
    the sheet is rebuilt from the system palette (contrast_stylesheet), and
    the stored choice comes back when the contrast theme is turned off.
    """
    application = QApplication.instance()
    normalized = str(theme or "system").strip().lower()
    if normalized not in {"system", "light", "dark"}:
        normalized = "system"
    if application is None:
        return resolve_theme(normalized, color_scheme=Qt.ColorScheme.Dark)

    if getattr(application, "_astra_theme_applying", False):
        return resolve_theme(normalized)
    application._astra_theme_applying = True
    application._astra_theme_setting = normalized
    try:
        hints = QApplication.styleHints()
        if not getattr(application, "_astra_system_theme_connected", False):
            signal = getattr(hints, "colorSchemeChanged", None)
            if signal is not None:
                def _system_theme_changed(*_args):
                    if getattr(application, "_astra_theme_setting", "system") == "system":
                        apply_application_theme("system")
                try:
                    signal.connect(_system_theme_changed)
                    application._astra_system_theme_connected = True
                except Exception:
                    # Older Qt builds expose no connectable color-scheme
                    # signal; startup resolution still works there.
                    # reason: the stylesheet can still resolve the initial scheme
                    pass
        _watch_contrast_theme(application, hints)
        contrast = system_prefers_contrast()
        set_scheme = getattr(hints, "setColorScheme", None)
        unset_scheme = getattr(hints, "unsetColorScheme", None)
        schemes = getattr(Qt, "ColorScheme", None)
        if normalized == "system" or contrast:
            # A contrast theme brings its own palette. Asking Qt for light or
            # dark on top of it would only fight the system colours.
            if callable(unset_scheme):
                unset_scheme()
        elif callable(set_scheme) and schemes is not None:
            set_scheme(getattr(schemes, normalized.capitalize()))
        if contrast:
            tokens = contrast_tokens(application.palette())
            sheet = contrast_stylesheet(tokens)
            resolved = "light" if QColor(tokens["window"]).lightness() >= 128 else "dark"
            icon_color = tokens["button_text"]
        else:
            resolved = resolve_theme(normalized)
            sheet = stylesheet_for_theme(resolved)
            icon_color = None
        application._astra_contrast_active = contrast
        # An identical sheet would re-polish every widget for nothing, and a
        # palette change answered with the same sheet must not go round again.
        if application.styleSheet() != sheet:
            application.setStyleSheet(sheet)
        set_gui_theme(resolved, icon_color=icon_color)
        refresh_line_icons(application)
        targets = list(windows) if windows is not None else application.topLevelWidgets()
        for window in targets:
            set_window_title_bar_theme(window, resolved)
        return resolved
    finally:
        application._astra_theme_applying = False

# ══════════════════════════════════════════════════════════════
# CONFIG
# ══════════════════════════════════════════════════════════════
class Config(ConfigStore):
    def __init__(self, read_only=False):
        super().__init__(
            install_dir=lambda: INSTALL_DIR,
            path=lambda: CONFIG_PATH,
            sanitizer=sanitize_config,
            loader=load_json_file,
            writer=lambda path, data: atomic_write_json(path, data),
            logger=lambda message: write_persistent_log(message),
            schema_version=CONFIG_SCHEMA_VERSION,
            read_only=read_only,
        )

# ══════════════════════════════════════════════════════════════
# HISTORY
# ══════════════════════════════════════════════════════════════
class History(HistoryStore):
    def __init__(self, config=None):
        def read_limit():
            source = config.get("HistoryRetentionLimit", HISTORY_RETENTION_DEFAULT) \
                if config is not None else HISTORY_RETENTION_DEFAULT
            return clamp_int(
                source,
                HISTORY_RETENTION_DEFAULT,
                HISTORY_RETENTION_MIN,
                HISTORY_RETENTION_MAX,
            )

        super().__init__(
            path=lambda: HISTORY_PATH,
            sanitizer=sanitize_history_entries,
            loader=load_json_file,
            writer=lambda path, data: atomic_write_json(path, data),
            logger=lambda message: write_persistent_log(message),
            limit=HISTORY_RETENTION_DEFAULT,
            limit_reader=read_limit,
        )


def _build_subprocess_env():
    return _owned_build_subprocess_env(DENO_PATH, DENO_DIR, environ=os.environ)


def terminate_process_tree(proc, timeout=3):
    return _owned_terminate_process_tree(
        proc,
        timeout=timeout,
        platform=sys.platform,
        runner=subprocess.run,
        creationflags=CREATE_NO_WINDOW,
        timeout_error=subprocess.TimeoutExpired,
        logger=write_persistent_log,
    )

# ══════════════════════════════════════════════════════════════
# DOWNLOAD MANAGER
# ══════════════════════════════════════════════════════════════

# ══════════════════════════════════════════════════════════════
# v1.2.2: cross-thread native folder picker
# ══════════════════════════════════════════════════════════════
# Flask handlers run on waitress worker threads; Qt widgets are
# GUI-thread only. The extension popup's "Change" button needs to
# trigger a native folder dialog so users don't have to manually
# type a Windows path. Worker threads enqueue requests; a QTimer on
# the GUI thread pumps them through QFileDialog and returns results
# via per-request response queues. 150 ms tick is invisible to the
# user (HTTP request -> dialog appears within one frame).

_folder_pick_q = queue.Queue(maxsize=1)
_folder_picker_service = None  # set in main() once QApplication exists


class FolderPickerService(_OwnedFolderPickerService):
    def __init__(self, parent=None):
        super().__init__(
            request_queue=_folder_pick_q,
            dialog_factory=lambda *args, **kwargs: QFileDialog(*args, **kwargs),
            dialog_types=lambda: QFileDialog,
            clock=lambda: time.time(),
            logger=lambda message: write_persistent_log(message),
            parent=parent,
        )


class _DownloadManagerSignals(QObject):
    progress_updated = Signal()
    download_completed = Signal(str)


class DownloadManager(DownloadManagerCore):
    def __init__(self, config, history, queue_path=None):
        self._signal_bridge = _DownloadManagerSignals()
        DownloadManagerCore.__init__(
            self, config, history, queue_path,
            dependencies={
                'CREATE_NEW_PROCESS_GROUP': CREATE_NEW_PROCESS_GROUP,
                'CREATE_NO_WINDOW': CREATE_NO_WINDOW,
                'FFMPEG_PATH': lambda: FFMPEG_PATH,
                'INSTALL_DIR': lambda: INSTALL_DIR,
                'WHISPER_BIN_MIN_BYTES': lambda: WHISPER_BIN_MIN_BYTES,
                'WHISPER_BIN_PATH': lambda: WHISPER_BIN_PATH,
                'WHISPER_MODEL_MIN_BYTES': lambda: WHISPER_MODEL_MIN_BYTES,
                'WHISPER_MODEL_PATH': lambda: whisper_model_file(usable_whisper_model(config)),
                'YTDLP_PATH': lambda: YTDLP_PATH,
                '_build_subprocess_env': lambda *args, **kwargs: _build_subprocess_env(*args, **kwargs),
                'allowed_output_roots': lambda *args, **kwargs: allowed_output_roots(*args, **kwargs),
                'atomic_write_json': lambda *args, **kwargs: atomic_write_json(*args, **kwargs),
                'build_javascript_runtime_args': lambda *args, **kwargs: build_javascript_runtime_args(*args, **kwargs),
                'build_youtube_extractor_args': lambda *args, **kwargs: build_youtube_extractor_args(*args, **kwargs),
                'clamp_int': lambda *args, **kwargs: clamp_int(*args, **kwargs),
                'clean_path_text': lambda *args, **kwargs: clean_path_text(*args, **kwargs),
                'clean_text': lambda *args, **kwargs: clean_text(*args, **kwargs),
                'cleanup_stale_cookie_jars': lambda *args, **kwargs: cleanup_stale_cookie_jars(*args, **kwargs),
                'coerce_bool': lambda *args, **kwargs: coerce_bool(*args, **kwargs),
                'check_download_disk_space': lambda *args, **kwargs: check_download_disk_space(*args, **kwargs),
                'is_supported_media_url': lambda *args, **kwargs: is_supported_media_url(*args, **kwargs),
                'is_youtube_url': lambda *args, **kwargs: is_youtube_url(*args, **kwargs),
                'load_json_file': lambda *args, **kwargs: load_json_file(*args, **kwargs),
                'managed_binary_state': lambda *args, **kwargs: managed_binary_state(*args, **kwargs),
                # v1.5.4: let the download path drive the throttled, race-safe
                # yt-dlp auto-update so a long-running companion keeps yt-dlp
                # current between restarts — the download path, not just server
                # startup, now opens the update window.
                'maybe_auto_update_ytdlp': lambda *args, **kwargs: maybe_auto_update_ytdlp(*args, **kwargs),
                'repair_tools': lambda reason: repair_download_tools(config, reason),
                'check_delivered_media': lambda *args, **kwargs: check_delivered_media(*args, **kwargs),
                'normalize_output_dir': lambda *args, **kwargs: normalize_output_dir(*args, **kwargs),
                'parse_native_extension_ids': lambda *args, **kwargs: parse_native_extension_ids(*args, **kwargs),
                'save_chrome_extension_ids': lambda *args, **kwargs: save_chrome_extension_ids(*args, **kwargs),
                'extension_connections': lambda: EXTENSION_CONNECTIONS,
                'remove_browser_extension': lambda *args, **kwargs: remove_browser_extension(*args, **kwargs),
                'refresh_native_messaging_registration': lambda: refresh_native_messaging_registration(),
                'userscript_pairing': lambda: USERSCRIPT_PAIRING,
                'extension_pairing': lambda: EXTENSION_PAIRING,
                'normalize_sponsorblock_categories': lambda *args, **kwargs: normalize_sponsorblock_categories(*args, **kwargs),
                'normalize_download_section': lambda *args, **kwargs: normalize_download_section(*args, **kwargs),
                'detect_system_proxy': lambda: detect_system_proxy(),
                'resolve_effective_proxy': lambda *args, **kwargs: resolve_effective_proxy(*args, **kwargs),
                'normalize_output_name': lambda *args, **kwargs: normalize_output_name(*args, **kwargs),
                'normalize_output_template': lambda *args, **kwargs: normalize_output_template(*args, **kwargs),
                'normalize_playlist_items': lambda *args, **kwargs: normalize_playlist_items(*args, **kwargs),
                'normalize_url': lambda *args, **kwargs: normalize_url(*args, **kwargs),
                'probe_javascript_runtime': lambda *args, **kwargs: probe_javascript_runtime(*args, **kwargs),
                'probe_impersonate_targets': lambda *args, **kwargs: probe_impersonate_targets(*args, **kwargs),
                'resolve_native_source': lambda *args, **kwargs: resolve_native_source(
                    *args, fetch=first_party_native_fetch, **kwargs
                ),
                'probe_extractor_list': lambda *args, **kwargs: probe_extractor_list(*args, **kwargs),
                'probe_output_folder': lambda *args, **kwargs: probe_output_folder(*args, **kwargs),
                'group_playlist_selection': lambda *args, **kwargs: group_playlist_selection(*args, **kwargs),
                'send_to_recycle_bin': lambda *args, **kwargs: send_to_recycle_bin(*args, **kwargs),
                'subscription_archive_key': lambda *args, **kwargs: subscription_archive_key(*args, **kwargs),
                'MANAGED_BINARY_NAMES': lambda: MANAGED_BINARY_NAMES,
                'managed_binary_inventory': lambda *args, **kwargs: managed_binary_inventory(*args, **kwargs),
                'set_managed_binary_pin': lambda *args, **kwargs: set_managed_binary_pin(*args, **kwargs),
                'rollback_managed_binary': lambda *args, **kwargs: rollback_managed_binary(*args, **kwargs),
                'probe_whisper_runtime': lambda *args, **kwargs: probe_whisper_runtime(*args, **kwargs),
                'normalize_impersonate_target': lambda *args, **kwargs: normalize_impersonate_target(*args, **kwargs),
                'quarantined_state_files': lambda *args, **kwargs: quarantined_state_files(*args, **kwargs),
                'spawn_ytdlp': lambda *args, **kwargs: spawn_ytdlp(*args, **kwargs),
                'ytdlp_activity_count': lambda: _YTDLP_ACTIVITY.active_count(),
                'release_ytdlp_activity': lambda process: _YTDLP_ACTIVITY.release_process(process),
                'spawn_media_process': lambda *args, **kwargs: spawn_media_process(*args, **kwargs),
                'terminate_process_tree': lambda *args, **kwargs: terminate_process_tree(*args, **kwargs),
                'write_media_server_sidecars': lambda *args, **kwargs: write_media_server_sidecars(*args, **kwargs),
                'write_persistent_log': lambda *args, **kwargs: write_persistent_log(*args, **kwargs),
                'normalize_webhook_url': lambda *args, **kwargs: normalize_webhook_url(*args, **kwargs),
                'post_webhook': lambda url, body, timeout: first_party_native_fetch(
                    url, data=body, timeout=timeout, follow_redirects=False,
                    headers={
                        'Content-Type': 'application/json',
                        'User-Agent': f'{APP_NAME}/{APP_VERSION} webhook',
                    },
                )[0],
            },
            progress_updated=self._signal_bridge.progress_updated,
            download_completed=self._signal_bridge.download_completed,
        )


def best_available_height(dl_manager, url):
    """The tallest video height a link currently offers, or 0.

    One metadata fetch. Only a subscription with upgrades turned on reaches
    this, and only for videos it has already captured — the flat playlist
    scan carries no format information at all, so there is no cheaper way to
    know whether a better version exists.
    """
    summary, error = dl_manager.list_formats(url)
    if error or not isinstance(summary, dict):
        return 0
    heights = []
    for entry in summary.get('formats') or []:
        if not isinstance(entry, dict) or not entry.get('has_video'):
            continue
        try:
            heights.append(int(entry.get('height') or 0))
        except (TypeError, ValueError, OverflowError):
            continue
    return max(heights, default=0)


def build_subscription_manager(config, dl_manager):
    """Compose the durable subscription scheduler from application services."""
    store = SubscriptionStore(
        path=SUBSCRIPTIONS_PATH,
        reader=lambda path, fallback: load_json_file(path, fallback),
        writer=lambda path, data: atomic_write_json(path, data),
        logger=lambda message: write_persistent_log(message),
        normalize_url=lambda value: normalize_url(value),
        is_youtube_url=lambda value: is_youtube_url(value),
        clean_text=lambda *args, **kwargs: clean_text(*args, **kwargs),
        clamp_int=lambda *args, **kwargs: clamp_int(*args, **kwargs),
        coerce_bool=lambda *args, **kwargs: coerce_bool(*args, **kwargs),
    )

    def enqueue(subscription, candidate, archive_key):
        # A subscription's own delivery choices, where it has any. An empty
        # value means "use the global setting", so passing None keeps the
        # historical behaviour for every record written before schema 2.
        # Absent means "use the global setting", which is what the comment
        # above has always said. `bool()` turned that into an explicit False,
        # which then blocked a matching site profile's DownloadType from
        # filling it in. Pass the raw value so unset stays unset.
        audio_only = subscription.get('audioOnly')
        return dl_manager.start_download(
            url=candidate['url'],
            title=candidate.get('title'),
            subscription_id=subscription['id'],
            archive_key=archive_key,
            audio_only=audio_only,
            fmt=subscription.get('format') or None,
            quality=subscription.get('quality') or None,
            output_dir=subscription.get('outputDir') or None,
            output_template=subscription.get('outputTemplate') or None,
            # Unset keeps a matching site profile's AudioLanguage in play,
            # as for the format and quality above.
            audio_language=subscription.get('audioLanguage') or None,
            probe_size=True,
        )

    return SubscriptionManager(
        store=store,
        probe=lambda url: probe_subscription_uploads(
            url,
            configured_runtime=config.get('JavaScriptRuntime', 'auto'),
            identity_builder=dl_manager._build_probe_identity_args,
        ),
        enqueue=enqueue,
        status_reader=lambda download_id: dl_manager.status_of(download_id, default='failed'),
        delivered_height_reader=lambda download_id: dl_manager.delivered_height_of(download_id),
        delivered_file_reader=lambda download_id: dl_manager.delivered_file_of(download_id),
        probe_limit=SUBSCRIPTION_PROBE_LIMIT,
        height_probe=lambda url: best_available_height(dl_manager, url),
        logger=lambda message: write_persistent_log(message),
        activity_registry=_YTDLP_ACTIVITY,
        on_archived=lambda download_id: dl_manager.notify_webhook_event(
            "subscription.archived", download_id
        ),
    )


# ══════════════════════════════════════════════════════════════
# HTTP SERVER (Flask in background thread)
# ══════════════════════════════════════════════════════════════
def create_api(config, dl_manager, history, subscriptions=None):
    return _owned_create_api(config, dl_manager, history, dependencies={
        'APP_NAME': APP_NAME,
        'APP_VERSION': APP_VERSION,
        'CORS_MAX_AGE_SECONDS': CORS_MAX_AGE_SECONDS,
        'DEFAULT_CONFIG': DEFAULT_CONFIG,
        'MAX_REQUEST_BYTES': MAX_REQUEST_BYTES,
        'MAX_RESPONSE_BYTES': MAX_RESPONSE_BYTES,
        'RATE_LIMIT_DOWNLOAD_MAX': RATE_LIMIT_DOWNLOAD_MAX,
        'RATE_LIMIT_DOWNLOAD_WINDOW_SECONDS': RATE_LIMIT_DOWNLOAD_WINDOW_SECONDS,
        'RATE_LIMIT_PICKFOLDER_MAX': RATE_LIMIT_PICKFOLDER_MAX,
        'RATE_LIMIT_PICKFOLDER_WINDOW_SECONDS': RATE_LIMIT_PICKFOLDER_WINDOW_SECONDS,
        'RATE_LIMIT_HEALTH_MAX': RATE_LIMIT_HEALTH_MAX,
        'RATE_LIMIT_HEALTH_WINDOW_SECONDS': RATE_LIMIT_HEALTH_WINDOW_SECONDS,
        'RATE_LIMIT_UPDATE_MAX': RATE_LIMIT_UPDATE_MAX,
        'RATE_LIMIT_UPDATE_WINDOW_SECONDS': RATE_LIMIT_UPDATE_WINDOW_SECONDS,
        'RATE_LIMIT_PAIR_MAX': RATE_LIMIT_PAIR_MAX,
        'RATE_LIMIT_PAIR_WINDOW_SECONDS': RATE_LIMIT_PAIR_WINDOW_SECONDS,
        'COMPANION_UPDATE_FAILURE_BACKOFF_SECONDS': COMPANION_UPDATE_FAILURE_BACKOFF_SECONDS,
        'SERVER_PORT': SERVER_PORT,
        'SERVICE_API_VERSION': SERVICE_API_VERSION,
        'SERVICE_API_MINIMUM_CLIENT': SERVICE_API_MINIMUM_CLIENT,
        'SERVICE_ID': SERVICE_ID,
        'YTDLP_PATH': lambda: YTDLP_PATH,
        '_folder_pick_q': _folder_pick_q,
        '_folder_picker_service': lambda: _folder_picker_service,
        '_run_companion_self_update': lambda *args, **kwargs: _run_companion_self_update(*args, **kwargs),
        '_run_ytdlp_self_update': lambda *args, **kwargs: _run_ytdlp_self_update(*args, **kwargs),
        'allowed_output_roots': lambda *args, **kwargs: allowed_output_roots(*args, **kwargs),
        'check_ffmpeg_capabilities': lambda *args, **kwargs: check_ffmpeg_capabilities(*args, **kwargs),
        'clamp_int': lambda *args, **kwargs: clamp_int(*args, **kwargs),
        'clean_text': lambda *args, **kwargs: clean_text(*args, **kwargs),
        'coerce_bool': lambda *args, **kwargs: coerce_bool(*args, **kwargs),
        'download_error_payload': lambda *args, **kwargs: download_error_payload(*args, **kwargs),
        'get_ffmpeg_version': lambda *args, **kwargs: get_ffmpeg_version(*args, **kwargs),
        'get_last_deno_provision_error': lambda *args, **kwargs: get_last_deno_provision_error(*args, **kwargs),
        'get_recent_log_entries': lambda *args, **kwargs: get_recent_log_entries(*args, **kwargs),
        'get_ytdlp_version': lambda *args, **kwargs: get_ytdlp_version(*args, **kwargs),
        'evaluate_sabr_support': lambda *args, **kwargs: evaluate_sabr_support(*args, **kwargs),
        'evaluate_preflight_checks': lambda *args, **kwargs: evaluate_preflight_checks(*args, **kwargs),
        'get_preflight_ffmpeg_capabilities': lambda *args, **kwargs: get_preflight_ffmpeg_capabilities(*args, **kwargs),
        'get_preflight_output_folder': lambda *args, **kwargs: get_preflight_output_folder(*args, **kwargs),
        'get_preflight_state_location': lambda *args, **kwargs: get_preflight_state_location(*args, **kwargs),
        'get_system_clock_state': lambda *args, **kwargs: get_system_clock_state(*args, **kwargs),
        'get_github_api_budget': lambda *args, **kwargs: get_github_api_budget(*args, **kwargs),
        'describe_media_url_block': lambda *args, **kwargs: describe_media_url_block(*args, **kwargs),
        'is_youtube_url': lambda *args, **kwargs: is_youtube_url(*args, **kwargs),
        'legacy_health_token_origin_allowlist': lambda *args, **kwargs: legacy_health_token_origin_allowlist(*args, **kwargs),
        'media_url_block_reason': lambda *args, **kwargs: media_url_block_reason(*args, **kwargs),
        'MAX_SITE_LOGIN_COOKIES': MAX_SITE_LOGIN_COOKIES,
        'normalize_extension_origin': lambda *args, **kwargs: normalize_extension_origin(*args, **kwargs),
        'is_extension_origin_shape': lambda *args, **kwargs: is_extension_origin_shape(*args, **kwargs),
        'pair_browser_extension': lambda origin, requested_id='': pair_browser_extension(
            config, origin, requested_id
        ),
        'pair_userscript': lambda origin='': pair_userscript(config, origin),
        'USERSCRIPT_CLIENT_ID': USERSCRIPT_CLIENT_ID,
        'paired_extension_origin_allowlist': lambda *a, **k: paired_extension_origin_allowlist(*a, **k),
        'compute_endpoint_proof': lambda *a, **k: compute_endpoint_proof(*a, **k),
        'normalize_url': lambda *args, **kwargs: normalize_url(*args, **kwargs),
        'probe_javascript_runtime': lambda *args, **kwargs: probe_javascript_runtime(*args, **kwargs),
        'probe_po_token_provider': lambda *args, **kwargs: probe_po_token_provider(*args, **kwargs),
        'provision_deno': lambda *args, **kwargs: provision_deno(*args, **kwargs),
        'provision_quickjs': lambda *args, **kwargs: provision_quickjs(*args, **kwargs),
        'build_reveal_command': lambda *args, **kwargs: build_reveal_command(*args, **kwargs),
        'spawn_detached': lambda *args, **kwargs: spawn_detached(*args, **kwargs),
        'summarize_taskbar_progress': lambda *args, **kwargs: summarize_taskbar_progress(*args, **kwargs),
        'TaskbarProgress': TaskbarProgress,
        'lookup_history_url': lambda *args, **kwargs: lookup_history_url(*args, **kwargs),
        'normalize_history_date': lambda *args, **kwargs: normalize_history_date(*args, **kwargs),
        'normalize_output_dir': lambda *args, **kwargs: normalize_output_dir(*args, **kwargs),
        'normalize_audio_language': lambda *args, **kwargs: normalize_audio_language(*args, **kwargs),
        'query_history_entries': lambda *args, **kwargs: query_history_entries(*args, **kwargs),
        'read_update_recovery_status': lambda *args, **kwargs: read_update_recovery_status(*args, **kwargs),
        'subscription_manager': subscriptions,
        'validate_download_request_body': lambda *args, **kwargs: validate_download_request_body(*args, **kwargs),
        'write_persistent_log': lambda *args, **kwargs: write_persistent_log(*args, **kwargs),
    })


class SetupWorker(SetupWorkerCore):
    def __init__(self, parent=None, force_ffmpeg=False, auto_update_ytdlp=True,
                 configured_runtime='auto', config=None):
        super().__init__(
            parent=parent,
            force_ffmpeg=force_ffmpeg,
            auto_update_ytdlp=auto_update_ytdlp,
            configured_runtime=configured_runtime,
            config=config,
            dependencies={
                'DEFAULT_CONFIG': lambda: DEFAULT_CONFIG,
                'FFMPEG_PATH': lambda: FFMPEG_PATH,
                'FFPROBE_PATH': lambda: FFPROBE_PATH,
                'FFMPEG_SHA256_ASSET': lambda: FFMPEG_SHA256_ASSET,
                'FFMPEG_SHA256_URL': lambda: FFMPEG_SHA256_URL,
                'FFMPEG_URL': lambda: FFMPEG_URL,
                'check_ffmpeg_capabilities': lambda *args, **kwargs: check_ffmpeg_capabilities(*args, **kwargs),
                'check_download_disk_space': lambda *args, **kwargs: check_download_disk_space(*args, **kwargs),
                'HELPER_DOWNLOAD_MAX_BYTES': lambda: HELPER_DOWNLOAD_MAX_BYTES,
                'MANAGED_BINARY_ANTIVIRUS_ADVICE': lambda: MANAGED_BINARY_ANTIVIRUS_ADVICE,
                'managed_binary_state': lambda *args, **kwargs: managed_binary_state(*args, **kwargs),
                'ICON_PATH': lambda: ICON_PATH,
                'ICON_URL': lambda: ICON_URL,
                'INSTALL_DIR': lambda: INSTALL_DIR,
                'is_portable_mode': lambda: is_portable_mode(),
                'WHISPER_MODEL_MIN_BYTES': lambda: WHISPER_MODEL_MIN_BYTES,
                'WHISPER_MODEL_PATH': lambda: whisper_model_file(chosen_whisper_model(config)),
                'WHISPER_BIN_MIN_BYTES': lambda: WHISPER_BIN_MIN_BYTES,
                'WHISPER_BIN_PATH': lambda: WHISPER_BIN_PATH,
                'YTDLP_PATH': lambda: YTDLP_PATH,
                'install_ytdlp_runtime': lambda **kwargs: _reinstall_ytdlp(config, **kwargs),
                'download_file_atomic': lambda *args, **kwargs: download_file_atomic(*args, **kwargs),
                'ensure_system_integrations': lambda *args, **kwargs: ensure_system_integrations(*args, **kwargs),
                'extract_archive_executable_atomic': lambda *args, **kwargs: extract_archive_executable_atomic(*args, **kwargs),
                'fetch_expected_sha256': lambda *args, **kwargs: fetch_expected_sha256(*args, **kwargs),
                'get_ffmpeg_version': lambda *args, **kwargs: get_ffmpeg_version(*args, **kwargs),
                'get_ytdlp_version': lambda *args, **kwargs: get_ytdlp_version(*args, **kwargs),
                'managed_binary_pin_for': lambda *args, **kwargs: managed_binary_pin_for(*args, **kwargs),
                'retain_managed_binary_rollback': lambda *args, **kwargs: retain_managed_binary_rollback(*args, **kwargs),
                'http_get': lambda *args, **kwargs: first_party_http_get(*args, **kwargs),
                'log_crash': lambda *args, **kwargs: log_crash(*args, **kwargs),
                'probe_javascript_runtime': lambda *args, **kwargs: probe_javascript_runtime(*args, **kwargs),
                'provision_deno': lambda *args, **kwargs: provision_deno(*args, **kwargs),
                'provision_quickjs': lambda *args, **kwargs: provision_quickjs(*args, **kwargs),
                'provision_whisper_runtime': lambda *args, **kwargs: provision_whisper_runtime(
                    *args, config=config, **kwargs),
                'provision_whisper_model': lambda *args, **kwargs: provision_whisper_model(
                    *args, model=chosen_whisper_model(config), **kwargs),
                'probe_whisper_runtime': lambda *args, **kwargs: probe_whisper_runtime(*args, **kwargs),
                'build_reveal_command': lambda *args, **kwargs: build_reveal_command(*args, **kwargs),
                'spawn_detached': lambda *args, **kwargs: spawn_detached(*args, **kwargs),
                'summarize_taskbar_progress': lambda *args, **kwargs: summarize_taskbar_progress(*args, **kwargs),
                'build_settings_bundle': lambda *args, **kwargs: build_settings_bundle(*args, **kwargs),
                'read_settings_bundle': lambda *args, **kwargs: read_settings_bundle(*args, **kwargs),
                'describe_bundle_changes': lambda *args, **kwargs: describe_bundle_changes(*args, **kwargs),
                'TaskbarProgress': TaskbarProgress,
                'run_ytdlp_self_update': lambda *args, **kwargs: _run_ytdlp_self_update(*args, **kwargs),
                'verify_file_sha256': lambda *args, **kwargs: verify_file_sha256(*args, **kwargs),
                'write_persistent_log': lambda *args, **kwargs: write_persistent_log(*args, **kwargs),
                'ytdlp_needs_external_runtime': lambda *args, **kwargs: ytdlp_needs_external_runtime(*args, **kwargs),
            },
        )


# ══════════════════════════════════════════════════════════════
# SELF-REPAIR
# ══════════════════════════════════════════════════════════════
TOOL_START_TIMEOUT_SECONDS = 60
_tool_maintainer = None
_tool_maintainer_lock = threading.Lock()


def check_delivered_media(path, expected_seconds=0):
    """Whether a file yt-dlp saved while reporting an error is complete."""
    return _owned_check_delivered_media(
        path, FFPROBE_PATH, expected_seconds=expected_seconds,
        runner=subprocess.run, creationflags=CREATE_NO_WINDOW,
    )


def _start_managed_tool(args):
    result = subprocess.run(
        args, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding='utf-8', errors='replace',
        timeout=TOOL_START_TIMEOUT_SECONDS, creationflags=CREATE_NO_WINDOW,
    )
    return result.returncode, result.stdout or result.stderr


def _reinstall_ytdlp(config=None, **kwargs):
    """Install a fresh yt-dlp copy, taking turns with the updater."""
    if not _YTDLP_UPDATE_LOCK.acquire(timeout=120):
        raise RuntimeError('a yt-dlp update is still running')
    try:
        return install_ytdlp_runtime(config, **kwargs)
    finally:
        _YTDLP_UPDATE_LOCK.release()


def _restore_tool_copy(source, destination):
    """Put a kept tool copy back. A yt-dlp folder copy is switched to."""
    if (
        Path(destination) == Path(YTDLP_PATH)
        and ytdlp_dist.has_pointer(_ytdlp_dist_root())
    ):
        with _YTDLP_UPDATE_LOCK:
            switch_ytdlp_to_previous()
        return
    atomic_copy_verified(source, destination)


def _managed_tool_changed(name):
    """Forget what was read from the copy that was just replaced."""
    if name == 'yt-dlp':
        _ytdlp_version_probe.reset()
        _impersonate_targets_probe.reset()
        _extractor_list_probe.reset()
    elif name == 'ffmpeg':
        _ffmpeg_version_probe.reset()
        reset_ffmpeg_capabilities_cache()


def tool_maintainer():
    """The one maintainer every caller shares, so repairs never overlap."""
    global _tool_maintainer
    with _tool_maintainer_lock:
        if _tool_maintainer is None:
            _tool_maintainer = ToolMaintainer({
                'tool_paths': lambda: {
                    'yt-dlp': YTDLP_PATH, 'ffmpeg': FFMPEG_PATH,
                    'ffprobe': FFPROBE_PATH,
                },
                'run_tool': lambda args: _start_managed_tool(args),
                'rollback_path': lambda name: managed_binary_rollback_path(name),
                'copy_verified': lambda *args: _restore_tool_copy(*args),
                'install_ytdlp': lambda: _reinstall_ytdlp(),
                'install_ffmpeg': lambda **kwargs: SetupWorker()._install_ffmpeg(**kwargs),
                'tool_changed': lambda name: _managed_tool_changed(name),
                'log': lambda message: write_persistent_log(message),
            })
        return _tool_maintainer


def self_maintenance_supported():
    """Installed copies look after their own tools; a source run never does."""
    return is_frozen_app() and '--visual-smoke' not in sys.argv


def ensure_javascript_runtime(config):
    """Install a JavaScript runtime when yt-dlp needs one and none works.

    Returns 'ready', 'repaired' or 'failed'.
    """
    if not ytdlp_needs_external_runtime(get_ytdlp_version() or ''):
        return 'ready'
    choice = str(config.get('JavaScriptRuntime', 'auto') or 'auto')
    if probe_javascript_runtime(force=True, configured_runtime=choice).get('ejsReady'):
        return 'ready'
    SetupWorker(
        config=config, configured_runtime=choice,
    )._provision_javascript_runtime()
    found = probe_javascript_runtime(force=True, configured_runtime=choice)
    return 'repaired' if found.get('ejsReady') else 'failed'


def repair_download_tools(config, reason):
    """Put back whatever a failed download may have been missing."""
    if not self_maintenance_supported():
        return
    tool_maintainer().repair(reason)
    if str(reason).startswith(('deno-', 'js-', 'ejs-')):
        ensure_javascript_runtime(config)


def ffmpeg_refresh_due(config, now=None):
    """Whether the installed ffmpeg is old enough to replace.

    A pinned copy stays. One below the security floor is due at once.
    """
    if not managed_binary_usable(FFMPEG_PATH):
        # Missing or damaged is a repair, which has its own path.
        return False
    pinned = managed_binary_pin_for(config, 'ffmpeg')
    if pinned and pinned == get_ffmpeg_version():
        return False
    now = datetime.now() if now is None else now
    installed = datetime.fromtimestamp(FFMPEG_PATH.stat().st_mtime)
    checked = _parse_iso_like(config.get('LastFfmpegCheck', ''))
    latest = max(installed, checked) if checked else installed
    age_days = (now - latest).total_seconds() / 86400
    if age_days < 1:
        # A copy fetched today that still reads as below the floor is not
        # fetched again on every pass.
        return False
    if (check_ffmpeg_capabilities() or {}).get('current') is False:
        return True
    return age_days > FFMPEG_REFRESH_DAYS


def run_self_maintenance(config, active_count_fn=None):
    """Keep every part of the app working, without anyone asking.

    Runs each tool and replaces one that won't start, refreshes an old ffmpeg
    while nothing is downloading, makes sure yt-dlp has a JavaScript runtime,
    puts back the registration the browser extension finds this app through,
    and asks for a yt-dlp update. One step that fails never stops the rest.
    """
    repaired, failed = [], []

    def step(label, action):
        try:
            action()
        except Exception as error:  # noqa: BLE001
            write_persistent_log(f'Self-check: {label} did not finish: {error}')
            failed.append(label)

    def refresh_ffmpeg():
        if not ffmpeg_refresh_due(config) or _downloads_may_be_running_ytdlp(active_count_fn):
            return
        if tool_maintainer().refresh_ffmpeg():
            repaired.append('ffmpeg')
            config.set('LastFfmpegCheck', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
            config.save()

    def repair_tools():
        report = tool_maintainer().repair('routine check')
        repaired.extend(name for name in report['repaired'] if name not in repaired)
        failed.extend(report['failed'])

    def check_runtime():
        state = ensure_javascript_runtime(config)
        if state == 'repaired':
            repaired.append('JavaScript runtime')
        elif state == 'failed':
            failed.append('JavaScript runtime')

    # The refresh goes first: its archive also carries ffprobe, which saves
    # the repair after it from fetching the same file again.
    step('ffmpeg', refresh_ffmpeg)
    step('download tools', repair_tools)
    step('JavaScript runtime', check_runtime)
    if not is_portable_mode():
        step('browser connection', ensure_system_integrations)
    step('yt-dlp update', lambda: maybe_auto_update_ytdlp(config))
    return {'ok': not failed, 'repaired': repaired, 'failed': failed}


# ══════════════════════════════════════════════════════════════
# UNINSTALL
# ══════════════════════════════════════════════════════════════
def _portable_state_paths(root=None):
    """Return the root entries owned by this portable companion instance."""
    root = Path(INSTALL_DIR if root is None else root)
    root_file_names = {
        Path(path).name for path in (
            CONFIG_PATH, HISTORY_PATH, DOWNLOAD_QUEUE_PATH, SUBSCRIPTIONS_PATH,
            LOG_PATH, CRASH_LOG_PATH, FFMPEG_PATH, FFPROBE_PATH, ICON_PATH,
        )
    }
    root_file_names.add(YTDLP_LEGACY_NAME)
    # Every Whisper model Settings offers, read from the model table. A user
    # who picked base has ggml-base-q5_1.bin (about 57 MiB) instead of, or
    # beside, tiny, and a model added to the table later is covered too.
    root_file_names.update(spec['name'] for spec in WHISPER_MODELS.values())
    # One-step recovery journals live beside the state files and are owned by
    # the same portable instance. Leaving them behind can resurrect an action
    # after uninstall, and can also expose stale settings to a later install.
    root_file_names.update({
        '.config.json.undo',
        '.history.json.undo',
        '.subscriptions.json.undo',
    })
    root_dir_names = {
        Path(path).name for path in (
            WHISPER_BIN_DIR, DENO_DIR, QUICKJS_DIR, NATIVE_HOST_DIR,
        )
    }
    root_dir_names.update({
        'site-logins', 'download-temp', ytdlp_dist.DIST_DIRNAME,
        # The previous whisper.cpp runtime folder, kept for Roll back.
        _whisper_runtime_rollback_dir().name,
    })
    exact = {root / name for name in root_file_names | root_dir_names}
    exact.update({
        root / name for name in (
            'archive.txt',
            YTDLP_ROLLBACK_FILENAME,
            COMPANION_ROLLBACK_FILENAME,
            # ffmpeg's Roll back copy sits beside it in the root; deno's and
            # quickjs's live inside their own folders, which go anyway.
            managed_binary_rollback_path('ffmpeg').name,
            Path(_ytdlp_update_state_path()).name,
            Path(_companion_update_state_path()).name,
        )
    })
    return exact, root_file_names


def _portable_state_child_matches(name, state_names):
    """Recognize crash leftovers for known app-owned root files."""
    name = str(name)
    if name.startswith(('.AstraDownloader.', '.yt-dlp.update.')):
        return True
    if name.startswith('.cookies.') and name.endswith('.txt'):
        return True
    if name.startswith('.whisper.') and name.endswith('.zip'):
        return True
    # Uninstall removes both runtime folders, so a swapped-out copy goes too.
    if _is_whisper_setup_temp_name(name) or _whisper_swapped_out_folder(name) is not None:
        return True
    return any(
        name.startswith(f'{base}.corrupt-')
        or name.startswith(f'.{base}.') and name.endswith('.tmp')
        or name == f'{base}.1'
        for base in state_names
    )


def remove_portable_state():
    """Remove app-owned portable state while preserving the executable/media."""
    root = Path(INSTALL_DIR)
    try:
        current = current_executable_path().resolve()
    except (OSError, RuntimeError):
        current = None
    known_paths, state_names = _portable_state_paths(root)
    known_paths = {path.resolve() for path in known_paths}
    try:
        children = list(root.iterdir())
    except OSError:
        return
    for child in children:
        try:
            resolved = child.resolve()
        except (OSError, RuntimeError):
            continue
        if current is not None and resolved == current:
            continue
        if resolved not in known_paths and not _portable_state_child_matches(
            child.name, state_names
        ):
            continue
        try:
            if child.is_symlink():
                child.unlink(missing_ok=True)
            elif child.is_dir():
                shutil.rmtree(child, ignore_errors=False)
            else:
                child.unlink(missing_ok=True)
        except OSError as error:
            write_persistent_log(f"Could not remove portable state {child}: {error}")


def run_uninstall():
    write_persistent_log("Uninstall requested; removing Astra Downloader components.")

    stop_running_companion_for_uninstall()

    if is_portable_mode():
        remove_portable_state()
        message = (
            "Portable Astra Downloader state was removed. The executable and "
            "downloaded videos were not removed."
        )
        write_persistent_log(message)
        print(message)
        sys.exit(0)

    # Remove the sign-in start (Run key, and the task older versions used)
    remove_legacy_startup_task()

    # Remove registry entries
    try:
        import winreg
        try:
            run_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_RUN_KEY, 0, winreg.KEY_WRITE)
            try:
                winreg.DeleteValue(run_key, STARTUP_RUN_VALUE)
            finally:
                winreg.CloseKey(run_key)
        except Exception:
            # reason: the Run value is absent on installs that predate it, and a
            # failure here must not skip the keys removed below
            pass
        for path in [
            'Software\\Classes\\ytdl',
            'Software\\Classes\\mediadl',
            'Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AstraDownloader',
            INTEGRATIONS_STAMP_KEY,
        ]:
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path + '\\shell\\open\\command')
            except Exception:
                # reason: each uninstall key may already be absent on a partial or older install
                pass
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path + '\\shell\\open')
            except Exception:
                # reason: each uninstall key may already be absent on a partial or older install
                pass
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path + '\\shell')
            except Exception:
                # reason: each uninstall key may already be absent on a partial or older install
                pass
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, path)
            except Exception:
                # reason: each uninstall key may already be absent on a partial or older install
                pass
    except Exception:
        # reason: uninstall continues even when registry cleanup is unavailable
        pass

    # Host keys go through the same check as clearing the IDs: another
    # program registered under this host name keeps its registration.
    native_hosts = [
        (f'{root}\\{NATIVE_HOST_NAME}', NATIVE_HOST_DIR / f'{NATIVE_HOST_NAME}.chrome.json')
        for root in CHROMIUM_NATIVE_MESSAGING_REGISTRY_ROOTS
    ] + [(
        f'{FIREFOX_NATIVE_MESSAGING_REGISTRY_ROOT}\\{NATIVE_HOST_NAME}',
        NATIVE_HOST_DIR / f'{NATIVE_HOST_NAME}.firefox.json',
    )]
    for registry_key, manifest in native_hosts:
        try:
            unregister_native_host_registry_value(registry_key, manifest)
        except Exception as error:
            # reason: uninstall continues even when registry cleanup is unavailable
            write_persistent_log(
                f"Native messaging host cleanup failed for {registry_key}: {error}"
            )

    if NATIVE_HOST_DIR.exists():
        shutil.rmtree(NATIVE_HOST_DIR, ignore_errors=True)

    # Remove desktop and Start Menu shortcuts
    for lnk in (Path.home() / "Desktop" / SHORTCUT_NAME,
                start_menu_programs_dir() / SHORTCUT_NAME):
        try:
            lnk.unlink(missing_ok=True)
        except OSError as error:
            write_persistent_log(f"Could not remove {lnk}: {error}")

    # Remove install directory
    if INSTALL_DIR.exists():
        try:
            shutil.rmtree(INSTALL_DIR, ignore_errors=False)
        except Exception:
            write_persistent_log("Install directory will be removed after exit.")
            if is_frozen_app():
                spawn_delayed_install_dir_removal(INSTALL_DIR)

    message = "Astra Downloader has been uninstalled. Downloaded videos were not removed."
    write_persistent_log(message)
    print(message)
    sys.exit(0)


def stop_running_companion_for_uninstall():
    """Ask only the instance for this data root to stop before removal."""
    graceful = send_instance_command('shutdown', attempts=3, delay=0.2)
    if graceful:
        # Give closeEvent time to stop the local API and cancel owned jobs.
        time.sleep(0.75)
    return graceful


def is_safe_install_dir_for_removal(path):
    """Return True only for the app-owned install directory shape."""
    try:
        resolved = Path(path).resolve()
    except Exception:
        # reason: a path that will not resolve is not one this program is willing to delete
        return False
    if not resolved.is_absolute():
        return False
    if resolved.name != "AstraDownloader":
        return False
    # Avoid ever treating a drive root / user profile root as removable.
    return len(resolved.parts) >= 3


def spawn_delayed_install_dir_removal(path=INSTALL_DIR):
    """Remove the frozen app directory after this process exits."""
    if not is_safe_install_dir_for_removal(path):
        write_persistent_log(f"Refused delayed removal for unexpected install dir: {path}")
        return False
    target = str(Path(path).resolve())
    if sys.platform == 'win32':
        # powershell -Command joins every remaining argument into the command
        # text, so $args is always empty here — the path has to be embedded in
        # the script itself. Single-quote it (doubling any literal quote) so a
        # username containing a quote or a space cannot break out.
        quoted = "'" + target.replace("'", "''") + "'"
        script = f"Start-Sleep -Seconds 2; Remove-Item -LiteralPath {quoted} -Recurse -Force"
        subprocess.Popen(
            [system32_command('powershell'), '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', script],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
    else:
        subprocess.Popen(
            [sys.executable, '-c', 'import shutil,sys,time; time.sleep(2); shutil.rmtree(sys.argv[1], ignore_errors=True)', target],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return True

class ReadinessProbe(_OwnedReadinessProbe):
    def __init__(self, configured_runtime='auto', *, impersonate_targets=None,
                 whisper_model_state=None, whisper_runtime_state=None,
                 readiness_sink=None, preflight_evaluator=None,
                 ffmpeg_capabilities=None, sign_in_entries=None,
                 github_api_budget=None, output_folder=None,
                 state_location=None, site_refusals=None, system_clock=None,
                 managed_binaries=None):
        super().__init__(
            configured_runtime,
            runtime_probe=lambda *args, **kwargs: probe_javascript_runtime(*args, **kwargs),
            provider_probe=lambda *args, **kwargs: probe_po_token_provider(*args, **kwargs),
            ytdlp_version=lambda *args, **kwargs: get_ytdlp_version(*args, **kwargs),
            ffmpeg_version=lambda *args, **kwargs: get_ffmpeg_version(*args, **kwargs),
            logger=lambda message: write_persistent_log(message),
            impersonate_targets=(
                impersonate_targets
                or (lambda: probe_impersonate_targets())
            ),
            whisper_model_state=(
                whisper_model_state
                or (lambda: whisper_model_status())
            ),
            whisper_runtime_state=(
                whisper_runtime_state
                or (lambda: probe_whisper_runtime(
                    WHISPER_BIN_PATH, WHISPER_BIN_MIN_BYTES
                ))
            ),
            readiness_sink=readiness_sink,
            preflight_evaluator=(
                preflight_evaluator
                or (lambda **kwargs: evaluate_preflight_checks(**kwargs))
            ),
            ffmpeg_capabilities=(
                ffmpeg_capabilities
                or (lambda: get_preflight_ffmpeg_capabilities())
            ),
            sign_in_entries=sign_in_entries,
            github_api_budget=(
                github_api_budget
                or (lambda: get_github_api_budget())
            ),
            output_folder=output_folder,
            state_location=(
                state_location
                or (lambda: get_preflight_state_location())
            ),
            site_refusals=site_refusals,
            managed_binaries=managed_binaries,
            system_clock=(
                system_clock
                or (lambda: get_system_clock_state())
            ),
        )

# ══════════════════════════════════════════════════════════════
# MAIN WINDOW
# ══════════════════════════════════════════════════════════════
class MainWindow(MainWindowCore):
    def __init__(self, config, dl_manager, history, start_minimized=False,
                 subscriptions=None, first_run=False):
        super().__init__(
            config,
            dl_manager,
            history,
            start_minimized=start_minimized,
            first_run=first_run,
            dependencies={
                'APP_NAME': lambda: APP_NAME,
                'APP_VERSION': lambda: APP_VERSION,
                'DEFAULT_CONFIG': lambda: DEFAULT_CONFIG,
                'HISTORY_RETENTION_DEFAULT': lambda: HISTORY_RETENTION_DEFAULT,
                'HISTORY_RETENTION_MIN': lambda: HISTORY_RETENTION_MIN,
                'HISTORY_RETENTION_MAX': lambda: HISTORY_RETENTION_MAX,
                'DOWNLOAD_PENDING_STATES': lambda: DOWNLOAD_PENDING_STATES,
                'DOWNLOAD_INTERMEDIATE_DIRNAME': lambda: DOWNLOAD_INTERMEDIATE_DIRNAME,
                'DOWNLOAD_RETRYABLE_ERROR_CODES': lambda: DOWNLOAD_RETRYABLE_ERROR_CODES,
                'DOWNLOAD_SUBTITLE_RETRYABLE_ERROR_CODES': lambda: DOWNLOAD_SUBTITLE_RETRYABLE_ERROR_CODES,
                'DOWNLOAD_RUNNING_STATES': lambda: DOWNLOAD_RUNNING_STATES,
                'DOWNLOAD_TERMINAL_STATES': lambda: DOWNLOAD_TERMINAL_STATES,
                'FFMPEG_PATH': lambda: FFMPEG_PATH,
                'ICON_PATH': lambda: ICON_PATH,
                'INSTALL_DIR': lambda: INSTALL_DIR,
                'INSTANCE_CONTROL_HOST': lambda: INSTANCE_CONTROL_HOST,
                'INSTANCE_CONTROL_PORT': lambda: INSTANCE_CONTROL_PORT,
                'LOG_PATH': lambda: LOG_PATH,
                'MAX_SITE_LOGIN_TEXT_BYTES': lambda: MAX_SITE_LOGIN_TEXT_BYTES,
                'MODULE_FILE': lambda: __file__,
                'PORT_FALLBACKS': lambda: PORT_FALLBACKS,
                'ReadinessProbe': lambda *args, **kwargs: ReadinessProbe(*args, **kwargs),
                'TaskbarProgress': TaskbarProgress,
                'build_reveal_command': lambda *args, **kwargs: build_reveal_command(*args, **kwargs),
                'spawn_detached': lambda *args, **kwargs: spawn_detached(*args, **kwargs),
                'summarize_taskbar_progress': lambda *args, **kwargs: summarize_taskbar_progress(*args, **kwargs),
                'build_settings_bundle': lambda *args, **kwargs: build_settings_bundle(*args, **kwargs),
                'read_settings_bundle': lambda *args, **kwargs: read_settings_bundle(*args, **kwargs),
                'describe_bundle_changes': lambda *args, **kwargs: describe_bundle_changes(*args, **kwargs),
                'SERVER_PORT': lambda: SERVER_PORT,
                'SetupWorker': lambda *args, **kwargs: SetupWorker(*args, **kwargs),
                'YTDLP_PATH': lambda: YTDLP_PATH,
                'WHISPER_MODEL_MIN_BYTES': lambda: WHISPER_MODEL_MIN_BYTES,
                'WHISPER_MODEL_PATH': lambda: whisper_model_file(chosen_whisper_model(config)),
                'WHISPER_MODELS': lambda: WHISPER_MODELS,
                'whisper_model_status': lambda *args, **kwargs: whisper_model_status(*args, **kwargs),
                'WHISPER_BIN_MIN_BYTES': lambda: WHISPER_BIN_MIN_BYTES,
                'WHISPER_BIN_PATH': lambda: WHISPER_BIN_PATH,
                '_build_wsgi_server': lambda *args, **kwargs: _build_wsgi_server(*args, **kwargs),
                '_ffmpeg_version_probe': lambda: _ffmpeg_version_probe,
                '_run_ytdlp_self_update': lambda *args, **kwargs: _run_ytdlp_self_update(*args, **kwargs),
                '_run_companion_self_update': lambda *args, **kwargs: _run_companion_self_update(*args, **kwargs),
                'check_companion_update': lambda *args, **kwargs: check_companion_update(*args, **kwargs),
                'companion_self_update_supported': lambda: companion_self_update_supported(),
                'APP_UPDATE_FIRST_CHECK_DELAY_SECONDS': lambda: APP_UPDATE_FIRST_CHECK_DELAY_SECONDS,
                'APP_UPDATE_CHECK_INTERVAL_SECONDS': lambda: APP_UPDATE_CHECK_INTERVAL_SECONDS,
                'APP_UPDATE_RETRY_SECONDS': lambda: APP_UPDATE_RETRY_SECONDS,
                'run_self_maintenance': lambda *args, **kwargs: run_self_maintenance(*args, **kwargs),
                'self_maintenance_supported': lambda: self_maintenance_supported(),
                'TOOL_MAINTENANCE_FIRST_DELAY_SECONDS': lambda: TOOL_MAINTENANCE_FIRST_DELAY_SECONDS,
                'TOOL_MAINTENANCE_INTERVAL_SECONDS': lambda: TOOL_MAINTENANCE_INTERVAL_SECONDS,
                'TOOL_MAINTENANCE_RETRY_SECONDS': lambda: TOOL_MAINTENANCE_RETRY_SECONDS,
                'build_diagnostics_bundle': lambda *args, **kwargs: build_diagnostics_bundle(*args, **kwargs),
                'check_download_disk_space': lambda *args, **kwargs: check_download_disk_space(*args, **kwargs),
                'clamp_int': lambda *args, **kwargs: clamp_int(*args, **kwargs),
                'create_api': lambda config_value, manager_value, history_value: create_api(
                    config_value,
                    manager_value,
                    history_value,
                    subscriptions=subscriptions,
                ),
                'get_ffmpeg_version': lambda *args, **kwargs: get_ffmpeg_version(*args, **kwargs),
                'get_recent_log_entries': lambda *args, **kwargs: get_recent_log_entries(*args, **kwargs),
                'get_ytdlp_version': lambda *args, **kwargs: get_ytdlp_version(*args, **kwargs),
                'SITE_LOGIN_BROWSERS': lambda: SITE_LOGIN_BROWSERS,
                'describe_browser_cookie_readiness': lambda *args, **kwargs: describe_browser_cookie_readiness(*args, **kwargs),
                'QUALITY_LADDER': lambda: QUALITY_LADDER,
                'DOWNLOAD_PIPELINE_STEPS': lambda: DOWNLOAD_PIPELINE_STEPS,
                'format_redacted_command_args': lambda *args, **kwargs: format_redacted_command_args(*args, **kwargs),
                'is_playlist_url': lambda *args, **kwargs: is_playlist_url(*args, **kwargs),
                'is_youtube_url': lambda *args, **kwargs: is_youtube_url(*args, **kwargs),
                'probed_video_heights': lambda *args, **kwargs: probed_video_heights(*args, **kwargs),
                'estimate_download_bytes': lambda *args, **kwargs: estimate_download_bytes(*args, **kwargs),
                'classify_download_failure': lambda *args, **kwargs: classify_download_failure(*args, **kwargs),
                'DOWNLOAD_FAILURE_RECOVERY': lambda: DOWNLOAD_FAILURE_RECOVERY,
                'SABR_LIMITED_NOTICE': lambda: SABR_LIMITED_NOTICE,
                'describe_sabr_voided_options': lambda *args, **kwargs: describe_sabr_voided_options(*args, **kwargs),
                'sabr_only_formats': lambda *args, **kwargs: sabr_only_formats(*args, **kwargs),
                'quality_choices_for_heights': lambda *args, **kwargs: quality_choices_for_heights(*args, **kwargs),
                'looks_like_media_link': lambda *args, **kwargs: looks_like_media_link(*args, **kwargs),
                'MANAGED_BINARY_ANTIVIRUS_ADVICE': lambda: MANAGED_BINARY_ANTIVIRUS_ADVICE,
                'managed_binary_state': lambda *args, **kwargs: managed_binary_state(*args, **kwargs),
                'managed_binary_usable': lambda *args, **kwargs: managed_binary_usable(*args, **kwargs),
                'probe_whisper_runtime': lambda *args, **kwargs: probe_whisper_runtime(*args, **kwargs),
                'whisper_runtime_is_current': lambda *args, **kwargs: whisper_runtime_is_current(*args, **kwargs),
                'release_install_lock_for': lambda *args, **kwargs: release_install_lock_for(*args, **kwargs),
                'request_power_action': lambda *args, **kwargs: request_power_action(*args, **kwargs),
                'evaluate_sabr_support': lambda *args, **kwargs: evaluate_sabr_support(*args, **kwargs),
                'maybe_auto_update_ytdlp': lambda *args, **kwargs: maybe_auto_update_ytdlp(*args, **kwargs),
                'allowed_output_roots': lambda *args, **kwargs: allowed_output_roots(*args, **kwargs),
                'normalize_output_dir': lambda *args, **kwargs: normalize_output_dir(*args, **kwargs),
                'parse_native_extension_ids': lambda *args, **kwargs: parse_native_extension_ids(*args, **kwargs),
                'save_chrome_extension_ids': lambda *args, **kwargs: save_chrome_extension_ids(*args, **kwargs),
                'extension_connections': lambda: EXTENSION_CONNECTIONS,
                'remove_browser_extension': lambda *args, **kwargs: remove_browser_extension(*args, **kwargs),
                'refresh_native_messaging_registration': lambda: refresh_native_messaging_registration(),
                'userscript_pairing': lambda: USERSCRIPT_PAIRING,
                'extension_pairing': lambda: EXTENSION_PAIRING,
                'normalize_sponsorblock_categories': lambda *args, **kwargs: normalize_sponsorblock_categories(*args, **kwargs),
                'normalize_download_section': lambda *args, **kwargs: normalize_download_section(*args, **kwargs),
                'detect_system_proxy': lambda: detect_system_proxy(),
                'redact_proxy_url': lambda *args, **kwargs: redact_proxy_url(*args, **kwargs),
                'set_first_party_network_policy': lambda *args, **kwargs: set_first_party_network_policy(*args, **kwargs),
                'normalize_output_name': lambda *args, **kwargs: normalize_output_name(*args, **kwargs),
                'normalize_output_template': lambda *args, **kwargs: normalize_output_template(*args, **kwargs),
                'output_template_preview': lambda *args, **kwargs: output_template_preview(*args, **kwargs),
                'normalize_playlist_date': lambda *args, **kwargs: normalize_playlist_date(*args, **kwargs),
                'normalize_impersonate_target': lambda *args, **kwargs: normalize_impersonate_target(*args, **kwargs),
                'probe_impersonate_targets': lambda *args, **kwargs: probe_impersonate_targets(*args, **kwargs),
                'resolve_native_source': lambda *args, **kwargs: resolve_native_source(
                    *args, fetch=first_party_native_fetch, **kwargs
                ),
                'probe_extractor_list': lambda *args, **kwargs: probe_extractor_list(*args, **kwargs),
                'probe_output_folder': lambda *args, **kwargs: probe_output_folder(*args, **kwargs),
                'group_playlist_selection': lambda *args, **kwargs: group_playlist_selection(*args, **kwargs),
                'send_to_recycle_bin': lambda *args, **kwargs: send_to_recycle_bin(*args, **kwargs),
                'subscription_archive_key': lambda *args, **kwargs: subscription_archive_key(*args, **kwargs),
                'MANAGED_BINARY_NAMES': lambda: MANAGED_BINARY_NAMES,
                'managed_binary_inventory': lambda *args, **kwargs: managed_binary_inventory(*args, **kwargs),
                'set_managed_binary_pin': lambda *args, **kwargs: set_managed_binary_pin(*args, **kwargs),
                'rollback_managed_binary': lambda *args, **kwargs: rollback_managed_binary(*args, **kwargs),
                'normalize_proxy': lambda *args, **kwargs: normalize_proxy(*args, **kwargs),
                'normalize_force_ip_version': lambda *args, **kwargs: normalize_force_ip_version(*args, **kwargs),
                'normalize_source_address': lambda *args, **kwargs: normalize_source_address(*args, **kwargs),
                'normalize_xff': lambda *args, **kwargs: normalize_xff(*args, **kwargs),
                'normalize_webhook_url': lambda *args, **kwargs: normalize_webhook_url(*args, **kwargs),
                'normalize_audio_language': lambda *args, **kwargs: normalize_audio_language(*args, **kwargs),
                'normalize_rate_limit': lambda *args, **kwargs: normalize_rate_limit(*args, **kwargs),
                'select_site_profile': lambda *args, **kwargs: select_site_profile(*args, **kwargs),
                'validate_site_profiles': lambda *args, **kwargs: validate_site_profiles(*args, **kwargs),
                'normalize_sponsorblock_categories': lambda *args, **kwargs: normalize_sponsorblock_categories(*args, **kwargs),
                'SPONSORBLOCK_CATEGORIES': lambda: SPONSORBLOCK_CATEGORIES,
                'normalize_sublangs': lambda *args, **kwargs: normalize_sublangs(*args, **kwargs),
                'normalize_subtitle_mode': lambda *args, **kwargs: normalize_subtitle_mode(*args, **kwargs),
                'normalize_subtitle_format': lambda *args, **kwargs: normalize_subtitle_format(*args, **kwargs),
                'normalize_url': lambda *args, **kwargs: normalize_url(*args, **kwargs),
                'quarantined_state_files': lambda *args, **kwargs: quarantined_state_files(*args, **kwargs),
                'lookup_history_url': lambda *args, **kwargs: lookup_history_url(*args, **kwargs),
                'history_url_index': lambda *args, **kwargs: history_url_index(*args, **kwargs),
                'history_url_key': lambda *args, **kwargs: history_url_key(*args, **kwargs),
                'query_history_entries': lambda *args, **kwargs: query_history_entries(*args, **kwargs),
                'reset_deno_runtime_cache': lambda *args, **kwargs: reset_deno_runtime_cache(*args, **kwargs),
                'restore_quarantined_file': lambda *args, **kwargs: restore_quarantined_file(*args, **kwargs),
                'reset_ffmpeg_capabilities_cache': lambda *args, **kwargs: reset_ffmpeg_capabilities_cache(*args, **kwargs),
                'subscription_manager': subscriptions,
                'write_persistent_log': lambda *args, **kwargs: write_persistent_log(*args, **kwargs),
                'apply_theme': lambda theme: apply_application_theme(theme),
            },
        )


# ══════════════════════════════════════════════════════════════
# SINGLE INSTANCE GUARD
# ══════════════════════════════════════════════════════════════
INSTANCE_ALREADY_RUNNING = object()


# Windows uses this string to decide which taskbar button a window belongs to
# and which application a toast is attributed to. The documented shape is
# CompanyName.ProductName[.SubProduct][.VersionInformation], deliberately
# without a version: it must stay stable across releases or an upgrade
# orphans the user's pinned shortcut.
APP_USER_MODEL_ID = "SysAdminDoc.AstraDownloader"


def set_app_user_model_id(app_id=APP_USER_MODEL_ID):
    """Claim an explicit taskbar identity. Returns whether Windows took it.

    An unpackaged executable that never calls this gets an identity derived
    from its path, so a pinned shortcut and the running process disagree and
    the taskbar shows two buttons for one app.
    """
    try:
        import ctypes
        result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            str(app_id)
        )
    except Exception as error:
        # reason: a non-Windows host or a shell32 without the export leaves
        # the process on the default identity, which is cosmetic, not fatal
        write_persistent_log(f"Could not set the taskbar identity: {error}")
        return False
    # S_OK is 0; anything else is an HRESULT failure worth recording but not
    # worth refusing to start over.
    if result != 0:
        write_persistent_log(
            f"Windows refused the taskbar identity (HRESULT {result:#010x})"
        )
        return False
    return True


# Aggregate taskbar progress states, in ITaskbarList3::SetProgressState's
# own vocabulary. Named here so the pure decision — what the queue as a whole
# is doing — can be tested without a window handle or a COM apartment.
TASKBAR_PROGRESS_NONE = 0x0
TASKBAR_PROGRESS_INDETERMINATE = 0x1
TASKBAR_PROGRESS_NORMAL = 0x2
TASKBAR_PROGRESS_ERROR = 0x4
TASKBAR_PROGRESS_PAUSED = 0x8


def summarize_taskbar_progress(downloads, running_states, terminal_states):
    """Reduce the queue to one (state, completed, total) the taskbar can show.

    Windows gives a single button one bar, so several downloads have to become
    one number. Percent-of-all-work is the honest reduction: five downloads at
    20% reads as 20%, not as "one of five finished". Sizes are unknown until a
    transfer starts, so each job counts as one unit of work and contributes
    its own percentage.
    """
    active = [
        download for download in downloads
        if getattr(download, 'status', '') in running_states
    ]
    if not active:
        # Nothing is running: leave the button alone rather than showing an
        # empty bar over an idle app.
        return (TASKBAR_PROGRESS_NONE, 0, 0)
    # A download that already failed is deliberately not reflected here: the
    # error state would colour the button red for work that is still running
    # fine, and the failure is already reported on its own card.
    total = len(active) * 100
    completed = 0
    for download in active:
        try:
            progress = float(getattr(download, 'progress', 0) or 0)
        except (TypeError, ValueError):
            progress = 0.0
        completed += max(0.0, min(100.0, progress))
    # Before the first progress line lands there is nothing to show but the
    # fact that work is happening, which is what indeterminate means.
    if completed <= 0:
        return (TASKBAR_PROGRESS_INDETERMINATE, 0, total)
    return (TASKBAR_PROGRESS_NORMAL, int(completed), total)


class TaskbarProgress:
    """ITaskbarList3 progress on the main window's taskbar button.

    Qt 6 dropped QtWinExtras, which is where QWinTaskbarButton lived, so this
    talks to the COM interface directly. Every entry point is guarded: the
    taskbar is a nicety, and an app that refuses to run because a shell
    interface was unavailable would be a worse bug than a missing bar.
    """

    CLSID_TASKBAR_LIST = "{56FDF344-FD6D-11d0-958A-006097C9A090}"
    IID_TASKBAR_LIST3 = "{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}"
    # ITaskbarList3 vtable slots. IUnknown takes 0-2, ITaskbarList 3-6,
    # ITaskbarList2 7, and ITaskbarList3's own methods start at 8.
    VTBL_HRINIT = 3
    VTBL_SET_PROGRESS_VALUE = 9
    VTBL_SET_PROGRESS_STATE = 10

    def __init__(self, logger=None):
        self._logger = logger or write_persistent_log
        self._taskbar = None
        self._unavailable = False
        self._last = None

    def _interface(self):
        if self._taskbar is not None or self._unavailable:
            return self._taskbar
        try:
            import ctypes

            ole32 = ctypes.oledll.ole32
            ole32.CoInitializeEx(None, 0x2)  # COINIT_APARTMENTTHREADED
            clsid = _guid_from_string(self.CLSID_TASKBAR_LIST)
            iid = _guid_from_string(self.IID_TASKBAR_LIST3)
            pointer = ctypes.c_void_p()
            ole32.CoCreateInstance(
                ctypes.byref(clsid), None, 1,  # CLSCTX_INPROC_SERVER
                ctypes.byref(iid), ctypes.byref(pointer),
            )
            self._taskbar = pointer
            self._call(self.VTBL_HRINIT)
        except Exception as error:
            self._unavailable = True
            self._taskbar = None
            self._logger(f"Taskbar progress is unavailable: {error}")
        return self._taskbar

    def _call(self, slot, *argtypes_and_args):
        import ctypes

        pointer = self._taskbar
        if not pointer:
            return None
        vtable = ctypes.cast(
            pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
        )[0]
        argtypes = [item for item in argtypes_and_args if isinstance(item, type)]
        args = [item for item in argtypes_and_args if not isinstance(item, type)]
        prototype = ctypes.WINFUNCTYPE(
            ctypes.HRESULT, ctypes.c_void_p, *argtypes
        )
        return prototype(vtable[slot])(pointer, *args)

    def apply(self, window_id, state, completed, total):
        """Push one (state, completed, total) onto the taskbar button."""
        import ctypes

        if not window_id:
            return False
        current = (int(window_id), state, completed, total)
        if current == self._last:
            # The UI tick runs twice a second; the shell does not need to
            # hear the same number again.
            return True
        if self._interface() is None:
            return False
        try:
            handle = ctypes.c_void_p(int(window_id))
            self._call(
                self.VTBL_SET_PROGRESS_STATE,
                ctypes.c_void_p, ctypes.c_int, handle, state,
            )
            if state == TASKBAR_PROGRESS_NORMAL:
                self._call(
                    self.VTBL_SET_PROGRESS_VALUE,
                    ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_ulonglong,
                    handle, max(0, int(completed)), max(1, int(total)),
                )
        except Exception as error:
            self._unavailable = True
            self._logger(f"Taskbar progress update failed: {error}")
            return False
        self._last = current
        return True


_GUID_TYPE = None


def _guid_type():
    """The one GUID structure this process uses.

    It used to be declared inside `_guid_from_string`, so every call returned
    an instance of a *different* class. That is invisible until one GUID is
    embedded in another structure — ctypes then refuses the assignment with
    "incompatible types, GUID instance instead of GUID instance", which reads
    like a ctypes bug and is not one. Built lazily because `ctypes.wintypes`
    does not import off Windows and this module has to.
    """
    global _GUID_TYPE
    if _GUID_TYPE is None:
        import ctypes
        from ctypes import wintypes

        class GUID(ctypes.Structure):
            _fields_ = [
                ("Data1", wintypes.DWORD),
                ("Data2", wintypes.WORD),
                ("Data3", wintypes.WORD),
                ("Data4", ctypes.c_ubyte * 8),
            ]

        _GUID_TYPE = GUID
    return _GUID_TYPE


def _guid_from_string(text):
    import ctypes

    guid = _guid_type()()
    ctypes.oledll.ole32.CLSIDFromString(str(text), ctypes.byref(guid))
    return guid


# ── Windows shell integrations ────────────────────────────────────────────
# All three below are courtesies. Every one of them is guarded, because a
# downloader that will not start because a shell interface was unavailable
# would be a worse bug than a missing jump list.

# SHFileOperationW, which is the only delete Windows will put in the Recycle
# Bin. IFileOperation is its modern replacement and needs a COM apartment and
# five interfaces to do the same job; this one is a struct and a call.
FO_DELETE = 0x0003
FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400
# FOF_ALLOWUNDO is a request, not a guarantee: a file larger than the drive's
# Recycle Bin quota, or one on a network or removable volume, is deleted
# outright and the call still returns 0. WANTNUKEWARNING is the only signal
# Windows offers, and it is the one case where a prompt is right — the
# alternative is destroying the file while reporting it recoverable.
FOF_WANTNUKEWARNING = 0x4000


def send_to_recycle_bin(path):
    """Delete one file recoverably. Returns (ok, reason).

    A queue entry the user deletes is a file they may want back — a mistyped
    quality, the wrong item of a playlist — and `os.remove` gives them no
    route to it. The flags suppress every dialog: the confirmation belongs to
    the app, not to a shell popup behind its window.
    """
    text = str(path or '').strip()
    if not text:
        # Path('') is Path('.'), which is a directory that exists, so the
        # emptiness has to be caught before it becomes a path at all.
        return False, 'no-path'
    target = Path(text)
    try:
        if target.is_symlink():
            # `resolve()` would hand the shell the target and leave the link
            # dangling; `is_file()` follows it, so this has to be checked
            # first or a link is silently recycled as its destination.
            return False, 'symlink'
        if not target.is_file():
            return False, 'not-a-file'
        target = target.absolute()
    except OSError as error:
        # reason: an unreachable drive cannot be recycled and is not an app failure
        return False, f'unreadable: {error}'
    try:
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [
                ("hwnd", wintypes.HWND),
                ("wFunc", wintypes.UINT),
                ("pFrom", wintypes.LPCWSTR),
                ("pTo", wintypes.LPCWSTR),
                ("fFlags", ctypes.c_ushort),
                ("fAnyOperationsAborted", wintypes.BOOL),
                ("hNameMappings", ctypes.c_void_p),
                ("lpszProgressTitle", wintypes.LPCWSTR),
            ]

        # pFrom is a double-null-terminated list, not a string. One trailing
        # NUL ends the name and the second ends the list; without it the API
        # reads past the buffer for a name nobody supplied.
        operation = SHFILEOPSTRUCTW(
            None, FO_DELETE, str(target) + '\0\0', None,
            FOF_ALLOWUNDO | FOF_NOCONFIRMATION | FOF_SILENT | FOF_NOERRORUI
            | FOF_WANTNUKEWARNING,
            False, None, None,
        )
        result = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(operation))
    except Exception as error:  # noqa: BLE001
        write_persistent_log(f'Recycle Bin delete failed for a queue item: {error}')
        return False, str(error)
    if result != 0:
        write_persistent_log(
            f'Windows refused a Recycle Bin delete (code {result})'
        )
        return False, f'shell-error-{result}'
    if operation.fAnyOperationsAborted:
        return False, 'aborted'
    return True, ''


# RESTART_NO_CRASH | RESTART_NO_HANG | RESTART_NO_PATCH: Windows should
# relaunch this process after an update reboot, and not after a crash or a
# hang — a downloader that revives itself after crashing hides the crash.
RESTART_NO_CRASH = 1
RESTART_NO_HANG = 2
RESTART_NO_PATCH = 4
RESTART_MAX_COMMAND_LINE = 1024


def build_restart_command_line(args, *, max_length=RESTART_MAX_COMMAND_LINE):
    """Return the argument string Windows should relaunch this app with.

    RegisterApplicationRestart takes arguments only — Windows supplies the
    executable — and rejects anything at or over 1024 characters. Arguments
    that would not fit are dropped rather than truncated, because half an
    argument is a different request from the one that was registered.
    """
    parts = []
    for arg in args or ():
        text = str(arg).strip()
        if not text:
            continue
        candidate = parts + [text]
        if len(command_line(candidate)) >= max_length:
            break
        parts = candidate
    return command_line(parts)


def register_application_restart(args=('--start-server',)):
    """Ask Windows to relaunch this app after it reboots for an update.

    Without this, a Windows Update reboot ends a running queue silently: the
    process is gone and nothing brings it back until the user notices.
    """
    command = build_restart_command_line(args)
    try:
        import ctypes

        result = ctypes.windll.kernel32.RegisterApplicationRestart(
            ctypes.c_wchar_p(command or None),
            RESTART_NO_CRASH | RESTART_NO_HANG | RESTART_NO_PATCH,
        )
    except Exception as error:  # noqa: BLE001
        # reason: a host without the export simply does not restart the app
        write_persistent_log(f'Could not register for restart: {error}')
        return False
    if result != 0:
        write_persistent_log(
            f'Windows refused the restart registration (HRESULT {result:#010x})'
        )
        return False
    return True


# Jump-list tasks. Context-free by definition: Windows shows them whether or
# not the app is running, so each one has to make sense as a cold start.
JUMP_LIST_TASK_PASTE = '--paste-download'
JUMP_LIST_TASK_DOWNLOADS = '--open-downloads'


def jump_list_tasks():
    """The Tasks a right-click on the taskbar button offers."""
    return (
        {
            'title': 'Paste and download',
            'arguments': JUMP_LIST_TASK_PASTE,
            'description': 'Open Astra Downloader with the clipboard link ready.',
        },
        {
            'title': 'Open downloads folder',
            'arguments': JUMP_LIST_TASK_DOWNLOADS,
            'description': 'Show the folder downloads are saved to.',
        },
    )


def jump_list_command_from_argv(argv=None):
    """Which jump-list task this launch was started by, if any."""
    args = sys.argv[1:] if argv is None else list(argv)
    for arg in args:
        value = str(arg).strip().lower()
        if value == JUMP_LIST_TASK_PASTE:
            return 'paste'
        if value == JUMP_LIST_TASK_DOWNLOADS:
            return 'downloads'
    return ''


class JumpList:
    """ICustomDestinationList Tasks for the taskbar button.

    Windows matches a jump list to a shortcut by AppUserModelID, which is why
    `set_app_user_model_id` and the Start-menu shortcut both have to name the
    same string. Publishing without that match is not an error — the list is
    simply never shown — so this fails quiet and logs.
    """

    CLSID_DESTINATION_LIST = "{77F10CF0-3DB5-4966-B520-B7C54FD35ED6}"
    IID_CUSTOM_DESTINATION_LIST = "{6332DEBF-87B5-4670-90C0-5E57B408A49E}"
    CLSID_OBJECT_COLLECTION = "{2D3468C1-36A7-43B6-AC24-D3F02FD9607A}"
    IID_OBJECT_ARRAY = "{92CA9DCD-5622-4BBA-A805-5E9F541BD8C9}"
    IID_OBJECT_COLLECTION = "{5632B1A4-E38A-400A-928A-D4CD63230295}"
    CLSID_SHELL_LINK = "{00021401-0000-0000-C000-000000000046}"
    IID_SHELL_LINK_W = "{000214F9-0000-0000-C000-000000000046}"
    IID_PROPERTY_STORE = "{886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99}"
    # System.Title. A task with no title renders as a blank row.
    PKEY_TITLE_FMTID = "{F29F85E0-4FF9-1068-AB91-08002B27B3D9}"
    PKEY_TITLE_PID = 2

    # ICustomDestinationList: IUnknown 0-2, then SetAppID 3, BeginList 4,
    # AppendCategory 5, AppendKnownCategory 6, AddUserTasks 7, CommitList 8,
    # ... AbortList 11.
    VTBL_SET_APP_ID = 3
    VTBL_BEGIN_LIST = 4
    VTBL_ADD_USER_TASKS = 7
    VTBL_COMMIT_LIST = 8
    VTBL_ABORT_LIST = 11
    # IObjectCollection: IObjectArray takes 3-4, then AddObject 5.
    VTBL_ADD_OBJECT = 5
    # IShellLinkW: SetPath 20, SetArguments 11, SetDescription 7,
    # SetIconLocation 17.
    VTBL_SET_DESCRIPTION = 7
    VTBL_SET_ARGUMENTS = 11
    VTBL_SET_ICON_LOCATION = 17
    VTBL_SET_PATH = 20
    # IPropertyStore: IUnknown 0-2, GetCount 3, GetAt 4, GetValue 5,
    # SetValue 6, Commit 7.
    VTBL_SET_VALUE = 6
    VTBL_COMMIT = 7
    VTBL_RELEASE = 2

    def __init__(self, logger=None):
        self._logger = logger or write_persistent_log

    @staticmethod
    def _call(pointer, slot, argtypes, *args):
        import ctypes

        vtable = ctypes.cast(
            pointer, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
        )[0]
        prototype = ctypes.WINFUNCTYPE(
            ctypes.HRESULT, ctypes.c_void_p, *argtypes
        )
        return prototype(vtable[slot])(pointer, *args)

    def _create(self, clsid, iid):
        import ctypes

        pointer = ctypes.c_void_p()
        ctypes.oledll.ole32.CoCreateInstance(
            ctypes.byref(_guid_from_string(clsid)), None, 1,
            ctypes.byref(_guid_from_string(iid)), ctypes.byref(pointer),
        )
        return pointer

    def _release(self, pointer):
        if pointer:
            try:
                self._call(pointer, self.VTBL_RELEASE, [])
            except Exception:
                # reason: a failed release leaks one interface for the process lifetime
                pass

    def _task_link(self, executable, task, icon_path=''):
        import ctypes
        from ctypes import wintypes

        link = self._create(self.CLSID_SHELL_LINK, self.IID_SHELL_LINK_W)
        self._call(link, self.VTBL_SET_PATH, [wintypes.LPCWSTR], str(executable))
        self._call(link, self.VTBL_SET_ARGUMENTS, [wintypes.LPCWSTR],
                   str(task.get('arguments', '')))
        self._call(link, self.VTBL_SET_DESCRIPTION, [wintypes.LPCWSTR],
                   str(task.get('description', '')))
        if icon_path:
            self._call(link, self.VTBL_SET_ICON_LOCATION,
                       [wintypes.LPCWSTR, ctypes.c_int], str(icon_path), 0)
        # The visible row text is System.Title on the link's property store,
        # not SetDescription — that is the hover tooltip.
        store = ctypes.c_void_p()
        self._call(link, 0, [ctypes.c_void_p, ctypes.c_void_p],
                   ctypes.byref(_guid_from_string(self.IID_PROPERTY_STORE)),
                   ctypes.byref(store))
        try:
            self._call(store, self.VTBL_SET_VALUE,
                       [ctypes.c_void_p, ctypes.c_void_p],
                       ctypes.byref(_property_key(self.PKEY_TITLE_FMTID,
                                                  self.PKEY_TITLE_PID)),
                       ctypes.byref(_propvariant_from_string(
                           str(task.get('title', '')))))
            self._call(store, self.VTBL_COMMIT, [])
        finally:
            self._release(store)
        return link

    def publish(self, executable, tasks=None, app_id=APP_USER_MODEL_ID,
                icon_path=''):
        """Replace the Tasks category. Returns whether Windows accepted it."""
        import ctypes
        from ctypes import wintypes

        tasks = list(tasks if tasks is not None else jump_list_tasks())
        if not executable or not tasks:
            return False
        destinations = None
        collection = None
        links = []
        try:
            ctypes.oledll.ole32.CoInitializeEx(None, 0x2)
            destinations = self._create(self.CLSID_DESTINATION_LIST,
                                        self.IID_CUSTOM_DESTINATION_LIST)
            self._call(destinations, self.VTBL_SET_APP_ID,
                       [wintypes.LPCWSTR], str(app_id))
            slots = ctypes.c_uint()
            removed = ctypes.c_void_p()
            self._call(destinations, self.VTBL_BEGIN_LIST,
                       [ctypes.POINTER(ctypes.c_uint), ctypes.c_void_p,
                        ctypes.c_void_p],
                       ctypes.byref(slots),
                       ctypes.byref(_guid_from_string(self.IID_OBJECT_ARRAY)),
                       ctypes.byref(removed))
            self._release(removed)
            collection = self._create(self.CLSID_OBJECT_COLLECTION,
                                      self.IID_OBJECT_COLLECTION)
            for task in tasks:
                link = self._task_link(executable, task, icon_path)
                links.append(link)
                self._call(collection, self.VTBL_ADD_OBJECT,
                           [ctypes.c_void_p], link)
            self._call(destinations, self.VTBL_ADD_USER_TASKS,
                       [ctypes.c_void_p], collection)
            self._call(destinations, self.VTBL_COMMIT_LIST, [])
        except Exception as error:  # noqa: BLE001
            self._logger(f'Jump list is unavailable: {error}')
            if destinations is not None:
                try:
                    self._call(destinations, self.VTBL_ABORT_LIST, [])
                except Exception:
                    # reason: an aborted list Windows never began needs no cleanup
                    pass
            return False
        finally:
            for link in links:
                self._release(link)
            self._release(collection)
            self._release(destinations)
        return True


def _property_key(fmtid, pid):
    import ctypes
    from ctypes import wintypes

    class PROPERTYKEY(ctypes.Structure):
        _fields_ = [("fmtid", _guid_type()), ("pid", wintypes.DWORD)]

    return PROPERTYKEY(_guid_from_string(fmtid), pid)


def _propvariant_from_string(text):
    import ctypes

    class PROPVARIANT(ctypes.Structure):
        _fields_ = [
            ("vt", ctypes.c_ushort),
            ("wReserved1", ctypes.c_ushort),
            ("wReserved2", ctypes.c_ushort),
            ("wReserved3", ctypes.c_ushort),
            ("pwszVal", ctypes.c_wchar_p),
            ("padding", ctypes.c_void_p * 2),
        ]

    variant = PROPVARIANT()
    variant.vt = 31  # VT_LPWSTR
    variant.pwszVal = str(text)
    return variant


# System.AppUserModel.ID. Windows will not show a jump list unless the
# shortcut the user launched from carries the same identity the process
# claims, and WScript.Shell — which writes every .lnk here — cannot set a
# property-store value at all.
PKEY_APP_USER_MODEL_ID_FMTID = "{9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3}"
PKEY_APP_USER_MODEL_ID_PID = 5
# IPersistFile: IUnknown 0-2, GetClassID 3, IsDirty 4, Load 5, Save 6.
IID_PERSIST_FILE = "{0000010B-0000-0000-C000-000000000046}"
VTBL_PERSIST_LOAD = 5
VTBL_PERSIST_SAVE = 6
# STGM_READWRITE. Loading with the default STGM_READ makes the later Save
# fail with a bare Access Denied that names neither the file nor the mode.
STGM_READWRITE = 0x00000002


def stamp_shortcut_app_user_model_id(lnk_path, app_id=APP_USER_MODEL_ID):
    """Write the AppUserModelID onto an existing .lnk. Returns whether it took."""
    import ctypes
    from ctypes import wintypes

    path = Path(lnk_path)
    if not path.is_file():
        return False
    jump = JumpList()
    link = None
    persist = ctypes.c_void_p()
    store = ctypes.c_void_p()
    try:
        ctypes.oledll.ole32.CoInitializeEx(None, 0x2)
        link = jump._create(JumpList.CLSID_SHELL_LINK, JumpList.IID_SHELL_LINK_W)
        jump._call(link, 0, [ctypes.c_void_p, ctypes.c_void_p],
                   ctypes.byref(_guid_from_string(IID_PERSIST_FILE)),
                   ctypes.byref(persist))
        jump._call(persist, VTBL_PERSIST_LOAD,
                   [wintypes.LPCWSTR, wintypes.DWORD], str(path),
                   STGM_READWRITE)
        jump._call(link, 0, [ctypes.c_void_p, ctypes.c_void_p],
                   ctypes.byref(_guid_from_string(JumpList.IID_PROPERTY_STORE)),
                   ctypes.byref(store))
        jump._call(store, JumpList.VTBL_SET_VALUE,
                   [ctypes.c_void_p, ctypes.c_void_p],
                   ctypes.byref(_property_key(PKEY_APP_USER_MODEL_ID_FMTID,
                                              PKEY_APP_USER_MODEL_ID_PID)),
                   ctypes.byref(_propvariant_from_string(str(app_id))))
        jump._call(store, JumpList.VTBL_COMMIT, [])
        jump._call(persist, VTBL_PERSIST_SAVE,
                   [wintypes.LPCWSTR, wintypes.BOOL], str(path), True)
    except Exception as error:  # noqa: BLE001
        write_persistent_log(
            f'Could not stamp the taskbar identity onto {path.name}: {error}'
        )
        return False
    finally:
        jump._release(store)
        jump._release(persist)
        jump._release(link)
    return True


def spawn_detached(command):
    """Start a shell helper and stop caring about it.

    Explorer is not a subprocess this app supervises: it outlives the window
    that opened it, and waiting on it or holding its pipes would tie a UI
    click to a process the user now owns.
    """
    # `command` is a command line string for the shell helpers that need
    # exact quoting (see build_reveal_command) and a list otherwise.
    return subprocess.Popen(
        command if isinstance(command, str) else list(command),
        creationflags=CREATE_NEW_PROCESS_GROUP,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def build_reveal_command(file_path):
    r"""Return the command LINE that opens Explorer with `file_path` selected.

    `os.startfile` on the parent directory opens the folder but selects
    nothing, so a user with a full Downloads folder still has to hunt for the
    file that just finished.

    This returns a string, not an argv list, and that is the whole point.
    Explorer wants `/select,` and the path in one token with the quotes
    around the PATH only. Building it as a list and letting Python quote it
    produces `"/select,C:\dir\My File.mp4"` — one quoted argument — and
    Explorer silently ignores it and opens the user's Documents folder
    instead. Measured against the real shell: the list form opened
    "Documents - File Explorer" for a path containing a space.
    """
    if not file_path:
        return None
    try:
        target = Path(file_path)
        if not target.is_file():
            return None
        resolved = target.resolve()
    except (OSError, ValueError):
        return None
    if '"' in str(resolved):
        # A quote in the path would break out of the quoting below. Nothing
        # on Windows can create such a name, but the reveal is a nicety and
        # refusing it is cheaper than reasoning about the escape.
        return None
    return f'explorer.exe /select,"{resolved}"' 


def check_single_instance(startup_command=''):
    """Prevent multiple GUI instances without relying on a TCP port."""
    if sys.platform == 'win32':
        try:
            import ctypes
            from ctypes import wintypes
            kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
            kernel32.CreateMutexW.restype = wintypes.HANDLE
            kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
            mutex_name = (
                "Local\\AstraDownloader.SingleInstance."
                + instance_namespace_for_root()
            )
            handle = kernel32.CreateMutexW(None, False, mutex_name)
            if not handle:
                error = ctypes.get_last_error()
                raise OSError(error, f"single-instance mutex creation failed ({error})")
            if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
                kernel32.CloseHandle(handle)
                send_instance_command(startup_command or 'show')
                return INSTANCE_ALREADY_RUNNING
            return handle
        except Exception as e:
            write_persistent_log(f"Mutex single-instance guard unavailable: {e}")
            raise

    # Cross-platform fallback for source runs outside Windows.
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.bind(('127.0.0.1', INSTANCE_LOCK_PORT))
        s.listen(1)
        return s  # Keep alive
    except OSError as exc:
        try:
            s.close()
        except Exception:
            # reason: a failed bind may leave no closable socket to release
            pass
        if send_instance_command(startup_command or 'show', attempts=1):
            return INSTANCE_ALREADY_RUNNING
        raise OSError(f"single-instance lock is occupied and the existing app did not respond: {exc}") from exc

# ══════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════
# ──────────────────────────────────────────────────────────────────────────
# Native-messaging token bootstrap (browser-pinned channel)
#
# Native messaging is the primary token bootstrap path: the host manifest's
# allowed_origins pins exactly which extension IDs may launch this process, and
# the browser delivers the message over a private stdio pipe no other process
# can read. The old HTTP /health echo remains behind an explicit compatibility
# switch plus extension-origin allowlist for older local installs.
#
# These functions are the testable core of that design.
# ──────────────────────────────────────────────────────────────────────────

NATIVE_HOST_NAME = "com.astra.deck.downloader"
NATIVE_MESSAGE_MAX_BYTES = 1024 * 1024  # Chrome caps host->browser at 1 MB


def read_native_message(stream):
    """Read one Chrome native message: 4-byte little-endian length + UTF-8 JSON.

    Returns the decoded object, or None at clean EOF (browser closed the pipe).
    """
    raw_len = stream.read(4)
    if not raw_len or len(raw_len) < 4:
        return None
    msg_len = struct.unpack('<I', raw_len)[0]
    if msg_len <= 0 or msg_len > NATIVE_MESSAGE_MAX_BYTES:
        raise ValueError("native message length out of range: %d" % msg_len)
    body = stream.read(msg_len)
    if len(body) < msg_len:
        raise ValueError("truncated native message")
    return json.loads(body.decode('utf-8'))


def write_native_message(stream, obj):
    """Write one Chrome native message (4-byte LE length prefix + UTF-8 JSON)."""
    body = json.dumps(obj, separators=(',', ':')).encode('utf-8')
    stream.write(struct.pack('<I', len(body)))
    stream.write(body)
    stream.flush()


ENDPOINT_CHALLENGE_PATTERN = re.compile(r"^[a-f0-9]{32}$")


def compute_endpoint_proof(token, challenge):
    """Answer an Astra Deck endpoint challenge, or None when it is unusable.

    Astra Deck sends one random challenge over the native channel and the same
    challenge to the HTTP endpoint, then requires identical answers before it
    will attach any YouTube cookie to a download. Only a program holding the
    session token can produce both, so a process that merely squatted a
    companion port and answered /health cannot collect cookies.

    HMAC keyed by the session token: the answer proves possession without ever
    putting the token on the wire, so /identity stays safe to serve unauthed.
    """
    if not token or not isinstance(challenge, str):
        return None
    if not ENDPOINT_CHALLENGE_PATTERN.match(challenge):
        return None
    return hmac.new(
        str(token).encode("utf-8"),
        challenge.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def handle_native_bootstrap_request(request, token):
    """Pure handler for a parsed bootstrap request. No I/O — easy to unit test."""
    if not isinstance(request, dict):
        return {"ok": False, "error": "invalid request"}
    req_type = request.get("type")
    if req_type == "ping":
        return {"ok": True, "service": SERVICE_ID, "api": SERVICE_API_VERSION}
    if req_type == "get-token":
        if not token:
            return {"ok": False, "error": "no token configured"}
        response = {
            "ok": True,
            "service": SERVICE_ID,
            "api": SERVICE_API_VERSION,
            "token": token,
        }
        # Only answered when Astra Deck asks (cookie handoff). A plain token
        # request carries no challenge and gets no proof field.
        proof = compute_endpoint_proof(token, request.get("challenge"))
        if proof:
            response["challengeProof"] = proof
        return response
    return {"ok": False, "error": "unsupported request type"}


def run_native_messaging_host(token, stdin=None, stdout=None):
    """Serve bootstrap requests over stdio until the browser closes the pipe."""
    stdin = stdin if stdin is not None else getattr(sys.stdin, 'buffer', sys.stdin)
    stdout = stdout if stdout is not None else getattr(sys.stdout, 'buffer', sys.stdout)
    while True:
        request = read_native_message(stdin)
        if request is None:
            return
        write_native_message(stdout, handle_native_bootstrap_request(request, token))


def argv_requests_native_host(argv):
    """True when the browser launched us as a native-messaging host.

    Chrome passes the calling extension's origin as a positional argv
    (chrome-extension://<id>/). Firefox instead passes the registered host
    manifest path followed by the configured Gecko extension ID. The Firefox
    form is accepted only for the exact manifest we registered and only when
    that manifest explicitly allows the supplied ID, so an arbitrary path or
    normal application argument cannot enter the stdio-only path. Source
    installs also pass ``--native-host`` from the cmd wrapper.
    """
    args = list(argv or [])
    if any(
        isinstance(a, str) and str(a).strip().lower() in {"--native-host", "-native-host"}
        for a in args
    ):
        return True
    if any(
        isinstance(a, str) and (a.startswith("chrome-extension://") or a.startswith("moz-extension://"))
        for a in args
    ):
        return True

    if len(args) < 2 or not isinstance(args[0], str) or not isinstance(args[1], str):
        return False
    manifest_path = Path(args[0])
    extension_id = args[1].strip()
    expected_path = Path(NATIVE_HOST_DIR) / f"{NATIVE_HOST_NAME}.firefox.json"
    if not extension_id or manifest_path.suffix.lower() != ".json" or manifest_path.name != expected_path.name:
        return False
    try:
        if manifest_path.resolve(strict=True) != expected_path.resolve(strict=True):
            return False
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError, RuntimeError):
        return False
    allowed_extensions = manifest.get("allowed_extensions") if isinstance(manifest, dict) else None
    return (
        isinstance(manifest, dict)
        and manifest.get("name") == NATIVE_HOST_NAME
        and manifest.get("type") == "stdio"
        and isinstance(allowed_extensions, list)
        and extension_id in allowed_extensions
    )


def build_native_host_manifest(exe_path, extension_ids, browser="chrome"):
    """Build a browser native-messaging host manifest.

    Chrome uses `allowed_origins` with chrome-extension:// IDs. Firefox uses
    `allowed_extensions` with Gecko IDs. Both are the browser-pinned security
    boundary HTTP /health lacks.
    """
    browser = str(browser or 'chrome').strip().lower()
    ids = parse_native_extension_ids(extension_ids, browser=browser)
    manifest = {
        "name": NATIVE_HOST_NAME,
        "description": "Astra Downloader token bootstrap",
        "path": str(exe_path),
        "type": "stdio",
    }
    if browser == "firefox":
        manifest["allowed_extensions"] = ids
    else:
        manifest["allowed_origins"] = ["chrome-extension://%s/" % eid for eid in ids]
    return manifest


def companion_probe_exit_code(argv):
    """Return a non-GUI probe exit code, or None for a normal application run."""
    args = list(argv or [])
    if '--version' in args:
        return 0
    if '--update-health-check' not in args:
        return None
    index = args.index('--update-health-check')
    expected = args[index + 1].strip() if index + 1 < len(args) else ''
    if not expected or not re.fullmatch(r'\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?', expected):
        return 2
    return 0 if hmac.compare_digest(expected, APP_VERSION) else 3


def _write_windows_standard_output(text):
    """Write text through the inherited Windows stdout handle."""
    if sys.platform != 'win32':
        return False
    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel32.GetStdHandle.argtypes = [wintypes.DWORD]
        kernel32.GetStdHandle.restype = wintypes.HANDLE
        kernel32.GetFileType.argtypes = [wintypes.HANDLE]
        kernel32.GetFileType.restype = wintypes.DWORD
        kernel32.WriteConsoleW.argtypes = [
            wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
        ]
        kernel32.WriteConsoleW.restype = wintypes.BOOL
        kernel32.WriteFile.argtypes = [
            wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
        ]
        kernel32.WriteFile.restype = wintypes.BOOL

        handle = kernel32.GetStdHandle(wintypes.DWORD(-11 & 0xFFFFFFFF))
        invalid_handle = ctypes.c_void_p(-1).value
        if handle in (None, 0, invalid_handle):
            return False

        if kernel32.GetFileType(handle) == 2:  # FILE_TYPE_CHAR
            written = wintypes.DWORD()
            return bool(kernel32.WriteConsoleW(
                handle, text, len(text), ctypes.byref(written), None,
            )) and written.value == len(text)

        payload = text.encode('utf-8')
        buffer = ctypes.create_string_buffer(payload)
        written = wintypes.DWORD()
        return bool(kernel32.WriteFile(
            handle, buffer, len(payload), ctypes.byref(written), None,
        )) and written.value == len(payload)
    except (AttributeError, OSError, TypeError, ValueError):
        # reason: a windowed process may have no inherited stdout handle
        return False


def write_cli_output(text):
    """Write CLI text without crashing a windowed PyInstaller build."""
    text = str(text)
    output = getattr(sys, 'stdout', None)
    if output is not None:
        try:
            output.write(text)
            output.flush()
            return True
        except (AttributeError, OSError, UnicodeError, ValueError):
            # reason: --windowed can expose a stream backed by an invalid fd
            pass
    return _write_windows_standard_output(text)


def companion_install_exit_code(argv=None):
    """Install a frozen copy and integrations without opening the GUI."""
    args = list(sys.argv[1:] if argv is None else argv)
    if "--install" not in args:
        return None
    if "--portable" in args or is_portable_mode():
        write_persistent_log("The --install and --portable modes cannot be combined.")
        return 2
    if not is_frozen_app():
        write_persistent_log("The silent install path requires the packaged executable.")
        return 2
    if is_onedir_build():
        write_persistent_log(
            "The one-folder build is already self-contained; use the one-file executable for --install."
        )
        return 2
    try:
        result = install_managed_application()
        # Saved before any relaunch, so a switched-off check never runs once.
        if not apply_install_privacy_choices(install_privacy_choices_from_args(args)):
            raise RuntimeError(
                "the update switches given on the command line couldn't be saved"
            )
        if result.stopped:
            _launch_managed_executable(result.target, ['--background'])
    except Exception as error:  # noqa: BLE001 - a CLI path must return a code
        write_persistent_log(f"Silent install failed: {error}")
        write_cli_output(f'Setup could not finish: {error}\n')
        return 1
    write_cli_output(f"{APP_NAME} installed to {result.target}\n")
    return 0


def main():
    if REVIEW_ROOT is not None:
        raise SystemExit(run_review(sys.modules[__name__], REVIEW_ROOT))
    probe_exit = companion_probe_exit_code(sys.argv[1:])
    if probe_exit is not None:
        if probe_exit == 0:
            write_cli_output(APP_VERSION + '\n')
            return
        raise SystemExit(probe_exit)

    if is_frozen_app():
        verify_adjacent_release_sidecar(current_executable_path())

    install_exit = companion_install_exit_code(sys.argv[1:])
    if install_exit is not None:
        raise SystemExit(install_exit)

    # Native-messaging host mode: the browser launches us with the extension
    # origin as an argv. Serve the token bootstrap over the private stdio pipe
    # and exit — before any GUI / single-instance / Flask logic.
    if argv_requests_native_host(sys.argv[1:]):
        try:
            run_native_messaging_host(Config(read_only=True).get("ServerToken"))
        except Exception as exc:  # noqa: BLE001 - host must never crash loudly
            write_persistent_log("native messaging host error: %s" % exc)
        return

    # Handle --uninstall flag
    if '--uninstall' in sys.argv:
        run_uninstall()
        return

    setup_exit = managed_install_startup_exit_code(sys.argv[1:])
    if setup_exit is not None:
        raise SystemExit(setup_exit)

    visual_smoke = '--visual-smoke' in sys.argv
    startup_command = startup_command_from_argv()
    start_minimized = '-Background' in sys.argv or '--background' in sys.argv or startup_command == 'start'
    seed_log_ring()
    enable_native_crash_trace()
    _reconcile_stale_companion_activation()
    log_update_recovery_status()

    if is_frozen_app() and not visual_smoke and not is_portable_mode():
        ensure_system_integrations(prefer_installed=True)

    # A second launch delegates to the healthy process and exits. Never kill a
    # live companion here: it may own active yt-dlp/ffmpeg jobs. The visual-smoke
    # capture is a throwaway render that must never delegate to — or disturb — a
    # running companion, so it skips the guard entirely.
    if not visual_smoke:
        try:
            lock = check_single_instance(startup_command)
        except Exception as exc:
            write_persistent_log(f"Could not establish the single-instance guard: {exc}")
            return
        if lock is INSTANCE_ALREADY_RUNNING:
            write_persistent_log("Existing Astra Downloader instance accepted the launch request.")
            return
        # Only the copy that holds the guard owns the install folder. These
        # ran before it, so a second launch handing off a link, or a visual
        # smoke render, deleted the running copy's in-progress update and
        # Whisper setup files. Before any setup can start: a setup or update
        # the last exit cut short leaves its downloads behind.
        cleanup_update_scratch_files()
        sweep_whisper_setup_leftovers()
        prune_ytdlp_copies()
        hold_install_lock()

    # Before the first window exists, and before the tray icon is created:
    # Windows binds an unpackaged process to a taskbar identity at first
    # window creation, and without an explicit one it guesses from the
    # executable path. That guess is what makes a pinned shortcut launch a
    # second, unpinned button, and it is also the identity toasts are
    # attributed to.
    set_app_user_model_id()
    if not visual_smoke:
        # A Windows Update reboot otherwise ends a running queue silently:
        # the process is gone and nothing brings it back.
        register_application_restart(
            ['--start-server'] + (['--portable'] if is_portable_mode() else [])
        )
        # Published every launch rather than at install time, because the
        # list is keyed to the executable path and a portable copy moves.
        JumpList().publish(
            current_executable_path(),
            icon_path=str(ICON_PATH) if ICON_PATH.exists() else '',
        )

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setFont(QFont("Segoe UI", 9))
    if ICON_PATH.exists():
        app.setWindowIcon(QIcon(str(ICON_PATH)))

    # Init. Capture whether this is a genuinely new state directory before
    # ConfigStore creates the initial JSON file. The first-run destination
    # checkpoint remains durable if the user closes the app before confirming.
    first_launch = not CONFIG_PATH.exists()
    config = Config()
    if first_launch and not config.update({"FirstRunComplete": False}):
        write_persistent_log(
            "Could not persist the first-run marker; onboarding will remain visible this session."
        )
    # Resolve before anything fetches on the program's own behalf: the setup
    # worker, the updater and the Kick resolver all read this.
    set_first_party_network_policy(config.get)
    apply_application_theme(config.get("Theme", "system"))
    first_run = first_launch or not bool(
        config.get("FirstRunComplete", True)
    )
    # Retain the translator for the QApplication lifetime. Qt removes a
    # translator when its QObject wrapper is garbage-collected.
    app._astra_translator = install_companion_translator(
        app, config.get("Language", "system")
    )
    history = History(config)
    dl_manager = DownloadManager(config, history, queue_path=DOWNLOAD_QUEUE_PATH)
    subscriptions = build_subscription_manager(config, dl_manager)
    dl_manager.download_completed.connect(subscriptions.handle_download_completed)
    subscriptions.reconcile_downloads(dl_manager.snapshot())

    # v1.2.2: GUI-thread folder picker bridge for /pick-folder requests.
    # Module-scoped reference keeps the QTimer alive for the app lifetime.
    global _folder_picker_service
    _folder_picker_service = FolderPickerService()

    # The old global archive file belonged to the removed all-download lock.
    # Subscription archives now live in subscriptions.json and must survive
    # companion updates, so only the obsolete legacy file is swept.
    try:
        legacy_archive = INSTALL_DIR / 'archive.txt'
        if legacy_archive.exists():
            legacy_archive.unlink()
    except OSError:
        # reason: the obsolete archive is optional and may already be removed
        pass

    start_min = start_minimized or config.get("StartMinimized", False)
    window = MainWindow(
        config,
        dl_manager,
        history,
        start_minimized=start_min,
        subscriptions=subscriptions,
        first_run=first_run,
    )
    # The application palette is selected before construction; apply the DWM
    # title-bar attribute again now that the top-level window has a handle.
    apply_application_theme(config.get("Theme", "system"), windows=(window,))
    # An exception escaping a slot used to abort the process with nothing
    # written anywhere. Route it to the crash log and to the window's log
    # panel, which is where a user already looks when something misbehaves.
    install_unhandled_exception_hooks(
        notify=lambda text: window.log_message.emit(f"Unhandled error: {text}")
    )

    # A ytdl:// link clicked while nothing was running launches this process
    # with the URL as argv. The already-running case travels the instance
    # control socket instead; both land in enqueue_protocol_download.
    protocol_url = download_url_from_protocol_argv()
    if protocol_url and not visual_smoke:
        QTimer.singleShot(0, lambda: window.enqueue_protocol_download(protocol_url))

    # A jump-list task is a cold start by definition — Windows offers it
    # whether or not the app is running — so it has to work from argv here as
    # well as over the instance socket.
    jump_task = jump_list_command_from_argv()
    if jump_task and not visual_smoke:
        QTimer.singleShot(0, lambda: window.run_jump_list_task(jump_task))
    if startup_command == 'pair-userscript' and not visual_smoke:
        QTimer.singleShot(0, window.pair_userscript_from_command)

    # The visual-smoke path exercises the frozen UI without installing system
    # integrations, starting the local server, or bootstrapping helper tools.
    # Not `.exists()`: a quarantine stub is present but unusable, and the
    # app would otherwise start the server around a tool it cannot run.
    needs_setup = not (managed_binary_usable(YTDLP_PATH)
                       and managed_binary_usable(FFMPEG_PATH))
    if visual_smoke:
        window.show()
    elif needs_setup or first_run:
        window.show()
        if needs_setup:
            window._run_setup()
        else:
            window._start_server()
    else:
        if not start_min:
            window.show()
        window._start_server()

    sys.exit(app.exec())

if __name__ == '__main__':
    try:
        main()
    except SystemExit:
        raise
    except Exception as error:
        report_fatal_error(f"Fatal startup error: {type(error).__name__}: {error}")
        sys.exit(1)
