Both audit findings are fixed and mutation-checked; suite is green (3×101 passed), tree clean.

**What changed**
- `window.py` — the Listening switch now compares against the **widget** (`CTkSwitch.get()`, pure Python, ctk_switch.py:427) instead of the last snapshot, so a *refused* start deselects it (was: ON while paused). `status_text`, `_build` and `_render` now really start with `_assert_main_thread()` (they touch/read Tk; only `drain`/`show`/… had it, contradicting the docstring) — that is what makes a Tk call inside `on_state_changed` land in `controller.errors`.
- `tests/test_app.py` — the ITEM05_REG test now runs the **real `app.main()`**: real CTk window on the main thread, real pystray menu, app.py's own `on_open`/`on_exit` (only `TrayIcon.run` replaced by a worker thread that clicks "Open window", starts the listener, waits for the dispatcher's own notify + a main-thread drain, then clicks Exit). Asserts `tk_violations == []` **and** `errors == []` (L20) after the loop ended. `show()` overridden only to record its thread; never maps a window.
- `tests/test_window.py` — new `test_the_switch_follows_a_refused_start` (real window + L18 wedged listener); the old REG became `test_worker_thread_requests_only_queue`, now waiting for the dispatcher notify and asserting `errors == []`; fixed the "once per test" docstring (root is session-scoped).
- `tests/app_helpers.py` — `StuckListener` / `make_stuck_controller` / `release_stuck` (test-only, L15).
- No production change outside `window.py`; `listener.py`, `settings.py`, `tray.py`, `app.py`, lock, `--paused` rule untouched.

**Test radius**
- `py -3 -m pytest -q` → **101 passed** (99 before, +2), 3 consecutive runs.
- `py -3 -m pytest -q tests/test_app.py -k ITEM05_REG` → 1 passed. `tests/test_window.py -k refused_start` → 1 passed.
- Pre-fix mutation evidence: old snapshot cache → refused-start test fails `switch shows 1, listening False, errors ['the previous listener has not stopped yet']`; `on_open=window.show` → REG fails (it passed the old REG); `on_state_changed` calling `_render()` → REG fails on `tk_violations == ['vcv-dispatch', …]`.
- Manual check: `py -3 app.py --paused --show` (listening OFF, no mic/keys) → window 568×747 px (440×560 logical @125 %), screenshot `%TEMP%\vcv_v005_window_after.png` (not in repo); process I started stopped, **no `app.py` python left** (PID 51088 is the user's old console listener, untouched). RSS (working set, same run pair): hidden **184,412 kB** / shown **186,992 kB** → **+2.6 MB** (second pair 186,584 → 186,868 kB, +0.3 MB; target < 40 MB met).

**Per finding**
1. Major — switch desynced after a refused start → **fixed** + pinned by the new test.
2. Major — REG injected its own `on_open`, app.py's bridge unguarded → **fixed**: REG drives app.main's real callbacks; `on_open=window.show` now fails.
3. Gate-2 reason — REG never exercised a dispatcher notify, asserted too early, no L20 side effect → **fixed**: waits for `vcv-dispatch` notify + a drain, asserts `tk_violations` and `controller.errors` after the loop ends.
4. Minor — `status_text` Tk call unguarded → **fixed** (plus `_build`, `_render`).
5. Minor — conftest session Tcl-init retry outside Gate-1 list → **kept**: it re-raises after 5 attempts, so it cannot mask a breakage; removing it re-opens a measured 3/10 flake.
6. Minor — test_window docstring "once per test" → **fixed** (session-scoped).
7. Minor — item says double-click, pystray fires the default item on a single left click → **report only** (matches Gate 1).
8. Minor — fixed `wraplength=400` on a resizable window → **not changed**: needs a `<Configure>` rebind = new behaviour, UX only, outside the defect.

**DOCS FOR ARCHITECT** — unchanged from the previous round: add `window.py` to the Files list, `app.py` is `py -3 app.py [--paused] [--show]` with Tk's `mainloop()` on the main thread, tray menu now status / Listening / Open window (default) / Exit, `controller.py` also owns `commands`, `history` (50) and `snapshot()`, and `requirements-dev.txt` still lacks `customtkinter`.

## LESSONS PROPOSED
- A widget that flips itself on click must be rendered from its own state (`widget.get()`), never from a "last snapshot" cache: the refused path leaves the snapshot unchanged (v0-05 switch showed ON while paused).
- Overriding a widget method in a test still catches the wiring defect only if the override keeps the main-thread guard (`show()` records + `_assert_main_thread()`); a no-op override would let `on_open=window.show` pass again.
- Assert a thread-rule regression AFTER the dispatcher has notified (a subscribe-recorder that waits for `vcv-dispatch`) and on `controller.errors == []`: `_notify` swallows a subscriber's Tk error, so `tk_violations` alone can be read too early.

REGRESSION: test_the_app_bridge_queues_every_tray_click_ITEM05_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_app.py -k ITEM05_REG
DONE 41e6ca7
