## Q1 — Does it fix the item completely? **FAIL** (one reproducer in the same failure class)

Root cause is real and removed on the paths the diff names: `listener.py:428-434` classifies `sd.PortAudioError` as `recoverable` only when `stop_event` is clear; `listener.py:376-382,443-456` detect a real dead stream via `finished_callback`/`active`; `controller.py:1090-1175` polls with one thread, re-checks cancel under `_toggle_lock`, gates on `_device_present`, and re-arms in `_handle`/`_note_end`. Permanent paths (`listener.py:331-349`) stay plain — I verified live: no-enabled-command → `[{'type':'error','message':…}, {'type':'stopped'}]`; bad model → `[{'type':'error','message':'Failed to create a model'}, …]`.

But the same "state=error, reconnecting=False forever" symptom survives in one unhandled cell: **a recoverable error is already recorded while the run is winding down, and the user's `apply_settings` then fails with the save `OSError`.** `controller.py:857` restores the flags only `if was_reconnecting`, although `was_recoverable` was read at `controller.py:837-840` for exactly this window (the successful-save path at `controller.py:919-932` does check both). Deterministic reproducer (scratch test, OS temp, injected seams, no real mic):

- wind-down run emits `{"type":"error","recoverable":True}` then blocks (error dispatched, listener thread still alive, `reconnecting is False`);
- `settings.save` releases the run, waits for the listener thread to exit, then raises `OSError`;
- `apply_settings` → `(False, "could not save…")`, then `snapshot() == {'state':'error', 'reconnecting':False, …}` for >1 s with **zero `vcv-reconnect` threads**. The user never paused; only "Try again" recovers.

Fix is one line at `controller.py:857` (`if was_reconnecting or was_recoverable:`). The new test `test_V323_REG_apply_whose_save_ends_the_run_keeps_the_poll_armed` covers the successful-save half only.

### Test commands + results
- `py -3 -m pytest -q tests/test_mic_auto_reconnect.py -k V323_REG` → 10 passed; 10 × consecutive → 10/10 green (5.4–6.1 s each).
- Radius (`test_mic_auto_reconnect.py test_smooth_meter.py test_controller.py test_tray.py test_window.py test_mic_picker.py`) → **110 passed** (75.8 s).
- Fail-before evidence: before commit is `1f798bc` (feature absent), so it cannot discriminate the parent. I re-ran the file in a throwaway worktree: at `b989242` the new test fails at its assertion (`test_mic_auto_reconnect.py:829` `wait_until(snapshot_flag)`), i.e. it targets this defect, not a load error.
- No `## NEW-TESTS-CMD` section exists in `12-failbefore.result.md`; I ran the 8 non-REG new tests at `1f798bc`: 7 fail with assertion modes, **`test_a_permanent_error_never_starts_the_reconnect_loop` passes pre-fix vacuously** (`snapshot_flag` returns False when the key is absent).

### Test-quality note
The mandated coverage (b) ("permanent error does NOT enter reconnecting") uses `PermanentListener`, a fake that hard-codes an error without `recoverable` — it never exercises the real `Listener`'s permanent-error classification (AC1's second bullet). Mutation proof in a temp worktree: adding `"recoverable": True` to the "no enabled command" error at `listener.py:332-334` leaves `test_command_aliases.py + test_controller.py + test_activity.py + test_mic_auto_reconnect.py` **70 passed** — the distinction is unpinned and would regress silently into an endless poll on a permanent error.

## Q2 — Findings
- **major** — `apply_settings` wind-down + save-`OSError` permanently disarms auto-reconnect (`controller.py:857`; reproduces as above). Same symptom class as the two prior audit majors; untouched by the current diff.
- **major (missing coverage)** — the real Listener's "permanent error → no `recoverable`" rule (AC1) has no test; the mutation at `listener.py:332` survives all relevant suites. Add a real-`Listener` case (no enabled commands, and a bad `model_path`) asserting `"recoverable" not in event`.
- **minor** — `test_a_permanent_error_never_starts_the_reconnect_loop` passes pre-fix because `snapshot.get("reconnecting")` is absent (negative test only; acceptable if the real-listener pin above is added).
- **minor** — the same `was_reconnecting`-only-branch pattern means a non-`OSError` failure from `settings.save` (or `_stop_locked()` returning False inside `refresh_input_devices`) leaves the poll cancelled while a wind-down run needs it; not required by AC, but the same shape.
- No scope creep: diff touches only `listener.py`, `controller.py`, `window.py`, `tests/test_mic_auto_reconnect.py`, `tests/test_smooth_meter.py` (allow-list kwarg only). `tray.py` needed no edit — its tooltip reads `status_text`, which returns the waiting line (`controller.py:224-226`); tray test pins it. No new deps; `finished_callback`/`active` verified against installed sounddevice 0.5.6 (`sounddevice.py:936-948,1022-1035`).

## LESSONS PROPOSED
- An `apply_settings` failure path that can run while a recoverable run is winding down must restore the poll for BOTH `was_reconnecting` and `was_recoverable` (controller.py:857 missed it; deterministic repro, no poll forever).
- [runner] A fail-before run based on the dev base proves only "feature missing", not that a new test targets the latest fix — verify the new test against the fix's immediate parent (b989242 here).

VERDICT: REJECT: major — `apply_settings` with a save `OSError` while a recoverable run is still winding down (`was_recovering` False, `was_recoverable` True) never restores the poll (`controller.py:857`), leaving `state=error, reconnecting=False` forever, reproduced deterministically; and the real Listener's permanent-error classification (AC1) has no test — a `recoverable: True` mutation on the no-enabled-command error passes all relevant suites.