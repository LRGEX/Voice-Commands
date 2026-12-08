APPROVE — all v3-19 requirements verified, fail-before regression confirmed, full pytest suite passes, and audit is clean.

Notes for the Architect (post-merge / upcoming `v3-21`):
- Carry forward the auditor's minor items into `v3-21-commands-v33-ui`: wire `enabled` and `aliases` in `window._form_command` and `_update_form` (`by_field`) so editing a command preserves/updates both fields, and guard `controller.set_command_enabled` against overwriting a broken settings file when `settings_errors` is non-empty.
- Optionally update `self_test._check_grammar` to reflect `enabled` and `aliases` so self-test grammar checks match `Listener.run()`.
- Note that the full suite ran in 620 s (above `testHygiene.maxSuiteSec: 560`, though well below the ~12 min I55 threshold); keep in mind when updating the ledger.
