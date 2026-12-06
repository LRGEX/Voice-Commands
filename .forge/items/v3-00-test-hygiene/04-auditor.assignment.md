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

ITEM: v3-00 Test hygiene — a leaner, faster suite that still catches every bug it catches today; machine-independent timing budgets
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-06 I19 ("an ever growing set of tests is not the way to go"; a prune run is a full gated item) + I22 ("v3.0 for now")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The suite only grows: 6 → 287 tests over 23 items (ledger Metrics); 23 test files, ~8,700 test lines vs ~6,300 product
lines; one local run 277 s, run ~5x per item. Timing budgets fail on other machines: the release CI measured
`tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk` at 1.06 ms > 1 ms (run 47584971845;
deselected in `.github/workflows/release.yml` only), and `tests/test_mic_picker.py`'s Refresh-click 100 ms budget failed
4/5 runs on a loaded PC (v2-06 11-auditor). Other wall-clock asserts: `tests/test_commands_editor.py:553` (< 0.1 s),
`tests/test_window.py:604` (< 0.2 s) — the investigator lists every one.

WANTED:
1. MEASURE first (investigator): `py -3 -m pytest -q --durations=40` and per-file wall time; the slowest tests and
   fixtures; duplicate tests (same behaviour pinned in several files, copy-paste variants that differ only in data);
   every wall-clock budget assert. Report the numbers, not estimates.
2. FOLD duplicates into parametrized tests or shared fixtures (e.g. one real-model listener fixture reused per module
   instead of a model load per test, if the investigator measures that as a cost).
3. REMOVE a test only with PROOF: for each removed test, a mutation of product code that the removed test caught must
   still fail at least one remaining test — print "mutation applied", the mutation, and the remaining failing test
   name. Never remove a test whose name contains `REG` without that proof. List every removed test with its proof in
   the result.
4. Timing budgets: keep the INTENT (the Tk thread never waits on I/O or the model; level work stays cheap) but make the
   asserts machine-independent: e.g. prove "does not wait" with an event/barrier a worker holds (the Tk call returns
   while the worker is still blocked) instead of a wall-clock bound, or compare against a calibration measured in the
   same run. Any remaining wall-clock bound needs a margin justified by a measurement on this PC AND a slower one (say
   how you emulated slower: e.g. CPU load in parallel).
5. Do NOT change product code (TEST-ONLY). Do NOT weaken a REGRESSION test's failure mode.
6. Targets (report before/after): suite wall time (3 runs each, median), test count, test lines. Goal: wall time down
   by >= 25 % with no lost bug coverage; say honestly if the goal is not reachable and why.

SCOPE: `tests/**` only (conftest, helpers, fixtures included). Not `.github/**` (the Architect removes the deselect).

TESTS / PROOF:
- Every removed or folded test listed with its mutation proof (rule 3).
- Timing: each rewritten budget test fails for the right reason on a mutation that makes the product wait (e.g. a
  `time.sleep(0.5)` inserted in the worker path runs on the Tk thread) — show it.
- Flake check: the full suite 3x green; the rewritten timing tests 20x green with a CPU hog running in parallel
  (e.g. `py -3 -c "while True: pass"` x cores-1), the hog always stopped afterwards.
- REGRESSION (TEST-ONLY): the rewritten level-work test passes on a machine where the old 1 ms bound fails — emulate
  with the CPU hog; the OLD test must fail under the same hog (show both).

OUT OF SCOPE: product code, `.github/**`, `CLAUDE.md`, `.forge/**`, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; never open the real mic, send real keys, play real sound, show a window, or
touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is running
and holds the mutex — never start app.py or the exe in normal mode; never mutation-test a guard that protects the
real system against the real system (L42); a mutation prints that it applied (L48) and is always reverted; run pytest
with `-rf` and report any failing test BY NAME.

## Builder diff (cac11c02e7f042b826b1aa33feea5d373c566f0f..00ad5d587419db19d0dfd5bc16d8c12b8ea29625)

