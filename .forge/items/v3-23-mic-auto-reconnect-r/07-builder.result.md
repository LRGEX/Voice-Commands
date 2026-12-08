## What changed

**`controller.py`** (3 targeted fixes, no refactors):
1. `apply_settings()` — `settings.save()` `OSError` early return now restores `_allow_reconnect`/`_recoverable_error` and sets `rearm` (previously skipped the only re-arm block → permanent `state=error`, no poll).
2. `refresh_input_devices()` — a raising `_reinitialize_audio_seam()` / `_input_device_names_seam()` now restores the same flags and `rearm` before re-raising; the caller still sees the exception exactly as before.
3. `_note_end()` — no longer nulls `_listener_thread` while its own thread is still alive (it still has to call `_notify`). The poll's busy check / `prior` join can therefore never call `reinitialize_audio()` under a live listener.

**`tests/test_mic_auto_reconnect.py`** — 3 new barrier tests (all named `V323_REG` so the mandated `-k V323_REG` selector proves them):
- apply save-`OSError` while reconnecting → poll stays armed, exactly one auto-restart when the mic returns;
- raising refresh seam while reconnecting → poll stays armed, restart happens after the seam recovers;
- live-thread invariant: a subscriber blocks the listener's final `_notify`; asserts the thread handle is still live and `reinitialize_audio()` never runs under it.

## Per-finding replies (correction round)

- **major** `apply_settings` save-`OSError` disarms permanently → **fixed** (flags restored on that early-return path) + test.
- **major** `refresh_input_devices` raising seam disarms permanently → **fixed** (try/except restores flags, re-raises) + test.
- **major** re-init under a live listener thread (flaky regression) → **fixed** in `_note_end` (handle kept until the thread exits) + deterministic test.
- **minor** no test for the early-return paths → **fixed**: two new tests above.
- **minor** `tray.py` untouched → no change needed (behavior comes from `status_text`, as the audit notes).

## Test radius
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 7 passed (×3 consecutive runs).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` → 88 passed.
- Full suite: `py -3 -m pytest -q` → 542 passed, 2 skipped (565 s). No typecheck configured.

## LESSONS PROPOSED
- Cancel-then-rearm must restore the policy flags on EVERY exit path (early `return`/exception), not only success: `_cancel_reconnect_locked` clears them, so the re-arm guard is false on the failure branches (controller.py:826,837,969).
- Never infer "previous thread exited" from a handle the thread itself nulls before its last `_notify`: keep `_listener_thread` set until the thread dies and let the poll's busy check / `prior` join be the gate (controller.py:1001,1099).

REGRESSION: test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 644a968
