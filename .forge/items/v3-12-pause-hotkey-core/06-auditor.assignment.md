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

ITEM: v3-12 Global pause/resume hotkey core (Win32 RegisterHotKey + settings + controller)
TIER: 1
KIND: code
risk: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): one global pause/resume keyboard hotkey (blank = off) that toggles Listening ON/OFF from anywhere (including in-game), implemented via Win32 `RegisterHotKey` (official OS API, NO global `WH_KEYBOARD_LL` keyboard hook, anti-cheat safe).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot pause or resume voice listening while in-game without alt-tabbing to the tray or window.

WANTED:
1. New stdlib-only module `global_hotkey.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - `parse_pause_hotkey(text) -> tuple[int, int]`: parses a hotkey string (e.g. `"ctrl+alt+p"`, `"f9"`, `"ctrl+shift+f12"`) into `(modifiers, vk)` for Win32 `RegisterHotKey`:
     - Modifiers: `ctrl` (`MOD_CONTROL=0x0002`), `alt` (`MOD_ALT=0x0001`), `shift` (`MOD_SHIFT=0x0004`), `win` (`MOD_WIN=0x0008`), always OR'd with `MOD_NOREPEAT=0x4000` when registering.
     - Keys: `a`-`z` (`0x41`-`0x5A`), `0`-`9` (`0x30`-`0x39`), `f1`-`f24` (`0x70`-`0x87`), `space` (`0x20`), `tab` (`0x09`), `enter` (`0x0D`), `esc` (`0x1B`), `backspace` (`0x08`), `delete` (`0x2E`), `insert` (`0x2D`), `home` (`0x24`), `end` (`0x23`), `page up` (`0x21`), `page down` (`0x22`), `up`/`down`/`left`/`right` (`0x26`/`0x28`/`0x25`/`0x27`), `pause` (`0x13`), `scroll lock` (`0x91`).
     - Rejects (`ValueError` with a clear message): empty/whitespace-only, unknown token, duplicate modifiers, more than one main key, modifier-only (no main key), or a non-function key with no modifier (e.g. bare `"p"` or `"space"` would break normal typing; F1–F24 and `pause`/`scroll lock` are allowed bare).
   - `GlobalHotkey(hotkey, on_trigger, backend=None)`:
     - Runs a dedicated daemon thread (`vcv-hotkey`) that registers the hotkey on that thread via `user32.RegisterHotKey(None, HOTKEY_ID, mods | MOD_NOREPEAT, vk)`, runs a `GetMessageW` loop waiting for `WM_HOTKEY` (calling `on_trigger()` — catching and swallowing/reporting any exception so the loop never dies), and unregisters via `user32.UnregisterHotKey(None, HOTKEY_ID)` in `finally`.
     - Explicit `argtypes` / `restype` on every `ctypes` Win32 call; cite MSDN URLs for every new Win32 API (`RegisterHotKey`, `UnregisterHotKey`, `GetMessageW`, `PostThreadMessageW`, `PeekMessageW`).
     - `start()` waits (bounded timeout, e.g. 2 s) for the thread's registration result and returns `(ok: bool, error: str | None)` — when `RegisterHotKey` returns 0 (e.g. hotkey already in use by another app), returns `(False, "could not register pause hotkey ...")` cleanly without crashing.
     - `stop()` posts `WM_QUIT` (`PostThreadMessageW`) to the thread and joins it (idempotent; safe to call twice or when never started).
     - Injectable `backend` (allow-list fake in tests) so tests NEVER call real `RegisterHotKey` on the user's desktop (F117/L42).
2. `settings.py`:
   - Add `DEFAULT_PAUSE_HOTKEY = ""` and `pause_hotkey: str = DEFAULT_PAUSE_HOTKEY` to `Settings`.
   - Add reusable `validate_pause_hotkey(value) -> str | None` (`""` is valid = off; non-empty validates via `global_hotkey.parse_pause_hotkey`).
   - Load: absent `pause_hotkey` loads as `""` (backward compatible); invalid `pause_hotkey` appends an error and falls back to `""`.
   - Save: `_as_dict(settings)` includes `"pause_hotkey": settings.pause_hotkey` (update any exact saved-JSON test pins if needed).
3. `controller.py`:
   - `AppController.__init__` accepts optional `hotkey_factory=None` (defaults to `global_hotkey.GlobalHotkey`; tests may inject a fake factory or no-op so existing controller/window tests never register real OS hotkeys!).
   - Manage the active `GlobalHotkey` instance:
     - Start/update it when settings are loaded/applied (on `start_listener`, `ensure_editor_ready`, or `save_settings`).
     - Trigger callback calls `self.toggle()` (thread-safe via existing `_toggle_lock`).
     - Changing ONLY `pause_hotkey` in `save_settings` updates the registered hotkey WITHOUT restarting the Vosk listener (same skip-restart rule as `theme` / `sound_on_trigger`).
     - If registration fails, record a clear warning/error in `self.errors` / `snapshot()["errors"]` and notify subscribers (never raise or break listening).
     - `exit()` stops and unregisters the global hotkey cleanly (before or alongside stopping the listener).
   - Expose `"pause_hotkey"` in `snapshot()` and `editor_state()` (ready for `v3-13-pause-hotkey-ui`).

SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real `settings.py`, real `controller.py`, real `global_hotkey.parse_pause_hotkey`; injected `backend` / `hotkey_factory` — NEVER call real `RegisterHotKey` on the user's desktop!):
- **REGRESSION**: `settings.load` + `AppController` with `pause_hotkey="ctrl+alt+p"` registers the hotkey via the injected factory, firing the trigger toggles listening OFF then ON, and `exit()` unregisters it (fails pre-fix: `settings.load` drops `pause_hotkey`).
- `parse_pause_hotkey`: valid combos (`ctrl+alt+p`, `F9`, `ctrl+shift+f12`, `alt+space`, `pause`), rejects bare letter (`p`), bare `space`, modifier-only (`ctrl+alt`), unknown key (`ctrl+bogus`), duplicate modifier (`ctrl+ctrl+p`), empty/whitespace.
- `GlobalHotkey` lifecycle with allow-list fake backend: `start()` registers with `MOD_NOREPEAT`, `WM_HOTKEY` invokes `on_trigger` (and an exception in `on_trigger` does not kill the loop), `stop()` posts `WM_QUIT` and calls `UnregisterHotKey`, idempotent double `stop()`, failed `RegisterHotKey` returns `(False, error)` cleanly.
- `controller.py`: changing only `pause_hotkey` via `save_settings` swaps the hotkey without restarting the listener; clearing `pause_hotkey` to `""` unregisters without error; registration failure surfaces in `snapshot()["errors"]` without crashing; existing controller/window tests stay green and never call real `RegisterHotKey`.

OUT OF SCOPE: Settings UI (`v3-13`), `window.py`, `tray.py`, recognition logic, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER call real `RegisterHotKey` in tests (use injected backend/factory, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (e87f525fe29b4dc98d60a2bd59b253647b4abfaa..782dbf1c8aba31f8c8e623d9a9cf54806af1131d)

```
diff --git a/controller.py b/controller.py
index 401d078..0dda3dd 100644
--- a/controller.py
+++ b/controller.py
@@ -13,6 +13,8 @@ detached and the listener lives here):
   vcv-model     the ONE Vosk model load (121 MB working set: load it once, share
                 it with every run and the commands editor, never on the Tk thread)
   vcv-apply     the window's worker: a saved settings file is applied (stop/start)
