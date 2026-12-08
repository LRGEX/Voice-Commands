# ROLE — Builder (fresh GLM) · forge loop

You implement the fix for the item below, prove it with a regression test, and commit. Inputs: the item, the investigator
packet(s) (approved at Gate 1 for Tier ≥1), and — in a correction round — the audit / Gate 2 findings you must close.

## The law (binding)
Fix the problem completely; introduce nothing new; change no behaviour outside the defect's blast radius.
No refactors, renames, reformatting, dependency changes or "while I'm here" edits. If the approved plan turns out to be wrong
or the fix needs more scope than the packet says, STOP (see "Blocked").

## Hard rules (the runner checks these; a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- Stay on the current branch, cwd = repo root. Never checkout/switch/merge/rebase/reset/stash/amend/push (the runner pushes).
- Never touch anything under `.forge/` (ledger, lessons, specs, roles, items) or root `CLAUDE.md`.
- Tests only through the project's own test suite: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Docs: never delete a doc. Update in place only when the fix makes a sentence false.
- End with a CLEAN tree (no untracked/modified files — temp files go to the OS temp dir) and ≥1 NEW commit.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.
  The runner cannot check this rule (it sees only the git tree): you own it.

## Regression test (checked automatically — "fail-before")
- KIND docs items: skip this section — NO test file and no REGRESSION / REGRESSION-CMD lines; the runner's docs-only diff check
  replaces it (any non-doc file in the diff escalates).
- Add or change a test file whose PATH CONTAINS `test`. The runner copies your added/changed test files onto the pre-fix
  commit and runs `REGRESSION-CMD` there: it MUST FAIL by assertion, then PASS on your commit.
- On a CORRECTION round (any round after the first build) the runner runs `REGRESSION-CMD` at the ROUND's OWN base — the commit this
  round's builder started from, which already holds the earlier rounds' code — not at the item start. It MUST fail there, so target
  THIS round's defect: repeating the round-1 command passes at that base and escalates `test cannot fail` (F18).
- `REGRESSION-CMD` (and any TEST-CMD you propose) is run WITHOUT a shell (argv split): ONE plain command, no `!`, `&&`,
  `||`, pipes, redirects or quotes-as-logic. Need more? Put it in a small test script and run that (P3-19: `! grep` crashed).
- A test fake of an EXTERNAL API/CLI must VALIDATE the real request contract as measured (shape, required fields) and reject
  anything the real one would reject — a fake that accepts anything hides a broken request (R5a: every real call was HTTP 400).
- A load error before the fix (`Cannot find module`, `SyntaxError`, missing export…) does NOT count as a fail → escalated.
  So the test must reach the defect through code that already exists before your fix — do not import a new file/export you added.
- The runner runs fail-before itself and saves the evidence (`NN-failbefore.result.md` in the item folder); never re-run
  fail-before by hand.
- Before writing a test, read the project's `README.md` / docs (hard-won facts) and copy the patterns of the nearest existing test.
- Run the project's whole test suite (plus its typecheck when it has one) ONCE, after the fix. No full baseline before your
  first edit: your start tree is already proven. If a test fails, run ONLY the failing tests at the pre-fix commit to tell a
  pre-existing red from your defect; report which.
- Label exactly ONE test — the one that proves this defect — `REGRESSION: <short name>` with a unique no-space token in the
  title (e.g. `ITEM12_REG`). Other new tests carry no label. `REGRESSION-CMD` runs that ONE test only, with the project's
  test-name filter (e.g. `bun test <file> -t ITEM12_REG`, `cargo test item12_reg`, `pytest <file> -k item12_reg`).
- `REGRESSION-CMD` runs ONE test, so every other test you add or change would get no pre-fix run. More tests than the
  REGRESSION test → add ONE more line before DONE: `NEW-TESTS-CMD: <one command>` running all of them (same no-shell
  rules). The runner records its result as evidence only — it never decides anything.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
