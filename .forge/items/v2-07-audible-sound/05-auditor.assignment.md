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

ITEM: v2-07 Sound on trigger is inaudible — replace the 30 ms click with an audible ~150 ms cue; add a "Test" button
TIER: 1
KIND: code
USER-SPEC: user 2026-12-05 "I enabled sound on trigger and it didn't sound anything when triggering" + Architect measurement below; Test button approved by the user (ledger I20)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, measured by the Architect 2026-12-05 on the user's PC, default output "Speakers (HyperX Cloud III S Wireless)"):
- settings.json holds `"sound_on_trigger": true`; a fired command plays nothing the user can hear.
- From source, `sounds.SoundPlayer().play_click()` returns with NO error (175 ms) but the user hears nothing.
- In the same run: `PlaySound('SystemAsterisk', SND_ALIAS)` -> heard; a 400 ms 1 kHz tone, peak 0.5, via SND_MEMORY ->
  heard; `play_click()` played right after that tone (device awake) -> NOT heard.
So the device path works and the headset is not asleep: the cue itself (`sounds.click_wav`, ~30 ms, 1 kHz, exponential
decay DECAY=40, peak 0.5, 16 kHz mono) is too short / too fast-decaying to be heard (or is dropped by the audio engine
as shorter than its buffer period — the investigator: cite evidence either way, do not guess).

WANTED:
1. A new cue in `sounds.py`: ~150 ms (state the exact length and why), clearly audible at normal volume, pleasant
   (e.g. a short two-note blip, ~5 ms fade-in and fade-out so there is no pop), generated in memory with stdlib only
   (`wave`/`array`/`math`; numpy is excluded from the build, L49), still played with the blocking SND_MEMORY call on the
   `vcv-sound` thread (unchanged threading; the listener never waits).
2. Settings tab, "Sound on trigger" row: a small "Test" button that plays the cue once through the SAME player on the
   `vcv-sound` thread (never on Tk's thread); a play error shows in the row's existing sound notice. Works whether the
   switch is on or off.
3. Keep: the settings key, the switch, the fire-only rule, the logged-once error.

SCOPE: `sounds.py`, `controller.py` (a `test_sound()` entry if needed), `window.py` (Test button only), tests.

TESTS (injected recording player — never play real sound in tests; real CustomTkinter on the main thread, root
withdrawn; all lessons):
- REGRESSION: the generated cue is a valid WAV (parse with `wave`) and lasts >= 120 ms; must fail before the change.
- the cue has no click at the edges: first and last 1 ms below 5% of full scale; peak between 0.4 and 0.8 of full scale.
- Test button: one press -> the injected player is called exactly once, on a thread other than the main thread; a
  player that raises -> the message shows in the sound notice; the Tk thread is not blocked by a player that sleeps 1 s.
- a fired command still calls the player once when on, never when off / ignored (existing tests stay green).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it).
The Architect then plays the new cue once for the user to confirm by ear (a role never plays real sound).

