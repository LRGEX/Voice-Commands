APPROVE — clean first-pass implementation of the foreground app filter core across all four modules with real-Vosk/Win32 tests and green runner verification (376 passed, 2 skipped, 257 s).

Notes:
- All four WANTED areas (`foreground_app.py`, `listener.py`, `settings.py`, `controller.py`) and Gate 1 requirements (`validate_command` wiring, explicit 64-bit `ctypes` signatures + MSDN citations, `running_app_names()` tests, saved-JSON fixture updates) are satisfied without touching `window.py`, `tray.py`, `CLAUDE.md`, or `.forge/`.
- Fail-before (`ITEM10_REG` AssertionError pre-fix → pass post-fix) and `NEW-TESTS-CMD` (39/39 failed pre-fix → 39/39 passed post-fix) are solid.
- The +1 line in `self_test.py` (`_check_imports`) is acceptable and keeps `--self-test` aligned with `tests/test_packaging.py`.
- Carry-forward for `v3-11-app-filter-ui` (and Architect doc update): `window.py` `_form_command` rebuilds `Command` without `apps` until v3-11 wires the editor field; update `CLAUDE.md` with `foreground_app.py` / `Command.apps` after accept.
