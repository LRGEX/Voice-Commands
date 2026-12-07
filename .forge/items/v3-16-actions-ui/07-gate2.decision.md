APPROVE — all v3-16 requirements, Gate 1 notes, fail-before proofs, and full-suite tests pass with clean scope.

Notes:
- Verified directly against [window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py), [tests/conftest.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/conftest.py), and [tests/test_actions_ui.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/test_actions_ui.py):
  - All 5 action types (`hotkey`, `media`, `type`, `launch` with args + injectable `browse_executable` seam + `no_real_filedialog` autouse guard, `url`) swap via `grid_remove()`/`grid()`, validate live via `settings.validate_command` (with immediate stored-invalid reporting on Edit), and persist cleanly.
  - Command cards preserve hotkey keycaps byte-for-byte, render `actions.action_summary` for non-hotkey actions, and add the per-card `Test` button adopting/clearing `controller.action_test_error` in place without card rebuilds.
  - Activity Last Trigger and Recent rows key on `(action_type, hotkey, action_label)` and render non-hotkey `action_label` cleanly while leaving hotkey rendering unchanged.
  - Runner-verified full suite (`py -3 -m pytest -q`) passed (477 passed, 2 skipped, 0 failed; 353.8 s); fail-before confirmed exact defect pre-fix (`c59fad2f`) and green post-fix (`de24acd7`).
- Auditor's three minors (`action_type_menu` disabled during active hotkey recording until Esc cancels, `media` Edit+Save normalizing unused `action_args` to `""`, uncapped `type` badge/chip length) are acceptable as-is; keeping `action_type_menu` enabled during recording can be revisited if touched during `v3-17-hotkey-recorder-fix`.
