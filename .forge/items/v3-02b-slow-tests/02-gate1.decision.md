I read the gate request, the item, the ledger entries for I19/I26/I30, and the two tests the plan changes (`tests/test_window_responsiveness.py:177-201`, `tests/test_controller.py:268-298`).

**Assessment:**
- The plan stays inside the scope: only `tests/**` changes, no product code changes, and no test is removed or loses an assertion. The 10-cycle stress test does not change.
- The `JOIN_TIMEOUT` patch is sound. Each stuck run waits on an Event that the test holds, so the stop is refused at any budget. The investigator measured that all 4 tests still pass, about 8.3 s faster in total.
- The CONSTRUCT test change keeps both themes and both root paths, so each value is still checked once. The theme and root-path checks do not depend on each other, so this is acceptable. The `V3_01_CONSTRUCT_REG` mutation must still fail on both root paths.
- The investigator's question: take the test-only saving and do not re-scope. Removing `gc.collect()` from `_clear` or sharing one window across tests changes product code or redesigns fixtures. A TEST-ONLY tier-1 item must not do that. v3-03-window-polish also changes `window.py` next.

APPROVE — test-only plan as written (plan steps 1–4); no re-scope.

Notes for the builder:
- Put the real `JOIN_TIMEOUT` back before each test's cleanup runs (`release.set()` / `controller.exit()` / the final thread-count asserts). Use `monkeypatch.undo()` or set it back explicitly. The short budget applies only to the refused-stop steps, so a cleanup join on a loaded machine cannot flake.
- CONSTRUCT test: show the `V3_01_CONSTRUCT_REG` mutation (window mapped at `iconbitmap`) failing on BOTH root paths, `own_root=True` and `own_root=False`. Print "mutation applied" and revert.
- Measure "before" and "after" for the full suite the same way (serial, `-p no:cacheprovider`). The investigator's 274 s does not match the item's ~180-200 s. Report both numbers and do not compare across different conditions.
- Lessons 1-3 are accepted for the Architect to record. The ~60 ms `gc.collect()` per editor rebuild and the 111 window builds are a backlog candidate for a later item with product scope, not for this item.

Recommendation: Approve as written; record the `gc.collect()` / window-build cost as a backlog item after v3-03.
