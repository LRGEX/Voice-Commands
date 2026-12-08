## Q1 — Does it fix the item?

**Claim (recoverable microphone loss is detected and the controller polls until the mic returns). PASS.**

- `listener.py:425-434`: `sd.PortAudioError` from open *or* mid-run becomes `{"type":"error", …, "recoverable": True}` only when `stop_event` is clear; the permanent errors (model/no command/no known phrase, `listener.py:332-341`) stay on the plain `except Exception` path, so they carry no flag.
- Dead stream detection: `_stream_dead` (`listener.py:444-456`) reads the real `finished_callback` event set in `_open_source` (`listener.py:578-585`) plus `RawInputStream.active`; both API claims match the installed `sounddevice.py:936-948,1022-1035,1223` (verified). `_IterableSource` has neither attribute, so every existing iterable/meter/silence test path is unaffected.
- `controller.py:1219-1232` (`_handle`) and `:1036-1041` (`_note_end`) arm the poll from either event order; `_cancel_reconnect_locked`/`_join_reconnect` (`:1068-1098`) is the single cancel+join point used by `start_listener` (`:323-330`), `stop_listener` (`:420-435`), `toggle` (`:482-490`), `exit` (`:500-512`), `apply_settings` (`:828-920`) and `refresh_input_devices` (`:966-1004`).
- `_reconnect_loop` (`:1106-1163`) waits on the cancel event, joins/refuses while `prior` or `_listener_thread` is alive (`:1114-1120,1125-1131`), swallows seam exceptions, gates on the configured `mic_device` (`:1121,1090-1096`) and restarts via `_start_locked`.
- UI: `window.py:3704-3706` (header), `:4024-4032` (banner, "Try again" kept), tray tooltip via `controller.status_text` (`controller.py:224-226,235-245`, consumed by `tray.py:116-119`).
- Re-arm after apply/refresh (the 06-auditor majors) is present: `controller.py:835-850, 880-915, 980-1006`.

Fail-before (`04-failbefore.result.md`): 7 `V323_REG` failures at `1f798bcc` (incl. the dead-stream wait at `tests/test_mic_auto_reconnect.py:683` — the base listener genuinely never notices the killed fake stream, so it fails for *this* defect, not a load error), 7 passed at `938ce6aa`.

Test commands I ran:
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **7 passed**, then **10 consecutive runs, all green** (4.47–5.16 s each).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py` → **15 passed**.
- `… tests/test_controller.py tests/test_tray.py tests/test_smooth_meter.py tests/test_mic_picker.py` → **72 passed**.
- `… tests/test_window.py` → **20 passed**.

Test quality: no real mic/`reinitialize_audio` anywhere (`MicSeams`, `FakeStream`, `FinishedStream`; the one real-`Listener` test monkeypatches `sd.RawInputStream`), `threading.Event`/`wait_until` barriers, module-scoped `StatusWindow` on `shared_root`, `close_controller()` teardown. The fakes model the measured contract (`active`, `finished_callback`), not accept-anything.

Gate-1 note compliance: `git diff 644a968f..938ce6aa` touches only `tests/test_mic_auto_reconnect.py` (the four `:240/:553/:614/:651` waits); the other bare `listener_threads()` checks (`:233,252,443,460`) follow a completed wait/join and are absence assertions, so they are not the same race.

## Q2 — Findings

- **minor (edge, not in the acceptance tests)** — `start_listener()` clears `_allow_reconnect` *before* it knows the start succeeded (`controller.py:323-330`), and `_start_locked` returns early on a still-live previous thread (`:352-355`). If a recoverable run's thread outlives `JOIN_TIMEOUT` and the user clicks "Try again" in that window, the later `_note_end`/`_handle` arm is disarmed (`_recoverable_error` true, `_allow_reconnect` false) and the controller can sit in `state=error, reconnecting=False` until a second click. Pre-existing refusal path, no regression, but the item's "every non-paused recoverable end" letter is not met there. A test using a listener thread that survives `JOIN_TIMEOUT` after a killed stream would settle it.
- **minor** — the auto-restart uses `_start_locked()` (`controller.py:1138`) rather than `start_listener()`, so `_apply_hotkey` is not re-synced on an automatic resume (acceptable: the hotkey registration is unchanged by a restart).
- **minor** — the re-init seam runs while holding `_toggle_lock` (`controller.py:1124-1136,985-988`), so a real 57–262 ms `Pa_Initialize` briefly blocks start/stop; same order as the existing `refresh_input_devices`, bounded.

No scope creep: only `controller.py`, `listener.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py` (allow-list kwarg + one new assert); `tray.py`/`settings.py`/`actions.py`/`app.py`/`CLAUDE.md`/`.forge/**` untouched in the commit. No test weakened, no new deps, no paid calls.

## LESSONS PROPOSED
- A manual "start" that ends up REFUSED (previous thread over `JOIN_TIMEOUT`) must not leave the auto-retry policy disarmed: clear `_allow_reconnect`/`_recoverable_error` only once `_start_locked` actually succeeded, or re-arm in `_note_end` regardless of the last refused start (controller.py:323-330,352-355).

VERDICT: ACCEPT
