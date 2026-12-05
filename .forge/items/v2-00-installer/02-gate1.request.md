# Gate 1 request — item v2-00-installer (2026-12-05T11:29:18.487Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v2-00 installer — Tier 1, KIND code, risk high

SYMPTOM
not reproduced: there is no defect, the capability is absent. Measured on HEAD 71b7b0c (repo unchanged after my run:
`git status --porcelain` shows only the runner's own untracked .forge files, HEAD 71b7b0c):
- `py -3 app.py --quit` → `app.py: error: unrecognized arguments: --quit`, EXIT=2.
- `ls -d installer` → No such file or directory; grep finds no `version.py`, no `VERSION`, no `build_installer`,
  no ISCC call in the repo (only inside `.forge/items/**` assignments).
- `dist\VoiceCommands.exe --self-test --report …` → exit 0, `RESULT: ok`, header has NO version line (3.6 s).

ROOT CAUSE
The app has exactly one exit route and no second source of truth for a version; nothing outside the process can end it.
- MEASURED `app.py:114-126` `_parse_args` knows only --paused/--show/--self-test/--settings/--report; `app.py:56-59`
  takes the mutex as its first act, so nothing outside can even detect the app.
- MEASURED the only exit path is Tk-bound: `app.py:64-66` `request_exit()` → `window.request("exit")`
  (`window.py:188-190`) → `drain()` (`window.py:206-232`, the only Tk writer) → `_shutdown()` (`window.py:1075-1082`)
  → `app.shutdown()` (`app.py:68-73`: controller.exit, window.close, tray.stop, lock.release).
- MEASURED `instance_lock.py:30` one mutex, also taken by `discord_clip_voice.py`, so "mutex busy" alone names no
  process and gives no way to ask it to leave; `autostart.py:32` `RUN_VALUE = "VoiceCommands"` is the only Run-value
  name (the .iss would hold a second copy of it); `settings.py:35-36,52-54` = `%APPDATA%\VoiceCommands\settings.json`.
- MEASURED the mechanism the design needs, cross-process, in %TEMP% (ctypes CreateEventW/OpenEventW/SetEvent/
  WaitForSingleObject): a child holding a manual-reset `Local\…` event woke 0.051 s after SetEvent; the event object
  disappeared 0.021 s after the owner closed its handle while the owner process still lived, and OpenEventW then failed
  with ERROR_FILE_NOT_FOUND (2) → "no instance ⇒ exit 0 at once" and "gone" are both expressible. `python app.py`
  module-level import cost 0.66 s cold (frozen startup is inside the measured 3.6 s).
- MEASURED Inno 6.7.3 (`%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`, `/?` lists `/D<name>[=<value>]`): a skeleton
  .iss with `PrivilegesRequired=lowest`, `DefaultDirName={localappdata}\Programs\VoiceCommands`,
  `{userprograms}` shortcut, `[Registry] … Flags: uninsdeletevalue`, `[Run] postinstall skipifsilent`,
  `UninstallDisplayIcon={app}\VoiceCommands.exe`, `[Code] PrepareToInstall` + `CurUninstallStepChanged` +
  `SuppressibleMsgBox` + `Exec(…ewWaitUntilTerminated)` compiles (2.1 MB setup); `Source: dist\VoiceCommands\*`
  (179 MB, recursesubdirs, lzma2) compiled in 47 s into a 62 MB setup.
- MEASURED ISCC `/D<name>=<value>` CANNOT carry a space even quoted (`/DQuitArgs="--quit --quit-event X"` →
  `Unknown option: --quit-event`); `/DQuitEvent=NAME` + `#if QuitEvent != ""` `#define QuitArgs "--quit --quit-event " + QuitEvent`
  compiled and produced exactly that string (checked via the output filename). Git-Bash also mangles `/D…` into a path
  (`You may not specify more than one script filename`) unless `MSYS2_ARG_CONV_EXCL='*'`.
- HYPOTHESIS (unmeasurable without a real install): `SuppressibleMsgBox` returns its DefaultButton under
  `/SILENT|/VERYSILENT|/SUPPRESSMSGBOXES` (Inno docs, [Code] section), and `AppId={{GUID}` + PrivilegesRequired=lowest
  writes `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{GUID}`.
- MEASURED (L42 class, NOT in the item): the generated uninstaller deletes the Run value NAME and runs the quit args
  COMPILED INTO IT. A tmp install with only a TEST AppId would still delete the user's real `VoiceCommands` Run value
  and `--quit` the user's REAL running app. `tests/conftest.py:56-207` guards only the pytest process, not a spawned
  uninstaller. So AppId, RunValue AND the quit event must all be /D-overridable.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `version.py` (new): `VERSION = "2.0.0"`, the single source; `installer/VoiceCommands.iss` then has NO version literal
  (`#ifndef AppVersion` → `#error`, MEASURED `#error` works) and `build_installer.py` always passes `/DAppVersion=`.
- `quit_request.py` (new, ctypes like `instance_lock.py:8-24` with the CreateEventW/OpenEventW/SetEvent/
  WaitForSingleObject/CloseHandle doc links): `EVENT_NAME=r"Local\VoiceCommands.Quit"`, `create(name)`,
  `request_quit(name, timeout=10)` (absent ⇒ 0 at once; else SetEvent then poll OpenEvent until gone ⇒ 0, timeout ⇒ 1).
- `app.py`: `--quit` / `--quit-event NAME` handled ABOVE `instance_lock` (like `--self-test`, `app.py:49-55`);
  `main(quit_request=False, quit_event_name=None)`; after `tray.run()` start a daemon `WaitForSingleObject(handle,100)`
  loop that calls the SAME `request_exit()` (`app.py:64-66`) — never Tk; close the event handle in `finally`
  (`app.py:98-110`) as the LAST statement, after `lock.release()`. `self_test.py:136-139`: `version: {VERSION}` in the
  header + add both new modules to `_check_imports` (`self_test.py:60`).
- `installer/VoiceCommands.iss` + `build_installer.py`: everything in DESIGN 3/4/5, plus `/D`-overridable
  `AppId`, `RunValue`, `QuitEvent`, `DefaultDirName`, `OutputDir/OutputBaseFilename`, `CloseApplications=no`
  ([Code] `PrepareToInstall` + `usUninstall` do the `--quit` and the `SuppressibleMsgBox(… MB_DEFBUTTON2, IDNO)`);
  `build_installer.py` finds ISCC via `--iscc`/env/PATH/the per-user default, exposes a pure `iscc_args()` for tests.
  `BUILD.md`: installer section.
- REGRESSION: `tests/test_quit.py::test_quit_exits_a_running_instance_VC200_REG` —
  `py -3 -m pytest -q tests/test_quit.py` — real `app.main(start_listening=False, lock_name=…, quit_event_name=<uuid>)`
  in-process (TrayIcon.run patched, window withdrawn) with a Timer thread running the REAL CLI
  `py -3 app.py --quit --quit-event <uuid>`; asserts rc 0, exit < 5 s, `lock.release` seen (probe `InstanceLock` acquires
  after), `tk_violations == []`; the Timer must ALSO queue a fallback exit at ~8 s so the pre-fix run terminates
  (pre-fix: subprocess rc 2 → plain assertion failure). Fast extras in the same file/`tests/test_installer.py`:
  `--quit` with no instance → rc 0 < 2 s; parse `installer/VoiceCommands.iss` (existence check + `pytest.fail`, RL9) for
  every DESIGN 3/4/5 literal, `RunValue` == `autostart.RUN_VALUE`, settings folder == `settings.SETTINGS_FOLDER`,
  the /D set from `build_installer.iscc_args()`, version == the report header; slow (`VCV_BUILD_TEST=1 -m slow`):
  build + TEST-AppId/TEST-RunValue/TEST-QuitEvent silent install into tmp `/DIR`, exe `--self-test` ok, silent
  uninstall, tmp dir + TEST Uninstall key gone, HKCU Run values / Uninstall subkeys / the user's Start-menu Programs
  folder identical before/after.
- Must stay green: whole suite (`py -3 -m pytest -q`, last 176 pass) — specifically `test_packaging.py:19-22`
  (`PRODUCT_MODULES`/`LOCAL_MODULES` must gain the new stdlib-only modules or the requirements test fails),
  `test_app.py` (app.main seam pins), `test_lock.py`, `test_self_test.py`.

ALTERNATIVES CONSIDERED
- Let Inno's Restart Manager do it (`CloseApplications=yes`, no `--quit`): rejected — RM sends WM_CLOSE, which
  `window.py:171,1072-1073` maps to hide-to-tray, so the app would never exit; and it pops a dialog in a normal install.
- Kill the PID from `[Code]` (tasklist/TerminateProcess): rejected — not the normal Exit path (listener not joined,
  lock not released by the app, a settings save could be cut mid-write), which DESIGN 2 forbids.

RISK / BLAST RADIUS
- `--quit` is a wiring change in `app.py`'s exit order: the event handle must close only AFTER `lock.release()` (L39) and
  the watcher must never touch Tk; a daemon thread blocked in a Win32 wait must not delay interpreter exit.
- `--quit` while `discord_clip_voice.py` (console) runs: returns 0 without stopping it (the wrapper has no event).
- A `--quit` in the millisecond before the app creates the event reads "not running" (HYPOTHESIS, unchanged by the fix).
- Must NOT change: recognition, the tray/window exit semantics, the real Run value / real AppId / real install dir
  (roles never touch them; the Architect installs after v2.4), `vosk-model-small-en-us-0.15/`.

QUESTION FOR ARCHITECT
Do you approve the two test-only seams the L42-safe slow test needs — `VoiceCommands.exe --quit --quit-event <name>` and
`/D`-overridable `AppId` / `RunValue` / `QuitEvent` in the .iss (defaults = the real ones)? Without them the generated
uninstaller deletes the user's real Run value and can quit his running app (measured mechanism, above).

## LESSONS PROPOSED
- ISCC `/D<name>=<value>` cannot carry a space even quoted (`Unknown option: --quit-event`): build multi-flag strings
  inside the .iss (`#if X != ""` + string concat, both measured), pass only space-free values from the command line.
- In Git-Bash, `ISCC /Dx=1` is path-converted to `/c/…/Git/Dx=1` → "You may not specify more than one script filename";
  set `MSYS2_ARG_CONV_EXCL='*'`.
- An Inno uninstaller repeats the Run-value NAME and the quit-args compiled into it, so a tmp "test install" still hits
  the user's real Run value and real running app unless AppId + RunValue + quit event are all overridable (L42 class).
- Measured packaging numbers: ISCC lzma2 over the 179 MB `dist\VoiceCommands` = 47 s → 62 MB setup; frozen exe
  startup + full self-test = 3.6 s; a manual `--quit` round trip must fit well inside that budget.
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-00-installer/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
