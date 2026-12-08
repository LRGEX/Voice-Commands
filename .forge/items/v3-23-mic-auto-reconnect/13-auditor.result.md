**Auditor 13 (fresh) — v3-23-mic-auto-reconnect, diff b340a16..73d2da6 (full item change 83de5df..73d2da6)**

## Q1 — Does it fix the item?

**Main defect: PASS.** Root cause verified from code, not messages.
- `listener.py:373-381` turns a dead real stream (`finished_callback` set at `listener.py:578-586`; `active is False`) into `sd.PortAudioError` while `stop_event` is clear; `listener.py:428-438` emits exactly one `{"type":"error", ..., "recoverable": True}` (only when not user-stopped) and `finally` still emits `stopped`. Permanent errors stay on the plain `except Exception` path (`listener.py:439-440`).
- `controller.py:1151-1163` + `controller.py:974-984` arm the single `vcv-reconnect`; `_reconnect_loop` (`controller.py:1042-1092`) joins `prior` before `_reinitialize_audio_seam()`, holds `_toggle_lock` across re-init/devices/`_start_locked`, re-checks cancel/closed, swallows seam exceptions. `start_listener` (`controller.py:323-331`), `stop_listener` (`controller.py:420-431`), `toggle` (`controller.py:463-471`), `exit` (`controller.py:498-508`) cancel under `_run_lock` and join after releasing `_toggle_lock`; `_closed` is set under the lock first.
- UI/tray: `window.py:3704-3706` subtitle, `window.py:4027-4032` banner with `retry: True`; tray follows `controller.status_text` (`controller.py:224-226`, `tray.py:116,132`).

**The new apply-time re-arm fixes the previous audit major** (`controller.py:818-885`): a run that dies inside `settings.save` now re-arms. Verified: the new test fails at b340a16 with `"a disconnect during apply left the controller in STATE_ERROR for good"` and passes at 73d2da6.

**But AC2 still leaks on a sibling path — FAIL.** Both `apply_settings` and `refresh_input_devices` call `_cancel_reconnect_locked()` on entry (`controller.py:823`, `controller.py:933`), which permanently clears `_allow_reconnect`/`_recoverable_error` (`controller.py:1006-1017`). The re-arm only covers `self.listening` or `was_listening` (`controller.py:869-885`); while *reconnecting* `listening` is False and `was_listening` was captured before the cancel, so neither branch fires. `refresh_input_devices` (`controller.py:920-951`) has no re-arm at all. The user never paused, yet a routine settings save/refresh while the mic is away kills the poll, leaving `state=error`, `reconnecting=False` forever — exactly the item's symptom. Reproduced in a throwaway `git archive` copy under `%TEMP%` (removed), injecting the same seams as the test suite:
- disconnect → waiting → `apply_settings(UI-only)` → `(True, None)`; after mic returns: `reconnecting=False listening=False state=error allow=False recoverable=False`, no restart after 3 s.
- disconnect → waiting → `refresh_input_devices()` → `([], None)`; same stuck state, no restart after 3 s.
This is the natural path a user takes after unplugging a mic (open Settings / refresh the device list / change theme).

## Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **1 passed** (fail-before `12-failbefore.result.md`: fails on 83de5df at the first `snapshot()["reconnecting"]` boolean, not a load error).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → **28 passed**.
- `py -3 -m pytest -q tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_activity.py` → **54 passed**.
- New test alone at b340a16 (temp copy): **1 failed**, intended assertion.

## Test-quality note
Fakes model the measured contract: `FakeStream.active` mirrors `sounddevice.py:1022-1035`; `FinishedStream` drives the real `finished_callback`; `OpenFailListener` raises the real `sd.PortAudioError` through the real `run()`; `MicSeams` records listener liveness at re-init. All barriers are `threading.Event`, teardown is `close_controller()`, UI uses one module-scoped `StatusWindow`/tray on `shared_root` (L68). `NEW-TESTS-CMD` output in `12-failbefore.result.md` covers both copied test-bearing files; each new test fails pre-fix for its own reason. No accept-anything external fake.

## Q2 findings
- **major** — auto-reconnect is silently disarmed by `apply_settings` (`controller.py:823,869-885`) and `refresh_input_devices` (`controller.py:933,950`) while the user is merely *waiting* for the mic, not paused; `state=error` sticks and only "Try again" recovers (probe above). Fix: include `was_reconnecting`/a pending recoverable state in the re-arm, and re-arm in `refresh_input_devices` when the controller was reconnecting (or has a recoverable error) and is not closed/paused.
- **minor** — `tests/test_smooth_meter.py` changed outside the item's SCOPE list; test-only allow-list kwarg, no behaviour change.
- **minor** — `requirements.txt` leaves `sounddevice` unpinned while `finished_callback` is a 0.5.x API; an older install turns a recoverable mic loss into a permanent `TypeError`.
- No protection violations, no new deps, no `CLAUDE.md`/`.forge/**` edits, no real-stream/paid calls in tests.

## LESSONS PROPOSED
- Applying/refreshing settings cancels the reconnect poll; re-arm must also cover `was_reconnecting` (not just `was_listening`), or the item's symptom returns on the natural "unplug → open Settings" path (`controller.py:823,933`; reproduced: `reconnecting=False, recoverable=False` after a successful apply/refresh).

VERDICT: REJECT: major — apply_settings/refresh_input_devices while reconnecting permanently disarms auto-reconnect, leaving state=error until a manual click (AC2 violated; reproduced in a temp copy)
