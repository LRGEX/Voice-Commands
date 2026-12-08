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
