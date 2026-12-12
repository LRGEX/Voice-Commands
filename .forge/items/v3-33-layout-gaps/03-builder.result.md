All green and the tree is clean. Final report:

## What changed

**`widgets.py`** — `ScrollFrame._sync_scrollbar(first, last)` is now the canvas' own yscrollcommand: it sets the thumb, then hides the bar while `first<=0 and last>=1` and shows it again on the transition (F13). Wheel/`_scroll_command` untouched.

**`window.py`**
- `_notice(label, text, color=None)` — configure + `grid()` only while the line says something, `grid_remove()` otherwise; used by the 5 Settings notices, `autostart_reason_label`, the 2 editor notices, all 9 `_form_message_label` lines, `form_message_label`, `recorder_hint_label` (F11/F12/F38). Messages still appear in place.
- Updates card: `update_version_label` deleted; idle/up-to-date = "You're on the latest version" (+ "· checked HH:MM" once a check finished in this run); About keeps the single version (F14).
- Pause field: inner body frame removed — content gridded straight into the field, `pady=2`, text height 20, field at the mockup's 32 px (F15). `pause_recorder_body` stays as the field so the recorder tests/focus checks keep working.
- `_setting_row` column 1 = ONE control column, minsize 170 (the theme selector measures 167), controls right-aligned; Save/Clear in column 2; `subtitle_rows` carries the Sound subtitle line (F17). `_link_button` (ACCENT_TEXT, `anchor="w"`, no fill) for "Play sample" (kept as `sound_test_button`), both "Type it instead" links and "Show in folder" (F16); pause field/entry stretch to the column so the link sits on the field's left edge.
- Header "Your commands" (`commands_count_label` deleted, tab keeps "Commands (n)") (F31); Clear hidden on an empty history (F32); `_ellipsize_middle_px` keeps the file name — measured `C:\Users\…\VoiceCommands\settings.json` = 221 px of the 240 budget — button "Show in folder" (F33); editor action row `sticky="e"` with Save rightmost (F40).

**`autostart.py`** — `AVAILABLE_IN_EXE = "Only in the installed app"` (F38; its 2 pins updated).

**Tests**: new `tests/test_v36_layout.py` (5 tests, level B, `shared_root` + L68); updated only the pins of old layout/copy (`test_settings_tab.py`, `test_self_update_ui.py`, `test_v36_contrast.py`, `test_autostart.py`, `test_window.py`).

## Test radius
- `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed**
- `… test_settings_tab.py test_autostart.py test_self_update_ui.py test_v36_contrast.py test_v34_polish.py` → **41 passed**
- `… test_window.py test_pause_hotkey_recorder.py test_pause_hotkey_ui.py test_hotkey_recorder_keys.py test_commands_editor.py test_window_responsiveness.py test_window_polish.py` → **78 passed**
- `py -3 -m pytest -q` (full, L71 — window.py) → **624 passed, 2 skipped** in 836 s

Pre-fix run of the labeled test (before any edit): failed as an assertion at `mic_notice_label still reserves its row` — no load error.

## LESSONS PROPOSED
- A CTkFrame with `fg_color="transparent"` still paints its own canvas with the parent bg, so an inner frame covers a parent's 1 px border; the inset must be the child's `pady` AND the child's height must stay inside the interior (a CTkLabel's default 28 design px = 35 physical = the whole 28 px field) — measured: 40 px field, 35 px keycap frame at `pady=2`, border intact; `grid_rowconfigure(0, weight=1)` centers it.
- `canvas.tk.call(canvas.cget("yscrollcommand"), first, last)` drives a `ScrollFrame`'s bar decision with no geometry; a withdrawn root is only 200x200, so "does the content fit" must be measured in a `grid_propagate(False)` box, never on the window.
- A "one control column" needs `minsize` ≥ the widest control (the theme selector measured 167 px): a control wider than the minsize silently grows its own row's column and the widths stop being equal.

REGRESSION: test_V336_REG_layout_gaps_are_closed
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_layout.py -k V336_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_layout.py
DONE 59d883d
