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
