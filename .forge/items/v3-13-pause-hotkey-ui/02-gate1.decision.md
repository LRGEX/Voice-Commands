APPROVE — solid plan; builder may update the two pinned structures in `tests/test_settings_tab.py`.

Notes for the builder:
- **Question answered**: Yes, update `tests/test_settings_tab.py` in those two spots — extend `SETTINGS_API` (lines 24-29) with the new pause-hotkey widgets and extend the exact `titles`/`subtitles` dicts (lines 106-111) with `"pause_hotkey"`. Keep all existing assertions in `tests/test_settings_tab.py` passing.
- **Clear + focus edge**: When `_on_pause_hotkey_clear()` completes (or is clicked), make sure `pause_hotkey_var` updates to `""` even if `pause_hotkey_entry` still holds focus; and when `_render_pause_hotkey(state)` runs on each drain, cache both message text and `text_color` so unchanged labels are never reconfigured, and avoid clobbering an active validation error before a new save/clear/saved-value change.
- **Guards**: Include `self.controller.ensure_settings_ready()` before reading `editor_state()` in the save/clear handler, matching `_on_sound_switch`.
- **Test safety**: Use an injected `hotkey_factory` (and `no_real_hotkey` guard) in `tests/test_pause_hotkey_ui.py`; never call real `RegisterHotKey`, never open the mic, and never show a visible window.
