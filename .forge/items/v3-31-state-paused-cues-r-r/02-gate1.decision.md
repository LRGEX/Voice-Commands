APPROVE — plan is measured, complete, and within scope; full-suite TEST-CMD covers the window test radius.

Notes for the builder:
- In `window.py` `start()`, also set `self._dirty = True` after the existence-guarded `ensure_settings_ready()` call so a pre-`start()` drain cannot skip the loaded repaint.
- Keep the F3 `"Start listening"` button's `state` synced with the header switch guard on every `_render_status` / `_render_last` pass, and ensure the button is `grid_remove()`d whenever listening or when `last_trigger` is present.
- Match the F21 phrase-list quote/punctuation style to `item.md` / `design/ui-v3-refine.html` consistently between implementation and `tests/test_v36_state_cues.py`.
- Keep `icons.py` and the header V → bars animation untouched (`tests/test_logo_mark.py` is covered by the full-suite `TEST-CMD`).
