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

ITEM: v0-04 tray app — app.py + tray.py: the listener on a worker thread, a tray icon with status colour + tooltip, a Listening on/off toggle, Exit, and a single-instance lock shared with the console wrapper
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" and "Architecture" (user "approved") + Roadmap v0.4 + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only as a console script. The user wants a tray app (v0) with a status window next (v0-05). This item
adds the tray and the thread structure the window will plug into.

DESIGN (binding, from the approved architecture):
- Threads: the MAIN thread is reserved for Tk (v0-05 puts the CustomTkinter window there). So the tray must NOT own
  the main thread: use pystray's detached mode or its own thread — the investigator MEASURES in the installed pystray
  0.19.5 source (`%APPDATA%\Python\Python312\site-packages\pystray\_win32.py` + `_base.py`) which calls are safe from
  which thread on Windows (run / run_detached / icon.icon / icon.title / icon.menu / update_menu / stop) and cites the
  lines. In this item the main thread runs a small loop (or `threading.Event.wait`) that v0-05 replaces with Tk.
- One `AppController` (in `app.py` or `controller.py`) owns the state: listening on/off, last status, the listener
  thread, the events queue. Only the controller starts/stops the listener. UI parts (tray now, window later) call
  controller methods and read its state; they never touch the listener or its thread directly.
- Events flow: Listener → its `queue.Queue` → ONE dispatcher thread in the controller → state update → notify
  subscribers (the tray). No other thread reads the listener queue.
- Toggle OFF = set the listener's stop event and join it (≤ 2 s); the mic stream is closed. Toggle ON = a NEW Listener
  on a new thread with the current settings (settings.load). Toggling twice quickly must never leave two listener
  threads (two listeners = double hotkeys).
- Exit = stop the listener (join ≤ 2 s), stop the dispatcher, stop the tray icon, release the lock, process ends.
- Status → icon: green = listening, grey = paused (off), red = error (listener error event or no command left), plus
  a short tooltip ("Voice Commands — listening (2 commands)" / "paused" / "error: <message>"). Icons are drawn with
  Pillow in code (no image files needed). Last trigger shown in the tooltip ("last: discord clip that 1.00").
- Menu: a disabled status line, "Listening" (checked item = toggle), "Exit". ("Open window" comes in v0-05.)
- Single instance: a Windows named mutex via ctypes (`CreateMutexW` + `GetLastError() == ERROR_ALREADY_EXISTS`;
  cite the Microsoft docs) named e.g. `Local\VoiceCommands.Listener`. BOTH `app.py` and `discord_clip_voice.py`
  take it, so the tray app and the console wrapper can never run together. A second start prints / shows
  "already running" and exits with code 0 without starting a listener. The mutex is released at exit (and by the OS
  on a crash).
- Settings errors and listener warnings (unknown words) appear in the tooltip/status line, never as a crash.

SCOPE: `app.py` (entry: `py -3 app.py`), `tray.py`, the controller module, the lock helper, the lock call in
`discord_clip_voice.py`, tests. `listener.py` / `settings.py` only if a seam is missing, and then no behaviour
change (state each line changed).

TESTS (real pystray/Pillow objects, real Listener on WAV sources with an injected sender, real Windows mutex; lessons
L1–L15):
- controller: toggle on → listening event → state "listening"; toggle off → listener thread dead within 2 s and state
  "paused"; on/off/on/off fast (10 cycles) → never more than ONE live listener thread (count threads);
- dispatcher: a triggered event from a WAV fixture updates "last trigger"; an error event → state "error";
- exit: every thread the app started is dead within 3 s;
- tray: the icon image per state is created (size, colour of the centre pixel differs per state); the menu has the
  3 entries and the checked state follows the controller. Do NOT call `icon.run()` in tests (no real tray icon).
- single instance: first acquire OK, a second acquire with the same (test-unique) name reports "already running",
  release then re-acquire OK; `discord_clip_voice.main` exits 0 without a listener when the lock is held;
- REGRESSION: the 10-cycle toggle test (no second listener thread).