+  vcv-hotkey    the global pause hotkey (global_hotkey.py): RegisterHotKey,
+                a GetMessageW loop, unregister on stop
 
 An events queue is shared by every run (the Listener is handed the same queue
 each start), so turning the listener off and on never re-points a reader.
@@ -29,6 +31,7 @@ import threading
 import time
 
 import autostart
+import global_hotkey
 import settings
 import sounds
 from listener import (Listener, Model, input_device_names, reinitialize_audio,
@@ -82,13 +85,16 @@ class AppController:
     settings / settings_errors: the loaded settings, the commands editor's base.
     Both stay None / [] until ensure_editor_ready() runs or a start loads the
     file: building the controller must not touch settings.json.
+    hotkey_factory: (hotkey, on_trigger) -> GlobalHotkey, so the tests inject
+    a fake and NEVER register a real OS hotkey; None builds the real one.
     autostart_key_path / autostart_value_name: the Run key to read and write.
     The real one by default; the tests pass their own key, so a test never
     touches the real HKCU Run key.
     """
 
     def __init__(self, settings_path=None, listener_factory=None, model=None,
-                 autostart_key_path=None, autostart_value_name=None):
+                 autostart_key_path=None, autostart_value_name=None,
+                 hotkey_factory=None):
         self.settings_path = settings_path
         self._factory = listener_factory
         self.events = queue.Queue()
@@ -159,6 +165,16 @@ class AppController:
         # that play failed on, read and cleared by the window's render. A plain
         # attribute under no lock: the window shows the latest one and moves on.
         self.sound_test_error = None
+        # The global pause/resume hotkey (v3-12): its OWN lock, never taken
+        # while holding _toggle_lock or _run_lock -- stopping the registration
+        # joins the `vcv-hotkey` thread, which reaches this controller through
+        # toggle() and may be waiting for _toggle_lock (gate 1 note 2).
+        self._hotkey_lock = threading.Lock()
+        self._hotkey = None            # the running GlobalHotkey, or None
+        self._hotkey_key = None        # the pause_hotkey it was applied for
+        self._hotkey_error = None      # the active registration error line
+        self._hotkey_factory = (global_hotkey.GlobalHotkey
+                                if hotkey_factory is None else hotkey_factory)
         self._dispatcher = threading.Thread(target=self._dispatch,
                                             name=DISPATCH_THREAD, daemon=True)
         self._dispatcher.start()
@@ -266,6 +282,13 @@ class AppController:
         """
         with self._toggle_lock:
             started = self._start_locked()
+        # Outside _toggle_lock: applying the pause hotkey may join the
+        # `vcv-hotkey` thread, and that thread reaches this very method
+        # through toggle() (gate 1 note 2). Before _notify(), so a refused
+        # registration is part of what the subscribers see.
+        with self._run_lock:
+            config = self.settings
+        self._apply_hotkey(config)
         if not started and not self._closed:
             # A refusal changes the tooltip and no listener event will carry it
             # to the tray, so notify here (after the lock: a subscriber may
@@ -293,6 +316,10 @@ class AppController:
         else:
             errors = []
         self.errors = list(errors)
+        if self._hotkey_error:
+            # A registration problem recorded earlier survives this reset
+            # (gate 1 note 2): _apply_hotkey re-syncs it on every apply.
+            self.errors.append(self._hotkey_error)
         self.warnings = []
         self.last_trigger = None
         self.message = None
@@ -385,11 +412,89 @@ class AppController:
         """Stop the listener and the dispatcher; safe from any thread but their own."""
         current = threading.current_thread()
         self._closed = True
+        # The pause hotkey goes FIRST (gate 1 note 2): its thread may be
+        # inside toggle() -> start_listener(), and a trigger arriving while
+        # the controller is half-closed must find _closed already set.
+        self._stop_hotkey()
         self.stop_listener()
         self._done.set()
         if current is not self._dispatcher:
             self._dispatcher.join(timeout=JOIN_TIMEOUT)
 
+    # ---- the global pause/resume hotkey (v3-12) ---------------------------
+    def _apply_hotkey(self, config):
+        """Register, replace or remove the global pause hotkey for `config`.
+
+        Called ONLY outside _toggle_lock and _run_lock: it stops the old
+        registration and joins its `vcv-hotkey` thread, which may be blocked
+        in toggle() -> start_listener() waiting for _toggle_lock (gate 1
+        note 2). The requested hotkey already registered is a NO-OP, so a
+        trigger that resumes listening never tears down its own thread. A
+        refused registration is recorded in self.errors and never raised:
+        listening continues without the hotkey.
+        """
+        if config is None or self._closed:
+            return
+        wanted = config.pause_hotkey or ""
+        with self._hotkey_lock:
+            if self._closed:
+                return
+            previous = self._hotkey_error
+            current = self._hotkey_key or ""
+            if current == wanted and (wanted == "" or self._hotkey is not None):
+                # Already in the requested state (or already off): nothing to
+                # touch -- the trigger thread may be the caller here.
+                self._sync_hotkey_error(previous)
+                return
+            old = self._hotkey
+            self._hotkey = None
+            self._hotkey_key = wanted
+            self._hotkey_error = None
+            if old is not None:
+                try:
+                    old.stop()          # the join: never under the two locks
+                except Exception:       # noqa: BLE001 - a broken stop is data
+                    pass
+            if wanted:
+                try:
+                    hotkey = self._hotkey_factory(wanted, self.toggle)
+                    ok, detail = hotkey.start()
+                except Exception as exc:        # noqa: BLE001 - never raise
+                    ok, detail = False, str(exc)
+                if ok:
+                    self._hotkey = hotkey
+                else:
+                    self._hotkey_error = (
+                        str(detail) if detail else
+                        f"could not register pause hotkey {wanted!r}")
+            self._sync_hotkey_error(previous)
+
+    def _sync_hotkey_error(self, previous):
+        """Keep EXACTLY the current registration problem in self.errors.
+
+        Called under _hotkey_lock: drop the line recorded last time (a
+        successful retry or a changed hotkey makes it stale), then re-add
+        the active one -- _start_locked() resets self.errors on every start,
+        so this is what brings the line back instead of losing it.
+        """
+        if previous is not None:
+            self.errors = [line for line in self.errors if line != previous]
+        if (self._hotkey_error is not None
+                and self._hotkey_error not in self.errors):
+            self.errors.append(self._hotkey_error)
+
+    def _stop_hotkey(self):
+        """Stop and unregister the pause hotkey; idempotent, never raises."""
+        with self._hotkey_lock:
+            old = self._hotkey
+            self._hotkey = None
+            self._hotkey_key = None
+            self._hotkey_error = None
+        # The join happens OUTSIDE the lock: exit() may run while the hotkey
+        # thread waits for it inside toggle(); _closed stops any re-apply.
+        if old is not None:
+            old.stop()
+
     # ---- the shared model and the commands editor -----------------------
     @property
     def model(self):
@@ -426,10 +531,14 @@ class AppController:
             if self.settings is not None:
                 return
         config, errors = settings.load(self.settings_path)
+        loaded = None
         with self._run_lock:
             if self.settings is None:          # another caller may have won
                 self.settings = config
                 self.settings_errors = list(errors)
+                loaded = config
+        # Outside _run_lock (the hotkey swap takes its own lock; gate 1 site).
+        self._apply_hotkey(loaded)
 
     @property
     def settings_file(self):
@@ -453,12 +562,16 @@ class AppController:
         errors and starts no model: the editor must not save over it.
         """
         with self._run_lock:
+            loaded = None
             if self.settings is None:
                 config, errors = settings.load(self.settings_path)
                 self.settings = config
                 self.settings_errors = list(errors)
+                loaded = config
             model_path = self.settings.model_path
             failed = bool(self.settings_errors)
+        # Outside _run_lock, only for THIS load's first read (gate 1 site).
+        self._apply_hotkey(loaded)
         if not failed:
             self._start_model_load(model_path)
 
@@ -483,11 +596,13 @@ class AppController:
             return {"commands": (), "errors": errors, "version": None,
                     "mic_device": None, "model_path": None,
                     "theme": settings.DEFAULT_THEME,
-                    "sound_on_trigger": settings.DEFAULT_SOUND_ON_TRIGGER}
+                    "sound_on_trigger": settings.DEFAULT_SOUND_ON_TRIGGER,
+                    "pause_hotkey": settings.DEFAULT_PAUSE_HOTKEY}
         return {"commands": tuple(config.commands), "errors": errors,
                 "version": config.version, "mic_device": config.mic_device,
                 "model_path": config.model_path, "theme": config.theme,
-                "sound_on_trigger": config.sound_on_trigger}
+                "sound_on_trigger": config.sound_on_trigger,
+                "pause_hotkey": config.pause_hotkey}
 
     def _start_model_load(self, model_path):
         """Start the ONE `vcv-model` load for `model_path`; returns at once.
@@ -618,6 +733,9 @@ class AppController:
                 # settings must start a run, not claim what does not listen.
                 if not self._start_locked(new_settings):
                     failed = True
+        # Outside _toggle_lock (it may join the hotkey thread), before
+        # _notify() so subscribers see the registration result (gate 1 site).
+        self._apply_hotkey(new_settings)
         self._notify()
         return (False, RESTART_MESSAGE) if failed else (True, None)
 
@@ -821,7 +939,13 @@ class AppController:
                     "autostart_available": self.autostart_available,
                     "autostart_reason": self.autostart_reason,
                     "autostart_problem": self.autostart_problem,
-                    "autostart_message": self.autostart_message}
+                    "autostart_message": self.autostart_message,
+                    # The REGISTERED hotkey (runtime state), not the saved
+                    # one: "" while it is off or a registration was refused
+                    # (the error line says so). editor_state() carries the
+                    # saved value for the v3-13 settings UI.
+                    "pause_hotkey": (self._hotkey.hotkey
+                                     if self._hotkey is not None else "")}
 
     def _notify(self):
         for callback in list(self._subscribers):
