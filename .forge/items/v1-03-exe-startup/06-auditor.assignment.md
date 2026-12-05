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

## Builder diff (02d7ca9425d70589224b762ba4aa4d4f0397b61c..ee01f7d0de648f0e0e19efce33e7af623a4610f0)

```
diff --git a/BUILD.md b/BUILD.md
index e41294b..d45b71b 100644
--- a/BUILD.md
+++ b/BUILD.md
@@ -11,8 +11,8 @@ copied beside the executable.
 - PyInstaller 6.22.3: `py -3 -m pip install "pyinstaller==6.22.3"`.
   Its `Scripts\` folder is not on `PATH` here, which is why the build calls
   `py -3 -m PyInstaller`.
-- The model folder `vosk-model-small-en-us-0.15\` in the repo (Start.bat
-  downloads it on a fresh checkout).
+- The model folder `vosk-model-small-en-us-0.15\` in the repo (copy it in from a
+  working checkout: the build copies it beside the .exe).
 
 ## Build
 
@@ -54,16 +54,20 @@ dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.
 Exit code 0 means every check passed. The report lists one line per check:
 
 ```
-OK imports -- 7 modules
+OK imports -- 8 modules
 OK settings -- C:\Users\...\settings.json (1 command(s))
 OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
 OK grammar -- 1 phrase(s) + [unk]
 OK devices -- 39 device(s)
 OK tk -- withdrawn root created and destroyed
 OK tray -- pystray 64x64 icon image
