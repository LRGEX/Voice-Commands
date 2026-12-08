# Spot check: v3-23-mic-auto-reconnect-r-r-r (2026-12-08)

Diff `d4832b7..337d121` inspected BEFORE reading audit/gate2 reports.

## Files reviewed
- `listener.py` (+49/-6): `sd.PortAudioError` emits `recoverable: True` only while `not self.stop_event.is_set()`; `finished_callback` + `.active is False` detect real mid-session mic disconnect cleanly; permanent errors (missing model, no enabled command, no known phrase) stay plain; `_IterableSource` untouched.
- `controller.py` (+437/-47): single daemon `vcv-reconnect` poll thread, injectable `reinitialize_audio` / `list_input_devices` / `reconnect_interval` seams, `_listener_thread` retained until exit so `reinitialize_audio()` never runs under a live stream, cancel + join outside `_toggle_lock` on `stop_listener` / `toggle` / `exit`, re-arm on `was_reconnecting or was_recoverable` across `apply_settings` / `refresh_input_devices` / refused `start_listener`, `reconnecting` in `snapshot()`, `status_text` = `"Waiting for microphone…"` (inherited by `tray.py`).
- `window.py` (+12/-2): header subtitle + Activity error banner show `"Waiting for microphone…"` while `snapshot["reconnecting"]` is True, keeping `"Try again"` intact.
- `tests/test_mic_auto_reconnect.py` (+1087), `tests/test_smooth_meter.py` (+5/-2): barrier-driven, injected seams, real-`Listener` permanent-error pin, one module-scoped `StatusWindow` on `shared_root` (`L68`).

## Verdict
**CLEAN — no leaks, no scope creep, no hacky workarounds.**
