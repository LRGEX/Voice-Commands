Gate 2 ruling:

APPROVE — the item meets every Gate 1 note. The suite now has machine-independent timing budgets and kept all of its bug coverage. Wall time did not drop much.

Notes:
- **Checks:**
  - The audit verdict is ACCEPT. The runner reran the full suite at `00ad5d5` and it passed in 184 s.
  - The product diff is empty. The suite still has 289 test cases, and no REG test was touched.
- **Mutation proof:** each of the 7 rewritten timing tests failed on a mutation that makes the Tk thread or the dispatcher wait.
- **Level test under CPU load:** with 31 CPU hogs running, the old 1 ms bound failed at 1.154 ms. The new ratio test passed 20 of 20 runs, at about 7 % of a recognizer chunk.
- **Speed goal missed:** the item asked for at least 25 % less wall time. The builder measured −7 % (223.6 s → 208.0 s, median of 3 runs). The auditor measured about 0 % from single runs. The builder reported this openly:
  - About 33 % of the suite time is real `StatusWindow` construction.
  - The investigator found no duplicate tests.
  - Gate 1 kept pytest-xdist out of this item.
  - Gate 1 forbade removing tests.
  - The cut of `ten_fast_saves` from 10 to 3 cycles failed its mutation proof, so it stays at 10.

  Gate 1 also predicted a 10–15 % cut without a measured baseline. That premise was wrong.
- **Follow-ups for the Architect, not blocking:**
  1. Remove the `--deselect` from `.github/workflows/release.yml`. The new test id is `tests/test_activity.py::test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk`.
  2. Add the DOCS FOR ARCHITECT wording to `CLAUDE.md`. It covers what `tests/app_helpers.py` now owns and the level budget, which is now a ratio.
  3. Fix the stale "(design cap: 100 ms)" docstring at `tests/test_commands_editor.py:530`.
  4. Fix the possible race in the `returns_while_blocked` Timer: a call that returns just as the 10 s watchdog fires can fail. The auditor never saw it in 30+ runs.
  5. Add a backlog entry: pytest-xdist, or a shared `StatusWindow` fixture, is the only real way to cut wall time.
  6. Take the auditor's lesson: measure the wall-time baseline before Gate 1 approves a speed target.
  7. Record the result in the ledger Metrics.

Recommendation: approve now, then do follow-ups 1 and 2 before the next release tag.
