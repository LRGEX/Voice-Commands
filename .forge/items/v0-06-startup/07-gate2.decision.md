I checked the audit, the runner rerun and the gate 1 notes, and I read `Start.bat` and `Enable-Startup.bat` at bb2e61d. The root `CLAUDE.md` has no gate-rules section, so I applied the item's scope, its rules and the gate 1 notes. The change covers all 5 scope points, and the runner reran the full suite: it passes (exit 0). The fail-before test fails on the old code for this defect. `Start.bat:34` runs pip after the model download and sets its own ERRORLEVEL, so a failed `curl` cannot leave a stale value for line 44 (audit minor 1). No blocker or major issue remains.

APPROVE — scope met; full suite green; the minors are follow-ups, not blockers.

Notes for the Architect after accept:
1. Get the user's OK, then stop the old console listener (PID 51088). After that, rewrite the real Startup VBS with style 0 and start the tray app (gate 1 note 8).
2. Update `CLAUDE.md`: Start.bat now starts `pyw -3 app.py` with no console, and Start-Console.bat is the debug path. Also add `requirements.txt`, the style-0 VBS and `start-error.log`. In the ledger standing rules, change the Startup VBS line from style 7 to style 0.
3. Tell the user about the limit: at login with style 0, a pip failure waits on a `pause` that nobody can see. Only `start-error.log` records it.
4. Backlog follow-up: a windowless crash of `app.py` (at import or in Tk) leaves no log. Add a crash log in `app.py` when `sys.stderr` is `None`.
5. Backlog follow-up: add a suite-wide conftest guard that blocks writes to the real `%APPDATA%` Startup folder (audit minor 5). Also pin "no `pause`" in the dry-run test (audit minor 4).
6. Add both proposed lessons to `lessons-inbox`: `start` does not reset ERRORLEVEL, and `print()` does nothing under `pythonw`.

Recommendation: merge v0-06-startup, then do note 1 with the user's OK before the v0.CP checkpoint.