diff --git a/global_hotkey.py b/global_hotkey.py
new file mode 100644
index 0000000..22f5ae7
--- /dev/null
+++ b/global_hotkey.py
@@ -0,0 +1,317 @@
+"""
+One global pause/resume hotkey (v3-12, user spec I46): Win32 RegisterHotKey.
+
+`parse_pause_hotkey("ctrl+alt+p")` turns the settings string into the
+(modifiers, vk) pair `RegisterHotKey` needs. `GlobalHotkey` registers it on a
+dedicated daemon thread (`vcv-hotkey`), runs a GetMessageW loop that calls the
+trigger callback on every WM_HOTKEY, and unregisters in `finally`. RegisterHotKey
+is the OFFICIAL OS hotkey API: NO WH_KEYBOARD_LL keyboard hook is installed, so
+the app stays anti-cheat safe (the locked I46 spec). The `keyboard` package is
+never used here -- it installs an LL hook internally.
+
+Every Win32 call below is configured explicitly (argtypes + restype), the way
+foreground_app.py does it (ctypes otherwise defaults restype to c_int and
+truncates 64-bit values). MSDN for each API used here:
+  RegisterHotKey        https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-registershotkey
+  UnregisterHotKey      https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-unregistershotkey
+  GetMessageW           https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getmessagew
+  PostThreadMessageW    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-postthreadmessagew
+  PeekMessageW          https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-peekmessagew
+  GetCurrentThreadId    https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getcurrentthreadid
+The WM_HOTKEY message and the MOD_* values (including MOD_NOREPEAT) are
+documented with RegisterHotKey:
+  https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-hotkey
+
+`backend` is the ONE seam the tests use: an allow-list object with the same
+five methods, so a test NEVER reaches the real RegisterHotKey on the user's
+desktop (lessons F117/L42; tests/conftest.py guards it). Stdlib only:
+`ctypes` + `threading`.
+"""
+
+import ctypes
+import threading
+from ctypes import wintypes
+
+# RegisterHotKey modifiers (MSDN, link above) and the message loop's ids.
+MOD_ALT = 0x0001
+MOD_CONTROL = 0x0002
+MOD_SHIFT = 0x0004
+MOD_WIN = 0x0008
+MOD_NOREPEAT = 0x4000       # never re-fire while the key is held (Win7+)
+WM_HOTKEY = 0x0312          # https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-hotkey
+WM_QUIT = 0x0012            # ends GetMessageW (returns 0)
+PM_NOREMOVE = 0x0000        # PeekMessageW flag: only create the queue
+# Our RegisterHotKey id: the docs allow 0x0000-0xBFFF for an application.
+HOTKEY_ID = 0x5601
+HOTKEY_THREAD = "vcv-hotkey"    # the dedicated registration/message thread
+START_TIMEOUT = 2.0         # start()'s bounded wait for the registration result
+JOIN_TIMEOUT = 2.0          # stop()'s join budget for that thread
+
+_USER32 = ctypes.windll.user32
+_KERNEL32 = ctypes.windll.kernel32
+
+
+def _configure():
+    """Set argtypes/restype on every Win32 function this module calls.
+
+    Runs once at import, before any call: ctypes would otherwise pass our
+    arguments as c_int defaults and read every return as a 32-bit int
+    (https://docs.python.org/3/library/ctypes.html#loading-dynamic-link-libraries).
+    """
+    _USER32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int,
+                                       wintypes.UINT, wintypes.UINT]
+    _USER32.RegisterHotKey.restype = wintypes.BOOL
+    _USER32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
+    _USER32.UnregisterHotKey.restype = wintypes.BOOL
+    _USER32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
+                                    wintypes.HWND, wintypes.UINT,
+                                    wintypes.UINT]
+    _USER32.GetMessageW.restype = ctypes.c_int    # 0 = WM_QUIT, -1 = error
+    _USER32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT,
+                                           wintypes.WPARAM, wintypes.LPARAM]
+    _USER32.PostThreadMessageW.restype = wintypes.BOOL
+    _USER32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG),
+                                     wintypes.HWND, wintypes.UINT,
+                                     wintypes.UINT, wintypes.UINT]
+    _USER32.PeekMessageW.restype = wintypes.BOOL
+    _KERNEL32.GetCurrentThreadId.argtypes = []
+    _KERNEL32.GetCurrentThreadId.restype = wintypes.DWORD
+
+
+_configure()
+
+
+# ---- the one parser: settings string -> (modifiers, vk) ---------------------
+
+# The four modifiers the settings accept, by their settings spelling.
+MODIFIER_NAMES = {"ctrl": MOD_CONTROL, "alt": MOD_ALT,
+                  "shift": MOD_SHIFT, "win": MOD_WIN}
+# Named main keys (the settings spelling -> the Win32 virtual-key code).
+NAMED_KEYS = {
+    "space": 0x20, "tab": 0x09, "enter": 0x0D, "esc": 0x1B,
+    "backspace": 0x08, "delete": 0x2E, "insert": 0x2D, "home": 0x24,
+    "end": 0x23, "page up": 0x21, "page down": 0x22, "up": 0x26,
+    "down": 0x28, "left": 0x25, "right": 0x27, "pause": 0x13,
+    "scroll lock": 0x91,
+}
+# Keys allowed WITHOUT a modifier: F1-F24 (they never type anything) plus
+# pause/scroll lock (the spec's list); every other key needs one.
+BARE_KEYS = frozenset(NAMED_KEYS) & {"pause", "scroll lock"} | {
+    f"f{number}" for number in range(1, 25)}
+
+
+def _key_vk(token):
+    """The virtual-key code for one main-key token, or None if it is not one."""
+    if len(token) == 1 and "a" <= token <= "z":
+        return ord(token.upper())            # 'a'-'z' -> 0x41-0x5A
+    if len(token) == 1 and "0" <= token <= "9":
+        return ord(token)                    # '0'-'9' -> 0x30-0x39
+    if token.startswith("f") and token[1:].isdigit():
+        number = int(token[1:])
+        if 1 <= number <= 24:
+            return 0x70 + number - 1         # F1-F24 -> 0x70-0x87
+    return NAMED_KEYS.get(token)
+
+
+def parse_pause_hotkey(text):
+    """(modifiers, vk) for RegisterHotKey; ValueError with a clear reason.
+
+    Modifiers: ctrl/alt/shift/win (MOD_CONTROL/MOD_ALT/MOD_SHIFT/MOD_WIN);
+    MOD_NOREPEAT is OR'd in at registration, not returned here. Keys: a-z,
+    0-9, f1-f24 and the named keys in NAMED_KEYS ("page up", "scroll lock",
+    ...). Rejects, each with its own message: empty/whitespace-only, a
+    non-string, an unknown token, a duplicate modifier, more than one main
+    key, modifiers with no main key, and a non-function key with no modifier
+    (a bare "p" or "space" would break normal typing; F1-F24, pause and
+    scroll lock are allowed bare).
+    """
+    if not isinstance(text, str):
+        raise ValueError("must be text")
+    raw = text.strip()
+    if not raw:
+        raise ValueError("must not be empty")
+    modifiers = 0
+    seen = set()
+    mains = []
+    for part in raw.split("+"):
+        token = " ".join(part.lower().split())
+        if token in MODIFIER_NAMES:
+            if token in seen:
+                raise ValueError(f"duplicate modifier {token!r} in {text!r}")
+            seen.add(token)
+            modifiers |= MODIFIER_NAMES[token]
+            continue
+        vk = _key_vk(token)
+        if vk is None:
+            raise ValueError(
+                f"unknown token {part.strip()!r} in {text!r} (use ctrl, alt, "
+                "shift, win or a key name)")
+        mains.append((token, vk))
+    if not mains:
+        raise ValueError(f"{text!r} has modifiers but no main key")
+    if len(mains) > 1:
+        raise ValueError(f"only one main key is allowed, not {text!r}")
+    token, vk = mains[0]
+    if not modifiers and token not in BARE_KEYS:
+        raise ValueError(
+            f"key {token!r} needs a modifier (ctrl, alt, shift or win)")
+    return modifiers, vk
+
+
+# ---- the backend seam: the real Win32 calls, or a test's allow-list ---------
+
+class Win32Backend:
+    """The real OS backend: the five calls the hotkey thread makes.
+
+    `prepare()` runs ON the hotkey thread: PeekMessageW(PM_NOREMOVE) forces
+    the thread's message queue into existence (PostThreadMessageW needs it)
+    and GetCurrentThreadId gives stop() the id to post WM_QUIT to.
+    """
+
+    def prepare(self):
+        message = wintypes.MSG()
+        _USER32.PeekMessageW(ctypes.byref(message), None, 0, 0, PM_NOREMOVE)
+        return _KERNEL32.GetCurrentThreadId()
+
+    def register(self, hotkey_id, modifiers, vk):
+        """RegisterHotKey(NULL, id, mods, vk): False means refused/in use."""
+        return bool(_USER32.RegisterHotKey(None, hotkey_id, modifiers, vk))
+
+    def unregister(self, hotkey_id):
+        """UnregisterHotKey(NULL, id): False when it was not registered."""
+        return bool(_USER32.UnregisterHotKey(None, hotkey_id))
+
+    def post_quit(self, thread_id):
+        """PostThreadMessageW(id, WM_QUIT, 0, 0): wakes GetMessageW."""
+        return bool(_USER32.PostThreadMessageW(thread_id, WM_QUIT, 0, 0))
+
+    def next_message(self):
+        """Block until a message: (msg_id, wparam), or None on WM_QUIT/error.
+
+        This thread has no window, so the only messages it ever sees are our
+        WM_HOTKEY and WM_QUIT; anything else is ignored (the loop checks).
+        """
+        message = wintypes.MSG()
+        ok = _USER32.GetMessageW(ctypes.byref(message), None, 0, 0)
+        if ok <= 0:                     # 0 = WM_QUIT, -1 = error: leave
+            return None
+        return message.message, message.wParam
+
+
+# ---- the public hotkey object ----------------------------------------------
+
+class GlobalHotkey:
+    """One pause hotkey, registered on its own thread, toggling on trigger.
+
+    hotkey: the settings string (parsed here, so a bad one raises at once).
+    on_trigger: called on the `vcv-hotkey` thread for every WM_HOTKEY; an
+    exception inside it is stored in `trigger_error` and swallowed, so one
+    bad callback can never kill the loop.
+    backend: the Win32Backend default, or a test's allow-list fake.
+    start() -> (ok, error): bounded wait for the registration result; a
+    refusal (hotkey in use by another program) is (False, message), never a
+    crash. stop() posts WM_QUIT and joins; it is idempotent, safe when never
+    started, and never joins the calling thread itself.
+    """
+
+    def __init__(self, hotkey, on_trigger, backend=None):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+        self._modifiers, self._vk = parse_pause_hotkey(hotkey)
+        self._backend = Win32Backend() if backend is None else backend
+        self._lock = threading.Lock()   # the thread/result handover only
+        self._thread = None
+        self._thread_id = None
+        self._ready = threading.Event() # set once the registration reported
+        self._result = None
+        self.trigger_error = None       # the last exception on_trigger raised
+
+    def start(self, timeout=START_TIMEOUT):
+        """Register on the `vcv-hotkey` thread; (ok, error), bounded wait."""
+        with self._lock:
+            if self._thread is None:
+                self._ready = threading.Event()
+                self._result = None
+                thread = threading.Thread(target=self._run,
+                                          args=(self._ready,),
+                                          name=HOTKEY_THREAD, daemon=True)
+                self._thread = thread
+                thread.start()
+            ready = self._ready
+        ready.wait(timeout)
+        with self._lock:
+            result = self._result
+        if result is None:
+            return (False, f"could not register pause hotkey {self.hotkey!r} "
+                           "(timed out)")
+        return result
+
+    def stop(self, timeout=JOIN_TIMEOUT):
+        """Post WM_QUIT to the hotkey thread and join it; never raises.
+
+        Idempotent: a second stop, or a stop of an instance that never
+        started, does nothing. A stop called BY the hotkey thread itself (a
+        registration swap requested from inside the trigger) posts the quit
+        and skips the self-join, so the thread can never deadlock itself.
+        """
+        with self._lock:
+            thread = self._thread
+            self._thread = None
+        if thread is None:
+            return
+        if thread is threading.current_thread():
+            self._post_quit()
+            return
+        if thread.is_alive():
+            # start() set _ready after prepare(): the queue and the thread id
+            # exist by then, so the WM_QUIT post below cannot be lost.
+            self._ready.wait(START_TIMEOUT)
+            self._post_quit()
+            thread.join(timeout)
+
+    def _post_quit(self):
+        thread_id = self._thread_id
+        if not thread_id:
+            return
+        try:
+            self._backend.post_quit(thread_id)
+        except Exception:               # noqa: BLE001 - only costs the join
+            pass
+
+    def _run(self, ready):
+        """On `vcv-hotkey`: register, pump WM_HOTKEY until WM_QUIT, unregister."""
+        registered = False
+        try:
+            # The queue MUST exist before ready is set: start() returns right
+            # after it, and stop() may post WM_QUIT the moment it does.
+            self._thread_id = self._backend.prepare()
+            registered = bool(self._backend.register(
+                HOTKEY_ID, self._modifiers | MOD_NOREPEAT, self._vk))
+            self._result = ((True, None) if registered else
+                            (False, f"could not register pause hotkey "
+                                    f"{self.hotkey!r} (it may be in use by "
+                                    "another program)"))
+            ready.set()
+            if not registered:
+                return
+            while True:
+                message = self._backend.next_message()
+                if message is None:     # WM_QUIT (or a queue error): leave
+                    break
+                msg_id, wparam = message
+                if msg_id == WM_HOTKEY and wparam == HOTKEY_ID:
+                    try:
+                        self.on_trigger()
+                    except Exception as exc:     # noqa: BLE001 - never die
+                        self.trigger_error = str(exc)
+        except Exception as exc:                 # noqa: BLE001 - report it
+            self._result = (False, f"could not register pause hotkey "
+                                   f"{self.hotkey!r} ({exc})")
+            ready.set()
+        finally:
+            ready.set()
+            if registered:
+                try:
+                    self._backend.unregister(HOTKEY_ID)
+                except Exception:               # noqa: BLE001 - best effort
+                    pass
diff --git a/self_test.py b/self_test.py
index 44ce221..324c148 100644
--- a/self_test.py
+++ b/self_test.py
@@ -61,7 +61,7 @@ def _check_imports():
     import importlib
 
     names = ("listener", "settings", "controller", "tray", "window",
-             "foreground_app",
+             "foreground_app", "global_hotkey",
              "instance_lock", "autostart", "keyboard", "quit_request",
              "version", "icons", "ui_theme", "sounds")
     for name in names:
