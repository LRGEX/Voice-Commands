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


## Item

ITEM: v3-00 Test hygiene — a leaner, faster suite that still catches every bug it catches today; machine-independent timing budgets
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-06 I19 ("an ever growing set of tests is not the way to go"; a prune run is a full gated item) + I22 ("v3.0 for now")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The suite only grows: 6 → 287 tests over 23 items (ledger Metrics); 23 test files, ~8,700 test lines vs ~6,300 product
lines; one local run 277 s, run ~5x per item. Timing budgets fail on other machines: the release CI measured
`tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk` at 1.06 ms > 1 ms (run 47584971845;
deselected in `.github/workflows/release.yml` only), and `tests/test_mic_picker.py`'s Refresh-click 100 ms budget failed
4/5 runs on a loaded PC (v2-06 11-auditor). Other wall-clock asserts: `tests/test_commands_editor.py:553` (< 0.1 s),
`tests/test_window.py:604` (< 0.2 s) — the investigator lists every one.

WANTED:
1. MEASURE first (investigator): `py -3 -m pytest -q --durations=40` and per-file wall time; the slowest tests and
   fixtures; duplicate tests (same behaviour pinned in several files, copy-paste variants that differ only in data);
   every wall-clock budget assert. Report the numbers, not estimates.
2. FOLD duplicates into parametrized tests or shared fixtures (e.g. one real-model listener fixture reused per module
   instead of a model load per test, if the investigator measures that as a cost).
3. REMOVE a test only with PROOF: for each removed test, a mutation of product code that the removed test caught must
   still fail at least one remaining test — print "mutation applied", the mutation, and the remaining failing test
   name. Never remove a test whose name contains `REG` without that proof. List every removed test with its proof in
   the result.
4. Timing budgets: keep the INTENT (the Tk thread never waits on I/O or the model; level work stays cheap) but make the
   asserts machine-independent: e.g. prove "does not wait" with an event/barrier a worker holds (the Tk call returns
   while the worker is still blocked) instead of a wall-clock bound, or compare against a calibration measured in the
   same run. Any remaining wall-clock bound needs a margin justified by a measurement on this PC AND a slower one (say
   how you emulated slower: e.g. CPU load in parallel).
5. Do NOT change product code (TEST-ONLY). Do NOT weaken a REGRESSION test's failure mode.
6. Targets (report before/after): suite wall time (3 runs each, median), test count, test lines. Goal: wall time down
   by >= 25 % with no lost bug coverage; say honestly if the goal is not reachable and why.

SCOPE: `tests/**` only (conftest, helpers, fixtures included). Not `.github/**` (the Architect removes the deselect).

TESTS / PROOF:
- Every removed or folded test listed with its mutation proof (rule 3).
- Timing: each rewritten budget test fails for the right reason on a mutation that makes the product wait (e.g. a
  `time.sleep(0.5)` inserted in the worker path runs on the Tk thread) — show it.
- Flake check: the full suite 3x green; the rewritten timing tests 20x green with a CPU hog running in parallel
  (e.g. `py -3 -c "while True: pass"` x cores-1), the hog always stopped afterwards.
- REGRESSION (TEST-ONLY): the rewritten level-work test passes on a machine where the old 1 ms bound fails — emulate
  with the CPU hog; the OLD test must fail under the same hog (show both).

OUT OF SCOPE: product code, `.github/**`, `CLAUDE.md`, `.forge/**`, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; never open the real mic, send real keys, play real sound, show a window, or
touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is running
and holds the mutex — never start app.py or the exe in normal mode; never mutation-test a guard that protects the
real system against the real system (L42); a mutation prints that it applied (L48) and is always reverted; run pytest
with `-rf` and report any failing test BY NAME.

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
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)
  A silent cue is not an error: `PlaySound(SND_MEMORY)` returns OK for a 30 ms cue nobody hears. Gate cues on
  measurables (>= 120 ms, RMS vs a known-heard tone, raised-cosine edges) and confirm by ear. (v2-07)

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

I have all the measurements. Final gate packet:

