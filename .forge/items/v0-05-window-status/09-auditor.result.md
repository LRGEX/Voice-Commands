## Q1 — Does it fix the item? **PASS**

**Claim 1 — the switch follows the real state after a refused start.** PASS. `window.py:233-237` now compares the widget (`listening_switch.get()`) with the snapshot instead of a "last rendered" cache; `select()/deselect()` run only when they differ. Verified by mutation in a temp worktree: restoring the old snapshot-cache logic makes `test_the_switch_follows_a_refused_start` fail with `switch shows 1, listening False, errors ['the previous listener has not stopped yet']` — exactly the audited defect.

**Claim 2 — the REG drives app.py's real tray→window wiring.** PASS. `app.py:57-59` builds the real `StatusWindow` and real `on_open=lambda: window.request("open")`; `tests/test_app.py:86-171` runs the real `app.main()`, real pystray menu items, and replaces only `TrayIcon.run`. Mutation `on_open=window.show` makes `ITEM05_REG` FAIL (it passed the old, self-injected-callback test).

**Item completeness:** history `deque(maxlen=50)` under `_run_lock` (`controller.py:30,69,283-299`), `snapshot()` (`:290`), commands kept after stop (`:155`), tray "Open window" default (`tray.py:120`), close hides (`window.py:140-157`), Exit teardown (`app.py:47-54`, `window.py:325-332`), window content (`window.py:170-300`), main-thread root + `--show` (`app.py:57-66`), SIGINT queue-only (`app.py:43-45,63-64`). `git diff 1ef9331..HEAD -- listener.py settings.py CLAUDE.md .forge vosk-... Start.bat` is empty. RSS measured myself: baseline 53.0 MB, hidden 61.7 MB, shown 61.9 MB → **+0.27 MB** (< 40 MB target).

## Tests run
- `py -3 -m pytest -q` → **101 passed**, 21.40 s.
- `py -3 -m pytest -q tests/test_app.py -k ITEM05_REG` → **1 passed**.
- `08-failbefore.result.md`: before (1ef9331) exit 1, `AttributeError: module 'app' has no attribute 'StatusWindow'`; after (41e6ca7) exit 0. That before-failure proves the feature is absent, not the thread rule (unavoidable for NEW-CODE); my two mutation runs above are the real evidence the tests catch a re-introduction.

## Test-quality note
Real CustomTkinter / pystray / Listener / Vosk / WAV, injected sender and audio, no mic/keys, unique tray names. Fail-before is module-absence only; mutation covers the teeth.

**Minor gap (verified):** the thread guard wraps `StatusWindow` methods only. `on_open=lambda: window.root.after(0, window.show)` — a Tk call from pystray's thread, forbidden by the binding design — **passes ITEM05_REG** in my worktree run. The REG pins "no Tk call off main" at the window-method boundary, not at `root`. Also, under `on_open=window.show` the REG fails via an incidental CTk `TclError: ... application has been destroyed` (the aborted open skips the worker's waits, so Exit lands before `mainloop`), not via the intended `tk_violations`/`shown_from` assertions — still a failure, but indirectly.

## Q2 findings

**Minor**
- Guard perimeter above (`root.after` off-main passes the REG).
- `window.root` is created/withdrawn on the main thread and all production callbacks are queue-only (`app.py:59`, `tray.py:132-144`), so the gap is test-only today.
- Item's L19 "toggle from the window" checks window↔controller only (`tests/test_window.py:317-345`); tray title is asserted in the tray-toggle segment and in EOF/error tests, not for the window-off toggle.
- `Exit` worst case is 2 s listener join + 2 s dispatcher join (`controller.py:29`, `exit`), i.e. 4 s > the item's "within 3 s"; the test exercises only the fast path (passes, ~ms). L18 makes a wedged run unkillable anyway.
- `tests/conftest.py:50-91` session Tcl retry is outside the Gate-1 file list (carry-over; retries only the exact Tcl marker, re-raises after 5).
- Item says "default item = double-click"; pystray runs the default item on a single left click (`tray.py:19-21` cites `_win32.py:203-204`) — matches Gate-1, report only. Fixed `wraplength=400` on a resizable window (UX only).

No protected/forbidden path touched; no new deps; no leftover process from this audit (only the user's console listener PIDs 40412/51088 remain; no `app.py`). Temp worktree removed.

## LESSONS PROPOSED
- A thread-rule test that wraps only the object's methods misses Tk calls made through `root.after`: `on_open=lambda: window.root.after(0, window.show)` passed v0-05's ITEM05_REG while violating the queue-only rule (verified in a temp worktree).
- A mutation that aborts a worker's flow can make the REG fail through an incidental Tcl crash instead of the intended assertion: after `on_open=window.show` the test died in `CTk.mainloop` on a destroyed root, never reaching `tk_violations`/`shown_from`.

VERDICT: ACCEPT
