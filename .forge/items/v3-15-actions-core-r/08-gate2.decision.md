APPROVE — both auditors accepted cleanly on `eb83505`, all 469 tests pass in the runner rerun, fail-before proves the pre-existing `settings.load` defect, and all Gate 1 Win32/security/guard requirements are met within scope.

Notes for `v3-16-actions-ui` and follow-up:
- Verified builder `DOCS FOR ARCHITECT` records the deferred `window.py` `_form_command` / `_update_form` (`by_field`) action-field preservation required in `v3-16-actions-ui` so editing a non-hotkey command does not reset it to `hotkey`.
- Minor follow-ups to keep in mind when writing `v3-16-actions-ui`: `listener._ignore` does not yet attach `action_type`/`action_label` (so ignored non-hotkey history rows default to `"hotkey"`/`""`), and history/`last_trigger` carry `action_type` + `action_label` (not raw `action_value`, which is in `snapshot()["commands"]`).
- Suite duration is 394.7 s (> 390 s `testHygiene.maxSuiteSec`); already queued to ask the user at `v3.2.CP`.
