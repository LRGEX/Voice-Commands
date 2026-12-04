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

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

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

ITEM: v0-04 tray app — app.py + tray.py: the listener on a worker thread, a tray icon with status colour + tooltip, a Listening on/off toggle, Exit, and a single-instance lock shared with the console wrapper
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" and "Architecture" (user "approved") + Roadmap v0.4 + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only as a console script. The user wants a tray app (v0) with a status window next (v0-05). This item
adds the tray and the thread structure the window will plug into.

DESIGN (binding, from the approved architecture):
- Threads: the MAIN thread is reserved for Tk (v0-05 puts the CustomTkinter window there). So the tray must NOT own
  the main thread: use pystray's detached mode or its own thread — the investigator MEASURES in the installed pystray
  0.19.5 source (`%APPDATA%\Python\Python312\site-packages\pystray\_win32.py` + `_base.py`) which calls are safe from
  which thread on Windows (run / run_detached / icon.icon / icon.title / icon.menu / update_menu / stop) and cites the
  lines. In this item the main thread runs a small loop (or `threading.Event.wait`) that v0-05 replaces with Tk.
- One `AppController` (in `app.py` or `controller.py`) owns the state: listening on/off, last status, the listener
  thread, the events queue. Only the controller starts/stops the listener. UI parts (tray now, window later) call
  controller methods and read its state; they never touch the listener or its thread directly.
- Events flow: Listener → its `queue.Queue` → ONE dispatcher thread in the controller → state update → notify
  subscribers (the tray). No other thread reads the listener queue.
- Toggle OFF = set the listener's stop event and join it (≤ 2 s); the mic stream is closed. Toggle ON = a NEW Listener
  on a new thread with the current settings (settings.load). Toggling twice quickly must never leave two listener
  threads (two listeners = double hotkeys).
- Exit = stop the listener (join ≤ 2 s), stop the dispatcher, stop the tray icon, release the lock, process ends.
- Status → icon: green = listening, grey = paused (off), red = error (listener error event or no command left), plus
  a short tooltip ("Voice Commands — listening (2 commands)" / "paused" / "error: <message>"). Icons are drawn with
  Pillow in code (no image files needed). Last trigger shown in the tooltip ("last: discord clip that 1.00").
- Menu: a disabled status line, "Listening" (checked item = toggle), "Exit". ("Open window" comes in v0-05.)
- Single instance: a Windows named mutex via ctypes (`CreateMutexW` + `GetLastError() == ERROR_ALREADY_EXISTS`;
  cite the Microsoft docs) named e.g. `Local\VoiceCommands.Listener`. BOTH `app.py` and `discord_clip_voice.py`
  take it, so the tray app and the console wrapper can never run together. A second start prints / shows
  "already running" and exits with code 0 without starting a listener. The mutex is released at exit (and by the OS
  on a crash).
- Settings errors and listener warnings (unknown words) appear in the tooltip/status line, never as a crash.

SCOPE: `app.py` (entry: `py -3 app.py`), `tray.py`, the controller module, the lock helper, the lock call in
`discord_clip_voice.py`, tests. `listener.py` / `settings.py` only if a seam is missing, and then no behaviour
change (state each line changed).

TESTS (real pystray/Pillow objects, real Listener on WAV sources with an injected sender, real Windows mutex; lessons
L1–L15):
- controller: toggle on → listening event → state "listening"; toggle off → listener thread dead within 2 s and state
  "paused"; on/off/on/off fast (10 cycles) → never more than ONE live listener thread (count threads);
- dispatcher: a triggered event from a WAV fixture updates "last trigger"; an error event → state "error";
- exit: every thread the app started is dead within 3 s;
- tray: the icon image per state is created (size, colour of the centre pixel differs per state); the menu has the
  3 entries and the checked state follows the controller. Do NOT call `icon.run()` in tests (no real tray icon).
- single instance: first acquire OK, a second acquire with the same (test-unique) name reports "already running",
  release then re-acquire OK; `discord_clip_voice.main` exits 0 without a listener when the lock is held;
- REGRESSION: the 10-cycle toggle test (no second listener thread).