```
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
index 8d71bc8..8078162 100644
--- a/tests/app_helpers.py
+++ b/tests/app_helpers.py
@@ -14,10 +14,12 @@ audio is a plain bytes iterator, so no microphone is opened.
 
 import gc
 import importlib
+import json
 import threading
 import time
 import uuid
 import wave
+from contextlib import contextmanager
 from pathlib import Path
 
 import pytest
@@ -57,6 +59,43 @@ def make_window(controller, root=None, **kwargs):
     return window_module.StatusWindow(controller, root=root, **kwargs)
 
 
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+
+def write_settings(path, commands=None, **extra):
+    """Write a settings.json for a test: the shared ONE_COMMAND unless given."""
+    data = {"commands": ONE_COMMAND if commands is None else commands}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+@contextmanager
+def windows_on(root):
+    """A `windows` fixture body: build real windows on `root`, tear them down.
+
+    `own_root=True` gives one window its own CTk root and exercises the
+    production close() path; every other window shares `root` and is discarded.
+    """
+    made = []
+
+    def build(made_controller, own_root=False, **kwargs):
+        window = make_window(made_controller,
+                             root=None if own_root else root, **kwargs)
+        made.append((window, own_root))
+        return window
+
+    try:
+        yield build
+    finally:
+        for window, own_root in made:
+            if own_root:
+                window.close()
+            else:
+                discard_window(window, root)
+
+
 def make_tray(controller, **kwargs):
     """A real TrayIcon with a name no other test uses.
 
@@ -127,8 +166,14 @@ def never_ending_audio():
         yield silence
 
 
-def wait_until(predicate, timeout=2.0, step=0.01):
-    """True as soon as predicate() does; the last check result otherwise."""
+def wait_until(predicate, timeout=5.0, step=0.01):
+    """True as soon as predicate() does; the last check result otherwise.
+
+    The 5 s default is a FAILURE-path cost only: a satisfied wait returns on the
+    first poll. The old 2 s default was the suite's one real flake on a loaded
+    PC (v2-06 11-auditor: the same test's 0.2 s assert passed while the 2 s wait
+    timed out). Every fast path is unchanged.
+    """
     deadline = time.time() + timeout
     while time.time() < deadline:
         if predicate():
@@ -137,6 +182,30 @@ def wait_until(predicate, timeout=2.0, step=0.01):
     return predicate()
 
 
+def returns_while_blocked(release, call, what="the call", timeout=10.0):
+    """Assert `call()` returns while the worker still holds `release`.
+
+    Machine-independent "does not wait": the worker is blocked on an Event the
+    TEST owns, so a correct caller (which queues the work) returns with the
+    event still unset, however slow or loaded the machine is. A caller that
+    joins the worker inline cannot return until the event is set.
+
+    `timeout` is a WATCHDOG for the failing case only: it sets the event after
+    10 s so a joining caller returns and the assertion fails instead of hanging
+    the suite. On the passing path the watchdog is cancelled and the event is
+    left for the test to release (a positive control must still complete).
+    """
+    watchdog = threading.Timer(timeout, release.set)
+    watchdog.daemon = True
+    watchdog.start()
+    try:
+        call()
+        returned = not release.is_set()
+    finally:
+        watchdog.cancel()
+    assert returned, f"{what} blocked until the worker was released"
+
+
 def listener_threads():
     """The app's live listener threads (named in controller.py so tests can count)."""
     return [thread for thread in threading.enumerate()
diff --git a/tests/test_activity.py b/tests/test_activity.py
index d6b2ee6..b45d2a9 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -13,6 +13,7 @@ module-level import, so the regression test below still runs on the pre-fix tree
 at all, which fails as an assertion -- never as a load error (L18).
 """
 
+import json
 import queue
 import re
 import threading
@@ -31,11 +32,7 @@ MIC_WARNING = "microphone 'Headset' not found, using the Windows default"
 PHRASE_WAV_SECONDS = 44160 / 16000
 
 
-def write_settings(path, commands):
-    import json
-
-    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 class Sender:
@@ -85,20 +82,8 @@ def controller(tmp_path, model):
 
 @pytest.fixture
 def windows(shared_root):
-    made = []
-
-    def build(made_controller, own_root=False, **kwargs):
-        window = app_helpers.make_window(
-            made_controller, root=None if own_root else shared_root, **kwargs)
-        made.append((window, own_root))
-        return window
-
-    yield build
-    for window, own_root in made:
-        if own_root:
-            window.close()
-        else:
-            app_helpers.discard_window(window, shared_root)
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
 
 
 def drained(window, predicate, timeout=10.0):
@@ -159,26 +144,55 @@ def test_the_rate_cap_counts_audio_frames_not_chunks(model):
     assert len(levels) < len(small), "one level per chunk: the cap did nothing"
 
 
-def test_the_level_work_is_under_a_millisecond_per_chunk():
-    """The RMS of one real 8000-frame chunk costs well under the 1 ms budget.
+def test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk(model):
+    """The level RMS stays cheap FOR THIS MACHINE: a ratio, not a wall clock.
+
+    The old absolute bound was 1 ms for the stdlib RMS of one real 8000-frame
+    chunk. It failed at 1.154 ms under 31 CPU hogs on this PC and at 1.06 ms on
+    the release CI, without the work getting worse. The machine-independent
+    intent is the SHARE of a recognizer chunk, measured in the SAME run: here
+    the level median is 0.566 ms against 8.05 ms in `KaldiRecognizer.
+    AcceptWaveform` (7.0 %) idle, and 0.866 ms against 12.32 ms (7.0 %) under
+    31 CPU hogs. A slower machine moves both numbers together.
 
-    The WORST case is asserted: a min-only bound passes a regression whose mean
-    crosses the budget while one fast run stays under it.
+    Both a median ratio and a loose absolute sanity bound (50 ms) are asserted:
+    the ratio is the budget, the absolute bound catches a runaway that also
+    slows the recognizer enough to hide inside the ratio.
     """
     listener = app_helpers.tray_module("listener")
     chunk = next(iter(wav_chunks("phrase.wav")))
     assert len(chunk) == 16000              # 8000 int16 samples, the mic block
+    grammar = json.dumps([PHRASE, "[unk]"])
 
-    timings = []
+    def median(values):
+        ordered = sorted(values)
+        return ordered[len(ordered) // 2]
+
+    level_times = []
+    recognizer_times = []
     for _ in range(10):
         started = time.perf_counter()
         level = listener.input_level(chunk)
-        timings.append(time.perf_counter() - started)
+        level_times.append(time.perf_counter() - started)
+
+        recognizer = listener.KaldiRecognizer(model, 16000, grammar)
+        started = time.perf_counter()
+        recognizer.AcceptWaveform(chunk)
+        recognizer_times.append(time.perf_counter() - started)
+
+    level_median = median(level_times)
+    recognizer_median = median(recognizer_times)
+    share = level_median / recognizer_median
+    print(f"\nlevel work: median {level_median * 1000:.3f} ms, "
+          f"recognizer chunk median {recognizer_median * 1000:.2f} ms, "
+          f"share {share:.1%}, worst level {max(level_times) * 1000:.2f} ms")
 
     assert 0.0 < level < 1.0
-    assert max(timings) < 0.001, f"level work took {max(timings) * 1000:.2f} ms"
-    assert sum(timings) / len(timings) < 0.001, (
-        f"level work averaged {sum(timings) / len(timings) * 1000:.2f} ms")
+    assert share < 0.10, (
+        f"level work is {share:.1%} of a recognizer chunk "
+        f"({level_median * 1000:.3f} ms vs {recognizer_median * 1000:.2f} ms)")
+    assert max(level_times) < 0.050, (
+        f"worst level tick {max(level_times) * 1000:.2f} ms")
 
 
 # ---- the controller keeps the latest level, and never notifies ------------
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index 43fd172..49705df 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -67,17 +67,8 @@ def cards_root():
 
 @pytest.fixture
 def windows(cards_root):
-    made = []
-
-    def build(made_controller, **kwargs):
-        window = app_helpers.make_window(made_controller, root=cards_root,
-                                         **kwargs)
-        made.append(window)
-        return window
-
-    yield build
-    for window in made:
-        app_helpers.discard_window(window, cards_root)
+    with app_helpers.windows_on(cards_root) as build:
+        yield build
 
 
 def widgets_module():
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index e2155b4..6ace9ee 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -33,11 +33,7 @@ HISTORY_WAIT = 20.0   # a 5 s fixture decodes faster than real time, then a rest
 GAP_BLOCKS = 10       # 1 s of silence: the utterance boundary between two fixtures
 
 
-def write_settings(path, commands, **extra):
-    data = {"commands": commands}
-    data.update(extra)
-    path.write_text(json.dumps(data), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 def written(path):
@@ -79,16 +75,8 @@ def editor_root():
 @pytest.fixture
 def windows(editor_root):
     """Build real windows on the shared root and tear their rows down afterwards."""
-    made = []
-
-    def build(made_controller, **kwargs):
-        window = app_helpers.make_window(made_controller, root=editor_root, **kwargs)
-        made.append(window)
-        return window
-
-    yield build
-    for window in made:
-        app_helpers.discard_window(window, editor_root)
+    with app_helpers.windows_on(editor_root) as build:
+        yield build
 
 
 # ---- the regression: add a second command through the form ----------------
@@ -335,7 +323,12 @@ def test_save_stays_disabled_while_the_model_cannot_be_loaded(tmp_path, windows)
 # ---- restart safety -------------------------------------------------------
 
 def test_ten_fast_saves_never_leave_two_listeners(tmp_path, model, windows):
-    """Ten appliest in a row while listening: exactly one listener thread all along."""
+    """Ten appliest in a row while listening: exactly one listener all along.
+
+    The 10->3 cut was rejected: the second-click-applies mutation passed 10/10
+    with three cycles (no cycle saw the queued apply), so the ten-cycle stress
+    stays (Gate 1 note 4).
+    """
     path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
@@ -498,16 +491,20 @@ class SlowModel:
     measure "ONE model built" without holding a second 121 MB copy.
     """
 
-    def __init__(self, model, delay=0.5):
+    def __init__(self, model, delay=0.5, release=None):
         self.model = model
         self.delay = delay
+        self.release = release
         self.calls = []
         self.started = threading.Event()
 
     def __call__(self, model_path):
         self.calls.append(model_path)
         self.started.set()
-        time.sleep(self.delay)
+        if self.release is not None:
+            self.release.wait()          # the TEST decides when the load ends
+        else:
+            time.sleep(self.delay)
         return self.model
 
 
@@ -535,7 +532,8 @@ def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model
     thread and `Model(...)` constructed twice.
     """
     controller_module = app_helpers.tray_module("controller")
-    slow = SlowModel(model)
+    release = threading.Event()
+    slow = SlowModel(model, release=release)
     monkeypatch.setattr(controller_module, "Model", slow)
     path = write_settings(tmp_path / "settings.json", ONE_COMMAND)
     controller = plain_controller(controller_module, path, model)
@@ -545,16 +543,21 @@ def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model
                                    name="vcv-start", daemon=True)
         starter.start()
         assert slow.started.wait(10.0), "the start never began its model load"
+        assert not release.is_set()
 
-        began = time.perf_counter()          # high resolution on Windows
-        controller.ensure_editor_ready()      # what the Commands tab calls (window.py)
-        elapsed = time.perf_counter() - began
-
-        assert elapsed < 0.1, f"the Tk thread waited {elapsed * 1000:.0f} ms " \
-                              "for a model load that was already running"
+        # The worker is BLOCKED on the load, so a caller that queued the work
+        # returns; one that joined it would only return once released (watchdog).
+        app_helpers.returns_while_blocked(
+            release, controller.ensure_editor_ready,
+            what="the Commands tab waited for a model load that was already running")
         assert len(slow.calls) == 1, slow.calls      # never a second Model
-        editor_helpers.open_commands(window)         # the real user path
+        app_helpers.returns_while_blocked(
+            release, lambda: editor_helpers.open_commands(window),
+            what="opening the Commands tab waited for the model load")
         assert len(slow.calls) == 1, slow.calls
+
+        # positive control: releasing the load lets the start finish normally
+        release.set()
         starter.join(10.0)
         assert controller.model is model             # the editor's model
         assert app_helpers.wait_until(lambda: controller.listening, timeout=10.0)
@@ -564,6 +567,7 @@ def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model
         assert window.phrase_problem_label.cget("text") == \
             "All words known to the speech model"
     finally:
+        release.set()
         controller.exit()
 
 
diff --git a/tests/test_listener.py b/tests/test_listener.py
index 30ff689..27c94d5 100644
--- a/tests/test_listener.py
+++ b/tests/test_listener.py
@@ -118,7 +118,12 @@ def test_low_confidence_ignored(model):
 
 
 def test_stop_ends_loop_and_emits_stopped(model):
-    """A source that never delivers a chunk: only the timed read plus the stop event can end it."""
+    """A source that never delivers a chunk: only the timed read plus the stop event can end it.
+
+    Kept wall-clock budget (2 s): the read's own timeout is 10 s. Measured 0.210 s
+    idle and 0.238 s under 31 CPU hogs (cores-1), so the bound is ~8x the worst
+    measured value -- it only catches a stop that waits for the full read.
+    """
     release = threading.Event()
 
     def silent_source():
@@ -140,6 +145,7 @@ def test_stop_ends_loop_and_emits_stopped(model):
     elapsed = time.time() - stopped_at
     release.set()
 
+    print(f"\nstop wait: {elapsed:.3f} s from a source blocked in a 10 s read")
     assert still_running is False
     assert elapsed < 2
     seen = kinds(drain(events))
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 837bb8b..72f05b9 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -130,11 +130,7 @@ def pick(window, value):
 
 # ---- files ----------------------------------------------------------------
 
-def write_settings(path, **extra):
-    data = {"commands": ONE_COMMAND}
-    data.update(extra)
-    path.write_text(json.dumps(data), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 def written(path):
@@ -297,16 +293,8 @@ def mic_root():
 
 @pytest.fixture
 def windows(mic_root):
-    made = []
-
-    def build(made_controller, **kwargs):
-        window = app_helpers.make_window(made_controller, root=mic_root, **kwargs)
-        made.append(window)
-        return window
-
-    yield build
-    for window in made:
-        app_helpers.discard_window(window, mic_root)
+    with app_helpers.windows_on(mic_root) as build:
+        yield build
 
 
 def test_the_picker_lists_the_default_and_every_input_name_once(tmp_path, model,
@@ -497,8 +485,26 @@ def test_a_phraseless_warning_reaches_the_status_tab_and_the_tooltip(tmp_path,
         controller.exit()
 
 
-def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, windows):
-    """Refresh re-initializes PortAudio with the listener stopped, on a worker."""
+def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, windows,
+                                                          monkeypatch):
+    """Refresh re-initializes PortAudio with the listener stopped, on a worker.
+
+    Machine-independent: the re-init is held on an Event the test owns, so the
+    click and a drain must return while the worker is still inside it. The old
+    100 ms budget flaked 4/5 runs on a loaded PC (v2-06 11-auditor) for work
+    that is not on the Tk thread; the barrier measures that intent directly.
+    """
+    release = threading.Event()
+    reinitializing = threading.Event()
+    real_reinitialize = controller_module.reinitialize_audio
+
+    def blocked_reinitialize():
+        reinitializing.set()
+        release.wait()
+        real_reinitialize()
+
+    monkeypatch.setattr(controller_module, "reinitialize_audio",
+                        blocked_reinitialize)
     path = write_settings(tmp_path / "settings.json")
     controller = make_controller(path, model)
     window = windows(controller)
@@ -510,21 +516,23 @@ def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, wind
             lambda: len(app_helpers.listener_threads()) == 1)
         window.drain()      # the first paint (new rows) is the window's, not Refresh's
 
-        began = time.perf_counter()
-        window.refresh_microphones_clicked()
-        click_ms = (time.perf_counter() - began) * 1000
+        app_helpers.returns_while_blocked(
+            release, window.refresh_microphones_clicked,
+            what="the Refresh click blocked Tk on the device re-init")
+        assert reinitializing.wait(10.0), "the refresh never reached PortAudio"
+        assert window.refreshing is True
+        app_helpers.returns_while_blocked(
+            release, window.drain,
+            what="a drain blocked Tk on the device refresh")
+        assert window.refreshing is True
 
-        longest = [0.0]
+        release.set()                          # positive control: it still finishes
 
         def refreshed():
-            started = time.perf_counter()
             window.drain()
-            longest[0] = max(longest[0], (time.perf_counter() - started) * 1000)
             return window.refreshing is False
 
         assert app_helpers.wait_until(refreshed, timeout=15.0, step=0.02)
-        assert click_ms < 100, f"the Refresh click blocked the Tk thread {click_ms:.0f} ms"
-        assert longest[0] < 100, f"a drain blocked the Tk thread {longest[0]:.0f} ms"
         # The _terminate()/_initialize() pair itself is pinned by a call count in
         # test_refresh_terminates_and_reinitializes_portaudio_once below: the
         # global counter is 1 again whether or not the pair ran.
@@ -560,6 +568,8 @@ def test_the_first_device_read_is_cheap_in_a_fresh_process():
 
     `import listener` pays sounddevice's Pa_Initialize (pre-existing, at app
     start); the read itself is what must be cheap, so it is timed here first.
+    Kept budget measured 0.2 ms idle and 0.1 ms under 31 CPU hogs (cores-1): the
+    100 ms bound only catches a real device enumeration on the Tk thread.
     """
     script = (
         "import time\n"
@@ -573,6 +583,7 @@ def test_the_first_device_read_is_cheap_in_a_fresh_process():
 
     assert done.returncode == 0, "a fresh process could not read the devices"
     cold_ms = float(done.stdout.strip().splitlines()[-1])
+    print(f"\ncold device read: {cold_ms:.1f} ms")
     assert cold_ms < 100, f"a cold device read took {cold_ms:.0f} ms"
 
 
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index db40061..5477564 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -29,11 +29,7 @@ SETTINGS_API = ("mic_menu", "mic_refresh_button", "settings_level_bar",
                 "setting_rows", "theme_selector", "autostart_switch")
 
 
-def write_settings(path, commands=None, **extra):
-    data = {"commands": ONE_COMMAND if commands is None else commands}
-    data.update(extra)
-    path.write_text(json.dumps(data), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 def written(path):
@@ -50,17 +46,22 @@ def require_settings(window):
 class RecordingSoundPlayer:
     """The injected player (L27): records the thread and can sleep or refuse."""
 
-    def __init__(self, sleep=0.0, error=None):
+    def __init__(self, sleep=0.0, error=None, block=None):
         self.calls = 0
         self.threads = []
         self.sleep = sleep
         self.error = error
+        self.block = block
+        self.finished = threading.Event()
 
     def play_click(self):
         self.calls += 1
         self.threads.append(threading.current_thread().name)
+        if self.block is not None:
+            self.block.wait()
         if self.sleep:
             time.sleep(self.sleep)
+        self.finished.set()
         if self.error is not None:
             raise self.error
 
@@ -79,17 +80,8 @@ def settings_root():
 
 @pytest.fixture
 def windows(settings_root):
-    made = []
-
-    def build(made_controller, **kwargs):
-        window = app_helpers.make_window(made_controller, root=settings_root,
-                                         **kwargs)
-        made.append(window)
-        return window
-
-    yield build
-    for window in made:
-        app_helpers.discard_window(window, settings_root)
+    with app_helpers.windows_on(settings_root) as build:
+        yield build
 
 
 # ---- the three cards -----------------------------------------------------
@@ -293,10 +285,16 @@ def test_a_failed_sound_test_explains_itself_in_the_sound_notice(
 
 def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
                                                           windows):
-    """A 1 s player: the press returns at once and Tk keeps painting."""
+    """A blocking player: the press returns while the cue still runs on Tk-free.
+
+    Machine-independent: the player is held on an Event the test owns, so the
+    press must return with the cue still blocked. The old 0.25 s budget against
+    a 1 s sleep measured the same thing, but as a wall-clock bet.
+    """
+    release = threading.Event()
     path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
     controller = app_helpers.make_controller(path, model)
-    player = RecordingSoundPlayer(sleep=1.0)
+    player = RecordingSoundPlayer(block=release)
     controller.use_sound_player(player)
     window = windows(controller)
     try:
@@ -304,16 +302,18 @@ def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
         open_settings_tab(window)
         window.drain()
 
-        started = time.monotonic()
-        window._on_sound_test()
-        elapsed = time.monotonic() - started
-
-        assert elapsed < 0.25, f"the press waited {elapsed:.2f}s on Tk"
+        app_helpers.returns_while_blocked(
+            release, window._on_sound_test,
+            what="the Test press blocked Tk on the player")
         assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5)
         assert player.threads == ["vcv-sound"]
         window.drain()                           # Tk is still usable meanwhile
         assert window.sound_test_button.cget("text") == "Test"
+
+        release.set()                            # positive control: the cue ends
+        assert player.finished.wait(5.0), "the released cue never finished"
     finally:
+        release.set()
         controller.exit()
 
 
diff --git a/tests/test_smooth_meter.py b/tests/test_smooth_meter.py
index 9b891f7..04b4af7 100644
--- a/tests/test_smooth_meter.py
+++ b/tests/test_smooth_meter.py
@@ -387,7 +387,14 @@ def test_no_meter_timer_chain_while_hidden_or_on_another_tab(meter, monkeypatch)
 
 
 def test_the_meter_tick_costs_under_the_budget(meter, monkeypatch):
-    """One meter tick that REPAINTS: measured median < 10 ms, worst < 50 ms."""
+    """One meter tick that REPAINTS: measured median < 10 ms, worst < 50 ms.
+
+    Kept wall-clock budgets: a Tk paint has no event barrier that means the same
+    thing. Measured idle median 3.829 / worst 6.910 ms, under 31 CPU hogs
+    (cores-1) median 1.952 / worst 2.890 ms. The worst case stays asserted: 20
+    hog runs were green (no flake), so Gate 1 note 3 keeps the worst bound
+    instead of p90.
+    """
     window_module = app_helpers.tray_module("window")
     window, controller = meter
     # A clock that advances one drain tick per render, so every call repaints
diff --git a/tests/test_sound.py b/tests/test_sound.py
index afbbb65..33a7184 100644
--- a/tests/test_sound.py
+++ b/tests/test_sound.py
@@ -15,7 +15,6 @@ run it on its own thread. The sleeping-player test measures that.
 """
 
 import array
-import json
 import threading
 import time
 import wave
@@ -29,11 +28,7 @@ ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
 
 
-def write_settings(path, **extra):
-    data = {"commands": ONE_COMMAND}
-    data.update(extra)
-    path.write_text(json.dumps(data), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 def make_controller(path, model, fixture):
@@ -54,12 +49,15 @@ def make_controller(path, model, fixture):
 class RecordingPlayer:
     """The injected player: records the thread it ran on, never plays a sound."""
 
-    def __init__(self, sleep=0.0):
+    def __init__(self, sleep=0.0, block=None):
         self.calls = []
         self.sleep = sleep
+        self.block = block
 
     def play_click(self):
         self.calls.append(threading.current_thread().name)
+        if self.block is not None:
+            self.block.wait()
         if self.sleep:
             time.sleep(self.sleep)
 
@@ -75,12 +73,12 @@ class ExplodingPlayer:
         raise RuntimeError("no sound device")
 
 
-def record(controller, sleep=0.0):
+def record(controller, sleep=0.0, block=None):
     """Install the recording player, or fail as a plain assertion (L18)."""
     seam = getattr(controller, "use_sound_player", None)
     if seam is None:
         pytest.fail("sound on trigger is not built yet", pytrace=False)
-    player = RecordingPlayer(sleep)
+    player = RecordingPlayer(sleep, block=block)
     seam(player)
     return player
 
@@ -163,29 +161,36 @@ def test_an_ignored_event_plays_nothing(tmp_path, model):
         controller.exit()
 
 
-def test_a_sleeping_player_does_not_delay_the_next_recognition(tmp_path, model):
-    """A 2 s blocking player runs on `vcv-sound`; the listener moves on at once.
+def test_a_blocked_player_does_not_delay_the_next_recognition(tmp_path, model):
+    """A player held on an Event runs on `vcv-sound`; the listener moves on.
 
-    The two results of `phrase_twice.wav` (a fire, then the cooldown repeat) are
-    recorded with `time.time()`; if the click ran on the recognition path the
-    second entry would trail the first by the player's 2 s sleep. Measured here:
-    0.06 s apart with the sleeping player.
+    Machine-independent: the first fire's player is blocked on an Event the
+    TEST owns. If the click ran on the recognition path the second result of
+    `phrase_twice.wav` (the cooldown repeat) could not be recorded until the
+    test released the player; a correct controller records it while the player
+    is still blocked. The old version compared the two history timestamps with
+    a 0.5 s bound against a 2 s sleeping player.
     """
+    release = threading.Event()
     path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
     controller = make_controller(path, model, "phrase_twice.wav")
-    player = record(controller, sleep=2.0)
+    player = record(controller, block=release)
     try:
         assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: bool(player.calls), timeout=10), (
+            "the fired command never reached the player")
+        assert not release.is_set()
+        # The player is still blocked here: the second result must land anyway.
         assert app_helpers.wait_until(lambda: len(controller.history) >= 2,
-                                      timeout=10)
+                                      timeout=10), (
+            "the next result waited for the blocked sound")
+        assert not release.is_set(), "the player was released before the assert"
         entries = list(controller.history)
         assert entries[0]["outcome"] == "fired"
         assert entries[1]["outcome"].startswith("ignored")
-        gap = entries[1]["time"] - entries[0]["time"]
-        assert gap < 0.5, f"the next result waited {gap:.2f}s for the sound"
-        assert app_helpers.wait_until(lambda: bool(player.calls))
         assert player.calls == ["vcv-sound"]
     finally:
+        release.set()
         controller.exit()
 
 
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 6279db7..5848248 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -98,20 +98,8 @@ def shared_root():
 
 @pytest.fixture
 def windows(shared_root):
-    made = []
-
-    def build(made_controller, own_root=False, **kwargs):
-        window = app_helpers.make_window(
-            made_controller, root=None if own_root else shared_root, **kwargs)
-        made.append((window, own_root))
-        return window
-
-    yield build
-    for window, own_root in made:
-        if own_root:
-            window.close()
-        else:
-            app_helpers.discard_window(window, shared_root)
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
 
 
 @pytest.fixture(autouse=True)
diff --git a/tests/test_window.py b/tests/test_window.py
index a86dd4c..e2e4bba 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -21,7 +21,6 @@ as a load error. Measure facts this file pins down:
   the window manager runs; `root.tk.call(name)` runs the close handler.
 """
 
-import json
 import re
 import sys
 import threading
@@ -43,9 +42,7 @@ TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                                "min_confidence": 0.9, "cooldown_sec": 3}]
 
 
-def write_settings(path, commands):
-    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
-    return path
+write_settings = app_helpers.write_settings
 
 
 @pytest.fixture
@@ -64,20 +61,8 @@ def shared_root():
 @pytest.fixture
 def windows(shared_root):
     """Build windows on the shared root; `own_root=True` gives one its own root."""
-    made = []
-
-    def build(made_controller, own_root=False, **kwargs):
-        window = app_helpers.make_window(
-            made_controller, root=None if own_root else shared_root, **kwargs)
-        made.append((window, own_root))
-        return window
-
-    yield build
-    for window, own_root in made:
-        if own_root:
-            window.close()
-        else:
-            app_helpers.discard_window(window, shared_root)
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
 
 
 def make_controller(tmp_path, model, settings, chunks):
@@ -343,16 +328,36 @@ def test_status_agrees_after_an_error(tmp_path, model, windows):
         controller.exit()
 
 
-def test_the_switch_click_returns_at_once_and_follows_the_state(controller, windows):
-    """The switch toggles on a worker thread: the Tk main thread never waits (<=0.2s)."""
+def test_the_switch_click_returns_at_once_and_follows_the_state(controller, windows,
+                                                                monkeypatch):
+    """The switch toggles on a worker thread: the Tk main thread never waits.
+
+    Machine-independent: the controller's toggle is held on an Event the test
+    owns, so the click must return while the worker is still blocked. The old
+    0.2 s bound measured 1-8 ms here, but on a loaded PC it is a wall-clock
+    bet on someone else's scheduler. The positive control releases the toggle
+    and asserts the state still follows.
+    """
+    real_toggle = controller.toggle
+    toggling = threading.Event()
+    release = threading.Event()
+
+    def blocked_toggle():
+        toggling.set()
+        release.wait()
+        return real_toggle()
+
+    monkeypatch.setattr(controller, "toggle", blocked_toggle)
     window = windows(controller)
     window.drain()
 
-    started = time.perf_counter()
-    window.listening_switch.toggle()          # what a real click runs
-    elapsed = time.perf_counter() - started
+    app_helpers.returns_while_blocked(
+        release, window.listening_switch.toggle,     # what a real click runs
+        what="the switch click blocked Tk on the toggle")
+    assert toggling.wait(10.0), "the click never started the toggle worker"
+    assert controller.listening is False, "the toggle ran on the Tk thread"
 
-    assert elapsed < 0.2, f"the switch blocked Tk for {elapsed:.3f}s"
+    release.set()                            # positive control: it still toggles
     assert app_helpers.wait_until(lambda: controller.listening)
     assert settle(window, controller)
     assert window.listening_switch.get() == 1
@@ -489,7 +494,12 @@ def test_the_close_button_hides_the_window_and_keeps_listening(controller, windo
 
 
 def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, windows):
-    """Exit: on_exit runs on the main thread, all threads are gone within 3 s."""
+    """Exit: on_exit runs on the main thread, all threads are gone within 3 s.
+
+    Kept wall-clock budget: this is a real join of the listener and the
+    dispatcher, so there is no event barrier to hold. Measured 1.507 s idle and
+    0.562 s under 31 CPU hogs (cores-1); the worst is ~2x under the bound.
+    """
     ended = []
     # Its OWN root: this test exercises the production close()/destroy path.
     window = windows(controller, own_root=True,
@@ -505,6 +515,7 @@ def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, wi
     window.drain()
     elapsed = time.perf_counter() - started
 
+    print(f"\nexit request: {elapsed:.3f} s")
     assert ended == ["exit"]
     assert elapsed < 3.0, f"exit took {elapsed:.2f}s"
     assert controller.listening is False
@@ -599,9 +610,22 @@ def test_the_autostart_switch_follows_the_registry_both_ways(
         assert window.autostart_switch.get() == 0
         assert window.autostart_reason_label.cget("text") == ""
 
-        started = time.perf_counter()
-        window.autostart_switch.toggle()          # what a real click runs
-        assert time.perf_counter() - started < 0.2, "the write blocked Tk"
+        real_set = controller.set_autostart
+        writing = threading.Event()
+        release = threading.Event()
+
+        def blocked_set(wanted):
+            writing.set()
+            release.wait()
+            return real_set(wanted)
+
+        monkeypatch.setattr(controller, "set_autostart", blocked_set)
+        app_helpers.returns_while_blocked(
+            release, window.autostart_switch.toggle,     # what a real click runs
+            what="the autostart write blocked Tk")
+        assert writing.wait(10.0), "the click never started the write worker"
+        assert controller.autostart_enabled is False, "the write ran on the Tk thread"
+        release.set()                            # positive control: it still writes
 
         def on():
             window.drain()
```

