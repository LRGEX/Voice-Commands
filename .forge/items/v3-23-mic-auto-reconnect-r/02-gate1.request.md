# Gate 1 request — item v3-23-mic-auto-reconnect-r (2026-12-08T04:52:22.991Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: When a USB or wireless headset microphone disconnects (unplugged, turned off, or out of range) while Voice Commands is listening, the listener stops in an error state and never recovers automatically when the microphone comes back online — the user must manually click "Try again" or toggle Listening off and on.
REPRO: Start `AppController` listening with a configured microphone (or default input). Simulate a recoverable microphone/PortAudio disconnect (`sd.PortAudioError` on stream open/read, or stream unexpectedly stopping while `stop_event` is not set). Observe that `controller.snapshot()` stays in `STATE_ERROR` forever even after `reinitialize_audio()` sees the microphone return.
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new), tests/test_smooth_meter.py (allow-list kwarg only). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Recoverable microphone disconnect detection in `listener.py`:
   - Distinguish recoverable audio/microphone stream failures from permanent errors (missing Vosk model, no enabled commands, no known commands):
     - If opening or running the audio stream raises `sd.PortAudioError` (or the stream terminates unexpectedly while `self.stop_event` is not set, e.g. `finished_callback` / `stream.active` becoming False on real `RawInputStream`), `Listener.run()` emits `{"type": "error", "message": ..., "recoverable": True}` (always followed by `{"type": "stopped"}`).
     - Permanent errors (missing model, no enabled commands, no known phrases) emit `{"type": "error", "message": ...}` WITHOUT `"recoverable": True`.
   - Preserve all existing `Listener` behavior, chunking, level meter, silence re-fire, and `_IterableSource` tests.
2. Auto-reconnect loop in `controller.py`:
   - Add optional injectable constructor seams on `AppController.__init__` (defaulting to the real functions):
     - `reinitialize_audio=None` (defaults to `listener.reinitialize_audio`),
     - `list_input_devices=None` (defaults to `listener.input_device_names`),
     - `reconnect_interval=3.0` (seconds between reconnect polls; tests pass a small value like `0.02` + `threading.Event` barriers — never fixed sleeps).
   - When a listener run ends after a `"recoverable": True` audio error while the user has NOT explicitly paused (`stop_listener()` / `toggle()` / global pause hotkey) and the controller is NOT closing (`_closed`):
     - Enter a reconnecting state (`reconnecting=True`, `state=STATE_ERROR` or dedicated status with `message="Waiting for microphone\u2026"` — keep existing `STATE_ERROR` / `STATE_PAUSED` / `STATE_LISTENING` invariants intact, and expose `"reconnecting": bool` in `controller.snapshot()`).
     - Spawn at most ONE daemon thread (`vcv-reconnect`) that waits `reconnect_interval` on a cancel `threading.Event` (so cancellation wakes it immediately!), calls `reinitialize_audio()` (ONLY after confirming the previous listener thread has exited — NEVER while a stream is open!), checks if the configured `mic_device` is present (if `mic_device` is a string name: present in `list_input_devices()`; if `mic_device` is `None` or int: `bool(list_input_devices())`), and when available calls `start_listener()` to resume automatically.
     - If `reinitialize_audio()` or `list_input_devices()` raises, swallow the exception and keep polling until cancelled or device returns.
     - On successful restart, `reconnecting` becomes `False` and listening resumes normally (never spawning two listeners at once).
   - Cancellation & teardown (CRITICAL):
     - Calling `stop_listener()`, `toggle()` (to pause), `apply_settings(...)` when paused, or `exit()` MUST set the cancel event, set `reconnecting=False`, and join `vcv-reconnect` (bounded by `JOIN_TIMEOUT`) so a manual Pause never fights auto-reconnect and `exit()` never leaks threads.
     - Calling `apply_settings(...)` (e.g. changing theme or saving commands/mic) or `refresh_input_devices()` while ALREADY reconnecting (`was_reconnecting=True`, user did NOT pause) MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers (never `time.sleep` timing assumptions) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only and full) and `refresh_input_devices()` while reconnecting keep auto-reconnect armed so listening still resumes when the mic returns; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes a `V323_REG` test that simulates a recoverable mic disconnect while listening, verifies `snapshot()["reconnecting"] is True`, then makes the mic reappear in the injected `list_input_devices` seam and asserts `controller` automatically restarts listening (`listening is True`, `reconnecting is False`) without manual intervention, AND asserts that a subsequent disconnect followed by `stop_listener()` cancels reconnect permanently.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN (created by `run.ts rerun`): re-run of v3-23-mic-auto-reconnect, escalated — 3 audit REJECTs (last: major — apply_settings/refresh_input_devices while reconnecting permanently disarms auto-reconnect, leaving state=error until a manual click (AC2 violated; reproduced in a temp copy))
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-23-mic-auto-reconnect/05-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/06-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/09-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/10-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/13-auditor.result.md, .forge/items/v3-23-mic-auto-reconnect/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-23-mic-auto-reconnect/02-gate1.decision.md
The builder should reuse commit `73d2da6a` from `escalated/v3-23-mic-auto-reconnect` (which already passed all other checks in 13-auditor and 14-auditor) and apply ONLY the `was_reconnecting` re-arm fix in `apply_settings()` and `refresh_input_devices()` plus its test; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-23-mic-auto-reconnect-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
