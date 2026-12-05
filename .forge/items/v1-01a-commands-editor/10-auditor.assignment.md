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

ITEM: v1-01a commands editor — in the window: add, edit and delete voice commands (phrase, hotkey, confidence, cooldown) with live validation incl. the model vocabulary; Save writes settings.json atomically and restarts the listener
TIER: 2
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1a + Design intake I4 (general app: "add other phrases and hotkeys") + I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
Commands can be changed only by editing `%APPDATA%\VoiceCommands\settings.json` by hand and restarting the app. The
window (v0-05) shows them read-only. The user wants to manage commands in the window.

DESIGN (binding; lessons L16–L28 apply, especially L18, L19, L22–L24):
- Window layout: a `CTkTabview` with two tabs — "Status" (everything v0-05 shows, unchanged) and "Commands".
- Commands tab: one row per command (phrase → hotkey, confidence, cooldown) with Edit and Delete buttons, and an
  "Add command" button. Edit/Add opens an inline form (in the tab, not a new top-level window): phrase entry, hotkey
  entry, confidence slider 0.50–1.00 (step 0.01, value shown), cooldown entry (seconds). Buttons: Save, Cancel.
  Delete asks for a confirm inside the tab (no OS dialog). The list may not become empty: Delete on the last command
  is disabled with a short reason.
- Validation is LIVE (on every change) and reuses `settings.py`'s rules — expose ONE public function in settings.py,
  e.g. `validate_command(command, others) -> list[str]`, built from the existing `_phrase_problem`,
  `_hotkey_problem`, `_confidence_problem`, `_cooldown_problem` and the duplicate rule; `load()` keeps using the same
  rules (no behaviour change for load). Each problem shows under its field; Save is disabled while any problem exists.
- Vocabulary check in the editor: the SAME rule as `Listener._known_commands` — move the word check into one public
  function (e.g. `listener.unknown_words(model, phrase) -> list[str]`) used by both; Listener behaviour unchanged.
  The editor needs a loaded Vosk `Model`: the controller loads it ONCE (lazy, off the main thread or at startup before
  `mainloop`) and shares it with the listener factory and the editor. The main thread must never block > 100 ms on a
  model load (measure and write the number). Unknown words show as a warning under the phrase and disable Save.
- Save: build the new `Settings` (other fields unchanged), `settings.save()` (atomic, v0-02), then ask the controller to
  apply it: if listening → stop the listener (join, L18: a refused/unjoined stop keeps the old run registered and the
  apply reports "could not restart, try again" — never two listeners), start a new one with the saved settings; if
  paused → stay paused, the next start uses the new settings. A save error (disk) shows in the tab and changes nothing.
- Threads: unchanged rules — only the main thread touches Tk (L22); the restart runs in the controller (the dispatcher
  or a worker), never inside a Tk callback that blocks the main thread > 100 ms. Status tab, tray title and controller
  agree after every apply (L19).

SCOPE: `window.py`, `controller.py` (shared model, apply-settings), `settings.py` (public validate function, no rule
change), `listener.py` (public unknown-words function, no behaviour change), tests. `app.py`/`tray.py` only if wiring
needs it.

TESTS (real CustomTkinter on the pytest main thread, root withdrawn; real settings files under tmp_path; real Vosk
model; real Listener on WAV fixtures with an injected sender; L1–L28):
- add a valid second command through the form → Save → settings.json holds 2 commands → the listener restarted with
  both (a WAV of phrase B fires B's hotkey through the injected sender);
- edit: change A's hotkey → after Save a WAV of A fires the NEW hotkey;
- delete: delete B → file and listener have only A; Delete on the last command is disabled;
- validation: each bad field (phrase rules, bad hotkey, duplicate phrase, unknown word) shows its message and Save is
  disabled; fixing it enables Save;
- restart safety: Save while listening, 10 times in a row fast → never more than ONE live listener thread (count
  threads, L18 pattern: one run that refuses to stop → apply reports the failure, still one listener);
- paused: Save while paused → still paused, settings saved, next toggle-on uses them;
- thread rule: no Tk call off the main thread during apply (the v0-05 guard pattern + grep of `root.` call sites, L22);
- `load()` behaviour unchanged: the v0-02 settings tests pass unchanged;
- REGRESSION: the add-second-command test (pre-fix window has no editor).

MANUAL CHECK (builder): `py -3 app.py --paused --show` is NOT allowed while the user's tray app runs (it holds the
lock — a second start exits "already running"). Use the real `StatusWindow` in a test-like script with a tmp settings
path and listening OFF; take a screenshot of the Commands tab with the form open to the TEMP folder (not the repo).
Never show OS dialogs (L27).

