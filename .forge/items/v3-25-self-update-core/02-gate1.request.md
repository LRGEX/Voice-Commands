# Gate 1 request — item v3-25-self-update-core (2026-12-08T16:39:15.595Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-25-self-update-core · TIER 1 (code, risk high, GATE-EFFORT high) — greenfield feature, no defect to reproduce.

SYMPTOM
not reproduced as a failure: the symptom IS the absence. MEASURED: `grep -rn "updater" installer/VoiceCommands.iss controller.py app.py` → no match (exit 1); `grep -rn "/RELAUNCH" installer/` → no match; `ls tests/test_self_update_core.py` → absent; HEAD = 18b65f8. The install layout the acceptance keys on exists: `ls "$LOCALAPPDATA/Programs/VoiceCommands"` → VoiceCommands.exe + unins000.dat + unins000.exe. Baseline of the suites this lands on: `py -3 -m pytest -q tests/test_packaging.py tests/test_installer.py` → "5 passed, 1 skipped in 2.90s".

ROOT CAUSE
No code: the feature has never been written (0 commits touch an updater; `git log --all` ends at 18b65f8 roadmap lock). The ground the fix lands on is MEASURED as:
- controller.py:43 JOIN_TIMEOUT = 2.0; :44-50 the thread names (vcv-listener/dispatch/model/sound/action-test/reconnect — no vcv-update yet); :512-533 exit() closes, stops listener/hotkey, joins only the dispatcher; :1386-1418 snapshot() returns 18 fixed keys, no "update".
- app.py:58-63 --self-test returns above the lock; :65-126 main() wiring (controller:106, tray:115, window.start:126); the `--quit` path is in __main__ above main().
- installer/VoiceCommands.iss:150-152 is the only [Run] entry, pinned verbatim by tests/test_installer.py:101-103; :157+ [Code] holds only QuitRunningInstance/PrepareToInstall/CurUninstallStepChanged; tests/test_installer.py:127 pins `text.count("QuitRunningInstance();") == 3`.
- Version/tag/asset chain is real: version.py VERSION="2.3.0"; build_installer.py:73 output base f"{build_exe.NAME}Setup-{version}" (NAME="VoiceCommands", build_exe.py:73) → "VoiceCommandsSetup-2.3.0.exe"; .github/workflows/release.yml:7,24 tags are "v<version>".
- Inno syntax proof (MEASURED, no GUI, temp only): a canary .iss with the exact `function HasRelaunchSwitch(): Boolean` (ParamCount/ParamStr loop) and `Filename: "{app}\probe.exe"; Flags: nowait postinstall; Check: HasRelaunchSwitch` compiled with Inno Setup 6.7.3 ISCC → "Successful compile (1.782 sec)".
- Blast radius MEASURED: `import updater` at controller.py's import block (28-39) breaks tests/test_packaging.py:53-68 because the AST scan buckets every PRODUCT_MODULE root not in LOCAL_MODULES as third-party. Simulated on a `git archive` copy in %TEMP% with only `import updater` added: `imported - RUNTIME = ['updater']`, and the real test run there → "1 failed". Adding "updater" to LOCAL_MODULES restores the pass.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- updater.py (stdlib only): resolve every injectable seam in the function body (L67) — `urllib.request.urlopen`, `os._exit`, `version.VERSION`; `SuspendedProcess` must fetch kernel32 as `ctypes.WinDLL("kernel32", use_last_error=True)` (plain `windll` keeps last_error=0, so WinError would be empty) and cite CreateProcessW/create-process-flags (CREATE_SUSPENDED 0x4)/ResumeThread/TerminateProcess/CloseHandle; progress divides only when total is truthy (Content-Length may be absent).
- controller.py: "update" dict guarded by its own `_update_lock`, leaf-most (never held while calling launcher/teardown/exit, else it inverts with snapshot()'s _run_lock); snapshot copies it under that lock; `check_for_update`/`install_update` treat "in flight" as `_update_thread.is_alive()`; exit() sets the cancel event and SKIPS the join when status=="installing" OR the caller is `vcv-update`/the teardown thread — otherwise teardown→exit() waits JOIN_TIMEOUT for the install thread that is itself waiting for teardown (bounded 2 s stall in the real upgrade, and in every REG run).
- app.py: sweep + `check_for_update(silent=True)` after window.start, before mainloop; no `_notify()` from vcv-update (window polls snapshot at 100 ms, window.py:10); self-test/quit paths already return above main().
- installer/VoiceCommands.iss: second [Run] entry + [Code] HasRelaunchSwitch (Uppercase(ParamStr(I)) = '/RELAUNCH'); never touch line 150-152 (tests/test_installer.py:102) or the 3 QuitRunningInstance occurrences (:127).
- L63 files also required although SCOPE omits them: self_test.py `_check_imports`, tests/test_packaging.py PRODUCT_MODULES + LOCAL_MODULES ("updater") — access check: test_packaging fails without it (MEASURED above).
- tests/conftest.py: autouse guard patches urllib.request.urlopen to raise AssertionError, RAISE ONLY (no touched-list teardown assert): the four in-process real `app.main()` runs (tests/test_app.py:73,172,246; tests/test_quit.py:143) start the silent startup check, and a teardown assert would fail all of them.
- tests/test_self_update_core.py: import the new module via `app_helpers.tray_module("updater")` — MEASURED today: `Failed: updater.py is not built yet` (assertion, not a load error, so fail-before is valid). Add a module-autouse canary that forbids `updater.SuspendedProcess.create` (a forgotten process_factory would silently run the REAL setup = install/uninstall the user's app) and forbids `os._exit` (a forgotten exit_fn kills pytest). REG V325_REG = injected check/download/launch seams + real launch_update with an injected process_factory: order create→teardown→resume→exit_fn, failed create skips teardown+exit, SHA mismatch deletes the file and reports status="error".
REGRESSION: V325_REG in tests/test_self_update_core.py · `py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG`
Must stay green: tests/test_packaging.py, tests/test_installer.py, tests/test_controller.py, tests/test_app.py, tests/test_quit.py, tests/test_self_test.py.

ALTERNATIVES CONSIDERED
- A separate updater helper .exe/process instead of the suspended handoff: rejected — I59 locks the LPM `updates_windows.rs` pattern (create suspended → tear down → resume), and a second exe needs new packaging/self-test surface.
- Resolve `urllib.request.urlopen` once at module import (a module constant): rejected — L67/project style resolves seams at call time so conftest's monkeypatch can intercept; a constant would make the urlopen guard vacuous.
- Reuse `autostart.frozen()` for is_installed: rejected — autostart.py is out of SCOPE and is about the Run key; an install test would then read real registry state.

RISK / BLAST RADIUS
- The 4 existing real-app.main() tests will exercise the startup check on the guarded urlopen; the controller's silent path must swallow Exception (status idle, empty message) or the traceback noise/failure lands in test_app/test_quit.
- Those same tests will also run `sweep_leftovers()` against the REAL %TEMP% (only `vcv-update-*-setup.exe`; no such file can exist before this ships, so no data at risk — but it is a real-system write from the suite).
- Snapshot gains a key and a lock: window.py/tray.py read named keys only (window.py:3498-3508), so the extra key is inert; adding `_update_lock` must not create a lock-order cycle with _toggle_lock/_run_lock.
- Thread census tests only count vcv-listener/vcv-dispatch/vcv-quit-watch (app_helpers.py:209-217, test_quit.py:162) → a vcv-update thread cannot break them, but it must not outlive exit().
- Must NOT change: the skipifsilent [Run] line, the 3 QuitRunningInstance occurrences, QuitArgs/--quit, JOIN_TIMEOUT's use for listener/dispatcher, or any existing snapshot key.

QUESTION FOR ARCHITECT
SCOPE lists only updater.py/installer/controller/app/tests-conftest/test_self_update_core, but L63 (and MEASURED test_packaging failure) requires editing self_test.py `_check_imports` and tests/test_packaging.py PRODUCT_MODULES+LOCAL_MODULES — may the builder edit those two files?

## LESSONS PROPOSED
- Adding `import <newlocal>` to an existing PRODUCT_MODULE makes tests/test_packaging.py fail unless the name joins LOCAL_MODULES (unlisted roots are counted as third-party). Measured: diff `['updater']`, real test failure on a git-archive copy.
- tests/test_app.py:73,172,246 and tests/test_quit.py:143 drive the REAL `app.main()` in-process: any new unconditional startup worker (network check, temp sweep) also runs inside those tests, so a "record and assert at teardown" network guard fails them.
- `app_helpers.tray_module(name)` is the fail-before-safe way to import a new greenfield module: it yields `Failed: <name>.py is not built yet` (assertion), never a load error.
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-25-self-update-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