diff --git a/settings.py b/settings.py
index 9f02846..44812d4 100644
--- a/settings.py
+++ b/settings.py
@@ -25,6 +25,8 @@ import re
 
 import keyboard
 
+import global_hotkey
+
 # Command (one phrase -> one hotkey) and the default command live in
 # listener.py, which recognises them; they are re-exported here, where the
 # settings file is read and written.
@@ -40,6 +42,9 @@ DEFAULT_THEME = "dark"
 # A short click when a command fires (v2-04). Off by default, and an old file
 # without the key means off too.
 DEFAULT_SOUND_ON_TRIGGER = False
+# The one global pause/resume hotkey (v3-12): "" = off, anything else is a
+# global_hotkey.parse_pause_hotkey string (blank in the spec: no hotkey).
+DEFAULT_PAUSE_HOTKEY = ""
 SETTINGS_FOLDER = "VoiceCommands"
 SETTINGS_FILE = "settings.json"
 # lowercase letters, single spaces, apostrophes; anchored by fullmatch below.
@@ -57,6 +62,7 @@ class Settings:
     model_path: str = MODEL_PATH
     theme: str = DEFAULT_THEME
     sound_on_trigger: bool = DEFAULT_SOUND_ON_TRIGGER
+    pause_hotkey: str = DEFAULT_PAUSE_HOTKEY
 
 
 def default_path():
