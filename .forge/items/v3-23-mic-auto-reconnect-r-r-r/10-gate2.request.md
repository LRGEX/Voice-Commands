# Gate 2 request — item v3-23-mic-auto-reconnect-r-r-r (2026-12-08T14:26:54.578Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

- **Target 1 restored**: `controller.py:859-865` — the `apply_settings` save-`OSError` early return now restores `_allow_reconnect`/`_recoverable_error` for `was_reconnecting or was_recoverable` (captured at `:996-999`), matching the successful-save sibling at `:1039-1045`. The 14-auditor reproducer (wind-down run + save `OSError` → `state=error, reconnecting=False` forever) is pinned by `test_V323_REG_apply_save_failure_while_the_run_ends_keeps_the_poll_armed`.
- **Target 2 restored**: `tests/test_mic_auto_reconnect.py:1050-1094` drives the REAL `Listener` for all three permanent paths (no enabled command, bad `model_path`, unknown phrase), asserts a non-empty error list, `"recoverable" not in event`, and a trailing `stopped`. Mutation check in a throwaway `git worktree` (removed afterwards, pruned): adding `"recoverable": True` to the no-enabled-command error at `listener.py:331-334` makes `test_V323_REG_real_listener_permanent_errors_are_not_recoverable` **fail** (1 failed). Pre-fix the same mutation passed all relevant suites.
- Recoverable classification unchanged and still correct: `listener.py:376-382,433-441` (`PortAudioError` recoverable only when `stop_event` clear; `.active`/`finished_callback` death detection), permanent paths `:331-342` + generic `except` remain plain.
- Extra fix in this commit is also sound: `controller.py:335-346` arms the poll inside the restore (`_arm_reconnect_locked(self._listener_thread)`) so a run exiting inside the refusal gap cannot lose the wakeup; `_reconnect_loop:1178-1184` still busy-waits on `_listener_thread`, so it never re-inits under a live stream. `controller.py:1010-1021,1031-1045` restores flags on the refused-stop/raising-seam/failed-restart paths for `was_recoverable` too; the `finally` at `:1049-1057` arms only when no listener is listed.

### Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **14 passed, 8 deselected** (7.1 s).
- New pair repeated 5×: `-k "refused_run_ends or refresh_refusal"` → **2 passed** every run (1.5–1.8 s), no flake.
- Radius (`test_mic_auto_reconnect`, `test_smooth_meter`, `test_controller`, `test_tray`, `test_window`, `test_mic_picker`) → **114 passed** (102 s).
- Read `07-failbefore.result.md`: on `00d4bd8` **2 failed / 12 passed**, both at the intended `snapshot_flag` assertions ("disarmed auto-reconnect for good"), after `337d121` **14 passed** — real assertion-mode fail-before, not a load error, and it discriminates the parent fix.

### Test-quality note
Both new tests are barrier-driven (no fixed sleeps), use injected `reinitialize_audio`/`input_device_names` seams and `close_controller` in `finally`; no real mic or real re-init is reached. The refusal-gap test's `_start_locked` wrapper releases the run after the refusal decision but before the restore — exactly the ordering hole. The `_stop_locked` fake in the refresh test sets `listening=False` and returns `False` but does not mirror the real method's re-registration of `_listener`/`_listener_thread`; it leaves them untouched, which is close enough to the real refused-stop state (live thread retained), so the test exercises the intended branch. No weak/vacuous assertions found.

## Q2 — Findings
- **minor** — this commit goes beyond the Gate 1 note "apply only the two planned patches": `controller.py:335-346` and the two refusal-gap tests address the 05-auditor findings. They fix the item's own `state=error` forever symptom, so this is not scope creep, but the Gate 1 notes are now stale and should be amended.
- **minor** — `test_V323_REG_refresh_refusal_during_the_wind_down_keeps_the_poll_armed`'s fake `_stop_locked` omits the real method's `_listener`/`_listener_thread` re-registration and `stop_event.set()`; the path under test is still reached correctly, but the fake is not a full contract model.
- No weakened/deleted tests, no new deps, no out-of-scope product edits (`listener.py`/`window.py` from the record branch; `tray.py` needs none — `tooltip` reads `status_text`). No protection/law violations; tree changes outside `.forge/**` are exactly the scoped files.

## LESSONS PROPOSED
- A restore of reconnect policy flags must ARM the poll in the same critical section: a winding-down run's `_note_end` can run inside the refusal gap and silently lose the wakeup (controller.py:335-346 vs :1085-1092).
- Every early return in a cancel-on-entry path (`refresh_input_devices`, apply save-`OSError`) must restore the flags for BOTH `was_reconnecting` and `was_recoverable` (controller.py:859-865, :1010-1021).
- A permanent-error classifier needs a REAL-`Listener` mutation pin; a fake that merely omits `recoverable` pins the fake, not the classifier (mutation at listener.py:331 passes it).

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item completely? **FAIL** (one reachable stuck-state race remains)