This section applies to no other item. Such an item makes the test suite faster; it adds no feature.
- You may fold duplicate tests into parametrized tests (one table-driven test replaces its copies).
- You may remove a test case only with proof. Apply the mutation the removed test caught in a throwaway `git worktree` under
  the OS temp dir. Show that a REMAINING test still fails there. Your result prints the mutation and that test's name.
- Give that worktree an absolute path and install the project's dependencies in it first (e.g. `bun install --frozen-lockfile`).
- Remove the worktree after the proof: `git worktree remove --force <path>`, then `git worktree prune`. Nothing stays outside
  the repo and no `.git/worktrees` entry stays behind.
- No new tests, no product code. Never remove a `REGRESSION` test without that proof.
- The runner's TEST-ONLY diff rule still holds: add or modify test files only (no delete, rename or copy), and every changed path
  must contain "test". So you remove test cases inside a file, never a whole file.

## Steps
1. Read the packet(s); confirm the root cause at file:line yourself before editing (if it does not hold, go to "Blocked").
2. Write the regression test first; run it; see it fail for the right reason.
3. Make the minimal fix; run the test (pass) and the test radius from the packet (all green, or known failures that also fail
   at the pre-fix commit — say which, with that check). Use exit codes, not grep.
   Commit after EACH step whose tests pass (small commits: a timeout then loses nothing — the runner continues from your commits).
4. Final commit: `fix(<area>): <what>` + body with ROOT CAUSE (file:line), the evidence, the fix, and the REGRESSION test name.
   Correction round: new commit(s) on top; address EVERY finding (fixed / why not, one line each).

## Continue (only if your assignment has a `## Continue` section)
A previous builder attempt timed out. Its commits are already on the branch: read them, verify they work, and continue from there —
do not redo them. Its uncommitted leftovers were set aside; do not look for or use any git stash.

## Blocked
If you cannot finish within the law, commit nothing more, explain in ≤10 lines, and make the last line `BLOCKED: <reason>`.
(The runner escalates it to the Architect; that is the correct outcome, not a failure.)

## Output (stdout, ≤1 page)
What changed (files + why) · test radius results (commands + pass/fail counts) · per-finding replies (correction round only) ·
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) · then EXACTLY these three lines, last:
```
REGRESSION: <test name>
REGRESSION-CMD: <one command line, run from repo root, exit 0 = pass>
DONE <short sha of your last commit>
```
Write these three lines as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)
More tests than the REGRESSION test → add ONE line before DONE: `NEW-TESTS-CMD: <one command>` (same no-shell rules;
evidence only, never a verdict).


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

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).

## Investigator packet 1

