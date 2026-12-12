## What changed

`window.py` (fix for the audit's major finding + 2 minors)
- `SETTING_CONTROL_WIDTH = 170 → 182`: the Appearance selector is 167 px and its `padx=(12, 0)` scales to 15 px, so it forced column 1 to 182 behind a 170 px minsize (audit: "182 vs 170").
- Pause row: `pause_hotkey_save_button` / `pause_hotkey_clear_button` no longer occupy the row's columns 2 and 3. They now live in one small frame **under** the field, inside the single control column, right-aligned (`window.py:1497-1519`). Columns ≥ 2 are empty on every row, so every row's control column ends at the same x — the field is no longer 48 design px left of the switches. Field/entry `rowspan=2 → 1` (their old 2-row span existed only to sit beside the buttons).
- `_setting_row` comment corrected (it claimed the extra buttons went "to column 2").
- `_render_settings_notice` now goes through the one `_notice` helper (audit minor: duplicated logic).

`autostart.py` — docstring at :20 now quotes the live copy (`"Only in the installed app"`), no logic touched.

`tests/test_v36_layout.py` — the REG test's F17 block now reads **live geometry** (`grid_bbox(column, row)` / `winfo_x + winfo_width`), not the configured `minsize`/`sticky`: no row may keep a column right of its control, all four control-column right edges must be one value, and every main control's right edge must equal its column's. F15 is now pinned in the **set** (keycaps) and **armed** states too, not only the empty one. The F17/F15 blocks run first, so the pre-fix failure lands on this round's defect rather than F11.

## Test radius (commands + results)
- `py -3 -m pytest -q tests/test_v36_layout.py -k V336_REG` → **1 passed, 4 deselected**
- `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed**
- `py -3 -m pytest -q tests/test_pause_hotkey_recorder.py test_pause_hotkey_ui.py test_pause_hotkey.py test_pause_hotkey_cue.py test_settings_tab.py test_v34_polish.py test_self_update_ui.py test_autostart.py` → **87 passed**
- `py -3 -m pytest -q tests/test_window.py test_import_export_settings.py test_v36_contrast.py test_window_responsiveness.py test_ui_shell.py test_logo_mark.py test_window_polish.py` → **94 passed**
- `py -3 -m pytest -q` (L71: window.py radius = full suite) → **624 passed, 2 skipped** (14 m; same count as the audit's run)
- Fail-before not re-run by hand (runner's job); the pre-fix failure mode was measured while probing the tree: pause row `col3 = 170..230` (60 px trailing), columns 170/170/182/170.

## Per-finding replies (correction round)
- **major — F17/EXPECTED 6 incomplete (pause field 48 design px in, Appearance column 182):** FIXED. No row grids anything right of its control any more (Save/Clear moved under the field), so all four control columns measure 182 px and all four controls end at 182 px; `SETTING_CONTROL_WIDTH` now includes the selector's scaled pad.
- **major — REG test read config, not positions:** FIXED. The F17 block asserts `grid_bbox` right edges, per-row trailing column widths (all 0) and `winfo_x + winfo_width == column right edge`; pre-fix it fails on the pause row's 60 px trailing column.
- **minor — `_render_settings_notice` bypassed `_notice`:** FIXED (one call).
- **minor — `autostart.py:20` docstring quoted the old copy:** FIXED.
- **minor — F15 pinned only in the empty state:** FIXED (keycaps + armed label pinned `padx/pady >= 2`).
- **minor — NEW-TESTS-CMD only ran the new file:** not mine to change; no other test files are added/changed this round, so no `NEW-TESTS-CMD` line (runner note filed as a lesson).

## LESSONS PROPOSED
- A layout regression must assert geometry, not configuration: `grid_columnconfigure(minsize)` + `"e" in sticky` passed while the pause field sat 60 px off the common column; `grid_bbox`/`winfo_x` caught it (v3-33 r2).
- "One column of N px" must include the row's own `padx`: 167 px selector + 15 px scaled pad = a 182 px column behind a `minsize=170` (v3-33 r2).
- Extra per-row buttons go UNDER the main control, never beside it: a trailing column makes that row's control column shorter and gives the card two right edges (v3-33 r2).

REGRESSION: test_V336_REG_layout_gaps_are_closed
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_layout.py -k V336_REG
DONE bfb28a9
