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

ITEM: v3-29-model-path-reuse — a model request for a DIFFERENT path must not reuse an in-flight load of another path
TIER: 1
KIND: code
USER-SPEC: user "aproved" 2026-12-09 (backlog bug from v1-01a; first item on `opencode-go/deepseek-v4.1-flash`, provider trial)
SYMPTOM: `controller.AppController._request_model(model_path)` (`controller.py:999-1020`) returns the running `vcv-model`
  thread whenever one is alive (`controller.py:1009-1010`), WITHOUT checking that it loads the SAME `model_path`. A request
  for path B while path A is loading gets A's thread; when it ends, `_model_path` is A, so the caller that waited for B
  gets model A (or A's error). Known edge recorded at v1-01a (ledger Metrics, 2026-12-05).
REPRO: with a fake `Model` whose load for path A blocks on an Event, call `_request_model(A)`, then `_request_model(B)`
  while A is still loading; release A; observe the model held for B is A's (or `_model_path == A`).
EXPECTED:
1. A request for the SAME path while it loads still returns the running thread (one load, never two — keep this).
2. A request for a DIFFERENT path while another load runs ends with the model for the NEW path loaded and held. The
   stale load's result must never be stored as the current model (e.g. a generation counter, or chain: wait/then load).
3. The Tk thread never waits on a load (CLAUDE.md: the editor only checks state); the ONE-`Model`-at-a-time rule stays.
4. `_ANY_MODEL` behaviour and `_load_model` error reporting are unchanged.
SCOPE: controller.py, tests/test_model_path_reuse.py (new). Do NOT touch listener.py, settings.py, window.py, app.py,
  CLAUDE.md, or .forge/**. Tests use a fake `Model` (no real Vosk load needed for the REGRESSION test), no window, no mic.
TEST-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_settings_tab.py

## Builder diff (263da5f80e4a6c83d202975076c59a99fffca584..caa23f6604f74d0999bff3aa9cc4efe9007ca6d5)

```
diff --git a/controller.py b/controller.py
index d23267b..e18ae72 100644
--- a/controller.py
+++ b/controller.py
@@ -1007,6 +1007,13 @@ class AppController:
                 return None
             thread = self._model_thread
             if thread is not None and thread.is_alive():
+                if self._model_path != model_path:
+                    # A load for another path is running: retarget IT instead of
+                    # handing its result to this request (never a second load).
+                    self._model_path = model_path
+                    self._model = None
+                    self._model_error = None
+                    self._model_loaded = False
                 return thread
             self._model_path = model_path
             self._model = None
@@ -1020,34 +1027,68 @@ class AppController:
             return thread
 
     def _load_model_in_background(self, model_path):
-        """On `vcv-model`: the real load; the outcome is state, never an exception."""
-        try:
-            model = Model(resolve_model_path(model_path))
-        except Exception as exc:            # noqa: BLE001 - shown, not raised
+        """On `vcv-model`: the real load; the outcome is state, never an exception.
+
+        A request for another path retargets this SAME thread (`_request_model`),
+        so after every load the path is checked again under the lock: a superseded
+        result is discarded and the new path is loaded. The thread registration is
+        cleared only when this loop exits, never between loads.
+        """
+        while True:
+            try:
+                model = Model(resolve_model_path(model_path))
+            except Exception as exc:        # noqa: BLE001 - shown, not raised
+                with self._model_lock:
+                    if self._model_path != model_path:
+                        # `use_model` adopted one ready-made: drop this outcome.
+                        if self._model_path is _ANY_MODEL:
+                            if self._model_thread is threading.current_thread():
+                                self._model_thread = None
+                            return
+                        model_path = self._model_path
+                        continue
+                    self._model = None
+                    self._model_error = str(exc)
+                    self._model_loaded = False   # a later request retries it
+                    if self._model_thread is threading.current_thread():
+                        self._model_thread = None
+                    return
             with self._model_lock:
-                self._model = None
-                self._model_error = str(exc)
-                self._model_loaded = False   # a later request retries it
-            return
-        with self._model_lock:
-            self._model = model
-            self._model_error = None
-            self._model_loaded = True
+                if self._model_path != model_path:
+                    if self._model_path is _ANY_MODEL:
+                        if self._model_thread is threading.current_thread():
+                            self._model_thread = None
+                        return
+                    model_path = self._model_path
+                    continue
+                self._model = model
+                self._model_error = None
+                self._model_loaded = True
+                if self._model_thread is threading.current_thread():
+                    self._model_thread = None
+                return
 
     def _load_model(self, model_path):
         """The shared Model for `model_path`, waited for; raises when it failed.
 
         Only a caller that may block uses this (a listener start on `vcv-start` /
         `vcv-apply`, never the Tk thread): it joins the ONE `vcv-model` thread, so
-        the object a start hands the listener is the one the editor checks.
+        the object a start hands the listener is the one the editor checks. A
+        request that another caller superseded mid-join is asked for again, so
+        the caller always gets the model (or the error) of ITS path.
         """
-        thread = self._request_model(model_path)
-        if thread is not None and thread is not threading.current_thread():
-            thread.join()
-        with self._model_lock:
-            if self._model is not None:
-                return self._model
-            raise RuntimeError(f"{model_path}: {self._model_error}")
+        while True:
+            thread = self._request_model(model_path)
+            if thread is not None and thread is not threading.current_thread():
+                thread.join()
+            with self._model_lock:
+                if self._model_path in (model_path, _ANY_MODEL):
+                    if self._model is not None:
+                        return self._model
+                    thread = self._model_thread
+                    if thread is None or not thread.is_alive():
+                        raise RuntimeError(f"{model_path}: {self._model_error}")
+                # Superseded while it waited: ask for THIS path again.
 
     @staticmethod
     def _restart_fields(config):
diff --git a/tests/test_model_path_reuse.py b/tests/test_model_path_reuse.py
new file mode 100644
index 0000000..029a880
--- /dev/null
+++ b/tests/test_model_path_reuse.py
@@ -0,0 +1,171 @@
+"""The ONE `vcv-model` load is per PATH: a request for another path retargets it.
+
+The controller keeps one model load at a time (`_model_thread`), and a request
+for a DIFFERENT path used to get the running load of the first path: the caller
+waited for B and then held A (v1-01a edge, v3-29). These tests use a fake
+`controller.Model` factory (a distinct object per path, tagged with it) so a
+load can be held open by the test and no real Vosk model is built here.
+"""
+
+import threading
+import types
+
+import app_helpers
+
+
+class FakeModelFactory:
+    """A fake `controller.Model`: one tagged object per path, block/fail per path.
+
+    `blocking` paths wait on the test's Event, so a load can be kept in flight.
+    `failure` paths raise that message instead of returning a model. Every call
+    is recorded, so a test can count how many loads (and which paths) ran.
+    """
+
+    def __init__(self):
+        self.calls = []
+        self.started = {}
+        self.released = {}
+        self.blocking = set()
+        self.failure = {}
+        self._lock = threading.Lock()
+
+    def _event(self, table, path):
+        with self._lock:
+            return table.setdefault(path, threading.Event())
+
+    def __call__(self, path):
+        with self._lock:
+            self.calls.append(path)
+        self._event(self.started, path).set()
+        if path in self.blocking:
+            self._event(self.released, path).wait(10.0)
+        message = self.failure.get(path)
+        if message is not None:
+            raise RuntimeError(message)
+        return types.SimpleNamespace(tag=path)
+
+    def release(self, path):
+        self._event(self.released, path).set()
+
+    def release_all(self):
+        for path in list(self.released):
+            self.released[path].set()
+
+
+def make_controller(controller_module, tmp_path, monkeypatch):
+    """A real controller whose `Model` is the fake; the caller closes it."""
+    fake = FakeModelFactory()
+    monkeypatch.setattr(controller_module, "Model", fake)
+    controller = controller_module.AppController(
+        settings_path=tmp_path / "settings.json")
+    return controller, fake
+
+
+def wait_for_model_outcome(controller):
+    """True once a load is over: a model is held or an error is reported."""
+    return app_helpers.wait_until(
+        lambda: controller.model is not None or controller.model_error is not None,
+        timeout=10.0)
+
+
+def test_a_load_for_another_path_is_never_reused_V329REG(tmp_path, monkeypatch):
+    """A request for B while A loads must end with B held, never A (the REGRESSION)."""
+    controller_module = app_helpers.tray_module("controller")
+    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
+    a, b = str(tmp_path / "A"), str(tmp_path / "B")
+    fake.blocking.add(a)
+    try:
+        first = controller._request_model(a)
+        assert fake.started[a].wait(5.0), "A's load never began"
+        second = controller._request_model(b)
+        assert second is first, "a second vcv-model thread was started"
+        fake.release(a)
+        assert wait_for_model_outcome(controller), "no load outcome"
+        assert controller.model.tag == b
+        assert controller._model_path == b
+        assert fake.calls == [a, b]            # B was really loaded
+    finally:
+        fake.release_all()
+        app_helpers.close_controller(controller)
+
+
+def test_a_failed_load_for_another_path_is_not_reported(tmp_path, monkeypatch):
+    """A's failure while B is requested must never become the current error."""
+    controller_module = app_helpers.tray_module("controller")
+    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
+    a, b = str(tmp_path / "A"), str(tmp_path / "B")
+    fake.blocking.add(a)
+    fake.failure[a] = "A could not be opened"
+    try:
+        controller._request_model(a)
+        assert fake.started[a].wait(5.0), "A's load never began"
+        controller._request_model(b)
+        fake.release(a)
+        assert wait_for_model_outcome(controller), "no load outcome"
+        assert controller.model_error is None
+        assert controller.model.tag == b
+        assert controller._model_path == b
+    finally:
+        fake.release_all()
+        app_helpers.close_controller(controller)
+
+
+def test_load_model_for_a_new_path_returns_that_path(tmp_path, monkeypatch):
+    """A blocking `_load_model(B)` must return B's model, not A's in-flight one."""
+    controller_module = app_helpers.tray_module("controller")
+    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
+    a, b = str(tmp_path / "A"), str(tmp_path / "B")
+    fake.blocking.add(a)
+    returned = {}
+
+    def load():
+        returned["model"] = controller._load_model(b)
+
+    try:
+        controller._request_model(a)
+        assert fake.started[a].wait(5.0), "A's load never began"
+        waiter = threading.Thread(target=load, name="vcv-test-load", daemon=True)
+        waiter.start()
+        fake.release(a)                        # A's result is superseded by B
+        waiter.join(10.0)
+        assert not waiter.is_alive(), "the B request never returned"
+        assert returned["model"].tag == b
+        assert controller._model_path == b
+    finally:
+        fake.release_all()
+        app_helpers.close_controller(controller)
+
+
+def test_the_same_path_in_flight_is_still_shared(tmp_path, monkeypatch):
+    """Two requests for the SAME path share the one running load (never two)."""
+    controller_module = app_helpers.tray_module("controller")
+    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
+    a = str(tmp_path / "A")
+    fake.blocking.add(a)
+    try:
+        first = controller._request_model(a)
+        second = controller._request_model(a)
+        assert second is first
+        assert fake.calls == [a]
+        fake.release(a)
+        first.join(10.0)
+        assert controller.model.tag == a
+        assert controller._model_path == a
+    finally:
+        fake.release_all()
+        app_helpers.close_controller(controller)
+
+
+def test_an_injected_model_still_answers_every_path(tmp_path, monkeypatch):
+    """`use_model` keeps answering every path with no load (`_ANY_MODEL`)."""
+    controller_module = app_helpers.tray_module("controller")
+    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
+    injected = types.SimpleNamespace(tag="injected")
+    try:
+        controller.use_model(injected)
+        assert controller._request_model(str(tmp_path / "A")) is None
+        assert controller._load_model(str(tmp_path / "B")) is injected
+        assert fake.calls == []
+    finally:
+        fake.release_all()
+        app_helpers.close_controller(controller)
```

## Gate 1 decision (Architect)

APPROVE — single-thread path-retarget loop in `controller.py` with `_model_thread = None` handoff under `_model_lock`

Notes for the builder:
1. **Tie-break (answering the investigator's question):** Accepted. A blocking `_load_model(A)` superseded mid-join should re-request `A` so the caller always receives `A`'s model (or `A`'s `RuntimeError`), never `B`'s.
2. **`_ANY_MODEL` guard in `_load_model_in_background`:** If `use_model(...)` sets `_model_path = _ANY_MODEL` while a load is in flight, the worker must discard its result/error, clear `_model_thread = None`, and return — never loop and pass `_ANY_MODEL` to `resolve_model_path`/`Model`.
3. **Error path parity:** Check `_model_path` under `_model_lock` in both the success and `except Exception` branches of `_load_model_in_background` so a stale failure for `A` never sets `_model_error` once `_model_path` has moved to `B` (or `_ANY_MODEL`), and clears `_model_thread = None` only when exiting the loop.
4. **Scope & rules:** Touch only `controller.py` and `tests/test_model_path_reuse.py`; never edit `CLAUDE.md` or `.forge/**` (put any doc updates under `DOCS FOR ARCHITECT`).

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