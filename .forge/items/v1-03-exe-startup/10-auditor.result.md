## Q1 — does it fix the item?

**PASS (product).** Pre-fix root cause verified at `02d7ca9`: no code touched the Run key; the only autostart was the Startup `.vbs` running `Start.bat`. The diff removes that and wires the new mechanism end to end:

- `autostart.py:31,88,115,130,151` — quoted `os.path.abspath(sys.executable)` into `HKCU\...\Run` via stdlib `winreg`; every function takes `key_path`/`value_name`; docs cited in the module docstring.
- `autostart.py:42-49` + `:88-102` — `frozen()` gate; from source `running_exe()` is None, so only "value exists" is reported (N1); `enable()` raises `RuntimeError` (`:122`).
- `app.py:81` — the one production migration call; `autostart.py:151-183` writes the Run value BEFORE deleting the `.vbs`, and detects the user's real VBS format (I read the actual file on this PC: it references `Start.bat`, so it matches).
- `controller.py:191-232` — `refresh_autostart`/`set_autostart`/`migrate_autostart`, state under `_run_lock`, migration line in `autostart_message` (survives a listener restart; `_start_locked` only clears `warnings`).
- `tray.py:126` menu item follows controller state; `window.py:447-462,813-837,1058-1072` App section, registry-driven repaint, write on a worker (L31); `window.py:999` shows the migration line.
- `self_test.py:122-128,175` adds the READ-only `autostart` check; the four `.bat` files are deleted, `tests/test_packaging.py:1-9` keeps the requirements-coverage check that lived in the deleted `test_startup_bats.py`, `BUILD.md` gains the Start-with-Windows / run-from-source text. No new dependency (`test_packaging.py:57-60`).

## Tests I ran

- `py -3 -m pytest -q` → **175 passed, 1 skipped** (61.7 s).
- `py -3 -m pytest -q tests/test_autostart.py tests/test_window.py tests/test_tray.py` → **45 passed**.
- `py -3 -m pytest -q tests/test_app.py -k V103_REG` → **1 passed**.
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report %TEMP%\...` → exit 0, `OK autostart -- ...Run VoiceCommands: off`, `RESULT: ok`.

## Test-quality note (mutations on a `git archive` copy of d59119c in temp)

- Delete `controller.migrate_autostart()` (`app.py:81`) → V103_REG fails at `App/main() never migrated the old Startup .vbs` (`tests/test_app.py:229`), i.e. it fails for the wiring, not a tautology.
- Swap the enable/remove order in `autostart.migrate` → `test_a_failed_write_keeps_the_vbs` fails at `assert vbs.exists()` — the N3 order is genuinely pinned.
- Fail-before's pre-fix failure is the missing module (`app_helpers`), the accepted L18 shape; the post-fix mutation above shows the assertion targets the defect.
- Removing the `DeleteKey` name check (`tests/conftest.py:120-129`) → the guard test fails with **`DID NOT RAISE AssertionError` and the real `HKCU\...\CurrentVersion\Run` key was actually deleted**. I restored all 11 values (`reg query` now matches the pre-mutation output, incl. OneDrive, Discord, Handy, …).

## Q2 findings

**BLOCKER — `tests/test_autostart.py:342-351` can destroy the user's autostart.** It calls `winreg.DeleteKey(<handle at HKCU\Software>, "Microsoft\Windows\CurrentVersion\Run")` with **nothing between it and the real key except the guard it is testing**. Proven above: with the name check removed, RegDeleteKey succeeds (a KEY_READ handle does not protect the child on this PC), the whole Run key is gone, and the rest of the suite still passes (`_check_autostart` reports "off"). The docstring even states the outcome. This violates the item's hard rule "never write the real `...\CurrentVersion\Run` key"; the Startup-folder guard tests are correctly fail-safe (`open()` on the directory / absent targets), this one is not. Fix: assert the refusal against a canary path that ends in `...\CurrentVersion\Run` but cannot exist (e.g. `DeleteKey(HKCU\Software, "VoiceCommandsTest\<uuid>\Microsoft\Windows\CurrentVersion\Run")`) — the predicate is what's tested, and a regressed guard can only raise FileNotFoundError.

**MINOR — the migration unit test lost the item marker.** `tests/test_autostart.py:99` was renamed `..._V103_REG` → no marker, so the runner's fail-before (V103_REG only) no longer selects the migration test the item names; only the app.main test is proven pre-fix. Keep the marker on both.

**MINOR — `tests/test_autostart.py:318-334` depends on the real Run key existing**, and after the blocker test deletes it the *next* suite run fails at `OpenKey` (in addition to the user damage). The write attempts there are harmless without the guard (measured: KEY_READ refuses `SetValueEx`/`DeleteValue`), but the fixture dependency is real.

**MINOR — "window follows a tray-side toggle" is only covered indirectly.** `tests/test_window.py:545-600` toggles from the window and checks the tray item; no test toggles from the tray and asserts the window switch (the external-change → `refresh_autostart` → repaint path covers the same notify, so impact is low).

**MINOR — the guard's "any write under the real Startup folder" (`tests/conftest.py:95`) is broader than implemented**: `os.open`, `os.mkdir`, `Path.mkdir` are not intercepted. `autostart.py` cannot reach them (builtin `open`, `os.remove`), so this is documentation precision, not a hole today.

**NOTE (Architect-owned, not a builder defect):** N5 sequencing — merging removes `Start.bat`, while the user's real VBS still points at it; the installed `.exe` must run once (migration) before the next logout.

## LESSONS PROPOSED
- A guard test must stay harmless when the guard regresses: prove the refusal with a nonexistent canary under the guarded name, never the user's real key. Mutating `tests/conftest.py:120` deleted this PC's entire HKCU Run key (11 values; restored).
- Measured on Windows 11: `winreg.DeleteKey(<handle at HKCU\Software opened KEY_READ>, "Microsoft\...\Run")` deletes the real key — KEY_READ does not protect the child.
- [runner] Renaming a test off the item marker drops it from the marker-based fail-before: the migration unit test (`tests/test_autostart.py:99`) lost `_V103_REG`, so only the app.main test was fail-before-checked.
- [runner] An existence-only fail-before (missing new module) does not prove the assertion targets the wiring; mutate the call site in a temp copy and confirm it still fails at the assertion.

VERDICT: REJECT: tests/test_autostart.py:342 deletes the real HKCU Run key when the guard it tests regresses (proven, restored); make that guard test harmless (canary key name)
