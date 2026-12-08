Applied only the `was_reconnecting` re-arm fix on top of the reused `73d2da6a` work (cherry-picked onto `dev`).

**What changed**
- `controller.py`:
  - `apply_settings()` now captures `was_reconnecting` before `_cancel_reconnect_locked()`, widens the re-arm branch to `(was_listening or was_reconnecting) and not self._closed`, restores `_recoverable_error` for a waiting poll, and re-arms **only after** releasing `_toggle_lock` and joining the cancelled poll — re-checking `_allow_reconnect`/`_recoverable_error`/`_closed`/`not listening` under `_run_lock`. The `settings.save` `OSError` early return also re-arms a waiting poll.
  - `refresh_input_devices()` same capture/join/re-check/re-arm, so opening the device picker no longer leaves `state=error, reconnecting=False` forever.
  - No replacement poll is spawned before the old `vcv-reconnect` thread exits; a concurrent Pause / “Try again” / `exit()` wins over the re-arm.
- `tests/test_mic_auto_reconnect.py`: new parametrized `V323_REG` test covering UI-only apply, full apply (mic change) and `refresh_input_devices()` while reconnecting, with `threading.Event` barriers (no fixed sleeps), exactly one new listener start, no duplicate/leaked `vcv-reconnect`, plus the paused-after-`stop_listener()` negative case.
- No other files touched (verified `.forge/**` untouched; only runner-owned dirt remains).

**Test radius**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 4 passed, 8 deselected.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` → 85 passed.
- Full suite `py -3 -m pytest -q` → 539 passed, 2 skipped.

## LESSONS PROPOSED
- Re-arm logic after `_cancel_reconnect_locked()` must key on a `was_reconnecting` captured BEFORE the cancel and restore `_recoverable_error`; the cancel clears both flags (measured stuck `state=error` in a temp copy).
- Spawn the replacement `vcv-reconnect` only after joining the cancelled one and re-checking the policy flags under `_run_lock`, so a concurrent Pause / Try again / exit is never overridden.

REGRESSION: test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 72f9cb1
