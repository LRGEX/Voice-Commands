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

ITEM: v2-00b test hygiene — fix the flaky tooltip test (it asserts before the event that sets the value) and make every test that runs app.main() use test-only quit-event names
TIER: 0
KIND: code
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect, 2026-12-05, 3 full-suite runs at cdeba1c):
1. `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip` failed 1 run of 3
   (`tests\test_controller.py:121: AssertionError`). The test waits only for `controller.warnings != []`
   (test_controller.py:117) and then asserts `controller.state == "listening"` and `controller.command_count == 1`;
   the `warning` event arrives BEFORE the `listening` event that sets those (lesson L19: "wait for the event that sets a
   value before asserting it").
2. v2-00 auditor (06): `tests/test_app.py:73,156,228` call `app.main()` without `quit_event_name`, so test instances
   create and serve the PRODUCTION quit event `Local\VoiceCommands.Quit` while the user's app runs (lesson L46).

SCOPE (tests only; no product code):
1. The tooltip test waits for the values it asserts (`state == "listening"` AND `command_count == 1`, with the
   existing `app_helpers.wait_until`) before asserting them. No assertion is removed or weakened.
2. Every test call of `app.main()` passes a test-unique `quit_event_name` (and keeps its test-unique `lock_name`).
   Add a conftest guard that fails a test which opens or creates the production quit event name, the same way the
   existing guards block the real APPDATA/Run key (L8/L42 pattern), with a canary test that cannot harm the real event.
3. Prove the flake is gone: run the tooltip test 30 times in a row (`pytest --count` is NOT installed — use a loop in a
   shell or `-k` in a loop) and the full suite 3 times; paste the counts.

REGRESSION: the guard test (opening the production quit event from a test fails).
REGRESSION-CMD: py -3 -m pytest -q <the guard test file> -k <its REG token>

OUT OF SCOPE: product code, the installer, the UI. FORBIDDEN PATHS: `CLAUDE.md`, `.forge/**`. Roles never install
software. RULES: never signal the user's REAL running app; never show a window; all lessons apply.

## Builder diff (85f840c45771c800fb3f9e03485c299cccfd2f9c..87e804cece3fd4abed9bbb3429a8372f68c4e78c)

```
diff --git a/conftest.py b/conftest.py
new file mode 100644
index 0000000..38b3783
--- /dev/null
+++ b/conftest.py
@@ -0,0 +1,68 @@
+"""Suite-wide rail that must cover EVERY test file, so it lives at the root.
+
+`tests/conftest.py` holds the model, thread, AppData and Run-key rails. This one
+guards the user's RUNNING app: the named Windows event a `--quit` signals
+(`quit_request.EVENT_NAME`). A test process that creates or opens that name keeps
+the event object alive, so the requester's `OpenEventW` probe never sees it gone --
+the "the event is gone, so the lock is free, so the installer may replace the
+files" proof breaks (L46). The production name is therefore refused BEFORE the
+Win32 call, for `create()` and `_open()` alike (`request_quit()` goes through
+`_open()`); the same shape as the real-Run-key guard (L8/L42). Every test passes
+its own name: the `unique_quit_event_name` fixture below, or its own unique one.
+"""
+
+import os
+import uuid
+
+import pytest
+
+import quit_request
+
+PRODUCTION_QUIT_EVENT = quit_request.EVENT_NAME
+
+
+def _is_production_quit_event(name):
+    """Is this kernel event name the user's real one (case/separator variants)?"""
+    if not isinstance(name, str):
+        return False
+    normal = os.path.normcase(name).replace("/", "\\")
+    return normal == os.path.normcase(PRODUCTION_QUIT_EVENT).replace("/", "\\")
+
+
+class _GuardedKernel32:
+    """`quit_request._kernel32` with the two name-taking calls checked first."""
+
+    def __init__(self, real):
+        self._real = real
+
+    def _refuse(self, name):
+        if _is_production_quit_event(name):
+            raise AssertionError(
+                f"a test touched the production quit event: {name} "
+                f"(pass a test-unique quit_event_name)")
+
+    def CreateEventW(self, attributes, manual_reset, initial_state, name):
+        self._refuse(name)
+        return self._real.CreateEventW(attributes, manual_reset, initial_state,
+                                       name)
+
+    def OpenEventW(self, access, inherit, name):
+        self._refuse(name)
+        return self._real.OpenEventW(access, inherit, name)
+
+    def __getattr__(self, name):        # SetEvent, WaitForSingleObject, CloseHandle
+        return getattr(self._real, name)
+
+
+@pytest.fixture(autouse=True)
+def no_real_quit_event(monkeypatch):
+    """Fail any test that creates or opens the user's real quit event (L42/L46)."""
+    monkeypatch.setattr(quit_request, "_kernel32",
+                        _GuardedKernel32(quit_request._kernel32))
+    yield
+
+
+@pytest.fixture
+def unique_quit_event_name():
+    """A per-test event name: the real one belongs to the user's running app."""
+    return f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}"
diff --git a/tests/test_app.py b/tests/test_app.py
index 69d3fde..092f99c 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -40,7 +40,7 @@ def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
 
 
 def test_paused_mode_brings_up_a_tray_with_no_listener(
-        tmp_path, model, unique_lock_name, monkeypatch):
+        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
     """`--paused`: the tray runs with no Listener, no mic and no settings file."""
     app = app_helpers.tray_module("app")
     settings_path = tmp_path / "VoiceCommands" / "settings.json"
@@ -70,7 +70,8 @@ def test_paused_mode_brings_up_a_tray_with_no_listener(
     monkeypatch.setattr(app, "TrayIcon", RecordingTray)
 
     paused = app._parse_args(["--paused"]).paused
-    code = app.main(start_listening=not paused, lock_name=unique_lock_name)
+    code = app.main(start_listening=not paused, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name)
 
     assert paused is True
     assert code == 0
@@ -85,7 +86,7 @@ def test_paused_mode_brings_up_a_tray_with_no_listener(
 
 
 def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
-        tmp_path, model, unique_lock_name, monkeypatch):
+        tmp_path, model, unique_lock_name, unique_quit_event_name, monkeypatch):
     """REGRESSION: ITEM05_REG - app.py's own bridge never touches Tk off the main thread.
 
     The REAL `app.main()` builds the window on the main thread, the REAL tray menu
@@ -153,7 +154,8 @@ def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
     monkeypatch.setattr(app, "StatusWindow", RecordingWindow)
     monkeypatch.setattr(app.TrayIcon, "run", run_with_a_worker)
 
-    code = app.main(start_listening=False, lock_name=unique_lock_name)
+    code = app.main(start_listening=False, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name)
 
     assert code == 0
     assert failures == []
@@ -173,7 +175,8 @@ def test_the_app_bridge_queues_every_tray_click_ITEM05_REG(
 
 
 def test_app_main_migrates_the_old_start_bat_vbs(
-        autostart_test_key, tmp_path, unique_lock_name, monkeypatch):
+        autostart_test_key, tmp_path, unique_lock_name, unique_quit_event_name,
+        monkeypatch):
     """app.main() itself moves the old Startup .vbs (the wiring pin).
 
     The migration has exactly ONE production caller: `app.main()` calls
@@ -225,7 +228,8 @@ def test_app_main_migrates_the_old_start_bat_vbs(
     monkeypatch.setattr(app, "AppController", make_controller)
     monkeypatch.setattr(app, "TrayIcon", RecordingTray)
 
-    code = app.main(start_listening=False, lock_name=unique_lock_name)
+    code = app.main(start_listening=False, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name)
 
     assert code == 0
     assert controllers, "app.main() did not build the controller"
diff --git a/tests/test_controller.py b/tests/test_controller.py
index 634bb2c..3857052 100644
--- a/tests/test_controller.py
+++ b/tests/test_controller.py
@@ -115,10 +115,15 @@ def test_unknown_word_warning_reaches_the_tooltip(tmp_path, model):
     controller = app_helpers.make_controller(path, model)
     try:
         controller.start_listener()
-        assert app_helpers.wait_until(lambda: controller.warnings != [])
+        # The `warning` event is queued BEFORE the `listening` event that narrows
+        # command_count to the filtered list (controller.py:577), and the start
+        # already set the RAW count (controller.py:286), so waiting on the warning
+        # alone can observe count 2 (L19). Wait for the values asserted below.
+        assert app_helpers.wait_until(
+            lambda: controller.warnings != []
+            and controller.state == "listening"
+            and controller.command_count == 1)
         assert "zorbulon" in controller.tooltip
-        assert controller.state == "listening"
-        assert controller.command_count == 1
     finally:
         controller.exit()
 
diff --git a/tests/test_lock.py b/tests/test_lock.py
index 918865a..378ec7c 100644
--- a/tests/test_lock.py
+++ b/tests/test_lock.py
@@ -63,14 +63,15 @@ def test_wrapper_exits_0_without_a_listener_when_the_lock_is_held(
 
 
 def test_tray_main_exits_0_without_a_listener_when_the_lock_is_held(
-        tmp_path, unique_lock_name, capsys):
+        tmp_path, unique_lock_name, unique_quit_event_name, capsys):
     """app.main (the tray) takes the same lock first, so no icon, no listener."""
     app = app_helpers.tray_module("app")
     holder = instance_lock.InstanceLock(unique_lock_name)
     assert holder.acquire() is True
     path = tmp_path / "VoiceCommands" / "settings.json"
     try:
-        code = app.main(start_listening=True, lock_name=unique_lock_name)
+        code = app.main(start_listening=True, lock_name=unique_lock_name,
+                        quit_event_name=unique_quit_event_name)
     finally:
         holder.release()
 
@@ -79,7 +80,8 @@ def test_tray_main_exits_0_without_a_listener_when_the_lock_is_held(
     assert not path.exists()
 
 
-def test_tray_main_releases_the_lock_when_setup_fails(unique_lock_name, monkeypatch):
+def test_tray_main_releases_the_lock_when_setup_fails(
+        unique_lock_name, unique_quit_event_name, monkeypatch):
     """A failure after acquire() still releases the lock (app.main's finally)."""
     app = app_helpers.tray_module("app")
 
@@ -89,7 +91,8 @@ def test_tray_main_releases_the_lock_when_setup_fails(unique_lock_name, monkeypa
     monkeypatch.setattr(app, "TrayIcon", boom)
 
     with pytest.raises(RuntimeError, match="tray setup failed"):
-        app.main(start_listening=False, lock_name=unique_lock_name)
+        app.main(start_listening=False, lock_name=unique_lock_name,
+                 quit_event_name=unique_quit_event_name)
 
     probe = instance_lock.InstanceLock(unique_lock_name)
     assert probe.acquire() is True, "the lock outlived a failed startup"
diff --git a/tests/test_quit.py b/tests/test_quit.py
index 0ae156e..9250961 100644
--- a/tests/test_quit.py
+++ b/tests/test_quit.py
@@ -165,3 +165,38 @@ def test_quit_exits_a_running_instance_VC200_REG(
     probe = instance_lock.InstanceLock(unique_lock_name)
     assert probe.acquire() is True, "Exit must release the single-instance lock"
     probe.release()
+
+
+def test_a_test_may_not_touch_the_production_quit_event_VC200B_REG():
+    """REGRESSION: VC200B_REG - no test process may create or open the real event.
+
+    The production event name belongs to the user's running app. A test that holds
+    a handle to it keeps the object alive, so a `--quit` probe never sees it gone
+    and the installer cannot prove the app finished (L46). The suite-wide guard
+    refuses the production name BEFORE the Win32 call. This is the canary: it never
+    signals anything -- if the guard regresses, the call leaves only a handle,
+    which is closed here at once (create/open + close neither signals nor removes
+    the user's event, L42).
+    """
+    import quit_request
+
+    def refused(call):
+        """True when the guard refused `call`; a real handle is closed instead."""
+        try:
+            handle = call()
+        except AssertionError as error:
+            assert "production quit event" in str(error), error
+            return True
+        quit_request.close(handle)     # L42: a regressed guard must not leak it
+        return False
+
+    assert refused(quit_request.create) is True, \
+        "a test may create the user's real quit event"
+    assert refused(lambda: quit_request._open(quit_request.SYNCHRONIZE,
+                                              quit_request.EVENT_NAME)) is True, \
+        "a test may open the user's real quit event"
+    own = quit_request.create(f"Local\\VoiceCommands.Test.Quit.{uuid.uuid4().hex}")
+    try:
+        assert own, "the guard also refused a test-unique event name"
+    finally:
+        quit_request.close(own)
diff --git a/tests/test_self_test.py b/tests/test_self_test.py
index 929ab5d..6c4f523 100644
--- a/tests/test_self_test.py
+++ b/tests/test_self_test.py
@@ -83,7 +83,8 @@ def test_cli_self_test_runs_from_a_foreign_cwd(tmp_path):
     assert (appdata / "VoiceCommands").exists() is False, "it wrote the real APPDATA"
 
 
-def test_self_test_runs_before_the_lock(tmp_path, unique_lock_name, capsys):
+def test_self_test_runs_before_the_lock(
+        tmp_path, unique_lock_name, unique_quit_event_name, capsys):
     """Both lock orders: free, then held by this test -- the self-test never waits.
 
     app.py takes the mutex as its first act; the `--self-test` branch is above it,
@@ -97,6 +98,7 @@ def test_self_test_runs_before_the_lock(tmp_path, unique_lock_name, capsys):
     held_report = tmp_path / "held.txt"
 
     assert app.main(self_test=True, lock_name=unique_lock_name,
+                    quit_event_name=unique_quit_event_name,
                     settings_path=settings_path, report_path=free_report) == 0
     assert_report_ok(free_report.read_text(encoding="utf-8"))
 
@@ -109,6 +111,7 @@ def test_self_test_runs_before_the_lock(tmp_path, unique_lock_name, capsys):
     assert holder.acquire() is True
     try:
         code = app.main(self_test=True, lock_name=unique_lock_name,
+                        quit_event_name=unique_quit_event_name,
                         settings_path=settings_path, report_path=held_report)
     finally:
         holder.release()
```

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `05-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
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
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)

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