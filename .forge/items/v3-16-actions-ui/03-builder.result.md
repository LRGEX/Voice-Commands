Implemented and committed.

**What changed**
- `window.py`
  - Added `import actions` / `import tkinter.filedialog`, the `browse_executable` seam on `StatusWindow.__init__`, action-type label/value maps.
  - Inline editor: `action_type_var` + `CTkOptionMenu` (5 types), one panel per type (`hotkey_panel`, `action_panels` for media/type/launch/url), shown via `grid_remove()`/`grid()`; media dropdown uses the 6 labels; launch has path entry + `Browse…` + arguments entry; live `action_problem_label`; switching away from hotkey disarms the recorder.
  - `_form_command()` now passes `action_type`/`action_value`/`action_args`; `_update_form()` adds all three `by_field` keys, shows stored invalid values at once while editing, and Save stays disabled on any problem.
  - Cards: non-hotkey cards show `actions.action_summary()` instead of empty keycaps; every card gets a `Test` button calling `controller.test_command()`; `controller.action_test_error` is adopted/cleared into the tab notice without rebuilding cards.
  - Activity: Last Trigger and Recent show `action_label` for non-hotkey entries; hotkey `Pressed Alt+C` rendering unchanged.
- `tests/conftest.py`: autouse `no_real_filedialog` guard.
- `tests/test_actions_ui.py`: 8 new tests (regression, panel swap/recorder disarm, all four non-hotkey saves, live validation, Browse seam, card badge + Test success, Test failure notice, Activity label).

**Test radius**
- New file: `py -3 -m pytest -q -rf tests/test_actions_ui.py` → 8 passed.
- Radius: `test_commands_cards`, `test_commands_editor`, `test_commands_recorder`, `test_app_filter_ui`, `test_activity`, `test_window`, `test_multi_command`, `test_ui_shell` → 108 passed.
- Full suite: `py -3 -m pytest -q -rf` → 477 passed, 2 skipped, 0 failed.

**Docs for Architect:** none needed (no doc sentence made false; `CLAUDE.md` untouched).

## LESSONS PROPOSED
- A module import can be shadowed by a local variable of the same name inside a function (`actions = CTkFrame(...)` in the card builder) and fails only when the module is first needed in that function — alias or rename the local.
- A window test waiting for a controller-thread notice must `window.drain()` inside the `wait_until` predicate; the label never updates without a drain.

REGRESSION: test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_actions_ui.py -k V3_16_ACTION_REG
NEW-TESTS-CMD: py -3 -m pytest -q -rf tests/test_actions_ui.py
DONE de24acd
