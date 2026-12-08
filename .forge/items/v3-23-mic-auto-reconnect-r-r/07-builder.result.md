**What changed**
- `controller.py` — `apply_settings()` now captures the recoverable-error flag and the live run handle *before* the entry-time `_cancel_reconnect_locked()` clears them, and hands the flag back when that **same** winding-down run survives the apply (a restarted run still inherits nothing, `_start_locked` reset stands). Its own `_note_end` then arms the poll. `start_listener()` ("Try again") in the same window now also hands the flag back when the start is refused because the previous run is still alive (audit minor, same root). No other behaviour touched; `_start_locked()` ordering unchanged.
- `tests/test_mic_auto_reconnect.py` — added a deterministic `WindDownListener` (emits `{"error", "recoverable": true}` then blocks before `run()` returns) + `make_wind_down_controller`, and two `V323_REG` tests: apply-during-wind-down and Try-again-during-wind-down. No real mic / real `reinitialize_audio`.

**Test radius** (all exit 0)
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 9 passed; **10 consecutive runs → 10/10 green** (5.01–5.68 s).
- `tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 36 passed.
- `tests/test_controller.py tests/test_tray.py tests/test_mic_picker.py` → 53 passed.
- `tests/test_window.py` → 20 passed.
- Full suite `py -3 -m pytest -q` → **544 passed, 2 skipped** (9m28s).

**Per-finding replies (correction round)**
- **major** `controller.py:889-902` + `:1075-1077` — **fixed**: the flag is restored, not re-cleared, for the surviving run; the audit's deterministic probe now ends in `reconnecting=True` and auto-restarts.
- **minor** `start_listener()` refused in the same window — **fixed**: the pending recoverable error is handed back, `_note_end` arms the poll.
- **minor** auto-restart via `_start_locked()` without `_apply_hotkey` — **not changed**: a restart keeps the same registration; no hotkey change.
- **minor** re-init seam runs under `_toggle_lock` — **not changed**: same order as the pre-existing refresh path; changing the locking is outside this defect.
- **minor** (evidence) `04-failbefore` has no `NEW-TESTS-CMD` — **addressed**: both new tests carry `V323_REG`, so `REGRESSION-CMD` runs them all; no other new test exists.
- Earlier race at `:240` remains fixed (`wait_until` at `:240/:554/:616/:654`); verified by the 10-run loop.

**External API citations (for the fresh auditors)** — unchanged from `644a968f`, no new API in this commit: sounddevice 0.5.6 installed at `%APPDATA%\Python\Python312\site-packages\sounddevice.py` — `finished_callback` `:936-948`, `RawInputStream.active` `:1022-1038`, `PortAudioError` raised on open. Fakes `FakeStream`/`FinishedStream` mirror those (`active`, `finished_callback`, context manager).

## DOCS FOR ARCHITECT
- The wind-down window (error dispatched, `_note_end` not yet run) is now covered by two tests; `_cancel_reconnect_locked` still clears the policy flags on entry to every cancel path — callers that want to resume must hand them back (apply/refresh/start do).

## LESSONS PROPOSED
- The policy flag a cancel clears must be read *before* the cancel and restored for the SAME run (guard by listener identity) — `apply_settings` kept `_allow_reconnect` but the cancel had already cleared `_recoverable_error`, so the fix was a no-op until restored (`controller.py:836-847,905-913`).
- A refusal path ("Try again" while a run winds down) must leave the pending recoverable error armed; `not self.listening` is the wrong guard during a wind-down (listening is still True).

REGRESSION: test_V323_REG_apply_during_the_wind_down_window_keeps_the_poll_armed
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE b989242
