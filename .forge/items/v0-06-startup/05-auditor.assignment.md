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

ITEM: v0-06 startup — Start.bat installs every runtime dependency and launches the tray app with no console (`pyw -3 app.py`); Enable-Startup writes a hidden-window VBS; a console fallback stays available
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.6 + Decisions 2026-12-04 "Architecture" ("Startup via pythonw app.py", user "approved") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`Start.bat` pip-installs only `vosk sounddevice keyboard` and runs the CONSOLE wrapper `discord_clip_voice.py`, then
`pause`. `app.py` (tray + window) needs `pystray pillow customtkinter` too, and the user wants no console window.
`Enable-Startup.bat` writes a VBS that runs Start.bat with window style 7 (minimized console).
`requirements-dev.txt` lacks `customtkinter` (window.py imports it).

SCOPE:
1. `Start.bat`: keep the Python-find, winget fallback and model download exactly as they are. The pip line installs
   `vosk sounddevice keyboard pystray pillow customtkinter`. Then it launches the tray app WITHOUT a console:
   `start "" pyw -3 app.py` (cite the Python docs for the `pyw` launcher), and exits without `pause`. If the pip install
   fails, it shows the error and pauses (so the user can read it) and does NOT launch.
   If the tray app is already running, `app.py`'s single-instance lock already makes the second start exit 0.
2. New `Start-Console.bat`: the old behaviour for debugging — same checks, runs `py -3 discord_clip_voice.py`,
   then `pause`.
3. `Enable-Startup.bat`: the VBS it writes runs `Start.bat` with window style 0 (hidden), `False` (no wait). Keep the
   file name `DiscordClipVoice.vbs` and the Startup folder path (the user already has that file).
   `Disable-Startup.bat` unchanged in behaviour.
4. `requirements.txt` (runtime: vosk sounddevice keyboard pystray pillow customtkinter) and `requirements-dev.txt`
   (`-r requirements.txt` + pytest). Start.bat may install from `requirements.txt` instead of the inline list.
5. A dry-run switch for tests ONLY: when the environment variable `VCV_DRY_RUN=1` is set, Start.bat / Start-Console.bat
   print the pip command and the launch command instead of running them (no pip, no app start, no pause).

TESTS (real `cmd.exe` runs of the real .bat files; NEVER the real Startup folder, NEVER a real app start):
- Enable-Startup.bat run with `APPDATA` pointing to a `tmp_path` folder (the bat reads `%APPDATA%`): the VBS appears
  at `<tmp>\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`, its text runs `Start.bat` with style
  0 and the absolute repo path; Disable-Startup.bat removes it. Feed `pause` an empty stdin so the test never hangs.
- Start.bat with `VCV_DRY_RUN=1`: output names all 6 packages (or requirements.txt holding them) and `pyw -3 app.py`;
  no `pause` wait; exit code 0. Start-Console.bat dry run names `discord_clip_voice.py`.
- requirements.txt lists exactly the 6 runtime packages; every third-party module imported by app.py, tray.py,
  window.py, controller.py, listener.py, settings.py, instance_lock.py is covered (parse imports with `ast`).
- REGRESSION: the Start.bat dry-run test (it names pystray/customtkinter and pyw app.py; the pre-fix Start.bat does
  neither).

OUT OF SCOPE: the real Startup folder (the Architect rewrites the user's VBS after accept, with the user's OK);
stopping the user's running console listener (PID 51088); any Python product code change; recognition changes;
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed) and
never run Start.bat without `VCV_DRY_RUN=1`.

RULES: real cmd.exe, no mocks of the .bat files; cite docs for `start`, `pyw`, VBS `WScript.Shell.Run` window styles;
never open the real mic, send real keys, or start the tray app with listening ON.

## Builder diff (96a22e019e13d893eb2c070ac7297d25017389a8..bb2e61d62f404cff5df058e674fab63f91ae9c4d)

