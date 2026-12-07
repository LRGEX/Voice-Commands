What changed:
- `window.py`: `_start_apply()` now passes `pause_hotkey=state["pause_hotkey"]` into `settings.Settings(...)`, so every apply (commands, mic, theme, sound) preserves the saved global hotkey. Added the Settings → General **Pause hotkey** row (`CTkEntry` + `Save` + `Clear` + message label) with `settings.validate_pause_hotkey()` validation, saves via the existing serialised apply path (`closes_form=False`), surfaces parser errors and refused-registration errors in `ui_theme.BAD`, re-renders only on change, and does not clobber typed validation errors.
- `tests/test_pause_hotkey_ui.py` (new): regression plus row display, valid save without listener restart, Clear/unregister, invalid input, refused registration.
- `tests/test_settings_tab.py`: extended `SETTINGS_API` and the exact General row `titles`/`subtitles` pins for the new row (approved at Gate 1).

Test radius:
- Pre-fix regression run: `ITEM13_REG` failed by assertion (`'' == 'ctrl+alt+p'` after a sound toggle).
- `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_pause_hotkey.py tests/test_pause_hotkey_ui.py` → 52 passed.
- Full suite once: `py -3 -m pytest -q -rf` → 426 passed, 2 skipped, 0 failed (357.7 s). One intermediate failure (`test_the_apply_never_touches_tk_from_the_worker_thread`) was caused by the new focus helper lacking the static main-thread guard; fixed before the green run.
- `REGRESSION-CMD` re-run post-commit → 1 passed, exit 0.

DOCS FOR ARCHITECT: none required; `CLAUDE.md`'s Settings-tab sentence is not made false, only extended.

REGRESSION: test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py -k ITEM13_REG
NEW-TESTS-CMD: py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py
DONE 76d653e
