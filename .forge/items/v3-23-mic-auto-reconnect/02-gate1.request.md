# Gate 1 request — item v3-23-mic-auto-reconnect (2026-12-08T03:06:47.264Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-23-mic-auto-reconnect · TIER 1 · KIND code · risk high · investigator: fresh GLM (read-only)

SYMPTOM
Reproduced (scratch scripts in %TEMP%, repo untouched; HEAD 83de5df, `git status --porcelain` shows only the runner's
own .forge files before and after):
1) `DeadMicListener(Listener)` whose `_open_source` raises `sd.PortAudioError("Device unavailable [-9985]")`:
   `Listener.run()` events = `[{'type':'error','message':'...Device unavailable [-9985]'}, {'type':'stopped'}]`
   — no event carries `recoverable` (exit 0, `py -3 %TEMP%/vcv_repro_mic.py` §1).
2) Same listener through a real `AppController`: after the disconnect
   `state='error' listening=False message='…Device unavailable [-9985]' reconnecting_key=False`, and 1.5 s later
   BYTE-IDENTICAL; threads = ['MainThread','vcv-dispatch'] only. Nothing ever retries (§2).
3) A stream that stops delivering but does not end (yields one chunk then blocks): after 1.2 s
   `state='listening' listening=True message=None reconnecting=False` — the dead stream is not detected AT ALL (§4).
4) Instrumented `controller.reinitialize_audio` / `controller.input_device_names` with recording fakes: over a full
   disconnect + 1 s the controller called neither once (`calls == []`) — auto-recovery code does not exist (§5).

ROOT CAUSE
MEASURED — there is no reconnect mechanism at all; the item is a missing feature, not a wrong branch:
* `listener.py:414-417` `except Exception as exc: self.events.put({"type":"error","message":str(exc)})` + `finally`
  `{"type":"stopped"}`. Every failure (mic gone, model missing) is the same untyped error; the `sd.PortAudioError`
  raised by `sd.RawInputStream(...)` at `listener.py:539-543` reaches it unclassified.
* `controller.py:961-964` `elif kind == "error": self.state = STATE_ERROR; self.message = ...` and
  `_note_end` (`controller.py:877-897`) deliberately keeps STATE_ERROR (`if self.state == STATE_LISTENING` only).
  No code path ever leaves STATE_ERROR except a manual `start_listener()` — hence "Try again" or toggling.
* No `finished_callback` is passed at `listener.py:539`, and `stream.active` (sounddevice.py:1022-1035) is never read,
  so a stream that dies silently is invisible (measured §4).
* `reinitialize_audio()` (listener.py:290-300) exists but is only called by `refresh_input_devices`
  (controller.py:846) — a manual mic-Refresh. Nothing polls for a returning device.
* MEASURED (HYPOTHESIS-turned-measurement) the run-end/error ordering is RACY, so the trigger cannot live in one place:
  normally the dispatcher wins and the state is already `error` when `_note_end` runs; with the error dispatch delayed
  150 ms the notify sequence is `[('paused','listener ended'), ('error','Device unavailable [-9985]'), …]`
  (%TEMP%/vcv_repro_race.py). A hook only in `_note_end` would see "paused/ended" and never learn it was recoverable;
  a hook only in `_handle` would see `listening=True` (the run thread is still inside `finally`).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
* listener.py: classify failures. `_open_source` passes `finished_callback=<event>` to `RawInputStream`
  (sounddevice.py:936-948) and returns a holder exposing `finished` + `active`; `run()` gets a per-run
  `recoverable` flag: exceptions that are `sd.PortAudioError` (or, for the real stream only, `finished`/`active is False`
  while `not self.stop_event.is_set()`, checked on each READ_TIMEOUT tick, listener.py:355-359) →
  `{"type":"error","message":…,"recoverable":True}`; model/no-enabled/no-known-phrase stays plain (listener.py:326-338).
  `_IterableSource` path keeps today's exact event sequence.
