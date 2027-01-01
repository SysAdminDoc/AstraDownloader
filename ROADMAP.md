# Roadmap

Actionable work only. Historical and completed roadmap material is archived in CHANGELOG.md; blocked work is kept in Roadmap_Blocked.md.

## Research-Driven Additions

ID scheme: `AD-nn`, continue sequentially from the highest ID ever used, retired ones included (AD-187 as of 2026-12-31).

### P0

### P1

### P2
- [ ] P2 | AD-187 | Run the unpacked yt-dlp under Smart App Control on a clean Windows 11 PC
  Why: AD-184 moved Astra to `yt-dlp_win.zip`, whose `_internal` folder holds 119 `.pyd` and `.dll` files, most of them unsigned. Smart App Control judges each one as it loads, so a passing `--version` doesn't prove a download works. The onefile build loads the same files from a temp folder, so the exposure should match, but nobody has checked.
  Evidence: Microsoft's Smart App Control testing guidance says it "evaluates binaries as it loads them". It can only be turned on during a clean Windows 11 install, and the test VMs on hand weren't installed with it.
  Touches: no repo code unless the check fails. A Windows 11 guest installed clean with Smart App Control on, built the way the NVMe rig was (QEMU + WHPX).
  Acceptance: with Smart App Control enforcing, a fresh Astra setup unpacks yt-dlp, a YouTube format check and a short download both finish, and the Code Integrity log shows no block for the yt-dlp folder. A block becomes a P1 that falls back to the onefile build.
  Complexity: M

### P3
