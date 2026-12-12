APPROVE — solid measured plan covering all 11 findings; re-scoped to allow the single-string update in `autostart.py`.

AMENDED SCOPE: window.py, widgets.py, autostart.py (`AVAILABLE_IN_EXE` string only), tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy (including `tests/test_autostart.py` and `tests/test_window.py`). Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.

Notes:
- Answer to Question for Architect: yes, update `autostart.py:36` (`AVAILABLE_IN_EXE = "Only in the installed app"`) and its test pins (`tests/test_autostart.py`, `tests/test_window.py`, and any other test pinning the old string) so `window.py:476` keeps its single source of truth. Do not touch any other logic in `autostart.py`.
- Updates idle copy (F14): keep `"You're on the latest version"` (plus the window-stamped last-check time once a check completes) as specified in `item.md` EXPECTED #3; do not touch `controller.py`.
- Regression test (`tests/test_v36_layout.py`): follow L68 (module-scoped `StatusWindow` on `shared_root`), verify `ScrollFrame` both hides when content fits and shows when content overflows, and verify `cursor="hand2"` on both `"Type it instead"` links.
- Guards: `icons.py`, header mark frames/morph, `ui_theme.py` token values, and recognition logic remain untouched; full `py -3 -m pytest -q` (including `tests/test_logo_mark.py`) must pass.
