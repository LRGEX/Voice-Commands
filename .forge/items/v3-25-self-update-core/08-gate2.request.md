# Gate 2 request — item v3-25-self-update-core (2026-12-08T17:17:53.480Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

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

## Input 3

### Builder

last line: DONE 96d0c41

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 818054 ms)

## Item

TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: Users have no in-app way to check for new GitHub Releases of Voice Commands or update the installed app in place; they must manually download and run `VoiceCommandsSetup-<version>.exe` from GitHub.
REPRO: Inspect the repo: there is no `updater.py` module, no `/RELAUNCH` switch in `installer/VoiceCommands.iss`, and `controller.py` / `app.py` expose no `check_for_update()` / `install_update()` workflow or `snapshot()["update"]` state.
SCOPE: updater.py (new), installer/VoiceCommands.iss, controller.py, app.py, tests/conftest.py, tests/test_self_update_core.py (new). Do NOT touch window.py, settings.py, listener.py, actions.py, tray.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. New `updater.py` (Python stdlib ONLY — `urllib.request`, `json`, `hashlib`, `tempfile`, `os`, `sys`, `ctypes`, `pathlib`, `threading`; zero new third-party dependencies):
   - Constants: `REPO = "LRGEX/Voice-Commands"`, `LATEST_RELEASE_URL = "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest"`, `SETUP_PREFIX = "vcv-update-"`, `SETUP_SUFFIX = "-setup.exe"`, `INSTALLER_ARGS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH")`.
   - Version comparison: `parse_version(text) -> tuple[int, int, int]` (strips leading `"v"`/`"V"`, parses up to 3 integer parts cleanly) and `is_newer(latest, current) -> bool`.
   - Install detection: `is_installed(executable=None) -> bool` returns `True` ONLY when the running app is a frozen exe (`getattr(sys, "frozen", False)` when `executable is None`) AND `unins000.exe` exists in the same directory as the executable (dev/source runs return `False`).
   - Temp sweep: `sweep_leftovers(temp_dir=None)` removes ONLY files matching `vcv-update-*-setup.exe` in `temp_dir` (default `tempfile.gettempdir()`), silently ignoring `OSError` (e.g. still-running setup) and leaving all other files untouched.
   - Release check: `check_latest(current_version=None, opener=None, timeout=10.0) -> UpdateInfo` fetches `LATEST_RELEASE_URL` with `User-Agent: VoiceCommands/<version>` using injectable `opener` (defaulting at call time to `urllib.request.urlopen`), parses `tag_name`, finds the `VoiceCommandsSetup-*.exe` asset's `browser_download_url` and optional `digest` (`"sha256:..."` → hex string or `None`), and returns `UpdateInfo(current_version, latest_version, update_available, download_url, sha256, release_url)`. Raises `UpdateError` on network/HTTP/JSON/missing-asset errors.
   - Streaming download + SHA-256 verification: `download_installer(url, dest_dir=None, expected_sha256=None, on_progress=None, opener=None, cancel_event=None, timeout=30.0) -> str`:
     - Streams response chunks to a unique `vcv-update-<token>-setup.exe` file in `dest_dir` (default `tempfile.gettempdir()`), updating SHA-256 incrementally and calling `on_progress(downloaded, total)` (`total` is `int | None` from `Content-Length`).
     - If `expected_sha256` is provided and does not match the computed digest (case-insensitive, stripping optional `"sha256:"` prefix), deletes the temp file and raises `UpdateError`.
     - If cancelled (`cancel_event.is_set()`) or any network/IO error occurs, deletes the partial temp file and raises `UpdateError`.
   - Safe suspended handoff (exact LPM `updates_windows.rs` pattern):
     - `build_command_line(setup_path, args=INSTALLER_ARGS) -> str` quotes `setup_path` and appends args.
     - `SuspendedProcess` wraps Win32 `kernel32.CreateProcessW` with `CREATE_SUSPENDED = 0x00000004` (`ctypes`), `ResumeThread`, `TerminateProcess`, `CloseHandle` (and terminates+closes if never resumed).
     - `launch_update(setup_path, teardown=None, exit_fn=None, process_factory=None, teardown_timeout=8.0)`:
       1. Creates the installer process **suspended** FIRST (via `process_factory` or `SuspendedProcess.create(setup_path, INSTALLER_ARGS)`). If creation fails (e.g. antivirus blocks it), raises `UpdateError` WITHOUT calling `teardown` or `exit_fn` (app stays alive!).
       2. Runs `teardown()` on a daemon thread bounded by `teardown_timeout` seconds (so a stuck teardown never prevents the update).
       3. Calls `process.resume()`.
       4. Calls `exit_fn(0)` (default `os._exit(0)`).
