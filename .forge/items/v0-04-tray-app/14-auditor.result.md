## Q1 — Does it fix the item completely?

**Claim: after a listener ends on its own (WAV EOF / `run()` returning), the controller's state moved to `paused` but no subscriber was ever notified, so the tray kept a green "listening" icon and tooltip forever. No test asserted tray/controller agreement.**

Root cause verified at file:line:
- `controller.py:210-221` — `_note_end()` wrote `state = STATE_PAUSED`, `message = "listener ended"`, `listening = False` and returned.
- `controller.py:250-257` — `_dispatch`'s `"stopped"` branch deliberately changes nothing, and `_notify()` after `_handle` (:239) fires while the state is still `"listening"` (the listener puts `stopped` in its `finally` *before* `_note_end` runs — `listener.py:150`).
- So the only path carrying the pause to the UI was missing. Nothing else in the file writes `state` without a notify: `:147-155` (listening) is followed by the dispatcher notify; `:163-168` (stop) is followed by the run's `stopped` event; `:194-205` (exit) tears the dispatcher down anyway.

**Fix:** `controller.py:222-226` — `_notify()` at the end of `_note_end`, outside `_run_lock` (so a subscriber may re-enter). It runs on the listener thread; `tray.refresh` is the only subscriber, and the guard `if self.state == STATE_LISTENING` (:219) keeps Gate-note-1 semantics (an earlier `error` survives). PASS.

## Test commands + results
- `py -3 -m pytest -q` (full suite): **83 passed**, 1 warning, 11.10 s.
- New tests, 10 consecutive runs (`test_listener_ending_alone_pauses_but_keeps_an_error`, `test_tray_follows_a_listener_that_ends_on_its_own`, `test_paused_mode_brings_up_a_tray_with_no_listener`): **3 passed** every run — not flaky.
- Runner fail-before (`13-failbefore.result.md`) exercises only `-k ITEM04` (1 test), i.e. **not** these tests, so I measured them myself on a read-only `git archive` copy of HEAD in `%TEMP%` (model copied in; copy removed afterwards) with the four-line `self._notify()` block deleted: **both fail, 5/5 runs, for the intended reason** — `AssertionError: the pause was never shown to a subscriber` and `the tray still shows 'Voice Commands — listening …'`. They would catch a re-introduction.
- Guard pins from the earlier audit rounds re-checked by mutation on the same copy (each guard removed → target test fails): exit self-join guard **CAUGHT**, `_note_end` error-preserve **CAUGHT**, `stop_listener` error-preserve **CAUGHT**, missed-join keeps the run **CAUGHT**, refusal notify **CAUGHT**.
- Live: `py -3 app.py --paused` ran 5 s with no traceback and no output; a second real start printed `Voice Commands: already running` and exited 0. I killed only the two processes I started (verified by command line); the user's `discord_clip_voice.py` processes (40412/51088) were untouched.

**Test-quality note:** the new tests use real pystray `Icon`/`Pillow` images and a real `Listener` on WAV chunks; `run_detached()` is never called, as the item requires. `tests/test_app.py` swaps `TrayIcon` for `RecordingTray`, which is a stand-in for the app's *own* component (the real pystray loop is only covered by the builder's manual check) — acceptable, since it pins the `--paused`/lock/exit wiring, not the icon.

## Q2 — findings
**Minor**
1. `stop_listener` (`controller.py:150-199`) changes `state`/`listening` with no notify of its own; the repaint depends on the run's `stopped` event. If a run outlives `JOIN_TIMEOUT` (the "stuck" path), the tray keeps the old tooltip until the next click (the refusal notify, :115-120). No real listener hits this (`Listener.run` polls the stop event at 0.25 s), but the gap is the same shape as the fixed one.
2. `_note_end` now notifies from the *listener* thread while the dispatcher also notifies; `tray.refresh` reads `tooltip` then writes `icon.title`/`icon.icon` with no lock. A stale write needs a preemption inside that ~2-bytecode window — not observed in 10 runs, theoretical only.
3. `tray.py` docstring cites `_base.py:191-194` for "must be called from the main thread"; the sentence is at `:195`. Other citations (`_win32.py:130-134`, `_base.py:127-153`/`:249`, `_util/win32.py:160` szTip `WCHAR*128`) match.
4. Observation for the user, not a code fault: the console listener running right now was started before this diff, so it holds **no** mutex — the tray app will not refuse while that old process is alive. Restart it (or use the tray app only) after install, or two listeners could double-press Alt+C.

No scope creep (diff touches only `controller.py` + 3 test files), no test/doc weakening, no protected path (`CLAUDE.md`, `.forge/`, model, `Start.bat`) touched in the item.

## LESSONS PROPOSED
- [project] A state change made inside the app's own `finally` must notify its subscribers itself: the Listener's `stopped` event is dispatched *before* that change, so it can never carry it (controller.py:219-226 vs :239).
- [runner] The fail-before selector runs a subset, not the diff: `-k ITEM04` copied all three new test files but executed one test, so the two notification regressions had no fail-before evidence until the auditor measured them by hand. Check the selector against every test the diff adds.

VERDICT: ACCEPT
