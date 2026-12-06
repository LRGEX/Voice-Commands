I'm writing the gate decision. I read the request and the ledger, and checked three claims in `tests/`.

The root `CLAUDE.md` has no gate rules. I judged the plan against the item, the ledger standing rules and the code.

Checks:
- **`wait_until` default:** no test uses `not wait_until(...)`. Raising the default from 2 s to 5 s only makes a failing test slower. It does not slow passing runs.
- **Missing budgets:** the plan does not handle `test_window.py:509` (exit < 3 s) or `test_smooth_meter.py:418` (median < 10 ms).
- **`ten_fast_saves`:** this test guards against a race that leaves two listeners. Cutting it from 10 to 3 cycles can make it miss that race, so it needs proof.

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
