Verified the previous attempt's commit end-to-end; no further code change was needed, so the branch stays at its commit and the tree holds no source changes.

## What changed (commit `6ea147a`, verified, not redone)

- `window.py` — F4: the 19 advanced editor controls moved into one `self.more_frame`, shown/hidden with `grid()`/`grid_remove()` under a chevron `More options` link (`ACCENT_TEXT`) plus a one-line `· fires at N%+ · X s cooldown · <apps|any app>` summary while closed; `more_open` is computed in `_open_form` (any hidden value off default), reset in `_close_form`, preserved across a structural rebuild, and forced open only by a real hidden-field error (`_update_form`). F23: `<Escape>`, `<Control-n>`, `<Control-N>`, `<Control-Key-1/2/3>` on the root with `add="+"`, guarded by `_visible`/`_closed`/not-armed, unbound while either recorder is armed (Tk resolves one sequence per bindtag, so a root `<Control-Key-n>` would hide the recorder's `<KeyPress>`); `<Return>`/`<KP_Enter>` on the ten editor entries save when Save is `normal`; every root binding is removed in `close()` **and** on the body's `<Destroy>` (shared test roots). Space/Enter on a focused recorder arms it through the existing `start_recording()`/`start_pause_recording()` path, returning `None` while armed so Space/Enter stay recordable.
- `widgets.py` — F5: `FocusRings` (one root `<FocusIn>/<FocusOut>` dispatcher, `add="+"`) + `focus_target()` set `-takefocus 1` on the inner widget a key lands in and paint `border_width=2`/`border_color=ACCENT`, restoring the exact baseline on focus out; option menus ring their carrier frame (CTk refuses `border_color`); `SelectedTextSegmented._create_button` re-registers rebuilt segments.
- `tests/test_v36_editor_keyboard.py` — 9 new level-B tests (real `StatusWindow` on the mapped 1×1 `shared_root`, injected model/listener/hotkey seams), one labelled `REGRESSION: V336_REG`.

## Test radius (exit codes, no full suite per RL8 — the runner's TEST-CMD does that)

- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **9 passed** (43.9 s)
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG` → **1 passed, 8 deselected** (6.8 s)
- Packet radius: `test_v36_layout`, `test_v36_state_cues`, `test_commands_recorder`, `test_pause_hotkey_recorder`, `test_hotkey_recorder_keys`, `test_commands_editor`, `test_commands_cards`, `test_actions_ui`, `test_app_filter_ui`, `test_commands_v33_ui`, `test_window_switch_ring`, `test_logo_mark` → **109 passed** (299.5 s)
- Extra window/UI files: `test_ui_shell`, `test_window_polish`, `test_settings_tab`, `test_v36_contrast`, `test_pause_hotkey_ui`, `test_v241_fixes`, `test_v34_polish`, `test_window` → **64 passed** (123.7 s)

Source tree is clean (only runner-owned `.forge/` bookkeeping differs). No typecheck step exists in this project.

## LESSONS PROPOSED
- [runner] A builder that commits and then starts a long test batch can be reaped at the 900 s idle limit with its commit already safe (v3-34 attempts 03/04: commit 07:56Z, stalls 08:11Z/08:28Z); a continue round must keep to the narrow radius and leave the suite to TEST-CMD.

REGRESSION: test_V336_REG_editor_more_options_focus_and_keys
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_editor_keyboard.py
DONE 6ea147a
