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

ITEM: v1-00 Start.bat hidden-mode errors — at login (hidden window) a failure never waits at an invisible `pause`; it logs and shows one visible message; start-error.log is gitignored
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.0 + Next action (user: "go v1", 2026-12-05) + v0-06 review note
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect reading Start.bat after v0-06):
The Startup VBS runs `Start.bat` with window style 0 (hidden). When the pip install or the `start` of the tray app
fails, `Start.bat` writes `start-error.log` and then runs `pause` — in a hidden console nobody can see or close. The
user gets no tray icon and no message; a `cmd.exe` stays alive forever. `start-error.log` is also not gitignored.

SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure: appends to `start-error.log`
   (as today), shows ONE visible message to the user (e.g. `mshta`/`msg`/PowerShell `MessageBox` — the investigator
   picks the simplest built-in Windows option and cites its docs), and exits non-zero WITHOUT `pause`.
   Without `/hidden` (double-click), behaviour is as today: echo + `pause`.
2. `Enable-Startup.bat` writes the VBS so it runs `Start.bat /hidden` (style 0, no wait). Keep the file name and folder.
3. `.gitignore` gains `start-error.log`.
4. `VCV_DRY_RUN=1` keeps printing the commands only; with `/hidden` the dry run also prints the message command it
   WOULD show, and shows nothing.
5. A test-only failure switch: `VCV_FORCE_FAIL=pip` (dry run only) makes the dry run take the failure branch, so the
   tests reach it without a real pip failure and without any GUI.

TESTS (real cmd.exe runs of the real .bat files with `VCV_DRY_RUN=1`; `APPDATA` pointed at `tmp_path`; stdin empty):
- `/hidden` + `VCV_FORCE_FAIL=pip`: exits non-zero within 10 s (no `pause` wait), output names the message command,
  `start-error.log` line written (use a tmp copy of the repo's bat or a log-path override — never leave a log in the
  repo);
- no `/hidden` + `VCV_FORCE_FAIL=pip`: reaches `pause` (empty stdin ends it) — behaviour as today;
- Enable-Startup writes a VBS whose command runs `Start.bat /hidden` with style 0;
- REGRESSION: the `/hidden` failure test (pre-fix Start.bat has no `/hidden` branch and pauses).

OUT OF SCOPE: Python product code, the real Startup folder (the Architect re-runs Enable-Startup after accept),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. Put proposed CLAUDE.md wording in the
result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27, L28): NEVER show a real dialog or any GUI on the user's desktop — the message command is only PRINTED in
dry runs; never run Start.bat without `VCV_DRY_RUN=1`; never start the tray app (the user's own one is running and
holds the lock); cite docs for every new Windows command used.

## Builder diff (d9c4e83b1ccfa47d8463257a21596aa842f79ecb..2dbde83a02249b2b8e6732ea810d532356c77102)

