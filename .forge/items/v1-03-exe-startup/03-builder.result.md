## v1-03 — done

**What changed (why)**
- `autostart.py` (new): `is_enabled` / `enable` / `disable` / `reason` / `migrate` on `HKCU\...\CurrentVersion\Run`, value `VoiceCommands`, data = the quoted absolute path of the running `.exe`; stdlib `winreg` only (docs cited in the module: python winreg + MS "Run and RunOnce Registry Keys"), no admin, no new dependency. Every function takes `key_path`/`value_name`; the Startup folder is injectable. Frozen-only: from source the switch is disabled ("available in VoiceCommands.exe") and `enable()` refuses. N1: `is_enabled` compares `normcase(abspath())` with the running exe and `reason()` names the other copy. N3: the Run value is written FIRST, the `.vbs` deleted after; a foreign `.vbs` is kept with a message.
- `controller.py`: `refresh_autostart()` / `set_autostart()` / `migrate_autostart()`, four new `snapshot()` keys, the migration line in `autostart_message` (not `warnings`), every change notifies itself (L19); nothing is read at construction.
- `tray.py`: 5th item "Start with Windows" (`checked`/`enabled` callables). N2 honoured — no `update_menu()`; the docstring now states why and the resulting "shows at the next tray click" limit.
- `window.py`: "App" section (Commands tab) with the switch + reason label; write on `vcv-autostart`, paint compares with the widget so a refused write reverts (L31).
- `app.py`: one `migrate_autostart()` after the controller, before tray/window. `self_test.py`: new `autostart` check (READ only, never migrates), 8 modules.
- Removed `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat`, `tests/test_startup_bats.py`; its requirements guard MOVED to `tests/test_packaging.py` (+ `autostart.py`). `requirements*.txt` unchanged. `BUILD.md`: "Start with Windows", "run from source: `py -3 app.py`", 8 modules.

**Tests**
- `py -3 -m pytest -q` → **167 passed, 1 skipped** (full suite, after the fix).
- `py -3 -m pytest -q tests/test_autostart.py -k V103_REG` → 1 passed, exit 0.
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow` → **1 passed in 29.8 s** (v1-02 build test still green).
- Frozen build + its own self-test (kept output): `OK imports -- 8 modules … OK tray … OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: off`, `RESULT: ok`, exit 0. From source: same, `frozen: False`, exit 0.
- Guard (N4): autouse `tests/conftest.py` fixture fails any write through `...\CurrentVersion\Run`/`RunOnce` or into the real Startup folder; two tests prove it trips (`KEY_READ` handles, so a missing guard would raise PermissionError/FileNotFoundError instead of passing). Real Run key and real Startup `.vbs` verified untouched; test-only key deleted after every test (`HKCU\Software\VoiceCommandsTest` absent).

## DOCS FOR ARCHITECT
- `CLAUDE.md` lines 15, 24–27 are now false. Proposed: `discord_clip_voice.py` — "the console listener for debugging (`py -3 discord_clip_voice.py`)". Replace the `Start.bat`/`Start-Console.bat`/`Enable-Startup.bat`/`Disable-Startup.bat` bullets with: "**Start with Windows** lives in the app (`autostart.py`): tray menu + Commands→App switch, one `VoiceCommands` value in `HKCU\...\CurrentVersion\Run` holding the quoted path of the running `VoiceCommands.exe`. From source the switch is disabled. On its first frozen start the app migrates the old Startup VBS (writes the Run value first, then deletes the VBS; a foreign VBS is kept with a warning). The tray menu is only rebuilt on a tray click, so a window-side toggle shows there at the next tray action." Also "Never run two listeners at once (autostart plus a manual start)". Run from source: `py -3 app.py`.
- `.gitignore` still says "Vosk model (Start.bat downloads it)" and keeps `start-error.log` — both stale now; left untouched (out of scope).
- N2 limit: a window-side toggle does not repaint the tray menu until the next tray click (same as "Listening"); no `update_menu()` proof was found, so the docstring rule stands.

## LESSONS PROPOSED
- pystray's `MenuItem.checked/enabled` properties are live callables (`_base._wrap`), so a test can read the state without `update_menu()`; the DRAWN menu stays stale until the next click. (v1-03)
- A conftest guard that patches `winreg` must remember which `sub_key` each `PyHKEY` was opened with (id + keep-alive): a handle alone cannot tell the real Run key from a test key, and a write straight on `HKEY_CURRENT_USER` must be refused too. (v1-03)

REGRESSION: test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_autostart.py -k V103_REG
DONE ee01f7d
