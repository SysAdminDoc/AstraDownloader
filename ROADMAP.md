# Roadmap

Actionable work only. Historical and completed roadmap material is archived in CHANGELOG.md; blocked work is kept in Roadmap_Blocked.md.

## Research-Driven Additions

ID scheme: `AD-nn`, continue sequentially from the highest ID ever used, retired ones included (AD-187 as of 2026-12-31).

### P0

### P1

### P2
- [ ] P2 | AD-186 | Start the PySide6 6.12.1 build on a real Windows 10 PC
  Why: the README promises Windows 10 and 11, and AD-172 moved Qt to 6.12.1. The build passed its frozen review, the 90-state GUI smoke and the license inventory on Windows 11 (2026-12-31), but nobody has started it on Windows 10.
  Evidence: doc.qt.io/qt-6.12/supported-platforms.html lists "Windows 10 (1809 or later)" and says "Qt 6.12 will be the last version to support Windows 10." The test VMs on hand all run Windows 11 26100, so a Windows 10 guest has to be built.
  Touches: no repo code unless the check fails. A Windows 10 22H2 or LTSC 2021 guest built the way the NVMe rig was (QEMU + WHPX, OVMF, unattended install, a SYSTEM agent task).
  Acceptance: on Windows 10 22H2, `AstraDownloader.exe --review-dir <new folder>` exits 0 with `"passed": true`, and the onedir build does the same. A failure becomes a P1 with the missing DLL or API named.
  Complexity: M
- [ ] P2 | AD-187 | Run the unpacked yt-dlp under Smart App Control on a clean Windows 11 PC
  Why: AD-184 moved Astra to `yt-dlp_win.zip`, whose `_internal` folder holds 119 `.pyd` and `.dll` files, most of them unsigned. Smart App Control judges each one as it loads, so a passing `--version` doesn't prove a download works. The onefile build loads the same files from a temp folder, so the exposure should match, but nobody has checked.
  Evidence: Microsoft's Smart App Control testing guidance says it "evaluates binaries as it loads them". It can only be turned on during a clean Windows 11 install, and the test VMs on hand weren't installed with it.
  Touches: no repo code unless the check fails. A Windows 11 guest installed clean with Smart App Control on, built the way the NVMe rig was (QEMU + WHPX).
  Acceptance: with Smart App Control enforcing, a fresh Astra setup unpacks yt-dlp, a YouTube format check and a short download both finish, and the Code Integrity log shows no block for the yt-dlp folder. A block becomes a P1 that falls back to the onefile build.
  Complexity: M

### P3