+OK autostart -- Software\Microsoft\Windows\CurrentVersion\Run VoiceCommands: on
 RESULT: ok
 ```
 
+The `autostart` line READS the user's `Run` value (and says whether it points at
+this .exe); the self-test never writes the registry and never runs the migration.
+
 The same checks run from source: `py -3 app.py --self-test --report FILE`
 (add `--settings FILE` to check another settings file). The self-test opens no
 microphone stream, presses no key, shows nothing on screen and writes no
@@ -87,6 +91,31 @@ not beside the .exe, and the app looks for a relative `model_path` in its own
 folder (`listener.app_dir()`: the .exe's folder when frozen). So `build_exe.py`
 copies `vosk-model-small-en-us-0.15\` to `dist\VoiceCommands\` after the build.
 
+## Start with Windows
+
+The app owns its own autostart: no .bat file, no Startup-folder script.
+
+- **Switch:** "Start with Windows" in the tray menu, and the same switch in the
+  window's **Commands** tab under **App**.
+- **What it writes:** one value, `VoiceCommands`, in
+  `HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Run`, whose data
+  is the quoted absolute path of the running `VoiceCommands.exe`. HKCU needs no
+  administrator rights. Moving or reinstalling the exe to another folder shows
+  the switch unchecked with "points at another copy: <path>" until you turn it
+  on again (it then writes the new path).
+- **From source the switch is disabled** ("available in VoiceCommands.exe"): a
+  Run key must never point at `python.exe` + `app.py`. Run the app from source
+  with `py -3 app.py`.
+- **Migration:** the first start of the frozen app looks for
+  `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`.
+  If it starts `Start.bat` (the pre-v1-03 autostart), the app writes the Run value
+  FIRST and then deletes the .vbs, and the Status tab says "moved autostart to
+  VoiceCommands.exe". Any other .vbs is left alone with a warning. There is no
+  Enable-Startup.bat / Disable-Startup.bat any more.
+- **Tray limit:** the tray menu is rebuilt when a menu item is clicked, not when
+  the window changes a state, so a change made in the window shows in the tray at
+  the next tray click (the same as "Listening" already did).
+
 ## Notes
 
 - `--collect-all vosk` brings the native DLLs (`libvosk.dll`, `libstdc++-6.dll`,
@@ -97,5 +126,7 @@ copies `vosk-model-small-en-us-0.15\` to `dist\VoiceCommands\` after the build.
   which would otherwise drag in the whole scientific stack. If a self-test ever
   fails after a dependency upgrade, remove the `EXCLUDES` list in `build_exe.py`
   and rebuild.
-- Start.bat, the autostart VBS and the single-instance lock are unchanged: the
-  .exe and the Python app are the same program, so do not run both at once.
+- The single-instance lock is unchanged: the .exe and the Python app are the same
+  program, so do not run both at once. The batch files (`Start.bat`,
+  `Start-Console.bat`, `Enable-Startup.bat`, `Disable-Startup.bat`) were removed
+  in v1-03: start the .exe, or `py -3 app.py` from source.
diff --git a/Disable-Startup.bat b/Disable-Startup.bat
deleted file mode 100644
index ca09b25..0000000
--- a/Disable-Startup.bat
+++ /dev/null
@@ -1,4 +0,0 @@
-@echo off
-set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
-if exist "%S%" (del "%S%" & echo Done. Discord Clip Voice will no longer start with Windows.) else (echo It was not set to start with Windows.)
-pause
diff --git a/Enable-Startup.bat b/Enable-Startup.bat
deleted file mode 100644
index 9cfb912..0000000
--- a/Enable-Startup.bat
+++ /dev/null
@@ -1,5 +0,0 @@
-@echo off
-set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
-> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat"" /hidden", 0, False
-echo Done. Discord Clip Voice will now start hidden with Windows (tray icon, no console).
-pause
diff --git a/Start-Console.bat b/Start-Console.bat
deleted file mode 100644
index e6ea571..0000000
--- a/Start-Console.bat
+++ /dev/null
@@ -1,40 +0,0 @@
-@echo off
-title Discord Clip Voice (console)
-cd /d "%~dp0"
-
-rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
-if "%VCV_DRY_RUN%"=="1" (
-  echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-  echo py -3 discord_clip_voice.py
-  exit /b 0
-)
-
-rem --- find Python, install it if missing ---
-set "PY="
-py -3 --version >nul 2>&1 && set "PY=py -3"
-if not defined PY (
-  echo Installing Python...
-  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
-  set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe -3"
-)
-
-rem --- download the English speech model once ---
-if not exist "vosk-model-small-en-us-0.15" (
-  echo Downloading speech model...
-  curl.exe -L -o model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
-  tar -xf model.zip
-  del model.zip
-)
-
-rem --- install packages (fast after the first time) ---
-%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-if errorlevel 1 (
-  echo The package install failed. Fix the error above, then run Start-Console.bat again.
-  >> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
-  pause
-  exit /b 1
-)
-
-rem --- console listener: prints its events, useful when debugging ---
-%PY% discord_clip_voice.py
-pause
diff --git a/Start.bat b/Start.bat
deleted file mode 100644
index 41a9c8a..0000000
--- a/Start.bat
+++ /dev/null
@@ -1,73 +0,0 @@
-@echo off
-title Discord Clip Voice
-cd /d "%~dp0"
-
-rem --- /hidden: started by the login VBS, where a console is neither read nor closed ---
-set "HIDDEN="
-if /i "%~1"=="/hidden" set "HIDDEN=1"
-
-rem --- the one visible message of a hidden-mode failure.
-rem     Docs: Microsoft Learn, System.Windows.MessageBox.Show(String, String,
-rem     MessageBoxButton, MessageBoxImage). The text stays clear of ' & | < > % )
-set "MSGBOX=powershell -NoProfile -NonInteractive -WindowStyle Hidden -Command "Add-Type -AssemblyName PresentationFramework;[System.Windows.MessageBox]::Show('Discord Clip Voice did not start. See start-error.log in the Discord Clip Voice folder.','Discord Clip Voice','OK','Warning')""
-
-rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
-if not "%VCV_DRY_RUN%"=="1" goto :real
-echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-echo start "" pyw -3 app.py
-rem --- test-only switch: take the failure branch with no real pip failure ---
-if /i "%VCV_FORCE_FAIL%"=="pip" goto :fail_pip
-if defined HIDDEN echo rem on failure this would show: %MSGBOX%
-exit /b 0
-
-:real
-rem --- find Python, install it if missing ---
-set "PY="
-py -3 --version >nul 2>&1 && set "PY=py -3"
-if not defined PY (
-  echo Installing Python...
-  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
-  set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe -3"
-)
-
-rem --- the windowless launcher (pyw.exe) sits next to the launcher py.exe ---
-set "PYW=pyw"
-if not "%PY%"=="py -3" set "PYW=%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe"
-
-rem --- download the English speech model once ---
-if not exist "vosk-model-small-en-us-0.15" (
-  echo Downloading speech model...
-  curl.exe -L -o model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
-  tar -xf model.zip
-  del model.zip
-)
-
-rem --- install packages (fast after the first time) ---
-%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-if errorlevel 1 goto :fail_pip
-
-rem --- start the tray app with no console window ---
-start "" "%PYW%" -3 app.py
-if errorlevel 1 goto :fail_start
-exit /b 0
-
-:fail_pip
-echo The package install failed. Fix the error above, then run Start.bat again.
->> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
-goto :fail
-
-:fail_start
-echo The tray app did not start. See start-error.log.
->> "%~dp0start-error.log" echo [%DATE% %TIME%] could not start %PYW%
-goto :fail
-
-:fail
-if not defined HIDDEN goto :fail_visible
-if "%VCV_DRY_RUN%"=="1" echo rem on failure this would show: %MSGBOX%
-if "%VCV_DRY_RUN%"=="1" exit /b 1
-%MSGBOX%
-exit /b 1
-
-:fail_visible
-pause
-exit /b 1
diff --git a/app.py b/app.py
index 3f412ae..3f52e62 100644
--- a/app.py
+++ b/app.py
@@ -75,6 +75,10 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
     previous_sigint = None
     try:
         controller = AppController()
+        # Start with Windows (v1-03): frozen only, so this is a no-op from source.
+        # The old Startup-folder .vbs becomes the Run key entry before the tray
+        # and the window show the state, and it also reads the real Run key once.
+        controller.migrate_autostart()
         window = StatusWindow(controller, on_exit=shutdown)
         tray = TrayIcon(controller, on_exit=request_exit,
                         on_open=lambda: window.request("open"))
diff --git a/autostart.py b/autostart.py
new file mode 100644
index 0000000..95ec0d9
--- /dev/null
+++ b/autostart.py
@@ -0,0 +1,183 @@
+"""
+"Start with Windows": one value in the user's Run key, no admin, no .bat.
+
+Mechanism -- Microsoft, "Run and RunOnce Registry Keys"
+(https://learn.microsoft.com/en-us/windows/win32/setupapi/run-and-runonce-registry-keys):
+`HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Run` holds one
+command per value, each command runs at every login of THIS user, and HKCU needs
+no elevation (an HKLM value would). A path with a space must be quoted, so the
+data written here is the quoted absolute path of the running .exe.
+
+Only the stdlib `winreg` module is used
+(https://docs.python.org/3/library/winreg.html): it ships with the runtime, so
+requirements.txt does not change. Measured on this PC: a create + SetValueEx is
+0.02-0.31 ms and an OpenKey + QueryValueEx is 0.03 ms -- far inside the 100 ms
+the Tk thread may ever spend (v1-01a L31).
+
+`sys.executable` is the running .exe ONLY when PyInstaller froze the app; from
+source it is python.exe. A Run key must never point at python.exe + app.py, so
+`frozen()` gates the switch: from source it is shown disabled ("available in
+VoiceCommands.exe") and `enable()` refuses.
+
+Every function takes `key_path` / `value_name`, so the tests use their own key
+under `HKCU\\Software\\VoiceCommandsTest\\...`: the real Run key and the real
+Startup folder are never written by a test (tests/conftest.py fails such a write).
+"""
+
+import os
+import sys
+import winreg
+
+RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
+RUN_VALUE = "VoiceCommands"
+VBS_NAME = "DiscordClipVoice.vbs"
+STARTUP_PATH = r"Microsoft\Windows\Start Menu\Programs\Startup"
+
+AVAILABLE_IN_EXE = "available in VoiceCommands.exe"
+OTHER_COPY = "points at another copy: {path}"
+VBS_NOT_OURS = ("{name} was left alone: it does not start Start.bat")
+AUTOSTART_MOVED = "moved autostart to VoiceCommands.exe"
+
+
+def frozen():
+    """True when PyInstaller froze this app, i.e. sys.executable is the .exe.
+
+    A seam on purpose: the tests patch THIS, never `sys.frozen`, which
+    listener.app_dir() also reads.
+    """
+    return bool(getattr(sys, "frozen", False))
+
+
+def available():
+    """True when the switch can work at all: a frozen build, nothing else."""
+    return frozen()
+
+
+def running_exe():
+    """The running .exe (quoted data for the Run key), or None from source."""
+    return os.path.abspath(sys.executable) if frozen() else None
+
+
+def parse_path(data):
+    """The executable a Run value names: the value without its quotes."""
+    return data.strip().strip('"').strip()
+
+
+def same_path(first, second):
+    """Do two paths name the same file on Windows (case, separators, dots)?"""
+    return (os.path.normcase(os.path.abspath(first))
+            == os.path.normcase(os.path.abspath(second)))
+
+
+def read_value(key_path=RUN_KEY, value_name=RUN_VALUE):
+    """The Run value's data, or None when the key or the value is absent (READ).
+
+    Any OSError reads as absent: a UI must not die on a registry that another
+    program has locked, and the switch then shows unchecked (a write reports
+    its own error).
+    """
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
+                            winreg.KEY_READ) as key:
+            data, kind = winreg.QueryValueEx(key, value_name)
+    except OSError:
+        return None
+    return data if isinstance(data, str) and data else None
+
+
+def is_enabled(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
+    """Is autostart on? With no explicit exe_path: this .exe, or (from source)
+    only whether the value exists at all (v1-03 N1).
+    """
+    data = read_value(key_path, value_name)
+    if data is None:
+        return False
+    target = running_exe() if exe_path is None else exe_path
+    if target is None:
+        return True
+    return same_path(parse_path(data), target)
+
+
+def reason(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
+    """Why the switch is disabled or unchecked, or "" when it simply works."""
+    target = running_exe() if exe_path is None else exe_path
+    if target is None:
+        return AVAILABLE_IN_EXE
+    data = read_value(key_path, value_name)
+    if data is None:
+        return ""
+    saved = parse_path(data)
+    if not same_path(saved, target):
+        return OTHER_COPY.format(path=saved)
+    return ""
+
+
+def enable(exe_path=None, key_path=RUN_KEY, value_name=RUN_VALUE):
+    """Point the Run key at `exe_path` (default: the running .exe); returns it.
+
+    Raises RuntimeError from source: a Run key must never point at python.exe.
+    """
+    target = running_exe() if exe_path is None else exe_path
+    if target is None:
+        raise RuntimeError(AVAILABLE_IN_EXE)
+    target = os.path.abspath(target)
+    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, key_path, 0,
+                            winreg.KEY_SET_VALUE) as key:
+        winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, '"' + target + '"')
+    return target
+
+
+def disable(key_path=RUN_KEY, value_name=RUN_VALUE):
+    """Remove the Run value; True when it removed one, no-op when absent."""
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
+                            winreg.KEY_SET_VALUE) as key:
+            winreg.DeleteValue(key, value_name)
+    except FileNotFoundError:
+        return False
+    return True
+
+
+def startup_folder():
+    """The user's Startup folder (the .vbs lived here before v1-03)."""
+    return os.path.join(os.environ.get("APPDATA", ""), STARTUP_PATH)
+
+
+def startup_vbs(folder=None):
+    """The old login script's path; `folder` is injectable for the tests."""
+    return os.path.join(startup_folder() if folder is None else folder, VBS_NAME)
+
+
+def migrate(startup_folder=None, exe_path=None, key_path=RUN_KEY,
+            value_name=RUN_VALUE):
+    """Move the old Startup-folder .vbs onto the Run key. (changed, message).
+
+    Frozen only: from source there is no .exe to start. The order is
+    load-bearing (v1-03 N3): the Run value is ENABLED FIRST and the .vbs is
+    deleted only after that succeeded, so a failed write never loses autostart.
+    A .vbs that does not start Start.bat is somebody else's: kept, and the
+    message says so.
+    """
+    target = running_exe() if exe_path is None else exe_path
+    if target is None:
+        return False, ""
+    path = startup_vbs(startup_folder)
+    if not os.path.isfile(path):
+        return False, ""
+    try:
+        with open(path, encoding="utf-8", errors="replace") as handle:
+            text = handle.read()
+    except OSError as exc:
+        return False, f"could not read {VBS_NAME}: {exc}"
+    if "start.bat" not in text.lower():
+        return False, VBS_NOT_OURS.format(name=VBS_NAME)
+    try:
+        enable(exe_path=target, key_path=key_path, value_name=value_name)
+    except (OSError, RuntimeError) as exc:
+        return False, f"could not enable Start with Windows: {exc}"
+    try:
+        os.remove(path)
+    except OSError as exc:
+        return True, (f"autostart moved, but {VBS_NAME} could not be removed: "
+                      f"{exc}")
+    return True, AUTOSTART_MOVED
diff --git a/controller.py b/controller.py
index 109a199..d21bc06 100644
--- a/controller.py
+++ b/controller.py
@@ -28,6 +28,7 @@ import queue
 import threading
 import time
 
+import autostart
 import settings
 from listener import (Listener, Model, input_device_names, reinitialize_audio,
                       resolve_model_path)
@@ -42,6 +43,7 @@ HISTORY_SIZE = 50     # the window shows the newest 20 of these
 STATE_LISTENING = "listening"
 STATE_PAUSED = "paused"
 STATE_ERROR = "error"
+AUTOSTART_FAILED = "could not change Start with Windows: {error}"
 ENDED_MESSAGE = "listener ended"
 RESTART_MESSAGE = "could not restart, try again"
 CLOSED_MESSAGE = "the app is closing"
@@ -77,9 +79,13 @@ class AppController:
     settings / settings_errors: the loaded settings, the commands editor's base.
     Both stay None / [] until ensure_editor_ready() runs or a start loads the
     file: building the controller must not touch settings.json.
+    autostart_key_path / autostart_value_name: the Run key to read and write.
+    The real one by default; the tests pass their own key, so a test never
+    touches the real HKCU Run key.
     """
 
-    def __init__(self, settings_path=None, listener_factory=None, model=None):
+    def __init__(self, settings_path=None, listener_factory=None, model=None,
+                 autostart_key_path=None, autostart_value_name=None):
         self.settings_path = settings_path
         self._factory = listener_factory
         self.events = queue.Queue()
@@ -96,6 +102,20 @@ class AppController:
         self.settings = None         # the commands editor's base, loaded lazily
         self.settings_errors = []
         self.history = collections.deque(maxlen=HISTORY_SIZE)
+        # "Start with Windows" (v1-03). Nothing is read here: refresh_autostart()
+        # reads the Run key once the app starts, so building a controller never
+        # touches the registry (a test builds one on every case).
+        self.autostart_key_path = (autostart.RUN_KEY if autostart_key_path is None
+                                   else autostart_key_path)
+        self.autostart_value_name = (autostart.RUN_VALUE
+                                     if autostart_value_name is None
+                                     else autostart_value_name)
+        self.autostart_available = autostart.available()
+        self.autostart_enabled = False
+        self.autostart_reason = "" if self.autostart_available else autostart.AVAILABLE_IN_EXE
+        # The migration's one status line ("moved autostart to ..."): a field,
+        # never `warnings`, because _start_locked() clears those on every start.
+        self.autostart_message = None
         self._subscribers = []
         self._toggle_lock = threading.Lock()   # one start/stop at a time
         self._run_lock = threading.Lock()      # guards _listener / listening / settings
@@ -148,6 +168,62 @@ class AppController:
         """
         self._subscribers.append(callback)
 
+    # ---- Start with Windows (the HKCU Run key) ----------------------------
+    def refresh_autostart(self):
+        """Read the Run key and tell the UI; after app start and every change.
+
+        Measured: an OpenKey + QueryValueEx is 0.03 ms, so this may run on the
+        caller's thread. The write (enable/disable) is the caller's business:
+        the window gives it a worker (L31), the tray already runs off Tk.
+        """
+        enabled = autostart.is_enabled(key_path=self.autostart_key_path,
+                                       value_name=self.autostart_value_name)
+        available = autostart.available()
+        reason = autostart.reason(key_path=self.autostart_key_path,
+                                  value_name=self.autostart_value_name)
+        with self._run_lock:
+            self.autostart_enabled = enabled
+            self.autostart_available = available
+            self.autostart_reason = reason
+        self._notify()
+
+    def set_autostart(self, enabled):
+        """Turn Start with Windows on/off; (ok, message). Never from a Tk click.
+
+        The state shown afterwards is always the REAL registry state, so a
+        refused write (from source) or a failed one reverts the switch.
+        """
+        try:
+            if enabled:
+                autostart.enable(key_path=self.autostart_key_path,
+                                 value_name=self.autostart_value_name)
+            else:
+                autostart.disable(key_path=self.autostart_key_path,
+                                  value_name=self.autostart_value_name)
+        except (OSError, RuntimeError) as exc:
+            message = AUTOSTART_FAILED.format(error=exc)
+        else:
+            message = None
+        self.refresh_autostart()
+        return message is None, message
+
+    def migrate_autostart(self, startup_folder=None):
+        """Move the old Startup-folder .vbs to the Run key (frozen only).
+
+        Called once by app.py at start, before the tray and the window exist.
+        (changed, message); the message is kept in `autostart_message` so it
+        survives a listener restart and shows in the Status tab.
+        """
+        changed, message = autostart.migrate(
+            startup_folder=startup_folder,
+            key_path=self.autostart_key_path,
+            value_name=self.autostart_value_name)
+        if message:
+            with self._run_lock:
+                self.autostart_message = message
+        self.refresh_autostart()
+        return changed, message
+
     # ---- listening on/off -------------------------------------------------
     def start_listener(self):
         """Load the settings and run ONE new Listener.
@@ -546,7 +622,11 @@ class AppController:
                     "history": tuple(self.history),
                     "warnings": tuple(self.warnings),
                     "errors": tuple(self.errors),
-                    "message": self.message}
+                    "message": self.message,
+                    "autostart_enabled": self.autostart_enabled,
+                    "autostart_available": self.autostart_available,
+                    "autostart_reason": self.autostart_reason,
+                    "autostart_message": self.autostart_message}
 
     def _notify(self):
         for callback in list(self._subscribers):
diff --git a/self_test.py b/self_test.py
index ea47a55..6aeab78 100644
--- a/self_test.py
+++ b/self_test.py
@@ -19,6 +19,7 @@ What it proves, one line each:
   devices   sounddevice.query_devices(): the device list only, NO stream opened
   tk        a WITHDRAWN CustomTkinter root, created, checked, destroyed
   tray      pystray + the tray icon image (never icon.run())
+  autostart the HKCU Run value, READ only: this check never writes it
 
 `app.main` calls this BEFORE the single-instance lock, so it works while the
 user's tray app holds the lock. Exit code 0 = every check OK, 1 = any FAIL.
@@ -57,7 +58,7 @@ def _check_imports():
     import importlib
 
     names = ("listener", "settings", "controller", "tray", "window",
-             "instance_lock", "keyboard")
+             "instance_lock", "autostart", "keyboard")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
@@ -118,6 +119,16 @@ def _check_tray():
     return f"pystray {ICON_SIZE}x{ICON_SIZE} icon image"
 
 
+def _check_autostart():
+    """winreg + autostart import and the Run value READS; nothing is written."""
+    import autostart
+
+    saved = autostart.read_value()
+    state = "on" if autostart.is_enabled() else "off"
+    detail = f"{autostart.RUN_KEY} {autostart.RUN_VALUE}: {state}"
+    return detail + (f" ({saved})" if saved else "")
+
+
 def run_self_test(settings_path=None, report_path=None):
     """Run every check, report it, return the process exit code (0 = all OK)."""
     import listener
@@ -161,6 +172,7 @@ def run_self_test(settings_path=None, report_path=None):
     check("devices", _check_devices)
     check("tk", _check_tk)
     check("tray", _check_tray)
+    check("autostart", _check_autostart)
 
     lines.append(f"RESULT: {'failed' if failed else 'ok'}")
     text = "\n".join(lines) + "\n"
diff --git a/tests/conftest.py b/tests/conftest.py
index 1cfe766..f816f8b 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -50,6 +50,143 @@ def no_real_appdata(monkeypatch):
 TCL_INIT_ATTEMPTS = 5
 TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init
 
+# The one autostart location a test must never write (v1-03 N4). The tests use
+# `HKCU\Software\VoiceCommandsTest\...` (autostart.py takes key_path /
+# value_name), and a tmp folder for the old Startup .vbs.
+REAL_RUN_KEYS = ("currentversion\\run", "currentversion\\runonce")
+
+
+def real_startup_folder():
+    """The user's Startup folder, taken from APPDATA at fixture setup time."""
+    appdata = os.environ.get("APPDATA", "")
+    return os.path.normcase(os.path.abspath(os.path.join(
+        appdata, "Microsoft", "Windows", "Start Menu", "Programs", "Startup")))
+
+
+def _is_real_run_key(key_path):
+    """Is this key path (or a key below it) the real Run/RunOnce key?"""
+    path = os.path.normcase(str(key_path)).replace("/", "\\").strip("\\")
+    return any(path == tail or path.endswith("\\" + tail)
+               or ("\\" + tail + "\\") in path for tail in REAL_RUN_KEYS)
+
+
+def _is_real_startup_path(target, folder):
+    """Is this path inside the real Startup folder (and not a tmp copy)?"""
+    if not folder or not isinstance(target, (str, bytes, os.PathLike)):
+        return False
+    try:
+        path = os.path.normcase(os.path.abspath(os.fspath(target)))
+    except (TypeError, ValueError):
+        return False
+    return path == folder or path.startswith(folder + os.sep)
+
+
+@pytest.fixture(autouse=True)
+def no_real_autostart(monkeypatch):
+    """Fail any write to the real HKCU Run key or the real Startup folder.
+
+    Every autostart test passes its own key path; this guard is the safety net
+    for the one that forgets (v1-03 N4, L35). Registry handles opened through
+    OpenKey/CreateKeyEx are remembered (and kept alive, so their identity cannot
+    be reused), so a write is allowed only through a handle the guard itself
+    opened for a non-Run key; a write straight on HKEY_CURRENT_USER is refused.
+    """
+    import winreg
+
+    folder = real_startup_folder()
+    opened = {}          # id(PyHKEY) -> the sub_key it was opened with
+    keep = []            # keeps each PyHKEY alive: no id can be reused
+
+    def tracked(original):
+        def wrapper(key, sub_key=None, *args, **kwargs):
+            handle = original(key, sub_key, *args, **kwargs)
+            opened[id(handle)] = "" if sub_key is None else str(sub_key)
+            keep.append(handle)
+            return handle
+        return wrapper
+
+    def guarded_write(original):
+        def wrapper(key, *args, **kwargs):
+            sub_key = opened.get(id(key))
+            if sub_key is None:
+                raise AssertionError(
+                    "a test wrote the registry through a handle the guard did "
+                    "not open (an autostart test must pass its own key_path)")
+            if _is_real_run_key(sub_key):
+                raise AssertionError(
+                    f"a test wrote the real autostart key: {sub_key}")
+            return original(key, *args, **kwargs)
+        return wrapper
+
+    def guarded_remove(original):
+        def wrapper(path, *args, **kwargs):
+            if _is_real_startup_path(path, folder):
+                raise AssertionError(
+                    f"a test wrote the real Startup folder: {path}")
+            return original(path, *args, **kwargs)
+        return wrapper
+
+    def guarded_relocate(original):
+        def wrapper(src, dst, *args, **kwargs):
+            for path in (src, dst):
+                if _is_real_startup_path(path, folder):
+                    raise AssertionError(
+                        f"a test wrote the real Startup folder: {path}")
+            return original(src, dst, *args, **kwargs)
+        return wrapper
+
+    for name in ("OpenKey", "CreateKey", "CreateKeyEx"):
+        monkeypatch.setattr(winreg, name, tracked(getattr(winreg, name)))
+    for name in ("SetValue", "SetValueEx", "DeleteValue", "DeleteKey",
+                 "DeleteKeyEx"):
+        monkeypatch.setattr(winreg, name, guarded_write(getattr(winreg, name)))
+    for name in ("remove", "unlink"):
+        monkeypatch.setattr(os, name, guarded_remove(getattr(os, name)))
+    for name in ("rename", "replace"):
+        monkeypatch.setattr(os, name, guarded_relocate(getattr(os, name)))
+    yield
+
+
+def _drop_key_tree(key_path):
+    """Delete one test key's values, the key, and its now-empty parent."""
+    import winreg
+
+    parent, name = key_path.rsplit("\\", 1)
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0,
+                            winreg.KEY_ALL_ACCESS) as key:
+            names = [winreg.EnumValue(key, index)[0]
+                     for index in range(winreg.QueryInfoKey(key)[1])]
+            for value_name in names:
+                winreg.DeleteValue(key, value_name)
+    except FileNotFoundError:
+        pass
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, parent, 0,
+                            winreg.KEY_ALL_ACCESS) as key:
+            winreg.DeleteKey(key, name)
+    except OSError:
+        pass
+    grand, parent_name = parent.rsplit("\\", 1)
+    try:
+        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, grand, 0,
+                            winreg.KEY_ALL_ACCESS) as key:
+            winreg.DeleteKey(key, parent_name)
+    except OSError:
+        pass                      # not empty: another test's key lives there
+
+
+@pytest.fixture
+def autostart_test_key():
+    """A throwaway key below HKCU Software\\VoiceCommandsTest (one uuid).
+
+    Never the real Run key: autostart.py takes key_path/value_name for exactly
+    this. The key and its parent are removed even when the test fails.
+    """
+    key_path = "Software\\VoiceCommandsTest\\" + uuid.uuid4().hex
+    yield key_path
+    _drop_key_tree(key_path)
+
 
 @pytest.fixture(autouse=True, scope="session")
 def retry_tcl_init():
diff --git a/tests/test_autostart.py b/tests/test_autostart.py
new file mode 100644
index 0000000..db24f66
--- /dev/null
+++ b/tests/test_autostart.py
@@ -0,0 +1,266 @@
+"""Start with Windows: the HKCU Run value, and the migration of the old .vbs.
+
+Every test uses a throwaway key under `HKCU\\Software\\VoiceCommandsTest\\<uuid>`
+(the `autostart_test_key` fixture) and, for the migration, a tmp folder instead of
+the user's Startup folder. tests/conftest.py fails any write to the real Run key
+or the real Startup folder, and one test here proves that guard trips.
+
+`autostart` is this item's module, so it is imported through
+`app_helpers.tray_module` inside each test: on the pre-fix tree that reads as a
+plain assertion ("not built yet"), never as an interpreter load error.
+
+Measured on this PC (winreg, not elevated): CreateKeyEx + SetValueEx round-trips
+`"C:\\...\\VoiceCommands.exe"` byte-exact; OpenKey + QueryValueEx 0.03 ms.
+"""
+
+import os
+import sys
+import winreg
+
+import pytest
+
+import app_helpers
+import conftest
+
+EXE = r"C:\Users\test user\AppData\Local\Programs\VoiceCommands\VoiceCommands.exe"
+OTHER = r"D:\old\VoiceCommands.exe"
+VBS_TEXT = ('CreateObject("WScript.Shell").Run """C:\\repo\\Start.bat"" '
+            '/hidden", 0, False\r\n')
+
+
+def make_vbs(tmp_path, text=VBS_TEXT, name="DiscordClipVoice.vbs"):
+    """A Startup folder in tmp_path with one .vbs, as Enable-Startup.bat wrote it."""
+    folder = tmp_path / "Startup"
+    folder.mkdir(exist_ok=True)
+    vbs = folder / name
+    vbs.write_text(text, encoding="utf-8")
+    return folder, vbs
+
+
+# ---- the Run value -------------------------------------------------------
+
+def test_enable_disable_round_trip_on_the_test_key(autostart_test_key):
+    """enable() writes the QUOTED absolute path; disable() removes it, twice-safe."""
+    autostart = app_helpers.tray_module("autostart")
+    key = autostart_test_key
+
+    assert autostart.RUN_VALUE == "VoiceCommands"
+    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False
+
+    assert autostart.enable(exe_path=EXE, key_path=key) == EXE
+    assert autostart.read_value(key) == f'"{EXE}"'
+    assert autostart.is_enabled(exe_path=EXE, key_path=key) is True
+
+    assert autostart.disable(key_path=key) is True
+    assert autostart.read_value(key) is None
+    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False
+    assert autostart.disable(key_path=key) is False, "a missing value is a no-op"
+
+
+def test_a_value_that_points_at_another_copy_is_not_enabled(autostart_test_key):
+    """N1: checked only for THIS .exe; the reason names the other copy."""
+    autostart = app_helpers.tray_module("autostart")
+    key = autostart_test_key
+
+    autostart.enable(exe_path=OTHER, key_path=key)
+
+    assert autostart.is_enabled(exe_path=OTHER, key_path=key) is True
+    assert autostart.is_enabled(exe_path=EXE, key_path=key) is False
+    assert autostart.reason(exe_path=OTHER, key_path=key) == ""
+    reason = autostart.reason(exe_path=EXE, key_path=key)
+    assert "points at another copy" in reason and OTHER in reason
+
+    autostart.enable(exe_path=EXE, key_path=key)          # the switch's ON
+    assert autostart.is_enabled(exe_path=EXE, key_path=key) is True
+
+
+def test_from_source_the_switch_is_unavailable_and_enable_refuses(
+        autostart_test_key, monkeypatch):
+    """A Run key must never point at python.exe/app.py (design 2)."""
+    autostart = app_helpers.tray_module("autostart")
+    key = autostart_test_key
+    monkeypatch.setattr(autostart, "frozen", lambda: False)
+
+    assert autostart.available() is False
+    assert autostart.running_exe() is None
+    assert autostart.reason() == "available in VoiceCommands.exe"
+
+    with pytest.raises(RuntimeError):
+        autostart.enable(key_path=key)
+    assert autostart.read_value(key) is None, "a refused enable wrote the key"
+
+    # From source the checkmark only says whether a value exists (N1).
+    autostart.enable(exe_path=EXE, key_path=key)
+    assert autostart.is_enabled(key_path=key) is True
+
+
+# ---- the migration -------------------------------------------------------
+
+def test_migration_moves_the_start_bat_vbs_to_the_run_key_V103_REG(
+        autostart_test_key, tmp_path):
+    """REGRESSION: V103_REG - the app moves the old Start.bat autostart to the Run key.
+
+    Before v1-03 the login entry was a Startup-folder .vbs that ran Start.bat and
+    nothing in the app looked at the Run key: the .vbs stayed and no value was
+    written. Now the value is enabled for this .exe, the .vbs is deleted, and one
+    status line reports it.
+    """
+    autostart = app_helpers.tray_module("autostart")
+    folder, vbs = make_vbs(tmp_path)
+
+    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert changed is True
+    assert message == "moved autostart to VoiceCommands.exe"
+    assert not vbs.exists(), "the old login script must be gone"
+    assert autostart.read_value(autostart_test_key) == f'"{EXE}"'
+    assert autostart.is_enabled(exe_path=EXE, key_path=autostart_test_key) is True
+
+
+def test_migration_keeps_a_vbs_that_does_not_start_start_bat(autostart_test_key,
+                                                             tmp_path):
+    """Somebody else's login script: kept, and the message says so."""
+    autostart = app_helpers.tray_module("autostart")
+    folder, vbs = make_vbs(tmp_path, text='Run "something-else.exe", 0, False\n')
+
+    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert changed is False
+    assert vbs.exists()
+    assert "left alone" in message
+    assert autostart.read_value(autostart_test_key) is None
+
+
+def test_migration_without_a_vbs_does_nothing(autostart_test_key, tmp_path):
+    """A first run (or a fresh folder): no message, no key."""
+    autostart = app_helpers.tray_module("autostart")
+
+    changed, message = autostart.migrate(startup_folder=str(tmp_path / "Startup"),
+                                         exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert (changed, message) == (False, "")
+    assert autostart.read_value(autostart_test_key) is None
+
+
+def test_migration_never_runs_from_source(autostart_test_key, tmp_path, monkeypatch):
+    """Nothing to start from source: the .vbs is left where it is."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: False)
+    folder, vbs = make_vbs(tmp_path)
+
+    changed, message = autostart.migrate(startup_folder=str(folder),
+                                         key_path=autostart_test_key)
+
+    assert (changed, message) == (False, "")
+    assert vbs.exists()
+    assert autostart.read_value(autostart_test_key) is None
+
+
+def test_a_failed_write_keeps_the_vbs(autostart_test_key, tmp_path, monkeypatch):
+    """N3: enable FIRST, delete after -- a failed write must not lose autostart."""
+    autostart = app_helpers.tray_module("autostart")
+    folder, vbs = make_vbs(tmp_path)
+
+    def refuse(**kwargs):
+        raise OSError("access denied")
+
+    monkeypatch.setattr(autostart, "enable", refuse)
+
+    changed, message = autostart.migrate(startup_folder=str(folder), exe_path=EXE,
+                                         key_path=autostart_test_key)
+
+    assert changed is False
+    assert vbs.exists(), "the .vbs is the only autostart left; keep it"
+    assert "could not enable" in message
+
+
+def test_the_tray_item_follows_the_registry_both_ways(autostart_test_key, tmp_path,
+                                                     model, monkeypatch):
+    """L19: the menu's checked state is read from the controller, never cached."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    controller.refresh_autostart()
+    tray = app_helpers.make_tray(controller)
+    try:
+        item = next(item for item in tray.icon.menu
+                    if item.text == "Start with Windows")
+        assert item.enabled is True
+        assert item.checked is False
+
+        item(tray.icon)                     # what a click on the menu runs
+        assert app_helpers.wait_until(lambda: controller.autostart_enabled)
+        assert item.checked is True
+        saved = autostart.parse_path(autostart.read_value(autostart_test_key))
+        assert saved == sys.executable
+        assert autostart.is_enabled(exe_path=sys.executable,
+                                    key_path=autostart_test_key) is True
+
+        item(tray.icon)                     # and off again, from the same place
+        assert app_helpers.wait_until(lambda: not controller.autostart_enabled)
+        assert item.checked is False
+        assert autostart.read_value(autostart_test_key) is None
+    finally:
+        tray.stop()
+        controller.exit()
+
+
+# ---- the controller's one status line (N3) --------------------------------
+
+def test_the_migration_line_survives_a_listener_restart(autostart_test_key, tmp_path,
+                                                        model, monkeypatch):
+    """N3: the status line is a controller field, not `warnings` (a start clears those)."""
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    folder, vbs = make_vbs(tmp_path)
+    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    try:
+        changed, message = controller.migrate_autostart(startup_folder=str(folder))
+
+        assert changed is True
+        assert message == "moved autostart to VoiceCommands.exe"
+        assert not vbs.exists()
+        snapshot = controller.snapshot()
+        assert snapshot["autostart_message"] == message
+        assert snapshot["autostart_enabled"] is True
+
+        assert controller.start_listener() is True
+        snapshot = controller.snapshot()
+        assert snapshot["warnings"] == (), "a start clears the warnings"
+        assert snapshot["autostart_message"] == message
+    finally:
+        controller.stop_listener()
+        controller.exit()
+
+
+# ---- the conftest guard (N4) ---------------------------------------------
+
+def test_the_guard_refuses_a_write_to_the_real_run_key(autostart_test_key):
+    """A real Run key write fails the test, and proves the guard itself trips."""
+    autostart = app_helpers.tray_module("autostart")
+    # READ access: even without the guard this could never modify the value.
+    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, autostart.RUN_KEY, 0,
+                        winreg.KEY_READ) as key:
+        with pytest.raises(AssertionError):
+            winreg.SetValueEx(key, autostart.RUN_VALUE, 0, winreg.REG_SZ,
+                              '"C:\\fake\\VoiceCommands.exe"')
+        with pytest.raises(AssertionError):
+            winreg.DeleteValue(key, autostart.RUN_VALUE)
+    # The test-only key still works, so the guard is not simply a blanket ban.
+    assert autostart.enable(exe_path=EXE, key_path=autostart_test_key) == EXE
+
+
+def test_the_guard_refuses_a_write_to_the_real_startup_folder():
+    """The migration's one write is a delete: it may never hit the real folder."""
+    target = os.path.join(conftest.real_startup_folder(), "no-such-file-v1-03.vbs")
+    with pytest.raises(AssertionError):
+        os.remove(target)
+    with pytest.raises(AssertionError):
+        os.rename(target, target + ".moved")
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
new file mode 100644
index 0000000..6c62c30
--- /dev/null
+++ b/tests/test_packaging.py
@@ -0,0 +1,69 @@
+"""Packaging facts: requirements.txt covers every non-stdlib product import.
+
+Moved here from tests/test_startup_bats.py when v1-03 removed the .bat files --
+that module held the only requirements-coverage check, so deleting it wholesale
+would have lost it. `autostart.py` is in the list: it imports only the stdlib
+(`winreg`), which is exactly what this guard proves (no new dependency).
+"""
+
+import ast
+import sys
+from pathlib import Path
+
+REPO = Path(__file__).resolve().parent.parent
+
+RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
+                    "customtkinter"]
+# import name -> distribution name, only where they differ
+IMPORT_TO_PACKAGE = {"PIL": "pillow"}
+PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
+                   "listener.py", "settings.py", "instance_lock.py", "autostart.py"]
+LOCAL_MODULES = {"app", "autostart", "controller", "instance_lock", "listener",
+                 "model_locator", "self_test", "settings", "tray", "window"}
+
+
+def test_every_product_module_exists():
+    """A name in the list below that is not a file would silently skip its imports."""
+    missing = [name for name in PRODUCT_MODULES if not (REPO / name).is_file()]
+    assert missing == []
+
+
+def test_requirements_txt_covers_every_third_party_import():
+    requirements = REPO / "requirements.txt"
+    assert requirements.exists(), "requirements.txt lists the runtime packages"
+
+    names = []
+    for line in requirements.read_text(encoding="utf-8").splitlines():
+        line = line.split("#")[0].strip()
+        if not line:
+            continue
+        for sep in ("==", ">=", "<=", "~=", ">", "<", "["):
+            line = line.split(sep)[0]
+        names.append(line.strip().lower())
+
+    assert sorted(names) == sorted(RUNTIME_PACKAGES)
+
+    # every non-stdlib, non-local root imported by the product code
+    imported = set()
+    for module in PRODUCT_MODULES:
+        tree = ast.parse((REPO / module).read_text(encoding="utf-8"), filename=module)
+        for node in ast.walk(tree):
+            if isinstance(node, ast.Import):
+                roots = [alias.name.split(".")[0] for alias in node.names]
+            elif (isinstance(node, ast.ImportFrom) and node.level == 0
+                  and node.module):
+                roots = [node.module.split(".")[0]]
+            else:
+                continue
+            for root in roots:
+                if root in sys.stdlib_module_names or root in LOCAL_MODULES:
+                    continue
+                imported.add(IMPORT_TO_PACKAGE.get(root, root.lower()))
+
+    assert imported == set(RUNTIME_PACKAGES)
+
+    dev = REPO / "requirements-dev.txt"
+    dev_lines = [line.strip() for line in dev.read_text(encoding="utf-8").splitlines()
+                 if line.strip()]
+    assert "-r requirements.txt" in dev_lines
+    assert "pytest" in dev_lines
diff --git a/tests/test_self_test.py b/tests/test_self_test.py
index cfd34c9..929ab5d 100644
--- a/tests/test_self_test.py
+++ b/tests/test_self_test.py
@@ -31,7 +31,8 @@ import instance_lock
 REPO = Path(__file__).resolve().parent.parent
 APP = REPO / "app.py"
 RUN_TIMEOUT = 600
-CHECK_NAMES = ("imports", "settings", "model", "grammar", "devices", "tk", "tray")
+CHECK_NAMES = ("imports", "settings", "model", "grammar", "devices", "tk", "tray",
+               "autostart")
 BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"
 
 
@@ -42,7 +43,7 @@ def ok_checks(report_text):
 
 
 def assert_report_ok(report_text):
-    """Every check passed: no FAIL line, the RESULT line, all seven checks."""
+    """Every check passed: no FAIL line, the RESULT line, all eight checks."""
     assert [line for line in report_text.splitlines() if line.startswith("FAIL")] == []
     assert ok_checks(report_text) == list(CHECK_NAMES)
     assert "RESULT: ok" in report_text
diff --git a/tests/test_startup_bats.py b/tests/test_startup_bats.py
deleted file mode 100644
index b5db09a..0000000
--- a/tests/test_startup_bats.py
+++ /dev/null
@@ -1,240 +0,0 @@
-"""Real cmd.exe runs of the startup .bat files: no mock of the scripts.
-
-Three things are load-bearing here:
-
-* `py` and `pyw` are replaced by SHIMS first on PATH that only log their
-  arguments. Pre-fix `Start.bat` probes `py -3 --version`, and a .bat invoked
-  from a .bat without `call` never returns to the caller (measured on this PC:
-  the probe line completed, the lines after it did not run). So a pre-fix run
-  cannot pip-install, download the speech model into the before-tree, or start a
-  real listener that would press Alt+C. Post-fix the dry-run block exits BEFORE
-  the launcher probe, so no shim is called at all.
-* `\\.\\` is not used: this PC sets `NoDefaultCurrentDirectoryInExePath=1`, so
-  `cmd /c Some.bat` in the cwd is "not recognized". Every script is run by its
-  absolute path.
-* `stdin=DEVNULL` + a timeout: `pause` returns at once and a hang fails loudly
-  instead of blocking the suite.
-
-The real Startup folder is never touched: `Enable-Startup.bat` reads `%APPDATA%`,
-so each test points it at `tmp_path`.
-"""
-
-import ast
-import os
-import subprocess
-import sys
-from pathlib import Path
-
-REPO = Path(__file__).resolve().parent.parent
-
-RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
-                    "customtkinter"]
-# import name -> distribution name, only where they differ
-IMPORT_TO_PACKAGE = {"PIL": "pillow"}
-PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
-                   "listener.py", "settings.py", "instance_lock.py"]
-LOCAL_MODULES = {"app", "controller", "instance_lock", "listener", "model_locator",
-                 "self_test", "settings", "tray", "window"}
-TIMEOUT_SEC = 60
-
-
-def run_bat(path, extra_env, args=(), timeout=TIMEOUT_SEC):
-    """Run one real .bat in cmd.exe with the given environment additions."""
-    assert path.exists(), f"script is missing: {path.name}"
-    env = os.environ.copy()
-    env.update(extra_env)
-    return subprocess.run([str(path), *args], cwd=str(REPO), env=env,
-                          stdin=subprocess.DEVNULL, capture_output=True,
-                          text=True, timeout=timeout)
-
-
-def copy_start_bat(tmp_path):
-    """A copy of the repo's Start.bat, so `%~dp0start-error.log` lands in tmp_path."""
-    copy = tmp_path / "Start.bat"
-    copy.write_bytes((REPO / "Start.bat").read_bytes())
-    return copy
-
-
-def python_shim_dir(tmp_path):
-    """`py`/`pyw` on PATH that log their arguments and do nothing else."""
-    shims = tmp_path / "shims"
-    shims.mkdir()
-    log = tmp_path / "python-calls.log"
-    for name in ("py", "pyw"):
-        (shims / f"{name}.bat").write_text(
-            f'@echo off\r\n>> "{log}" echo {name} %*\r\nexit /b 0\r\n',
-            encoding="utf-8")
-    return shims, log
-
-
-def with_shims(shims):
-    """The shim folder FIRST: cmd resolves py.exe/pyw.exe from PATH, in order."""
-    return str(shims) + os.pathsep + os.environ.get("PATH", "")
-
-
-def test_enable_startup_writes_hidden_vbs_and_disable_removes_it(tmp_path):
-    appdata = tmp_path / "appdata"
-    startup = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
-    startup.mkdir(parents=True)
-    vbs = startup / "DiscordClipVoice.vbs"
-
-    enabled = run_bat(REPO / "Enable-Startup.bat", {"APPDATA": str(appdata)})
-
-    assert enabled.returncode == 0, enabled.stdout + enabled.stderr
-    assert vbs.exists(), "Enable-Startup.bat must write the login script"
-    text = vbs.read_text(encoding="utf-8")
-    # window style 0 = hidden, False = do not wait for the app (WSH Run)
-    assert ", 0, False" in text
-    assert ", 7," not in text
-    assert "Start.bat" in text
-    assert str(REPO).lower() in text.lower(), "the VBS must use the repo path"
-    run_line = next(line for line in text.splitlines() if ".Run" in line)
-    assert 'Start.bat"" /hidden"' in run_line, run_line
-    assert run_line.index("Start.bat") < run_line.index("/hidden"), run_line
-
-    disabled = run_bat(REPO / "Disable-Startup.bat", {"APPDATA": str(appdata)})
-
-    assert disabled.returncode == 0, disabled.stdout + disabled.stderr
-    assert not vbs.exists()
-    assert not (startup / "DiscordClipVoice.vbs").exists()
-
-
-def test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG(tmp_path):
-    """REGRESSION: Start.bat installs the tray dependencies and starts the tray
-    app without a console (pyw), and the dry run performs none of it."""
-    shims, log = python_shim_dir(tmp_path)
-    result = run_bat(REPO / "Start.bat", {
-        "VCV_DRY_RUN": "1",
-        "PATH": with_shims(shims),
-        "APPDATA": str(tmp_path / "appdata"),
-    })
-    output = result.stdout + result.stderr
-
-    assert result.returncode == 0, output
-    for package in RUNTIME_PACKAGES:
-        assert package in output, f"dry run does not name {package}: {output}"
-    assert "pyw -3 app.py" in output, output
-    assert "discord_clip_voice.py" not in output, output
-    # the dry run is inert: no Python ran, nothing was installed or started
-    assert not log.exists()
-    assert not (REPO / "start-error.log").exists()
-
-
-def test_start_bat_hidden_failure_exits_without_pause_REG(tmp_path):
-    """REGRESSION: start_bat_hidden_failure_exits_without_pause_REG.
-
-    At login the VBS runs `Start.bat /hidden` with window style 0, so a
-    `pause` waits forever in a console nobody reads or closes. A failure in
-    hidden mode must log, print the one dialog command (never shown here) and
-    exit non-zero well within the timeout.
-    """
-    copy = copy_start_bat(tmp_path)
-    result = run_bat(copy, {
-        "VCV_DRY_RUN": "1",
-        "VCV_FORCE_FAIL": "pip",
-        "APPDATA": str(tmp_path / "appdata"),
-    }, args=["/hidden"], timeout=10)
-    output = result.stdout + result.stderr
-
-    assert result.returncode != 0, output
-    assert "powershell" in output.lower(), output
-    assert "MessageBox" in output, output
-    assert "Press any key" not in output, "hidden mode must never wait at pause"
-    log = tmp_path / "start-error.log"
-    assert log.exists(), output
-    assert "the package install failed" in log.read_text(
-        encoding="utf-8", errors="replace")
-    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"
-
-
-def test_start_bat_hidden_dry_run_prints_message_command(tmp_path):
-    copy = copy_start_bat(tmp_path)
-    result = run_bat(copy, {
-        "VCV_DRY_RUN": "1",
-        "APPDATA": str(tmp_path / "appdata"),
-    }, args=["/hidden"])
-    output = result.stdout + result.stderr
-
-    assert result.returncode == 0, output
-    assert "pyw -3 app.py" in output, output
-    assert "MessageBox" in output, output
-    assert "start-error.log" in output, output
-    assert not (tmp_path / "start-error.log").exists(), "the dry run writes no log"
-    assert not (REPO / "start-error.log").exists()
-
-
-def test_start_bat_visible_failure_still_pauses(tmp_path):
-    """Double-click (no /hidden) keeps today's echo + log + pause."""
-    copy = copy_start_bat(tmp_path)
-    result = run_bat(copy, {
-        "VCV_DRY_RUN": "1",
-        "VCV_FORCE_FAIL": "pip",
-        "APPDATA": str(tmp_path / "appdata"),
-    })
-    output = result.stdout + result.stderr
-
-    assert result.returncode != 0, output
-    assert "Press any key" in output, output
-    assert "MessageBox" not in output, output
-    log = tmp_path / "start-error.log"
-    assert log.exists(), output
-    assert "the package install failed" in log.read_text(
-        encoding="utf-8", errors="replace")
-    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"
-
-
-def test_start_console_bat_dry_run_names_console_wrapper(tmp_path):
-    shims, log = python_shim_dir(tmp_path)
-    result = run_bat(REPO / "Start-Console.bat", {
-        "VCV_DRY_RUN": "1",
-        "PATH": with_shims(shims),
-        "APPDATA": str(tmp_path / "appdata"),
-    })
-    output = result.stdout + result.stderr
-
-    assert result.returncode == 0, output
-    assert "discord_clip_voice.py" in output, output
-    assert "pyw" not in output, output
-    assert not log.exists()
-    assert not (REPO / "start-error.log").exists()
-
-
-def test_requirements_txt_covers_every_third_party_import():
-    requirements = REPO / "requirements.txt"
-    assert requirements.exists(), "requirements.txt lists the runtime packages"
-
-    names = []
-    for line in requirements.read_text(encoding="utf-8").splitlines():
-        line = line.split("#")[0].strip()
-        if not line:
-            continue
-        for sep in ("==", ">=", "<=", "~=", ">", "<", "["):
-            line = line.split(sep)[0]
-        names.append(line.strip().lower())
-
-    assert sorted(names) == sorted(RUNTIME_PACKAGES)
-
-    # every non-stdlib, non-local root imported by the product code
-    imported = set()
-    for module in PRODUCT_MODULES:
-        tree = ast.parse((REPO / module).read_text(encoding="utf-8"), filename=module)
-        for node in ast.walk(tree):
-            if isinstance(node, ast.Import):
-                roots = [alias.name.split(".")[0] for alias in node.names]
-            elif (isinstance(node, ast.ImportFrom) and node.level == 0
-                  and node.module):
-                roots = [node.module.split(".")[0]]
-            else:
-                continue
-            for root in roots:
-                if root in sys.stdlib_module_names or root in LOCAL_MODULES:
-                    continue
-                imported.add(IMPORT_TO_PACKAGE.get(root, root.lower()))
-
-    assert imported == set(RUNTIME_PACKAGES)
-
-    dev = REPO / "requirements-dev.txt"
-    dev_lines = [line.strip() for line in dev.read_text(encoding="utf-8").splitlines()
-                 if line.strip()]
-    assert "-r requirements.txt" in dev_lines
-    assert "pytest" in dev_lines
diff --git a/tests/test_tray.py b/tests/test_tray.py
index cc64f3a..2a622a5 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -1,4 +1,4 @@
-"""The tray icon: state images, a 4-entry menu and a checked Listening item.
+"""The tray icon: state images, a five-entry menu and the two checked toggles.
 
 Real pystray objects (no mocks) and real Pillow images, but `run()` /
 `run_detached()` is NEVER called: the tests must not put an icon into the user's
@@ -44,16 +44,20 @@ def test_images_are_64_square_and_differ_per_state():
     assert centres["error"][0] > centres["error"][1]              # red dominates
 
 
-def test_menu_has_status_listening_open_and_exit(tray, controller):
-    """Exactly four entries: status, the toggle, the window and Exit."""
+def test_menu_has_status_listening_autostart_open_and_exit(tray, controller):
+    """Exactly five entries: status, the two toggles, the window and Exit."""
     items = list(tray.icon.menu)
 
-    assert [item.text for item in items] == ["paused", "Listening", "Open window",
+    assert [item.text for item in items] == ["paused", "Listening",
+                                             "Start with Windows", "Open window",
                                              "Exit"]
-    assert [item.enabled for item in items] == [False, True, True, True]
+    # "Start with Windows" is disabled here because this process is not the
+    # frozen .exe (autostart.py: a Run key must never point at python.exe).
+    assert [item.enabled for item in items] == [False, True, False, True, True]
+    assert items[2].checked is False
     # A left click on the icon runs the default item: "Open window" (pystray's
     # Menu.__call__ picks the item whose `default` is true).
-    assert [item.default for item in items] == [False, False, True, False]
+    assert [item.default for item in items] == [False, False, False, True, False]
 
 
 def test_open_window_calls_the_injected_callback(controller):
diff --git a/tests/test_window.py b/tests/test_window.py
index 1c1bfe1..d3fa50c 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -23,6 +23,7 @@ as a load error. Measure facts this file pins down:
 
 import json
 import re
+import sys
 import threading
 import time
 import tkinter
@@ -483,3 +484,83 @@ def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, wi
     assert window._closed is True
     with pytest.raises(tkinter.TclError):     # the Tk app itself is gone
         window.root.winfo_exists()
+
+
+# ---- the App section: Start with Windows ----------------------------------
+
+def test_the_autostart_switch_follows_the_registry_both_ways(
+        autostart_test_key, tmp_path, model, windows, monkeypatch):
+    """v1-03: the switch writes the Run key on a worker and shows the REAL state.
+
+    A click flips the switch before the write answers, so the paint must compare
+    with the widget; a change made OUTSIDE the app (the Run key itself) must be
+    picked up by the next drain, after the controller notified (L19).
+    """
+    autostart = app_helpers.tray_module("autostart")
+    monkeypatch.setattr(autostart, "frozen", lambda: True)
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = make_controller(tmp_path, model, path,
+                                 app_helpers.never_ending_audio)
+    controller.autostart_key_path = autostart_test_key
+    controller.autostart_value_name = autostart.RUN_VALUE
+    controller.refresh_autostart()
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        window.drain()
+        assert window.autostart_switch.cget("state") == "normal"
+        assert window.autostart_switch.get() == 0
+        assert window.autostart_reason_label.cget("text") == ""
+
+        started = time.perf_counter()
+        window.autostart_switch.toggle()          # what a real click runs
+        assert time.perf_counter() - started < 0.2, "the write blocked Tk"
+
+        def on():
+            window.drain()
+            return window.autostart_switch.get() == 1
+
+        # Wait for the WRITE (the switch already flipped on the click), then for
+        # the paint: the registry is the truth, the widget only follows it.
+        assert app_helpers.wait_until(lambda: controller.autostart_enabled,
+                                      timeout=5), "the Run value was not written"
+        assert app_helpers.wait_until(on, timeout=5), "the switch never turned on"
+        assert autostart.is_enabled(exe_path=sys.executable,
+                                    key_path=autostart_test_key) is True
+
+        # The tray's own item reads the same state (the drawn menu is rebuilt on
+        # the next tray click only: tray.py's docstring, v1-03 N2).
+        tray = app_helpers.make_tray(controller)
+        try:
+            item = next(item for item in tray.icon.menu
+                        if item.text == "Start with Windows")
+            assert item.enabled is True
+            assert item.checked is True
+        finally:
+            tray.stop()
+
+        # The other side: the registry changes outside the app (a reinstall, or
+        # the tray's own item); the app start / next change reads it back.
+        autostart.disable(key_path=autostart_test_key)
+        controller.refresh_autostart()
+
+        def off():
+            window.drain()
+            return window.autostart_switch.get() == 0
+
+        assert app_helpers.wait_until(off, timeout=5), "the switch never followed"
+        assert controller.snapshot()["autostart_message"] is None
+    finally:
+        controller.exit()
+
+
+def test_the_autostart_switch_is_disabled_from_source(controller, windows):
+    """From source there is no .exe to start: disabled, and the reason says so."""
+    window = windows(controller)
+    window.show_commands_tab()
+    window.drain()
+
+    assert controller.autostart_available is False
+    assert window.autostart_switch.cget("state") == "disabled"
+    assert window.autostart_switch.get() == 0
+    assert window.autostart_reason_label.cget("text") == "available in VoiceCommands.exe"
diff --git a/tray.py b/tray.py
index 9f70c6f..963b301 100644
--- a/tray.py
+++ b/tray.py
@@ -20,12 +20,18 @@ Measured in the installed pystray 0.19.5
     inside the setter on a visible icon (measured), so the title is capped.
   * The menu handle is rebuilt on the calling thread (_win32.py:99-112) while the
     loop thread uses it in TrackPopupMenuEx, so this file never calls
-    `menu`/`update_menu`. It is not needed: every click is wrapped by `_handler`,
-    which re-runs `update_menu()` on the loop thread in a `finally`
-    (_win32.py:283, _base.py:314-332), re-evaluating `checked` for free.
+    `menu`/`update_menu` (v1-03 N2: no proof was found that it cannot destroy an
+    HMENU the popup is using, so the rule stays). It is not needed for a click:
+    every click is wrapped by `_handler`, which re-runs `update_menu()` on the
+    loop thread in a `finally` (_win32.py:283, _base.py:314-332), re-evaluating
+    `checked`/`enabled` for free. Consequence, by design: a state changed from
+    the WINDOW ("Listening", "Start with Windows") shows in the tray menu at the
+    next tray click, not immediately.
   * `MenuItem("Open window", ..., default=True)` is what a LEFT click on the icon
     runs: the left-button branch calls `self()` (_win32.py:203-204), and
     `Menu.__call__` runs the item whose `default` is true (_base.py:630-637).
+  * `checked` / `enabled` are re-evaluated on every property read
+    (`_base`._wrap), so the items hold callables that ask the controller.
 
 Callbacks injected here (`on_open`, `on_exit`) run on pystray's own thread, so
 v0-05 hands them window/controller REQUESTS that only put something into a queue
@@ -117,6 +123,9 @@ class TrayIcon:
                              enabled=False),
             pystray.MenuItem("Listening", self._toggle,
                              checked=lambda item: self.controller.listening),
+            pystray.MenuItem("Start with Windows", self._autostart,
+                             checked=lambda item: self.controller.autostart_enabled,
+                             enabled=lambda item: self.controller.autostart_available),
             pystray.MenuItem("Open window", self._open, default=True),
             pystray.MenuItem("Exit", self._exit))
 
@@ -132,6 +141,10 @@ class TrayIcon:
     def _toggle(self, icon, item):
         self.controller.toggle()
 
+    def _autostart(self, icon, item):
+        """Write the Run key here, on pystray's thread: 0.02-0.3 ms (measured)."""
+        self.controller.set_autostart(not self.controller.autostart_enabled)
+
     def _open(self, icon, item):
         """A left click (the default item) or the menu line: ask for the window."""
         if self._on_open is not None:
diff --git a/window.py b/window.py
index b31be25..7babc89 100644
--- a/window.py
+++ b/window.py
@@ -82,6 +82,7 @@ MIN_SIZE = (400, 440)
 DRAIN_MS = 100           # the drain timer: idle drain does no work at all
 HISTORY_ROWS = 20        # newest first, out of the controller's 50
 TOGGLE_THREAD = "vcv-toggle"
+AUTOSTART_THREAD = "vcv-autostart"   # the Run-key write, never on Tk (L31)
 APPLY_THREAD = "vcv-apply"
 DEVICES_THREAD = "vcv-devices"
 MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
@@ -119,6 +120,10 @@ MIC_LEGACY = "device {index} (legacy index)"
 MIC_REFRESHED = "microphones refreshed"
 MIC_UNREADABLE = "could not read the microphones: {}"
 
+# The App section (v1-03): the real HKCU Run key, so it needs a frozen build.
+AUTOSTART_TITLE = "Start with Windows"
+AUTOSTART_UNAVAILABLE = "available in VoiceCommands.exe"
+
 
 class StatusWindow:
     """The one window of the app, for one AppController."""
@@ -438,6 +443,23 @@ class StatusWindow:
                                              text_color=MUTED)
         self.mic_notice_label.grid(row=2, column=1, columnspan=2, sticky="ew")
 
+        # The App section (v1-03): "Start with Windows" is the HKCU Run key, not
+        # a Startup-folder script. From source the switch is DISABLED (a Run key
+        # must never point at python.exe + app.py); the reason label says why.
+        application = ctk.CTkFrame(scroller, fg_color="transparent")
+        application.grid(row=7, column=0, sticky="ew", pady=(10, 2))
+        application.grid_columnconfigure(1, weight=1)
+        ctk.CTkLabel(application, text="App", anchor="w",
+                     font=ctk.CTkFont(size=12, weight="bold")).grid(
+            row=0, column=0, columnspan=2, sticky="ew")
+        self.autostart_switch = ctk.CTkSwitch(application, text=AUTOSTART_TITLE,
+                                              command=self._on_autostart_switch)
+        self.autostart_switch.grid(row=1, column=0, sticky="w")
+        self.autostart_reason_label = ctk.CTkLabel(
+            application, text="", anchor="w", justify="left", wraplength=200,
+            text_color=MUTED)
+        self.autostart_reason_label.grid(row=1, column=1, sticky="ew", padx=(8, 0))
+
         # Live validation: every write to a field (typed, insert()ed, set() on
         # the slider) runs _on_form_change (CTkEntry traces its variable,
         # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
@@ -783,9 +805,32 @@ class StatusWindow:
         self._render_status(snapshot)
         self._render_commands(snapshot["commands"])
         self._render_history(snapshot["history"])
+        self._render_autostart(snapshot)
         self._render_notice(snapshot)
         self._paint_editor()
 
+    def _render_autostart(self, snapshot):
+        """The App section's switch follows the REAL Run-key state (L19).
+
+        Compared with the WIDGET (like the Listening switch): a click flips it
+        before the worker answers, so a failed or refused write must revert it.
+        """
+        self._assert_main_thread()
+        available = snapshot["autostart_available"]
+        reason = snapshot["autostart_reason"] if available else AUTOSTART_UNAVAILABLE
+        if self._rendered.get("autostart_reason") != reason:
+            self._rendered["autostart_reason"] = reason
+            self.autostart_reason_label.configure(text=reason)
+        wanted = 1 if snapshot["autostart_enabled"] else 0
+        if self.autostart_switch.get() != wanted:
+            if wanted:
+                self.autostart_switch.select()
+            else:
+                self.autostart_switch.deselect()
+        state = "normal" if available else "disabled"
+        if self.autostart_switch.cget("state") != state:
+            self.autostart_switch.configure(state=state)
+
     def _render_microphone(self, state):
         """(Re)build the picker's list only when the saved mic or the list changed.
 
@@ -945,6 +990,10 @@ class StatusWindow:
 
     def _render_notice(self, snapshot):
         lines = list(snapshot["errors"]) + list(snapshot["warnings"])
+        # The migration's one line (v1-03 N3): a controller field, not a warning,
+        # because a listener start clears `warnings`.
+        if snapshot["autostart_message"]:
+            lines.append(snapshot["autostart_message"])
         if snapshot["state"] == STATE_ERROR and snapshot["message"]:
             lines.append(snapshot["message"])
         text = "\n".join(lines)
@@ -1002,6 +1051,20 @@ class StatusWindow:
         finally:
             self.request(REQUEST_REFRESH)     # paint the outcome, even after an error
 
+    def _on_autostart_switch(self):
+        """A click: the registry write runs on a worker, never on the Tk thread."""
+        self._assert_main_thread()
+        wanted = bool(self.autostart_switch.get())
+        threading.Thread(target=self._write_autostart, args=(wanted,),
+                         name=AUTOSTART_THREAD, daemon=True).start()
+
+    def _write_autostart(self, wanted):
+        """On AUTOSTART_THREAD: no Tk; the result is painted by drain()."""
+        try:
+            self.controller.set_autostart(wanted)
+        finally:
+            self.request(REQUEST_REFRESH)     # paint the REAL state, even on failure
+
     def _on_close(self):
         self.hide()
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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