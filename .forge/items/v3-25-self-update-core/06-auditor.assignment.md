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

TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: Users have no in-app way to check for new GitHub Releases of Voice Commands or update the installed app in place; they must manually download and run `VoiceCommandsSetup-<version>.exe` from GitHub.
REPRO: Inspect the repo: there is no `updater.py` module, no `/RELAUNCH` switch in `installer/VoiceCommands.iss`, and `controller.py` / `app.py` expose no `check_for_update()` / `install_update()` workflow or `snapshot()["update"]` state.
SCOPE: updater.py (new), installer/VoiceCommands.iss, controller.py, app.py, tests/conftest.py, tests/test_self_update_core.py (new). Do NOT touch window.py, settings.py, listener.py, actions.py, tray.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. New `updater.py` (Python stdlib ONLY — `urllib.request`, `json`, `hashlib`, `tempfile`, `os`, `sys`, `ctypes`, `pathlib`, `threading`; zero new third-party dependencies):
   - Constants: `REPO = "LRGEX/Voice-Commands"`, `LATEST_RELEASE_URL = "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest"`, `SETUP_PREFIX = "vcv-update-"`, `SETUP_SUFFIX = "-setup.exe"`, `INSTALLER_ARGS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH")`.
   - Version comparison: `parse_version(text) -> tuple[int, int, int]` (strips leading `"v"`/`"V"`, parses up to 3 integer parts cleanly) and `is_newer(latest, current) -> bool`.
   - Install detection: `is_installed(executable=None) -> bool` returns `True` ONLY when the running app is a frozen exe (`getattr(sys, "frozen", False)` when `executable is None`) AND `unins000.exe` exists in the same directory as the executable (dev/source runs return `False`).
   - Temp sweep: `sweep_leftovers(temp_dir=None)` removes ONLY files matching `vcv-update-*-setup.exe` in `temp_dir` (default `tempfile.gettempdir()`), silently ignoring `OSError` (e.g. still-running setup) and leaving all other files untouched.
   - Release check: `check_latest(current_version=None, opener=None, timeout=10.0) -> UpdateInfo` fetches `LATEST_RELEASE_URL` with `User-Agent: VoiceCommands/<version>` using injectable `opener` (defaulting at call time to `urllib.request.urlopen`), parses `tag_name`, finds the `VoiceCommandsSetup-*.exe` asset's `browser_download_url` and optional `digest` (`"sha256:..."` → hex string or `None`), and returns `UpdateInfo(current_version, latest_version, update_available, download_url, sha256, release_url)`. Raises `UpdateError` on network/HTTP/JSON/missing-asset errors.
   - Streaming download + SHA-256 verification: `download_installer(url, dest_dir=None, expected_sha256=None, on_progress=None, opener=None, cancel_event=None, timeout=30.0) -> str`:
     - Streams response chunks to a unique `vcv-update-<token>-setup.exe` file in `dest_dir` (default `tempfile.gettempdir()`), updating SHA-256 incrementally and calling `on_progress(downloaded, total)` (`total` is `int | None` from `Content-Length`).
     - If `expected_sha256` is provided and does not match the computed digest (case-insensitive, stripping optional `"sha256:"` prefix), deletes the temp file and raises `UpdateError`.
     - If cancelled (`cancel_event.is_set()`) or any network/IO error occurs, deletes the partial temp file and raises `UpdateError`.
   - Safe suspended handoff (exact LPM `updates_windows.rs` pattern):
     - `build_command_line(setup_path, args=INSTALLER_ARGS) -> str` quotes `setup_path` and appends args.
     - `SuspendedProcess` wraps Win32 `kernel32.CreateProcessW` with `CREATE_SUSPENDED = 0x00000004` (`ctypes`), `ResumeThread`, `TerminateProcess`, `CloseHandle` (and terminates+closes if never resumed).
     - `launch_update(setup_path, teardown=None, exit_fn=None, process_factory=None, teardown_timeout=8.0)`:
       1. Creates the installer process **suspended** FIRST (via `process_factory` or `SuspendedProcess.create(setup_path, INSTALLER_ARGS)`). If creation fails (e.g. antivirus blocks it), raises `UpdateError` WITHOUT calling `teardown` or `exit_fn` (app stays alive!).
       2. Runs `teardown()` on a daemon thread bounded by `teardown_timeout` seconds (so a stuck teardown never prevents the update).
       3. Calls `process.resume()`.
       4. Calls `exit_fn(0)` (default `os._exit(0)`).
2. `installer/VoiceCommands.iss`:
   - Add `[Code]` function `HasRelaunchSwitch(): Boolean` that scans `ParamCount` / `ParamStr(I)` for `/RELAUNCH` (case-insensitive).
   - Add a second `[Run]` entry: `Filename: "{app}\{#ExeName}"; Flags: nowait postinstall; Check: HasRelaunchSwitch` (keep the existing `skipifsilent` entry untouched so normal `/VERYSILENT` installs in CI and tests do NOT auto-launch!).
3. `controller.py` and `app.py`:
   - `AppController.__init__` accepts optional injectable seams: `update_checker=None`, `update_downloader=None`, `update_launcher=None`, `is_installed=None` (all resolved at call time to `updater.*` defaults).
   - `controller.snapshot()` includes `"update"`: a dict copy with keys `status` (`"idle" | "checking" | "available" | "up_to_date" | "downloading" | "installing" | "error"`), `current_version`, `latest_version` (`str | None`), `progress` (`float | None`, `0.0..1.0`), `message` (`str`), `can_install` (`bool`), `release_url` (`str | None`).
   - `controller.check_for_update(silent=False)`: spawns at most ONE `vcv-update` daemon thread (no-op if an update check/install is already in flight or `_closed`). On success, sets `status="available"` (when `update_available`) or `"up_to_date"`. On error: if `silent=True` (startup background check), resets quietly to `status="idle"` with empty `message` (never alarms an offline user); if `silent=False` (manual check), sets `status="error"` with human-readable `message`.
   - `controller.install_update(on_teardown=None)`: runs on `vcv-update` (no-op if already downloading/installing or `_closed`). Refuses cleanly (`status="error"`) if `not is_installed()` or no update URL is available. Otherwise sets `status="downloading"` with live `progress` updates, verifies SHA-256, sets `status="installing"`, and calls `update_launcher(setup_path, teardown=..., exit_fn=...)` where teardown invokes `on_teardown()` (if given) and `self.exit()`. If launch fails, sets `status="error"` and leaves the controller alive!
   - `controller.exit()` sets a cancel event for any in-flight update download and joins `vcv-update` (bounded by `JOIN_TIMEOUT`, skipping join if called from `vcv-update` itself during `install_update` teardown!).
   - `app.py`: calls `updater.sweep_leftovers()` at startup and triggers `controller.check_for_update(silent=True)` once after startup (only when running normally, never in `--self-test` or `--quit`).
4. Test safety & hygiene:
   - In `tests/conftest.py`: add an autouse guard blocking real `urllib.request.urlopen` calls in tests (raising `AssertionError` if any test accidentally hits the network; tests that test `updater.py` pass an explicit `opener=` seam).
   - In `tests/test_self_update_core.py`: cover version parsing/comparison, `is_installed`, `sweep_leftovers` (only deletes `vcv-update-*-setup.exe`), `check_latest` (available, up-to-date, HTTP/JSON/missing-asset errors), `download_installer` (progress callbacks, SHA-256 pass + mismatch deletes temp file, cancel deletes temp file), `launch_update` (suspended create → teardown → resume → exit order; failed create skips teardown & exit; slow teardown bounded by timeout), `installer/VoiceCommands.iss` `/RELAUNCH` entry check, and `AppController` check/silent-offline/install/not-installed/exit-teardown flows using `threading.Event` barriers and `close_controller()`.
   - Cite installed-package / Microsoft Win32 / Inno Setup docs for every NEW external API call (`CreateProcessW`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, `ParamCount`/`ParamStr`).
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_core.py` includes a `V325_REG` test that verifies end-to-end `AppController.check_for_update()` → `install_update()` with injected seams (streaming download with SHA-256 verification → `CREATE_SUSPENDED` create → teardown → resume → exit order, AND verifying that a failed `create` leaves the app running without calling teardown/exit, AND a SHA-256 mismatch deletes the temp file and reports `status="error"`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_core.py -k V325_REG`

