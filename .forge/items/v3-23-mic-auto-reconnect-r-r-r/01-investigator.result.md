ITEM / TIER
`v3-23-mic-auto-reconnect-r-r-r` — TIER 1, KIND code, GATE-EFFORT high (re-run; record branch `escalated/v3-23-mic-auto-reconnect-r-r` = `6f86e14d`).

SYMPTOM
Working tree is `dev` (`d4832b7`): the whole feature is absent (`grep -n "reconnect\|recoverable" controller.py listener.py window.py tray.py` → no hits; `tests/test_mic_auto_reconnect.py` missing), so the re-run must build on the record branch. On a pristine OS-temp copy of `6f86e14d`: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **10 passed**; full file → **18 passed**. Scratch repro of the audit's cell (temp copy, injected seams, no real mic):
`APPLY RESULT: (False, 'could not save the settings: disk full')` / `SNAPSHOT RIGHT AFTER: {... 'state': 'error', 'reconnecting': False ...}` / `ARMED WITHIN 1s: False` / `RECONNECT THREADS: []` → listener-in-error forever, only "Try again" recovers.

ROOT CAUSE
1. **MEASURED** — `controller.py:841` captures `was_recoverable = self._recoverable_error` before the entry cancel (`:843`), but the save-`OSError` early return restores the policy flags only `if was_reconnecting:` (`controller.py:857`). Repro above entered exactly that cell: recoverable event already dispatched (`reconnecting is False`), run still winding down, save raises. Patching only `controller.py:857` to `if was_reconnecting or was_recoverable:` in the temp copy made the same scratch repro pass (`ARMED WITHIN 1s: True`, `vcv-reconnect` live). The successful-save sibling already checks both (`controller.py:932`).
2. **MEASURED** — real `Listener` permanent errors are correctly plain: no enabled command → `listener.py:336-338`, missing/bad model → generic `except Exception` `listener.py:436-437`, both put `{"type":"error","message":...}` with no `recoverable` (scratch real-`Listener` run: 2 passed). But no test pins it: appending `"recoverable": True` to the no-enabled-command event left `tests/test_mic_auto_reconnect.py test_controller.py test_activity.py test_command_aliases.py` **70 passed**; the only candidate (`test_a_permanent_error_never_starts_the_reconnect_loop`) uses the `PermanentListener` fake (`tests/test_mic_auto_reconnect.py:66-77`) that hard-codes the answer. My scratch real-`Listener` assertion failed under that mutation, and failed the bad-model case when the generic handler was mutated — so the proposed test discriminates both.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `controller.py:857`: `if was_reconnecting or was_recoverable:` (one line; `was_recoverable` is already in scope from `:841`). No other code change.
- `tests/test_mic_auto_reconnect.py`: add `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed` using `make_wind_down_controller` (`:195-230`); monkeypatch `settings.save` to release the run, `wait_until(listener_threads() == [])` then `raise OSError`; assert `apply_settings(...) == (False, "could not save ...")`, `wait_until(snapshot_flag)`, set `seams.present`, assert restart (`len(calls) == 2`), `close_controller` in `finally`. Barrier-only, no sleeps.
- Add `test_V323_REG_real_listener_permanent_errors_are_not_recoverable`: real `Listener` (a) `commands=[]` with the `model` fixture, (b) `model_path=<tmp empty dir>`; drain `events` and assert `"recoverable" not in event` for each. Both return before any stream opens (no microphone touched); bad path fails at `Model(self.model_path)` (`listener.py:330`).
- Keep green: `-k V323_REG` (10 → 12), whole `test_mic_auto_reconnect.py`, and the 110-test radius used by the prior audits (`test_mic_auto_reconnect test_smooth_meter test_controller test_tray test_window test_mic_picker`); `test_controller`/`test_activity` for `apply_settings` behavior.
- REGRESSION: `tests/test_mic_auto_reconnect.py` (`V323_REG`); run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` from repo root.

ALTERNATIVES CONSIDERED
- Move the flag restore into the shared `finally`/final block instead of widening `:857`: an early `return` skips it and a later re-arm could override a concurrent Pause; rejected.
- Prove permanent errors with another injected fake (`PermanentListener`): it already passes under the `listener.py` mutation, i.e. it pins the fake not the classifier; rejected.
- Classify by exception type in `controller._handle` instead of the event flag: changes the event contract and duplicates `listener.py` knowledge; rejected.

RISK / BLAST RADIUS
Only the `apply_settings` save-`OSError` return changes: it now re-arms when a recoverable error was recorded before the user's apply. Pause/`toggle`/`exit` still clear `_recoverable_error` via `_cancel_reconnect_locked`, so `was_recoverable` is False for a real pause; `_closed` is re-checked under `_run_lock`, and the join-before-rearm in `finally` still guarantees at most one `vcv-reconnect`. Must NOT change: permanent errors never polling, single-listener/one-poll invariants, `STATE_ERROR`/`STATE_PAUSED` semantics, UI/tray text. The new permanent-error tests are test-only.

QUESTION FOR ARCHITECT
The checked-out tree is `dev` and has none of the feature — confirm the builder applies these two patches on top of `6f86e14d` (record branch), not on `dev`.

## LESSONS PROPOSED
- `apply_settings` restores the reconnect policy on its save-`OSError` early return for BOTH `was_reconnecting` and `was_recoverable`; the wind-down flag is captured at `controller.py:841`, and testing only the successful-save order leaves the OSError order silently disarmed.
- A permanent-error test must drive the REAL `Listener` (no enabled command / bad `model_path`); a fake that omits `recoverable` cannot catch a `listener.py` mutation that adds it (70 existing tests stayed green under that mutation).
- [runner] A re-run's fail-before against `dev` only proves the feature is absent; the two remaining defects live on the record branch, so regression evidence must be run against `6f86e14d`.
