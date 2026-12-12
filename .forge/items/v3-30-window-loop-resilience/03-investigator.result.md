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