```
ITEM / TIER
v3-00 Test hygiene (fold/measure, machine-independent budgets) / TIER 1

SYMPTOM            MEASURED (this PC, 32-core Win11, user's app running)
- `py -3 -m pytest -q -rf --durations=40` run1: 315.45 s, exit 1 — 1 FAILED
  (test_window.py::test_the_switch_click_returns_at_once_and_follows_the_state), 286 passed, 2 skipped.
  run2 `--durations=0`: 212.80 s, 287 passed, 2 skipped, exit 0. run3: 223.64 s, all green.
  (run1's 48 % excess is unproven cold file cache — HYPOTHESIS.)
- run2 duration split: call 156.0 s + setup 14.4 s + teardown 41.2 s = 211.6 s.
- Per-file wall time (23 processes, ms): editor 45938, window 24669, recorder 20905, mic_picker 20915,
  activity 20512, cards 18119, ui_shell 13726, settings_tab 11653, rest <9 k. Sum 246.5 s.
- 289 cases from 247 test functions; tests/*.py 9,119 lines vs root product .py 6,279 (1.45x).
- Slowest cases: ten_fast_saves 7.15 s, save_whose_stop_is_refused 6.56 s, missing_saved_name 4.15 s,
  switch_follows_a_refused_start 3.43 s; slowest setup: commands_recorder 10.7 s / 8 cases (1.34 s each).
- Load emulation (31 `py -3 -c "while True: pass"`, hogs stopped after): OLD level test FAILED
  (`max(timings) < 0.001`) and mic_picker refresh FAILED ("the Refresh click blocked the Tk thread 108 ms").

ROOT CAUSE         MEASURED
1. The suite's cost is real widgets + real listener runs, not duplicate tests.
   113 of 289 cases build a real CTk StatusWindow: 0.40 s build + 0.236 s discard
   (probe5.py: 24 windows) = ~70 s, 33 % of a warm suite. teardown 41.2 s sits in
   window 9.0 / mic 5.1 / editor 5.1 / activity 4.4 s; `gc.collect()` inside
   app_helpers.discard_window grows 20.7→33.6 ms as the heap reaches 70 k objects.
   The two join-budget tests carry 13.7 s of a 156 s call budget.
2. Timing asserts measure 0.5 ms of work against absolute bounds. listener.input_level
   on a real 16000-byte chunk: median 0.545 ms vs the 1 ms budget (1.8x headroom);
   the same chunk in KaldiRecognizer.AcceptWaveform costs 18.4 ms — i.e. the level
   work is 3.0 % of a recognizer chunk idle, 3.4 % under the 31-hog load. That is
   why CI's 1.06 ms failed and why a ratio is machine-independent.
3. No duplicate behaviours to prune. difflib over all 247 normalised bodies: 37
   pairs >= 0.55, all structural (same fixture/setup), each pinning a different
   rule (e.g. mic_picker 669/690/721/785/810: paused-stays-paused, draft survives,
   no-op pick, refresh-paused — distinct assertions). Duplicated CODE, not tests:
   write_settings in 10 files, the `windows` fixture body in 7, make_controller in 3.
4. The one real flake is the default timeout app_helpers.py:130 `wait_until(...,
   timeout=2.0)` (the 0.2 s assert on line 355 PASSED in that failing test); 2 s is
   too tight for a loaded PC. Other margins are fine: --quit 0.84 s vs 2.0 s,
   meter tick median 1.615 / worst 2.767 ms vs 10 / 50 ms.
Every wall-clock budget (15): test_activity.py:179,180; test_commands_editor.py:553;
test_listener.py:144; test_mic_picker.py:526,527,576; test_quit.py:61;
test_settings_tab.py:311; test_smooth_meter.py:418,419; test_sound.py:185;
test_window.py:355,509,604.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS fix in tests/** only (5 bullets)
1. Barrier rewrites (event/worker-held, no clock): editor:549-553 (SlowModel blocks until the test releases
   it; assert ensure_editor_ready returns while blocked), mic_picker:513-527 (block listener.reinitialize_audio
   on an event; assert click + drain return while blocked), window:351-355, window:602-604, settings_tab:307-311,
   sound:185. Each must still fail on a mutation that puts the work on the Tk thread (e.g. join the model
   thread inline / call _refresh_worker() directly / call the player inline) — show one per test.
2. Level work -> same-run ratio: median(input_level) < 10 % of median(AcceptWaveform on the same chunk)
   (measured 3.0 % idle, 3.4 % under hogs) + a loose absolute sanity bound max < 50 ms.
   REGRESSION: test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk,
   tests/test_activity.py; run `py -3 -m pytest -q tests/test_activity.py::test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk`.
   Proof: OLD test fails under the hog (measured), new one passes under the same hog; the Architect can then
   drop .github/workflows/release.yml's --deselect.
3. Keep with the measured margin in the docstring: listener.py:144 (<2 s vs a 10 s source), quit.py:61 (0.84 s),
   mic_picker.py:576; smooth_meter.py:419 -> p90 instead of worst. Raise wait_until default 2.0 -> 5.0 s (flake 4).
4. Wall time: ten_fast_saves 10 -> 3 cycles (probe: 10 cycles 4.2 s, 3 ~1.4 s); move write_settings/windows/
   make_window into app_helpers (lines only, no wall-time claim).
5. Suites that must stay green: all 23 modules, full `py -3 -m pytest -q` 3x + each rewritten test 20x under the
   hog; 0 test cases removed -> rule 3 needs no mutation proof; every `*_REG` keeps its failure mode.
Honest target: ~10-15 % wall time from this plan. -25 % is NOT reachable inside tests/** (33 % of the suite is
real-window construction, no duplicate behaviours); see QUESTION.

ALTERNATIVES CONSIDERED
- pytest-xdist (-n 8 over 23 module processes, 32 cores; expect ~35-45 s): out of scope — TEST-CMD is
  `py -3 -m pytest -q`, xdist is not installed, and installing + requirements-dev.txt is outside tests/**.
- One module-scoped window shared by the ~40 read-only cases (~26 s): rejected as the primary path, it
  re-creates the L47/L50 state-bleed risk for 12 %; a candidate only if 25 % is mandated.
- Folding the mic_picker pick/refresh family into one parametrized test: rejected — each case pins a distinct
  product rule, a fold hides which rule broke.

RISK / BLAST RADIUS
- A barrier rewrite needs its positive control (the operation completes after the release), else a product that
  does nothing passes. Never weaken a REG's failure mode. Do not touch conftest's guards (L42/L46), the real Run
  key, the mic, the session `model` fixture, the single-instance rule. wait_until 5 s only lengthens a failure.
- What must NOT change: 289 cases' coverage, the real-library rule, the no-real-I/O guards.

QUESTION FOR ARCHITECT
Accept an honest ~10-15 % (budgets machine-independent, no coverage lost), or authorise pytest-xdist
(install + requirements-dev.txt, outside tests/**) for a measured ~4-5x wall-time cut?

## LESSONS PROPOSED
- A test timing budget must be a RATIO to work measured in the same run: input_level is 0.545 ms vs the 1 ms bound
  (1.8x, fails at 1.06 ms on CI) but 3.0 % of AcceptWaveform on the same chunk (3.4 % under 31 CPU hogs).
- The suite's wall time is real widgets: 113/289 cases build a StatusWindow (0.40 s build + 0.24 s discard = 33 %).
  Prune code duplication (write_settings x10, windows fixture x7), not test cases — there are no duplicate behaviours.
- `wait_until`'s 2.0 s default is the suite's flake source on a loaded PC (run1: the switch test's 0.2 s assert passed,
  the 2 s wait failed); the default is a failure-path cost only, raise it to 5 s.
```

