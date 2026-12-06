I checked the fail-before log for the escalated item, `.forge/items/v3-03-window-polish/04-failbefore.result.md`, and it confirms what the investigator found:
- **Before run (old code):** the test failed at `assert observers == []`, as expected for the old code.
- **After run (record code e567dfe):** the observer assertion passed. The test failed only at `assert ratio <= 1.6` (2.22).

So the code was not the problem; the timing ratio assertion was. My stale `__pycache__` hypothesis is wrong.

APPROVE — reuse e567dfe and replace the flaky ratio assertion (my Gate 1 condition 7) with deterministic counts.

Binding conditions for the builder:
1. Run `git cherry-pick e567dfe` with no product change. All 9 conditions from `.forge/items/v3-03-window-polish/02-gate1.decision.md` still apply; only condition 7 changes.
2. New condition 7. In `test_V3_03_THEME_REG_recent_rows_add_no_appearance_work`, these must stay hard assertions:
   - `observers == []` (100 before the fix, 0 after). This is the fail-before.
   - The `_recent_appearance_callback is not None` check.
   - A new check: the 20 rows add fewer than 120 Tk windows (264 before the fix).
3. Remove the `ratio <= 1.6` assertion. Do not replace it with a timing guard of any size: the pre-fix ratio of 1.895 sits inside the measured load spread, so any limit either flakes or proves nothing.
4. Keep the theme-switch time from WANTED 3 as a measured number. Report the with/without times and the ratio (median of 3, same run) in the result and in the test output.
5. Keep the REGRESSION name and command. Paste one normal run and one `py -3 -B` run, then the full suite with `-rf`, with any failures listed by name.
6. Paste the `build_exe.py` result and the exe `--self-test` RESULT line.

This is not a re-scope: the files stay `window.py`, `widgets.py`, `ui_theme.py` and tests, and only one assertion changes.

The lessons the investigator proposed are correct. The first one (which assertion line failed comes before any stale-cache theory) also corrects my own I33 hypothesis. Add it to the ledger.

Recommendation: let the re-run proceed. At Gate 2, check that the three hard assertions fail on the old code (100 observers, 264 Tk windows).
