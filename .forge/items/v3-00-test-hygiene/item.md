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