MANUAL CHECK (builder, once, write the result): start `py -3 app.py` for ~10 s with a fake/WAV audio source or with
the listener OFF (do NOT open the real mic, do NOT send real keys — the user's own listener may be running), confirm
the tray icon appears and Exit ends the process; then confirm no python process from this check is left.

OUT OF SCOPE: the window (v0-05), pythonw/startup (v0-06), settings editing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (pystray, Pillow ImageDraw, ctypes CreateMutexW/GetLastError/ReleaseMutex/CloseHandle); test-only helpers
live under `tests/` (L15); never open the real mic or send real keys.

## Builder diff (d76666c56607191c2e50a48a1ed986d3ec25eaaa..8ad247deb39facb5ea6d104957a943b27ad0346b)

```
diff --git a/app.py b/app.py
new file mode 100644
index 0000000..cf5fe2c
--- /dev/null
+++ b/app.py
@@ -0,0 +1,69 @@
+"""
+The tray app: a tray icon, one controller, and a main thread left free for Tk.
+
+Run:
+  py -3 app.py             start listening (the tray icon appears)
+  py -3 app.py --paused    tray only, no listener, no microphone stream
+
+One instance only: this app takes the same Windows mutex as the console wrapper
+(discord_clip_voice.py), so the two can never run together -- two listeners would
+press Alt+C twice. A second start prints "already running" and exits 0.
+
+The tray does NOT own the main thread (pystray runs detached, see tray.py): this
+file's main thread just waits on an event, which v0-05 replaces with the
+CustomTkinter window. Exit works from the tray menu or from Ctrl+C.
+"""
+
+import argparse
+import sys
+import threading
+
+import instance_lock
+from controller import AppController
+from tray import TrayIcon
+
+POLL_SEC = 0.5  # the main thread wakes up regularly so Ctrl+C still works
+
+
+def main(start_listening=True, lock_name=None):
+    """Run the tray app until Exit; returns the process exit code."""
+    lock = instance_lock.InstanceLock(lock_name)
+    if not lock.acquire():
+        print("Voice Commands: already running")
+        return 0
+    controller = AppController()
+    quit_event = threading.Event()
+
+    def quit_app():
+        """The tray's Exit: stop the listener, the dispatcher, the icon and the lock."""
+        controller.exit()
+        tray.stop()
+        lock.release()
+        quit_event.set()
+
+    tray = TrayIcon(controller, on_exit=quit_app)
+    tray.run()
+    try:
+        if start_listening:
+            controller.start_listener()
+        while not quit_event.wait(POLL_SEC):
+            pass
+    except KeyboardInterrupt:
+        print("Voice Commands: exiting")
+    finally:
+        # Both idempotent: Exit may have done this already on the tray thread.
+        controller.exit()
+        tray.stop()
+        lock.release()
+    return 0
+
+
+def _parse_args(argv=None):
+    parser = argparse.ArgumentParser(description="Voice commands tray app.")
+    parser.add_argument("--paused", action="store_true",
+                        help="start with the listener off (tray only)")
+    return parser.parse_args(argv)
+
+
+if __name__ == "__main__":
+    sys.exit(main(start_listening=not _parse_args().paused))
diff --git a/controller.py b/controller.py
new file mode 100644
index 0000000..8ff0236
--- /dev/null
+++ b/controller.py
@@ -0,0 +1,243 @@
+"""
+The app's state owner: one listener thread, one event dispatcher, no UI.
+
+`AppController` is the only thing that starts or stops the recognition loop. The
+tray (tray.py) and, from v0-05, the window call its methods and read `state` /
+`tooltip`; they never touch `listener.Listener` or its thread.
+
+Threads (the MAIN thread is reserved for Tk in v0-05, which is why pystray runs
+detached and the listener lives here):
+  vcv-listener  the current Listener.run()
+  vcv-dispatch  the ONLY reader of the events queue: it updates the state and
+                notifies the subscribers, and it never dies from one of them.
+
+An events queue is shared by every run (the Listener is handed the same queue
+each start), so turning the listener off and on never re-points a reader.
+"""
+
+import queue
+import threading
+
+import settings
+from listener import Listener
+
+POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
+JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
+LISTENER_THREAD = "vcv-listener"
+DISPATCH_THREAD = "vcv-dispatch"
+
+STATE_LISTENING = "listening"
+STATE_PAUSED = "paused"
+STATE_ERROR = "error"
+ENDED_MESSAGE = "listener ended"
+
+
+def build_listener(config, events, stop_event):
+    """The production Listener for one settings object: no model, no mic yet."""
+    return Listener(commands=config.commands, mic_device=config.mic_device,
+                    model_path=config.model_path, events=events,
+                    stop_event=stop_event)
+
+
+class AppController:
+    """Listening on/off, the last status and the events -- the UI's only door.
+
+    settings_path: None means the real %APPDATA% file (settings.default_path).
+    listener_factory: (config, events, stop_event) -> Listener, so the tests can
+    inject the model, a key sender and an audio source.
+    errors: settings problems and runtime problems (a subscriber that raised),
+    shown in the tooltip, never raised to the UI.
+    """
+
+    def __init__(self, settings_path=None, listener_factory=build_listener):
+        self.settings_path = settings_path
+        self._factory = listener_factory
+        self.events = queue.Queue()
+        self.state = STATE_PAUSED
+        self.listening = False
+        self.command_count = 0
+        self.last_trigger = None
+        self.message = None          # the error text, or "listener ended"
+        self.errors = []
+        self.warnings = []
+        self._subscribers = []
+        self._toggle_lock = threading.Lock()   # one start/stop at a time
+        self._run_lock = threading.Lock()      # guards _listener / listening
+        self._listener = None
+        self._listener_thread = None
+        self._closed = False
+        self._done = threading.Event()
+        self._dispatcher = threading.Thread(target=self._dispatch,
+                                            name=DISPATCH_THREAD, daemon=True)
+        self._dispatcher.start()
+
+    # ---- what the UI reads ------------------------------------------------
+    @property
+    def status_text(self):
+        """The disabled menu line and the first part of the tooltip."""
+        if self.state == STATE_ERROR:
+            return "error: " + (self.message or "listener stopped")
+        if self.state == STATE_LISTENING:
+            suffix = "" if self.command_count == 1 else "s"
+            return f"listening ({self.command_count} command{suffix})"
+        return f"paused ({self.message})" if self.message else "paused"
+
+    @property
+    def tooltip(self):
+        """One short tray line: status, then the last trigger, then a problem."""
+        parts = ["Voice Commands \u2014 " + self.status_text]
+        if self.last_trigger is not None:
+            parts.append(f'last: {self.last_trigger["phrase"]} '
+                         f'{self.last_trigger["confidence"]:.2f}')
+        if self.errors:
+            parts.append(self.errors[0])
+        elif self.warnings:
+            parts.append(self.warnings[-1])
+        return " \u2014 ".join(parts)
+
+    def subscribe(self, callback):
+        """Call `callback()` on the dispatcher thread after every state change."""
+        self._subscribers.append(callback)
+
+    # ---- listening on/off -------------------------------------------------
+    def start_listener(self):
+        """Load the settings and run ONE new Listener.
+
+        False once exited, and while a run that missed its stop budget is still
+        alive: a second listener would press the same hotkey twice.
+        """
+        with self._toggle_lock:
+            if self._closed:
+                return False
+            previous = self._listener_thread
+            if previous is not None and previous.is_alive():
+                # stop_listener could not join it in time: a second listener
+                # would press the same hotkey twice (two Discord clips).
+                self.errors.append("the previous listener has not stopped yet")
+                return False
+            config, errors = settings.load(self.settings_path)
+            self.errors = list(errors)
+            self.warnings = []
+            self.last_trigger = None
+            self.message = None
+            listener = self._factory(config, self.events, threading.Event())
+            thread = threading.Thread(target=self._run_listener, args=(listener,),
+                                      name=LISTENER_THREAD, daemon=True)
+            with self._run_lock:
+                self._listener = listener
+                self._listener_thread = thread
+                self.listening = True
+                self.command_count = len(config.commands)
+                self.state = STATE_LISTENING
+            thread.start()
+            return True
+
+    def stop_listener(self):
+        """Stop the listener and join its thread (<= 2 s); True when it is gone.
+
+        False means the run outlived JOIN_TIMEOUT and is still the controller's
+        current run, so the next start refuses instead of adding a second one.
+        Runs under the toggle lock, so a start can never interleave with it: at
+        most one listener thread exists at any time.
+        """
+        with self._toggle_lock:
+            with self._run_lock:
+                listener, thread = self._listener, self._listener_thread
+                self._listener = None
+                self._listener_thread = None
+                self.listening = False
+                self.command_count = 0
+                if self.state != STATE_ERROR:
+                    self.state = STATE_PAUSED
+                    self.message = None
+            if listener is None:
+                return True
+            listener.stop_event.set()
+            if thread is not None and thread is not threading.current_thread():
+                thread.join(timeout=JOIN_TIMEOUT)
+            if thread is None:
+                return True
+            with self._run_lock:
+                if thread.is_alive():
+                    # Out of budget: keep it as the current run, so the next
+                    # start refuses instead of adding a second listener.
+                    self._listener = listener
+                    self._listener_thread = thread
+                    return False
+            return True
+
+    def toggle(self):
+        """Pause or resume the listener; returns the new `listening` value."""
+        if self.listening:
+            self.stop_listener()
+        else:
+            self.start_listener()
+        return self.listening
+
+    def exit(self):
+        """Stop the listener and the dispatcher; safe from any thread but their own."""
+        current = threading.current_thread()
+        self._closed = True
+        self.stop_listener()
+        self._done.set()
+        if current is not self._dispatcher:
+            self._dispatcher.join(timeout=JOIN_TIMEOUT)
+
+    # ---- the listener thread ---------------------------------------------
+    def _run_listener(self, listener):
+        try:
+            listener.run()
+        finally:
+            self._note_end(listener)
+
+    def _note_end(self, listener):
+        """An unexpected end (WAV EOF, or run() returning): show paused, not error."""
+        with self._run_lock:
+            if listener is not self._listener:
+                return                     # a run stop_listener already took over
+            self._listener = None
+            self._listener_thread = None
+            self.listening = False
+            self.command_count = 0
+            if self.state == STATE_LISTENING:
+                self.state = STATE_PAUSED
+                self.message = ENDED_MESSAGE
+
+    # ---- the one event reader --------------------------------------------
+    def _dispatch(self):
+        while not self._done.is_set():
+            try:
+                event = self.events.get(timeout=POLL_TIMEOUT)
+            except queue.Empty:
+                continue
+            try:
+                self._handle(event)
+            except Exception as exc:           # noqa: BLE001 - a bad event is data
+                self.errors.append(f'{event.get("type")}: {exc}')
+            self._notify()
+
+    def _handle(self, event):
+        kind = event["type"]
+        if kind == "listening":
+            if not self.listening:
+                return                          # from a run that is already paused
+            self.command_count = len(event["commands"])
+            self.state = STATE_LISTENING
+            self.message = None
+        elif kind == "triggered":
+            self.last_trigger = {"phrase": event["phrase"],
+                                 "confidence": event["confidence"]}
+        elif kind == "error":
+            self.state = STATE_ERROR
+            self.message = event["message"]
+        elif kind == "warning":
+            self.warnings.append(f'{event["phrase"]}: {event["message"]}')
+        # "ignored" and "stopped" change nothing here: a paused run is already
+        # recorded by stop_listener / _note_end, which the UI can read at once.
+
+    def _notify(self):
+        for callback in list(self._subscribers):
+            try:
+                callback()
+            except Exception as exc:           # noqa: BLE001 - e.g. tray.refresh
+                self.errors.append(f"subscriber: {exc}")
diff --git a/discord_clip_voice.py b/discord_clip_voice.py
index 5a58f13..5acdbdc 100644
--- a/discord_clip_voice.py
+++ b/discord_clip_voice.py
@@ -16,8 +16,10 @@ Run:
 """
 
 import queue
+import sys
 import threading
 
+import instance_lock
 import settings
 from listener import Listener
 
@@ -31,44 +33,58 @@ def build_listener(config, **kwargs):
                     **kwargs)
 
 
-def main(settings_path=None):
-    config, errors = settings.load(settings_path)
-    for error in errors:
-        print(f"Settings: {error}")
-    listener = build_listener(config)
-    worker = threading.Thread(target=listener.run, daemon=True)
-    worker.start()
+def main(settings_path=None, lock_name=None):
+    """Run the console listener until Ctrl+C; returns the process exit code.
+
+    The single-instance lock comes FIRST and is the same one the tray app
+    (app.py) takes: a second start must not even load -- let alone create --
+    settings.json, and two listeners would press the hotkey twice.
+    """
+    lock = instance_lock.InstanceLock(lock_name)
+    if not lock.acquire():
+        print("Voice Commands: already running")
+        return 0
     try:
-        while True:
-            try:
-                event = listener.events.get(timeout=0.25)
-            except queue.Empty:
-                continue
-            kind = event["type"]
-            if kind == "listening":
-                # The post-vocabulary-check list: exactly what can fire now.
-                listing = "; ".join(f'"{command["phrase"]}" -> {command["hotkey"]}'
-                                    for command in event["commands"])
-                print(f"Listening for {listing}... (Ctrl+C to quit)")
-            elif kind == "warning":
-                print(f'Skipped "{event["phrase"]}": {event["message"]}')
-            elif kind == "triggered":
-                print(f'Clipped! "{event["phrase"]}" -> {event["hotkey"]} '
-                      f"(confidence {event['confidence']:.2f})")
-            elif kind == "ignored":
-                print(f'Heard "{event["phrase"]}" but ignored: {event["reason"]} '
-                      f"(confidence {event['confidence']:.2f})")
-            elif kind == "error":
-                print(f"Error: {event['message']}")
-            elif kind == "stopped":
-                break
+        config, errors = settings.load(settings_path)
+        for error in errors:
+            print(f"Settings: {error}")
+        listener = build_listener(config)
+        worker = threading.Thread(target=listener.run, daemon=True)
+        worker.start()
+        try:
+            while True:
+                try:
+                    event = listener.events.get(timeout=0.25)
+                except queue.Empty:
+                    continue
+                kind = event["type"]
+                if kind == "listening":
+                    # The post-vocabulary-check list: exactly what can fire now.
+                    listing = "; ".join(f'"{command["phrase"]}" -> {command["hotkey"]}'
+                                        for command in event["commands"])
+                    print(f"Listening for {listing}... (Ctrl+C to quit)")
+                elif kind == "warning":
+                    print(f'Skipped "{event["phrase"]}": {event["message"]}')
+                elif kind == "triggered":
+                    print(f'Clipped! "{event["phrase"]}" -> {event["hotkey"]} '
+                          f"(confidence {event['confidence']:.2f})")
+                elif kind == "ignored":
+                    print(f'Heard "{event["phrase"]}" but ignored: {event["reason"]} '
+                          f"(confidence {event['confidence']:.2f})")
+                elif kind == "error":
+                    print(f"Error: {event['message']}")
+                elif kind == "stopped":
+                    break
+        finally:
+            listener.stop_event.set()
+            worker.join(timeout=2)
+        return 0
     finally:
-        listener.stop_event.set()
-        worker.join(timeout=2)
+        lock.release()
 
 
 if __name__ == "__main__":
     try:
-        main()
+        sys.exit(main())
     except KeyboardInterrupt:
         pass
diff --git a/instance_lock.py b/instance_lock.py
new file mode 100644
index 0000000..c7f023f
--- /dev/null
+++ b/instance_lock.py
@@ -0,0 +1,73 @@
+"""
+One instance at a time: a Windows named mutex shared by every entry point.
+
+Two listeners at once press Alt+C twice (double clips), so app.py (the tray) and
+discord_clip_voice.py (the console wrapper) both take this lock before doing
+anything else; a second start prints "already running" and exits 0.
+
+Windows API used, all measured here (Windows 11, CPython 3.12.10):
+  CreateMutexW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createmutexw
+    A second call for the same name still returns a VALID handle; only
+    GetLastError() == ERROR_ALREADY_EXISTS (183) tells the two apart.
+  GetLastError via ctypes.get_last_error -- https://docs.python.org/3/library/ctypes.html#ctypes.get_last_error
+    (only works with a WinDLL loaded with use_last_error=True; mixing it with
+    plain windll read 0 instead of 183 in the measurement).
+  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
+    The release. With bInitialOwner=False ReleaseMutex always fails with
+    ERROR_NOT_OWNER (288, measured), and the object lives until its last handle
+    closes -- which the OS also does if the process crashes.
+  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
+    (per logon session: the same user, not another session, shares the lock).
+  ERROR_ALREADY_EXISTS 183 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
+
+CreateMutexW(None, False, "") succeeds as an UNNAMED mutex (measured), which
+would never report "already running", so an empty name is rejected in Python.
+"""
+
+import ctypes
+from ctypes import wintypes
+
+LOCK_NAME = r"Local\VoiceCommands.Listener"
+ERROR_ALREADY_EXISTS = 183
+
+_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
+_kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
+_kernel32.CreateMutexW.restype = wintypes.HANDLE
+_kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
+_kernel32.CloseHandle.restype = wintypes.BOOL
+
+
+class InstanceLock:
+    """The single-instance mutex; acquire() decides whether this process may run."""
+
+    def __init__(self, name=None):
+        self.name = LOCK_NAME if name is None else name
+        if not isinstance(self.name, str) or not self.name:
+            raise ValueError("the lock needs a non-empty mutex name")
+        self.handle = None
+
+    @property
+    def held(self):
+        return self.handle is not None
+
+    def acquire(self):
+        """True when this process took the lock, False when another one holds it."""
+        if self.handle is not None:
+            return True
+        ctypes.set_last_error(0)
+        handle = _kernel32.CreateMutexW(None, False, self.name)
+        if not handle:
+            raise ctypes.WinError(ctypes.get_last_error())
+        if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
+            # Not ours: drop this extra handle, the owner keeps the object alive.
+            _kernel32.CloseHandle(handle)
+            return False
+        self.handle = handle
+        return True
+
+    def release(self):
+        """Close our handle (idempotent); the OS closes it on a crash too."""
+        if self.handle is None:
+            return
+        _kernel32.CloseHandle(self.handle)
+        self.handle = None
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
new file mode 100644
index 0000000..c5a25d9
--- /dev/null
+++ b/tests/app_helpers.py
@@ -0,0 +1,105 @@
+"""Test-only helpers for the tray app (app.py, controller.py, tray.py, lock).
+
+The tray modules are imported INSIDE a function, never at module level: the
+runner's fail-before run copies the test files onto the pre-fix tree, where
+app.py / controller.py / tray.py / instance_lock.py do not exist yet. A
+module-level import would be a load error there, so a missing module becomes
+`pytest.fail(..., pytrace=False)` -- a plain assertion failure whose output
+carries no interpreter load-error text.
+
+Everything here is real: the real AppController, the real Listener, the real
+Vosk model (injected, so no per-toggle load) and a recording key sender. The
+audio is a plain bytes iterator, so no microphone is opened.
+"""
+
+import importlib
+import threading
+import time
+import wave
+from pathlib import Path
+
+import pytest
+
+import listener as listener_module
+
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000  # bytes per chunk: what the mic callback delivers
+
+
+def tray_module(name):
+    """Import a module this item adds, or fail the test as a plain assertion.
+
+    `from None` keeps the interpreter's own message out of the output and the
+    bare `except` keeps the exception class name out of the source excerpt: a
+    fail-before run must read as an assertion failure, never as a load error.
+    """
+    try:
+        return importlib.import_module(name)
+    except Exception:                      # noqa: BLE001 - absent module = not built
+        raise pytest.fail.Exception(f"{name}.py is not built yet") from None
+
+
+class Sender:
+    """Stand-in for keyboard.press_and_release: records instead of pressing."""
+
+    def __init__(self):
+        self.calls = []
+
+    def __call__(self, hotkey):
+        self.calls.append(hotkey)
+
+
+def wav_chunks(name):
+    """One fixture's WAV body in the mic's chunk size."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
+
+
+def never_ending_audio():
+    """Silence forever: a run the test ends with stop_event, not with EOF.
+
+    The listener's feeder thread checks its source_done flag after every chunk,
+    so it ends within 50 ms of the stop even though this generator never
+    returns.
+    """
+    silence = bytes(BLOCK)
+    while True:
+        time.sleep(0.05)
+        yield silence
+
+
+def wait_until(predicate, timeout=2.0, step=0.01):
+    """True as soon as predicate() does; the last check result otherwise."""
+    deadline = time.time() + timeout
+    while time.time() < deadline:
+        if predicate():
+            return True
+        time.sleep(step)
+    return predicate()
+
+
+def listener_threads():
+    """The app's live listener threads (named in controller.py so tests can count)."""
+    return [thread for thread in threading.enumerate()
+            if thread.name == "vcv-listener" and thread.is_alive()]
+
+
+def dispatcher_threads():
+    return [thread for thread in threading.enumerate()
+            if thread.name == "vcv-dispatch" and thread.is_alive()]
+
+
+def make_controller(settings_path, model, chunks=never_ending_audio, sender=None):
+    """A real AppController whose every Listener gets the injected seams."""
+    controller_module = tray_module("controller")
+    sender = Sender() if sender is None else sender
+
+    def factory(config, events, stop_event):
+        return listener_module.Listener(
+            events=events, stop_event=stop_event, send_key=sender,
+            audio_source=chunks(), model=model, commands=config.commands)
+
+    return controller_module.AppController(settings_path=settings_path,
+                                           listener_factory=factory)
diff --git a/tests/conftest.py b/tests/conftest.py
index 448574c..6a84cc7 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -8,6 +8,9 @@ may be running on this PC) and never opens a microphone. The settings guard live
 here too, so it protects every test module, not just the one that defined it.
 """
 
+import os
+import uuid
+
 import keyboard
 import pytest
 import sounddevice as sd
@@ -43,6 +46,12 @@ def no_real_appdata(monkeypatch):
     monkeypatch.setattr(settings, "default_path", forbidden)
 
 
+@pytest.fixture
+def unique_lock_name():
+    """A per-test mutex name: never the app's real lock (a listener may be running)."""
+    return f"Local\\VoiceCommands.Test.{os.getpid()}.{uuid.uuid4().hex}"
+
+
 @pytest.fixture(scope="session")
 def model():
     """The real Vosk model, loaded once (~0.5 s) for the whole session.
diff --git a/tests/test_app.py b/tests/test_app.py
new file mode 100644
index 0000000..7ec067d
--- /dev/null
+++ b/tests/test_app.py
@@ -0,0 +1,29 @@
+"""The app layer's regression: ten fast on/off cycles leave no second listener.
+
+Two listeners alive at once means double hotkeys (two Discord clips), so a pause
+must join the running listener before the next resume starts one. The modules
+this item adds are imported through tests/app_helpers.py, so on a tree without
+them the test fails as an assertion ("not built yet"), never as a load error.
+"""
+
+import app_helpers
+
+
+def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
+    """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    try:
+        for cycle in range(10):
+            assert controller.toggle() is True
+            live = app_helpers.listener_threads()
+            assert len(live) == 1, f"cycle {cycle}: {len(live)} listener threads"
+            assert controller.toggle() is False
+            dead = app_helpers.wait_until(
+                lambda: app_helpers.listener_threads() == [], timeout=2.0)
+            assert dead, f"cycle {cycle}: the listener thread outlived the pause"
+            assert controller.listening is False
+    finally:
+        controller.exit()
+
+    assert app_helpers.listener_threads() == []
+    assert app_helpers.dispatcher_threads() == []
diff --git a/tests/test_controller.py b/tests/test_controller.py
new file mode 100644
index 0000000..a4a7f84
--- /dev/null
+++ b/tests/test_controller.py
@@ -0,0 +1,215 @@
+"""The controller: listening on/off, the event dispatcher and a clean exit.
+
+Real AppController, real Listener, real Windows mutex thread bookkeeping -- only
+the seams the Listener already has are injected (the session's Vosk model, a
+recording key sender, a plain bytes audio source), so no microphone is opened
+and no key is pressed. The tray modules are imported through tests/app_helpers.py
+so a tree without them fails these tests as assertions, not load errors.
+"""
+
+import itertools
+import json
+import threading
+
+import pytest
+
+import app_helpers
+import settings
+
+NEVER = app_helpers.never_ending_audio
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    made.exit()
+
+
+def test_toggle_on_listens_and_toggle_off_pauses(controller):
+    """On -> a listening event and "listening"; off -> the thread is gone, "paused"."""
+    seen = []
+    controller.subscribe(lambda: seen.append((controller.state, controller.listening)))
+
+    assert controller.toggle() is True
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    assert controller.command_count == 1
+    assert controller.status_text == "listening (1 command)"
+    assert controller.tooltip.startswith("Voice Commands \u2014 listening (1 command)")
+
+    assert controller.toggle() is False
+    assert app_helpers.listener_threads() == []
+    assert controller.state == "paused"
+    assert controller.listening is False
+    assert controller.status_text == "paused"
+    assert seen, "the dispatcher notified no subscriber"
+
+
+def test_trigger_event_reaches_the_tooltip(tmp_path, model):
+    """A WAV trigger becomes the state's "last trigger", with its confidence."""
+    controller = app_helpers.make_controller(
+        tmp_path / "settings.json", model,
+        chunks=lambda: itertools.chain(app_helpers.wav_chunks("phrase.wav"),
+                                       NEVER()))
+    try:
+        controller.start_listener()
+        assert app_helpers.wait_until(lambda: controller.last_trigger is not None, timeout=5)
+        trigger = controller.last_trigger
+        assert trigger["phrase"] == "discord clip that"
+        assert trigger["confidence"] == 1.0
+        assert controller.state == "listening"
+        assert "last: discord clip that 1.00" in controller.tooltip
+    finally:
+        controller.exit()
+
+
+def test_error_event_sets_the_error_state(tmp_path, model):
+    """Every phrase needs a word this model does not know: state "error", red."""
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({
+        "version": 1, "mic_device": None, "model_path": settings.MODEL_PATH,
+        "commands": [{"phrase": "zorbulon clip that", "hotkey": "alt+c",
+                      "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    try:
+        controller.start_listener()
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert controller.status_text.startswith("error: no command left")
+        assert controller.tooltip.startswith("Voice Commands \u2014 error: ")
+        assert controller.listening is False
+    finally:
+        controller.exit()
+
+
+def test_listener_ending_alone_pauses_but_keeps_an_error(tmp_path, model):
+    """WAV EOF is not a stop request: paused + "listener ended", never a crash."""
+    controller = app_helpers.make_controller(
+        tmp_path / "settings.json", model, chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
+    try:
+        controller.start_listener()
+        assert app_helpers.wait_until(lambda: controller.state == "listening")
+        assert app_helpers.wait_until(lambda: controller.state == "paused", timeout=5)
+        assert controller.listening is False
+        assert controller.message == "listener ended"
+        assert "paused (listener ended)" in controller.tooltip
+    finally:
+        controller.exit()
+
+
+def test_unknown_word_warning_reaches_the_tooltip(tmp_path, model):
+    """A command the model cannot decode is a warning in the tooltip, not a crash."""
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({
+        "version": 1, "mic_device": None, "model_path": settings.MODEL_PATH,
+        "commands": [
+            {"phrase": "discord clip that", "hotkey": "alt+c",
+             "min_confidence": 0.9, "cooldown_sec": 3},
+            {"phrase": "zorbulon clip that", "hotkey": "ctrl+f1",
+             "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    try:
+        controller.start_listener()
+        assert app_helpers.wait_until(lambda: controller.warnings != [])
+        assert "zorbulon" in controller.tooltip
+        assert controller.state == "listening"
+        assert controller.command_count == 1
+    finally:
+        controller.exit()
+
+
+def test_settings_error_is_shown_not_raised(tmp_path, model):
+    """A broken settings file: the message lands in the tooltip, the app runs on."""
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    try:
+        controller.start_listener()
+        assert controller.errors and "settings.json" in controller.errors[0]
+        assert "settings.json" in controller.tooltip
+        assert controller.errors[0] in controller.tooltip
+    finally:
+        controller.exit()
+
+
+def test_subscriber_that_raises_is_recorded_and_the_dispatcher_lives(controller):
+    """Gate note: one bad subscriber must not kill the only event reader."""
+    def boom():
+        raise RuntimeError("boom")
+
+    controller.subscribe(boom)
+    controller.start_listener()
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    assert app_helpers.wait_until(
+        lambda: any("subscriber: boom" in error for error in controller.errors))
+    assert app_helpers.dispatcher_threads() != []
+
+    controller.subscribe(lambda: None)   # a later subscriber still runs
+    controller.stop_listener()
+    assert app_helpers.wait_until(lambda: controller.status_text == "paused")
+
+
+def test_exit_stops_every_thread_the_app_started(tmp_path, model):
+    """Exit from another thread joins the listener and the dispatcher (<= 3 s)."""
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model, chunks=NEVER)
+    controller.start_listener()
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    assert app_helpers.listener_threads() != []
+
+    controller.exit()
+
+    assert app_helpers.listener_threads() == []
+    assert app_helpers.dispatcher_threads() == []
+    assert controller.listening is False
+    assert controller.toggle() is False      # a closed controller starts nothing
+
+
+def test_exit_from_the_dispatcher_never_joins_itself(controller):
+    """Gate note: a subscriber that calls exit() runs ON the dispatcher thread."""
+    controller.subscribe(controller.exit)
+
+    controller.start_listener()
+
+    assert app_helpers.wait_until(lambda: controller.listening is False)
+    assert app_helpers.wait_until(lambda: app_helpers.dispatcher_threads() == [], timeout=3)
+    assert app_helpers.listener_threads() == []
+    assert controller.toggle() is False
+
+
+class _StuckListener:
+    """A run that ignores stop_event: only `release` ends it."""
+
+    def __init__(self, stop_event, release):
+        self.stop_event = stop_event
+        self.release = release
+
+    def run(self):
+        self.release.wait()
+
+
+def test_a_run_that_misses_the_join_budget_is_never_doubled(tmp_path):
+    """Two live listeners press Alt+C twice: a late stop must block the next start."""
+    release = threading.Event()
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        return _StuckListener(stop_event, release)
+
+    controller = controller_module.AppController(tmp_path / "settings.json",
+                                                 listener_factory=factory)
+    try:
+        assert controller.start_listener() is True
+        assert len(app_helpers.listener_threads()) == 1
+
+        assert controller.stop_listener() is False      # JOIN_TIMEOUT ran out
+        assert len(app_helpers.listener_threads()) == 1  # the SAME run is still alive
+        assert controller.listening is False
+
+        assert controller.start_listener() is False     # refuses instead of doubling
+        assert len(app_helpers.listener_threads()) == 1
+        assert "has not stopped" in controller.tooltip
+    finally:
+        release.set()
+        controller.exit()
+
+    assert app_helpers.listener_threads() == []
+    assert app_helpers.dispatcher_threads() == []
diff --git a/tests/test_lock.py b/tests/test_lock.py
new file mode 100644
index 0000000..c0188bb
--- /dev/null
+++ b/tests/test_lock.py
@@ -0,0 +1,79 @@
+"""The single-instance lock: a real Windows named mutex, one per test name.
+
+The app's real name (Local\\VoiceCommands.Listener) is never taken here -- the
+user's own listener may be running -- so every test builds a unique name. The
+lock is a kernel object, so the second acquire is a real "another instance is
+running", not a Python flag.
+"""
+
+import pytest
+
+import app_helpers
+import discord_clip_voice
+import instance_lock
+
+
+def test_second_acquire_reports_already_running_then_reacquire(unique_lock_name, capsys):
+    """First acquire wins, the second reports False, release frees it again."""
+    first = instance_lock.InstanceLock(unique_lock_name)
+    second = instance_lock.InstanceLock(unique_lock_name)
+
+    assert first.acquire() is True
+    assert first.held is True
+    assert second.acquire() is False
+    assert second.held is False
+
+    first.release()
+    assert first.held is False
+    assert second.acquire() is True
+    second.release()
+
+    assert capsys.readouterr().out == ""
+
+
+def test_release_is_idempotent(unique_lock_name):
+    """Releasing twice is fine; the handle is closed once."""
+    lock = instance_lock.InstanceLock(unique_lock_name)
+    assert lock.acquire() is True
+    lock.release()
+    lock.release()
+    assert lock.held is False
+
+
+def test_empty_name_is_rejected():
+    """CreateMutexW(None, False, "") succeeds as an unnamed mutex: reject it first."""
+    with pytest.raises(ValueError):
+        instance_lock.InstanceLock("")
+
+
+def test_wrapper_exits_0_without_a_listener_when_the_lock_is_held(
+        tmp_path, unique_lock_name, capsys):
+    """A second start prints "already running" and never touches the settings."""
+    holder = instance_lock.InstanceLock(unique_lock_name)
+    assert holder.acquire() is True
+    path = tmp_path / "VoiceCommands" / "settings.json"
+    try:
+        code = discord_clip_voice.main(settings_path=path, lock_name=unique_lock_name)
+    finally:
+        holder.release()
+
+    assert code == 0
+    assert "already running" in capsys.readouterr().out
+    assert not path.exists(), "the lock must come before settings.load"
+
+
+def test_tray_main_exits_0_without_a_listener_when_the_lock_is_held(
+        tmp_path, unique_lock_name, capsys):
+    """app.main (the tray) takes the same lock first, so no icon, no listener."""
+    app = app_helpers.tray_module("app")
+    holder = instance_lock.InstanceLock(unique_lock_name)
+    assert holder.acquire() is True
+    path = tmp_path / "VoiceCommands" / "settings.json"
+    try:
+        code = app.main(start_listening=True, lock_name=unique_lock_name)
+    finally:
+        holder.release()
+
+    assert code == 0
+    assert "already running" in capsys.readouterr().out
+    assert not path.exists()
diff --git a/tests/test_settings.py b/tests/test_settings.py
index 251dcc9..8f155d3 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -262,10 +262,14 @@ def test_guard_real_appdata_path_is_forbidden():
         settings.load()
 
 
-def test_wrapper_main_without_a_path_is_guarded():
-    """main() with no path still goes through default_path, so the guard covers it."""
+def test_wrapper_main_without_a_path_is_guarded(unique_lock_name):
+    """main() with no path still goes through default_path, so the guard covers it.
+
+    The mutex name is test-unique: the real lock would refuse to start while the
+    user's own listener runs, and this test must reach settings.load.
+    """
     with pytest.raises(AssertionError, match="real APPDATA"):
-        discord_clip_voice.main()
+        discord_clip_voice.main(lock_name=unique_lock_name)
 
 
 def test_build_listener_passes_every_command(tmp_path):
diff --git a/tests/test_tray.py b/tests/test_tray.py
new file mode 100644
index 0000000..dd6f704
--- /dev/null
+++ b/tests/test_tray.py
@@ -0,0 +1,99 @@
+"""The tray icon: state images, a 3-entry menu and a checked Listening item.
+
+Real pystray objects (no mocks) and real Pillow images, but `run()` /
+`run_detached()` is NEVER called: the tests must not put an icon into the user's
+tray. pystray only talks to the shell once the icon is visible, and every test
+here keeps it hidden, so nothing reaches Explorer.
+"""
+
+import pytest
+
+import app_helpers
+import tray as tray_module
+
+TrayIcon = tray_module.TrayIcon
+IMAGES = tray_module.IMAGES
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    made.exit()
+
+
+@pytest.fixture
+def tray(controller):
+    made = TrayIcon(controller)
+    yield made
+    made.stop()
+
+
+def test_images_are_64_square_and_differ_per_state():
+    """Green, grey and red at the centre -- the icon says which state it is in."""
+    centres = {}
+    for state in ("listening", "paused", "error"):
+        image = IMAGES[state]
+        assert image.size == (tray_module.ICON_SIZE, tray_module.ICON_SIZE)
+        assert image.mode == "RGBA"
+        centres[state] = image.getpixel((tray_module.ICON_SIZE // 2,
+                                         tray_module.ICON_SIZE // 2))
+
+    assert len(set(centres.values())) == 3
+    assert centres["listening"][1] > centres["listening"][0]      # green dominates
+    assert centres["error"][0] > centres["error"][1]              # red dominates
+
+
+def test_menu_has_status_listening_and_exit(tray, controller):
+    """Exactly three entries: a disabled status line, the toggle and Exit."""
+    items = list(tray.icon.menu)
+
+    assert [item.text for item in items] == ["paused", "Listening", "Exit"]
+    assert [item.enabled for item in items] == [False, True, True]
+
+
+def test_checked_follows_the_controller(tray, controller):
+    """The checked state tracks `listening` without anyone rebuilding the menu."""
+    items = list(tray.icon.menu)
+    assert items[1].checked is False
+
+    items[1](tray.icon)                          # the menu's own action: toggle on
+    assert app_helpers.wait_until(lambda: controller.state == "listening")
+    assert items[1].checked is True
+    assert items[0].text == "listening (1 command)"
+
+    items[1](tray.icon)                          # and off again
+    assert app_helpers.wait_until(lambda: controller.listening is False)
+    assert items[1].checked is False
+
+
+def test_refresh_maps_the_error_state_to_the_red_image(controller, tray, tmp_path):
+    """A real error event repaints the icon red; the title stays within szTip."""
+    path = tmp_path / "error.json"
+    path.write_text('{"commands": [{"phrase": "zorbulon clip that", '
+                    '"hotkey": "alt+c", "min_confidence": 0.9, "cooldown_sec": 3}]}',
+                    encoding="utf-8")
+    controller.settings_path = path
+    controller.start_listener()
+
+    assert app_helpers.wait_until(lambda: tray._image is IMAGES["error"], timeout=5)
+    assert controller.state == "error"
+    assert tray.icon.icon is IMAGES["error"]
+    # The tooltip follows the state; the tray title is its szTip-safe prefix.
+    assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
+    assert len(tray.icon.title) <= tray_module.TITLE_MAX
+
+
+def test_title_is_capped_below_the_128_char_tip(tray):
+    """szTip is WCHAR*128; 129 chars raise inside pystray's title setter."""
+    assert tray_module.TITLE_MAX < 128
+    assert len(TrayIcon._cap("t" * 200)) == tray_module.TITLE_MAX
+    assert TrayIcon._cap("short") == "short"
+
+
+def test_stop_without_run_is_safe(controller):
+    """Never started: stop() does not block and cannot leak a tray thread."""
+    tray = TrayIcon(controller)
+    tray.stop()
+    tray.stop()
+    assert tray._stopped is True
diff --git a/tray.py b/tray.py
new file mode 100644
index 0000000..b277e78
--- /dev/null
+++ b/tray.py
@@ -0,0 +1,134 @@
+"""
+The tray icon: pystray in DETACHED mode, so the main thread stays free for Tk.
+
+Measured in the installed pystray 0.19.5
+(%APPDATA%\\Python\\Python312\\site-packages\\pystray):
+  * `Icon.run()` "must be called from the main thread" (_base.py:191-194), so it
+    cannot be used once v0-05 puts the window on the main thread.
+  * `run_detached()` starts pystray's own NON-daemon thread (_win32.py:130-131):
+    a missed `stop()` keeps the process alive forever.
+  * `stop()` posts WM_STOP and is safe from another thread (_win32.py:133-134;
+    measured: returns in ~0 s). But it is a silent no-op until the loop is ready
+    (`if self._running`, _base.py:249; `_mark_ready` runs at _base.py:308), so
+    readiness is recorded in the setup callback -- pystray calls it on its setup
+    thread after `_mark_ready` (_base.py:390-403) -- and `stop()` waits for it.
+  * `icon.icon` / `icon.title` setters call Shell_NotifyIcon on the CALLING
+    thread (_base.py:127-138 and 146-153 -> _win32.py:64-90), so the dispatcher
+    may set them (measured cross-thread: no error).
+  * `NOTIFYICONDATAW.szTip` is `WCHAR * 128` (_util/win32.py:160), and pystray
+    pipes `title` straight into it (_win32.py:71-85): 129 chars raises ValueError
+    inside the setter on a visible icon (measured), so the title is capped.
+  * The menu handle is rebuilt on the calling thread (_win32.py:99-112) while the
+    loop thread uses it in TrackPopupMenuEx, so this file never calls
+    `menu`/`update_menu`. It is not needed: every click is wrapped by `_handler`,
+    which re-runs `update_menu()` on the loop thread in a `finally`
+    (_win32.py:283, _base.py:314-332), re-evaluating `checked` for free.
+
+Pillow (icons are drawn in code, no image files):
+  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
+  ImageDraw.Draw / ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html
+"""
+
+import threading
+
+from PIL import Image, ImageDraw
+import pystray
+
+from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
+
+ICON_SIZE = 64
+TITLE_MAX = 120          # szTip is 128 wide; leave room, never raise in the setter
+READY_TIMEOUT = 2.0      # the stop budget when the loop has not come up yet
+COLOURS = {
+    STATE_LISTENING: (46, 160, 67, 255),    # green: listening
+    STATE_PAUSED: (140, 140, 140, 255),     # grey: paused
+    STATE_ERROR: (200, 40, 40, 255),        # red: error / no command left
+}
+
+
+def icon_image(colour):
+    """A plain filled circle on a transparent 64x64 canvas."""
+    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
+    ImageDraw.Draw(image).ellipse((4, 4, ICON_SIZE - 5, ICON_SIZE - 5), fill=colour)
+    return image
+
+
+IMAGES = {state: icon_image(colour) for state, colour in COLOURS.items()}
+
+
+class TrayIcon:
+    """The tray icon for one AppController. `run()` returns immediately."""
+
+    def __init__(self, controller, on_exit=None, name="voice-commands"):
+        self.controller = controller
+        self._on_exit = on_exit
+        self._ready = threading.Event()
+        self._started = False
+        self._stopped = False
+        self._image = None
+        self._title = None
+        self.icon = pystray.Icon(
+            name,
+            icon=IMAGES[STATE_PAUSED],
+            title=self._cap(controller.tooltip),
+            menu=self._menu())
+        controller.subscribe(self.refresh)
+
+    def run(self):
+        """Start pystray's own loop thread; the main thread is NOT taken."""
+        self._started = True
+        self.icon.run_detached(setup=self._setup)
+
+    def stop(self):
+        """Stop the loop; waits for readiness so an instant Exit cannot leak it."""
+        if self._stopped:
+            return
+        self._stopped = True
+        if not self._started:
+            return
+        self._ready.wait(timeout=READY_TIMEOUT)
+        self.icon.stop()
+
+    def refresh(self):
+        """Show the controller's state. Safe from the dispatcher thread (measured)."""
+        if self._stopped:
+            return
+        image = IMAGES.get(self.controller.state, IMAGES[STATE_PAUSED])
+        if image is not self._image:
+            self._image = image
+            self.icon.icon = image
+        title = self._cap(self.controller.tooltip)
+        if title != self._title:
+            self._title = title
+            self.icon.title = title
+
+    def _menu(self):
+        return pystray.Menu(
+            pystray.MenuItem(lambda item: self.controller.status_text, None,
+                             enabled=False),
+            pystray.MenuItem("Listening", self._toggle,
+                             checked=lambda item: self.controller.listening),
+            pystray.MenuItem("Exit", self._exit))
+
+    def _setup(self, icon):
+        """pystray calls this on its setup thread once the loop is ready."""
+        try:
+            self.refresh()
+            icon.visible = True
+        finally:
+            # Even a failed refresh must not hide the loop from stop().
+            self._ready.set()
+
+    def _toggle(self, icon, item):
+        self.controller.toggle()
+
+    def _exit(self, icon, item):
+        self.controller.exit()
+        if self._on_exit is not None:
+            self._on_exit()
+        else:
+            self.stop()
+
+    @staticmethod
+    def _cap(text):
+        return text[:TITLE_MAX]
```

## Gate 1 decision (Architect)

APPROVE — plan as written, plus the binding notes below.

Notes (binding on the builder):
1. Answer to the investigator's question: an unexpected listener end sets state "paused" with tooltip "listener ended", and `listening` becomes False. The next toggle ON then starts a new listener. Exception: if an `error` event came before the end, keep state "error". Do not overwrite it with "paused".
2. Manual check without the mic: `app.main()` must accept `start_listening: bool = True`, and `app.py` must accept a `--paused` CLI flag. The builder runs the manual check with `py -3 app.py --paused` only. In that mode no `Listener` and no `sounddevice` stream exist.
3. Lock order in `app.py`: take the lock before `settings.load`, the same as in `discord_clip_voice.py`. A second start must not write `settings.json`.
4. Exit path: `controller.exit()` must never join the thread it runs on. Exit comes from the tray loop thread and joins the listener and dispatcher threads. The tray loop then ends through `icon.stop()`. Add an assertion or guard for `threading.current_thread()`.
5. The main thread must not wait without a timeout. Use `while not done.wait(0.5): pass` so that Ctrl+C still works on Windows. v0-05 replaces this loop with Tk.
6. Subscriber exceptions: the dispatcher catches and records every exception a subscriber raises (for example in `tray.refresh`). The dispatcher thread must never die from one.
7. The `Model()` cost per toggle (~0.5 s) is accepted for v0. Do not cache the model in this item.
8. Lessons: accept all four proposed lessons for the ledger after gate 2.

Recommendation: send the item to the builder with notes 1–6 attached to the assignment.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `05-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L4 TTS fixtures: `SetOutputToWaveFile` writes a 46-byte header with an extra chunk before `data`. Put silence in the
  SSML (`<break time='1500ms'/>`) and read WAVs with the `wave` module, never by byte offset.
  `tests/fixtures/make_fixtures.ps1` re-creates the committed WAVs byte-for-byte. (v0-01)
- L5 Re-running an escalated item: `git diff dev escalated/<id>` lists newer `.forge/` files as deleted. Re-apply only the
  product paths, path by path; never merge or check out the escalated branch. (v0-01-r)
- L6 `keyboard.parse_hotkey` accepts non-strings (`5`, `True` → raw scan codes; lists pass). A hotkey validator rejects
  non-`str` BEFORE calling it. `""`, `"alt+"`, `"alt+nope"` raise ValueError. (v0-02)
- L7 Phrases must be single-spaced: Vosk's result text is single-spaced, so `"a  b"` would never match. The phrase
  validator rejects runs of spaces. (v0-02)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L9 Python traps measured here: `tmp_path` is a Path (`os.fspath()` before string concat); a dataclass list field
  needs `field(default_factory=list)`. (v0-02)
- L10 Vosk silently drops grammar words the model does not know (log: `Ignoring word missing in vocabulary`); the
  phrase then decodes as `[unk] …` and never fires. `Model.vosk_model_find_word(word)` returns -1 for an unknown word.
  (v0-03)
- L11 `settings.load` rejects min_confidence > 1, so a low-confidence test builds `Command(...)` in code (threshold
  1.01, L1); the JSON validator stays the only gate for user files. (v0-03)
- L12 Cooldown is wall-clock, but WAV fixtures are fed faster than real time: pin cooldown semantics with events
  ("B fires", "A twice → one ignored(cooldown)"), never with a claimed real-time gap. (v0-03 auditor)
- L13 Fail-before runs in a worktree WITHOUT the gitignored Vosk model: a model test there dies in the `model` fixture
  ("Failed to create a model"), which is NOT proof the test catches the bug. Fixed by v0-03b (model resolved from the
  main repo) + `failBefore.loadErrorPatterns`. (v0-03 auditor)
- L14 `git rev-parse --git-common-dir` prints the MAIN `.git` (absolute) from a linked worktree but `.git` (relative)
  in the main checkout; resolve it against the cwd. `model_locator.py` checks the local model folder FIRST. (v0-03b)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)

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
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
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
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).