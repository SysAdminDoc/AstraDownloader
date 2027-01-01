# Building and checking Astra Downloader v2.20.0

[Back to the project](../README.md)

Builds run locally on Windows x64. The release environment uses CPython 3.13 and the reviewed dependency graph, including PyInstaller. A system Python installation with different transitive versions is rejected by the builder.

## Release environment

```powershell
py -3.13 -m venv .release-venv
.\.release-venv\Scripts\python.exe -m pip install --require-virtualenv -r astra_downloader/constraints-release.txt
.\.release-venv\Scripts\python.exe astra_downloader/build.py
```

The constraints file lists the exact reviewed graph. The builder checks installed versions and active dependency edges against it before producing anything. It also refuses to run from any Python but `.release-venv`, with a package installed there that the constraints don't list (pip aside), or with `PYTHONPATH` or `PYTHONHOME` set. It builds both `AstraDownloader.exe` and `AstraDownloader-onedir.zip`, with separate SHA-256 sidecars. Existing build outputs are cleaned first. The translation catalogues are compiled on every build with the `pyside6-lrelease.exe` that PySide6 installs beside the venv's Python, so the venv doesn't need activating. If the builder can't find it, the build stops rather than ship catalogues it didn't compile.

The build subprocess uses only the active Python environment and Windows system directories for its executable search path. Native-library origins are checked after collection. This prevents an unrelated tool's DLL from entering a release merely because its folder appeared on the caller's PATH.

The portable archive leaves the Qt libraries replaceable. Keep both layouts available at the same version, with their shared build metadata. Distribution obligations are recorded in the [license policy](../astra_downloader/license-policy.json); do not infer a bundled library's license from the app's MIT license.

```powershell
npm run release:stage
```

Staging resolves pinned helper metadata, writes the CycloneDX SBOM and PEP 751 lock, and validates the complete candidate before replacing the staged release. A failed helper, hash, inventory or provenance check leaves the previous staged set unchanged.

These builds aren't Authenticode-signed. Do not describe a checksum as a publisher signature.

## Signed builds

SignPath Foundation only signs files built on GitHub-hosted runners, so a signed release comes from the hand-started [signed release workflow](../.github/workflows/release-signed.yml) instead of a local build. It builds both layouts the same way as above, sends them to SignPath with the [artifact configuration](../packaging/signpath/release.xml), and waits for the request to be approved there. `scripts/adopt-signed-release.js` then checks that signing added an Authenticode signature to each `AstraDownloader.exe` and changed nothing else, down to every other file in the one-folder ZIP. After that it rewrites the build metadata and both SHA-256 sidecars for the signed bytes. Download the `release-files-signed` artifact and stage it locally:

```powershell
npm run release:stage -- <folder>\AstraDownloader.exe <folder>\companion-build-metadata.json <folder>\AstraDownloader-onedir.zip
```

Until the `SIGNPATH_*` repository variables and the `SIGNPATH_API_TOKEN` secret are set, a run uploads the unsigned files only. With `SIGNPATH_SIGNING_POLICY_SLUG` set to `test-signing`, the files carry SignPath's test certificate, upload as `release-files-test-signed`, and never ship.

## Local checks

The one-file setup path verifies a staged copy before replacing the installed executable. Shutdown first uses the installed app's control channel, then a bounded fallback for processes whose paths, ownership and process identities match that installation. It never terminates processes by executable name alone. After replacement, setup refreshes shortcuts and browser registrations and launches the installed version. `--install` remains silent and relaunches in the background only when replacing a running instance. Portable one-file and one-folder launches bypass managed setup.

Setup preserves application state and downloaded media. Active jobs are interrupted, and unfinished queue entries return paused. Installer tests cover the file transaction, rollback and process selection with controlled fixtures. The progress-dialog tests run offscreen. These checks don't replace a packaged first-run and upgrade check.

Use a Git checkout with tags for the full gate. Node 22+ and Python 3.13 must be available. The tools the gates need are declared as dependency groups in `pyproject.toml`, so a clean environment needs one install command (pip 25.1 or newer reads `--group`). Install the `check` group. It's the `test` group (the pytest plugins) plus pip-audit for the dependency audit:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-virtualenv -r astra_downloader/requirements.txt --group check
.\.venv\Scripts\Activate.ps1
npm run check
```

While a virtual environment is active, `npm run check` runs the Python gates and the dependency audit on that environment's interpreter. Without one it uses `py -3.13`, which then needs the same install. `--group test` is enough if you only run pytest. Keep development tools out of the reviewed release environment.

```powershell
npm test
py -3.13 -m pytest -rs       # 1719 tests collected; the gate verifies this count
npm run check
npm run smoke:gui
```

Add `-n 2` to the pytest command to limit parallel testing to two workers.

The command runs all nine gates: both test suites, port-catalogue agreement, catch-reason checks, license inventory, site registry, translations, version agreement and dependency auditing. Missing interpreters count as a failure, not a pass.

Version agreement includes the package, app constant, README badge, newest changelog entry, Scoop manifest and a named regression test. It also requires a local `vX.Y.Z` tag. For a new release, test the candidate, make the local release commit and tag, then run the complete gate **before pushing**. The source ZIP has no Git metadata and cannot establish tag agreement by itself.

## Isolated package review

The packaged app supports a bounded capture run:

```powershell
.\AstraDownloader.exe --review-dir C:\temp\astra-review-new
```

Choose a directory that doesn't exist. The mode creates its own profile, forces Qt's offscreen backend before Qt loads, captures real widgets, writes `review.json` and exits. Seeded queue entries are labeled as examples in the report. No tools are downloaded, no media transfer starts, no API listens, and no browser or system integration is registered. It doesn't read the system clipboard.

Run this on each distribution layout. The review also exercises setup progress, success and error handling, with two setup captures. Review the images, not just the process exit code. A source-window render doesn't establish that the executable contains every required module.

The larger `smoke:gui` suite covers 90 fixture states, including small layouts and translated pages. It writes under `build/companion-ui-smoke`. Preserve earlier captures before regenerating them if they are part of a review record.

For a network smoke test, set `ASTRA_YTDLP_SMOKE_URL` to a small public clip you have permission to download, then run `npm run smoke:yt-dlp` or `npm run smoke:yt-dlp:managed`. Don't use a private browser session as test data. Keep a record of the source, its license and the output check.
