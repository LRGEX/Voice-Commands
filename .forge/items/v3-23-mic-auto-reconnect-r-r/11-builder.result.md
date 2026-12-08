Reproduced and fixed the audit's major finding.

## What changed
- **`controller.py:919-934`** — `apply_settings`'s final block: when the listener run ends **inside** `settings.save` (after the entry cancel cleared both policy flags), restore `_recoverable_error` when the cancelled run had reported a recoverable error (`was_recoverable`), not only when `was_reconnecting`. Previously the identity guard (`self._listener is current`) could not fire once `_note_end` had nulled it, leaving `state=error, reconnecting=False` with no poll.
- **`tests/test_mic_auto_reconnect.py`** — new test `test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed`: patched `settings.save` releases the winding-down run and waits for its thread to exit **before** the real save, covering the ordering the audit flagged (no real mic, injected seams, Event barriers).

## Test radius results
- New test pre-fix: `1 failed` (reconnecting stays False) → post-fix `18 passed` for the whole file.
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` ×10 consecutive: **10/10 exit 0**.
- Radius (`test_mic_auto_reconnect.py`, `test_smooth_meter.py`, `test_controller.py`, `test_tray.py`, `test_window.py`, `test_mic_picker.py`): **110 passed**.
- Full suite `py -3 -m pytest -q tests`: **545 passed, 2 skipped** (542.7 s).

## Per-finding replies (correction round)
- **major `controller.py:919-929` (+`:841-843`)** — FIXED: `if was_reconnecting or was_recoverable: self._recoverable_error = True` in the "no successor" branch; deterministic new test reproduces the exact probe and now arms `vcv-reconnect` and restarts once the device returns.
- **minor (test coverage, same root `tests/...:709-786`)** — FIXED: the new test covers the second ordering (run ends *inside* the apply save), alongside the existing "run survives the apply" test.
- No scope creep: delta is 1 predicate + the new test; no product file beyond `controller.py`, no test weakened/deleted, no deps.

## NOTES
- No new external API calls in this delta. For fresh-auditor completeness: `vcv-reconnect` product code from `644a968f` relies on `sounddevice.RawInputStream`'s `finished_callback` (installed `%APPDATA%\Python\Python312\site-packages\sounddevice.py:936-948`) and `active` (`sounddevice.py:1022-1035`); the existing fakes model both.
- `escaped` branch's bare `listener_threads()` assert at old `:240` was already converted to `wait_until` in `938ce6a`; remaining bare checks are `== 0` after a `reconnect_threads() == []` wait.

## LESSONS PROPOSED
- The wind-down hand-back keyed on listener identity dies when the run ends inside the caller's save: restore `_recoverable_error` whenever the cancelled run had reported one and no replacement started, regardless of identity.
- A regression test for a race must cover BOTH orderings of the competing threads (run survives the call / run ends inside the call); the one-sided version passed while the defect remained.

REGRESSION: test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG
DONE 6f86e14