OUT OF SCOPE: mic picker (v1-01b), hotkey recording by pressing keys, actions other than hotkeys, .exe, recognition
changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (CTkTabview, CTkSlider, CTkEntry trace/bind); test-only helpers live under `tests/` (L15); never open the
real mic, send real keys, show OS dialogs, touch the real APPDATA settings, or start app.py with listening ON.

## Builder diff (34e568f6def94da8ad618e37a9c402cf6dcf5c08..5c2c50b7c2f53199a6220b3bc036ea90758009ae)

```
diff --git a/controller.py b/controller.py
index 4a3170f..4c60591 100644
--- a/controller.py
+++ b/controller.py
@@ -18,7 +18,9 @@ An events queue is shared by every run (the Listener is handed the same queue
 each start), so turning the listener off and on never re-points a reader.
 
 Lock order: _toggle_lock -> _run_lock (never the other way round). The model has
-its own _model_lock, which no code takes while holding another lock.
+its own _model_lock, which no code takes while holding another lock; a start may
+hold _toggle_lock while it WAITS for a `vcv-model` load to finish (a join, not a
+lock), and the model thread itself takes nothing else.
 """
 
 import collections
@@ -322,16 +324,24 @@ class AppController:
     def _start_model_load(self, model_path):
         """Start the ONE `vcv-model` load for `model_path`; returns at once.
 
-        A caller must never WAIT for a load that is already running: the load
-        holds _model_lock for its whole 0.5 s, and the window calls this on the
-        Tk thread (measured: holding the lock there blocked it for 521 ms).
+        The window calls this on the Tk thread, so it must never wait for a load
+        that is already running (measured before the fix: 421-517 ms blocked on
+        the caller's thread behind a start's load, then a second Model built).
+        """
+        return self._request_model(model_path)
+
+    def _request_model(self, model_path):
+        """The ONE load registration: the `vcv-model` thread, or None if loaded.
+
+        Every path that needs the model asks here, so a load a listener start
+        began is visible to the editor and the Model is never built twice.
         """
-        if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
-            return self._model_thread
-        thread = self._model_thread
-        if thread is not None and thread.is_alive():
-            return thread
         with self._model_lock:
+            if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
+                return None
+            thread = self._model_thread
+            if thread is not None and thread.is_alive():
+                return thread
             self._model_path = model_path
             self._model = None
             self._model_error = None
@@ -344,33 +354,34 @@ class AppController:
             return thread
 
     def _load_model_in_background(self, model_path):
+        """On `vcv-model`: the real load; the outcome is state, never an exception."""
         try:
-            self._load_model(model_path)
-        except RuntimeError:
-            pass                       # kept in _model_error; the editor shows it
+            model = Model(model_path)
+        except Exception as exc:            # noqa: BLE001 - shown, not raised
+            with self._model_lock:
+                self._model = None
+                self._model_error = str(exc)
+                self._model_loaded = False   # a later request retries it
+            return
+        with self._model_lock:
+            self._model = model
+            self._model_error = None
+            self._model_loaded = True
 
     def _load_model(self, model_path):
-        """The ONE Model for `model_path`, loaded on first use; raises on failure.
+        """The shared Model for `model_path`, waited for; raises when it failed.
 
-        One lock, one load: a second caller (a start while the editor's load is
-        still running) waits for it and gets the same object, never a copy.
+        Only a caller that may block uses this (a listener start on `vcv-start` /
+        `vcv-apply`, never the Tk thread): it joins the ONE `vcv-model` thread, so
+        the object a start hands the listener is the one the editor checks.
         """
+        thread = self._request_model(model_path)
+        if thread is not None and thread is not threading.current_thread():
+            thread.join()
         with self._model_lock:
-            if self._model_loaded and self._model_path in (model_path, _ANY_MODEL):
-                if self._model is None:
-                    raise RuntimeError(self._model_error)
+            if self._model is not None:
                 return self._model
-            self._model_path = model_path
-            self._model = None
-            self._model_error = None
-            try:
-                self._model = Model(model_path)
-            except Exception as exc:            # noqa: BLE001 - shown, not raised
-                self._model_error = str(exc)
-                raise RuntimeError(f"{model_path}: {exc}") from None
-            finally:
-                self._model_loaded = True
-            return self._model
+            raise RuntimeError(f"{model_path}: {self._model_error}")
 
     def apply_settings(self, new_settings):
         """Save the editor's settings and restart the listener with them.
@@ -390,16 +401,21 @@ class AppController:
                 return False, f"could not save the settings: {exc}"
             with self._run_lock:
                 listening = self.listening
+                # A stop that missed its budget (v0-04) left the run registered
+                # while `listening` went False: a retry must stop it too, or it
+                # keeps pressing the OLD hotkeys while the apply says success.
+                stale = (not listening and self._listener_thread is not None
+                         and self._listener_thread.is_alive())
                 self.settings = new_settings
                 self.settings_errors = []
                 # The file changed, so the window's list follows it right away
                 # (gate: the Status tab agrees with the file after every apply).
                 self.commands = _command_rows(new_settings.commands)
             failed = False
-            if listening:
+            if listening or stale:
                 if not self._stop_locked():
                     failed = True
-                elif not self._start_locked(new_settings):
+                elif listening and not self._start_locked(new_settings):
                     failed = True
         self._notify()
         return (False, RESTART_MESSAGE) if failed else (True, None)
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
index 87cdd53..8d71bc8 100644
--- a/tests/app_helpers.py
+++ b/tests/app_helpers.py
@@ -12,6 +12,7 @@ Vosk model (injected, so no per-toggle load) and a recording key sender. The
 audio is a plain bytes iterator, so no microphone is opened.
 """
 
+import gc
 import importlib
 import threading
 import time
@@ -75,11 +76,19 @@ def discard_window(window, root):
 
     StatusWindow.close() is the production path (it destroys its own root); the
     shared root must outlive the test, so its children and pending jobs go only.
+    The Tk objects those children own (a CTkFont per label/button) are finalized
+    HERE, on the main thread: `tkinter.font.Font.__del__` makes a Tcl call
+    (font.py:121) on whichever thread collects the cycle, and a worker doing that
+    blocked for seconds in the real suite (measured: vcv-apply -> settings.save).
     """
     window._closed = True
     window._running = False
-    for child in list(root.winfo_children()):
-        child.destroy()
+    while True:
+        children = root.winfo_children()
+        if not children:
+            break
+        children.pop().destroy()           # no loop variable keeps the last one
+    gc.collect()
     for job in root.tk.splitlist(root.tk.call("after", "info")):
         try:
             root.after_cancel(job)
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 51281b3..74ff159 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -15,6 +15,8 @@ window.APPLY_THREAD while `drain()` paints the result on the main thread (L22).
 """
 
 import json
+import threading
+import time
 
 import pytest
 
@@ -381,6 +383,16 @@ def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, mo
         assert window.apply_message == restart_message
         assert window.editor_notice_label.cget("text") == restart_message
         assert window.form_open is True                    # nothing was lost
+
+        # A retry must stop that same run: `listening` is already False, so
+        # reporting success here would leave the OLD hotkey firing (gate 2).
+        assert editor_helpers.save_form(window, controller, timeout=30.0) == \
+            restart_message
+        assert len(app_helpers.listener_threads()) == 1
+
+        # Cancel clears the failed apply's notice instead of leaving it stale.
+        window.form_cancel_clicked()
+        assert window.editor_notice_label.cget("text") == ""
     finally:
         app_helpers.release_stuck(controller)
         controller.exit()
@@ -474,6 +486,222 @@ def test_the_apply_never_touches_tk_from_the_worker_thread(tmp_path, model, wind
 
 # ---- lazy loading (gate 1) ------------------------------------------------
 
+class SlowModel:
+    """The REAL Vosk model behind a delay, so a load stays in flight on purpose.
+
+    controller.py builds its model with `Model(model_path)`; this wrapper records
+    every construction and returns the session's real Model, so a test can
+    measure "ONE model built" without holding a second 121 MB copy.
+    """
+
+    def __init__(self, model, delay=0.5):
+        self.model = model
+        self.delay = delay
+        self.calls = []
+        self.started = threading.Event()
+
+    def __call__(self, model_path):
+        self.calls.append(model_path)
+        self.started.set()
+        time.sleep(self.delay)
+        return self.model
+
+
+def plain_controller(controller_module, path, model):
+    """A real controller that LOADS its model (no injected one) but no real mic."""
+    sender = app_helpers.Sender()
+
+    def factory(config, events, stop_event):
+        return app_helpers.tray_module("listener").Listener(
+            events=events, stop_event=stop_event, send_key=sender,
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands)
+
+    return controller_module.AppController(settings_path=path,
+                                           listener_factory=factory)
+
+
+def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model,
+                                                                windows, monkeypatch):
+    """The Tk thread never blocks on a load that a start already began (gate 2).
+
+    A listener start loads the model on `vcv-model`; opening the Commands tab
+    while that load runs must return at once (design cap: 100 ms) and must share
+    that ONE load. Measured before the fix: 421-517 ms blocked on the caller
+    thread and `Model(...)` constructed twice.
+    """
+    controller_module = app_helpers.tray_module("controller")
+    slow = SlowModel(model)
+    monkeypatch.setattr(controller_module, "Model", slow)
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = plain_controller(controller_module, path, model)
+    window = windows(controller)
+    try:
+        starter = threading.Thread(target=controller.start_listener,
+                                   name="vcv-start", daemon=True)
+        starter.start()
+        assert slow.started.wait(10.0), "the start never began its model load"
+
+        began = time.perf_counter()          # high resolution on Windows
+        controller.ensure_editor_ready()      # what the Commands tab calls (window.py)
+        elapsed = time.perf_counter() - began
+
+        assert elapsed < 0.1, f"the Tk thread waited {elapsed * 1000:.0f} ms " \
+                              "for a model load that was already running"
+        assert len(slow.calls) == 1, slow.calls      # never a second Model
+        editor_helpers.open_commands(window)         # the real user path
+        assert len(slow.calls) == 1, slow.calls
+        starter.join(10.0)
+        assert controller.model is model             # the editor's model
+        assert app_helpers.wait_until(lambda: controller.listening, timeout=10.0)
+        # the editor validates against the model the listener runs with
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        assert window.form_save_button.cget("state") == "normal"
+        assert window.phrase_problem_label.cget("text") == ""
+    finally:
+        controller.exit()
+
+
+def test_the_model_poll_adds_no_second_timer(tmp_path, model, windows,
+                                             monkeypatch):
+    """One `after` chain only, and none at all while no load can ever finish.
+
+    A broken settings file starts no model load (gate 1), so re-selecting the tab
+    used to add another 200 ms chain every time; a running load must keep exactly
+    ONE pending job, the one that replaced the previous.
+    """
+    controller_module = app_helpers.tray_module("controller")
+    broken = tmp_path / "broken.json"
+    broken.write_text("{not json", encoding="utf-8")
+    controller = plain_controller(controller_module, broken, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        assert window._poll_job is None          # no load was started, none polls
+        window.show_commands_tab()
+        assert window._poll_job is None
+        assert controller.model is None and controller.model_error is None
+    finally:
+        controller.exit()
+
+    slow = SlowModel(model)
+    monkeypatch.setattr(controller_module, "Model", slow)
+    path = write_settings(tmp_path / "ok.json", ONE_COMMAND)
+    controller = plain_controller(controller_module, path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        first = window._poll_job
+        assert first is not None                 # the load is in flight
+        window.show_commands_tab()
+        assert window._poll_job is not None and window._poll_job != first
+        pending = window.root.tk.splitlist(window.root.tk.call("after", "info"))
+        assert first not in pending              # the old chain was cancelled
+        assert slow.started.wait(10.0)
+        assert app_helpers.wait_until(
+            lambda: controller.model is not None or controller.model_error, timeout=10.0)
+        window.check_model()
+        assert window._poll_job is None          # the load is over, nothing polls
+    finally:
+        controller.exit()
+
+
+class FlakyModel:
+    """A load that fails once, then hands back the session's real Model."""
+
+    def __init__(self, model):
+        self.model = model
+        self.calls = 0
+
+    def __call__(self, model_path):
+        self.calls += 1
+        if self.calls == 1:
+            raise RuntimeError("model folder is not there yet")
+        return self.model
+
+
+def test_a_failed_model_load_is_retried_without_a_restart(tmp_path, model, windows,
+                                                         monkeypatch):
+    """A load failure is not cached forever: the next tab select retries it.
+
+    The listener's own fallback can succeed later (a model folder that appeared),
+    and the editor must then check the vocabulary with the SAME model instead of
+    showing "could not be loaded" until the app restarts (gate 2 minor).
+    """
+    controller_module = app_helpers.tray_module("controller")
+    flaky = FlakyModel(model)
+    monkeypatch.setattr(controller_module, "Model", flaky)
+    path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = plain_controller(controller_module, path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        assert editor_helpers.wait_for_model(controller)
+        window.check_model()
+        assert controller.model is None and controller.model_error
+        editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
+        assert "the model could not be loaded" in \
+            window.phrase_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+
+        window.show_commands_tab()               # a later selection retries
+        assert app_helpers.wait_until(
+            lambda: controller.model is not None, timeout=10.0)
+        assert controller.model_error is None
+        assert flaky.calls == 2
+        window.check_model()                     # the painter the timer would run
+        assert window.phrase_problem_label.cget("text") == ""
+        assert window.form_save_button.cget("state") == "normal"
+    finally:
+        controller.exit()
+
+
+def test_a_repaint_finalizes_tk_fonts_on_the_main_thread(tmp_path, model, windows,
+                                                        monkeypatch):
+    """Destroyed labels' fonts must die on the Tk thread, never on a worker.
+
+    Every CTkLabel owns a CTkFont, and `tkinter.font.Font.__del__` calls Tcl
+    (font.py:121) on whichever thread collects the cycle. Measured in this suite:
+    `vcv-apply` inside `settings.save()` was stuck in that call for seconds while
+    the listener starved, so a repaint collects its own Tk garbage at the destroy
+    site (`_clear`). This fails if `_clear` leaves the fonts to the next
+    collection: the probe thread below would be the one deleting them (L22).
+    """
+    import gc
+    import tkinter.font
+
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    try:
+        gc.collect()                   # a clean heap: only this test's fonts
+        labels = [window._label(window.recent_frame, f"row {index}")
+                  for index in range(5)]
+        window._place(labels)
+        del labels                     # the only reference to the new widgets
+
+        finalized = []
+        real_del = tkinter.font.Font.__del__
+
+        def record(self):
+            finalized.append(threading.current_thread().name)
+            try:
+                real_del(self)
+            except Exception:          # noqa: BLE001 - a destroyed interpreter
+                pass
+
+        monkeypatch.setattr(tkinter.font.Font, "__del__", record)
+        window._clear(window.recent_frame)
+        assert finalized, "the destroyed labels' fonts were never finalized"
+        assert set(finalized) == {"MainThread"}, finalized
+
+        probe = threading.Thread(target=gc.collect, name="vcv-gc-probe")
+        probe.start()
+        probe.join(10.0)
+        assert "vcv-gc-probe" not in finalized, finalized
+    finally:
+        controller.exit()
+
+
 def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path, model,
                                                                      windows):
     """Only the first Commands selection loads settings.json (and the model)."""
diff --git a/window.py b/window.py
index a84ac3d..62b0a0d 100644
--- a/window.py
+++ b/window.py
@@ -50,6 +50,7 @@ Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
     gives the 0.01 step the design asks for.
 """
 
+import gc
 import math
 import queue
 import threading
@@ -215,6 +216,9 @@ class StatusWindow:
         self._poll_job = None
         self.root.quit()
         self.root.destroy()
+        # The destroyed widgets' Tk objects (a font cycle each) die here, on
+        # the thread that owns Tk, never on a worker's next collection (L22).
+        gc.collect()
 
     # ---- the widgets -------------------------------------------------------
     def _build(self):
@@ -413,12 +417,13 @@ class StatusWindow:
     def _render_editor(self, state):
         """One row per command (phrase, hotkey, confidence, cooldown) + buttons."""
         self._assert_main_thread()
-        key = (state["commands"], state["errors"], self.pending_delete)
+        key = (state["commands"], state["errors"], self.apply_message,
+               self.pending_delete)
         if key == self._editor_key:
             return
         self._editor_key = key
-        self._clear(self.editor_list)
-        self.editor_rows = []
+        self.editor_rows = []                  # drop the old widgets FIRST
+        self._clear(self.editor_list)          # so their fonts die in _clear
         commands = state["commands"]
         broken = bool(state["errors"])
         last_one = len(commands) <= 1
@@ -666,15 +671,29 @@ class StatusWindow:
         self._dirty = True
 
     def check_model(self):
-        """Re-check the model load on a timer; an idle drain stays free."""
+        """Re-check the model load on a timer; an idle drain stays free.
+
+        ONE chain: a call cancels the job it replaces, so re-selecting the tab
+        cannot stack timers. A chain is armed only while a load can still finish:
+        a broken settings file starts none (gate 1), and a failed load is retried
+        by the next tab selection (`ensure_editor_ready`).
+        """
         self._assert_main_thread()
-        self._poll_job = None
+        if self._poll_job is not None:
+            try:
+                self.root.after_cancel(self._poll_job)
+            except Exception:              # noqa: BLE001 - the job already ran
+                pass
+            self._poll_job = None
         if self._closed or self.tabs is None:
             return
         if self.form_open:
             self._update_form()
-        if (self.tabs.get() == COMMANDS_TAB and self.controller.model is None
-                and self.controller.model_error is None):
+        if self.tabs.get() != COMMANDS_TAB:
+            return
+        if self.controller.editor_state()["errors"]:
+            return                         # no model load will ever start
+        if self.controller.model is None and self.controller.model_error is None:
             self._poll_job = self.root.after(MODEL_POLL_MS, self.check_model)
 
     # ---- painting (only what changed) -------------------------------------
@@ -712,8 +731,8 @@ class StatusWindow:
         if self._rendered.get("commands") == commands:
             return
         self._rendered["commands"] = commands
+        self.command_labels = []               # drop the old widgets FIRST
         self._clear(self.commands_frame)
-        self.command_labels = []
         if not commands:
             self.command_labels.append(self._label(self.commands_frame, NO_COMMANDS,
                                                    MUTED))
@@ -729,8 +748,8 @@ class StatusWindow:
         if self._rendered.get("history") == history:
             return
         self._rendered["history"] = history
+        self.recent_labels = []                # drop the old widgets FIRST
         self._clear(self.recent_frame)
-        self.recent_labels = []
         for entry in list(history)[-HISTORY_ROWS:][::-1]:   # newest first
             confidence = entry["confidence"]
             shown = "\u2014" if confidence is None else f"{confidence:.2f}"
@@ -765,8 +784,21 @@ class StatusWindow:
 
     @staticmethod
     def _clear(frame):
-        for child in frame.winfo_children():
-            child.destroy()
+        """Destroy a frame's children and finalize their Tk objects HERE (L22).
+
+        Every CTkLabel/button owns a CTkFont whose cycle is freed only by the
+        cyclic collector, and `tkinter.font.Font.__del__` calls "font delete" on
+        whatever thread collects it (font.py:121). A worker's next allocation can
+        be that thread (measured: an apply's settings.save() blocked in that call
+        and starved the listener), so the window collects its own Tk garbage
+        while it still is the main thread.
+        """
+        while True:
+            children = frame.winfo_children()
+            if not children:
+                break
+            children.pop().destroy()       # no loop variable keeps the last one
+        gc.collect()
 
     @staticmethod
     def _place(labels):
```

