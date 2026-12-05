All checks done. Real Run key absent, no test-key residue, the user's Startup VBS untouched.

**What changed**
- `tests/test_app.py` — new labelled test drives the real `app.main()` (real `AppController`, tmp Startup folder, throwaway Run key): pins `app.py:81`, the migration's only production caller (audit major).
- `tests/conftest.py` — guard is now literal N4: `DeleteKey`/`DeleteKeyEx` child-key names are checked, and `open(w)`, `shutil.rmtree`, `shutil.move` into the real Startup folder are refused (minor 2).
- `controller.py` / `window.py` / `snapshot()` — a failed/refused Run-key write is reported in `autostart_problem` and shown next to the App switch (minor 3); `window.py` now uses `autostart.AVAILABLE_IN_EXE`, one copy of the string (minor 5).
- `tests/test_autostart.py`, `tests/test_window.py` — cover the unreadable-VBS and failed-delete branches, the "points at another copy" label, and a failed write's label (minor 4).
- `.gitignore` — stale `Start.bat`/`start-error.log` entries (minor 6).

**Test radius** (`py -3 -m pytest -q` → 175 passed, 1 skipped, 61.6 s; `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow` → 1 passed, 30.1 s; `tests/test_app.py -k V103_REG` → 1 passed; deleting `app.py:81` locally made the regression FAIL on `vbs.exists()`, restored byte-identical). Rebuilt `dist/` (mtime 08:19, newer than every change) and ran its `--self-test`: exit 0, `OK imports -- 8 modules … OK autostart -- …Run VoiceCommands: off`, `RESULT: ok`.

**Per finding**: 1 fixed (test above) · 2 fixed + 2 guard tests · 3 fixed + controller/window tests · 4 fixed + 3 tests · 5 fixed · 6 fixed · 7 no change: `enable(exe_path=…)` bypass is intentional, `controller.py:198` never passes it · 8 done: `dist/` rebuilt and its self-test run.

## DOCS FOR ARCHITECT
- `CLAUDE.md` lines still describe `Start.bat`, `Start-Console.bat`, `Enable/Disable-Startup.bat`, the VBS and `start-error.log`; rewrite after accept (builder may not edit it).
- N5 reminder: install the freshly built `dist\VoiceCommands` (not the old one) and start it once so the migration runs before any logout.
- Tray limit (N2, unchanged by design): a toggle made in the window shows in the tray menu at the next tray click; `BUILD.md` already says so.

## LESSONS PROPOSED
- Pin an "at app start" behaviour at its real `app.main()` call site; a green suite hid a migration that only `app.py` triggers. (v1-03)
- A write guard must check the child key NAME a `DeleteKey` carries, not just the handle it is called on. (v1-03)

REGRESSION: test_app_main_migrates_the_old_start_bat_vbs_V103_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_app.py -k V103_REG
DONE d59119c
