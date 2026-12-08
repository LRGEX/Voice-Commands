```
ITEM / TIER
v3-23-mic-auto-reconnect-r · TIER 1 · code · risk high (re-run; reuse 73d2da6, fix only the apply/refresh disarm)

SYMPTOM
MEASURED on a `git archive` copy of `escalated/v3-23-mic-auto-reconnect` (= 73d2da6) in OS temp (removed), the suite's own seams (FakeStream/DropListener/MicSeams, `reconnect_interval=0.02`, threading.Event barriers):
- disconnect → waiting → `apply_settings(UI-only)`: `APPLY RESULT: (True, None) listening=False reconnecting=False`; after the mic reappears (`list_devices` returns the name) 1.5 s later: `listening=False reconnecting=False state='error' msg='audio input stream stopped unexpectedly' reinit_calls=0` → never polls again (`AssertionError: no auto-restart after apply`).
- disconnect → waiting → `refresh_input_devices()`: `([], None) listening=False reconnecting=False`; mic back → `state='error' reconnecting=False listening=False reinit_calls=1` (its own re-init) → `AssertionError: no auto-restart after refresh`.
The rest of AC1/AC2/AC3 passes on that commit (`py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 28 passed; V323_REG passed).

ROOT CAUSE
`controller.py:822-823` (73d2da6): `was_listening = self.listening` then `pending = self._cancel_reconnect_locked()` — while reconnecting `listening is False`, and `_cancel_reconnect_locked` (1006-1017) clears `_allow_reconnect`/`_recoverable_error`. The re-arm block only covers live/paused-during-apply runs: `if self.listening:` (870) / `elif was_listening and not self._closed:` (877), and the nested `if self._recoverable_error` (884) is already cleared. `refresh_input_devices` (920-951) cancels at 933 and has no re-arm at all. MEASURED: the probe above shows the poll permanently disarmed though the user never paused (AC2 violated).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `apply_settings` (controller.py:820-885): capture `was_reconnecting = self.reconnecting` beside `was_listening` BEFORE the cancel; widen the branch to `elif (was_listening or was_reconnecting) and not self._closed:` and, when `was_reconnecting`, restore `_recoverable_error = True` before `_arm_reconnect_locked()`.
- `refresh_input_devices` (controller.py:920-951): capture `was_reconnecting` before the cancel; after `names`/`failed` (still inside `_toggle_lock`) do `if was_reconnecting and not self._closed and not self.listening: _allow_reconnect = True; _recoverable_error = True; _arm_reconnect_locked()`.
- Do NOT touch `start_listener`/`stop_listener`/`toggle`/`exit`/`_arm`/`_reconnect_loop`/`listener.py` — they already cancel or re-arm correctly.
- REGRESSION: add to `tests/test_mic_auto_reconnect.py` and name it to match the required selector, e.g. `test_V323_REG_apply_and_refresh_while_reconnecting_keep_the_poll_armed` (parametrized UI-only / full apply + one refresh case): after the disconnect wait `reconnecting is True`, call apply/refresh, assert `reconnecting is True` and `listening is False`, then `seams.present.set()` and assert `listening is True` / `reconnecting is False` / exactly one new start. Run: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`.
- Fail-before is against 73d2da6 (dev has none of the reconnect code): my probe fails there by assertion (`no auto-restart after apply/refresh`), not by load error. Files: `controller.py`, `tests/test_mic_auto_reconnect.py` only.
- Suites that must stay green: the new file + `tests/test_smooth_meter.py` (28), plus `tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` (measured 73 passed with the fix applied in temp).

ALTERNATIVES CONSIDERED
- Skip the cancel on entry when no stop/restart is needed: rejected — `refresh_input_devices` always re-inits PortAudio and must not race the poll's own `reinitialize_audio`; `apply_settings` can stop/start, so the poll must be parked first.
- Let the poll re-arm itself after a cancel (retry loop watching `_allow_reconnect`): rejected — cancellation must be final for pause/exit/Try again; a self-resuming poll would fight the user.
- Reuse `_recoverable_error` alone (no `was_reconnecting`): rejected — `_cancel_reconnect_locked` clears it moments earlier, so the flag is always False in the re-arm block (measured: this is exactly why the 73d2da6 `if self._recoverable_error` never fires).

RISK / BLAST RADIUS
Re-arm only fires when the controller WAS reconnecting and is not closed and not listening, so: user Pause (`toggle`/`stop_listener`/hotkey) clears `reconnecting` before any apply → still final; `exit()` sets `_closed` first → no new thread; "Try again" (`start_listener`) cancels and wins. `set_command_enabled` routes through `apply_settings`, so it inherits the re-arm (desired). Must NOT change: permanent errors never arm (flag stays False), one `vcv-reconnect` max (`_arm` idempotent), `reinitialize_audio` never under an open stream (poll still joins `prior`), STATE_* invariants and the UI/tray strings.

QUESTION FOR ARCHITECT
Should the new was_reconnecting test be named with the `V323_REG` prefix (as proposed) so the mandated REGRESSION-CMD `-k V323_REG` actually proves this fix, instead of only the NEW-TESTS-CMD fail-before run?

## LESSONS PROPOSED
- A re-arm after `_cancel_reconnect_locked()` must capture `was_reconnecting` BEFORE the cancel and restore `_recoverable_error`: the cancel clears both flags, so a re-arm keyed on them (controller.py:822-884, 933) silently never fires (measured stuck `state=error` in a temp copy).
```

