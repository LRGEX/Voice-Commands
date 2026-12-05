I checked the gate request, the ledger, the Gate-1 decision and the builder results. Both adversarial audits returned ACCEPT and found no blocker or major defect. The runner rerun passed (101 tests). I spot-checked the two fixed call sites: `app.py:59` only puts an "open" request on the queue, and `window.py:234-238` sets the switch from the widget's real value.

APPROVE — both fixes verified by auditor mutation; minor findings go to follow-up, not this item.

Notes:
- **Scope:** No forbidden path changed. The `tests/conftest.py` Tcl retry is outside the Gate-1 file list. I accept it: it retries only the exact Tcl-init error, gives up after 5 tries, and fixes a measured 3-in-10 flake. No re-scope.
- **Manual check:** Done. Screenshots are in `%TEMP%`. Listening stayed OFF and no `app.py` process was left. Shown vs hidden RAM: +0.3 to +2.6 MB, well under the 40 MB target.
- **Follow-up 1:** The thread-rule test does not catch `window.root.after(...)` called from another thread. Before v1-01, extend the guard to cover `window.root`. v1-01 adds more cross-thread UI calls.
- **Follow-up 2:** Exit can take about 4 s in the worst case: a 2 s listener join plus a 2 s dispatcher join. The item says 3 s. Bring this to the user at v0.CP only if they see a slow exit.
- **Lessons to add to the ledger:**
  - A guard that wraps a window's methods misses direct `root` calls from other threads.
  - Every new test for the audited defect needs the `_REG` token in its name. Otherwise the runner's fail-before check skips it.
  - A mutation can make a test fail through an unrelated crash, not through the assertion that should catch it.
- **Architect docs:** Apply the builder's DOCS FOR ARCHITECT to CLAUDE.md. Add `customtkinter` to `requirements-dev.txt`, or add it in v0-06.
- **Risk outside this item:** Two old console listeners are running (PIDs 40412 and 51088). Two listeners press Alt+C twice and save two clips. Neither holds the single-instance lock. Ask the user to close one before v0.CP.

Recommendation: Merge v0-05, ask the user to stop one of the two console listeners, then start v0-06-startup.
