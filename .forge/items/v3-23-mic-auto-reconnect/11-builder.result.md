## What changed

- **`controller.py`** — audit major fixed. `apply_settings()` now records whether a run was live when the apply was requested (`was_listening`, captured with the entry disarm) and, in its final `_run_lock` block: if no listener survived the apply and the controller is not closing, it re-enables `_allow_reconnect` (so a recoverable error still queued arms in `_handle`) and arms the poll immediately when `_recoverable_error` is already recorded. An apply while the user had paused is unchanged (no reconnect). The deadlock discipline (cancel under `_run_lock`, join after releasing `_toggle_lock`) is untouched.
- **`tests/test_mic_auto_reconnect.py`** — new barrier test `test_a_disconnect_during_a_settings_apply_keeps_auto_reconnect`: kills the stream inside a patched `settings.save`, waits for the listener thread to exit, applies, asserts `snapshot()["reconnecting"] is True` and that the run restarts by itself once the mic appears. Measured pre-fix on a `git archive 5cfcaa4` copy in `%TEMP%`: fails exactly at that `reconnecting` assertion (not a load error); passes on the fix.

## Test radius

- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → 9 passed
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_listener.py tests/test_controller.py tests/test_activity.py tests/test_tray.py` → 63 passed
- `py -3 -m pytest -q tests/test_mic_picker.py tests/test_pause_hotkey.py tests/test_pause_hotkey_cue.py tests/test_quit.py tests/test_app.py tests/test_silence_refire.py` → 90 passed
- Full suite `py -3 -m pytest -q` → 536 passed, 2 skipped (no typecheck config in the project)

## Per-finding replies

- **major** — `apply_settings` lost reconnect when the run ended during the apply: **fixed** (above), with the barrier test the auditor asked for.
- **minor** — `sounddevice` unpinned in `requirements.txt`: **not changed**. It is a dependency change, outside the item's SCOPE and forbidden by the builder law; the installed/frozen build is 0.5.6 and the API is cited at `listener.py:578`. Flagged for the Architect.
- **minor** — `tests/test_smooth_meter.py` edited though not in SCOPE: **kept**; test-only allow-list for the new kwarg, no product behaviour, no new tests lost.

## LESSONS PROPOSED

- A settings apply and a microphone disconnect race on the same flags: `apply_settings` cancels the poll on entry, so the "run ended during the apply" outcome needs its own re-arm, keyed on the state captured at entry — not on what survived (`controller.py:820-830, 878-885`).

REGRESSION: V323_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py
DONE 73d2da6