```
diff --git a/Enable-Startup.bat b/Enable-Startup.bat
index adb0e05..9cfb912 100644
--- a/Enable-Startup.bat
+++ b/Enable-Startup.bat
@@ -1,5 +1,5 @@
 @echo off
 set "S=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs"
-> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat""", 0, False
+> "%S%" echo CreateObject("WScript.Shell").Run """%~dp0Start.bat"" /hidden", 0, False
 echo Done. Discord Clip Voice will now start hidden with Windows (tray icon, no console).
 pause
diff --git a/Start.bat b/Start.bat
index 478476a..41a9c8a 100644
--- a/Start.bat
+++ b/Start.bat
@@ -2,13 +2,25 @@
 title Discord Clip Voice
 cd /d "%~dp0"
 
+rem --- /hidden: started by the login VBS, where a console is neither read nor closed ---
+set "HIDDEN="
+if /i "%~1"=="/hidden" set "HIDDEN=1"
+
+rem --- the one visible message of a hidden-mode failure.
+rem     Docs: Microsoft Learn, System.Windows.MessageBox.Show(String, String,
+rem     MessageBoxButton, MessageBoxImage). The text stays clear of ' & | < > % )
+set "MSGBOX=powershell -NoProfile -NonInteractive -WindowStyle Hidden -Command "Add-Type -AssemblyName PresentationFramework;[System.Windows.MessageBox]::Show('Discord Clip Voice did not start. See start-error.log in the Discord Clip Voice folder.','Discord Clip Voice','OK','Warning')""
+
 rem --- test-only switch: print the commands, run nothing (VCV_DRY_RUN=1) ---
-if "%VCV_DRY_RUN%"=="1" (
-  echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-  echo start "" pyw -3 app.py
-  exit /b 0
-)
+if not "%VCV_DRY_RUN%"=="1" goto :real
+echo py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
+echo start "" pyw -3 app.py
+rem --- test-only switch: take the failure branch with no real pip failure ---
+if /i "%VCV_FORCE_FAIL%"=="pip" goto :fail_pip
+if defined HIDDEN echo rem on failure this would show: %MSGBOX%
+exit /b 0
 
+:real
 rem --- find Python, install it if missing ---
 set "PY="
 py -3 --version >nul 2>&1 && set "PY=py -3"
@@ -32,18 +44,30 @@ if not exist "vosk-model-small-en-us-0.15" (
 
 rem --- install packages (fast after the first time) ---
 %PY% -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
-if errorlevel 1 (
-  echo The package install failed. Fix the error above, then run Start.bat again.
-  >> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
-  pause
-  exit /b 1
-)
+if errorlevel 1 goto :fail_pip
 
 rem --- start the tray app with no console window ---
 start "" "%PYW%" -3 app.py
-if errorlevel 1 (
-  echo The tray app did not start. See start-error.log.
-  >> "%~dp0start-error.log" echo [%DATE% %TIME%] could not start %PYW%
-  pause
-  exit /b 1
-)
+if errorlevel 1 goto :fail_start
+exit /b 0
+
+:fail_pip
+echo The package install failed. Fix the error above, then run Start.bat again.
+>> "%~dp0start-error.log" echo [%DATE% %TIME%] the package install failed
+goto :fail
+
+:fail_start
+echo The tray app did not start. See start-error.log.
+>> "%~dp0start-error.log" echo [%DATE% %TIME%] could not start %PYW%
+goto :fail
+
+:fail
+if not defined HIDDEN goto :fail_visible
+if "%VCV_DRY_RUN%"=="1" echo rem on failure this would show: %MSGBOX%
+if "%VCV_DRY_RUN%"=="1" exit /b 1
+%MSGBOX%
+exit /b 1
+
+:fail_visible
+pause
+exit /b 1
diff --git a/tests/test_startup_bats.py b/tests/test_startup_bats.py
index 4aaa6e2..6c54351 100644
--- a/tests/test_startup_bats.py
+++ b/tests/test_startup_bats.py
@@ -38,14 +38,21 @@ LOCAL_MODULES = {"app", "controller", "instance_lock", "listener", "model_locato
 TIMEOUT_SEC = 60
 
 
-def run_bat(path, extra_env):
+def run_bat(path, extra_env, args=(), timeout=TIMEOUT_SEC):
     """Run one real .bat in cmd.exe with the given environment additions."""
     assert path.exists(), f"script is missing: {path.name}"
     env = os.environ.copy()
     env.update(extra_env)
-    return subprocess.run([str(path)], cwd=str(REPO), env=env,
+    return subprocess.run([str(path), *args], cwd=str(REPO), env=env,
                           stdin=subprocess.DEVNULL, capture_output=True,
-                          text=True, timeout=TIMEOUT_SEC)
+                          text=True, timeout=timeout)
+
+
+def copy_start_bat(tmp_path):
+    """A copy of the repo's Start.bat, so `%~dp0start-error.log` lands in tmp_path."""
+    copy = tmp_path / "Start.bat"
+    copy.write_bytes((REPO / "Start.bat").read_bytes())
+    return copy
 
 
 def python_shim_dir(tmp_path):
@@ -81,6 +88,9 @@ def test_enable_startup_writes_hidden_vbs_and_disable_removes_it(tmp_path):
     assert ", 7," not in text
     assert "Start.bat" in text
     assert str(REPO).lower() in text.lower(), "the VBS must use the repo path"
+    run_line = next(line for line in text.splitlines() if ".Run" in line)
+    assert 'Start.bat"" /hidden"' in run_line, run_line
+    assert run_line.index("Start.bat") < run_line.index("/hidden"), run_line
 
     disabled = run_bat(REPO / "Disable-Startup.bat", {"APPDATA": str(appdata)})
 
@@ -110,6 +120,69 @@ def test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG(tmp_path):
     assert not (REPO / "start-error.log").exists()
 
 
+def test_start_bat_hidden_failure_exits_without_pause_REG(tmp_path):
+    """REGRESSION: start_bat_hidden_failure_exits_without_pause_REG.
+
+    At login the VBS runs `Start.bat /hidden` with window style 0, so a
+    `pause` waits forever in a console nobody reads or closes. A failure in
+    hidden mode must log, print the one dialog command (never shown here) and
+    exit non-zero well within the timeout.
+    """
+    copy = copy_start_bat(tmp_path)
+    result = run_bat(copy, {
+        "VCV_DRY_RUN": "1",
+        "VCV_FORCE_FAIL": "pip",
+        "APPDATA": str(tmp_path / "appdata"),
+    }, args=["/hidden"], timeout=10)
+    output = result.stdout + result.stderr
+
+    assert result.returncode != 0, output
+    assert "powershell" in output.lower(), output
+    assert "MessageBox" in output, output
+    assert "Press any key" not in output, "hidden mode must never wait at pause"
+    log = tmp_path / "start-error.log"
+    assert log.exists(), output
+    assert "the package install failed" in log.read_text(
+        encoding="utf-8", errors="replace")
+    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"
+
+
+def test_start_bat_hidden_dry_run_prints_message_command(tmp_path):
+    copy = copy_start_bat(tmp_path)
+    result = run_bat(copy, {
+        "VCV_DRY_RUN": "1",
+        "APPDATA": str(tmp_path / "appdata"),
+    }, args=["/hidden"])
+    output = result.stdout + result.stderr
+
+    assert result.returncode == 0, output
+    assert "pyw -3 app.py" in output, output
+    assert "MessageBox" in output, output
+    assert "start-error.log" in output, output
+    assert not (tmp_path / "start-error.log").exists(), "the dry run writes no log"
+    assert not (REPO / "start-error.log").exists()
+
+
+def test_start_bat_visible_failure_still_pauses(tmp_path):
+    """Double-click (no /hidden) keeps today's echo + log + pause."""
+    copy = copy_start_bat(tmp_path)
+    result = run_bat(copy, {
+        "VCV_DRY_RUN": "1",
+        "VCV_FORCE_FAIL": "pip",
+        "APPDATA": str(tmp_path / "appdata"),
+    })
+    output = result.stdout + result.stderr
+
+    assert result.returncode != 0, output
+    assert "Press any key" in output, output
+    assert "MessageBox" not in output, output
+    log = tmp_path / "start-error.log"
+    assert log.exists(), output
+    assert "the package install failed" in log.read_text(
+        encoding="utf-8", errors="replace")
+    assert not (REPO / "start-error.log").exists(), "the repo must stay clean"
+
+
 def test_start_console_bat_dry_run_names_console_wrapper(tmp_path):
     shims, log = python_shim_dir(tmp_path)
     result = run_bat(REPO / "Start-Console.bat", {
```

