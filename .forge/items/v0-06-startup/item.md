ITEM: v0-06 startup — Start.bat installs every runtime dependency and launches the tray app with no console (`pyw -3 app.py`); Enable-Startup writes a hidden-window VBS; a console fallback stays available
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.6 + Decisions 2026-12-04 "Architecture" ("Startup via pythonw app.py", user "approved") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`Start.bat` pip-installs only `vosk sounddevice keyboard` and runs the CONSOLE wrapper `discord_clip_voice.py`, then
`pause`. `app.py` (tray + window) needs `pystray pillow customtkinter` too, and the user wants no console window.
`Enable-Startup.bat` writes a VBS that runs Start.bat with window style 7 (minimized console).
`requirements-dev.txt` lacks `customtkinter` (window.py imports it).

SCOPE:
1. `Start.bat`: keep the Python-find, winget fallback and model download exactly as they are. The pip line installs
   `vosk sounddevice keyboard pystray pillow customtkinter`. Then it launches the tray app WITHOUT a console:
   `start "" pyw -3 app.py` (cite the Python docs for the `pyw` launcher), and exits without `pause`. If the pip install
   fails, it shows the error and pauses (so the user can read it) and does NOT launch.
   If the tray app is already running, `app.py`'s single-instance lock already makes the second start exit 0.
2. New `Start-Console.bat`: the old behaviour for debugging — same checks, runs `py -3 discord_clip_voice.py`,
   then `pause`.
3. `Enable-Startup.bat`: the VBS it writes runs `Start.bat` with window style 0 (hidden), `False` (no wait). Keep the
   file name `DiscordClipVoice.vbs` and the Startup folder path (the user already has that file).
   `Disable-Startup.bat` unchanged in behaviour.
4. `requirements.txt` (runtime: vosk sounddevice keyboard pystray pillow customtkinter) and `requirements-dev.txt`
   (`-r requirements.txt` + pytest). Start.bat may install from `requirements.txt` instead of the inline list.
5. A dry-run switch for tests ONLY: when the environment variable `VCV_DRY_RUN=1` is set, Start.bat / Start-Console.bat
   print the pip command and the launch command instead of running them (no pip, no app start, no pause).

TESTS (real `cmd.exe` runs of the real .bat files; NEVER the real Startup folder, NEVER a real app start):
- Enable-Startup.bat run with `APPDATA` pointing to a `tmp_path` folder (the bat reads `%APPDATA%`): the VBS appears
  at `<tmp>\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`, its text runs `Start.bat` with style
  0 and the absolute repo path; Disable-Startup.bat removes it. Feed `pause` an empty stdin so the test never hangs.
- Start.bat with `VCV_DRY_RUN=1`: output names all 6 packages (or requirements.txt holding them) and `pyw -3 app.py`;
  no `pause` wait; exit code 0. Start-Console.bat dry run names `discord_clip_voice.py`.
- requirements.txt lists exactly the 6 runtime packages; every third-party module imported by app.py, tray.py,
  window.py, controller.py, listener.py, settings.py, instance_lock.py is covered (parse imports with `ast`).
- REGRESSION: the Start.bat dry-run test (it names pystray/customtkinter and pyw app.py; the pre-fix Start.bat does
  neither).

OUT OF SCOPE: the real Startup folder (the Architect rewrites the user's VBS after accept, with the user's OK);
stopping the user's running console listener (PID 51088); any Python product code change; recognition changes;
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed) and
never run Start.bat without `VCV_DRY_RUN=1`.

RULES: real cmd.exe, no mocks of the .bat files; cite docs for `start`, `pyw`, VBS `WScript.Shell.Run` window styles;
never open the real mic, send real keys, or start the tray app with listening ON.
