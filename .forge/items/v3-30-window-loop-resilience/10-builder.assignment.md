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
  So the test must reach the defect through code that already exists before your fix — do not import a new file/export you added
  statically: behind an existence check only (`import * as x`, then a boolean on `typeof x.fn`).
- The runner runs fail-before itself and saves the evidence (`NN-failbefore.result.md` in the item folder); never re-run
  fail-before by hand.
- Before writing a test, read the project's `README.md` / docs (hard-won facts; when the project names its own testing
  method file, that file wins) and copy the nearest test AT THE LOWEST LEVEL that fails — never copy a full-flow test
  when a direct call proves the defect.
- Test levels (issue #107): A = a direct function call (the DEFAULT) · B = one component with fakes · C = a full program
  run, only for wiring or process behaviour, with one line `E2E because <reason>` in the test file. The REGRESSION test
  sits at the lowest level that fails for this defect. Wait on events; a raw sleep over 100 ms only at level C, with a
  stated reason. Add the test to the module's existing test file (a new file only for a new module or capability); new
  cases are rows of an existing table test. A small commit that only EXPORTS a function so a unit test can reach it is
  allowed (name it in the result).
- After the fix, run ONCE: the REGRESSION test, the test files of the touched modules and the typecheck (when the project has
  one). Also run the tests that import those modules when they are cheap to find. NEVER run the whole suite. No full baseline
  before your first edit: your start tree is already proven. If a test fails, run ONLY the failing tests at the pre-fix commit
  to tell a pre-existing red from your defect; report which.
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

ITEM: v3-30-window-loop-resilience — one exception in the window's drain loop must never stop the app from opening its window (or exiting); errors are logged; a second start shows the running window
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12: "window doesnt open anymore … even closing the app from task manager and opening it again" + "fix this problem period to not show again".
SYMPTOM (measured by the Architect, 2026-12-12, installed 2.4.1):
1. The installed app (PID 42848, started 2026-12-08 23:51) ran 3+ days, listening, but its window never opened again.
   `py-spy dump`: MainThread idle in `Misc.mainloop` (app.py:137), tray thread in pystray `_mainloop`, listener and
   dispatcher idle — nothing stuck. `VoiceCommands.exe --quit` was ignored (process still alive after 8 s).
2. Root mechanism: `StatusWindow.drain()` (window.py:766-823) is the ONLY consumer of `self.requests` (tray "open",
   "exit", `--quit`, refresh, worker results). It re-arms its 100 ms timer only at the END of a pass that did not raise
   (window.py:821-822, inside `try`; the `finally` only clears `_draining`). Any exception in one pass (in `_render`,
   `show`, `_finish_*`, `_render_level`, …) ends the chain forever: mainloop keeps running with no timer, so every
   later request is queued and never handled.
3. The exception is lost: the frozen exe is windowed (no stderr), Tk's `report_callback_exception` prints to stderr,
   and the app has no error log. The original exception of this incident is unknown.
4. A new start while the stuck instance runs prints "already running" and exits 0 (app.py:66-69): it does not ask the
   running instance to show its window, so the user sees nothing at all.
EXPECTED:
1. `drain()` ALWAYS re-arms its timer while `_running` and no exit was requested, even when a pass raises. The raising
   pass is logged (point 2); the queue item that raised is not retried forever; later requests ("open", "exit") are
   still handled. The one-re-arm-per-drain rule (the `_draining` guard) and the 100 ms cadence stay.
2. An error log at `%APPDATA%\VoiceCommands\error.log` (the settings folder; path injectable for tests): Tk callback
   exceptions (`report_callback_exception`), drain-pass exceptions, and uncaught thread exceptions (`threading.excepthook`)
   are appended with a timestamp and the traceback. Bounded (e.g. rotate or truncate above ~256 KB). A failure to write
   the log never raises into the app. The same traceback repeated every 100 ms must not flood the file (rate-limit or
   de-duplicate).
3. A second start while an instance holds the lock asks the running instance to SHOW its window (a named event like
   `quit_request.py`, e.g. `Local\VoiceCommands.Show`, test-only names injectable like `quit_event_name`), then exits 0.
   The running instance's watcher only queues `window.request("open")` (never Tk off the main thread). `--quit` and
   `--self-test` keep their current behaviour.
4. Tests run with no real mic, no real keys, no settings write outside tmp, and test-only event/lock names (L46).
   New modules must be registered in `self_test.py` and `tests/test_packaging.py` (L63).
SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if
  any), conftest.py (show-event guard only, like its quit-event guard), self_test.py + tests/test_packaging.py
  (registration only), tests/test_window_loop_resilience.py (new).
  Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py,
  actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py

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
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)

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
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs its narrow radius once and the runner's TEST-CMD rerun is the proof (F167: the full suite runs at batch end).
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).
- RL11 [F168/05,06,09,10,11 · F168-r/01,05 · F169b-r/05,06,07,09,10] A parser or classifier that decides PASS must be COMPLETE: use an
  ALLOW-list of measured shapes/options (never a deny-list of filters), treat any unrecognised line or option as fail/fallback, prove completeness by the tool's own marker on the stream that carries it; resolve a git rev before trusting an empty `git diff` (a bad rev = an EMPTY diff).