## Gate 1 decision (Architect)

APPROVE — accept the honest ~10-15 % wall-time cut inside `tests/**`; no pytest-xdist in this item.

1. **xdist:** keep it out of this item. Roles never install software, and the item is `tests/**` only. The Architect logs xdist in the backlog as a separate decision.
2. **Missing budgets:** handle `test_window.py:509` and `test_smooth_meter.py:418` too. Keep each bound and write its measured margin in the docstring, idle and under the CPU hog.
3. **`smooth_meter:419`:** keep the worst-case bound. Change it to p90 only if 20 hog runs show that the worst case flakes. Report those numbers.
4. **`ten_fast_saves`:** before you cut it from 10 to 3 cycles, show a mutation proof. Use the mutation that lets a second click queue another apply, or that starts a second listener. It must fail with 3 cycles in 10 of 10 tries. If it does not, keep 10 cycles.
5. **Barrier rewrites:** add a positive control to each test: the work finishes after the release. Run one Tk-thread mutation per test. Print "mutation applied" and the mutation, then revert. At the end, `git diff -- . ':!tests'` must be empty.
6. **Wall-clock bounds you keep** (`listener:144`, `quit:61`, `mic_picker:576`, `window:509`, `smooth_meter:418`): measure each margin idle and under the hog. Write both numbers in the docstring.
7. **Level ratio test:** print both medians and the ratio. Show that the old test fails under the hog and the new test passes under the same hog. Give the new test id under DOCS FOR ARCHITECT, so the Architect can remove the `--deselect` in `release.yml`.
8. **Helper move** (`write_settings`, the `windows` fixture, `make_window` into `app_helpers`): change no behaviour. The case count stays 289, and no test is removed.
9. **Report:** give the before and after suite wall time (median of 3 runs), the test count and the test lines. Run each rewritten test 20 times under the hog, and stop the hog afterwards. Run pytest with `-rf` and name any failed test.

Recommendation: let the builder start now with these 9 notes. Consider pytest-xdist later as its own Architect item.