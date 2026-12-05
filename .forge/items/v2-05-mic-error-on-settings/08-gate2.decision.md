The diff matches both audits, and the runner's full-suite rerun passed (exit 0). I read `window.py:1921-1961` myself to confirm the fix.

APPROVE — v2-05 meets all five WANTED points: it decides by an explicit origin flag, the regression test fails before the fix, and it touches 3 files with no scope creep.
Note for the ledger: the `test_activity.py` perf test failed once under load and then passed on rerun and in the runner's full suite. Track it as a known flaky test.
Note for the CLAUDE.md change notes: when a save from the picker succeeds but the restart fails, `RESTART_MESSAGE` now shows in the Microphone card. The menu correctly shows the newly saved device.
Backlog: a failed theme or sound save still shows its error in `apply_message` on the Commands tab (Gate 1 note 5). Keep it as its own minor item.
Backlog (optional): add a test that pins the revert to a saved device NAME and its "(not connected)" label.

Recommendation: Merge v2-05 as is. Add the flaky perf test and the theme/sound error routing to the ledger backlog.
