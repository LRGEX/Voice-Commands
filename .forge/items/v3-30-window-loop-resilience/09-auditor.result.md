## Q1 — does it fix the item?

**Root cause (verified at file:line, not from the message).** `self.requests` still has exactly one consumer: `get_nowait` only at `window.py:786` (writers at 751, 755, 3716, 3915, 5144, 5152). The re-arm moved out of the guarded pass: `window.py:836-844` — one `after(self.drain_ms, self.drain)`, `elif self._running`, reached after `except Exception: error_log.log_exception("drain")` (821-823). The `_draining` guard (774-780, `finally: 841-842`) and the 100 ms cadence are unchanged. `_shutdown()` is guarded with a best-effort `root.quit()` fallback (826-840) so a raising `on_exit` cannot strand a timerless `mainloop`. **PASS for EXPECTED 1/2's mechanics.**

**EXPECTED 3 is only half built — FAIL.** `app.py:109-120` `watch_show()` does `window.request("open"); return`: the watcher answers the **first** second start and then exits; every later second start signals an auto-reset event nobody waits on, so the window stays hidden and the user sees nothing again — the reported symptom, recurring after one use. Reproduced with a console probe (all names test-unique, `AppController`/`StatusWindow`/`TrayIcon` faked, no Tk mapping, `error_log_path` in temp):

```
poke1 -> True    poke2 -> True
vcv-show-watch threads still alive: []
requests the window received: ['open']        (a second poke never arrives)
```

`watch_quit` may return after one signal; `watch_show` may not (the user hides the window with the X, then starts the exe again — that is the normal loop).

**Tests I ran** (repo tree untouched: `git status` outside `.forge` = 0 entries; no worktree created by me):
- `py -3 -m pytest -q <TEST-CMD>` → **99 passed, 1 skipped** (pre-existing `skipif not BUILD_RUN`, `tests/test_self_test.py:126`), 269.5 s.
- `py -3 -m pytest -q tests/test_window_loop_resilience.py` → **6 passed**, 9.6 s.
- Read `07-failbefore.result.md`: VC330A fails pre-fix on `assert raised == []` driving the real `StatusWindow.drain()` with the real timer — it fails for THIS defect, is not tautological, and would catch a re-introduction. NEW-TESTS-CMD covers the only copied file that holds tests; VC330B/C/D/E/F before-modes all fit their purpose (module-not-built / missing kwarg / missing module).

**Test-quality note.** The drain→log wiring is **unpinned**: ran VC330A+VC330B with `window.error_log.log_exception` replaced by a counting no-op (temp `-p` plugin) → `2 passed`. Deleting `error_log.log_exception("drain")` (window.py:822) keeps both green, and in a test tree `_path` is `None` anyway, so nothing would have been written. EXPECTED 1 explicitly requires "the raising pass is logged"; only `error_log` in isolation (VC330C) is pinned. Also: VC330D's `_shutdown`-raises fallback (826-840) is untested. Gate-1's `_window_exists` barrier note was not followed (VC330D/E use `threading.Timer(0.2, on_exit)`); 6 plain repeats + 1 run with `updater.sweep_leftovers` delayed 0.6 s all passed, so the hazard is unproven — minor.

## Q2 — what it introduces

**major**
1. One-shot show watcher (`app.py:117-120`) → repeated second starts are silent no-ops (probe above); EXPECTED 3 says a second start shows the window, with no "once" qualifier.
2. Drain error logging unpinned (see above): the incident's cause would be lost again if that one line regressed.
3. `VC330F_REG` violates this repo's own canary rule (`tests/test_quit.py:176-179`, "it never signals anything"): `request_show(show_request.EVENT_NAME)` **SetEvent's the user's live show event** if the autouse guard regresses — their window pops onto the desktop — before the assertion fails. It is also redundant: `request_show` calls `_open` (which catches only `OSError`), already covered by the `_open` case. Fix: drop the `request_show(EVENT_NAME)` case; keep create/`_open`/derived-name.

**minor**
4. `error_log._write` flushes `_repeats` only when a *different* traceback arrives (`error_log.py:_write`): the tally of the last, usually longest, repeat series is never written (lost on kill). Dedup is allowed by the item, so minor.
5. If `_shutdown()` raises **and** `root.quit()` also raises (`window.py:829-840`) the re-arm is skipped and the timerless mainloop returns; unpinned by any test.
6. Same re-arm-at-end-of-pass shape remains in `check_model` (`window.py:3769`) and the `anim_tick` chain — outside this item's scope, informational only.

**No scope creep:** 8 files, all in SCOPE (app/conftest/error_log/self_test/show_request/test_packaging/new test/window); no deps, no protected paths, `.forge` untouched by the commits; existing tests changed only by the L63 registration.

## LESSONS PROPOSED
- A watcher that answers a repeated user action must not `return` after the first signal (a second start after the user hid the window again is a silent no-op) — pin two pokes (evidence: 2 pokes → 1 "open", watcher thread gone).
- A canary for a guard around a REAL kernel event must never signal it: `request_show(EVENT_NAME)` pops the user's window when the guard regresses (contrast `tests/test_quit.py:176-179`).
- Pin the LOGGING wiring, not just the log module: a no-op `window.error_log.log_exception` still passes VC330A/B.

VERDICT: REJECT: repeated second starts are silently ignored after the first (app.py:117-120 one-shot watcher); drain's error-log wiring has no test (VC330A/B pass with it no-opped); VC330F signals the live show event if its guard regresses.
