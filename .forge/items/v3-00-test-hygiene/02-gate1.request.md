# Gate 1 request — item v3-00-test-hygiene (2026-12-06T01:02:27.720Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-00-test-hygiene/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
