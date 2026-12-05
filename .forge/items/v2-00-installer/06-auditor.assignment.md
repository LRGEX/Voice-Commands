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

ITEM: v2-00 installer — an Inno Setup per-user installer (`VoiceCommandsSetup-<version>.exe`) with a Start-menu shortcut and an Apps & features uninstall entry; install/upgrade/uninstall close the running app cleanly; uninstall removes autostart and asks whether to keep the settings
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v2.0 + Design intake I10 (per-user app layout), I12 ("first stage is the installer"), I14 (full auto, "approve anything necessary")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app is installed by hand (the Architect copied `dist\VoiceCommands` to `%LOCALAPPDATA%\Programs\VoiceCommands`
and made the Start-menu shortcut). There is no uninstall entry, no version, and nothing closes a running app before
files are replaced or removed.

FACTS (measured by the Architect, 2026-12-05):
- Inno Setup 6.7.3 is installed per-user: `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe` (not on PATH).
- `py -3 build_exe.py` builds `dist\VoiceCommands\` (177 MB, ~30 s); `VoiceCommands.exe --self-test` exists.
- The running app holds the named mutex `Local\VoiceCommands.Listener` (instance_lock.py). Its "Start with Windows" is
  the HKCU Run value `VoiceCommands` (autostart.py). Settings: `%APPDATA%\VoiceCommands\settings.json`.
- The user's app runs NOW from `%LOCALAPPDATA%\Programs\VoiceCommands\VoiceCommands.exe` (manual install).

DESIGN (binding):
1. App version: one constant (e.g. `version.py: VERSION = "2.0.0"`) used by the installer, the window footer/About
   later (v2.4), and `--self-test`'s report header.
2. Graceful quit: `VoiceCommands.exe --quit` asks a RUNNING instance to exit cleanly (e.g. a named event the app waits
   on in a small thread → the normal Exit path: listener joined, Tk destroyed on the main thread (L22), tray stopped,
   lock released) and returns 0 when it is gone (or 0 at once when none runs). Cite the Win32 docs for the event
   calls. Never call Tk from that thread.
3. `installer\VoiceCommands.iss`: AppId = one fixed GUID; AppName "Voice Commands"; AppVersion from version.py (pass
   it with ISCC `/D`); `PrivilegesRequired=lowest`; DefaultDirName `{localappdata}\Programs\VoiceCommands`; source =
   `dist\VoiceCommands\*` (recursesubdirs); Start-menu shortcut "Voice Commands" in `{userprograms}`; optional desktop
   icon task (unchecked); finish page "Launch Voice Commands" (postinstall, nowait, skipifsilent); UninstallDisplayIcon
   = the exe. Output `dist\VoiceCommandsSetup-<version>.exe`.
4. Before install/upgrade and before uninstall, the installer runs `VoiceCommands.exe --quit` from the install dir if
   it exists (wait up to 10 s), so no file is in use. Cite the Inno docs for `[Code]` / `PrepareToInstall` /
   `CurUninstallStepChanged` or `[UninstallRun]` (whichever is used).
5. Uninstall removes the HKCU Run value `VoiceCommands` (only that value; leave every other Run value alone — L42),
   removes the shortcuts and the install dir, and asks "Also delete your settings?" (default No). A silent uninstall
   (`/SILENT` / `/VERYSILENT`) keeps the settings.
6. `build_installer.py`: runs `build_exe.py`, then ISCC with the version, prints the setup path + size. `BUILD.md`
   gains the installer section.

TESTS:
- fast (default suite): `--quit` with no running instance → exit 0 quickly; `--quit` against a running test instance
  (test-unique mutex/event names, listening OFF, no window shown, no tray `run()` — reuse the v0-04 test seams) → the
  instance exits through the normal Exit path within 5 s; the .iss text holds the binding settings (parse it); the
  version is the same in version.py, the .iss /D call and the self-test header.
- slow (`-m slow`, `VCV_BUILD_TEST=1`): build the exe + the setup into tmp; run the setup SILENTLY into a tmp `/DIR=`
  with `/CURRENTUSER /NOICONS /SUPPRESSMSGBOXES /NORESTART` and a TEST AppId (a `/D` override, so the user's real
  install is never touched); check the installed exe's `--self-test` → RESULT ok; run the generated uninstaller
  silently; assert the tmp dir is gone and the TEST AppId's HKCU Uninstall key is gone. Snapshot BEFORE and compare
  AFTER: HKCU `...\CurrentVersion\Run` values, HKCU `...\CurrentVersion\Uninstall` subkeys, the user's Start-menu
  Programs folder — all must be identical (L42). The builder runs the slow test once and pastes its output.
- REGRESSION: the `--quit` against a running instance test (pre-fix has no --quit).

OUT OF SCOPE: the UI redesign (v2.1+), code signing, auto-update, an admin/all-users install, installing over the
user's REAL install (the Architect does that after v2.4), recognition changes, `vosk-model-small-en-us-0.15/`
(protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES (L27, L36, L42 and all lessons): never touch the user's real install dir, real Run value, real Start-menu
shortcut or real Apps & features entry; never `--quit` the user's REAL running app (use test-unique names); never show
a window or dialog on the desktop (silent installer flags only; the test instance stays withdrawn); save real state
before any real-system probe and prove it unchanged after; delete every tmp folder and test registry key.

## Builder diff (71b7b0c97c5241cf767dc7538a75d1bb6b2d5810..f938722a678c2a019f06d4dbd7edc531c90727a4)

```
diff --git a/BUILD.md b/BUILD.md
index d45b71b..bc08dc8 100644
--- a/BUILD.md
+++ b/BUILD.md
@@ -54,7 +54,7 @@ dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.
 Exit code 0 means every check passed. The report lists one line per check:
 
 ```
-OK imports -- 8 modules
+OK imports -- 10 modules
 OK settings -- C:\Users\...\settings.json (1 command(s))
 OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
 OK grammar -- 1 phrase(s) + [unk]
@@ -65,6 +65,9 @@ OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: on
 RESULT: ok
 ```
 
+The report's header names the build: `version: 2.0.0` comes from `version.py`, the
+single version number (the installer takes it from the same place).
+
 The `autostart` line READS the user's `Run` value (and says whether it points at
 this .exe); the self-test never writes the registry and never runs the migration.
 
@@ -84,6 +87,49 @@ It builds into a temporary folder, runs the exe's self-test from another working
 directory, deletes the temporary `dist`/`build` folders and prints the frozen
 folder's size.
 
