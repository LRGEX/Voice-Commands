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