## Gate 1 decision (Architect)

APPROVE — accept the honest ~10-15 % wall-time cut inside `tests/**`; no pytest-xdist in this item.

1. **xdist:** keep it out of this item. Roles never install software, and the item is `tests/**` only. The Architect logs xdist in the backlog as a separate decision.
2. **Missing budgets:** handle `test_window.py:509` and `test_smooth_meter.py:418` too. Keep each bound and write its measured margin in the docstring, idle and under the CPU hog.
3. **`smooth_meter:419`:** keep the worst-case bound. Change it to p90 only if 20 hog runs show that the worst case flakes. Report those numbers.
4. **`ten_fast_saves`:** before you cut it from 10 to 3 cycles, show a mutation proof. Use the mutation that lets a second click queue another apply, or that starts a second listener. It must fail with 3 cycles in 10 of 10 tries. If it does not, keep 10 cycles.
5. **Barrier rewrites:** add a positive control to each test: the work finishes after the release. Run one Tk-thread mutation per test. Print "mutation applied" and the mutation, then revert. At the end, `git diff -- . ':!tests'` must be empty.
6. **Wall-clock bounds you keep** (`listener:144`, `quit:61`, `mic_picker:576`, `window:509`, `smooth_meter:418`): measure each margin idle and under the hog. Write both numbers in the docstring.
7. **Level ratio test:** print both medians and the ratio. Show that the old test fails under the hog and the new test passes under the same hog. Give the new test id under DOCS FOR ARCHITECT, so the Architect can remove the `--deselect` in `release.yml`.
8. **Helper move** (`write_settings`, the `windows` fixture, `make_window` into `app_helpers`): change no behaviour. The case count stays 289, and no test is removed.
9. **Report:** give the before and after suite wall time (median of 3 runs), the test count and the test lines. Run each rewritten test 20 times under the hog, and stop the hog afterwards. Run pytest with `-rf` and name any failed test.

Recommendation: let the builder start now with these 9 notes. Consider pytest-xdist later as its own Architect item.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)
  A silent cue is not an error: `PlaySound(SND_MEMORY)` returns OK for a 30 ms cue nobody hears. Gate cues on
  measurables (>= 120 ms, RMS vs a known-heard tone, raised-cosine edges) and confirm by ear. (v2-07)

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