**What changed**

`ui_theme.py`
- `FAINT` → `("#646a77", "#8b93a1")`: the one text token failing AA in both themes (was 3.18 / 3.41:1), now 5.06/5.43/4.84 (light) and 5.79/5.33/4.76 (dark) on WIN/SURFACE/SURFACE_2. 18 `text_color` sites inherit the fix at the token.
- New `OK_TEXT/WARN_TEXT/BAD_TEXT/ACCENT_TEXT` (the text variants of the bright fills) and `TEXT_TOKENS` for chip text; `TOKENS` keeps the bright values (it is the `BANNER_*_BG`/`CHIP_*_BG` tint source, pinned by `test_activity.py:689`). Gate-1 hexes used: `BAD_TEXT` dark `#f26a6a`, `ACCENT_TEXT` light `#1c66c8`.
- New `PRIMARY ("#2f6fd1")` / `PRIMARY_HOVER ("#2a66c4")`: white 4.87 / 5.53:1.

`widgets.py`
- `chip()` / `Chip.recolour` / `Chip._draw` read `TEXT_TOKENS`.
- New `SelectedTextSegmented(ctk.CTkSegmentedButton)` (12 lines of logic): selected segment = `TEXT` + bold, others keep MUTED. Overrides `_select_button_by_value` / `_unselect_button_by_value` (the only fill setters, also reached by the `values` rebuild) because a segmented button has ONE `text_color` and `configure(values=…)` destroys every segment; the installed-package paths/lines are documented in the class docstring.

`window.py`
- 16 text sites moved to `*_TEXT` (`OK/WARN/BAD/ACCENT/ACCENT_2` as text, incl. `WARNING` → `WARN_TEXT` and the pause-hotkey message colour); 5 primary CTkButtons → `PRIMARY`/`PRIMARY_HOVER`; `tabs` and `theme_selector` → `widgets.SelectedTextSegmented`. Sliders, progress bar, meters, chips/banner fills, switches, `MARK_*`, the delete-confirm fill and the ok-badge glyph are untouched (Gate 1).

**Test radius** (all green, exit code 0)
- `pytest -q tests/test_v36_contrast.py` → 6 passed (9.4 s); `-k V36_CONTRAST_REG` → 1 passed (0.3 s).
- UI radius of the touched modules (27 files: `test_ui_shell, test_window, test_window_polish, test_activity, test_commands_cards/editor/recorder/v33_ui, test_app_filter_ui, test_pause_hotkey_ui/recorder, test_v36_state_cues, test_logo_mark, test_actions_ui, test_hotkey_recorder_keys, test_import_export_settings, test_mic_*, test_self_update_ui, test_settings_tab, test_smooth_meter, test_v241_fixes, test_v33/v34_polish, test_window_loop_resilience/responsiveness/switch_ring`) → 324 passed, 0 failed.
- `tests/test_suite_hygiene.py tests/test_packaging.py` → 3 passed. No typecheck exists in this project. 8 existing test files updated only where they pinned an old token (`ACCENT_2`→`PRIMARY_HOVER`, `OK/WARN/BAD`→`*_TEXT`, `TOKENS`→`TEXT_TOKENS`).

Guards untouched; tree clean except runner-owned `.forge/` files. Two commits: `5985ca4` (fix) and `00967d4` (the REG pin at level A, tokens only, no Tk).

## LESSONS PROPOSED
- `CTkSegmentedButton.get()` returns `_current_value`, which `configure(values=…)` does NOT move: after a label rebuild the "current" value can be absent from the buttons until the caller re-`set()`s it — `window._sync_commands_tab` re-selects, so a rebuild test must open the tab it rebuilds (`_sync_commands_tab` keeps `current_tab`, it does not select Commands).
- A primary-button contrast fix that only swaps `fg_color` leaves `hover_color` at the old token and the pair then fails AA on hover: pin both (`fg_color`/`hover_color`) per button, as `test_v36_contrast.py` does.

REGRESSION: test_v36_contrast_REG_every_text_token_meets_aa
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_contrast.py -k V36_CONTRAST_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_contrast.py
DONE 00967d4
