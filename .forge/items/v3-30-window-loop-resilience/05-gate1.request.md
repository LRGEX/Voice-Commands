# Gate 1 request — item v3-30-window-loop-resilience (2026-12-12T00:21:00.245Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-30-window-loop-resilience / Tier 1 (code, risk high, gate-effort high)

SYMPTOM            reproduced (the mechanism; the 3-day installed instance was NOT touched):
                   scratch dir only, repo clean (`git status --porcelain` + HEAD d94b8de identical
                   before/after; `/tmp/vcf30b/*.py` in the OS temp dir).
                     A healthy pass drain jobs: ['after#3']
                     B caught by the caller: RuntimeError: simulated _render failure
                     B right after the RAISING pass: drain jobs: [] | _running: True | _draining: False
                     C one later 'exit' request, NO timer left: drain jobs: [] | _exit_requested: False | requests still queued: 1
                   (/tmp/vcf30b/repro_drain.py: the REAL StatusWindow on a real CTk root, real
                   controller/model, `_render` patched to raise, live `after` jobs counted by their
                   script). One raising pass ends the 100 ms chain while `_running` stays True; every
                   later tray "open"/"exit" stays queued forever.
                   The lost exception is MEASURED too (/tmp/vcf30b/tk_report2.py):
                     Tk report_callback_exception calls: [('RuntimeError', 'after-callback failure', True)]
                     both None: traceback.print_exc() returned and wrote nothing
                   Tk catches an `after` callback's raise and only calls `report_callback_exception`
                   (default: print to stderr); build_exe.py:118 builds `--windowed`, where
                   sys.stdout/stderr are None, so the original incident's exception is unrecoverable.
                   grep: no report_callback_exception / excepthook / error file in the product
                   (only controller.py:206 `_sound_error_logged`).
                   Second start: app.py:67-69 takes the lock before any window exists; a failed
                   acquire prints "already running" and returns 0 (pinned at tests/test_lock.py:66-79).

ROOT CAUSE         MEASURED (unchanged by the REJECT). `StatusWindow.drain()` (window.py:766-824) is
                   the ONLY consumer of `self.requests` (`get_nowait` at :778; producers are
                   `request()` :750, `on_state_changed()` :754, worker tuples). The re-arm is the last
                   statement of a pass that did not raise:
                     window.py:819-822   if self._exit_requested: self._shutdown()
                                         elif self._running: self.root.after(self.drain_ms, self.drain)
                     window.py:823-824   finally: self._draining = False
                   No `except`: one raise in the queue loop, `_render`, `show`, `_finish_*`,
                   `_render_level`/`_render_age` unwinds out of drain, Tk reports it to a stderr that
                   the windowed exe does not have, and the after-chain is gone (0 jobs, measured).
                   Items are popped BEFORE handling (:778), so a raising item is not retried.
                   Show-event guard gap, MEASURED: `python -c "import conftest;
                   print(conftest._is_production_quit_event(r'Local\\VoiceCommands.Show'))"` -> False.
                   root conftest.py:21,58-61 wraps only `quit_request._kernel32` and compares only
                   `Local\VoiceCommands.Quit`, so a new show module's own `_kernel32` is unguarded.
                   MEASURED (grep): every existing `app.main(...)` call in tests passes a unique
                   `quit_event_name` (tests/test_lock.py:73,94, test_app.py:73,172,246,
                   test_quit.py:143, test_self_test.py:100,113) -> deriving `f"{quit_event_name}.Show"`
                   isolates them without edits.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- window.py `drain()` only (:766-824, no new method, cadence and `_draining` guard unchanged): wrap
  the whole pass (queue loop -> `_render` -> update poll -> level/age polls) in
  `try/except Exception: error_log.log_exception("drain")`; handle `_exit_requested`
  (`_shutdown()`) in its own guarded block -> `error_log.log_exception("drain shutdown")` +
  best-effort `self.root.quit()` (itself guarded) so `mainloop()` ends and app.py's idempotent
  `finally` finishes teardown; then the ONE re-arm at :819-822, outside the guarded pass, under
  `self._running and not self._exit_requested`; `finally: _draining = False` unchanged.
