APPROVE — clean re-run plan; pre-fix assertion failure and `-k` fix on `710bac70` are both measured, scope matches `item.md`.

Builder notes:
1. Answer to Investigator question: YES — cherry-pick `710bac70` cleanly onto `dev` with no product changes (assuming all checks stay green), and record the `window.py:_form_command` / `_update_form` (`by_field`) action-field loss in `DOCS FOR ARCHITECT` for `v3-16-actions-ui` rather than touching `window.py` here.
2. Emit the exact corrected commands in the result:
   - `REGRESSION: V315_REG`
   - `REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG`
   - `NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py`
   Verify `-k V315_REG` selects exactly 1 test (`1 passed, 31 deselected`) and run the full suite `py -3 -m pytest -rf -q` after the cherry-pick.
3. Because the parent run escalated before audit, auditors will review the cherry-picked `710bac70` fresh against `item.md` and the prior Gate 1 notes (`.forge/items/v3-15-actions-core/02-gate1.decision.md`). Keep `window.py`, `tray.py`, `CLAUDE.md`, and `.forge/**` untouched.