@@ -135,6 +141,25 @@ def _mic_problem(value):
     return "must be a device name, a device index or null"
 
 
+def validate_pause_hotkey(value):
+    """None when `value` is a usable pause hotkey ("" = off), else the reason.
+
+    The one rule the editor, load() and the controller share: an empty string
+    is the "no hotkey" state, and anything else must be a string the REAL
+    global_hotkey.parse_pause_hotkey accepts (it raises ValueError with the
+    reason, which becomes the field-sized problem here).
+    """
+    if not isinstance(value, str):
+        return "must be text"
+    if value == "":
+        return None
+    try:
+        global_hotkey.parse_pause_hotkey(value)
+    except ValueError as exc:
+        return str(exc)
+    return None
+
+
 def _duplicate_problem(phrase, phrases):
     """The one duplicate rule: a phrase belongs to exactly one command."""
     for other in phrases:
@@ -285,7 +310,10 @@ def load(path=None):
                         theme=data.get("theme", DEFAULT_THEME),
                         # an old file without the key loads as false (v2-04)
                         sound_on_trigger=data.get("sound_on_trigger",
-                                                  DEFAULT_SOUND_ON_TRIGGER))
+                                                  DEFAULT_SOUND_ON_TRIGGER),
+                        # an old file without the key loads as off (v3-12)
+                        pause_hotkey=data.get("pause_hotkey",
+                                              DEFAULT_PAUSE_HOTKEY))
     theme_problem = _theme_problem(settings.theme)
     if theme_problem is not None:
         errors.append(f"theme {theme_problem}")
@@ -301,6 +329,10 @@ def load(path=None):
     if not isinstance(settings.model_path, str) or not settings.model_path:
         errors.append("model_path must be a non-empty string, using the default")
         settings.model_path = MODEL_PATH
