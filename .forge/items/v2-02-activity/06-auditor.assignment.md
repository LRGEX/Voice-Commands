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

ITEM: v2-02 Activity tab — the designed Activity tab: banners (listener error with "Try again", missing microphone, skipped phrase), a "Last trigger" card with keycaps and a big confidence %, a live microphone level meter, and Recent rows with coloured chips and Clear
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-activity` (user: "everything approved", ledger I13) + Roadmap v2.2 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
v2-01 built the shell; the Activity frame still holds the v1 content (window.py `_build_status` ~460,
`_render_history` ~1372, `_render_notice` ~1391): a status line, a plain command list and plain history labels. The
approved design (design/ui-v2.html, the `#p-activity` section, `.banner`, `.last`, `.meter`, `.rows`/`.row`/`.chip`,
`.kbd` CSS and the `renderBanners`/`renderLast`/`renderRecent` JS) defines the new tab.

DESIGN (binding; the HTML is the reference; colours/sizes from `ui_theme.py`, L47):
1. Banners (top of the tab, only when needed), from controller state: the listener error ("Listening stopped.
   <message>" + a "Try again" link → `controller.start_listener()`); a phrase-less microphone warning (the v1-01b mic
   fallback) with a dismiss ✕; one banner per skipped phrase (unknown words). Warn = `warn` tint, error = `bad` tint.
2. "Last trigger" card: label row "LAST TRIGGER" + age ("just now" / "N s ago" / "N min ago", refreshed ≤ 1/s while
   shown); the phrase (16 px semibold), keycaps for the hotkey, "pressed at HH:MM:SS", and the confidence as a big
   "93%" in `ok` with "confidence" under it. Empty state: "Say one of your commands. It shows here."
3. Keycaps: one reusable helper (`keycaps(parent, "alt+c")`) that draws each key as a small rounded label
   (surface-2 fill, border, 11.5 px semibold; Ctrl/Alt/Shift/Win/Space/Enter/F1… pretty names, single letters
   uppercased) with "+" between. v2-03 reuses it.
4. Microphone card: "MICROPHONE" + the device name in use; a level bar (CTkProgressBar, `ok`, `warn` above 85 %) and
   the level in dB ("-23 dB"), "off" when not listening.
   - The listener measures the input level of each audio chunk it already reads (RMS of the int16 samples, no second
     stream, no extra mic access) and emits `{"type": "level", "rms": float 0..1}` at most 10 times per second.
     Recognition must not change: the same chunk still goes to `AcceptWaveform` unchanged, and level work must cost
     < 1 ms per chunk (measure). Cite the docs for any numpy/array call (or use the stdlib `array`/`audioop`
     replacement — `audioop` is removed in Python 3.13, so do not use it).
   - The controller keeps only the LATEST level (no history, no notify storm: level updates must not re-render the
     whole window; the window polls the latest level in its drain loop only while the Activity tab is visible).
5. Recent card: "RECENT" + a "Clear" link (clears the controller history); up to 20 rows: time (HH:MM:SS, faint),
   phrase (ellipsized), confidence %, and a chip: "Pressed Alt+C" (`ok`), "Cooldown" (`warn`), "Low confidence"
   (`bad`); ignored rows show the phrase muted. Empty state "No activity yet".
6. Rendering performance: rebuild only the changed card; Recent rows are reused (no destroy/create of 20 rows on
   every event); the Tk thread never blocks > 100 ms (L31). Only the main thread touches Tk (L22).

SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state),
`window.py` (Activity tab), a small `widgets.py` if useful (keycaps, chip), tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real Listener on WAV fixtures with an injected sender;
tmp settings; test-only lock/quit names L46; all lessons):
- level: feeding phrase.wav emits level events, ≤ 10/s (count over the fixture's duration), values in 0..1, silence
  → near 0, speech → clearly higher; the recognition results of every existing listener test are unchanged;
- the controller keeps only the latest level; level events do NOT call subscribers' full refresh (count renders);
- banners: error → banner with Try again (click restarts the listener); mic warning → banner, dismiss hides it;
  unknown-word command → one banner naming the word; none when all is fine;
- last trigger: a fired WAV → phrase, keycaps texts ["Alt", "C"], "93%"-style text, age text; empty state before;
- recent: fired / cooldown / low-confidence rows show the right chip text and colour token; Clear empties it;
  21 events → 20 rows; rows are reused (same widget ids after a new event);
- keycaps helper: "ctrl+shift+f1" → ["Ctrl", "Shift", "F1"];
- REGRESSION: the level-event test (pre-fix emits no level events).

OUT OF SCOPE: the Commands tab (v2-03), Settings tab (v2-04), sound on trigger, hotkey recorder, tray changes,
recognition changes (the grammar, thresholds and cooldown logic stay byte-identical), the installer,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; never open the real mic, send real keys, show a window (L27), or touch the user's real app,
settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf` and report
any failing test BY NAME, even an intermittent one.

## Builder diff (d8279a1b12bf29ae042fe681764f8ba5ec618031..b9b9763fc3d9f498ab3bbf6f37b7f7cd42b65e1e)

```
diff --git a/controller.py b/controller.py
index af7e57f..d2b6208 100644
--- a/controller.py
+++ b/controller.py
@@ -96,6 +96,14 @@ class AppController:
         self.message = None          # the error text, or "listener ended"
         self.errors = []
         self.warnings = []
+        # The Activity tab's microphone level (v2-02): the LATEST chunk's RMS
+        # only, written by the dispatcher and read by the window's poll. It is
+        # never in `history` and a level event never notifies (no repaint).
+        self.level = None
+        # The phrase-less warning (the v1-01b mic fallback) and the banner's
+        # dismiss, both reset by every listener start.
+        self.mic_warning = None
+        self.mic_warning_dismissed = False
         # The window's read-only view (v0-05): the last loaded commands and the
         # newest events, both written under _run_lock and copied by snapshot().
         self.commands = ()
@@ -271,6 +279,9 @@ class AppController:
         self.warnings = []
         self.last_trigger = None
         self.message = None
+        self.level = None
+        self.mic_warning = None
+        self.mic_warning_dismissed = False
         try:
             model = self._load_model(config.model_path)
         except RuntimeError:
@@ -318,6 +329,7 @@ class AppController:
             self._listener_thread = None
             self.listening = False
             self.command_count = 0
+            self.level = None
             if self.state != STATE_ERROR:
                 self.state = STATE_PAUSED
                 self.message = None
@@ -563,6 +575,7 @@ class AppController:
             self._listener_thread = None
             self.listening = False
             self.command_count = 0
+            self.level = None
             if self.state == STATE_LISTENING:
                 self.state = STATE_PAUSED
                 self.message = ENDED_MESSAGE
@@ -583,7 +596,10 @@ class AppController:
                 self._handle(event)
             except Exception as exc:           # noqa: BLE001 - a bad event is data
                 self.errors.append(f'{event.get("type")}: {exc}')
-            self._notify()
+            # A level event is the meter's data only: it must not repaint the
+            # window (up to 10/s), so it is the one kind without a notify.
+            if event.get("type") != "level":
+                self._notify()
 
     def _handle(self, event):
         kind = event["type"]
@@ -594,10 +610,19 @@ class AppController:
             self.state = STATE_LISTENING
             self.message = None
         elif kind == "triggered":
+            # The Activity tab's Last-trigger card needs when and which hotkey;
+            # the tooltip keeps reading phrase + confidence only (L38).
             self.last_trigger = {"phrase": event["phrase"],
-                                 "confidence": event["confidence"]}
+                                 "hotkey": event.get("hotkey"),
+                                 "confidence": event["confidence"],
+                                 "time": time.time()}
             self._remember(event["phrase"], event.get("hotkey"),
                            event["confidence"], "fired")
+        elif kind == "level":
+            # The LATEST level only (the window polls this plain attribute): a
+            # level arriving after a stop must not light the meter.
+            if self.listening:
+                self.level = event.get("rms")
         elif kind == "ignored":
             # The reason and the confidence come from the listener's event; the
             # window shows "-" when a run does not carry a confidence (v0-05).
@@ -607,11 +632,13 @@ class AppController:
         elif kind == "error":
             self.state = STATE_ERROR
             self.message = event["message"]
+            self.level = None                  # the meter reads "off"
         elif kind == "warning":
             # Not every warning names a command: the microphone warning has no
             # "phrase" key, so the prefix is added only when there is one.
             phrase = event.get("phrase")
             if phrase is None:
+                self.mic_warning = event["message"]
                 self.warnings.append(event["message"])
             else:
                 self.warnings.append(f'{phrase}: {event["message"]}')
@@ -627,6 +654,18 @@ class AppController:
         with self._run_lock:
             self.history.append(entry)
 
+    def clear_history(self):
+        """Empty the Activity tab's Recent list (the design's Clear link)."""
+        with self._run_lock:
+            self.history.clear()
+        self._notify()
+
+    def dismiss_mic_warning(self):
+        """Hide the microphone banner; the next listener start shows it again."""
+        with self._run_lock:
+            self.mic_warning_dismissed = True
+        self._notify()
+
     def snapshot(self):
         """A consistent COPY of everything the window shows; safe from any thread.
 
@@ -641,6 +680,10 @@ class AppController:
                     "command_count": self.command_count,
                     "commands": self.commands,
                     "history": tuple(self.history),
+                    "last_trigger": self.last_trigger,
+                    "level": self.level,
+                    "mic_warning": self.mic_warning,
+                    "mic_warning_dismissed": self.mic_warning_dismissed,
                     "warnings": tuple(self.warnings),
                     "errors": tuple(self.errors),
                     "message": self.message,
diff --git a/listener.py b/listener.py
index f093b60..92a29ca 100644
--- a/listener.py
+++ b/listener.py
@@ -38,8 +38,10 @@ raises ValueError "Multiple input/output devices found" as soon as the mic is
 listed by more than one host API (:2882-2895), which is the case on this PC.
 """
 
+import array
 import dataclasses
 import json
+import math
 import os
 import queue
 import sys
@@ -66,6 +68,31 @@ SetLogLevel(-1)
 READ_TIMEOUT = 0.25
 MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
