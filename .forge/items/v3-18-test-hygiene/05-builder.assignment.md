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

ITEM: v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08: "Let's do the test hygiene. Let's run it fast." (triggered by `test hygiene due: suite 468 s > 390 s` after v3-17).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. **Measure ONCE (keep budget tight — max ONE full `--durations=25` run per role):**
   - Run `py -3 -m pytest -q --durations=25` once to identify the top 15–20 slowest tests and setup/teardown hotspots (especially in test files added since `v3-02b`: `test_logo_mark.py`, `test_window_polish.py`, `test_window_switch_ring.py`, `test_app_filter.py`, `test_app_filter_ui.py`, `test_pause_hotkey.py`, `test_pause_hotkey_ui.py`, `test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_actions_core.py`, `test_actions_ui.py`, `test_hotkey_recorder_keys.py`, plus existing slow tests).
2. **Speed up the top slowest tests WITHOUT weakening any proof:**
   - Reuse session-scoped Tk roots (`app_helpers.tk_root()` / shared fixture) where tests unnecessarily spin up fresh `CTk()` roots or `AppController` model loads.
   - Replace fixed `time.sleep(...)` waits or slow poll intervals with Event barriers / faster `wait_until` polls where safe (L55).
   - Fold duplicate test cases into `@pytest.mark.parametrize` where the same setup is repeated unnecessarily.
   - Remove a test case ONLY with a mutation proof in a throwaway `git worktree` under OS temp (`git worktree add --detach <dir> HEAD`, removed via `git worktree remove --force <dir>` + `git worktree prune`, F117), printing the mutation and the remaining test that catches it. NEVER remove a `REGRESSION` test without that proof.
3. **Report before/after suite wall time** (serial `py -3 -m pytest -q`) and total test count + test lines changed.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## TEST-ONLY builder contract (R29)

This item has `TEST-ONLY: true`: the defect lives ONLY in a test (the product code is right), so there is
no fail-before route — the fail-before worktree copies your changed test files, so the fixed test passes
there too. Close with EXACTLY this line, as plain text (no code block):

REGRESSION: none (test-only fix)

Write NO `REGRESSION-CMD:` line. The runner replaces fail-before with a diff check: add or modify test
files only — no delete, no rename, no copy — every changed path must contain "test", and package.json /
bun.lock are not allowed.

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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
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

Measured everything I need. Final report:

