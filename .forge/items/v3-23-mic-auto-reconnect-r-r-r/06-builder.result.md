Implemented the two remaining audit findings on top of the record-branch transplant.

**What changed**
- `controller.py:318-346` (`start_listener`): after restoring `_allow_reconnect`/`_recoverable_error` for a refused start over a winding-down recoverable run, the poll is now armed immediately (`_arm_reconnect_locked(self._listener_thread)`) under `_run_lock`. It no longer relies on the run's `_note_end` seeing the flags — that thread may finish inside the refusal gap, before the restore.
- `controller.py:1000-1052` (`refresh_input_devices`): captures `was_recoverable` as well as `was_reconnecting` and restores/re-arms for either on the raising-seam path, the failed-restart path and the refused-`_stop_locked` early return that previously skipped the restore.
- `tests/test_mic_auto_reconnect.py`: added `test_V323_REG_try_again_when_the_refused_run_ends_keeps_the_poll_armed` and `test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed` (barrier-driven, injected seams, `close_controller` in `finally`, fake `_stop_locked` mirrors the real clear-before-join contract). `WindDownListener` got the real listener's `stop_event` attribute so teardown budgets do not raise.

**Test radius**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 14 passed, 8 deselected.
- `tests/test_mic_auto_reconnect.py` → 22 passed.
- Radius (`test_mic_auto_reconnect`, `test_smooth_meter`, `test_controller`, `test_tray`, `test_mic_picker`) → 94 passed; `test_window.py` → 20 passed.
- Whole suite → 549 passed, 2 skipped (764 s).
- Fail-before (temp archive of `00d4bd8` + my changed test file): both new tests fail by assertion (`a run ending in the refusal gap disarmed auto-reconnect for good` / `a refused refresh stop disarmed auto-reconnect for good`).

**Per-finding replies**
- major — `start_listener` wind-down/"Try again" race: FIXED (`controller.py:346`, arm in the restore; verified by the new refusal-gap test that fails at base).
- minor — `refresh_input_devices` restored only `was_reconnecting`: FIXED at all three paths incl. the refused-stop early return (`controller.py:1019-1052`), pinned by the new refresh-refusal test.
- minor — `test_a_permanent_error_never_starts_the_reconnect_loop` pre-fix vacuous: accepted as already covered by the real-`Listener` permanent-error pin added in the previous round; unchanged.

## LESSONS PROPOSED
- A restore of reconnect policy flags must ARM in the same critical section; a winding-down run's `_note_end` can already have run inside the refusal gap, so "it will arm later" is a lost wakeup (controller.py:329-346 vs 1047-1075).
- A refresh/pause path that cancels the poll on entry must restore flags on EVERY early return (refused stop, raising seam, failed restart), or the poll is silently lost.
- [runner] Fail-before on a `RE-RUN` must copy the changed test file onto the round's base (`00d4bd8`); a bare `git archive` of the base has none of the new tests and deselects everything.

REGRESSION: tests/test_mic_auto_reconnect.py V323_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 337d121