+    pause_problem = validate_pause_hotkey(settings.pause_hotkey)
+    if pause_problem is not None:
+        errors.append(f"pause_hotkey {pause_problem}, using the default")
+        settings.pause_hotkey = DEFAULT_PAUSE_HOTKEY
     return settings, errors
 
 
@@ -333,5 +365,6 @@ def _as_dict(settings):
         "model_path": settings.model_path,
         "theme": settings.theme,
         "sound_on_trigger": settings.sound_on_trigger,
+        "pause_hotkey": settings.pause_hotkey,
         "commands": [dataclasses.asdict(command) for command in settings.commands],
     }
diff --git a/tests/conftest.py b/tests/conftest.py
index 801b595..7847081 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -47,6 +47,32 @@ def no_real_appdata(monkeypatch):
     monkeypatch.setattr(settings, "default_path", forbidden)
 
 
+@pytest.fixture(autouse=True)
+def no_real_hotkey(monkeypatch):
+    """A test may never reach the real RegisterHotKey (v3-12, F117/L42).
+
+    Every hotkey test injects a fake backend or a hotkey_factory; this is the
+    safety net for the one that forgets: the default Win32 backend refuses to
+    register and the teardown fails the test loudly. The import is guarded so
+    a tree without global_hotkey.py (the fail-before run) still loads.
+    """
+    touched = []
+    try:
+        import global_hotkey
+    except Exception:                      # noqa: BLE001 - nothing to guard yet
+        yield
+        return
+
+    def forbidden(*args, **kwargs):
+        touched.append((args, kwargs))
+        raise AssertionError(
+            "tests must inject a hotkey backend or hotkey_factory")
+
+    monkeypatch.setattr(global_hotkey.Win32Backend, "register", forbidden)
+    yield
+    assert touched == [], f"real RegisterHotKey used: {touched}"
+
+
 TCL_INIT_ATTEMPTS = 5
 TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init
 
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index 2c22b43..b3ec11b 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -18,13 +18,13 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
 PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "widgets.py",
                    "controller.py", "listener.py", "settings.py",
-                   "foreground_app.py",
+                   "foreground_app.py", "global_hotkey.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
                    "version.py", "icons.py", "ui_theme.py", "sounds.py"]
