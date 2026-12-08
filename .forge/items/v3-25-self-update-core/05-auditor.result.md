## Q1 — Does it fix the item completely?

**Claim: yes.** The claimed defect (no updater module / no `/RELAUNCH` / no controller workflow) is genuinely removed on every introduced path:

- `updater.py:1-371` (new): constants, `parse_version`/`is_newer`, `is_installed` (frozen/unins000 gate), `sweep_leftovers`, `check_latest` (call-time `urllib.request.urlopen` default, `User-Agent: VoiceCommands/<v>`, asset match + `digest` → hex), streaming `download_installer` (incremental SHA-256, progress, temp delete on mismatch/cancel/IO), `build_command_line`, `SuspendedProcess` (CreateProcessW + CREATE_SUSPENDED/resume/terminate/close, idempotent), `launch_update` (create-suspended → bounded daemon teardown → resume → exit; failed create raises `UpdateError` before teardown/exit).
- `controller.py:543-691` implements all four seams resolved at call time, leaf `_update_lock`, one `vcv-update` thread, snapshot keys exactly the seven required (`controller.py:1608`), silent-offline reset, not-installed refusal, post-download `_closed`/cancel guard before launch, launch-failure keeps the app alive, `exit()` cancel + bounded join with the `installing`/self skip (`controller.py:705-720`).
- `installer/VoiceCommands.iss:137-138,151-167`: `HasRelaunchSwitch` + second `[Run]` only, old `skipifsilent` entry and all 3 `QuitRunningInstance();` untouched.
- `app.py:128-132`: sweep + one silent check after `window.start`; below the `self_test` early-return and `--quit` dispatch, so never in those modes.
- L63 lists all three updated (`self_test.py:66`, `tests/test_packaging.py` both lists).
- No UI control is wired (window.py is excluded by the approved scope; v3-26), consistent with acceptance 3 — observation only.

Commands/results (run by me, current tree 96d0c41): `pytest -q tests/test_self_update_core.py` → **27 passed**; `-k V325_REG` → **1 passed**; `tests/test_app.py` → **4 passed**; `tests/test_controller.py` → **12 passed**; `tests/test_installer.py tests/test_packaging.py` → **5 passed, 1 skipped**; `tests/test_self_test.py tests/test_suite_hygiene.py` → **3 passed, 1 skipped**. Fail-before (04): before-tree exit 1 (`updater.py is not built yet`), after-tree exit 0 — a sanctioned new-module fail mode (L18), and the REG itself asserts the real flows (order create/teardown/resume/exit, blocked create, checksum mismatch delete+error), so a re-introduction of this defect (missing seams/order/cleanup) fails it; it is not a tautology.

Test-quality: fakes are pinned, not accept-anything — the release fake's request URL/UA/timeout and the download fake's chunking/progress are asserted, the process fake logs order, guards have canaries (`test_network_guard_refuses…`, `test_process_guard_refuses…`, `test_os_exit_guard_refuses…`). No test weakened or removed.

## Q2 — Does it introduce anything?

Behaviour changes are confined to the updater paths + startup; snapshot's new key broke no existing test. Scans found no weakened tests, no new deps (`updater.py` stdlib only), no protection violations, no destructive operations.

Findings by severity:
- **minor** — Item/gate-note divergence: acceptance 1 says `is_installed` is True only for a frozen exe, but `updater.py:73-81` skips the frozen check when an explicit `executable` path is passed (mandated by Gate 1 note 3, so this is a report, not a rejection).
- **minor** — Coverage gaps: no test exercises `is_installed()` with `sys.frozen` patched True (only source-run False and the explicit-path branch); no test that `exit()` cancels an in-flight download (only the post-install teardown/exit flow).
- **minor** — `download_installer` deletes the partial temp file on cancel/network/SHA errors, but an exception raised by a caller's `on_progress` (not UpdateError/OSError) leaves the temp file behind (`updater.py:254-271`).
- **minor** — `sweep_leftovers` skips `vcv-update--setup.exe` although it matches `vcv-update-*-setup.exe` (safe direction: keeps an extra file).

No blocker or major.

## LESSONS PROPOSED
- conftest's `SuspendedProcess.create` guard is invisible to controller install tests: a forgotten factory is swallowed into `status="error"` by the worker's `except Exception`, so tests should assert the guard's message where a real launch is reachable.

VERDICT: ACCEPT