* controller.py: seams in `__init__` (`reinitialize_audio=None`, `list_input_devices=None`, `reconnect_interval=3.0`,
  defaults resolved in the BODY via the module globals, L67), `self.reconnecting=False`, `snapshot()` gains
  `"reconnecting"` (controller.py:1068-1103). Arm in ONE place that sees both orders: `_handle` records
  `self._recoverable_error`/`_recoverable_message` under `_run_lock` and arms if `self._listener is None`; `_note_end`
  arms if that flag is set. Arming = `reconnecting=True`, spawn ONE daemon `vcv-reconnect` (guard on an existing live
  thread), keeping `state=STATE_ERROR` and `message=<PortAudio text>`.
* The `vcv-reconnect` body: `cancel.wait(reconnect_interval)` loop → join the captured prior listener thread → call
  `reinitialize_audio()` (ONLY then; never while a stream is open) → `list_input_devices()` presence check
  (str → name in list; None/int → non-empty list) → restart under `_toggle_lock` with the cancel event re-checked
  INSIDE the lock, then `reconnecting=False`. Seam exceptions are swallowed (one guarded try around the whole body).
* Cancellation: `stop_listener`, `toggle`, `apply_settings` (all paths, incl. while paused), `refresh_input_devices`
  and `exit` set the cancel event + `reconnecting=False` under `_run_lock` while they hold `_toggle_lock`, and JOIN
  `vcv-reconnect` only AFTER releasing `_toggle_lock` (JOIN_TIMEOUT). Joining under the toggle lock deadlocks against
  the reconnect thread's restart step, which waits for that same lock — this is the item's one real trap.
  `start_listener()` (the Try again path, window.py:4412-4418) must cancel+replace a pending poll the same way.
* Wording: keep `message` = the PortAudio text; render "Waiting for microphone…" from `reconnecting` in
  `AppController.status_text`/`tooltip` (controller.py:196-220), `window._header_subtitle` (window.py:3699-3709) and
  `window._banner_specs` (window.py:4018-4034, keep `retry: True`). tray.py needs NO edit: `TrayIcon.refresh`
  (tray.py:110-120) already titles from `controller.tooltip`.
* REGRESSION: `test_V323_REG_recoverable_disconnect_reconnects_then_pause_cancels` in
  `tests/test_mic_auto_reconnect.py`; run `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`.
  Build the controller through a `try/except TypeError` seam helper and assert `snapshot().get("reconnecting") is True`
  so the pre-fix mode is an ASSERTION (L18), never a TypeError/load error. Drive the error with a `Listener` subclass whose
  `_open_source` raises `sd.PortAudioError` (no real stream, conftest guard intact), fake `reinitialize_audio`/
  `list_input_devices` (barrier `threading.Event`s, listener-thread-alive check inside the fake), `close_controller()`
  teardown; cases (a)–(e) of the item with ONE module-scoped `StatusWindow` on `shared_root` for (e).
  Existing suites that must stay green: tests/test_listener.py, test_controller.py, test_activity.py, test_tray.py,
  test_mic_picker.py, test_pause_hotkey.py, test_pause_hotkey_cue.py, test_quit.py, test_app.py, test_window.py,
  test_silence_refire.py (cross-cutting: 5 modules touched → run these by name, not the full suite, RL8).

ALTERNATIVES CONSIDERED
* An always-on monitor thread that polls devices regardless of errors: rejected — it would need a permanent thread plus
  `Pa_Terminate/Pa_Initialize` polling (the reinit is 57-262 ms, controller.py:838) and could run while a stream is open;
  it also cannot distinguish a user Pause from a disconnect without the same cancel flag, so it buys nothing.
* Retrying inside `Listener.run()` (loop on error inside the listener): rejected — `listening` would stay True while the
  stream is dead (the UI would lie), the single-run invariant and settings ownership live in the controller, and the
  existing tests pin one `stopped` per run and no second listener.
* Detecting death only from `CallbackFlags`/status in the stream callback: rejected — device removal is exactly the case
  PortAudio reports via stream finish (sounddevice.py:1022-1035), not reliably as an input-status flag.

