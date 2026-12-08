## Audit — v3-25-self-update-core (adversarial, second auditor)

### Q1 — Does it fix the item?
**Claim (REPRO):** no updater module, no `/RELAUNCH`, no controller/app update workflow. Verified in the pre-fix tree (`git show 18b65f8`) vs `96d0c41`; all four gaps are closed.

- `updater.py`: constants, `parse_version`/`is_newer`, `is_installed` (frozen + `unins000.exe`), `sweep_leftovers` (only regular `vcv-update-<token>-setup.exe`, skips dir/symlink/empty token), `check_latest` (User-Agent `VoiceCommands/<ver>`, `digest` → sha256, missing-asset → `UpdateError`), `download_installer` (stream + incremental hash + progress + delete-on-cancel/mismatch/IO), `SuspendedProcess` (explicit `argtypes`/`restype`, `STARTUPINFOW` = 104 B, `PROCESS_INFORMATION` = 24 B on x64), `launch_update` (create-suspended → bounded teardown → resume → exit). PASS.
- `controller.py:598-687` check/install workflow, single `vcv-update` thread, leaf `_update_lock`, `_closed`/cancel re-check after download before launch; `snapshot()` (`:1607`) includes the 7-key `update` dict; `exit()` (`:700-720`) cancels and skips the self-join on `installing`. PASS.
- `app.py:126-131` sweep + silent check only on the normal path (`self_test` returns at `:66`, `--quit` at `:180`). PASS.
- `installer/VoiceCommands.iss:139` second `[Run]` with `Check: HasRelaunchSwitch`; existing `skipifsilent` line untouched.
- Verified the `postinstall` concern myself against Inno source (jrsoftware/issrc `Setup.MainForm.pas` `TMainForm.Finish` → `ProcessPostInstallRunEntries`, `WizardForm.pas:1415`): postinstall entries **are** processed in silent mode; `skipifsilent` is what suppresses the normal launch, so the `/RELAUNCH` entry does fire after `/SILENT`. Not a defect.
- Manually exercised the *real* Win32 layer console-only (never resumed/never killed anything else): `SuspendedProcess.create(cmd.exe)` → handles present, `terminate()` closes both, second create → `resume()` OK; nonexistent path → `UpdateError (WinError 2)`. PASS.

**Commands:** `py -3 -m pytest -q tests/test_self_update_core.py` → 27 passed; `... test_self_update_core test_packaging test_installer test_self_test test_suite_hygiene` → 35 passed, 2 skipped; `... test_app test_controller test_quit` → 19 passed; `-k V325_REG` → 1 passed.
**Fail-before (`04-failbefore.result.md`):** pre-fix fails via `app_helpers.tray_module("updater")` with the named `updater.py is not built yet` assertion (exit 1), after-fix passes. The defect *is* the missing module, so this is a legitimate per-test pre-fix mode (L18 name-check pattern); the fail-before file has no `## NEW-TESTS-CMD` section, so the other 26 tests' pre-fix modes are unrecorded — I checked them by reading: every updater test dies on the same missing-module assertion, the `[Run]` test fails against the pre-fix `.iss`; the two guard canaries legitimately pass pre-fix.

### Test-quality note
Fakes model real contracts (Request URL, User-Agent, timeout, chunked `.read`, `Content-Length`, context manager), the REG pins order `create→teardown→resume→(exit,0)`, failed-create leaves no teardown/exit and app alive, and mismatch deletes the file. Every external seam is injected; autouse guards make a forgotten seam fail loudly. Gaps (minor): no unit test for the real `SuspendedProcess` ctypes wiring (only the fake factory; I probed it by hand above), no mid-stream network-error cleanup test for `download_installer`, and nothing can pin the silent-`[Run]` runtime (only text).

### Q2 — Introduced issues
No blockers. Minors:
1. `updater.py:160-166` — a malformed `assets` value (dict/string) raises `AttributeError` out of `check_latest` instead of the promised `UpdateError` (spec says JSON errors → `UpdateError`); real GitHub always sends a list.
2. `controller.py:573-583` — right after `"available"` appears, the finished check thread can still be `is_alive()`; a very fast `install_update()` click then returns `False` silently (busy-lock). One retry click works.
3. `updater.py:365` — if `ResumeThread` fails, teardown already ran but `exit_fn` is not called, leaving a torn-down-but-alive app; this path is undefined by the item.
4. `controller.py:609` — silent failure resets only `status/message/progress`, leaving stale `download_url/sha256` (unreachable in practice within one run).
No scope creep: 8 files, all inside the AMENDED SCOPE; no new third-party deps; no touched tests removed or weakened; no protection violations. Suites that touch the new autouse guards stay green.

## LESSONS PROPOSED
- Inno `[Run]` `postinstall` entries ARE processed under `/SILENT`/`/VERYSILENT` (Inno source `TMainForm.Finish` → `ProcessPostInstallRunEntries`); use `skipifsilent` to suppress a launch, not `postinstall` alone.
- Real Win32 update wiring can be probed console-only: `SuspendedProcess.create(cmd.exe)` → `terminate()`, and a second create → `resume()`, validate the ctypes structs without touching the installed app.

VERDICT: ACCEPT
