APPROVE — plan covers all F18/F22/F24–F29/F34 requirements cleanly within scope and guards.

Notes for builder:
- **Help URL (answering Question for Architect):** Keep `https://github.com/LRGEX/Voice-Commands#readme` as specified in EXPECTED #7, and do not add `README.md` in this item (out of scope; the Architect will handle `README.md` before the next release). Use an injectable `open_url` seam defaulting to `actions._open_default_browser` so `tests/conftest.py`'s `no_real_action` guard covers it automatically.
- **`ui_icons.py` icon set:** Include `check` and `close` alongside `pencil`, `trash`, `refresh`, `chevron_right`, and `chevron_down` so the banner `✓`/`✕` glyphs (plan step 2) are also drawn icons.
- **Recent row pooling (F22):** Look up `entry["phrase"]` across both `cmd.phrase` and `cmd.aliases` (case-insensitive). Because Recent rows are updated in place, explicitly unbind `<Button-1>` and reset `cursor=""` whenever a row switches to a non-clickable state (fired or deleted command).
- **Card-local test error (F26):** Collapse the card row-5 error label with `grid_remove()` when empty so it takes no vertical space (consistent with v3-33 F11).
- **Tooltip lifecycle:** Cancel any pending `after` job and hide/clean up on `<Destroy>` as well as leave/click/`hide()`/`<Unmap>` so no `Toplevel` leaks on `shared_root` during tests.
- **Regression test name:** Prefer `test_V335_REG_copy_icons_help_and_local_test_error` to match item `v3-35`.