RISK / BLAST RADIUS
Every Listener failure now carries or omits `recoverable` — a consumer that pins exact error dicts would break
(tests/test_listener.py pins kinds, not dicts: measured OK). `snapshot()` gains a key (additive). `_note_end` /
`_handle` gain arming logic on a shared lock, and the three pause paths gain a join — the deadlock trap above, and
`stop_listener` staying within its 2 s budget. Must NOT change: the one-listener invariant (a second `vcv-listener` may
never appear), the "state stays error when a run is stopped after an error" pins (test_controller.py:229-262), the
`_IterableSource` event sequence/chunking/level meter/silence re-fire, and `exit()`'s thread budget. Unverifiable
without hardware: the real `finished_callback`/`active` behaviour of an unplugged MME stream — a real mic unplug is the
only true proof (cost: none, but it needs the user; the code path is still pinned by a fake stream object).

QUESTION FOR ARCHITECT
When the user pauses (or Try again replaces the poll) during a reconnect, should the state stay `STATE_ERROR` with the
original PortAudio message (my plan: `reconnecting` just goes False and the banner keeps its Try again), or should it
fall back to `STATE_PAUSED` / "listener ended"? The first keeps every existing error pin green but leaves a red tray
after a deliberate pause.

## LESSONS PROPOSED
- A `Listener.run()` error and the run's end are delivered on TWO threads (dispatcher vs the listener's `finally`), so a
  feature keyed on "which error ended the run" must be armed from both sites; measured notify orders differ
  (`.forge/items/...`: %TEMP%/vcv_repro_race.py shows `paused/ended` before `error` when dispatch lags 150 ms).
- Joining a reconnect/poll thread that itself calls `start_listener()` while holding `_toggle_lock` deadlocks: cancel
  under the lock, join only after releasing it (controller.py:378-400 lock shape).
```

## Item

TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: When a USB or wireless headset microphone disconnects (unplugged, turned off, or out of range) while Voice Commands is listening, the listener stops in an error state and never recovers automatically when the microphone comes back online — the user must manually click "Try again" or toggle Listening off and on.
REPRO: Start `AppController` listening with a configured microphone (or default input). Simulate a recoverable microphone/PortAudio disconnect (`sd.PortAudioError` on stream open/read, or stream unexpectedly stopping while `stop_event` is not set). Observe that `controller.snapshot()` stays in `STATE_ERROR` forever even after `reinitialize_audio()` sees the microphone return.
SCOPE: listener.py, controller.py, window.py, tray.py, tests/test_mic_auto_reconnect.py (new). Do NOT touch settings.py, actions.py, app.py, CLAUDE.md, or .forge/**.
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
     - Permanent errors (`recoverable` absent/False) MUST NOT start the reconnect loop.
3. UI & Tray visibility (`window.py`, `tray.py`):
   - `window.py`: when `snapshot["reconnecting"]` is `True`, the Activity tab error/status banner shows `"Waiting for microphone\u2026"` (clearly indicating automatic reconnect is active; clicking "Try again" still works immediately and cancels/replaces any pending poll cleanly). Header subtitle reflects `"Waiting for microphone\u2026"` while reconnecting.
   - `tray.py`: tooltip shows `"Waiting for microphone\u2026"` while `snapshot["reconnecting"]` is `True`.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_mic_auto_reconnect.py`:
     - NEVER open real microphones or call real `listener.reinitialize_audio()` (always inject fakes via the controller seams and `listener_factory`).
     - Use `threading.Event` barriers (never `time.sleep` timing assumptions) and `close_controller()` in teardown.
     - Cover: (a) recoverable `PortAudioError` triggers `vcv-reconnect`, calls `reinitialize_audio()` only after listener stopped, and auto-restarts once device appears; (b) permanent error (e.g. missing model / no enabled commands) does NOT enter reconnecting; (c) explicit `stop_listener()` / `toggle()` cancels reconnect immediately and never restarts when device returns; (d) `exit()` cancels and joins `vcv-reconnect` cleanly with no leaked threads; (e) UI banner/subtitle + tray tooltip show `"Waiting for microphone\u2026"` using ONE module-scoped `StatusWindow` on `shared_root`.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_mic_auto_reconnect.py` includes a `V323_REG` test that simulates a recoverable mic disconnect while listening, verifies `snapshot()["reconnecting"] is True`, then makes the mic reappear in the injected `list_input_devices` seam and asserts `controller` automatically restarts listening (`listening is True`, `reconnecting is False`) without manual intervention, AND asserts that a subsequent disconnect followed by `stop_listener()` cancels reconnect permanently.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-23-mic-auto-reconnect/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
