TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: Users have no in-app way to check for new GitHub Releases of Voice Commands or update the installed app in place; they must manually download and run `VoiceCommandsSetup-<version>.exe` from GitHub.
REPRO: Inspect the repo: there is no `updater.py` module, no `/RELAUNCH` switch in `installer/VoiceCommands.iss`, and `controller.py` / `app.py` expose no `check_for_update()` / `install_update()` workflow or `snapshot()["update"]` state.
SCOPE: updater.py (new), installer/VoiceCommands.iss, controller.py, app.py, tests/conftest.py, tests/test_self_update_core.py (new). Do NOT touch window.py, settings.py, listener.py, actions.py, tray.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. New `updater.py` (Python stdlib ONLY — `urllib.request`, `json`, `hashlib`, `tempfile`, `os`, `sys`, `ctypes`, `pathlib`, `threading`; zero new third-party dependencies):
   - Constants: `REPO = "LRGEX/Voice-Commands"`, `LATEST_RELEASE_URL = "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest"`, `SETUP_PREFIX = "vcv-update-"`, `SETUP_SUFFIX = "-setup.exe"`, `INSTALLER_ARGS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH")`.
   - Version comparison: `parse_version(text) -> tuple[int, int, int]` (strips leading `"v"`/`"V"`, parses up to 3 integer parts cleanly) and `is_newer(latest, current) -> bool`.
   - Install detection: `is_installed(executable=None) -> bool` returns `True` ONLY when the running app is a frozen exe (`getattr(sys, "frozen", False)` when `executable is None`) AND `unins000.exe` exists in the same directory as the executable (dev/source runs return `False`).
   - Temp sweep: `sweep_leftovers(temp_dir=None)` removes ONLY files matching `vcv-update-*-setup.exe` in `temp_dir` (default `tempfile.gettempdir()`), silently ignoring `OSError` (e.g. still-running setup) and leaving all other files untouched.
   - Release check: `check_latest(current_version=None, opener=None, timeout=10.0) -> UpdateInfo` fetches `LATEST_RELEASE_URL` with `User-Agent: VoiceCommands/<version>` using injectable `opener` (defaulting at call time to `urllib.request.urlopen`), parses `tag_name`, finds the `VoiceCommandsSetup-*.exe` asset's `browser_download_url` and optional `digest` (`"sha256:..."` → hex string or `None`), and returns `UpdateInfo(current_version, latest_version, update_available, download_url, sha256, release_url)`. Raises `UpdateError` on network/HTTP/JSON/missing-asset errors.
   - Streaming download + SHA-256 verification: `download_installer(url, dest_dir=None, expected_sha256=None, on_progress=None, opener=None, cancel_event=None, timeout=30.0) -> str`:
     - Streams response chunks to a unique `vcv-update-<token>-setup.exe` file in `dest_dir` (default `tempfile.gettempdir()`), updating SHA-256 incrementally and calling `on_progress(downloaded, total)` (`total` is `int | None` from `Content-Length`).
     - If `expected_sha256` is provided and does not match the computed digest (case-insensitive, stripping optional `"sha256:"` prefix), deletes the temp file and raises `UpdateError`.
     - If cancelled (`cancel_event.is_set()`) or any network/IO error occurs, deletes the partial temp file and raises `UpdateError`.
   - Safe suspended handoff (exact LPM `updates_windows.rs` pattern):
     - `build_command_line(setup_path, args=INSTALLER_ARGS) -> str` quotes `setup_path` and appends args.
     - `SuspendedProcess` wraps Win32 `kernel32.CreateProcessW` with `CREATE_SUSPENDED = 0x00000004` (`ctypes`), `ResumeThread`, `TerminateProcess`, `CloseHandle` (and terminates+closes if never resumed).
     - `launch_update(setup_path, teardown=None, exit_fn=None, process_factory=None, teardown_timeout=8.0)`:
       1. Creates the installer process **suspended** FIRST (via `process_factory` or `SuspendedProcess.create(setup_path, INSTALLER_ARGS)`). If creation fails (e.g. antivirus blocks it), raises `UpdateError` WITHOUT calling `teardown` or `exit_fn` (app stays alive!).
       2. Runs `teardown()` on a daemon thread bounded by `teardown_timeout` seconds (so a stuck teardown never prevents the update).
       3. Calls `process.resume()`.
       4. Calls `exit_fn(0)` (default `os._exit(0)`).
