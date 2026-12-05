# Gate 2 request — item v2-00-installer (2026-12-05T12:03:11.381Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS** (with test-coverage minors)

**Root cause, verified at source.** Before this change nothing could ask the app to leave: `app.main()` had no quit channel and the installer had no `[Code]` hook. Now:

- `app.py:66-74` — mutex taken, then the event is created immediately (early `--quit` is not lost); `app.py:78-95` — the watcher thread only calls `request_exit()` (queue), never Tk/controller/tray; `app.py:138-148` — `finally`: stop+join watcher → controller/window/tray cleanup → `lock.release()` (145) → `quit_request.close()` **last** (148), so "event gone" ⇒ "lock free".
- `quit_request.py:69-95` (`CreateEventW`/`WaitForSingleObject`/`CloseHandle`), `109-132` — signal, close its own handle, then `OpenEventW`-poll and **close every probe handle** (`124`, `130`); rc 0 on disappearance, 1 after 10 s.
- `installer/VoiceCommands.iss:102-118` (fixed `AppId`, `lowest`, `{localappdata}\Programs\VoiceCommands`, unchecked desktop task, `postinstall skipifsilent`), `129-142` (`ValueType: none` + `uninsdeletevalue` on exactly one value name), `167-188` (`PrepareToInstall` + `CurUninstallStepChanged(usUninstall)` → `Exec(Exe,'{#QuitArgs}', ewWaitUntilTerminated)`, rc logged, never fatal; `SuppressibleMsgBox(..., MB_YESNO, IDNO)`).

**Tests I ran**
- `py -3 -m pytest -q` → **180 passed, 2 skipped** (71.8 s).
- `tests/test_quit.py` ×3 → **2 passed** each (~2.7 s); `--quit`, no instance → **rc 0, 0.75 s** (< 2 s pin at `test_quit.py:61`).
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow -s` → **2 passed, 128.0 s**: compile 50.1 s → 62 MB setup, silent install rc 0, installed exe `--self-test` RESULT ok, silent uninstall rc 0, tmp install gone, TEST Uninstall key gone, real state identical before/after (I snapshotted it myself: HKCU Run 11 values, Uninstall subkeys in both views 21, Start-menu Programs 29, real settings folder, real install dir — all SAME).
- Extra probe (scratch Inno package in temp, test-only key `HKCU\Software\VoiceCommandsAuditProbe\Run`): `ValueType: none` + `uninsdeletevalue` **did** delete the value at uninstall and the sibling value survived; install wrote no value. Cleaned up (key + tmp removed).

**Fail-before (`04-failbefore.result.md`)**: before-run fails on `assert "quit_event_name" in signature(app.main)` (1 failed, exit 1), after-run passes. It fails for *this* defect (that parameter is the seam the whole mechanism needs) and is not vacuous: a variant that keeps the parameter but drops the watcher leaves `main()` running, the 15 s fallback fires and `test_quit.py:150` fails. The requester is the real subprocess CLI, no fake.

## Q2 — findings

**No blocker, no major. Scope is clean**: 10 files (+1093/−7), no new deps, `CLAUDE.md`/`.forge/` untouched, user's real install, Run values, Start-menu and Apps & features proven unchanged.

- **minor** — the uninstall's Run-value deletion is never exercised: `tests/test_installer.py:264,304` never creates `run_value`, so `331-332` only prove "nothing left behind". (I settled the behaviour by probe above; the fix is 4 lines: set the TEST `RunValue` + a canary sibling after install and assert only the TEST value is gone.)
- **minor** — `tests/test_installer.py:332` `assert not os.path.exists(appdata_folder(settings_folder))` is vacuous: nothing ever creates that folder, so "silent uninstall keeps settings" is only text-pinned (`MB_YESNO, IDNO`). Create the folder after install and assert it survives.
- **minor** — the installer-side quit (`PrepareToInstall`/`usUninstall` → `Exec … --quit`, `.iss:167-188`) and the shortcut removal are never executed by any test; the default `#define QuitArgs "--quit"` (`.iss:96`) and `AppVersion={#AppVersion}` (`.iss:104`) are unpinned by the text test. Evidence that would settle it: a slow-test variant that starts the installed exe (test event/mutex) before the silent uninstall.
- **minor** — `quit_request.close` claims "idempotent" (`quit_request.py:92`); it is not (a second call with the same handle double-closes). Called once today (`app.py:148`).
- **minor** — `quit_request.create` (`app.py:73`) sits outside the try/finally that releases the lock; a `CreateEventW` failure would skip `lock.release()` (the process exit still frees it).
- **minor** — `--quit` answers 0 whenever the event is absent, even when the pre-2.0 exe or `discord_clip_voice.py` holds `Local\VoiceCommands.Listener`; it cannot distinguish "nothing runs" from "something I cannot ask". Already documented for the Architect, but the guarantee is weaker than the item's wording reads.

## LESSONS PROPOSED
- Inno `[Registry]` `ValueType: none` + `uninsdeletevalue` deletes that one value at uninstall even though Setup never wrote it, and leaves sibling values alone (proven with a scratch installer, temp AppId): the slow test should create the TEST `RunValue` before uninstalling instead of asserting an always-absent value.
- A before/after "real state unchanged" snapshot only proves non-interference: it cannot prove the change deletes anything, so each delete-requirement needs an assertion on state the test actually created.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Audit — v2-00 installer (71b7b0c..f938722)