## Gate 1 decision (Architect)

APPROVE — corrections 1–3 change how the settings and the model load; the item scope stays the same.

1. Load the settings and the model lazily. Do not load or create `settings.json` while the controller is built.
   - Add `ensure_editor_ready()`. It runs `settings.load` and then gets the model on a `vcv-model` worker thread.
   - The window calls it the first time the user selects the Commands tab.
   - `_start_listener` gets its model from the same once-only loader, which a lock guards. The listener and the editor then share one `Model`.
   - `tests/test_app.py:71-79` stays unchanged and must pass.
   - Measure how long the main thread blocks, and write the number in the result.
2. When `load()` reports errors, show those errors in the Commands tab. Disable Add, Edit, Delete and Save, and show this reason: "fix settings.json by hand, then restart." Never save over a file that loaded with errors. Add a test that shows the broken file's bytes do not change.
3. Answer to the question: choose option (a). Keep Save disabled and show "the model could not be loaded: <reason>". The vocabulary check is a binding part of the design, and an unchecked phrase would be dropped without a message.
4. Run `apply_settings` exactly as planned:
   - Save, then stop with `_stop_locked`, then start with `_start_locked`, in ONE acquisition of `_toggle_lock`, on a `vcv-apply` thread.
   - If the save fails, return and change nothing.
   - If the stop is refused, report "could not restart, try again" and do not start a second listener.
   - Refuse the apply when `_closed` is set.
   - Disable Save while an apply runs.
