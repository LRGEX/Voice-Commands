**What changed** (3 commits: `4824833`, `3a53f49`, `f938722`)

| file | why |
|---|---|
| `version.py` (new) | `VERSION = "2.0.0"` — the one number (installer `/DAppVersion=`, self-test header, About later). |
| `quit_request.py` (new) | `CreateEventW/OpenEventW/SetEvent/WaitForSingleObject/CloseHandle` on a manual-reset `Local\VoiceCommands.Quit` (doc links in the module header). `request_quit`: 0 at once when the event is absent, else signal + poll until the object is gone (every probe handle closed), 1 on the 10 s timeout. |
| `app.py` | event created right after `lock.acquire()` (early `--quit` not lost); daemon `vcv-quit-watch` starts once the window exists and only calls `request_exit()`; `finally` joins it → normal cleanup → `lock.release()` → event closed **last** (L39); `--quit` handled in `__main__`, above the mutex; `--quit-event` = test seam. |
| `self_test.py` | `version:` header line; `quit_request`, `version` in the import check. |
| `installer/VoiceCommands.iss` (new) | fixed AppId, `PrivilegesRequired=lowest`, `{localappdata}\Programs\VoiceCommands`, `[Files]` recursesubdirs, `{userprograms}` shortcut, unchecked desktop task, `[Run] postinstall skipifsilent`, `UninstallDisplayIcon`, `CloseApplications=no`, `#ifndef AppVersion`→`#error`; `PrepareToInstall` + `CurUninstallStepChanged(usUninstall)` run `<app>\VoiceCommands.exe --quit` (rc logged, never fatal — an old build answers 2); `[Registry] ValueType: none` + `uninsdeletevalue` removes only the one Run value at uninstall; `SuppressibleMsgBox(… MB_YESNO, IDNO)` for settings (silent ⇒ keeps them). AppId/RunValue/QuitEvent/ProgramsFolder/SettingsFolder are `/D`-overridable (defaults real) so a test install can never hit the user's state (L42). |
| `build_installer.py` (new) | `build_exe.py` then ISCC with `/DAppVersion=` from `version.py`; `find_iscc` (`--iscc`/`$ISCC`/PATH/per-user), pure `iscc_args()` (refuses a space in a `/D` value — ISCC cannot take one, measured). |
| `BUILD.md`, `test_packaging.py` | installer section + the two new modules in `PRODUCT_MODULES`/`LOCAL_MODULES`; self-test sample now 10 modules + version. |

**Test radius**
- `py -3 -m pytest -q` (full suite, once after the fix): **180 passed, 2 skipped, 70.6 s**.
- `py -3 -m pytest -q tests/test_quit.py tests/test_installer.py tests/test_packaging.py tests/test_self_test.py`: **8 passed, 2 skipped, 6.8 s**.
- Regression only: **1 passed, 1 deselected, 1.97 s**. Measured: no-instance `--quit` 0.72 s / exit 0; running-test-instance round trip 1.02 s (CLI startup included), mutex free afterwards, `tk_violations == []`, no `vcv-quit-watch` left.
- **Slow** `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow -s` → **2 passed, 180 deselected, 128.3 s**: compile 50.4 s → 62 MB setup; silent install rc 0 (exe, model, shortcut, `{test-GUID}_is1` Uninstall key, **no** Run value); installed exe `--self-test` `RESULT: ok`, `frozen: True`, `version: 2.0.0`; silent uninstall rc 0, install folder gone 0.61 s after it returned; TEST key gone; real HKCU Run values, Uninstall subkeys (both views), Start-menu Programs, Desktop and the real settings folder identical before/after. `dist\VoiceCommandsSetup-2.0.0.exe` (62 MB) was also produced by the default path.
- Note: commit `3a53f49`'s body lost one line — backticks in the heredoc ran command substitution; content is unaffected (no file changed).

**DOCS FOR ARCHITECT** (proposed `CLAUDE.md` wording)
- Files: add `version.py: VERSION` (single version; installer + self-test header), `quit_request.py` (`--quit` / `--quit-event`, event `Local\VoiceCommands.Quit`), `installer\VoiceCommands.iss`, `build_installer.py` (build_exe then ISCC; `py -3 build_installer.py` → `dist\VoiceCommandsSetup-<version>.exe`, ~62 MB, ~45 s).
- Install/update: run the setup (per-user, `%LOCALAPPDATA%\Programs\VoiceCommands`, Start-menu shortcut, Apps & features entry). Setup quits a running app through `VoiceCommands.exe --quit` (normal Exit path, 10 s) before replacing/removing files.
- **Before the very first real setup run, exit the app from the tray**: the current manual install predates `--quit` (its argparse answers rc 2), so only Inno's file-in-use handling would remain. Not needed for later upgrades.
- Uninstall removes the shortcut, the folder and only the HKCU Run value `VoiceCommands`; it asks about settings (default No; `/SILENT` keeps them).

## LESSONS PROPOSED
- Windows named event: the object vanishes with its last handle, so a requester must close EVERY `OpenEventW` probe handle or its own poll times out (measured: two `--quit` runs, one leaked handle).
- An Inno uninstaller deletes its own `unins000.exe` ~0.6 s AFTER the process returns: poll for the install folder (measured 0.61 s), never assert it gone immediately.
- Inno `[Registry] ValueType: none` + `uninsdeletevalue` writes no value at install and deletes that one value at uninstall; `SuppressibleMsgBox` with `/SILENT` returns its default button, which is how "silent keeps settings" works.
- `#define AppId "{{GUID}"` + `AppId={#AppId}` and `/DAppId={{GUID}` (doubled brace in both places) is the only form that puts the real `{GUID}` in `AppId`; a test must override AppId, Run value AND quit event, or its uninstaller hits the user's real state.
- [runner] A commit body passed through a bash heredoc with backticks gets command substitution (a line of this item's commit 3a53f49 was silently dropped): write the body to a file, no backticks, then `git commit -F`.

REGRESSION: tests/test_quit.py::test_quit_exits_a_running_instance_VC200_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_quit.py -k VC200_REG
DONE f938722
