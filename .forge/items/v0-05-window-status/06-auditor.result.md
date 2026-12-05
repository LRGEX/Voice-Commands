Verified everything I need. Writing the audit.

## Q1 — does it deliver the item completely? **FAIL (one binding requirement)**

Verified at file:line, not from the message:

- **Main-thread Tk / queue bridge** — PASS. `app.py:56` (root built on main), `app.py:71` (`mainloop`), `window.py:104-113` (`request`/`on_state_changed` are Tk-free), tray callbacks are queue-only (`tray.py:134-144`), drain via `root.after(100)` (`window.py:118-141`). Nothing off-main touches Tk today (grepped every call site; `_assert_main_thread` guards `start/drain/show/hide/close/_on_switch`).
- **Commands/Recent/notice/close-hides/Exit** — PASS. Rows `window.py:249-262`, `-265-285`; notice hides (`-287-299`); `WM_DELETE_WINDOW → hide` (`window.py:122`); Exit joined+destroyed (`app.py:46-51`, test_app real-mainloop run).
- **Switch "follows the real state (also from the tray)"** — **FAIL**: `window.py:293-301` only repaints when the *snapshot value changed* since the last render, while a click already flipped the switch visually. Reproduced with a real window + a listener that misses its 2 s join (L18 state, `controller.py:180-186`):
  ```
  1 listening=True  switch=1 status='listening (1 command)'
  2 listening=False switch=0 status='paused'                     # stop timed out
  3 listening=False switch=1 status='paused'  errors=['the previous listener has not stopped yet']
  ```
  After the refused start the switch shows **ON while the app is not listening** (and cannot start), until the user clicks again. The online tests only cover successful toggles (`tests/test_window.py:305-345`); no test covers a refused/failed start (`grep "not stopped yet" tests/` → nothing). Fix is one line (compare against `listening_switch.get()`, or always `select()/deselect()`).

**Test commands + results** (my run, HEAD `12de626`, clean tree): `py -3 -m pytest -q tests/test_window.py` → **14 passed** (6.4 s); `pytest -q tests/test_tray.py tests/test_app.py` → **11 passed** (3.9 s); full `py -3 -m pytest -q` → **99 passed** (22.9 s). No real key/mic (conftest guards intact); no process left behind by me.

**Fail-before** (`04-failbefore.result.md`): before-tree fails with `Failed: window.py is not built yet` — that proves *module absence* only; it is the maximum possible evidence for a NEW-CODE item, so the regression test's *ability to catch an off-main Tk call* is not demonstrated, only asserted. That makes the wiring gap below matter more.

**Test-quality finding (major)**: the ITEM05_REG test injects its **own** queue-only callback — `tests/test_window.py:365-366` (`on_open=lambda: window.request("open")`) — so the production bridge `app.py:59` (`on_open=lambda: window.request("open")`) is never invoked by any test (`test_app.py:52` records `on_open` and never calls it). Mutation `on_open=window.show` (a direct Tk call from the pystray thread — exactly the defect this test exists for) survives all 99 tests. The test does genuinely cover `window.on_state_changed` (dispatcher `_notify` → queue) and the window's own guard.

## Q2 — findings

**Major**
1. Switch/state desync after a refused start (`window.py:293-301`) — see Q1 repro; violates the binding "follows the real state" line and is untested.
2. Regression test bypasses the production tray→window bridge (`tests/test_window.py:365-366` vs `app.py:59`); the app's `on_open` wiring has zero coverage.

**Minor**
- `status_text` calls Tk (`self.status_label.cget`, `window.py:96-99`) with no `_assert_main_thread`, contradicting the module docstring ("Every Tk-touching method starts with `_assert_main_thread()`", `window.py:13-16`). No off-main caller today.
- `tests/conftest.py:50-91` adds a session-wide autouse fixture that retries `CTk()` 5×; test-only infrastructure outside the Gate-1 file list. I could not reproduce the claimed Tcl flake (0/25 runs × 13 roots in a plain process); it cannot mask a persistent breakage (re-raises after 5), so harmless but unverified.
- `tests/test_window.py:5` says "root is created once per test"; it is session-scoped (`:58-60`).
- Item wording says default item = *double*-click; pystray fires the default item on a **single** left click (`_win32.py:203-204`, `_base.py:629-637`) — matches Gate 1, report only.
- Fixed `wraplength=400` (`window.py:191`) vs a resizable window: text will not rewrap on resize (UX only).

**Checks that came back clean**: `listener.py`/`settings.py` untouched; no new deps; lock idempotent on the double-release path (`instance_lock.py:71-76`); `_remember`/`snapshot` use only `_run_lock` (no lock inversion, Gate-1 correction 1 obeyed); `toggle()` runs off the Tk thread (correction 2 obeyed); `--paused` still never loads settings (test_app passes); tests never run the icon or touch the real desktop; no protected/forbidden path touched; tree clean.
**RSS (item requires numbers)**: measured myself — baseline 49.8 MB, controller+root+window **hidden 56.8 MB**, **shown 58.4 MB** → shown adds **1.6 MB** (target < 40 MB met). The builder's own two numbers are in the result I was not given.

## LESSONS PROPOSED
- A widget that flips itself on click plus a "last rendered value" cache desyncs when the action is refused: compare against the widget's real state, and test the refused path (v0-05 switch showed ON while paused).
- A test that injects its own copy of a production callback does not cover the app's wiring: with `on_open=window.show` at `app.py:59` the ITEM05_REG test still passes.

VERDICT: REJECT: switch shows Listening ON while paused after a refused start (window.py:293-301, untested) + the ITEM05_REG test injects its own on_open, so app.py's real tray→Tk bridge is unguarded (on_open=window.show survives all 99 tests)