## Builder diff (18b65f83c5fff8f09307cf424368db88bc7fa01c..96d0c4140c05a95037f1960d458758c6552f923a)

```
diff --git a/app.py b/app.py
index f66ee2a..97663bb 100644
--- a/app.py
+++ b/app.py
@@ -43,6 +43,7 @@ import threading
 
 import instance_lock
 import quit_request
+import updater
 from controller import AppController
 from tray import TrayIcon
 from window import StatusWindow
@@ -124,6 +125,11 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         previous_sigint = signal.signal(
             signal.SIGINT, lambda number, frame: request_exit())
         window.start(show=show)
+        # v3-25: clear any setup left by an interrupted update, then ask GitHub
+        # once in the background. The window polls snapshot() (100 ms), so the
+        # vcv-update thread never touches Tk; a silent failure stays invisible.
+        updater.sweep_leftovers()
+        controller.check_for_update(silent=True)
         window.root.mainloop()
     except KeyboardInterrupt:
         print("Voice Commands: exiting")
diff --git a/controller.py b/controller.py
index 2e13d42..b1f888c 100644
--- a/controller.py
+++ b/controller.py
@@ -27,6 +27,7 @@ lock), and the model thread itself takes nothing else.
 
 import collections
 import dataclasses
+import os
 import queue
 import threading
 import time
@@ -36,6 +37,8 @@ import autostart
 import global_hotkey
 import settings
 import sounds
+import updater
+import version
 from listener import (Listener, Model, input_device_names, reinitialize_audio,
                       resolve_model_path)
 
@@ -47,6 +50,7 @@ MODEL_THREAD = "vcv-model"
 SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
 ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
 RECONNECT_THREAD = "vcv-reconnect"       # the ONE microphone auto-reconnect poll
+UPDATE_THREAD = "vcv-update"             # the ONE update check/download/install
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
@@ -118,7 +122,9 @@ class AppController:
                  autostart_key_path=None, autostart_value_name=None,
                  hotkey_factory=None, action_runner=None,
                  reinitialize_audio=None, list_input_devices=None,
-                 reconnect_interval=RECONNECT_INTERVAL):
+                 reconnect_interval=RECONNECT_INTERVAL,
+                 update_checker=None, update_downloader=None,
+                 update_launcher=None, is_installed=None):
         self.settings_path = settings_path
         self._factory = listener_factory
         self._reinitialize_audio = reinitialize_audio
@@ -214,6 +220,26 @@ class AppController:
         self._hotkey_error = None      # the active registration error line
         self._hotkey_factory = (global_hotkey.GlobalHotkey
                                 if hotkey_factory is None else hotkey_factory)
+        # The in-app updater (v3-25): every seam is resolved at CALL time (L67),
+        # so conftest's network/process guards stay effective. `_update` is a
+        # plain dict copied by snapshot() under its own LEAF lock: it is never
+        # held while calling a seam, the launcher, teardown or exit().
+        self._update_checker = update_checker
+        self._update_downloader = update_downloader
+        self._update_launcher = update_launcher
+        self._is_installed = is_installed
+        self._update_lock = threading.Lock()
+        self._update_thread = None
+        self._update_cancel = None
+        self._update = {"status": "idle",
+                        "current_version": version.VERSION,
+                        "latest_version": None,
+                        "progress": None,
+                        "message": "",
+                        "can_install": self._installed_now(),
+                        "release_url": None,
+                        "download_url": None,
+                        "sha256": None}
         self._dispatcher = threading.Thread(target=self._dispatch,
                                             name=DISPATCH_THREAD, daemon=True)
         self._dispatcher.start()
@@ -509,6 +535,158 @@ class AppController:
         target = self._play_resume if now else self._play_pause
         threading.Thread(target=target, name=SOUND_THREAD, daemon=True).start()
 
+    # ---- the in-app updater (v3-25) ---------------------------------------
+    def _installed_now(self):
+        """Resolve the install check at CALL time (L67)."""
+        installed = self._is_installed
+        if installed is None:
+            installed = updater.is_installed
+        try:
+            return bool(installed())
+        except Exception:                      # noqa: BLE001 - never on Tk's thread
+            return False
+
+    def _update_copy(self):
+        """The public 'update' dict snapshot() hands the window."""
+        with self._update_lock:
+            return {"status": self._update["status"],
+                    "current_version": self._update["current_version"],
+                    "latest_version": self._update["latest_version"],
+                    "progress": self._update["progress"],
+                    "message": self._update["message"],
+                    "can_install": self._update["can_install"],
+                    "release_url": self._update["release_url"]}
+
+    def _set_update(self, **changes):
+        """Write the update state under its own (leaf) lock."""
+        with self._update_lock:
+            self._update.update(changes)
+
+    def _update_busy_locked(self):
+        """True when a check/download/install is in flight (holds _update_lock)."""
+        thread = self._update_thread
+        return ((thread is not None and thread.is_alive())
+                or self._update["status"] in
+                ("checking", "downloading", "installing"))
+
+    def check_for_update(self, silent=False):
+        """Start ONE background release check; False when one is in flight."""
+        with self._update_lock:
+            if self._closed or self._update_busy_locked():
+                return False
+            self._update.update(status="checking", message="", progress=None)
+            thread = threading.Thread(target=self._check_update_worker,
+                                      args=(silent,), name=UPDATE_THREAD,
+                                      daemon=True)
+            self._update_thread = thread
+        thread.start()
+        return True
+
+    def _check_update_worker(self, silent):
+        checker = self._update_checker
+        if checker is None:
+            checker = updater.check_latest
+        try:
+            with self._update_lock:
+                current = self._update["current_version"]
+            info = checker(current)
+        except Exception as exc:               # noqa: BLE001 - never on Tk's thread
+            if silent:
+                # A startup check must never alarm an offline user.
+                self._set_update(status="idle", message="", progress=None)
+            else:
+                self._set_update(status="error",
+                                 message=str(exc) or "update check failed",
+                                 progress=None)
+            self._notify()
+            return
+        installed = self._installed_now()
+        self._set_update(
+            status="available" if info.update_available else "up_to_date",
+            current_version=info.current_version,
+            latest_version=info.latest_version,
+            download_url=info.download_url,
+            sha256=info.sha256,
+            release_url=info.release_url,
+            can_install=bool(info.update_available and installed),
+            message="",
+            progress=None)
+        self._notify()
+
+    def install_update(self, on_teardown=None):
+        """Download, verify and hand the setup to the updater in the background."""
+        with self._update_lock:
+            if self._closed or self._update_busy_locked():
+                return False
+            url = self._update.get("download_url")
+            sha256 = self._update.get("sha256")
+        if not self._installed_now():
+            self._set_update(status="error", progress=None,
+                             message="updates need the installed app")
+            self._notify()
+            return False
+        if not url:
+            self._set_update(status="error", progress=None,
+                             message="no update is available")
+            self._notify()
+            return False
+        with self._update_lock:
+            if self._closed or self._update_busy_locked():
+                return False
+            cancel = threading.Event()
+            self._update_cancel = cancel
+            self._update.update(status="downloading", progress=0.0,
+                                message="")
+            thread = threading.Thread(target=self._install_update_worker,
+                                      args=(url, sha256, on_teardown, cancel),
+                                      name=UPDATE_THREAD, daemon=True)
+            self._update_thread = thread
+        thread.start()
+        return True
+
+    def _install_update_worker(self, url, sha256, on_teardown, cancel):
+        downloader = self._update_downloader
+        if downloader is None:
+            downloader = updater.download_installer
+        launcher = self._update_launcher
+        if launcher is None:
+            launcher = updater.launch_update
+
+        def on_progress(downloaded, total):
+            ratio = None
+            if total:
+                ratio = min(1.0, max(0.0, downloaded / float(total)))
+            self._set_update(progress=ratio)
+
+        try:
+            setup_path = downloader(url, expected_sha256=sha256,
+                                    on_progress=on_progress,
+                                    cancel_event=cancel)
+        except Exception as exc:               # noqa: BLE001 - never on Tk's thread
+            self._set_update(status="error", progress=None,
+                             message=str(exc) or "update download failed")
+            self._notify()
+            return
+        with self._update_lock:
+            if self._closed or cancel.is_set():
+                return
+            self._update.update(status="installing", progress=1.0, message="")
+        self._notify()
+
+        def teardown():
+            try:
+                if on_teardown is not None:
+                    on_teardown()
+            finally:
+                self.exit()
+
+        try:
+            launcher(setup_path, teardown=teardown, exit_fn=os._exit)
+        except Exception as exc:               # noqa: BLE001 - the app stays alive
+            self._set_update(status="error", progress=None,
+                             message=str(exc) or "could not start the installer")
+            self._notify()
+
     def exit(self):
         """Stop the listener and the dispatcher; safe from any thread but their own."""
         current = threading.current_thread()
@@ -524,8 +702,22 @@ class AppController:
         self.stop_listener()
         self._join_reconnect(pending)
         self._done.set()
+        # The updater (v3-25): cancel a running download and give its thread a
+        # bounded join. Skip it when THIS thread is the update thread, and while
+        # a successful launch is installing: launch_update's teardown thread is
+        # what calls exit(), and joining the install thread from there would
+        # wait on itself (bounded 2 s stall on every real upgrade).
+        with self._update_lock:
+            cancel = self._update_cancel
+            if cancel is not None:
+                cancel.set()
+            update_thread = self._update_thread
+            update_status = self._update["status"]
         if current is not self._dispatcher:
             self._dispatcher.join(timeout=JOIN_TIMEOUT)
+        if (update_thread is not None and current is not update_thread
+                and update_status != "installing"):
+            update_thread.join(timeout=JOIN_TIMEOUT)
 
     # ---- the global pause/resume hotkey (v3-12) ---------------------------
     def _apply_hotkey(self, config):
@@ -1415,7 +1607,8 @@ class AppController:
                     # (the error line says so). editor_state() carries the
                     # saved value for the v3-13 settings UI.
                     "pause_hotkey": (self._hotkey.hotkey
-                                     if self._hotkey is not None else "")}
+                                     if self._hotkey is not None else ""),
+                    "update": self._update_copy()}
 
     def _notify(self):
         for callback in list(self._subscribers):
diff --git a/installer/VoiceCommands.iss b/installer/VoiceCommands.iss
index 1cb9f81..eda96ba 100644
--- a/installer/VoiceCommands.iss
+++ b/installer/VoiceCommands.iss
@@ -134,6 +134,9 @@ Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopic
 
 [Run]
 Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
+; v3-25: an UPDATE relaunches the app after a silent install, and only then;
+; the line above ("/VERYSILENT" in CI and the tests) never launches anything.
+Filename: "{app}\{#ExeName}"; Flags: nowait postinstall; Check: HasRelaunchSwitch
 
 [Registry]
 ; Only the ONE autostart value is removed, and only at uninstall: installing
@@ -145,6 +148,24 @@ Root: HKCU; Subkey: "{#RunKey}"; ValueType: none; ValueName: "{#RunValue}"; Flag
 Type: filesandordirs; Name: "{app}"
 
 [Code]
+(* v3-25: the in-app updater starts Setup with "/RELAUNCH" so the app comes
+   back after the silent install. ParamCount/ParamStr are Inno Setup's own
+   functions; case-insensitive, as Windows switches are.
+   https://jrsoftware.org/ishelp/index.php?topic=isxfunc_paramcount
+   https://jrsoftware.org/ishelp/index.php?topic=isxfunc_paramstr *)
+function HasRelaunchSwitch(): Boolean;
+var
+  I: Integer;
+begin
+  for I := 1 to ParamCount do
+    if Uppercase(ParamStr(I)) = '/RELAUNCH' then
+    begin
+      Result := True;
+      Exit;
+    end;
+  Result := False;
+end;
+
 (* End a running instance through the app's own exit path. `--quit` waits for the
    app to be gone (10 s budget inside quit_request.py, README/BUILD.md) and
    returns 0. Any other exit code is logged and Setup continues: an UPGRADE from
diff --git a/self_test.py b/self_test.py
index 98548e3..c276348 100644
--- a/self_test.py
+++ b/self_test.py
@@ -63,7 +63,7 @@ def _check_imports():
     names = ("listener", "settings", "controller", "tray", "window",
              "foreground_app", "global_hotkey", "actions",
              "instance_lock", "autostart", "keyboard", "quit_request",
-             "version", "icons", "ui_theme", "sounds")
+             "version", "icons", "ui_theme", "sounds", "updater")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
diff --git a/tests/conftest.py b/tests/conftest.py
index 3a87618..cfc4402 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -129,6 +129,47 @@ def no_real_filedialog(monkeypatch):
                         forbidden_save)
 
 
+@pytest.fixture(autouse=True)
+def no_real_network(monkeypatch):
+    """A test may never reach the network (v3-25).
+
+    The updater resolves `urllib.request.urlopen` at CALL time (L67), and every
+    updater test passes an explicit `opener=` seam. RAISE ONLY: the four tests
+    that drive the real `app.main()` start the silent startup check, and a
+    teardown touched-list assertion would fail them (the check swallows the
+    error by design).
+    """
+    import urllib.request
+
+    def forbidden(*args, **kwargs):
+        raise AssertionError("tests must inject the opener seam (no network)")
+
+    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
+
+
+@pytest.fixture(autouse=True)
+def no_real_update_launch(monkeypatch):
+    """A test may never start the REAL setup (v3-25, F117/L42).
+
+    A forgotten `process_factory` would silently run the user's real installer,
+    which uninstalls/reinstalls the app. The import is guarded so the
+    fail-before tree (no updater.py yet) still loads.
+    """
+    try:
+        import updater
+    except Exception:                      # noqa: BLE001 - nothing to guard yet
+        yield
+        return
+
+    def forbidden(*args, **kwargs):
+        raise AssertionError(
+            "tests must inject process_factory (never start the real setup)")
+
+    monkeypatch.setattr(updater.SuspendedProcess, "create",
+                        classmethod(forbidden))
+    yield
+
+
 TCL_INIT_ATTEMPTS = 5
 TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init
 
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index cb8b6a5..c4b4640 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -20,11 +20,12 @@ PRODUCT_MODULES = ["app.py", "actions.py", "self_test.py", "tray.py", "window.py
                    "controller.py", "listener.py", "settings.py",
                    "foreground_app.py", "global_hotkey.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
-                   "version.py", "icons.py", "ui_theme.py", "sounds.py"]
+                   "version.py", "icons.py", "ui_theme.py", "sounds.py",
+                   "updater.py"]
 LOCAL_MODULES = {"app", "actions", "autostart", "controller", "foreground_app", "global_hotkey",
                  "icons", "instance_lock", "listener", "model_locator",
                  "quit_request", "self_test", "settings", "sounds", "tray",
-                 "ui_theme", "version", "widgets", "window"}
+                 "ui_theme", "updater", "version", "widgets", "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_self_update_core.py b/tests/test_self_update_core.py
new file mode 100644
index 0000000..9dcbfd5
--- /dev/null
+++ b/tests/test_self_update_core.py
@@ -0,0 +1,596 @@
+"""The in-app updater (v3-25): version math, the GitHub release check, the
+streaming SHA-256 download, the suspended-process handoff, the installer's
+`/RELAUNCH` entry and the AppController workflow.
+
+Every external call is injected: `opener=` for HTTP, `process_factory=` for the
+Win32 CreateProcessW handoff, and the controller's `update_*` seams. The autouse
+conftest guards refuse a real urlopen and the real `SuspendedProcess.create`, so
+a forgotten seam fails loudly instead of hitting GitHub or running the user's
+real setup (L42).
+"""
+
+import hashlib
+import os
+import threading
+import time
+import urllib.request
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+
+REPO = Path(__file__).resolve().parent.parent
+ISS = REPO / "installer" / "VoiceCommands.iss"
+
+
+@pytest.fixture(autouse=True)
+def no_real_os_exit(monkeypatch):
+    """Never let a forgotten exit_fn kill the pytest process."""
+
+    def forbidden(code, *args, **kwargs):
+        raise AssertionError("tests must inject exit_fn (no real os._exit)")
+
+    monkeypatch.setattr(os, "_exit", forbidden)
+
+
+def updater_module():
+    return app_helpers.tray_module("updater")
+
+
+class Headers(dict):
+    def get(self, key, default=None):
+        for name, value in self.items():
+            if name.lower() == key.lower():
+                return value
+        return default
+
+
+class FakeResponse:
+    """A minimal urlopen response: chunked .read(), headers, context manager."""
+
+    def __init__(self, chunks, headers=None):
+        self._chunks = [bytes(chunk) for chunk in chunks]
+        self.headers = Headers(headers or {})
+
+    def read(self, size=-1):
+        if not self._chunks:
+            return b""
+        if size is None or size < 0:
+            data = b"".join(self._chunks)
+            self._chunks = []
+            return data
+        data = b""
+        while self._chunks and len(data) < size:
+            chunk = self._chunks[0]
+            need = size - len(data)
+            if len(chunk) <= need:
+                data += chunk
+                self._chunks.pop(0)
+            else:
+                data += chunk[:need]
+                self._chunks[0] = chunk[need:]
+        return data
+
+    def __enter__(self):
+        return self
+
+    def __exit__(self, *exc_info):
+        return False
+
+
+def release_payload(tag="v2.4.0", *, assets=None, html_url="https://github.com/x/y/releases/v2.4.0"):
+    import json
+
+    if assets is None:
+        assets = [{
+            "name": f"VoiceCommandsSetup-{tag.lstrip('v')}.exe",
+            "browser_download_url": "https://example.invalid/setup.exe",
+            "digest": "sha256:" + "ab" * 32}]
+    return json.dumps({"tag_name": tag, "html_url": html_url,
+                       "assets": assets}).encode("utf-8")
+
+
+def release_opener(payload, seen=None):
+    def opener(request, timeout=None):
+        if seen is not None:
+            seen.append((request, timeout))
+        return FakeResponse([payload])
+    return opener
+
+
+def download_opener(content, chunks=None, total=True, seen=None):
+    parts = chunks if chunks is not None else [content]
+
+    def opener(url, timeout=None):
+        if seen is not None:
+            seen.append((url, timeout))
+        headers = {"Content-Length": str(len(content))} if total else {}
+        return FakeResponse(parts, headers)
+    return opener
+
+
+class FakeProcess:
+    def __init__(self, log):
+        self.log = log
+
+    def resume(self):
+        self.log.append("resume")
+
+    def terminate(self):
+        self.log.append("terminate")
+
+
+# ---- pure logic ------------------------------------------------------------
+def test_version_parsing_and_comparison():
+    updater = updater_module()
+    assert updater.parse_version("v2.3.0") == (2, 3, 0)
+    assert updater.parse_version("V2.3") == (2, 3, 0)
+    assert updater.parse_version(" 3 ") == (3, 0, 0)
+    assert updater.parse_version("2.3.0-beta") == (2, 3, 0)
+    assert updater.is_newer("v2.4.0", "2.3.0") is True
+    assert updater.is_newer("2.3.0", "2.3.0") is False
+    assert updater.is_newer("2.2.9", "2.3.0") is False
+
+
+def test_constants_match_the_release_contract():
+    updater = updater_module()
+    assert updater.REPO == "LRGEX/Voice-Commands"
+    assert updater.LATEST_RELEASE_URL == (
+        "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest")
+    assert updater.INSTALLER_ARGS == ("/SILENT", "/SUPPRESSMSGBOXES",
+                                      "/NORESTART", "/RELAUNCH")
+    assert updater.SETUP_PREFIX == "vcv-update-"
+    assert updater.SETUP_SUFFIX == "-setup.exe"
+    assert updater.SuspendedProcess.CREATE_SUSPENDED == 0x00000004
+    assert updater.build_command_line(r"C:\Temp\a b\setup.exe") == (
+        '"C:\\Temp\\a b\\setup.exe" /SILENT /SUPPRESSMSGBOXES /NORESTART '
+        '/RELAUNCH')
+
+
+def test_is_installed_requires_frozen_exe_and_uninstaller(tmp_path):
+    updater = updater_module()
+    exe = tmp_path / "VoiceCommands.exe"
+    exe.write_bytes(b"")
+    assert updater.is_installed(str(exe)) is False
+    (tmp_path / "unins000.exe").write_bytes(b"")
+    assert updater.is_installed(str(exe)) is True
+    # A source run is never "installed", whatever sits next to sys.executable.
+    assert updater.is_installed() is False
+
+
+def test_sweep_leftovers_deletes_only_this_items_temp_setups(tmp_path):
+    updater = updater_module()
+    stale = tmp_path / "vcv-update-abc123-setup.exe"
+    stale.write_bytes(b"x")
+    keep = tmp_path / "vcv-update--setup.exe"        # empty token: not ours
+    keep.write_bytes(b"x")
+    other = tmp_path / "other-setup.exe"
+    other.write_bytes(b"x")
+    folder = tmp_path / "vcv-update-dir-setup.exe"
+    folder.mkdir()
+
+    updater.sweep_leftovers(str(tmp_path))
+
+    assert stale.exists() is False
+    assert keep.exists() is True
+    assert other.exists() is True
+    assert folder.is_dir() is True
+
+
+# ---- check_latest ----------------------------------------------------------
+def test_check_latest_reports_an_available_release():
+    updater = updater_module()
+    seen = []
+    info = updater.check_latest("2.3.0", opener=release_opener(
+        release_payload(), seen))
+    request, timeout = seen[0]
+    assert request.full_url == updater.LATEST_RELEASE_URL
+    assert request.get_header("User-agent") == "VoiceCommands/2.3.0"
+    assert timeout == 10.0
+    assert info.current_version == "2.3.0"
+    assert info.latest_version == "v2.4.0"
+    assert info.update_available is True
+    assert info.download_url == "https://example.invalid/setup.exe"
+    assert info.sha256 == "ab" * 32
+    assert info.release_url == "https://github.com/x/y/releases/v2.4.0"
+
+
+def test_check_latest_up_to_date_without_digest():
+    updater = updater_module()
+    payload = release_payload("v2.3.0", assets=[{
+        "name": "VoiceCommandsSetup-2.3.0.exe",
+        "browser_download_url": "https://example.invalid/setup.exe"}])
+    info = updater.check_latest("2.3.0", opener=release_opener(payload))
+    assert info.update_available is False
+    assert info.sha256 is None
+
+
+@pytest.mark.parametrize("opener", [
+    lambda request, timeout=None: (_ for _ in ()).throw(OSError("offline")),
+    release_opener(b"not json"),
+    release_opener(release_payload("v2.4.0", assets=[])),
+    release_opener(release_payload("v2.4.0", assets=[{
+        "name": "notes.txt", "browser_download_url": "https://example.invalid/x"}])),
+])
+def test_check_latest_raises_update_error_on_every_failure(opener):
+    updater = updater_module()
+    with pytest.raises(updater.UpdateError):
+        updater.check_latest("2.3.0", opener=opener)
+
+
+# ---- download_installer ----------------------------------------------------
+def test_download_streams_reports_progress_and_verifies_sha(tmp_path):
+    updater = updater_module()
+    content = b"setup-payload" * 6000
+    digest = hashlib.sha256(content).hexdigest()
+    progress = []
+    path = updater.download_installer(
+        "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
+        expected_sha256="sha256:" + digest.upper(),
+        on_progress=lambda done, total: progress.append((done, total)),
+        opener=download_opener(content,
+                               chunks=[content[:65536], content[65536:]]))
+    assert Path(path).read_bytes() == content
+    assert Path(path).name.startswith("vcv-update-")
+    assert Path(path).name.endswith("-setup.exe")
+    assert progress[-1] == (len(content), len(content))
+    assert [done for done, _ in progress] == [65536, len(content)]
+
+
+def test_download_without_content_length_reports_none_total(tmp_path):
+    updater = updater_module()
+    progress = []
+    updater.download_installer(
+        "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
+        on_progress=lambda done, total: progress.append((done, total)),
+        opener=download_opener(b"abc", total=False))
+    assert progress == [(3, None)]
+
+
+def test_download_sha_mismatch_deletes_the_temp_file(tmp_path):
+    updater = updater_module()
+    with pytest.raises(updater.UpdateError):
+        updater.download_installer(
+            "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
+            expected_sha256="00" * 32,
+            opener=download_opener(b"wrong"))
+    assert list(tmp_path.glob("vcv-update-*-setup.exe")) == []
+
+
+def test_download_cancel_deletes_the_partial_file(tmp_path):
+    updater = updater_module()
+    cancel = threading.Event()
+
+    def on_progress(done, total):
+        cancel.set()
+
+    with pytest.raises(updater.UpdateError):
+        updater.download_installer(
+            "https://example.invalid/setup.exe", dest_dir=str(tmp_path),
+            on_progress=on_progress, cancel_event=cancel,
+            opener=download_opener(b"a" * 10, chunks=[b"a" * 5, b"a" * 5]))
+    assert list(tmp_path.glob("vcv-update-*-setup.exe")) == []
+
+
+# ---- launch_update ---------------------------------------------------------
+def test_launch_update_creates_suspended_then_tears_down_resumes_exits():
+    updater = updater_module()
+    log = []
+    created = []
+
+    def factory(setup_path, args):
+        created.append((setup_path, tuple(args)))
+        log.append("create")
+        return FakeProcess(log)
+
+    updater.launch_update(
+        r"C:\Temp\vcv-update-x-setup.exe",
+        teardown=lambda: log.append("teardown"),
+        exit_fn=lambda code: log.append(("exit", code)),
+        process_factory=factory)
+    assert created == [(r"C:\Temp\vcv-update-x-setup.exe",
+                        updater.INSTALLER_ARGS)]
+    assert log == ["create", "teardown", "resume", ("exit", 0)]
+
+
+def test_launch_update_failed_create_never_tears_down_or_exits():
+    updater = updater_module()
+    log = []
+
+    def factory(setup_path, args):
+        raise OSError("antivirus blocked it")
+
+    with pytest.raises(updater.UpdateError):
+        updater.launch_update(
+            "x.exe", teardown=lambda: log.append("teardown"),
+            exit_fn=lambda code: log.append("exit"), process_factory=factory)
+    assert log == []
+
+
+def test_launch_update_slow_teardown_is_bounded():
+    updater = updater_module()
+    log = []
+    release = threading.Event()
+
+    def teardown():
+        log.append("teardown-start")
+        release.wait(2.0)
+        log.append("teardown-end")
+
+    started = time.time()
+    try:
+        updater.launch_update(
+            "x.exe", teardown=teardown,
+            exit_fn=lambda code: log.append(("exit", code)),
+            process_factory=lambda path, args: FakeProcess(log),
+            teardown_timeout=0.05)
+    finally:
+        release.set()
+    assert time.time() - started < 1.0
+    assert ("exit", 0) in log
+    assert "resume" in log
+
+
+# ---- the installer script --------------------------------------------------
+def test_installer_has_the_relaunch_code_and_second_run_entry():
+    text = ISS.read_text(encoding="utf-8")
+    assert "function HasRelaunchSwitch(): Boolean;" in text
+    assert "Uppercase(ParamStr(I)) = '/RELAUNCH'" in text
+    assert 'Filename: "{app}\\{#ExeName}"; Flags: nowait postinstall; ' \
+           'Check: HasRelaunchSwitch' in text
+    # The original finish-page entry and the quit calls stay untouched.
+    assert 'Flags: nowait postinstall skipifsilent' in text
+    assert text.count("QuitRunningInstance();") == 3
+
+
+# ---- guard canaries --------------------------------------------------------
+def test_network_guard_refuses_a_real_urlopen():
+    with pytest.raises(AssertionError):
+        urllib.request.urlopen("https://example.invalid")
+
+
+def test_process_guard_refuses_the_real_setup_launch():
+    updater = updater_module()
+    with pytest.raises(AssertionError):
+        updater.SuspendedProcess.create("nonexistent-canary-setup.exe")
+
+
+def test_os_exit_guard_refuses_a_real_exit():
+    with pytest.raises(AssertionError):
+        os._exit(0)
+
+
+# ---- AppController ---------------------------------------------------------
+def make_controller(**kwargs):
+    controller_module = app_helpers.tray_module("controller")
+    try:
+        return controller_module.AppController(**kwargs)
+    except TypeError as exc:
+        # Pre-fix the controller has no update seams: a plain assertion, not an
+        # unhandled TypeError, so fail-before reads as a test failure.
+        pytest.fail(f"AppController lacks the update seams: {exc}", pytrace=False)
+
+
+def available_info(updater, sha256=None):
+    return updater.UpdateInfo(
+        current_version="2.3.0", latest_version="v2.4.0",
+        update_available=True, download_url="https://example.invalid/setup.exe",
+        sha256=sha256, release_url="https://github.com/x/y/releases/v2.4.0")
+
+
+def test_controller_check_sets_available_and_can_install():
+    updater = updater_module()
+    controller = make_controller(
+        update_checker=lambda current: available_info(updater),
+        is_installed=lambda: True)
+    try:
+        assert controller.check_for_update() is True
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "available")
+        update = controller.snapshot()["update"]
+        assert update["latest_version"] == "v2.4.0"
+        assert update["current_version"] == "2.3.0"
+        assert update["can_install"] is True
+        assert update["release_url"].endswith("/v2.4.0")
+        assert update["message"] == ""
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_controller_silent_offline_check_resets_quietly():
+    def offline(current):
+        raise OSError("offline")
+
+    controller = make_controller(update_checker=offline, is_installed=lambda: True)
+    try:
+        assert controller.check_for_update(silent=True) is True
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "idle")
+        update = controller.snapshot()["update"]
+        assert update["message"] == ""
+        assert update["can_install"] is True
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_controller_manual_offline_check_reports_the_error():
+    def offline(current):
+        raise OSError("offline")
+
+    controller = make_controller(update_checker=offline, is_installed=lambda: True)
+    try:
+        assert controller.check_for_update(silent=False) is True
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "error")
+        assert "offline" in controller.snapshot()["update"]["message"]
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_controller_install_refuses_a_source_run():
+    updater = updater_module()
+    controller = make_controller(
+        update_checker=lambda current: available_info(updater),
+        is_installed=lambda: False)
+    try:
+        controller.check_for_update()
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "available")
+        assert controller.install_update() is False
+        update = controller.snapshot()["update"]
+        assert update["status"] == "error"
+        assert update["message"]
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_controller_install_downloads_then_tears_down_and_exits(tmp_path):
+    updater = updater_module()
+    calls = []
+
+    def downloader(url, expected_sha256=None, on_progress=None,
+                   cancel_event=None):
+        on_progress(5, 5)
+        path = tmp_path / "vcv-update-test-setup.exe"
+        path.write_bytes(b"setup")
+        return str(path)
+
+    def launcher(setup_path, teardown=None, exit_fn=None):
+        calls.append(("launch", setup_path, callable(exit_fn)))
+        teardown()
+
+    controller = make_controller(
+        update_checker=lambda current: available_info(updater),
+        update_downloader=downloader, update_launcher=launcher,
+        is_installed=lambda: True)
+    try:
+        controller.check_for_update()
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "available")
+        assert controller.install_update(on_teardown=lambda: calls.append("teardown")) is True
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "installing")
+        assert app_helpers.wait_until(lambda: "teardown" in calls)
+        assert calls[0][0] == "launch"
+        assert calls[0][1] == str(tmp_path / "vcv-update-test-setup.exe")
+        assert calls[0][2] is True
+        assert controller._closed is True
+        assert controller.snapshot()["update"]["progress"] == 1.0
+    finally:
+        controller.exit()
+
+
+def test_V325_REG_end_to_end_check_download_suspended_launch_and_failures(tmp_path):
+    """The whole workflow: check -> streaming SHA download -> suspended handoff.
+
+    Phase 1 pins the order create -> teardown -> resume -> exit. Phase 2 pins
+    that a failed create leaves the app running with no teardown and no exit.
+    Phase 3 pins that a SHA-256 mismatch deletes the temp file and reports an
+    error instead of installing anything.
+    """
+    updater = updater_module()
+    content = b"setup-bytes" * 64
+    digest = hashlib.sha256(content).hexdigest()
+
+    # Phase 1: real check data -> real download_installer -> real launch_update.
+    log = []
+
+    def factory(setup_path, args):
+        log.append("create")
+        return FakeProcess(log)
+
+    def downloader(url, expected_sha256=None, on_progress=None,
+                   cancel_event=None):
+        return updater.download_installer(
+            url, dest_dir=str(tmp_path), expected_sha256=expected_sha256,
+            on_progress=on_progress, cancel_event=cancel_event,
+            opener=download_opener(content, chunks=[content[:200], content[200:]]))
+
+    def launcher(setup_path, teardown=None, exit_fn=None):
+        return updater.launch_update(
+            setup_path, teardown=teardown,
+            exit_fn=lambda code: log.append(("exit", code)),
+            process_factory=factory)
+
+    controller = make_controller(
+        update_checker=lambda current: available_info(updater, "sha256:" + digest),
+        update_downloader=downloader, update_launcher=launcher,
+        is_installed=lambda: True)
+    try:
+        assert controller.check_for_update() is True
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "available")
+        assert controller.install_update(
+            on_teardown=lambda: log.append("teardown")) is True
+        assert app_helpers.wait_until(lambda: ("exit", 0) in log)
+        assert log == ["create", "teardown", "resume", ("exit", 0)]
+        assert controller._closed is True
+        downloaded = list(tmp_path.glob("vcv-update-*-setup.exe"))
+        assert len(downloaded) == 1
+        assert downloaded[0].read_bytes() == content
+        assert controller.snapshot()["update"]["status"] == "installing"
+    finally:
+        controller.exit()
+
+    # Phase 2: create fails -> no teardown, no exit, the app stays open.
+    failed_log = []
+
+    def blocked(setup_path, args):
+        raise OSError("antivirus blocked it")
+
+    def failed_launcher(setup_path, teardown=None, exit_fn=None):
+        return updater.launch_update(
+            setup_path, teardown=teardown,
+            exit_fn=lambda code: failed_log.append("exit"),
+            process_factory=blocked)
+
+    controller2 = make_controller(
+        update_checker=lambda current: available_info(updater, "sha256:" + digest),
+        update_downloader=downloader, update_launcher=failed_launcher,
+        is_installed=lambda: True)
+    try:
+        controller2.check_for_update()
+        assert app_helpers.wait_until(
+            lambda: controller2.snapshot()["update"]["status"] == "available")
+        controller2.install_update(
+            on_teardown=lambda: failed_log.append("teardown"))
+        assert app_helpers.wait_until(
+            lambda: controller2.snapshot()["update"]["status"] == "error")
+        assert failed_log == []
+        assert controller2._closed is False
+        assert controller2.snapshot()["update"]["message"]
+    finally:
+        app_helpers.close_controller(controller2)
+
+    # Phase 3: a SHA-256 mismatch deletes the file and reports the error.
+    mismatch_dir = tmp_path / "mismatch"
+    mismatch_dir.mkdir()
+
+    def bad_downloader(url, expected_sha256=None, on_progress=None,
+                       cancel_event=None):
+        return updater.download_installer(
+            url, dest_dir=str(mismatch_dir), expected_sha256=expected_sha256,
+            on_progress=on_progress, cancel_event=cancel_event,
+            opener=download_opener(content))
+
+    def never_launch(setup_path, teardown=None, exit_fn=None):
+        raise AssertionError("a checksum mismatch must never launch the setup")
+
+    controller3 = make_controller(
+        update_checker=lambda current: available_info(updater, "00" * 32),
+        update_downloader=bad_downloader, update_launcher=never_launch,
+        is_installed=lambda: True)
+    try:
+        controller3.check_for_update()
+        assert app_helpers.wait_until(
+            lambda: controller3.snapshot()["update"]["status"] == "available")
+        controller3.install_update()
+        assert app_helpers.wait_until(
+            lambda: controller3.snapshot()["update"]["status"] == "error")
+        update = controller3.snapshot()["update"]
+        assert update["status"] == "error"
+        assert list(mismatch_dir.glob("vcv-update-*-setup.exe")) == []
+        assert controller3._closed is False
+    finally:
+        app_helpers.close_controller(controller3)
diff --git a/updater.py b/updater.py
new file mode 100644
index 0000000..415b194
--- /dev/null
+++ b/updater.py
@@ -0,0 +1,371 @@
+"""In-app update check and in-place install (v3-25, I59).
+
+The app asks GitHub Releases for the newest `VoiceCommandsSetup-<version>.exe`,
+downloads it to the temp folder while hashing it, then hands it to the installer
+with a safe suspended-process handoff:
+
+  create the setup SUSPENDED -> tear the running app down -> resume the setup
+  -> leave the process.
+
+Everything here is the Python standard library only (urllib.request, json,
+hashlib, tempfile, os, sys, ctypes, pathlib, threading), so the frozen build
+gains no dependency (`tests/test_packaging.py`).
+
+Win32 API docs for the handoff (Microsoft):
+  CreateProcessW          https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw
+  CREATE_SUSPENDED        https://learn.microsoft.com/windows/win32/procthread/process-creation-flags
+  ResumeThread            https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread
+  TerminateProcess        https://learn.microsoft.com/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess
+  CloseHandle             https://learn.microsoft.com/windows/win32/api/handleapi/nf-handleapi-closehandle
+  STARTUPINFOW / PROCESS_INFORMATION
+                          https://learn.microsoft.com/windows/win32/api/processthreadsapi/ns-processthreadsapi-startupinfow
+                          https://learn.microsoft.com/windows/win32/api/processthreadsapi/ns-processthreadsapi-process_information
+GitHub REST "Get the latest release":
+  https://docs.github.com/en/rest/releases/releases#get-the-latest-release
+The release asset's `digest` field is GitHub's `sha256:<hex>` checksum.
+"""
+
+import ctypes
+import hashlib
+import http.client
+import json
+import os
+import sys
+import tempfile
+import threading
+import urllib.error
+import urllib.request
+from ctypes import wintypes
+from dataclasses import dataclass
+
+REPO = "LRGEX/Voice-Commands"
+LATEST_RELEASE_URL = "https://api.github.com/repos/LRGEX/Voice-Commands/releases/latest"
+SETUP_PREFIX = "vcv-update-"
+SETUP_SUFFIX = "-setup.exe"
+INSTALLER_ARGS = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH")
+UNINSTALLER_NAME = "unins000.exe"
+CREATE_SUSPENDED = 0x00000004
+CHUNK_SIZE = 64 * 1024
+
+_NETWORK_ERRORS = (OSError, urllib.error.URLError, http.client.HTTPException,
+                   json.JSONDecodeError, ValueError, KeyError, TypeError)
+
+
+class UpdateError(Exception):
+    """An update check, download or launch failed; the message is user-facing."""
+
+
+@dataclass(frozen=True)
+class UpdateInfo:
+    """One release check's result."""
+
+    current_version: str
+    latest_version: str
+    update_available: bool
+    download_url: str
+    sha256: "str | None"
+    release_url: "str | None"
+
+
+def parse_version(text):
+    """`"v2.3.0"` -> `(2, 3, 0)`; fewer parts are padded, junk stops a part."""
+    parts = []
+    for part in str(text).strip().lstrip("vV").split(".")[:3]:
+        digits = ""
+        for character in part:
+            if not character.isdigit():
+                break
+            digits += character
+        parts.append(int(digits) if digits else 0)
+    while len(parts) < 3:
+        parts.append(0)
+    return tuple(parts)
+
+
+def is_newer(latest, current):
+    """Is `latest` a higher version than `current`?"""
+    return parse_version(latest) > parse_version(current)
+
+
+def is_installed(executable=None):
+    """True only for a frozen exe that has Inno's `unins000.exe` beside it."""
+    if executable is None:
+        if not getattr(sys, "frozen", False):
+            return False
+        executable = sys.executable
+    folder = os.path.dirname(os.path.abspath(os.fspath(executable)))
+    return os.path.isfile(os.path.join(folder, UNINSTALLER_NAME))
+
+
+def sweep_leftovers(temp_dir=None):
+    """Delete only `vcv-update-*-setup.exe` files, ignoring IO errors."""
+    folder = tempfile.gettempdir() if temp_dir is None else os.fspath(temp_dir)
+    try:
+        entries = list(os.scandir(folder))
+    except OSError:
+        return
+    for entry in entries:
+        name = entry.name
+        if not (name.startswith(SETUP_PREFIX) and name.endswith(SETUP_SUFFIX)):
+            continue
+        if len(name) <= len(SETUP_PREFIX) + len(SETUP_SUFFIX):
+            continue
+        try:
+            if not entry.is_file(follow_symlinks=False):
+                continue
+        except OSError:
+            continue
+        try:
+            os.remove(entry.path)
+        except OSError:
+            pass
+
+
+def _digest_hex(value):
+    """GitHub's `sha256:<hex>` (or a bare hex) -> lower-case hex, or None."""
+    if not isinstance(value, str):
+        return None
+    text = value.strip()
+    if text.lower().startswith("sha256:"):
+        text = text[len("sha256:"):]
+    return text.lower() or None
+
+
+def check_latest(current_version=None, opener=None, timeout=10.0):
+    """Fetch the newest release and compare it with `current_version`."""
+    if current_version is None:
+        import version
+        current_version = version.VERSION
+    opener = urllib.request.urlopen if opener is None else opener
+    request = urllib.request.Request(
+        LATEST_RELEASE_URL,
+        headers={"User-Agent": f"VoiceCommands/{current_version}"})
+    try:
+        with opener(request, timeout=timeout) as response:
+            raw = response.read()
+        payload = json.loads(raw.decode("utf-8"))
+        latest_version = payload["tag_name"]
+        assets = payload.get("assets") or []
+        download_url = None
+        sha256 = None
+        for asset in assets:
+            name = asset.get("name") or ""
+            if name.startswith("VoiceCommandsSetup-") and name.endswith(".exe"):
+                download_url = asset["browser_download_url"]
+                sha256 = _digest_hex(asset.get("digest"))
+                break
+        if download_url is None:
+            raise UpdateError(
+                f"release {latest_version} has no VoiceCommandsSetup-*.exe asset")
+        return UpdateInfo(current_version=str(current_version),
+                          latest_version=str(latest_version),
+                          update_available=is_newer(latest_version, current_version),
+                          download_url=download_url,
+                          sha256=sha256,
+                          release_url=payload.get("html_url"))
+    except UpdateError:
+        raise
+    except _NETWORK_ERRORS as exc:
+        raise UpdateError(f"could not check for updates: {exc}") from None
+
+
+def download_installer(url, dest_dir=None, expected_sha256=None, on_progress=None,
+                       opener=None, cancel_event=None, timeout=30.0):
+    """Stream the setup to a temp file, hash it, verify it, return its path."""
+    folder = tempfile.gettempdir() if dest_dir is None else os.fspath(dest_dir)
+    token = os.urandom(8).hex()
+    path = os.path.join(folder, f"{SETUP_PREFIX}{token}{SETUP_SUFFIX}")
+    opener = urllib.request.urlopen if opener is None else opener
+    expected = _digest_hex(expected_sha256)
+    digest = hashlib.sha256()
+    downloaded = 0
+    total = None
+    try:
+        with opener(url, timeout=timeout) as response:
+            headers = getattr(response, "headers", None)
+            raw_length = headers.get("Content-Length") if headers is not None else None
+            try:
+                total = int(raw_length) if raw_length is not None else None
+            except (TypeError, ValueError):
+                total = None
+            with open(path, "wb") as handle:
+                while True:
+                    if cancel_event is not None and cancel_event.is_set():
+                        raise UpdateError("the update download was cancelled")
+                    chunk = response.read(CHUNK_SIZE)
+                    if not chunk:
+                        break
+                    handle.write(chunk)
+                    digest.update(chunk)
+                    downloaded += len(chunk)
+                    if on_progress is not None:
+                        on_progress(downloaded, total)
+    except UpdateError:
+        _remove_quietly(path)
+        raise
+    except _NETWORK_ERRORS as exc:
+        _remove_quietly(path)
+        raise UpdateError(f"could not download the update: {exc}") from None
+    if expected is not None and digest.hexdigest().lower() != expected:
+        _remove_quietly(path)
+        raise UpdateError("the downloaded update failed its checksum check")
+    return path
+
+
+def _remove_quietly(path):
+    try:
+        os.remove(path)
+    except OSError:
+        pass
+
+
+class STARTUPINFOW(ctypes.Structure):
+    _fields_ = [("cb", wintypes.DWORD),
+                ("lpReserved", wintypes.LPWSTR),
+                ("lpDesktop", wintypes.LPWSTR),
+                ("lpTitle", wintypes.LPWSTR),
+                ("dwX", wintypes.DWORD),
+                ("dwY", wintypes.DWORD),
+                ("dwXSize", wintypes.DWORD),
+                ("dwYSize", wintypes.DWORD),
+                ("dwXCountChars", wintypes.DWORD),
+                ("dwYCountChars", wintypes.DWORD),
+                ("dwFillAttribute", wintypes.DWORD),
+                ("dwFlags", wintypes.DWORD),
+                ("wShowWindow", wintypes.WORD),
+                ("cbReserved2", wintypes.WORD),
+                ("lpReserved2", ctypes.c_void_p),
+                ("hStdInput", wintypes.HANDLE),
+                ("hStdOutput", wintypes.HANDLE),
+                ("hStdError", wintypes.HANDLE)]
+
+
+class PROCESS_INFORMATION(ctypes.Structure):
+    _fields_ = [("hProcess", wintypes.HANDLE),
+                ("hThread", wintypes.HANDLE),
+                ("dwProcessId", wintypes.DWORD),
+                ("dwThreadId", wintypes.DWORD)]
+
+
+def build_command_line(setup_path, args=INSTALLER_ARGS):
+    """Quote the setup path and append its arguments."""
+    return " ".join([f'"{os.fspath(setup_path)}"', *args])
+
+
+class SuspendedProcess:
+    """A Win32 process started with CREATE_SUSPENDED, then resumed or killed."""
+
+    CREATE_SUSPENDED = CREATE_SUSPENDED
+
+    def __init__(self, kernel32, process_handle, thread_handle):
+        self._kernel32 = kernel32
+        self._process_handle = process_handle
+        self._thread_handle = thread_handle
+        self._resumed = False
+
+    @classmethod
+    def create(cls, setup_path, args=INSTALLER_ARGS):
+        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
+        kernel32.CreateProcessW.restype = wintypes.BOOL
+        kernel32.CreateProcessW.argtypes = [
+            wintypes.LPCWSTR, wintypes.LPWSTR, ctypes.c_void_p, ctypes.c_void_p,
+            wintypes.BOOL, wintypes.DWORD, ctypes.c_void_p, wintypes.LPCWSTR,
+            ctypes.POINTER(STARTUPINFOW), ctypes.POINTER(PROCESS_INFORMATION)]
+        kernel32.ResumeThread.restype = wintypes.DWORD
+        kernel32.ResumeThread.argtypes = [wintypes.HANDLE]
+        kernel32.TerminateProcess.restype = wintypes.BOOL
+        kernel32.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
+        kernel32.CloseHandle.restype = wintypes.BOOL
+        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
+
+        command_line = ctypes.create_unicode_buffer(
+            build_command_line(setup_path, args))
+        startup = STARTUPINFOW()
+        startup.cb = ctypes.sizeof(STARTUPINFOW)
+        info = PROCESS_INFORMATION()
+        created = kernel32.CreateProcessW(
+            None, command_line, None, None, False, CREATE_SUSPENDED, None, None,
+            ctypes.byref(startup), ctypes.byref(info))
+        if not created:
+            error = ctypes.get_last_error()
+            raise UpdateError(
+                f"could not start the installer (WinError {error})")
+        return cls(kernel32, info.hProcess, info.hThread)
+
+    def resume(self):
+        """Resume the suspended setup; on failure terminate and close it."""
+        if self._thread_handle is None:
+            raise UpdateError("the installer process is not running")
+        previous = self._kernel32.ResumeThread(self._thread_handle)
+        if previous == 0xFFFFFFFF:
+            error = ctypes.get_last_error()
+            self.terminate()
+            raise UpdateError(
+                f"could not resume the installer (WinError {error})")
+        self._resumed = True
+        self._close_handles()
+
+    def terminate(self):
+        """Kill the installer (if still alive) and close both handles."""
+        if self._process_handle is not None:
+            try:
+                self._kernel32.TerminateProcess(self._process_handle, 1)
+            except Exception:                # noqa: BLE001 - cleanup is best effort
+                pass
+        self._close_handles()
+
+    def close(self):
+        """Release the process: terminate it if it was never resumed."""
+        if not self._resumed:
+            self.terminate()
+        else:
+            self._close_handles()
+
+    def _close_handles(self):
+        for attribute in ("_thread_handle", "_process_handle"):
+            handle = getattr(self, attribute)
+            if handle is not None:
+                try:
+                    self._kernel32.CloseHandle(handle)
+                except Exception:            # noqa: BLE001 - cleanup is best effort
+                    pass
+                setattr(self, attribute, None)
+
+    def __del__(self):
+        try:
+            self.close()
+        except Exception:                    # noqa: BLE001 - never raise in __del__
+            pass
+
+
+def launch_update(setup_path, teardown=None, exit_fn=None, process_factory=None,
+                  teardown_timeout=8.0):
+    """Create the setup suspended, tear the app down, resume it, then exit."""
+    if process_factory is None:
+        process_factory = SuspendedProcess.create
+    if exit_fn is None:
+        exit_fn = os._exit
+    try:
+        process = process_factory(setup_path, INSTALLER_ARGS)
+    except AssertionError:
+        raise
+    except UpdateError:
+        raise
+    except Exception as exc:                 # noqa: BLE001 - e.g. antivirus refused
+        raise UpdateError(f"could not start the installer: {exc}") from None
+
+    if teardown is not None:
+        def run_teardown():
+            try:
+                teardown()
+            except Exception:                # noqa: BLE001 - never block the update
+                pass
+
+        thread = threading.Thread(target=run_teardown, name="vcv-update-teardown",
+                                  daemon=True)
+        thread.start()
+        thread.join(timeout=teardown_timeout)
+
+    process.resume()
+    exit_fn(0)
+    return process
```

