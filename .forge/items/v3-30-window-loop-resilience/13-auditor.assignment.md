# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).
- Test level: a level-C test (full program run) where a level-A direct call gives the same proof is a finding (builder.md
  "Test levels", issue #107); so is a level-C file without an `E2E because` line.

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (20b36aece7d03492ac25c982a94eb69b7ef6f2cc..40e90b5d75eff20ecc7c675966eeba27311cec74)

```
diff --git a/app.py b/app.py
index 72faa74..66ac105 100644
--- a/app.py
+++ b/app.py
@@ -112,12 +112,16 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         Same rule as watch_quit: never Tk off the main thread, so the main
         thread's drain() runs the very `show()` the tray's Open item does. A
         daemon with a 100 ms auto-reset wait, so it cannot hold the interpreter
-        open and one signal is one open.
+        open.
+
+        Unlike watch_quit it NEVER returns after one signal: the user hides the
+        window again with the X and starts the exe again, again and again, so
+        every second start must reach a waiter -- a one-shot watcher would make
+        every start after the first a silent no-op (v3-30 audit).
         """
         while not stop_watching.is_set():
             if show_request.wait(show_event):
                 window.request("open")
-                return
 
     def shutdown():
         """The main thread's exit path, run from StatusWindow.drain()."""
diff --git a/tests/test_window_loop_resilience.py b/tests/test_window_loop_resilience.py
index b35052d..a3a0240 100644
--- a/tests/test_window_loop_resilience.py
+++ b/tests/test_window_loop_resilience.py
@@ -84,8 +84,11 @@ def pump(root, predicate, timeout=3.0):
 
 # ---- the defect itself: one raising pass must not end the chain ------------
 
-def test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG(controller, windows):
+def test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG(controller, windows,
+                                                               tmp_path):
     """REGRESSION: VC330A_REG - a raising pass is logged and the timer re-arms."""
+    error_log = app_helpers.tray_module("error_log")
+    log_path = tmp_path / "logs" / "error.log"
     window = windows(controller)
     cancel_drain_jobs(window)
     assert drain_job_ids(window) == []
@@ -93,22 +96,31 @@ def test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG(controller, wind
     def raising_render():
         raise RuntimeError("simulated _render failure")
 
-    window._render = raising_render
-    window._dirty = True
-    window._running = True
-    raised = []
+    # The LOGGING WIRING is the pin, not just error_log.py in isolation (v3-30
+    # audit: deleting `error_log.log_exception("drain")` left this test green).
+    error_log.install(path=log_path)
     try:
+        window._render = raising_render
+        window._dirty = True
+        window._running = True
+        raised = []
         try:
             window.drain()
         except Exception as error:      # pre-fix the raise unwinds out of drain()
             raised.append(error)
+        jobs = drain_job_ids(window)
+        cancel_drain_jobs(window)
     finally:
         window._running = False
+        error_log.reset(None)
 
-    jobs = drain_job_ids(window)
-    cancel_drain_jobs(window)
     assert raised == [], "drain() must contain a failing pass and log it"
     assert len(jobs) == 1, f"the 100 ms drain chain was not re-armed: {jobs}"
+    assert log_path.is_file(), "the raising drain pass wrote no error log"
+    text = log_path.read_text(encoding="utf-8")
+    assert "simulated _render failure" in text, \
+        "the drain pass's exception never reached the error log"
+    assert "drain" in text, "the log record does not say where it came from"
 
 
 def test_later_requests_are_still_handled_after_a_raise_VC330B_REG(controller, windows):
@@ -148,6 +160,42 @@ def test_later_requests_are_still_handled_after_a_raise_VC330B_REG(controller, w
     assert window.requests.empty()
 
 
+def test_a_raising_on_exit_is_logged_and_the_loop_is_quit_VC330H(
+        controller, windows, tmp_path, monkeypatch):
+    """A raising on_exit sets `_running = False`, so nothing would re-arm.
+
+    The guarded `_shutdown()` block is the only thing that ends that stranded
+    `mainloop()` (window.py:826-840): the cause goes to the log and the
+    best-effort `root.quit()` lets app.py's idempotent `finally` finish.
+    """
+    error_log = app_helpers.tray_module("error_log")
+    log_path = tmp_path / "logs" / "error.log"
+    window = windows(controller)
+    cancel_drain_jobs(window)
+    quits = []
+
+    def raising_exit():
+        raise RuntimeError("simulated shutdown failure")
+
+    window.on_exit = raising_exit
+    window._running = True
+    window._exit_requested = True
+    monkeypatch.setattr(window.root, "quit", lambda: quits.append(1))
+    error_log.install(path=log_path)
+    try:
+        window.drain()
+    finally:
+        cancel_drain_jobs(window)
+        window._running = False
+        window._exit_requested = False
+        error_log.reset(None)
+
+    assert quits == [1], "a raising on_exit stranded a timerless mainloop"
+    text = log_path.read_text(encoding="utf-8")
+    assert "drain shutdown" in text
+    assert "simulated shutdown failure" in text
+
+
 # ---- the error log: bounded, de-duplicated, never raising ------------------
 
 def test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG(tmp_path):
@@ -339,12 +387,97 @@ def test_a_second_start_asks_the_running_window_to_show_VC330E_REG(
             if thread.name == app.SHOW_WATCHER_THREAD] == []
 
 
+def test_every_second_start_asks_the_window_to_show_VC330G_REG(
+        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
+    """REGRESSION: VC330G_REG - EVERY second start shows it, not only the first.
+
+    The user's normal loop: hide the window with the X, start the exe again --
+    again and again. A watcher that answers one signal and returns makes every
+    later start a silent no-op (the auto-reset event then stays signalled with
+    no waiter), which is the reported symptom coming back after one use.
+    """
+    app = app_helpers.tray_module("app")
+    show_request = app_helpers.tray_module("show_request")
+    assert "quit_event_name" in inspect.signature(app.main).parameters
+    show_name = show_request.name_for(unique_quit_event_name)
+    assert show_name != show_request.EVENT_NAME, "the test uses a real event name"
+    settings_path = tmp_path / "VoiceCommands" / "settings.json"
+    settings_path.parent.mkdir(parents=True, exist_ok=True)
+    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    controllers, windows = [], []
+
+    def make_controller():
+        made = app_helpers.make_controller(settings_path, model)
+        controllers.append(made)
+        return made
+
+    class RecordingWindow(app.StatusWindow):
+        """The real window; show() is recorded, so nothing is mapped on screen."""
+
+        def __init__(self, *args, **kwargs):
+            super().__init__(*args, **kwargs)
+            self.shown_from = []
+            windows.append(self)
+
+        def show(self):
+            self.shown_from.append(threading.current_thread().name)
+            self._assert_main_thread()
+
+    class RecordingTray:
+        """No icon: two second-start pokes, then the Exit click."""
+
+        def __init__(self, controller, on_exit=None, on_open=None):
+            self.on_exit = on_exit
+
+        def run(self):
+            threading.Thread(target=self.poke_twice, name="vcv-test-poke",
+                             daemon=True).start()
+
+        def poke_twice(self):
+            try:
+                # Exit may only be queued once the Tk loop is really up (the
+                # CTk titlebar prelude race pinned in tests/test_app.py).
+                app_helpers.wait_until(
+                    lambda: bool(windows) and getattr(
+                        windows[0].root, "_window_exists", False), timeout=10)
+                for expected in (1, 2):
+                    show_request.request_show(show_name)
+                    app_helpers.wait_until(
+                        lambda: len(windows[0].shown_from) >= expected, timeout=3)
+            finally:
+                self.on_exit()
+
+        def stop(self):
+            pass
+
+    monkeypatch.setattr(app, "AppController", make_controller)
+    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
+    monkeypatch.setattr(app, "TrayIcon", RecordingTray)
+
+    code = app.main(start_listening=False, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name)
+
+    assert code == 0
+    assert windows, "app.main() did not build the window"
+    window = windows[0]
+    assert window.shown_from == ["MainThread", "MainThread"], \
+        f"a second start was ignored after the first: {window.shown_from}"
+    assert window.tk_violations == []
+    assert window._closed is True
+    assert [thread for thread in threading.enumerate()
+            if thread.name == app.SHOW_WATCHER_THREAD] == []
+
+
 def test_a_test_may_not_touch_the_production_show_event_VC330F_REG():
     """REGRESSION: VC330F_REG - the suite guard refuses the user's show event.
 
     The same canary shape as `test_quit.py`'s quit-event one: it never signals
-    anything, and if the guard regresses the handle it leaves is closed here at
-    once (create/open + close neither signals nor removes the user's event, L42).
+    anything -- it only CREATES or OPENS a handle, and if the guard regresses
+    the handle it leaves is closed here at once (create/open + close neither
+    signals nor removes the user's event, L42). `request_show()` is therefore
+    NOT probed with the production name: a regressed guard would SetEvent the
+    user's live event and pop their window onto the desktop (v3-30 audit); its
+    `_open()` call is the case just above.
     """
     show_request = app_helpers.tray_module("show_request")
 
@@ -363,8 +496,6 @@ def test_a_test_may_not_touch_the_production_show_event_VC330F_REG():
     assert refused(lambda: show_request._open(show_request.SYNCHRONIZE,
                                               show_request.EVENT_NAME)) is True, \
         "a test may open the user's real show event"
-    assert refused(lambda: show_request.request_show(show_request.EVENT_NAME)) is True, \
-        "a test may signal the user's real show event"
     assert refused(lambda: show_request.create(
         show_request.name_for(quit_request.EVENT_NAME))) is True, \
         "a test may create the app's derived show event"
```

## Gate 1 decision (Architect)

APPROVE — revised plan, show-event guard, and rectified `TEST-CMD` match `item.md` and cover the full failure mode cleanly.

Notes for the builder and auditor:
- **`window.py` `drain()`**: Keep the guarded `_shutdown()` block with best-effort guarded `self.root.quit()` so a raising `on_exit` still lets `app.py`'s idempotent `finally` complete teardown rather than stranding a timerless `mainloop()`. Keep the single re-arm (`if not self._exit_requested and self._running: self.root.after(self.drain_ms, self.drain)`) outside the pass's `try/except`, and keep `finally: self._draining = False` unchanged.
- **`error_log.py`**:
  - Resolve `settings.default_path()` at call time inside `default_path()` (`import settings`, never `from settings import default_path`, L67) so `tests/conftest.py`'s `no_real_appdata` intercepts it; `install(path=None, root=None)` catches `Exception` (including `AssertionError` under pytest) and disables file writing without raising.
  - Guard against double `install()` overwriting the saved original `threading.excepthook` / `root.report_callback_exception`. In `reset(root=None)`, restore `threading.excepthook`, restore/remove `root.report_callback_exception` cleanly (avoid leaving an extra bound-method cycle if it was not originally in `root.__dict__`), and clear dedup state so tests stay isolated.
  - Keep all file I/O and dedup state under one `threading.Lock`, never assume `sys.stderr`/`sys.stdout` are non-`None`, and bound the file (truncate to the last ~64 KB after any append pushing it over 256 KB, keeping UTF-8 / line boundaries clean).
- **`show_request.py` & root `conftest.py`**:
  - Resolve `EVENT_NAME` in function bodies (L67). In `request_show()`, close every opened handle in `finally` (L46), return `False` on `ERROR_FILE_NOT_FOUND` / `OSError`, and never swallow `AssertionError` so the root `conftest.py` guard always fails tests loudly.
  - Root `conftest.py`: keep the `try: import show_request except ImportError:` guard so fail-before loads cleanly, and include a canary in `VC330F_REG` covering `create()`, `_open()`, and `request_show()` on `show_request.EVENT_NAME`.
- **`app.py`**:
  - Initialize `show_event = None` and `show_watcher = None` before `try:`, create `show_event` inside `try:`, and install `error_log` right after `StatusWindow(...)`.
  - In `finally:`, stop and join both watchers (`vcv-quit-watch` and `vcv-show-watch`), call `error_log.reset(window.root if window is not None else None)` before `window.close()`, close `show_event`, release `lock`, and close `quit_event` LAST (L39).
- **Tests (`tests/test_window_loop_resilience.py`)**:
  - In `VC330B_REG`, also pin that a raising queue item (e.g. `show()` raising once on `"open"`) is popped and not retried forever while a later `"open"`/`"exit"` is still handled.
  - In `VC330D_REG` / `VC330E_REG`, override `show()` in the recording window so no window is mapped onto the user's screen (L27), use the CTk `_window_exists` barrier before triggering exit (as in `tests/test_app.py`), and verify hooks are restored after `app.main()` returns.
  - Cite official library/Win32 doc URLs or installed-package paths for every new external API call (`CreateEventW`, `OpenEventW`, `SetEvent`, `WaitForSingleObject`, `CloseHandle`, `threading.excepthook`, `tkinter.Misc.report_callback_exception`, `traceback.format_exception`). Do not edit `CLAUDE.md` or `.forge/**` (put any doc updates under `DOCS FOR ARCHITECT`).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `11-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs its narrow radius once and the runner's TEST-CMD rerun is the proof (F167: the full suite runs at batch end).
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).
- RL11 [F168/05,06,09,10,11 · F168-r/01,05 · F169b-r/05,06,07,09,10] A parser or classifier that decides PASS must be COMPLETE: use an
  ALLOW-list of measured shapes/options (never a deny-list of filters), treat any unrecognised line or option as fail/fallback, prove completeness by the tool's own marker on the stream that carries it; resolve a git rev before trusting an empty `git diff` (a bad rev = an EMPTY diff).
- RL12 [F168-test-env/01,03,04 · F169a-r/06,08 · F169b-r/07] Fixtures never depend on the caller's env (runner runs carry FORGE_RUNNER_ACTIVE=1); git helpers check exit codes; runRunner/fixture-commit cases set an explicit timeout.