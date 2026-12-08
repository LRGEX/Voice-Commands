Implemented the re-run on `dev`: cherry-picked the five `escalated/v3-23-mic-auto-reconnect-r` commits (`ba1bb5d..644a968f`, product code unchanged), then fixed the test race.

**What changed**
- `tests/test_mic_auto_reconnect.py` only (commit `938ce6a`): the four post-restart listener-thread counts (`:240`, `:553`, `:614`, `:651`) now use `app_helpers.wait_until(lambda: len(app_helpers.listener_threads()) == 1)` instead of a bare `== 1` immediately after `controller.listening is True`. `_start_locked()` publishes `listening`/`reconnecting` before `thread.start()`, so the old assertion could observe 0 threads. The wait still fails if two listeners exist.
- No product file changed in this commit; `controller._start_locked()` ordering left untouched.

**Test radius**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` — 7 passed, 8 deselected; run 10 consecutive times: 10/10 green.
- Full suite `py -3 -m pytest -q` — 542 passed, 2 skipped, 0 failed (includes `test_smooth_meter.py`, `test_controller.py`, `test_tray.py`, `test_window.py`, `test_mic_picker.py`).

**External API citations (from `644a968f` product work, for fresh auditors)**
- `sd.RawInputStream(..., finished_callback=...)`: installed `sounddevice.py:936-948` (`%APPDATA%\Python\Python312\site-packages\sounddevice.py`) shows `finished_callback` is wrapped and registered via `Pa_SetStreamFinishedCallback`.
- `stream.active`: installed `sounddevice.py:1022-1032` documents `False` after `stop()`/`abort()` or a callback exception (device loss).
- `sd.PortAudioError`: raised/imported from the same installed package; listener classifies it at `listener.py:236`, `:428`.

**DOCS FOR ARCHITECT**
- No doc sentence became false; no `CLAUDE.md` / `.forge` edits made.
- The escalated product commits were replayed onto `dev` by cherry-pick because the working branch is `dev`; content matches `644a968f` plus the test-only race fix.

## LESSONS PROPOSED
- A state flag published before `thread.start()` is not the thread: always assert `len(listener_threads())` through `wait_until`, including in cleanup assertions after an asynchronous restart.

REGRESSION: V323_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 938ce6a
