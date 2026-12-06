Implemented and committed on `forge/v3-03-window-polish`.

**What changed**
- `window.py`
  - All 3 `CTkSwitch` now use `border_width=0` (44×24, `corner_radius=12`, white knob). Final geometry: knob `[-2,0,32,30]` inside track `[-2,-1,56,31]`, in both themes and states; only track colours are under it (`SWITCH_OFF` `#7c8494`/`#6b7280`, `SWITCH_ON` `#3a86e8`; knob/off 3.76/4.83, knob/on 3.65).
  - Recent rows are plain Tk `Frame` + 3 `Label`s with CTk-scaled fonts, plus one `widgets.Chip` canvas. One `AppearanceModeTracker` callback recolours the whole list; it is unregistered on destroy and in `close()`.
- `widgets.py`
  - `ScrollFrame` installs its own scrollbar command: `canvas.yview(...)` then `update_idletasks()`; the wheel uses the same helper. Row lag 482 → 0 px, drag frame 12.8 → 5.4 ms; scroll positions unchanged (`moveto 0.3` → `yview[0] == 0.3`).
  - New `Chip`: `CTkCanvas` + `DrawEngine.draw_rounded_rect_with_border` (anti-aliased, radius 10), CTk-scaled font tuple, 1 Tk window, 0 appearance observers.
- Tests: new `tests/test_window_polish.py`; `test_activity.py` / `test_window.py` chip assertions now check the canvas `inner_parts`/`chip_text` fills with the SAME tokens.

**Gate conditions**
1. Chip uses `CTkCanvas` + `DrawEngine` (`draw_engine.py:97-131`, `:187`); 0 observers proven.
2. Reference-row test matches row height ±1 px and the time/phrase/confidence font pixel sizes at widget scaling 1.25.
3. Recolour test passes after switching light and dark; callback registered once via `AppearanceModeTracker.add`, removed on `<Destroy>`/`close()`.
4. test_activity.py:566-581 and test_window.py:199-233 changed to assert the same colour values on canvas item fills / resolved Tk `fg`; not weakened.
5. `test_V3_01_SCROLL_REG` and the 3-tab wheel-step test pass unchanged; moveto positions before/after are identical.
6. Knob test asserts `knob[0] >= track[0]`, `knob[2] <= track[2]` and full bbox containment.
7. Observer count 100 → 0 is the hard REG assertion; ratio is a same-run median of 3, measured 1.19–1.2 (≤1.6).
8. Known limit: a live DPI change while running does not rescale the plain-Tk rows.
9. Exe `--self-test`: `RESULT: ok` (imports, settings, model, grammar, devices, tk, tray, autostart all OK). 20-row open render: 379 ms CTk reference → 97 ms plain (same run); full `show()` not re-measured because visible mapping is forbidden.

**Test radius**
- `py -3 -m pytest -q -rf tests/test_window_polish.py` → 5 passed.
- `... tests/test_activity.py tests/test_window.py` → 46 passed.
- `... tests/test_window_responsiveness.py tests/test_commands_cards.py tests/test_ui_shell.py` → 40 passed.
- `py -3 -m pytest -q -rf` → **310 passed, 2 skipped**.
- Pre-fix worktree check: all 5 polish tests failed there (switch geometry, scroll lag, 100 observers, CTk-chip assertions); removed and pruned.

## LESSONS PROPOSED
- A Tk canvas moves its window items only on the next idle pass (measured 482 px lag after `moveto 0.3`); flushing with `update_idletasks()` inside the scrollbar command fixed the ghost rows and made the drag frame cheaper (12.8 → 5.4 ms).
- CTk's appearance switch costs ~1.2 ms per registered widget; 20 CTk Recent rows were 100 observers. Plain Tk rows + one list callback halved the switch (247 → 134 ms).

REGRESSION: test_V3_03_THEME_REG_recent_rows_add_no_appearance_work
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_window_polish.py
DONE e567dfe
