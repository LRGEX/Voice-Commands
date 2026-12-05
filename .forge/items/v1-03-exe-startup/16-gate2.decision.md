APPROVE — both audits accepted on their own. The test suite passes: 176 passed and 1 skipped, plus the slow frozen-exe self-test with `OK autostart`. All findings are minor.

Notes:
- **Urgent (N5):** `Start.bat` is already gone from the `dev` working tree. Glob finds no `*.bat`. The real Startup `DiscordClipVoice.vbs` still runs `<repo>\Start.bat /hidden`, so the next login autostart fails. Do the ledger "Next action" step 2 before the user's next logout. That means: rebuild, install to `%LOCALAPPDATA%\Programs\VoiceCommands`, run `--self-test`, stop the pythonw tray app, start the installed exe once, and verify. After that, the Run value `VoiceCommands` must hold the installed exe path and the VBS must be gone.
- **Docs pass (Architect):** In `CLAUDE.md`, replace the `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`/`Disable-Startup.bat` and VBS lines with `autostart.py`, the Run key and the "Start with Windows" switches. Mark pending task 4 as done. Use the builder's "DOCS FOR ARCHITECT" text. In the ledger, change the Standing rules "Autostart" line to the Run key after the migration.
- **Backlog (minor, from the audits):**
  - Add a window-side test for the Status-tab line (`window.py:999-1000`). Without it, deleting those lines kept 41 tests green.
  - `controller.refresh_autostart` never clears `autostart_problem` when the registry is fixed outside the app.
  - `migrate()` writes the Run value again at every frozen start while a `Start.bat` VBS survives.
  - Correct the guard docstrings: "every write form" is too broad, because `os.rmdir`, `os.symlink` and `CreateKeyEx` are not guarded.
- **Lessons to record:** Use a canary name, not the user's real key, to prove a safety guard. Mutation-test each user-visible requirement. A `-k` marker fail-before does not cover unlabelled wiring pins.

Recommendation: Do the install and migration before the user's next logout. The old VBS now points at a missing `Start.bat`.
