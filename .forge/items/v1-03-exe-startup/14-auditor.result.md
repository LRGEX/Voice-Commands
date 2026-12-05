## Q1 — does it fix the item? **PASS**

Root cause verified at the pre-fix commit `02d7ca9`: no code touched the Run key; the only autostart was the Startup `.vbs` calling `Start.bat`. The fix is one module, one caller, no duplicate paths:

- `autostart.py:84,96,115,130` — `is_enabled/reason/enable/disable` on `HKCU\...\CurrentVersion\Run`, quoted `os.path.abspath(sys.executable)`, stdlib `winreg`; `same_path` (`:58`) = `normcase(abspath())` per N1.
- `autostart.py:42-49,122` — `frozen()` gate; from source `running_exe()` is `None`, `enable()` refuses, only "value exists" is reported.
- `autostart.py:151-183` — `migrate()` enables the Run value **first** (`:175`), deletes the `.vbs` after; non-`Start.bat` `.vbs` kept with a message. The user's real VBS (`...\Start.bat`, read this run) matches the detector.
- `app.py:81` — the single production call, before window/tray; `controller.py:176,194,218` own the state; `tray.py:126` and `window.py:813` follow the controller; `window.py:999` shows the line on the Status tab.
- `self_test.py:122-128,175` adds the read-only `autostart` check. Grep found no other `winreg`/`CurrentVersion`/Startup writer in product code.

## Tests I ran (this checkout, HEAD `0b4657e`)

- `py -3 -m pytest -q` → **176 passed, 1 skipped** (61 s; skip = the `slow` build).
- `py -3 -m pytest -q tests/test_autostart.py` → **17 passed**.
- `... tests/test_window.py tests/test_app.py tests/test_tray.py tests/test_self_test.py tests/test_packaging.py tests/test_autostart.py` → **54 passed, 1 skipped**.
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow tests/test_self_test.py::test_the_frozen_exe_passes_the_self_test` → **1 passed** (30.6 s): the frozen exe's `--self-test` exits 0 with all eight `OK` checks incl. `autostart`.

## Test-quality note

Fail-before is the L18 shape (pre-fix fails as `autostart.py is not built yet`, an assertion, not a load error) — acceptable for a new module, but it does not by itself prove the assertions target the behaviour. I mutated a detached worktree at `0b4657e` (removed afterwards; tree clean):

- delete `controller.migrate_autostart()` from `app.py:81` → `test_app_main_migrates_the_old_start_bat_vbs` **fails** (wiring, not tautology);
- drop the `os.remove` in `migrate()` → the labelled `_V103_REG` test **fails**;
- swap to delete-before-enable → `test_a_failed_write_keeps_the_vbs` **fails** (N3 order is real);
- delete `self._notify()` in `refresh_autostart` → the new `test_a_tray_side_toggle_shows_in_the_window_switch` **fails** (drain only renders on a queued request, so the notify is genuinely pinned).

The key/temp isolation holds: after the full suite the real `HKCU\...\Run` has its 11 original values and **no** `VoiceCommands`, the real Startup folder still holds `DiscordClipVoice.vbs`, and no `HKCU\Software\VoiceCommandsTest` key is left. The `DeleteKey` proof now uses a canary name (`tests/test_autostart.py:364`) and is harmless if the guard regresses, as the previous audit required.

## Q2 — findings

**Minor (coverage, proven):** the item's "one status line on the Status tab" is pinned only as `migrate()`'s return value and `snapshot["autostart_message"]`. Deleting the `window.py:999-1000` append leaves `tests/test_window.py tests/test_app.py tests/test_autostart.py` at **41 passed**. The behaviour itself is correct — a scratch test (temp worktree) drove migration → `notice_label` = `"moved autostart to VoiceCommands.exe"` — but no committed test protects it. Add one window-side assertion.
**Minor (N4 letter):** `tests/test_autostart.py:321` opens the **real** Run key (`KEY_READ`, skips if absent) and attempts `SetValueEx/DeleteValue` on the real value. N4 says the real Run key is read only in `self_test`. Harmless (a `KEY_READ` handle cannot write), but it is the one guard test that is not canary-based and it depends on the key existing; the canary trick cannot exercise the handle branch, so leave it and say why.
**Minor (guard breadth):** `conftest.py:169,179` now covers `os.open`/`os.mkdir`, but `os.rmdir` (the real Startup folder is removable when empty), `os.symlink`, `os.truncate` and `CreateKeyEx` on the real Run key are still unguarded; no product path uses them. The fixture docstring lists exactly what is covered — accurate; the per-test docstring's "every write form" overstates it.
**Minor (evidence):** moving the `_V103_REG` marker to the unit test leaves the `app.main` wiring pin unlabelled, so the runner's marker fail-before no longer covers it (I proved it by mutation instead).
**Note (Architect):** `CLAUDE.md:15,24-27` still documents `Start.bat`, `Start-Console.bat`, the two Startup `.bat`s and the VBS; the builder may not edit it, so the result's "DOCS FOR ARCHITECT" must replace those lines (and pending item 4 is now done by v1-02/03).
**Note (N5, measured):** nothing is migrated on this PC yet — the real VBS still points at `<repo>\Start.bat` and the Run key has no `VoiceCommands` value. Merging deletes `Start.bat`; the installed exe must run once **before** the next logout.

## LESSONS PROPOSED
- A safety guard's own test must stay harmless when the guard regresses: prove it with a nonexistent canary name (`tests/test_autostart.py:364`), never the user's real key/value.
- Mutation-test each user-visible requirement, not just the controller field: deleting `window.py:999-1000` kept 41 relevant tests green while the Status-tab line vanished.
- [runner] A `-k <MARKER>` fail-before only proves the labelled test; an unlabelled wiring pin (e.g. `test_app.py`'s `app.main` call) is outside it and needs a hand mutation or its own marker.

VERDICT: ACCEPT