```
diff --git a/.gitignore b/.gitignore
index 8770061..2635429 100644
--- a/.gitignore
+++ b/.gitignore
@@ -4,3 +4,4 @@
 vosk-model-small-en-us-0.15/
 __pycache__/
 .pytest_cache/
+start-error.log
diff --git a/Enable-Startup.bat b/Enable-Startup.bat
index f9f486d..adb0e05 100644
--- a/Enable-Startup.bat
+++ b/Enable-Startup.bat
@@ -1,5 +1,5 @@
 @echo off
 set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
-> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat""", 7, False
-echo Done. Discord Clip Voice will now start minimized with Windows.
+> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat""", 0, False
+echo Done. Discord Clip Voice will now start hidden with Windows (tray icon, no console).
 pause
diff --git a/Start-Console.bat b/Start-Console.bat
new file mode 100644
index 0000000..e6ea571
--- /dev/null
+++ b/Start-Console.bat
@@ -0,0 +1,40 @@
+@echo off
+title Discord Clip Voice (console)
+cd /d "%~dp0"
+
+rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
+if "%VCV_DRY_RUN%"=="1" (
+  echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
+  echo py -3 discord_clip_voice.py
+  exit /b 0
+)
+
+rem --- find Python, install it if missing ---
+set "PY="
+py -3 --version >nul 2>&1 && set "PY=py -3"
+if not defined PY (
+  echo Installing Python...
+  winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
+  set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe -3"
+)
+
+rem --- download the English speech model once ---
+if not exist "vosk-model-small-en-us-0.15" (
+  echo Downloading speech model...
+  curl.exe -L -o model.zip https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
+  tar -xf model.zip
+  del model.zip
+)
+
+rem --- install packages (fast after the first time) ---
+%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
+if errorlevel 1 (
+  echo The package install failed. Fix the error above, then run Start-Console.bat again.
+  >> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
+  pause
+  exit /b 1
+)
+
+rem --- console listener: prints its events, useful when debugging ---
+%PY% discord_clip_voice.py
+pause
diff --git a/Start.bat b/Start.bat
index 7a81150..478476a 100644
--- a/Start.bat
+++ b/Start.bat
@@ -2,6 +2,13 @@
 title Discord Clip Voice
 cd /d "%~dp0"
 
+rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
+if "%VCV_DRY_RUN%"=="1" (
+  echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
+  echo start "" pyw -3 app.py
+  exit /b 0
+)
+
 rem --- find Python, install it if missing ---
 set "PY="
 py -3 --version >nul 2>&1 && set "PY=py -3"
@@ -11,6 +18,10 @@ if not defined PY (
   set "PY=%LOCALAPPDATA%\Programs\Python\Launcher\py.exe -3"
 )
 
+rem --- the windowless launcher (pyw.exe) sits next to the launcher py.exe ---
+set "PYW=pyw"
+if not "%PY%"=="py -3" set "PYW=%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe"
+
 rem --- download the English speech model once ---
 if not exist "vosk-model-small-en-us-0.15" (
   echo Downloading speech model...
@@ -20,7 +31,19 @@ if not exist "vosk-model-small-en-us-0.15" (
 )
 
 rem --- install packages (fast after the first time) ---
-%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard
+%PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
+if errorlevel 1 (
+  echo The package install failed. Fix the error above, then run Start.bat again.
+  >> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
+  pause
+  exit /b 1
+)
 
-%PY% discord_clip_voice.py
-pause
+rem --- start the tray app with no console window ---
+start "" "%PYW%" -3 app.py
+if errorlevel 1 (
+  echo The tray app did not start. See start-error.log.
+  >> "%~dp0start-error.log" echo [%DATE% %TIME%] could not start %PYW%
+  pause
+  exit /b 1
+)
diff --git a/requirements-dev.txt b/requirements-dev.txt
index b91ee04..26b77f6 100644
--- a/requirements-dev.txt
+++ b/requirements-dev.txt
@@ -1,3 +1,2 @@
+-r requirements.txt
 pytest
-pystray
-pillow
diff --git a/requirements.txt b/requirements.txt
new file mode 100644
index 0000000..b225d6b
--- /dev/null
+++ b/requirements.txt
@@ -0,0 +1,6 @@
+vosk
+sounddevice
+keyboard
+pystray
+pillow
+customtkinter
diff --git a/tests/test_startup_bats.py b/tests/test_startup_bats.py
new file mode 100644
index 0000000..4aaa6e2
--- /dev/null
+++ b/tests/test_startup_bats.py
@@ -0,0 +1,167 @@
+"""Real cmd.exe runs of the startup .bat files: no mock of the scripts.
+
+Three things are load-bearing here:
+
+* `py` and `pyw` are replaced by SHIMS first on PATH that only log their
+  arguments. Pre-fix `Start.bat` probes `py -3 --version`, and a .bat invoked
+  from a .bat without `call` never returns to the caller (measured on this PC:
+  the probe line completed, the lines after it did not run). So a pre-fix run
+  cannot pip-install, download the speech model into the before-tree, or start a
+  real listener that would press Alt+C. Post-fix the dry-run block exits BEFORE
+  the launcher probe, so no shim is called at all.
+* `\\.\\` is not used: this PC sets `NoDefaultCurrentDirectoryInExePath=1`, so
+  `cmd /c Some.bat` in the cwd is "not recognized". Every script is run by its
+  absolute path.
+* `stdin=DEVNULL` + a timeout: `pause` returns at once and a hang fails loudly
+  instead of blocking the suite.
+
+The real Startup folder is never touched: `Enable-Startup.bat` reads `%APPDATA%`,
+so each test points it at `tmp_path`.
+"""
+
+import ast
+import os
+import subprocess
+import sys
+from pathlib import Path
+
+REPO = Path(__file__).resolve().parent.parent
+
+RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
+                    "customtkinter"]
+# import name -> distribution name, only where they differ
+IMPORT_TO_PACKAGE = {"PIL": "pillow"}
+PRODUCT_MODULES = ["app.py", "tray.py", "window.py", "controller.py",
+                   "listener.py", "settings.py", "instance_lock.py"]
+LOCAL_MODULES = {"app", "controller", "instance_lock", "listener", "model_locator",
+                 "settings", "tray", "window"}
+TIMEOUT_SEC = 60
+
+
+def run_bat(path, extra_env):
+    """Run one real .bat in cmd.exe with the given environment additions."""
+    assert path.exists(), f"script is missing: {path.name}"
+    env = os.environ.copy()
+    env.update(extra_env)
+    return subprocess.run([str(path)], cwd=str(REPO), env=env,
+                          stdin=subprocess.DEVNULL, capture_output=True,
+                          text=True, timeout=TIMEOUT_SEC)
+
+
+def python_shim_dir(tmp_path):
+    """`py`/`pyw` on PATH that log their arguments and do nothing else."""
+    shims = tmp_path / "shims"
+    shims.mkdir()
+    log = tmp_path / "python-calls.log"
+    for name in ("py", "pyw"):
+        (shims / f"{name}.bat").write_text(
+            f'@echo off\r\n>> "{log}" echo {name} %*\r\nexit /b 0\r\n',
+            encoding="utf-8")
+    return shims, log
+
+
+def with_shims(shims):
+    """The shim folder FIRST: cmd resolves py.exe/pyw.exe from PATH, in order."""
+    return str(shims) + os.pathsep + os.environ.get("PATH", "")
+
+
+def test_enable_startup_writes_hidden_vbs_and_disable_removes_it(tmp_path):
+    appdata = tmp_path / "appdata"
+    startup = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
+    startup.mkdir(parents=True)
+    vbs = startup / "DiscordClipVoice.vbs"
+
+    enabled = run_bat(REPO / "Enable-Startup.bat", {"APPDATA": str(appdata)})
+
+    assert enabled.returncode == 0, enabled.stdout + enabled.stderr
+    assert vbs.exists(), "Enable-Startup.bat must write the login script"
+    text = vbs.read_text(encoding="utf-8")
+    # window style 0 = hidden, False = do not wait for the app (WSH Run)
+    assert ", 0, False" in text
+    assert ", 7," not in text
+    assert "Start.bat" in text
+    assert str(REPO).lower() in text.lower(), "the VBS must use the repo path"
+
+    disabled = run_bat(REPO / "Disable-Startup.bat", {"APPDATA": str(appdata)})
+
+    assert disabled.returncode == 0, disabled.stdout + disabled.stderr
+    assert not vbs.exists()
+    assert not (startup / "DiscordClipVoice.vbs").exists()
+
+
+def test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG(tmp_path):
+    """REGRESSION: Start.bat installs the tray dependencies and starts the tray
+    app without a console (pyw), and the dry run performs none of it."""
+    shims, log = python_shim_dir(tmp_path)
+    result = run_bat(REPO / "Start.bat", {
+        "VCV_DRY_RUN": "1",
+        "PATH": with_shims(shims),
+        "APPDATA": str(tmp_path / "appdata"),
+    })
+    output = result.stdout + result.stderr
+
+    assert result.returncode == 0, output
+    for package in RUNTIME_PACKAGES:
+        assert package in output, f"dry run does not name {package}: {output}"
+    assert "pyw -3 app.py" in output, output
+    assert "discord_clip_voice.py" not in output, output
+    # the dry run is inert: no Python ran, nothing was installed or started
+    assert not log.exists()
+    assert not (REPO / "start-error.log").exists()
+
+
+def test_start_console_bat_dry_run_names_console_wrapper(tmp_path):
+    shims, log = python_shim_dir(tmp_path)
+    result = run_bat(REPO / "Start-Console.bat", {
+        "VCV_DRY_RUN": "1",
+        "PATH": with_shims(shims),
+        "APPDATA": str(tmp_path / "appdata"),
+    })
+    output = result.stdout + result.stderr
+
+    assert result.returncode == 0, output
+    assert "discord_clip_voice.py" in output, output
+    assert "pyw" not in output, output
+    assert not log.exists()
+    assert not (REPO / "start-error.log").exists()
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
```