+# The level meter's cap: 1600 frames are 0.1 s of 16 kHz audio, so at most 10
+# level events per second however fast the chunks arrive (the real 8000-frame
+# callback gives 2/s; a WAV fixture decodes faster than real time, so counting
+# FRAMES is the only cap a fixture can measure).
+LEVEL_FRAMES = 1600
+FULL_SCALE = 32768                     # int16 samples: -32768..32767
+
+
+def input_level(chunk):
+    """The RMS of one int16 mono chunk, normalised to 0..1 (the level meter).
+
+    `array.array('h').frombytes` reads the chunk in the machine's native byte
+    order, which is little-endian on Windows (that is what PortAudio's int16
+    stream and the WAV fixtures deliver): https://docs.python.org/3/library/
+    array.html#array.array.frombytes. A chunk whose byte count is not a whole
+    number of samples is truncated (frombytes raises ValueError otherwise).
+    Stdlib only: numpy is EXCLUDED from the frozen build (build_exe.py:67), and
+    this costs 0.54 ms per 8000-frame chunk (measured).
+    """
+    samples = array.array("h")
+    samples.frombytes(chunk[:len(chunk) - len(chunk) % 2])
+    if not samples:
+        return 0.0
+    total = sum(sample * sample for sample in samples)
+    return min(1.0, math.sqrt(total / len(samples)) / FULL_SCALE)
 
 
 def app_dir():
@@ -200,6 +227,9 @@ class Listener:
       {"type": "warning", "phrase": str | absent, "message": str}   (a
        phrase with a word this model does not know: left out of the grammar;
        the microphone warning has no phrase at all)
+      {"type": "level", "rms": float}   (the input level of the chunk just
+       read, 0..1, at most 10 times per second; the meter only, it changes no
+       decision and every other consumer ignores it)
       {"type": "error", "message": str}
       {"type": "stopped"}                (always the last event of a run)
 
@@ -249,6 +279,7 @@ class Listener:
                                  "commands": [{"phrase": command.phrase,
                                                "hotkey": command.hotkey}
                                               for command in active]})
+                frames = 0
                 while True:
                     if self.stop_event.is_set():
                         break
@@ -258,6 +289,14 @@ class Listener:
                         continue
                     if chunk is END_OF_AUDIO:
                         break
+                    # The level of this very chunk, on the SAME bytes that go to
+                    # AcceptWaveform below: no second stream, no extra mic
+                    # access, and recognition is untouched.
+                    frames += len(chunk) // 2
+                    if frames >= LEVEL_FRAMES:
+                        frames = 0
+                        self.events.put({"type": "level",
+                                         "rms": input_level(chunk)})
                     if not rec.AcceptWaveform(chunk):
                         continue
                     result = json.loads(rec.Result())
