## Report — v3-23 mic auto-reconnect (correction round)

**What changed**
- `controller.py` (10 lines):
  - `apply_settings()`: after the restart decision, re-arm `_allow_reconnect` (and clear `_recoverable_error`) whenever the run survived the apply — a UI-only save no longer silently disables recovery (audit **major**, reproduced at `apply_settings` → `_cancel_reconnect_locked` `_allow_reconnect=False`, no restart to re-arm it).
  - `_reconnect_loop()`: the unreachable `busy` branch now `continue`s instead of abandoning the poll (audit **minor**).
- `tests/test_mic_auto_reconnect.py`:
  - new `OpenFailListener` test: `sd.PortAudioError` while **opening** the stream → `reconnecting=True`, reinit only after the run died, auto-restart when the mic returns (gate note 6 gap).
  - new `FinishedStream` fake `RawInputStream` test: `finished_callback` → `_stream_finished` → `_stream_dead` → one `recoverable: True` error (previously only "callable" was pinned).
  - new UI-only `apply_settings` + disconnect test proving the surviving run reconnects (audit major).
  - file now has 8 tests (5 original).

**Findings replied**
- major `apply_settings` disables reconnect: **fixed** + regression test.
- major gate-note-6 coverage (open failure, finished_callback): **fixed**, both paths tested.
- minor `busy` abandons poll: **fixed** (`continue`).
- minor stale `_recoverable_error` from a replaced run: **not fixed** — would require tagging Listener events with per-run identity (schema change beyond this defect's blast radius); not reproducible live and no existing test; the new `_note_end` arm site still only runs for the current run.
- minor `test_smooth_meter.py` allow-list touch: unchanged from the approved minimal edit, no assertion weakened.

**Test radius**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → 8 passed.
- `py -3 -m pytest -q tests/test_listener.py tests/test_controller.py tests/test_activity.py tests/test_tray.py tests/test_mic_picker.py tests/test_pause_hotkey.py tests/test_pause_hotkey_cue.py tests/test_quit.py tests/test_app.py tests/test_window.py tests/test_silence_refire.py tests/test_smooth_meter.py tests/test_settings.py` → 229 passed.
- Full suite `py -3 -m pytest -q` → 535 passed, 2 skipped (slow/PyInstaller), 0 failed.

## LESSONS PROPOSED
- A shared cancel helper that also flips a policy flag must be paired with a re-arm on every "subject survives" path (apply-without-restart); pin it with an apply-then-disconnect test.

REGRESSION: test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py
DONE b340a16
