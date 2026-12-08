## Q1 — Does it fix the item?

**Main defect: PASS.** Root cause re-verified from code:
- `listener.py:578-586` wires `finished_callback`; `listener.py:441-455` (`_stream_dead`) treats `finished`/`active is False` as dead while `stop_event` clear; `listener.py:371-385` raises one `sd.PortAudioError`; `listener.py:428-438` emits `{"type":"error",...,"recoverable":True}` only when not user-stopped, `finally` still emits `stopped`; permanent errors take the plain `except` path (`listener.py:439-440`). The `_IterableSource` path is untouched.
- `controller.py:974-984` + `1151-1173` arm the single `vcv-reconnect`; `_reconnect_loop` (`1042-1096`) joins `prior`, holds `_toggle_lock` around re-init/devices/`_start_locked`, re-checks cancel/closed, swallows seam exceptions (`1070-1073`). Cancellation under `_run_lock` with join after `_toggle_lock` (`420-431`, `463-471`, `498-508`); one `vcv-reconnect` max via `_arm_reconnect_locked`.
- UI/tray: `window.py:3701-3706`, `4024-4038`, `controller.py:223-226`, `tray.py:116-119`.

**The new commit's claim: PASS** — `was_listening` (`controller.py:822`) re-arms in the final block (`877-885`); the new test fails pre-fix at exactly that assertion.

**AC2 still leaks on a sibling path: FAIL (independently reproduced).** `apply_settings` (`controller.py:823`) and `refresh_input_devices` (`controller.py:933`) call `_cancel_reconnect_locked()` on entry, which clears `_allow_reconnect`/`_recoverable_error` (`1006-1017`). While *reconnecting*, `listening` is False and `was_listening` was captured before the cancel, so neither re-arm branch (`869-885`) fires; `refresh_input_devices` has no re-arm at all. Probe in a throwaway temp copy of HEAD (removed) with the suite's own injected seams:
- disconnect → waiting → `apply_settings(UI-only)` → `(True,None)`; after mic returns: `state=error reconnecting=False listening=False`, no restart after 3 s.
- disconnect → waiting → `refresh_input_devices()` → `([],None)`; same stuck state, no restart after 3 s.

This is the natural "unplug → open Settings/refresh the mic list" path; the user never paused, yet auto-reconnect is permanently disarmed — the item's symptom, and the very fix (`was_listening`) does not cover `was_reconnecting`.

## Test commands + results (temp archive of HEAD, no repo writes)
- `pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **1 passed**; `12-failbefore.result.md` shows it fails at 83de5df on the `reconnecting` boolean (not a load error).
- `pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` → **82 passed**.
- New test copied onto a `git archive b340a16` tree → **1 failed**: `"a disconnect during apply left the controller in STATE_ERROR for good"` (targeted, not a tautology).

## Test-quality note
Fakes model the measured contract: `FakeStream.active` mirrors installed `sounddevice.py:1022-1035`; `FinishedStream` drives the real `finished_callback`; `OpenFailListener` raises the real `sd.PortAudioError` through the real `run()`. Barriers are `threading.Event`s, teardown `close_controller()`, one module-scoped window/tray on `shared_root` (L68). No accept-anything fake. **Coverage gap**: no test for apply/refresh while *reconnecting* — the case above.

## Q2 findings
- **major** — `apply_settings` and `refresh_input_devices` while reconnecting permanently disarm auto-reconnect (`controller.py:823,933`; re-arm only covers `listening`/`was_listening` at `869-885`); reproduced: `state=error, reconnecting=False`, no restart when the mic returns. Fix must include `was_reconnecting` (and a re-arm in `refresh_input_devices`) or the item's symptom persists on the common unplug→Settings path.
- **minor** — `tests/test_smooth_meter.py` edited outside the item's SCOPE list (test-only allow-list kwarg; no behavior change).
- **minor** — `requirements.txt` leaves `sounddevice` unpinned while `finished_callback` is a 0.5.x API.
- No protection violations, no real-stream/paid calls, no `CLAUDE.md`/`.forge/**` edits, no new deps.

## LESSONS PROPOSED
- Re-arming a reconnect poll after a settings/refresh call must key on `was_reconnecting` as well as `was_listening`: while waiting for the mic `listening` is False, so a captured pre-cancel flag is the only evidence (`controller.py:822-823,933`).

VERDICT: REJECT: major — apply_settings/refresh_input_devices while reconnecting permanently disarm auto-reconnect, leaving state=error until a manual click (reproduced; AC2 intent violated)
