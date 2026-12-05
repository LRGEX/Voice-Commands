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

ITEM: v0-05 status window — a CustomTkinter window on the main thread, opened from the tray: status, Listening switch, the command list (read-only), recent triggers, warnings/errors; close = hide to tray
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" + "Architecture" (user "approved") + Roadmap v0.5 + I3 (user: "add the window in v0") + I2 ("small, beautiful, doesn't take time") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The tray app (v0-04) shows state only as an icon colour and a 128-char tooltip. The user wants a window in v0 that
shows what the app hears and does.

DESIGN (binding, from the approved architecture + lessons L16–L20):
- Tk runs ONLY on the main thread: `app.py` creates the CustomTkinter root on the main thread and runs `mainloop()`
  there (replacing v0-04's main-thread wait). The root starts hidden (`withdraw`) unless `--show` is given.
- NO thread other than the main thread calls Tk/CustomTkinter. The tray thread and the controller's dispatcher thread
  only put requests into a `queue.Queue`; the window drains it with `root.after(<=100 ms, …)` on the main thread.
  ("open window", "state changed", "exit"). The investigator measures and cites the Tkinter threading rule (Python
  docs `tkinter` "Threading model") and confirms no Tk call path from another thread exists (grep every call site).
- The controller stays the single owner of state (v0-04). Add to the controller, under its existing lock, a bounded
  history (e.g. `collections.deque(maxlen=50)`) of recent events: time, phrase, hotkey, confidence, outcome
  (fired | ignored: low-confidence | ignored: cooldown), plus current warnings and the last error. The window READS
  a snapshot; it never mutates controller state except through `toggle()` / `exit()`.
- Tray menu gains "Open window" (default item = double-click). The window close button HIDES it (the app keeps
  running in the tray); tray "Exit" ends everything (listener joined, dispatcher stopped, Tk `quit` + `destroy` on the
  main thread, tray stopped, lock released).
- Window content (dark theme, CustomTkinter defaults, one accent colour; about 440×560, resizable, a minimum size):
  1. header: app name + a coloured status dot (green listening / grey paused / red error) + status text;
  2. a "Listening" switch bound to `controller.toggle()` that follows the real state (also when toggled from the tray);
  3. "Commands": one row per command — phrase → hotkey, confidence, cooldown (read-only; editing is v1);
  4. "Recent": newest first, the last 20 history entries — time (HH:MM:SS), phrase, confidence (2 decimals), outcome;
     fired rows in the accent colour, ignored rows muted;
  5. a warnings/errors line (unknown words, settings errors, listener error), hidden when empty.
- Performance: the window rebuilds only what changed; the drain loop does no work when the queue is empty. Measure
  the app's RSS (working set) with the window hidden vs shown and write both numbers in the result (target: shown
  adds < 40 MB).

SCOPE: `window.py` (new), `app.py`, `tray.py` (menu item + default action), `controller.py` (history only), tests.
`listener.py` / `settings.py` unchanged.

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn, real pystray menu objects without
`icon.run()`, real Listener on WAV fixtures with an injected sender; L1–L20):
- the window shows the commands from settings (2 commands → 2 rows with phrase and hotkey);
- a triggered event from a WAV fixture → after draining, the newest Recent row shows the phrase, confidence and
  "fired"; a cooldown repeat → an "ignored: cooldown" row;
- state agreement after every terminal state (EOF, error, toggle from the window, toggle from the tray): window
  status text == controller status == tray title (L19);
- thread rule: a test that calls the tray's "Open window" handler and the controller notify FROM A WORKER THREAD and
  asserts no Tk call happened off the main thread (e.g. wrap the window's Tk-touching methods with a check of
  `threading.current_thread() is threading.main_thread()` that records violations; assert the list is empty);
- close button hides (window withdrawn, app and listener still running); Exit ends every thread the app started
  within 3 s and the root is destroyed;
- REGRESSION: the off-main-thread test (it cannot pass on a design that calls Tk from the tray thread).

