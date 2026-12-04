Neither audit leaves anything blocking, so I approve. I found no gate rules in `CLAUDE.md`; it holds only the handoff and work-style notes, so I used my own judgment. The `E:/forge-runner/skill/SKILL.md` read was denied.

- **Defect:** `_note_end` did not notify the tray, so the icon stayed green after the listener ended. Both audits confirm the fix at `controller.py:222-226`. With the fix removed, both new tests failed in every run (0/80 and 0/40; 5/5).
- **Tests:** The runner rerun of `py -3 -m pytest -q` passed. The full suite passed 83/83 on 12 separate runs.
- **Gate notes:** An earlier error state survives the end of a run. Paused mode starts the tray with no listener. Both are now tested.
- **Scope:** The fix changes only `controller.py` and 3 test files. No protected path changed, no dependency was added, and the recognition logic did not change.

APPROVE — both auditors ACCEPT, full suite green; carry the follow-ups below into v0-05.

Follow-ups (not blockers):
1. `stop_listener` (`controller.py:150-178`) changes state but does not call `_notify()`, and the comment at `:255-259` says it does. No shipped path hits this today. The v0-05 item must add `_notify()` after `_toggle_lock` is released, plus a `_StuckListener` test, or correct the comment.
2. `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip` is flaky (2 failures in 43 subset runs) and already failed before this item. Fix it with `wait_until(lambda: controller.command_count == 1)` in the next item. A flaky test makes later fail-before checks unreliable.
3. The fail-before selector `-k ITEM04` ran 1 of the 3 new tests. In later items, the selector must cover every test the diff adds.
4. The user's console listener was started before this item, so it does not hold the single-instance lock. Restart it after install, or the tray app and the old listener can both press Alt+C and make double clips.
5. This is the 5th accepted item, so a spot check is now due according to the ledger.

Recommendation: Record the approval. Run the spot check before v0-05, and put follow-ups 1 and 2 into the v0-05 item.
