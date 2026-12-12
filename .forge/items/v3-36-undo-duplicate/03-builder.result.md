## What changed

- **`window.py`** — `UNDO_MS`/`UNDO_DELETED`/`UNDO_BUTTON`/`DUPLICATE_BUTTON`; a persistent toast in the Commands tab (row 1, **outside** `editor_list`, `grid_remove`d while empty so no dead row) with a Tab-reachable Undo button (v3-34 ring via `register_tree`); `_paint_undo_toast`/`_arm_undo`/`_disarm_undo`/`_end_undo`/`undo_clicked`. The confirmed delete passes `undo_deleted=(index, command)` through `_start_apply` (like `flash_index`) and `_finish_apply` arms the toast + `UNDO_MS` timer **only when that save succeeded**; undo re-inserts the same Command at the same index through the same `_start_apply` (controller.py untouched); the toast ends on the timer, a new delete, a tab change, or `_open_form()`. Both actions return early while `recording`/`form_open`/`apply_running`. Cards gained a drawn "Duplicate" between Edit and Delete (confirm row now `columnspan=4`, disabled on a broken file) which opens the *new-command* editor prefilled with every field except phrase (empty, focused) and aliases.
- **`ui_icons.py`** — `"copy"` in `NAMES` + `SHAPES`: the mockup's back sheet plus a rounded 12×12 front square (corners sampled with the existing `_arc`). icons.py/listener.py/settings format/ui_theme tokens untouched.
- **`tests/test_v36_undo_duplicate.py`** (new, Level B: real window/controller/Vosk model on `shared_root`; maps the shared root off-screen only for the focus assertion, so no `MAPPED_ROOT_MODULES` entry).

## Test radius (all green)

- `py -3 -m pytest -q tests/test_v36_undo_duplicate.py` → **2 passed**
- `... -k V336_UNDO_REG` → **1 passed, 1 deselected**
- test_commands_cards, test_commands_editor, test_v36_copy_icons, test_v36_editor_keyboard, test_v36_layout, test_v36_state_cues, test_v36_contrast → **61 passed**
- test_commands_v33_ui, test_v33_polish, test_app_filter_ui, test_commands_recorder, test_suite_hygiene, test_packaging → **28 passed**
- test_window, test_ui_shell, test_v34_polish, test_activity, test_window_polish, test_window_switch_ring → **70 passed**
- No typecheck exists in this project (pytest only). Live layout probe (console, off-screen): Duplicate 107 px inside a 876 px actions row; toast 289×… pinned bottom-centre of the tab at y+18 with no overflow.

## LESSONS PROPOSED

- The Commands tab has TWO kinds of surface: `editor_notice_label`/`delete_reason_label` are repainted in place from state, while everything inside `editor_list` is DESTROYED on any structural key change. Persistent UI state (the delete toast) must be a child of the TAB and repainted idempotently, or a delete destroys the very control it summoned.
- A "field is focused" acceptance rule is only measurable on a MAPPED toplevel (`focus_get()` is None on the withdrawn session root) — and the mapping has to happen *before* the click that focuses, since Tk does not hand remembered focus to a widget mapped later. Borrowing `shared_root` keeps the module out of `MAPPED_ROOT_MODULES`.

REGRESSION: test_V336_UNDO_REG_delete_undo_and_duplicate
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_undo_duplicate.py -k V336_UNDO_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_undo_duplicate.py
DONE db97cae