5. After every apply (paused or listening), write the saved commands into `self.commands` under `_run_lock`. The Status tab then agrees with the file (L19).
   - The never-started `NO_COMMANDS` pin (`tests/test_window.py:128-136`) stays green.
   - Add a test: Save while paused, then the Status tab rows show the new commands.
6. The model is keyed by `model_path`. The editor never changes `model_path` or `mic_device`, and it keeps every other field of `Settings` as loaded.
7. Write the four lessons in the result as proposed. The Architect adds them to the ledger.

Recommendation: let the builder start, with corrections 1 and 2 as the most important. Without them, `test_app.py:79` fails and a broken `settings.json` can be lost.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L25 This PC's `_tkinter` intermittently reports an existing `init.tcl`/`tk.tcl` as unreadable ("Can't find a usable
  init.tcl"); plain `tkinter.Tk()` reproduces it. A one-off Tk start failure is environment, not the change. (v0-05)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L28 Start.bat launches `pyw app.py` with `start`; a caller that pipes Start.bat's output waits until the app exits
  (the app inherits the pipe). Start the real app via the Startup VBS or `Start-Process`, never through a pipe. (v0-06)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L30 Validate a dialog command without showing it: PowerShell `[Parser]::ParseFile` + reflection on the overload.
  Never call `MessageBox.Show` in a role run (L27). (v1-00)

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