```
ITEM / TIER
v3-18 Test hygiene — cutting suite wall time (Tier 1, TEST-ONLY, code)

SYMPTOM            MEASURED, reproduced: `py -3 -m pytest -q --durations=30 -rf`
                   → "483 passed, 2 skipped, 1 warning in 476.44s" (wall 480 s, exit 0).
                   Top-30 durations sum to only ~114 s of 476 s → no small hotspot set.
                   Per-file probes (same command per file) e.g. test_window 27 s/20 tests,
                   test_commands_editor 46 s/16, test_commands_cards 26 s/10, test_mic_picker
                   26 s/32; test_settings.py 46 tests in 0.99 s → the autouse guard fixtures
                   cost ~0.02 s/test and are NOT the problem.

ROOT CAUSE         MEASURED: the suite is dominated by PER-TEST app lifecycle, repeated 169×
                   (I counted 169 of 392 `def test_*` that build a StatusWindow; 483 cases = 392
                   functions + parametrization).
                   * StatusWindow build = 0.61–0.65 s/test (probe on the real class, 6 rounds:
                     build 0.947/0.860/0.638/0.614/0.614/0.653 s). cProfile of one build:
                     window.py:436 __init__ → window.py:816 _build 0.749 s, 12185 Tcl `call`s
                     0.604 s, i.e. CTk drawing inside product code, not fixture overhead.
                   * app_helpers.discard_window() = 0.108–0.381 s/test (gc.collect 10–35 ms).
                   * controller.exit() = 0.250–0.263 s EVERY time (probe, 6/6) — exactly
                     controller.py:41 `POLL_TIMEOUT = 0.25` idled out at controller.py:829-834
                     `self.events.get(timeout=POLL_TIMEOUT)` before `_done` is seen.
                     Putting ONE `{"type":"level"}` on controller.events first → 0.000 s (6/6);
                     `_dispatch`'s level branch (controller.py:884) neither notifies nor renders.
                   * 162 direct `.exit()` call sites; 18 modules each create their own CTk root
                     (15 session + 3 module-scoped recorder roots) = 14 redundant 0.30 s roots.
                   HYPOTHESIS (derived, components measured): 169 window tests × ~1.0 s lifecycle
                   = ~170 s ≈ 36 % of the suite; the rest is real Tk interaction per assertion.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS (all under tests/**, no product code)
                   1. tests/conftest.py: one session `shared_root` + delete the 15 per-module
                      `*_root` copies (test_commands_recorder / test_hotkey_recorder_keys /
                      test_pause_hotkey_recorder keep their own MODULE-mapped 1x1 root — L56/L27).
                      MEASURED saving ≈ 4 s + fewer Tcl interpreters (retry_tcl_init flake).
                   2. app_helpers.close_controller(controller): put one level event, then exit();
                      replace all 162 `.exit()` sites. MEASURED: 0.259 → 0.000 s per idle exit;
                      whole-file A/B on test_window 34.65 → 31.53 s, test_commands_cards
                      25.91 → 23.27 s → ≈ 20–25 s suite-wide.
                   3. Fold same-setup window tests so ONE window serves several assertions
                      (fixture/`windows(...)` hoisted), keeping every assertion verbatim; target
                      the big files: test_window(20), test_window_responsiveness(17),
                      test_commands_editor(16), test_mic_picker(15), test_activity(14),
                      test_logo_mark(13), test_settings_tab(10), test_commands_cards(10),
                      test_app_filter_ui(8), test_actions_ui(8), test_ui_shell(7),
                      test_pause_hotkey_recorder(7). Lowest-risk first target:
                      test_actions_ui's parametrized per-type save test (6.36 s) builds one
                      window per case. MEASURED saving ≈ 1.0 s per folded lifecycle ⇒ 169 → ~85
                      windows ≈ 85 s.
                   4. Never delete a REGRESSION case; any other deletion needs the F117
                      throwaway-worktree mutation proof (mutation + the test that still catches it).
                   5. Report before/after serial wall time, total case count and test lines changed.
                   Estimated result: 476 − (4 + 22 + 85) ≈ 365 s < 390 s (repeat runs of the same
                   file varied ±5 %, so keep ≥20 s margin).
                   REGRESSION: `test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root`
                   in NEW `tests/test_suite_hygiene.py`; asserts (a) only the 3 mapped-recorder
                   modules and tests/conftest.py create a Tk root (currently 18 do) and (b) zero
                   direct `.exit()` call sites remain in tests/** (currently 162). Both are
                   pre-existing observables, so the pre-fix run fails by assertion, not by a
                   missing attribute (L62/L18). Run: `py -3 -m pytest -q tests/test_suite_hygiene.py`.
                   Must stay green: full `py -3 -m pytest -q` (483 passed / 2 skipped before;
                   the count drops with folding — every fold must be listed in the result) and
                   the recorder modules specifically (mapped root, /KeyPress).

ALTERNATIVES CONSIDERED  (1) pytest-xdist — rejected: out of scope (dropped in I30) and Tk/global
                   state per worker. (2) Lower POLL_TIMEOUT / join budgets / reuse one window
                   built by product code — rejected: product files are out of scope. (3) Replace
                   window builds with data-level assertions — rejected: it is exactly the proof
                   (real CTk widgets) these tests exist for.

RISK / BLAST RADIUS  Folding can hide state carried between assertions — each folded assertion
                   must still pass in the new order and must not depend on a foreign test. The
                   level-event wake must only be sent right before exit() (it is a no-notify
                   event); tests that assert queue content after exit would see it. test_*_recorder
                   modules must keep their own mapped root and must not join the shared session
                   root (a mapped root breaks the withdrawn-root assumption, L27). Nothing in
                   product behaviour may change: `git diff --name-status -M` must show only
                   tests/** paths (A/M).

QUESTION FOR ARCHITECT   Folding 169 window tests to ~85 rewrites ~12 test files and drops the
                   collected case count from 483 to ~400 (every assertion kept, no test deleted).
                   Is that fold-in-place strategy acceptable for this item, or should the item
                   instead report the measured unit costs and let the user raise
                   `testHygiene.maxSuiteSec` (476 s is ~60 % product-side CTk drawing per test)?

## LESSONS PROPOSED
- A Tk/window test costs ~1.0 s of pure lifecycle even on a session-scoped root: StatusWindow
  build 0.62 s + discard 0.12 s + AppController.exit 0.26 s (measured, 6 rounds). Folding window
  tests is the only test-only lever; per-assertion Tk work is small.
- `AppController.exit()` always idles out controller.py:41 POLL_TIMEOUT (0.25 s) unless an event
  wakes `_dispatch`; one ignored `{"type":"level"}` first makes it 0.000 s (measured 6/6).
```