## Gate 1 decision (Architect)

APPROVE — dry-run block directly after `cd /d "%~dp0"` is allowed; apply the notes below.

Notes for the builder:
1. **Placement answer:** put the `VCV_DRY_RUN` block immediately after `Start.bat:3` and keep lines 5-21 byte-identical. This placement is the same in `Start-Console.bat`. The dry run then does not run the Python find. This is acceptable because the switch is for tests only (scope 5).
2. **winget fallback and `pyw`:** the fallback sets `PY` to the full `py.exe` path, so a bare `pyw` can be missing from PATH in that session. After line 21, set `PYW=pyw`. If `PY` is not `py -3`, set `PYW` to `%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe`. Launch with `start "" "%PYW%" -3 app.py` (keep the quotes). The dry-run output must still contain the text `pyw -3 app.py`.
3. **Hidden window and `pause`:** with VBS style 0, a pip failure at login makes `pause` wait in a window that nobody can see. Keep the pause for runs started by a double-click. Add the error text to `start-error.log` in the repo folder. Report this limit under DOCS FOR ARCHITECT.
4. **`echo` of special characters:** escape `&`, `|`, `>` and `<` with `^` in the dry-run echo lines. Show in the result that the dry-run output prints the exact commands.
5. **`requirements-dev.txt`:** `-r requirements.txt` resolves relative to the file's own folder. Confirm this with a pip docs URL. Do not run pip.
6. **REG test shims:** put the `py.bat` and `pyw.bat` shim folder FIRST on PATH. Use the absolute `.bat` path and `stdin=DEVNULL`. Add a timeout to `subprocess.run` (for example 60 s). Show the fail-before run: an empty dry-run output, no pip, no download, no listener.
7. **Do not change:** `Disable-Startup.bat`, the VBS file name and path, the lock name, the model folder, and the recognition code. Do not touch `CLAUDE.md` or `.forge/**`.
8. **Architect, after accept:** get the user's OK, then stop the old console listener (PID 51088). Only then rewrite the real Startup VBS and start the tray app. This prevents double Alt+C clips.

Recommendation: start the build with these notes, and stop the old listener before the first real start of the tray app.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L17 Win32 single instance: a second `CreateMutexW` returns a valid handle with GetLastError 183; with
  `bInitialOwner=False`, `ReleaseMutex` fails (288), so `CloseHandle` is the release. (v0-04)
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
- L26 `pystray.MenuItem(default=True)` is what a left click on the tray icon runs (`_base.py:630-637`). (v0-05)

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