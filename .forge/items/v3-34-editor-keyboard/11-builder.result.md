Verified the previous attempts' commits and closed the audit round. Tree is clean (only the runner's own `.forge/` files), one new commit on the round.

## What changed
- **`5b28dce` (already on the branch, verified):** `window.py` — `_toggle_more_options` now hands the focus (and its ring) to the disclosure button when the collapse would leave it inside a `grid_remove`d hidden field; verified by the REG test's collapse block.
- **`6f792db` (this commit, test-only):** `tests/test_v36_editor_keyboard.py` — pins the three behaviours the audit listed as coverage gaps: `more_open` + typed phrase + Save state across the **tab rail** (Ctrl+3/Ctrl+2), **Esc on the armed Settings pause recorder** (disarms, saves nothing, window keys return), and **Ctrl+Space on an idle recorder** (modifier guard: neither arms nor records). No product change.

## Test radius (exit codes)
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **12 passed** (46.58 s, one module window)
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG` → **1 passed** (7.26 s)
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → **1 passed** (0.55 s; was the audit's only red)
- neighbours (switch_ring, commands_editor/recorder/v33_ui/cards, pause_hotkey_recorder, hotkey_recorder_keys, v36_layout, v36_state_cues, app_filter_ui, actions_ui, logo_mark) → **109 passed** (318.94 s)
- Not re-run by hand: fail-before (runner's job). At the round base `6ea147a` the REG test still fails on the collapse assertion (`str(focused).startswith(str(more_button))`: focus stays in the hidden cooldown entry), since that commit predates `5b28dce`.

## Per-finding replies (audit r1)
- **blocker — new module builds its own Tk root, `test_V3_18_SUITE_REG` red:** FIXED (`db5e1df`): the module borrows `shared_root`, maps it off-screen for its own duration and restores every attribute; hygiene test green, full-suite red is gone.
- **minor — 46 s of fresh windows (L68):** FIXED (`db5e1df`): one module-scoped `StatusWindow`/controller + per-test reset; now 12 tests in 46.6 s (~3.9 s/test). Suite wall time was already over budget at the base (825 s pre-fix), not introduced here.
- **minor — mic / media-key carrier rings unverified:** FIXED (`db5e1df`): the ring test now focuses `mic_menu` and `media_key_menu` through their carriers (`test:588`, `:611-615`).
- **coverage gaps (pause recorder Esc, `more_open` across a tab switch, Ctrl+Space idle recorder):** FIXED (`6f792db`, three new tests, no label).
- **self-found gap (collapse kept the focus in a hidden field):** FIXED (`5b28dce`) and pinned inside the REG test.

## LESSONS PROPOSED
- A correction-round REG test must bite at the ROUND's base, not the item start: after the first build the feature exists, so only the newly-found defect's assertion (here: the collapse focus handoff) still fails at that base.
- `tests/test_suite_hygiene.py` is the one module that scans every `test_*.py`; a new test file passes its own run yet turns the full suite red — add `shared_root` (L68) or a documented `MAPPED_ROOT_MODULES` entry in the same edit.

REGRESSION: V336_REG_editor_more_options_focus_and_keys
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_editor_keyboard.py -k V336_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_editor_keyboard.py
DONE 6f792db
