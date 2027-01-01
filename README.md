![Astra Downloader for Windows with the Download queue and format controls](assets/marketing/social-card-dark.png)

# Astra Downloader v2.21.0

[![version](https://img.shields.io/badge/version-2.21.0-ff6552)](https://github.com/SysAdminDoc/AstraDownloader/releases/tag/v2.21.0) [![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE) [![platform](https://img.shields.io/badge/platform-Windows_10%2B_x64-0078d4)](https://github.com/SysAdminDoc/AstraDownloader/releases/latest)

<p align="center">
  <a href="https://ko-fi.com/X8K126YVER">
    <img height="42" src="https://storage.ko-fi.com/cdn/kofi2.png?v=3" alt="Buy me a coffee on Ko-fi" />
  </a>
</p>

<p align="center">
  <sub><em>If this project helps you, a coffee helps me keep working on it.</em></sub>
</p>

Save videos and audio without building a command line. Astra Downloader puts yt-dlp in a Windows desktop app, with format choices, a persistent queue and searchable download history.

The seven pages keep common actions in view. Open More options for advanced download choices, or use Settings categories and search to find a default.

Use it on its own. The optional [Astra Deck extension](https://github.com/SysAdminDoc/Astra-Deck) can also send links from your browser, and so can its userscript. Version 2.19.0 and newer let any copy of Astra Deck on the same computer connect by itself. On 2.18.1 and older, choose Allow extension pairing (or Pair userscript) on the Browser extension page once, then press a download button in Astra Deck within two minutes. The signed .crx build skips that step.

![Astra Downloader's dark Download page with an example queue and format controls](assets/screenshots/downloads.png)

*The packaged app, captured offscreen with seeded example jobs. No account or browser session was used. These screenshots demonstrate the interface, not download speed or site availability.*

## Download

Choose a Windows x64 package from the [v2.21.0 release](https://github.com/SysAdminDoc/AstraDownloader/releases/tag/v2.21.0).

| Package | Use it when |
| --- | --- |
| [AstraDownloader.exe](https://github.com/SysAdminDoc/AstraDownloader/releases/download/v2.21.0/AstraDownloader.exe) | You want a per-user installation with desktop and Start Menu entries. No separate installer. |
| [AstraDownloader-onedir.zip](https://github.com/SysAdminDoc/AstraDownloader/releases/download/v2.21.0/AstraDownloader-onedir.zip) | You want a portable folder. Extract it somewhere writable, then run the executable inside. |

Run the downloaded EXE to install or update Astra. A small progress window verifies the new copy, replaces the existing per-user app and opens the updated version. Settings, queue, history, sign-ins and downloaded files stay in place. Running downloads are interrupted during an upgrade, and unfinished queue entries return paused. See the [installation guide](docs/USER_GUIDE.md#installation-and-portable-storage) for silent and portable use.

Version 2.19.1 and newer also keep themselves current. Astra checks GitHub for a new release shortly after it starts and every six hours, then installs it over the running copy when no downloads are active. Settings has two switches for this under Maintenance. Turn off **Check GitHub for new versions** and Astra never asks GitHub about its own updates unless you press **Check for app updates**. Turn off **Keep Astra Downloader up to date automatically** and it still checks, but only tells you a new version is ready. On 2.19.0, install 2.19.1 by hand once. That version closes to update itself and doesn't come back.

The app downloads its managed yt-dlp and FFmpeg tools during first-run setup. YouTube may also need a JavaScript runtime. Internet access is required. Neither download includes an offline-ready tool bundle.

After that the installed app looks after them. It replaces a tool that's missing or won't start, keeps yt-dlp and FFmpeg current, and tries a failed download again when another attempt might work. The guide explains [what it repairs and what it can't](docs/USER_GUIDE.md#automatic-repair).

These Windows builds are unsigned. Check the SHA-256 against the matching sidecar on the release page **before running the file**. A matching hash checks the downloaded bytes. It isn't a publisher signature.

```powershell
Get-FileHash .\AstraDownloader.exe -Algorithm SHA256
```

For the portable ZIP, compare its hash with `AstraDownloader-onedir.zip.sha256` instead. If your security software reports a problem, stop and investigate it.

### Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io), certificate by [SignPath Foundation](https://signpath.org).

Signing is being set up. Until the first signed release the files stay unsigned and the hash check above still applies. After that, every signed file is built from this repository by GitHub Actions ([the release workflow](.github/workflows/release-signed.yml), with the signing rules in [packaging/signpath](packaging/signpath/release.xml)), and each release is approved by hand before it's signed. Once you run a signed copy, its updater installs only updates signed by SignPath Foundation for Astra Downloader, so a stolen GitHub account alone can't push one. What the app sends over the network is listed under [Privacy](#privacy).

- Committers and reviewers: [SysAdminDoc](https://github.com/SysAdminDoc)
- Approvers: [SysAdminDoc](https://github.com/SysAdminDoc)

## Your first download

1. Open the app, finish tool setup and confirm a download folder.
2. Paste a video link you have permission to download. Choose video or audio, then a format and quality.
3. Start the download. Watch the queue, then find the finished file in History.

The link's available formats determine what you can select. Choosing 2160p doesn't create a 4K version of a lower-resolution source.

![First launch asks you to confirm where files will be saved](assets/screenshots/first-run.png)

*First-run view from the same packaged build, using a disposable profile.*

## More control when you need it

- **Choose the output.** MP4, MKV or WebM for video. Extract MP3, M4A, Opus, FLAC or WAV audio. Set a filename or save a timestamp range.
- Paste a batch, bound a playlist, or keep an eye on the persistent queue. Failed jobs retain their error and recovery guidance.
- **Keep an archive.** Search History, schedule subscriptions, or save optional thumbnails and metadata sidecars for a media library.
- Subtitles can come from the source or its automatic captions. Optional local Whisper transcription can produce an SRT when a downloaded video has no subtitle track.
- **Set defaults per site.** Profiles can select formats and pacing. The separate Sign-ins page manages imported cookies or supported site credentials.
- Dark and light themes are built in, and a Windows contrast theme takes over Astra's colors while it's on. Network settings include proxies, IP preferences and browser impersonation where yt-dlp supports it.

The [user guide](docs/USER_GUIDE.md) covers these controls, portable storage, updates and removal.

![The Sites page with searchable extractor entries and sign-in guidance](assets/screenshots/sites.png)

*The built-in catalogue in this review profile. Installing yt-dlp adds its extractor list. A listing is not a guarantee that every video on that site will download.*

![Astra Downloader's light theme and example queue](assets/screenshots/downloads-light.png)

## Supported sites and limits

Astra Downloader uses [yt-dlp's extractors](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md). Site changes, account requirements and regional restrictions can affect a particular link. The Sites page offers guidance, and the Download page reports missing or outdated tools.

Only download material you're entitled to save. The app doesn't grant access to paid content or remove DRM. Sign-ins can help with content your account already has access to, but they don't guarantee success. Read [yt-dlp's account and cookie guidance](https://github.com/yt-dlp/yt-dlp/wiki/Extractors#exporting-youtube-cookies) before importing a YouTube session.

Local transcription is optional and needs a separate model download. SponsorBlock is also optional and contacts its service when used. No third-party site, private account download or browser pairing is promised by the screenshots above.

## Where your data goes

The installed app keeps state in `%LOCALAPPDATA%\AstraDownloader`. A new portable folder keeps it under `data` beside its executable. That includes settings, queue, history and stored sign-ins. Media goes to your chosen output folders.

Cookies are filtered to the selected site's registrable domain. yt-dlp receives them when needed and can send them to that site. The interface and local API expose sign-in metadata, not the stored secrets. Settings exports omit cookies and credentials. A site username or password passed to yt-dlp can be visible to another process running as your Windows user.

The local API uses loopback addresses and session-token checks. Download URL checks reject explicit private or local IP targets and embedded credentials, but **they are not a network sandbox**: DNS results and redirects can still reach addresses those checks don't resolve. See the [threat model](docs/yt-dlp-cookie-threat-model.md) and [security policy](SECURITY.md).

## Privacy

Astra Downloader doesn't collect telemetry or analytics and never gives your PC an ID. It downloads from the sites you give it. On its own it contacts only GitHub, for these:

| What | When | How to turn it off |
| --- | --- | --- |
| App update check | About 90 seconds after start, then every six hours | **Check GitHub for new versions** in Settings under Maintenance or in the install window, or `--no-update-check` with `--install` |
| yt-dlp updates | At most every 12 hours, when the server starts, during the six-hour self-check and when the queue goes idle. After a site refuses a download it can check again an hour after the last check. | **Keep yt-dlp up to date automatically** in the same two places, or `--no-ytdlp-updates` with `--install` |
| FFmpeg refresh | During the six-hour self-check, when FFmpeg is over 30 days old and nothing is downloading | Pin FFmpeg's version in Settings under Maintenance. There's no other switch yet. |
| Setup and repairs | First-run setup downloads yt-dlp, FFmpeg, the app icon and, when YouTube needs one, a JavaScript runtime (Deno or QuickJS). The self-check replaces any of them that goes missing or stops working. | None. Every download is checked against its published SHA-256. |

These requests carry the stock User-Agent of the Python requests library and no account, ID or settings. Astra reads the time and its remaining GitHub API allowance from the same responses instead of asking again.

While it checks a signed update, Windows may fetch a certificate the PC doesn't have yet, such as its trusted root list from Microsoft. Astra doesn't ask for revocation lookups.

A few features you turn on talk to other services:

- Local subtitles download whisper.cpp from GitHub and its speech model from Hugging Face.
- SponsorBlock asks sponsor.ajay.app which parts of a video to skip.
- A webhook posts each finished download's details to the address you enter.
- Kick videos are looked up through Kick's own playback service.
- Subscriptions check the channels you add, on the schedule you set.

## Run or build from source

Python 3.11+ is the source runtime floor. The release build uses Python 3.13 on Windows x64.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-virtualenv -r astra_downloader/requirements.txt
.\.venv\Scripts\python.exe astra_downloader/astra_downloader.py
```

Dependencies aren't installed during import. To run the tests and `npm run check`, add `--group check` to that install. [Building and verification](docs/BUILDING.md) covers the pinned release environment, both package layouts and the local checks.

## License and project files

Astra Downloader's code is [MIT licensed](LICENSE). Bundled libraries and downloaded helpers keep their own licenses. Each release includes dependency provenance; the [license policy](astra_downloader/license-policy.json) records the package requirements. The portable layout leaves Qt libraries replaceable.

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Report a problem](https://github.com/SysAdminDoc/AstraDownloader/issues) · [Brand concepts and original captures](assets/concepts/2026-09-09-marketing/README.md)