2. `installer/VoiceCommands.iss`:
   - Add `[Code]` function `HasRelaunchSwitch(): Boolean` that scans `ParamCount` / `ParamStr(I)` for `/RELAUNCH` (case-insensitive).
   - Add a second `[Run]` entry: `Filename: "{app}\{#ExeName}"; Flags: nowait postinstall; Check: HasRelaunchSwitch` (keep the existing `skipifsilent` entry untouched so normal `/VERYSILENT` installs in CI and tests do NOT auto-launch!).
3. `controller.py` and `app.py`:
   - `AppController.__init__` accepts optional injectable seams: `update_checker=None`, `update_downloader=None`, `update_launcher=None`, `is_installed=None` (all resolved at call time to `updater.*` defaults).
   - `controller.snapshot()` includes `"update"`: a dict copy with keys `status` (`"idle" | "checking" | "available" | "up_to_date" | "downloading" | "installing" | "error"`), `current_version`, `latest_version` (`str | None`), `progress` (`float | None`, `0.0..1.0`), `message` (`str`), `can_install` (`bool`), `release_url` (`str | None`).
   - `controller.check_for_update(silent=False)`: spawns at most ONE `vcv-update` daemon thread (no-op if an update check/install is already in flight or `_closed`). On success, sets `status="available"` (when `update_available`) or `"up_to_date"`. On error: if `silent=True` (startup background check), resets quietly to `status="idle"` with empty `message` (never alarms an offline user); if `silent=False` (manual check), sets `status="error"` with human-readable `message`.
   - `controller.install_update(on_teardown=None)`: runs on `vcv-update` (no-op if already downloading/installing or `_closed`). Refuses cleanly (`status="error"`) if `not is_installed()` or no update URL is available. Otherwise sets `status="downloading"` with live `progress` updates, verifies SHA-256, sets `status="installing"`, and calls `update_launcher(setup_path, teardown=..., exit_fn=...)` where teardown invokes `on_teardown()` (if given) and `self.exit()`. If launch fails, sets `status="error"` and leaves the controller alive!
   - `controller.exit()` sets a cancel event for any in-flight update download and joins `vcv-update` (bounded by `JOIN_TIMEOUT`, skipping join if called from `vcv-update` itself during `install_update` teardown!).
   - `app.py`: calls `updater.sweep_leftovers()` at startup and triggers `controller.check_for_update(silent=True)` once after startup (only when running normally, never in `--self-test` or `--quit`).
4. Test safety & hygiene:
   - In `tests/conftest.py`: add an autouse guard blocking real `urllib.request.urlopen` calls in tests (raising `AssertionError` if any test accidentally hits the network; tests that test `updater.py` pass an explicit `opener=` seam).
   - In `tests/test_self_update_core.py`: cover version parsing/comparison, `is_installed`, `sweep_leftovers` (only deletes `vcv-update-*-setup.exe`), `check_latest` (available, up-to-date, HTTP/JSON/missing-asset errors), `download_installer` (progress callbacks, SHA-256 pass + mismatch deletes temp file, cancel deletes temp file), `launch_update` (suspended create → teardown → resume → exit order; failed create skips teardown & exit; slow teardown bounded by timeout), `installer/VoiceCommands.iss` `/RELAUNCH` entry check, and `AppController` check/silent-offline/install/not-installed/exit-teardown flows using `threading.Event` barriers and `close_controller()`.
   - Cite installed-package / Microsoft Win32 / Inno Setup docs for every NEW external API call (`CreateProcessW`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, `ParamCount`/`ParamStr`).
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_core.py` includes a `V325_REG` test that verifies end-to-end `AppController.check_for_update()` → `install_update()` with injected seams (streaming download with SHA-256 verification → `CREATE_SUSPENDED` create → teardown → resume → exit order, AND verifying that a failed `create` leaves the app running without calling teardown/exit, AND a SHA-256 mismatch deletes the temp file and reports `status="error"`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-25-self-update-core/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
