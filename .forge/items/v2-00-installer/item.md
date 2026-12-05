ITEM: v2-00 installer — an Inno Setup per-user installer (`VoiceCommandsSetup-<version>.exe`) with a Start-menu shortcut and an Apps & features uninstall entry; install/upgrade/uninstall close the running app cleanly; uninstall removes autostart and asks whether to keep the settings
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v2.0 + Design intake I10 (per-user app layout), I12 ("first stage is the installer"), I14 (full auto, "approve anything necessary")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app is installed by hand (the Architect copied `dist\VoiceCommands` to `%LOCALAPPDATA%\Programs\VoiceCommands`
and made the Start-menu shortcut). There is no uninstall entry, no version, and nothing closes a running app before
files are replaced or removed.

FACTS (measured by the Architect, 2026-12-05):
- Inno Setup 6.7.3 is installed per-user: `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe` (not on PATH).
- `py -3 build_exe.py` builds `dist\VoiceCommands\` (177 MB, ~30 s); `VoiceCommands.exe --self-test` exists.
- The running app holds the named mutex `Local\VoiceCommands.Listener` (instance_lock.py). Its "Start with Windows" is
  the HKCU Run value `VoiceCommands` (autostart.py). Settings: `%APPDATA%\VoiceCommands\settings.json`.
- The user's app runs NOW from `%LOCALAPPDATA%\Programs\VoiceCommands\VoiceCommands.exe` (manual install).

DESIGN (binding):
1. App version: one constant (e.g. `version.py: VERSION = "2.0.0"`) used by the installer, the window footer/About
   later (v2.4), and `--self-test`'s report header.
2. Graceful quit: `VoiceCommands.exe --quit` asks a RUNNING instance to exit cleanly (e.g. a named event the app waits
   on in a small thread → the normal Exit path: listener joined, Tk destroyed on the main thread (L22), tray stopped,
   lock released) and returns 0 when it is gone (or 0 at once when none runs). Cite the Win32 docs for the event
   calls. Never call Tk from that thread.
3. `installer\VoiceCommands.iss`: AppId = one fixed GUID; AppName "Voice Commands"; AppVersion from version.py (pass
   it with ISCC `/D`); `PrivilegesRequired=lowest`; DefaultDirName `{localappdata}\Programs\VoiceCommands`; source =
   `dist\VoiceCommands\*` (recursesubdirs); Start-menu shortcut "Voice Commands" in `{userprograms}`; optional desktop
   icon task (unchecked); finish page "Launch Voice Commands" (postinstall, nowait, skipifsilent); UninstallDisplayIcon
   = the exe. Output `dist\VoiceCommandsSetup-<version>.exe`.
4. Before install/upgrade and before uninstall, the installer runs `VoiceCommands.exe --quit` from the install dir if
   it exists (wait up to 10 s), so no file is in use. Cite the Inno docs for `[Code]` / `PrepareToInstall` /
   `CurUninstallStepChanged` or `[UninstallRun]` (whichever is used).
5. Uninstall removes the HKCU Run value `VoiceCommands` (only that value; leave every other Run value alone — L42),
   removes the shortcuts and the install dir, and asks "Also delete your settings?" (default No). A silent uninstall
   (`/SILENT` / `/VERYSILENT`) keeps the settings.
6. `build_installer.py`: runs `build_exe.py`, then ISCC with the version, prints the setup path + size. `BUILD.md`
   gains the installer section.

TESTS:
- fast (default suite): `--quit` with no running instance → exit 0 quickly; `--quit` against a running test instance
  (test-unique mutex/event names, listening OFF, no window shown, no tray `run()` — reuse the v0-04 test seams) → the
  instance exits through the normal Exit path within 5 s; the .iss text holds the binding settings (parse it); the
  version is the same in version.py, the .iss /D call and the self-test header.
- slow (`-m slow`, `VCV_BUILD_TEST=1`): build the exe + the setup into tmp; run the setup SILENTLY into a tmp `/DIR=`
  with `/CURRENTUSER /NOICONS /SUPPRESSMSGBOXES /NORESTART` and a TEST AppId (a `/D` override, so the user's real
  install is never touched); check the installed exe's `--self-test` → RESULT ok; run the generated uninstaller
  silently; assert the tmp dir is gone and the TEST AppId's HKCU Uninstall key is gone. Snapshot BEFORE and compare
  AFTER: HKCU `...\CurrentVersion\Run` values, HKCU `...\CurrentVersion\Uninstall` subkeys, the user's Start-menu
  Programs folder — all must be identical (L42). The builder runs the slow test once and pastes its output.
- REGRESSION: the `--quit` against a running instance test (pre-fix has no --quit).

OUT OF SCOPE: the UI redesign (v2.1+), code signing, auto-update, an admin/all-users install, installing over the
user's REAL install (the Architect does that after v2.4), recognition changes, `vosk-model-small-en-us-0.15/`
(protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES (L27, L36, L42 and all lessons): never touch the user's real install dir, real Run value, real Start-menu
shortcut or real Apps & features entry; never `--quit` the user's REAL running app (use test-unique names); never show
a window or dialog on the desktop (silent installer flags only; the test instance stays withdrawn); save real state
before any real-system probe and prove it unchanged after; delete every tmp folder and test registry key.