- RL12 [F168-test-env/01,03,04 · F169a-r/06,08 · F169b-r/07] Fixtures never depend on the caller's env (runner runs carry FORGE_RUNNER_ACTIVE=1); git helpers check exit codes; runRunner/fixture-commit cases set an explicit timeout.

## Investigator packet 1

```
ITEM / TIER
v3-30-window-loop-resilience / Tier 1 (code, risk high, gate-effort high)

SYMPTOM            reproduced (the mechanism; the 3-day installed instance was NOT touched):
                   scratch dir only, repo clean (`git status --porcelain` + HEAD d94b8de identical
                   before/after; `/tmp/vcf30b/*.py` in the OS temp dir).
                     A healthy pass drain jobs: ['after#3']
                     B caught by the caller: RuntimeError: simulated _render failure
                     B right after the RAISING pass: drain jobs: [] | _running: True | _draining: False
                     C one later 'exit' request, NO timer left: drain jobs: [] | _exit_requested: False | requests still queued: 1
                   (/tmp/vcf30b/repro_drain.py: the REAL StatusWindow on a real CTk root, real
                   controller/model, `_render` patched to raise, live `after` jobs counted by their
                   script). One raising pass ends the 100 ms chain while `_running` stays True; every
                   later tray "open"/"exit" stays queued forever.
                   The lost exception is MEASURED too (/tmp/vcf30b/tk_report2.py):
                     Tk report_callback_exception calls: [('RuntimeError', 'after-callback failure', True)]
                     both None: traceback.print_exc() returned and wrote nothing
                   Tk catches an `after` callback's raise and only calls `report_callback_exception`
                   (default: print to stderr); build_exe.py:118 builds `--windowed`, where
                   sys.stdout/stderr are None, so the original incident's exception is unrecoverable.
                   grep: no report_callback_exception / excepthook / error file in the product
                   (only controller.py:206 `_sound_error_logged`).
                   Second start: app.py:67-69 takes the lock before any window exists; a failed
                   acquire prints "already running" and returns 0 (pinned at tests/test_lock.py:66-79).

ROOT CAUSE         MEASURED (unchanged by the REJECT). `StatusWindow.drain()` (window.py:766-824) is
                   the ONLY consumer of `self.requests` (`get_nowait` at :778; producers are
                   `request()` :750, `on_state_changed()` :754, worker tuples). The re-arm is the last
                   statement of a pass that did not raise:
                     window.py:819-822   if self._exit_requested: self._shutdown()
                                         elif self._running: self.root.after(self.drain_ms, self.drain)
                     window.py:823-824   finally: self._draining = False
                   No `except`: one raise in the queue loop, `_render`, `show`, `_finish_*`,
                   `_render_level`/`_render_age` unwinds out of drain, Tk reports it to a stderr that
                   the windowed exe does not have, and the after-chain is gone (0 jobs, measured).
                   Items are popped BEFORE handling (:778), so a raising item is not retried.
                   Show-event guard gap, MEASURED: `python -c "import conftest;
                   print(conftest._is_production_quit_event(r'Local\\VoiceCommands.Show'))"` -> False.
                   root conftest.py:21,58-61 wraps only `quit_request._kernel32` and compares only
                   `Local\VoiceCommands.Quit`, so a new show module's own `_kernel32` is unguarded.
                   MEASURED (grep): every existing `app.main(...)` call in tests passes a unique
                   `quit_event_name` (tests/test_lock.py:73,94, test_app.py:73,172,246,
                   test_quit.py:143, test_self_test.py:100,113) -> deriving `f"{quit_event_name}.Show"`
                   isolates them without edits.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `drain()` only (:766-824, no new method, cadence and `_draining` guard unchanged): wrap
  the whole pass (queue loop -> `_render` -> update poll -> level/age polls) in
  `try/except Exception: error_log.log_exception("drain")`; handle `_exit_requested`
  (`_shutdown()`) in its own guarded block -> `error_log.log_exception("drain shutdown")` +
  best-effort `self.root.quit()` (itself guarded) so `mainloop()` ends and app.py's idempotent
  `finally` finishes teardown; then the ONE re-arm at :819-822, outside the guarded pass, under
  `self._running and not self._exit_requested`; `finally: _draining = False` unchanged.
- New `error_log.py` (stdlib): `default_path()` = `dirname(settings.default_path())` + `error.log`;
  `install(path=None, root=None)` resolves once (any failure -> disabled, never raises), saves and
  replaces `threading.excepthook` and `root.report_callback_exception`; `log_exception(where)` /
  `reset(root=None)` (restore both, clear globals); append = `timestamp + where +
  traceback.format_exception(...)` under one `threading.Lock`, de-duplicate an identical traceback
  into a counter (written as `repeated N more times` before the next different block), truncate to
  the last 64 KB after any append above 256 KB; no `sys.stderr` assumption; no-op until installed.
- New `show_request.py` (mirrors quit_request.py:43-131): own `_kernel32`; auto-reset
  `CreateEventW(None, False, False, name)`; `EVENT_NAME = r"Local\VoiceCommands.Show"`;
  `name_for(quit_name)` = `EVENT_NAME` when `quit_name is None` else `f"{quit_name}.Show"` (resolved
  in the body, L67); `wait` (100 ms), `close`, `_open`, `request_show(name)` -> SetEvent + close, and
  False on `ERROR_FILE_NOT_FOUND`/`OSError` (never swallow `AssertionError`).
- conftest.py (root, ONE addition; SCOPE must name it): `try: import show_request except
  ImportError:` -> None; refuse `show_request.EVENT_NAME` (normcase, `/`->`\`) on `CreateEventW` and
  `OpenEventW` via a second `_GuardedKernel32`-style wrapper; autouse fixture like
  `no_real_quit_event` (:58-63), non-fatal when the module is absent (fail-before loads).
- app.py: `error_log_path=None` param; `error_log.install(path=error_log_path, root=window.root)`
  after `StatusWindow(...)`; in the lock-failed branch call
  `show_request.request_show(show_request.name_for(quit_event_name))` BEFORE the print, still
  `return 0`; `show_event = None` before `try`, create it next to the quit event, start
  `vcv-show-watch` (daemon; loops while `not stop_watching.is_set()`, 100 ms auto-reset waits, only
  `window.request("open")`); `finally`: stop, join, `show_request.close(show_event)`,
  `error_log.reset(window.root)`, then `quit_request.close(quit_event)` LAST. `--quit`/`--self-test`
  untouched (above the lock).
- Registration (L63): `self_test._check_imports` (:63-66), tests/test_packaging.py PRODUCT_MODULES
  (:19-24) and LOCAL_MODULES (:25-26) gain `error_log` and `show_request`.
- ITEM.MD EDIT — needed by the Gate, and NO role may write `.forge/**` (assignment: read-only;
  ledger standing rule). The Architect must apply these two lines before the builder:
  `TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py
  tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py
  tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py
  tests/test_commands_editor.py` and `conftest.py (show-event guard only)` in SCOPE.
REGRESSION: tests/test_window_loop_resilience.py — `py -3 -m pytest -q tests/test_window_loop_resilience.py`
  - `test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG` — B: real StatusWindow on
    `shared_root`, `_render` raises once, the pending drain job cancelled first, then count `after
    info` jobs whose script names `drain` (measured 1 healthy / 0 after the raise). Pre-fix: 0 != 1.
  - `test_later_requests_are_still_handled_after_a_raise_VC330B_REG` — B: after the raising pass,
    queue "exit", pump Tk ~350 ms: `_exit_requested`/the on_exit fake fired exactly once and the
    queue is empty. Pre-fix: still queued, 0 jobs.
  - `test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG` — A: 200 identical
    exceptions -> ONE block; a different one -> TWO blocks + `repeated 199 more times`; size <=
    256 KB after over-quota writes; a directory as path does not raise.
  - `test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG` — B: `assert
    "error_log_path" in inspect.signature(app.main).parameters` first (plain boolean, RL10), then
    real `app.main(..., error_log_path=tmp)` with the recording window/tray: `root.
    report_callback_exception` replaced, one call writes a record, `threading.excepthook` likewise,
    and `%APPDATA%\VoiceCommands\error.log` never appears.
  - `test_a_second_start_asks_the_running_window_to_show_VC330E_REG` — B: real InstanceLock held on
    a unique name + real `app.main(lock_name=..., quit_event_name=...)` returns 0 and
    `show_request.name_for(quiet_name)` was signalled; with the real window/tray fakes the watcher
    queues exactly ONE "open", `show()` ran on `MainThread` (`tk_violations == []`), no
    `vcv-show-watch` thread survives.
  - `test_a_test_may_not_touch_the_production_show_event_VC330F_REG` — A canary in the shape of
    tests/test_quit.py:170-202: the guard refuses `show_request.create` and `_open` on
    `EVENT_NAME`; a real handle is closed if the guard regressed; a test-unique name still works.
  All new modules are reached through `app_helpers.tray_module`, never module-level (L18/RL10);
  every new-API call is preceded by an `inspect.signature` boolean pin.
  Must stay green (the corrected TEST-CMD, exactly those 10 files): tests/test_window.py,
  test_app.py, test_quit.py, test_self_test.py, test_packaging.py (unchanged behaviour),
  test_window_responsiveness.py (one-re-arm pin :888-924), test_lock.py (lock-held branch and
  setup-failure cleanup), test_logo_mark.py + test_commands_editor.py (they scan `after info` /
  drive `drain()`). MEASURED green at d94b8de this pass: test_lock + test_window_responsiveness
  = 24 passed in 31.28 s; test_logo_mark + test_commands_editor = 38 passed in 96.77 s.

ALTERNATIVES CONSIDERED
- Move only the re-arm into `finally` (no `except`): the chain survives but the exception is still
  lost in the windowed build, so the next incident again has an unknown cause; rejected (point 2 of
  EXPECTED makes the log part of the fix).
- Catch per queue item only: the reported failure class (`_render`, `_render_level`) is OUTSIDE the
  loop, so the chain would still die; rejected.
- Put the show helpers in `quit_request.py` to reuse `_kernel32` and avoid a conftest edit: the
  module must still be auto-reset (quit's is manual) and the guard still compares only the quit
  name, so a conftest change is unavoidable; a separate module keeps the two contracts readable.

RISK / BLAST RADIUS
- Every window behaviour passes through drain: exactly one `after(100)` per pass, no swallowed exit,
  `_shutdown`'s `_running`/`_exit_requested`/`_teardown_done` contract unchanged. Covered by
  test_window_responsiveness and test_window/test_commands_editor.
- After the fix a drain failure no longer reaches Tk's reporter: only the log carries it, so the
  256 KB cap + de-dup are load-bearing (a 10 Hz failing render must not fill the disk).
- `error_log.install()` with no path resolves `settings.default_path`, which tests/conftest.py
  `no_real_appdata` (:40-47) turns into an AssertionError -> install must catch and disable; the
  new tests pass an explicit tmp path.
- A new named kernel object: only signalled through `name_for(quit_event_name)`, and the root guard
  refuses `EVENT_NAME`; the canary pins that. `request_show` closes every handle it opens (L46).
- The show watcher must be a daemon, stopped and joined in `app.py`'s `finally` before
  `quit_request.close` (a stray 100 ms wait would delay shutdown; test_quit.py:161-167 checks the
  watcher list).
- Must NOT change: 100 ms cadence / one re-arm per drain; the single exit path (tray Exit and
  `--quit` only queue "exit"); `--self-test`/`--quit` above the lock; settings.py and the settings
  file; listener/controller/tray/updater behaviour.

QUESTION FOR ARCHITECT
Gate 1 rejected the item's TEST-CMD, but item.md still carries the pre-REJECT text (MEASURED at this
spawn) and no role may write `.forge/**`. Will the Architect apply the two item.md lines in the last
PLAN bullet now (the rectified TEST-CMD + `conftest.py` in SCOPE) before the builder runs — otherwise
the runner's rerun stays narrow and a second Gate 1 REJECT escalates a correct investigation.

## LESSONS PROPOSED
- [runner] A Gate 1 REJECT whose only fix is an item.md edit has no owner: src/machine.ts:1128
  re-dispatches the investigator automatically, roles are read-only, and the ledger forbids `.forge/**`
  — MEASURED: item.md still held the pre-REJECT TEST-CMD at spawn 03, so the same REJECT was set to
  repeat and escalate. The reject path needs an Architect stop (or ASK_USER) before the re-spawn.
- Tk silently ends a raising `after` chain: it only calls `report_callback_exception` (measured
  `[('RuntimeError', 'after-callback failure', True)]`) and a `--windowed` build has both streams
  None, where `traceback.print_exc()` writes nothing and does not raise. Pin a periodic chain by
  counting the armed `after` jobs, never by "the loop looks fine".
```
</｜DSML｜ parameter>
</｜DSML｜ invoke>
</｜DSML｜ calls>

## Investigator packet 2

```
ITEM / TIER
v3-30-window-loop-resilience / Tier 1 (code, risk high, gate-effort high)

SYMPTOM            reproduced (mechanism, not the 3-day run): a script in the OS temp dir
                   (/tmp/vcf-repro/repro3.py, repo untouched — `git status --porcelain` + HEAD d94b8de
                   identical before/after) drove the REAL StatusWindow on a real CTk root:
                     A healthy pass re-arms: 1 drain job(s)
                     raising pass: simulated _render failure
                     B after the RAISING pass: 0 drain job(s); _running = True
                     C queued, unhandled: ['exit', 'open'] | exit_requested = False
                   (repro_drain.py shows the same after a raise: `drain jobs: []`, queue still holds
                   ['exit','open']). The 3-day installed instance itself was NOT touched (read-only role).
                   A `--quit` against a live, undrained event object returns 1 after 1.00 s
                   (quit_request.request_quit, timeout=1.0, unique test name) = "ignored"; it returns 0
                   only after the owner closes the handle — exactly the observed "--quit ignored, process
                   alive after 8 s" (wait loop is 10 s, quit_request.py:109-131).
                   Missing log: no `report_callback_exception`/`excepthook`/error-file anywhere
                   (grep: only controller.py:206 `_sound_error_logged`). `--windowed` at build_exe.py:118,
                   and measured: with sys.stdout=sys.stderr=None `traceback.print_exc()` writes nowhere
                   and does not raise → the original exception is unrecoverable for the same reason.

ROOT CAUSE         MEASURED. `StatusWindow.drain()` (window.py:766-824) is the only consumer of
                   `self.requests` (window.py:778 is the only get; the only producers are request()
                   :750, on_state_changed() :754, and worker threads :3694, :3893, :5122, :5130).
                   The 100 ms re-arm is the LAST statement of a pass that did not raise:
                     window.py:819-822   if self._exit_requested: self._shutdown()
                                         elif self._running: self.root.after(self.drain_ms, self.drain)
                     window.py:823-824   finally: self._draining = False
                   There is no `except`, so one raise anywhere in the pass (the queue loop, `_render`,
                   `show`, `_finish_apply/_finish_refresh/_finish_settings_transfer`, `_render_level`,
                   `_render_age`) unwinds out of drain; Tk catches it in `CallWrapper.__call__` →
                   `report_callback_exception` → `print(..., file=sys.stderr)` + `traceback.print_exception`
                   (tkinter/__init__.py, measured source), which in the windowed exe writes nowhere.
                   Result: `_running` True, `_draining` False, the after-chain gone (0 jobs, measured) —
                   mainloop stays idle forever, so tray "open", refresh, worker results, `--quit`'s
                   "exit" all queue and are never handled. Matches the Architect's `py-spy dump`
                   (MainThread idle in mainloop, nothing stuck).
                   Secondary, MEASURED by reading app.py:66-69: the lock is taken before any window
                   exists and a failed acquire only prints "Voice Commands: already running" + `return 0`
                   (pinned by tests/test_lock.py:66-79). A second start therefore never reaches the
                   running instance: nothing appears on screen.
                   Optional third cause I checked and cleared: nothing else re-arms drain — `start()`
                   (window.py:757-764) is the only other arming site.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `drain()` only (no new method, no cadence change): one `try/except Exception` around the
  whole pass (queue loop → `_render` → update poll → level/age polls) → `error_log.log_exception("drain")`;
  handle `_exit_requested` (`_shutdown()`) in its own guarded block, logging + best-effort `root.quit()`
  if it raises; then the ONE re-arm, moved out of the pass's try and guarded by
  `self._running and not self._exit_requested` (:819-822 keeps its place, `finally: _draining = False`
  unchanged). Items are already popped before handling (:778), so the raising item is never retried.
- New `error_log.py`: `default_path()` = `dirname(settings.default_path())` + `error.log` (so
  tests/conftest.py's autouse `no_real_appdata` keeps every `app.main()` test off the real file);
  `install(path=None, root=None)` resolves once into a module global (any failure → logging disabled),
  sets `threading.excepthook` and `root.report_callback_exception`; `record(...)`/`log_exception(where)`
  append `timestamp + where + traceback`, de-duplicate an unchanged traceback into a repeat count,
  truncate above ~256 KB, `makedirs(exist_ok=True)`, never raises, no-op until installed.
- New `show_request.py` (mirrors the measured quit_request.py:43-131 pattern): auto-reset
  `CreateEventW(None, False, False, name)` + `wait`/`close`/`request_show(name)` (SetEvent then
  CloseHandle, fire-and-forget, True/False); `EVENT_NAME = r"Local\VoiceCommands.Quit.Show"` and
  `name_for(quit_name) = quit_name + ".Show"` resolved in the body (L67), so every test-unique
  `quit_event_name` yields a test-unique show name and root conftest.py's production-quit guard covers
  the show event transitively — no edit to any conftest.py needed.
- app.py: create the show event next to the quit event (`quit_event_name`-derived name), start a
  `vcv-show-watch` daemon whose only act is `window.request("open")` on a signalled event (100 ms wait,
  cleared by `stop_watching`), stop + join it in the `finally` before `quit_request.close`; in the
  lock-failed branch call `show_request.request_show(name)` BEFORE printing "already running" and still
  `return 0`; `error_log.install(root=window.root)` after `StatusWindow(...)`. `--quit`/`--self-test`
  stay above the lock and untouched.
- Registration (L63): `self_test._check_imports` (:63-66), `tests/test_packaging.py` PRODUCT_MODULES
  (:19-24) and LOCAL_MODULES (:25-28) each gain `error_log` and `show_request`.
REGRESSION: file `tests/test_window_loop_resilience.py`; run `py -3 -m pytest -q tests/test_window_loop_resilience.py`
  - `test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG` — KIND B (real StatusWindow on
    `shared_root`, real controller/model; `_render` patched to raise; pending drain job cancelled first,
    then `after info` jobs whose script names `drain` counted — measured as `('1570909552896drain','timer')`).
    Pre-fix fails: 0 jobs != 1.
  - `test_later_requests_are_still_handled_after_a_raise_VC330B_REG` — B: after the raising pass, a
    queued "exit"/"open" is handled on the next drain (`_exit_requested`/`shown_from`) and the poisoned
    queue item was handled exactly once.
  - `test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG` — A (`error_log` via
    `app_helpers.tray_module`, tmp path): 200 × the same exception → one block; a different one → two
    blocks + a repeat count; size ≤ 256 KB after over-quota writes; an unwritable path does not raise.
  - `test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG` — B: real `app.main()` with
    a recording window/tray → `root.report_callback_exception` is replaced and one call writes a record;
    `threading.excepthook` likewise; no `%APPDATA%\VoiceCommands\error.log` appears.
  - `test_a_second_start_asks_the_running_window_to_show_VC330E_REG` — B: a real `InstanceLock` on a
    unique name is held, real `app.main(lock_name=…, quit_event_name=…)` returns 0 and the derived show
    event was signalled; with the real window/tray fakes the watcher queues exactly one "open" and
    `show()` ran on `MainThread` (`tk_violations == []`).
  All new modules are imported only through `tray_module`/`getattr`, never at module level (L18/RL10);
  pre-fix failures are plain assertions ("error_log.py is not built yet", 0 != 1, flags False).
  Must stay green: the item's TEST-CMD (tests/test_window.py, test_app.py, test_quit.py,
  test_self_test.py, test_packaging.py) plus tests/test_window_responsiveness.py (its
  `test_a_drain_inside_a_drain_keeps_exactly_one_100ms_rearm`, :889 — the one-re-arm pin),
  tests/test_lock.py (already-running message/exit 0), tests/test_logo_mark.py and
  tests/test_commands_editor.py (they scan `after info`).

ALTERNATIVES CONSIDERED
- Only move the re-arm into a `finally` (no `except`): chain survives, but the exception is still lost
  in the windowed build — the next incident would again have an unknown cause; rejected (the item's
  point 2 makes the log part of the fix).
- Catch per queue item only: the reported failure class (`_render`, `_render_level`) lives outside the
  loop, so the chain would still die; rejected.
- A file flag / named pipe / socket for "show" instead of a kernel event: more moving parts, no
  per-logon-session scoping, and quit_request.py's event pattern is audited and already test-shaped;
  rejected. (Windows Event Log for errors: new dependency + real system state; rejected.)

RISK / BLAST RADIUS
- Every window behaviour passes through drain: the wrapper must keep exactly one `after(100)` per pass
  and must not swallow exits. Covered by the responsiveness pin and test_window.py's drain-driven tests.
- After the change a `_render`/`_render_level` failure no longer reaches Tk's reporter: it is only in the
  log, so the bound + dedup are load-bearing (a 10 Hz failing render must not fill the disk).
- `error_log.install()` at startup resolves `settings.default_path`; under tests that call raises
  (tests/conftest.py `no_real_appdata`), so install must catch and disable — no real APPDATA write.
- A new named kernel object: it must be created/signalled only through names derived from the injected
  quit name (a real show name implies a real quit name, which root conftest.py already refuses).
- The show watcher must be a daemon, stopped and joined in `app.py`'s `finally` (test_quit.py:174 probes
  `vcv-quit-watch`; a stray wait would delay shutdown).
- Must NOT change: 100 ms cadence and one re-arm per drain; the single exit path (tray Exit and `--quit`
  both only queue "exit"); `_shutdown`'s `_running`/`_exit_requested`/`_teardown_done` contract;
  `--self-test`/`--quit` being above the lock; the settings file and `settings.py`.

QUESTION FOR ARCHITECT
A raising `on_exit` (`app.shutdown`) sets `window._running = False` first (window.py:5219-5220), so per
expected rule 1 no re-arm happens and the process would stay alive with no window and no timer (today,
and after a log-only fix). May the fix, in that one guarded block, log the failure and also issue a
best-effort `self.root.quit()` so `app.py`'s idempotent `finally` finishes the teardown — or is
logging alone the agreed contract for that edge?

## LESSONS PROPOSED
- A raising Tk `after` callback silently ends its chain: Tk catches it in `CallWrapper.__call__` →
  `report_callback_exception` → stderr, and a `--windowed` build has `sys.stdout/stderr = None`, where
  `traceback.print_exc()` writes nowhere and does not raise (measured). Pin a periodic chain by counting
  the armed `after` jobs (`after info <id>` scripts), never by "the loop looks fine".
- The 100 ms re-arm of `drain()` sits inside the `try` (window.py:821-822), so any raise in a pass kills
  the ONLY consumer of `requests` while `_running` stays True: every later request queues forever.
```

## Gate 1 decision (Architect)

APPROVE — revised plan, show-event guard, and rectified `TEST-CMD` match `item.md` and cover the full failure mode cleanly.

Notes for the builder and auditor:
- **`window.py` `drain()`**: Keep the guarded `_shutdown()` block with best-effort guarded `self.root.quit()` so a raising `on_exit` still lets `app.py`'s idempotent `finally` complete teardown rather than stranding a timerless `mainloop()`. Keep the single re-arm (`if not self._exit_requested and self._running: self.root.after(self.drain_ms, self.drain)`) outside the pass's `try/except`, and keep `finally: self._draining = False` unchanged.
- **`error_log.py`**:
  - Resolve `settings.default_path()` at call time inside `default_path()` (`import settings`, never `from settings import default_path`, L67) so `tests/conftest.py`'s `no_real_appdata` intercepts it; `install(path=None, root=None)` catches `Exception` (including `AssertionError` under pytest) and disables file writing without raising.
  - Guard against double `install()` overwriting the saved original `threading.excepthook` / `root.report_callback_exception`. In `reset(root=None)`, restore `threading.excepthook`, restore/remove `root.report_callback_exception` cleanly (avoid leaving an extra bound-method cycle if it was not originally in `root.__dict__`), and clear dedup state so tests stay isolated.
  - Keep all file I/O and dedup state under one `threading.Lock`, never assume `sys.stderr`/`sys.stdout` are non-`None`, and bound the file (truncate to the last ~64 KB after any append pushing it over 256 KB, keeping UTF-8 / line boundaries clean).
- **`show_request.py` & root `conftest.py`**:
  - Resolve `EVENT_NAME` in function bodies (L67). In `request_show()`, close every opened handle in `finally` (L46), return `False` on `ERROR_FILE_NOT_FOUND` / `OSError`, and never swallow `AssertionError` so the root `conftest.py` guard always fails tests loudly.
  - Root `conftest.py`: keep the `try: import show_request except ImportError:` guard so fail-before loads cleanly, and include a canary in `VC330F_REG` covering `create()`, `_open()`, and `request_show()` on `show_request.EVENT_NAME`.
- **`app.py`**:
  - Initialize `show_event = None` and `show_watcher = None` before `try:`, create `show_event` inside `try:`, and install `error_log` right after `StatusWindow(...)`.
  - In `finally:`, stop and join both watchers (`vcv-quit-watch` and `vcv-show-watch`), call `error_log.reset(window.root if window is not None else None)` before `window.close()`, close `show_event`, release `lock`, and close `quit_event` LAST (L39).
- **Tests (`tests/test_window_loop_resilience.py`)**:
  - In `VC330B_REG`, also pin that a raising queue item (e.g. `show()` raising once on `"open"`) is popped and not retried forever while a later `"open"`/`"exit"` is still handled.
  - In `VC330D_REG` / `VC330E_REG`, override `show()` in the recording window so no window is mapped onto the user's screen (L27), use the CTk `_window_exists` barrier before triggering exit (as in `tests/test_app.py`), and verify hooks are restored after `app.main()` returns.
  - Cite official library/Win32 doc URLs or installed-package paths for every new external API call (`CreateEventW`, `OpenEventW`, `SetEvent`, `WaitForSingleObject`, `CloseHandle`, `threading.excepthook`, `tkinter.Misc.report_callback_exception`, `traceback.format_exception`). Do not edit `CLAUDE.md` or `.forge/**` (put any doc updates under `DOCS FOR ARCHITECT`).

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Q1 — does it fix the item?

**Root cause (verified at file:line, not from the message).** `self.requests` still has exactly one consumer: `get_nowait` only at `window.py:786` (writers at 751, 755, 3716, 3915, 5144, 5152). The re-arm moved out of the guarded pass: `window.py:836-844` — one `after(self.drain_ms, self.drain)`, `elif self._running`, reached after `except Exception: error_log.log_exception("drain")` (821-823). The `_draining` guard (774-780, `finally: 841-842`) and the 100 ms cadence are unchanged. `_shutdown()` is guarded with a best-effort `root.quit()` fallback (826-840) so a raising `on_exit` cannot strand a timerless `mainloop`. **PASS for EXPECTED 1/2's mechanics.**

**EXPECTED 3 is only half built — FAIL.** `app.py:109-120` `watch_show()` does `window.request("open"); return`: the watcher answers the **first** second start and then exits; every later second start signals an auto-reset event nobody waits on, so the window stays hidden and the user sees nothing again — the reported symptom, recurring after one use. Reproduced with a console probe (all names test-unique, `AppController`/`StatusWindow`/`TrayIcon` faked, no Tk mapping, `error_log_path` in temp):

```
poke1 -> True    poke2 -> True
vcv-show-watch threads still alive: []
requests the window received: ['open']        (a second poke never arrives)
```

`watch_quit` may return after one signal; `watch_show` may not (the user hides the window with the X, then starts the exe again — that is the normal loop).

**Tests I ran** (repo tree untouched: `git status` outside `.forge` = 0 entries; no worktree created by me):
- `py -3 -m pytest -q <TEST-CMD>` → **99 passed, 1 skipped** (pre-existing `skipif not BUILD_RUN`, `tests/test_self_test.py:126`), 269.5 s.
- `py -3 -m pytest -q tests/test_window_loop_resilience.py` → **6 passed**, 9.6 s.
- Read `07-failbefore.result.md`: VC330A fails pre-fix on `assert raised == []` driving the real `StatusWindow.drain()` with the real timer — it fails for THIS defect, is not tautological, and would catch a re-introduction. NEW-TESTS-CMD covers the only copied file that holds tests; VC330B/C/D/E/F before-modes all fit their purpose (module-not-built / missing kwarg / missing module).

**Test-quality note.** The drain→log wiring is **unpinned**: ran VC330A+VC330B with `window.error_log.log_exception` replaced by a counting no-op (temp `-p` plugin) → `2 passed`. Deleting `error_log.log_exception("drain")` (window.py:822) keeps both green, and in a test tree `_path` is `None` anyway, so nothing would have been written. EXPECTED 1 explicitly requires "the raising pass is logged"; only `error_log` in isolation (VC330C) is pinned. Also: VC330D's `_shutdown`-raises fallback (826-840) is untested. Gate-1's `_window_exists` barrier note was not followed (VC330D/E use `threading.Timer(0.2, on_exit)`); 6 plain repeats + 1 run with `updater.sweep_leftovers` delayed 0.6 s all passed, so the hazard is unproven — minor.

## Q2 — what it introduces

**major**
1. One-shot show watcher (`app.py:117-120`) → repeated second starts are silent no-ops (probe above); EXPECTED 3 says a second start shows the window, with no "once" qualifier.
2. Drain error logging unpinned (see above): the incident's cause would be lost again if that one line regressed.
3. `VC330F_REG` violates this repo's own canary rule (`tests/test_quit.py:176-179`, "it never signals anything"): `request_show(show_request.EVENT_NAME)` **SetEvent's the user's live show event** if the autouse guard regresses — their window pops onto the desktop — before the assertion fails. It is also redundant: `request_show` calls `_open` (which catches only `OSError`), already covered by the `_open` case. Fix: drop the `request_show(EVENT_NAME)` case; keep create/`_open`/derived-name.

**minor**
4. `error_log._write` flushes `_repeats` only when a *different* traceback arrives (`error_log.py:_write`): the tally of the last, usually longest, repeat series is never written (lost on kill). Dedup is allowed by the item, so minor.
5. If `_shutdown()` raises **and** `root.quit()` also raises (`window.py:829-840`) the re-arm is skipped and the timerless mainloop returns; unpinned by any test.
6. Same re-arm-at-end-of-pass shape remains in `check_model` (`window.py:3769`) and the `anim_tick` chain — outside this item's scope, informational only.

**No scope creep:** 8 files, all in SCOPE (app/conftest/error_log/self_test/show_request/test_packaging/new test/window); no deps, no protected paths, `.forge` untouched by the commits; existing tests changed only by the L63 registration.

## LESSONS PROPOSED
- A watcher that answers a repeated user action must not `return` after the first signal (a second start after the user hid the window again is a silent no-op) — pin two pokes (evidence: 2 pokes → 1 "open", watcher thread gone).
- A canary for a guard around a REAL kernel event must never signal it: `request_show(EVENT_NAME)` pops the user's window when the guard regresses (contrast `tests/test_quit.py:176-179`).
- Pin the LOGGING wiring, not just the log module: a no-op `window.error_log.log_exception` still passes VC330A/B.

VERDICT: REJECT: repeated second starts are silently ignored after the first (app.py:117-120 one-shot watcher); drain's error-log wiring has no test (VC330A/B pass with it no-opped); VC330F signals the live show event if its guard regresses.

Reason: audit REJECT: major — the running instance honours only the first second-start show signal (app.py:113-116 `return`), later starts are silent no-ops and untested.