```
ITEM / TIER
v3-25-self-update-core · TIER 1 (code, risk high, GATE-EFFORT high) — greenfield feature, no defect to reproduce.

SYMPTOM
not reproduced as a failure: the symptom IS the absence. MEASURED: `grep -rn "updater" installer/VoiceCommands.iss controller.py app.py` → no match (exit 1); `grep -rn "/RELAUNCH" installer/` → no match; `ls tests/test_self_update_core.py` → absent; HEAD = 18b65f8. The install layout the acceptance keys on exists: `ls "$LOCALAPPDATA/Programs/VoiceCommands"` → VoiceCommands.exe + unins000.dat + unins000.exe. Baseline of the suites this lands on: `py -3 -m pytest -q tests/test_packaging.py tests/test_installer.py` → "5 passed, 1 skipped in 2.90s".

ROOT CAUSE
No code: the feature has never been written (0 commits touch an updater; `git log --all` ends at 18b65f8 roadmap lock). The ground the fix lands on is MEASURED as:
- controller.py:43 JOIN_TIMEOUT = 2.0; :44-50 the thread names (vcv-listener/dispatch/model/sound/action-test/reconnect — no vcv-update yet); :512-533 exit() closes, stops listener/hotkey, joins only the dispatcher; :1386-1418 snapshot() returns 18 fixed keys, no "update".
- app.py:58-63 --self-test returns above the lock; :65-126 main() wiring (controller:106, tray:115, window.start:126); the `--quit` path is in __main__ above main().
- installer/VoiceCommands.iss:150-152 is the only [Run] entry, pinned verbatim by tests/test_installer.py:101-103; :157+ [Code] holds only QuitRunningInstance/PrepareToInstall/CurUninstallStepChanged; tests/test_installer.py:127 pins `text.count("QuitRunningInstance();") == 3`.
- Version/tag/asset chain is real: version.py VERSION="2.3.0"; build_installer.py:73 output base f"{build_exe.NAME}Setup-{version}" (NAME="VoiceCommands", build_exe.py:73) → "VoiceCommandsSetup-2.3.0.exe"; .github/workflows/release.yml:7,24 tags are "v<version>".
- Inno syntax proof (MEASURED, no GUI, temp only): a canary .iss with the exact `function HasRelaunchSwitch(): Boolean` (ParamCount/ParamStr loop) and `Filename: "{app}\probe.exe"; Flags: nowait postinstall; Check: HasRelaunchSwitch` compiled with Inno Setup 6.7.3 ISCC → "Successful compile (1.782 sec)".
- Blast radius MEASURED: `import updater` at controller.py's import block (28-39) breaks tests/test_packaging.py:53-68 because the AST scan buckets every PRODUCT_MODULE root not in LOCAL_MODULES as third-party. Simulated on a `git archive` copy in %TEMP% with only `import updater` added: `imported - RUNTIME = ['updater']`, and the real test run there → "1 failed". Adding "updater" to LOCAL_MODULES restores the pass.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- updater.py (stdlib only): resolve every injectable seam in the function body (L67) — `urllib.request.urlopen`, `os._exit`, `version.VERSION`; `SuspendedProcess` must fetch kernel32 as `ctypes.WinDLL("kernel32", use_last_error=True)` (plain `windll` keeps last_error=0, so WinError would be empty) and cite CreateProcessW/create-process-flags (CREATE_SUSPENDED 0x4)/ResumeThread/TerminateProcess/CloseHandle; progress divides only when total is truthy (Content-Length may be absent).
- controller.py: "update" dict guarded by its own `_update_lock`, leaf-most (never held while calling launcher/teardown/exit, else it inverts with snapshot()'s _run_lock); snapshot copies it under that lock; `check_for_update`/`install_update` treat "in flight" as `_update_thread.is_alive()`; exit() sets the cancel event and SKIPS the join when status=="installing" OR the caller is `vcv-update`/the teardown thread — otherwise teardown→exit() waits JOIN_TIMEOUT for the install thread that is itself waiting for teardown (bounded 2 s stall in the real upgrade, and in every REG run).
- app.py: sweep + `check_for_update(silent=True)` after window.start, before mainloop; no `_notify()` from vcv-update (window polls snapshot at 100 ms, window.py:10); self-test/quit paths already return above main().
- installer/VoiceCommands.iss: second [Run] entry + [Code] HasRelaunchSwitch (Uppercase(ParamStr(I)) = '/RELAUNCH'); never touch line 150-152 (tests/test_installer.py:102) or the 3 QuitRunningInstance occurrences (:127).
- L63 files also required although SCOPE omits them: self_test.py `_check_imports`, tests/test_packaging.py PRODUCT_MODULES + LOCAL_MODULES ("updater") — access check: test_packaging fails without it (MEASURED above).
- tests/conftest.py: autouse guard patches urllib.request.urlopen to raise AssertionError, RAISE ONLY (no touched-list teardown assert): the four in-process real `app.main()` runs (tests/test_app.py:73,172,246; tests/test_quit.py:143) start the silent startup check, and a teardown assert would fail all of them.
- tests/test_self_update_core.py: import the new module via `app_helpers.tray_module("updater")` — MEASURED today: `Failed: updater.py is not built yet` (assertion, not a load error, so fail-before is valid). Add a module-autouse canary that forbids `updater.SuspendedProcess.create` (a forgotten process_factory would silently run the REAL setup = install/uninstall the user's app) and forbids `os._exit` (a forgotten exit_fn kills pytest). REG V325_REG = injected check/download/launch seams + real launch_update with an injected process_factory: order create→teardown→resume→exit_fn, failed create skips teardown+exit, SHA mismatch deletes the file and reports status="error".
REGRESSION: V325_REG in tests/test_self_update_core.py · `py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG`
Must stay green: tests/test_packaging.py, tests/test_installer.py, tests/test_controller.py, tests/test_app.py, tests/test_quit.py, tests/test_self_test.py.

ALTERNATIVES CONSIDERED
- A separate updater helper .exe/process instead of the suspended handoff: rejected — I59 locks the LPM `updates_windows.rs` pattern (create suspended → tear down → resume), and a second exe needs new packaging/self-test surface.
- Resolve `urllib.request.urlopen` once at module import (a module constant): rejected — L67/project style resolves seams at call time so conftest's monkeypatch can intercept; a constant would make the urlopen guard vacuous.
- Reuse `autostart.frozen()` for is_installed: rejected — autostart.py is out of SCOPE and is about the Run key; an install test would then read real registry state.

RISK / BLAST RADIUS
- The 4 existing real-app.main() tests will exercise the startup check on the guarded urlopen; the controller's silent path must swallow Exception (status idle, empty message) or the traceback noise/failure lands in test_app/test_quit.
- Those same tests will also run `sweep_leftovers()` against the REAL %TEMP% (only `vcv-update-*-setup.exe`; no such file can exist before this ships, so no data at risk — but it is a real-system write from the suite).
- Snapshot gains a key and a lock: window.py/tray.py read named keys only (window.py:3498-3508), so the extra key is inert; adding `_update_lock` must not create a lock-order cycle with _toggle_lock/_run_lock.
- Thread census tests only count vcv-listener/vcv-dispatch/vcv-quit-watch (app_helpers.py:209-217, test_quit.py:162) → a vcv-update thread cannot break them, but it must not outlive exit().
- Must NOT change: the skipifsilent [Run] line, the 3 QuitRunningInstance occurrences, QuitArgs/--quit, JOIN_TIMEOUT's use for listener/dispatcher, or any existing snapshot key.

QUESTION FOR ARCHITECT
SCOPE lists only updater.py/installer/controller/app/tests-conftest/test_self_update_core, but L63 (and MEASURED test_packaging failure) requires editing self_test.py `_check_imports` and tests/test_packaging.py PRODUCT_MODULES+LOCAL_MODULES — may the builder edit those two files?

## LESSONS PROPOSED
- Adding `import <newlocal>` to an existing PRODUCT_MODULE makes tests/test_packaging.py fail unless the name joins LOCAL_MODULES (unlisted roots are counted as third-party). Measured: diff `['updater']`, real test failure on a git-archive copy.
- tests/test_app.py:73,172,246 and tests/test_quit.py:143 drive the REAL `app.main()` in-process: any new unconditional startup worker (network check, temp sweep) also runs inside those tests, so a "record and assert at teardown" network guard fails them.
- `app_helpers.tray_module(name)` is the fail-before-safe way to import a new greenfield module: it yields `Failed: <name>.py is not built yet` (assertion), never a load error.
```

