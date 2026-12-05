I checked the plan against `controller.py` and `tests/test_app.py`. The design follows the binding item and the approved architecture, with these points:

- **One wrong claim.** The plan says `_run_lock` is held across `join()`. It is not: `stop_listener` releases `_run_lock` at line 167 and joins at line 172 under `_toggle_lock`. So no new `_state_lock` is needed. The item says to use the existing lock, and the plan must do that.
- **The Listening switch would freeze the window.** It calls `controller.toggle()`, which can block for up to 2 s on the main thread. The switch must run `toggle()` on a worker thread instead.
- **The paused-state question.** Keep v0-04's rule that `--paused` never loads or creates the settings file. Keeping the loaded command list in the controller goes beyond "history only", so the approval re-scopes the item (details below).

APPROVE — the plan is sound; four corrections and one re-scope follow.

1. Use the existing `_run_lock` for the history, the kept commands and `snapshot()`. Do not add `_state_lock`. `_run_lock` is released before `join()` (controller.py:159-172); the lock held across `join()` is `_toggle_lock`.
2. Run `controller.toggle()` from the switch on a short-lived worker thread, never on the Tk main thread. Then render the switch only from `drain()` with `select()`/`deselect()`. A second click during a toggle runs after the first one, because `_toggle_lock` makes toggles wait in line. Add a test: after a switch click, the main thread returns in under 0.2 s.
3. Answer to the question: keep v0-04's `--paused` rule. Do not load or create `settings.json` while the app has never started; `tests/test_app.py:71` stays as it is. When no commands have been loaded yet, show "No commands loaded yet — turn Listening on". After a stop, show the last loaded commands.
4. The "2 commands → 2 rows" test: start a real Listener on a WAV fixture with a settings file in `tmp_path` that has 2 commands. Then drain the window and assert the rows.
5. History entries: take the phrase, confidence and reason from the existing `triggered`/`ignored` event fields. Do not change `listener.py`. If an `ignored` event has no confidence, show "—" and record this in the result.

AMENDED SCOPE: `window.py` (new). `app.py`: the CTk root on the main thread, `mainloop`, `--show`, and a SIGINT handler that only puts an exit request on the queue. `tray.py`: an "Open window" item with `default=True`, and queue-only callbacks. `controller.py`: under the existing `_run_lock`, add a `deque(maxlen=50)` history and keep the last loaded `config.commands` for display. Also add `snapshot()`, which returns copies of state, status text, listening, commands, history, warnings, errors and message. Tests: add `tests/test_window.py`, and update `tests/test_tray.py` and `tests/test_app.py` (RecordingTray signature) only for the new menu item and signature. `listener.py`, `settings.py`, the paused no-settings rule, the instance lock and the L16/L19 behaviours do not change. Everything else in item.md (design, tests, manual check, out of scope, forbidden paths, rules) stays as written.

Recommendation: approve with corrections 1–2. The new lock is unneeded, and a `toggle()` on the main thread can freeze the window for up to 2 s.
