# Changelog

All notable changes to Astra Downloader are recorded here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Releases before 2.0.0 were made from the
[Astra Deck](https://github.com/SysAdminDoc/Astra-Deck) repository, where this
program lived as a companion service. That history is preserved in this
repository's git log.

## [2.21.0] - 2027-01-01

### Added

- A new switch in Settings under Maintenance, **Check GitHub for new versions**, stops Astra from asking GitHub about its own updates. Until now, turning off automatic updates still left that check running every six hours. With it off, only **Check for app updates** asks, and the automatic install switch is greyed out.
- A fresh install opens on a short privacy page before anything is copied. It says what Astra contacts on its own and has two switches, one for the app update check and one for automatic yt-dlp updates. Closing the window there cancels setup.
- Silent installs take `--no-update-check` and `--no-ytdlp-updates` after `--install`. Both are saved before Astra starts for the first time.
- When a browser extension Astra hasn't seen before connects, a notification names it. Clicking it opens the Browser extension page, which now lists the extensions that paired since Astra started under **Recently connected**, each with a **Remove** button.
- Pasting a link you already downloaded shows a note under the link field with the date, plus **Open file** and **Show in folder**. It never stops you from downloading again. Paste several links and it says how many of them you already have. Only finished downloads count, so a failed or cancelled one shows nothing.
- A **When done** choice beside **Pause intake** can put the PC to sleep or shut it down once the queue finishes. It waits for running and pending downloads, retries that are waiting their turn, and subscription scans. Then a one-minute countdown appears with **Cancel**, and a notification says the same while the window is hidden. New work stops the countdown. The choice goes back to **Do nothing** after it runs and whenever Astra restarts.

### Changed

- The format list Astra hands to the browser extension now says when a size is only yt-dlp's estimate, in a separate `filesize_approx` field. `filesize` still carries the number for older extension versions.
- YouTube downloads let yt-dlp pick its own clients on the first try, as long as a JavaScript runtime is ready. Astra used to force one fixed set, which threw away the choice each yt-dlp release tunes. With YouTube cookies attached Astra never overrides yt-dlp, because yt-dlp picks a signed-in set on purpose. The fixed set is still used when no runtime works, and a retry switches to the other choice so it never repeats what just failed.
- Local subtitles use whisper.cpp 1.9.6, up from 1.9.2. When whisper can't read the audio it now says so, instead of reporting that it finished without writing any subtitles.
- yt-dlp now runs from its unpacked Windows build, so every format check, download and subscription scan starts about 0.7 seconds sooner. The single-file build unpacked itself to a temp folder each time it started. Astra now keeps two copies, in `yt-dlp\a` and `yt-dlp\b`, and an update replaces the one that isn't in use. It downloads the new release, checks it against yt-dlp's published SHA-256 list and runs it once before switching to it. Downloads already running keep the copy they started with, so updates no longer wait for them to finish (only a download still using the spare copy holds an update back). That goes for **Check for yt-dlp updates** in Settings too, and for the quicker check after a site refuses a download, which now runs right away instead of once the queue is empty. The other copy stays for **Roll back** and self-repair. The two folders never change, so a firewall or antivirus rule made for them keeps working after every update. Updates still follow yt-dlp's own rules about which release each Windows version can run. Your current yt-dlp keeps working until the first update moves it over.

### Fixed

- An old Astra download, 2.18.1 or earlier, could replace a newer installed copy when it couldn't read the installed version in time. It closed the running app and copied itself over it. The installed app now holds the setup lock while it runs, so an older setup waits, says another setup is running and changes nothing. Setup from the same or a newer version asks for the lock first and gets it.
- Local subtitles no longer force the next language on your subtitle list when Whisper doesn't know the first one. Forcing it turned the transcript into a translation, so Whisper now detects the language instead. A list entry like `en.*` counts as English, and YouTube's Filipino (`fil`) maps to the Tagalog Whisper knows.
- Opening Astra while it was already running, from a browser link or a taskbar task, could delete the running copy's half-downloaded app or yt-dlp update and its Whisper setup files before it handed the link over. Only the copy that's actually running cleans those up now.
- Re-downloading a damaged Whisper model failed while a transcription was running, because Astra kept the old file open until the transcription finished. It lets go as soon as whisper.cpp has loaded the model.
- A finished video whose subtitle retry had nothing left to do, or failed early, showed 0% in the list. It shows 100% now.
- A download started from a pasted link or the local API kept the title "Unknown". Its card said "Preparing download" the whole way through and History listed it as "Unknown". Astra now takes the title from the format check, or from yt-dlp as the download starts.
- A whisper.cpp update only reached installs whose copy had stopped working. With local subtitles on, Astra now updates a working older copy the next time it starts and keeps the old one for **Roll back**. If the download fails, it carries on with the copy it has. A copy you rolled back to stays put.
- Choosing Register on the Browser extension page no longer drops an extension that paired on its own while the page was open. The saved list keeps any ID the field never showed.
- Unticking every SponsorBlock category now means none. It used to save as every category, so there was no way to keep SponsorBlock on with nothing removed.
- Running from source, two native host registrations at once could swap in each other's half-written launcher. Each write now uses a temporary file of its own.
- A subscription download you cancel stays cancelled. Astra used to record it as a failure and fetch it again on a later scan, up to three times. It now shows as cancelled in History and in the subscription's archive, and scans skip it until you choose **Allow again**. That covers items cancelled while they're still waiting in the queue too.
- When local subtitles were skipped because the disk was full, the advice said to free space on the download folder's drive and download again. The audio is staged on the drive Astra is installed on, so the advice now names that drive, and **Retry subtitles** is all it takes once there's room.
- The release SBOM's corresponding-source link for yt-dlp named the August 2026 release while the entry recorded a newer one. Staging only updated a link that still said `latest`, so it now moves a dated link to the release it resolved too.

### Security

- Astra now asks for newer versions of the tools it manages: yt-dlp 2026.10.26, FFmpeg 9.0.3 (or an FFmpeg master build from 2026-11-07 or later), Deno 2.9.8 and QuickJS 0.19.0. Each of those carries fixes for published security problems. Pinning an older version is refused with the minimum named, a pin saved before this update that's now too old is dropped, and an older QuickJS is replaced the next time Astra checks it.
- The app ships urllib3 2.8.1, which fixes four security advisories urllib3 published in December. Qt moves to PySide6 6.12.1 and stays on the 6.12 line, the last one that supports Windows 10. The EXE is built with PyInstaller 6.22.3.
- A playlist video's title, a tool's version and the text of a failed check now show exactly as written in their tooltips. Qt drew a tooltip that looked like HTML as HTML, so a site could put formatting or a local image into one.
- The app's own updater checks a downloaded update before running any of it. Windows has to accept its signature, the signer has to be SignPath Foundation, and the file's version details have to name Astra Downloader at the release's version. A signed copy of Astra then refuses unsigned updates. An unsigned copy still takes an unsigned update so the first signed release can install. Refused updates are deleted and the reason goes in the log.

## [2.20.0] - 2026-12-23

### Added

- Astra checks its own tools and repairs them. Shortly after it starts and every six hours, it runs yt-dlp, FFmpeg and ffprobe. One that's missing or won't start is replaced with the previous working copy, or with a fresh download checked against its published SHA-256. The same check runs in the middle of a download when a broken tool may be why it failed. FFmpeg older than 30 days is replaced with the current build while nothing is downloading, unless you pinned a version. If yt-dlp needs a JavaScript runtime and none works, Astra installs one.
- A failed download tries again by itself when another attempt might work, up to four times depending on what went wrong. The queue shows that it's waiting and how long until the next attempt. YouTube often refuses a video once and then serves it seconds later, and those used to end as failures. A private or removed video, a full disk or a missing sign-in still fails right away, because trying again wouldn't change the answer.
- The local server that browser extensions connect to starts again by itself if it stops or can't start. The six-hour check also puts back the registration a browser uses to find Astra. Before this, a stopped server stayed down until you started it, and the registration was only checked when the app opened.

### Changed

- When a site refuses a download or yt-dlp won't start, Astra looks for a newer yt-dlp if its last check was more than an hour ago. The usual wait is 12 hours.
- If first-run setup can't finish, for example with no internet connection, it's tried again automatically.
- An app update waits for downloads that are about to try again, the same way it waits for running ones.

### Fixed

- A finished video could be reported as failed with "ffmpeg is missing" while FFmpeg was fine. YouTube had sent one empty piece of the stream, so yt-dlp reported an error even though it saved the whole video. Astra then blamed FFmpeg because of an unrelated warning about ffprobe, a companion tool it had never installed. Astra now installs ffprobe with FFmpeg and uses it to check a file like that from start to end. A complete one counts as finished. One with a gap is downloaded again.
- Downloading a video again deleted the copy you already had before the new one was ready, so a failed second download left you with nothing. The old file comes back if the new one doesn't finish.
- A yt-dlp.exe that was damaged or blocked gave "Unexpected download error" and stayed broken. It's named and repaired now.
- An unexpected error while making local subtitles no longer marks the finished video as failed. The subtitles can be retried on their own.
- A damaged subtitle runtime could be saved over its own good backup, which left nothing to go back to. Only a runtime that runs is backed up now, and if a new one can't be downloaded or won't run, the backup is restored.
- When a download fails, server.log now keeps the last lines yt-dlp printed, with web addresses removed.
- `crash.log` no longer reports "Windows fatal exception" for errors Windows handled itself while the app kept running, such as code 0x8001010d. A real crash still leaves its stack trace there, and it gets written in the next time Astra Downloader starts.

## [2.19.2] - 2026-12-18

### Fixed

- The automatic yt-dlp update could fail with "Access is denied" and then wait an hour before trying again, which left an outdated yt-dlp in place. Two things caused it. An antivirus scan can hold a freshly written .exe for a moment, and a download that started while the update was being fetched kept yt-dlp.exe open. The update now tries the file again for a few seconds, and when a download gets there first it waits for the queue to go idle instead of counting a failure. If you start an update by hand and a download beats it, Settings and the Astra Deck popup ask you to try again once downloads finish.
- A video YouTube reported as DRM-protected could never be retried, even after Astra Downloader updated yt-dlp. YouTube sometimes reports an ordinary video that way to an older yt-dlp, and the next yt-dlp saves it fine. Retry now opens once yt-dlp has been updated since the failure, and the error message says so. Films and music that a service sells are still encrypted, and those still can't be saved.
- When an app update had to close a copy of Astra that didn't exit by itself, or a yt-dlp or FFmpeg it had started, it gave up after 15 seconds. On a PC with many programs running, just looking those processes up used most of that time, so the update failed and the old version stayed. That step now allows 90 seconds. It applies to updates made from this version on.

## [2.19.1] - 2026-12-14

### Fixed

- Updating itself works now. In 2.19.0 the app closed to install a new release and then stayed closed, because the copy it started to check the installed version tried to run from the closing app's temporary folder, which was already gone, and hung. The update gave up after 30 seconds and didn't restart anything. Every copy Astra starts of itself now unpacks its own files.
- If an update fails its checks before anything is replaced, Astra starts your current version again instead of leaving it closed.
- Installing a release by hand over a copy that had updated itself left the update status naming the old version, and sometimes an old error. It now names the version you installed and the copy kept for rollback.
- Starting Astra in the background while it's already running no longer pops its window open. The sign-in entry and the installer both start it that way.
- If Astra crashes inside Python or Qt, crash.log now gets the Python stack of every thread. Until now Windows kept only the name of the file that failed, which wasn't enough to find the cause.

## [2.19.0] - 2026-12-14

### Added

- Astra Deck can open the folder a download was saved to. Astra opens File Explorer with the file selected, or the folder if the file was moved. It looks the path up in its own queue and history, so a web page can't make it open anything else.
- Astra Downloader updates itself from GitHub. It checks for a new release a minute after it starts and every six hours, then installs it over the running copy once no downloads are active. Your settings and queue aren't touched. Settings has a checkbox to turn this off under Maintenance, next to a Check for app updates button.
- Any copy of Astra Deck on the same computer connects without a pairing step, and so does the userscript. An unpacked extension gets a new ID for each folder it's loaded from, so every browser profile or reinstall used to need the pairing window opened again. Websites still can't connect. To approve each extension by hand, turn off "Let browser extensions connect without asking" in Settings.

### Changed

- Starting at sign-in now uses your account's Run list instead of a scheduled task. It needs no administrator rights and it starts on battery. Task Manager's Startup apps page can switch it off. Astra removes the old task when Windows allows it. If an administrator created that task, the log gives the one command that removes it.

### Fixed

- Installing over a running copy could stop with "Access was denied". Setup checks on the old copy while it closes, and Windows refuses that check for a program that's partway through exiting. Setup now gives it a second to finish.
- When setup failed while closing the old copy, it said the previous app was kept but left it closed, so downloads stopped until the next sign-in. It starts the kept copy again now.
- Astra couldn't find its own updates, and neither could the Update button in Astra Deck. The check read the version number out of a source file on GitHub and stopped at 256 KB, a size that file passed in 2.9.0, so every check since then gave up. The version now comes from the release's tag. Builds up to 2.18.1 still can't update on their own, so this one has to be installed by hand once.
- Exit in the tray menu didn't close Astra while its window was hidden. The icon went away and the server stopped, but the program kept running. The same thing slowed updates down: installing over a running copy, or taking an update from the tray, waited 15 to 45 seconds for Astra to close and then ended it by force. It closes right away now.
- Every time Astra closed, the log said it had rejected a command without a valid token. Nothing had sent one. The line is gone.
- After a normal install the log and the health report said the active version was unknown. They name it now.
- Opening an older downloaded copy could replace a newer installed one. Setup read the installed version by running the installed app, and when that took too long it gave up and treated the app as replaceable. Setup now reads the version from the file and from the last recorded update, and refuses when its own version is older. That check runs in the copy you open, so a download of 2.18.1 or older still behaves the old way. Delete old downloads once you're on a newer build.
- An old copy that started by itself, such as a leftover download, could take over the browser link handlers and the sign-in start until the next version change. The installed app now checks both at every start and points them back at itself.
- Astra Deck's history panel sent its token in a form the downloader didn't accept, so the panel always showed an authorization error. The downloader accepts both.
- With many YouTube tabs open, the extension's status checks shared one request limit and used it up. Every tab then showed the downloader as stopped. Each extension has its own limit now.
- Uninstalling removes the sign-in start entry.

### Security

- Astra's built-in list of trusted certificates no longer includes the emSign roots, whose intermediate keys leaked (CVE-2026-144304). It now ships certifi 2026.11.20.

### Build

- The release build uses setuptools 84.2.1, which fixes a path escape during legacy wheel installs (GHSA-xmj3-9gf7-h52w).

## [2.18.1] - 2026-10-09

### Changed

- Opening a downloaded EXE now shows installation or update progress, verifies the new copy and upgrades the existing per-user installation. Setup refreshes shortcuts and browser connections, then opens the installed version.
- Upgrades close the running installed copy, including older versions, with a bounded fallback limited to verified processes. Settings, queue, history, sign-ins and downloaded files are preserved. Running downloads stop, and unfinished queue entries return paused.
- Silent `--install` exits after setup and relaunches in the background only when it replaced a running instance. Portable copies remain separate from the managed installation.
- Setup reports shortcut or browser registration failures and retries them on a later launch. A failed update restores the previous verified app. The in-app updater also waits for the old app and its download helpers before replacing files.

## [2.18.0] - 2026-10-09

### Changed

- All seven pages have a simpler layout with clearer headings and more readable controls. The original icon and coral accent stay.
- Download keeps the link, output choice and queue in view. More options holds site profiles, audio language and the less common controls. Tool details expand when needed, and failed checks still open their repair actions.
- Settings opens to everyday preferences. Categories make folders, downloads, connection and maintenance easier to find, while search reaches every setting and keeps unsaved edits.
- History moves date and format filters behind More filters. Sites uses an aligned directory, and Sign-ins shows one import method at a time.
- Subscriptions puts the channel link first. Browser extension keeps connection actions in view and places technical details under an expandable section.

### Fixed

- A title filter built from nested repeats of something repeated zero times, like `(?:(?:(?:a{0}){256}){256}){256}`, could take 10 seconds to check, and one more level of nesting ran for minutes. Every save, settings import and app start paid that again. It's now checked instantly and matches the same titles it always did.
- If Astra crashed or closed for a self-update while a slow title filter was still running, the helper process checking that filter could keep running on its own, using a full CPU core. In the installed app it also held the program file open, so the update couldn't replace it and failed. Windows now ends that helper whenever Astra exits, however it exits.
- A title filter that kept running out of time made every title after it wait a full second, plus the time to restart the helper process, so a scan of a big channel could crawl. If the helper couldn't start at all, each title could wait up to a minute. Now three timeouts in a row on one pattern, or one failed start, make the following titles skip right away for two minutes, and they're tried again on the next scan. A title that ran out of time is remembered and skipped quickly for a day before it gets another real try, so a few slow titles at the top of a channel can't keep the rest from being checked.
- A filename template could still create a folder Windows reserves when a number filled in the rest of the name. `LPT%(playlist_index)s` made a folder called LPT1 on a playlist with fewer than ten videos, and Explorer can't open or delete that. The same went for a missing field's fallback sitting next to a number, like `%(album|COM)s%(track_number)s`. Settings now refuses those templates when you save. `Season %(season_number)s` and other names with words or padding around the number still work.
- Subscription title patterns are saved exactly as you type them. Spaces at either end used to be trimmed, so ` live ` quietly became `live` and started matching titles like "Delivery day". A pattern of only spaces still counts as no filter.
- Importing a settings bundle that would push you past 32 site profiles is refused before anything touches the disk. It used to create each imported profile's download folder first, then refuse, leaving empty folders behind.
- Ticking Highlight or Chapter in the SponsorBlock settings while the action was Remove made every YouTube download fail, because those two can only be marked. They're now left out of a remove list, and if they're all you ticked, nothing is removed. A category list with only unknown names, like a typo in an imported settings file, used to turn into "every category". It now falls back to the default ones. The new Hook or greeting category is available too.
- Clearing the browser extension IDs removed the browser registry entries under Astra's host name even when another program had registered that name since. Astra now removes an entry only when it still points at one of its own host files, and leaves anything else in place. Uninstalling works the same way now.
- A Firefox extension ID written as a braced UUID, like `{1f0e6f4c-3b5a-4d2e-9c7b-8a6d5e4f3a2b}`, was refused, so a Firefox build using that form was never registered. It's accepted now, alongside the usual `name@domain` form.
- NFO files now match the right video. A video could end up with another video's title, and a playlist got only one NFO, for its last episode, holding the first episode's details. The NFO step also rewrote every NFO in your download folder, including ones you'd edited by hand or that Jellyfin or tinyMediaManager saved. Now each download writes NFOs only for its own files, and Astra leaves alone any NFO it didn't write. Astra's NFOs start with a short comment line, and deleting it keeps Astra from overwriting your edits. NFOs from earlier versions don't have that line, so they're left as they are. Delete one and the next download of that video writes a fresh one.
- Downloads that land straight in your download folder, like a renamed playlist item or a custom template with no folder, don't drop a tvshow.nfo or season.nfo there anymore. Those files made Jellyfin and Kodi treat the whole folder as one show.
- A filename template that ends in a fixed extension, like `%(title)s [%(ext)s].mp4`, makes yt-dlp name the metadata file `Clip [webm].mp4.info.json`. The NFO step only looked for `Clip [webm].info.json`, so those videos got no NFO. It finds both now.
- A title with U+FFFE or U+FFFF in it (two rare invisible characters) no longer produces an NFO that Kodi and Jellyfin refuse to read. A broken or extremely deeply nested info.json is now just skipped, and the rest of the download's NFOs are still written. The same goes for an NFO that can't be saved, say because a media server has it open, and for a video whose length is recorded as infinite.
- Running Astra from source, the browser helper didn't start when the Python or Astra folder path had `&`, `^` or `%` in it, or letters outside your system's old code page, like `C:\Users\José`. Those paths now work, even when System32 isn't on your PATH. The installed app wasn't affected.
- A release build run the documented way, with the venv's Python and no activation, couldn't find Qt's translation compiler. It fell back to the existing translation files with only a warning, so a release could ship with new on-screen text left untranslated. The build now finds the compiler beside that Python, and stops if there's none.
- When a release build failed after the one-file step, it still left `AstraDownloader.exe` at the release path with no checksum file beside it. The exe now waits in the build folder and is moved into place last, together with its checksum.
- The release builder checked that each reviewed package was installed at its pinned version, but not what else was there. A global Python with the pins plus one extra package, or a `PYTHONPATH` folder, could put code in the exe that the license inventory never listed. It now refuses to build outside `.release-venv`, with an unreviewed package installed, or with `PYTHONPATH` or `PYTHONHOME` set.
- The SponsorBlock category names in Settings, like Self-promotion and Recap or preview, stayed in English in the German interface. They're translated now.
- Subtitles now save when your downloads folder is on a different drive from Astra. Before, every transcription there ended with "Unexpected local subtitle error."
- A download that finished but then skipped its subtitles (you turned them off while it waited its turn, the video was moved, or an .srt showed up) no longer ends up marked failed. It stays complete.
- When your subtitle language is one Whisper doesn't know, like "all", or an old code like "iw" for Hebrew, Whisper now works out the language itself instead of finishing with no subtitles.
- Subtitles skipped because the disk was full can be retried once you've freed up some space.
- Switching the Whisper model in Settings while a transcription is running no longer pulls the model out from under it. That transcription finishes with the model it started with.
- The space check before transcribing sizes the temporary audio file from the video's real length now, and checks the drive that file actually goes to. It used to assume every video ran an hour and asked your download drive for room it never needed.
- Setup now updates an outdated Whisper runtime even when the old one still works. It keeps the previous one so Roll back works, and if a new runtime won't run, the old one is put back.
- The progress bar moves while the audio is being prepared for subtitles instead of sitting at zero. Leftovers from a Whisper setup that was cut short are cleaned up the next time Astra starts, and uninstall removes them too.
- Uninstalling a portable copy left ffmpeg's Roll back copy behind. It's removed with everything else now.
- Two extensions pairing at the same moment could leave only one of their IDs saved. Both are kept now.
- With every SponsorBlock category on, the Settings page opened with no category box ticked, the opposite of what was active. It now ticks them all, and reopening the page after an import shows the same boxes as the first time.

### Security

- Any Chrome or Edge extension on the PC could pair itself with Astra and from then on read its private token. Now only the signed Astra Deck .crx build pairs on its own. Any other extension, including Astra Deck loaded unpacked from its release zip, pairs only after you choose Allow extension pairing on the Browser extension page, and only within the next two minutes. That window lets one extension in, and the page names the ID that paired so you can spot one you don't recognize. If saving the ID fails, the page says so instead of reporting a pairing. IDs you've already paired, or pasted in by hand, keep working, so it's worth a look at the Chrome and Edge extension IDs list. Remove any you don't recognize.
- Pair userscript has the same kind of window, and any extension could claim it. The page now names the extension the userscript paired through, which should be your userscript manager. If it isn't, choose Regenerate next to the private token in Settings.

## [2.17.0] (2026-10-07)

### Added

- The test tools now live in a `test` dependency group in `pyproject.toml`, so `pip install -r astra_downloader/requirements.txt --group test` sets up a clean environment that runs the whole suite, and a fresh clone no longer errors on a missing `build` folder.
- Filename templates can now use music and series fields (artist, album, track, track number, disc number, genre, release year, series, season, episode) plus the extractor name, and any field can carry a fallback like `%(playlist_title|Singles)s`. A single video downloaded with a playlist template used to land in a folder called NA. With a fallback it gets the name you chose, and the Settings preview shows which one you'll get.
- A site profile can now name its own `DownloadFolder` and a `MaxConcurrent` limit. The folder sits inside your download folder and gets checked when you save, so a typo, a folder you can't write to or a path that's too long shows up right away instead of on the next download. While a site is at its limit, other sites keep filling the free download slots. Exported settings now include your site profiles too, minus any proxy or network address, which stay on the machine they belong to.
- Subscriptions can now filter what they download. Set a title pattern to include, one to skip and an "uploaded on or after" date in a subscription's delivery settings, then press Preview scan to see which videos a scan would take and why the others would be skipped before anything is queued. Skipped videos aren't recorded as captured, so loosening a filter later lets them through. If a title pattern spends more than a second on one title, that video is skipped for this scan and the next scan tries it again. Existing subscriptions move to the new format with no filters set.
- History now tells you when a downloaded file is missing, or when its drive can't be reached right now, and turns off Show for that row. The entry itself stays, and Show comes back once the file does.
- You can now point Astra Downloader at a webhook in Settings. When a download finishes or fails, or a subscription captures a video, it posts a short JSON message with the same details History shows, so an overnight archive run reports somewhere you'll actually see. It's off until you enter an address. Local and private network addresses are refused, and the address never goes into settings exports or the log. A slow or broken endpoint is tried three times in the background and never holds up a download.
- Paste a single link and a summary card now shows its title, length, top resolution and a size estimate for the type and quality you've picked. If the lookup fails, the card says so, names the likely fix (a sign-in, for example, or Download health) and leaves Add to queue working.
- A download can now wait for a start time. Open More options, tick Start at and pick a time, and the item sits in the queue marked Scheduled while everything after it keeps downloading. The schedule survives a restart, and one that came due while Astra was closed starts as soon as the queue is running. Pausing the queue or cancelling the item still wins. Astra has to be running at that time, since it can't wake a sleeping PC. The local API accepts the same thing as notBeforeUtc, an ISO 8601 time that must include a time zone.
- Local subtitles can now use Whisper base (about 57 MiB) as well as Whisper tiny (about 31 MiB). Settings and the readiness row name the model and its size, and when you switch, the old model keeps working until the new one has downloaded and passed its checksum.
- You can pick the audio track when a video has more than one, which matters on YouTube now that many uploads carry auto-dubbed tracks. Next to the download type there's an audio picker with Automatic, Original and every language the link offers once it's been looked up. A subscription and a site profile (AudioLanguage) can set a language too, and the local API takes it as audioLanguage. A code the API can't read gets a 400 instead of quietly turning into Automatic. If the track you asked for isn't there, Astra downloads the default one instead and the download card says so. History records both the language you asked for and the one you got.
- Astra now follows Windows contrast themes. Turn one on, or switch between them, and the window picks up the system colors right away without a restart. Focus, selection, disabled controls and status bars all stay easy to tell apart.

### Changed

- An ETA that can't be estimated reads "ETA unknown" on the download card, and the Uptime stat says "Off" while the local API is stopped. Both used to show dashes.
- Settings writes every time unit the same way. The live-video retry interval said "seconds" while the subtitle pause beside it said "s", and both now use "s" like the "min" and "MB" fields do.
- `npm run check` collects the Python suite once instead of twice. The README test count is now checked against the suite run itself.
- The check behind `npm run check` now fails if the Python suite gate is narrowed with a flag like `-k`, `--ignore` or `-x`, and names the flag it found.
- The playlist review now calls every row a video, from the checkboxes to the confirmation, and the subscription archive calls every row an item, in English and German.

### Fixed

- Two GUI tests that sometimes failed on a busy machine now drive their Qt timers by hand, so the progress-coalescing and History search checks no longer depend on how fast the machine is.
- The instance listener test waits for the listener to say it has bound and has rejected the untokened command, instead of waiting a fixed few seconds, so a slow machine no longer fails it.
- Kick VODs download again. Kick moved its video API back, so the playback route Astra used for them stopped answering, and every VOD failed with "no video with this id". When that route has nothing, Astra now hands the link to yt-dlp, which handles Kick VODs again.
- When a site asked the queue to slow down, two downloads finishing at the same moment could each start a wake-up timer, and the extra one kept running after the app shut down. The queue now keeps exactly one and closing the app stops it.
- Closing the app now stops the background queue saver as soon as the last queue snapshot is on disk, instead of leaving it idling for a couple of seconds.
- The FFmpeg check on the Download page no longer says the transcription filter is missing on current FFmpeg builds. Newer FFmpeg prints its filter list in a slightly different shape, and the check misread every filter as absent, so working installs showed a repair warning they did not need. The local API's readiness summary now also says plainly that it's advice and never stops a download.
- Importing a settings file whose format version is `true` instead of a number is now refused, the same way the app already treats its own config file.
- The README test-count check skips cleanly on a Windows machine with no Python installed, where the Store's `python` shortcut used to make it fail.
- The sign-in and site notes on the Sites page, and the note shown with a site's failure, now appear in German instead of staying in English.
- When a pasted link is rejected, the German interface now gives the reason in German too, instead of a German sentence that ended in English.
- Keyboard users can now see when a scrolling list has focus, and the highlighted choice in an open drop-down gets a clear accent bar in both themes.
- Screen readers now announce tray notifications, such as a finished or failed download while the window is minimized, the same way they announce status messages in the window.
- Three tests that drive PowerShell (the delayed install folder removal, the taskbar shortcut identity and the update helper parse check) no longer fail on a busy machine just because PowerShell took a while to start. They now wait for the result they check, and only give up after five minutes of nothing.
- The local API answers requests sent to the IPv6 loopback address (`[::1]`) again. The release's web library refused them as an invalid host, and every other host is still turned away exactly as before.
- A status message that changes from a plain hint to a warning or error now gets its proper spacing. Before, the colored bar beside it could cover the first letter.
- The PO provider check on the Download page now shows its German name in the German interface. SABR stays as it is, since it's the name of a YouTube streaming format.

## [2.16.0] (2026-10-06)

### Added

- The Astra Deck userscript can pair with Astra Downloader. A userscript manager has no native messaging and sends no extension origin, so the userscript never got a token and its download buttons stopped at a repair prompt. Open Browser extension, choose **Pair userscript**, then press a download button on YouTube within two minutes. The window answers one request and closes. A web page can't use it, and regenerating the token in Settings unpairs the userscript.
- `AstraDownloader.exe --pair-userscript` opens the same window. When Astra Downloader is already running, the new copy hands the request to it and exits.
- `/health` reports `authorized`, which says whether the token a client sent is the current one. The userscript uses it to notice a regenerated token and pair again.

### Fixed

- The Browser extension page scrolls when the window is short. It used to squeeze the server card, its buttons and the stats row until their text was cut off.

### Security

- The release bundles urllib3 2.8.0 and Werkzeug 3.1.9. urllib3 2.8.0 fixes an HTTPS proxy TLS setting that could be ignored and two ways a chunked response could hang a read or fill memory (CVE-2026-97687, CVE-2026-97688, CVE-2026-97689). Werkzeug 3.1.9 stops `safe_join()` from accepting Windows device names (CVE-2026-102598).

## [2.15.2] (2026-09-12)

### Marketing

- The README now opens with the selected dark share card, so the product and its real Download screen are clear before the installation details.
- The share card no longer carries a release number. It can stay current while version details remain in the badge and release links.
- A documentation check keeps the hero first, allows exactly one reference, verifies its dimensions and rejects version text in its source.

### Fixed

- Immediate queue saves now wait for a deferred queue write to finish. Starting a download while another worker was saving could make the atomic files collide and report a false disk or permissions error.

## [2.15.1] (2026-09-09)

### Documentation and release review

- Release builds now restrict native-library discovery to the reviewed environment. An unrelated ICU library on PATH could be bundled into an otherwise successful build and prevent Qt from loading. Collected native-library origins are checked before packaging proceeds.
- The README now shows the packaged interface and separates installation from portable use. Detailed controls and build instructions live in focused guides.
- Cookie handling and URL filtering are described with their actual limits. Signing and download checks no longer suggest bypassing a security warning by default.
- Original source, artwork and earlier screenshots are retained in a dated concept archive. The existing folded-A icon remains the project identity.
- A bounded offscreen review mode exercises the packaged window in its own profile, saves screenshots and exits. It doesn't pair a browser, install integrations or start downloads.

The fixes below were already on the main branch and are included in this release.

### Security

- Rolling back yt-dlp to a retained copy older than the CVE-2026-55404 fix is
  refused before anything is copied, and the installed yt-dlp is left alone.
  The check used to run after the restore, so it blocked only the pin: the old
  build was already live and the result still reported success.
- The readiness panel now reports an installed yt-dlp that is older than that
  fix, whatever the auto-update setting. The floor previously only stopped you
  naming an old release, so one already on disk stayed in use with no signal.
  A stored pin dropped for being below a floor now says so in the log instead
  of disappearing.
- A proxy password no longer reaches the download card, the queue and history
  files, the browser extension, or a diagnostics payload. A failure through a
  configured proxy names it by scheme, host and port only, and the same
  redaction now covers the proxy arguments in a copied command.
- yt-dlp can no longer be pinned to a release older than the one that fixed
  CVE-2026-55404. Pinning a managed binary is a setting, and it was the one
  place an older yt-dlp could still be asked for by name; the packaged binary
  has carried the fix since it shipped. FFmpeg, Deno and QuickJS already had
  floors. A stored pin below the floor is dropped on load, so the binary
  follows the published release rather than freezing at a version nobody chose.

### Fixed

- A failure notification for a download that later jobs have pushed off the
  Download page now brings its card back into view when you click it. The page
  shows only the newest few finished jobs, so an overnight failure with enough
  activity after it restored the window and highlighted nothing.
- A download whose only reported cause sits in the yt-dlp output rather than
  its final error line is named again. Excluding those causes to stop a
  playlist's private or removed entry from outranking a connection failure
  went too far and left some single-video failures with no reason at all.
- A worldwide copyright block is no longer described as a regional one. It was
  being read as something a proxy could reach, which offered a retry that
  could never work.
- A stale REQUESTS_CA_BUNDLE or CURL_CA_BUNDLE path now falls back to the
  bundled certificates on every route, not only when a proxy is configured.
  First-run setup has no proxy, which was the one place it still failed.
- Rolling back a managed binary is refused for any reason the pin would have
  been refused for, not only a version below the security floor. A retained
  copy that cannot report a readable version no longer goes live first.
- Settings now marks a managed tool whose installed version is below its
  security floor, naming the floor beside the version, on the same page that
  offers Pin and Rollback. The readiness panel already reported it.
- The Settings page no longer prints a detected system proxy's password. A
  Windows proxy entry can carry credentials, and the resolved-address preview
  showed the value verbatim.
- A proxy shown or recorded with an IPv6 address keeps its brackets, so the
  address and its port stay readable.
- A geo-blocked video is no longer reported as permanently gone. YouTube's
  copyright block opens with "Video unavailable", so it was being read as a
  removed video and offered no retry, for a video the proxy and geo settings
  already handle.
- A note about one entry in a playlist no longer decides why the whole
  download failed. A private or removed entry sitting in the output alongside
  a rate limit or a connection error was taken as the cause, which cost the
  download its retry and could pause the whole site for fifteen minutes.
- The browser extension and the local API get the site note again, as a field
  of their own beside the advice. Moving it out of the advice text fixed the
  translation but left every non-desktop consumer with nothing.
- Bilibili's note about region-locked titles is treated as a failure note, so
  it appears on a failure for that site the way the DRM notes do.
- A failure no longer quotes an unrelated note about the site it came from.
  Only a note that explains why a site cannot produce a file is shown, and it
  is now a line of its own, so the advice above it stays translated.
- A stale REQUESTS_CA_BUNDLE or CURL_CA_BUNDLE path pointing at a file that no
  longer exists no longer breaks every request through a proxy. The bundle is
  used when it is there and ignored, with a line in the log, when it is not.
- A DRM-protected video and one the source no longer has are now named as
  themselves instead of producing a generic failure with a retry that can
  never succeed. Where the Sites page already records why a service cannot
  produce a file, that note appears on the failure too. A private video is
  also recognised: yt-dlp's "Sign in if you've been granted access" wording
  had never matched, so it fell through unclassified.
- A site profile's download type now applies to downloads that do not state
  one, so a browser-extension or subscription download for a profiled domain
  uses the audio-only or subtitles-only choice set for that site. It was
  stored and validated but read only by the paste box. A request that does
  state a type still wins, and the Settings help text now says which fields
  work this way.
- The empty server-log card no longer tells you to start a server that is
  already running. With the API up it says there are no events yet and offers
  nothing to start; with it stopped it still offers Start server.
- The Scoop package no longer throws your data away when it updates. It
  installs the portable layout, which keeps state beside the executable, and
  the manifest persisted nothing, so `scoop update` started from an empty
  state root: settings, history, queue, subscriptions and stored sign-ins were
  gone and the managed yt-dlp, FFmpeg and JavaScript runtime were downloaded
  again. A new portable install now keeps all of that in a `data` folder,
  which is what the package persists. It has to be a folder: Scoop hard-links
  a persisted file, and this program replaces its state files rather than
  writing them in place, so listing them one by one looked right and lost the
  data anyway. A portable copy that already keeps its state loose beside the
  executable carries on doing that, so updating in place moves nothing. The
  README documents the Scoop install command, which it had never mentioned.
- A SOCKS proxy no longer breaks Astra's own requests. yt-dlp speaks SOCKS
  natively so downloads always worked, but the library behind the setup,
  update and Kick fetches needs a package this build does not ship, and the
  fallback for those requests is now the direct route they used before, with
  a line in the log saying so.
- A pinned proxy route no longer discards the CA bundle named by
  `REQUESTS_CA_BUNDLE` or `CURL_CA_BUNDLE`. On a proxy that inspects TLS,
  which is the setup this option exists for, that had turned a working fetch
  into a certificate error.
- The proxy and network identity now apply to what Astra fetches for itself.
  Downloads always honoured them because they reach yt-dlp as command-line
  arguments, but the first-run binary setup, the checksum sidecars, the Deno
  archive, the GitHub release API, the version check and the Kick resolver all
  went out on the default route. On a network where the proxy is the only way
  out that was a silent half-outage: downloads worked, setup and updates did
  not, and Kick reported an unreachable network rather than a blocked route.
  Forcing IPv4 or IPv6 and binding a source address now apply to those
  requests as well.

### Changed

- `npm run check` runs the Python suite. Its first gate was called "unit
  tests" and ran only the six Node files, so a red 1,262-test Python suite sat
  behind an "all gates passed" line: nothing in the check command, release
  staging or the build ever executed pytest. There are now nine gates, with
  `node tests` and `python suite` named separately, and a gate whose
  interpreter is missing prints SKIP with the reason instead of a bare exit
  code while still failing the command.

### Fixed

- The test suite no longer expires on its own. A preflight test pinned the
  yt-dlp version to the literal `2026.08.01` and asserted the `/health`
  readiness was `ready`, while the freshness window it is measured against is
  30 days wide and reads the real clock. The fixture went stale on 2026-08-31
  and failed every run after that with `'attention' != 'ready'`, having
  changed nothing. Fresh-outcome fixtures now derive the version from the same
  clock the check reads, and a guard scans every test module for the same
  shape so the next one is caught when it is written rather than a month later.

## [2.15.0] (2026-08-30)

### Added

- **Kick VODs download again.** yt-dlp's own Kick extractor asks an endpoint
  that answers 404 for every VOD created since Kick reworked its site, so a
  pasted VOD link failed with "Unable to download JSON metadata". Astra now
  asks the same playback endpoint Kick's player asks, hands yt-dlp the
  manifest it returns, and keeps the page link on the record and in history.
  The title and length come back from the same call, so the quality picker
  and the saved filename show the real name rather than "manifest.m3u8". A
  refused or deleted VOD fails with a plain reason instead of a 404, and the
  session token in the resolved link never appears in the visible command.

### Fixed

- **Browser impersonation now actually engages for the sites that need it.**
  The site registry named a browser family while yt-dlp reports versioned
  targets such as `Chrome-136`, so the two never matched and the setting did
  nothing. Astra now resolves the family against whatever the installed build
  reports and picks the newest one, and still sends nothing when that family
  is missing, because an unknown target ends the download rather than warning.

## [2.14.0] (2026-08-29)

### Added

- **A Sites page that lists what you can actually download from.** Search the
  full extractor list of the installed yt-dlp, filter it by category, and see
  which sites expect a sign-in before a download fails and tells you. The
  count comes from yt-dlp itself, so it stays honest as yt-dlp is updated.

- **A site registry behind the queue.** Sites that need a referer, a browser
  impersonation target, or specific extractor arguments now get them without
  anyone having to configure it. Everything the registry supplies yields to a
  setting you chose yourself, and an impersonation target the installed yt-dlp
  does not have is dropped rather than passed through, because an unknown
  target kills the download instead of warning about it.

### Changed

- **Release staging is now one transaction.** `npm run release:stage` resolves
  runtime helpers, creates provenance against an isolated candidate, validates
  every release file, then publishes the complete set. A failed helper, hash,
  metadata, inventory, or provenance check leaves the previous files in
  `build/` byte-for-byte unchanged.

- **The repository no longer carries Winget submission manifests.** Releases
  continue through GitHub Releases, with the maintained Scoop manifest for
  package-manager installs.

### Fixed

- **A sign-in from the browser extension now works on sites other than
  YouTube.** The cookie bridge filtered every jar through a YouTube and Google
  allowlist and labelled it `youtube`, so cookies sent for any other site were
  discarded on the way in and the jar was refused on the way out. The download
  then ran signed out without saying so. Cookies are now scoped to the site of
  the download they belong to, which is the tighter rule: a Twitch download
  takes Twitch cookies and nothing else, a YouTube download still takes the
  Google account cookies its session actually needs, and anything off-site is
  dropped before it reaches disk.

- **The format probe now sees what the download will see.** A site that needs
  a TLS fingerprint or a referer refused the probe too, so it could report a
  working site as broken.

- **The clipboard link grabber recognises far more sites.** Its host list is
  derived from the site registry instead of being maintained separately, which
  is what let the two drift apart.

- **A failed background download now tells you.** A separate setting controls
  failure notifications and defaults on for existing installs, even when
  completion alerts are off. Hidden or minimized failures show one warning
  with a bounded reason. Clicking it restores Astra Downloader and focuses
  the failed queue card; a later retry can notify again.

- **The local API now describes and enforces its real routes.** Flask accepts
  only canonical loopback Host headers with valid ports. Empty or malformed
  authorities are rejected before a route runs. Browser preflights now list
  the methods registered by the application, including subscription updates
  through PATCH, and no longer advertise an unused PUT method.

- **A routine YouTube warning no longer turns a finished download into a
  failure.** If yt-dlp writes the file and exits normally, Astra now reports it
  as complete. The same warning still explains the failure when no file was
  delivered. A retry with fresh sign-in data also clears the previous run's
  filename, so an old path cannot make an empty retry look successful.

- **Disk space is checked no matter where a download begins.** The desktop
  window, browser extension, and scheduled subscriptions now use the same
  probed-size check before anything enters the queue. API callers receive the
  named `insufficient-disk-space` response instead of a later yt-dlp failure.
  The estimate includes yt-dlp's uncapped final fallback when the requested
  resolution isn't available.

- **Settings bundles keep each subscription's delivery choices.** Audio-only
  mode, format, quality, naming template, output folder, and upgrade checks now
  survive export and import. A folder outside the bundle's own download roots
  is left out and named in the import result.

## [2.13.1] (2026-08-27)

### Fixed

- **The packaged `--version` probe no longer opens a crash dialog.** The
  windowed executable now falls back to its inherited Windows output handle
  when Python exposes an unusable standard-output stream. It still prints the
  exact version for command-line callers, exits cleanly, and never starts Qt.
  Silent installation uses the same safe output path.

## [2.13.0] (2026-08-26)

Astra Deck can talk to this program again. If downloads from the extension have
been failing with "Astra Downloader is not running" while the window was open in
front of you, this is the release that fixes it.

### Fixed

- **A paired extension can read the bearer token again.** Every request Astra
  Deck makes has to carry a token, and there were only two ways to get one:
  native messaging, or an explicit compatibility switch that ships off. On
  Chrome and Edge the native host isn't registered until the extension pairs, so
  a fresh install had no way in. Pairing worked, wrote the extension ID, and
  registered the host, and then the extension still had no token because
  `/health` was only willing to hand one to an origin the switch had already
  blessed. Now `/health` gives the token to any extension that completed
  pairing. That grants nothing new: pairing already puts the ID in the
  native-host allowlist, so the same extension could read the same token over
  the native channel. It just stops the handshake dying when native messaging
  isn't available, which is normal for unpacked installs and for machines where
  policy blocks it. An extension that hasn't paired still gets nothing, and a
  probe that came in over the native channel still gets nothing echoed back.

- **The endpoint challenge is answered instead of ignored.** Before attaching
  your YouTube cookies to a download, Astra Deck sends one random challenge over
  the native channel and the same challenge to `GET /identity`, then refuses to
  send cookies unless both answers match. The point is to prove that the program
  holding the companion port is the one that issued the token, so a process that
  squatted the port and answered `/health` can't collect a signed-in session.
  This program never implemented either half. There was no `/identity` route at
  all, and the native host dropped the challenge field on the floor. So the
  check failed closed every single time and no signed-in download ever carried a
  cookie. Both halves answer now, with an HMAC keyed by the session token, which
  proves possession without putting the token on the wire.

### Changed

- The wire version is now 3. Astra Deck only turns the cookie handoff on for a
  companion at 3 or above, which is what tells it the challenge will be
  answered. The oldest client version this program accepts is unchanged, so an
  older extension keeps working exactly as it did.

## [2.12.0] (2026-08-22)

An audit pass. Nothing here is a new feature; it is a list of things that were
quietly wrong.

### Fixed

- **A history date now filters the way it reads.** The saved-date boxes compare
  what you type against the date stored on each row, as text, and nothing
  checked what you typed. So `2026-8-1` sorted after `2026-08-22` and hid the
  whole list, an American-format date hid it too, and so did half a date on the
  way to typing a whole one. All you saw was the ordinary "no matching
  downloads" panel. Dates are read properly now: one that is not a date is
  ignored, the box it came from is marked, and the page says so. A range whose
  start is after its end says that instead of looking like no results. The API
  had a check, but it accepted `2026-8-1` and then answered 200 with an empty
  page; it does the same thing the window does now.

- **A routine yt-dlp warning no longer decides why a download failed.** yt-dlp
  prints "YouTube is forcing SABR streaming for this client" as a warning on
  ordinary runs. The failure path read the last thirty lines as one string
  after it had already worked out the real cause, so a video that needed a
  sign-in was reported as a SABR limitation: wrong advice, the real message
  thrown away, and no Retry button, because that state has no retry.

- **A retry starts a clean run.** Three things yt-dlp reports about a run were
  never cleared when you retried it. The damaging one meant a first attempt
  that printed the SABR warning and failed could be retried, download the file,
  and be marked failed anyway, in a state with no way out. The other two skipped
  the subtitle generation the retry was for, and left a subscription comparing
  its next upgrade against a height from a run that failed.

- **The cleanup after a download stops deleting files it did not write.** One
  of the four patterns it swept matched `Movie.f1080p.WEB-DL.mp4` when a
  download called `Movie.mp4` finished in the same folder. That is a name a
  person gives a file, in the user's own download folder.

- **A subscription's folder is checked when you set it.** An unusable one used
  to fail on the next scan, and then once per video from then on, while the
  subscription itself looked configured and simply never delivered.

- **Rolling a tool back sticks.** A version check already running against the
  old copy could land after the rollback and put the old version back for an
  hour.

- **The naming-template preview reports the length yt-dlp will write.** It
  parsed the width in a template like `%(title)200.5s` and threw it away, so it
  showed five characters where yt-dlp writes two hundred, and told you a path
  fitted when it did not.

- **Settings tell you what is wrong with a field.** A rejected field turned its
  border a slightly redder shade and the page said "Check the highlighted
  fields before saving." The reason was written where only a screen reader
  could reach it. It is on the field and in the status line now.

- **Exporting settings no longer records a port you never chose.** When the
  configured port is busy, the app picks another one for that session only. An
  export taken in that session wrote the temporary port into the file as your
  setting, and importing it made it permanent.

- **Removing a sign-in cannot leave a cookie jar behind.** If the file could not
  be deleted, the entry was already gone from the index, so the jar stayed on
  disk with nothing listing it and no way to try again.

### Changed

- **A finished download has a More button.** Play, delete the file, copy the
  link, copy the error, download again and view the command were only ever
  reachable by right-clicking the row, with nothing on screen saying so and no
  way to get there from the keyboard.

- **The light theme was derived one colour at a time,** which let an earlier
  substitution be rewritten by a later one. The scrollbar handle ended up the
  same colour as its own hover, and it wore the hover colour at rest. Row hover
  did nothing at all in the light theme, because the hover colour and the card
  behind it both came out white. A cancelled or skipped download rendered like
  a pending one. A row that took the keyboard focus drew nothing. A rejected
  site-profiles document was marked in a way nothing drew.

- **Two light-theme colours were below the contrast floor the dark theme
  clears:** the running-server indicator in the sidebar, and the label on every
  primary button. A checked checkbox drew its focus ring on top of its own
  fill, at 1.5:1.

- **One capitalisation convention.** Ten Title Case strings against 237
  sentence-case ones, six of them naming an action a sentence-case string
  already named. The Sign-ins page labels its username and password boxes
  instead of relying on placeholder text that disappears as you type.

- **The gate meant to keep German complete was never wired up.** It was
  written down, documented as enforced, and read by nothing, so a new English
  string could reach the German window untranslated. It also found eighteen
  German translations keyed on English that no longer exists.

## [2.11.0] (2026-08-22)

### Changed

- **Queue writes no longer stall the window.** Saving the pending queue used
  to serialise and fsync while holding the lock the UI takes twice a second,
  so a slow or encrypted disk showed up as a stuttering window. The snapshot
  still happens under the lock; the write happens on its own thread, and a
  burst of them collapses to the newest since the file is a full snapshot.
  The paths that undo a change when a write fails still write synchronously,
  because an answer that arrives after the lock is released is no use to them.

- **The test suite runs in parallel and is split by domain.** 1,100 tests in
  about 45 seconds instead of 140, across seven modules (download, GUI,
  routes, subscriptions, health, config and build) with the shared fixtures
  in one place. Getting there meant fixing what made the suite depend on the
  order it ran in: process-wide probe caches, the yt-dlp activity registry,
  and several two-second waits on background threads that a busy machine
  could miss.

### Fixed

- **The download-health panel is translated all the way through.** Its row
  names and its ten repair buttons took their text from a lookup, which the
  string extractor cannot read, so they stayed English inside a panel that
  was otherwise fully translated. A German capture of the failing panel now
  proves it, and a test refuses a new repair action that arrives without a
  translatable label.

### Added

- **An archive notices when a video disappears.** A scan that saw the whole
  source and no longer lists a captured video marks it, without deleting
  anything. The record, the file and the claim all survive. A scan that only
  covered its usual window never judges, because an old upload falling out of
  that window is not a deletion. The archive also remembers where each file
  landed, so it can tell you when the copy on disk is gone, and neither state
  causes a silent re-download: Allow again is what reverses either one.

- **Subscriptions became an archive manager.** Each one now carries its own
  destination, format, quality and naming template, so one feed can land in
  its own folder shape while everything else keeps your defaults. An Archive
  view lists what a subscription has captured and lets you allow any item
  through again. That forgets the archive claim and never touches the file
  on disk. A subscription can also be told to re-fetch a video only when the
  site offers a taller one than the copy you already have; it is off by
  default because it costs a lookup per captured video on every scan.
  Existing subscriptions keep behaving exactly as they did.

- **Windows shell integrations.** The taskbar button now carries a jump list
  with "Paste and download" and "Open downloads folder", and both work from a
  cold start because Windows offers them whether or not the app is running.
  Astra Downloader also asks Windows to bring it back after an update reboot,
  so a queue no longer ends silently when the machine restarts overnight.
  Deleting a finished download's file from the queue sends it to the Recycle
  Bin instead of removing it outright.

- **Pin a managed tool, or roll one back.** Settings now lists yt-dlp, ffmpeg,
  Deno, QuickJS and whisper with the version installed, a pin field and a Roll
  back button. Pinning holds a tool where it is, which is the way out of an
  update that removed something you were using. A pin below a tool's stated
  security floor is refused and says which floor and why. Setup keeps the copy
  it replaces, so rolling back has something to go back to, and rolling back
  pins there rather than letting the next update undo it. The pinned version
  and the digest of the bytes on disk both reach the licence inventory.

- **The playlist review edits items, not just prunes them.** Every row in
  Review playlist now carries its own format, quality and file name, with an
  Apply to selected bar for changing them in bulk. Videos a subscription scan
  already captured are marked "In archive" and start unticked, so a re-scan of
  a channel you follow no longer re-fetches what you already have. Rows that
  keep the defaults still queue as one download; only edited rows split off.

- **Four more pre-flight checks, taken from Radarr's list.** Download health
  now also reports whether the download folder exists and accepts a write,
  whether settings and the queue live somewhere an update would erase, how
  many sites are refusing every attempt and for how long, and whether this
  machine's clock has drifted far enough to break certificate checks and
  expire stored sign-ins early. Each has its own repair button, and each
  appears on `/health` too. The clock reading comes off the `Date` header of
  requests the app already makes, so it costs nothing.

- **The original upload wins over YouTube's AI upscale.** YouTube serves
  AI-upscaled renditions that sort above the creator's own file on resolution
  alone. Format preferences carries a new "Prefer the original upload over an
  AI upscale" tick, on by default, that tries the genuine source first and
  falls back to an upscale only when nothing else fits. Verified against the
  pinned yt-dlp with a `--load-info-json` fixture holding both.

- **YouTube pacing now explains the tradeoff.** Settings turns the configured
  pause into per-worker and aggregate hourly estimates at the current
  concurrency, beside yt-dlp's published figures. The first stored YouTube
  sign-in also returns or shows a linked warning about account bans and
  signed-in sessions that can make public videos unplayable.
- **Downloaded release pairs are checked before installation.** When the
  adjacent SHA-256 sidecar is present, a malformed file or digest mismatch
  stops setup with a named integrity error before anything is copied into the
  managed install. This detects mismatched release files; it is not a code
  signature.

### Changed

- **The local API is split by resource.** Download, queue, subscription,
  site-sign-in and system routes now have separate registrars while keeping the
  same dependency contract and HTTP behavior. `create_api` retains the shared
  request guards, error handling and rate-limit state instead of owning all 27
  handlers in one closure.
- **The full-suite floor recognizes the real collection shape.** Running the
  configured test root explicitly still enforces the floor, while intentional
  ignore and deselect filters do not produce a false failure. The terminal
  bucket check now drives the live Download page for every shared terminal
  state instead of checking status labels alone.

- **A green test run now means the full suite ran.** Full runs fail below the
  recorded execution floor and name skipped yt-dlp or Qt groups. Brittle tests
  that searched implementation text now exercise the real UI, API, queue and
  subscription behavior instead.
- **Long translations get their own visual checks.** History, Settings,
  Sign-ins and Subscriptions now render in German and Arabic RTL. Column and
  section labels can grow past their old pixel widths instead of being cut
  off.

## [2.10.0] (2026-08-21)
### Changed

- **The window no longer waits on the disk to write a log line.** Every status
  change wrote to the log file from the main thread, holding a lock every
  worker thread also wanted. Lines are handed to a writer thread now, still in
  order, and the crash log is still written before the process ends.

### Added

- **A Scoop manifest.** `packaging/scoop/astra-downloader.json` installs the
  one-folder build with checkver and autoupdate wired to the release feed. The
  same gate that keeps the winget digest honest now checks the Scoop hash
  against the staged archive, so a manifest naming bytes nobody published
  fails the release.

### Changed

- **Settings groups describe what is in them.** A section headed Language held
  Theme and Language; one headed Tray behavior held the yt-dlp auto-update and
  the clipboard link grabber. With 77 settings the heading is the only
  navigation aid there is, so the yt-dlp update toggle moved to Maintenance,
  clipboard staging got its own group, and the two misnamed headings became
  Appearance and language, and Window and tray.

### Fixed

- **Long names are measured in bytes, which is what Windows counts.** A title
  made of emoji fills a folder or file name four times faster than its
  character count suggests, so a custom output template with a character limit
  bounded nothing and the preview reported a path shorter than the one yt-dlp
  was about to write. Every free-text field in a template is byte-bounded now,
  the preview truncates the way yt-dlp does, and a single folder name over the
  per-name limit is called out instead of being reported as a long path.

- **Native-host extension IDs are validated when they are saved.** The setting
  only trimmed its text, so a hand-edited config could show IDs the browser
  registration would silently drop. What the field stores is now what actually
  gets registered.

## [2.9.0] (2026-08-21)

### Added
- **Status messages now reach screen readers.** Changing a label's text tells
  assistive technology nothing on its own, so a screen-reader user who pressed
  Download and got rejected heard silence. Status labels now raise a Qt
  accessibility alert whenever their text changes, which is WCAG 2.2 SC 4.1.3.
  Repeating an unchanged message stays quiet, so a live preview does not
  interrupt a screen reader on every keystroke.
- **Astra Deck can pair Chrome and Edge itself.** Download buttons in the
  extension used to fail until you pasted the 32-letter ID from
  chrome://extensions: native messaging is the only token channel, and that
  ID was never in the host manifest after a fresh install. The extension now
  posts its ID to a loopback `/pair-extension` route (Origin-bound, no token
  echo). Source runs register a cmd wrapper so the browser can launch the
  native host without a packaged exe.
- **Download health now starts with a useful summary.** Six readiness checks
  stay one click away when everything is ready and open automatically when a
  repair is needed.
- **Less common download controls have a More options section.** Password,
  clip range, and custom file name fields remain available without crowding
  the normal paste-and-download path.

### Changed
- **The download you just started is visible without scrolling.** At the
  standard 1120x760 window an active download's queue row now sits wholly
  inside the page, and reaching it takes no scrolling at all.
- **Every button has its own icon now.** Fifteen of them shared one
  three-lines-and-dots default, which meant Remove and Undo remove were the
  same picture, as were Restore defaults and Undo defaults, and the
  Subscriptions and Settings rail entries. Sixteen new glyphs cover the
  buttons that had none, and the default is back to meaning "unnamed".

- **A subscription scan no longer rewrites the whole archive per candidate.**
  Reserving and queueing each item used to serialize and fsync the entire
  document, up to 20,000 records, twice per candidate, while holding the lock
  the window and `/health` also take. A 50-item scan measured 102 writes and
  598 ms; it now takes 3 writes and 11 ms.
- **The Qt binding is now PySide6 instead of PyQt6.** Astra Downloader's own
  code is MIT, and PyQt6 offered only GPL-3.0 or a paid Riverbank entitlement,
  which left the licence of the shipped executable unsettled. PySide6
  comes from the Qt Company under LGPL-3.0, so the combined binary has a clean
  route. `AstraDownloader-onedir.zip` is the artifact that keeps the Qt
  libraries replaceable, and it ships with every release for that reason. The
  one-file executable grew by about 2.9 MB.

- **Release builds now run on CPython 3.13.** python.org shipped no Windows
  installer after 3.12.10, so the build interpreter had been sitting on a
  branch that gets no more binaries. Running from source still works on 3.11
  and newer. Every `py -3.12` call in the scripts, gates and docs moved with
  it.

- **The release build now uses PyInstaller 6.22.2.** 6.22.1 closed
  GHSA-9fxf-4qw3-ghmr, and 6.22.2 fixed the spurious security-validation error
  a one-file executable raises when it is launched through a Windows symlink or
  junction, which portable copies on mapped folders hit.

- **The reviewed yt-dlp is now 2026.08.19**, the build the managed auto-update
  actually fetches. The extractor smoke runs against it, and against the
  managed executable with the shipped hardening flags, so the wheel and the
  standalone build are both proven before a release.
- **The active queue stays in the first Download viewport.** The primary
  link, media choices, health summary, and first queue row now fit at the
  standard 1120 by 760 window size.
- **Settings actions remain visible while the form scrolls.** Save Changes,
  Restore defaults, and the saved or unsaved status now sit in a fixed action
  bar.
- History, sign-in, and subscription filters use the same bounded surface,
  while cards, status callouts, select menus, scrollbars, and row hover states
  share one clearer visual hierarchy in dark and light themes.
- Playlist review now gives every video a distinct row, readable duration,
  accessible selection label, useful empty state, and a clear queue action.
- Command and diagnostics reviews now keep their copy actions visible, report
  success in place, distinguish primary and secondary actions, and explain
  what their redacted read-only content contains.
- Browser-profile controls no longer crowd the sign-in actions, History uses
  plain missing-value labels, and pagination reads naturally at a glance.
- Recovery messages now use short sentences with direct next steps instead of
  punctuation-heavy fragments across setup, downloads, updates, and sign-ins.

### Fixed
- **A version mismatch with the browser extension says so.** The downloader has
  refused too-old extensions with a named 426 since 2.7.0, but the extension
  reported it as a lost connection and offered to repair a downloader that was
  running fine. Astra Deck now names both directions: an extension older than
  the downloader accepts, and a downloader newer than the extension
  understands.
- **An Add subscription during a scan is saved immediately again.** A scan
  batched its writes across the whole store rather than its own thread, so
  anything else saved while a scan was running reported success with nothing on
  disk.
- **A scan interrupted midway no longer re-queues what it already started.**
  Every claim is written before the first download is queued, so a restart
  matches the restored downloads against their archive entries instead of
  treating them as new.

- **The catch-reason gate now covers handlers that swallow without `pass`.**
  It only examined handlers whose body was nothing but `pass`, so every
  `except Exception: return None` went unread. It now examines any broad
  handler that neither logs, re-raises, nor carries the error into what the
  caller gets back, and 34 more of them say in one line why discarding the
  failure is the right answer there.
- **Provisioning the Deno runtime works again.** Deno publishes its checksum
  as PowerShell `Get-FileHash` output rather than the `sha256sum` layout yt-dlp
  and FFmpeg use, and the parser did not recognise it. The verification refused
  the runtime rather than letting it through, which was the right call, but it
  meant a JavaScript runtime could never be installed from Deno. The sidecar
  parses now, and a digest still has to name the file it belongs to.
- **`npm run check` passes every gate except the release tag.** Staging
  resolves the exact version and SHA-256 that each runtime helper's rolling
  download alias currently points at, records them in the licence policy, and
  the inspection accepts an alias only when a resolved digest accompanies it.
  The licence inventory is down from 18 open issues to none.
- **YouTube downloads no longer send the dead `android_vr` player client.**
  yt-dlp 2026.08.19 403s that client, and auto-update would fetch it while
  argv still listed it last in the token-exempt chain.
- **Cookie jars that make a public YouTube video UNPLAYABLE are named as
  such.** Those logs used to classify as sign-in-required and tell you to
  add cookies. The downloader now retries once without the jar, and the
  recovery copy tells you to skip the YouTube sign-in.
- **A SABR leftover 360p run is no longer marked complete.** yt-dlp exits 0
  after downloading the combined stream; the queue now treats the SABR
  warning as a failure even when progress lines bury it.
- **The Windows system-proxy setting actually saves.** Toggling it and
  clicking Save reported success while the config kept the old value.
- **Keyboard focus stays visible on invalid Settings fields.** The error
  border used to outrank the focus ring.
- **Buttons that change their label now update the name a screen reader
  hears.** Start/Stop server, Pause intake, Saved, and the yt-dlp update
  check used to keep their original accessible name.
- **History export no longer stops at 500 filtered rows.**
- **Clearing a clipboard-staged link lets the same copied URL stage again.**
- **A stale format probe no longer blocks looking up the same URL.**
- **Playlist review now waits for the first-run folder confirmation.**
- **Importing a settings bundle restarts the local API when the port
  changed.** The restore-defaults path already did this.

## [2.8.0] (2026-08-14)

### Added

- **Chrome and Edge can pair from the Browser extension page.** The Astra
  Deck handoff was dead on every Chromium browser: the native-messaging
  host is the only token channel, and the extension-ID setting that
  registration requires had no input anywhere in the GUI. The Extension page
  now takes the ID from chrome://extensions, validates it before it can
  reach a manifest's `allowed_origins`, registers the Chrome and Edge hosts
  immediately on save, and revokes them when cleared. Firefox remains
  registered automatically.
- **A playlist can be reviewed before anything downloads.** A pasted playlist
  URL shows a Review playlist button that previews the items and lets you
  select which ones to queue; only the committed selection enters the queue.
- **Every job can show the exact command it ran.** The queue context menu's
  "View yt-dlp command" opens the argv the job executed with credentials,
  tokens, PO tokens, and cookie paths redacted, and the redacted diagnostics
  bundle carries the same command line for recent finished jobs.
- **Progress names the pipeline step.** Queue rows report fetching metadata,
  downloading, merging, extracting, embedding metadata, and generating
  subtitles as distinct stages, and `/queue` and `/status/<id>` expose the
  step so the extension can show it too.

### Changed

- **HTTP dependency floors raised and certifi declared.** Werkzeug's floor
  moves to 3.1.8 (quoted list-header parsing, Transfer-Encoding as a set,
  host validation, empty `Request.host` on an invalid header), requests to
  the maintained 2.34 line, and certifi (a trust store, not a library) is
  now declared explicitly instead of riding transitively at whatever version
  the resolver picked. The dependency-policy gate pins all three floors.
- **Deno now has a security floor separate from its runtime floor.** A
  provisioned Deno below 2.8.1 (the release that closes the 2026-05-27
  advisory batch) is refreshed even though yt-dlp would still accept it, and
  the readiness panel names which floor was missed.

### Fixed

- **History no longer deep-copies the subscription archive on every
  refresh.** Merging archive records into the History view copied all
  20,000 possible records (nested payloads included) under the store lock,
  on the Qt main thread, per refresh. A scalar projection now copies only
  the eight fields History reads, on both the GUI and `/history` paths.
- **Icons render sharp on scaled displays.** Every line icon was an 18-pixel
  bitmap upscaled by Qt at 125/150/200 % display scaling. The backing pixmap
  is now allocated at the device pixel ratio, so strokes stay crisp.
- **The completion counter and shutdown cancellation are thread-safe.** The
  session's completed-downloads tally was a bare increment shared by all
  worker threads (losing counts under contention), and shutdown mutated
  download records outside the manager lock while workers wrote the same
  fields under it. Both now hold the lock; a 48-download, 8-thread hammer
  test requires an exact tally.
- **Windows system binaries are invoked by absolute path, with timeouts.**
  `icacls`, `powershell`, and `schtasks` were spawned by bare name, which
  CreateProcess resolves through the current working directory before PATH.
  and the icacls call is the one that applies the cookie jar's owner-only
  ACL. All six sites now resolve through `%SystemRoot%\System32`, every
  `subprocess.run` in the package carries a timeout, and a test pins both
  properties so a bare-name spawn cannot come back.
- **Status messages carry a visible tone.** "Download queue is full" used to
  render in the same grey as "Clip ranges apply to a single link" (every
  status label set a `state` property that no stylesheet rule matched. All
  five status surfaces (download, history, sign-ins, subscriptions,
  first-run) now share the settingsStatus tone convention, so an error is
  red, a success green, and a warning amber, with a test that fails when a
  tone value gains no matching stylesheet rule.
- **Concurrent subscription scans are capped.** Requesting a scan spawned an
  unbounded thread per subscription, each running its own yt-dlp probe) at
  the 100-subscription cap, "Scan now" down the list could hold 100
  concurrent processes. A bounded gate now allows two at a time; the rest
  wait their turn and none are dropped.
- **The winget manifest digest is generated, and the gate compares it.** The
  2.7.0 manifest carried an `InstallerSha256` that matched no artifact in
  existence, and `check:versions` only confirmed it was 64 hex digits.
  `npm run release:stage` now writes the staged executable's digest into the
  manifest, and the version gate fails when the two differ.
- GUI tests now default to Qt's offscreen platform, with an explicit
  `ASTRA_DOWNLOADER_ALLOW_ONSCREEN=1` opt-out for native-display checks.
- A JavaScript-runtime version-parser fault is no longer reported as a probe
  failure: only the subprocess call sits inside the probe's exception
  handler, so a parser bug surfaces loudly instead of masquerading as
  `runtime-probe-failed`.

## [2.7.0] (2026-08-11)

### Changed

- **yt-dlp capability gaps are now covered.** Subtitle requests can exclude
  live chat and translated catalogues, pause between tracks, and use the
  safer JavaScript and color argv defaults; format sorting prefers richer and
  original-language audio, while the clip controls add URL-relative and
  last-30-second selectors.
- **Release dependencies now follow the current secure graph.** PyInstaller,
  curl_cffi, certifi, PyQt6_sip, cffi, and packaging are refreshed; curl_cffi's
  CLI-only Rich stack is no longer carried by the release environment, while
  Qt 6.11.1 and setuptools 83 remain deliberately held.

### Fixed

- **The download cookie cap matches the store that accepts them.** `/download`
  truncated to a hardcoded 200 while the sign-in store keeps 400, so a jar the
  store held whole was halved on the way to yt-dlp and the only symptom was a
  failed sign-in. The bound is now the store's, and a truncated request says so
  in its response.
- **Subscription schedules no longer drift.** The next scan is anchored to when
  the previous one started rather than when it finished, so a two-minute scan on
  an hourly subscription no longer slips about 48 minutes a day; a scan that
  outruns its own interval still schedules forward instead of queueing a
  backlog.
- **A retry-exhausted candidate reads one archive entry.** It deep-copied the
  entire 20,000-entry archive under the store lock, once per candidate, to read
  two fields.
- **Expired recovery-precondition entries are dropped.** The cache kept one
  entry per URL for the life of a process that runs for days.
- **The local API version is a contract rather than a number.** `/health` now
  advertises the oldest client wire version this build serves, and a client that
  sends `X-MDL-Api` below it gets a named 426 with a remediation instead of
  drifting into wrong answers. A client that sends no version (which is every
  shipped Astra Deck today) is served exactly as before.

- **A release carries a lock file and an SBOM.** `npm run release:provenance`
  writes a CycloneDX 1.6 document carrying the fields CISA's 2026 minimum
  elements require, and a PEP 751 `pylock.toml` resolved against PyPI with a
  SHA-256 for every wheel and sdist. Staging now refuses to proceed when either
  is missing or when the SBOM describes a different binary, so a release cannot
  ship last build's inventory beside a fresh executable.

- **Downloads can inherit the proxy Windows is configured with.** A Settings
  option, off by default, reads the per-user WinINET configuration and shows the
  resolved value before you save it. A proxy typed by hand always wins, a
  disabled proxy is never read from a stale registry value, and the option stays
  out of settings bundles because it describes one machine's network.

- **A download can carry its own file name.** "Save as" on the Download page,
  and `outputName` through the local API, name a single download's output; the
  extension is still added by yt-dlp. The name is a stem, never a path: folder
  separators, drive letters, `..`, `%` template syntax, control characters and
  Windows reserved device names are refused rather than sanitized, the resolved
  path is proved to stay inside the download folder, and a name is re-checked
  when the durable queue is restored so an older build's record cannot become an
  output path after a restart.

- **`npm run check` reports every gate.** The `&&` chain meant the first red
  gate hid the six behind it; a runner now executes all of them, prints a
  per-gate PASS/FAIL summary, and treats a gate that cannot be spawned as a
  failure rather than a skip.
- **Five dependency licences resolved from their embedded texts.** `blinker`
  (MIT), `colorama`, `itsdangerous`, `jinja2` (BSD-3-Clause) and `packaging`
  (Apache-2.0 branch of its dual licence) declared their licence only through a
  trove classifier, which the resolver deliberately refuses to guess from. Each
  now carries a reviewed policy entry citing the wheel's own licence file.
- **The version gate fails when a version was never tagged.** Five version
  sources agreeing with each other said nothing about whether that version ever
  reached a user.

- **History is now a durable, visible record.** Settings controls its local
  retention cap, the History page shows the active limit and searches URLs,
  subscription archive rows appear without duplicate URLs, and `/history?url=`
  reports an exact cross-store lookup.
- **Media-server sidecars are opt-in.** Completed downloads can convert
  yt-dlp metadata into Kodi/Jellyfin-compatible item NFO files and channel
  `tvshow.nfo`/`season.nfo` files with stable provider IDs.
- **Download pre-flight names known failure causes.** The Download page and
  `/health` now classify stale yt-dlp, missing JavaScript runtime, FFmpeg
  security/filter gaps, expired sign-ins, anonymous GitHub API exhaustion, and
  token-provider failures, with a safe action for each condition.
- **Native browser pairing now covers the Chromium family safely.** Chrome,
  Edge, Brave, Vivaldi, Opera and Chromium receive their own per-user
  registry roots, while Chrome and Firefox extension IDs are validated before
  they enter a native-host manifest.
- **Output-template diagnostics now follow the download path.** Literal `%%`
  fields stay literal, Windows-safe filename sanitization and reserved names
  are previewed, and MAX_PATH is checked against the private staging prefix as
  well as the finished-file destination. The local Whisper model URL is pinned
  to its reviewed Hugging Face revision.
- **Settings controls are clearer to assistive technology.** Browse buttons
  identify their destination, and the site-profile editor contributes safe
  names, domains and format values to Settings search without indexing proxy
  credentials.
- **Companion self-update handoff is more observable.** The production path
  records a verified digest as activation-pending before the detached helper
  takes over, and the helper rechecks fast health probes when a process exits
  during the `Wait-Process` handoff race.
- **SponsorBlock now carries visible attribution.** The optional Settings
  control links to SponsorBlock and identifies its CC BY-NC-SA 4.0 data/API
  alongside Astra Downloader's MIT licence.
- **Empty pages now explain the next action.** History, subscriptions,
  sign-ins, and the browser-extension log offer a useful recovery or setup
  action instead of leaving a blank panel.
- **The companion UI render harness now covers focus, DPI, locales, and recovery states.**
  It renders the bundled locale set, 1x/1.25x/2x scale fixtures, genuine empty
  states, filters, pagination, queue recovery, format probing, and invalid settings.
- **The default pytest command now preserves its own result summary.** Tests
  use an ignored project-local base directory, so stale account-wide temp
  permissions cannot replace a green run with a teardown traceback.
- **The Qt companion shell is split by page boundary.** Download, History,
  Sign-ins, Subscriptions, Browser extension, and Settings builders now live in
  focused mixin modules, while shared visual primitives and the injected core
  contract remain centralized. Cross-module translation discovery keeps the
  German catalogue complete across all 759 companion strings.
- **Safety regressions now test observable behavior.** Download argv policy,
  CORS size rejection, queue-idle refresh, folder-picker watchdogs, settings
  recovery, and window teardown are exercised through calls and fixtures rather
  than line-sensitive function-source inspection.
- **Companion translation extraction now follows the UI boundary.** Qt setter
  roots, constant picker loops, tray/dialog copy, and dynamic status templates
  are catalogued together; the shipped German catalogue remains complete and
  the translation gate now covers 759 companion strings.
- **The language picker now advertises only usable translations.** English and
  German clear the 80% coverage floor; partial catalogues remain available for
  legacy configurations and RTL compatibility, but are no longer presented as
  finished choices. The translation gate enforces the same floor for advertised
  locales.
- **The companion now follows light and dark system themes.** The new Theme
  setting supports system, light, and dark modes; native title bars, controls,
  inline status colors, generated icons, and the hidden render harness all
  track the selected scheme.
- **Undo snapshots survive restarts.** History clears, sign-in and subscription
  removals, settings imports, and Restore defaults now persist adjacent recovery
  journals; the companion restores their affordances on launch and cleans up
  snapshots only after a successful undo.
- **Interactive control boundaries now meet the non-text contrast floor.**
  Resting, disabled, hover, input, menu, text-edit, ghost-button, and
  checkbox boundaries are declared against their actual stylesheet fills.
- **Download options reflow at the minimum window size.** Profile, media,
  destination, and clip controls use readable rows inside a scrollable page;
  the headless large-font fixture now checks their bounds, overlap, and text.
- **Local transcription uses a verified whisper.cpp sidecar.** Setup now fetches
  the pinned CLI and sibling DLLs, probes the SRT capability, and reports a
  missing runtime before a job starts; successful media stays complete when
  subtitle generation fails, with a retry that regenerates only the SRT.
- **Local transcription follows the current whisper.cpp release.** The pinned
  v1.9.2 sidecar is checksum-verified, SRT output splits on words, and the
  CLI thread count follows the host CPU count within a safe bound.
- **Repeated site refusals now open a per-domain circuit.** Three consecutive
  bot/sign-in or HTTP 403 failures pause later items for that registrable
  domain, keep other hosts flowing, and show the retry countdown in the queue.
- **Windows subtitle filter paths are escaped at both parser levels.** The
  legacy FFmpeg argument builder now emits the doubled escaping required for
  drive letters and filter punctuation.
- **Portable mode follows the executable layout.** The one-folder archive
  carries a marker, installed copies remain rooted in `%LOCALAPPDATA%`,
  one-folder builds refuse unsafe self-relocation, and portable instance
  control plus uninstall cleanup are isolated to their own data root.
- **YouTube downloads no longer route through the unusable bgutil branch.**
  Plugin loading stays disabled, every extraction uses the verified
  token-exempt client chain, and `/health` no longer claims that a reachable
  external provider can affect downloads.
- **Keyboard traversal now leaves hidden navigation and the Site-profiles
  editor.** The page stack no longer traps focus in its hidden tab bar, and
  Tab in the JSON editor advances through Settings without changing its text.
- **Settings bundles keep machine-local network state local.** Proxy
  credentials, site profiles, network identity and extra output roots are
  excluded on export and ignored on import; the Settings status now lists the
  names of fields it changed.
- **Every editable setting now reports unsaved changes.** Dirty-state wiring is
  derived from the settings form registry, including all SponsorBlock category
  checkboxes, so newly registered controls cannot silently discard edits.
- **Settings search preserves deliberate visibility.** Clearing a search no
  longer resurrects the unavailable import-undo action or a hidden session
  fallback hint.
- **Retry checks now honor site profiles.** Geo and browser-refusal recovery
  uses the URL's effective profile settings, so a profile-provided workaround
  can actually unlock Retry.
- **Portable uninstall now sweeps the full app state surface.** Stored sign-ins,
  download staging, rotated logs, quarantine copies, cookie probes, legacy
  archive data, and interrupted update/setup artifacts are removed while the
  executable, marker, and downloaded media remain.
- **Live-event waiting is now bounded.** The Settings control describes
  yt-dlp's value as a retry interval, while a never-started event is stopped
  after the overall wait window and can be retried without holding a worker
  slot indefinitely.
- **Local transcription is bounded and low priority.** whisper.cpp runs under
  an independent single-job gate with a shared timeout, an exact-child
  watchdog, below-normal process priority, and real `-pp` progress; a timeout
  leaves the downloaded media complete and subtitle retryable.
- **Local transcription scratch now stays out of download folders.** WAV and
  intermediate SRT files use the managed per-download staging directory, with
  a conservative disk-space preflight before either helper starts.
- **Release artifacts now share build provenance.** The one-folder archive carries
  the same version and one-file analysis ID as the executable metadata; staging
  rejects mismatches and builds remove stale root artifacts first.
- **The winget manifest now follows the shipped version gate.** Its directory,
  package fields, release links, and installer checksum target v2.6.0 together.
- **The companion license gate now enforces its inspection.** Release-scoped
  components are checked for resolved licenses, policy decisions, obligations,
  pinned runtime downloads and artifact linkage; unresolved inventory fails the
  gate and is covered by a planted-component regression test.
- **Download staging is now volume-aware and self-cleaning.** Known-size
  preflight names a short output or staging volume; failed and cancelled jobs
  remove private scratch data, and startup removes orphaned staging IDs while
  preserving recovered queue work.
- **Companion updates are throttled and recoverable.** The `/update` endpoint
  now rate-limits and backs off after failures, startup removes orphaned update
  artifacts, failed scheduling records a terminal state, and update markers
  use UTC plus durable replacement semantics.
- **Subscription probes now participate in yt-dlp activity tracking.** The
  updater sees live scans and other yt-dlp probes through the shared activity
  view, and startup removes fresh probe/import cookie jars left by an abrupt
  exit.
- **Config recovery now handles non-finite JSON numbers safely.** Invalid
  numeric settings fall back to bounded defaults, malformed bundles return a
  validation error, and documents rejected by sanitization are quarantined
  before a clean config is saved.
- **Managed binaries install only after verification.** yt-dlp, QuickJS and
  the Whisper model now download into disposable sibling paths, verify there,
  and replace the active binary only after the checksum passes.
- **Config files are forward-compatible and versioned.** A schema marker is
  written to `config.json`, and settings from newer builds survive an older
  build's load/save cycle with a visible recovery log entry.
- **Health checks are bounded and coalesced.** Failed executable probes now
  honor their TTL, concurrent cold requests share one probe, and `/health`
  has its own burst limit with `Retry-After` guidance.
- **Recovery checks no longer probe from the GUI or queue lock.** Runtime and
  browser-impersonation results are published by the background readiness
  worker, while retry/status refreshes consume the cached snapshot.
- **Legacy health-token echo requires an extension origin.** Compatibility
  responses no longer reveal the bearer token to origin-less local callers;
  only normalized origins in the configured allowlist can receive it.
- **Restored server credentials take effect immediately.** API authentication
  and legacy health-token settings are read from the live config on each
  request, so restoring `config.json` no longer requires a process restart.
- **Subscription state no longer loses over-limit history on load.** Extra
  records are preserved and reported, archive-key migrations keep the
  highest-priority collision, and deliberate archive trimming is logged.
- **Subscription and pending-queue schemas migrate forward safely.** Missing
  and older schema markers are normalized on the next save, while newer files
  stay untouched and report the required Astra Downloader version instead of
  masquerading as a disk-space failure.
- **API failures keep the JSON contract.** Oversized requests and unexpected
  handler errors now carry the same CORS, cache, and security headers as normal
  responses, are logged for recovery, and subscription persistence failures
  return a retryable 503 with a distinct code.
- **Cookie-less live retries reset their failure state.** A successful retry no
  longer leaves stale rate-limit advice or host backoff behind, and a retry
  that exits cleanly without writing media is reported as `skipped`.
- **Failed sign-in removal is now non-destructive.** If the site-login index
  cannot be rewritten, the stored credentials and index entry remain available
  instead of being silently split apart.
- **Subscription scans now stop and coalesce cleanly.** Shutdown interrupts
  candidate intake, timed-out scheduler joins are logged, concurrent manual
  requests share one scan, scan-thread exceptions are recorded, and the scan
  endpoint has a bounded retry window.

## [2.6.0] (2026-08-09)

### Added

- **Local subtitles fill the missing-track gap.** An opt-in, checksum-pinned
  multilingual Whisper model is provisioned during setup, and successful video
  downloads with no subtitle track can now produce a cancellable SRT sidecar.
- **The release build has an antivirus fallback.** It now emits a normal
  one-folder zip with its own SHA-256 sidecar alongside the one-file executable.
- **Subscription archive scans avoid document-sized rollback copies.** Failed
  mutations now restore only touched entries. On this Windows 11 / CPython
  3.12.10 machine, a 50-candidate scan against 20,000 archive entries fell
  from a 20.66 s median before the change to 3.20 s after it (103 JSON writes
  in each run).
- **First launch is guided from the Download page.** Missing managed tools
  provision there, the video destination is confirmed once, and the welcome
  panel links directly to browser-extension pairing.

## [2.5.0] (2026-08-06)

### Added

- **Metadata probes use the download identity.** Format lookups, playlist
  previews and subscription scans now carry the configured proxy, browser
  impersonation and the target site's stored sign-in. Probe cookie jars are
  scoped by the same site check as downloads and removed after the probe.
- **Subscription retries are bounded.** Failed candidates now back off with
  increasing delays, stop after three attempts with the title and last error
  shown on the subscription row, and get a fresh budget when the user starts
  a manual rescan.
- **Subscription and update state recover safely.** Future scan times are
  clamped, load-time archive trimming keeps live claims, and an abandoned
  companion activation is marked failed after its timeout so it can be retried.
- **Translation catalogues track every companion UI string.** The checked-in
  source catalogues now cover all 448 extracted strings across all 11 locales,
  including download and health recovery guidance, tooltips and accessibility
  labels; the translation gate fails when generated keys drift from the code.
- **Update and archive keys reject ambiguity.** Checksum sidecars must identify
  the requested asset, long URL-only subscription keys use a bounded digest,
  and uninstall clears the integration stamp so a same-version reinstall
  restores its registrations.
- **Downloads follow the Windows Videos known folder.** Redirected Videos
  locations are used for new defaults, with `~/Videos` retained as the
  fail-safe fallback; existing saved paths remain untouched.
- **Diagnostics survive restarts and can leave the app safely.** The persisted
  log tail seeds the in-memory view, the diagnostics dialog can save its
  redacted JSON payload, and the log header can reveal the server log file.
- **Subscriptions and sign-ins are searchable.** Both lists now debounce text
  search and expose their useful state filters, including disabled/failing
  subscriptions and expired or missing cookie jars.
- **Stored sign-ins can be tested.** Each sign-in row now runs a bounded,
  metadata-only yt-dlp probe against its own site, cleans the temporary jar,
  and leaves a plain-language pass/fail marker on the page.
- **Known download sizes are checked before transfer.** A format probe now
  estimates muxed or split media size and refuses a quick download when the
  destination volume cannot hold it; setup applies the same fail-closed check
  before fetching the ffmpeg archive.
- **Background work says what it is doing.** Server startup now prepares ports
  off the GUI thread and reports a starting state, history distinguishes an
  unreadable store from an empty one, subscription rows show active scans, and
  format probing tells the user when it is looking up available formats.
- **Window state and destructive actions are recoverable.** The companion
  restores its last page, geometry and maximised state; sign-in, subscription
  and settings-bundle changes have one-step undo; and closing reports how many
  active downloads it is about to cancel.
- **Settings are easier to navigate and recover.** Search now narrows the
  form to matching controls and groups, Language and Import and export have
  dedicated sections, and one action restores editable settings to their
  shipped defaults while reporting what changed.
- **Site sign-ins can use credentials when cookies cannot.** Username/password
  sign-ins are stored in protected per-site files, never returned through the
  API or diagnostics surfaces, and are used as a cookie fallback for yt-dlp;
  the download page also exposes a one-link video password. Chromium browser
  readers are marked as likely unreadable on Windows 127+ before import.
- **Intermediate files stay out of the destination.** yt-dlp now stages partial
  and merge files in a stable per-download folder, cleans it after success, and
  reuses it after a restart so failed downloads can resume. The existing
  "Keep intermediate files" setting stages them beside the output for diagnosis.
- **Network-path workarounds are opt-in.** Settings can force an IP family, bind
  a source address, supply a geo X-Forwarded-For value, or use a verification-
  only proxy; 403 and geo-restriction failures now name the matching remedy.
- **Site profiles are URL-aware.** Named domain profiles can set output format,
  quality, impersonation, proxy and request pacing defaults; matching happens
  when a link is pasted, with an explicit one-off profile or no-profile choice.
- **Archive output is opt-in.** Settings can write info JSON, descriptions and
  thumbnails beside media, split chapters into files, start live streams from
  the beginning, or wait a bounded interval for a scheduled live event.
- **Filename templates explain their risks.** Settings renders an example,
  rejects reserved Windows names and overlong rendered paths, and enables
  yt-dlp's Windows filename sanitization.
- **Portable and scripted distribution paths exist.** `--portable` keeps
  application state and managed helpers beside the executable without machine
  integrations; `--install` performs the normal per-user install without
  opening the GUI, and a validated winget manifest is checked in.
- **Throttle recovery is scoped to the host.** HTTP 429 and throttle failures
  pause only the registrable domain that returned them, honour a bounded
  Retry-After hint with optional jitter, keep other sites moving, and show the
  remaining wait directly on the download card.
- **Stall failures keep their cause.** A wedged download or cookie-less retry
  now preserves the specific stall message alongside its network recovery code.

- **Choose which subtitles you get.** Subtitle tracks come from two
  catalogues (the ones a creator wrote and the machine transcript) and the
  app always asked for both. You can now ask for creator subtitles only, the
  auto-generated ones only, or the creator's with auto-generated as a fallback
  (which is what it has always done). Measured against the installed yt-dlp:
  sending both flags never produced two files for one language, so the old
  behaviour was already the fallback preference and what was actually missing
  was the ability to exclude a kind.
- **Subtitles as a download type.** Pick Subtitles beside Video and Audio to
  fetch the tracks without the media. The format and quality pickers are
  disabled for it, since neither describes a subtitle, and the page states
  which languages and format the job will use.
- **Normalise subtitles to one format.** SRT, WebVTT, ASS or LRC, or leave the
  site's own format alone.
- **Pick subtitle languages from a list.** Twelve common languages have
  checkboxes; the field beside them still accepts any code yt-dlp knows, and a
  code with no checkbox is never dropped when you untick another.

- **A JavaScript runtime the app can fetch for itself.** YouTube needs one,
  and until now the only one setup could obtain was Deno. A 40 MB archive
  whose download is the part of setup most likely to fail, leaving the install
  with no runtime and every YouTube download broken. QuickJS is 2 MB, yt-dlp
  accepts it, and it is now the automatic fallback. Verified end to end
  against yt-dlp 2026.08.04: a real YouTube download completes with QuickJS
  as the only enabled runtime. Deno stays the first choice when it is
  available, matching yt-dlp's own priority; QuickJS is also selectable
  outright in Settings.

- **The German translation is actually complete, and the rest are measured.**
  The catalogue's source list was a hand-written tuple of 21 strings against a
  window that shows 219, and nothing connected the two. So every string added
  after the tuple was written never reached a translator, while the
  catalogues reported themselves finished. The strings are now extracted from
  the GUI's syntax tree, `npm run check` fails when one reaches the UI without
  reaching the catalogues, and German is complete at 219/219 with the render
  scenario asserting translated copy on all six pages rather than the
  navigation rail alone. The nine remaining locales still declare only their
  five navigation strings; that gap is now visible and reported per locale
  instead of hidden.
- **Export and import settings.** A single versioned JSON bundle carries
  settings and subscriptions, so an install can be moved to another machine
  and a config you cannot open can be restored without hand-editing JSON. The
  import validates the file, refuses one written by a newer version, puts
  every value through the same normaliser the live config uses, and then
  reports which settings actually changed.

  Stored sign-ins are listed by site but never exported. Cookie values do not
  leave their jar files (that is the store's stated contract) so the bundle
  names the sites you will need to sign in to again rather than carrying the
  sessions. There is deliberately no option to include them. The local API
  token is left out for the same reason: it is a working credential, and a
  bundle is the kind of file people email to themselves.
- **Progress on the taskbar button.** A download runs for minutes and the
  window is usually not what the user is looking at, so the queue's overall
  progress now shows on the taskbar. Several downloads reduce to percent of
  all the work rather than a count of finished ones. Qt 6 dropped
  QtWinExtras, so this talks to the shell's own interface; where that is
  unavailable there is simply no bar.
- **A completion notification can be clicked.** Clicking it raises the window
  and shows the finished file.
- **Right-click a finished download** to play it, show it in the folder, copy
  its link, or stage it for downloading again.

### Changed

- **"Show" now selects the file rather than opening its folder.** In a busy
  Downloads folder the old behaviour still left the user hunting for what had
  just finished.
- **The app claims an explicit taskbar identity.** Without one Windows guesses
  from the executable path, which is what makes a pinned shortcut open a
  second, separate taskbar button, and it is also the identity notifications
  are attributed to.
- The "Embed subtitles" checkbox is now "Download subtitles", which is what it
  does. It fetches sidecar tracks as well as embedding them.

### Fixed

- **A subtitles-only download reports the file it wrote.** yt-dlp's
  after-move hook does not fire when the media is skipped, so such a job would
  have finished with nothing to reveal in the folder; the written-subtitle
  line is now read instead, and a converted track is named by its new
  extension.
- **An imported setting is no longer undone by the next Save.** The settings
  form is redrawn from the stored config after an import; without that it
  would still be showing the pre-import values, and saving would write them
  straight back over the import.
- **Tests no longer depend on what is installed on the machine running them.**
  `INSTALL_DIR` was redirected for the test run but the runtime paths derived
  from it were not, so a check asserting "no JavaScript runtime is available"
  passed only on a machine that happened to have none.
- **The last positional rollback tuple is gone.** `start_download` reuses a
  waiting-for-sign-in record rather than queueing a duplicate, and restored
  the previous request from a sixteen-field tuple. The same shape as the
  retry defect fixed in 2.4.0. It now names its fields.
- **A failed companion activation no longer pins update checks.** The
  suppression digest is written only after the detached helper verifies an
  active install, so activation and rollback failures can offer the release
  again.
- **Failed downloads now have a durable history.** Every terminal outcome
  carries its status, error code and explanation into History; the status
  filter lists those outcomes, and terminal queue rows offer retry, link and
  error actions where applicable.
- **A forked launch cannot silently downgrade the managed app.** Frozen
  executable relocation now uses byte-verified atomic copying, preserves a
  newer installed binary, and leaves the previous target intact on failure.
- **Release builds now emit `AstraDownloader.exe.sha256`.** The staging lane
  validates the source sidecar against the opened EXE and rechecks the staged
  pair, with no hand-maintained checksum or nonexistent release command.
- **The no-provider YouTube fallback now starts with `visionos`.** The client
  chain is pinned to the 2026-08-08 measurement while keeping the fallback
  explicit for the next yt-dlp extractor drift check.
- **The ffmpeg security floor now covers provisioned snapshots.** Undated
  snapshots remain unknown, while a dated master build is compared against
  the 2026-06-17 floor and an older build is re-fetched through verified setup.
- **Failed yt-dlp updates now back off.** A failed attempt is persisted and
  suppressed for one hour, while successful checks retain the normal 12-hour
  interval.
- **Native-messaging access is revocable and machine-local.** Clearing an
  extension allowlist removes its manifest and registry pointer, and settings
  bundles explicitly report that both native-extension lists are not carried.
- **The impersonation picker no longer blocks first paint.** It starts with
  the saved value and a pending marker, then fills from the deferred readiness
  worker after yt-dlp has been probed off the GUI thread.
- **The no-provider YouTube fallback now starts with `visionos`.** The client
  chain is pinned to the 2026-08-08 measurement while keeping the fallback
  explicit for the next yt-dlp extractor drift check.

## [2.4.0] (2026-08-06)

### Fixed

- **A retry that cannot be saved is put back, not left half-done.** The
  rollback in the sign-in branch of a retry packed fifteen fields and
  restored fourteen, so when the queue write failed the rollback itself
  raised (nothing was restored, the error escaped into the API and the
  window, and the download was stranded waiting for a sign-in with none of it
  written to disk. The lists could disagree because they were positional;
  every rollback now names its fields.
- **A `ytdl://` link works when the app is already open.** The link handler
  built the right command and the window knew how to receive it, but the
  listener in between only recognised three fixed words and dropped anything
  carrying a URL. Clicking such a link with the app running opened nothing and
  queued nothing; it only ever worked from a cold start.
- **Resume on a paused download resumes that download.** It called the
  queue-wide resume, so recovering one item started every paused one.
- **A subscription says when it cannot write its archive.** That failure was
  counted as "already downloaded", which is what a healthy scan with nothing
  new reports) so a channel that had silently stopped downloading looked
  completely up to date. Subscriptions run unattended, which is exactly why
  this needed to be visible.
- **Retry, reorder, pause and resume report on the Download page.** Their only
  feedback went to the log panel on the Browser extension page, so a refused
  action produced no visible response where the button was.
- **Nothing the window scheduled outlives it.** A link typed just before
  closing started a format probe afterwards, spawning a `yt-dlp` the shutdown
  path does not track and leaving it running for up to a minute after quitting.

### Added

- **Imitate a browser.** The bundled yt-dlp can send a real browser's TLS
  fingerprint, which is the usual way past a site that answers 403, and none
  of it was reachable. Settings now lists the targets the installed binary
  actually reports. Off by default, because impersonation can itself provoke
  rate limiting. A target the binary does not have is refused rather than
  passed through. Yt-dlp aborts the whole download on an unknown one.
- **A 403 is its own failure.** It used to fall into "network unreachable",
  whose advice is to check the firewall. It now names the refusal and points
  at the browser setting, and becomes retryable once one is chosen.

### Changed

- **Controls have a boundary you can see.** Input borders measured 1.79:1
  against the page where the accessibility floor for a control outline is
  3:1, and the fill was 1.07:1, so on a bright screen there was nothing
  marking where a field was. Secondary buttons had no background and no
  border, making them indistinguishable from the labels beside them until
  hovered. "Save to" looked exactly like "Clip from". Text contrast was
  measured at the same time and was already fine, so it is unchanged.
- "Start Server", "Stop Server" and "Check yt-dlp Update" are now sentence
  case, matching every other label.

## [2.3.0] (2026-08-06)

### Added

- **The quality picker knows what the link actually offers.** It was a fixed
  ladder that knew nothing about the pasted URL, so you could ask for 2160p
  on a 720p video and learn the truth only from the result. A settled single
  link is now probed off the GUI thread, debounced, and the ladder is cut to
  what the link can serve. A video that tops out below the lowest rung keeps
  none of them (measured against a real 240p upload, every rung would have
  named a resolution it cannot serve, so Best is the only honest offer. The
  narrowing is undone the moment the URL leaves the box, a probe that lands
  after you have typed on is discarded, and a probe that fails says nothing.
- **Codec and frame-rate preference, as `--format-sort`.** The picker is a
  resolution ladder and could not express "1080p H.264, never AV1". Three
  settings now compile into one sort. Resolution always leads it: yt-dlp puts
  the fields it is given ahead of its own defaults, so a bare codec
  preference reorders across resolutions) verified against the installed
  binary, `--format-sort vcodec:h264` on a 4K source selects 1080p. The MP4
  container remains a hard H.264 + AAC constraint; these order what it leaves
  open, and the defaults send no flag at all.
- **Playlist bounds.** A pasted playlist queued everything it contained.
  Settings can now cap the item count and filter by upload date and by item
  duration. The way a channel's shorts or its multi-hour streams get left
  behind. They apply only to a run that walks a playlist, so a bound meant
  for a playlist never silently skips the one video you asked for.
  `--download-archive` stays out: the subscription archive keys are this
  project's answer to "already seen", and a second one would make a
  deliberate re-download report "already downloaded" and do nothing.
- **A right-to-left locale is rendered in the smoke set.** Arabic is
  advertised and flips the whole layout, and nothing had ever rendered it, so
  no gate could see what mirroring did to a page. The new scenario pins that
  the hero row reverses and the navigation rail moves to the right half.

### Fixed

- **A quarantined yt-dlp or ffmpeg is re-fetched instead of trusted.**
  Antivirus removing them is the largest single support burden for
  downloaders of this shape, and the damaging case is not removal but a
  quarantine that leaves a zero-byte stub behind. Every gate was an existence
  check, which a stub satisfies, so launch skipped setup, setup reported
  "already installed", and the first download failed with WinError 193 and no
  explanation. A managed binary is now classified against a size floor, and a
  damaged one is re-fetched while the log and the readiness row say antivirus
  may be responsible and name the directory to exclude.
- **A SABR-only link says what it cannot honour, before the run.** yt-dlp
  ignores clip ranges, the bandwidth cap and concurrent fragments on a SABR
  stream, so a clip range typed against one was accepted and quietly produced
  the whole video. Such a link is now recognised from the format probe, its
  clip fields are disabled, and the hint names all three voided options. One
  ordinary format is enough to be unlimited. That format is what gets
  downloaded, so nothing is void.

### Changed

- The translation builder reports per-locale coverage. A missing entry is
  written out as its own English source, which Qt needs for a clean fallback
  but which also made an empty catalogue indistinguishable from a finished
  one: nine advertised locales ship five of twenty-one strings and every
  check passed. The incomplete locales are now named in a test.

## [2.2.0] (2026-08-06)

### Added

- **Throttle recovery, socket timeout and extractor retries.** The only
  transfer controls were a bandwidth cap and a retry count, so a CDN that
  throttled to a trickle ran until the stall watchdog killed it. Settings now
  exposes a throttle floor (below it yt-dlp re-extracts the video rather than
  crawling) plus a socket timeout and a separate retry count for the page
  read that happens before any transfer starts. All three default to off,
  leaving the argv byte-identical until you change something.
- **Request pacing, and an HTTP 429 that says so.** A bandwidth cap does
  nothing about a per-request rate limit. Settings now spaces downloads and
  the requests inside them, with an optional randomised upper bound. A 429 is
  classified as its own failure (previously it fell into the generic
  "network unreachable" bucket, whose advice was to check your firewall) and
  its recovery advice points at the pacing. A paced download now reads
  "waiting 7s" in the queue instead of appearing hung on its last speed.
- **Optional format verification.** yt-dlp can confirm a chosen format is
  actually downloadable before committing to it. Off by default, because it
  costs a request per candidate format.

### Fixed

- **A failure can be retried once you have fixed what it was waiting for.**
  Eight of the thirteen classified failures (missing JavaScript runtime,
  missing FFmpeg, sign-in required) refused Retry with "this failure needs
  its recovery action before it can be retried", and nothing re-checked after
  you performed it. Installing Deno left the download stuck and the only way
  forward was to re-paste the URL. The queue now re-evaluates the actual
  precondition, so Retry appears on the card as soon as it is satisfied, and
  a refusal names what is still missing instead of repeating itself.

### Security

- **yt-dlp no longer loads plugins from your profile.** `--ignore-config`
  stops configuration *files*; plugin directories are a separate mechanism
  with their own defaults, so arbitrary Python under
  `%APPDATA%\yt-dlp\plugins` was imported and executed inside every yt-dlp
  process this app spawns. Verified against the real binary with a marker
  plugin, before and after. `--no-plugin-dirs` and `--no-remote-components`
  are now added at the same process boundary that refuses `--exec` and the
  external downloaders, so an invocation added later cannot forget them.

## [2.1.0] (2026-08-06)

### Security

- **The instance-control port requires the session token.** Any local process
  could send `shutdown` to `127.0.0.1:9752` and force-close the app in the
  middle of a download, or `start` to bring the local API up. Commands now
  carry the token that the HTTP surface already required, and the listener
  drops `SO_REUSEADDR` for `SO_EXCLUSIVEADDRUSE` so a second binder fails
  instead of taking the port.
- **`/health` no longer hands the subscription list to unauthenticated local
  callers.** The endpoint already gated recent log entries behind the bearer
  token; the channel URLs and titles a user follows are the same class of
  thing and now sit behind the same check. The identity and version fields the
  extension needs to discover the server stay open.
- **The yt-dlp process-boundary guard covers the 2026 advisories.** It refused
  the four link-file flags from CVE-2026-55404; it now also refuses `--exec`,
  `--exec-before-download`, the `--netrc` family and every spelling of the
  external-downloader options, with the same long-option abbreviation
  handling. None of these are ever built into an argv. The guard exists to
  catch a future regression that does.

### Added

- **SponsorBlock acts on the categories you choose.** It sent the literal
  `all`, so turning it on to skip sponsors also stripped intros, outros and
  self-promo. Settings now lists the ten yt-dlp categories, defaulting to
  sponsor, self-promotion and interaction reminders; ticking none keeps the
  old all-categories behaviour. Unknown names are dropped rather than passed
  through to the subprocess, and the YouTube-only scoping is unchanged.
- **`ytdl://` and `mediadl://` links download the video they name.** The
  handlers were registered and the URL was thrown away (every such link
  mapped to the literal command "start", so clicking one opened the app and
  queued nothing. The link now goes through the same URL policy a typed link
  does, whether the app was already running or is starting because of it.
  A bare `ytdl://start` still just brings the app up.
- **Send one download somewhere else.** A "Save to" button beside the paste
  box overrides the destination for the next download only; it names the
  folder it will use, says so again in the queued message, and reverts to the
  default afterwards. Clicking it while an override is set clears it.
- **Drop a link on the window and it downloads.** A dragged link, a selection
  of text containing links, or a dropped `.txt` list all land in the paste
  box's batch path) junk lines are ignored, duplicates collapse, and the
  window switches to Download so you can watch the queue.
- **One finished download, one file.** A merged download leaves `.part`,
  `.f###` and `.ytdl` files beside the result, and yt-dlp does not always
  remove them. They are now swept once the download succeeds (never on
  failure, where the `.part` file is what a resume continues from) and only
  files belonging to that download's own destination are touched. Settings has
  a "Keep intermediate files" switch for diagnosing a merge problem.

### Changed

- **Running from source needs Python 3.11.** The pinned yt-dlp raised its
  minimum in 2026.07.04, so on 3.10 the dependency install failed before the
  version guard written to explain the problem ever ran.

### Fixed

- **The queue list stops rebuilding on every yt-dlp progress line.** Each line
  from each of up to three running downloads triggered a full refresh on the
  GUI thread, on top of the 500 ms timer that would have done it anyway. Bursts
  now collapse into one refresh, and typing in the History search waits for a
  pause instead of re-reading and re-sanitising `history.json` per keystroke.
- **Repeated row buttons are distinguishable to a screen reader.** Tabbing the
  History list announced "Show, Show, Show"; each control is now named for the
  file, site, subscription or download it acts on. The visible labels are
  unchanged.
- **Keyboard focus survives a download card rebuild.** A card is destroyed and
  rebuilt on every status transition, so a keyboard user sitting on Cancel lost
  focus to nowhere the moment the download finished. Focus now lands on the
  same action, or on the card, whichever still exists.
- **History reports its own failures on the History page.** Clear, Undo and
  Export wrote their results to the log panel, which lives on the Browser
  extension page (so a permissions error produced no visible response at all.
- **An oversized cookies.txt is refused before it is read.** The 1 MB cap sat
  downstream of a read on the GUI thread, so picking a huge file froze the
  window before the cap could apply.
- **The diagnostics bundle carries the 30 log entries it advertises.** The ring
  behind it held 20; the test injected a synthetic list, so it passed while the
  two constants disagreed.
- **A quarantined state file is announced, and can be put back.** A corrupt
  `config.json` was renamed aside in silence, taking every setting with it and
  regenerating the server token) which breaks extension pairing with no
  explanation. A corrupt `download-queue.json` was indistinguishable from an
  empty one, so pending downloads vanished. The Download page now names the
  file and its backup, says what the consequence was, and offers one-click
  restore; dismissing leaves the backup alone.
- **A startup failure says something instead of nothing.** In a windowed
  build a fatal error meant double-clicking the icon did nothing, forever,
  with the only evidence in a file nobody knew about. It now shows a message
  box naming the crash log and exits non-zero. Exceptions escaping a Qt slot
  reach the crash log and the in-app log panel rather than aborting silently.
- **A download that finishes but cannot be recorded says so.** `history.add`
  reports whether the write landed and the caller discarded it, so on a full
  disk a download completed, the file existed, and History simply never
  mentioned it. The Download page now carries a storage notice for this and
  for a queue that could not be saved, and the failure reaches the log.
- **The proof-of-origin provider status is visible.** The readiness probe has
  always computed it and failure advice referred to it, but no row existed to
  show it, so every update was discarded in silence. The Download page tool
  strip now carries a PO provider row and wraps to a second line, which also
  stops the strip's entries overlapping on a narrow window at a large font.
- **Interrupted downloads resume instead of restarting.** `--force-overwrites`
  was sent on every run, and yt-dlp's own help notes it includes
  `--no-continue`, so a 4 GB file interrupted at 95% re-downloaded in full.
  It is now sent only on a run meant to start over. A retry, a resume, or a
  download recovered after a restart continues from its `.part` file, while
  re-downloading the same URL still overwrites as it always did.

- **`--uninstall` now actually removes the install directory.** The delayed
  removal ran `powershell -Command "<script>" <path>`, which never populates
  `$args`, so the command was well-formed, reported success and deleted
  nothing. Leaving per-site cookie jars, the server token, history and
  subscriptions on disk after an uninstall that said it had finished.
- **YouTube URLs are recognised by parsed host, not by pattern match.**
  `https://evil.com?x=.youtube.com/` was classified as YouTube because the
  host pattern could be satisfied from a query string or fragment. That
  predicate selects the cookie jar handed to yt-dlp on a `--cookies` write
  path, so it now compares host labels from `urlparse().hostname`.

## [2.0.0] (2026-08-05)

Astra Downloader is its own product, in its own repository, designed around
the thing it is actually for: downloading a video.

### Changed

- **The window opens on Download.** The paste box is the first thing on the
  first page, sized like the product's front door rather than a field on a
  secondary tab. The queue sits directly beneath it.
- **The server moved to a Browser extension page.** The local API that serves
  the Astra Deck extension is a feature of the downloader, not its dashboard.
  The page says so plainly: downloading by pasting a link never needs it.
- **Tool readiness moved to the Download page.** yt-dlp, FFmpeg, the
  JavaScript runtime and SABR support are what determine whether a download
  works, so they are visible where downloads happen. The Local API row stayed
  with the server.
- **The navigation rail is ordered by use**: Download, History, Sign-ins,
  Subscriptions, Browser extension, Settings.
- **The rail's status line names what it reports.** An unlabelled "Stopped" in
  a downloader reads as a broken app; it now says "Extension server".
- **An empty queue points at the paste box**, not at a server dashboard.
- **Self-update targets this repository.** `APP_VERSION`, the release API, the
  executable and its SHA-256 sidecar all resolve against
  `SysAdminDoc/AstraDownloader` instead of the extension's releases.

### Added

- Version, catch-reason, port-catalogue and Python dependency gates run from
  this repository (`npm run check`), with a `check-versions` gate that also
  pins the name of the `APP_VERSION` test so a bump cannot silently pass while
  naming the previous release.
- Four tests pin the downloader-first layout as a design decision rather than
  an accident of edit order: Download is first and is the landing page, the
  server page is named for the extension it serves, download-tool readiness
  lives with the paste box, and the empty queue points at the paste box.

### Removed

- The extension-side half of the port-catalogue check and generator. Astra
  Deck checks its own consumers against its own copy of the catalogue JSON;
  the two copies are the contract.
- The locale test's dependency on the extension's `_locales` directory. The
  companion now pins its own shipped catalogues: every advertised locale ships
  a compiled `.qm` with a `.ts` source, and nothing ships a catalogue the app
  cannot select.

## Roadmap archive (2026-08-10) ROADMAP.md

<details>
<summary>Original roadmap snapshot</summary>

```markdown
# Roadmap

Actionable items only. Work a coding agent can pick up and implement without
external dependencies. Completed items are deleted; shipped work lives in git
history and `CHANGELOG.md`. Items that need something outside this repository
live in `Roadmap_Blocked.md`.

## Carried over

- [ ] P2 (Build a light theme, including the surfaces that are already mixed
  Why: The product is dark-first by design, but nothing verifies what happens
  under a light Windows theme, and several surfaces already render light against
  the dark window today.
  Evidence: no theme key exists among the 72 `DEFAULT_CONFIG` keys and
  `STYLESHEET` is applied unconditionally at `astra_downloader.py:4643`, so this
  is "build a light theme", not "audit the existing one". Three details from
  earlier passes still hold, re-verified 2026-08-09: (a) `DwmSetWindowAttribute`
  / `DWMWA_USE_IMMERSIVE_DARK_MODE` appear **0 times** in the repo, so a Light
  system renders a white title bar over the `#0a0d12` body right now; (b)
  `make_line_icon` (`gui.py:189-204`) bakes stroke `#aab2bd` into a raster
  `QPixmap`, so every nav, tool and empty-state glyph is a pre-rendered dark
  bitmap) a light theme re-renders icons, it does not swap CSS; (c) the pinned
  Qt 6.11 exposes `QStyleHints.colorScheme()`, `setColorScheme()` and
  `colorSchemeChanged`, so following the system scheme is first-party API, and
  setting it also fixes the **8** native `QFileDialog` call sites (`gui.py:571`,
  2644, 3400, 5987, 6016, 6151, 7032, 7305) that follow the OS palette. Qt 6.10
  gave `windows11`/`fusion` automatic high-contrast support that a fully custom
  stylesheet forfeits. Decide that deliberately.
  Touches: `astra_downloader/astra_downloader.py`, `astra_downloader/gui.py`,
  `astra_downloader/config.py`, `scripts/render-companion-gui.py`
  Acceptance: a theme setting follows the system scheme by default; the title
  bar matches the body in both schemes; icons re-render per scheme; the render
  harness gains a theme axis.
  Complexity: L

## Research-Driven Additions. V2.6.0 pass (2026-08-09)

Every item traces to a finding in `RESEARCH.md`. Measurements were taken on this
machine (Intel Core Ultra 9 285, 24 logical cores, Windows 11 26100) against the
binaries the app actually provisions.

### P0

Ten items, all either user-harming or ship-blocking. Suggested order: the three
transcription items are one chain and are worth doing together; the portable
item is one root cause behind three destructive symptoms and should precede any
packaging work; the two keyboard traps and the subscription error are each a
short, self-contained fix; publishing unblocks everything downstream.

- [ ] P0 (Restore a supply chain that can actually transcribe, and probe the capability
  Why: v2.6.0's headline feature cannot work on any current install, and the app
  converges every install to the broken state on its own.
  Evidence: yt-dlp/FFmpeg-Builds disabled the filter in commit `bfcf84000`
  ("Disable Whisper", 2026-06-19)) `scripts.d/50-whisper.sh` now ends
  `ffbuild_enabled() { …; return -1; }` for every target, and the
  `ffmpeg-master-latest-win64-gpl.zip` asset dropped from ~211 MiB to 162.4 MiB.
  `FFMPEG_URL` (`astra_downloader.py:381`) points at exactly that asset. Worse,
  `_ffmpeg_needs_refresh` (`gui.py:703-720`) logs "Installed ffmpeg is below the
  verified security floor; downloading a fresh copy" for any build older than
  `_FFMPEG_MIN_SNAPSHOT_DATE = "2026-06-17"` (`astra_downloader.py:1645`) (i.e.
  for every build old enough to still contain the filter) and enabling the
  setting calls `_run_setup()` (`gui.py:6999`), so the action that turns the
  feature on is the action that removes the capability it needs. The security
  floor and the feature are mutually exclusive under the configured URL. Nothing
  probes for the filter: `FfmpegCapabilitiesProbe` checks version and snapshot
  date only. Note when writing the probe that `ffmpeg -h filter=whisper` exits
  **0 even for an unknown filter** (verified). Parse the output or use
  `-filters`, or the probe becomes another check that always passes. Preferred
  route in `RESEARCH.md` open question 1: a whisper.cpp sidecar
  (`whisper-bin-x64.zip`, ~8 MB, release-asset SHA-256 available) provisioned
  through the same managed-binary path, which keeps both the ffmpeg source and
  the verified-bootstrap story.
  Touches: `astra_downloader/astra_downloader.py`, `astra_downloader/health.py`,
  `astra_downloader/download.py`, `astra_downloader/gui.py`
  Acceptance: transcription works on a fresh install whose ffmpeg satisfies the
  security floor; a missing capability is reported on the readiness strip and in
  the failure cause *before* a job runs, not as a generic ffmpeg error; a test
  proves the probe reports "missing" against a binary without the filter.
  Complexity: L

- [ ] P0 (Escape the ffmpeg filtergraph at both levels, and retire the test that pins the bug
  Why: Every Windows path contains a drive-letter colon, so the filter graph
  never parses and no SRT is ever produced) independent of the supply-chain
  defect above.
  Evidence: `escape_ffmpeg_filter_value` (`download.py:1626-1637`) writes one
  backslash; libavfilter strips one layer at the graph level before the option
  parser sees the string, so `C\:/…` arrives as `C:/…` and splits on the colon.
  Running the app's own `build_local_subtitle_args` output verbatim against the
  provisioned ffmpeg: `No option name near '/Users/…'`, rc=-22, no file written.
  Doubling the escapes on the identical command: rc=0, valid SRT. The pinning
  test `test_filter_paths_escape_drive_letters_and_filter_punctuation`
  (`test_astra_downloader.py:15485-15500`) asserts the broken shape, and
  `_TranscriptProcess` (`:15512-15528`) un-escapes with the same wrong rule, so
  the fake reverses the producer's mistake and seven tests pass.
  Touches: `astra_downloader/download.py`,
  `astra_downloader/test_astra_downloader.py`
  Acceptance: a test drives the **real** ffmpeg against a short generated audio
  file and asserts a non-empty SRT on disk; the argv-shape test asserts a string
  that real ffmpeg accepts.
  Complexity: S

- [ ] P0 (Stop a failed transcription from reporting a complete download as failed
  Why: The media file is downloaded, verified and on disk, but History files it
  under a terminal `failed`, and the remedy offered re-downloads the whole thing.
  Evidence: `_run_download` calls `_run_local_subtitles` only when
  `dl.status == 'complete'` (`download.py:4363`), and that method sets
  `dl.status = 'failed'` on every failure path (`:3691`, `:3785`, `:3793`,
  `:3801`). `'transcription-failed'` is in `DOWNLOAD_RETRYABLE_ERROR_CODES`
  (`:102-103`), so Retry re-runs the entire job. The failure copy is already
  honest ("Local subtitle generation failed after the media downloaded",
  `:239`)) only the status is wrong. Knock-on:
  `_sweep_download_intermediates` is gated on `complete` (`:4432`), so the
  staging directory leaks for every affected download.
  Touches: `astra_downloader/download.py`, `astra_downloader/gui.py`
  Acceptance: the download stays `complete` with a visible "subtitles could not
  be generated" annotation and an action that retries **only** transcription;
  staging is still swept; a test covers the terminal state and the sweep.
  Complexity: S

- [ ] P0 (Derive portable mode from where the executable lives, not from argv
  Why: One root cause produces three separate high-severity defects, two of them
  destructive, and it is also the blocker that keeps winget packaging out of
  reach.
  Evidence: `portable_mode_requested` (`astra_downloader.py:312-320`) reads argv
  and `ASTRA_PORTABLE` only, so portability is lost on any launch the user did
  not type the flag for. (a) The one-folder zip that README:146 recommends as
  the antivirus fallback, launched normally, reaches
  `ensure_installed_executable` (`:2872-2906`), which copies **only**
  `AstraDownloader.exe`) verified as a 7,816,473-byte stub in a 289-entry
  archive that needs its sibling `_internal/`. Over the installed copy (the
  guard at `:2893` preserves only a *strictly newer* version) and then repoints
  the shortcuts, logon task and protocol handlers at the dead file. (b)
  `_run_companion_self_update` relaunches with a hardcoded `['--start-server']`
  (`:2737-2742`), so a portable copy becomes an installed one and writes every
  registration README:104 promises it will not. (c) `run_uninstall`
  (`:3842-3919`) branches on the same flag, so a portable copy's `--uninstall`
  without `--portable` runs `shutil.rmtree(INSTALL_DIR)` on
  `%LOCALAPPDATA%\AstraDownloader` and destroys a different install's config,
  history and sign-ins. Same flag also leaves the single-instance mutex
  `Local\AstraDownloader.SingleInstance` (`:4365`) and ports 9752/9753 shared, so
  a portable launch silently raises the installed window instead. (The stub's
  *inability to start* is inferred from the PyInstaller layout, not observed.
  needs live validation; the copy, the version guard and the re-pointing are all
  verified from code and artifact.)
  Touches: `astra_downloader/astra_downloader.py`, `README.md`
  Acceptance: a marker file beside the executable (plus an "am I inside
  `INSTALL_DIR`?" check) determines portability, with argv as an override; the
  self-update relaunch propagates it; the onedir build refuses to self-relocate;
  uninstall scope is derived from the running copy; the mutex and control ports
  are namespaced per data root; `README.md` states which layout needs which
  flag. Tests cover each of the three symptoms.
  Complexity: M

- [ ] P0 (Make the PO-token path real, or stop taking the branch that needs it
  Why: The integration cannot work by construction, and the failure is
  inverted) when the provider probe *succeeds*, YouTube downloads get worse.
  Evidence: `build_youtube_extractor_args` (`health.py:285-296`) emits
  `--extractor-args youtubepot-bgutilhttp:base_url=http://127.0.0.1:{port}`.
  That namespace belongs to the bgutil-ytdlp-pot-provider **yt-dlp plugin**:
  `bgutil` appears nowhere in the pinned `yt_dlp` package, and
  `yt_dlp/extractor/youtube/pot/_builtin/` ships only cache providers
  (`MemoryLRUPCP`, `WebPoPCSP`) (no token minter. Meanwhile
  `validate_ytdlp_spawn_args` injects `--no-plugin-dirs` into every spawn
  (`astra_downloader.py:564`, `:587-588`), so no provider plugin can ever load
  and yt-dlp silently ignores the unknown namespace. The `else` arm of that same
  function) the one that restricts the client list to genuinely token-exempt
  clients. Is skipped whenever the probe succeeds, so a running bgutil server
  downgrades downloads to SABR-only formats and 403s while `/health` reports the
  provider healthy. `BGUTIL_POT_MIN_VERSION` (`health.py:47`) is also
  unsatisfiable in spirit: the newest released provider is 1.3.1 (2026-03-07) and
  every released version currently mints tokens YouTube rejects
  (bgutil-ytdlp-pot-provider #242, PR #243 open).
  The plugin-free route that fits this architecture: have the companion
  extension mint the token in a real YouTube page context, hand it back over the
  loopback API, and pass `--extractor-args youtube:po_token=web.gvs+<TOKEN>`,
  which needs no plugin at all. Tokens are bound per video ID, so the bridge
  must mint per download.
  Touches: `astra_downloader/health.py`, `astra_downloader/routes.py`,
  `astra_downloader/download.py`
  Acceptance: either the token arrives through a path that works with
  `--no-plugin-dirs` in force, or the bgutil branch is removed so the
  token-exempt fallback always applies; a test proves the emitted argv changes
  the client list in the direction claimed; `/health` reports the provider as
  usable only when it can actually affect a download.
  Complexity: L

- [ ] P0 (Free the forward-Tab focus chain
  Why: Forward Tab does nothing on all six pages) a WCAG 2.1.2 keyboard trap in
  an app that already invested in accessible names and focus rings.
  Evidence: `gui.py:1285-1288` hides the `QTabWidget` tab bar, which is the
  widget's focus **proxy**, so `setFocus()` forwards into a hidden widget and Qt
  still reports success. Reproduced in an isolated 25-line PyQt6 script: tab bar
  visible → `nav0, qt_tabwidget_tabbar, f0, f1, f2, …`; hidden as shipped →
  `nav0, nav0, nav0, …`; hidden with `setFocusPolicy(Qt.FocusPolicy.NoFocus)` →
  `f0, f1, f2, nav0, …`. Zero tests touch keyboard navigation
  (`Key_Tab|focusNextPrevChild|tabChangesFocus` → 0 hits), which is why it
  shipped. Tab traversal is baseline keyboard access, not a keyboard *shortcut*.
  the project's no-shortcuts convention does not cover it.
  Touches: `astra_downloader/gui.py`, `astra_downloader/test_astra_downloader.py`
  Acceptance: Tab from the first nav button reaches every focusable control on
  each page in visual order and wraps; a test walks `focusNextPrevChild(True)`
  and asserts the visited set per page.
  Complexity: S

- [ ] P0. Stop the Site-profiles editor trapping Tab and eating the keystroke
  Why: It is a second keyboard trap, and every trapped press silently corrupts
  the JSON the user is editing.
  Evidence: `cfg_site_profiles = QTextEdit()` (`gui.py:3836`) with
  `tabChangesFocus()` false. Measured on the live window: 60 Tab presses from the
  settings filter reach 10 of 108 focusable controls, leaving Storage,
  Post-processing, Format preferences, Playlist limits, Performance, Language,
  Tray behavior, Maintenance, Import/export, **Save changes** and **Restore
  defaults** unreachable; each press also appends a tab character to the buffer
  (`len 2 -> 5` after three presses).
  Touches: `astra_downloader/gui.py`
  Acceptance: `setTabChangesFocus(True)` (or an equivalent), Tab moves on without
  modifying the document, and the Settings page is fully traversable; a test
  asserts both.
  Complexity: S

- [ ] P0 (Show the subscription store's error instead of "you have none"
  Why: A user with an unreadable store is told their subscriptions do not exist
  and invited to re-add them) the opposite of this project's stated invariant
  that a failure names its cause and offers the fix.
  Evidence: `gui.py:2907` sets `Could not read subscriptions: {error}`; 44 lines
  later `gui.py:2952` unconditionally overwrites it with
  `0 configured · 0 archived · 0 queued`, and `:2957` renders the "No scheduled
  subscriptions" empty state. Reproduced with a store whose `snapshot()` raises.
  No test covers it. The same shape exists on Sign-ins: with `store is None`
  (`gui.py:3181`) the page renders "No stored sign-ins" with no message at all.
  Touches: `astra_downloader/gui.py`, `astra_downloader/test_astra_downloader.py`
  Acceptance: an unreadable subscription or sign-in store renders a distinct
  error state with a recovery action (open diagnostics / reveal the file) and
  never the empty state; tests drive a raising store for both pages.
  Complexity: S

- [ ] P0 (Keep proxy credentials out of the settings bundle, and name what an import changes
  Why: The bundle is designed to be shared between machines, and it currently
  carries credentials out and widens a filesystem write allow-list on the way in,
  behind a confirmation that reports only a count.
  Evidence: `BUNDLE_EXCLUDED_SETTINGS` (`config.py:1254-1264`) omits `Proxy`,
  `GeoVerificationProxy`, `SourceAddress`, `Xff` and `SiteProfiles`, and
  `normalize_proxy` (`:413-422`) returns the string verbatim, so
  `http://user:pass@host:3128` round-trips. The docstring at `:1276` excludes
  cookies precisely because "a bundle is … the kind of file that gets emailed
  around". On import, `ExtraOutputRoots`) which extends `allowed_output_roots`
  (`:1170-1180`), the allow-list gating where the loopback API may write. Is
  applied with no GUI surface anywhere, and `gui.py:6077` reports only
  `Imported N changed settings`; the key names from `describe_bundle_changes`
  go to the log panel on a different page.
  Touches: `astra_downloader/config.py`, `astra_downloader/gui.py`
  Acceptance: credential-bearing and allow-list settings are excluded from export
  and ignored on import (or surfaced for explicit per-key confirmation); the
  import result names the settings it changed on the Settings page; tests pin the
  exclusion set against `DEFAULT_CONFIG` so a new key cannot be added silently.
  Complexity: M

- [ ] P0 (Publish the shipped versions, and fail the release gate when a version has no release
  Why: Six versions of fixes) including three `security:` commits and the whole
  v2.6.0 feature set. Have never reached a user, and both delivery paths point
  at the stale one.
  Evidence: `gh release list` returns a single release, `v2.0.0` (2026-08-06),
  and `git tag -l` returns a single tag; `APP_VERSION` is 2.6.0. The updater
  resolves `releases/latest` (`astra_downloader.py:410-413`), so an installed
  v2.0.0 sees itself as current forever, and Astra Deck's
  `INSTALLER_URL` (`ytkit-v4.58.2.user.js:32248`) hands new users the same
  v2.0.0 asset. The `v2.0.0` release also carries no `AstraDownloader-onedir.zip`,
  so the antivirus fallback README documents has never been published.
  Touches: `CHANGELOG.md`, `scripts/check-versions.js`,
  `scripts/stage-companion-release.js`, release process
  Acceptance: v2.6.0 is tagged and released with both artifacts and their
  sidecars, intermediate tags are backfilled, and a gate fails when `APP_VERSION`
  has no matching published release/tag.
  Complexity: M

### P1

- [ ] P1 (Make the license gate run the inspection it exists for
  Why: The gate that is supposed to enforce the license policy only asserts that
  the SBOM is non-empty, so 37 real policy issues ship green.
  Evidence: `scripts/check-companion-inventory.js:16-26` calls
  `buildCompanionInventory` and throws only when `components`/`dependencies` are
  empty. `inspectCompanionInventory`
  (`scripts/companion-license-inventory.js:371-436`)) unresolved SPDX,
  `decision !== 'approved'`, missing approval evidence, missing obligations,
  moving `latest` download URLs, unresolved download SHA-256. Is referenced only
  from `tests/companion-license-inventory.test.js`. Run against the real staged
  build it reports 37 issues, including PyQt6/PyQt6-Qt6 `decision=unresolved`,
  yt-dlp and Deno on moving `latest` targets, and an unresolved ffmpeg SHA-256.
  It also filters on an `astra:companion:inventory` tag that
  `resolvedPythonComponent` never sets, exempting 9 of 38 components. Note the
  irony worth resolving together: the rule it never runs forbids moving `latest`
  URLs, and the companion updater itself uses `releases/latest`.
  Touches: `scripts/check-companion-inventory.js`,
  `scripts/companion-license-inventory.js`, `astra_downloader/license-policy.json`
  Acceptance: `npm run check` fails on today's inventory; every component is in
  scope; each of the 37 issues is either resolved in the policy or fails the
  build; a test proves the gate fails on a planted unresolved component.
  Complexity: M

- [ ] P1. Preflight the volume the download actually writes to, and sweep staging on every terminal state
  Why: The disk check passes while the system drive fills, and every non-complete
  download leaks a full-size staging directory that nothing ever removes.
  Evidence: staging defaults to `INSTALL_DIR/download-temp/<id>`
  (`download.py:3655-3679`, `KeepIntermediateFiles` defaults False at
  `config.py:219`) and is passed as `--paths temp:` (`download.py:3910`), but the
  only preflight is `check_download_disk_space(output_dir, estimate)`
  (`gui.py:2491-2498`). With `DownloadPath` on D: and `INSTALL_DIR` on C:, a 40 GB
  job passes and fills C:; the final `temp:`→`home:` move is then cross-volume,
  so it is a copy, not a rename. `_sweep_download_intermediates` is called only
  when `dl.status == "complete"` (`download.py:4432`), with no startup sweep, no
  age policy and no cap.
  Touches: `astra_downloader/download.py`, `astra_downloader/gui.py`
  Acceptance: the preflight checks both the staging and output volumes and names
  which one is short; staging is swept on cancel and failure and on startup for
  ids no longer in the queue; a test covers a cancelled download leaving nothing
  behind.
  Complexity: M

- [ ] P1 (Give the companion updater a backoff, a rate limit, and a startup sweep
  Why: Each call re-downloads ~47 MB before it can discover it was unnecessary,
  nothing bounds the repeat rate, the scratch files are never cleaned, and a
  failed schedule leaves a status marker stuck for the session.
  Evidence: `POST /update` (`routes.py:1175-1209`) has no `RateLimiter` where six
  sibling routes do, and `d36bb69`'s backoff covers only the yt-dlp path
  (`should_check_ytdlp_update`, `astra_downloader.py:1793-1805`); the download at
  `:2620` precedes the digest-skew guard at `:2689`. The same anonymous
  `api.github.com` endpoint the updater polls has a 60/hour ceiling) the bug
  ytdlp-interface #360 reports. Scratch files up to
  `HELPER_DOWNLOAD_MAX_BYTES` = 500 MB land in `INSTALL_DIR` (`:929`, `:2618`,
  `:2298`, `:2333`) and only `remove_portable_state` ever removes any, and its
  `.AstraDownloader.` prefix test misses the double-dot `..AstraDownloader.update.
  ….download` temp. `activation-pending` is written at `:2732` **before**
  `schedule_companion_update_restart` at `:2737`, and the `except` at `:2759`
  never rewrites it, so `/health` reports it forever and
  `read_last_installed_update_sha256` returns `None`, disabling the skew guard;
  the staleness test at `:1707` diffs naive local wall-clock, so a backwards
  clock step keeps it fresh permanently.
  Touches: `astra_downloader/astra_downloader.py`, `astra_downloader/routes.py`
  While in here: `os.replace` is not a durable rename on Windows. CPython calls
  `MoveFileExW(..., MOVEFILE_REPLACE_EXISTING)` with no `MOVEFILE_WRITE_THROUGH`,
  so the rename is atomic for visibility but unflushed. That is the right default
  for the 14 rebuildable-state sites, but the self-update stage
  (`astra_downloader.py:1967`) and the durable-state write (`:2480`) are the two
  that carry state worth not losing.
  Acceptance: `/update` is rate-limited and backs off after failure; the version
  check precedes the download; a failed schedule records a terminal state; a
  startup sweep removes orphaned update scratch files including the double-dot
  form; staleness uses a monotonic or UTC comparison; the two durability-
  sensitive replaces flush.
  Complexity: M

- [ ] P1 (Make subscription scans visible to the "is yt-dlp busy" guard
  Why: The auto-updater replaces a running executable and blames itself, and a
  self-update can orphan a scan whose cookie jar then survives on disk.
  Evidence: `active_count()` (`download.py:4738-4740`) returns
  `len(self._running_ids)`, and `probe_subscription_uploads`
  (`astra_downloader.py:611+`) spawns `yt-dlp.exe` from the scheduler thread
  without registering. So `maybe_auto_update_ytdlp` (`:2087`) sees "idle",
  `os.replace(stage_path, YTDLP_PATH)` (`:1967`) fails against the locked image,
  and `mark_ytdlp_update_attempt(succeeded=False)` burns the backoff while
  reporting "the active copy was retained". Separately,
  `schedule_companion_process_exit` calls `os._exit(0)` (`:2541`), skipping the
  probe's `identity_cleanup()` (`:652-654`) and leaving
  `.cookies.probe.<hex>.txt`) exported site sign-in cookies. Which
  `cleanup_stale_cookie_jars` then skips because it ignores files younger than
  300 s (`download.py:1326`).
  Touches: `astra_downloader/download.py`,
  `astra_downloader/astra_downloader.py`, `astra_downloader/subscriptions.py`
  Acceptance: any spawned yt-dlp registers in one shared activity view; the
  updater refuses to swap while one is live; a startup sweep removes probe cookie
  jars regardless of age; tests cover the scan-active case.
  Complexity: M

- [ ] P1 (Make every setting signal "Unsaved changes"
  Why: 19 of 68 controls change silently, so edits are discarded with no feedback
  at any point, and the test that is supposed to guard this asserts source text.
  Evidence: the dirty-signal list at `gui.py:4728-4739` is hand-maintained and
  has drifted from `_SETTINGS_FORM_FIELDS` (`gui.py:5762-5821`). Measured by
  toggling each widget on the live window: `cfg_site_profiles`,
  `cfg_windows_filenames`, `cfg_keep_intermediates`, `cfg_write_info`,
  `cfg_write_description`, `cfg_write_thumbnail`, `cfg_split_chapters`,
  `cfg_live_from_start`, `cfg_wait_for_video` and all 10 SponsorBlock category
  checkboxes (`gui.py:4106-4131`) produce no status change. The only guard,
  `test_astra_downloader.py:1491`, asserts that the string
  `self._show_settings_status("Unsaved changes", "warning")` appears in the
  source) it passes regardless of wiring.
  Touches: `astra_downloader/gui.py`, `astra_downloader/test_astra_downloader.py`
  Acceptance: the dirty signal is derived from the form-field registry rather
  than a parallel list; a test toggles every registered control and asserts the
  status changes, so a new setting cannot be added without it.
  Complexity: M

- [ ] P1. Stop the settings search from un-hiding deliberately hidden widgets
  Why: An "Undo import" button is visible from app start, before any import
  exists, and clicking it reports that there is nothing to undo.
  Evidence: `_build_settings` ends with `self._filter_settings("")`
  (`gui.py:4740`); with an empty query `_filter_settings` (`:1551-1572`) marks
  every item as matching and `_set_settings_item_visible` calls
  `setVisible(True)` down the subtree, undoing `btn_undo_settings_import.hide()`
  (`:4661`) and `cfg_port_session_hint.setVisible(False)` (`:3710`). Measured:
  the other three undo buttons are correctly hidden, this one is not, and the
  bug recurs after every search-then-clear cycle.
  Touches: `astra_downloader/gui.py`
  Acceptance: filtering never overrides a widget's own hidden state; a test
  asserts the undo button is hidden at construction and after clearing a search.
  Complexity: S

- [ ] P1. Let a site profile satisfy a retry precondition
  Why: A profile that supplies exactly the workaround a refusal asks for cannot
  unblock the retry, so the user is told to set something in Settings that they
  already set in the profile.
  Evidence: `recovery_precondition` (`download.py:5306-5331`) reads
  `self.config` for `ForceIPVersion`, `ImpersonateTarget` and
  `build_network_workaround_args`, while `_effective_config_for_url`
  (`:2608-2616`) exists and is used at `:4002` and `:5015`; `dl` is in scope.
  `_check_site_login` (`:4949`) has the same scoping. A profile with
  `Xff: "DE"` therefore leaves a `geo-restricted` download permanently
  un-retryable even though the download itself would send `--xff DE`.
  Touches: `astra_downloader/download.py`
  Acceptance: preconditions are evaluated against the URL's effective config; a
  test covers a profile-supplied `Xff` unblocking a geo refusal.
  Complexity: S

- [ ] P1 (Make portable uninstall remove the state it claims to remove
  Why: It prints "Portable Astra Downloader state was removed" while leaving live
  session cookies on what is typically a removable medium.
  Evidence: `remove_portable_state` (`astra_downloader.py:3798-3839`) deletes
  only paths in a hand-written `known_paths` set. Not listed, therefore
  preserved: `site-logins/` (`SiteLoginStore`, `download.py:490`)) confirmed on
  this machine as `site-logins/index.json` plus a Netscape jar of live session
  cookies. `download-temp/`, transient `.cookies.*.txt` jars, rotated
  `server.log.1`/`crash.log.1`, and `*.corrupt-*` quarantine copies. This is the
  gate-that-enumerates-what-it-guards shape the repo has been bitten by before.
  Touches: `astra_downloader/astra_downloader.py`
  Acceptance: the sweep is derived from the set of app-owned paths rather than a
  literal list, or asserts completeness against it; a test plants a sign-in jar
  and a staging folder and proves both are gone.
  Complexity: S

- [ ] P1. Tune the whisper invocation, and label the live-wait setting correctly
  Why: The shipped `queue=3` is simultaneously the slowest and the lowest-quality
  setting available, and a live-stream setting says the opposite of what it does.
  Evidence (measured on a 104.47 s speech sample, `tiny-q5_1`, `use_gpu=0`, this
  machine): `queue=3` → 13.75 s, 29 of 38 cues overlap the previous cue, 2 cues
  span >20 s; `queue=10` → 9.99 s, 7 overlapping; `queue=20` → **6.72 s**, 3
  overlapping, none runaway; `queue=30` → 8.40 s, 1 overlapping. `max_len=42`
  works on the same binary and is the standard readability knob. Real-time factor
  at `queue=20` is 0.064, so a one-hour video costs roughly 4 minutes of CPU.
  the number the earlier roadmap left open. Do **not** set `use_gpu=1`: it logs
  `Unsupported GPU: NVIDIA GeForce RTX 4070 SUPER` and runs 2.3× slower (17.50 s
  vs 7.62 s). Separately, `--wait-for-video` is documented by the shipped yt-dlp
  as "the minimum number of seconds (or range) to wait **between retries**", not
  a cap, while `gui.py:3968-3980`/`4072-4081` present it as "Wait for live video,
  0 disables waiting" with a seconds suffix; the resulting forever-wait never
  trips the 1800 s stall watchdog because the `[wait]` lines keep resetting
  activity, so it holds a concurrency slot until restart.
  Touches: `astra_downloader/download.py`, `astra_downloader/gui.py`
  Finally, renumber the produced SRT: FFmpeg's filter prints
  `WhisperContext.index`, which is never initialised to 1
  (`libavfilter/af_whisper.c`), so **every cue list starts at 0**. Observed in
  every sample generated here. FFmpeg and VLC both ignore the counter entirely,
  but stricter validators and some web players key on 1-based numbering, and a
  one-pass renumber on the sidecar is cheaper than arguing with upstream.
  Acceptance: `queue` and `max_len` are set from measured defaults (and exposed
  if a setting is warranted); the emitted SRT is 1-based; the live-wait control
  is relabelled as a retry interval and a bounded overall wait is enforced or the
  slot is released.
  Complexity: S

- [ ] P1 (Bound transcription cost and watch the process
  Why: Nothing limits how long transcription runs, how much CPU it takes, or how
  many run at once, and the stall watchdog is watching a process that has already
  exited.
  Evidence: `_run_local_subtitles` (`download.py:3681-3827`) spawns with only
  `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP`) no priority class, no thread
  cap (and neither the stdout loop nor `proc.wait()` has a timeout. The stall
  watchdog closure binds `watched_proc=proc`, the yt-dlp process
  (`download.py:4114`). `MaxConcurrentDownloads` clamps to 10
  (`config.py:1440`), so up to ten CPU-saturating whisper processes can run on an
  interactive desktop. Progress is reported as a fixed 1-99% because "the filter
  does not expose the input duration"; it does not need to) the media duration
  is already known and `out_time_ms` tracks media position exactly (verified:
  final value 104469438 for a 104.469 s input). Note that key is **microseconds**
  despite its name.
  Touches: `astra_downloader/download.py`
  Acceptance: transcription runs below normal priority with a bounded overall
  timeout and its own watchdog; concurrent transcriptions are capped
  independently of download concurrency; progress shows real percent.
  Complexity: M

- [ ] P1. Give the control borders a visible boundary
  Why: The prior pass measured this and it is unchanged; 28 controls currently
  have effectively no edge until hover or focus.
  Evidence: measured against the real `#0a0d12` background from `STYLESHEET`:
  `QPushButton` border `#343d49` = **1.77:1** (WCAG 1.4.11 floor is 3:1);
  `[secondary]` `#3a4451` = 1.97; `:disabled` `#232a33` = 1.34;
  `QCheckBox::indicator` `#485362` = 2.49; and `[class="ghost"]`
  (`astra_downloader.py:3380`, 28 uses in `gui.py`) sets
  `border-color: transparent` over a `#11161d` fill = **1.07:1**. `#516072`
  measures 3.03:1 against the same background. Text contrast and the focus ring
  already pass and need no change.
  Touches: `astra_downloader/astra_downloader.py`
  Acceptance: every non-text control boundary measures ≥3:1 against its own
  background, verified by a test that parses `STYLESHEET` rather than assuming
  the background.
  Complexity: S

- [ ] P1. Fix the minimum-size layout the harness already captures
  Why: The app's own documented minimum window size renders overlapping,
  truncated controls, and the harness photographs it every run without asserting
  anything about it.
  Evidence: `build/companion-ui-smoke/reflow-900x620-hidpi-large-font.png`
  inspected at full resolution: the Download options row (`gui.py:2044-2105`)
  shows the profile combo painting outside its box, `Vi` for Video, `M` for MP4,
  `Be` for Best, `Save t` for Save to, no drop-down arrows, and the clip-range
  hint vertically clipped; measured widths are 170px for the profile combo and
  55px for the other four. This is the documented "a QLabel will not shrink below
  its text" class, re-introduced when the v2.6.0 profile combo joined the row.
  The scenario asserts only `window.size()` and `output.width()`
  (`render-companion-gui.py:601`, `:626`).
  Touches: `astra_downloader/gui.py`, `scripts/render-companion-gui.py`
  Acceptance: the row wraps or elides with all labels legible at 900x620 with a
  large font; the scenario asserts something about the row rather than the image
  size.
  Complexity: M

- [ ] P1. Make undo durable, or say that it is not
  Why: Every undo in the app dies with the process and nothing tells the user, in
  a product whose stated convention is undo instead of confirmation.
  Evidence: clear-history (`gui.py:6297`/`6316`), remove-sign-in (`:3443`/`:3473`),
  remove-subscription (`:3612`/`:3645`) and bundle-import (`:6014`/`:6099`) all
  keep their snapshot in memory only; `History.clear()` (`config.py:1859`) writes
  `[]` straight over the file with no on-disk backup, and the confirmation text
  says only "Downloaded files were not removed". `_restore_default_settings`
  (`gui.py:5872`) overwrites 57 keys plus the SponsorBlock categories and can
  restart the server with **no undo at all**.
  For anything that removes a *file*, the shell already offers durable undo:
  `IFileOperation::DeleteItem` with `FOFX_RECYCLEONDELETE | FOFX_ADDUNDORECORD`
  sends it to the Recycle Bin and registers a shell undo record, no snapshot
  needed. Pass `FOF_NOCONFIRMATION | FOF_NOERRORUI | FOF_SILENT` and a NULL owner
  window or the shell shows its own confirmation dialog, which this project bans.
  Touches: `astra_downloader/gui.py`, `astra_downloader/config.py`,
  `astra_downloader/astra_downloader.py`
  Acceptance: destructive actions write a recoverable snapshot beside the data
  (as sign-in removal already does) so undo survives a restart, or the
  confirmation states the undo window explicitly; file removals go to the
  Recycle Bin; Restore defaults gains an undo.
  Complexity: M

### P2

- [ ] P2. Decide what the language picker is allowed to advertise
  Why: Eleven locales are offered and nine render as English, which is a worse
  experience than offering two, and the gap has more than doubled.
  Evidence: `py -3.12 scripts/build-companion-translations.py` on 2026-08-09:
  `de` 564/564, and `ar, es, fr, it, ja, ko, pt_BR, ru, zh_CN` all **5/564**.
  The catalogue grew 219 → 564 strings since the last pass, so
  `Roadmap_Blocked.md`'s "214 strings per locale" is now 559. All eleven are
  advertised via `SUPPORTED_LOCALES` (`i18n.py:10-23`) and selectable at
  `gui.py:4527-4560`; Arabic at 5/564 means the RTL scenario ships mirrored
  chrome around entirely English copy. The coverage gate checks declaration only,
  by design, so `npm run check` is green at 0.9%.
  Touches: `astra_downloader/i18n.py`, `astra_downloader/gui.py`,
  `scripts/check-companion-translations.py`, `Roadmap_Blocked.md`
  Acceptance: the picker lists only locales above a stated coverage threshold (or
  marks the others as partial), and the gate enforces that threshold rather than
  mere declaration.
  Complexity: S

- [ ] P2. Reach the strings the extractor cannot see
  Why: The project knows about three History column headers; it is 57 sites,
  including the entire tray menu and the only modal's title.
  Evidence: **32 bare literals** and **25 f-strings** reach user-visible setters
  and never enter a catalogue. Worst offenders, all `gui.py`: the tray menu
  `Show Astra Downloader` / `Open Downloads Folder` / `Quit Astra Downloader`
  (`:1310-1317`); `setWindowTitle("Review Diagnostics")` (`:7260`); the tray
  toast (`:7406`); the History headers `Format`/`Quality`/`Duration`/`Saved` and
  `Pending`/`Recent activity`, built by a loop-fed `make_label` (`:2786-2790`,
  `:5507-5509`) and confirmed absent from the catalogue; every filter combo's
  items (`:2862-2865`, `:3134-3137`, `:4499-4501`); `Search title or filename`
  (`:2705`); and the subscription/first-run sentences at `:3544`, `:4841`,
  `:4852`, `:4873`.
  Touches: `astra_downloader/gui.py`,
  `scripts/extract_companion_strings.py`
  Acceptance: user-visible strings are constructed so the extractor can see them
  (or the extractor learns the loop and f-string forms); the catalogue count
  rises to include them; the gate fails when a new one is added.
  Complexity: M

- [ ] P2 (Close the render harness's blind spots
  Why: The harness is the project's main UI safety net and it cannot see focus,
  scale, most locales, or several of the states this pass found broken.
  Evidence: 27 scenarios, exit 0. `select_page` calls `clearFocus()`
  (`render-companion-gui.py:192-193`), so **no capture ever contains a focus
  ring**) the exact thing fixed twice for cascade bugs. `QT_SCALE_FACTOR=2` is
  forced for every scenario (`:69`), so 1x and this machine's real 1.25x are
  never rendered. Only two window sizes and two locales (`de`, `ar`); eight
  locales never rendered and no CJK glyph-width check exists.
  `subscriptions-empty` is misnamed. It asserts `{"Astra channel"}` (`:665`) and
  the PNG shows one populated row, so the real empty state is never rendered.
  Uncovered: Sign-ins beyond one scenario, subscription error/filter-empty/
  disabled rows, History `No matching downloads` and pagination, the Download
  quarantine panel (`gui.py:2199`), paused intake, queue-full, format-probe
  in-flight, settings search active, invalid site-profiles JSON.
  Touches: `scripts/render-companion-gui.py`
  Acceptance: at least one scenario per page renders with a focused control; a 1x
  and a 1.25x scenario exist; the misnamed scenario is corrected and a genuine
  empty state added; the listed uncovered states are captured.
  Complexity: M

- [ ] P2. Make `py -3.12 -m pytest` able to report its own result
  Why: The default invocation prints a traceback instead of a pass count while
  exiting 0, so a human or an agent reading the tail cannot tell green from red.
  Evidence: pytest's tmpdir teardown raises
  `PermissionError: [WinError 5] Access is denied: '…\pytest-of-…\pytest-current'`
  in `pytest_sessionfinish`, destroying the summary. With
  `--basetemp=<scratch>` the same suite prints `829 passed, 445 subtests passed
  in 52.61s` and exits 0. The stale `pytest-of-…` tree on this machine dates to
  2026-08-03.
  Touches: `pytest.ini`
  Acceptance: `py -3.12 -m pytest` prints its summary line with no traceback;
  `README.md`'s test count is verifiable from a run.
  Complexity: S

- [ ] P2 (Bring the winget manifest under the version gate
  Why: The gate reports that every version source agrees while the manifest
  declares an older version and points at a URL that does not resolve.
  Evidence: `scripts/check-versions.js:33-41` enumerates package.json,
  `APP_VERSION`, the README badge and the CHANGELOG heading, and omits
  `packaging/winget/manifests/s/SysAdminDoc/AstraDownloader/2.5.0/…installer.yaml`,
  which declares `PackageVersion: 2.5.0` and
  `InstallerUrl: …/download/v2.5.0/AstraDownloader.exe`. `npm run check:versions`
  prints "4 sources agree at v2.6.0". Depends on the release item above for a
  real URL and checksum. Keep the manifest at schema **1.12.0** when submitting:
  1.28.0 exists but the community-repo PR template still requires 1.12
  conformance, and the delta is only `DesiredStateConfiguration` plus
  pipeline-populated `Icons`. `InstallerType: portable` is unchanged in 2026, and
  there is still no unsigned-app attestation mechanism) `SignatureSha256` is
  MSIX-only.
  Touches: `scripts/check-versions.js`, `packaging/winget/manifests/`
  Acceptance: the manifest version and installer URL are gate-checked against
  `APP_VERSION`, and the directory is renamed on a bump.
  Complexity: S

- [ ] P2 (Tie the two release artifacts together
  Why: A v2.6.0 exe can be staged and published beside a v2.5.0 fallback zip with
  every gate green, and the published SBOM can describe a build that was never
  shipped.
  Evidence: `stage-companion-release.js:235-283` binds the exe to
  `companion-build-metadata.json` by size and digest but validates the onedir zip
  only structurally, with no version or provenance comparison. `build.py` copies
  the one-file exe to the repo root at `:491`, then runs the onedir PyInstaller
  pass at `:493`, then writes metadata and the sidecar at `:497-498`, and
  `clean()` (`:366-370`) never removes the root artifacts) so any failure in
  between leaves a new exe beside the previous release's sidecar and zip.
  `write_build_metadata` reads `astra_downloader/build/AstraDownloader/
  Analysis-00.toc` (`:292`), which the onedir run (`--clean`) has already
  overwritten, while hashing the one-file exe; the `embedded`/`build` scope
  decision that drives the SBOM is therefore computed from the wrong graph. No
  metadata, SBOM or license inventory is produced for the zip at all.
  Touches: `astra_downloader/build.py`, `scripts/stage-companion-release.js`
  Acceptance: both artifacts carry build metadata naming the same version and
  build; staging fails when they disagree; the root artifacts are cleaned before
  a build; the one-file metadata is captured from the one-file analysis.
  Complexity: M

- [ ] P2. Make History a record worth keeping
  Why: The download record is silently truncated at 500 entries, and "have I
  already got this?" is the one thing three of five commercial rivals paywall.
  Evidence: `HistoryStore` is constructed with `limit=500`
  (`astra_downloader.py:3528-3537`) and `add()` writes `data[-self._limit:]`
  (`config.py:1857`) with no notice anywhere in the UI; the subscription archive
  is a separate 20,000-entry store. 4K Video Downloader Plus, Stacher and Downie
  all paywall a library/history surface, and Open Video Downloader #784 and
  Pinchflat #408 (17 reactions, the field's highest-reacted unbuilt request) are
  the same need. `RESEARCH.md` answers the standing open question: build it as an
  upgrade to History, not a seventh page.
  Touches: `astra_downloader/config.py`, `astra_downloader/gui.py`
  Acceptance: the cap is configurable and its effect is visible, or history moves
  to a store that does not need one; History answers "do I already have this
  URL" across downloads and the subscription archive.
  Complexity: L

- [ ] P2 (Write media-server sidecars
  Why: The audience that wants this is currently unserved and no desktop GUI in
  the field does it, so it is available as a differentiator rather than parity.
  Evidence: six open Pinchflat issues ask for NFO customisation, plain-date NFO,
  Plex API and Sonarr-style post-download moves, and that project has been paused
  since 2025-09-26 (#800, 255 reactions), stranding its users. `ytdl-sub` is the
  working reference for the Kodi/Jellyfin/Emby layout; Jellyfin documents the
  schema (`<filename>.nfo` per item, `tvshow.nfo`/`season.nfo` per folder,
  provider-id tags, local NFO wins over remote providers). **Plex now reads the
  same format natively**) the Plex NFO Agent requires PMS ≥ 1.43.1 and is
  described as compliant with the Kodi/XBMC NFO format. So one output layout is
  consumable by Kodi, Jellyfin, Emby *and* Plex with no post-processing for the
  first time. Two details that decide whether it works: `<uniqueid type="…"
  default="true">` is what keeps watch state stable across rescans, and a
  YouTube channel must be a **TV library + Plex NFO Series agent**, because the
  "Personal Media Shows" agent explicitly ignores the title portion of the
  filename. The app already writes info-JSON, description and thumbnail sidecars
  behind opt-in switches (`config.py:210-215`), and yt-dlp's `--embed-metadata`
  already maps `show`/`season_number`/`episode_id`/`episode_sort`, so a
  `--parse-metadata` mapping of channel→series gets a TV-shaped file for free.
  Touches: `astra_downloader/download.py`, `astra_downloader/config.py`,
  `astra_downloader/gui.py`
  Acceptance: an opt-in setting writes a Jellyfin/Kodi-valid `.nfo` beside the
  media using the metadata already fetched; a channel download can produce the
  folder-level files; output is validated against the documented schema in a
  test.
  Complexity: L

- [ ] P2 (Turn the failure taxonomy into a pre-flight
  Why: The app's differentiator is naming a cause after a failure; the same
  knowledge would prevent most of them, and "it broke after an update" is the
  loudest complaint class in the entire field.
  Evidence: Sonarr's Health Checks are the model) named, wiki-linked conditions
  surfaced before a job fails. Conditions this repo can already evaluate:
  yt-dlp older than N days, JS runtime missing or below floor, ffmpeg below the
  security floor or lacking a needed filter, a sign-in jar past expiry, the
  anonymous GitHub API budget exhausted (ytdlp-interface #360 is exactly that
  bug), a POT provider that cannot mint session-bound tokens. Parabolic's open
  issue list is dominated by conditions of this shape while its main branch has
  been quiet since 2026-06-29.
  Touches: `astra_downloader/health.py`, `astra_downloader/gui.py`,
  `astra_downloader/routes.py`
  Acceptance: a health panel lists named conditions with a fix action before a
  download is started; each condition has a test; `/health` exposes them.
  Complexity: L

- [ ] P2 (Close the smaller correctness and coverage gaps
  Why: Individually minor, each is a concrete wrong behaviour with a known fix.
  Evidence and scope, each verified this pass:
  (a) Six of eleven empty states have no recovery action, and the Browser
  extension log has no empty state (`gui.py:2933`, `2957`, `2964`, `3208`,
  `3217`, `3693`).
  (b) Native-messaging registry keys are written only for Chrome and Firefox
  (`astra_downloader.py:3220-3225`); Edge, Brave, Vivaldi, Opera and Chromium
  read different roots and silently never bootstrap.
  (c) `parse_native_extension_ids` (`:3124-3142`) accepts any token and
  interpolates it into `allowed_origins`, while `normalize_extension_origin`
  (`:3145-3154`)) an existing validator (is used only for the legacy HTTP
  allowlist.
  (d) The whisper model URL tracks HuggingFace's mutable `main`
  (`:369-375`); the repo head is `5359861c739e955e79d9a303bcbc70fb988958b1`,
  which `resolve/<sha>/` can pin.
  (e) `output_template_preview` (`config.py:822-865`) is a second implementation
  that expands `%%`, does not model `--windows-filenames`, measures `MAX_PATH`
  against the output dir rather than the staging prefix, and omits `CONIN$`,
  `CONOUT$`, `COM0` and `LPT0` from its reserved-name check.
  (f) The three `Browse` buttons (`gui.py:1990`, `3863`, `3874`) share one
  accessible name although `_make_tool_button` supports a `target` disambiguator.
  (g) Settings search does not index `cfg_site_profiles` because
  `_settings_search_text` (`gui.py:1479-1525`) reads `QLineEdit` only.
  (h) `record_last_installed_update_sha256` (`astra_downloader.py:2244-2254`) is
  called only from tests; production writes that field from the helper script.
  (i) `Wait-Process -Id` on an already-exited probe raises under
  `$ErrorActionPreference = 'Stop'`, so a probe that exited 0 is reported as a
  failed health check (`:2342-2356`)) needs live validation for frequency.
  (j) SponsorBlock's database and API are **CC BY-NC-SA 4.0**, which requires
  visible attribution; the app exposes the feature as a bare checkbox
  (`gui.py:4083`) and the string "SponsorBlock" appears nowhere in `README.md` or
  `SECURITY.md`. The project's blessed short form is "(Using SponsorBlock)" beside
  the option, with a link to https://sponsor.ajay.app/. Worth noting alongside it
  that this is a NonCommercial ShareAlike licence inside an MIT app.
  (k) `docs/yt-dlp-cookie-threat-model.md` is still written in pre-split terms
  ("Astra Deck moves… companion v1.8.0/v1.9.0") against an app at v2.6.0; it is
  the store-review-facing document, so the version framing matters.
  Touches: `astra_downloader/astra_downloader.py`, `astra_downloader/gui.py`,
  `astra_downloader/config.py`
  Acceptance: each sub-item is fixed with a test, or explicitly recorded as
  accepted in `SECURITY.md` where it is a deliberate property.
  Complexity: M

### P3

- [ ] P3 (Split `gui.py` along page boundaries
  Why: At 7,743 lines it now has measurable failure modes, not just a smell.
  Evidence: this pass found three defects whose direct cause is the file's size
  and its hand-maintained parallel lists) the dirty-signal list drifting from
  the form-field registry (19 silent settings), `_build_settings` ending with a
  filter call that un-hides deliberately hidden widgets, and a minimum-size
  layout regression when a new combo joined an existing row. The module boundary
  discipline the rest of the repo follows (`_REQUIRED_*_DEPENDENCIES` frozensets,
  no cross-imports) is the pattern to extend.
  Touches: `astra_downloader/gui.py`, `astra_downloader/astra_downloader.py`
  Acceptance: each page is its own module behind the existing dependency-
  injection contract; `npm run smoke:gui` and the suite are unchanged; a diff of
  the rendered captures before and after shows no visual change.
  Complexity: XL
```

</details>