+## The installer (`VoiceCommandsSetup-<version>.exe`)
+
+One per-user Inno Setup 6 package: no admin, `%LOCALAPPDATA%\Programs\VoiceCommands`,
+one Start-menu shortcut, one Apps & features entry.
+
+```
+py -3 build_installer.py
+```
+
+It runs `build_exe.py` first, then Inno's compiler with the version from
+`version.py`, and prints the setup path and size.
+
+```
+dist\VoiceCommands\                      the app (unchanged)
+dist\VoiceCommandsSetup-2.0.0.exe         the installer (~62 MB, ~45 s to compile)
+```
+
+- **Script:** `installer\VoiceCommands.iss`. It holds no version literal: it needs
+  `AppVersion` and `build_installer.py` always passes `/DAppVersion=`.
+- **Compiler:** `ISCC.exe` is found via `--iscc`, the `ISCC` environment variable,
+  `PATH`, or the per-user default `%LOCALAPPDATA%\Programs\Inno Setup 6\`. A `/D`
+  value may not contain a space (Inno's own limit), so `build_installer.py`
+  refuses one with a clear message.
+- **Running app:** before any file is replaced (install/upgrade) and before the
+  files are removed (uninstall), Setup runs `<install dir>\VoiceCommands.exe
+  --quit` and waits for it. `--quit` asks the running instance to leave through
+  its own Exit path (listener joined, window destroyed, lock released) and
+  returns 0 once the app is gone; with no instance it returns 0 at once. An
+  upgrade from a build without `--quit` returns 2, which Setup logs and ignores.
+- **Uninstall:** removes the shortcut, the install folder and the `VoiceCommands`
+  value from `HKCU\...\CurrentVersion\Run` (only that value; installing creates
+  no Run value -- "Start with Windows" stays the app's own switch), and asks
+  "Also delete your settings?" (default **No**). `/SILENT` and `/VERYSILENT`
+  answer No without asking, so settings survive a silent uninstall.
+- **Tested:** `tests/test_installer.py`. The fast tests parse the script and
+  compare `version.py`, the `/DAppVersion=` call and the self-test header; the
+  slow test
+  (`VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`) builds the app and the setup
+  and runs a SILENT install + uninstall into a temp folder with a test-only
+  AppId, Run value, quit event and shortcut/settings folders, then proves the
+  user's real Run values, Apps & features entries, Start-menu folder and settings
+  folder are unchanged.
+
 ## Why the model is copied, not bundled
 
 PyInstaller's `--add-data` puts files under `_internal\` in a one-folder build,
diff --git a/app.py b/app.py
index 3f52e62..f66ee2a 100644
--- a/app.py
+++ b/app.py
@@ -11,6 +11,12 @@ Run:
                            frozen VoiceCommands.exe uses the same flags; the
                            self-test runs BEFORE the lock below, so it also works
                            while this app is already running.
+  py -3 app.py --quit [--quit-event NAME]
+                           ask a RUNNING instance to exit through its own Exit
+                           path (quit_request.py) and return 0 once it is gone;
+                           exit 0 at once when nothing is running. The installer
+                           runs it before it replaces or removes files. Also
+                           ABOVE the lock: asking must not take the lock.
 
 One instance only: this app takes the same Windows mutex as the console wrapper
 (discord_clip_voice.py), so the two can never run together -- two listeners would
@@ -36,15 +42,18 @@ import sys
 import threading
 
 import instance_lock
+import quit_request
 from controller import AppController
 from tray import TrayIcon
 from window import StatusWindow
 
 START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s
+WATCHER_THREAD = "vcv-quit-watch"  # --quit's watcher: it only queues the exit
+WATCH_JOIN_SEC = 1.0             # its wait is 100 ms, so it stops at once
 
 
 def main(start_listening=True, lock_name=None, show=False, self_test=False,
-         settings_path=None, report_path=None):
+         settings_path=None, report_path=None, quit_event_name=None):
     """Run the tray app until Exit; returns the process exit code."""
     if self_test:
         # ABOVE the lock on purpose: the frozen app's own check must run while the
@@ -57,14 +66,34 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
     if not lock.acquire():
         print("Voice Commands: already running")
         return 0
+    # The event a `--quit` signals (quit_request.py). Created as soon as this
+    # process owns the app, so a quit request during startup still finds it (a
+    # manual-reset event stays signalled); it is closed LAST in the finally, so
+    # "the event is gone" also means "the lock is free" (L39).
+    quit_event = quit_request.create(
+        quit_request.EVENT_NAME if quit_event_name is None else quit_event_name)
+    stop_watching = threading.Event()
     controller = None
     tray = None
     window = None
+    watcher = None
 
     def request_exit():
         """Any thread (tray, a signal): queue the exit, never do it here."""
         window.request("exit")
 
+    def watch_quit():
+        """--quit's watcher: queue the exit, nothing else.
+
+        Never Tk, the controller or the tray (window.py's thread rule): the main
+        thread's drain() runs the same shutdown the tray's Exit item does. A
+        daemon with a 100 ms wait, so it cannot hold the interpreter open.
+        """
+        while not stop_watching.is_set():
+            if quit_request.wait(quit_event):
+                request_exit()
+                return
+
     def shutdown():
         """The main thread's exit path, run from StatusWindow.drain()."""
         controller.exit()          # stops and joins the listener + dispatcher
@@ -80,6 +109,9 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         # and the window show the state, and it also reads the real Run key once.
         controller.migrate_autostart()
         window = StatusWindow(controller, on_exit=shutdown)
+        watcher = threading.Thread(target=watch_quit, name=WATCHER_THREAD,
+                                   daemon=True)
+        watcher.start()
         tray = TrayIcon(controller, on_exit=request_exit,
                         on_open=lambda: window.request("open"))
         tray.run()
@@ -101,6 +133,9 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         # dispatcher alive.
         if previous_sigint is not None:
             signal.signal(signal.SIGINT, previous_sigint)
+        stop_watching.set()
+        if watcher is not None:
+            watcher.join(WATCH_JOIN_SEC)   # its wait is 100 ms: no delay here
         if controller is not None:
             controller.exit()
         if tray is not None:
@@ -108,6 +143,9 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         if window is not None:
             window.close()
         lock.release()
+        # LAST (L39): a requester reads the event's disappearance as "the lock
+        # is released", so the handle may not go before the line above.
+        quit_request.close(quit_event)
     return 0
 
 
@@ -123,11 +161,21 @@ def _parse_args(argv=None):
                         help="settings file for --self-test (the real one is only read)")
     parser.add_argument("--report",
                         help="write the --self-test report to this file")
+    parser.add_argument("--quit", action="store_true",
+                        help="ask a running instance to exit, then return")
+    parser.add_argument("--quit-event",
+                        help="the quit event name (the tests use their own)")
     return parser.parse_args(argv)
 
 
 if __name__ == "__main__":
     options = _parse_args()
+    if options.quit:
+        # ABOVE main() and its mutex on purpose, like --self-test: asking the
+        # running instance to leave must never take (or wait for) the lock.
+        name = (quit_request.EVENT_NAME if options.quit_event is None
+                else options.quit_event)
+        sys.exit(quit_request.request_quit(name))
     sys.exit(main(start_listening=not options.paused, show=options.show,
                   self_test=options.self_test, settings_path=options.settings,
-                  report_path=options.report))
+                  report_path=options.report, quit_event_name=options.quit_event))
diff --git a/build_installer.py b/build_installer.py
new file mode 100644
index 0000000..49729d7
--- /dev/null
+++ b/build_installer.py
@@ -0,0 +1,134 @@
+"""
+Build the app, then the per-user installer: dist/VoiceCommandsSetup-<version>.exe
+
+Run from the repo root (Inno Setup 6.7.3 is installed per-user here):
+  py -3 build_installer.py
+  py -3 build_installer.py --iscc "C:\\path\\ISCC.exe"
+  py -3 build_installer.py --dist D:\\tmp\\dist --work D:\\tmp\\build
+
+Output:
+  dist/VoiceCommands/                     the app (build_exe.py, unchanged)
+  dist/VoiceCommandsSetup-<version>.exe   one file, ~62 MB (lzma2, measured 47 s
+                                          for the 179 MB app folder)
+
+The version comes from version.py and is passed to ISCC with /DAppVersion= --
+installer/VoiceCommands.iss deliberately holds no version of its own, so there is
+one number and no second copy to drift.
+
+ISCC is looked up in this order: --iscc, the ISCC environment variable, PATH,
+then the per-user default %LOCALAPPDATA%\\Programs\\Inno Setup 6\\ISCC.exe (it is
+not on PATH on this PC).
+
+ISCC's /D switch (its own `/?` text: "Emulate #define public <name> <value>")
+cannot carry a space in the value even when quoted (measured: a quoted argument
+list came back as "Unknown option: --quit-event"), so iscc_args() refuses a
+value that contains one with a clear message instead of an ISCC error -- and
+anything that needs several flags builds them inside the .iss.
+"""
+
+import argparse
+import os
+import subprocess
+import sys
+
+import build_exe
+from version import VERSION
+
+REPO = os.path.dirname(os.path.abspath(__file__))
+SCRIPT = os.path.join(REPO, "installer", "VoiceCommands.iss")
+ISCC_NAME = "ISCC.exe"
+ISCC_USER_DEFAULT = os.path.join("Programs", "Inno Setup 6", ISCC_NAME)
+
+
+def default_iscc():
+    """Where Inno Setup 6 installs itself for the current user."""
+    return os.path.join(os.environ.get("LOCALAPPDATA", ""), ISCC_USER_DEFAULT)
+
+
+def find_iscc(explicit=None):
+    """The ISCC.exe to run: --iscc, $ISCC, PATH, then the per-user default."""
+    candidates = []
+    if explicit:
+        candidates.append(explicit)
+    if os.environ.get("ISCC"):
+        candidates.append(os.environ["ISCC"])
+    for folder in os.environ.get("PATH", "").split(os.pathsep):
+        if folder:
+            candidates.append(os.path.join(folder, ISCC_NAME))
+    candidates.append(default_iscc())
+    for candidate in candidates:
+        if candidate and os.path.isfile(candidate):
+            return os.path.abspath(candidate)
+    raise SystemExit("ISCC.exe not found: pass --iscc, set the ISCC variable, "
+                     f"or install Inno Setup 6 (looked in {default_iscc()})")
+
+
+def iscc_args(iscc, version=VERSION, script=SCRIPT, source_dir=None,
+              output_dir=None, output_base=None, defines=None):
+    """The ISCC command line as an argv list; pure, so the tests can read it."""
+    source_dir = (os.path.join(REPO, "dist", build_exe.NAME)
+                  if source_dir is None else source_dir)
+    output_dir = os.path.join(REPO, "dist") if output_dir is None else output_dir
+    output_base = (f"{build_exe.NAME}Setup-{version}"
+                   if output_base is None else output_base)
+    args = [iscc, script,
+            f"/DAppVersion={version}",
+            f"/DSourceDir={source_dir}",
+            f"/DOutputDir={output_dir}",
+            f"/DOutputBaseFilename={output_base}"]
+    for name, value in (defines or {}).items():
+        args.append(f"/D{name}={value}")
+    for arg in args[2:]:
+        if " " in arg:
+            raise ValueError("ISCC cannot take a space in a /D value: " + arg)
+    return args
+
+
+def setup_path(version=VERSION, output_dir=None, output_base=None):
+    """The file ISCC writes (matched by iscc_args' /DOutputDir + /DOutputBase)."""
+    output_dir = os.path.join(REPO, "dist") if output_dir is None else output_dir
+    output_base = (f"{build_exe.NAME}Setup-{version}"
+                   if output_base is None else output_base)
+    return os.path.join(output_dir, output_base + ".exe")
+
+
+def build_installer(exe=None, iscc=None, version=VERSION, source_dir=None,
+                    output_dir=None, output_base=None, defines=None):
+    """compile the .iss (the app must already be built); returns the setup path."""
+    if exe is not None:
+        source_dir = os.path.dirname(exe) if source_dir is None else source_dir
+    args = iscc_args(iscc, version, SCRIPT, source_dir, output_dir, output_base,
+                     defines)
+    completed = subprocess.run(args, cwd=REPO)
+    if completed.returncode != 0:
+        raise SystemExit(f"ISCC failed with exit code {completed.returncode}")
+    path = setup_path(version, output_dir, output_base)
+    if not os.path.isfile(path):
+        raise SystemExit(f"ISCC produced no {path}")
+    return path
+
+
+def main(argv=None):
+    parser = argparse.ArgumentParser(description="Build the app and the installer.")
+    parser.add_argument("--iscc", help="ISCC.exe (default: $ISCC, PATH, per-user)")
+    parser.add_argument("--dist", help="the app build's output folder (default: dist/)")
+    parser.add_argument("--work", help="PyInstaller's working folder (default: build/)")
+    parser.add_argument("--spec", help="folder for the generated .spec")
+    parser.add_argument("--model", help=f"model folder to copy (default: {build_exe.MODEL_DIR}/)")
+    parser.add_argument("--entry", help=f"program to freeze (default: {build_exe.ENTRY})")
+    parser.add_argument("--setup-dir", help="where the setup .exe goes (default: the --dist folder)")
+    options = parser.parse_args(argv)
+
+    exe = build_exe.build(options.dist, options.work, options.spec, options.model,
+                          options.entry)
+    setup_dir = os.path.dirname(exe) if options.setup_dir is None else options.setup_dir
+    path = build_installer(exe=exe, iscc=find_iscc(options.iscc),
+                           source_dir=os.path.dirname(exe), output_dir=setup_dir)
+    size = os.path.getsize(path) / (1024 * 1024)
+    print(f"built: {path}")
+    print(f"size: {size:.0f} MB")
+    return 0
+
+
+if __name__ == "__main__":
+    sys.exit(main())
diff --git a/installer/VoiceCommands.iss b/installer/VoiceCommands.iss
new file mode 100644
index 0000000..1cb9f81
--- /dev/null
+++ b/installer/VoiceCommands.iss
@@ -0,0 +1,190 @@
+; Voice Commands -- per-user Inno Setup script (Inno Setup 6.7.3).
+;
+; Build it with `py -3 build_installer.py`, never by hand: that script builds the
+; app first and always passes the version from version.py with /DAppVersion=
+; (this file holds NO version literal, so the version cannot drift).
+;
+; Everything here is per-user: PrivilegesRequired=lowest, installed under
+; %LOCALAPPDATA%\Programs\VoiceCommands, one Start-menu shortcut, one Apps &
+; features entry (the Uninstall key Inno writes for {#AppId}), no admin.
+;
+; Inno documentation used (Inno Setup 6 help, "Setup Script Sections" and
+; "Support Functions Reference"):
+;   AppId          https://jrsoftware.org/ishelp/index.php?topic=setup_appid
+;                  ONE fixed GUID: the same value on every upgrade, and the name
+;                  of the HKCU Uninstall subkey.
+;   PrivilegesRequired
+;                  https://jrsoftware.org/ishelp/index.php?topic=setup_privilegesrequired
+;                  "lowest" = never asks for elevation; HKCU only.
+;   DefaultDirName https://jrsoftware.org/ishelp/index.php?topic=setup_defaultdirname
+;                  {localappdata} is the per-user AppData\Local folder.
+;   [Icons]        https://jrsoftware.org/ishelp/index.php?topic=iconssection
+;                  {userprograms} = this user's Start-menu Programs folder.
+;   [Run]          https://jrsoftware.org/ishelp/index.php?topic=runsection
+;                  postinstall + skipifsilent: the finish page launches the app,
+;                  a silent install does not.
+;   [Registry]     https://jrsoftware.org/ishelp/index.php?topic=registrysection
+;                  "ValueType: none" writes NO value at install; uninsdeletevalue
+;                  deletes that one value at uninstall (L42: only this value).
+;   [Code]         https://jrsoftware.org/ishelp/index.php?topic=codesection
+;   PrepareToInstall
+;                  https://jrsoftware.org/ishelp/index.php?topic=scriptevents
+;                  runs before any file is replaced: the place to end a running
+;                  app (a file in use cannot be overwritten).
+;   CurUninstallStepChanged / usUninstall
+;                  https://jrsoftware.org/ishelp/index.php?topic=scriptevents
+;                  runs before the files are removed; usUninstall is the last
+;                  point where the app's own .exe still exists.
+;   SuppressibleMsgBox
+;                  https://jrsoftware.org/ishelp/index.php?topic=isxfunc_suppressiblemsgbox
+;                  with /SILENT, /VERYSILENT or /SUPPRESSMSGBOXES it returns the
+;                  given default button without showing anything (here: No).
+;   Exec           https://jrsoftware.org/ishelp/index.php?topic=isxfunc_exec
+;                  ewWaitUntilTerminated waits for the quit request to finish.
+;   DelTree        https://jrsoftware.org/ishelp/index.php?topic=isxfunc_deltree
+;                  removes the settings folder when the user says Yes.
+;
+; The /D switches below exist so a TEST can run the whole install/uninstall
+; against its own AppId, Run value, events and folders: the defaults are the real
+; ones, and a generated uninstaller repeats the Run value NAME and the quit
+; arguments COMPILED INTO IT (L42 -- a "test install" would otherwise delete the
+; user's real autostart value and could quit his real running app).
+;
+; Every /D value must be space-free: ISCC cannot carry a space in a /D value even
+; when quoted (measured: `/DQuitArgs="--quit --quit-event X"` -> "Unknown
+; option: --quit-event"), which is why the argument string is assembled here.
+
+#ifndef AppVersion
+  #error AppVersion is required: build with build_installer.py, or pass /DAppVersion=<version>
+#endif
+
+#ifndef AppId
+  #define AppId "{{B4E1A0C7-3F52-4D8A-9C61-2F6D8E0A7B31}"
+#endif
+#ifndef AppName
+  #define AppName "Voice Commands"
+#endif
+#ifndef ExeName
+  #define ExeName "VoiceCommands.exe"
+#endif
+#ifndef RunKey
+  #define RunKey "Software\Microsoft\Windows\CurrentVersion\Run"
+#endif
+#ifndef RunValue
+  #define RunValue "VoiceCommands"
+#endif
+#ifndef SettingsFolder
+  #define SettingsFolder "VoiceCommands"
+#endif
+#ifndef ProgramsFolder
+  #define ProgramsFolder "{userprograms}"
+#endif
+#ifndef QuitEvent
+  #define QuitEvent ""
+#endif
+#ifndef SourceDir
+  #define SourceDir "..\dist\VoiceCommands"
+#endif
+#ifndef OutputDir
+  #define OutputDir "..\dist"
+#endif
+#ifndef OutputBaseFilename
+  #define OutputBaseFilename "VoiceCommandsSetup-" + AppVersion
+#endif
+
+; `--quit` with no event name asks the REAL event; a test names its own.
+#define QuitArgs "--quit"
+#if QuitEvent != ""
+  #define QuitArgs QuitArgs + " --quit-event " + QuitEvent
+#endif
+
+[Setup]
+AppId={#AppId}
+AppName={#AppName}
+AppVersion={#AppVersion}
+AppVerName={#AppName} {#AppVersion}
+AppPublisher=Voice Commands
+DefaultDirName={localappdata}\Programs\VoiceCommands
+DefaultGroupName={#AppName}
+DisableProgramGroupPage=yes
+PrivilegesRequired=lowest
+ArchitecturesAllowed=x64compatible
+OutputDir={#OutputDir}
+OutputBaseFilename={#OutputBaseFilename}
+Compression=lzma2
+SolidCompression=yes
+WizardStyle=modern
+; The app is ended through its OWN exit path (PrepareToInstall below); Restart
+; Manager's WM_CLOSE would only hide the window to the tray (window.py).
+CloseApplications=no
+UninstallDisplayName={#AppName}
+UninstallDisplayIcon={app}\{#ExeName}
+VersionInfoVersion={#AppVersion}
+VersionInfoProductName={#AppName}
+
+[Files]
+Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
+
+[Tasks]
+Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
+
+[Icons]
+Name: "{#ProgramsFolder}\{#AppName}"; Filename: "{app}\{#ExeName}"
+Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon
+
+[Run]
+Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
+
+[Registry]
+; Only the ONE autostart value is removed, and only at uninstall: installing
+; creates nothing ("ValueType: none" writes no value). "Start with Windows"
+; stays the app's own switch (autostart.py).
+Root: HKCU; Subkey: "{#RunKey}"; ValueType: none; ValueName: "{#RunValue}"; Flags: uninsdeletevalue
+
+[UninstallDelete]
+Type: filesandordirs; Name: "{app}"
+
+[Code]
+(* End a running instance through the app's own exit path. `--quit` waits for the
+   app to be gone (10 s budget inside quit_request.py, README/BUILD.md) and
+   returns 0. Any other exit code is logged and Setup continues: an UPGRADE from
+   a build without `--quit` answers 2 (argparse), and Inno's own file-in-use
+   handling then takes over. *)
+procedure QuitRunningInstance();
+var
+  Exe: String;
+  ResultCode: Integer;
+begin
+  Exe := ExpandConstant('{app}\{#ExeName}');
+  if not FileExists(Exe) then
+    Exit;
+  if Exec(Exe, '{#QuitArgs}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode) then
+    Log(Format('quit request: "%s" %s -> exit code %d', [Exe, '{#QuitArgs}', ResultCode]))
+  else
+    Log(Format('quit request could not be started: "%s"', [Exe]));
+end;
+
+function PrepareToInstall(var NeedsRestart: Boolean): String;
+begin
+  QuitRunningInstance();
+  Result := '';
+end;
+
+procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
+var
+  SettingsDir: String;
+begin
+  if CurUninstallStep = usUninstall then
+  begin
+    QuitRunningInstance();
+    SettingsDir := ExpandConstant('{userappdata}\{#SettingsFolder}');
+    if DirExists(SettingsDir) then
+    begin
+      (* Default No, and a silent uninstall answers No without asking: the
+         settings survive /SILENT and /VERYSILENT. *)
+      if SuppressibleMsgBox('Also delete your settings?' + #13#10#13#10 +
+                            SettingsDir, mbConfirmation, MB_YESNO, IDNO) = IDYES then
+        DelTree(SettingsDir, True, True, True);
+    end;
+  end;
+end;
diff --git a/quit_request.py b/quit_request.py
new file mode 100644
index 0000000..6f8486a
--- /dev/null
+++ b/quit_request.py
@@ -0,0 +1,132 @@
+"""
+Ask a running instance to quit: one named Windows event, one short poll.
+
+The app has exactly one exit path (listener joined, Tk destroyed on the main
+thread, tray stopped, the single-instance mutex released). A second process
+cannot run that path, so it asks instead: `VoiceCommands.exe --quit` opens the
+event this module names, signals it and waits for the event object to DISAPPEAR.
+The running app keeps a manual-reset event and a watcher thread that only queues
+the same exit request the tray's Exit item does (app.py), then closes the event
+handle as its very last act -- after the lock is released. So "the event is
+gone" also means "the lock is free": an installer may replace the files.
+
+Windows API used, all measured here (Windows 11, CPython 3.12.10):
+  CreateEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-createeventw
+    bManualReset=True: once SetEvent is called the event stays signalled, so a
+    `--quit` that arrives while the app is still starting is not lost.
+  OpenEventW -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-openeventw
+    Fails with ERROR_FILE_NOT_FOUND (2) when no such event exists: that is how
+    "nothing is running" is told apart from "a running instance will see this".
+  SetEvent -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-setevent
+    The whole request: the target's watcher wakes (measured: 0.051 s).
+  WaitForSingleObject -- https://learn.microsoft.com/en-us/windows/win32/api/synchapi/nf-synchapi-waitforsingleobject
+    WAIT_OBJECT_0 (0) = signalled, WAIT_TIMEOUT (258) = not yet. A 100 ms
+    timeout lets the watcher thread notice its stop flag and never blocks the
+    interpreter's exit.
+  CloseHandle -- https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
+    Both sides close. The event object lives only while a handle to it is open
+    (measured: it disappeared 0.021 s after the owner closed, while the owner
+    process still lived), which is exactly the "gone" signal used here.
+  ERROR_FILE_NOT_FOUND 2 -- https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--0-499-
+  "Local\\" name prefix -- https://learn.microsoft.com/en-us/windows/win32/termserv/kernel-object-namespaces
+    (per logon session: the same user, not another session, shares the event).
+
+A requester must close EVERY handle it opens: the object disappears only when no
+handle is left, so one leaked probe handle would make every later `--quit` time
+out (measured -- see `request_quit`).
+"""
+
+import ctypes
+import time
+from ctypes import wintypes
+
+EVENT_NAME = r"Local\VoiceCommands.Quit"
+QUIT_TIMEOUT = 10.0          # how long the requester waits for the app to be gone
+POLL_SEC = 0.02              # OpenEventW probe interval while it waits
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
+def create(name=EVENT_NAME):
+    """Create this instance's quit event (manual-reset, not signalled yet)."""
+    handle = _kernel32.CreateEventW(None, True, False, name)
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
+def request_quit(name=EVENT_NAME, timeout=QUIT_TIMEOUT):
+    """Ask the instance that owns `name` to exit; 0 when it is gone, 1 on timeout.
+
+    0 at once when no such event exists (nothing is running). Otherwise SetEvent,
+    close the requester's own handles, then poll: the event object survives while
+    the app still holds its handle, so its disappearance is the proof that the
+    app finished its exit -- lock released, files free.
+    """
+    handle = _open(EVENT_MODIFY_STATE, name)
+    if handle is None:
+        return 0
+    try:
+        if not _kernel32.SetEvent(handle):
+            raise ctypes.WinError(ctypes.get_last_error())
+    finally:
+        _kernel32.CloseHandle(handle)      # the poll below needs no handle of ours
+    deadline = time.monotonic() + timeout
+    while time.monotonic() < deadline:
+        probe = _open(SYNCHRONIZE, name)
+        if probe is None:
+            return 0
+        _kernel32.CloseHandle(probe)
+        time.sleep(POLL_SEC)
+    return 1
diff --git a/self_test.py b/self_test.py
index 6aeab78..38847af 100644
--- a/self_test.py
+++ b/self_test.py
@@ -22,7 +22,8 @@ What it proves, one line each:
   autostart the HKCU Run value, READ only: this check never writes it
 
 `app.main` calls this BEFORE the single-instance lock, so it works while the
-user's tray app holds the lock. Exit code 0 = every check OK, 1 = any FAIL.
+user's tray app holds the lock. Exit code 0 = every check OK, 1 = any FAIL. The
+report's header names the build's version (`version.py`'s VERSION).
 """
 
 import gc
@@ -58,7 +59,8 @@ def _check_imports():
     import importlib
 
     names = ("listener", "settings", "controller", "tray", "window",
-             "instance_lock", "autostart", "keyboard")
+             "instance_lock", "autostart", "keyboard", "quit_request",
+             "version")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
@@ -132,8 +134,10 @@ def _check_autostart():
 def run_self_test(settings_path=None, report_path=None):
     """Run every check, report it, return the process exit code (0 = all OK)."""
     import listener
+    from version import VERSION
 
     lines = ["Voice Commands self-test",
+             f"version: {VERSION}",
              f"frozen: {bool(getattr(sys, 'frozen', False))}",
              f"executable: {sys.executable}",
              f"app folder: {listener.app_dir()}"]
diff --git a/tests/test_installer.py b/tests/test_installer.py
new file mode 100644
index 0000000..46a636b
--- /dev/null
+++ b/tests/test_installer.py
@@ -0,0 +1,350 @@
+"""The installer: one binding script, one version, and a silent install/uninstall.
+
+Two fast tests read the files that the build uses -- `installer/VoiceCommands.iss`
+(parsed, never compiled here) and `build_installer.iscc_args()` -- so the settings
+the item binds (AppId, the per-user dir, the Start-menu shortcut, the one Run
+value, the settings question) are pinned without a build. The version test runs
+the self-test CLI once and compares its header with version.py.
+
+The slow test (`VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`) builds the app and
+the setup and then installs and uninstalls it SILENTLY into tmp. It can never
+touch the user's real install, Run value, shortcuts or Apps & features entry
+(L42): the AppId, the Run value name, the quit event and the shortcut/settings
+folders are all overridden with `/D` for this one run, and the real state (HKCU
+Run values, HKCU Uninstall subkeys in BOTH registry views, the Start-menu
+Programs folder, the Desktop and the real settings folder) is snapshotted before
+and compared after. `quit_request` and `build_installer` are imported inside the
+tests: on a tree without them the failure is a plain assertion, not a load error.
+"""
+
+import os
+import re
+import shutil
+import site
+import subprocess
+import sys
+import time
+import uuid
+import winreg
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import build_exe
+import settings
+
+REPO = Path(__file__).resolve().parent.parent
+ISS = REPO / "installer" / "VoiceCommands.iss"
+APP = REPO / "app.py"
+GUID_RE = re.compile(r"\A\{\{[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-"
+                     r"[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}\}\Z")
+RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
+UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
+BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"
+CLI_TIMEOUT = 600
+SETUP_TIMEOUT = 1800
+GONE_TIMEOUT = 30.0
+
+
+# ---- reading the installer script (no compiler needed) ----------------------
+def iss_text():
+    """The .iss text, or a plain assertion failure when it is not built yet."""
+    if not ISS.is_file():
+        pytest.fail("installer/VoiceCommands.iss is not built yet", pytrace=False)
+    return ISS.read_text(encoding="utf-8")
+
+
+def iss_defines(text):
+    """`#define Name value` lines (inside the #ifndef defaults too): name -> value."""
+    found = {}
+    for line in text.splitlines():
+        line = line.strip()
+        if line.startswith("#define "):
+            name, _, value = line[len("#define "):].partition(" ")
+            found[name.strip()] = value.strip()
+    return found
+
+
+def iss_string(text, name):
+    """A define's quoted string value, without the quotes."""
+    value = iss_defines(text)[name]
+    assert value.startswith('"') and value.endswith('"'), value
+    return value[1:-1]
+
+
+def test_the_installer_script_holds_the_binding_settings():
+    """Every setting the item binds is in the .iss, and nowhere twice."""
+    text = iss_text()
+
+    # One fixed AppId (the Apps & features entry), overridable only for tests.
+    assert GUID_RE.match(iss_string(text, "AppId")), iss_string(text, "AppId")
+    assert "AppId={#AppId}" in text
+
+    assert iss_string(text, "AppName") == "Voice Commands"
+    assert "AppName={#AppName}" in text
+
+    # Per-user: no elevation, %LOCALAPPDATA%, one Start-menu shortcut.
+    assert "PrivilegesRequired=lowest" in text
+    assert r"DefaultDirName={localappdata}\Programs\VoiceCommands" in text
+    assert 'Name: "{#ProgramsFolder}\\{#AppName}"; Filename: "{app}\\{#ExeName}"' in text
+    assert iss_string(text, "ProgramsFolder") == "{userprograms}"
+
+    # The app folder, recursively, from the build's output.
+    assert '[Files]' in text
+    assert 'Source: "{#SourceDir}\\*"; DestDir: "{app}"; ' \
+           'Flags: ignoreversion recursesubdirs createallsubdirs' in text
+
+    # The optional desktop icon starts UNCHECKED, the finish page launches the
+    # app, and a silent install does not launch anything.
+    assert 'Name: "desktopicon"' in text and "Flags: unchecked" in text
+    assert 'Filename: "{app}\\{#ExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; ' \
+           'Flags: nowait postinstall skipifsilent' in text
+
+    # The uninstall entry's icon/name and no Restart Manager (WM_CLOSE only
+    # hides the window to the tray).
+    assert "UninstallDisplayIcon={app}\\{#ExeName}" in text
+    assert "CloseApplications=no" in text
+
+    # The ONE autostart value, removed only at uninstall: install writes nothing
+    # (ValueType: none), and the names are the app's own (autostart.py).
+    assert iss_string(text, "RunKey") == r"Software\Microsoft\Windows\CurrentVersion\Run"
+    assert iss_string(text, "RunValue") == "VoiceCommands"
+    assert 'Subkey: "{#RunKey}"; ValueType: none; ValueName: "{#RunValue}"; ' \
+           'Flags: uninsdeletevalue' in text
+
+    # The settings question defaults to No, and /SILENT keeps them.
+    assert iss_string(text, "SettingsFolder") == settings.SETTINGS_FOLDER
+    assert r"ExpandConstant('{userappdata}\{#SettingsFolder}')" in text
+    assert "SuppressibleMsgBox(" in text and "MB_YESNO, IDNO" in text
+
+    # The quit request runs before files are replaced and before they are
+    # removed; its arguments are built inside the .iss (a /D value cannot hold a
+    # space: measured "Unknown option: --quit-event").
+    assert "function PrepareToInstall(var NeedsRestart: Boolean): String;" in text
+    assert "procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);" in text
+    assert "CurUninstallStep = usUninstall" in text
+    assert text.count("QuitRunningInstance();") == 3      # declaration + 2 calls
+    assert 'Exec(Exe, \'{#QuitArgs}\', \'\', SW_HIDE, ewWaitUntilTerminated, ResultCode)' in text
+    assert '#if QuitEvent != ""' in text
+    assert '#define QuitArgs QuitArgs + " --quit-event " + QuitEvent' in text
+    assert '#ifndef AppVersion' in text and '#error' in text
+
+
+def self_test_report(tmp_path):
+    """Run the CLI self-test once (tmp APPDATA): its report text.
+
+    `site.USER_SITE` follows APPDATA, and the runtime packages here are
+    installed --user (L41), so PYTHONPATH keeps them importable.
+    """
+    appdata = tmp_path / "appdata"
+    appdata.mkdir()
+    settings_path = tmp_path / "settings.json"
+    report = tmp_path / "report.txt"
+    env = dict(os.environ, APPDATA=str(appdata),
+               PYTHONPATH=site.getusersitepackages())
+    completed = subprocess.run(
+        [sys.executable, str(APP), "--self-test", "--settings", str(settings_path),
+         "--report", str(report)],
+        cwd=str(REPO), capture_output=True, text=True, timeout=CLI_TIMEOUT, env=env)
+    assert completed.returncode == 0, completed.stdout[-2000:] + completed.stderr[-2000:]
+    return report.read_text(encoding="utf-8")
+
+
+def test_one_version_in_version_py_the_iscc_call_and_the_report(tmp_path):
+    """version.py is the only number: no literal in the .iss, and the /D carries it."""
+    version = app_helpers.tray_module("version").VERSION
+    installer = app_helpers.tray_module("build_installer")
+
+    assert re.fullmatch(r"\d+\.\d+\.\d+", version), version
+    text = iss_text()
+    assert version not in text, "the .iss must hold no version literal"
+
+    args = installer.iscc_args(installer.find_iscc())
+    assert args[0].lower().endswith("iscc.exe"), args
+    assert args[1] == str(ISS)
+    assert f"/DAppVersion={version}" in args
+    assert f"/DOutputBaseFilename=VoiceCommandsSetup-{version}" in args
+
+    report = self_test_report(tmp_path)
+    assert f"version: {version}" in report.splitlines()
+    assert "RESULT: ok" in report
+
+
+# ---- the silent install / uninstall (slow) ---------------------------------
+def run_key_values():
+    """The real HKCU Run key's (name, data) pairs -- READ only."""
+    pairs = []
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
+                            winreg.KEY_READ) as key:
+            for index in range(winreg.QueryInfoKey(key)[1]):
+                name, data, _kind = winreg.EnumValue(key, index)
+                pairs.append((name, data))
+    except FileNotFoundError:
+        pass
+    return sorted(pairs)
+
+
+def uninstall_subkeys():
+    """HKCU Uninstall subkeys in BOTH registry views (Inno may pick either)."""
+    names = set()
+    for view in (0, winreg.KEY_WOW64_32KEY):
+        try:
+            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0,
+                                winreg.KEY_READ | view) as key:
+                for index in range(winreg.QueryInfoKey(key)[0]):
+                    names.add(winreg.EnumKey(key, index))
+        except FileNotFoundError:
+            pass
+    return sorted(names)
+
+
+def listing(folder):
+    """The file/folder names in `folder` (empty when it does not exist)."""
+    try:
+        return sorted(os.listdir(folder))
+    except FileNotFoundError:
+        return []
+
+
+def appdata_folder(*parts):
+    return os.path.join(os.environ.get("APPDATA", ""), *parts)
+
+
+def real_state():
+    """Everything the user's own install owns; compared before and after."""
+    return {
+        "run": run_key_values(),
+        "uninstall": uninstall_subkeys(),
+        "programs": listing(appdata_folder(r"Microsoft\Windows\Start Menu\Programs")),
+        "desktop": [listing(os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")),
+                    listing(os.path.join(os.environ.get("USERPROFILE", ""), "OneDrive",
+                                         "Desktop"))],
+        "settings": listing(appdata_folder(settings.SETTINGS_FOLDER)),
+    }
+
+
+def delete_test_uninstall_key(guid):
+    """Remove the TEST Uninstall key if the uninstaller left it (name-checked)."""
+    name = guid + "_is1"
+    for view in (0, winreg.KEY_WOW64_32KEY):
+        try:
+            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY, 0,
+                                winreg.KEY_ALL_ACCESS | view) as key:
+                winreg.DeleteKey(key, name)
+        except OSError:
+            pass
+
+
+def wait_until(predicate, timeout=GONE_TIMEOUT, step=0.1):
+    deadline = time.monotonic() + timeout
+    while time.monotonic() < deadline:
+        if predicate():
+            return True
+        time.sleep(step)
+    return predicate()
+
+
+@pytest.mark.slow
+@pytest.mark.skipif(not BUILD_RUN, reason="set VCV_BUILD_TEST=1 to build the installer")
+def test_the_installer_installs_and_uninstalls_cleanly(tmp_path):
+    """Build, silent install into tmp, self-test, silent uninstall, all gone.
+
+    The generated uninstaller repeats the Run value name and the quit arguments
+    compiled into it, so a "test install" under the real AppId would delete the
+    user's real autostart value and quit his running app (L42). Test-unique AppId,
+    Run value, quit event, shortcut folder and settings folder instead, and the
+    real state must be identical afterwards.
+    """
+    installer = app_helpers.tray_module("build_installer")
+    version = app_helpers.tray_module("version").VERSION
+    test_id = uuid.uuid4().hex[:12]
+    guid = "{" + str(uuid.uuid4()).upper() + "}"          # the TEST AppId
+    run_value = "VoiceCommandsSetupTest" + test_id
+    quit_event = "Local\\VoiceCommandsSetupTest.Quit." + test_id
+    settings_folder = "VoiceCommandsSetupTest" + test_id
+    programs = tmp_path / "programs"
+    install = tmp_path / "install"
+    setup_dir = tmp_path / "out"
+    before = real_state()
+
+    install_rc = uninstall_rc = None
+    try:
+        exe = build_exe.build(dist=str(tmp_path / "dist"), work=str(tmp_path / "build"),
+                              spec=str(tmp_path / "spec"))
+        defines = {
+            "AppId": "{{" + guid[1:],         # the doubled brace AppId expects
+            "RunValue": run_value,
+            "QuitEvent": quit_event,
+            "ProgramsFolder": str(programs),
+            "SettingsFolder": settings_folder,
+        }
+        # Test-unique ids for everything the uninstaller would otherwise aim at
+        # the user's real install (AppId, Run value, quit event, folders).
+        setup = installer.build_installer(
+            exe=exe, iscc=installer.find_iscc(), source_dir=os.path.dirname(exe),
+            output_dir=str(setup_dir), output_base="VoiceCommandsSetup-Test",
+            defines=defines)
+        print(f"setup: {setup} ({os.path.getsize(setup) / (1024 * 1024):.0f} MB)")
+
+        install_rc = subprocess.run(
+            [setup, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER",
+             "/NOICONS", "/DIR=" + str(install)],
+            capture_output=True, text=True, timeout=SETUP_TIMEOUT).returncode
+        assert install_rc == 0, f"setup exit code {install_rc}"
+
+        installed_exe = install / "VoiceCommands.exe"
+        assert installed_exe.is_file()
+        assert (install / "vosk-model-small-en-us-0.15").is_dir()
+        assert (programs / "Voice Commands.lnk").is_file(), listing(programs)
+        assert guid + "_is1" in uninstall_subkeys()
+        # Gate 1 note 3: installing never creates the autostart value.
+        run_names = [name for name, _data in run_key_values()]
+        assert run_value not in run_names, run_names
+
+        report = tmp_path / "report.txt"
+        appdata = tmp_path / "appdata"
+        appdata.mkdir()
+        env = dict(os.environ, APPDATA=str(appdata))
+        completed = subprocess.run(
+            [str(installed_exe), "--self-test", "--report", str(report)],
+            cwd=str(tmp_path), capture_output=True, text=True,
+            timeout=CLI_TIMEOUT, env=env)
+        text = report.read_text(encoding="utf-8")
+        assert completed.returncode == 0, text
+        assert "RESULT: ok" in text
+        assert "frozen: True" in text.splitlines()
+        assert f"version: {version}" in text.splitlines()
+        assert not (appdata / "VoiceCommands").exists()
+
+        unins = install / "unins000.exe"
+        assert unins.is_file()
+        uninstall_rc = subprocess.run(
+            [str(unins), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"],
+            capture_output=True, text=True, timeout=SETUP_TIMEOUT).returncode
+        assert uninstall_rc == 0, f"uninstaller exit code {uninstall_rc}"
+
+        # The uninstaller deletes itself a moment after it returns (measured
+        # 0.61 s), so the folder is polled, not assumed.
+        assert wait_until(lambda: not install.exists()), listing(str(install))
+        assert guid + "_is1" not in uninstall_subkeys()
+        assert not os.path.exists(appdata_folder(settings_folder))
+    finally:
+        # A failed run must still leave no install, shortcut, key or folder.
+        unins = install / "unins000.exe"
+        if unins.is_file():
+            subprocess.run([str(unins), "/VERYSILENT", "/SUPPRESSMSGBOXES",
+                            "/NORESTART"], capture_output=True, text=True,
+                           timeout=SETUP_TIMEOUT)
+            wait_until(lambda: not install.exists(), timeout=10.0)
+        delete_test_uninstall_key(guid)
+        shutil.rmtree(appdata_folder(settings_folder), ignore_errors=True)
+        for folder in (install, setup_dir, programs, tmp_path / "dist",
+                       tmp_path / "build", tmp_path / "spec"):
+            shutil.rmtree(folder, ignore_errors=True)
+
+    assert install_rc == 0 and uninstall_rc == 0
+    after = real_state()
+    for name in before:
+        assert before[name] == after[name], (name, before[name], after[name])
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index 6c62c30..61b1665 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -17,9 +17,11 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
 # import name -> distribution name, only where they differ
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
 PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
-                   "listener.py", "settings.py", "instance_lock.py", "autostart.py"]
+                   "listener.py", "settings.py", "instance_lock.py", "autostart.py",
+                   "quit_request.py", "version.py"]
 LOCAL_MODULES = {"app", "autostart", "controller", "instance_lock", "listener",
-                 "model_locator", "self_test", "settings", "tray", "window"}
+                 "model_locator", "quit_request", "self_test", "settings", "tray",
+                 "version", "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_quit.py b/tests/test_quit.py
new file mode 100644
index 0000000..0ae156e
--- /dev/null
+++ b/tests/test_quit.py
@@ -0,0 +1,167 @@
+"""`--quit`: another process asks a RUNNING instance to end through its own Exit.
+
+The app has exactly one exit path (listener joined, Tk destroyed on the main
+thread, tray stopped, lock released). `--quit` only SETS a named event; the app's
+watcher thread queues the same exit request the tray's Exit item does, so no
+second exit route exists. The event name is per test (the user's own app is
+running on this PC under the real name).
+
+Pre-fix there is no --quit (argparse exits 2) and `app.main` has no
+`quit_event_name` seam: the test asserts the seam first, so the pre-fix run fails
+as a plain assertion, never as a load error. `quit_request` is imported inside
+the test only.
+"""
+
+import inspect
+import json
+import subprocess
+import sys
+import threading
+import time
+import uuid
+from pathlib import Path
+
+import app_helpers
+import instance_lock
+
+REPO = Path(__file__).resolve().parent.parent
+APP = REPO / "app.py"
+QUIT_DEADLINE = 5.0        # the design's budget: a quit request ends the app
+FALLBACK_SEC = 15.0        # a broken fix must fail the test, never block the suite
+CLI_TIMEOUT = 60
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+WATCHER_THREAD = "vcv-quit-watch"
+
+
+def unique_event_name():
+    """A per-test event name: the real one belongs to the user's running app."""
+    return f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}"
+
+
+def run_quit(lock_name, event_name):
+    """The REAL CLI: `py -3 app.py --quit --quit-event <name>`."""
+    return subprocess.run(
+        [sys.executable, str(APP), "--quit", "--quit-event", event_name],
+        cwd=str(REPO), capture_output=True, text=True, timeout=CLI_TIMEOUT)
+
+
+def test_quit_with_no_running_instance_exits_0_at_once():
+    """No instance at all: nothing to ask, no wait, exit 0.
+
+    The name is unique to this test, so the answer cannot come from the user's
+    app. Measured budget: the CLI's own startup (imports) is the whole cost.
+    """
+    started = time.monotonic()
+    completed = run_quit(None, unique_event_name())
+    elapsed = time.monotonic() - started
+
+    assert completed.returncode == 0, completed.stderr
+    print(f"no-instance --quit: {elapsed:.2f} s")
+    assert elapsed < 2.0, elapsed
+
+
+def test_quit_exits_a_running_instance_VC200_REG(
+        tmp_path, model, unique_lock_name, monkeypatch):
+    """REGRESSION: VC200_REG - --quit ends a running instance through its Exit path.
+
+    The REAL `app.main()` runs on this (main) thread with a test-unique mutex and
+    quit event, no listener and no tray icon (a recording `run()` starts the REAL
+    CLI once the app is up). The CLI's return code 0 means the event object is
+    GONE, i.e. the app closed its handle; `request_quit` only returns 0 when its
+    OpenEventW probe reports ERROR_FILE_NOT_FOUND.
+
+    After `main()` returns, the artifacts of the normal exit are asserted: the
+    window destroyed its root, the tray was stopped, the mutex is free, no
+    watcher thread is left, and `tk_violations` is empty (the watcher never
+    touched Tk). A fallback timer ends a hung run so a broken fix fails the test
+    instead of hanging the suite.
+    """
+    app = app_helpers.tray_module("app")
+    assert "quit_event_name" in inspect.signature(app.main).parameters
+
+    settings_path = tmp_path / "VoiceCommands" / "settings.json"
+    settings_path.parent.mkdir(parents=True, exist_ok=True)
+    settings_path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    event_name = unique_event_name()
+    controllers, windows, tracers, cli_threads = [], [], [], []
+    result = {}
+
+    def make_controller():
+        made = app_helpers.make_controller(settings_path, model)
+        controllers.append(made)
+        return made
+
+    class RecordingWindow(app.StatusWindow):
+        """The real window (withdrawn: `show` is never asked) plus a list entry."""
+
+        def __init__(self, *args, **kwargs):
+            super().__init__(*args, **kwargs)
+            windows.append(self)
+
+    class RecordingTray:
+        """No icon in the user's tray; run() starts the requester and returns."""
+
+        def __init__(self, controller, on_exit=None, on_open=None):
+            self.on_exit = on_exit
+            self.on_open = on_open
+            self.stopped = False
+            tracers.append(self)
+
+        def run(self):
+            thread = threading.Thread(target=run_the_cli, name="vcv-test-quit",
+                                      daemon=True)
+            cli_threads.append(thread)
+            thread.start()
+
+        def stop(self):
+            self.stopped = True
+
+    def run_the_cli():
+        started = time.monotonic()
+        completed = run_quit(unique_lock_name, event_name)
+        result["elapsed"] = time.monotonic() - started
+        result["returncode"] = completed.returncode
+        result["stderr"] = completed.stderr
+
+    def fallback():
+        """A fix that does not end the app must fail the test, not hang it."""
+        result["fallback"] = True
+        for window in windows:
+            window.request("exit")
+        for tray in tracers:
+            tray.on_exit()
+
+    monkeypatch.setattr(app, "AppController", make_controller)
+    monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
+    monkeypatch.setattr(app, "TrayIcon", RecordingTray)
+
+    timer = threading.Timer(FALLBACK_SEC, fallback)
+    timer.daemon = True
+    timer.start()
+    try:
+        code = app.main(start_listening=False, lock_name=unique_lock_name,
+                        quit_event_name=event_name)
+    finally:
+        timer.cancel()
+        for thread in cli_threads:
+            thread.join(timeout=CLI_TIMEOUT)
+
+    assert result.get("fallback") is not True, "the instance never ended on its own"
+    print(f"quit round trip: {result.get('elapsed'):.2f} s")
+    assert result.get("returncode") == 0, result.get("stderr")
+    assert result.get("elapsed") < QUIT_DEADLINE, result.get("elapsed")
+    assert code == 0
+
+    assert controllers, "app.main() did not build the controller"
+    assert controllers[0].listening is False
+    assert controllers[0]._closed is True, "the controller was not exited"
+    assert windows and windows[0]._closed is True, "the window was not closed"
+    assert windows[0].tk_violations == []
+    assert tracers and tracers[0].stopped is True, "the tray was not stopped"
+    assert [thread for thread in threading.enumerate()
+            if thread.name == WATCHER_THREAD] == []
+
+    probe = instance_lock.InstanceLock(unique_lock_name)
+    assert probe.acquire() is True, "Exit must release the single-instance lock"
+    probe.release()
diff --git a/version.py b/version.py
new file mode 100644
index 0000000..5ee1c9e
--- /dev/null
+++ b/version.py
@@ -0,0 +1,13 @@
+"""The one version number: the installer, the self-test header and (later) About.
+
+`VERSION` is the only place the app's version is written. The installer takes it
+from here (`build_installer.py` passes it to ISCC with `/DAppVersion=`), so an
+`.iss` never holds a second copy that can drift, and `self_test.py` prints it in
+the report header, so the installed .exe names the build it came from.
+
+Format: MAJOR.MINOR.PATCH, digits and dots only -- the value ends up in a file
+name (`VoiceCommandsSetup-<version>.exe`), in an Inno `/D` switch and in the
+registry's Uninstall entry.
+"""
+
+VERSION = "2.0.0"
```

## Gate 1 decision (Architect)

APPROVE — approve both test-only seams (`--quit-event <name>`, and `/D`-overridable AppId, RunValue and QuitEvent; the defaults are the real values); this is not a re-scope.

Notes for the builder:
1. **Event timing.** Create the quit event right after `lock.acquire()` succeeds. Start the watcher thread only after `window` exists. A manual-reset event stays signalled, so an early `--quit` is still handled. This makes the "not running" window during startup smaller.
2. **Watcher thread.** The watcher only calls `request_exit()`. It never calls Tk, the controller or the tray. Make it a daemon with a 100 ms wait so it never blocks interpreter exit. Close the event handle as the last statement in `finally`, after `lock.release()` (L39).
3. **Run value.** The installer must not create or change the Run value at install. "Start with Windows" stays the app's own switch. Remove only the value at uninstall: use `ValueType: none` + `uninsdeletevalue`, or `RegDeleteValue` in `usUninstall`. Cite the Inno docs for the one you use. In the slow test, assert that the TEST RunValue does not exist after the silent install.
4. **Old exe without `--quit`.** The current manual install has no `--quit`, so argparse returns rc 2. `PrepareToInstall` must not hang or crash on any non-zero rc. Log the rc and continue, and let Inno's file-in-use handling take over. Describe this in "DOCS FOR ARCHITECT": before the first real setup run, the Architect exits the app from the tray.
5. **`request_quit` polling.** Close every handle that `OpenEventW` returns during polling. If the requester keeps a handle open, the event never disappears and every call times out.
6. **`version.py` and `instance_lock.py`.** Add both new modules to `PRODUCT_MODULES`/`LOCAL_MODULES` in `test_packaging.py` and to `_check_imports`. Pin `--quit` with no instance at < 2 s.
7. **Slow test cleanup.** If the slow test fails, a `finally` still runs the TEST uninstaller. It also deletes the tmp dir and the TEST Uninstall key. Paste the slow-test output in the result.
8. **Lessons.** The proposed lessons are measured and useful. The Architect files them after acceptance.

Recommendation: build as planned with notes 1-7. Notes 3 and 4 have the highest risk.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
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
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)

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