The two re-run targets are correct:
- `controller.py:857` now restores the policy flags when `was_reconnecting or was_recoverable` on the save-`OSError` return; the successful path at `:931-932` matches. The new wind-down + save-`OSError` test is deterministic (barrier-driven) and passes here.
- `listener.py:428-437` classifies `sd.PortAudioError` as recoverable only when `stop_event` is clear; `listener.py:376-382,443-456,575-585` use `finished_callback` / `.active` for an unexpected stream death. Permanent paths (no enabled command `:331-335`, no known phrase `:336-342`, model failure via the generic `except`) stay plain. Cited against installed sounddevice 0.5.6 (`sounddevice.py:936-948,1022-1038`, `RawInputStream.__init__` accepts `finished_callback`) — verified live.
- Reconnect loop (`controller.py:1128-1187`) is one thread, cancel-event wakeup, re-init only after `prior`/busy check, cancel re-checked under `_toggle_lock`; pause/exit join it.
- UI: `window.py:3701-3706` (subtitle), `:4024-4035` (banner, retry kept); tray needs no edit — `status_text` (`controller.py:224-226`) feeds `tooltip`, pinned by the tray test.

**Remaining defect — "Try again" during the wind-down window can still stick in `state=error, reconnecting=False` forever.** `start_listener()` disarms the poll at `controller.py:329-332`, calls `_start_locked()` under `_toggle_lock`, and only restores `_allow_reconnect/_recoverable_error` at `:333-342` **after** `_join_reconnect`. If the winding-down listener thread exits in that gap, `_note_end` (`controller.py:1066-1072`) runs **before** the restore, sees both flags already cleared, and does not arm the poll; the restore then sets the flags but never arms and never notifies an arm. The run is gone, no `vcv-reconnect` exists, and no later event re-arms. Deterministic repro (scratch script in OS temp, injected seams, no mic): a fake run emits `{"type":"error","recoverable":True}` then blocks; the controller's `_start_locked` is wrapped to release the run after its refusal check and before the restore returns; result: `started=False state=error reconnecting=False poll-threads=[] reinit_calls=0` and still so 0.5 s later. This is the item's own symptom surviving a manual "Try again" in the measured wind-down window (the existing try-again test releases only after `start_listener` returns, so it misses the ordering).

## Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → **12 passed, 8 deselected** (6.5 s).
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py tests/test_smooth_meter.py` → **39 passed** (21.5 s).
- `py -3 -m pytest -q tests/test_controller.py tests/test_listener.py tests/test_tray.py tests/test_mic_picker.py` → **60 passed** (36.5 s).
- `py -3 -m pytest -q tests/test_window.py` → **20 passed** (37.1 s).
- Read `04-failbefore.result.md`: before 11 failed / 1 passed (assertion mode on the save-`OSError` wind-down test), after 12 passed — fail-before is valid for the new fix.

## Test-quality note
- New tests use injected `reinitialize_audio`/`input_device_names`, fake streams modelling the real `RawInputStream` contract (`active`, `__enter__/__exit__`, `finished_callback`), `threading.Event` barriers, `wait_until`, and `close_controller`/module-scoped `StatusWindow`. No real mic/re-init is reached.
- `test_V323_REG_real_listener_permanent_errors_are_not_recoverable` now asserts a non-empty error event for each of no-enabled-command, bad `model_path`, and unknown phrase, with `"recoverable" not in event` and a trailing `stopped`. Marking any permanent path recoverable in `listener.py` fails it. Its pre-fix pass is expected (negative mutation pin), not a regression signal.
- No weakened/deleted tests; `test_smooth_meter.py` only extends the allow-list and pins `finished_callback` callable.

## Q2 findings
- **major** — `start_listener()` "Try again" race during the recoverable wind-down permanently disarms auto-reconnect (`controller.py:329-342` vs `_note_end` `:1066-1072`); reproduced deterministically as above. Fix shape: after restoring the flags, arm under `_run_lock` when no live listener remains (or join/observe the thread before deciding), exactly as `apply_settings` does in its `finally`.
- **minor** — `refresh_input_devices()` restores flags only for `was_reconnecting` (`:1016-1026`), not `was_recoverable`; a winding-down recoverable run plus a refusing `_stop_locked`/failed `_start_locked` can still lose the poll (same shape, not deterministically reproduced).
- **minor** — `test_a_permanent_error_never_starts_the_reconnect_loop` passes pre-fix vacuously (`snapshot` has no `reconnecting` key); acceptable only because the real-`Listener` pin above now covers the classification.
- No scope creep: diff touches only the five scoped files (the large controller/listener delta is the approved record-branch transplant). No new deps; no protection violations.

## LESSONS PROPOSED
- In `start_listener()`, after restoring the reconnect policy flags for a winding-down recoverable run, ARM the poll yourself if no live listener remains — relying on `_note_end` to see the restored flags races the thread's exit (controller.py:329-342 vs 1066-1072; deterministic repro).
- A try-again/wind-down test must release the run **after** `_start_locked` has decided but **before** the restore, or the lock ordering hole is invisible.
- [runner] A `RE-RUN` scoped to "only items N" still needs the auditor to re-check the whole touched behaviour: the approved one-line fix can leave an adjacent race in the same method.

VERDICT: REJECT: major — "Try again" during a recoverable run's wind-down can still leave `state=error, reconnecting=False` forever: `_note_end` runs before `start_listener` restores the flags (`controller.py:329-342`), so no `vcv-reconnect` is ever armed (deterministic temp repro; no re-init calls, no poll thread).

## Input 3

### Builder

last line: DONE 337d121

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 761426 ms)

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
The runner writes .forge/items/v3-23-mic-auto-reconnect-r-r-r/10-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 10)