diff --git a/tests/test_activity.py b/tests/test_activity.py
new file mode 100644
index 0000000..5ece053
--- /dev/null
+++ b/tests/test_activity.py
@@ -0,0 +1,606 @@
+"""The Activity tab (v2-02): banners, Last trigger, live level and Recent.
+
+Real CustomTkinter on the pytest main thread with the root WITHDRAWN: no test
+here maps the window (L27). The microphone level is exercised through the REAL
+Listener on the WAV fixtures with an injected key sender, and through the
+controller's own event queue; no microphone is opened and no key is pressed
+(tests/conftest.py turns both into a hard failure).
+
+The modules this item ADDS (`widgets`) and the window attributes it adds are
+reached through `app_helpers.tray_module` / plain attribute reads, never a
+module-level import, so the regression test below still runs on the pre-fix tree
+(the runner copies this file there): pre-fix the listener emits no "level" event
+at all, which fails as an assertion -- never as a load error (L18).
+"""
+
+import queue
+import re
+import threading
+import time
+
+import pytest
+
+import app_helpers
+from listener import Command, HOTKEY, Listener, PHRASE
+
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+BAD_COMMAND = [{"phrase": "zorbnic clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+MIC_WARNING = "microphone 'Headset' not found, using the Windows default"
+PHRASE_WAV_SECONDS = 44160 / 16000
+
+
+def write_settings(path, commands):
+    import json
+
+    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
+    return path
+
+
+class Sender:
+    """Stand-in for keyboard.press_and_release: records instead of pressing."""
+
+    def __init__(self):
+        self.calls = []
+
+    def __call__(self, hotkey):
+        self.calls.append(hotkey)
+
+
+def wav_chunks(name):
+    return app_helpers.wav_chunks(name)
+
+
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+def level_events(model, chunks):
+    """Every "level" event one run of `chunks` reported, in order."""
+    events = queue.Queue()
+    Listener(events=events, send_key=Sender(), audio_source=chunks,
+             model=model).run()
+    return [event["rms"] for event in drain(events) if event["type"] == "level"]
+
+
+# ---- fixtures (the same shape as tests/test_window.py) --------------------
+
+@pytest.fixture(scope="session")
+def shared_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    made.exit()
+
+
+@pytest.fixture
+def windows(shared_root):
+    made = []
+
+    def build(made_controller, own_root=False, **kwargs):
+        window = app_helpers.make_window(
+            made_controller, root=None if own_root else shared_root, **kwargs)
+        made.append((window, own_root))
+        return window
+
+    yield build
+    for window, own_root in made:
+        if own_root:
+            window.close()
+        else:
+            app_helpers.discard_window(window, shared_root)
+
+
+def drained(window, predicate, timeout=10.0):
+    """Drain on the main thread until `predicate()` holds."""
+    def check():
+        window.drain()
+        return predicate()
+
+    return app_helpers.wait_until(check, timeout=timeout, step=0.02)
+
+
+# ---- the regression: the listener reports the input level -----------------
+
+def test_V2_02_LEVEL_REG_reports_the_input_level(model):
+    """REGRESSION: V2_02_LEVEL_REG -- a WAV run reports its input level.
+
+    The listener measures each chunk it ALREADY reads and emits
+    {"type": "level", "rms": 0..1} at most 10 times per second of audio (the cap
+    counts frames, because a fixture decodes ~46x faster than real time). Pre-fix
+    it looks at no sample at all, so there is no level event: an assertion, never
+    a load error.
+    """
+    levels = level_events(model, wav_chunks("phrase.wav"))
+
+    assert levels, "the listener reported no input level"
+    assert len(levels) <= 10 * PHRASE_WAV_SECONDS, levels
+    assert all(0.0 <= level <= 1.0 for level in levels), levels
+    # phrase.wav is speech for four chunks and silence for the rest: the level
+    # must separate them, and a silent chunk is near zero.
+    assert max(levels) > 0.05, levels
+    assert min(levels) < 0.01, levels
+
+
+def test_the_level_events_leave_the_recognition_result_alone(model):
+    """Filtering the level events out gives exactly the pre-v2 event sequence."""
+    events = queue.Queue()
+    sender = Sender()
+    Listener(events=events, send_key=sender, audio_source=wav_chunks("phrase.wav"),
+             model=model).run()
+
+    kinds = [event["type"] for event in drain(events) if event["type"] != "level"]
+    assert kinds == ["listening", "triggered", "stopped"]
+    assert sender.calls == ["alt+c"]
+
+
+def test_the_level_work_is_under_a_millisecond_per_chunk():
+    """The RMS of one real 8000-frame chunk costs well under the 1 ms budget."""
+    listener = app_helpers.tray_module("listener")
+    chunk = next(iter(wav_chunks("phrase.wav")))
+    assert len(chunk) == 16000              # 8000 int16 samples, the mic block
+
+    timings = []
+    for _ in range(10):
+        started = time.perf_counter()
+        level = listener.input_level(chunk)
+        timings.append(time.perf_counter() - started)
+
+    assert 0.0 < level < 1.0
+    assert min(timings) < 0.001, f"level work took {min(timings) * 1000:.2f} ms"
+
+
+# ---- the controller keeps the latest level, and never notifies ------------
+
+class _QuietRun:
+    """A listener that reports nothing: the test drives the event queue itself."""
+
+    def __init__(self, stop_event):
+        self.stop_event = stop_event
+
+    def run(self):
+        self.stop_event.wait(5.0)
+
+
+def make_quiet_controller(settings_path, model):
+    """A real controller whose run emits no event until the test puts one."""
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        return _QuietRun(stop_event)
+
+    controller = controller_module.AppController(settings_path=settings_path,
+                                                 listener_factory=factory)
+    controller.use_model(model)
+    return controller
+
+
+def test_the_controller_keeps_only_the_latest_level_and_never_notifies(tmp_path,
+                                                                      model):
+    """levels are data, not state changes: one value kept, zero subscriber calls."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        seen = []
+        controller.subscribe(lambda: seen.append(1))
+
+        for level in (0.1, 0.2, 0.3):
+            controller.events.put({"type": "level", "rms": level})
+        assert app_helpers.wait_until(lambda: controller.level == 0.3)
+        time.sleep(0.3)                      # the dispatcher's next poll is idle
+        assert controller.level == 0.3, "a level event kept more than the latest"
+        assert seen == [], "a level event notified the subscribers"
+        assert controller.snapshot()["level"] == 0.3
+        assert controller.snapshot()["history"] == ()
+
+        # A stop clears it: the meter reads "off" while paused.
+        assert controller.stop_listener() is True
+        assert controller.level is None
+    finally:
+        controller.exit()
+
+
+def test_an_error_event_clears_the_level(tmp_path, model):
+    """A dead stream must not leave the meter showing the last level it had."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        controller.events.put({"type": "level", "rms": 0.4})
+        assert app_helpers.wait_until(lambda: controller.level == 0.4)
+
+        controller.events.put({"type": "error", "message": "audio device lost"})
+
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert controller.level is None
+    finally:
+        controller.exit()
+
+
+def test_clear_history_empties_only_the_history(tmp_path, model):
+    """The Recent card's Clear: the rows go, the rest of the state stays."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        controller.events.put({"type": "triggered", "phrase": PHRASE,
+                               "hotkey": "alt+c", "confidence": 1.0})
+        assert app_helpers.wait_until(lambda: len(controller.snapshot()["history"]) == 1)
+
+        controller.clear_history()
+
+        assert controller.snapshot()["history"] == ()
+        assert controller.last_trigger["phrase"] == PHRASE
+        assert controller.state == "listening"
+    finally:
+        controller.exit()
+
+
+# ---- the window's level meter --------------------------------------------
+
+def test_a_level_event_repaints_nothing(tmp_path, model, windows):
+    """A level must not run _render (measured 47.6 ms) nor queue a request."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        drained(window, lambda: window.status_text == controller.status_text)
+        renders = []
+        real = window._render
+
+        def counting():
+            renders.append(1)
+            real()
+
+        window._render = counting
+        controller.events.put({"type": "level", "rms": 0.5})
+        assert app_helpers.wait_until(lambda: controller.level == 0.5)
+        assert window.requests.empty(), "a level event queued a full refresh"
+
+        window.drain()
+
+        assert renders == [], "a level event repainted the whole window"
+    finally:
+        controller.exit()
+
+
+def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
+                                                               windows):
+    """-6 dB at half scale, warn above 85 %, "off" while not listening."""
+    window_module = app_helpers.tray_module("window")
+    ui_theme = app_helpers.tray_module("ui_theme")
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    try:
+        window.drain()
+        assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
+        assert window.level_bar.get() == 0
+
+        window._listening = True                 # what _render_status sets
+        controller.level = 0.5
+        window._render_level()
+        assert abs(window.level_bar.get() - 0.5) < 1e-6
+        assert window.level_db_label.cget("text") == "-6 dB"
+        assert window.level_bar.cget("progress_color") == ui_theme.OK
+
+        controller.level = 0.9
+        window._render_level()
+        assert window.level_db_label.cget("text") == "-1 dB"
+        assert window.level_bar.cget("progress_color") == ui_theme.WARN
+
+        window._listening = False                # paused: the meter is off
+        window._render_level()
+        assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
+        assert window.level_bar.get() == 0
+    finally:
+        controller.exit()
+
+
+def test_only_a_visible_activity_tab_polls_the_level(tmp_path, model, windows):
+    """drain polls the latest level only while the window shows the Activity tab."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    try:
+        window.drain()
+        window._listening = True                 # the state the last render showed
+        controller.level = 0.4
+
+        # Hidden (never mapped, L27): an idle drain must not touch the meter.
+        window.drain()
+        assert window.level_bar.get() == 0
+
+        # On screen on the Activity tab -- simulated, the window is not mapped.
+        window._visible = True
+        window.drain()
+        assert abs(window.level_bar.get() - 0.4) < 1e-6
+
+        # Another tab: no polling again.
+        window.current_tab = app_helpers.tray_module("window").COMMANDS_TAB
+        controller.level = 0.6
+        window.drain()
+        assert abs(window.level_bar.get() - 0.4) < 1e-6
+    finally:
+        controller.exit()
+
+
+# ---- banners --------------------------------------------------------------
+
+def test_the_error_banner_offers_try_again_and_it_restarts(tmp_path, model, windows):
+    """An error shows "Listening stopped." + Try again, and a click retries."""
+    path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
+    controller = app_helpers.make_controller(path, model,
+                                             chunks=app_helpers.never_ending_audio)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "error", timeout=5)
+        assert drained(window, lambda: bool(window.banner_texts))
+
+        error = window.banners[0]
+        assert error["kind"] == "bad"
+        assert error["retry"] is not None, "the error banner has no Try again"
+        assert error["label"].cget("text").startswith("Listening stopped.")
+
+        write_settings(path, ONE_COMMAND)        # the user fixes settings.json
+        window.try_again_clicked()
+
+        assert app_helpers.wait_until(lambda: controller.listening, timeout=10)
+        assert drained(window, lambda: window.banner_texts == [])
+    finally:
+        controller.exit()
+
+
+def test_the_microphone_warning_banner_dismisses_and_returns_on_a_restart(
+        tmp_path, model, windows):
+    """The v1-01b mic fallback becomes a dismissible warn banner."""
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.status_text == controller.status_text)
+        assert window.banner_texts == []
+
+        controller.events.put({"type": "warning", "message": MIC_WARNING})
+        assert drained(window, lambda: window.banner_texts == [MIC_WARNING])
+        assert window.banners[0]["kind"] == "warn"
+        assert window.banners[0]["dismiss"] is not None
+        # The tray keeps its one-line warning too (L38: the tooltip is unchanged).
+        assert MIC_WARNING in controller.tooltip
+
+        window.dismiss_mic_warning_clicked()
+        assert drained(window, lambda: window.banner_texts == [])
+        assert controller.snapshot()["mic_warning_dismissed"] is True
+
+        # The next start resets everything, so nothing stays silently dismissed.
+        assert controller.stop_listener() is True
+        assert controller.start_listener() is True
+        snapshot = controller.snapshot()
+        assert snapshot["mic_warning"] is None
+        assert snapshot["mic_warning_dismissed"] is False
+    finally:
+        controller.exit()
+
+
+def test_one_banner_per_skipped_phrase_names_the_unknown_word(tmp_path, model,
+                                                              windows):
+    """An unlearnable phrase gets its own warn banner, phrase and word named."""
+    path = write_settings(tmp_path / "unknown.json", BAD_COMMAND)
+    controller = app_helpers.make_controller(path, model,
+                                             chunks=app_helpers.never_ending_audio)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert drained(window, lambda: bool(window.banner_texts))
+
+        warn = [banner for banner in window.banners if banner["kind"] == "warn"]
+        assert len(warn) == 1, window.banner_texts
+        text = warn[0]["label"].cget("text")
+        assert "zorbnic" in text and "zorbnic clip that" in text
+        assert "no command left" in controller.message
+    finally:
+        controller.exit()
+
+
+# ---- the Last-trigger card ----------------------------------------------
+
+def test_the_last_trigger_card_is_empty_before_any_trigger(controller, windows):
+    """Before a trigger: the design's invitation, no detail row, no age."""
+    window_module = app_helpers.tray_module("window")
+    window = windows(controller)
+    window.drain()
+
+    assert window.last_empty_label.grid_info() != {}
+    assert window.last_empty_label.cget("text") == window_module.LAST_EMPTY
+    assert window.last_detail.grid_info() == {}
+    assert window.last_age_label.cget("text") == ""
+
+
+def test_a_fired_wav_fills_the_last_trigger_card(tmp_path, model, windows):
+    """phrase, the keycaps, "pressed at HH:MM:SS", the big % and the age."""
+    widgets = app_helpers.tray_module("widgets")
+    ui_theme = app_helpers.tray_module("ui_theme")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(
+        path, model, chunks=lambda: wav_chunks("phrase.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: len(controller.snapshot()["history"]) >= 1, timeout=10)
+        window.drain()
+
+        assert window.last_empty_label.grid_info() == {}
+        assert window.last_detail.grid_info() != {}
+        assert window.last_phrase_label.cget("text") == PHRASE
+        assert window.last_pct_label.cget("text") == "100%"
+        assert window.last_pct_label.cget("text_color") == ui_theme.OK
+        assert re.match(r"pressed at \d\d:\d\d:\d\d",
+                        window.last_time_label.cget("text"))
+        assert window.keys_frame is not None
+        assert widgets.keycap_texts(window.keys_frame) == ["Alt", "C"]
+        assert window.last_age_label.cget("text") == "just now"
+    finally:
+        controller.exit()
+
+
+@pytest.mark.parametrize("seconds, text", [(2, "just now"), (9, "9 s ago"),
+                                           (95, "1 min ago"), (600, "10 min ago")])
+def test_the_age_hint_wording(seconds, text):
+    """The design's tickAgo wording, including the 60 s roll-over."""
+    window_module = app_helpers.tray_module("window")
+    assert window_module.StatusWindow._age_text(seconds) == text
+
+
+# ---- the Recent card -----------------------------------------------------
+
+def test_the_recent_chips_name_the_outcome_and_its_colour(controller, windows):
+    """fired -> ok "Pressed Alt+C", cooldown -> warn, low confidence -> bad."""
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller)
+    moment = time.time()
+    with controller._run_lock:
+        # Oldest first, as the controller appends them.
+        controller.history.extend([
+            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+             "confidence": 0.4, "outcome": "ignored: low-confidence"},
+            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+             "confidence": 1.0, "outcome": "ignored: cooldown"},
+            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+             "confidence": 1.0, "outcome": "fired"},
+        ])
+    window.drain()
+
+    rows = window.recent_rows
+    assert len(rows) == 3, rows
+    assert [row["chip"].cget("text") for row in rows] == [
+        "Pressed Alt+C", "Cooldown", "Low confidence"]
+    assert [row["confidence"].cget("text") for row in rows] == ["100%", "100%", "40%"]
+    for row, token in zip(rows, ("ok", "warn", "bad")):
+        assert row["chip"].cget("fg_color") == ui_theme.CHIP_BG[token]
+        assert row["chip"].cget("text_color") == ui_theme.TOKENS[token]
+    # An ignored row's phrase is muted, a fired one is normal text.
+    assert rows[0]["phrase"].cget("text_color") == ui_theme.TEXT
+    assert rows[1]["phrase"].cget("text_color") == ui_theme.MUTED
+    assert rows[2]["phrase"].cget("text_color") == ui_theme.MUTED
+
+
+def test_clear_empties_the_recent_card(controller, windows):
+    """The Clear link empties the controller's history and the rows go away."""
+    window_module = app_helpers.tray_module("window")
+    window = windows(controller)
+    with controller._run_lock:
+        controller.history.append({"time": time.time(), "phrase": PHRASE,
+                                   "hotkey": "alt+c", "confidence": 1.0,
+                                   "outcome": "fired"})
+    window.drain()
+    assert len(window.recent_rows) == 1
+    assert window.recent_rows[0]["frame"].grid_info() != {}
+    assert window.recent_empty.grid_info() == {}
+
+    window.clear_recent_clicked()
+    window.drain()
+
+    assert controller.snapshot()["history"] == ()
+    assert window.recent_rows[0]["frame"].grid_info() == {}
+    assert window.recent_empty.grid_info() != {}
+    assert window.recent_empty.cget("text") == window_module.RECENT_EMPTY
+
+
+def test_twenty_one_events_show_twenty_rows_newest_first_and_reuse_them(controller,
+                                                                       windows):
+    """20 of 21 rows, newest first; a later event keeps every existing widget."""
+    window = windows(controller)
+    with controller._run_lock:
+        for index in range(21):
+            controller.history.append({"time": 0.0, "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+    window.drain()
+
+    rows = window.recent_rows
+    assert len(rows) == 20, len(rows)
+    assert rows[0]["phrase"].cget("text") == "phrase 20"
+    assert rows[-1]["phrase"].cget("text") == "phrase 1"
+    first = [id(row["frame"]) for row in rows]
+
+    with controller._run_lock:
+        controller.history.append({"time": 0.0, "phrase": "phrase 21",
+                                   "hotkey": "alt+c", "confidence": 1.0,
+                                   "outcome": "fired"})
+    window.request("refresh")
+    window.drain()
+
+    assert len(window.recent_rows) == 20
+    assert [id(row["frame"]) for row in window.recent_rows] == first
+    assert window.recent_rows[0]["phrase"].cget("text") == "phrase 21"
+
+
+def test_a_long_phrase_is_ellipsized(controller, windows):
+    """The design's ellipsis: a phrase wider than the row is cut with "...".
+    """
+    window_module = app_helpers.tray_module("window")
+    window = windows(controller)
+    long_phrase = "the weather is nice today and tomorrow as well"
+    with controller._run_lock:
+        controller.history.append({"time": 0.0, "phrase": long_phrase,
+                                   "hotkey": "alt+c", "confidence": 1.0,
+                                   "outcome": "fired"})
+    window.drain()
+
+    shown = window.recent_rows[0]["phrase"].cget("text")
+    assert len(shown) == window_module.RECENT_PHRASE_MAX
+    assert shown.endswith("\u2026")
+    assert shown == long_phrase[:window_module.RECENT_PHRASE_MAX - 1] + "\u2026"
+
+
+# ---- the shared widgets and the tints ------------------------------------
+
+def test_the_keycaps_helper_draws_the_design_labels(controller, windows):
+    """ctrl+shift+f1 -> Ctrl, Shift, F1, separated by "+"."""
+    widgets = app_helpers.tray_module("widgets")
+    window = windows(controller)
+
+    frame = widgets.keycaps(window.activity_tab, "ctrl+shift+f1")
+
+    assert widgets.keycap_texts(frame) == ["Ctrl", "Shift", "F1"]
+    assert [child.cget("text") for child in frame.winfo_children()] == [
+        "Ctrl", "+", "Shift", "+", "F1"]
+    assert widgets.pretty_key("space") == "Space"
+    assert widgets.pretty_key("m") == "M"
+    assert widgets.pretty_key("esc") == "Esc"
+
+
+def test_the_theme_tints_are_the_design_color_mix_values():
+    """Every precomputed tint equals its design color-mix() recomputed."""
+    ui_theme = app_helpers.tray_module("ui_theme")
+
+    def mix(base, token, share):
+        def channels(one_base, one_token):
+            values = []
+            for index in (1, 3, 5):
+                values.append(round(share * int(one_token[index:index + 2], 16)
+                                    + (1 - share) * int(one_base[index:index + 2], 16)))
+            return "".join(f"{value:02x}" for value in values)
+
+        return tuple("#" + channels(base[mode], token[mode])
+                     for mode in (0, 1))
+
+    for token in ("ok", "warn", "bad"):
+        source = ui_theme.TOKENS[token]
+        banner = mix(ui_theme.SURFACE, source, 0.12)
+        assert ui_theme.BANNER_BG[token] == banner
+        assert ui_theme.BANNER_BORDER[token] == mix(banner, source, 0.35)
+        assert ui_theme.CHIP_BG[token] == mix(ui_theme.SURFACE, source, 0.14)
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 74ff159..c815a69 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -135,7 +135,7 @@ def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windo
             lambda: sender.calls[:2] == ["ctrl+f1", "alt+c"], timeout=HISTORY_WAIT
         ), sender.calls
         window.drain()
-        rows = [label.cget("text") for label in window.command_labels]
+        rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
         assert EDITOR_PHRASE in rows[1] and "ctrl+f1" in rows[1]
         assert window.form_open is False
@@ -419,7 +419,7 @@ def test_a_save_while_paused_keeps_paused_and_the_status_tab_follows(tmp_path, m
         assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE,
                                                                            EDITOR_PHRASE]
         window.drain()
-        rows = [label.cget("text") for label in window.command_labels]
+        rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
         assert EDITOR_PHRASE in rows[1]
         # L19 after an apply made outside the dispatcher: tray and window agree
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index d1e9910..4485859 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -16,12 +16,14 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
                     "customtkinter"]
 # import name -> distribution name, only where they differ
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
-PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
-                   "listener.py", "settings.py", "instance_lock.py", "autostart.py",
-                   "quit_request.py", "version.py", "icons.py", "ui_theme.py"]
+PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "widgets.py",
+                   "controller.py", "listener.py", "settings.py",
+                   "instance_lock.py", "autostart.py", "quit_request.py",
+                   "version.py", "icons.py", "ui_theme.py"]
 LOCAL_MODULES = {"app", "autostart", "controller", "icons", "instance_lock",
                  "listener", "model_locator", "quit_request", "self_test",
-                 "settings", "tray", "ui_theme", "version", "window"}
+                 "settings", "tray", "ui_theme", "version", "widgets",
+                 "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_window.py b/tests/test_window.py
index 8bef835..a7e69c0 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -31,6 +31,7 @@ import tkinter
 import pytest
 
 import app_helpers