## Gate 1 decision (Architect)

APPROVE — proceed with the test-only speedup plan (shared session root + fast teardown helper + shared-window reuse/folding) with the guardrails below.

Notes for the builder:
1. **Answer to Question for Architect**: Yes — proceed with cutting suite wall time below 390 s rather than punting to a limit raise. Prefer **class- or module-scoped shared window fixtures** (keeping each `def test_*` as its own test case) wherever read-only or cleanly resettable window tests share the same setup. Where stateful reuse or parametrized folding onto one window is cleaner (e.g. `test_actions_ui`'s per-type save test), folding same-setup assertions onto one window is acceptable provided:
   - Every assertion is preserved verbatim (no assertion dropped or weakened).
   - **No `REGRESSION` test (`*_REG_*`) is deleted, renamed, or merged away**: every `REGRESSION` test keeps its own test function name (it may use a shared fixture if read-only, or its own window if stateful).
   - No test is deleted without the F117 throwaway-worktree mutation proof.
   - Every fold/shared-window change is listed in the result alongside before/after serial wall time (`py -3 -m pytest -q`), collected test count, and test lines changed.
2. **`TEST-ONLY: true` regression rule**: Keep `REGRESSION: none (test-only fix)` in the builder result per `item.md` (do not emit a fail-before `REGRESSION` line). If you add a static hygiene check in `tests/test_suite_hygiene.py`, guard only the session-root rule (only `tests/conftest.py` and the 3 mapped-recorder modules create a Tk root) — do **not** ban direct `.exit()` calls across `tests/**`.
3. **`app_helpers.close_controller(controller)` scope and race**:
   - Use `close_controller(controller)` only in test teardown/`finally` cleanup, **not** in tests whose subject under test is `AppController.exit()` itself (those must keep calling `controller.exit()` directly so production exit behavior stays covered).
   - Avoid the wake race on a listening controller: if `{"type": "level"}` is queued before `stop_listener()` finishes, `_dispatch` can consume it before `_done.set()` runs and still idle out `POLL_TIMEOUT`. Stop the listener first (or set `_done` / wake right before joining) inside `close_controller` only for teardown, and verify with a quick probe on both idle and listening controllers.
4. **Mapped-recorder isolation**: Keep `test_commands_recorder.py`, `test_hotkey_recorder_keys.py`, and `test_pause_hotkey_recorder.py` on their own module-scoped mapped 1x1 roots — never move them onto the withdrawn session `shared_root` (L27/L56).
5. **Scope and runtime budget**: Only `A`/`M` under `tests/**` (no product files, no whole-file deletion/rename/copy). Run targeted per-file pytest checks while editing and keep full-suite serial runs to the minimum needed so the role stays well inside the 1750 s limit.

## Correction required (audit/gate2 REJECT)

Latest audit verdict:
## Audit — v3-18 test hygiene (7f65dcd vs e4610c1)

### Q1 — Does it fix the item completely? **FAIL**
The mechanical changes are real and correct in what they do:
- `tests/app_helpers.py:285-295` `close_controller()`: my probe (10 idle controllers) reproduces `exit()` = 0.251/0.261/0.264 s and `close_controller` = 0.000/0.000/0.000 s → the 0.25 s `POLL_TIMEOUT` idle (`controller.py:41`, `_dispatch` `events.get(timeout=POLL_TIMEOUT)` at `controller.py:834`) is genuinely removed for the ~159 teardown sites (≈41 s max). A 100-iteration idle race probe found no outlier >50 ms (max 0.6 ms); a *listening* controller goes 0.855 s (`exit()`) → 0.676 s (`close_controller`, dominated by the listener join) — so no wake race observed.
- Session root: `tests/conftest.py:396` + 15 module fixtures alias it; my complementary check confirms `app_helpers.tk_root()`/`CTk()` remains only in the 3 mapped recorders (`test_commands_recorder.py:46`, `test_hotkey_recorder_keys.py:88`, `test_pause_hotkey_recorder.py:141`) plus conftest/app_helpers.

But the item's outcome is a wall-time cut below the 390 s limit (gate1: "proceed with cutting suite wall time below 390 s"), and that is not delivered. Builder skipped WANTED step 2's folding/shared-window reuse and WANTED 2's fixed-sleep replacement (`test_sound.py` still has `time.sleep(0.2/0.3)` at lines 102/120/138, plus the 5-10 s poll budgets).

### Test commands + results (my runs, HEAD 7f65dcd)
- `py -3 -m pytest -q -p no:cacheprovider tests/test_suite_hygiene.py` → 1 passed (0.51 s).
- `… tests/test_controller.py tests/test_pause_hotkey.py tests/test_actions_core.py tests/test_actions_ui.py` → 88 passed, 23.24 s.
- Paired A/B, same machine, my own throwaway worktree at e4610c1:
  - 5 files (window, activity, actions_ui, smooth_meter, logo_mark; 95 tests): before 107.66 s, after 125.08 s.
  - 2 files (window, activity; 46 tests): before 54.23 s, after 52.91 s.
  → the deltas are inside this PC's ±5-10 % noise; no robust multi-second suite saving beyond the 41 s teardown arithmetic.
- Full serial suite at HEAD (`py -3 -m pytest -q -rf --durations=25`, one full run): **484 passed, 2 skipped, 604 s**; top costs are unchanged (test_commands_editor 18.85 s, window_responsiveness 7.56 s, ui_shell 7.08 s, actions_ui 6.39 s — none addressed).
- Builder's own report: 621 s before/after comparison; even baseline 468 s − ~41 s teardown − ~17 root creations ≈ 420 s, still > 390 s.

### Test-quality note
No tests removed, renamed, folded or weakened; no mutation proofs were therefore required (none claimed). No fake touched. The new AST guard is not vacuous: pre-fix the 15 module fixtures called `app_helpers.tk_root()`, so it would have failed; its exclusion set is exactly the 3 mapped recorders (L27/L56). No product code, scope is `tests/**` only (30 files, +284/−198; `git diff --name-status` shows only A/M under `tests/`).

### Q2 — Findings
- **major** — Item goal unmet: suite is still ~604 s (my run; builder's own 621 s) against the 390 s limit, and the approved plan's remaining accelerations (folding, shared/read-only window reuse, sleep→barrier) were dropped. A re-run will immediately re-trigger `test hygiene due`.
- **minor** — `tests/test_pause_hotkey.py:177`: an in-test `controller.exit()` whose subject is exit-time unregistration was switched to `close_controller`; gate1 note 3 asked exit-subject tests keep the direct call. Assertions still pass, so no behaviour loss.
- **minor** — `close_controller` queues the wake *before* `exit()` internally calls `_stop_hotkey()` + `stop_listener()`, so a dispatcher scheduled in that window can still idle 0.25 s; not reproduced in 100 idle runs, but the docstring's "0.000 s" is best-case, not guaranteed.
- **minor** — fixed-sleep sites named by the item were left untouched (WANTED 2).
No protection/law violations (no real mic/keys/sound/registry touched), nothing outside `tests/**` changed.

## LESSONS PROPOSED
- The 0.25 s `exit()` idle is only ~41 s over the whole suite: a teardown micro-optimisation cannot close a 78 s overshoot alone; measure the projected total against `testHygiene.maxSuiteSec` before declaring a hygiene item done (v3-18: 604 s after the fix).
- `[runner]` Three leftover detached worktrees from earlier v3-18 roles remain (`%TEMP%\vcv-audit-before|after|wt`, commits cac11c0/00ad5d5); roles should remove their own worktree so the next role is not blocked or confused by stale trees.

VERDICT: REJECT: major — suite still 604 s (builder 621 s), above the 390 s limit; only ~41 s of teardown savings; the approved folding/shared-window/sleep work was skipped.

Reason: audit REJECT: major — suite still 604 s (builder 621 s), above the 390 s limit; only ~41 s of teardown savings; the approved folding/shared-window/sleep work was skipped.