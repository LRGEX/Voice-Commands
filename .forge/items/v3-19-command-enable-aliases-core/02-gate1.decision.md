APPROVE — plan matches spec; allow disabling the last enabled command.

Notes for the builder:
- **Answer to Question for Architect**: Yes, `set_command_enabled` MAY disable the last enabled command. Persist `enabled=False` and let `apply_settings` restart the listener (if listening) into the new `"no enabled command: enable at least one command to listen"` error state cleanly; do not refuse disabling the last command.
- **`load()` collision check atomicity**: Check `command.phrase` and every alias in `command.aliases` against `first_index` before inserting any of that command's phrases into `first_index`, so a rejected command never pollutes `first_index` for later entries.
- **`validate_command()` completeness**: Validate `enabled` (strict `bool`), `validate_aliases(command.aliases, command.phrase)`, and cross-command collisions of both `command.phrase` and each alias against every phrase and alias of `others`.
- **`set_command_enabled(index, enabled)`**: Ensure settings are loaded (if `self.settings is None`, load via `ensure_editor_ready()` or return `(False, ...)` consistently with other mutators) and reject invalid/non-int/bool indices cleanly.
- **DOCS FOR ARCHITECT**: Include the note that `window.py` `_form_command` / `_update_form` will wire `enabled`/`aliases` in `v3-21` (and that `self_test._check_grammar` still counts primary phrases only).
