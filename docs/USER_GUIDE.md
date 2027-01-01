# Using Astra Downloader v2.21.0

[Back to the download page](../README.md)

## Choose files, not command-line options

Paste one link in Download, or paste a whitespace-separated batch. The app probes a single link so the quality picker can reflect its available formats. A probe can fail even when a different site works, so read the error before retrying. If History already has a finished download of that link, a note under the field gives its date with **Open file** and **Show in folder**. Download still works as usual.

Video output supports MP4, MKV and WebM. MP4 prefers H.264 with AAC for compatibility. Audio choices include MP3, M4A, Opus, FLAC and WAV. Codec and frame-rate preferences order formats the source actually provides; they aren't an upscaler.

Open **More options** for site profiles, audio language, a protected video password, clipping, a filename or a scheduled start. Collapsing the section keeps your choices. **Show checks** opens tool status and repair actions. A failed health check opens them automatically.

Use the filename field for a single download, or leave it empty to use the source title. Settings has a naming-template preview with checks for Windows reserved names and path length. Windows filename sanitization is on by default.

For a clip, set start and end timestamps. **From link** reads a supported timestamp from the URL. **Last 30 s** requests a tail clip. Precise cutting uses FFmpeg and may take longer than downloading the original stream.

## Queue and history

The queue is saved locally so pending work can survive a restart. **Pause intake** holds pending downloads while the running ones finish. You can also retry a failed job or cancel a running download.

For an overnight batch, set **When done** (beside **Pause intake**) to **Sleep** or **Shut down**. Once every download, waiting retry and subscription scan has finished, Astra counts down for a minute with a **Cancel** button and then sleeps or shuts down the PC. Paused downloads and ones waiting for a sign-in don't hold it up. The choice applies to one batch and resets when Astra restarts.

The error card includes recovery guidance where the failure is recognized.

A download that fails for a passing reason goes back in the queue by itself. The row says **Trying again** and counts down to the next attempt. A refused YouTube video gets three more attempts over about two minutes. A lost connection gets four, spread over about 20 minutes. Cancel works while it waits. Private or removed videos, full disks and missing sign-ins fail right away.

If you download a video again, the old file stays safe until the new one is saved. You may see it briefly in the folder with "(previous copy)" in its name.

A playlist can be limited by item count, upload date or duration. If an entry is private or unavailable, that doesn't necessarily explain a different entry's failure.

History searches titles, filenames and URLs. **More filters** reveals the format and date filters. Their values remain active when collapsed. Settings controls its retention cap. Subscription archive entries appear alongside ordinary downloads without duplicating the same URL.

By default, each download uses its own staging folder. Finished output is moved to the destination; partial and merge files stay out of the media folder. The diagnostic option to keep intermediates beside output is available in Settings. Known file sizes are checked against free space before a job is queued, but unknown sizes can still run out of room later.

## Automatic repair

The installed app checks itself 45 seconds after it starts and then every six hours. Each check does the following:

- Runs yt-dlp, FFmpeg and ffprobe. A missing or broken one is replaced with the last working copy, or with a new download that has to match its published SHA-256.
- Replaces FFmpeg when it's older than 30 days and nothing is downloading. A version you pinned stays put.
- Installs a JavaScript runtime if yt-dlp needs one and none works.
- Restores the browser registration that extensions use to find Astra. Portable copies skip this step.
- Looks for a yt-dlp update, if automatic updates are on.

A failed check runs again after 15 minutes. The server log says what was fixed. It's under **More options** on the Browser extension page. The same repair also runs when a download fails in a way that points to a broken tool.

Every 15 seconds the app also makes sure its local server is still up, and starts it again if it stopped. A server you stopped yourself stays stopped.

Some problems still need you. Astra can't sign in to a site for you, free up disk space or reach a site that's down. If antivirus software keeps deleting yt-dlp or FFmpeg files, allow the Astra Downloader folder in that program. The log names the file each time. A firewall that allows programs one at a time needs `AstraDownloader.exe` plus the two yt-dlp copies, `yt-dlp\a\yt-dlp.exe` and `yt-dlp\b\yt-dlp.exe`, all in the Astra Downloader folder. Those paths stay the same when yt-dlp updates, though the `b` copy only appears with a later update.

## Find a setting

Settings opens to **General**. Choose **Folders**, **Downloads**, **Connection** or **Maintenance** for the other groups. Search checks every category, and clearing it returns to the category you selected. **Save changes** and **Restore defaults** remain at the bottom of the window. Switching categories keeps unsaved edits.

## Subtitles and archives

Choose creator subtitles, automatic captions, or creator subtitles with an automatic fallback. Select languages, normalize output to SRT, or download subtitle tracks without the video. You can set a delay between subtitle requests.

