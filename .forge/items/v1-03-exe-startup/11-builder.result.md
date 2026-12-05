Correction round done — all five audit findings closed, tree clean, real Run key untouched (11 values, verified with `reg query`).

**What changed (4 commits on top of `d59119c`)**
- `tests/test_autostart.py` — the DeleteKey/DeleteKeyEx name check is now proven with a **canary** path (`...\VoiceCommandsTest\<uuid>\Microsoft\Windows\CurrentVersion\Run`) that cannot exist instead of the user's real Run key; the real-key test only OPENS `KEY_READ` and skips when the key is absent; the migration unit test carries the `_V103_REG` marker; the Startup-folder guard test pins `os.open`/`os.mkdir`/`os.makedirs`.
- `tests/conftest.py` — the autouse guard also refuses `os.open` with write flags and `os.mkdir` (hence `os.makedirs`, `pathlib.Path.mkdir`); docstring now lists exactly what is covered.
- `tests/test_window.py` — new test: a **tray-side** click on the real pystray item paints the window's Start-with-Windows switch ON after the notify (L19).
- `tests/test_app.py` — `app.main()` wiring test keeps every assertion, loses only its duplicate marker (law: exactly ONE labelled test).

**Test radius**
- `py -3 -m pytest -q` → **176 passed, 1 skipped**, exit 0 (twice, before and after the marker move).
- `py -3 -m pytest -q tests/test_autostart.py -k V103_REG` → 1 passed, 20 deselected (exactly one test selected).
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow` → **1 passed** (30.4 s).
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report %TEMP%\v103-selftest.txt` → exit 0, `OK autostart -- …\CurrentVersion\Run VoiceCommands: off`, `RESULT: ok`.
- Mutations in a `git archive` temp copy: name check removed → the canary test fails with `FileNotFoundError` and **nothing is deleted**; `os.open`/`os.mkdir` guards removed → the guard test fails with `PermissionError`. Both harmless, both pin the guard.

**Per-finding replies**
- **BLOCKER (real Run key deleted on guard regression)** — fixed: canary name under the throwaway test key; regressed guard can only raise `FileNotFoundError` (measured). Real key verified intact (11 values). Also covers `DeleteKeyEx`.
- **MINOR (regression marker lost)** — fixed: `_V103_REG` is back on the migration test, per the Gate 1 plan; `app.main()` test keeps its assertions unmarked.
- **MINOR (test depended on the real Run key existing)** — fixed: `FileNotFoundError` → `pytest.skip`, so a machine without the key cannot fail the suite.
- **MINOR (tray→window direction uncovered)** — fixed: new test clicks the real tray item and asserts the window switch follows.
- **MINOR (guard doc broader than implemented)** — fixed in code, not prose: `os.open` (write flags) + `os.mkdir` guarded and pinned, so N4's "any write" is literal.

**DOCS FOR ARCHITECT**
- N2 limit to record: no `icon.update_menu()` was added (no proof it cannot destroy an HMENU in use by `TrackPopupMenuEx`); a **window-side** toggle shows in the tray menu at the next tray click, exactly like "Listening".
- `CLAUDE.md` is stale and untouched: it still describes `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`/`Disable-Startup.bat` and the Startup VBS. Proposed: replace that block with "`app.py` is the entry (`py -3 app.py` from source, `VoiceCommands.exe` installed); autostart is the HKCU Run value `VoiceCommands` owned by `autostart.py` (Start with Windows in the tray menu and the window's Commands tab, disabled from source); at start the app moves a `DiscordClipVoice.vbs` that mentions `Start.bat` out of the Startup folder into that Run value".
- N5 reminder stands: install the exe and let it run once (migration) before the next logout.

## LESSONS PROPOSED
- A guard test must stay harmless when the guard regresses: prove the refusal on a canary name that cannot exist (`…\VoiceCommandsTest\<uuid>\…\CurrentVersion\Run`), never on the user's real key. With the name check removed the canary only yields `FileNotFoundError`; the old form deleted this PC's whole HKCU Run key (11 values, restored by the auditor). (v1-03)
- Windows: `winreg.DeleteKey(<handle at HKCU\Software opened KEY_READ>, "Microsoft\…\Run")` deletes the child key — `KEY_READ` protects nothing below the handle, so a child-name guard is load-bearing and must be pinned harmlessly. (v1-03)
- [runner] Renaming a test off the item marker silently drops it from marker-based fail-before; the item's named test must keep the token, and only that one may carry it.

REGRESSION: test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_autostart.py -k V103_REG
DONE 0b4657e