**Q1 — fixes the item completely · PASS**
- Version is one constant (`version.py:13`) used by the installer (`build_installer.iscc_args` `/DAppVersion=`), the self-test header (`self_test.py:140`) and the setup file name. ✔
- `--quit`: named manual-reset event created right after the lock (`app.py:73`), daemon watcher that only queues the exit (`app.py:85`), event closed LAST after `lock.release()` (`app.py:136-148`), CLI branch ABOVE the lock (`app.py:173`). One exit path reused (drain→`shutdown`), no second route. `request_quit` closes every `OpenEventW` probe handle (`quit_request.py:127-131`), 10 s budget. Win32 links in the module docstring. ✔
- `.iss`: fixed GUID, `PrivilegesRequired=lowest:110`, `{localappdata}\Programs\VoiceCommands`, `[Files] recursesubdirs`, `{userprograms}` shortcut, unchecked desktop task, `postinstall nowait skipifsilent`, `UninstallDisplayIcon`, `[Registry] ValueType: none + uninsdeletevalue:142`, `PrepareToInstall:167` and `CurUninstallStepChanged/usUninstall:173` calling `QuitRunningInstance():153`, `SuppressibleMsgBox … MB_YESNO, IDNO:185`; Inno doc links in the header. ✔
- Sibling paths checked: `discord_clip_voice.py` takes the lock but has no event — it is source-only and never installed, so the installer cannot meet it; no other caller shares the quit logic. `--quit` on the current windowed build returns 2 (measured), which the `.iss` logs and ignores (rc-agnostic, no branch).
- Nothing in the diff touches `CLAUDE.md`, `.forge/`, tests weakened, or deps.

**Commands + results**
- `py -3 -m pytest -q` → **180 passed, 2 skipped** (71.95 s).
- `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow -s` → **2 passed** (126.8 s): PyInstaller build, ISCC 49.2 s → 62 MB setup, `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CURRENTUSER /NOICONS /DIR=tmp` with a test AppId, installed `--self-test` → `RESULT: ok`/`frozen: True`/`version: 2.0.0`, silent uninstall → dir + test Uninstall key gone.
- Fail-before (`04-failbefore`): 1 failed pre-fix (`assert "quit_event_name" in inspect.signature(app.main)`), 1 passed post-fix — L18-safe, not tautological: removing `--quit` (rc 2) or the watcher (fallback timer) fails the rest of the same test.
- Independent probes (tmp only, out of band): `ValueType: none + uninsdeletevalue` deleted **only** the named value (`KeepMe` survived, install wrote nothing); `SuppressibleMsgBox … IDNO` under `/VERYSILENT` kept the settings folder; uninstaller removed dir + Uninstall key. HKCU `…\CurrentVersion\Run` is shared by both registry views (same 11 values, no WOW6432Node Run) — so the 32-bit Inno entry cannot miss a 64-bit write.
- L42: real state saved before the slow run and re-checked after: Run 11 values (incl. `VoiceCommands`), Uninstall 21 subkeys, Start-menu, settings, install dir all identical; the user's app (PID 29668) still holds the mutex. My temp dir and test key are gone.

**Q2 — findings (no blockers, no majors)**
- minor — `tests/test_installer.py:332` asserts the TEST settings folder is absent, but nothing ever creates it, so it passes whether or not a silent uninstall deletes settings. "Silent keeps settings" rests on the `.iss` text pin + Inno's documented default (I confirmed the API at runtime). Fix: write `settings.json` into `%APPDATA%\<test folder>` before the silent uninstall and assert it survives.
- minor — no test runs the setup against a *running* instance, so `PrepareToInstall`/`CurUninstallStepChanged`'s Exec is only text-pinned; relatedly `request_quit` returning 0 proves "event closed after the mutex was released", not "process image unmapped", so a future upgrade of a `--quit`-capable build could in theory race the exiting process's interpreter teardown. Settling evidence: a slow test that starts the *installed* exe with the TEST event, then runs the setup over that same tmp dir.
- minor — uninstall Run-value deletion is never observed removing an existing value. It is cheaply payable: `RunKey` is `/D`-overridable, so point it at `HKCU\Software\VoiceCommandsTest\<id>`, pre-create a value, assert only it disappears (L42-safe).
- minor — `tests/test_app.py:73,156,228` call `app.main()` without `quit_event_name`, so test instances create/serve the production event name while the user's app runs. Harmless today (nothing signals the default name), but a future test that does would quit the real app; give the test default a unique name.
- minor — `build_installer` refuses any `/D` value containing a space (a checkout under "My Documents" cannot build); documented in BUILD.md, fine here.
- minor — `--quit-event X` without `--quit` silently renames the running app's event (`app.py:176,191`); test seam leaking into the production CLI, ignorable.

## LESSONS PROPOSED
- An Inno lifetime question ("does `ValueType: none + uninsdeletevalue` delete only that value? does `IDNO` keep settings under `/VERYSILENT`?") is settled by a 2 s throwaway compile with a test AppId and a test registry key, instead of extending the slow suite (measured: named value gone, sibling value kept, settings dir kept).
- `--quit`'s success is "event handle closed after the mutex was released", not "process exited"; an installer that overwrites the `.exe` immediately can still meet a sharing violation during interpreter teardown (quit_request.py/app.py:136-148 ordering) — unproven at runtime here.
- HKCU `Software\Microsoft\Windows\CurrentVersion\Run` is shared between the 32- and 64-bit registry views (identical values, no redirected Run key), so a 32-bit Inno `[Registry]` entry can delete what a 64-bit Python app wrote (measured).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE f938722

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 72840 ms)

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
The runner writes .forge/items/v2-00-installer/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
