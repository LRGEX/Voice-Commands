## Q1 — does it fix the item?

**Claim 1 — the Listening switch follows the real state after a refused start · PASS.** `window.py:233-237` compares `listening_switch.get()` with the snapshot and calls `select()`/`deselect()` only on a mismatch, instead of caching the last snapshot value. The refused path it targets is real: `controller.py:180-186` keeps the unjoined run and `_start_listener` (`controller.py:134-139`) appends the error and leaves `listening` False. Verified myself: in a temp worktree at `41e6ca7` I restored the pre-fix snapshot cache in `_render_status`; `tests/test_window.py:350` then fails with the intended message `switch shows 1, listening False, errors ['the previous listener has not stopped yet']` (`test_window.py:381`), not an incidental error. Fix is complete on the widget path; `toggle()` still runs off Tk (`window.py:310-318`, Gate-1 corr. 2).

**Claim 2 — app.py's own tray→window bridge is now driven · PASS (with a perimeter gap, minor).** `tests/test_app.py:86-171` runs the real `app.main()` (`app.py:33-71`), the real `pystray` menu, and the real `on_open=lambda: window.request("open")` (`app.py:59`), replacing only `TrayIcon.run`; it asserts `tk_violations == []`, `controller.errors == []` and `shown_from == ["MainThread"]` **after** `mainloop` returns. Mutations I ran in a temp worktree: `on_open=window.show` → FAIL; `on_state_changed → self._render()` → FAIL (`controller.errors` non-empty). So the wiring is pinned. Gap: `on_open=lambda: window.root.after(0, window.show)` — a Tk call from the tray thread — **passes** the REG (verified); the guard wraps window methods, not `window.root`, so the item's literal "no Tk off main" claim is broader than the test.

**Item completeness (read at file:line):** history `deque(maxlen=50)` + `_remember` under `_run_lock` (`controller.py:69,283-299`), `snapshot()` copies (`:290`), last loaded commands kept after a stop (`:155`), tray "Open window" `default=True` (`tray.py:120`), close → `hide()` (`window.py:322-323`), exit path `app.py:47-54`, `--paused` still never loads settings, recent/commands/notice rendering (`window.py:200-300`). `git diff 1ef9331..HEAD` touches no forbidden path (`CLAUDE.md`, `.forge`, `listener.py`, `settings.py`, `Start.bat`, model) — checked empty.

**Test commands + results (mine, main checkout `41e6ca7`, clean tree):**
- `py -3 -m pytest -q tests/test_app.py -k ITEM05_REG` → **1 passed** (1.39 s)
- `py -3 -m pytest -q tests/test_window.py::test_the_switch_follows_a_refused_start tests/test_window.py::test_worker_thread_requests_only_queue` → **2 passed** (3.68 s)
- full `py -3 -m pytest -q` → **101 passed** (21.67 s)
- `08-failbefore.result.md`: before 1ef9331 exit 1 (`AttributeError: module 'app' has no attribute 'StatusWindow'`), after 41e6ca7 exit 0. That before-fail is feature absence only — at 12de626 the correct wiring already existed, so no before-tree can fail for the *wiring* defect. The new switch test is **not** in the runner's fail-before (`-k ITEM05_REG` selects the test_app test only); I proved its teeth by mutation, not by trusting it.
- RSS (my own measurement, window only, no tray): baseline 53.4 MB, hidden 60.8 MB, shown 62.4 MB → shown adds **1.62 MB** (target < 40 MB met).
- No process left by me (only pre-existing `discord_clip_voice.py` PIDs 40412/51088 and Hermes pythons); temp worktree removed, `git worktree list` clean.

**Test-quality note.** Real CustomTkinter/pystray/Listener/Vosk/WAV; injected sender and audio; conftest guards intact; no mocks of the thing under test. Two limits: the guard perimeter (root.after hole) and the app REG's failure mode for `on_open=window.show` is an incidental `TclError: ... application has been destroyed` in `wm_state`, not the intended `failures`/`shown_from` assertion (it still fails, so no false pass).

## Q2 — findings

**Blocker/major: none.**

**Minor**
1. `on_open=lambda: window.root.after(0, window.show)` — a Tk call from pystray's thread — survives `ITEM05_REG` (verified). Production callbacks are queue-only today (`app.py:59`, `tray.py:132-144`), so this is a coverage-perimeter gap, not a shipped defect.
2. App REG's mutation failure is incidental (Tcl text "application has been destroyed"), not the assertion the docstring claims; diagnostic quality only.
3. Exit's "within 3 s" is pinned only on the fast path: a concurrent tray toggle holds `_toggle_lock` across a 2 s listener join, so `controller.exit()`/`shutdown()` (`app.py:49`) can exceed 3 s. Bounded (no hang).
4. L19 "toggle from the window" checks window↔controller only (`test_window.py:317-345`); the tray title is asserted for the tray toggle, EOF and error, not at that instant.
5. `tests/conftest.py:50-91` session-wide Tcl retry is outside the Gate-1 file list (carry-over; retries only the exact marker, re-raises after 5 — cannot mask real breakage).
6. Fixed `wraplength=400` (`window.py:191`) on a resizable window: no rewrap on resize (UX only).
7. `test_worker_thread_requests_only_queue` lost the `_REG` token (superseded by the app-level REG); behavior still covered.
8. In the app REG, if "Exit" were removed/renamed, the `KeyError` is swallowed into `failures` in the `finally` (`tests/test_app.py:156-160`) and no exit request is queued → the suite hangs instead of failing. `test_tray.py` would catch the menu change first, so low risk.

**Observation (not this item):** two `discord_clip_voice.py` listeners are running (PIDs 40412, 51088). `CLAUDE.md` warns that two listeners double-press Alt+C; neither holds the app lock (the tray app can still start). Pre-existing, untouched by me.

## LESSONS PROPOSED
- A thread-rule guard that wraps an object's methods misses a raw `window.root.after(...)` from another thread: `on_open=lambda: window.root.after(0, window.show)` passed v0-05's ITEM05_REG (verified in a temp worktree).
- A fix round that adds a second test for the audited defect must put the item's `_REG` token in that test's NAME; `test_the_switch_follows_a_refused_start` got no runner before-run, so its pre-fix failure was only proven by the auditor's mutation.
- [runner] `-k <ITEM>_REG` fail-before covers only the one named regression test; other new tests in the same diff (here the switch test) silently get no before/after evidence.

VERDICT: ACCEPT
