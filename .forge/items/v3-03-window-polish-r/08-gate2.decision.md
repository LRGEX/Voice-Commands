I checked the gate request, both audits, the builder result, and the two Gate 1 decisions. Gate 1 condition 1 holds: `widgets.py:171-192` builds the chip with CTk's `CTkCanvas` and `DrawEngine`.

APPROVE — all three fixes are proven by fail-before, both audits ACCEPT, and the runner rerun passes (`pytest -q`, exit 0, 261 s); two report gaps are carried to the Architect.

- The observer check fails on the old code (100 observers) and passes after the fix (0). The Tk-window count goes from 264 before to 100 after, so the `< 120` check fails before the fix. This meets the Gate 1 re-run recommendation.
- The knob test and the scroll test also fail on the old code, at the actual defects (`-2 >= 1` and a 0 px move against 482 px).
- The product code is byte-identical to the record commit `e567dfe`. The diff touches only `window.py`, `widgets.py` and `tests/`. Nothing in the out-of-scope or forbidden paths changed.
- `build_exe.py` and the exe `--self-test` give `RESULT: ok`. The full suite gives 310 passed, 2 skipped, and no failures.
- Gap 1: condition 9 (the open-time number) is not reported. The risk is low, because the rows now have fewer widgets and are built only when history exists. The Architect measures the open time at v3.CP before the install.
- Gap 2: condition 5 (drag positions before and after) is not pasted. Auditor 1 measured it: the rows lag 0 px against 482 px before the fix and move the full 482 px after it.
- Theme switch: the improvement is about 60 ms, but the remaining delay (~110–140 ms with no rows) is CTk's own repaint, so the 150 ms target is borderline. Report this to the user at v3.CP. Do not open a follow-up item unless the user still finds the switch slow.
- Follow-up candidates (test-only, low priority):
  - Pin the appearance-callback unregister.
  - Read `progress_parts` for the ON-state knob contrast.
  - Remove the dead `widgets.chip()`.
- Add the auditors' lessons to the ledger: read the painted item under the knob, measure the empty-window time first, and use structural counts in a REGRESSION test.

Recommendation: merge v3-03-window-polish-r and measure the open time before the v3.CP install.
