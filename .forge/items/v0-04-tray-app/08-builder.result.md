All done. Report:

**What changed**
- `controller.py`: `start_listener()` split so a *refused* start notifies subscribers once (after `_toggle_lock`; no listener event will ever carry that tooltip). `toggle()` reads `listening` under `_run_lock`, the lock every write of it holds.
- `app.py`: controller + tray construction moved *inside* the `try/finally`, so a setup error still stops the dispatcher and releases the mutex.
- `tests/test_controller.py`: new `test_a_run_that_ends_after_an_error_keeps_the_error`, `test_stopping_a_run_that_reported_an_error_keeps_the_error` (fake run reports `error`, waits for the dispatcher to show it, then ends / is paused); `test_exit_from_the_dispatcher_never_joins_itself` now asserts `controller.errors == []`; the stuck-run test asserts the refusal repaints.
- `tests/test_lock.py`: new `test_tray_main_releases_the_lock_when_setup_fails`.
- `requirements-dev.txt`: now declares `pystray` + `pillow` (the app and tests import them). `Start.bat` untouched.

**Test radius** — `py -3 -m pytest -q` → **81 passed** (was 78); `py -3 -m pytest -q tests/test_app.py -k ITEM04` → 1 passed, exit 0. Non-vacuity proved by hand-applied, reverted mutations: `_note_end` always pauses → new test 1 red; `stop_listener` always pauses → new test 2 red; unconditional dispatcher join → self-join test red (`controller.errors == ["subscriber: cannot join current thread"]`); app.py without the finally → lock test red (probe acquire False). Fail-before unchanged: both new tests sit in a copied `test` file and fail in the before tree as "controller.py is not built yet".

**Per-finding replies (audit 07)**
1. major — error unpinned at `controller.py:150` and `:202`: **fixed**, one test per site, both mutation-verified.
2. major — self-join guard vacuous: **fixed**, asserts `errors == []`, mutation-verified.
3. minor — tray repaint on a directly-set state: **fixed** for the only silent path (a refused start); a settings error is already repainted by the listener's first event.
4. minor — pystray/Pillow undeclared: **fixed** in `requirements-dev.txt` only (`Start.bat` is out of scope).
5. minor — `app.py` setup outside `try/finally`: **fixed**, with a test.
6. minor — `toggle()` read outside the lock: **fixed** (read under `_run_lock`); full toggle atomicity needs a re-entrant-lock refactor, deliberately not done.

**Manual check** — `py -3 app.py --paused` stayed up 6 s and owned two `voice-commands…SystemTrayIcon` windows (process then stopped by me). Real `app.main` (unique mutex, no listener/mic/keys) with the tray's Exit handler fired off-thread: icon `visible=True`, title `Voice Commands — paused`, main returned 0, threads left `[]`, errors `[]`, lock re-acquirable. No process from these checks is left (the only listener running is the user's own, pid 51088, untouched).

## LESSONS PROPOSED
- Pin "an error survives the run ending" with a fake run that reports `error`, WAITS for the dispatcher to show it, then ends: with a real Listener the error event lands after `_note_end`, so the same assertion passes with the guard removed (measured).
- Undo a hand-applied mutation with a fresh edit, not `git checkout -- <file>`: that also discards the uncommitted fix it was applied to (measured here).

REGRESSION: test_toggle_10_cycles_ITEM04_REG_one_listener_thread
REGRESSION-CMD: py -3 -m pytest -q tests/test_app.py -k ITEM04
DONE 189ef76