+import editor_helpers
 
 PHRASE = "discord clip that"
 HISTORY_WAIT = 10.0   # two utterances of a 5 s fixture, decoded faster than real time
@@ -104,8 +105,12 @@ def settle(window, controller):
 # ---- the command list -----------------------------------------------------
 
 def test_window_lists_every_command_from_settings(tmp_path, model, windows):
-    """Two commands in the settings file: two read-only rows, phrase and hotkey."""
-    window_module = app_helpers.tray_module("window")
+    """Two commands in the settings file: two rows, phrase and hotkey.
+
+    v2-02 moved the command list off the Activity tab (the design has no such
+    card there): the Commands tab is where the app shows them, so this reads its
+    rows. Word for word the same fields as before.
+    """
     path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
     controller = make_controller(
         tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
@@ -114,40 +119,59 @@ def test_window_lists_every_command_from_settings(tmp_path, model, windows):
         assert controller.start_listener() is True
 
         window.drain()
+        editor_helpers.open_commands(window)
 
-        rows = [label.cget("text") for label in window.command_labels]
+        rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
         assert PHRASE in rows[0] and "alt+c" in rows[0]
         assert "the weather is nice today" in rows[1] and "ctrl+f1" in rows[1]
         # confidence and cooldown are the settings' numbers, read-only.
         assert "0.90" in rows[0] and "3s" in rows[0]
-        assert window_module.NO_COMMANDS not in " ".join(rows)
+        assert all(row.strip() for row in rows)
     finally:
         controller.exit()
 
 
 def test_window_says_so_before_any_command_is_loaded(controller, windows):
-    """Never started (`--paused`): no settings load, one placeholder row."""
-    window_module = app_helpers.tray_module("window")
+    """Never started (`--paused`): no settings load, the tab counts 0 commands.
+
+    Pre-v2 the Activity tab showed a "no commands loaded yet" placeholder row;
+    the v2 shell says the same thing as the Commands segment's count and shows
+    no editor row before the file is read.
+    """
     window = windows(controller)
 
     window.drain()
 
-    rows = [label.cget("text") for label in window.command_labels]
-    assert rows == [window_module.NO_COMMANDS]
+    assert list(window.tabs.cget("values"))[1] == "Commands (0)"
+    assert window.editor_rows == []
     assert controller.commands == ()
+    assert controller.settings is None
+
 
+def test_an_unchanged_recent_list_is_not_rebuilt(tmp_path, model, windows):
+    """The drain repaints only what changed: same row widgets, no new ones.
 
-def test_an_unchanged_command_list_is_not_rebuilt(controller, windows):
-    """The drain repaints only what changed: same label objects, no new widgets."""
+    v2-02 reuses the Recent rows (the v1 window rebuilt them, measured 61.3 ms
+    and 0 of 20 kept); the same rule the old command list followed.
+    """
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = make_controller(
+        tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
     window = windows(controller)
-    window.drain()
-    first = [id(label) for label in window.command_labels]
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_history(controller, 1)
+        window.drain()
+        first = [id(row["frame"]) for row in window.recent_rows]
+        assert len(first) == 1, first
 
-    window.request("refresh")
-    window.drain()
+        window.request("refresh")
+        window.drain()
 
-    assert [id(label) for label in window.command_labels] == first
+        assert [id(row["frame"]) for row in window.recent_rows] == first
+    finally:
+        controller.exit()
 
 
 def test_an_idle_drain_reads_no_state(controller, windows):
@@ -169,8 +193,8 @@ def test_an_idle_drain_reads_no_state(controller, windows):
 # ---- recent triggers ------------------------------------------------------
 
 def test_a_trigger_shows_the_newest_recent_row_as_fired(tmp_path, model, windows):
-    """A real WAV run: time, phrase, 2-decimal confidence and "fired" (accent)."""
-    window_module = app_helpers.tray_module("window")
+    """A real WAV run: time, phrase, 100% and the "Pressed Alt+C" chip (ok)."""
+    ui_theme = app_helpers.tray_module("ui_theme")
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
     controller = make_controller(
         tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase.wav"))
@@ -181,20 +205,22 @@ def test_a_trigger_shows_the_newest_recent_row_as_fired(tmp_path, model, windows
 
         window.drain()
 
-        rows = [label.cget("text") for label in window.recent_labels]
-        assert len(rows) == 1, rows
-        assert PHRASE in rows[0]
-        assert "1.00" in rows[0]                 # Windows TTS decodes at 1.0 (L1)
-        assert re.match(r"\d\d:\d\d:\d\d  ", rows[0]), rows[0]
-        assert rows[0].endswith("fired")
-        assert window.recent_labels[0].cget("text_color") == window_module.ACCENT
+        assert len(window.recent_rows) == 1, window.recent_rows
+        row = window.recent_rows[0]
+        assert row["phrase"].cget("text") == PHRASE
+        assert row["confidence"].cget("text") == "100%"   # Windows TTS is 1.0 (L1)
+        assert re.match(r"\d\d:\d\d:\d\d", row["time"].cget("text"))
+        assert row["chip"].cget("text") == "Pressed Alt+C"
+        assert row["chip"].cget("fg_color") == ui_theme.CHIP_BG["ok"]
+        assert row["chip"].cget("text_color") == ui_theme.OK
+        assert row["phrase"].cget("text_color") == ui_theme.TEXT
     finally:
         controller.exit()
 
 
-def test_a_cooldown_repeat_shows_as_ignored(tmp_path, model, windows):
-    """A twice: newest row "ignored: cooldown" (muted), the fired one below it."""
-    window_module = app_helpers.tray_module("window")
+def test_a_cooldown_repeat_shows_as_an_ignored_row(tmp_path, model, windows):
+    """A twice: newest row's "Cooldown" chip (warn), the fired one below it."""
+    ui_theme = app_helpers.tray_module("ui_theme")
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
     controller = make_controller(
         tmp_path, model, path, lambda: app_helpers.wav_chunks("phrase_twice.wav"))
@@ -208,13 +234,13 @@ def test_a_cooldown_repeat_shows_as_ignored(tmp_path, model, windows):
         # Newest first: the ignored repeat, then the fire (L12: events, not a clock).
         outcomes = [entry["outcome"] for entry in snapshot_of(controller)["history"]]
         assert outcomes == ["fired", "ignored: cooldown"]
-        rows = [label.cget("text") for label in window.recent_labels]
+        rows = window.recent_rows
         assert len(rows) == 2, rows
-        assert rows[0].endswith("ignored: cooldown")
-        assert PHRASE in rows[0] and "1.00" in rows[0]
-        assert rows[1].endswith("fired")
-        assert window.recent_labels[0].cget("text_color") == window_module.MUTED
-        assert window.recent_labels[1].cget("text_color") == window_module.ACCENT
+        assert rows[0]["chip"].cget("text") == "Cooldown"
+        assert rows[0]["chip"].cget("fg_color") == ui_theme.CHIP_BG["warn"]
+        assert rows[0]["chip"].cget("text_color") == ui_theme.WARN
+        assert rows[0]["phrase"].cget("text_color") == ui_theme.MUTED
+        assert rows[1]["chip"].cget("text") == "Pressed Alt+C"
     finally:
         controller.exit()
 
@@ -231,21 +257,22 @@ def test_only_the_last_twenty_history_entries_are_shown(controller, windows):
     window = windows(controller)
     window.drain()
 
-    rows = [label.cget("text") for label in window.recent_labels]
+    rows = window.recent_rows
     assert len(rows) == 20, len(rows)
-    assert "phrase 59" in rows[0] and "phrase 40" in rows[-1]
+    assert rows[0]["phrase"].cget("text") == "phrase 59"
+    assert rows[-1]["phrase"].cget("text") == "phrase 40"
 
 
 # ---- warnings and errors --------------------------------------------------
 
-def test_the_notice_line_is_hidden_until_there_is_something_to_say(tmp_path, model,
-                                                                  windows):
-    """No warning or error: hidden. A dead phrase: the warning and the error."""
+def test_the_banners_are_hidden_until_there_is_something_to_say(tmp_path, model,
+                                                                windows):
+    """No warning or error: no banner. A dead phrase: the skipped and error ones."""
     empty = app_helpers.make_controller(tmp_path / "settings.json", model)
     try:
         window = windows(empty)
         window.drain()
-        assert window.notice_label.grid_info() == {}
+        assert window.banner_texts == []
     finally:
         empty.exit()
 
@@ -260,10 +287,10 @@ def test_the_notice_line_is_hidden_until_there_is_something_to_say(tmp_path, mod
 
         window.drain()
 
-        notice = window.notice_label.cget("text")
-        assert "zorbnic" in notice
-        assert "no command left" in notice
-        assert window.notice_label.grid_info() != {}
+        texts = window.banner_texts
+        assert any("zorbnic" in text for text in texts), texts
+        assert any("no command left" in text for text in texts), texts
+        assert any(text.startswith("Listening stopped.") for text in texts), texts
     finally:
         controller.exit()
 
@@ -308,8 +335,8 @@ def test_status_agrees_after_an_error(tmp_path, model, windows):
         assert window.status_text == controller.status_text
         assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
         assert window.status_text.startswith("error: ")
-        window_module = app_helpers.tray_module("window")
-        assert window.dot_colour == window_module.DOT_COLOURS["error"]
+        ui_theme = app_helpers.tray_module("ui_theme")
+        assert window.orb_colour == ui_theme.ORB_BAD
     finally:
         tray.stop()
         controller.exit()
diff --git a/ui_theme.py b/ui_theme.py
index 7e590f8..5b5f804 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -17,6 +17,9 @@ The orb tints are `color-mix(in srgb, <state> 16%, transparent)` over the window
 colour, precomputed with the same arithmetic the browser does
 (0.16 * state + 0.84 * win, per channel): measured #d7f0e5/#1a332b (ok),
 #f5ecdb/#383021 (warn), #f5dee0/#382226 (bad) as (light, dark).
+
+The Activity tab's banner and chip tints (v2-02) are the design's own
+`color-mix()` values, precomputed the same way: see BANNER_* and CHIP_* below.
 """
 
 import tkinter
@@ -44,6 +47,30 @@ ORB_OK = ("#d7f0e5", "#1a332b")
 ORB_WARN = ("#f5ecdb", "#383021")
 ORB_BAD = ("#f5dee0", "#382226")
 
+# The Activity tab's banner and chip tints (v2-02). A `color-mix()` cannot be
+# handed to one CustomTkinter colour, so each is precomputed with the browser's
+# arithmetic (0.p * mix token + 0.(1-p) * base, per channel, rounded); every
+# constant names its design source below. A mix with `transparent` is composited
+# over the colour that ends up underneath it: a banner's border over the banner's
+# own background, a chip's background over the card's surface.
+# BANNER_*_BG   = color-mix(in srgb, <token> 12%, var(--surface))
+BANNER_OK_BG = ("#e7f9ef", "#1f3330")      # ok 12% over surface
+BANNER_WARN_BG = ("#fdf6e8", "#363129")    # warn 12% over surface
+BANNER_BAD_BG = ("#fdecec", "#35262d")     # bad 12% over surface
+# BANNER_*_BORDER = color-mix(in srgb, <token> 35%, transparent) over the banner
+BANNER_OK_BORDER = ("#a9e8c6", "#27684a")  # ok 35% over BANNER_OK_BG
+BANNER_WARN_BORDER = ("#f9deac", "#785e30")  # warn 35% over BANNER_WARN_BG
+BANNER_BAD_BORDER = ("#f8baba", "#76393e")  # bad 35% over BANNER_BAD_BG
+# CHIP_*_BG = color-mix(in srgb, <token> 14%, transparent) over the card
+CHIP_OK_BG = ("#e3f7ec", "#203732")        # ok 14% over surface
+CHIP_WARN_BG = ("#fdf4e4", "#3a3329")      # warn 14% over surface
+CHIP_BAD_BG = ("#fde8e8", "#3a282e")       # bad 14% over surface
+
+BANNER_BG = {"ok": BANNER_OK_BG, "warn": BANNER_WARN_BG, "bad": BANNER_BAD_BG}
+BANNER_BORDER = {"ok": BANNER_OK_BORDER, "warn": BANNER_WARN_BORDER,
+                 "bad": BANNER_BAD_BORDER}
+CHIP_BG = {"ok": CHIP_OK_BG, "warn": CHIP_WARN_BG, "bad": CHIP_BAD_BG}
+
 # The design's card/tab radius and the smaller input/button one.
 RADIUS = 10
 RADIUS_S = 7
diff --git a/widgets.py b/widgets.py
new file mode 100644
index 0000000..8f6bfae
--- /dev/null
+++ b/widgets.py
@@ -0,0 +1,87 @@
+"""The small design widgets the tabs share (v2-02): keycaps and a chip.
+
+Every colour comes from ui_theme; nothing here reads app state, starts a thread
+or touches Tk's event loop, so the window calls these on the main thread only.
+The design source is design/ui-v2.html: `.kbd`/`.plus` (:90-91, keycaps) and
+`.chip` (:124-127).
+
+Keycap labels follow the design's own `pretty()` (:361): Ctrl/Alt/Shift/Win/
+Space/Enter/Tab/Esc get their names, a single letter is uppercased and `f1`-`f12`
+become `F1`-`F12`; anything else is shown as written.
+"""
+
+import customtkinter as ctk
+
+import ui_theme
+
+# The design's pretty names (ui-v2.html:361, lowercase keys).
+KEY_NAMES = {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win",
+             "space": "Space", "enter": "Enter", "tab": "Tab", "esc": "Esc"}
+
+KBD_HEIGHT = 22          # design: .kbd height: 22px
+KBD_RADIUS = 5           # design: .kbd border-radius: 5px
+CHIP_HEIGHT = 20         # design: .chip 2px 8px padding at font-size 11
+CHIP_RADIUS = 10
+
+
+def pretty_key(key):
+    """The keycap label for one part of a hotkey ("c" -> "C", "f1" -> "F1")."""
+    name = str(key).strip()
+    lower = name.lower()
+    if lower in KEY_NAMES:
+        return KEY_NAMES[lower]
+    if len(name) == 1:
+        return name.upper()
+    if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
+        return "F" + lower[1:]
+    return name
+
+
+def hotkey_label(hotkey):
+    """The keycap labels of a whole hotkey, without the "+" separators."""
+    return [pretty_key(part) for part in str(hotkey).split("+") if part.strip()]
+
+
+def keycaps(parent, hotkey):
+    """A frame of keycap labels for one hotkey ("alt+c" -> Alt + C).
+
+    One shared CTkFont for every cap (a font per label would be 2 Tk objects per
+    key); the CTkLabel pads its text by min(corner_radius, height/2), which is the
+    design's `padding: 0 7px` (ctk_label.py `_create_grid`).
+    """
+    frame = ctk.CTkFrame(parent, fg_color="transparent")
+    font = ui_theme.font(12, "bold")          # design: 11.5px semibold
+    column = 0
+    for index, part in enumerate(str(hotkey).split("+")):
+        if part.strip() == "":
+            continue
+        if column:
+            ctk.CTkLabel(frame, text="+", font=ui_theme.font(11),
+                         text_color=ui_theme.FAINT).grid(row=0, column=column,
+                                                         padx=2)
+            column += 1
+        ctk.CTkLabel(frame, text=pretty_key(part), height=KBD_HEIGHT,
+                     corner_radius=KBD_RADIUS,
+                     fg_color=ui_theme.SURFACE_2, text_color=ui_theme.TEXT,
+                     border_width=1, border_color=ui_theme.BORDER,
+                     font=font).grid(row=0, column=column)
+        column += 1
+    return frame
+
+
+def keycap_texts(frame):
+    """The keycap labels a `keycaps()` frame holds, without the "+" separators."""
+    return [child.cget("text") for child in frame.winfo_children()
+            if child.cget("text") != "+"]
+
+
+def chip(parent, text, token):
+    """A chip label in `token`'s colour over its 14 % tint (design .chip).
+
+    token: "ok" (fired), "warn" (cooldown) or "bad" (low confidence).
+    """
+    return ctk.CTkLabel(parent, text=text, height=CHIP_HEIGHT,
+                        corner_radius=CHIP_RADIUS,
+                        fg_color=ui_theme.CHIP_BG[token],
+                        text_color=ui_theme.TOKENS[token],
+                        font=ui_theme.font(11, "bold"))
diff --git a/window.py b/window.py
index 6a9111f..af00eea 100644
--- a/window.py
+++ b/window.py
@@ -92,6 +92,7 @@ import autostart
 import icons
 import settings
 import ui_theme
+import widgets
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 from listener import input_device_names, unknown_words
 
@@ -134,11 +135,8 @@ FOOTER_OFFLINE = "Offline \u00b7 nothing leaves this PC"
 FOOTER_TRAY = "Close hides to tray"
 
 # The design's state colours (ui_theme ok/warn/bad), as (light, dark) tuples.
-ACCENT = ui_theme.ACCENT  # the one accent colour: a fired trigger
 MUTED = ui_theme.MUTED
 WARNING = ui_theme.WARN
-DOT_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.MUTED,
-               STATE_ERROR: ui_theme.BAD}
 ORB_COLOURS = {STATE_LISTENING: ui_theme.ORB_OK, STATE_PAUSED: ui_theme.ORB_WARN,
                STATE_ERROR: ui_theme.ORB_BAD}
 CORE_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.WARN,
@@ -156,8 +154,15 @@ THEME_SAVE_RUNNING = ("the theme was not saved: a save is already running, so "
                       "pick it again in a moment")
 THEME_NOT_LOADED = ("the theme was not saved: the settings are still loading, "
                     "so pick it again in a moment")
-NO_COMMANDS = "No commands loaded yet \u2014 turn Listening on"
-NOTHING_YET = "nothing yet"
+
+# ---- the Activity tab (v2-02, design #p-activity) --------------------------
+LISTENING_STOPPED = "Listening stopped."
+TRY_AGAIN = "Try again"
+LAST_EMPTY = "Say one of your commands. It shows here."
+RECENT_EMPTY = "No activity yet"
+LEVEL_OFF = "off"            # the meter's dB cell while not listening
+LEVEL_HOT = 0.85             # above this share the meter turns warn
+RECENT_PHRASE_MAX = 24       # characters before a Recent phrase is ellipsized
 
 REQUEST_REFRESH = "refresh"
 REQUEST_OPEN = "open"
@@ -189,8 +194,14 @@ class StatusWindow:
         self.on_exit = on_exit
         self.drain_ms = drain_ms
         self.requests = queue.Queue()   # written from any thread, read by drain()
-        self.command_labels = []
-        self.recent_labels = []
+        # The Activity tab (v2-02): the banners on show, the Recent rows (built
+        # once, then UPDATED in place), and the last trigger the card shows.
+        self.banners = []
+        self.banner_key = None
+        self.recent_rows = []
+        self.keys_frame = None
+        self._keys_hotkey = None
+        self._last_trigger = None
         # The Commands tab (v1-01a): one dict per row, the inline form's state.
         self.tabs = None
         self.editor_rows = []
@@ -252,13 +263,15 @@ class StatusWindow:
     # ---- read-only view (used by the tests too) ---------------------------
     @property
     def status_text(self):
-        """Exactly the text the header shows."""
+        """Exactly the status the controller last painted (the header shows it)."""
         self._assert_main_thread()
-        return self.status_label.cget("text")
+        return self._rendered.get("status", "")
 
     @property
-    def dot_colour(self):
-        return self._rendered.get("dot", MUTED)
+    def banner_texts(self):
+        """The Activity tab's banners, top to bottom."""
+        self._assert_main_thread()
+        return [banner["label"].cget("text") for banner in self.banners]
 
     @property
     def orb_colour(self):
@@ -307,6 +320,13 @@ class StatusWindow:
         if work or self._dirty:
             self._dirty = False
             self._render()
+        if self._visible and self.current_tab == ACTIVITY_TAB:
+            # The meter and the age hint change WITHOUT an event (a level arrives
+            # up to 10 times a second), so they are polled here -- and only while
+            # the Activity tab is really on screen. Both are plain attribute
+            # reads plus a cached configure, never a whole repaint.
+            self._render_level()
+            self._render_age()
         if self._exit_requested:
             self._shutdown()
         elif self._running:
@@ -458,42 +478,120 @@ class StatusWindow:
             row=0, column=1, sticky="e")
 
     def _build_status(self, tab):
-        """Everything v0-05 showed, as the Activity panel (v2-02 restyles it)."""
+        """The Activity tab (design #p-activity): banners, Last trigger,
+        Microphone (live level) and Recent, in that order."""
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
-        tab.grid_rowconfigure(4, weight=1)
-
-        header = ctk.CTkFrame(tab, fg_color="transparent")
-        header.grid(row=0, column=0, sticky="ew", padx=16, pady=(6, 6))
-        header.grid_columnconfigure(1, weight=1)
-        self.dot_label = ctk.CTkLabel(header, text="\u25cf", width=18,
-                                      font=ctk.CTkFont(size=18), text_color=MUTED)
-        self.dot_label.grid(row=0, column=0, padx=(0, 8))
-        # The controller's own status line ("listening (1 command)", "paused
-        # (listener ended)", "error: ..."): the L19 agreement every test reads.
-        self.status_label = ctk.CTkLabel(header, text="paused", anchor="w")
-        self.status_label.grid(row=0, column=1, sticky="w")
-
-        ctk.CTkLabel(tab, text="Commands", anchor="w",
-                     font=ui_theme.font(12, "bold")).grid(
-            row=1, column=0, sticky="ew", padx=16)
-        self.commands_frame = ctk.CTkFrame(tab, fg_color="transparent")
-        self.commands_frame.grid(row=2, column=0, sticky="new", padx=16, pady=(2, 10))
-        self.commands_frame.grid_columnconfigure(0, weight=1)
+        tab.grid_rowconfigure(0, weight=1)
+        # The design's .body scrolls: twenty Recent rows can outgrow the window.
+        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
+        scroller.grid_columnconfigure(0, weight=1)
 
-        ctk.CTkLabel(tab, text="Recent", anchor="w",
-                     font=ui_theme.font(12, "bold")).grid(
-            row=3, column=0, sticky="ew", padx=16)
-        self.recent_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent",
-                                                   height=200)
-        self.recent_frame.grid(row=4, column=0, sticky="nsew", padx=16, pady=(2, 6))
+        # Only when needed: an error, the mic fallback, a skipped phrase.
+        self.banners_frame = ctk.CTkFrame(scroller, fg_color="transparent")
+        self.banners_frame.grid(row=0, column=0, sticky="ew", padx=12)
+        self.banners_frame.grid_columnconfigure(0, weight=1)
+
+        # ---- Last trigger ------------------------------------------------
+        last_card = self._card(scroller, 1)
+        self._card_label(last_card, "LAST TRIGGER").grid(
+            row=0, column=0, sticky="w", padx=14, pady=(12, 8))
+        self.last_age_label = ctk.CTkLabel(
+            last_card, text="", anchor="e",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
+        self.last_age_label.grid(row=0, column=1, sticky="e", padx=14,
+                                 pady=(12, 8))
+        self.last_empty_label = ctk.CTkLabel(
+            last_card, text=LAST_EMPTY, anchor="center",
+            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.FAINT)
+        self.last_empty_label.grid(row=1, column=0, columnspan=2, sticky="ew",
+                                   padx=14, pady=(0, 14))
+        self.last_detail = ctk.CTkFrame(last_card, fg_color="transparent")
+        self.last_detail.grid(row=1, column=0, columnspan=2, sticky="ew",
+                              padx=14, pady=(0, 14))
+        self.last_detail.grid_columnconfigure(0, weight=1)
+        self.last_detail.grid_remove()
+        self.last_phrase_label = ctk.CTkLabel(
+            self.last_detail, text="", anchor="w",
+            font=ui_theme.font(16, "bold"), text_color=ui_theme.TEXT)
+        self.last_phrase_label.grid(row=0, column=0, sticky="w")
+        self.last_pct_label = ctk.CTkLabel(
+            self.last_detail, text="", anchor="e",
+            font=ui_theme.font(22, "bold"), text_color=ui_theme.OK)
+        self.last_pct_label.grid(row=0, column=1, rowspan=2, sticky="ne",
+                                 padx=(8, 0))
+        ctk.CTkLabel(self.last_detail, text="confidence", anchor="e",
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=ui_theme.FAINT).grid(row=1, column=1,
+                                                     sticky="ne", padx=(8, 0))
+        self.last_meta = ctk.CTkFrame(self.last_detail, fg_color="transparent")
+        self.last_meta.grid(row=1, column=0, sticky="w", pady=(4, 0))
+        self.keys_holder = ctk.CTkFrame(self.last_meta, fg_color="transparent")
+        self.keys_holder.grid(row=0, column=0)
+        self.last_time_label = ctk.CTkLabel(
+            self.last_meta, text="", anchor="w",
+            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.MUTED)
+        self.last_time_label.grid(row=0, column=1, padx=(10, 0))
+
+        # ---- Microphone (the live level of the chunk just read) ----------
+        mic_card = self._card(scroller, 2)
+        self._card_label(mic_card, "MICROPHONE").grid(
+            row=0, column=0, sticky="w", padx=14, pady=(12, 8))
+        self.mic_name_label = ctk.CTkLabel(
+            mic_card, text="", anchor="e",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.FAINT)
+        self.mic_name_label.grid(row=0, column=1, sticky="e", padx=14,
+                                 pady=(12, 8))
+        meter_row = ctk.CTkFrame(mic_card, fg_color="transparent")
+        meter_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14,
+                       pady=(0, 14))
+        meter_row.grid_columnconfigure(0, weight=1)
+        self.level_bar = ctk.CTkProgressBar(
+            meter_row, height=8, corner_radius=4, border_width=0,
+            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.OK)
+        self.level_bar.grid(row=0, column=0, sticky="ew")
+        self.level_bar.set(0)
+        self.level_db_label = ctk.CTkLabel(
+            meter_row, text=LEVEL_OFF, width=44, anchor="e",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
+        self.level_db_label.grid(row=0, column=1, padx=(10, 0))
+
+        # ---- Recent ------------------------------------------------------
+        recent_card = self._card(scroller, 3)
+        self._card_label(recent_card, "RECENT").grid(
+            row=0, column=0, sticky="w", padx=14, pady=(12, 4))
+        self.clear_button = ctk.CTkButton(
+            recent_card, text="Clear", width=44, height=18, corner_radius=5,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_LABEL),
+            command=self.clear_recent_clicked)
+        self.clear_button.grid(row=0, column=1, sticky="e", padx=10,
+                               pady=(12, 4))
+        self.recent_frame = ctk.CTkFrame(recent_card, fg_color="transparent")
+        self.recent_frame.grid(row=1, column=0, columnspan=2, sticky="ew",
+                               padx=8, pady=(0, 10))
         self.recent_frame.grid_columnconfigure(0, weight=1)
+        self.recent_empty = ctk.CTkLabel(
+            self.recent_frame, text=RECENT_EMPTY, anchor="center",
+            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.FAINT)
+        self.recent_empty.grid(row=0, column=0, sticky="ew", pady=14)
+
+    def _card(self, parent, row):
+        """One design card (surface, 10 px radius) in the scrolling body."""
+        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
+                            corner_radius=ui_theme.RADIUS)
+        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 12))
+        card.grid_columnconfigure(0, weight=1)
+        return card
 