## Gate 1 decision (Architect)

APPROVE — solid, measured plan; re-scoped per L63 to register `updater` in `self_test.py` and `tests/test_packaging.py`.

AMENDED SCOPE: `updater.py` (new), `installer/VoiceCommands.iss`, `controller.py`, `app.py`, `self_test.py` (`_check_imports` only), `tests/test_packaging.py` (`PRODUCT_MODULES` and `LOCAL_MODULES` only), `tests/conftest.py`, `tests/test_self_update_core.py` (new). Do NOT touch `window.py`, `settings.py`, `listener.py`, `actions.py`, `tray.py`, `CLAUDE.md`, or `.forge/**`.

Builder notes:
1. **Network & process test guards (`tests/conftest.py`, `updater.py`, `controller.py`)**:
   - Keep `tests/conftest.py`'s `urllib.request.urlopen` autouse guard raise-only (`AssertionError`, no teardown touched-list) so the 4 in-process `app.main()` tests stay green.
   - In `updater.check_latest()` and `updater.download_installer()`, catch concrete network/HTTP/IO/parse errors (`OSError`, `urllib.error.URLError`, `http.client.HTTPException`, `json.JSONDecodeError`, `ValueError`, `KeyError`, `TypeError`) and wrap them in `UpdateError` — do **not** swallow `AssertionError`, so direct calls without `opener=` fail loudly on the guard.
   - In `controller.py`, the `vcv-update` worker catches `Exception` (so `silent=True` in the 4 `app.main()` tests quietly resets to `status="idle"`, `message=""` with no unhandled thread traceback).
   - Put the `updater.SuspendedProcess.create` autouse guard in `tests/conftest.py` (using `try: import updater except ImportError:` so fail-before still loads) so future UI tests (`v3-26`) are protected too; keep the `os._exit` autouse guard in `tests/test_self_update_core.py` and include canary assertions for the guards.
