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