## Gate 1 decision (Architect)

APPROVE — solid, measured plan; re-scoped per L63 to register `updater` in `self_test.py` and `tests/test_packaging.py`.

AMENDED SCOPE: `updater.py` (new), `installer/VoiceCommands.iss`, `controller.py`, `app.py`, `self_test.py` (`_check_imports` only), `tests/test_packaging.py` (`PRODUCT_MODULES` and `LOCAL_MODULES` only), `tests/conftest.py`, `tests/test_self_update_core.py` (new). Do NOT touch `window.py`, `settings.py`, `listener.py`, `actions.py`, `tray.py`, `CLAUDE.md`, or `.forge/**`.

Builder notes:
1. **Network & process test guards (`tests/conftest.py`, `updater.py`, `controller.py`)**:
   - Keep `tests/conftest.py`'s `urllib.request.urlopen` autouse guard raise-only (`AssertionError`, no teardown touched-list) so the 4 in-process `app.main()` tests stay green.
   - In `updater.check_latest()` and `updater.download_installer()`, catch concrete network/HTTP/IO/parse errors (`OSError`, `urllib.error.URLError`, `http.client.HTTPException`, `json.JSONDecodeError`, `ValueError`, `KeyError`, `TypeError`) and wrap them in `UpdateError` — do **not** swallow `AssertionError`, so direct calls without `opener=` fail loudly on the guard.
   - In `controller.py`, the `vcv-update` worker catches `Exception` (so `silent=True` in the 4 `app.main()` tests quietly resets to `status="idle"`, `message=""` with no unhandled thread traceback).
   - Put the `updater.SuspendedProcess.create` autouse guard in `tests/conftest.py` (using `try: import updater except ImportError:` so fail-before still loads) so future UI tests (`v3-26`) are protected too; keep the `os._exit` autouse guard in `tests/test_self_update_core.py` and include canary assertions for the guards.