Optional local transcription uses a pinned multilingual Whisper model. Settings offers Whisper tiny (about 31 MiB, the fastest) and Whisper base (about 57 MiB, more accurate and slower). Opting in downloads the chosen model and required tool when you save. Switching models keeps the old one in use until the new file has been downloaded and verified, so a failed download doesn't leave you without subtitles. After a successful video download with no subtitle track, it can write an SRT beside the file. Audio-only and subtitle-only jobs don't invoke that fallback.

For a media archive, enable the sidecars you need: info JSON, descriptions, thumbnails or Kodi/Jellyfin NFO files. Channel folders can include `tvshow.nfo` and `season.nfo`, but never the download folder itself. Each NFO Astra writes starts with a short comment line. Astra only updates NFOs that still have it, so delete that line from one you've edited and Astra won't overwrite it. NFOs saved by Jellyfin, tinyMediaManager or an older Astra version don't have the line and are left alone. Chapter splitting and starting a supported live stream from its beginning are separate options. A retry interval is available for scheduled live events.

Subscriptions remember format, quality, audio mode, naming template and upgrade preferences. They scan only while the app and its scheduler are running, so they stop when you close it. Cancelling a subscription download counts as a no, so later scans skip that item. Open the subscription's archive and choose **Allow again** on it to let the next scan fetch it.

## Sites, profiles and sign-ins

Sites combines a curated guidance catalogue with extractors reported by your installed yt-dlp. Search it or filter by category. Site-specific referers and extractor arguments are applied where configured. There is also a native resolver for supported Kick VOD links; this is not a promise that every Kick URL remains available.

Site profiles hold domain-specific defaults for formats, quality, proxy, browser impersonation and pacing. More options shows the matched profile. You can choose a different profile for that job or disable matching. Secrets remain in the separate sign-in store.

Sign-ins can import a Netscape-format `cookies.txt`, read a supported browser profile, or receive a session from the paired extension. Choose an **Import method** to show the browser, file, or username and password form. Cookies are scoped to the site's registrable domain. A site may reject an imported session, require additional checks or change its login flow. Don't import your everyday account without considering the risk, particularly on YouTube.

