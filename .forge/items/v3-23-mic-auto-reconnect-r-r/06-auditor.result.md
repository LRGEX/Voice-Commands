## Q1 — Does it fix the item?

Claim: recoverable mic loss detected, controller polls until mic returns, cancel on pause/exit, UI/tray show the waiting line.

Core classification and poll: PASS.
- `listener.py:428-437` marks only `sd.PortAudioError` recoverable and only while `stop_event` is unset; the permanent paths (missing model, no enabled command, no known phrase) stay on the plain `except Exception`. `listener.py:376-383` + `_stream_dead` (`:444-456`) cover an unexpected stream end; `finished_callback` is wired at `:578-585`. The installed sounddevice 0.5.6 contract checks out (`sounddevice.py:936-948`, `:1022-1038`).
- The one-poll loop, single-thread guard, cancel+join on `start_listener`/`stop_listener`/`toggle`/`exit`, and UI strings (`window.py:3704`, `:4024-4035`; tray via `status_text`/`tooltip`, `controller.py:224-226,235-245`) are present. Scope is clean: only `controller.py`, `listener.py`, `window.py`, the new test, and the one allow-list/assert edit in `test_smooth_meter.py`; `tray.py` needs no change because it renders `controller.tooltip`.

A recoverable error + `apply_settings` window is NOT fixed (major, see Q2): `controller.py:889-891` clears `_recoverable_error` when `listening` is still true, and `:897-902` restores it only for `was_reconnecting`; `_cancel_reconnect_locked` (`:1075-1077`) already cleared it. A run whose error event was dispatched but whose `_note_end` has not yet run is therefore disarmed and never re-armed.

Tests run (independent):
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 7 passed; 10 consecutive runs → 10/10 green (4.70–5.14 s).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → 34 passed.
- `py -3 -m pytest -q tests/test_controller.py tests/test_tray.py tests/test_mic_picker.py` → 53 passed.

Fail-before (`04-failbefore.result.md`): 7 `V323_REG` failures at `1f798bcc`, all assertion failures; the base listener genuinely never notices the killed fake stream (`test...:683`), so it fails for this defect. The four `listener_threads()` races are fixed with `wait_until` at `:240/:554/:616/:654`; remaining bare checks (`:233,:252,:443,:460`) are absence assertions after a completed wait/join, not the same race.

Deterministic probe (`/tmp` script, repo untouched) that reproduces the remaining hole:
- start a listener that emits `{"type":"error",...,"recoverable":True}` then blocks before returning (models "error dispatched, `_note_end` not run yet" — the same thread-scheduling window the builder's own comment calls racy);
- `controller.apply_settings(ui-only)` in that window; then release.
- Result: `state='error' reconnecting=False listening=False reinit=0`, no `vcv-reconnect`/`vcv-listener` thread, and the device seam is never called even after the mic is reported back.

Test quality: no real mic/`reinitialize_audio`; `FakeStream`/`FinishedStream`/`MicSeams` model the measured contract (active/finished_callback, injected seams); module-scoped `StatusWindow` on `shared_root`, `close_controller()` teardown. Minor: the `04-failbefore` file has no `NEW-TESTS-CMD` section, so the 8 non-`V323_REG` tests were never fail-before-checked (their pre-fix mode is feature absence, but that is unverified evidence, not a defect of the code). `FinishedStream` accepts any kwargs, but `test_smooth_meter.py`'s allow-list + callable pin plus the verified installed API cover the real contract.

## Q2 — Findings

- **major** `controller.py:889-902` + `:1075-1077` — if a recoverable error is dispatched while the listener thread is still winding down and `apply_settings` runs in that window, the policy flags are cleared and never restored (the `if self.listening` branch even sets `_recoverable_error = False`); the controller stays `state=error, reconnecting=False` forever with no poll. Reproduced deterministically (probe above). Violates AC2's "recoverable end while not paused enters reconnecting" and the item symptom.
- **minor** same root: `start_listener()` ("Try again") in that window is refused on the still-live previous thread (`:323-330,352-355`) and also leaves the retry disarmed (the earlier auditor's edge; unchanged).
- **minor** auto-restart uses `_start_locked()` (`:1138`) without `_apply_hotkey`; acceptable since a restart does not change the registration.
- **minor** the re-init seam runs under `_toggle_lock` (`:1124-1136`, `refresh_input_devices :985`), briefly blocking start/stop; same order as the existing refresh path.

No scope creep, no weakened/deleted tests, no new deps, no protection violations.

## LESSONS PROPOSED
- Cancel-then-rearm helpers must not clear `_recoverable_error` without remembering it: an error event dispatched just before the cancel is never re-delivered, so `apply_settings` in that window leaves `state=error` forever (`controller.py:1075-1077,889-902`; deterministic probe).
- Blanket fail-before (`-k V323_REG`) leaves a file's other new tests unchecked: record a NEW-TESTS-CMD run for them or state explicitly that their before-mode is feature absence (`04-failbefore.result.md` has no such section).

VERDICT: REJECT: major — a recoverable error dispatched before `_note_end` plus `apply_settings` permanently disarms auto-reconnect (state=error, no poll), reproduced deterministically