OUT OF SCOPE: recognition, the level meter (v2-06), the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player (the user's desktop: L27); cite docs or
installed source lines for every NEW external API call; only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a window, or touch the user's real app, settings, Run value or install
(L42, L46); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (6c6bdc6968dc0b6e39682224b5f016092182c65a..da917863e1c500f86de43355bfc2d2009e5981a4)

```
diff --git a/controller.py b/controller.py
index 50b55a5..25d295d 100644
--- a/controller.py
+++ b/controller.py
@@ -149,6 +149,10 @@ class AppController:
         self._sound = sounds.SoundPlayer()
         self._sound_error_logged = False
         self.sound_on_trigger = False
+        # The Settings tab's Test button (v2-07): set by the `vcv-sound` thread
+        # that play failed on, read and cleared by the window's render. A plain
+        # attribute under no lock: the window shows the latest one and moves on.
+        self.sound_test_error = None
         self._dispatcher = threading.Thread(target=self._dispatch,
                                             name=DISPATCH_THREAD, daemon=True)
         self._dispatcher.start()
@@ -699,15 +703,34 @@ class AppController:
         # (this event arrives before that change is made). "ignored" only adds a
         # history row (v0-05); the run keeps listening.
 
-    def _play_click(self):
-        """On `vcv-sound`: the click; a broken sound device is logged once."""
+    def _play_click(self, report=False):
+        """On `vcv-sound`: the cue; a broken sound device is logged once.
+
+        `report=True` is the Settings tab's Test button (v2-07): its failure
+        goes to `sound_test_error` so the row can explain it, instead of the
+        fire path's once-logged error line.
+        """
         try:
             self._sound.play_click()
         except Exception as exc:              # noqa: BLE001 - never on the UI path
-            if not self._sound_error_logged:
+            if report:
+                self.sound_test_error = f"sound: {exc}"
+                self._notify()
+            elif not self._sound_error_logged:
                 self._sound_error_logged = True
                 self.errors.append(f"sound: {exc}")
 
+    def test_sound(self):
+        """Play the cue once for the Settings tab (v2-07); safe from the Tk click.
+
+        The SAME player on its own `vcv-sound` daemon thread, so neither the
+        switch nor the saved setting is read (a Test works while it is off) and
+        `play_click()`'s blocking SND_MEMORY call never runs on Tk's thread.
+        """
+        self.sound_test_error = None
+        threading.Thread(target=self._play_click, name=SOUND_THREAD,
+                         kwargs={"report": True}, daemon=True).start()
+
     def _remember(self, phrase, hotkey, confidence, outcome):
         """One bounded history row, under the lock snapshot() reads with."""
         entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
diff --git a/sounds.py b/sounds.py
index fe60dae..afda034 100644
--- a/sounds.py
+++ b/sounds.py
@@ -1,5 +1,6 @@
 """
-The "Sound on trigger" click (v2-04): a ~30 ms WAV held in memory, stdlib only.
+The "Sound on trigger" cue (v2-04, audible since v2-07): a ~150 ms WAV held in
+memory, stdlib only.
 
 Why the caller needs a worker thread: CPython's winsound module "does not
 support playing from a memory image asynchronously, so a combination of this
@@ -9,13 +10,22 @@ measured here: SND_MEMORY == 4, SND_ASYNC == 1). The blocking SND_MEMORY call is
 therefore the whole of `play_click()` and the controller runs it on its own
 `vcv-sound` daemon thread, never on the listener's recognition path.
 
+Why 150 ms (v2-07, measured on the user's PC 2026-12-05): the old 30 ms cue
+(rms -13.2 dBFS) played with no error and was NOT heard, while a 400 ms 1 kHz
+tone (rms -9.0 dBFS) played on the same endpoint WAS -- a level gap of only
+4.2 dB, so the cue is length-bound. 150 ms is 5x the length reported silent and
+2.7x under the reference tone, still a blip. Two notes (660 Hz then 990 Hz),
+peak 0.5, and a 5 ms RAISED-COSINE fade in and out of each note: a linear fade
+measured 6.4% of full scale in the first millisecond (an audible tick), the
+raised cosine measures under 5%.
+
 The WAV is generated once with the stdlib (`array` + `wave`); numpy is excluded
 from the frozen build (L49). `wave.open(file, "wb")` is documented at
 https://docs.python.org/3/library/wave.html#wave.open and
 `winsound.PlaySound` at
 https://docs.python.org/3/library/winsound.html#winsound.PlaySound.
 SND_NODEFAULT keeps a missing sound device from falling back to the system
-beep: a click that cannot play is silent, not a wrong noise.
+beep: a cue that cannot play is silent, not a wrong noise.
 """
 
 import array
@@ -26,20 +36,33 @@ import wave
 import winsound
 
 SAMPLE_RATE = 16000          # the listener's rate; no resampling anywhere
-CLICK_SECONDS = 0.03         # ~30 ms: the design's "short click"
-CLICK_PEAK = 0.5             # of full scale, so it is audible but not harsh
-# A fast attack and a smooth decay (the ear hears a tick, not a pop).
-DECAY = 40.0
+# v2-07: 75 ms of 660 Hz then 75 ms of 990 Hz = 150 ms exactly (see the module
+# docstring for why 150 ms and not the old 30 ms).
+CUE_NOTES = ((660.0, 0.075), (990.0, 0.075))
+CUE_PEAK = 0.5             # of full scale, so it is audible but not harsh
+FADE_SECONDS = 0.005       # 5 ms raised-cosine in and out of each note: no pop
+
+
+def _fade(index, frames, fade):
+    """A RAISED-COSINE envelope: 0 at the edge, 1 in the note's middle."""
+    if index < fade:
+        return 0.5 - 0.5 * math.cos(math.pi * index / fade)
+    if index >= frames - fade:
+        return 0.5 - 0.5 * math.cos(math.pi * (frames - 1 - index) / fade)
+    return 1.0
 
 
 def click_wav():
-    """A valid mono 16-bit WAV of ~30 ms, built once per call (measured 0.36 ms)."""
-    frames = int(SAMPLE_RATE * CLICK_SECONDS)
+    """A valid mono 16-bit WAV of 150.0 ms, built once per call (measured 1.2 ms)."""
+    fade = int(SAMPLE_RATE * FADE_SECONDS)
     samples = array.array("h")
-    for index in range(frames):
-        envelope = math.exp(-DECAY * index / SAMPLE_RATE)
-        samples.append(int(CLICK_PEAK * envelope * 32767 *
-                           math.sin(2 * math.pi * 1000 * index / SAMPLE_RATE)))
+    for frequency, seconds in CUE_NOTES:
+        frames = int(SAMPLE_RATE * seconds)
+        for index in range(frames):
+            envelope = _fade(index, frames, fade)
+            samples.append(int(CUE_PEAK * envelope * 32767 *
+                               math.sin(2 * math.pi * frequency * index /
+                                        SAMPLE_RATE)))
     buffer = io.BytesIO()
     with wave.open(buffer, "wb") as handle:
         handle.setnchannels(1)
@@ -50,10 +73,10 @@ def click_wav():
 
 
 class SoundPlayer:
-    """Plays the click: a BLOCKING SND_MEMORY call, so callers give it a thread.
+    """Plays the cue: a BLOCKING SND_MEMORY call, so callers give it a thread.
 
     The WAV is built lazily once and kept, so the second trigger onwards skips
-    the 0.36 ms build.
+    the build.
     """
 
     def __init__(self):
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 2d49c43..db40061 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -10,6 +10,7 @@ assertion (L18), never as a load error.
 import json
 import os
 import threading
+import time
 
 import pytest
 
@@ -22,6 +23,7 @@ ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
 SETTINGS_API = ("mic_menu", "mic_refresh_button", "settings_level_bar",
                 "settings_level_db_label", "sound_switch", "sound_notice_label",
+                "sound_test_button",
                 "about_version_label", "about_model_label", "about_path_label",
                 "open_settings_button", "settings_file", "settings_titles",
                 "setting_rows", "theme_selector", "autostart_switch")
@@ -37,7 +39,6 @@ def write_settings(path, commands=None, **extra):
 def written(path):
     return json.loads(path.read_text(encoding="utf-8"))
 
-
 def require_settings(window):
     """The window with the Settings tab, or a plain assertion (L18)."""
     for name in SETTINGS_API:
@@ -46,6 +47,24 @@ def require_settings(window):
     return window
 
 
+class RecordingSoundPlayer:
+    """The injected player (L27): records the thread and can sleep or refuse."""
+
+    def __init__(self, sleep=0.0, error=None):
+        self.calls = 0
+        self.threads = []
+        self.sleep = sleep
+        self.error = error
+
+    def play_click(self):
+        self.calls += 1
+        self.threads.append(threading.current_thread().name)
+        if self.sleep:
+            time.sleep(self.sleep)
+        if self.error is not None:
+            raise self.error
+
+
 def open_settings_tab(window):
     """Click the Settings segment the way a real click does."""
     window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
@@ -213,6 +232,91 @@ def test_a_sound_pick_over_a_broken_file_is_put_back_and_explained(
         controller.exit()
 
 
+# ---- the Test button (v2-07) --------------------------------------------
+
+def test_the_sound_test_button_plays_the_cue_once_off_the_tk_thread(
+        tmp_path, model, windows):
+    """One press, one player call on `vcv-sound` -- with the switch OFF.
+
+    The Test button reads no setting at all: it works whether the switch is on
+    or off (the file here holds the default, false), and the blocking
+    SND_MEMORY call happens on the controller's own thread, never on Tk's.
+    """
+    path = write_settings(tmp_path / "settings.json")      # sound_on_trigger off
+    controller = app_helpers.make_controller(path, model)
+    player = RecordingSoundPlayer()
+    controller.use_sound_player(player)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+        assert window.sound_switch.get() == 0
+        assert window.sound_test_button.cget("text") == "Test"
+
+        window._on_sound_test()                  # what a real press runs
+
+        assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5), (
+            "the Test button played nothing")
+        time.sleep(0.2)                          # room for a second, wrong, call
+        assert player.calls == 1
+        assert player.threads == ["vcv-sound"]
+        assert threading.main_thread().name not in player.threads
+    finally:
+        controller.exit()
+
+
+def test_a_failed_sound_test_explains_itself_in_the_sound_notice(
+        tmp_path, model, windows):
+    """A refusing player: the row's own notice carries the reason, once."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = app_helpers.make_controller(path, model)
+    player = RecordingSoundPlayer(error=RuntimeError("no sound device"))
+    controller.use_sound_player(player)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+        assert window.sound_notice_label.cget("text") == ""
+
+        window._on_sound_test()
+
+        assert app_helpers.wait_until(
+            lambda: controller.sound_test_error is not None, timeout=5)
+        window.drain()
+        assert window.sound_notice_label.cget("text") == "sound: no sound device"
+        assert controller.sound_test_error is None       # shown, then cleared
+    finally:
+        controller.exit()
+
+
+def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
+                                                          windows):
+    """A 1 s player: the press returns at once and Tk keeps painting."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = app_helpers.make_controller(path, model)
+    player = RecordingSoundPlayer(sleep=1.0)
+    controller.use_sound_player(player)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+
+        started = time.monotonic()
+        window._on_sound_test()
+        elapsed = time.monotonic() - started
+
+        assert elapsed < 0.25, f"the press waited {elapsed:.2f}s on Tk"
+        assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5)
+        assert player.threads == ["vcv-sound"]
+        window.drain()                           # Tk is still usable meanwhile
+        assert window.sound_test_button.cget("text") == "Test"
+    finally:
+        controller.exit()
+
+
 # ---- the meter -----------------------------------------------------------
 
 def test_the_settings_meter_polls_only_while_its_tab_is_visible(tmp_path, model,
diff --git a/tests/test_sound.py b/tests/test_sound.py
index c1548ab..afbbb65 100644
--- a/tests/test_sound.py
+++ b/tests/test_sound.py
@@ -14,6 +14,7 @@ note), so `SoundPlayer.play_click()` is a BLOCKING call and the controller must
 run it on its own thread. The sleeping-player test measures that.
 """
 
+import array
 import json
 import threading
 import time
@@ -217,8 +218,15 @@ def test_a_player_error_is_logged_once_and_never_breaks_the_dispatch(
 
 # ---- the WAV itself ------------------------------------------------------
 
-def test_the_generated_click_is_a_valid_wav():
-    """~30 ms of mono 16-bit audio at the listener's rate, parseable by `wave`."""
+def test_V2_07_SOUND_REG_the_cue_is_a_valid_wav_of_at_least_120_ms():
+    """REGRESSION: V2_07_SOUND_REG - a fired cue the user can actually hear.
+
+    Measured on the user's PC (2026-12-05): the v2-04 cue (30 ms, 1 kHz,
+    exp(-40t)) returned from PlaySound with no error and was NOT heard, while a
+    400 ms 1 kHz tone at peak 0.5 played on the same endpoint WAS. Silence is
+    not an error path here, so the cue is pinned by LENGTH: >= 120 ms, still a
+    valid mono 16-bit WAV at the listener's rate, parseable by `wave`.
+    """
     sounds = app_helpers.tray_module("sounds")
     data = sounds.click_wav()
 
@@ -228,5 +236,32 @@ def test_the_generated_click_is_a_valid_wav():
         assert handle.getframerate() == sounds.SAMPLE_RATE
         frames = handle.getnframes()
     duration_ms = frames / sounds.SAMPLE_RATE * 1000
-    assert 20 <= duration_ms <= 60, f"the click is {duration_ms:.0f} ms"
+    assert duration_ms >= 120.0, f"the cue is only {duration_ms:.1f} ms"
     assert len(data) == 44 + frames * 2        # the canonical WAV header is 44 B
+
+
+def test_the_cue_has_no_click_at_its_edges_and_a_mid_peak():
+    """Edges below 5% of full scale, peak 0.4-0.8: a blip, not a pop.
+
+    The EDGES are asserted first on purpose: the old 30 ms cue already peaked at
+    0.495 (measured by the investigator), so the peak range alone passes on the
+    defect. A 5 ms LINEAR fade fails the edge bound at 6.4% FS; the raised-cosine
+    fade this cue uses measures below it.
+    """
+    sounds = app_helpers.tray_module("sounds")
+    data = sounds.click_wav()
+
+    with wave.open(io.BytesIO(data), "rb") as handle:
+        frames = handle.getnframes()
+        samples = array.array("h", handle.readframes(frames))
+    assert len(samples) == frames
+    full_scale = 32767
+    one_ms = max(1, round(sounds.SAMPLE_RATE * 0.001))
+
+    head = max(abs(value) for value in samples[:one_ms]) / full_scale
+    tail = max(abs(value) for value in samples[-one_ms:]) / full_scale
+    assert head < 0.05, f"the cue starts at {head:.1%} of full scale"
+    assert tail < 0.05, f"the cue ends at {tail:.1%} of full scale"
+
+    peak = max(abs(value) for value in samples) / full_scale
+    assert 0.4 <= peak <= 0.8, f"the cue peaks at {peak:.2f} of full scale"
diff --git a/window.py b/window.py
index 102d8d2..db266f2 100644
--- a/window.py
+++ b/window.py
@@ -198,6 +198,7 @@ SETTINGS_HELP = ("Speak to test. The bar should move; the app listens only for "
 AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
 SOUND_TITLE = "Sound on trigger"
 SOUND_SUBTITLE = "A short click when a command fires"
+SOUND_TEST = "Test"                 # v2-07: hear the cue once
 APPEARANCE_TITLE = "Appearance"
 ABOUT_VERSION_TITLE = "Version"
 ABOUT_MODEL_TITLE = "Speech model"
@@ -899,6 +900,15 @@ class StatusWindow:
             command=self._on_sound_switch)
         self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                                padx=(12, 0))
+        # v2-07: hear the cue once, through the SAME player on `vcv-sound`.
+        self.sound_test_button = ctk.CTkButton(
+            sound_row, text=SOUND_TEST, width=52, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self._on_sound_test)
+        self.sound_test_button.grid(row=0, column=2, rowspan=2, sticky="e",
+                                    padx=(8, 0))
         self.sound_notice_label = ctk.CTkLabel(
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
@@ -2759,6 +2769,13 @@ class StatusWindow:
                 self._render_sound_message(SOUND_NOT_SAVED)
             else:
                 self._render_sound_message("")
+        # v2-07: a Test press that could not play explains itself in this row.
+        # The `vcv-sound` thread only assigns it; reading and clearing it here
+        # costs no poll (every repaint calls this).
+        if self.controller.sound_test_error is not None:
+            failure = self.controller.sound_test_error
+            self.controller.sound_test_error = None
+            self._render_sound_message(failure)
         wanted = 1 if state["sound_on_trigger"] else 0
         if self.sound_switch.get() != wanted:
             if wanted:
@@ -2766,6 +2783,17 @@ class StatusWindow:
             else:
                 self.sound_switch.deselect()
 
+    def _on_sound_test(self):
+        """The Test button: play the cue once on the controller's thread.
+
+        Nothing is saved and nothing is read: it works with the switch on or
+        off. `test_sound()` starts the `vcv-sound` thread, so this returns at
+        once and Tk never waits for the blocking SND_MEMORY call.
+        """
+        self._assert_main_thread()
+        self._render_sound_message("")
+        self.controller.test_sound()
+
     def _render_sound_message(self, message):
         self._assert_main_thread()
         if self.sound_message == message:
```

## Gate 1 decision (Architect)

APPROVE — recipe confirmed: 150 ms = 75 ms at 660 Hz + 75 ms at 990 Hz, peak 0.5, 5 ms raised-cosine fade in and out on each note.

Notes for the builder:
- Write the fade as raised-cosine only, `0.5 - 0.5*cos(pi*i/fade)`. Never use a linear `i/fade` fade, because the edge test then fails at 6.4% FS.
- Keep the names `click_wav()` and `play_click()`. Change only the docstrings and constants.
- `sound_test_error`: the `vcv-sound` thread only sets it, and the Tk thread reads and clears it in `_render_sound`. Keep it a single attribute assignment. Do not add a lock or a new poll.
- Test-button double press: let a second press start its own `vcv-sound` thread. Make sure no press blocks Tk. Do not add a queue.
- The notice label must stay in its present row. `test_a_sound_pick_over_a_broken_file_is_put_back_and_explained` must stay green.
- Prove that the REGRESSION test fails before the change with the assertion message (30.0 ms < 120 ms). An import error does not count. Run pytest with `-rf` and report any failing test by name.
- AFTER-BUILD: run `py -3 build_exe.py`, then the exe `--self-test --report`. Paste `RESULT ok`. The Architect then plays the approved cue once so the user can confirm it by ear.
- The three proposed lessons are measured. Accept them into the inbox when the item closes.

Recommendation: run the builder with this exact recipe. After the build, play the cue once for the user to confirm by ear.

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