The app warns about YouTube account risks and links to [yt-dlp's guidance](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies). Settings shows approximate rates based on your configured pause and worker count. These estimates aren't a service quota or a guarantee against rate limits.

Optional SponsorBlock segment removal uses [SponsorBlock](https://sponsor.ajay.app/). Its service data has separate terms and attribution, shown in the interface. Turning it on makes requests to that service.

## Network and browser handoff

Settings can use a configured proxy or the Windows system proxy. The displayed address is redacted when it includes credentials. Network choices also apply to first-party setup and update requests where supported.

Advanced options include IPv4 or IPv6 preference, a source address, geo-related headers and a verification proxy. Browser impersonation is limited to targets included in your yt-dlp build. None of these options grants access to content you aren't authorized to use.

[Astra Deck](https://github.com/SysAdminDoc/Astra-Deck) is optional and maintained separately. Its handoff uses the local API's fixed loopback port catalogue and session token. Browser-specific extension IDs are checked before native-messaging registration. A native bootstrap can prove the endpoint knows the session secret before receiving cookies. Pairing a live browser wasn't part of the screenshot capture.

On Browser extension, **More options** reveals manual extension IDs, the local address and activity log. Connection and pairing actions stay visible above it.

In 2.19.0 and newer, any copy of Astra Deck on the same computer connects by itself the first time it needs the downloader, and so does the userscript. That covers unpacked copies, whose ID changes with the folder they're loaded from. Websites can't connect. If you'd rather approve each one, turn off **Let browser extensions connect without asking** in Settings under Connection.

The first time a new extension connects, Astra shows a notification with its ID. Click it to open the Browser extension page, where **Recently connected** lists every extension that paired since Astra started. **Remove** takes one off the list. If it already connected, regenerate the token in Settings too, since it keeps the old one until then.

Version 2.19.0 and newer also let Astra Deck open a finished download's folder. File Explorer opens with the file selected, or opens the folder if the file was moved. Astra only opens files from its own queue and history.

With that setting off, and on 2.18.1 and older, pairing is done by hand. Open Browser extension and choose **Allow extension pairing** or **Pair userscript**, then press a download button on YouTube within two minutes. The status line counts down and says what paired. The window closes after the first request it answers. To unpair the userscript, regenerate the token in Settings. You can also open the userscript window from a command line with `AstraDownloader.exe --pair-userscript`, which hands the request to the copy that's already running.

## Installation and portable storage

Run the downloaded one-file executable to install or update Astra. A small progress window verifies the new copy before replacing the app under `%LOCALAPPDATA%\AstraDownloader`. Setup refreshes desktop and Start Menu shortcuts and browser registrations, then opens the installed version. No separate installer is needed.

For an upgrade, setup asks the running installed copy to close. If a current or older copy doesn't respond within the shutdown timeout, setup closes only processes verified to belong to that installation. It doesn't close unrelated programs or portable copies just because they share the same executable name. While the installed app is running, setup from an older version can't replace it. That setup waits about a minute and a half, says another setup is running and leaves everything as it was.

![Update progress while the new app is verified](../assets/screenshots/setup-update.png)

If replacement fails, setup restores the previous verified app. Shortcut or browser registration failures stay visible with instructions, and a later launch retries incomplete registrations.

Your settings, queue, history, subscriptions, sign-ins and downloaded files stay in place. Running downloads are interrupted during the upgrade. Unfinished queue entries return paused so you can resume them when you're ready.

Use `--install` for a silent installation without the progress window. It exits after installation. If it replaced a running instance, it relaunches Astra in the background. Otherwise the installed app stays closed.

A first install opens on a privacy page before anything is copied. It has the two switches for the automatic GitHub calls, app update checks and yt-dlp updates, and both start on. Closing the window there cancels setup. For a silent install, `--no-update-check` and `--no-ytdlp-updates` turn the same two off, and they're saved before the app starts. The [privacy statement](../README.md#privacy) lists every network call the app makes.

```powershell
.\AstraDownloader.exe --install
```

Version 2.19.1 and newer update themselves. Astra checks GitHub for a new release about 90 seconds after it starts and again every six hours. When one is out and no downloads are running, it downloads the new executable, checks its SHA-256 against the release, starts it once to prove it runs and swaps it in. The app comes back the way it was running, and if anything fails the current version stays. **Check for app updates** in Settings under Maintenance does the same on demand.

Two switches above that button decide what happens on their own.

- With **Check GitHub for new versions** off, Astra never contacts GitHub about its own updates. Only the button does, and pressing it doesn't turn the schedule back on.
- With **Keep Astra Downloader up to date automatically** off, the check still runs, but a new release is only offered. Install it with the button. This switch is greyed out while the check is off.

Neither switch covers the tools. yt-dlp has its own **Keep yt-dlp up to date automatically** switch, and the six-hour self-check in [Automatic repair](#automatic-repair) can still download a missing or broken tool. Pin a tool's version to hold it where it is.

Starting at sign-in is an entry in your account's Run list, so Task Manager's Startup apps page can switch it off. Version 2.18.1 and older used a scheduled task. A newer build removes that task when Windows allows it. If an administrator created the task, remove it from an administrator prompt:

```powershell
schtasks /Delete /TN AstraDownloader /F
```

The portable ZIP has a marker beside its executable. Extract the whole archive to a writable folder and run it there. New portable copies store settings, history, queue, subscriptions, sign-ins and managed helpers under `data`. Portable mode stays separate from the per-user installation and doesn't upgrade it. It doesn't create desktop, Start Menu, protocol, sign-in start or browser native-messaging registrations. Existing older copies with loose state beside the executable retain that layout.

A one-file copy can also be run with `--portable`. Don't combine it with `--install`.

```powershell
.\AstraDownloader.exe --portable
```

The portable one-folder build cannot update itself by replacing only its executable. Extract the next complete ZIP while retaining its data folder. Keep a backup before replacing an existing installation.

The [Scoop manifest](../packaging/scoop/astra-downloader.json) uses the portable layout and persists the entire `data` folder. It is an alternative for people already using Scoop. The README's direct downloads don't require a package manager.

```powershell
scoop install https://raw.githubusercontent.com/SysAdminDoc/AstraDownloader/main/packaging/scoop/astra-downloader.json
```

`scoop update astra-downloader` retains that folder. `scoop uninstall -p astra-downloader` removes it, including stored sign-ins and settings.

## Moving settings or removing the app

Export settings and subscriptions to a JSON bundle, then import that bundle on another machine. The import reports the names it changed. Stored sign-ins are listed as metadata but aren't exported. Cookies, credentials, network identity, site profiles and extra output roots remain local. A subscription's folder travels only when it's under a carried download root.

Close-to-tray, logon start and clipboard link watching are optional. Clipboard watching is off by default. Completion and failure notifications have separate settings.

To remove the managed installation and its integrations:

```powershell
& "$env:LOCALAPPDATA\AstraDownloader\AstraDownloader.exe" --uninstall
```

This removes application state. Back up anything you need first. In a portable folder, `--uninstall` removes local app state but keeps the executable and downloaded media. See the [security policy](../SECURITY.md) for the boundaries of local storage and credentials.