- New `error_log.py` (stdlib): `default_path()` = `dirname(settings.default_path())` + `error.log`;
  `install(path=None, root=None)` resolves once (any failure -> disabled, never raises), saves and
  replaces `threading.excepthook` and `root.report_callback_exception`; `log_exception(where)` /
  `reset(root=None)` (restore both, clear globals); append = `timestamp + where +
  traceback.format_exception(...)` under one `threading.Lock`, de-duplicate an identical traceback
  into a counter (written as `repeated N more times` before the next different block), truncate to
  the last 64 KB after any append above 256 KB; no `sys.stderr` assumption; no-op until installed.
- New `show_request.py` (mirrors quit_request.py:43-131): own `_kernel32`; auto-reset
  `CreateEventW(None, False, False, name)`; `EVENT_NAME = r"Local\VoiceCommands.Show"`;
  `name_for(quit_name)` = `EVENT_NAME` when `quit_name is None` else `f"{quit_name}.Show"` (resolved
  in the body, L67); `wait` (100 ms), `close`, `_open`, `request_show(name)` -> SetEvent + close, and
  False on `ERROR_FILE_NOT_FOUND`/`OSError` (never swallow `AssertionError`).
- conftest.py (root, ONE addition; SCOPE must name it): `try: import show_request except
  ImportError:` -> None; refuse `show_request.EVENT_NAME` (normcase, `/`->`\`) on `CreateEventW` and
  `OpenEventW` via a second `_GuardedKernel32`-style wrapper; autouse fixture like
  `no_real_quit_event` (:58-63), non-fatal when the module is absent (fail-before loads).
- app.py: `error_log_path=None` param; `error_log.install(path=error_log_path, root=window.root)`
  after `StatusWindow(...)`; in the lock-failed branch call
  `show_request.request_show(show_request.name_for(quit_event_name))` BEFORE the print, still
  `return 0`; `show_event = None` before `try`, create it next to the quit event, start
  `vcv-show-watch` (daemon; loops while `not stop_watching.is_set()`, 100 ms auto-reset waits, only
  `window.request("open")`); `finally`: stop, join, `show_request.close(show_event)`,
  `error_log.reset(window.root)`, then `quit_request.close(quit_event)` LAST. `--quit`/`--self-test`
  untouched (above the lock).
- Registration (L63): `self_test._check_imports` (:63-66), tests/test_packaging.py PRODUCT_MODULES
  (:19-24) and LOCAL_MODULES (:25-26) gain `error_log` and `show_request`.
- ITEM.MD EDIT — needed by the Gate, and NO role may write `.forge/**` (assignment: read-only;
  ledger standing rule). The Architect must apply these two lines before the builder:
  `TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py
  tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py
  tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py
  tests/test_commands_editor.py` and `conftest.py (show-event guard only)` in SCOPE.
REGRESSION: tests/test_window_loop_resilience.py — `py -3 -m pytest -q tests/test_window_loop_resilience.py`
  - `test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG` — B: real StatusWindow on
    `shared_root`, `_render` raises once, the pending drain job cancelled first, then count `after
    info` jobs whose script names `drain` (measured 1 healthy / 0 after the raise). Pre-fix: 0 != 1.
  - `test_later_requests_are_still_handled_after_a_raise_VC330B_REG` — B: after the raising pass,
    queue "exit", pump Tk ~350 ms: `_exit_requested`/the on_exit fake fired exactly once and the
    queue is empty. Pre-fix: still queued, 0 jobs.
  - `test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG` — A: 200 identical
    exceptions -> ONE block; a different one -> TWO blocks + `repeated 199 more times`; size <=
    256 KB after over-quota writes; a directory as path does not raise.
  - `test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG` — B: `assert
    "error_log_path" in inspect.signature(app.main).parameters` first (plain boolean, RL10), then
    real `app.main(..., error_log_path=tmp)` with the recording window/tray: `root.
    report_callback_exception` replaced, one call writes a record, `threading.excepthook` likewise,
    and `%APPDATA%\VoiceCommands\error.log` never appears.
  - `test_a_second_start_asks_the_running_window_to_show_VC330E_REG` — B: real InstanceLock held on
    a unique name + real `app.main(lock_name=..., quit_event_name=...)` returns 0 and
    `show_request.name_for(quiet_name)` was signalled; with the real window/tray fakes the watcher
    queues exactly ONE "open", `show()` ran on `MainThread` (`tk_violations == []`), no
    `vcv-show-watch` thread survives.
  - `test_a_test_may_not_touch_the_production_show_event_VC330F_REG` — A canary in the shape of
    tests/test_quit.py:170-202: the guard refuses `show_request.create` and `_open` on
    `EVENT_NAME`; a real handle is closed if the guard regressed; a test-unique name still works.
  All new modules are reached through `app_helpers.tray_module`, never module-level (L18/RL10);
  every new-API call is preceded by an `inspect.signature` boolean pin.
  Must stay green (the corrected TEST-CMD, exactly those 10 files): tests/test_window.py,
  test_app.py, test_quit.py, test_self_test.py, test_packaging.py (unchanged behaviour),
  test_window_responsiveness.py (one-re-arm pin :888-924), test_lock.py (lock-held branch and
  setup-failure cleanup), test_logo_mark.py + test_commands_editor.py (they scan `after info` /
  drive `drain()`). MEASURED green at d94b8de this pass: test_lock + test_window_responsiveness
  = 24 passed in 31.28 s; test_logo_mark + test_commands_editor = 38 passed in 96.77 s.

ALTERNATIVES CONSIDERED
- Move only the re-arm into `finally` (no `except`): the chain survives but the exception is still
  lost in the windowed build, so the next incident again has an unknown cause; rejected (point 2 of
  EXPECTED makes the log part of the fix).
- Catch per queue item only: the reported failure class (`_render`, `_render_level`) is OUTSIDE the
  loop, so the chain would still die; rejected.
- Put the show helpers in `quit_request.py` to reuse `_kernel32` and avoid a conftest edit: the
  module must still be auto-reset (quit's is manual) and the guard still compares only the quit
  name, so a conftest change is unavoidable; a separate module keeps the two contracts readable.

RISK / BLAST RADIUS
- Every window behaviour passes through drain: exactly one `after(100)` per pass, no swallowed exit,
  `_shutdown`'s `_running`/`_exit_requested`/`_teardown_done` contract unchanged. Covered by
  test_window_responsiveness and test_window/test_commands_editor.
- After the fix a drain failure no longer reaches Tk's reporter: only the log carries it, so the
  256 KB cap + de-dup are load-bearing (a 10 Hz failing render must not fill the disk).
- `error_log.install()` with no path resolves `settings.default_path`, which tests/conftest.py
  `no_real_appdata` (:40-47) turns into an AssertionError -> install must catch and disable; the
  new tests pass an explicit tmp path.
- A new named kernel object: only signalled through `name_for(quit_event_name)`, and the root guard
  refuses `EVENT_NAME`; the canary pins that. `request_show` closes every handle it opens (L46).
- The show watcher must be a daemon, stopped and joined in `app.py`'s `finally` before
  `quit_request.close` (a stray 100 ms wait would delay shutdown; test_quit.py:161-167 checks the
  watcher list).
- Must NOT change: 100 ms cadence / one re-arm per drain; the single exit path (tray Exit and
  `--quit` only queue "exit"); `--self-test`/`--quit` above the lock; settings.py and the settings
  file; listener/controller/tray/updater behaviour.

QUESTION FOR ARCHITECT
Gate 1 rejected the item's TEST-CMD, but item.md still carries the pre-REJECT text (MEASURED at this
spawn) and no role may write `.forge/**`. Will the Architect apply the two item.md lines in the last
PLAN bullet now (the rectified TEST-CMD + `conftest.py` in SCOPE) before the builder runs — otherwise
the runner's rerun stays narrow and a second Gate 1 REJECT escalates a correct investigation.

## LESSONS PROPOSED
- [runner] A Gate 1 REJECT whose only fix is an item.md edit has no owner: src/machine.ts:1128
  re-dispatches the investigator automatically, roles are read-only, and the ledger forbids `.forge/**`
  — MEASURED: item.md still held the pre-REJECT TEST-CMD at spawn 03, so the same REJECT was set to
  repeat and escalate. The reject path needs an Architect stop (or ASK_USER) before the re-spawn.
- Tk silently ends a raising `after` chain: it only calls `report_callback_exception` (measured
  `[('RuntimeError', 'after-callback failure', True)]`) and a `--windowed` build has both streams
  None, where `traceback.print_exc()` writes nothing and does not raise. Pin a periodic chain by
  counting the armed `after` jobs, never by "the loop looks fine".
```
</｜DSML｜ parameter>
</｜DSML｜ invoke>
</｜DSML｜ calls>

## Input 2

### Investigator packet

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

## Input 3

### User answer

Architect answer (2026-12-12): done as asked. `item.md` now carries the rectified `TEST-CMD` (adds tests/test_window_responsiveness.py, tests/test_lock.py, tests/test_logo_mark.py, tests/test_commands_editor.py) and `SCOPE` (adds root `conftest.py`, show-event guard only, like its quit-event guard). No product decision was needed; proceed with the revised investigator plan.

## Item

ITEM: v3-30-window-loop-resilience — one exception in the window's drain loop must never stop the app from opening its window (or exiting); errors are logged; a second start shows the running window
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12: "window doesnt open anymore … even closing the app from task manager and opening it again" + "fix this problem period to not show again".
SYMPTOM (measured by the Architect, 2026-12-12, installed 2.4.1):
1. The installed app (PID 42848, started 2026-12-08 23:51) ran 3+ days, listening, but its window never opened again.
   `py-spy dump`: MainThread idle in `Misc.mainloop` (app.py:137), tray thread in pystray `_mainloop`, listener and
   dispatcher idle — nothing stuck. `VoiceCommands.exe --quit` was ignored (process still alive after 8 s).
2. Root mechanism: `StatusWindow.drain()` (window.py:766-823) is the ONLY consumer of `self.requests` (tray "open",
   "exit", `--quit`, refresh, worker results). It re-arms its 100 ms timer only at the END of a pass that did not raise
   (window.py:821-822, inside `try`; the `finally` only clears `_draining`). Any exception in one pass (in `_render`,
   `show`, `_finish_*`, `_render_level`, …) ends the chain forever: mainloop keeps running with no timer, so every
   later request is queued and never handled.
3. The exception is lost: the frozen exe is windowed (no stderr), Tk's `report_callback_exception` prints to stderr,
   and the app has no error log. The original exception of this incident is unknown.
4. A new start while the stuck instance runs prints "already running" and exits 0 (app.py:66-69): it does not ask the
   running instance to show its window, so the user sees nothing at all.
EXPECTED:
1. `drain()` ALWAYS re-arms its timer while `_running` and no exit was requested, even when a pass raises. The raising
   pass is logged (point 2); the queue item that raised is not retried forever; later requests ("open", "exit") are
   still handled. The one-re-arm-per-drain rule (the `_draining` guard) and the 100 ms cadence stay.
2. An error log at `%APPDATA%\VoiceCommands\error.log` (the settings folder; path injectable for tests): Tk callback
   exceptions (`report_callback_exception`), drain-pass exceptions, and uncaught thread exceptions (`threading.excepthook`)
   are appended with a timestamp and the traceback. Bounded (e.g. rotate or truncate above ~256 KB). A failure to write
   the log never raises into the app. The same traceback repeated every 100 ms must not flood the file (rate-limit or
   de-duplicate).
3. A second start while an instance holds the lock asks the running instance to SHOW its window (a named event like
   `quit_request.py`, e.g. `Local\VoiceCommands.Show`, test-only names injectable like `quit_event_name`), then exits 0.
   The running instance's watcher only queues `window.request("open")` (never Tk off the main thread). `--quit` and
   `--self-test` keep their current behaviour.
4. Tests run with no real mic, no real keys, no settings write outside tmp, and test-only event/lock names (L46).
   New modules must be registered in `self_test.py` and `tests/test_packaging.py` (L63).
SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if
  any), conftest.py (show-event guard only, like its quit-event guard), self_test.py + tests/test_packaging.py
  (registration only), tests/test_window_loop_resilience.py (new).
  Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py,
  actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-30-window-loop-resilience/05-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 05)
