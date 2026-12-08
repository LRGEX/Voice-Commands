# Gate 1 request — item v3-23-mic-auto-reconnect-r-r-r (2026-12-08T13:28:15.856Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

TIER: 1
KIND: code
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
     - Calling `apply_settings(...)` (including save-`OSError` failure path, both while `was_reconnecting=True` AND while a recoverable run is winding down with `was_recoverable=True`) or `refresh_input_devices()` (including raising seam path) while user did NOT pause MUST re-arm auto-reconnect (unless `apply_settings` already restarted listening cleanly) instead of leaving `state=error, reconnecting=False` forever.
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers and `wait_until(...)` (never bare `assert len(app_helpers.listener_threads()) == 1` immediately after `controller.listening is True`, because `_start_locked()` sets `self.listening = True` just before `thread.start()`!) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error on the REAL `Listener` (no enabled commands, and bad `model_path`) emits `{"type": "error", ...}` WITHOUT `"recoverable"` (assert `"recoverable" not in event`), and permanent error does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) `apply_settings()` (UI-only, full, save-`OSError` while reconnecting, AND save-`OSError` while a recoverable run is winding down) and `refresh_input_devices()` (success and raising seam) keep auto-reconnect armed; (f) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes `V323_REG` tests covering recoverable disconnect → auto-restart → Pause cancellation, `apply_settings`/`refresh_input_devices` (incl. failures) while reconnecting, and the live-thread-exit invariant.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

RE-RUN (user-approved Option A): re-run of `v3-23-mic-auto-reconnect-r-r`, reusing record branch `escalated/v3-23-mic-auto-reconnect-r-r` (`6f86e14d`, where all 110 radius tests and 10/10 consecutive `V323_REG` runs already pass).
Apply ONLY the two remaining items from `.forge/items/v3-23-mic-auto-reconnect-r-r/14-auditor.result.md`:
1. `controller.py:857`: restore flags when `was_reconnecting or was_recoverable` (not only `was_reconnecting`) on the `apply_settings` save-`OSError` path, plus 1 deterministic barrier test covering wind-down + save-`OSError`.
2. Add a real-`Listener` test asserting `"recoverable" not in event` for permanent errors (no enabled commands, and bad `model_path`) so mutating `listener.py` to mark them recoverable fails the test.
Base branch: dev. The auditor judges it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-23-mic-auto-reconnect-r-r-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
