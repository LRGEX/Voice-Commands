APPROVE — plan is grounded in real measurements, stays within item scope, and preserves all guards.

Notes for the builder:
- **Token adjustments approved:** use `ACCENT_TEXT = ("#1c66c8", "#4c9eff")` and `BAD_TEXT = ("#c0392b", "#f26a6a")` so every text token meets >= 4.5:1 on `WIN`, `SURFACE`, and `SURFACE_2` in both themes (per `item.md`'s "keep them unless a measurement shows a better one" and Rule 5). Keep `TOKENS` at the bright values for tint mixes and add `TEXT_TOKENS` for chip text (`widgets.py`).
- **Out-of-scope contrast finds:** leave the ok-banner badge glyph (`window.py:4514`) and the Delete confirm button fill (`window.py:2179`) untouched in this item; the Architect will track them separately if needed.
- **Private CTk API:** document the `customtkinter 6.0.0` `SelectedTextSegmented` overrides (`_select_button_by_value`, `_unselect_button_by_value`, `_buttons_dict`, `_text_label`) with the installed-package path/lines in a comment, and pin the drawn text colour + weight in `tests/test_v36_contrast.py` across initial render, click/selection change, `apply_theme`, and `_sync_commands_tab` rebuild.
- **Guards:** do not touch `icons.py`, `MARK_*`, the V -> bars animation, `SWITCH_*`, `listener.py`, `controller.py`, `settings.py`, `CLAUDE.md`, or `.forge/**`. Keep `tests/test_v36_contrast.py` on the shared Tk root / module-scoped window (L68).
- **Test command:** run the full suite `py -3 -m pytest -q` (includes `tests/test_v36_contrast.py`, `tests/test_logo_mark.py`, and all guard/importers' tests).
