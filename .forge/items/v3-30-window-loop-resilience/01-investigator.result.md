```
ITEM / TIER
v3-30-window-loop-resilience / Tier 1 (code, risk high, gate-effort high)

SYMPTOM            reproduced (mechanism, not the 3-day run): a script in the OS temp dir
                   (/tmp/vcf-repro/repro3.py, repo untouched — `git status --porcelain` + HEAD d94b8de
                   identical before/after) drove the REAL StatusWindow on a real CTk root:
                     A healthy pass re-arms: 1 drain job(s)
                     raising pass: simulated _render failure
                     B after the RAISING pass: 0 drain job(s); _running = True
                     C queued, unhandled: ['exit', 'open'] | exit_requested = False
                   (repro_drain.py shows the same after a raise: `drain jobs: []`, queue still holds
                   ['exit','open']). The 3-day installed instance itself was NOT touched (read-only role).
                   A `--quit` against a live, undrained event object returns 1 after 1.00 s
                   (quit_request.request_quit, timeout=1.0, unique test name) = "ignored"; it returns 0
                   only after the owner closes the handle — exactly the observed "--quit ignored, process
                   alive after 8 s" (wait loop is 10 s, quit_request.py:109-131).
                   Missing log: no `report_callback_exception`/`excepthook`/error-file anywhere
                   (grep: only controller.py:206 `_sound_error_logged`). `--windowed` at build_exe.py:118,
                   and measured: with sys.stdout=sys.stderr=None `traceback.print_exc()` writes nowhere
                   and does not raise → the original exception is unrecoverable for the same reason.

ROOT CAUSE         MEASURED. `StatusWindow.drain()` (window.py:766-824) is the only consumer of
                   `self.requests` (window.py:778 is the only get; the only producers are request()
                   :750, on_state_changed() :754, and worker threads :3694, :3893, :5122, :5130).
                   The 100 ms re-arm is the LAST statement of a pass that did not raise:
                     window.py:819-822   if self._exit_requested: self._shutdown()
                                         elif self._running: self.root.after(self.drain_ms, self.drain)
                     window.py:823-824   finally: self._draining = False
                   There is no `except`, so one raise anywhere in the pass (the queue loop, `_render`,
                   `show`, `_finish_apply/_finish_refresh/_finish_settings_transfer`, `_render_level`,
                   `_render_age`) unwinds out of drain; Tk catches it in `CallWrapper.__call__` →
                   `report_callback_exception` → `print(..., file=sys.stderr)` + `traceback.print_exception`
                   (tkinter/__init__.py, measured source), which in the windowed exe writes nowhere.
                   Result: `_running` True, `_draining` False, the after-chain gone (0 jobs, measured) —
                   mainloop stays idle forever, so tray "open", refresh, worker results, `--quit`'s
                   "exit" all queue and are never handled. Matches the Architect's `py-spy dump`
                   (MainThread idle in mainloop, nothing stuck).
                   Secondary, MEASURED by reading app.py:66-69: the lock is taken before any window
                   exists and a failed acquire only prints "Voice Commands: already running" + `return 0`
                   (pinned by tests/test_lock.py:66-79). A second start therefore never reaches the
                   running instance: nothing appears on screen.
                   Optional third cause I checked and cleared: nothing else re-arms drain — `start()`
                   (window.py:757-764) is the only other arming site.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `drain()` only (no new method, no cadence change): one `try/except Exception` around the
  whole pass (queue loop → `_render` → update poll → level/age polls) → `error_log.log_exception("drain")`;
  handle `_exit_requested` (`_shutdown()`) in its own guarded block, logging + best-effort `root.quit()`
  if it raises; then the ONE re-arm, moved out of the pass's try and guarded by
  `self._running and not self._exit_requested` (:819-822 keeps its place, `finally: _draining = False`
  unchanged). Items are already popped before handling (:778), so the raising item is never retried.
- New `error_log.py`: `default_path()` = `dirname(settings.default_path())` + `error.log` (so
  tests/conftest.py's autouse `no_real_appdata` keeps every `app.main()` test off the real file);
  `install(path=None, root=None)` resolves once into a module global (any failure → logging disabled),
  sets `threading.excepthook` and `root.report_callback_exception`; `record(...)`/`log_exception(where)`
  append `timestamp + where + traceback`, de-duplicate an unchanged traceback into a repeat count,
  truncate above ~256 KB, `makedirs(exist_ok=True)`, never raises, no-op until installed.
- New `show_request.py` (mirrors the measured quit_request.py:43-131 pattern): auto-reset
  `CreateEventW(None, False, False, name)` + `wait`/`close`/`request_show(name)` (SetEvent then
  CloseHandle, fire-and-forget, True/False); `EVENT_NAME = r"Local\VoiceCommands.Quit.Show"` and
  `name_for(quit_name) = quit_name + ".Show"` resolved in the body (L67), so every test-unique
  `quit_event_name` yields a test-unique show name and root conftest.py's production-quit guard covers
  the show event transitively — no edit to any conftest.py needed.
- app.py: create the show event next to the quit event (`quit_event_name`-derived name), start a
  `vcv-show-watch` daemon whose only act is `window.request("open")` on a signalled event (100 ms wait,
  cleared by `stop_watching`), stop + join it in the `finally` before `quit_request.close`; in the
  lock-failed branch call `show_request.request_show(name)` BEFORE printing "already running" and still
  `return 0`; `error_log.install(root=window.root)` after `StatusWindow(...)`. `--quit`/`--self-test`
  stay above the lock and untouched.
- Registration (L63): `self_test._check_imports` (:63-66), `tests/test_packaging.py` PRODUCT_MODULES
  (:19-24) and LOCAL_MODULES (:25-28) each gain `error_log` and `show_request`.
REGRESSION: file `tests/test_window_loop_resilience.py`; run `py -3 -m pytest -q tests/test_window_loop_resilience.py`
  - `test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG` — KIND B (real StatusWindow on
    `shared_root`, real controller/model; `_render` patched to raise; pending drain job cancelled first,
    then `after info` jobs whose script names `drain` counted — measured as `('1570909552896drain','timer')`).
    Pre-fix fails: 0 jobs != 1.
  - `test_later_requests_are_still_handled_after_a_raise_VC330B_REG` — B: after the raising pass, a
    queued "exit"/"open" is handled on the next drain (`_exit_requested`/`shown_from`) and the poisoned
    queue item was handled exactly once.
  - `test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG` — A (`error_log` via
    `app_helpers.tray_module`, tmp path): 200 × the same exception → one block; a different one → two
    blocks + a repeat count; size ≤ 256 KB after over-quota writes; an unwritable path does not raise.
  - `test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG` — B: real `app.main()` with
    a recording window/tray → `root.report_callback_exception` is replaced and one call writes a record;
    `threading.excepthook` likewise; no `%APPDATA%\VoiceCommands\error.log` appears.
  - `test_a_second_start_asks_the_running_window_to_show_VC330E_REG` — B: a real `InstanceLock` on a
    unique name is held, real `app.main(lock_name=…, quit_event_name=…)` returns 0 and the derived show
    event was signalled; with the real window/tray fakes the watcher queues exactly one "open" and
    `show()` ran on `MainThread` (`tk_violations == []`).
  All new modules are imported only through `tray_module`/`getattr`, never at module level (L18/RL10);
  pre-fix failures are plain assertions ("error_log.py is not built yet", 0 != 1, flags False).
  Must stay green: the item's TEST-CMD (tests/test_window.py, test_app.py, test_quit.py,
  test_self_test.py, test_packaging.py) plus tests/test_window_responsiveness.py (its
  `test_a_drain_inside_a_drain_keeps_exactly_one_100ms_rearm`, :889 — the one-re-arm pin),
  tests/test_lock.py (already-running message/exit 0), tests/test_logo_mark.py and
  tests/test_commands_editor.py (they scan `after info`).

ALTERNATIVES CONSIDERED
- Only move the re-arm into a `finally` (no `except`): chain survives, but the exception is still lost
  in the windowed build — the next incident would again have an unknown cause; rejected (the item's
  point 2 makes the log part of the fix).
- Catch per queue item only: the reported failure class (`_render`, `_render_level`) lives outside the
  loop, so the chain would still die; rejected.
- A file flag / named pipe / socket for "show" instead of a kernel event: more moving parts, no
  per-logon-session scoping, and quit_request.py's event pattern is audited and already test-shaped;
  rejected. (Windows Event Log for errors: new dependency + real system state; rejected.)

RISK / BLAST RADIUS
- Every window behaviour passes through drain: the wrapper must keep exactly one `after(100)` per pass
  and must not swallow exits. Covered by the responsiveness pin and test_window.py's drain-driven tests.
- After the change a `_render`/`_render_level` failure no longer reaches Tk's reporter: it is only in the
  log, so the bound + dedup are load-bearing (a 10 Hz failing render must not fill the disk).
- `error_log.install()` at startup resolves `settings.default_path`; under tests that call raises
  (tests/conftest.py `no_real_appdata`), so install must catch and disable — no real APPDATA write.
- A new named kernel object: it must be created/signalled only through names derived from the injected
  quit name (a real show name implies a real quit name, which root conftest.py already refuses).
- The show watcher must be a daemon, stopped and joined in `app.py`'s `finally` (test_quit.py:174 probes
  `vcv-quit-watch`; a stray wait would delay shutdown).
- Must NOT change: 100 ms cadence and one re-arm per drain; the single exit path (tray Exit and `--quit`
  both only queue "exit"); `_shutdown`'s `_running`/`_exit_requested`/`_teardown_done` contract;
  `--self-test`/`--quit` being above the lock; the settings file and `settings.py`.

QUESTION FOR ARCHITECT
A raising `on_exit` (`app.shutdown`) sets `window._running = False` first (window.py:5219-5220), so per
expected rule 1 no re-arm happens and the process would stay alive with no window and no timer (today,
and after a log-only fix). May the fix, in that one guarded block, log the failure and also issue a
best-effort `self.root.quit()` so `app.py`'s idempotent `finally` finishes the teardown — or is
logging alone the agreed contract for that edge?

## LESSONS PROPOSED
- A raising Tk `after` callback silently ends its chain: Tk catches it in `CallWrapper.__call__` →
  `report_callback_exception` → stderr, and a `--windowed` build has `sys.stdout/stderr = None`, where
  `traceback.print_exc()` writes nowhere and does not raise (measured). Pin a periodic chain by counting
  the armed `after` jobs (`after info <id>` scripts), never by "the loop looks fine".
- The 100 ms re-arm of `drain()` sits inside the `try` (window.py:821-822), so any raise in a pass kills
  the ONLY consumer of `requests` while `_running` stays True: every later request queues forever.
```