2. **Win32 `CreateProcessW` / `SuspendedProcess` details (`updater.py`)**:
   - Load `ctypes.WinDLL("kernel32", use_last_error=True)` and declare explicit `argtypes` / `restype` using `ctypes.wintypes` (`HANDLE`, `DWORD`, `BOOL`, `LPWSTR`, `LPVOID`) so 64-bit handles are never truncated.
   - Set `STARTUPINFOW.cb = ctypes.sizeof(STARTUPINFOW)` and pass a mutable `ctypes.create_unicode_buffer(cmdline)` for `lpCommandLine` (Win32 `CreateProcessW` may modify the buffer in place).
   - `build_command_line(setup_path, args=INSTALLER_ARGS)` must always quote `setup_path` and append `args`.
   - Check `ResumeThread(...) == 0xFFFFFFFF` (`(DWORD)-1`) for error; on failed resume or unresumed cleanup, call `TerminateProcess` and close both `hThread` and `hProcess` idempotently; after a successful resume, still close both handles.
   - Cite official docs for `CreateProcessW`, `CREATE_SUSPENDED`, `ResumeThread`, `TerminateProcess`, `CloseHandle`, and Inno `ParamCount`/`ParamStr`.
3. **`is_installed` & `sweep_leftovers` (`updater.py`)**:
   - `is_installed(executable=None)`: when `executable is None`, require `bool(getattr(sys, "frozen", False))` AND `unins000.exe` beside `sys.executable`; when an explicit `executable` path is passed, check `unins000.exe` beside that path without requiring `sys.frozen` so tests can verify both branches.
   - `sweep_leftovers(temp_dir=None)`: remove only regular files matching `vcv-update-*-setup.exe` (non-empty token between prefix and suffix, skip directories/symlinks), ignoring `OSError`.
