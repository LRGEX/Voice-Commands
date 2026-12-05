ITEM: v1-03 exe startup — "Start with Windows" switch inside the app (HKCU Run key → VoiceCommands.exe); remove Start.bat, Start-Console.bat, Enable-Startup.bat, Disable-Startup.bat; the app removes the old Startup VBS
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Design intake I9 ("everything moves to the exe no start bat"), I10 (per-user app layout, "approved") + Roadmap v1.3
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The user decided the .exe (v1-02) replaces the batch files. Today autostart is a VBS in the Startup folder that runs
`Start.bat /hidden`, and `Start.bat` needs Python + pip. With the .exe there is nothing to install, so the batch files
go, and autostart must point at the .exe.

FACTS (measured by the Architect, 2026-12-05):
- v1-02 is accepted: `py -3 build_exe.py` builds `dist\VoiceCommands\VoiceCommands.exe` (177 MB, ~30 s);
  `listener.app_dir()` / `resolve_model_path()` exist; `self_test.py` runs before the lock.
- The Architect will install the build to `%LOCALAPPDATA%\Programs\VoiceCommands\` (user I10) and start it from there,
  so the Run key must hold the path of the RUNNING exe, whatever folder it is in.
- The user's real Startup VBS today runs `<repo>\Start.bat /hidden` with window style 0.

DESIGN (binding):
1. New `autostart.py`: `is_enabled()`, `enable(exe_path)`, `disable()` on the registry value
   `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, name `VoiceCommands`, data = the quoted absolute
   path of the RUNNING .exe (`sys.executable` when frozen). Use the stdlib `winreg` (cite the Python docs and the
   Microsoft "Run and RunOnce Registry Keys" page). No admin needed. Every function takes an optional key path / value
   name so tests use a TEST-ONLY key under `HKCU\Software\VoiceCommandsTest\...` and never touch the real Run key.
2. From source (not frozen) the switch is shown DISABLED with the reason "available in VoiceCommands.exe" — a Run key
   must never point at python.exe/app.py.
3. UI: a "Start with Windows" checkbox in the tray menu (checked = enabled) and a switch in the window (Commands tab
   footer or a small "App" section). Both follow the real registry state after every change and after app start
   (L19). Registry calls are fast but run in the controller/a worker, never blocking the Tk thread > 100 ms (L31).
4. Migration of the old autostart: at app start (frozen only), if
   `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs` exists AND its text references
   `Start.bat`, delete it and enable the Run key for this .exe, once; log one line to the Status tab ("moved autostart
   to VoiceCommands.exe"). Any other VBS content is left alone with a warning. The Startup folder path is injectable
   for tests.
5. Remove `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat` and their tests; update
   `requirements*.txt` only if needed for development; `BUILD.md` (v1-02) gains "Start with Windows" and "run from
   source: `py -3 app.py`" lines.

TESTS (never the real Run key, never the real Startup folder, never start the .exe in normal mode):
- enable/disable/is_enabled round trip on the test-only key; enable writes the quoted path; disable on a missing value
  is a no-op;
- from source: the switch/menu item is disabled with the reason; enable() refuses a non-frozen path;
- migration: tmp Startup folder with a VBS referencing Start.bat → VBS deleted, test key enabled, one status line; a
  VBS without Start.bat → kept + warning; no VBS → nothing;
- tray checkbox and window switch follow the registry after toggling from either side (L19);
- `self_test.py` gains an `autostart` check (module imports; `is_enabled()` on the REAL Run key is READ-only and
  reported, never written); the slow build test from v1-02 still passes and the built exe's `--self-test` reports the
  autostart check OK (run once by the builder, output in the result);
- REGRESSION: the migration test (pre-fix has no migration).

OUT OF SCOPE: an installer, an uninstaller, Start-menu shortcuts, code signing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected). The ARCHITECT (not a role) performs the real migration on the user's PC
after accept.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27–L35): never write the real `...\CurrentVersion\Run` key or the real Startup folder; delete the test-only
registry key at the end of every test; never show a window or dialog on the desktop; never start app.py or the .exe in
normal mode (the user's tray app holds the lock); never open the real mic or send real keys.
