Q1 — does it fix the item completely?

**Assigned claims from this diff: PASS.**
1. *A refused start repaints the tray* — `start_listener` now calls `_notify()` after `_toggle_lock` (`controller.py:103-115`), and the extended `test_a_run_that_misses_the_join_budget_is_never_doubled` pins it. Measured against pre-fix `8ad247d` (temp copy of the pre-fix tree + HEAD test files): the assertion `any("has not stopped" in text for text in seen)` **FAILED** there — correct defect, not tautological.
2. *A setup error releases the lock* — `app.py:43-62` builds the controller/tray inside `try` and null-guards the `finally`; `test_tray_main_releases_the_lock_when_setup_fails` **FAILED** on `8ad247d` (probe `acquire()` False). Root cause confirmed at `app.py:30-62` (lock → try → finally release).
3. *Pins for gate note 1 and the self-join guard* (added by this diff, guarding code that already existed): non-tautological — I mutated the temp HEAD copy three ways and each test went red: `_note_end` guard → `if True` → test 1 FAILED; `stop_listener` `state != STATE_ERROR` → `if True` → test 2 FAILED; unconditional dispatcher join → self-join test FAILED (`controller.py:188-196`, `:204-215`).

**Item-level FAIL (the diff does not cause it, but the item is not complete):** an unexpected listener end changes state and **never notifies subscribers**. `_run_listener`'s finally calls `_note_end` (`controller.py:199-215`); the Listener's last event is `{"type":"stopped"}` (`listener.py:157`) and `_handle` deliberately changes nothing for it (`controller.py:245-247`), so the dispatcher's `_notify()` (`controller.py:228`) fires while the state is still `listening`, and `_note_end` then sets `paused`/`"listener ended"` with no notify. The tray keeps the previous icon/title **forever** (no further event arrives). Measured with a real `TrayIcon` + real `Listener` on `phrase.wav`, 3/3 runs:

```
EOF title  = 'Voice Commands — listening (1 command) — last: discord clip that 1.00'
EOF tooltip= 'Voice Commands — paused (listener ended) — last: discord clip that 1.00'
(toggle-off path is fine: the pause happens before the "stopped" event is dispatched)
```

Reachability: with the real mic, `run()` only ends via error (notifies) or stop (state set before the event), so today the stale path needs an injected/WAV source (gate note 2's manual mode, tests, future sources). The controller nonetheless defines and displays that state; the tray contradicts it and there is no test asserting tray ↔ controller agreement.

Test commands + results (project repo, unmodified):
- `py -3 -m pytest -q` → **81 passed** (10.4 s)
- `py -3 -m pytest -q tests/test_app.py tests/test_controller.py tests/test_tray.py tests/test_lock.py` → **25 passed**
- pre-fix `8ad247d` temp tree + HEAD `tests/` (model copied in): lock test FAILED, refusal assertion FAILED, the two pin tests passed as expected
- mutation checks on temp HEAD copy: 3/3 red as listed above

Test-quality note: no accept-anything fake; `_FakeRun`/`_StuckListener` fake only `run()`/`stop_event`, never the controller logic, and `_FakeRun`'s `shown` event makes the error precede the end deterministically (L12-style). Fail-before in `09-failbefore.result.md` ran **only** `tests/test_app.py -k ITEM04`, so the two new controller tests and the new lock test had no runner fail-before evidence — I supplied it by hand above.

Q2 — findings
- **major** — tray status not notified on the unexpected-end path (`controller.py:204-215`; `tray.py:92-103` only repaints from `refresh`). Fix: `_notify()` after the state change, outside `_run_lock`, plus a test `tray.icon.title == controller.tooltip[:TITLE_MAX]` after a WAV EOF. (If the Architect judges it out of this item, it must at least be pinned as a follow-up; the UI would otherwise lie about the state.)
- **minor** — `subscribe()` still documents "on the dispatcher thread" (`controller.py:98-100`) while the refusal path notifies on the caller's thread (`controller.py:113`), so `tray.refresh` (`tray.py:92-103`) can run concurrently; a Tk subscriber in v0-05 would be a real hit. Still open from audit 10.
- **minor** — nothing tests `app.main(start_listening=False)` / `--paused` (no `Listener`, no `sounddevice` stream — gate note 2's mode); only the manual check covers it, and `tests/conftest.py` would merely catch a mic, not a missing-mode bug.
- **minor** — `requirements-dev.txt` now declares pystray/pillow, but no runtime requirements exist: after a Start.bat-only install, `py -3 app.py` fails at import. Out of scope here (Start.bat), so: **DOCS FOR ARCHITECT** — v0-06 must add `pystray pillow` to Start.bat, and CLAUDE.md's *Files* section should list `app.py`, `tray.py`, `controller.py`, `instance_lock.py` and the tray entry (`py -3 app.py [--paused]`).
- **minor** — manual check: 6 s (item said ~10 s) and the real process was "stopped by me"; the Exit click was exercised in-process, not on the live icon. Residual risk is the real WM_STOP-from-click path; a single real click would settle it.

## LESSONS PROPOSED
- A state change made on the listener thread (`_note_end`) must notify subscribers itself: the run's final `stopped` event is usually dispatched *before* it, so the tray keeps the previous title (measured 3/3 stale).
- Pin tray/controller agreement (`tray.icon.title == controller.tooltip`) after every terminal state (EOF, error, toggle), not just `controller.state`.
- [runner] Fail-before with a `-k` selector covers only the tests it selects: four new tests in this diff, two with no pre-fix run at all.

VERDICT: REJECT: tray keeps a stale "listening" icon/tooltip after the listener ends on its own — controller.py:204-215 changes state without notifying, and no test asserts tray/controller agreement.