## Gate 1 decision (Architect)

APPROVE — scope item 3 is removed (already done in bb2e61d). The 5 conditions below are binding on the Builder.
AMENDED SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure appends to `start-error.log` as today. Then it shows ONE PowerShell `[System.Windows.MessageBox]::Show` dialog and exits non-zero with no `pause`. Without `/hidden`, a failure does what it does today: echo, then `pause`.
2. `Enable-Startup.bat` writes the VBS so that it runs `Start.bat /hidden` with window style 0 and no wait. Keep the file name and the folder.
3. Removed. `.gitignore` already lists `start-error.log` (bb2e61d). The Builder does not edit `.gitignore`.
4. `VCV_DRY_RUN=1` still only prints the commands. With `/hidden`, the dry run also prints the dialog command and shows nothing.
5. `VCV_FORCE_FAIL=pip` is a test-only switch and works in the dry run only. It sends the run through the same failure routine.

Conditions:
- C1: Do not use `%MSGBOX%` inside a parenthesized block. Turn the dry-run section into labels and `goto`, for example `if not "%VCV_DRY_RUN%"=="1" goto :real`. Put the `echo` of the dialog command, the `VCV_FORCE_FAIL` check and the failure routine outside all `( … )` blocks.
- C2: The dialog text must contain no `'`, `&`, `|`, `<`, `>`, `%` or `)`. Write "did not", not "didn't". The text must say that `start-error.log` is in the Discord Clip Voice folder. A full `%~dp0` path is also allowed if the text has none of those characters.
- C3: Under "DOCS", cite the Microsoft Learn page for `System.Windows.MessageBox.Show(String, String, MessageBoxButton, MessageBoxImage)`. Also cite the WSH `Run` method page for the argument that `Enable-Startup.bat` passes.
- C4: In the Enable-Startup test, assert that `/hidden` comes after `Start.bat` inside the `Run` string. Do not only check that `/hidden` is somewhere in the file. Keep the existing assertions.
- C5: Only the copied `Start.bat` runs with `VCV_FORCE_FAIL`. The tests never run the repo's `Start.bat` with it. Keep the full suite green: `py -3 -m pytest -q`.

Recommendation: The Builder starts with C1, because the change to the dry-run block decides how the rest of `Start.bat` is laid out.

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
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L28 Start.bat launches `pyw app.py` with `start`; a caller that pipes Start.bat's output waits until the app exits
  (the app inherits the pipe). Start the real app via the Startup VBS or `Start-Process`, never through a pipe. (v0-06)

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