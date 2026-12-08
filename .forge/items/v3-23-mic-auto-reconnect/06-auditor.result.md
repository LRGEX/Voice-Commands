## Audit (adversarial, second) — v3-23-mic-auto-reconnect

**Q1 — Does it fix the item?** Core mechanism PASS, but one supported path leaves it disabled (below).

Root cause verified independently at file:line, and the three classification paths probed by hand (real `Listener`, real Vosk model, no real audio I/O; scratch in `%TEMP%`):
- `listener.py:425-435` open **and** run-time `sd.PortAudioError` → `recoverable: True` only when `stop_event` unset; permanent `return`s (`:336-346`) and the generic `except` stay plain. Probe: open-fail → `{'type':'error',...,'recoverable':True}`, then `stopped`; with `stop_event` pre-set → no `recoverable`.
- `listener.py:373-380` + `_stream_dead` (`:446-461`): `queue.Empty` tick + `finished` event set → error message `audio input stream stopped unexpectedly`, `recoverable: True`; closed-stream `getattr` failure likewise; `_IterableSource` (no attrs) untouched.
- `controller.py:1004-1085` (`_arm_reconnect_locked`/`_reconnect_loop`): one daemon thread, `cancel.wait`, joins `prior` before `reinitialize_audio()`, re-checks cancel under `_run_lock` before `_start_locked()`, `_toggle_lock → _run_lock` order matches the rest of the file.
- Cancellation/teardown (`start_listener:324-330`, `stop_listener:420-431`, `toggle:465-472`, `exit:497-508`, `apply_settings`/`refresh_input_devices` finally-join) works as gated.
- `snapshot()["reconnecting"]` (`:1265`), `status_text` (`:225-227`) drives tray tooltip; `window.py:3704-3706`/`:4027-4034` show the waiting line with `retry: True`.

**Tests I ran:** `pytest tests/test_mic_auto_reconnect.py` → **5 passed** (3 consecutive runs, 4.6-5.0 s, stable); `test_controller.py test_listener.py test_smooth_meter.py` → **38 passed**; `test_mic_picker.py test_pause_hotkey.py test_tray.py test_activity.py` → **103 passed**. Fail-before read: the before-run fails at the `reconnecting` boolean and the same test's later restart assertion would catch a re-introduction — not a tautology.

**Test-quality note:** fakes model the real contract (`FakeStream.active` mirrors `sounddevice.py:1022-1035`); both mic seams injected; `listener_alive_at_reinit` pins "never re-init under an open stream". NEW-TESTS-CMD covered both test-holding files (`test_smooth_meter` pre-fix pass fits its purpose).

**Q2 findings**
- **major (reproduced)** — `apply_settings()` permanently disables auto-reconnect for a still-running listener. It always calls `_cancel_reconnect_locked()` first, which sets `_allow_reconnect = False` (`controller.py:994`); when the apply needs no restart (UI-only change, e.g. theme/sound; `_restart_fields` unchanged), `_start_locked()` is not called, so nothing re-arms (`:402` is the only re-arm). Probe output: after `apply_settings`, `allow=False listening=True`; then stream kill → `reconnecting=False`, `state=error` forever — the exact symptom of the item returns after any benign settings save while listening. Fix: re-arm (`_allow_reconnect=True`) when a live listener survives the apply, or don't disarm when not reconnecting. Note the Gate-1 note 3 wording ("apply_settings … `_allow_reconnect = False`") is what enabled this; it contradicts AC 2 and should be amended, not silently obeyed.
- **major** — Gate note 6 coverage gap not fixed since the first audit: no test drives `sd.PortAudioError` on **open** (I had to probe it by hand), and no test drives `finished_callback` → `_stream_finished` → `_stream_dead`; `tests/test_smooth_meter.py:251` only pins `callable(kwargs["finished_callback"])`, so removing that kwarg would pass the whole suite. Delete the active-path FakeStream death and no test covers the real device-loss path either.
- **minor** — `_reconnect_loop:1041-1043`: `busy` → `return` abandons the poll instead of continuing; unreachable in current orderings (arming only happens after `_note_end` clears `_listener`), but a silent dead end.
- **minor** — `_recoverable_error` is set from any queued `error` event without run identity (`:1145`); a stale recoverable error from a replaced run can arm a reconnect on a later *normal* run end. Not demonstrated live, no test.
- **minor** — `tests/test_smooth_meter.py` is outside the item's file list; the change is the minimal allow-list pin, no assertion weakened.

## LESSONS PROPOSED
- Disarming a policy flag (`_allow_reconnect`) in a shared cancel helper must be paired with a re-arm on every path where the subject survives (apply-without-restart): pin it with a test that applies a no-op setting then drops the device (v3-23 probe).
- A Gate-1 note that mandates a disarm can itself contradict the item's acceptance; verify each note against the end-to-end behaviour, not just literal compliance.

VERDICT: REJECT: major — `apply_settings()` without a restart leaves `_allow_reconnect=False`, so a later mic disconnect never auto-reconnects (reproduced); plus gate-note-6 tests still missing for open-failure and `finished_callback` recovery.
