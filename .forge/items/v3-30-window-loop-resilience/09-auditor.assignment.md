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

## Builder diff (d94b8ded9db8f0b0d2969859d338fc8683f744ff..20b36aece7d03492ac25c982a94eb69b7ef6f2cc)

```
diff --git a/app.py b/app.py
index cadd2f9..72faa74 100644
--- a/app.py
+++ b/app.py
@@ -41,8 +41,10 @@ import signal
 import sys
 import threading
 
+import error_log
 import instance_lock
 import quit_request
+import show_request
 import updater
 from controller import AppController
 from tray import TrayIcon
@@ -50,11 +52,13 @@ from window import StatusWindow
 
 START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s
 WATCHER_THREAD = "vcv-quit-watch"  # --quit's watcher: it only queues the exit
+SHOW_WATCHER_THREAD = "vcv-show-watch"  # a 2nd start: it only queues "open"
 WATCH_JOIN_SEC = 1.0             # its wait is 100 ms, so it stops at once
 
 
 def main(start_listening=True, lock_name=None, show=False, self_test=False,
-         settings_path=None, report_path=None, quit_event_name=None):
+         settings_path=None, report_path=None, quit_event_name=None,
+         error_log_path=None):
     """Run the tray app until Exit; returns the process exit code."""
     if self_test:
         # ABOVE the lock on purpose: the frozen app's own check must run while the
@@ -65,6 +69,11 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
                                               report_path=report_path)
     lock = instance_lock.InstanceLock(lock_name)
     if not lock.acquire():
+        # v3-30: a start while another instance holds the lock asks THAT
+        # instance to show its window, then leaves. Without it the user sees
+        # nothing at all ("already running" goes to a windowed exe's lost
+        # stdout) while the running instance's window stays hidden.
+        show_request.request_show(show_request.name_for(quit_event_name))
         print("Voice Commands: already running")
         return 0
     # The event a `--quit` signals (quit_request.py). Created as soon as this
@@ -78,6 +87,8 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
     tray = None
     window = None
     watcher = None
+    show_event = None
+    show_watcher = None
 
     def request_exit():
         """Any thread (tray, a signal): queue the exit, never do it here."""
@@ -95,6 +106,19 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
                 request_exit()
                 return
 
+    def watch_show():
+        """A second start's watcher: queue "open", nothing else.
+
+        Same rule as watch_quit: never Tk off the main thread, so the main
+        thread's drain() runs the very `show()` the tray's Open item does. A
+        daemon with a 100 ms auto-reset wait, so it cannot hold the interpreter
+        open and one signal is one open.
+        """
+        while not stop_watching.is_set():
+            if show_request.wait(show_event):
+                window.request("open")
+                return
+
     def shutdown():
         """The main thread's exit path, run from StatusWindow.drain()."""
         controller.exit()          # stops and joins the listener + dispatcher
@@ -104,15 +128,22 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
 
     previous_sigint = None
     try:
+        show_event = show_request.create(show_request.name_for(quit_event_name))
         controller = AppController()
         # Start with Windows (v1-03): frozen only, so this is a no-op from source.
         # The old Startup-folder .vbs becomes the Run key entry before the tray
         # and the window show the state, and it also reads the real Run key once.
         controller.migrate_autostart()
         window = StatusWindow(controller, on_exit=shutdown)
+        # v3-30: from here on an uncaught exception is in %APPDATA%'s error.log
+        # instead of a windowed build's lost stderr (error_log.py).
+        error_log.install(path=error_log_path, root=window.root)
         watcher = threading.Thread(target=watch_quit, name=WATCHER_THREAD,
                                    daemon=True)
         watcher.start()
+        show_watcher = threading.Thread(target=watch_show,
+                                        name=SHOW_WATCHER_THREAD, daemon=True)
+        show_watcher.start()
         tray = TrayIcon(controller, on_exit=request_exit,
                         on_open=lambda: window.request("open"))
         tray.run()
@@ -146,12 +177,19 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         stop_watching.set()
         if watcher is not None:
             watcher.join(WATCH_JOIN_SEC)   # its wait is 100 ms: no delay here
+        if show_watcher is not None:
+            show_watcher.join(WATCH_JOIN_SEC)
         if controller is not None:
             controller.exit()
         if tray is not None:
             tray.stop()
+        # The reporters go back BEFORE the root is destroyed (its reporter was
+        # error_log's own, and a windowed build never had a stderr to fall
+        # back to anyway).
+        error_log.reset(window.root if window is not None else None)
         if window is not None:
             window.close()
+        show_request.close(show_event)
         lock.release()
         # LAST (L39): a requester reads the event's disappearance as "the lock
         # is released", so the handle may not go before the line above.
diff --git a/conftest.py b/conftest.py
index 38b3783..c41a5cc 100644
--- a/conftest.py
+++ b/conftest.py
@@ -18,9 +18,33 @@ import pytest
 
 import quit_request
 
+try:
+    import show_request
+    # v3-30: the event a second start signals. Both the module's own name and
+    # the name the app derives from the production quit event belong to the
+    # user's running app and must never be touched by a test.
+    PRODUCTION_SHOW_EVENTS = (
+        show_request.EVENT_NAME,
+        show_request.name_for(quit_request.EVENT_NAME))
+except ImportError:                    # the fail-before tree: nothing to guard yet
+    show_request = None
+    PRODUCTION_SHOW_EVENTS = ()
+
 PRODUCTION_QUIT_EVENT = quit_request.EVENT_NAME
 
 
+def _normalised(name):
+    return os.path.normcase(name).replace("/", "\\")
+
+
+def _is_production_show_event(name):
+    """Is this kernel event name one of the real show events (any casing)?"""
+    if not isinstance(name, str):
+        return False
+    return _normalised(name) in {_normalised(event)
+                                for event in PRODUCTION_SHOW_EVENTS}
+
+
 def _is_production_quit_event(name):
     """Is this kernel event name the user's real one (case/separator variants)?"""
     if not isinstance(name, str):
@@ -62,6 +86,42 @@ def no_real_quit_event(monkeypatch):
     yield
 
 
+class _GuardedShowKernel32:
+    """`show_request._kernel32` with the two name-taking calls checked first."""
+
+    def __init__(self, real):
+        self._real = real
+
+    def _refuse(self, name):
+        if _is_production_show_event(name):
+            raise AssertionError(
+                f"a test touched the production show event: {name} "
+                f"(pass a test-unique quit_event_name)")
+
+    def CreateEventW(self, attributes, manual_reset, initial_state, name):
+        self._refuse(name)
+        return self._real.CreateEventW(attributes, manual_reset, initial_state,
+                                       name)
+
+    def OpenEventW(self, access, inherit, name):
+        self._refuse(name)
+        return self._real.OpenEventW(access, inherit, name)
+
+    def __getattr__(self, name):        # SetEvent, WaitForSingleObject, CloseHandle
+        return getattr(self._real, name)
+
+
+@pytest.fixture(autouse=True)
+def no_real_show_event(monkeypatch):
+    """Fail any test that creates or opens the user's real show event (L42/L46)."""
+    if show_request is None:
+        yield
+        return
+    monkeypatch.setattr(show_request, "_kernel32",
+                        _GuardedShowKernel32(show_request._kernel32))
+    yield
+
+
 @pytest.fixture
 def unique_quit_event_name():
     """A per-test event name: the real one belongs to the user's running app."""
diff --git a/error_log.py b/error_log.py
new file mode 100644
index 0000000..4740aa9
--- /dev/null
+++ b/error_log.py
@@ -0,0 +1,189 @@
+"""The app's one error log: what went wrong when nobody was watching.
+
+`build_exe.py` builds a `--windowed` PyInstaller exe, where `sys.stdout` and
+`sys.stderr` are `None` and `print()` writes nowhere (measured). So both default
+reporters of an exception that nothing catches are silent there:
+
+  * Tk hands an exception raised by an `after`/widget callback to
+    `tkinter.Misc.report_callback_exception`, whose default prints the traceback
+    to `sys.stderr`
+    (https://docs.python.org/3/library/tkinter.html#tkinter.Misc.report_callback_exception).
+  * `threading.excepthook` does the same for an uncaught exception in a worker
+    thread
+    (https://docs.python.org/3/library/threading.html#threading.excepthook).
+
+Everything this module needs is in the stdlib: `traceback.format_exception`
+(https://docs.python.org/3/library/traceback.html#traceback.format_exception)
+turns the exception into the text that goes to the file -- formatting works in
+a `--windowed` build, only printing it was lost.
+
+The v3-30 incident: one raising pass in the window's drain loop ended the only
+timer that reads the window's request queue, and the window never opened again;
+the exception itself was unrecoverable. `install()` replaces both reporters and
+`log_exception()` appends what the app's own code caught, so the next incident's
+cause is in the file:
+
+    %APPDATA%\\VoiceCommands\\error.log
+
+The same traceback can repeat 10 times a second (the drain timer), so an
+unchanged traceback is only counted; a different one flushes the count. The file
+is bounded: above ~256 KB it keeps the last ~64 KB. Every write is best effort --
+a log must never raise into the app or stop a thread.
+"""
+
+import os
+import sys
+import threading
+import time
+import traceback
+
+LOG_NAME = "error.log"
+MAX_BYTES = 256 * 1024       # above this the file is cut back to KEEP_BYTES
+KEEP_BYTES = 64 * 1024       # what survives a truncation (whole lines)
+
+_lock = threading.Lock()     # one writer: both hooks may fire on any thread
+_path = None                 # None = logging disabled (unresolved/unwritable)
+_installed = False
+_original_hook = None        # the threading.excepthook install() replaced
+_root = None                 # the Tk root whose reporter install() replaced
+_root_reporter = None        # its original reporter (when it had one)
+_root_had_reporter = False
+_last_block = None           # the last traceback text written (de-duplication)
+_repeats = 0                 # how often that text repeated since
+
+
+def default_path():
+    """%APPDATA%\\VoiceCommands\\error.log -- the settings folder itself.
+
+    `settings` is imported and resolved HERE (L67), so a test that patches
+    `settings.default_path` (tests/conftest.py's `no_real_appdata`) is heard.
+    """
+    import settings
+
+    return os.path.join(os.path.dirname(settings.default_path()), LOG_NAME)
+
+
+def _resolve(path):
+    """The log file this install writes to; None when it cannot be resolved."""
+    if path is not None:
+        return os.fspath(path)
+    try:
+        return default_path()
+    except Exception:                  # noqa: BLE001 - no path: logging is off
+        return None
+
+
+def install(path=None, root=None):
+    """Replace the exception reporters; `path`/`root` are test-only seams.
+
+    A failing path resolution (a test forbids the real APPDATA path) disables
+    file writing without raising; a second install never re-saves an original
+    that is already saved, so `reset()` restores the REAL default.
+    """
+    global _path, _installed, _original_hook, _last_block, _repeats
+    global _root, _root_reporter, _root_had_reporter
+
+    with _lock:
+        _path = _resolve(path)
+        _last_block, _repeats = None, 0
+        if not _installed:
+            _installed = True
+            _original_hook = threading.excepthook
+        threading.excepthook = _thread_hook
+        if root is not None:
+            if root is not _root:
+                _root = root
+                _root_had_reporter = "report_callback_exception" in vars(root)
+                try:
+                    _root_reporter = root.report_callback_exception
+                except Exception:          # noqa: BLE001 - no reporter to keep
+                    _root_reporter = None
+            try:
+                root.report_callback_exception = _tk_report
+            except Exception:              # noqa: BLE001 - a dead root: no hook
+                pass
+
+
+def reset(root=None):
+    """Put both reporters back and forget the path (tests and app shutdown)."""
+    global _path, _installed, _original_hook, _last_block, _repeats
+    global _root, _root_reporter, _root_had_reporter
+
+    with _lock:
+        if _original_hook is not None:
+            threading.excepthook = _original_hook
+        target = _root if root is None else root
+        if target is not None and target is _root:
+            try:
+                if _root_had_reporter:
+                    target.report_callback_exception = _root_reporter
+                else:
+                    del target.report_callback_exception
+            except Exception:              # noqa: BLE001 - a destroyed root
+                pass
+        _path = None
+        _installed = False
+        _original_hook = None
+        _root = None
+        _root_reporter = None
+        _root_had_reporter = False
+        _last_block = None
+        _repeats = 0
+
+
+def log_exception(where="uncaught"):
+    """Append the exception being handled right now (a caught one)."""
+    exc_type, exc_value, exc_traceback = sys.exc_info()
+    _write(where, exc_type, exc_value, exc_traceback)
+
+
+def _write(where, exc_type, exc_value, exc_traceback):
+    """One timestamped block; identical tracebacks are counted, never repeated."""
+    global _last_block, _repeats
+
+    try:
+        body = "".join(
+            traceback.format_exception(exc_type, exc_value, exc_traceback))
+    except Exception:                  # noqa: BLE001 - a log must never raise
+        return
+    with _lock:
+        if _path is None:
+            return
+        try:
+            if body == _last_block:
+                _repeats += 1
+                return
+            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
+            folder = os.path.dirname(os.path.abspath(_path))
+            os.makedirs(folder, exist_ok=True)
+            with open(_path, "a", encoding="utf-8") as handle:
+                if _repeats:
+                    handle.write(f"repeated {_repeats} more times\n")
+                handle.write(f"{stamp} {where}\n{body}")
+            _last_block, _repeats = body, 0
+            if os.path.getsize(_path) > MAX_BYTES:
+                _truncate(_path)
+        except Exception:                  # noqa: BLE001 - a log must never raise
+            pass
+
+
+def _truncate(path):
+    """Keep the last KEEP_BYTES of the file, starting at a whole line."""
+    with open(path, "rb") as handle:
+        data = handle.read()
+    text = data[-KEEP_BYTES:].decode("utf-8", "ignore")
+    if "\n" in text:
+        text = text[text.find("\n") + 1:]
+    with open(path, "w", encoding="utf-8") as handle:
+        handle.write(text)
+
+
+def _tk_report(exc_type, exc_value, exc_traceback):
+    """What Tk calls for a raising callback (installed on the root)."""
+    _write("tk callback", exc_type, exc_value, exc_traceback)
+
+
+def _thread_hook(args):
+    """What Python calls for an uncaught exception in a worker thread."""
+    _write(f"thread {getattr(args.thread, 'name', '?')}", args.exc_type,
+           args.exc_value, args.exc_traceback)
diff --git a/self_test.py b/self_test.py
index c276348..3e9cf30 100644
--- a/self_test.py
+++ b/self_test.py
@@ -63,6 +63,7 @@ def _check_imports():
     names = ("listener", "settings", "controller", "tray", "window",
              "foreground_app", "global_hotkey", "actions",
              "instance_lock", "autostart", "keyboard", "quit_request",
+             "error_log", "show_request",
              "version", "icons", "ui_theme", "sounds", "updater")
     for name in names:
         importlib.import_module(name)
diff --git a/show_request.py b/show_request.py
new file mode 100644
index 0000000..9970de0
--- /dev/null
+++ b/show_request.py
@@ -0,0 +1,123 @@
+"""Ask a running instance to SHOW its window: one named Windows event.
+
+v3-30: a second start must not be a dead end. It fails to take the app's mutex
+(app.py:66-69) and prints "already running", so the user who sees no window gets
+nothing on screen. This module names the event that second start signals; the
+running app's watcher only queues `window.request("open")` -- never Tk off the
+main thread -- exactly like `quit_request.py` does for `--quit`.
+
+Windows API used, all documented and measured in quit_request.py:
+  CreateEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createeventw
+    Auto-reset (bManualReset=False): "show" is a poke, not a state, so the
+    watcher must not see it signalled forever; the wait re-arms in the kernel.
+  OpenEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-openeventw
+    ERROR_FILE_NOT_FOUND (2) = no instance holds the event, i.e. nothing to ask.
+  SetEvent -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-setevent
+    The whole request; the requester closes its handle at once (fire-and-forget).
+  WaitForSingleObject -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject
+    WAIT_OBJECT_0 (0) = signalled, WAIT_TIMEOUT (258) = not yet. The 100 ms
+    timeout lets the watcher thread notice its stop flag and never blocks the
+    interpreter's exit.
+  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
+    Every handle this module opens is closed (L46): a leaked probe would keep the
+    event object alive and hide "the app is gone" from a requester.
+  ERROR_FILE_NOT_FOUND 2 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
+  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
+    Per logon session: the same user, not another session.
+"""
+
+import ctypes
+from ctypes import wintypes
+
+EVENT_NAME = r"Local\VoiceCommands.Show"
+WAIT_MS = 100                # the watcher's wait: short enough to stop promptly
+
+ERROR_FILE_NOT_FOUND = 2
+SYNCHRONIZE = 0x00100000
+EVENT_MODIFY_STATE = 0x0002
+WAIT_OBJECT_0 = 0
+WAIT_TIMEOUT = 258
+WAIT_FAILED = 0xFFFFFFFF
+
+_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
+_kernel32.CreateEventW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.BOOL,
+                                   wintypes.LPCWSTR)
+_kernel32.CreateEventW.restype = wintypes.HANDLE
+_kernel32.OpenEventW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
+_kernel32.OpenEventW.restype = wintypes.HANDLE
+_kernel32.SetEvent.argtypes = (wintypes.HANDLE,)
+_kernel32.SetEvent.restype = wintypes.BOOL
+_kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
+_kernel32.WaitForSingleObject.restype = wintypes.DWORD
+_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
+_kernel32.CloseHandle.restype = wintypes.BOOL
+
+
+def name_for(quit_name):
+    """The show event that belongs to `quit_name` (the app's own pairing).
+
+    Every test passes its own unique `quit_event_name` to `app.main()`, so its
+    show event is unique too; only the production app reaches `EVENT_NAME`.
+    Resolved here, in the body (L67), so the module constant stays patchable.
+    """
+    return EVENT_NAME if quit_name is None else f"{quit_name}.Show"
+
+
+def create(name=EVENT_NAME):
+    """Create this instance's show event (auto-reset, not signalled yet)."""
+    handle = _kernel32.CreateEventW(None, False, False, name)
+    if not handle:
+        raise ctypes.WinError(ctypes.get_last_error())
+    return handle
+
+
+def wait(handle, timeout_ms=WAIT_MS):
+    """Wait for the event: True when it was signalled, False on a timeout.
+
+    WAIT_FAILED reads as False: app.py closes this handle only in its `finally`,
+    after joining the watcher, and a closed handle must not raise in a thread
+    that is already on its way out.
+    """
+    result = _kernel32.WaitForSingleObject(handle, timeout_ms)
+    if result == WAIT_OBJECT_0:
+        return True
+    if result in (WAIT_TIMEOUT, WAIT_FAILED):
+        return False
+    raise ctypes.WinError(ctypes.get_last_error())
+
+
+def close(handle):
+    """Close a handle from create(); idempotent."""
+    if handle is not None:
+        _kernel32.CloseHandle(handle)
+
+
+def _open(access, name):
+    """An open handle to the event, or None when no such event exists."""
+    handle = _kernel32.OpenEventW(access, False, name)
+    if handle:
+        return handle
+    error = ctypes.get_last_error()
+    if error == ERROR_FILE_NOT_FOUND:
+        return None
+    raise ctypes.WinError(error)
+
+
+def request_show(name=EVENT_NAME):
+    """Ask the instance that owns `name` to show its window; True when asked.
+
+    False when no such event exists (nothing is running under that name) or the
+    Win32 call failed: asking is fire-and-forget and the caller still exits 0.
+    The suite's production-name guard raises AssertionError, which is NOT
+    swallowed: a test must never signal the user's real app.
+    """
+    try:
+        handle = _open(EVENT_MODIFY_STATE, name)
+    except OSError:
+        return False
+    if handle is None:
+        return False
+    try:
+        return bool(_kernel32.SetEvent(handle))
+    finally:
+        _kernel32.CloseHandle(handle)
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index c4b4640..bb5958c 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -21,11 +21,12 @@ PRODUCT_MODULES = ["app.py", "actions.py", "self_test.py", "tray.py", "window.py
                    "foreground_app.py", "global_hotkey.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
                    "version.py", "icons.py", "ui_theme.py", "sounds.py",
-                   "updater.py"]
+                   "updater.py", "error_log.py", "show_request.py"]
 LOCAL_MODULES = {"app", "actions", "autostart", "controller", "foreground_app", "global_hotkey",
                  "icons", "instance_lock", "listener", "model_locator",
                  "quit_request", "self_test", "settings", "sounds", "tray",
-                 "ui_theme", "updater", "version", "widgets", "window"}
+                 "ui_theme", "updater", "version", "widgets", "window",
+                 "error_log", "show_request"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_window_loop_resilience.py b/tests/test_window_loop_resilience.py
new file mode 100644
index 0000000..b35052d
--- /dev/null
+++ b/tests/test_window_loop_resilience.py
@@ -0,0 +1,376 @@
+"""v3-30: the window's drain loop survives one exception, and a second start shows.
+
+The measured incident (2026-12-12, installed 2.4.1): `StatusWindow.drain()` is
+the ONLY consumer of `self.requests` (tray "open", "exit", `--quit`, worker
+results), and its 100 ms timer was re-armed as the last statement of a pass that
+did not raise. One raising pass (`_render`, `show`, `_finish_*`, …) unwound out
+of `drain()` into Tk's `report_callback_exception`, and in the `--windowed` build
+that reporter writes to a `sys.stderr` that is `None`: the chain was gone, the
+mainloop stayed idle, and every later request queued forever.
+
+These tests sit at level A (a direct call into `error_log.py`) and level B (the
+real `StatusWindow`/`app.main()` with recording fakes). Everything new is
+imported through `app_helpers.tray_module`, never at module level, so the
+fail-before run reads a plain assertion instead of a load error (L18/RL10).
+"""
+
+import inspect
+import json
+import os
+import threading
+import time
+import uuid
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import instance_lock
+import quit_request
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+
+@pytest.fixture(scope="session")
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    app_helpers.close_controller(made)
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+# ---- small helpers: the armed drain timer lives in Tk's job list -----------
+
+def drain_job_ids(window):
+    """The IDs of the LIVE jobs whose script is `drain` (measured `'<ms>drain'`)."""
+    root = window.root
+    ids = []
+    for job in root.tk.splitlist(root.tk.call("after", "info")):
+        info = root.tk.call("after", "info", job)
+        script = info[0] if isinstance(info, (tuple, list)) else info
+        if "drain" in str(script):
+            ids.append(job)
+    return ids
+
+
+def cancel_drain_jobs(window):
+    """No drain timer left from a previous test: the test arms its own."""
+    for job in drain_job_ids(window):
+        window.root.after_cancel(job)
+
+
+def pump(root, predicate, timeout=3.0):
+    """Run Tk's events (the drain timer lives there) until `predicate()` holds."""
+    deadline = time.time() + timeout
+    while time.time() < deadline:
+        root.update()
+        if predicate():
+            return True
+        time.sleep(0.01)
+    return predicate()
+
+
+# ---- the defect itself: one raising pass must not end the chain ------------
+
+def test_a_raising_pass_still_rearms_the_100ms_drain_VC330A_REG(controller, windows):
+    """REGRESSION: VC330A_REG - a raising pass is logged and the timer re-arms."""
+    window = windows(controller)
+    cancel_drain_jobs(window)
+    assert drain_job_ids(window) == []
+
+    def raising_render():
+        raise RuntimeError("simulated _render failure")
+
+    window._render = raising_render
+    window._dirty = True
+    window._running = True
+    raised = []
+    try:
+        try:
+            window.drain()
+        except Exception as error:      # pre-fix the raise unwinds out of drain()
+            raised.append(error)
+    finally:
+        window._running = False
+
+    jobs = drain_job_ids(window)
+    cancel_drain_jobs(window)
+    assert raised == [], "drain() must contain a failing pass and log it"
+    assert len(jobs) == 1, f"the 100 ms drain chain was not re-armed: {jobs}"
+
+
+def test_later_requests_are_still_handled_after_a_raise_VC330B_REG(controller, windows):
+    """REGRESSION: VC330B_REG - a poisoned item is dropped, later ones still run."""
+    window = windows(controller)
+    cancel_drain_jobs(window)
+    exits, shown = [], []
+    window.on_exit = lambda: exits.append(1)
+    window._running = True
+
+    def raising_show():
+        shown.append("raised")
+        raise RuntimeError("simulated show failure")
+
+    window.show = raising_show
+    window.request("open")
+    raised = []
+    try:
+        window.drain()
+    except Exception as error:
+        raised.append(error)
+
+    assert raised == [], "drain() leaked the failing queue item"
+    assert shown == ["raised"], "the raising item was handled more than once"
+    assert window.requests.empty(), "the raising item was put back in the queue"
+
+    # Everything a user could still ask for arrives AFTER the raise.
+    window.show = lambda: shown.append("opened")
+    window.request("open")
+    window.request("exit")
+    handled = pump(window.root, lambda: exits == [1])
+    window._running = False
+    cancel_drain_jobs(window)
+
+    assert handled, "the requests queued after the raise were never handled"
+    assert shown == ["raised", "opened"], shown
+    assert window.requests.empty()
+
+
+# ---- the error log: bounded, de-duplicated, never raising ------------------
+
+def test_the_error_log_bounds_and_dedups_a_repeated_traceback_VC330C_REG(tmp_path):
+    """REGRESSION: VC330C_REG - one block per traceback, a repeat count, a bound."""
+    error_log = app_helpers.tray_module("error_log")
+    path = tmp_path / "logs" / "error.log"
+
+    def log(message):
+        try:
+            raise ValueError(message)
+        except ValueError:
+            error_log.log_exception("drain")
+
+    try:
+        error_log.install(path=path)
+
+        # 10 Hz for 20 s: the file must not grow per pass.
+        for _ in range(200):
+            log("same failure")
+        text = path.read_text(encoding="utf-8")
+        assert text.count("ValueError: same failure") == 1
+        assert text.count("Traceback (most recent call last):") == 1
+
+        log("a different failure")
+        text = path.read_text(encoding="utf-8")
+        assert text.count("Traceback (most recent call last):") == 2
+        assert "repeated 199 more times" in text
+        assert "drain" in text, "the record does not say where it came from"
+
+        # Different tracebacks keep coming: the file stays bounded.
+        for index in range(300):
+            log("failure number " + str(index) + " " + "x" * 2000)
+        assert path.stat().st_size <= error_log.MAX_BYTES
+
+        # A path that cannot be written never raises into the app.
+        error_log.install(path=tmp_path)
+        log("unwritable failure")
+        assert path.is_file(), "the earlier log was replaced by the failed write"
+    finally:
+        error_log.reset(None)
+
+
+# ---- app.py: the handlers, and the show request of a second start ----------
+
+def test_app_installs_the_handlers_and_logs_a_tk_callback_error_VC330D_REG(
+        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
+    """REGRESSION: VC330D_REG - app.main() installs both reporters and resets them."""
+    app = app_helpers.tray_module("app")
+    assert "error_log_path" in inspect.signature(app.main).parameters, \
+        "app.main() cannot be told where to log"
+
+    settings_path = tmp_path / "VoiceCommands" / "settings.json"
+    settings_path.parent.mkdir(parents=True, exist_ok=True)
+    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    log_path = tmp_path / "logs" / "error.log"
+    appdata = os.environ.get("APPDATA")
+    appdata_log = (Path(appdata) / "VoiceCommands" / "error.log"
+                   if appdata else None)
+    appdata_existed = bool(appdata_log is not None and appdata_log.exists())
+    original_hook = threading.excepthook
+    controllers, windows, observed = [], [], {}
+
+    def make_controller():
+        made = app_helpers.make_controller(settings_path, model)
+        controllers.append(made)
+        return made
+
+    class RecordingWindow(app.StatusWindow):
+        def __init__(self, *args, **kwargs):
+            super().__init__(*args, **kwargs)
+            windows.append(self)
+
+    class RecordingTray:
+        """No icon in the user's tray: it pokes both reporters, then clicks Exit."""
+
+        def __init__(self, controller, on_exit=None, on_open=None):
+            self.on_exit = on_exit
+
+        def run(self):
+            root = windows[0].root
+            observed["tk"] = "report_callback_exception" in vars(root)
+            observed["thread"] = threading.excepthook is not original_hook
+            root.report_callback_exception(
+                ValueError, ValueError("tk callback boom"), None)
+            threading.excepthook(threading.ExceptHookArgs(
+                (ValueError, ValueError("thread boom"), None,
+                 threading.current_thread())))
+            threading.Timer(0.2, self.on_exit).start()
+
+        def stop(self):
+            pass
+
+    monkeypatch.setattr(app, "AppController", make_controller)
+    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
+    monkeypatch.setattr(app, "TrayIcon", RecordingTray)
+
+    code = app.main(start_listening=False, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name,
+                    error_log_path=log_path)
+
+    assert code == 0
+    assert observed == {"tk": True, "thread": True}, observed
+    text = log_path.read_text(encoding="utf-8")
+    assert "tk callback boom" in text
+    assert "thread boom" in text
+    assert "tk callback" in text
+    assert windows and "report_callback_exception" not in vars(windows[0].root), \
+        "the Tk reporter was left installed"
+    assert threading.excepthook is original_hook, \
+        "the thread hook was left installed"
+    assert appdata_log is None or appdata_log.exists() == appdata_existed, \
+        "a test wrote the real APPDATA error log"
+
+
+def test_a_second_start_asks_the_running_window_to_show_VC330E_REG(
+        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
+    """REGRESSION: VC330E_REG - a second start asks the running window to show."""
+    app = app_helpers.tray_module("app")
+    show_request = app_helpers.tray_module("show_request")
+    assert "quit_event_name" in inspect.signature(app.main).parameters
+    show_name = show_request.name_for(unique_quit_event_name)
+    assert show_name != show_request.EVENT_NAME, "the test uses a real event name"
+
+    # (1) the lock is really held: app.main() asks the holder and still exits 0.
+    holder = instance_lock.InstanceLock(unique_lock_name)
+    assert holder.acquire() is True
+    listening = show_request.create(show_name)
+    try:
+        code = app.main(start_listening=False, lock_name=unique_lock_name,
+                        quit_event_name=unique_quit_event_name)
+        asked = show_request.wait(listening, 1000)
+    finally:
+        show_request.close(listening)
+        holder.release()
+
+    assert code == 0
+    assert asked is True, "the second start never signalled the show event"
+
+    # (2) the running app turns that signal into exactly ONE main-thread "open".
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
+        """No icon: the second start's poke, then the Exit click."""
+
+        def __init__(self, controller, on_exit=None, on_open=None):
+            self.on_exit = on_exit
+
+        def run(self):
+            show_request.request_show(show_name)
+            threading.Timer(0.2, self.on_exit).start()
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
+    assert window.shown_from == ["MainThread"], window.shown_from
+    assert window.tk_violations == []
+    assert window._closed is True
+    assert [thread for thread in threading.enumerate()
+            if thread.name == app.SHOW_WATCHER_THREAD] == []
+
+
+def test_a_test_may_not_touch_the_production_show_event_VC330F_REG():
+    """REGRESSION: VC330F_REG - the suite guard refuses the user's show event.
+
+    The same canary shape as `test_quit.py`'s quit-event one: it never signals
+    anything, and if the guard regresses the handle it leaves is closed here at
+    once (create/open + close neither signals nor removes the user's event, L42).
+    """
+    show_request = app_helpers.tray_module("show_request")
+
+    def refused(call):
+        try:
+            result = call()
+        except AssertionError as error:
+            assert "production show event" in str(error), error
+            return True
+        if result and not isinstance(result, bool):
+            show_request.close(result)     # L42: a regressed guard must not leak it
+        return False
+
+    assert refused(show_request.create) is True, \
+        "a test may create the user's real show event"
+    assert refused(lambda: show_request._open(show_request.SYNCHRONIZE,
+                                              show_request.EVENT_NAME)) is True, \
+        "a test may open the user's real show event"
+    assert refused(lambda: show_request.request_show(show_request.EVENT_NAME)) is True, \
+        "a test may signal the user's real show event"
+    assert refused(lambda: show_request.create(
+        show_request.name_for(quit_request.EVENT_NAME))) is True, \
+        "a test may create the app's derived show event"
+
+    own = show_request.create(f"Local\\VoiceCommands.Test.Show.{uuid.uuid4().hex}")
+    try:
+        assert own, "the guard also refused a test-unique event name"
+    finally:
+        show_request.close(own)
diff --git a/window.py b/window.py
index 8968ece..e2437cd 100644
--- a/window.py
+++ b/window.py
@@ -108,6 +108,7 @@ from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker
 
 import actions
 import autostart
+import error_log
 import icons
 import settings
 import ui_theme
@@ -772,52 +773,73 @@ class StatusWindow:
             return
         self._draining = True
         try:
-            work = False
-            while True:
-                try:
-                    kind = self.requests.get_nowait()
-                except queue.Empty:
-                    break
-                work = True
-                if isinstance(kind, tuple):
-                    # APPLY_THREAD's result, or any other worker's tuple payload.
-                    if kind[0] == REQUEST_APPLIED:
-                        self._finish_apply(kind[1], kind[2])
-                    elif kind[0] == REQUEST_DEVICES:
-                        self._finish_refresh(kind[1], kind[2])
-                    elif kind[0] in (REQUEST_EXPORTED, REQUEST_IMPORTED):
-                        self._finish_settings_transfer(kind[0], kind[1],
-                                                       kind[2])
-                elif kind == REQUEST_OPEN:
-                    self.show()
-                elif kind == REQUEST_EXIT:
-                    self._exit_requested = True
-            if work or self._dirty:
-                self._dirty = False
-                self._render()
-            elif self._rendered.get("update", {}).get("status") in (
-                    "checking", "downloading", "installing"):
-                # The controller writes update state WITHOUT notifying (a
-                # download tick up to 10/s). A full render would repaint the
-                # whole window, so only the update card and the banners read
-                # the snapshot -- and only while an update is in flight.
-                snapshot = self.controller.snapshot()
-                if snapshot["update"] != self._rendered.get("update"):
-                    self._render_update(snapshot["update"])
-                    self._render_banners(snapshot)
-            if self._visible and self.current_tab == ACTIVITY_TAB:
-                # The meter and the age hint change WITHOUT an event (a level arrives
-                # up to 10 times a second), so they are polled here -- and only while
-                # the Activity tab is really on screen. Both are plain attribute
-                # reads plus a cached configure, never a whole repaint.
-                self._render_level()
-                self._render_age()
-            elif self._visible and self.current_tab == SETTINGS_TAB:
-                # The Settings tab's copy of the meter, polled on its OWN cache key
-                # and only while THAT tab is on screen (0 polls while hidden).
-                self._render_settings_level()
+            # v3-30: one raising pass must NEVER end this chain. drain() is the
+            # only consumer of `requests` (tray "open", "exit", --quit, worker
+            # results), and the timer below is re-armed outside this block, so a
+            # failure is logged (error_log.py) and the next pass still runs. The
+            # item that raised was popped before it was handled (:778), so it is
+            # not retried.
+            try:
+                work = False
+                while True:
+                    try:
+                        kind = self.requests.get_nowait()
+                    except queue.Empty:
+                        break
+                    work = True
+                    if isinstance(kind, tuple):
+                        # APPLY_THREAD's result, or any other worker's tuple payload.
+                        if kind[0] == REQUEST_APPLIED:
+                            self._finish_apply(kind[1], kind[2])
+                        elif kind[0] == REQUEST_DEVICES:
+                            self._finish_refresh(kind[1], kind[2])
+                        elif kind[0] in (REQUEST_EXPORTED, REQUEST_IMPORTED):
+                            self._finish_settings_transfer(kind[0], kind[1],
+                                                           kind[2])
+                    elif kind == REQUEST_OPEN:
+                        self.show()
+                    elif kind == REQUEST_EXIT:
+                        self._exit_requested = True
+                if work or self._dirty:
+                    self._dirty = False
+                    self._render()
+                elif self._rendered.get("update", {}).get("status") in (
+                        "checking", "downloading", "installing"):
+                    # The controller writes update state WITHOUT notifying (a
+                    # download tick up to 10/s). A full render would repaint the
+                    # whole window, so only the update card and the banners read
+                    # the snapshot -- and only while an update is in flight.
+                    snapshot = self.controller.snapshot()
+                    if snapshot["update"] != self._rendered.get("update"):
+                        self._render_update(snapshot["update"])
+                        self._render_banners(snapshot)
+                if self._visible and self.current_tab == ACTIVITY_TAB:
+                    # The meter and the age hint change WITHOUT an event (a level arrives
+                    # up to 10 times a second), so they are polled here -- and only while
+                    # the Activity tab is really on screen. Both are plain attribute
+                    # reads plus a cached configure, never a whole repaint.
+                    self._render_level()
+                    self._render_age()
+                elif self._visible and self.current_tab == SETTINGS_TAB:
+                    # The Settings tab's copy of the meter, polled on its OWN cache key
+                    # and only while THAT tab is on screen (0 polls while hidden).
+                    self._render_settings_level()
+            except Exception:              # noqa: BLE001 - a pass that raises is
+                error_log.log_exception("drain")   # logged, never fatal (v3-30)
             if self._exit_requested:
-                self._shutdown()
+                # A raising on_exit must not strand a timerless mainloop either:
+                # the log takes the cause and root.quit() lets app.py's idempotent
+                # finally finish the teardown.
+                try:
+                    self._shutdown()
+                except Exception:          # noqa: BLE001 - still end the loop
+                    error_log.log_exception("drain shutdown")
+                    try:
+                        self.root.quit()
+                    except Exception:      # noqa: BLE001 - closing anyway
+                        pass
+            # The ONE re-arm, outside the guarded pass: while the window runs and
+            # no exit was requested, the queue is always read again (v3-30).
             elif self._running:
                 self.root.after(self.drain_ms, self.drain)
         finally:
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `07-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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