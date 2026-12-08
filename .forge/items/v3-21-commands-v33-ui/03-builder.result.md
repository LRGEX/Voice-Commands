Implemented the v3.21 Commands-tab controls.

**Changed**
- `window.py` — command cards now carry a `widgets.Switch` bound to `cmd.enabled` (same styling as the master switch), an `Off` status label, muted phrase text, and aliases / auto-refire badges at card row 4. `command_switch_clicked()` applies through the existing `_start_apply(..., closes_form=False)` path on `APPLY_THREAD` using `dataclasses.replace`, so Tk never blocks. The editor gained aliases, “Fire again after silence”, and delay inputs; the delay row uses `grid_remove()`/`grid()`. `_form_command()` now carries all four v3.3 fields, with an unchecked re-fire box preserving a valid stored delay so `validate_silence_refire` does not block Save. Add/edit populate the new vars and preserve `enabled`.
- `tests/test_commands_v33_ui.py` (new) — one module-scoped `StatusWindow` on `shared_root`, controller teardown via `close_controller()`, 5 tests covering the round-trip regression, switch, badges, editor validation/round-trip, and Activity auto-refire rendering.

**Test radius**
- `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG` → 1 passed.
- `py -3 -m pytest -q tests/test_commands_v33_ui.py` → 5 passed, ~9 s.
- `py -3 -m pytest -q` (full suite) → 515 passed, 2 skipped, 0 failed.

**Notes**
- No product files outside `window.py` changed; no `.forge/**` files touched. The remaining `.forge` entries in `git status` are the runner’s own bookkeeping, not builder changes.

REGRESSION: V321_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_commands_v33_ui.py
DONE 722e4c1
