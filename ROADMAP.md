# Roadmap

Actionable work only. Historical and completed roadmap material is archived in CHANGELOG.md; blocked work is kept in Roadmap_Blocked.md.

## Research-Driven Additions

ID scheme: `AD-nn`, continue sequentially from the highest ID ever used, retired ones included (AD-186 as of 2026-12-31).

### P0

### P1

### P2
- [ ] P2 | AD-164 | A transcription disk-space skip names the wrong drive
  Why: the check now runs against the staging folder on the install drive, but the advice still says to free space on the destination drive and retry the download.
  Acceptance: WHEN transcription is skipped for disk space, the advice SHALL name the install drive and say a subtitle retry is enough.
  Where: `astra_downloader/download.py` around 957 and 6281.
- [ ] P2 | AD-173 | Let yt-dlp choose YouTube clients on the first attempt, and never override them for a signed-in download
  Why: the forced `visionos,tv,web_embedded` chain freezes the choice made for yt-dlp 2026.08.19 and overrides yt-dlp even when YouTube cookies are attached, where upstream picks a signed-in set on purpose. Upstream has moved on since: the default went from `visionos,web` to `tv_samsung,visionos`, and the signed-in set from `web_embedded,tv_downgraded,web` to `tv_downgraded,web`. Every nightly's tuned choice is thrown away. This isn't a fix for a failure anyone saw: the 2026-12-18 false DRM failure was a yt-dlp 2026.12.13 bug that 2026.12.17 fixed with the chain still forced, and a side by side run on 2026-12-23 showed the same 403 rate without the pinned clients.
  Evidence: `astra_downloader/health.py` `build_youtube_extractor_args`. yt-dlp README at 2026.08.19 ("By default, `visionos,web` is used") and at 2026.12.12 ("By default, `tv_samsung,visionos` is used", "If logged-in cookies are passed to yt-dlp, then `tv_downgraded,web` is used"). yt-dlp 2026.11.23 temporarily removed `web` from the default clients. PO Token Guide client table: `tv`, "All formats DRM'd if cookies (logged-in or active guest) aren't passed". `self_repair.py` `retry_adjustments` already drops the forced chain (`RETRY_DEFAULT_CLIENTS`) on the first retry after a SABR, PO token or DRM failure, and on the second retry after anything else, so yt-dlp's own choice already runs inside the app.
  Touches: `astra_downloader/health.py` (`build_youtube_extractor_args` and its comment), `astra_downloader/download.py` (the download argv builder beside `RETRY_DEFAULT_CLIENTS`, the format probe and the playlist probe), `astra_downloader/astra_downloader.py` `probe_subscription_uploads`, `astra_downloader/self_repair.py` `retry_adjustments`, `astra_downloader/test_health.py`, `astra_downloader/test_download.py`, `astra_downloader/test_self_repair.py` (`test_a_refused_download_is_repeated_and_then_changes_approach` pins today's sequence).
  Acceptance: with a ready JS runtime and no YouTube cookies, the first attempt passes no `player_client`. With YouTube cookies attached, no attempt passes one. The old chain survives only as the no-runtime fallback or as a retry's change, so a retry still differs from the attempt before it. A live run of the same five public videos, ten attempts each, shows a 403 rate no worse than today's chain, and the numbers go in the commit message.
  Complexity: M
- [ ] P2 | AD-176 | Check an app update's signature before running any of it
  Why: the updater takes the EXE and its SHA-256 from the same GitHub release, so whoever controls the release controls both, and today the staged EXE runs (`--update-health-check`) as soon as its checksum passes. A signed release needs a separate approval in SignPath, so a signature check means a stolen GitHub account alone isn't enough. The signer name proves little by itself: SignPath Foundation's certificate is shared by every project it signs, so the check has to read the signed version resource too. It doesn't stop a freeze (a feed that quietly stops offering updates), which stays with AD-85. The check can land before AD-175 (`Roadmap_Blocked.md`), since an unsigned running copy still accepts an unsigned update. A real SignPath-signed file to test it against waits on AD-175.
  Evidence: `astra_downloader/astra_downloader.py` `_run_companion_self_update_unlocked` (`verify_file_sha256`, then `probe_companion_update_binary`, which runs the staged file, then the swap); `COMPANION_UPDATE_EXE_URL` and `COMPANION_UPDATE_SHA256_URL` (same release); signpath.org/terms ("The code signing certificate is issued to SignPath Foundation", manual approval per release, product name and version attributes pinned per project).
  Touches: `astra_downloader/astra_downloader.py` (`_run_companion_self_update_unlocked` ahead of `probe_companion_update_binary`, a WinVerifyTrust and version-resource reader), `astra_downloader/test_update_activation.py`, `astra_downloader/test_app_updates.py`.
  Acceptance: a staged update is refused before anything executes it unless its Authenticode signature verifies, the signer is SignPath Foundation, the signed version resource names Astra Downloader as the product, and its file version matches the release and is newer than the running copy. A refused file never runs, the log names the check that failed, and the running copy stays. While the running copy is itself unsigned, an unsigned update is still accepted, so the first signed release can arrive.
  Complexity: M
- [ ] P2 | AD-177 | A cancelled subscription item comes back on a later scan
  Why: cancelling is the user saying no, but the archive records it as `failed` with "Scheduled download failed." and later scans try it again, up to three archive attempts in total.
  Evidence: `astra_downloader/subscriptions.py` `mark_download` (`status = "complete" if status == "complete" else "failed"`) and `handle_download_completed`; `SubscriptionStore._claim_outcome` treats every status outside reserved, queued and complete as eligible, so a new `skipped` status alone would still be retried; `astra_downloader/config.py` `_subscription_history_entries` shows unknown statuses as `failed`; `astra_downloader/download.py` emits `download_completed` for a cancelled run; MeTube #1155 is the same bug.
  Touches: `astra_downloader/subscriptions.py` (`mark_download`, `handle_download_completed`, `SubscriptionStore._claim_outcome`, the archive status set near line 626, `reconcile_downloads` for an item cancelled before launch), `astra_downloader/config.py` `_subscription_history_entries`, `astra_downloader/download.py` `cancel`, the "Forget this item" action in `astra_downloader/gui.py`, `astra_downloader/test_subscriptions.py`, `astra_downloader/test_config.py`.
  Acceptance: a subscription download cancelled while running or while pending is archived as `skipped` with a cancel message and no `nextRetryAt`. After a reload, two later scans don't queue it, and History shows it as cancelled, not failed. "Forget this item" makes it eligible again. An existing archive with `failed` entries still loads.
  Complexity: M
- [ ] P2 | AD-167 | Pairing and launcher loose ends
  Why: Register on the Browser extension page writes the ID field outside `_EXTENSION_ID_SAVE_LOCK`, so it can drop an ID a route just paired; `write_native_host_launcher` uses a fixed `.tmp` name; unticking every SponsorBlock box saves "" (every category), so there's no way to pick none.
  Acceptance: each fixed, with a test.
  Where: `astra_downloader/gui.py` `_apply_native_chrome_ids`, `astra_downloader/astra_downloader.py` `write_native_host_launcher`, the SponsorBlock save in `gui.py`.
  Note (2026-12-31): moved up from P3 because AD-178's Remove action writes the same allowlist, so the lock and temp-file parts go first.
- [ ] P2 | AD-178 | Tell the user when a browser extension pairs on its own
  Why: with **Let browser extensions connect without asking** on (the default), a new extension ID joins the native-host allowlist with only a `server.log` line, so an extension the user never meant to connect gets the session token unseen. The Remove action below writes the same allowlist the pairing route writes, and that save path still races (AD-167), so AD-167's lock and temp-file fixes come first.
  Evidence: the pairing save path in `astra_downloader/astra_downloader.py` (the `open_pairing_enabled` branch ending in `write_persistent_log`); `astra_downloader/gui.py` `_refresh_extension_pairing` shows a status only while a pairing window is open; `_apply_native_chrome_ids` saves outside `_EXTENSION_ID_SAVE_LOCK`.
  Touches: `astra_downloader/astra_downloader.py` (a pairing event from the save path, `write_native_host_launcher`), `astra_downloader/gui.py` (`show_tray_message`, a "Recently connected" list, `_apply_native_chrome_ids`), `astra_downloader/gui_extension_page.py`, `scripts/build-companion-translations.py`, `astra_downloader/test_open_pairing.py`, `astra_downloader/test_routes.py` (it counts `show_tray_message(` calls).
  Acceptance: the first pairing of an ID not seen before shows one notification naming the browser and the ID. Clicking it opens the Browser extension page with that ID listed and a Remove action that drops it from the allowlist under `_EXTENSION_ID_SAVE_LOCK` and re-registers the host. A known ID pairing again shows nothing. A test runs Remove and a new pairing at the same moment and both end up applied in order.
  Complexity: M
- [ ] P2 | AD-179 | Say "already downloaded" when a pasted link is in History
  Why: History can already answer "have I got this?" through `/history?url=`, but the paste box never asks. Three other downloaders' users ask for this.
  Evidence: `astra_downloader/config.py` `lookup_history_url` (normalized URL key, subscription archive included), served by `astra_downloader/routes.py` `hist` and covered in `test_routes.py`. It matches failed entries too, so a hit alone doesn't mean the file exists. One reviewer run measured about 16 ms of process time over 5,000 entries. NeoDLP #17, ytDownloader #713, ytdlnis #1546.
  Touches: `astra_downloader/gui_download_page.py` and `astra_downloader/gui.py` (an inline note under the link field with **Open file** and **Show in folder**, built on `lookup_history_url` and limited to completed entries), `astra_downloader/test_gui.py`.
  Acceptance: pasting a URL whose normalized form matches a completed History or archive entry shows an inline note with its date and both actions, with no dialog and without blocking Download. A failed or cancelled entry shows nothing. A batch paste of 50 links says how many are already downloaded and adds under 100 ms of process time against 5,000 entries.
  Complexity: S
- [ ] P2 | AD-180 | Move whisper.cpp to 1.9.6 and follow its new release layout
  Why: since v1.9.3 (2026-08-20) the `vX.Y.Z` tags carry no files, so `WHISPER_BIN_URL` can't point at any newer release. 1.9.5 also stopped `whisper-cli` exiting 0 when it can't decode the input or write the output.
  Evidence: v1.9.2 has 9 release assets and v1.9.3 through v1.9.6 (2026-11-23) have none, while prerelease `b` tags such as b5907 (2026-11-20) carry `whisper-bin-x64.zip`; PR #4080 merged 2026-09-28 and is in v1.9.5; `astra_downloader/astra_downloader.py` builds `/download/v{ver}/whisper-bin-x64.zip`.
  Touches: `astra_downloader/astra_downloader.py` (`WHISPER_BIN_VERSION`, a build-tag constant, `WHISPER_BIN_URL`, `WHISPER_BIN_SHA256`), `astra_downloader/download.py` `_run_local_subtitles`, `astra_downloader/license-policy.json`, `scripts/resolve-runtime-helpers.js`, `astra_downloader/test_health.py`. Related: AD-166.
  Acceptance: a fresh opt-in installs the `b` build that matches 1.9.6, its SHA-256 matches, and the version stamp reads 1.9.6. An installed 1.9.2 is offered the upgrade. A forced decode failure surfaces whisper's non-zero exit as `transcription-failed`.
  Complexity: M
- [ ] P2 | AD-181 | Refresh the smoke-gate pins and fix the comment that says they're what users run
  Why: `requirements.txt` says 2026.8.19 "is the build the managed-binary auto-update fetches", but managed copies default to nightly and stable is 2026.12.12. curl_cffi 0.16.0 bundles the vulnerable brotli and the unbounded WebSocket buffer (GHSA-6hxm-c8cx-7jq3), both fixed in 0.17.0. Its other repository advisories stay open through 0.17.1, and yt-dlp doesn't accept 0.18 yet. Neither package ships in the EXE, so this is about the smoke gate testing something real.
  Evidence: `astra_downloader/requirements.txt`; `astra_downloader/config.py` `YtDlpUpdateChannel` defaults to nightly; yt-dlp 2026.12.12; yt-dlp 2026.10.26 notes (curl-cffi 0.17.0, brotli 1.2.1); yt-dlp 2026.12.12 `pyproject.toml` (`curl-cffi ... <0.18`) and `_curlcffi.py` ("0.10.x through 0.17.x are supported").
  Touches: `astra_downloader/requirements.txt`, `astra_downloader/constraints-release.txt`, `scripts/yt-dlp-smoke.py`, `scripts/check-site-registry.py` (re-record `NATIVE_SOURCE_UPSTREAM` if kick:vod changed).
  Acceptance: pins read yt-dlp 2026.12.12 and curl_cffi 0.17.1. The comment says the smoke gate tests stable while users default to nightly. `npm run smoke:yt-dlp` and `npm run check:site-registry` pass.
  Complexity: S

- [ ] P2 | AD-186 | Start the PySide6 6.12.1 build on a real Windows 10 PC
  Why: the README promises Windows 10 and 11, and AD-172 moved Qt to 6.12.1. The build passed its frozen review, the 90-state GUI smoke and the license inventory on Windows 11 (2026-12-31), but nobody has started it on Windows 10.
  Evidence: doc.qt.io/qt-6.12/supported-platforms.html lists "Windows 10 (1809 or later)" and says "Qt 6.12 will be the last version to support Windows 10." The test VMs on hand all run Windows 11 26100, so a Windows 10 guest has to be built.
  Touches: no repo code unless the check fails. A Windows 10 22H2 or LTSC 2021 guest built the way the NVMe rig was (QEMU + WHPX, OVMF, unattended install, a SYSTEM agent task).
  Acceptance: on Windows 10 22H2, `AstraDownloader.exe --review-dir <new folder>` exits 0 with `"passed": true`, and the onedir build does the same. A failure becomes a P1 with the missing DLL or API named.
  Complexity: M

### P3
- [ ] P3 | AD-166 | Whisper follow-ups from the 2026-10-09 review
  Why: (a) an unknown language is skipped for the next listed one instead of `auto`, and YouTube's `fil` isn't mapped to `tl`; (b) the startup leftover sweep runs under `--visual-smoke`, which skips the single-instance guard; (c) the held model blocks a same-name model re-fetch for the whole transcription; (d) a subtitle retry with nothing to do ends complete at 0%; (e) `test_a_current_or_rollback_pinned_runtime_is_left_alone` doesn't prove a stale stamp triggers a refresh.
  Acceptance: each of (a) to (e) fixed or covered by a test that fails on today's code.
  Where: `astra_downloader/download.py` `subtitle_language_for_transcription`, `_run_local_subtitles`; `astra_downloader/astra_downloader.py` `main`; `astra_downloader/test_health.py`.
  Note (2026-12-31): do (e) together with AD-180, which changes the stamp's version.
- [ ] P3 | AD-168 | Say when a format's size is an estimate
  Why: `/formats` folds yt-dlp's `filesize_approx` into `filesize`, so Astra Deck's "approximate" marker never shows and an estimated size reads as exact.
  Acceptance: WHEN a format has only `filesize_approx`, `/formats` SHALL say so in its own field while `filesize` keeps its current value for older clients. The app's own format list should mark it the same way.
  Where: `astra_downloader/download.py` around 3243 (the format row builder); Astra Deck reads it in `extension/features/download-ui/index.js` around 237.
- [ ] P3 | AD-169 | A copy of 2.18.1 or older can still replace a newer install
  Why: the downgrade check runs in the copy that was opened, so the fail-closed check added after 2.18.1 doesn't protect against an old download whose own probe times out. The installed app can't veto it today.
  Acceptance: an installed build newer than the copy asking it to close for setup SHALL refuse that request, or the old copy's replacement SHALL fail safely, with a test that drives the 2.18.1 shutdown request.
  Where: `astra_downloader/astra_downloader.py` instance command listener (`shutdown`), `astra_downloader/install_processes.py`.
- [ ] P3 | AD-182 | Escape site text before it reaches a tooltip
  Why: Qt renders any tooltip that looks like rich text as HTML, and the playlist review sets a site-controlled title as one.
  Evidence: `astra_downloader/gui.py:1211` `lbl.setToolTip(item_title)`; Qt's QToolTip docs ("The tip can be any rich text formatted string"); ytDownloader GHSA-gfmj-7cr3-g3p3 is the same class of bug.
  Touches: `astra_downloader/gui_support.py` (a plain-tooltip helper that escapes and wraps in `<p style='white-space:pre-wrap'>`), the playlist review and any tooltip built from yt-dlp output or file names in `astra_downloader/gui.py`, `astra_downloader/test_gui.py`.
  Acceptance: a playlist item titled `<b>x</b><img src="C:/Windows/Web/Wallpaper/Windows/img0.jpg">` shows those characters literally in its tooltip.
  Complexity: S
- [ ] P3 | AD-184 | Run yt-dlp's onedir build to cut each spawn by about 0.7 seconds
  Why: the onefile `yt-dlp.exe` unpacks itself on every start. On the build PC `--version` took 1,198 to 1,469 ms against 445 to 627 ms for `yt-dlp_win.zip` (three runs each, 2026-12-31), and Astra spawns yt-dlp for every probe, download and subscription scan.
  Evidence: the timing above; yt-dlp's README lists `yt-dlp_win.zip` as "Unpackaged Windows (Win10+) x64 executable (no auto-update)"; yt-dlp-nightly-builds publishes the same zip. Today `--update-to` applies yt-dlp's `_update_spec` lock lines, and the zip has no updater, so Astra would have to read them itself.
  Touches: `astra_downloader/astra_downloader.py` (`YTDLP_PATH`, `YTDLP_URL`, `YTDLP_SHA256_URL` lookup for the zip, `_run_ytdlp_self_update`, which relies on `--update-to`, the repair path that reuses the setup worker, the last-known-good copy), `astra_downloader/gui.py` `SetupWorkerCore._install_ytdlp` and `_download_verified_binary` (single-file installs today), `astra_downloader/self_repair.py` `ToolMaintainer`, the version probe in `astra_downloader/health.py`, `scripts/yt-dlp-smoke.py` (hard-codes `yt-dlp.exe`), `astra_downloader/test_health.py`, `astra_downloader/test_self_repair.py`, `astra_downloader/test_gui.py`.
  Acceptance: a fresh install and a repair both unpack `yt-dlp_win.zip` into a new versioned folder after its SHA-256 matches `SHA2-256SUMS`, then switch over, so an update never writes into a folder a probe or download is using. The last-known-good folder is kept. The version choice honours `_update_spec` lock lines. Stable and nightly channels both work. On a clean Windows 11 VM with Smart App Control on, the unpacked tree loads. A format probe of a known video starts measurably faster than with the onefile build.
  Complexity: L
- [ ] P3 | AD-185 | Offer to sleep or shut down the PC when the queue finishes
  Why: overnight batches and subscription catch-ups are what leave a PC running. IDM and Allavsoft both offer this.
  Evidence: IDM's news page ("go into sleep mode or hibernate when downloading is done"); Allavsoft ("automatically shut down computer after all the download tasks are finished").
  Touches: `astra_downloader/gui.py` (a per-session "When done" choice beside **Pause intake**, the queue-drained hook), `astra_downloader/astra_downloader.py` (sleep and shutdown through documented Windows APIs), `waiting_retry_count()` from `astra_downloader/self_repair.py`, `scripts/build-companion-translations.py`, `astra_downloader/test_gui.py`.
  Acceptance: with **When done: Sleep** chosen, the PC sleeps only once the queue and waiting retries are empty, after a 60-second countdown notification with Cancel. The choice resets after it fires and on restart. Nothing happens while a subscription scan is queued.
  Complexity: M
