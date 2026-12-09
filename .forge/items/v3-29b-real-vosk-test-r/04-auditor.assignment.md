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

ITEM: v3-29b-real-vosk-test-r (re-run of v3-29b-real-vosk-test) — v3-29b-real-vosk-test — the v3-29 model-path tests use the REAL Vosk model (hold the timing only), not a pure fake
TIER: 1
KIND: code
TEST-ONLY: true
ARCHITECT NOTE: v3-29b escalated on an Architect item error (a tests-only change was filed as Tier 0, so fail-before could
  not fail). Re-run as Tier 1 + TEST-ONLY (R20): the builder ends with `REGRESSION: none (test-only fix)`. The record
  commit `dfd108c` on `escalated/v3-29b-real-vosk-test` may be reused; judge it fresh. No PRE-FIX (the product code is right).
USER-SPEC: user "ok run v3-29b" 2026-12-09 (tests touching the model use the real Vosk model; only timing may be controlled)
TEST-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py

SYMPTOM (Architect item error in v3-29, measured 2026-12-09):
1. `tests/test_model_path_reuse.py` replaces `controller.Model` with a pure fake (tagged objects, no Vosk). The v3-29 item
   asked for it on a wrong cost assumption: one real `vosk.Model('vosk-model-small-en-us-0.15')` load measures 0.54 s here.
2. The project pattern is a wrapper over the REAL model: `SlowModel` (`tests/test_commands_editor.py:495`, holds the load on
   an Event) and `FlakyModel` (`:627`, fails once). The v3-29 tests must follow it.

EXPECTED:
1. Every test in `tests/test_model_path_reuse.py` loads the REAL Vosk model through a wrapper that records the path it was
   called with and may hold the call on a `threading.Event` (no sleeps, no fixed-ms waits). Tell path A from path B by the
   recorded path, or by two path strings for the same model folder (e.g. relative and absolute via
   `listener.resolve_model_path` / `model_locator`), never by a fake object.
