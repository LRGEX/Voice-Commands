APPROVE — F30 (8 s delete undo) and F39 (card Duplicate action) are complete, within scope, and verified by fail-before, auditor review, and a green full-suite runner rerun (`py -3 -m pytest -q` exit 0).

Notes:
- Scope and guards hold: only `window.py`, `ui_icons.py`, and `tests/test_v36_undo_duplicate.py` changed; `icons.py`, `listener.py`, `settings.py`, `ui_theme.py`, and docs are untouched.
- Both F30 (apply-bound undo armed only on save success, outside `editor_list` with `grid_remove`, 8 s timer, full `Command` re-insert through `_start_apply`, disarm on expiry/new delete/tab change/`_open_form`) and F39 (drawn mockup icon + label, full field copy except blanked/focused phrase and blanked aliases, broken-file disable) match the spec and Gate 1 guidance.
- Auditor minors (`enabled=False` duplicate coverage, active-toast replacement coverage, unused `toast_shown()` test helper, minor comment typo) are non-blocking and do not warrant a fix round.