-        self.notice_label = ctk.CTkLabel(tab, text="", anchor="w",
-                                         justify="left", wraplength=400,
-                                         text_color=MUTED)
-        self.notice_label.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 12))
-        self.notice_label.grid_remove()
+    @staticmethod
+    def _card_label(parent, text):
+        """The design's .label: 11 px bold uppercase, muted."""
+        return ctk.CTkLabel(parent, text=text, anchor="w",
+                            font=ui_theme.font(ui_theme.FONT_LABEL, "bold"),
+                            text_color=ui_theme.MUTED)
 
     def _build_editor(self, tab):
         """The Commands tab: the rows, the inline form and the delete confirm."""
@@ -1079,10 +1177,11 @@ class StatusWindow:
         self._render_theme()
         snapshot = self.controller.snapshot()
         self._render_status(snapshot)
-        self._render_commands(snapshot["commands"])
-        self._render_history(snapshot["history"])
+        self._render_banners(snapshot)
+        self._render_last(snapshot)
+        self._render_mic_card()
+        self._render_recent(snapshot["history"])
         self._render_autostart(snapshot)
-        self._render_notice(snapshot)
         self._sync_commands_tab(self._count_commands(snapshot))
         self._paint_editor()
 
@@ -1213,13 +1312,11 @@ class StatusWindow:
         self._dirty = True
 
     def _render_status(self, snapshot):
