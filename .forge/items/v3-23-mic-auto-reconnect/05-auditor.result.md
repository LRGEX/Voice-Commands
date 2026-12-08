## Audit — v3-23-mic-auto-reconnect

**Q1 — Does it fix the item completely? PASS (functionally), with a mandated test-coverage gap.**

Root cause verified in code: `listener.run()` had no way to report a mid-run stream loss, and `controller` had no retry after a listener run ended. The diff removes it on every shared path:

- `listener.py:425-435` — one `except sd.PortAudioError` around the whole run (open **and** mid-run), emitting `{"type":"error", …, "recoverable": True}` only when `stop_event` is not set; the generic `except` and the three permanent-error `return`s (`:336-346`) stay non-recoverable. `finally` still emits `stopped`.
- `listener.py:373-380` + `_stream_dead` (`:446-461`) — `queue.Empty` ticks detect a real stream that ended (`finished` event from the new `finished_callback`, or `active is False`); `_IterableSource`/test subclasses have neither attribute, so chunking, level, silence re-fire and the iterable tests are untouched (ran them, see below).
- `controller.py:1146-1151` + `_note_end:955-960` — arming is idempotent, gated on `_allow_reconnect and not _closed`, and both orderings of error/run-end are handled.
- `controller.py:1014-1085` (`_reconnect_loop`) — one daemon `vcv-reconnect`, `cancel.wait(interval)`, joins `prior` **before** `reinitialize_audio()`, re-checks cancel under `_run_lock` before `_start_locked()`, holds `_toggle_lock` over reinit/devices/start (same order `_toggle_lock → _run_lock` as the rest of the file — no lock-order inversion).
- Cancellation: `start_listener:324-330`, `stop_listener:420-431` (+notify when `was_reconnecting`), `toggle:465-472`, `exit:497-508` (sets `_closed` under `_run_lock` before disarming), `apply_settings`/`refresh_input_devices` cancel first and join only after releasing `_toggle_lock`. `_start_locked:393-403` resets the reconnect state.
- UI: `snapshot()["reconnecting"]` (`controller.py:1265`), `status_text` (`:225-227`) → tray tooltip (`tray.py:116`), header subtitle (`window.py:3704-3706`) and banner (`window.py:4027-4034`) with `retry: True` kept.

I additionally probed the one path the tests do not: an injected listener whose `_open_source` raises `sd.PortAudioError` → `snapshot()["reconnecting"] is True`, `reinitialize_audio()` called once, `stop_listener()` cancels (`/tmp/audit_open_fail.py`, real `AppController`, no real audio I/O). So this branch is functionally correct.

**Tests run (mine):**
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → **5 passed** (4.56 s)
- `py -3 -m pytest -q tests/test_controller.py tests/test_listener.py tests/test_smooth_meter.py` → **38 passed**
- `py -3 -m pytest -q tests/test_mic_picker.py tests/test_pause_hotkey.py tests/test_tray.py tests/test_activity.py` → **103 passed**
- Fail-before (read, not re-run): before-run fails at the `reconnecting` assertion; the same test's later assertions (`listening is True` after the seam reports the device) would catch a re-introduction even if the key survived, so it is not a tautological new-attribute pin.

**Test-quality note:** Fakes are contract-modelled, not accept-anything (`FakeStream.active` mirrors `sounddevice.py:1022-1035`; both audio seams are injected and the real ones are never called; `listener_alive_at_reinit` pins the "no reinit under an open stream" invariant). NEW-TESTS-CMD copied both test-holding files; the one pre-fix pass (`test_smooth_meter` API pin) fits its purpose.

**Q2 — findings**
- **major** — Gate note 6 required tests for *both* `sd.PortAudioError` on open **and** unexpected stream stop: the new file has no test that an open failure is classified recoverable, and `test_smooth_meter.py` only asserts `finished_callback` is callable — nothing drives `finished.set()` into `_stream_dead()` → recoverable. The production path I probed by hand is therefore unprotected by the suite (a later narrowing of the `except` or a broken `_stream_finished` wiring would pass all tests).
- **minor** — `_reconnect_loop:1041-1043` `return`s when a listener is still registered ("busy") instead of polling again; unreachable today (rows are cleared before arming) but silently abandons reconnect if ever reached.
- **minor** — `_recoverable_error` can stay `True` after a stale queued error from a previous run; a later self-ending run could then arm a reconnect. Not reachable in the tested orderings, no evidence of a live failure.
- **minor** — `tests/test_smooth_meter.py` is outside the item's file list; the change is the necessary allow-list pin for the new kwarg, no weakened assertions.

## LESSONS PROPOSED
- Gate notes that enumerate required test modes must be checked item-by-item in the audit: "cover both A and B" where the builder covers only B is a deliverable gap even when A shares the same handler line (v3-23: no open-failure test).

VERDICT: REJECT: gate note 6 coverage missing — no test for `sd.PortAudioError` on open, and the `finished_callback`→`_stream_dead` recovery is only pinned as "callable" (fix itself verified correct by hand probe).