MANUAL CHECK (builder, once): `py -3 app.py --paused --show` with listening OFF (never the real mic, never real keys;
the user's old console listener PID 51088 may be running and does not hold the lock — do NOT start listening), take
a screenshot of the window to the item result as evidence (save it under the scratch/temp folder, NOT in the repo),
open/hide it from the tray handler, Exit; confirm no python process from this check is left.

OUT OF SCOPE: editing commands or settings (v1), pythonw/startup (v0-06), recognition changes, sounds/notifications,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (customtkinter widgets used, `after`, `withdraw`/`deiconify`, `protocol("WM_DELETE_WINDOW")`, pystray
`MenuItem(default=True)`); test-only helpers live under `tests/` (L15); never open the real mic or send real keys.

## Builder diff (12de626612af0d6697ed35fa963563ca063fc0bc..41e6ca7f2c2096b9563cc5841f9fdae2c2f797b8)

```
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
index 6b24538..18b08da 100644
--- a/tests/app_helpers.py
+++ b/tests/app_helpers.py
@@ -151,3 +151,44 @@ def make_controller(settings_path, model, chunks=never_ending_audio, sender=None
 
     return controller_module.AppController(settings_path=settings_path,
                                            listener_factory=factory)
+
+
+class StuckListener:
+    """A run that ignores its stop_event past the controller's join budget (L18)."""
+
+    def __init__(self, events, stop_event):
+        self.events = events
+        self.stop_event = stop_event
+        self.release = threading.Event()
+
+    def run(self):
+        self.release.wait()             # the TEST decides when this run ends
+        self.events.put({"type": "stopped"})
+
+
+def make_stuck_controller(settings_path):
+    """A real AppController whose every Listener misses the 2 s stop budget.
+
+    stop_listener then times out, keeps the run registered and the next start is
+    refused: v0-04's L18 state, the one the window's switch must agree with.
+    release_stuck() lets the run end, so no thread outlives the test.
+    """
+    controller_module = tray_module("controller")
+    made = []
+
+    def factory(config, events, stop_event):
+        listener = StuckListener(events, stop_event)
+        made.append(listener)
+        return listener
+
+    controller = controller_module.AppController(settings_path=settings_path,
+                                                 listener_factory=factory)
+    controller.stuck_listeners = made
+    return controller
+
+
+def release_stuck(controller):
+    """End every stuck run and join it, so the test leaves no listener thread."""
+    for listener in getattr(controller, "stuck_listeners", []):
+        listener.release.set()
+    controller.stop_listener()
diff --git a/tests/test_app.py b/tests/test_app.py
index e6ec0de..6407169 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -1,4 +1,6 @@
-"""The app layer's regression: ten fast on/off cycles leave no second listener.
+"""The app layer's regressions: ten fast on/off cycles leave no second listener,
+`--paused` brings up a tray with no listener, and app.py's OWN tray-to-window
+bridge keeps every Tk call on the main thread.
 
 Two listeners alive at once means double hotkeys (two Discord clips), so a pause
 must join the running listener before the next resume starts one. The modules
@@ -6,10 +8,15 @@ this item adds are imported through tests/app_helpers.py, so on a tree without
 them the test fails as an assertion ("not built yet"), never as a load error.
 """
 
+import json
 import threading
 
 import app_helpers
 
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
 
 def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
     """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
@@ -74,3 +81,91 @@ def test_paused_mode_brings_up_a_tray_with_no_listener(
     probe = app_helpers.tray_module("instance_lock").InstanceLock(unique_lock_name)
     assert probe.acquire() is True, "Exit must release the single-instance lock"
     probe.release()
+
+
+def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
+        tmp_path, model, unique_lock_name, monkeypatch):
+    """REGRESSION: ITEM05_REG - app.py's own bridge never touches Tk off the main thread.
+
+    The REAL `app.main()` builds the window on the main thread, the REAL tray menu
+    and app.py's own `on_open` / `on_exit` callbacks (the wired lambdas, not a
+    callback this test supplies). A worker thread -- pystray's thread in the app --
+    clicks "Open window" (the default item) and starts the listener, so the
+    dispatcher notifies the window from ITS thread; then it clicks Exit.
+
+    Every Tk-touching window method records an off-main call in `tk_violations`
+    and raises, and a subscriber that raises is swallowed into `controller.errors`
+    (L20). Both are asserted AFTER `main()` returns, i.e. after the dispatcher
+    notified and the main thread drained, so `on_open=window.show` (Tk off the
+    tray thread) or a Tk call in `on_state_changed` cannot pass here. `show()` is
+    overridden only to record its thread: a test must not map a window.
+    """
+    app = app_helpers.tray_module("app")
+    settings_path = tmp_path / "VoiceCommands" / "settings.json"
+    settings_path.parent.mkdir(parents=True, exist_ok=True)
+    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    controllers, windows, notified, drains, failures = [], [], [], [], []
+
+    def make_controller():
+        made = app_helpers.make_controller(settings_path, model)
+        made.subscribe(lambda: notified.append(threading.current_thread().name))
+        controllers.append(made)
+        return made
+
+    class RecordingWindow(app.StatusWindow):
+        def __init__(self, *args, **kwargs):
+            super().__init__(*args, **kwargs)
+            self.shown_from = []
+            windows.append(self)
+
+        def show(self):
+            """The open request: still main-thread-only, but never mapped."""
+            self.shown_from.append(threading.current_thread().name)
+            self._assert_main_thread()
+
+        def drain(self):
+            drains.append(threading.current_thread().name)
+            return super().drain()
+
+    def run_with_a_worker(self):
+        threading.Thread(target=worker, args=(self,), name="vcv-test-tray",
+                         daemon=True).start()
+
+    def worker(tray):
+        items = {item.text: item for item in tray.icon.menu}
+        try:
+            items["Open window"](tray.icon)      # app.py's on_open, off the main thread
+            tray.controller.start_listener()      # the dispatcher then notifies
+            dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
+            assert app_helpers.wait_until(
+                lambda: dispatch_thread in notified, timeout=10), notified
+            assert app_helpers.wait_until(lambda: drains, timeout=10)
+        except BaseException as exc:             # noqa: BLE001 - reported as a failure
+            failures.append(exc)
+        finally:
+            try:
+                items["Exit"](tray.icon)          # app.py's on_exit, ALWAYS
+            except BaseException as exc:         # noqa: BLE001 - reported as a failure
+                failures.append(exc)
+
+    monkeypatch.setattr(app, "AppController", make_controller)
+    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
+    monkeypatch.setattr(app.TrayIcon, "run", run_with_a_worker)
+
+    code = app.main(start_listening=False, lock_name=unique_lock_name)
+
+    assert code == 0
+    assert failures == []
+    assert controllers, "app.main() did not build the controller"
+    assert windows, "app.main() did not build the window"
+    controller, window = controllers[0], windows[0]
+    dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
+    assert dispatch_thread in notified, "the dispatcher never notified the window"
+    assert drains and set(drains) == {"MainThread"}, drains
+    assert window.shown_from == ["MainThread"], window.shown_from
+    assert window.tk_violations == []
+    assert controller.errors == []            # L20: a raising subscriber lands here
+    assert controller.listening is False
+    assert window._closed is True
+    assert app_helpers.dispatcher_threads() == []
+    assert app_helpers.listener_threads() == []
diff --git a/tests/test_window.py b/tests/test_window.py
index c2eb26b..1c1bfe1 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -1,8 +1,8 @@
 """The status window: real CustomTkinter on the pytest main thread, real pystray
 menu objects, real Listener on the WAV fixtures.
 
-The root is created once per test and withdrawn before it is ever mapped, so no
-window reaches the user's screen; `run()` / `run_detached()` is never called and
+The root is created once per SESSION and withdrawn before it is ever mapped, so
+no window reaches the user's screen; `run()` / `run_detached()` is never called and
 no icon becomes visible. tests/conftest.py forbids the real keyboard, microphone
 and APPDATA path, so every run presses a recording sender and reads a fixture.
 
@@ -347,30 +347,72 @@ def test_the_switch_click_returns_at_once_and_follows_the_state(controller, wind
         controller.exit()
 
 
-def test_worker_thread_requests_never_touch_tk_ITEM05_REG(tmp_path, model,
-                                                          windows):
-    """REGRESSION: ITEM05_REG - the tray and the dispatcher only queue; Tk stays on main.
+def test_the_switch_follows_a_refused_start(tmp_path, model, windows):
+    """A refused start leaves the app paused: the switch must show OFF again.
 
-    A worker thread runs the tray's "Open window" handler and a real controller
-    state change (start_listener notifies its subscribers from the calling
-    thread). Every Tk-touching method records an off-main call in
-    `window.tk_violations` and raises, so a design that calls Tk (or `after`)
-    from the tray/dispatcher thread fails here; the paint happens in drain().
+    A click flips the switch before the controller answers. The refused start
+    here is v0-04's L18 state: a run that missed its 2 s join budget stays
+    registered, so the next start is refused and `listening` stays False.
+    """
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_stuck_controller(path)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        window.drain()
+        assert window.listening_switch.get() == 1
+        assert window.status_text == controller.status_text
+
+        # Out of join budget: still registered, so the app is paused and the
+        # next start is refused (the run is never stopped twice). The wedged run
+        # emits no "stopped" event, so the test wakes the window itself.
+        assert controller.stop_listener() is False
+        window.request("refresh")
+        window.drain()
+        assert window.listening_switch.get() == 0
+        assert window.status_text == controller.status_text
+
+        window.listening_switch.toggle()            # the user clicks ON
+
+        def settled():
+            window.drain()
+            return window.listening_switch.get() == 0
+
+        assert app_helpers.wait_until(settled, timeout=5), (
+            f"switch shows {window.listening_switch.get()}, "
+            f"listening {controller.listening}, errors {controller.errors}")
+        assert controller.listening is False
+        assert "not stopped yet" in controller.errors[0]
+        assert window.status_text == controller.status_text
+    finally:
+        app_helpers.release_stuck(controller)
+        controller.exit()
+
+
+def test_worker_thread_requests_only_queue(tmp_path, model, windows):
+    """The tray handler and the dispatcher only queue; Tk stays on the main thread.
+
+    A worker thread runs the tray's "Open window" handler and starts a listener,
+    so the dispatcher notifies the window from ITS thread. Every Tk-touching
+    method records an off-main call in `window.tk_violations` and raises, so a
+    design that calls Tk (or `after`) from the tray/dispatcher thread fails here;
+    a subscriber that raises is swallowed into `controller.errors` (L20), which
+    is asserted empty too, AFTER the dispatcher has notified.
     """
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
     controller = make_controller(tmp_path, model, path, app_helpers.never_ending_audio)
-    tray_module = app_helpers.tray_module("tray")
     window = windows(controller)
     tray = app_helpers.make_tray(controller,
                                  on_open=lambda: window.request("open"),
                                  on_exit=lambda: window.request("exit"))
-    failures = []
+    notified, failures = [], []
+    controller.subscribe(lambda: notified.append(threading.current_thread().name))
 
     def worker():
         try:
             items = {item.text: item for item in tray.icon.menu}
             items["Open window"](tray.icon)      # the tray's handler, off the main thread
-            controller.start_listener()          # a real notify from the worker thread
+            controller.start_listener()          # the dispatcher then notifies the window
         except BaseException as exc:             # noqa: BLE001 - reported as a failure
             failures.append(exc)
 
@@ -381,7 +423,12 @@ def test_worker_thread_requests_never_touch_tk_ITEM05_REG(tmp_path, model,
 
         assert not worker_thread.is_alive()
         assert failures == []
+        # Wait for the dispatcher's own notify before judging any Tk call.
+        dispatch_thread = app_helpers.tray_module("controller").DISPATCH_THREAD
+        assert app_helpers.wait_until(
+            lambda: dispatch_thread in notified, timeout=10), notified
         assert window.tk_violations == []
+        assert controller.errors == []           # L20: a raising subscriber lands here
         assert app_helpers.wait_until(lambda: controller.listening)
         assert settle(window, controller)
         assert window.status_text == controller.status_text
diff --git a/window.py b/window.py
index 07886a9..7cb96f9 100644
--- a/window.py
+++ b/window.py
@@ -87,6 +87,7 @@ class StatusWindow:
     @property
     def status_text(self):
         """Exactly the text the header shows."""
+        self._assert_main_thread()
         return self.status_label.cget("text")
 
     @property
@@ -162,6 +163,7 @@ class StatusWindow:
 
     # ---- the widgets -------------------------------------------------------
     def _build(self):
+        self._assert_main_thread()
         self.root.grid_columnconfigure(0, weight=1)
         self.root.grid_rowconfigure(5, weight=1)
 
@@ -208,6 +210,7 @@ class StatusWindow:
 
     # ---- painting (only what changed) -------------------------------------
     def _render(self):
+        self._assert_main_thread()
         snapshot = self.controller.snapshot()
         self._render_status(snapshot)
         self._render_commands(snapshot["commands"])
@@ -222,9 +225,14 @@ class StatusWindow:
         if self._rendered.get("dot") != colour:
             self._rendered["dot"] = colour
             self.dot_label.configure(text_color=colour)
-        if self._rendered.get("listening") != snapshot["listening"]:
-            self._rendered["listening"] = snapshot["listening"]
-            if snapshot["listening"]:
+        # Compare with the WIDGET, never with the last snapshot: a click already
+        # flips the switch before the controller answers, so a REFUSED start
+        # (a run that missed its join budget, controller.py:134-139) leaves the
+        # snapshot at False -- a snapshot-only cache would leave the switch ON
+        # while the app is paused, until the user clicks again.
+        wanted = 1 if snapshot["listening"] else 0
+        if self.listening_switch.get() != wanted:
+            if wanted:
                 self.listening_switch.select()
             else:
                 self.listening_switch.deselect()
```

## Gate 1 decision (Architect)

APPROVE — the plan is sound; four corrections and one re-scope follow.

1. Use the existing `_run_lock` for the history, the kept commands and `snapshot()`. Do not add `_state_lock`. `_run_lock` is released before `join()` (controller.py:159-172); the lock held across `join()` is `_toggle_lock`.
2. Run `controller.toggle()` from the switch on a short-lived worker thread, never on the Tk main thread. Then render the switch only from `drain()` with `select()`/`deselect()`. A second click during a toggle runs after the first one, because `_toggle_lock` makes toggles wait in line. Add a test: after a switch click, the main thread returns in under 0.2 s.
3. Answer to the question: keep v0-04's `--paused` rule. Do not load or create `settings.json` while the app has never started; `tests/test_app.py:71` stays as it is. When no commands have been loaded yet, show "No commands loaded yet — turn Listening on". After a stop, show the last loaded commands.
4. The "2 commands → 2 rows" test: start a real Listener on a WAV fixture with a settings file in `tmp_path` that has 2 commands. Then drain the window and assert the rows.
5. History entries: take the phrase, confidence and reason from the existing `triggered`/`ignored` event fields. Do not change `listener.py`. If an `ignored` event has no confidence, show "—" and record this in the result.

AMENDED SCOPE: `window.py` (new). `app.py`: the CTk root on the main thread, `mainloop`, `--show`, and a SIGINT handler that only puts an exit request on the queue. `tray.py`: an "Open window" item with `default=True`, and queue-only callbacks. `controller.py`: under the existing `_run_lock`, add a `deque(maxlen=50)` history and keep the last loaded `config.commands` for display. Also add `snapshot()`, which returns copies of state, status text, listening, commands, history, warnings, errors and message. Tests: add `tests/test_window.py`, and update `tests/test_tray.py` and `tests/test_app.py` (RecordingTray signature) only for the new menu item and signature. `listener.py`, `settings.py`, the paused no-settings rule, the instance lock and the L16/L19 behaviours do not change. Everything else in item.md (design, tests, manual check, out of scope, forbidden paths, rules) stays as written.

Recommendation: approve with corrections 1–2. The new lock is unneeded, and a `toggle()` on the main thread can freeze the window for up to 2 s.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L6 `keyboard.parse_hotkey` accepts non-strings (`5`, `True` → raw scan codes; lists pass). A hotkey validator rejects
  non-`str` BEFORE calling it. `""`, `"alt+"`, `"alt+nope"` raise ValueError. (v0-02)
- L7 Phrases must be single-spaced: Vosk's result text is single-spaced, so `"a  b"` would never match. The phrase
  validator rejects runs of spaces. (v0-02)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L10 Vosk silently drops grammar words the model does not know (log: `Ignoring word missing in vocabulary`); the
  phrase then decodes as `[unk] …` and never fires. `Model.vosk_model_find_word(word)` returns -1 for an unknown word.
  (v0-03)
- L12 Cooldown is wall-clock, but WAV fixtures are fed faster than real time: pin cooldown semantics with events
  ("B fires", "A twice → one ignored(cooldown)"), never with a claimed real-time gap. (v0-03 auditor)
- L13 Fail-before runs in a worktree WITHOUT the gitignored Vosk model: a model test there dies in the `model` fixture
  ("Failed to create a model"), which is NOT proof the test catches the bug. Fixed by v0-03b (model resolved from the
  main repo) + `failBefore.loadErrorPatterns`. (v0-03 auditor)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L17 Win32 single instance: a second `CreateMutexW` returns a valid handle with GetLastError 183; with
  `bInitialOwner=False`, `ReleaseMutex` fails (288), so `CloseHandle` is the release. (v0-04)
- L18 A listener join that times out is a STATE: keep the unjoined run registered and refuse a new start, or the next
  start doubles the hotkey. A toggle test that waits for zero threads before each start cannot catch a missing join;
  pin it with a run that refuses to stop. (v0-04 auditors)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)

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