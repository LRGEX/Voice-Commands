All work is committed. Final report:

## What changed

**`window.py`** (the whole fix; no other product file touched)
- **F1/F2/F36** — `start()` loads the saved settings **before the first drain** when `settings.json` exists (`ensure_settings_ready`, settings only ≈1 ms, `_dirty = True`; a first run never creates the file). `_on_tab_changed` → `_after_lazy_load()` syncs the Commands count and marks dirty, so a lazy load can never leave the segment or the Activity mic card stale. `_header_subtitle` paused branch now returns `Paused · <n> command(s) · <mic>` (`HEADER_PAUSED_HINT` kept for the shell pin).
- **F3/F21** — `_render_last` keys the empty card on `(state, enabled phrases)` via `_last_empty_text`: paused → `LAST_PAUSED`; listening → up to 3 quoted **enabled** phrases then `…`; none enabled → `LAST_EMPTY`. New `Start listening` button reuses `_on_switch` (same TOGGLE_THREAD path); `_render_status` keeps its visibility/state in step with the header switch (gridded only paused-and-empty, disabled on error).
- **F9** — off meter paints the **track** colour (`SURFACE_2`), `_listening` joins the meter cache key (so paused → listening-silent recolours; `level is None` alone is ambiguous), `_build_meter` starts on the track colour.
- **F10** — the Settings help label is stored (`settings_help_label`) and `_render_mic_help` switches `SETTINGS_HELP` ↔ `MIC_HELP_PAUSED` from the snapshot.
- **F35** — `form_save_clicked` passes `flash_index=self.editing_index` through `_start_apply`/`_finish_apply`; `_flash_card`/`_end_flash` set `border_width=1`/ACCENT for 1500 ms, one job at a time (`after_cancel` first), restore the card's own values, skip a destroyed card and a skipped-word WARN outline. `icons.py`, the header mark/morph/bounce, `listener.py`, `settings.py`, `controller.py` untouched.

**Tests** — new `tests/test_v36_state_cues.py` (9 level-B tests, real `StatusWindow` on `shared_root` + real controller with injected model/listener seams; the regression test asserts only pre-existing observables). Updated the two old-copy pins (`tests/test_activity.py` paused Last-trigger copy, `tests/test_ui_shell.py` paused subtitle, which now loads settings first) and `tests/test_app.py`'s migration fixture (`settings_path=tmp_path/"settings.json"`), as scoped.

## Test radius (commands → result)

- `py -3 -m pytest -q tests/test_v36_state_cues.py` → **9 passed** (pre-fix: 9 failed by assertion; drift run showed `Commands (0)`, `Windows default`, old LAST_EMPTY, `#35c97a` at 0, `border_width 0`, old help, old subtitle — no load errors)
- `... tests/test_v36_state_cues.py tests/test_ui_shell.py tests/test_app.py` → 24 passed
- `... tests/test_activity.py` → 26 passed · `tests/test_commands_editor.py tests/test_smooth_meter.py` → 35 passed
- `tests/test_settings_tab.py tests/test_mic_picker.py tests/test_logo_mark.py` → 64 passed · `tests/test_suite_hygiene.py` → 1 passed
- `tests/test_quit.py tests/test_lock.py` → 9 passed · `tests/test_window_loop_resilience.py tests/test_window_polish.py tests/test_pause_hotkey_ui.py` → 19 passed
- `tests/test_commands_cards.py tests/test_commands_v33_ui.py tests/test_multi_command.py` → 24 passed
- `tests/test_v241_fixes.py tests/test_v33_polish.py tests/test_window_switch_ring.py tests/test_app_filter_ui.py tests/test_actions_ui.py` → 28 passed
- `tests/test_window.py tests/test_mic_auto_reconnect.py` → 42 passed
- No typecheck configured in this project (`pytest.ini`/`requirements-dev.txt` hold pytest only). The full suite is the item's `TEST-CMD` and is the runner's to run.

Note (from the approved packet's risk list): the `start()` hook also runs `_apply_hotkey` for the loaded file, so a saved pause hotkey now registers at startup instead of only after a tab is opened; a file without one is a no-op (conftest's real-hotkey guard stayed quiet).

## LESSONS PROPOSED
- A `start()`-time settings load must be existence-guarded: `settings.load` CREATES a missing file, and a path-less controller resolves `settings.default_path`, which the suite forbids (only `tests/test_app.py`'s migration fixture reached `window.start()` without a path).
- In `window.py` a meter's "off" is `level is None`, which is ALSO listening-with-no-chunk-yet: the off colour must key on `_listening` (and join the cache key), or a paused→listening-silent transition keeps the old colour.
- `CTkFrame.cget("border_color")` returns the design tuple unchanged, so a transient border can be restored exactly; `grid_remove()`/`grid()` (via `_update_visible`) is the safe way to show/hide a widget that owns a row.
- Write commit bodies with `git commit -F -`/a heredoc: backticks inside a double-quoted `-m` are command-substituted by the shell and silently delete words (this item's first commit body lost three quoted terms that way; it cannot be amended).

REGRESSION: test_v36_state_F1_REG_first_paint_counts_the_loaded_commands
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py -k F1_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_state_cues.py
DONE 2068108