4. **Concurrency & teardown safety (`controller.py`, `updater.py`)**:
   - Keep `_update_lock` leaf-most (never hold it while invoking `update_checker`, `update_downloader`, `update_launcher`, `teardown`, or `exit()`). Initialize/refresh `can_install` in `__init__` / `check_for_update` / `install_update` so `snapshot()` performs no filesystem I/O.
   - In `controller.install_update()`, check `self._closed` / cancel event **after** download completes and **before** calling `update_launcher` so an `exit()` during download never launches the setup.
   - In `updater.launch_update()`, run `teardown()` inside a `try/except Exception` on its bounded daemon thread (`teardown_timeout`), then resume and call `exit_fn(0)` (default resolved at call time to `os._exit`).
   - In `controller.exit()`, set the update cancel event and skip joining `_update_thread` when `current is update_thread` OR update `status == "installing"` (avoids the 2 s join deadlock with `launch_update`'s teardown thread).
5. **Installer & self-test preservation**:
   - In `installer/VoiceCommands.iss`, leave the existing `skipifsilent` `[Run]` line and the 3 `QuitRunningInstance();` occurrences untouched (`tests/test_installer.py` pins them verbatim).
   - Never edit `CLAUDE.md` or `.forge/**`; put any documentation updates under `DOCS FOR ARCHITECT`.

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