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

ITEM: v1-03 exe startup — "Start with Windows" switch inside the app (HKCU Run key → VoiceCommands.exe); remove Start.bat, Start-Console.bat, Enable-Startup.bat, Disable-Startup.bat; the app removes the old Startup VBS
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Design intake I9 ("everything moves to the exe no start bat"), I10 (per-user app layout, "approved") + Roadmap v1.3
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The user decided the .exe (v1-02) replaces the batch files. Today autostart is a VBS in the Startup folder that runs
`Start.bat /hidden`, and `Start.bat` needs Python + pip. With the .exe there is nothing to install, so the batch files
go, and autostart must point at the .exe.

FACTS (measured by the Architect, 2026-12-05):
- v1-02 is accepted: `py -3 build_exe.py` builds `dist\VoiceCommands\VoiceCommands.exe` (177 MB, ~30 s);
  `listener.app_dir()` / `resolve_model_path()` exist; `self_test.py` runs before the lock.
- The Architect will install the build to `%LOCALAPPDATA%\Programs\VoiceCommands\` (user I10) and start it from there,
  so the Run key must hold the path of the RUNNING exe, whatever folder it is in.
- The user's real Startup VBS today runs `<repo>\Start.bat /hidden` with window style 0.

DESIGN (binding):
1. New `autostart.py`: `is_enabled()`, `enable(exe_path)`, `disable()` on the registry value
   `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, name `VoiceCommands`, data = the quoted absolute
   path of the RUNNING .exe (`sys.executable` when frozen). Use the stdlib `winreg` (cite the Python docs and the
   Microsoft "Run and RunOnce Registry Keys" page). No admin needed. Every function takes an optional key path / value
   name so tests use a TEST-ONLY key under `HKCU\Software\VoiceCommandsTest\...` and never touch the real Run key.
2. From source (not frozen) the switch is shown DISABLED with the reason "available in VoiceCommands.exe" — a Run key
   must never point at python.exe/app.py.
3. UI: a "Start with Windows" checkbox in the tray menu (checked = enabled) and a switch in the window (Commands tab
   footer or a small "App" section). Both follow the real registry state after every change and after app start
   (L19). Registry calls are fast but run in the controller/a worker, never blocking the Tk thread > 100 ms (L31).