MANUAL CHECK (builder, once, write the result): start `py -3 app.py` for ~10 s with a fake/WAV audio source or with
the listener OFF (do NOT open the real mic, do NOT send real keys — the user's own listener may be running), confirm
the tray icon appears and Exit ends the process; then confirm no python process from this check is left.

OUT OF SCOPE: the window (v0-05), pythonw/startup (v0-06), settings editing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (pystray, Pillow ImageDraw, ctypes CreateMutexW/GetLastError/ReleaseMutex/CloseHandle); test-only helpers
live under `tests/` (L15); never open the real mic or send real keys.

## Builder diff (8ad247deb39facb5ea6d104957a943b27ad0346b..189ef76e8070b1f37201ae67e8ca51bd763ac000)

```
diff --git a/app.py b/app.py
index cf5fe2c..685dee9 100644
--- a/app.py
+++ b/app.py
@@ -31,7 +31,8 @@ def main(start_listening=True, lock_name=None):
     if not lock.acquire():
         print("Voice Commands: already running")
         return 0
-    controller = AppController()
+    controller = None
+    tray = None
     quit_event = threading.Event()
 
     def quit_app():
@@ -41,9 +42,10 @@ def main(start_listening=True, lock_name=None):
         lock.release()
         quit_event.set()
 
-    tray = TrayIcon(controller, on_exit=quit_app)
-    tray.run()
     try:
+        controller = AppController()
+        tray = TrayIcon(controller, on_exit=quit_app)
+        tray.run()
         if start_listening:
             controller.start_listener()
         while not quit_event.wait(POLL_SEC):
@@ -52,8 +54,12 @@ def main(start_listening=True, lock_name=None):
         print("Voice Commands: exiting")
     finally:
         # Both idempotent: Exit may have done this already on the tray thread.
-        controller.exit()
-        tray.stop()
+        # In the finally too, so a setup error never keeps the lock or the
+        # dispatcher alive.
+        if controller is not None:
+            controller.exit()
+        if tray is not None:
+            tray.stop()
         lock.release()
     return 0
 
diff --git a/controller.py b/controller.py
index 8ff0236..8b49a50 100644
--- a/controller.py
+++ b/controller.py
@@ -106,6 +106,15 @@ class AppController:
         False once exited, and while a run that missed its stop budget is still
         alive: a second listener would press the same hotkey twice.
         """
+        started = self._start_listener()
+        if not started and not self._closed:
+            # A refusal changes the tooltip and no listener event will carry it
+            # to the tray, so notify here (after the lock: a subscriber may
+            # call back into the controller).
+            self._notify()
+        return started
+
+    def _start_listener(self):
         with self._toggle_lock:
             if self._closed:
                 return False
@@ -168,7 +177,9 @@ class AppController:
 
     def toggle(self):
         """Pause or resume the listener; returns the new `listening` value."""
-        if self.listening:
+        with self._run_lock:              # every write of `listening` holds this
+            listening = self.listening
+        if listening:
             self.stop_listener()
         else:
             self.start_listener()
diff --git a/requirements-dev.txt b/requirements-dev.txt
index e079f8a..b91ee04 100644
--- a/requirements-dev.txt
+++ b/requirements-dev.txt
@@ -1 +1,3 @@
 pytest
+pystray
+pillow
diff --git a/tests/test_controller.py b/tests/test_controller.py
index a4a7f84..ed82b41 100644
--- a/tests/test_controller.py
+++ b/tests/test_controller.py
@@ -172,9 +172,77 @@ def test_exit_from_the_dispatcher_never_joins_itself(controller):
     assert app_helpers.wait_until(lambda: controller.listening is False)
     assert app_helpers.wait_until(lambda: app_helpers.dispatcher_threads() == [], timeout=3)
     assert app_helpers.listener_threads() == []
+    # The guard is load-bearing: without it the join of the current thread raises
+    # and _notify records it as a subscriber error instead of letting it pass.
+    assert controller.errors == []
     assert controller.toggle() is False
 
 
+class _FakeRun:
+    """A listener whose run() is a plain function: the controller's edge ordering."""
+
+    def __init__(self, stop_event, body):
+        self.stop_event = stop_event
+        self.body = body
+
+    def run(self):
+        self.body()
+
+
+def test_a_run_that_ends_after_an_error_keeps_the_error(tmp_path):
+    """Gate note 1: the run ending must not turn a shown error into "paused"."""
+    shown = threading.Event()
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        def body():
+            events.put({"type": "error", "message": "audio device lost"})
+            shown.wait(2.0)          # the dispatcher shows it before the run ends
+        return _FakeRun(stop_event, body)
+
+    controller = controller_module.AppController(tmp_path / "settings.json",
+                                                 listener_factory=factory)
+    try:
+        controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert shown.wait(2.0)
+        assert app_helpers.wait_until(lambda: app_helpers.listener_threads() == [], timeout=3)
+        assert controller.state == "error"
+        assert controller.status_text == "error: audio device lost"
+        assert controller.listening is False
+    finally:
+        controller.exit()
+
+
+def test_stopping_a_run_that_reported_an_error_keeps_the_error(tmp_path):
+    """Gate note 1: toggle OFF while the state is "error" must keep the error."""
+    shown = threading.Event()
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        def body():
+            events.put({"type": "error", "message": "audio device lost"})
+            stop_event.wait(5.0)     # stays up until the test pauses it
+        return _FakeRun(stop_event, body)
+
+    controller = controller_module.AppController(tmp_path / "settings.json",
+                                                 listener_factory=factory)
+    try:
+        controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert shown.wait(2.0)
+
+        assert controller.stop_listener() is True
+        assert app_helpers.listener_threads() == []
+        assert controller.state == "error"
+        assert controller.status_text == "error: audio device lost"
+        assert controller.listening is False
+    finally:
+        controller.exit()
+
+
 class _StuckListener:
     """A run that ignores stop_event: only `release` ends it."""
 
@@ -204,9 +272,13 @@ def test_a_run_that_misses_the_join_budget_is_never_doubled(tmp_path):
         assert len(app_helpers.listener_threads()) == 1  # the SAME run is still alive
         assert controller.listening is False
 
+        seen = []
+        controller.subscribe(lambda: seen.append(controller.tooltip))
         assert controller.start_listener() is False     # refuses instead of doubling
         assert len(app_helpers.listener_threads()) == 1
         assert "has not stopped" in controller.tooltip
+        assert any("has not stopped" in text for text in seen), \
+            "a refusal must repaint the tray: no listener event will carry it"
     finally:
         release.set()
         controller.exit()
diff --git a/tests/test_lock.py b/tests/test_lock.py
index c0188bb..918865a 100644
--- a/tests/test_lock.py
+++ b/tests/test_lock.py
@@ -77,3 +77,20 @@ def test_tray_main_exits_0_without_a_listener_when_the_lock_is_held(
     assert code == 0
     assert "already running" in capsys.readouterr().out
     assert not path.exists()
+
+
+def test_tray_main_releases_the_lock_when_setup_fails(unique_lock_name, monkeypatch):
+    """A failure after acquire() still releases the lock (app.main's finally)."""
+    app = app_helpers.tray_module("app")
+
+    def boom(*args, **kwargs):
+        raise RuntimeError("tray setup failed")
+
+    monkeypatch.setattr(app, "TrayIcon", boom)
+
+    with pytest.raises(RuntimeError, match="tray setup failed"):
+        app.main(start_listening=False, lock_name=unique_lock_name)
+
+    probe = instance_lock.InstanceLock(unique_lock_name)
+    assert probe.acquire() is True, "the lock outlived a failed startup"
+    probe.release()
```

## Gate 1 decision (Architect)

APPROVE — plan as written, plus the binding notes below.

Notes (binding on the builder):
1. Answer to the investigator's question: an unexpected listener end sets state "paused" with tooltip "listener ended", and `listening` becomes False. The next toggle ON then starts a new listener. Exception: if an `error` event came before the end, keep state "error". Do not overwrite it with "paused".
2. Manual check without the mic: `app.main()` must accept `start_listening: bool = True`, and `app.py` must accept a `--paused` CLI flag. The builder runs the manual check with `py -3 app.py --paused` only. In that mode no `Listener` and no `sounddevice` stream exist.
3. Lock order in `app.py`: take the lock before `settings.load`, the same as in `discord_clip_voice.py`. A second start must not write `settings.json`.
4. Exit path: `controller.exit()` must never join the thread it runs on. Exit comes from the tray loop thread and joins the listener and dispatcher threads. The tray loop then ends through `icon.stop()`. Add an assertion or guard for `threading.current_thread()`.
5. The main thread must not wait without a timeout. Use `while not done.wait(0.5): pass` so that Ctrl+C still works on Windows. v0-05 replaces this loop with Tk.
6. Subscriber exceptions: the dispatcher catches and records every exception a subscriber raises (for example in `tray.refresh`). The dispatcher thread must never die from one.
7. The `Model()` cost per toggle (~0.5 s) is accepted for v0. Do not cache the model in this item.
8. Lessons: accept all four proposed lessons for the ledger after gate 2.

Recommendation: send the item to the builder with notes 1–6 attached to the assignment.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `09-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L4 TTS fixtures: `SetOutputToWaveFile` writes a 46-byte header with an extra chunk before `data`. Put silence in the
  SSML (`<break time='1500ms'/>`) and read WAVs with the `wave` module, never by byte offset.
  `tests/fixtures/make_fixtures.ps1` re-creates the committed WAVs byte-for-byte. (v0-01)
- L5 Re-running an escalated item: `git diff dev escalated/<id>` lists newer `.forge/` files as deleted. Re-apply only the
  product paths, path by path; never merge or check out the escalated branch. (v0-01-r)
- L6 `keyboard.parse_hotkey` accepts non-strings (`5`, `True` → raw scan codes; lists pass). A hotkey validator rejects
  non-`str` BEFORE calling it. `""`, `"alt+"`, `"alt+nope"` raise ValueError. (v0-02)
- L7 Phrases must be single-spaced: Vosk's result text is single-spaced, so `"a  b"` would never match. The phrase
  validator rejects runs of spaces. (v0-02)
- L8 Suite-wide guards (no real APPDATA, no real keys, no mic) belong in `tests/conftest.py`; a guard inside one test
  module protects only that module. (v0-02 auditor)
- L9 Python traps measured here: `tmp_path` is a Path (`os.fspath()` before string concat); a dataclass list field
  needs `field(default_factory=list)`. (v0-02)
- L10 Vosk silently drops grammar words the model does not know (log: `Ignoring word missing in vocabulary`); the
  phrase then decodes as `[unk] …` and never fires. `Model.vosk_model_find_word(word)` returns -1 for an unknown word.
  (v0-03)
- L11 `settings.load` rejects min_confidence > 1, so a low-confidence test builds `Command(...)` in code (threshold
  1.01, L1); the JSON validator stays the only gate for user files. (v0-03)
- L12 Cooldown is wall-clock, but WAV fixtures are fed faster than real time: pin cooldown semantics with events
  ("B fires", "A twice → one ignored(cooldown)"), never with a claimed real-time gap. (v0-03 auditor)
- L13 Fail-before runs in a worktree WITHOUT the gitignored Vosk model: a model test there dies in the `model` fixture
  ("Failed to create a model"), which is NOT proof the test catches the bug. Fixed by v0-03b (model resolved from the
  main repo) + `failBefore.loadErrorPatterns`. (v0-03 auditor)
- L14 `git rev-parse --git-common-dir` prints the MAIN `.git` (absolute) from a linked worktree but `.git` (relative)
  in the main checkout; resolve it against the cwd. `model_locator.py` checks the local model folder FIRST. (v0-03b)
- L15 Fail-before copies only test-named paths into the before tree: a NEW top-level helper imported by
  `tests/conftest.py` is missing there and the run dies at collection (ModuleNotFoundError = load error, graded
  indeterminate). Keep test-only helpers under `tests/`. (v0-03b auditor)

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