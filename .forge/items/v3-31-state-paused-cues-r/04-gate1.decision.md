REJECT: TEST-CMD in item.md misses 4 window test files from the packet's test radius (`tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, `tests/test_window_switch_ring.py`).

- **Missing TEST-CMD files (CLAUDE.md gate rule)**: Both investigator packets measured 26 test files that build `StatusWindow` (via `windows_on` / `make_window` / `editor_helpers`), and `item.md`'s `TEST-CMD` covers 22 of them (+ `test_app.py`, `test_lock.py`, `test_quit.py`, `test_v36_state_cues.py`). Add the 4 missing files to `TEST-CMD` in `item.md` (30 files total; investigators verified all 4 pass: 24 passed):
  - `tests/test_actions_ui.py`
  - `tests/test_pause_hotkey_ui.py`
  - `tests/test_window_polish.py`
  - `tests/test_window_switch_ring.py`
- **Technical plan is sound**: The existence-guarded `window.start()` load (`os.path.exists(self.controller.settings_file)` -> `ensure_settings_ready()`), `_on_tab_changed` `_sync_commands_tab(...)` + `_dirty = True`, the F3/F9/F10/F21/F35/F36 changes, the 1-line `settings_path` edit in `tests/test_app.py:225`, the 2 old-copy test updates (`tests/test_activity.py:501`, `tests/test_ui_shell.py:133`), and the 9 Level B regression tests in `tests/test_v36_state_cues.py` all satisfy `EXPECTED` and `GUARDS` (`icons.py` and the V -> bars animation untouched). No other changes to the plan are needed once `item.md`'s `TEST-CMD` includes those 4 files.