2. The same behaviours stay proven as today (same-path reuse = one load; different path retargets and the stored model is
   for the NEW path; stale error discarded; `_ANY_MODEL` adoption; `_load_model` returns the caller's path). Keep the
   `V329REG` regression test and its token on that ONE test.
3. Each assertion that a stored model belongs to a path checks it against the real load for that path (e.g. the wrapper's
   returned object for that call), so a stale model would still fail the test.
4. File time stays <= ~10 s (measure and report it).

SCOPE (tests only; no product code): tests/test_model_path_reuse.py. A shared wrapper may move into
`tests/app_helpers.py` only if `test_commands_editor.py` keeps working unchanged. Do NOT touch controller.py or any
product file, CLAUDE.md, or .forge/**.

RE-RUN (created by `run.ts rerun`): re-run of v3-29b-real-vosk-test, escalated — test cannot fail (REGRESSION-CMD passed at the pre-fix commit 3e972854)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): (none recorded)
The builder may reuse the record code; the auditors judge it fresh.

## Builder diff (f4a4abbd1d5a8ef58b8f43934e625fddd3ee0315..be7142638b02479b3895c7208ed73e1f06fac4eb)

```
diff --git a/tests/test_model_path_reuse.py b/tests/test_model_path_reuse.py
index 029a880..55c987e 100644
--- a/tests/test_model_path_reuse.py
+++ b/tests/test_model_path_reuse.py
@@ -2,47 +2,60 @@
 
 The controller keeps one model load at a time (`_model_thread`), and a request
 for a DIFFERENT path used to get the running load of the first path: the caller
-waited for B and then held A (v1-01a edge, v3-29). These tests use a fake
-`controller.Model` factory (a distinct object per path, tagged with it) so a
-load can be held open by the test and no real Vosk model is built here.
+waited for B and then held A (v1-01a edge, v3-29). These tests run the REAL Vosk
+model behind `RealModelLoad`: it records the path every load was asked for, may
+hold a load on the test's Event (no sleeps, no fixed waits), and keeps the model
+object it really built. A and B are two path strings for the ONE model folder
+(the absolute path, and the same path with a trailing separator), so a test can
+tell them apart by the recorded path and prove the stored model is the object
+the load for THAT path returned -- never a fake tag.
 """
 
+import os
 import threading
-import types
 
 import app_helpers
+import model_locator
+from listener import MODEL_PATH
 
 
-class FakeModelFactory:
-    """A fake `controller.Model`: one tagged object per path, block/fail per path.
+BASE = str(model_locator.model_path(MODEL_PATH))
+PATH_A = BASE
+PATH_B = BASE + os.sep
 
-    `blocking` paths wait on the test's Event, so a load can be kept in flight.
-    `failure` paths raise that message instead of returning a model. Every call
-    is recorded, so a test can count how many loads (and which paths) ran.
+
+class RealModelLoad:
+    """A `controller.Model` that really loads the model, recording and holding.
+
+    `__call__` records the path, sets `started[path]` and -- for a `blocking`
+    path -- waits on the test's Event before it builds the REAL model with the
+    captured factory. The built object is appended to `loaded`, so a test can
+    assert a stored model IS the load for its path (a stale model fails).
     """
 
-    def __init__(self):
+    def __init__(self, real_model):
+        self._real_model = real_model
         self.calls = []
+        self.loaded = []
+        self.blocking = set()
         self.started = {}
         self.released = {}
-        self.blocking = set()
-        self.failure = {}
         self._lock = threading.Lock()
 
-    def _event(self, table, path):
-        with self._lock:
-            return table.setdefault(path, threading.Event())
-
     def __call__(self, path):
         with self._lock:
             self.calls.append(path)
         self._event(self.started, path).set()
         if path in self.blocking:
             self._event(self.released, path).wait(10.0)
-        message = self.failure.get(path)
-        if message is not None:
-            raise RuntimeError(message)
-        return types.SimpleNamespace(tag=path)
+        model = self._real_model(path)      # the real load for THIS path
+        with self._lock:
+            self.loaded.append(model)
+        return model
+
+    def _event(self, table, path):
+        with self._lock:
+            return table.setdefault(path, threading.Event())
 
     def release(self, path):
         self._event(self.released, path).set()
@@ -53,12 +66,12 @@ class FakeModelFactory:
 
 
 def make_controller(controller_module, tmp_path, monkeypatch):
-    """A real controller whose `Model` is the fake; the caller closes it."""
-    fake = FakeModelFactory()
-    monkeypatch.setattr(controller_module, "Model", fake)
+    """A real controller whose `Model` is the recording real-model wrapper."""
+    load = RealModelLoad(controller_module.Model)
+    monkeypatch.setattr(controller_module, "Model", load)
     controller = controller_module.AppController(
         settings_path=tmp_path / "settings.json")
-    return controller, fake
+    return controller, load
 
 
 def wait_for_model_outcome(controller):
@@ -71,101 +84,106 @@ def wait_for_model_outcome(controller):
 def test_a_load_for_another_path_is_never_reused_V329REG(tmp_path, monkeypatch):
     """A request for B while A loads must end with B held, never A (the REGRESSION)."""
     controller_module = app_helpers.tray_module("controller")
-    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
-    a, b = str(tmp_path / "A"), str(tmp_path / "B")
-    fake.blocking.add(a)
+    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
+    load.blocking.add(PATH_A)
     try:
-        first = controller._request_model(a)
-        assert fake.started[a].wait(5.0), "A's load never began"
-        second = controller._request_model(b)
+        first = controller._request_model(PATH_A)
+        assert load.started[PATH_A].wait(5.0), "A's load never began"
+        second = controller._request_model(PATH_B)
         assert second is first, "a second vcv-model thread was started"
-        fake.release(a)
+        load.release(PATH_A)
         assert wait_for_model_outcome(controller), "no load outcome"
-        assert controller.model.tag == b
-        assert controller._model_path == b
-        assert fake.calls == [a, b]            # B was really loaded
+        assert load.calls == [PATH_A, PATH_B]       # B was really loaded
+        assert len(load.loaded) == 2
+        assert controller.model is load.loaded[1]   # the real load for B
+        assert controller.model is not load.loaded[0]   # never A's superseded model
+        assert controller._model_path == PATH_B
     finally:
-        fake.release_all()
+        load.release_all()
         app_helpers.close_controller(controller)
 
 
 def test_a_failed_load_for_another_path_is_not_reported(tmp_path, monkeypatch):
     """A's failure while B is requested must never become the current error."""
     controller_module = app_helpers.tray_module("controller")
-    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
-    a, b = str(tmp_path / "A"), str(tmp_path / "B")
-    fake.blocking.add(a)
-    fake.failure[a] = "A could not be opened"
+    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
+    missing = str(tmp_path / "no-model-here")   # the real Model raises for this
+    load.blocking.add(missing)
     try:
-        controller._request_model(a)
-        assert fake.started[a].wait(5.0), "A's load never began"
-        controller._request_model(b)
-        fake.release(a)
+        controller._request_model(missing)
+        assert load.started[missing].wait(5.0), "A's load never began"
+        controller._request_model(PATH_B)
+        load.release(missing)                   # A fails after B was requested
         assert wait_for_model_outcome(controller), "no load outcome"
+        assert load.calls == [missing, PATH_B]
+        assert len(load.loaded) == 1
         assert controller.model_error is None
-        assert controller.model.tag == b
-        assert controller._model_path == b
+        assert controller.model is load.loaded[0]   # the real load for B
+        assert controller._model_path == PATH_B
     finally:
-        fake.release_all()
+        load.release_all()
         app_helpers.close_controller(controller)
 
 
 def test_load_model_for_a_new_path_returns_that_path(tmp_path, monkeypatch):
     """A blocking `_load_model(B)` must return B's model, not A's in-flight one."""
     controller_module = app_helpers.tray_module("controller")
-    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
-    a, b = str(tmp_path / "A"), str(tmp_path / "B")
-    fake.blocking.add(a)
+    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
+    load.blocking.add(PATH_A)
     returned = {}
 
-    def load():
-        returned["model"] = controller._load_model(b)
+    def load_b():
+        returned["model"] = controller._load_model(PATH_B)
 
     try:
-        controller._request_model(a)
-        assert fake.started[a].wait(5.0), "A's load never began"
-        waiter = threading.Thread(target=load, name="vcv-test-load", daemon=True)
+        controller._request_model(PATH_A)
+        assert load.started[PATH_A].wait(5.0), "A's load never began"
+        waiter = threading.Thread(target=load_b, name="vcv-test-load", daemon=True)
         waiter.start()
-        fake.release(a)                        # A's result is superseded by B
+        load.release(PATH_A)                    # A's result is superseded by B
         waiter.join(10.0)
         assert not waiter.is_alive(), "the B request never returned"
-        assert returned["model"].tag == b
-        assert controller._model_path == b
+        assert load.calls == [PATH_A, PATH_B]
+        assert len(load.loaded) == 2
+        assert returned["model"] is load.loaded[1]      # the real load for B
+        assert returned["model"] is not load.loaded[0]  # never A's superseded model
+        assert controller._model_path == PATH_B
     finally:
-        fake.release_all()
+        load.release_all()
         app_helpers.close_controller(controller)
 
 
 def test_the_same_path_in_flight_is_still_shared(tmp_path, monkeypatch):
     """Two requests for the SAME path share the one running load (never two)."""
     controller_module = app_helpers.tray_module("controller")
-    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
-    a = str(tmp_path / "A")
-    fake.blocking.add(a)
+    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
+    load.blocking.add(PATH_A)
     try:
-        first = controller._request_model(a)
-        second = controller._request_model(a)
+        first = controller._request_model(PATH_A)
+        second = controller._request_model(PATH_A)
         assert second is first
-        assert fake.calls == [a]
-        fake.release(a)
+        assert load.started[PATH_A].wait(5.0), "the load never began"
+        assert load.calls == [PATH_A]
+        load.release(PATH_A)
         first.join(10.0)
-        assert controller.model.tag == a
-        assert controller._model_path == a
+        assert len(load.loaded) == 1
+        assert controller.model is load.loaded[0]   # the real load for the path
+        assert controller._model_path == PATH_A
     finally:
-        fake.release_all()
+        load.release_all()
         app_helpers.close_controller(controller)
 
 
-def test_an_injected_model_still_answers_every_path(tmp_path, monkeypatch):
+def test_an_injected_model_still_answers_every_path(tmp_path, monkeypatch, model):
     """`use_model` keeps answering every path with no load (`_ANY_MODEL`)."""
     controller_module = app_helpers.tray_module("controller")
-    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
-    injected = types.SimpleNamespace(tag="injected")
+    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
     try:
-        controller.use_model(injected)
-        assert controller._request_model(str(tmp_path / "A")) is None
-        assert controller._load_model(str(tmp_path / "B")) is injected
-        assert fake.calls == []
+        controller.use_model(model)             # the REAL session model
+        assert controller._request_model(PATH_A) is None
+        assert controller._load_model(PATH_B) is model
+        assert load.calls == []
+        assert load.loaded == []
     finally:
-        fake.release_all()
+        load.release_all()
         app_helpers.close_controller(controller)
```

## Gate 1 decision (Architect)

APPROVE — plan is well-measured, stays strictly in scope, and includes a good race-hardening fix.

Notes for the builder:
- Confirm `test_an_injected_model_still_answers_every_path` passes the real session `model` fixture to `controller.use_model(...)` rather than a `SimpleNamespace`, so no fake model object remains in `tests/test_model_path_reuse.py`.
- Include the `assert load.started[PATH_A].wait(5.0)` hardening before `assert load.calls == [PATH_A]` in `test_the_same_path_in_flight_is_still_shared`, and ensure `load.release_all()` is safe if `PATH_A` was not yet in `released` (or always runs in `finally`).
- Report the measured wall time of `py -3 -m pytest -q tests/test_model_path_reuse.py` (target `<= 10 s`), confirm `tests/test_commands_editor.py`, `tests/test_model_path.py`, and `tests/test_suite_hygiene.py` stay green, and end with `REGRESSION: none (test-only fix)`.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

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
- L69 Test controller model logic with a fake `controller.Model` (distinct tagged object per path, first call held on an Event):
  ~1 s vs ~60 s for a real Vosk load. A retarget fix re-checks the shared key under the lock in BOTH success and error branches. (v3-29)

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