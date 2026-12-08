## Report

**What changed**
- `ebfcf5c` — restored the audited v3-23 feature from record branch `6f86e14` (`listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py`) onto `dev`, per Gate 1. `tray.py` needed no edit: the tray tooltip already renders `controller.tooltip` (`tray.py:116`), which carries the waiting text.
- `00d4bd8` — the two remaining audit findings:
  1. `controller.py:857` (`apply_settings` save-`OSError` early return): guard widened from `if was_reconnecting:` to `if was_reconnecting or was_recoverable:`, matching the successful-save sibling at `:932`. `was_recoverable` was already captured at `:841`.
  2. `tests/test_mic_auto_reconnect.py`: added `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed` (barrier-only: `settings.save` releases the winding-down run, waits for its thread to exit, then raises `OSError`; asserts the poll re-arms and the listener restarts once the device appears) and `test_V323_REG_real_listener_permanent_errors_are_not_recoverable` (REAL `Listener`, all three permanent paths: no enabled command, bad `model_path`, unknown phrase; each asserts ≥1 error event with `"recoverable" not in event` and a trailing `stopped`). No microphone is opened by either test.

**Evidence**
- New wind-down test on the unpatched controller: **FAIL** at the `snapshot_flag` wait ("a failed save with the run winding down disarmed auto-reconnect"); passes after the 1-line fix.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **12 passed, 8 deselected** (was 10).
- Radius (`test_mic_auto_reconnect test_smooth_meter test_controller test_tray test_window test_mic_picker`) → **112 passed**.
- Full suite `py -3 -m pytest -q` → **547 passed, 2 skipped** (no typecheck configured in this project).
- Tree clean outside `.forge/**` (runner-owned files untouched).

**Per-finding replies**
1. `controller.py:857` wind-down + save-`OSError` restore — fixed, deterministic barrier test added.
2. Real-`Listener` permanent-error pin — added; mutating `listener.py` to mark any permanent path recoverable now fails it (the old `PermanentListener` fake could not).

## LESSONS PROPOSED
- `apply_settings` save-`OSError` must restore reconnect policy for BOTH `was_reconnecting` and `was_recoverable`; a wind-down flag is only visible on entry, and the successful-save order does not cover the early return.
- A permanent-error test must drive the REAL `Listener`; a fake that simply omits `recoverable` pins the fake, not the classifier (70 tests stayed green under the mutation).

REGRESSION: tests/test_mic_auto_reconnect.py::test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed (+ V323_REG suite)
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 00d4bd8