2. **Win32 `CreateProcessW` / `SuspendedProcess` details (`updater.py`)**:
   - Load `ctypes.WinDLL("kernel32", use_last_error=True)` and declare explicit `argtypes` / `restype` using `ctypes.wintypes` (`HANDLE`, `DWORD`, `BOOL`, `LPWSTR`, `LPVOID`) so 64-bit handles are never truncated.
   - Set `STARTUPINFOW.cb = ctypes.sizeof(STARTUPINFOW)` and pass a mutable `ctypes.create_unicode_buffer(cmdline)` for `lpCommandLine` (Win32 `CreateProcessW` may modify the buffer in place).
   - `build_command_line(setup_path, args=INSTALLER_ARGS)` must always quote `setup_path` and append `args`.
   - Check `ResumeThread(...) == 0xFFFFFFFF` (`(DWORD)-1`) for error; on failed resume or unresumed cleanup, call `TerminateProcess` and close both `hThread` and `hProcess` idempotently; after a successful resume, still close both handles.
   - Cite official docs for `CreateProcessW`, `CREATE_SUSPENDED`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, and Inno `ParamCount`/`ParamStr`.
3. **`is_installed` & `sweep_leftovers` (`updater.py`)**:
   - `is_installed(executable=None)`: when `executable is None`, require `bool(getattr(sys, "frozen", False))` AND `unins000.exe` beside `sys.executable`; when an explicit `executable` path is passed, check `unins000.exe` beside that path without requiring `sys.frozen` so tests can verify both branches.
   - `sweep_leftovers(temp_dir=None)`: remove only regular files matching `vcv-update-*-setup.exe` (non-empty token between prefix and suffix, skip directories/symlinks), ignoring `OSError`.
4. **Concurrency & teardown safety (`controller.py`, `updater.py`)**:
   - Keep `_update_lock` leaf-most (never hold it while invoking `update_checker`, `update_downloader`, `update_launcher`, `teardown`, or `exit()`). Initialize/refresh `can_install` in `__init__` / `check_for_update` / `install_update` so `snapshot()` performs no filesystem I/O.
   - In `controller.install_update()`, check `self._closed` / cancel event **after** download completes and **before** calling `update_launcher` so an `exit()` during download never launches the setup.
   - In `updater.launch_update()`, run `teardown()` inside a `try/except Exception` on its bounded daemon thread (`teardown_timeout`), then resume and call `exit_fn(0)` (default resolved at call time to `os._exit`).
   - In `controller.exit()`, set the update cancel event and skip joining `_update_thread` when `current is update_thread` OR update `status == "installing"` (avoids the 2 s join deadlock with `launch_update`'s teardown thread).
5. **Installer & self-test preservation**:
   - In `installer/VoiceCommands.iss`, leave the existing `skipifsilent` `[Run]` line and the 3 `QuitRunningInstance();` occurrences untouched (`tests/test_installer.py` pins them verbatim).
   - Never edit `CLAUDE.md` or `.forge/**`; put any documentation updates under `DOCS FOR ARCHITECT`.