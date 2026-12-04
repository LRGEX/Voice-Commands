## Q1 — does it fix the item completely? **PASS**

Three claims from the diff, each verified at file:line and by measuring the pre-fix tree (`git archive 8ad247d` in temp):

1. **Startup failure leaked the lock.** Pre-fix `app.py` built `AppController()`/`TrayIcon()` *before* the `try`, so a setup exception skipped the `finally` entirely (lock + dispatcher leaked). Now `app.py:32-45` constructs inside the `try` and `app.py:56-62` releases idempotently in `finally`. `test_tray_main_releases_the_lock_when_setup_fails` **fails on 8ad247d** (`probe.acquire()` False) and passes at 189ef76 — real regression.
2. **A refused start never repainted the tray.** `controller.py:109-118` now notifies on refusal (outside `_toggle_lock`); the added assertion in `test_a_run_that_misses_the_join_budget_is_never_doubled:279` **fails on 8ad247d** ("a refusal must repaint…"). Real regression.
3. **`toggle()` read `listening` unlocked** (`controller.py:179-182`) — now under `_run_lock`. Correct, no sibling callers share the faulty pattern (`grep listening` → only `_start_listener`/`stop_listener`/`_note_end`, all under `_run_lock`; `app.py`/`tray.py` never touch the listener).

Rest of the item holds up: lock before any settings I/O (`app.py:34`, `discord_clip_voice.py:47`), `--paused` starts no listener/mic (`app.py:80`), exit-from-tray never joins itself (`controller.py:190-196`, `:169-170`), main-thread loop has a timeout (`app.py:50`), subscriber exceptions recorded (`controller.py:249-253`), gate note 1 honoured (`_note_end:214-216`, `stop_listener:184-186`). pystray/Pillow/ctypes citations check out against the installed 0.19.5: `_base.py:191/196` (run must be main thread), `:214` `run_detached`, `_win32.py:130-131` non-daemon, `:133-134` WM_STOP, `_base.py:249` `if self._running`, `:308` `_mark_ready`, `:390-403` setup thread, `:127-137/:146-152` icon/title setters, `_util/win32.py:160` `szTip WCHAR*128`, `_win32.py:99-112`, `:283`, `_base.py:314-332`.

## Test commands + results
- `py -3 -m pytest -q` → **81 passed** (10.4 s).
- `py -3 -m pytest -q tests/test_app.py tests/test_tray.py tests/test_controller.py tests/test_lock.py` → **25 passed**.
- Pre-fix tree (temp copy of 8ad247d + current tests): lock test **FAILED**, refusal-notify assertion **FAILED**; the two gate-note-1 tests **passed** there (they pin behaviour that already existed — mutation-checked: with `if self.state != STATE_ERROR`/`== STATE_LISTENING` replaced by `True`, both fail).
- Regression strength of the ITEM04 test: with the join deleted it **still passes**; with the join *and* the aliveness guard deleted it **still passes** (the test's `wait_until(...) == []` before the next toggle removes the overlap it is meant to test). The real invariant is carried by `test_a_run_that_misses_the_join_budget_is_never_doubled` (fails when the guard is removed) and the join by `test_toggle_on_listens_and_toggle_off_pauses` (fails when the join is removed).
- Independent tray smoke check (temp script, unique lock name, listener off): `icon.visible=True` in ~0.1 s, title "Voice Commands — paused", Exit → pystray non-daemon thread dead in 0.1 s, no threads left, lock released, exit 0. No mic, no keys, real lock name untouched, my processes gone.

**Test-quality:** real libs throughout (real pystray objects, real Pillow, real Vosk model injected, real WAV bytes, real Windows mutex with per-test names); fakes are narrow seams (`Sender`, `_FakeRun`, `_StuckListener`), not catch-alls; `icon.run()` never called in the suite. Weakness: `tests/app_helpers.py::tray_module` catches every `Exception`, so a genuinely broken module is reported as "not built yet" (same fail, worse diagnosis).

## Q2 — findings
- **minor** — ITEM04 (the item's named REGRESSION test) cannot fail for the doubling defect it names; measured above. Fix: drop the `wait_until` between cycles (deterministic because `stop_listener` joins) or add an immediate off→on assertion. The invariant is nevertheless pinned by the sibling test, so no gap in the suite.
- **minor** — `subscribe()` still documents "on the dispatcher thread", but the refusal path calls `_notify()` on the caller's thread (`controller.py:113`), so `tray.refresh` (`tray.py:95-107`, unlocked check-then-set on `_image`/`_title`) can run concurrently; worst case a briefly stale title. Fix the docstring or route the refusal through the dispatcher.
- **minor** — the refusal text is only visible when it is `errors[0]` (`controller.py:87`); with an earlier settings error the tray repaints an old message and "has not stopped" stays hidden.
- **minor** — `pystray`/`pillow` are declared only in `requirements-dev.txt`; `py -3 app.py` on a fresh checkout fails until v0-06 touches `Start.bat` (out of scope here).
- **minor** — `tray.stop()` gives up after `READY_TIMEOUT`; if pystray never reaches `_mark_ready`, `icon.stop()` no-ops and the non-daemon loop thread can keep the process alive (edge only).
- No blocker: no scope creep, `listener.py`/`settings.py`/`CLAUDE.md`/`.forge/`/`Start.bat`/model untouched, no weakened or deleted tests, no destructive git/file ops.

## LESSONS PROPOSED
- A toggle-cycle test that waits for `listener_threads() == []` before the next start can never detect a double listener: delete the join *and* the aliveness guard and it still passes (measured, v0-04). Assert the thread count immediately after the off-toggle.
- `tests/app_helpers.tray_module` mirrors a module's absence and a syntax error into the same "not built yet" fail: keep one log line of the swallowed exception so a real load error is diagnosable.

VERDICT: ACCEPT
