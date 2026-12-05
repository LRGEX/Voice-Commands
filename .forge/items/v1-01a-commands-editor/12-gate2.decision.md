I could not find gate rules in the repo `CLAUDE.md`, so I applied the usual gate-2 checks. These are fix-the-item, tests, scope, and severity of findings.

- **Fix:** Both auditors ACCEPT. The Tk thread now blocks 0.3–0.56 ms, down from 501 ms, and the model is built once, not twice. Each auditor measured this on the real model.
- **Tests:** The full suite passes 124/124, and the runner's own rerun exits 0. The new tests failed 5/5 before the fix, each for the right defect, at 34e568f. The editor tests passed 3 runs in a row.
- **Scope:** Only `controller.py`, `window.py` and test files changed. No protected paths, no new dependencies, and no weaker tests.
- **Findings:** Every finding is minor. The most serious is a stale `editing_index` that raises an `IndexError` or edits the wrong row. It happens only after a failed apply, which needs a listener that refuses to stop. It does not block acceptance, but it must get a follow-up fix.

APPROVE — v1-01a accepted; the auditors' minor findings go to a follow-up item before v1.CP.
Follow-up items for the Architect:
1. Before Save writes, check `editing_index` against the current list again. Close the open form after any apply that shrinks the list (reproduced IndexError or wrong-row edit).
2. Fix the `controller.py:295-297` docstring: the first `ensure_editor_ready` takes 105–136 ms, not 1 ms. Also fix the `controller.py:20-23` lock-order comment.
3. Add a test that pins the production model sharing (`_make_listener` with `model=model`) and drives `app.main(start_listening=True)`.
4. Add tests for the slider range and step (0.50–1.00, 0.01) and for "Add/Edit opens no Toplevel".
5. Optional: run one `gc.collect()` per `drain` instead of one per `_clear`.
Proposed lessons to record: the Save target re-check, a pin with the load already in flight, the first-click cost in a fresh process, and the runner fail-before for fix rounds.

Recommendation: Accept the item now, then queue follow-up 1 as a small tier-1 item before v1-01b.