4. Migration of the old autostart: at app start (frozen only), if
   `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs` exists AND its text references
   `Start.bat`, delete it and enable the Run key for this .exe, once; log one line to the Status tab ("moved autostart
   to VoiceCommands.exe"). Any other VBS content is left alone with a warning. The Startup folder path is injectable
   for tests.
5. Remove `Start.bat`, `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat` and their tests; update
   `requirements*.txt` only if needed for development; `BUILD.md` (v1-02) gains "Start with Windows" and "run from
   source: `py -3 app.py`" lines.

TESTS (never the real Run key, never the real Startup folder, never start the .exe in normal mode):
- enable/disable/is_enabled round trip on the test-only key; enable writes the quoted path; disable on a missing value
  is a no-op;
- from source: the switch/menu item is disabled with the reason; enable() refuses a non-frozen path;
- migration: tmp Startup folder with a VBS referencing Start.bat → VBS deleted, test key enabled, one status line; a
  VBS without Start.bat → kept + warning; no VBS → nothing;
- tray checkbox and window switch follow the registry after toggling from either side (L19);
- `self_test.py` gains an `autostart` check (module imports; `is_enabled()` on the REAL Run key is READ-only and
  reported, never written); the slow build test from v1-02 still passes and the built exe's `--self-test` reports the
  autostart check OK (run once by the builder, output in the result);
- REGRESSION: the migration test (pre-fix has no migration).

OUT OF SCOPE: an installer, an uninstaller, Start-menu shortcuts, code signing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected). The ARCHITECT (not a role) performs the real migration on the user's PC
after accept.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27–L35): never write the real `...\CurrentVersion\Run` key or the real Startup folder; delete the test-only
registry key at the end of every test; never show a window or dialog on the desktop; never start app.py or the .exe in
normal mode (the user's tray app holds the lock); never open the real mic or send real keys.

## Builder diff (ee01f7d0de648f0e0e19efce33e7af623a4610f0..d59119cc2ca91543a1076efa0f241f858884b7a0)

```
diff --git a/.gitignore b/.gitignore
index fcb4e1a..33d4aaa 100644
--- a/.gitignore
+++ b/.gitignore
@@ -1,10 +1,9 @@
 .forge/runner.local.json
 
-# Vosk model (Start.bat downloads it)
+# Vosk model (~40 MB, downloaded once; see BUILD.md)
 vosk-model-small-en-us-0.15/
 __pycache__/
 .pytest_cache/
-start-error.log
 
 # build_exe.py output (PyInstaller)
 build/
diff --git a/controller.py b/controller.py
index d21bc06..4fe2c7b 100644
--- a/controller.py
+++ b/controller.py
@@ -116,6 +116,10 @@ class AppController:
         # The migration's one status line ("moved autostart to ..."): a field,
         # never `warnings`, because _start_locked() clears those on every start.
         self.autostart_message = None
+        # The last failed/refused Run-key write ("could not change ..."): the UI
+        # shows it next to the switch, otherwise a refused write looked like a
+        # click that simply did nothing (audit v1-03, minor 3).
+        self.autostart_problem = None
         self._subscribers = []
         self._toggle_lock = threading.Lock()   # one start/stop at a time
         self._run_lock = threading.Lock()      # guards _listener / listening / settings
@@ -204,6 +208,10 @@ class AppController:
             message = AUTOSTART_FAILED.format(error=exc)
         else:
             message = None
+        # Stored BEFORE refresh_autostart() notifies, so the paint that reverts
+        # the switch also explains why (a later success clears it).
+        with self._run_lock:
+            self.autostart_problem = message
         self.refresh_autostart()
         return message is None, message
 
@@ -626,6 +634,7 @@ class AppController:
                     "autostart_enabled": self.autostart_enabled,
                     "autostart_available": self.autostart_available,
                     "autostart_reason": self.autostart_reason,
+                    "autostart_problem": self.autostart_problem,
                     "autostart_message": self.autostart_message}
 
     def _notify(self):
diff --git a/tests/conftest.py b/tests/conftest.py
index f816f8b..f9daf7f 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -54,6 +54,7 @@ TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_i
 # `HKCU\Software\VoiceCommandsTest\...` (autostart.py takes key_path /
 # value_name), and a tmp folder for the old Startup .vbs.
 REAL_RUN_KEYS = ("currentversion\\run", "currentversion\\runonce")
+CHILD_KEY_WRITES = ("DeleteKey", "DeleteKeyEx")   # these NAME the key they write
 
 
 def real_startup_folder():
@@ -90,6 +91,10 @@ def no_real_autostart(monkeypatch):
     OpenKey/CreateKeyEx are remembered (and kept alive, so their identity cannot
     be reused), so a write is allowed only through a handle the guard itself
     opened for a non-Run key; a write straight on HKEY_CURRENT_USER is refused.
+    A DeleteKey/DeleteKeyEx NAMES the child key, so the name is checked too
+    (an ancestor handle such as the Software key plus the real Run key would
+    otherwise slip through), and open()/rmtree()/move() inside the real
+    Startup folder are refused as well (audit v1-03, minor 2).
     """
     import winreg
 
@@ -105,13 +110,21 @@ def no_real_autostart(monkeypatch):
             return handle
         return wrapper
 
-    def guarded_write(original):
+    def guarded_write(original, name):
         def wrapper(key, *args, **kwargs):
             sub_key = opened.get(id(key))
             if sub_key is None:
                 raise AssertionError(
                     "a test wrote the registry through a handle the guard did "
                     "not open (an autostart test must pass its own key_path)")
+            if name in CHILD_KEY_WRITES:
+                # DeleteKey/DeleteKeyEx name the CHILD key, so a handle on a
+                # harmless ancestor (HKCU\Software) plus the real Run key as the
+                # name would delete the real key unguarded.
+                child = args[0] if args else kwargs.get("sub_key")
+                if _is_real_run_key(child):
+                    raise AssertionError(
+                        f"a test deleted the real autostart key: {child}")
             if _is_real_run_key(sub_key):
                 raise AssertionError(
                     f"a test wrote the real autostart key: {sub_key}")
@@ -135,15 +148,40 @@ def no_real_autostart(monkeypatch):
             return original(src, dst, *args, **kwargs)
         return wrapper
 
+    def guarded_open(original):
+        def wrapper(file, mode="r", *args, **kwargs):
+            writing = any(flag in str(mode) for flag in "wax+")
+            if writing and _is_real_startup_path(file, folder):
+                raise AssertionError(
+                    f"a test wrote the real Startup folder: {file}")
+            return original(file, mode, *args, **kwargs)
+        return wrapper
+
+    def guarded_tree(original):
+        def wrapper(path, *args, **kwargs):
+            if _is_real_startup_path(path, folder):
+                raise AssertionError(
+                    f"a test wrote the real Startup folder: {path}")
+            return original(path, *args, **kwargs)
+        return wrapper
+
     for name in ("OpenKey", "CreateKey", "CreateKeyEx"):
         monkeypatch.setattr(winreg, name, tracked(getattr(winreg, name)))
     for name in ("SetValue", "SetValueEx", "DeleteValue", "DeleteKey",
                  "DeleteKeyEx"):
-        monkeypatch.setattr(winreg, name, guarded_write(getattr(winreg, name)))
+        monkeypatch.setattr(winreg, name,
+                            guarded_write(getattr(winreg, name), name))
     for name in ("remove", "unlink"):
         monkeypatch.setattr(os, name, guarded_remove(getattr(os, name)))
     for name in ("rename", "replace"):
         monkeypatch.setattr(os, name, guarded_relocate(getattr(os, name)))
+    import builtins
+    import io
+    import shutil
+    for module in (builtins, io):
+        monkeypatch.setattr(module, "open", guarded_open(module.open))
+    monkeypatch.setattr(shutil, "rmtree", guarded_tree(shutil.rmtree))
+    monkeypatch.setattr(shutil, "move", guarded_relocate(shutil.move))
     yield
 
 
diff --git a/tests/test_app.py b/tests/test_app.py
index 6407169..87a6d2e 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -9,6 +9,7 @@ them the test fails as an assertion ("not built yet"), never as a load error.
 """
 
 import json
+import sys
 import threading
 
 import app_helpers
@@ -169,3 +170,63 @@ def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
     assert window._closed is True
     assert app_helpers.dispatcher_threads() == []
     assert app_helpers.listener_threads() == []
+
+
+def test_app_main_migrates_the_old_start_bat_vbs_V103_REG(
+        autostart_test_key, tmp_path, unique_lock_name, monkeypatch):
+    """REGRESSION: V103_REG - app.main() itself moves the old Startup .vbs.
+
+    The migration has exactly ONE production caller: `app.main()` calls
+    `controller.migrate_autostart()` after the controller exists and before the
+    tray and the window do. Nothing else in the suite fails if that call is
+    deleted (audit v1-03: the item's headline behaviour would regress silently),
+    so this test drives the REAL `app.main()` with a frozen build, a tmp Startup
+    folder and a throwaway Run key, then asserts the artifacts: the .vbs is gone,
+    the Run value points at the running .exe and the status line is kept.
+
+    Only `frozen` is a declared seam; everything else is the production code.
+    """
+    app = app_helpers.tray_module("app")
+    autostart = app_helpers.tray_module("autostart")
+    folder = tmp_path / "Startup"
+    folder.mkdir()
+    vbs = folder / "DiscordClipVoice.vbs"
+    vbs.write_text('CreateObject("WScript.Shell").Run """C:\\\\repo\\\\Start.bat"" '
+                   '/hidden", 0, False\r\n', encoding="utf-8")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    monkeypatch.setattr(autostart, "startup_folder", lambda: str(folder))
+    monkeypatch.setattr(autostart, "RUN_KEY", autostart_test_key)
+    controllers = []
+    real_controller = app.AppController
+
+    def make_controller():
+        """The REAL AppController, its Run key taken from the patched RUN_KEY."""
+        made = real_controller()
+        controllers.append(made)
+        return made
+
+    class RecordingTray:
+        """No icon in the user's tray: run() only schedules the Exit click."""
+
+        def __init__(self, controller, on_exit=None, on_open=None):
+            self.controller = controller
+            self.on_exit = on_exit
+            self.on_open = on_open
+
+        def run(self):
+            threading.Timer(0.2, self.on_exit).start()
+
+        def stop(self):
+            pass
+
+    monkeypatch.setattr(app, "AppController", make_controller)
+    monkeypatch.setattr(app, "TrayIcon", RecordingTray)
+
+    code = app.main(start_listening=False, lock_name=unique_lock_name)
+
+    assert code == 0
+    assert controllers, "app.main() did not build the controller"
+    assert not vbs.exists(), "app.main() never migrated the old Startup .vbs"
+    assert autostart.read_value(autostart_test_key) == f'"{sys.executable}"'
+    assert controllers[0].snapshot()["autostart_message"] == (
+        "moved autostart to VoiceCommands.exe")
diff --git a/tests/test_autostart.py b/tests/test_autostart.py
index db24f66..46942c7 100644
--- a/tests/test_autostart.py
+++ b/tests/test_autostart.py
@@ -15,6 +15,7 @@ Measured on this PC (winreg, not elevated): CreateKeyEx + SetValueEx round-trips
 
 import os
 import sys
+import types
 import winreg
 
 import pytest
@@ -96,9 +97,9 @@ def test_from_source_the_switch_is_unavailable_and_enable_refuses(
 
 # ---- the migration -------------------------------------------------------
 
-def test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG(
+def test_migration_moves_the_start_bat_vbs_to_the_run_key(
         autostart_test_key, tmp_path):
-    """REGRESSION: V103_REG - the app moves the old Start.bat autostart to the Run key.
+    """The migration writes the Run value for this .exe and deletes the .vbs.
 
     Before v1-03 the login entry was a Startup-folder .vbs that ran Start.bat and
     nothing in the app looked at the Run key: the .vbs stayed and no value was
@@ -177,6 +178,50 @@ def test_a_failed_write_keeps_the_vbs(autostart_test_key, tmp_path, monkeypatch)
     assert "could not enable" in message
 
 
+def test_an_unreadable_vbs_is_reported_and_the_key_stays_untouched(
+        autostart_test_key, tmp_path, monkeypatch):
+    """The read can fail (a locked file): keep it, write nothing, say why."""
+    autostart = app_helpers.tray_module("autostart")
+    folder, vbs = make_vbs(tmp_path)
+
+    def refuse(*args, **kwargs):
+        raise OSError("locked by another program")
+
+    # autostart.py's module-level `open` shadows the builtin for one test.
+    monkeypatch.setattr(autostart, "open", refuse, raising=False)
+
+    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert changed is False
+    assert "could not read" in message and "locked by another program" in message
+    assert vbs.exists(), "an unreadable script is never deleted"
+    assert autostart.read_value(autostart_test_key) is None
+
+
+def test_a_vbs_that_cannot_be_removed_keeps_the_run_value(
+        autostart_test_key, tmp_path, monkeypatch):
+    """Enable succeeded but the delete failed: autostart still works via the key."""
+    autostart = app_helpers.tray_module("autostart")
+    folder, vbs = make_vbs(tmp_path)
+
+    def refuse(path, *args, **kwargs):
+        raise OSError("access denied")
+
+    # autostart's own `os` object is replaced, so the suite-wide guard on
+    # os.remove stays installed for every other path.
+    monkeypatch.setattr(autostart, "os", types.SimpleNamespace(
+        path=os.path, remove=refuse))
+
+    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert changed is True
+    assert "could not be removed" in message and "access denied" in message
+    assert vbs.exists()
+    assert autostart.read_value(autostart_test_key) == f'"{EXE}"'
+
+
 def test_the_tray_item_follows_the_registry_both_ways(autostart_test_key, tmp_path,
                                                      model, monkeypatch):
     """L19: the menu's checked state is read from the controller, never cached."""
@@ -210,6 +255,35 @@ def test_the_tray_item_follows_the_registry_both_ways(autostart_test_key, tmp_pa
         controller.exit()
 
 
+def test_a_failed_write_says_why_and_clears_on_the_next_success(
+        autostart_test_key, tmp_path, model, monkeypatch):
+    """Minor 3: a refused/failed write is not silent, and a success clears it."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    controller.refresh_autostart()
+
+    def refuse(**kwargs):
+        raise OSError("access denied")
+
+    monkeypatch.setattr(autostart, "enable", refuse)
+    try:
+        ok, message = controller.set_autostart(True)
+        assert ok is False
+        assert "access denied" in message
+        snapshot = controller.snapshot()
+        assert snapshot["autostart_enabled"] is False, "the registry is the truth"
+        assert snapshot["autostart_problem"] == message
+
+        ok, message = controller.set_autostart(False)     # disable still works
+        assert (ok, message) == (True, None)
+        assert controller.snapshot()["autostart_problem"] is None
+    finally:
+        controller.exit()
+
+
 # ---- the controller's one status line (N3) --------------------------------
 
 def test_the_migration_line_survives_a_listener_restart(autostart_test_key, tmp_path,
@@ -264,3 +338,30 @@ def test_the_guard_refuses_a_write_to_the_real_startup_folder():
         os.remove(target)
     with pytest.raises(AssertionError):
         os.rename(target, target + ".moved")
+
+def test_the_guard_checks_the_key_name_a_deletekey_names():
+    """N4 is literal: an ancestor handle + the real Run key NAME is refused too.
+
+    Without the name check `DeleteKey(<handle at HKCU\\Software>, <the real Run
+    key>)` deletes the real key while the opened handle itself looks harmless.
+    """
+    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Software", 0,
+                        winreg.KEY_READ) as key:
+        with pytest.raises(AssertionError):
+            winreg.DeleteKey(key, r"Microsoft\Windows\CurrentVersion\Run")
+
+
+def test_the_guard_refuses_a_file_write_in_the_real_startup_folder():
+    """N4: open() and rmtree() inside the real Startup folder trip the guard.
+
+    The paths only ever exist for the guard, so a broken guard cannot damage the
+    user's Startup folder: the folder itself is a directory (open() would raise,
+    never create) and the rmtree target does not exist.
+    """
+    import shutil
+
+    real = conftest.real_startup_folder()
+    with pytest.raises(AssertionError):
+        open(real, "w")                     # without the guard: a real OSError
+    with pytest.raises(AssertionError):
+        shutil.rmtree(os.path.join(real, "no-such-dir-v1-03"))
diff --git a/tests/test_window.py b/tests/test_window.py
index d3fa50c..a5064f8 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -486,6 +486,64 @@ def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, wi
         window.root.winfo_exists()
 
 
+def test_the_switch_reason_names_another_copy(autostart_test_key, tmp_path, model,
+                                             windows, monkeypatch):
+    """N1: a value that points at another copy shows unchecked and names it."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    other = r"D:\old\VoiceCommands.exe"
+    autostart.enable(exe_path=other, key_path=autostart_test_key)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    controller.refresh_autostart()
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        window.drain()
+
+        assert window.autostart_switch.get() == 0
+        text = window.autostart_reason_label.cget("text")
+        assert "points at another copy" in text
+        assert other in text
+    finally:
+        controller.exit()
+
+
+def test_a_failed_write_shows_why_next_to_the_switch(autostart_test_key, tmp_path,
+                                                     model, windows, monkeypatch):
+    """Minor 3: the window explains a write that reverted the switch."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+
+    def refuse(**kwargs):
+        raise OSError("access denied")
+
+    monkeypatch.setattr(autostart, "enable", refuse)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    controller.refresh_autostart()
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        window.drain()
+        assert window.autostart_switch.get() == 0
+
+        window.autostart_switch.toggle()          # what a real click runs
+
+        def explained():
+            window.drain()
+            text = window.autostart_reason_label.cget("text")
+            return "could not change Start with Windows" in text
+
+        assert app_helpers.wait_until(explained, timeout=5), "the failure is silent"
+        assert "access denied" in window.autostart_reason_label.cget("text")
+        assert window.autostart_switch.get() == 0, "the switch follows the registry"
+    finally:
+        controller.exit()
+
+
 # ---- the App section: Start with Windows ----------------------------------
 
 def test_the_autostart_switch_follows_the_registry_both_ways(
diff --git a/window.py b/window.py
index 7babc89..0b47be2 100644
--- a/window.py
+++ b/window.py
@@ -72,6 +72,7 @@ import tkinter
 
 import customtkinter as ctk
 
+import autostart
 import settings
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 from listener import input_device_names, unknown_words
@@ -122,7 +123,7 @@ MIC_UNREADABLE = "could not read the microphones: {}"
 
 # The App section (v1-03): the real HKCU Run key, so it needs a frozen build.
 AUTOSTART_TITLE = "Start with Windows"
-AUTOSTART_UNAVAILABLE = "available in VoiceCommands.exe"
+AUTOSTART_UNAVAILABLE = autostart.AVAILABLE_IN_EXE   # ONE copy of the user string
 
 
 class StatusWindow:
@@ -818,6 +819,9 @@ class StatusWindow:
         self._assert_main_thread()
         available = snapshot["autostart_available"]
         reason = snapshot["autostart_reason"] if available else AUTOSTART_UNAVAILABLE
+        # A refused or failed write reverts the switch; say why (v1-03 minor 3).
+        if snapshot["autostart_problem"]:
+            reason = snapshot["autostart_problem"]
         if self._rendered.get("autostart_reason") != reason:
             self._rendered["autostart_reason"] = reason
             self.autostart_reason_label.configure(text=reason)
```

## Gate 1 decision (Architect)

APPROVE — with conditions N1–N5 below; the item scope is unchanged.

N1 (answer to the investigator's question): `is_enabled()` returns True only when the Run value exists AND its unquoted path equals the running exe's path. Compare with `os.path.normcase(os.path.abspath(...))`. A value that points at a different path shows unchecked, and the reason label says "points at another copy: <path>". `enable()` overwrites that value with the running exe's path. The app never re-points the value on its own at start. Only the migration writes the value without a user action. From source, the switch stays disabled, and the checkmark only shows whether the value exists.

N2 (tray refresh): `tray.py:21-25` forbids `update_menu()` from a foreign thread. Do not add that call unless the builder shows from the pystray 0.19.5 source that the call cannot destroy an HMENU that `TrackPopupMenuEx` is using. Cite file:line for that proof. Without that proof, keep the docstring rule. A window-side toggle then shows in the tray after the next tray action, the same as "Listening" today. Report this limit in the result under DOCS FOR ARCHITECT. Either way, rewrite the `tray.py` docstring so it matches the code.

N3 (migration): Enable the Run value first, then delete the VBS. If the write fails, keep the VBS and add a warning. Store the status line in a field that survives the listener restart, not in `warnings` (`controller.py:187` clears that list). `self_test` never runs the migration.

N4 (safety): The autouse conftest guard must fail any write to `...\CurrentVersion\Run` and any write under the real Startup folder. Test it with one test that proves the guard trips. Read the real Run key only in `self_test`'s read-only check.

N5 (sequence for the Architect, not the builder): The VBS still runs `<repo>\Start.bat` until the migration runs. Merging this item to `dev` removes Start.bat, so the next login would fail. Install the exe and run the migration right after accept, before any logout.

Recommendation: Run the builder with N1–N5. The auditor must check N2 and the conftest guard first.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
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
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)
- L36 A measured number in a result names its conditions (model loaded? listening? cold/warm). Never use
  `start`/GUI or a real Start.bat run in a role (old L27/L29, archived). (spot check v0-05)
- L37 Audio on this PC: only MME (and DirectSound) accept 16000 Hz/1 ch/int16; WASAPI and WDM-KS refuse. MME cuts
  device names to 31 chars; one mic appears on 4 host APIs, so look names up on MME only. `import sounddevice` costs
  ~237 ms (Pa_Initialize) — never import it lazily in a Tk callback. Hot-plug needs `sd._terminate()`+`_initialize()`
  with no open stream. (v1-01b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L40 PyInstaller 6 onedir: `--add-data` lands in `_internal/`, never beside the .exe (the model is copied post-build).
  `--collect-all vosk` pulls tqdm → pandas/scipy (267 MB): exclude them (177 MB with the model). A `--windowed` exe has
  `sys.stdout = None`: the self-test's evidence is its `--report` file. Build: `py -3 build_exe.py` (~30 s). (v1-02)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)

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