2. `installer/VoiceCommands.iss`:
   - Add `[Code]` function `HasRelaunchSwitch(): Boolean` that scans `ParamCount` / `ParamStr(I)` for `/RELAUNCH` (case-insensitive).
   - Add a second `[Run]` entry: `Filename: "{app}\{#ExeName}"; Flags: nowait postinstall; Check: HasRelaunchSwitch` (keep the existing `skipifsilent` entry untouched so normal `/VERYSILENT` installs in CI and tests do NOT auto-launch!).
3. `controller.py` and `app.py`:
   - `AppController.__init__` accepts optional injectable seams: `update_checker=None`, `update_downloader=None`, `update_launcher=None`, `is_installed=None` (all resolved at call time to `updater.*` defaults).
   - `controller.snapshot()` includes `"update"`: a dict copy with keys `status` (`"idle" | "checking" | "available" | "up_to_date" | "downloading" | "installing" | "error"`), `current_version`, `latest_version` (`str | None`), `progress` (`float | None`, `0.0..1.0`), `message` (`str`), `can_install` (`bool`), `release_url` (`str | None`).
   - `controller.check_for_update(silent=False)`: spawns at most ONE `vcv-update` daemon thread (no-op if an update check/install is already in flight or `_closed`). On success, sets `status="available"` (when `update_available`) or `"up_to_date"`. On error: if `silent=True` (startup background check), resets quietly to `status="idle"` with empty `message` (never alarms an offline user); if `silent=False` (manual check), sets `status="error"` with human-readable `message`.
   - `controller.install_update(on_teardown=None)`: runs on `vcv-update` (no-op if already downloading/installing or `_closed`). Refuses cleanly (`status="error"`) if `not is_installed()` or no update URL is available. Otherwise sets `status="downloading"` with live `progress` updates, verifies SHA-256, sets `status="installing"`, and calls `update_launcher(setup_path, teardown=..., exit_fn=...)` where teardown invokes `on_teardown()` (if given) and `self.exit()`. If launch fails, sets `status="error"` and leaves the controller alive!
   - `controller.exit()` sets a cancel event for any in-flight update download and joins `vcv-update` (bounded by `JOIN_TIMEOUT`, skipping join if called from `vcv-update` itself during `install_update` teardown!).
   - `app.py`: calls `updater.sweep_leftovers()` at startup and triggers `controller.check_for_update(silent=True)` once after startup (only when running normally, never in `--self-test` or `--quit`).
4. Test safety & hygiene:
   - In `tests/conftest.py`: add an autouse guard blocking real `urllib.request.urlopen` calls in tests (raising `AssertionError` if any test accidentally hits the network; tests that test `updater.py` pass an explicit `opener=` seam).
   - In `tests/test_self_update_core.py`: cover version parsing/comparison, `is_installed`, `sweep_leftovers` (only deletes `vcv-update-*-setup.exe`), `check_latest` (available, up-to-date, HTTP/JSON/missing-asset errors), `download_installer` (progress callbacks, SHA-256 pass + mismatch deletes temp file, cancel deletes temp file), `launch_update` (suspended create → teardown → resume → exit order; failed create skips teardown & exit; slow teardown bounded by timeout), `installer/VoiceCommands.iss` `/RELAUNCH` entry check, and `AppController` check/silent-offline/install/not-installed/exit-teardown flows using `threading.Event` barriers and `close_controller()`.
   - Cite installed-package / Microsoft Win32 / Inno Setup docs for every NEW external API call (`CreateProcessW`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, `ParamCount`/`ParamStr`).
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_core.py` includes a `V325_REG` test that verifies end-to-end `AppController.check_for_update()` → `install_update()` with injected seams (streaming download with SHA-256 verification → `CREATE_SUSPENDED` create → teardown → resume → exit order, AND verifying that a failed `create` leaves the app running without calling teardown/exit, AND a SHA-256 mismatch deletes the temp file and reports `status="error"`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG`