-LOCAL_MODULES = {"app", "autostart", "controller", "foreground_app", "icons",
-                 "instance_lock", "listener", "model_locator", "quit_request",
-                 "self_test", "settings", "sounds", "tray", "ui_theme",
-                 "version", "widgets", "window"}
+LOCAL_MODULES = {"app", "autostart", "controller", "foreground_app", "global_hotkey",
+                 "icons", "instance_lock", "listener", "model_locator",
+                 "quit_request", "self_test", "settings", "sounds", "tray",
+                 "ui_theme", "version", "widgets", "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_pause_hotkey.py b/tests/test_pause_hotkey.py
new file mode 100644
index 0000000..59bfc17
--- /dev/null
+++ b/tests/test_pause_hotkey.py
@@ -0,0 +1,457 @@
+"""The global pause/resume hotkey core (v3-12): parsing, the Win32 thread and
+the controller's lifecycle.
+
+Everything real runs through its seam: `parse_pause_hotkey` is the REAL parser,
+`GlobalHotkey` is driven through an allow-list fake backend and the controllers
+are built with an injected `hotkey_factory`, so the suite NEVER reaches the real
+RegisterHotKey on the user's desktop (lessons F117/L42; the autouse guard in
+tests/conftest.py fails any test that tries).
+
+`global_hotkey` is imported behind a guard: the runner copies this file onto the
+pre-fix commit, where that module does not exist yet, and a module-level import
+there would turn the REGRESSION's assertion failure into an import failure.
+"""
+
+import dataclasses
+import json
+import queue
+import threading
+
+import pytest
+
+import app_helpers
+import listener
+import settings
+
+try:
+    import global_hotkey
+except Exception:                      # noqa: BLE001 - a tree without the module
+    global_hotkey = None
+
+
+def require_hotkey_module():
+    """The new module, or a plain assertion (never an import failure)."""
+    assert global_hotkey is not None, "global_hotkey.py is not built yet"
+    return global_hotkey
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger, start_ok=True):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+        self.start_ok = start_ok
+        self.start_calls = 0
+        self.stop_calls = 0
+        self.registered = False
+
+    def start(self):
+        self.start_calls += 1
+        self.registered = self.start_ok
+        if self.start_ok:
+            return True, None
+        return False, (f"could not register pause hotkey {self.hotkey!r} "
+                       "(it may be in use by another program)")
+
+    def stop(self):
+        self.stop_calls += 1
+        self.registered = False
+
+    def fire(self):
+        """Deliver the trigger exactly as GlobalHotkey's loop would."""
+        self.on_trigger()
+
+
+class FakeBackend:
+    """The allow-list backend for GlobalHotkey: the same five methods,
+    no OS call anywhere (a test never touches the real RegisterHotKey)."""
+
+    def __init__(self, register_ok=True):
+        self.register_ok = register_ok
+        self.register_calls = []
+        self.unregister_calls = []
+        self.quit_calls = []
+        self.prepared = 0
+        self.messages = queue.Queue()
+
+    def prepare(self):
+        self.prepared += 1
+        return 4242                        # the stand-in Win32 thread id
+
+    def register(self, hotkey_id, modifiers, vk):
+        self.register_calls.append((hotkey_id, modifiers, vk))
+        return self.register_ok
+
+    def unregister(self, hotkey_id):
+        self.unregister_calls.append(hotkey_id)
+        return True
+
+    def post_quit(self, thread_id):
+        self.quit_calls.append(thread_id)
+        self.messages.put(None)            # what WM_QUIT means to the loop
+        return True
+
+    def next_message(self):
+        item = self.messages.get()
+        if item is None:
+            return None
+        return item, require_hotkey_module().HOTKEY_ID
+
+    def fire(self):
+        """Queue one WM_HOTKEY the way the OS would deliver it."""
+        self.messages.put(require_hotkey_module().WM_HOTKEY)
+
+
+def build_controller(path, model, start_ok=True):
+    """(controller, made_hotkeys, listener_starts): the real AppController
+    with BOTH seams injected -- no OS hotkey, no microphone, no real key."""
+    controller_module = app_helpers.tray_module("controller")
+    made = []
+    starts = []
+
+    def listener_factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    def hotkey_factory(hotkey, on_trigger):
+        # The REAL contract: the controller may only hand over a hotkey the
+        # real GlobalHotkey would accept (it parses the same way in __init__).
+        require_hotkey_module().parse_pause_hotkey(hotkey)
+        item = FakeHotkey(hotkey, on_trigger, start_ok=start_ok)
+        made.append(item)
+        return item
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=hotkey_factory)
+    controller.use_model(model)
+    return controller, made, starts
+
+
+def hotkey_threads():
+    module = require_hotkey_module()
+    return [thread for thread in threading.enumerate()
+            if thread.name == module.HOTKEY_THREAD and thread.is_alive()]
+
+
+# ---- REGRESSION: the stored hotkey loads, registers, toggles, unregisters --
+
+def test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG(tmp_path, model):
+    """REGRESSION: ITEM12_REG - pause_hotkey loads, registers, toggles both
+    ways and is unregistered by exit().
+
+    Pre-fix `settings.load` drops the unknown `pause_hotkey` key (settings.py
+    builds Settings from a fixed key set), so the first assertion fails there.
+    """
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      pause_hotkey="ctrl+alt+p")
+    config, errors = settings.load(path)
+    assert dataclasses.asdict(config).get("pause_hotkey") == "ctrl+alt+p"
+
+    controller, made, starts = build_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(made) == 1, "the pause hotkey was not registered"
+        assert made[0].hotkey == "ctrl+alt+p"
+        assert made[0].registered is True
+        assert made[0].start_calls == 1
+        assert len(starts) == 1
+        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"
+
+        # Both directions through the REAL trigger callback, before exit():
+        # ON -> OFF, then OFF -> ON (the resume must NOT tear down the
+        # registration: the trigger runs on the very thread that owns it).
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: not controller.listening)
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert made[0].stop_calls == 0, "the resume replaced the hotkey"
+        assert made[0].registered is True
+
+        controller.exit()
+        assert made[0].registered is False, "exit() did not unregister"
+        assert made[0].stop_calls == 1
+        assert controller.snapshot()["pause_hotkey"] == ""
+    finally:
+        controller.exit()
+
+
+# ---- parse_pause_hotkey -----------------------------------------------------
+
+@pytest.mark.parametrize("text, expected", [
+    ("ctrl+alt+p", (0x0003, 0x50)),          # MOD_CONTROL|MOD_ALT, 'P'
+    ("F9", (0x0000, 0x78)),                  # function keys work bare
+    ("ctrl+shift+f12", (0x0006, 0x7B)),
+    ("alt+space", (0x0001, 0x20)),
+    ("pause", (0x0000, 0x13)),               # allowed bare, like F1-F24
+    ("scroll lock", (0x0000, 0x91)),         # allowed bare too
+    ("win+up", (0x0008, 0x26)),
+    ("ctrl+page up", (0x0002, 0x21)),
+    ("CTRL+ALT+P", (0x0003, 0x50)),          # case-insensitive
+])
+def test_parse_pause_hotkey_accepts_the_documented_combos(text, expected):
+    module = require_hotkey_module()
+    assert module.parse_pause_hotkey(text) == expected
+
+
+@pytest.mark.parametrize("text", [
+    "",                                      # off is "", not a hotkey here
+    "   ",                                   # whitespace-only
+    "p",                                     # bare letter breaks typing
+    "space",                                 # bare space breaks typing
+    "ctrl+alt",                              # modifier-only, no main key
+    "ctrl+bogus",                            # unknown token
+    "ctrl+ctrl+p",                           # duplicate modifier
+    "ctrl+p+q",                              # two main keys
+    "ctrl+",                                 # an empty part
+    "7",                                     # bare digit breaks typing too
+    5,                                       # not text
+])
+def test_parse_pause_hotkey_rejects_the_unusable_combos(text):
+    module = require_hotkey_module()
+    with pytest.raises(ValueError):
+        module.parse_pause_hotkey(text)
+
+
+def test_a_bare_letter_message_names_the_modifier_rule():
+    module = require_hotkey_module()
+    with pytest.raises(ValueError, match="needs a modifier"):
+        module.parse_pause_hotkey("p")
+
+
+def test_global_hotkey_parses_its_hotkey_before_any_thread():
+    module = require_hotkey_module()
+    with pytest.raises(ValueError):
+        module.GlobalHotkey("ctrl+bogus", lambda: None, backend=FakeBackend())
+
+
+# ---- GlobalHotkey lifecycle on the allow-list fake backend ------------------
+
+def test_global_hotkey_registers_with_norepeat_and_stops_cleanly():
+    module = require_hotkey_module()
+    backend = FakeBackend()
+    fired = []
+    hotkey = module.GlobalHotkey("ctrl+alt+p", lambda: fired.append(1),
+                                 backend=backend)
+
+    ok, error = hotkey.start()
+    assert (ok, error) == (True, None)
+    assert backend.prepared == 1, "the message queue was never created"
+    assert backend.register_calls == [
+        (module.HOTKEY_ID,
+         module.MOD_CONTROL | module.MOD_ALT | module.MOD_NOREPEAT,
+         0x50)]
+
+    backend.fire()
+    assert app_helpers.wait_until(lambda: fired == [1])
+
+    hotkey.stop()
+    assert backend.quit_calls == [4242]
+    assert backend.unregister_calls == [module.HOTKEY_ID]
+    hotkey.stop()                           # idempotent: nothing twice
+    assert backend.quit_calls == [4242]
+    assert backend.unregister_calls == [module.HOTKEY_ID]
+    assert hotkey_threads() == []
+
+
+def test_a_trigger_that_raises_does_not_kill_the_hotkey_loop():
+    module = require_hotkey_module()
+    backend = FakeBackend()
+    calls = []
+
+    def boom():
+        calls.append(len(calls) + 1)
+        raise RuntimeError("trigger failed")
+
+    hotkey = module.GlobalHotkey("f9", boom, backend=backend)
+    ok, error = hotkey.start()
+    assert (ok, error) == (True, None)
+    try:
+        backend.fire()
+        backend.fire()
+        assert app_helpers.wait_until(lambda: len(calls) == 2)
+        assert "trigger failed" in hotkey.trigger_error
+    finally:
+        hotkey.stop()
+    assert backend.unregister_calls == [module.HOTKEY_ID]
+    assert hotkey_threads() == []
+
+
+def test_a_refused_registration_reports_a_clean_error():
+    module = require_hotkey_module()
+    backend = FakeBackend(register_ok=False)
+    hotkey = module.GlobalHotkey("ctrl+alt+p", lambda: None, backend=backend)
+
+    ok, error = hotkey.start()              # never raises, never hangs
+
+    assert ok is False
+    assert "could not register pause hotkey" in error
+    assert backend.register_calls[0][0] == module.HOTKEY_ID
+    hotkey.stop()
+    assert hotkey_threads() == []
+
+
+# ---- the controller's hotkey lifecycle -------------------------------------
+
+def test_changing_only_pause_hotkey_swaps_the_registration(tmp_path, model):
+    """A pause_hotkey-only apply swaps the hotkey and restarts NOTHING."""
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    controller, made, starts = build_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(starts) == 1
+        assert made == [], "off by default: nothing to register"
+
+        same, errors = settings.load(path)
+        assert errors == []
+        changed = dataclasses.replace(same, pause_hotkey="ctrl+alt+p")
+        ok, message = controller.apply_settings(changed)
+        assert (ok, message) == (True, None)
+        assert len(starts) == 1, "a pause_hotkey-only change restarted the run"
+        assert len(made) == 1
+        assert made[0].hotkey == "ctrl+alt+p"
+        assert made[0].registered is True
+        assert json.loads(path.read_text(encoding="utf-8"))[
+            "pause_hotkey"] == "ctrl+alt+p"
+        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"
+
+        replaced = dataclasses.replace(same, pause_hotkey="f9")
+        ok, message = controller.apply_settings(replaced)
+        assert (ok, message) == (True, None)
+        assert len(starts) == 1, "a hotkey swap restarted the run"
+        assert len(made) == 2
+        assert made[0].registered is False, "the old hotkey stayed registered"
+        assert made[0].stop_calls == 1
+        assert made[1].hotkey == "f9"
+        assert made[1].registered is True
+        assert controller.snapshot()["pause_hotkey"] == "f9"
+    finally:
+        controller.exit()
+    assert made[1].registered is False, "exit() left the hotkey registered"
+    assert made[1].stop_calls == 1
+
+
+def test_clearing_pause_hotkey_unregisters_without_error(tmp_path, model):
+    """"" (off) stops the registration, adds no error and restarts nothing."""
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(made) == 1
+        assert made[0].registered is True
+
+        same, errors = settings.load(path)
+        assert errors == []
+        ok, message = controller.apply_settings(
+            dataclasses.replace(same, pause_hotkey=""))
+        assert (ok, message) == (True, None)
+        assert len(starts) == 1, "clearing the hotkey restarted the run"
+        assert len(made) == 1, "off must not build a new hotkey"
+        assert made[0].registered is False
+        assert made[0].stop_calls == 1
+        assert controller.snapshot()["pause_hotkey"] == ""
+        assert not [line for line in controller.snapshot()["errors"]
+                    if "pause hotkey" in line]
+        assert json.loads(path.read_text(encoding="utf-8"))[
+            "pause_hotkey"] == ""
+    finally:
+        controller.exit()
+
+
+def test_a_refused_registration_is_reported_not_raised(tmp_path, model):
+    """The OS refusing the hotkey is an error line; listening keeps working."""
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model, start_ok=False)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert controller.listening is True, "listening must survive it"
+        assert controller.snapshot()["pause_hotkey"] == ""
+        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+        errors = controller.snapshot()["errors"]
+        assert sum("could not register pause hotkey" in line
+                   for line in errors) == 1, errors
+
+        # _start_locked resets self.errors on EVERY start: the active hotkey
+        # error must come back exactly once, not vanish and not duplicate.
+        assert controller.stop_listener() is True
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        errors = controller.snapshot()["errors"]
+        assert sum("could not register pause hotkey" in line
+                   for line in errors) == 1, errors
+        assert len(made) == 2, "a refused registration is retried on a start"
+        assert made[1].registered is False
+    finally:
+        controller.exit()
+
+
+def test_ensure_settings_ready_registers_the_hotkey_without_a_listener(tmp_path):
+    """The gate's settings-load site: the hotkey registers with no listener."""
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      pause_hotkey="f9")
+    controller_module = app_helpers.tray_module("controller")
+    made = []
+
+    def hotkey_factory(hotkey, on_trigger):
+        require_hotkey_module().parse_pause_hotkey(hotkey)
+        item = FakeHotkey(hotkey, on_trigger)
+        made.append(item)
+        return item
+
+    controller = controller_module.AppController(
+        settings_path=path, hotkey_factory=hotkey_factory)
+    try:
+        assert controller.editor_state()["pause_hotkey"] == ""
+        assert controller.snapshot()["pause_hotkey"] == ""
+        controller.ensure_settings_ready()
+        assert len(made) == 1
+        assert made[0].hotkey == "f9"
+        assert made[0].registered is True
+        assert controller.editor_state()["pause_hotkey"] == "f9"
+        assert controller.snapshot()["pause_hotkey"] == "f9"
+        controller.ensure_settings_ready()   # loaded once: no second hotkey
+        assert len(made) == 1
+    finally:
+        controller.exit()
+    assert made[0].registered is False, "exit() left the hotkey registered"
+
+
+# ---- settings.load / save ---------------------------------------------------
+
+def test_an_old_file_without_pause_hotkey_loads_it_off(tmp_path):
+    """A file from before v3-12 has no key: it loads as "" (off), unchanged."""
+    path = tmp_path / "settings.json"
+    app_helpers.write_settings(path)
+    before = path.read_text(encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.pause_hotkey == ""
+    assert path.read_text(encoding="utf-8") == before
+
+
+@pytest.mark.parametrize("value", [5, None, "ctrl+bogus", "p", "   "])
+def test_an_invalid_pause_hotkey_is_off_with_one_error(tmp_path, value):
+    """Anything the real parser refuses falls back to "" with ONE error."""
+    path = tmp_path / "settings.json"
+    app_helpers.write_settings(path, pause_hotkey=value)
+    before = path.read_text(encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert config.pause_hotkey == ""
+    assert len(errors) == 1, errors
+    assert errors[0].startswith("pause_hotkey ")
+    assert path.read_text(encoding="utf-8") == before   # never rewritten
```

## Gate 1 decision (Architect)

APPROVE — plan is grounded, complete, and within scope; keep `app.py` out of scope and mind the lock-ordering and Win32 queue-init details below.

Notes for the builder:
1. **Answer to investigator's question (`--paused` boot)**: Keep `app.py` out of scope for `v3-12`. Calling `_apply_hotkey` from `controller.py`'s settings-load/apply paths (`start_listener`, `apply_settings`, `ensure_editor_ready`, and `ensure_settings_ready`) is sufficient for this item.
2. **Deadlock & self-join prevention (critical)**:
   - Do **not** call `_apply_hotkey` (which calls `old.stop()` + `join()`) while holding `_toggle_lock` or `_run_lock`. If the `vcv-hotkey` thread is concurrently in `toggle()` waiting on `_toggle_lock`, joining it while holding `_toggle_lock` deadlocks. Guard hotkey state with its own lock and invoke `_apply_hotkey` outside `_toggle_lock` / `_run_lock` (and before `_notify()`).
   - If the requested `pause_hotkey` is already registered and active, `_apply_hotkey` must be a no-op — otherwise pressing the hotkey to resume (`vcv-hotkey` → `toggle()` → `start_listener()`) would tear down and join its own thread.
   - In `GlobalHotkey.stop()`, guard `if thread is not threading.current_thread(): thread.join(...)`.
   - In `exit()`, set `self._closed = True`, stop/unregister the hotkey **before** `stop_listener()`, and keep `self.errors` handling consistent with `_start_locked`'s `self.errors = list(errors)` reset (append any active hotkey registration error after the reset so it is not wiped on restart).
3. **Win32 message-queue race**: On the `vcv-hotkey` thread, call `PeekMessageW(..., PM_NOREMOVE)` before signalling `start()`'s ready event so the thread's message queue is guaranteed to exist before `stop()` can call `PostThreadMessageW(WM_QUIT)`.
4. **Test guard & regression coverage**:
   - Add an `autouse` safety guard in `tests/conftest.py` forbidding real `RegisterHotKey` calls on the default Win32 backend (F117/L42), matching `no_real_io` / `no_real_autostart`.
   - In the regression test `test_pause_hotkey_loads_registers_and_toggles`, verify both directions (listening ON → trigger → OFF → trigger → ON) before `exit()` unregisters.
   - Remember: never edit `CLAUDE.md` or `.forge/**`; put any doc updates under `DOCS FOR ARCHITECT` in the result.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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