-        if self._rendered.get("status") != snapshot["status_text"]:
-            self._rendered["status"] = snapshot["status_text"]
-            self.status_label.configure(text=snapshot["status_text"])
-        colour = DOT_COLOURS.get(snapshot["state"], DOT_COLOURS[STATE_PAUSED])
-        if self._rendered.get("dot") != colour:
-            self._rendered["dot"] = colour
-            self.dot_label.configure(text_color=colour)
+        """The state itself: the header (orb/title) and the master switch."""
+        self._assert_main_thread()
+        # The status line moved into the header in v2; `status_text` stays the one
+        # value every test compares with the controller's (L19).
+        self._rendered["status"] = snapshot["status_text"]
         self._render_header(snapshot)
         # Compare with the WIDGET, never with the last snapshot: a click already
         # flips the switch before the controller answers, so a REFUSED start
@@ -1232,8 +1329,8 @@ class StatusWindow:
                 self.listening_switch.select()
             else:
                 self.listening_switch.deselect()
-        # Gate 1 (v2-01): the master switch is disabled on an error; the tray's
-        # Listening item is the retry path until v2-02 adds "Try again".
+        # Gate 1 (v2-01): the master switch is disabled on an error; the
+        # Activity tab's error banner carries the "Try again" retry (v2-02).
         state = "disabled" if snapshot["state"] == STATE_ERROR else "normal"
         if self.listening_switch.cget("state") != state:
             self.listening_switch.configure(state=state)
