ITEM: v3-30-window-loop-resilience — one exception in the window's drain loop must never stop the app from opening its window (or exiting); errors are logged; a second start shows the running window
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12: "window doesnt open anymore … even closing the app from task manager and opening it again" + "fix this problem period to not show again".
SYMPTOM (measured by the Architect, 2026-12-12, installed 2.4.1):
1. The installed app (PID 42848, started 2026-12-08 23:51) ran 3+ days, listening, but its window never opened again.
   `py-spy dump`: MainThread idle in `Misc.mainloop` (app.py:137), tray thread in pystray `_mainloop`, listener and
   dispatcher idle — nothing stuck. `VoiceCommands.exe --quit` was ignored (process still alive after 8 s).
2. Root mechanism: `StatusWindow.drain()` (window.py:766-823) is the ONLY consumer of `self.requests` (tray "open",
   "exit", `--quit`, refresh, worker results). It re-arms its 100 ms timer only at the END of a pass that did not raise
   (window.py:821-822, inside `try`; the `finally` only clears `_draining`). Any exception in one pass (in `_render`,
   `show`, `_finish_*`, `_render_level`, …) ends the chain forever: mainloop keeps running with no timer, so every
   later request is queued and never handled.
3. The exception is lost: the frozen exe is windowed (no stderr), Tk's `report_callback_exception` prints to stderr,
   and the app has no error log. The original exception of this incident is unknown.
4. A new start while the stuck instance runs prints "already running" and exits 0 (app.py:66-69): it does not ask the
   running instance to show its window, so the user sees nothing at all.
EXPECTED:
1. `drain()` ALWAYS re-arms its timer while `_running` and no exit was requested, even when a pass raises. The raising
   pass is logged (point 2); the queue item that raised is not retried forever; later requests ("open", "exit") are
   still handled. The one-re-arm-per-drain rule (the `_draining` guard) and the 100 ms cadence stay.
2. An error log at `%APPDATA%\VoiceCommands\error.log` (the settings folder; path injectable for tests): Tk callback
   exceptions (`report_callback_exception`), drain-pass exceptions, and uncaught thread exceptions (`threading.excepthook`)
   are appended with a timestamp and the traceback. Bounded (e.g. rotate or truncate above ~256 KB). A failure to write
   the log never raises into the app. The same traceback repeated every 100 ms must not flood the file (rate-limit or
   de-duplicate).
3. A second start while an instance holds the lock asks the running instance to SHOW its window (a named event like
   `quit_request.py`, e.g. `Local\VoiceCommands.Show`, test-only names injectable like `quit_event_name`), then exits 0.
   The running instance's watcher only queues `window.request("open")` (never Tk off the main thread). `--quit` and
   `--self-test` keep their current behaviour.
4. Tests run with no real mic, no real keys, no settings write outside tmp, and test-only event/lock names (L46).
   New modules must be registered in `self_test.py` and `tests/test_packaging.py` (L63).
SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if
  any), conftest.py (show-event guard only, like its quit-event guard), self_test.py + tests/test_packaging.py
  (registration only), tests/test_window_loop_resilience.py (new).
  Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py,
  actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py
