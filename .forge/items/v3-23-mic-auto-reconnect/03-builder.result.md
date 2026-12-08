What changed
- `listener.py`: `sd.PortAudioError` on open or mid-run is now classified `"recoverable": True` (only while `stop_event` is unset); a real `RawInputStream` that dies silently is detected via `finished_callback` (sounddevice.py:936-948) and `.active` (sounddevice.py:1022-1035) on each `queue.Empty` tick. Permanent failures (missing model / no enabled command / no known phrase) stay plain. `_IterableSource` path, chunking, level meter and silence re-fire are unchanged.
- `controller.py`: injectable `reinitialize_audio` / `list_input_devices` / `reconnect_interval` seams (resolved in the body, L67); `snapshot()["reconnecting"]`; ONE daemon `vcv-reconnect` poll armed from BOTH the error handler and `_note_end` (the measured racy order), with `_allow_reconnect` gate. Cancellation in `stop_listener`/`toggle`/`apply_settings`/`refresh_input_devices`/`start_listener`/`exit` sets the cancel Event under `_run_lock`, joins only after releasing `_toggle_lock` (the deadlock trap), and re-checks the cancel inside the lock before restart. `status_text`/`tooltip` render "Waiting for microphone…".
- `window.py`: Activity error banner (keeping Try again) and header subtitle show "Waiting for microphone…" while reconnecting.
- `tests/test_mic_auto_reconnect.py` (new, 5 tests, Event barriers, injected seams, one module-scoped `StatusWindow` on `shared_root`) covers (a)–(e); `tests/test_smooth_meter.py`'s stream allow-list now accepts `finished_callback` (it rejected the new real argument).

Test radius
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → 5 passed.
- Packet radius (listener, controller, activity, tray, mic_picker, pause_hotkey, pause_hotkey_cue, quit, app, window, silence_refire) → 164 passed.
- Full suite after the fix → 532 passed, 2 skipped (one earlier run exposed only the `test_smooth_meter` allow-list, fixed and re-verified).
- `REGRESSION-CMD` re-run → 1 passed, 4 deselected.

## LESSONS PROPOSED
- A controller feature keyed on "which error ended the run" must be armed from BOTH the 0.25 s event dispatcher and the listener's `finally`; the measured order varies (evidence: both sites are required by the new tests, and v3-23's race repro shows `paused/ended` before `error`).
- A fake stream/allow-list test that enumerates `RawInputStream` kwargs fails the moment a real API argument is added; add `finished_callback` to the allow-list and pin it callable (tests/test_smooth_meter.py).

REGRESSION: test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py
DONE 5cfcaa4