@@ -1352,59 +1449,291 @@ class StatusWindow:
         self._breathe_step = 0
         self._set_core_size(CORE_SIZE)
 
-    def _render_commands(self, commands):
-        if self._rendered.get("commands") == commands:
+    # ---- the Activity tab's four blocks (v2-02) ---------------------------
+    def _render_banners(self, snapshot):
+        """Rebuild the banner stack only when a banner appears or changes."""
+        self._assert_main_thread()
+        specs = self._banner_specs(snapshot)
+        key = tuple((spec["kind"], spec["text"], spec["retry"], spec["dismiss"])
+                    for spec in specs)
+        if key == self.banner_key:
             return
-        self._rendered["commands"] = commands
-        self.command_labels = []               # drop the old widgets FIRST
-        self._clear(self.commands_frame)
-        if not commands:
-            self.command_labels.append(self._label(self.commands_frame, NO_COMMANDS,
-                                                   MUTED))
+        self.banner_key = key
+        self.banners = []                      # drop the old widgets FIRST
+        self._clear(self.banners_frame)
+        for row, spec in enumerate(specs):
+            self.banners.append(self._build_banner(spec, row))
+
+    @staticmethod
+    def _banner_specs(snapshot):
+        """What the Activity tab must warn about, from the controller's state."""
+        specs = []
+        if snapshot["state"] == STATE_ERROR:
+            message = snapshot["message"] or snapshot["status_text"]
+            specs.append({"kind": "bad",
+                          "text": f"{LISTENING_STOPPED} {message}",
+                          "retry": True, "dismiss": False})
+        mic = snapshot["mic_warning"]
+        if mic and not snapshot["mic_warning_dismissed"]:
+            specs.append({"kind": "warn", "text": mic,
+                          "retry": False, "dismiss": True})
+        for warning in snapshot["warnings"]:
+            if warning == mic:
+                continue                       # the mic banner carries it
+            specs.append({"kind": "warn", "text": warning,
+                          "retry": False, "dismiss": False})
+        return specs
+
+    def _build_banner(self, spec, row):
+        """One design .banner: tinted box, icon, text and an optional action."""
+        self._assert_main_thread()
+        error = spec["kind"] == "bad"
+        banner = ctk.CTkFrame(
+            self.banners_frame, fg_color=ui_theme.BANNER_BG[spec["kind"]],
+            corner_radius=ui_theme.RADIUS, border_width=1,
+            border_color=ui_theme.BANNER_BORDER[spec["kind"]])
+        banner.grid(row=row, column=0, sticky="ew", pady=(0, 10))
+        banner.grid_columnconfigure(1, weight=1)
+        ctk.CTkLabel(banner, text="!", width=16, height=16, corner_radius=8,
+                     fg_color=ui_theme.BAD if error else ui_theme.WARN,
+                     text_color="#ffffff" if error else "#1a1a1a",
+                     font=ui_theme.font(11, "bold")).grid(
+            row=0, column=0, sticky="n", padx=(10, 8), pady=10)
+        label = ctk.CTkLabel(banner, text=spec["text"], anchor="w",
+                             justify="left", wraplength=300,
+                             font=ui_theme.font(12), text_color=ui_theme.TEXT)
+        label.grid(row=0, column=1, sticky="ew", pady=10)
+        retry = dismiss = None
+        if spec["retry"]:
+            retry = ctk.CTkButton(
+                banner, text=TRY_AGAIN, width=64, height=20, corner_radius=5,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.ACCENT_2, border_width=0,
+                font=ui_theme.font(ui_theme.FONT_LABEL),
+                command=self.try_again_clicked)
+            retry.grid(row=0, column=2, sticky="e", padx=(4, 10), pady=10)
+        if spec["dismiss"]:
+            dismiss = ctk.CTkButton(
+                banner, text="\u2715", width=18, height=18, corner_radius=5,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.MUTED, border_width=0,
+                font=ui_theme.font(ui_theme.FONT_LABEL),
+                command=self.dismiss_mic_warning_clicked)
+            dismiss.grid(row=0, column=2, sticky="ne", padx=(4, 6), pady=6)
+        return {"kind": spec["kind"], "frame": banner, "label": label,
+                "retry": retry, "dismiss": dismiss}
+
+    def _render_last(self, snapshot):
+        """The Last-trigger card: phrase, keycaps, pressed-at, the big %."""
+        self._assert_main_thread()
+        last = snapshot["last_trigger"]
+        self._last_trigger = last
+        key = None if last is None else (last.get("phrase"), last.get("hotkey"),
+                                         last.get("confidence"),
+                                         last.get("time"))
+        if key == self._rendered.get("last"):
+            return
+        self._rendered["last"] = key
+        if last is None:
+            self.last_detail.grid_remove()
+            self.last_empty_label.grid()
+            self._rendered["age"] = ""
+            self.last_age_label.configure(text="")
+            return
+        self.last_empty_label.grid_remove()
+        self.last_detail.grid()
+        self.last_phrase_label.configure(text=last["phrase"])
+        confidence = last.get("confidence")
+        self.last_pct_label.configure(
+            text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
+        moment = last.get("time")
+        self.last_time_label.configure(
+            text="" if moment is None else "pressed at " + self._clock(moment))
+        self._set_keycaps(last.get("hotkey"))
+        self._render_age()
+
+    def _set_keycaps(self, hotkey):
+        """Draw the hotkey's keycaps once per hotkey (rebuilt only on a change)."""
+        self._assert_main_thread()
+        if hotkey == self._keys_hotkey:
+            return
+        self._keys_hotkey = hotkey
+        self._clear(self.keys_holder)
+        if hotkey:
+            self.keys_frame = widgets.keycaps(self.keys_holder, hotkey)
+            self.keys_frame.grid(row=0, column=0, sticky="w")
+        else:
+            self.keys_frame = None
+
+    def _render_age(self):
+        """The age hint; repainted only when its text changes (at most 1/s)."""
+        self._assert_main_thread()
+        last = self._last_trigger
+        if last is None or last.get("time") is None:
+            text = ""
         else:
-            for command in commands:
-                text = (f'{command["phrase"]}  \u2192  {command["hotkey"]}   '
-                        f'confidence {command["min_confidence"]:.2f}   '
-                        f'cooldown {command["cooldown_sec"]:g}s')
-                self.command_labels.append(self._label(self.commands_frame, text))
-        self._place(self.command_labels)
-
-    def _render_history(self, history):
-        if self._rendered.get("history") == history:
+            text = self._age_text(time.time() - last["time"])
+        if text == self._rendered.get("age"):
+            return
+        self._rendered["age"] = text
+        self.last_age_label.configure(text=text)
+
+    @staticmethod
+    def _age_text(seconds):
+        """The design's age hint: just now / N s ago / N min ago."""
+        age = max(0, round(seconds))
+        if age < 5:
+            return "just now"
+        if age < 60:
+            return f"{age} s ago"
+        return f"{age // 60} min ago"
+
+    def _render_mic_card(self):
+        """The device the app listens on (the same label the header shows)."""
+        self._assert_main_thread()
+        name = self._mic_label()
+        if name == self._rendered.get("mic_name"):
+            return
+        self._rendered["mic_name"] = name
+        self.mic_name_label.configure(text=name)
+
+    def _render_level(self):
+        """Poll the controller's LATEST level (a plain attribute, no snapshot).
+
+        Called from drain while the Activity tab is on screen, so up to 10 times
+        a second: one `set()` and one label, never a whole _render (measured
+        47.6 ms). `self._listening` is the state the last render showed.
+        """
+        self._assert_main_thread()
+        level = self.controller.level if self._listening else None
+        key = None if level is None else round(level, 4)
+        if key == self._rendered.get("level"):
             return
-        self._rendered["history"] = history
-        self.recent_labels = []                # drop the old widgets FIRST
-        self._clear(self.recent_frame)
-        for entry in list(history)[-HISTORY_ROWS:][::-1]:   # newest first
-            confidence = entry["confidence"]
-            shown = "\u2014" if confidence is None else f"{confidence:.2f}"
-            text = (f'{self._clock(entry["time"])}  {entry["phrase"]}  '
-                    f'{shown}  {entry["outcome"]}')
-            fired = entry["outcome"] == "fired"
-            self.recent_labels.append(
-                self._label(self.recent_frame, text, ACCENT if fired else MUTED))
-        if not self.recent_labels:
-            self.recent_labels.append(self._label(self.recent_frame, NOTHING_YET,
-                                                  MUTED))
-        self._place(self.recent_labels)
-
-    def _render_notice(self, snapshot):
-        lines = list(snapshot["errors"]) + list(snapshot["warnings"])
-        # The migration's one line (v1-03 N3): a controller field, not a warning,
-        # because a listener start clears `warnings`.
-        if snapshot["autostart_message"]:
-            lines.append(snapshot["autostart_message"])
-        if snapshot["state"] == STATE_ERROR and snapshot["message"]:
-            lines.append(snapshot["message"])
-        text = "\n".join(lines)
-        if self._rendered.get("notice") == text:
+        self._rendered["level"] = key
+        if level is None:
+            self.level_bar.set(0)
+            self.level_bar.configure(progress_color=ui_theme.OK)
+            self.level_db_label.configure(text=LEVEL_OFF)
             return
-        self._rendered["notice"] = text
-        if text:
-            self.notice_label.configure(text=text)
-            self.notice_label.grid()
+        self.level_bar.set(level)
+        self.level_bar.configure(
+            progress_color=ui_theme.WARN if level > LEVEL_HOT else ui_theme.OK)
+        self.level_db_label.configure(text=self._level_db(level))
+
+    @staticmethod
+    def _level_db(level):
+        """0..1 RMS as decibels; the design's en dash for a silent chunk."""
+        if level <= 0:
+            return "\u2013"
+        return f"{max(-96, round(20 * math.log10(level)))} dB"
+
+    def _render_recent(self, history):
+        """The Recent card: up to 20 rows, created once and UPDATED in place."""
+        self._assert_main_thread()
+        entries = list(history)[-HISTORY_ROWS:][::-1]        # newest first
+        key = tuple((entry["time"], entry["phrase"], entry["confidence"],
+                     entry["outcome"], entry.get("hotkey")) for entry in entries)
+        if key == self._rendered.get("recent"):
+            return
+        self._rendered["recent"] = key
+        for index, entry in enumerate(entries):
+            self._update_recent_row(self._recent_row(index), entry)
+        for row in self.recent_rows[len(entries):]:
+            row["frame"].grid_remove()
+        if entries:
+            self.recent_empty.grid_remove()
+        else:
+            self.recent_empty.grid()
+
+    def _recent_row(self, index):
+        """The row widget at `index`, built ONCE and then reused."""
+        while len(self.recent_rows) <= index:
+            self.recent_rows.append(self._build_recent_row(len(self.recent_rows)))
+        return self.recent_rows[index]
+
+    def _build_recent_row(self, index):
+        frame = ctk.CTkFrame(self.recent_frame, fg_color="transparent")
+        frame.grid(row=index, column=0, sticky="ew")
+        frame.grid_columnconfigure(1, weight=1)
+        row = {"frame": frame,
+               "time": ctk.CTkLabel(frame, text="", width=58, anchor="w",
+                                    font=ui_theme.font(ui_theme.FONT_LABEL),
+                                    text_color=ui_theme.FAINT),
+               "phrase": ctk.CTkLabel(frame, text="", anchor="w",
+                                      font=ui_theme.font(),
+                                      text_color=ui_theme.TEXT),
+               "confidence": ctk.CTkLabel(
+                   frame, text="", width=34, anchor="e",
+                   font=ui_theme.font(ui_theme.FONT_LABEL),
+                   text_color=ui_theme.MUTED),
+               "chip": None}
+        row["time"].grid(row=0, column=0, sticky="w", padx=(8, 0), pady=7)
+        row["phrase"].grid(row=0, column=1, sticky="w", padx=(10, 6), pady=7)
+        row["confidence"].grid(row=0, column=2, sticky="e", padx=(0, 10),
+                                pady=7)
+        return row
+
+    def _update_recent_row(self, row, entry):
+        """Give one reused row this entry's four cells (no widget is created)."""
+        self._assert_main_thread()
+        token, chip_text = self._row_outcome(entry)
+        row["frame"].grid()
+        row["time"].configure(text=self._clock(entry["time"]))
+        row["phrase"].configure(
+            text=self._ellipsis(entry["phrase"]),
+            text_color=ui_theme.TEXT if token == "ok" else ui_theme.MUTED)
+        confidence = entry["confidence"]
+        row["confidence"].configure(
+            text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
+        chip = row["chip"]
+        if chip is None:
+            chip = widgets.chip(row["frame"], chip_text, token)
+            chip.grid(row=0, column=3, sticky="e", padx=(0, 8), pady=7)
+            row["chip"] = chip
         else:
-            self.notice_label.grid_remove()
+            chip.configure(text=chip_text, fg_color=ui_theme.CHIP_BG[token],
+                           text_color=ui_theme.TOKENS[token])
+
+    @staticmethod
+    def _row_outcome(entry):
+        """(token, chip text) for one history row (design .chip.*)."""
+        outcome = str(entry["outcome"])
+        if outcome == "fired":
+            keys = "+".join(widgets.hotkey_label(entry.get("hotkey") or ""))
+            return "ok", ("Pressed " + keys).rstrip()
+        if outcome.endswith("cooldown"):
+            return "warn", "Cooldown"
+        return "bad", "Low confidence"
+
+    @staticmethod
+    def _ellipsis(text, limit=RECENT_PHRASE_MAX):
+        """The design's text-overflow: ellipsis for a Recent phrase."""
+        text = str(text)
+        return text if len(text) <= limit else text[:limit - 1] + "\u2026"
+
+    # ---- the Activity tab's actions ---------------------------------------
+    def clear_recent_clicked(self):
+        """The Recent card's Clear link: empty the controller's history."""
+        self._assert_main_thread()
+        self.controller.clear_history()
+
+    def dismiss_mic_warning_clicked(self):
+        """The microphone banner's dismiss: hidden until the next start."""
+        self._assert_main_thread()
+        self.controller.dismiss_mic_warning()
+
+    def try_again_clicked(self):
+        """The error banner's Try again: start on a worker, never on Tk (L31)."""
+        self._assert_main_thread()
+        threading.Thread(target=self._retry_worker, name=TOGGLE_THREAD,
+                         daemon=True).start()
+
+    def _retry_worker(self):
+        """On TOGGLE_THREAD: a start may join a model load; Tk must not wait."""
+        try:
+            self.controller.start_listener()
+        finally:
+            self.request(REQUEST_REFRESH)   # paint the outcome, even after an error
 
     @staticmethod
     def _label(master, text, colour=None):
```

## Gate 1 decision (Architect)

APPROVE — plan accepted; `ui_theme.py` may gain the precomputed tint tokens (scope amended below).

AMENDED SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state), `window.py` (Activity tab), a small new `widgets.py` (keycaps, chip, tint lookup), `ui_theme.py` (ADD ONLY: the banner background 12 %, chip background 14 % and banner border 35 % tint constants for `ok`/`warn`/`bad`, dark and light, precomputed from the design's `color-mix` values; no existing token changes), tests. Everything else in OUT OF SCOPE and FORBIDDEN PATHS stays as in item.md.

Notes for the builder:
- Put a comment next to each tint constant that gives its `color-mix` source (base token, mix token, percentage). Add a test that recomputes each tint from the base tokens and compares the result.
- Normalise RMS by 32768 and clamp it to 0..1. `array('h')` uses native byte order, which is little-endian on Windows. Pin that with a comment or with `sys.byteorder`.
- Clear `controller.level` (meter shows "off") when the listener stops, errors or pauses. Test it.
- Clear the mic warning, the warning dismissal and the level in `_start_locked`.
- Keep the intent of each rewritten v1 assertion (`test_window.py` lines, `test_commands_editor.py:677`). Do not delete any of them. In the result, list each old assertion beside its new one.
- Keep the level test non-vacuous. Count the level events from `phrase.wav` (the plan gives 6 events in 3 s). Assert at least 1 event and at most 10 per second of audio. Assert that silence chunks are below speech chunks.
- Prove that a level event causes zero `_render` calls with a counter on the real window. Prove that row reuse keeps the same widget ids.
- Add the four proposed lessons to the result under "LESSONS PROPOSED". The Architect files them.

Recommendation: Run the builder on this plan with the amended scope.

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
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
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
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L48 A mutation prints that it APPLIED before its test result is read (a CRLF mismatch silently skipped one). The
  Architect cannot screenshot CTk off-screen (PrintWindow shows stale/white canvases) or on a locked screen. (spot v1-02)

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