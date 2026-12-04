Report:

**What changed**

| file | why |
|---|---|
| `controller.py:219-228` | `_note_end` now calls `_notify()` after it pauses the controller, outside `_run_lock`. That was the audit's major: the run's last event (`stopped`) is dispatched *before* the pause, and `_handle` ignores it, so no notify ever carried the new state to the tray. |
| `controller.py:98-105` | `subscribe()` documented only the dispatcher thread; it now states all three threads a callback can run on (dispatcher, refused `start_listener` caller, listener thread on an unexpected end). |
| `tests/test_tray.py` | `test_tray_follows_a_listener_that_ends_on_its_own`: real `TrayIcon` + real `Listener` on `phrase.wav`, asserts `icon.title == controller.tooltip[:TITLE_MAX]`, the grey image, and "paused (listener ended)". |
| `tests/test_controller.py` | extended `test_listener_ending_alone_pauses_but_keeps_an_error`: a subscriber must *see* "paused" (the `stopped` event cannot deliver it). |
| `tests/test_app.py` | `test_paused_mode_brings_up_a_tray_with_no_listener`: `_parse_args(["--paused"])` → `main(start_listening=False)`; no listener thread, no settings file written, dispatcher joined, lock free. Lock imported through `app_helpers` (see below). |

**Test radius**
- `py -3 -m pytest -q` → **83 passed** (was 81: +2 tests).
- `py -3 -m pytest -q tests/test_app.py tests/test_controller.py tests/test_tray.py tests/test_lock.py` → **27 passed**.
- Mutation (temp backup, restore): deleting `_note_end`'s `self._notify()` at HEAD `189ef76` → `test_tray_follows_a_listener_that_ends_on_its_own` FAILED ("the tray still shows 'Voice Commands — listening (1 command) — last: …'") and the controller EOF test FAILED (subscriber never saw paused). Restored → green.
- Fail-before shape checked on a `git archive d76666c5` copy + this `tests/` (+model): `-k ITEM04` → **1 failed: "controller.py is not built yet"** (exit 1, no load-error text). My first cut of `test_app.py` imported `instance_lock` at module level, which *would* have made that a collection load error — fixed in `8dff9fa` and re-measured.

**Per-finding replies**
- **major — stale tray on the unexpected-end path:** fixed (`_notify()` after the state change); proven red→green by the mutation above and pinned by two tests. `stop_listener` needed no change: it pauses before `stop_event.set()`, so the `stopped` event carries it (unchanged path, still green).
- **minor — `subscribe()` docstring wrong about threads:** fixed, fixed in place.
- **minor — nothing tests `app.main(start_listening=False)` / `--paused`:** added; note it pins code that already existed (passes at `189ef76`, like your earlier gate-note pins).
- **minor — requirements/Start.bat, CLAUDE.md Files list:** out of scope (Start.bat) → DOCS FOR ARCHITECT below.
- **minor — manual check (6 s, stopped by me):** redone. `py -3 app.py --paused` held **~25 min** (well over 10 s); real pystray loop up (window class `voice-commands<N>SystemTrayIcon`, both of pystray's windows, `icon.visible=True`, 52 MB WS, 0.6 s CPU total); the real **Exit menu item** was invoked on the live icon object → tray loop thread dead, no `vcv-*` threads, exit 0; process then stopped. **Still not closed:** the real Explorer right-click → `TrackPopupMenuEx` selection needs desktop input, which I did not inject while WoW is running. Also measured: neither UIA tray enumeration nor `Shell_NotifyIconGetRect` can see *any* pystray icon on this Win11 build (a stock `pystray.Icon` control behaves identically), so "the icon appears" is confirmable only by eye. No leftover process or tray window from this run.

**DOCS FOR ARCHITECT**
- CLAUDE.md *Files*: add `app.py` (tray entry, `py -3 app.py [--paused]`), `tray.py`, `controller.py`, `instance_lock.py`.
- v0-06: `Start.bat` must add `pystray pillow` to its pip line (`py -3 app.py` otherwise dies at import); `requirements-dev.txt` already declares them.
- Ops hazard found during the manual check: a live `py -3 discord_clip_voice.py` (pid 40412, started 22:02 — before this item's lock) is still running and does **not** take the mutex, so a tray start can run beside it (double Alt+C). It must be restarted to join the lock.

## LESSONS PROPOSED
- A state change made on the listener thread (`_note_end`) must notify subscribers itself: the run's final `stopped` event is dispatched *before* it, so the tray keeps the previous title (measured red both tests, 3/3 stale in the audit).
- [runner] Fail-before copies test files onto the pre-fix tree: a new **module-level** import of a file the diff adds turns the assertion fail into a collection load error (measured here with `import instance_lock` in `test_app.py`) — reach new modules through the test helper instead.

REGRESSION: test_toggle_10_cycles_ITEM04_REG_one_listener_thread
REGRESSION-CMD: py -3 -m pytest -q tests/test_app.py -k ITEM04
DONE 8dff9fa
