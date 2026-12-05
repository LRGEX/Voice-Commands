I checked the plan against item.md, the ledger and the current `Start.bat`. The plan covers all 5 scope points and changes no Python product code. The dry-run placement does not change lines 5-21.

APPROVE — dry-run block directly after `cd /d "%~dp0"` is allowed; apply the notes below.

Notes for the builder:
1. **Placement answer:** put the `VCV_DRY_RUN` block immediately after `Start.bat:3` and keep lines 5-21 byte-identical. This placement is the same in `Start-Console.bat`. The dry run then does not run the Python find. This is acceptable because the switch is for tests only (scope 5).
2. **winget fallback and `pyw`:** the fallback sets `PY` to the full `py.exe` path, so a bare `pyw` can be missing from PATH in that session. After line 21, set `PYW=pyw`. If `PY` is not `py -3`, set `PYW` to `%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe`. Launch with `start "" "%PYW%" -3 app.py` (keep the quotes). The dry-run output must still contain the text `pyw -3 app.py`.
3. **Hidden window and `pause`:** with VBS style 0, a pip failure at login makes `pause` wait in a window that nobody can see. Keep the pause for runs started by a double-click. Add the error text to `start-error.log` in the repo folder. Report this limit under DOCS FOR ARCHITECT.
4. **`echo` of special characters:** escape `&`, `|`, `>` and `<` with `^` in the dry-run echo lines. Show in the result that the dry-run output prints the exact commands.
5. **`requirements-dev.txt`:** `-r requirements.txt` resolves relative to the file's own folder. Confirm this with a pip docs URL. Do not run pip.
6. **REG test shims:** put the `py.bat` and `pyw.bat` shim folder FIRST on PATH. Use the absolute `.bat` path and `stdin=DEVNULL`. Add a timeout to `subprocess.run` (for example 60 s). Show the fail-before run: an empty dry-run output, no pip, no download, no listener.
7. **Do not change:** `Disable-Startup.bat`, the VBS file name and path, the lock name, the model folder, and the recognition code. Do not touch `CLAUDE.md` or `.forge/**`.
8. **Architect, after accept:** get the user's OK, then stop the old console listener (PID 51088). Only then rewrite the real Startup VBS and start the tray app. This prevents double Alt+C clips.

Recommendation: start the build with these notes, and stop the old listener before the first real start of the tray app.
