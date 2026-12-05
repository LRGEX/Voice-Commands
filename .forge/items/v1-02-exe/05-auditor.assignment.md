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

ITEM: v1-02 exe — a PyInstaller one-folder build of the tray app (`VoiceCommands.exe`, no console) with the Vosk model beside it, a build script, and a `--self-test` that proves the frozen app loads every part without opening the mic or showing a window
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.2 + Design intake I8 ("also do the exe you have approval"), I9 ("everything moves to the exe"), I10 (model bundled, per-user app layout, "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only through Python (`Start.bat` → `pyw -3 app.py`) and needs Python + 6 pip packages on the PC. The user
approved an .exe build (roadmap v1.2, one-folder).

FACTS (measured by the Architect, 2026-12-05):
- PyInstaller 6.22.3 is installed --user: run it as `py -3 -m PyInstaller` (its Scripts folder is not on PATH).
- vosk ships native DLLs in its package folder: `libvosk.dll`, `libgcc_s_seh-1.dll`, `libstdc++-6.dll`,
  `libwinpthread-1.dll` (`%APPDATA%\Python\Python312\site-packages\vosk\`), loaded through `vosk_cffi.py`.
- sounddevice loads PortAudio from `site-packages\_sounddevice_data\`.
- customtkinter needs its theme/asset data files at runtime.
- The model folder `vosk-model-small-en-us-0.15/` is 68 MB, gitignored, and protected (never modified).
- `MODEL_PATH = "vosk-model-small-en-us-0.15"` is RELATIVE to the current working directory (listener.py, settings.py);
  Start.bat `cd`s to the repo, but an .exe started from a shortcut or autostart may have another cwd.

SCOPE:
1. Model path base: a relative `model_path` resolves against the APP folder — the folder of the .exe when frozen
   (`sys.frozen` / `sys.executable`), else the folder of the source files — never the cwd. One small public helper
   (e.g. `listener.app_dir()` / `resolve_model_path(path)`); absolute paths are used as they are. Behaviour from
   source with Start.bat stays identical.
2. `app.py --self-test [--settings <path>]`: imports every module, loads settings (from the given path, else the
   default; never writes the real APPDATA file when a path is given), loads the Vosk model through the resolver,
   builds a KaldiRecognizer with the command grammar, lists input devices with `sounddevice.query_devices()` (opens NO
   stream), creates and destroys a WITHDRAWN CustomTkinter root (nothing appears on screen), imports pystray and builds
   an icon image (no `run()`), then exits 0 and writes a short report (each check OK/FAIL + error) to stdout AND to a
   file given by `--report <path>` (a windowed .exe has no console). It runs BEFORE the single-instance lock, so it
   works while the user's tray app holds the lock. Any failure → exit 1.
3. Build: `build_exe.py` (or a `.spec` file + a tiny `build_exe.bat`) that runs PyInstaller one-folder, windowed (no
   console), name `VoiceCommands`, collecting the vosk DLLs, `_sounddevice_data`, customtkinter data, and copying the
   model folder next to the .exe in `dist/VoiceCommands/` (copy, never move or modify the source model). Cite the
   PyInstaller docs for every option used (`--onedir`, `--windowed`/`--noconsole`, `--collect-all` / `--add-binary` /
   `--add-data`, `--name`).
4. `.gitignore`: `build/`, `dist/`, `*.spec` only if the spec is generated (a hand-written spec is committed).
5. README section in `BUILD.md` (new file): how to build, where the output is, size, how to run the self-test.

TESTS (fast suite stays fast):
- model path resolver: relative path from source → repo folder; frozen (monkeypatch `sys.frozen` + a fake
  `sys.executable` path in tmp_path) → that folder; absolute path unchanged; cwd elsewhere (monkeypatch.chdir to
  tmp_path) still finds the repo model from source;
- `py -3 app.py --self-test --settings <tmp> --report <tmp>` from source → exit 0, every check OK, no window shown,
  no real APPDATA write, works while another process holds the lock (take the lock in the test with a unique name or
  rely on the user's running app — do not assume either: test both orders with a test-unique lock name if the lock
  name is injectable, else state why);
- a slow BUILD test, marked `@pytest.mark.slow` and skipped by default (`-m "not slow"` default via pytest.ini, or an
  env switch `VCV_BUILD_TEST=1`): runs the build into a tmp dist folder, then runs the built
  `VoiceCommands.exe --self-test --settings <tmp> --report <tmp>` → exit 0, all checks OK. The builder RUNS this slow
  test once and pastes its output + build size + time into the result;
- REGRESSION: the "cwd elsewhere still finds the model" test (pre-fix resolves against the cwd).

OUT OF SCOPE: switching the autostart VBS or Start.bat to the .exe (the user decides later), an installer, code
signing, one-file mode, icons beyond the generated tray image, recognition changes, `vosk-model-small-en-us-0.15/`
(protected: copy only).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (PyInstaller is
installed).

RULES (L27–L30): never show a window or dialog on the user's desktop (the self-test root stays withdrawn; never start
the built .exe without `--self-test`); never open the real mic or send real keys; never touch the real APPDATA
settings; the user's tray app runs and holds the lock — never start app.py or the .exe in normal mode; delete every
tmp build folder the tests create; the repo's `dist/` and `build/` may exist only if gitignored.

## Builder diff (cd2df08d269059a26c2d64a949dc37d0d8a28164..f34b7730ad0cba885cd7a2becf98f48898594a75)

```
diff --git a/.gitignore b/.gitignore
index 2635429..fcb4e1a 100644
--- a/.gitignore
+++ b/.gitignore
@@ -5,3 +5,7 @@ vosk-model-small-en-us-0.15/
 __pycache__/
 .pytest_cache/
 start-error.log
+
+# build_exe.py output (PyInstaller)
+build/
+dist/
diff --git a/BUILD.md b/BUILD.md
new file mode 100644
index 0000000..e41294b
--- /dev/null
+++ b/BUILD.md
@@ -0,0 +1,101 @@
+# Building the frozen app (`VoiceCommands.exe`)
+
+`build_exe.py` runs PyInstaller and produces a **one-folder, windowed** build: the
+app runs with no Python installed and no console window, and the Vosk model is
+copied beside the executable.
+
+## What you need
+
+- Python 3.12 (the same one the app runs on) with the runtime packages from
+  `requirements.txt` installed.
+- PyInstaller 6.22.3: `py -3 -m pip install "pyinstaller==6.22.3"`.
+  Its `Scripts\` folder is not on `PATH` here, which is why the build calls
+  `py -3 -m PyInstaller`.
+- The model folder `vosk-model-small-en-us-0.15\` in the repo (Start.bat
+  downloads it on a fresh checkout).
+
+## Build
+
+From the repo root:
+
+```
+py -3 build_exe.py
+```
+
+The script prints the exe path, the folder size and the self-test command. It
+also takes `--dist`, `--work`, `--spec` (where the output, the build's working
+files and the generated `.spec` go) and `--model` (another model folder).
+
+## Output
+
+```
+dist\VoiceCommands\VoiceCommands.exe          the app (no console window)
+dist\VoiceCommands\_internal\                 PyInstaller 6 puts the program's files here
+dist\VoiceCommands\vosk-model-small-en-us-0.15\   a COPY of the model
+build\                                        PyInstaller's working files
+```
+
+`build\` and `dist\` are gitignored. The build copies the source model folder and
+never changes it.
+
+**Measured on this PC** (Windows 11, Python 3.12.10, PyInstaller 6.22.3):
+**177 MB total**, **30 s** for the whole build (the cache is cleared first;
+the first, cold build took 2 m 18 s) plus the frozen self-test run below.
+Without the trimmed module list below the folder is 267 MB.
+
+## Does it work? The self-test
+
+A windowed .exe has no console, so the report file is the evidence:
+
+```
+dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.txt"
+```
+
+Exit code 0 means every check passed. The report lists one line per check:
+
+```
+OK imports -- 7 modules
+OK settings -- C:\Users\...\settings.json (1 command(s))
+OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
+OK grammar -- 1 phrase(s) + [unk]
+OK devices -- 39 device(s)
+OK tk -- withdrawn root created and destroyed
+OK tray -- pystray 64x64 icon image
+RESULT: ok
+```
+
+The same checks run from source: `py -3 app.py --self-test --report FILE`
+(add `--settings FILE` to check another settings file). The self-test opens no
+microphone stream, presses no key, shows nothing on screen and writes no
+settings file; it runs **before** the single-instance lock, so it also works
+while the tray app is running.
+
+The slow test builds the real .exe and runs it:
+
+```
+VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow
+```
+
+It builds into a temporary folder, runs the exe's self-test from another working
+directory, deletes the temporary `dist`/`build` folders and prints the frozen
+folder's size.
+
+## Why the model is copied, not bundled
+
+PyInstaller's `--add-data` puts files under `_internal\` in a one-folder build,
+not beside the .exe, and the app looks for a relative `model_path` in its own
+folder (`listener.app_dir()`: the .exe's folder when frozen). So `build_exe.py`
+copies `vosk-model-small-en-us-0.15\` to `dist\VoiceCommands\` after the build.
+
+## Notes
+
+- `--collect-all vosk` brings the native DLLs (`libvosk.dll`, `libstdc++-6.dll`,
+  `libgcc_s_seh-1.dll`, `libwinpthread-1.dll`). sounddevice, customtkinter and
+  pystray need no extra flag: the installed PyInstaller hooks collect their data.
+- The build excludes modules the app never uses (`pandas`, `numpy`, `scipy`,
+  `matplotlib`, `pytest`, …): `vosk` imports `tqdm`, whose `std` imports pandas,
+  which would otherwise drag in the whole scientific stack. If a self-test ever
+  fails after a dependency upgrade, remove the `EXCLUDES` list in `build_exe.py`
+  and rebuild.
+- Start.bat, the autostart VBS and the single-instance lock are unchanged: the
+  .exe and the Python app are the same program, so do not run both at once.
diff --git a/app.py b/app.py
index 3c5a853..3f412ae 100644
--- a/app.py
+++ b/app.py
@@ -5,6 +5,12 @@ Run:
   py -3 app.py             start listening (the tray icon appears)
   py -3 app.py --paused    tray only, no listener, no microphone stream
   py -3 app.py --show      open the status window at startup
+  py -3 app.py --self-test --report FILE
+                           load every part once, write a report, exit (no window,
+                           no mic, no settings written; see self_test.py). The
+                           frozen VoiceCommands.exe uses the same flags; the
+                           self-test runs BEFORE the lock below, so it also works
+                           while this app is already running.
 
 One instance only: this app takes the same Windows mutex as the console wrapper
 (discord_clip_voice.py), so the two can never run together -- two listeners would
@@ -37,8 +43,16 @@ from window import StatusWindow
 START_THREAD = "vcv-start"       # never the Tk thread: the model load is 0.5 s
 
 
-def main(start_listening=True, lock_name=None, show=False):
+def main(start_listening=True, lock_name=None, show=False, self_test=False,
+         settings_path=None, report_path=None):
     """Run the tray app until Exit; returns the process exit code."""
+    if self_test:
+        # ABOVE the lock on purpose: the frozen app's own check must run while the
+        # tray app (which holds the lock) is listening. Imported lazily so app.py
+        # and self_test.py never import each other at module level.
+        import self_test as self_test_module
+        return self_test_module.run_self_test(settings_path=settings_path,
+                                              report_path=report_path)
     lock = instance_lock.InstanceLock(lock_name)
     if not lock.acquire():
         print("Voice Commands: already running")
@@ -99,9 +113,17 @@ def _parse_args(argv=None):
                         help="start with the listener off (tray only)")
     parser.add_argument("--show", action="store_true",
                         help="open the status window at startup")
+    parser.add_argument("--self-test", action="store_true",
+                        help="load every part once, write a report, exit")
+    parser.add_argument("--settings",
+                        help="settings file for --self-test (the real one is only read)")
+    parser.add_argument("--report",
+                        help="write the --self-test report to this file")
     return parser.parse_args(argv)
 
 
 if __name__ == "__main__":
     options = _parse_args()
-    sys.exit(main(start_listening=not options.paused, show=options.show))
+    sys.exit(main(start_listening=not options.paused, show=options.show,
+                  self_test=options.self_test, settings_path=options.settings,
+                  report_path=options.report))
diff --git a/build_exe.py b/build_exe.py
new file mode 100644
index 0000000..77f23e2
--- /dev/null
+++ b/build_exe.py
@@ -0,0 +1,117 @@
+"""
+Build the frozen app: dist/VoiceCommands/VoiceCommands.exe (one folder, no console).
+
+Run from the repo root (PyInstaller 6.22.3 is installed for this Python):
+  py -3 build_exe.py
+  py -3 build_exe.py --dist D:\\tmp\\dist --work D:\\tmp\\build   (another output)
+
+Output:
+  dist/VoiceCommands/VoiceCommands.exe      the app (windowed: no console)
+  dist/VoiceCommands/_internal/             PyInstaller 6 puts the program's own
+                                            files here (runtime-information doc)
+  dist/VoiceCommands/vosk-model-small-en-us-0.15/
+                                            a COPY of the model, beside the .exe:
+                                            listener.app_dir() resolves the
+                                            relative model_path against it
+
+PyInstaller options used (every one documented in
+https://pyinstaller.org/en/stable/usage.html):
+  --noconfirm    replace the output folder without asking
+                 (#cmdoption-noconfirm)
+  --clean        remove PyInstaller's cache before building (#cmdoption-clean)
+  --onedir       one folder holding the program and its files
+                 (#cmdoption-onedir); one-file mode is not used here
+  --windowed     no console window on Windows (#cmdoption-windowed)
+  --name         name of the program and its folder (#cmdoption-name)
+  --collect-all  collect a package's submodules, data AND binaries; vosk's native
+                 DLLs (libvosk.dll, libstdc++-6.dll, libgcc_s_seh-1.dll,
+                 libwinpthread-1.dll) live in its package folder and are loaded
+                 from `dirname(vosk.__file__)` (vosk/__init__.py:22-31)
+                 (#cmdoption-collect-all)
+  --exclude-module  leave a module out completely (#cmdoption-exclude-module);
+                 measured: `vosk/__init__.py` imports tqdm, whose `std` imports
+                 pandas, which drags in numpy/scipy/matplotlib/fsspec/pydantic --
+                 the untrimmed frozen folder is 267 MB, the trimmed one 112 MB and
+                 the frozen self-test still passes (the slow test re-proves it)
+  --distpath / --workpath / --specpath
+                 where the output / the build's working files / the generated
+                 .spec go (#cmdoption-distpath, #cmdoption-workpath,
+                 #cmdoption-specpath); the .spec is generated, so it stays under
+                 the work folder and is gitignored with it
+sounddevice, customtkinter and pystray need no extra flag: the installed
+pyinstaller-hooks-contrib ships hook-sounddevice.py (collects
+_sounddevice_data/portaudio-binaries), hook-customtkinter.py and hook-pystray.py.
+
+The Vosk model is NOT added with --add-data: in PyInstaller 6 that lands in
+_internal/, not beside the .exe (measured), so it is copied after the build. The
+source model folder is only ever read.
+"""
+
+import argparse
+import os
+import shutil
+import subprocess
+import sys
+
+from settings import MODEL_PATH as MODEL_DIR
+
+REPO = os.path.dirname(os.path.abspath(__file__))
+ENTRY = "app.py"
+NAME = "VoiceCommands"
+EXCLUDES = ("pandas", "numpy", "scipy", "matplotlib", "pytest", "_pytest",
+            "fsspec", "pydantic", "pydantic_core", "jinja2", "pygments")
+
+
+def folder_size(path):
+    """Bytes under `path` (the built folder's size for the report)."""
+    return sum(os.path.getsize(os.path.join(root, name))
+               for root, _, names in os.walk(path) for name in names)
+
+
+def build(dist=None, work=None, spec=None, model=None, entry=None):
+    """Run PyInstaller, then copy the model beside the .exe; returns the exe path."""
+    dist = os.path.join(REPO, "dist") if dist is None else os.path.abspath(dist)
+    work = os.path.join(REPO, "build") if work is None else os.path.abspath(work)
+    spec = work if spec is None else os.path.abspath(spec)
+    model = os.path.join(REPO, MODEL_DIR) if model is None else os.path.abspath(model)
+    entry = os.path.join(REPO, ENTRY) if entry is None else os.path.abspath(entry)
+    if not os.path.isdir(model):
+        raise SystemExit(f"the model folder is missing: {model}")
+    os.makedirs(spec, exist_ok=True)
+
+    command = [sys.executable, "-m", "PyInstaller",
+               "--noconfirm", "--clean",
+               "--onedir", "--windowed", "--name", NAME,
+               "--collect-all", "vosk",
+               "--distpath", dist, "--workpath", work, "--specpath", spec]
+    for module in EXCLUDES:
+        command += ["--exclude-module", module]
+    command.append(entry)
+    subprocess.run(command, check=True, cwd=REPO)
+
+    exe = os.path.join(dist, NAME, NAME + ".exe")
+    if not os.path.isfile(exe):
+        raise SystemExit(f"PyInstaller did not produce {exe}")
+    shutil.copytree(model, os.path.join(dist, NAME, MODEL_DIR))   # copy, never move
+    return exe
+
+
+def main(argv=None):
+    parser = argparse.ArgumentParser(description="Build the frozen tray app.")
+    parser.add_argument("--dist", help="output folder (default: dist/)")
+    parser.add_argument("--work", help="build working folder (default: build/)")
+    parser.add_argument("--spec", help="folder for the generated .spec (default: --work)")
+    parser.add_argument("--model", help=f"model folder to copy (default: {MODEL_DIR}/)")
+    parser.add_argument("--entry", help=f"program to freeze (default: {ENTRY})")
+    options = parser.parse_args(argv)
+    exe = build(options.dist, options.work, options.spec, options.model, options.entry)
+
+    size = folder_size(os.path.dirname(exe)) / (1024 * 1024)
+    print(f"built: {exe}")
+    print(f"size: {size:.0f} MB ({os.path.dirname(exe)})")
+    print(f"check: \"{exe}\" --self-test --report \"%TEMP%\\vcv-self-test.txt\"")
+    return 0
+
+
+if __name__ == "__main__":
+    sys.exit(main())
diff --git a/controller.py b/controller.py
index 7bb22e9..109a199 100644
--- a/controller.py
+++ b/controller.py
@@ -29,7 +29,8 @@ import threading
 import time
 
 import settings
-from listener import (Listener, Model, input_device_names, reinitialize_audio)
+from listener import (Listener, Model, input_device_names, reinitialize_audio,
+                      resolve_model_path)
 
 POLL_TIMEOUT = 0.25   # dispatcher read wait; a timeout only re-checks the stop event (L2)
 JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
@@ -356,7 +357,7 @@ class AppController:
     def _load_model_in_background(self, model_path):
         """On `vcv-model`: the real load; the outcome is state, never an exception."""
         try:
-            model = Model(model_path)
+            model = Model(resolve_model_path(model_path))
         except Exception as exc:            # noqa: BLE001 - shown, not raised
             with self._model_lock:
                 self._model = None
diff --git a/listener.py b/listener.py
index aa93b94..f093b60 100644
--- a/listener.py
+++ b/listener.py
@@ -40,7 +40,9 @@ listed by more than one host API (:2882-2895), which is the case on this PC.
 
 import dataclasses
 import json
+import os
 import queue
+import sys
 import threading
 import time
 
@@ -66,6 +68,26 @@ MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 by
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
 
 
+def app_dir():
+    """The folder this app lives in: the .exe's folder when frozen, else this file's.
+
+    A relative model_path in settings.json resolves against THIS, never the
+    working directory: a shortcut or the login autostart entry gives the process
+    another cwd, and the frozen app keeps its model beside VoiceCommands.exe.
+    PyInstaller sets `sys.frozen` and `sys.executable` = the .exe
+    (https://pyinstaller.org/en/stable/runtime-information.html).
+    """
+    if getattr(sys, "frozen", False):
+        return os.path.dirname(os.path.abspath(sys.executable))
+    return os.path.dirname(os.path.abspath(__file__))
+
+
+def resolve_model_path(path):
+    """`path` like settings.json stores it: absolute is kept, relative joins app_dir()."""
+    path = os.fspath(path)
+    return path if os.path.isabs(path) else os.path.join(app_dir(), path)
+
+
 def input_host_api():
     """The one host API the picker lists and the resolver searches: this PC's MME.
 
@@ -200,7 +222,7 @@ class Listener:
         self.model = model
         self.commands = list(default_commands() if commands is None else commands)
         self.mic_device = mic_device
-        self.model_path = model_path
+        self.model_path = resolve_model_path(model_path)
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
diff --git a/pytest.ini b/pytest.ini
new file mode 100644
index 0000000..317b4c0
--- /dev/null
+++ b/pytest.ini
@@ -0,0 +1,3 @@
+[pytest]
+markers =
+    slow: builds the frozen .exe with PyInstaller (set VCV_BUILD_TEST=1 to run it)
diff --git a/self_test.py b/self_test.py
new file mode 100644
index 0000000..ea47a55
--- /dev/null
+++ b/self_test.py
@@ -0,0 +1,181 @@
+"""
+The app's own proof that the frozen build loads every part -- no window, no mic.
+
+Run:
+  VoiceCommands.exe --self-test --report %TEMP%\\vcv-self-test.txt
+  py -3 app.py --self-test [--settings PATH] [--report PATH]
+
+A `--windowed` PyInstaller build has `sys.stdout = None`, and `print()` there is a
+silent no-op (measured), so the `--report` file is the evidence a windowed .exe
+leaves behind; the same lines also go to stdout when there is one.
+
+What it proves, one line each:
+  imports   every product module imports (a module PyInstaller missed fails HERE,
+            not in the user's app). `keyboard` is imported, never hooked.
+  settings  the given file, else the real %APPDATA% one (READ only: this never
+            creates a settings file, and with no --settings path it never writes)
+  model     the Vosk model, found through listener.resolve_model_path
+  grammar   a KaldiRecognizer over the configured phrases + "[unk]"
+  devices   sounddevice.query_devices(): the device list only, NO stream opened
+  tk        a WITHDRAWN CustomTkinter root, created, checked, destroyed
+  tray      pystray + the tray icon image (never icon.run())
+
+`app.main` calls this BEFORE the single-instance lock, so it works while the
+user's tray app holds the lock. Exit code 0 = every check OK, 1 = any FAIL.
+"""
+
+import gc
+import json
+import os
+import sys
+
+
+def _load_settings(settings_path):
+    """The settings to check: the given file, else the real one; never creates one."""
+    import settings
+
+    path = settings.default_path() if settings_path is None else os.fspath(settings_path)
+    if not os.path.exists(path):
+        # A first run has no file yet; the defaults are exactly what the app uses.
+        return settings.Settings(), f"{path} (missing, defaults)"
+    config, errors = settings.load(path)
+    if errors:
+        raise RuntimeError("; ".join(errors))
+    return config, f"{path} ({len(config.commands)} command(s))"
+
+
+def _write_report(target, lines):
+    """Write the report text; the folder of the target is created if needed."""
+    folder = os.path.dirname(os.path.abspath(target))
+    os.makedirs(folder, exist_ok=True)
+    with open(target, "w", encoding="utf-8") as handle:
+        handle.write("\n".join(lines) + "\n")
+
+
+def _check_imports():
+    """Import every product module by name: the frozen build must carry each one."""
+    import importlib
+
+    names = ("listener", "settings", "controller", "tray", "window",
+             "instance_lock", "keyboard")
+    for name in names:
+        importlib.import_module(name)
+    return f"{len(names)} modules"
+
+
+def _check_model(config):
+    """Load the real model from the app folder (the resolver, not the cwd)."""
+    import listener
+    from vosk import Model
+
+    folder = listener.resolve_model_path(config.model_path)
+    if not os.path.isdir(folder):
+        raise RuntimeError(f"model folder not found: {folder}")
+    return Model(folder), folder
+
+
+def _check_grammar(model, config):
+    """The recognizer the listener builds: every phrase plus "[unk]"."""
+    from vosk import KaldiRecognizer
+
+    phrases = [command.phrase for command in config.commands]
+    KaldiRecognizer(model, 16000, json.dumps([*phrases, "[unk]"])).SetWords(True)
+    return f"{len(phrases)} phrase(s) + [unk]"
+
+
+def _check_devices():
+    """PortAudio's device list (the frozen _sounddevice_data); opens no stream."""
+    import sounddevice as sd
+
+    devices = sd.query_devices()
+    return f"{len(devices)} device(s)"
+
+
+def _check_tk():
+    """A withdrawn CustomTkinter root: its theme/asset data must be in the build."""
+    import customtkinter
+
+    root = customtkinter.CTk()
+    try:
+        root.withdraw()
+        if root.winfo_ismapped():
+            raise RuntimeError("the root became visible")
+        return "withdrawn root created and destroyed"
+    finally:
+        root.destroy()
+        gc.collect()          # Tk objects are finalized on THIS (main) thread (L33)
+
+
+def _check_tray():
+    """pystray imports and the tray icon's image is drawn; icon.run() is not called."""
+    import pystray                                  # noqa: F401 - import is the check
+    from controller import STATE_LISTENING
+    from tray import COLOURS, ICON_SIZE, icon_image
+
+    image = icon_image(COLOURS[STATE_LISTENING])
+    if image.size != (ICON_SIZE, ICON_SIZE):
+        raise RuntimeError(f"icon image is {image.size}, expected {ICON_SIZE}x{ICON_SIZE}")
+    return f"pystray {ICON_SIZE}x{ICON_SIZE} icon image"
+
+
+def run_self_test(settings_path=None, report_path=None):
+    """Run every check, report it, return the process exit code (0 = all OK)."""
+    import listener
+
+    lines = ["Voice Commands self-test",
+             f"frozen: {bool(getattr(sys, 'frozen', False))}",
+             f"executable: {sys.executable}",
+             f"app folder: {listener.app_dir()}"]
+    failed = False
+    state = {}
+
+    def check(name, step):
+        nonlocal failed
+        try:
+            detail = step()
+        except Exception as exc:                    # noqa: BLE001 - the report names it
+            failed = True
+            lines.append(f"FAIL {name}: {exc.__class__.__name__}: {exc}")
+            return
+        lines.append(f"OK {name}" + (f" -- {detail}" if detail else ""))
+
+    def settings_step():
+        state["settings"], detail = _load_settings(settings_path)
+        return detail
+
+    def model_step():
+        state["model"], folder = _check_model(state["settings"])
+        return folder
+
+    def grammar_step():
+        return _check_grammar(state["model"], state["settings"])
+
+    # The settings/model/grammar checks depend on each other; a failure is
+    # reported once and the checks that needed it are skipped, not retried.
+    check("imports", _check_imports)
+    check("settings", settings_step)
+    if "settings" in state:
+        check("model", model_step)
+        if "model" in state:
+            check("grammar", grammar_step)
+    check("devices", _check_devices)
+    check("tk", _check_tk)
+    check("tray", _check_tray)
+
+    lines.append(f"RESULT: {'failed' if failed else 'ok'}")
+    text = "\n".join(lines) + "\n"
+
+    if report_path is not None:
+        try:
+            _write_report(os.fspath(report_path), lines)
+        except Exception as exc:                    # noqa: BLE001 - reported, not raised
+            failed = True
+            lines.append(f"FAIL report: {exc.__class__.__name__}: {exc}")
+            lines.append("RESULT: failed")
+            text = "\n".join(lines) + "\n"
+
+    if sys.stdout is not None:                     # a windowed .exe has no stdout
+        sys.stdout.write(text)
+        sys.stdout.flush()
+
+    return 1 if failed else 0
diff --git a/tests/test_model_path.py b/tests/test_model_path.py
index 45152de..596bedb 100644
--- a/tests/test_model_path.py
+++ b/tests/test_model_path.py
@@ -1,4 +1,10 @@
-"""Tests for model_locator: the Vosk model must be found from any checkout.
+"""Where the Vosk model folder comes from: the app folder, never the cwd.
+
+Two resolvers live here: model_locator (test support: the model from any
+checkout, so a git worktree borrows the main checkout's) and listener's own
+`app_dir()`/`resolve_model_path()` (the app: a relative `model_path` from
+settings.json belongs to the folder of the .exe when frozen, else of the source
+files -- a shortcut or the login autostart entry gives the process another cwd).
 
 `vosk-model-small-en-us-0.15/` is gitignored, so a `git worktree` of this repo
 (the forge runner's fail-before tree) has no model folder of its own. The
@@ -9,10 +15,14 @@ Real git, real temporary repos: nothing here is mocked, and the model folder is
 always a dummy empty directory (the real 40 MB model is never copied).
 """
 
+import os
 import subprocess
+import sys
 
 import pytest
 
+import listener
+from listener import Listener, MODEL_PATH
 from model_locator import model_path
 
 
@@ -68,3 +78,43 @@ def test_model_path_ROOT_missing_names_both_paths(tmp_path):
     message = str(failure.value)
     assert str(local) in message
     assert str(fallback) in message
+
+
+# ---- listener: a relative model_path belongs to the APP folder, not the cwd ----
+
+APP_DIR = os.path.dirname(os.path.abspath(listener.__file__))
+
+
+def test_listener_model_path_is_the_app_folder_REG(tmp_path, monkeypatch):
+    """REGRESSION: the model is found from another working directory.
+
+    Launching the app from a shortcut or the autostart entry leaves the cwd
+    elsewhere; before v1-02 the Listener kept the relative string and Vosk could
+    not open the model folder from that cwd.
+    """
+    monkeypatch.chdir(tmp_path)
+
+    assert Listener(model_path=MODEL_PATH).model_path == os.path.join(APP_DIR, MODEL_PATH)
+
+
+def test_a_relative_model_path_from_source_is_the_repo_folder():
+    """Run from the source tree, app_dir() is the folder of listener.py."""
+    assert Listener(model_path=MODEL_PATH).model_path == os.path.join(APP_DIR, MODEL_PATH)
+
+
+def test_a_frozen_app_resolves_against_the_exe_folder(tmp_path, monkeypatch):
+    """PyInstaller sets sys.frozen and sys.executable: the model sits beside the .exe."""
+    exe = tmp_path / "dist" / "VoiceCommands" / "VoiceCommands.exe"
+    exe.parent.mkdir(parents=True)
+    monkeypatch.setattr(sys, "frozen", True, raising=False)
+    monkeypatch.setattr(sys, "executable", str(exe))
+
+    expected = str(exe.parent / MODEL_PATH)
+    assert Listener(model_path=MODEL_PATH).model_path == expected
+
+
+def test_an_absolute_model_path_is_used_as_it_is(tmp_path):
+    """settings.json may name another folder; an absolute path is never joined."""
+    folder = tmp_path / "my-model"
+
+    assert Listener(model_path=str(folder)).model_path == str(folder)
diff --git a/tests/test_self_test.py b/tests/test_self_test.py
new file mode 100644
index 0000000..cfd34c9
--- /dev/null
+++ b/tests/test_self_test.py
@@ -0,0 +1,157 @@
+"""`--self-test`: the frozen app's proof that every part loads, with no window.
+
+The .exe is windowed (no stdout), so the `--report` file is the evidence; these
+tests read it. Nothing here starts the app in normal mode, opens a microphone
+stream, presses a key or writes the real settings file: the CLI runs in a
+subprocess with APPDATA pointed at tmp_path, and the in-process run gets an
+explicit settings path (tests/conftest.py forbids the real one).
+
+`self_test` is a new module, so it is never imported at module level: the
+fail-before run copies this file onto the pre-fix tree, where a module-level
+import would be a load error instead of an assertion (app_helpers.tray_module).
+The slow build test builds the real .exe with PyInstaller and runs it; it is
+env-gated because a build is minutes, not milliseconds:
+
+  VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow
+"""
+
+import inspect
+import os
+import shutil
+import site
+import subprocess
+import sys
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import instance_lock
+
+REPO = Path(__file__).resolve().parent.parent
+APP = REPO / "app.py"
+RUN_TIMEOUT = 600
+CHECK_NAMES = ("imports", "settings", "model", "grammar", "devices", "tk", "tray")
+BUILD_RUN = os.environ.get("VCV_BUILD_TEST") == "1"
+
+
+def ok_checks(report_text):
+    """The `OK <name>` checks a report contains, in order."""
+    return [line.split(" -- ")[0][len("OK "):]
+            for line in report_text.splitlines() if line.startswith("OK ")]
+
+
+def assert_report_ok(report_text):
+    """Every check passed: no FAIL line, the RESULT line, all seven checks."""
+    assert [line for line in report_text.splitlines() if line.startswith("FAIL")] == []
+    assert ok_checks(report_text) == list(CHECK_NAMES)
+    assert "RESULT: ok" in report_text
+
+
+def run_self_test_cli(command, settings_path, report_path, cwd, env=None):
+    """Run `--self-test` as a process: no console assumption, exit code only."""
+    return subprocess.run(
+        [*command, "--self-test", "--settings", str(settings_path),
+         "--report", str(report_path)],
+        cwd=str(cwd), capture_output=True, text=True, timeout=RUN_TIMEOUT, env=env)
+
+
+def test_cli_self_test_runs_from_a_foreign_cwd(tmp_path):
+    """`py -3 app.py --self-test` from another cwd: exit 0, report, nothing written.
+
+    The cwd is where a shortcut or the autostart entry starts the app; the model
+    must still be found. APPDATA points at tmp_path, so a real-APPDATA write
+    could not go unnoticed: the folder must stay absent.
+    """
+    appdata = tmp_path / "appdata"
+    appdata.mkdir()
+    settings_path = tmp_path / "settings.json"
+    report = tmp_path / "report.txt"
+    env = dict(os.environ, APPDATA=str(appdata))
+    # site.USER_SITE is derived from APPDATA at interpreter start, and the runtime
+    # packages here are installed --user: keep that folder importable.
+    env["PYTHONPATH"] = site.getusersitepackages()
+
+    completed = run_self_test_cli([sys.executable, str(APP)],
+                                  settings_path, report, tmp_path, env)
+
+    assert completed.returncode == 0
+    assert report.is_file()
+    assert_report_ok(report.read_text(encoding="utf-8"))
+    assert settings_path.exists() is False, "the self-test created a settings file"
+    assert (appdata / "VoiceCommands").exists() is False, "it wrote the real APPDATA"
+
+
+def test_self_test_runs_before_the_lock(tmp_path, unique_lock_name, capsys):
+    """Both lock orders: free, then held by this test -- the self-test never waits.
+
+    app.py takes the mutex as its first act; the `--self-test` branch is above it,
+    so an already-running tray app (this PC: the user's) does not block the check.
+    The mutex name is test-unique: the real name belongs to that running app.
+    """
+    app = app_helpers.tray_module("app")
+    assert "self_test" in inspect.signature(app.main).parameters
+    settings_path = tmp_path / "settings.json"
+    free_report = tmp_path / "free.txt"
+    held_report = tmp_path / "held.txt"
+
+    assert app.main(self_test=True, lock_name=unique_lock_name,
+                    settings_path=settings_path, report_path=free_report) == 0
+    assert_report_ok(free_report.read_text(encoding="utf-8"))
+
+    # The self-test released nothing it did not take: the lock is still free.
+    probe = instance_lock.InstanceLock(unique_lock_name)
+    assert probe.acquire() is True
+    probe.release()
+
+    holder = instance_lock.InstanceLock(unique_lock_name)
+    assert holder.acquire() is True
+    try:
+        code = app.main(self_test=True, lock_name=unique_lock_name,
+                        settings_path=settings_path, report_path=held_report)
+    finally:
+        holder.release()
+
+    assert code == 0
+    assert_report_ok(held_report.read_text(encoding="utf-8"))
+    assert "already running" not in capsys.readouterr().out
+    assert settings_path.exists() is False, "the self-test created a settings file"
+
+
+@pytest.mark.slow
+@pytest.mark.skipif(not BUILD_RUN, reason="set VCV_BUILD_TEST=1 to build the .exe")
+def test_the_frozen_exe_passes_the_self_test(tmp_path):
+    """Build dist/ in tmp, then run the built VoiceCommands.exe's own self-test.
+
+    The .exe is started from another cwd (tmp_path), so the copied model is found
+    the way it is on the user's PC, beside the .exe. The build folders are
+    removed in the finally, whatever the outcome.
+    """
+    dist = tmp_path / "dist"
+    work = tmp_path / "build"
+    spec = tmp_path / "spec"
+    try:
+        built = subprocess.run(
+            [sys.executable, str(REPO / "build_exe.py"),
+             "--dist", str(dist), "--work", str(work), "--spec", str(spec)],
+            cwd=str(REPO), capture_output=True, text=True, timeout=RUN_TIMEOUT)
+        assert built.returncode == 0, built.stdout[-3000:] + built.stderr[-3000:]
+
+        exe = dist / "VoiceCommands" / "VoiceCommands.exe"
+        assert exe.is_file()
+        assert (exe.parent / "vosk-model-small-en-us-0.15").is_dir()
+
+        settings_path = tmp_path / "settings.json"
+        report = tmp_path / "report.txt"
+        completed = run_self_test_cli([str(exe)], settings_path, report, tmp_path)
+
+        assert completed.returncode == 0
+        assert_report_ok(report.read_text(encoding="utf-8"))
+        assert settings_path.exists() is False
+
+        size = sum(path.stat().st_size
+                   for path in (dist / "VoiceCommands").rglob("*") if path.is_file())
+        print(f"frozen dist: {size / (1024 * 1024):.0f} MB")
+    finally:
+        for folder in (dist, work, spec):
+            shutil.rmtree(folder, ignore_errors=True)
diff --git a/tests/test_settings.py b/tests/test_settings.py
index 2329907..b55a0ee 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -8,6 +8,7 @@ can read or write the real file.
 """
 
 import json
+import os
 import queue
 import threading
 
@@ -18,6 +19,11 @@ import listener
 import settings
 
 
+def app_relative(name):
+    """A relative model_path as the Listener resolves it: against the app folder."""
+    return os.path.join(os.path.dirname(os.path.abspath(listener.__file__)), name)
+
+
 def command_dict(**overrides):
     command = {"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}
@@ -287,7 +293,7 @@ def test_build_listener_passes_every_command(tmp_path):
     assert built.commands == config.commands
     assert [command.hotkey for command in built.commands] == ["ctrl+shift+k", "ctrl+f1"]
     assert built.mic_device == 2
-    assert built.model_path == "another-model"
+    assert built.model_path == app_relative("another-model")
 
 
 def test_run_uses_instance_model_path_not_the_global(monkeypatch):
@@ -308,7 +314,7 @@ def test_run_uses_instance_model_path_not_the_global(monkeypatch):
 
     listen.run()
 
-    assert seen["path"] == "elsewhere"
+    assert seen["path"] == app_relative("elsewhere")
     assert [event["type"] for event in drain_events(events)] == ["error", "stopped"]
 
 
diff --git a/tests/test_startup_bats.py b/tests/test_startup_bats.py
index 6c54351..b5db09a 100644
--- a/tests/test_startup_bats.py
+++ b/tests/test_startup_bats.py
@@ -31,10 +31,10 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
                     "customtkinter"]
 # import name -> distribution name, only where they differ
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
-PRODUCT_MODULES = ["app.py", "tray.py", "window.py", "controller.py",
+PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
                    "listener.py", "settings.py", "instance_lock.py"]
 LOCAL_MODULES = {"app", "controller", "instance_lock", "listener", "model_locator",
-                 "settings", "tray", "window"}
+                 "self_test", "settings", "tray", "window"}
 TIMEOUT_SEC = 60
```

## Gate 1 decision (Architect)

APPROVE — ship the trimmed build (179 MB). If the slow frozen self-test fails with the exclusion list, remove the list and report the size.

Notes for the builder (the scope does not change):
- Write `BUILD.md` (scope item 5). The plan section leaves it out. Include the build steps, output path, measured size and build time, and how to run the self-test.
- Add all the resolver tests from the item, not only the regression test:
  - relative path from source → repo folder
  - frozen (monkeypatch `sys.frozen` and a fake `sys.executable` in tmp_path) → that folder
  - absolute path → unchanged
- In the self-test import check, import each product module explicitly: `listener`, `settings`, `controller`, `tray`, `window`, `instance_lock`, `keyboard`. A lazy import that PyInstaller misses then fails the self-test, not the user's app. Do not install keyboard hooks and do not send keys.
- The self-test must not write settings when no `--settings` path is given. Load only; never create `%APPDATA%\VoiceCommands`.
- Keep `settings.json` `model_path` relative on disk. Resolve only in `Listener.__init__` and `controller._load_model_in_background`, as planned.
- Copy the model into the tmp dist with `copytree`. Never move or change the source model. Delete every tmp build and dist folder in a `finally` block.
- Run the slow test once: `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`. Paste the output, dist size and build time into the result.
- Cite the PyInstaller docs URL for each option in `build_exe.py`, as the plan lists.
- Put the CLAUDE.md wording (files list: `build_exe.py`, `self_test.py`, `BUILD.md`, `--self-test`) under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder now with these notes, and check the slow-test output and `BUILD.md` at gate 2.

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
- L32 `AppController._toggle_lock` is non-reentrant: compose start/stop with `_stop_locked`/`_start_locked`, never
  nest the public methods (deadlock). `settings.save()` uses one fixed `.tmp` name: serialise saves. (v1-01a)
- L33 Tk finalizers: `tkinter.font.Font.__del__` makes a Tcl call on whichever thread runs GC — collect widget garbage
  on the main thread after destroying widgets. `CTkSlider.set()` does not run its command. (v1-01a)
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