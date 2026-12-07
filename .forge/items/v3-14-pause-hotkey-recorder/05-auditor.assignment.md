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

ITEM: v3-14 Pause hotkey click-to-record in Settings + rising/falling pause/resume audio cue
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I50 + I51 (locked): (1) Settings → General Pause hotkey row uses click-to-record (reusing `widgets.hotkey_from_event`, window-only Tk `<KeyPress>`, no global hook) with a "Type it instead" fallback and Clear; (2) when `sound_on_trigger` is enabled, toggling listening via the global pause/resume hotkey plays a distinct 150 ms rising cue on resume and falling cue on pause on `vcv-sound` so the user knows the state in-game without alt-tabbing.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
1. In Settings → General, the Pause hotkey row (`v3-13`) only offers a plain text entry (`pause_hotkey_entry`) instead of the click-to-record experience the Commands tab has (`v2-03`).
2. When the user presses the global pause/resume hotkey in-game, there is no audio confirmation of whether listening just turned ON (resumed) or OFF (paused).

WANTED:
1. Pause/resume audio cues (`sounds.py` + `controller.py`):
   - `sounds.py`: generalize `click_wav()` via a shared `tone_wav(notes)` helper using the same 150 ms raised-cosine envelope (stdlib `array` + `wave`, no numpy). Add `RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))` (rising) and `PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))` (falling), `resume_wav()`, `pause_wav()`, and `SoundPlayer.play_resume()` / `SoundPlayer.play_pause()` (same blocking `SND_MEMORY | SND_NODEFAULT` pattern, lazily cached WAVs). Keep `CUE_NOTES`, `click_wav()`, and `play_click()` byte-identical.
   - `controller.py`: when the global pause hotkey fires (`_on_global_hotkey` / hotkey trigger callback) AND `sound_on_trigger` is True, play `play_pause()` when toggling from listening → paused and `play_resume()` when toggling from paused → listening (on a `vcv-sound` daemon thread, using the existing injectable `sound_player`, never blocking `vcv-hotkey` or the listener, and swallowing any sound error). Do NOT play pause/resume cues during initial startup or `exit()`.
2. Pause hotkey click-to-record UI (`window.py`):
   - Upgrade the Settings → General Pause hotkey row to default to a clickable recorder box (`self.pause_recorder_field`, same visual style as the Commands tab's `recorder_field`: `SURFACE_2`, `BORDER`, `RADIUS_S`, showing keycaps for the saved hotkey or `"Click to record"` when empty, `"Press keys…"` while armed), plus a `"Type it instead"` / `"Record instead"` toggle button (`self.pause_type_instead_button`) that swaps to the existing `self.pause_hotkey_entry` + `self.pause_hotkey_save_button`, and keep `self.pause_hotkey_clear_button` and `self.pause_hotkey_message_label`.
   - Clicking `pause_recorder_field` arms window-only Tk `<KeyPress>` capture (reusing `widgets.hotkey_from_event`; disarming the Commands recorder first if it was armed so two recorders are never armed at once; Escape cancels recording; Tab/focus-out or switching tabs cancels cleanly).
   - When a key combo is captured in record mode: validate via `settings.validate_pause_hotkey(combo)`. If invalid (e.g. bare `"p"`), show the validation error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and disarm without saving. If valid, immediately save through the existing `_save_pause_hotkey(combo)` path (which validates, applies via `_start_apply(..., closes_form=False)`, and updates the global hotkey without restarting the listener).
   - Keep `"Type it instead"` mode working identically to `v3-13` (edit `pause_hotkey_var`, click Save, Clear still works in both modes).

SCOPE: `sounds.py`, `controller.py`, `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `sounds.py` WAV generation + real `settings.validate_pause_hotkey`; injected `sound_player` and `hotkey_factory` — NEVER play real audio or call real `RegisterHotKey`):
- **REGRESSION**:
  - `sounds.resume_wav()` and `sounds.pause_wav()` produce valid 150 ms WAVs distinct from each other and from `click_wav()`, and firing the global pause hotkey on `AppController` with `sound_on_trigger=True` calls `sound_player.play_pause()` on listening → paused and `sound_player.play_resume()` on paused → listening (and calls neither when `sound_on_trigger=False`).
  - Clicking `pause_recorder_field` in Settings → General arms recording and pressing a valid combo (e.g. `Ctrl+Alt+P` or `F9`) saves `pause_hotkey` to `settings.json` without restarting the listener; pressing an invalid bare key (e.g. `p`) shows `ui_theme.BAD` error and leaves `settings.json` unchanged; `Escape` cancels recording.
- `"Type it instead"` switches to `pause_hotkey_entry` + Save and `"Record instead"` switches back; Clear works in both modes.
- Arming the pause recorder disarms the Commands recorder (and vice versa); switching tabs cancels pause recording cleanly.
- Existing `tests/test_pause_hotkey_ui.py`, `tests/test_settings_tab.py`, `tests/test_sound.py`, and `tests/test_commands_recorder.py` stay green.

OUT OF SCOPE: non-hotkey actions (`v3-15`/`v3-16`), `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER play real audio or call real `RegisterHotKey` in tests; never open the mic, send keys, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (f64af6a807045ed3f16cf15745e582757d5e2c97..a4c6fe60716928f262f87eb11dbefc0cf50417fc)

```
diff --git a/controller.py b/controller.py
index 0dda3dd..02a2e39 100644
--- a/controller.py
+++ b/controller.py
@@ -408,6 +408,26 @@ class AppController:
             self.start_listener()
         return self.listening
 
+    def _on_global_hotkey(self):
+        """The global pause/resume hotkey: toggle, then the state cue (v3-14).
+
+        The cue belongs HERE, not in toggle(): the header switch (window.py) and
+        the tray's Pause item also call toggle() and must stay silent. It runs
+        on its own `vcv-sound` daemon thread, so a blocking SND_MEMORY call
+        never delays `vcv-hotkey` or the listener; a broken sound device is
+        swallowed (the state change already happened).
+        """
+        with self._run_lock:
+            was = self.listening
+            closed = self._closed
+        if closed:
+            return
+        now = self.toggle()
+        if not self.sound_on_trigger or self._closed or now == was:
+            return
+        target = self._play_resume if now else self._play_pause
+        threading.Thread(target=target, name=SOUND_THREAD, daemon=True).start()
+
     def exit(self):
         """Stop the listener and the dispatcher; safe from any thread but their own."""
         current = threading.current_thread()
@@ -457,7 +477,7 @@ class AppController:
                     pass
             if wanted:
                 try:
-                    hotkey = self._hotkey_factory(wanted, self.toggle)
+                    hotkey = self._hotkey_factory(wanted, self._on_global_hotkey)
                     ok, detail = hotkey.start()
                 except Exception as exc:        # noqa: BLE001 - never raise
                     ok, detail = False, str(exc)
@@ -884,6 +904,20 @@ class AppController:
                 self._sound_error_logged = True
                 self.errors.append(f"sound: {exc}")
 
+    def _play_resume(self):
+        """On `vcv-sound`: the rising cue for listening just turned ON."""
+        try:
+            self._sound.play_resume()
+        except Exception:                     # noqa: BLE001 - never on a state change
+            pass
+
+    def _play_pause(self):
+        """On `vcv-sound`: the falling cue for listening just turned OFF."""
+        try:
+            self._sound.play_pause()
+        except Exception:                     # noqa: BLE001 - never on a state change
+            pass
+
     def test_sound(self):
         """Play the cue once for the Settings tab (v2-07); safe from the Tk click.
 
diff --git a/sounds.py b/sounds.py
index afda034..3cc135d 100644
--- a/sounds.py
+++ b/sounds.py
@@ -39,6 +39,10 @@ SAMPLE_RATE = 16000          # the listener's rate; no resampling anywhere
 # v2-07: 75 ms of 660 Hz then 75 ms of 990 Hz = 150 ms exactly (see the module
 # docstring for why 150 ms and not the old 30 ms).
 CUE_NOTES = ((660.0, 0.075), (990.0, 0.075))
+# v3-14: the pause/resume state cues. Rising = listening resumed, falling =
+# paused; 75 ms per note keeps the same 150 ms blip as the fired-command cue.
+RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))
+PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))
 CUE_PEAK = 0.5             # of full scale, so it is audible but not harsh
 FADE_SECONDS = 0.005       # 5 ms raised-cosine in and out of each note: no pop
 
@@ -52,11 +56,15 @@ def _fade(index, frames, fade):
     return 1.0
 
 
-def click_wav():
-    """A valid mono 16-bit WAV of 150.0 ms, built once per call (measured 1.2 ms)."""
+def tone_wav(notes):
+    """A valid mono 16-bit WAV of `notes` ((Hz, seconds)...), 150 ms for two.
+
+    The same raised-cosine envelope per note as the v2-07 cue; built once per
+    call (measured 1.2 ms).
+    """
     fade = int(SAMPLE_RATE * FADE_SECONDS)
     samples = array.array("h")
-    for frequency, seconds in CUE_NOTES:
+    for frequency, seconds in notes:
         frames = int(SAMPLE_RATE * seconds)
         for index in range(frames):
             envelope = _fade(index, frames, fade)
@@ -72,6 +80,21 @@ def click_wav():
     return buffer.getvalue()
 
 
+def click_wav():
+    """The fired-command cue: unchanged bytes (v2-07)."""
+    return tone_wav(CUE_NOTES)
+
+
+def resume_wav():
+    """Listening just turned ON: the rising cue (v3-14)."""
+    return tone_wav(RESUME_NOTES)
+
+
+def pause_wav():
+    """Listening just turned OFF: the falling cue (v3-14)."""
+    return tone_wav(PAUSE_NOTES)
+
+
 class SoundPlayer:
     """Plays the cue: a BLOCKING SND_MEMORY call, so callers give it a thread.
 
@@ -80,9 +103,20 @@ class SoundPlayer:
     """
 
     def __init__(self):
-        self._wav = None
+        self._wavs = {}             # name -> the WAV, built lazily once
+
+    def _play(self, name, build):
+        data = self._wavs.get(name)
+        if data is None:
+            data = build()
+            self._wavs[name] = data
+        winsound.PlaySound(data, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
 
     def play_click(self):
-        if self._wav is None:
-            self._wav = click_wav()
-        winsound.PlaySound(self._wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
+        self._play("click", click_wav)
+
+    def play_resume(self):
+        self._play("resume", resume_wav)
+
+    def play_pause(self):
+        self._play("pause", pause_wav)
diff --git a/tests/test_pause_hotkey_cue.py b/tests/test_pause_hotkey_cue.py
new file mode 100644
index 0000000..2c6e265
--- /dev/null
+++ b/tests/test_pause_hotkey_cue.py
@@ -0,0 +1,216 @@
+"""The pause/resume audio cue of the global hotkey (v3-14).
+
+The real AppController, the real settings rule and an INJECTED `hotkey_factory`
+plus an INJECTED sound player: the suite never calls the real RegisterHotKey and
+never plays real audio (L27/L42). The cue must fire ONLY on the global hotkey
+(the tray item and the header switch share toggle()), so the first test drives
+the callback the controller hands to the hotkey factory.
+
+`sounds` is reached through `getattr` and the controller through its existing
+`use_sound_player` seam, so a tree without the feature fails as a plain
+assertion (L18), never as a load error.
+"""
+
+import threading
+
+import pytest
+
+import app_helpers
+import listener
+
+try:
+    import global_hotkey
+except Exception:                      # noqa: BLE001 - a tree without the module
+    global_hotkey = None
+
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+
+def require_hotkey_module():
+    assert global_hotkey is not None, "global_hotkey.py is not built yet"
+    return global_hotkey
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+        self.start_calls = 0
+        self.stop_calls = 0
+        self.registered = False
+
+    def start(self):
+        self.start_calls += 1
+        self.registered = True
+        return True, None
+
+    def stop(self):
+        self.stop_calls += 1
+        self.registered = False
+
+    def fire(self):
+        """Deliver the trigger exactly as GlobalHotkey's loop would."""
+        self.on_trigger()
+
+
+class RecordingCuePlayer:
+    """The injected player: records the cue names and the thread, never plays."""
+
+    def __init__(self):
+        self.calls = []
+        self.threads = []
+
+    def _record(self, name):
+        self.calls.append(name)
+        self.threads.append(threading.current_thread().name)
+
+    def play_click(self):
+        self._record("click")
+
+    def play_pause(self):
+        self._record("pause")
+
+    def play_resume(self):
+        self._record("resume")
+
+
+def build_controller(path, model):
+    """A real AppController with BOTH seams injected, no OS hotkey, no mic."""
+    controller_module = app_helpers.tray_module("controller")
+    made = []
+    starts = []
+
+    def listener_factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    def hotkey_factory(hotkey, on_trigger):
+        # The real contract first: only a string the real parser accepts.
+        require_hotkey_module().parse_pause_hotkey(hotkey)
+        item = FakeHotkey(hotkey, on_trigger)
+        made.append(item)
+        return item
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=hotkey_factory)
+    controller.use_model(model)
+    return controller, made, starts
+
+
+def record(controller):
+    """Install the recording player, or fail as a plain assertion (L18)."""
+    seam = getattr(controller, "use_sound_player", None)
+    if seam is None:
+        pytest.fail("the sound player seam is not built yet", pytrace=False)
+    player = RecordingCuePlayer()
+    seam(player)
+    return player
+
+
+def test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue(
+        tmp_path, model):
+    """REGRESSION: V3_14_PAUSE_CUE_REG - in-game state feedback.
+
+    sound_on_trigger=True: firing the global pause hotkey from listening ->
+    paused calls play_pause(), and paused -> listening calls play_resume(), each
+    on `vcv-sound` (never on the trigger thread). Pre-fix the callback is plain
+    toggle(), so no player method is ever called and the first `calls` assertion
+    fails.
+    """
+    path = app_helpers.write_settings(
+        tmp_path / "settings.json", commands=ONE_COMMAND,
+        pause_hotkey="ctrl+alt+p", sound_on_trigger=True)
+    controller, made, starts = build_controller(path, model)
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(made) == 1, "the pause hotkey was not registered"
+        assert made[0].registered is True
+
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: not controller.listening)
+        assert app_helpers.wait_until(lambda: player.calls == ["pause"]), (
+            f"pause played {player.calls!r}")
+
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert app_helpers.wait_until(
+            lambda: player.calls == ["pause", "resume"]), (
+                f"resume played {player.calls!r}")
+        assert player.threads == ["vcv-sound", "vcv-sound"]
+    finally:
+        controller.exit()
+
+
+def test_the_switch_off_plays_no_pause_or_resume_cue(tmp_path, model):
+    """sound_on_trigger=False (the default): the same toggles, no player call."""
+    path = app_helpers.write_settings(
+        tmp_path / "settings.json", commands=ONE_COMMAND,
+        pause_hotkey="ctrl+alt+p", sound_on_trigger=False)
+    controller, made, starts = build_controller(path, model)
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: not controller.listening)
+        made[0].fire()
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert player.calls == []
+    finally:
+        controller.exit()
+
+
+def test_the_rising_and_falling_wavs_are_distinct_150_ms_cues():
+    """Two valid 150 ms WAVs, different bytes, and the pitch moves the right way.
+
+    The zero crossings of the second half against the first half measure the
+    direction: the rising cue's second note is the higher one (more crossings),
+    the falling cue's second note the lower one.
+    """
+    sound_module = app_helpers.tray_module("sounds")
+    builders = {}
+    for name in ("click_wav", "resume_wav", "pause_wav"):
+        builder = getattr(sound_module, name, None)
+        if builder is None:
+            pytest.fail(f"{name} is not built yet", pytrace=False)
+        builders[name] = builder
+    import io
+    import array
+    import wave
+
+    def read(data):
+        with wave.open(io.BytesIO(data), "rb") as handle:
+            assert handle.getnchannels() == 1
+            assert handle.getsampwidth() == 2
+            assert handle.getframerate() == sound_module.SAMPLE_RATE
+            frames = handle.getnframes()
+            samples = array.array("h", handle.readframes(frames))
+        return frames, samples
+
+    def crossings(part):
+        return sum(1 for left, right in zip(part, part[1:])
+                   if (left < 0) != (right < 0))
+
+    wavs = {name: builder() for name, builder in builders.items()}
+    assert len(set(wavs.values())) == 3, "the three cues are not distinct bytes"
+    frames, resume = read(wavs["resume_wav"])
+    assert frames == int(sound_module.SAMPLE_RATE * 0.150)
+    half = len(resume) // 2
+    resume_halves = (crossings(resume[:half]), crossings(resume[half:]))
+    assert resume_halves[1] > resume_halves[0], resume_halves
+
+    _, pause = read(wavs["pause_wav"])
+    half = len(pause) // 2
+    pause_halves = (crossings(pause[:half]), crossings(pause[half:]))
+    assert pause_halves[1] < pause_halves[0], pause_halves
diff --git a/tests/test_pause_hotkey_recorder.py b/tests/test_pause_hotkey_recorder.py
new file mode 100644
index 0000000..c25ebd7
--- /dev/null
+++ b/tests/test_pause_hotkey_recorder.py
@@ -0,0 +1,347 @@
+"""The click-to-record Pause hotkey row in Settings -> General (v3-14).
+
+Real CustomTkinter, real files under tmp_path, the real controller, the REAL
+settings rule (`settings.validate_pause_hotkey`) and the real
+`widgets.hotkey_from_event`. Only the controller's `hotkey_factory` and its
+sound player are injected, so no test calls the real RegisterHotKey or plays
+audio (L27/L42).
+
+Gate 1's one exception to the withdrawn root is repeated here for the reason
+tests/test_commands_recorder.py documents: Tk only delivers a KeyPress to the
+FOCUS window, and a withdrawn toplevel can never take it. The module maps its
+own 1x1 overrideredirect root far off-screen (+32000+32000, no taskbar entry).
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import settings
+import ui_theme
+
+try:
+    import global_hotkey
+except Exception:                      # noqa: BLE001 - a tree without the module
+    global_hotkey = None
+
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+CTRL = 0x4
+ALT = 0x20000
+
+
+def require_hotkey_module():
+    assert global_hotkey is not None, "global_hotkey.py is not built yet"
+    return global_hotkey
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+        self.start_calls = 0
+        self.stop_calls = 0
+        self.registered = False
+
+    def start(self):
+        self.start_calls += 1
+        self.registered = True
+        return True, None
+
+    def stop(self):
+        self.stop_calls += 1
+        self.registered = False
+
+
+class SilentPlayer:
+    """The injected player: the recorder tests never need a cue."""
+
+    def play_click(self):
+        pass
+
+    def play_pause(self):
+        pass
+
+    def play_resume(self):
+        pass
+
+
+def build_controller(path, model):
+    """A real AppController with every seam injected (no OS hotkey, no mic)."""
+    controller_module = app_helpers.tray_module("controller")
+    made = []
+    starts = []
+
+    def listener_factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    def hotkey_factory(hotkey, on_trigger):
+        require_hotkey_module().parse_pause_hotkey(hotkey)
+        item = FakeHotkey(hotkey, on_trigger)
+        made.append(item)
+        return item
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=hotkey_factory)
+    controller.use_model(model)
+    controller.use_sound_player(SilentPlayer())
+    return controller, made, starts
+
+
+def require_pause_recorder(window):
+    """The row's v3-14 widgets, or a plain assertion (L18)."""
+    for name in ("pause_recorder_field", "pause_recorder_body",
+                 "pause_type_instead_button", "pause_hotkey_entry",
+                 "pause_hotkey_var", "pause_hotkey_save_button",
+                 "pause_hotkey_clear_button", "pause_hotkey_message_label"):
+        if not hasattr(window, name) or getattr(window, name) is None:
+            pytest.fail("the pause hotkey recorder is not built yet",
+                        pytrace=False)
+    if not hasattr(window, "pause_recording"):
+        pytest.fail("the pause hotkey recorder is not built yet", pytrace=False)
+    return window
+
+
+def open_settings_tab(window):
+    """Select Settings the way the user's click does (from_button_callback)."""
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    window.drain()
+    return window
+
+
+def arm_pause(window):
+    """Arm the recorder through the command the field's <Button-1> runs."""
+    binding = window.pause_recorder_field._canvas.bind("<Button-1>")
+    assert binding and "pause_recorder_clicked" in binding, binding
+    assert window.pause_recorder_clicked() == "break"
+    assert window.pause_recording is True
+    return window
+
+
+def press(root, keysym, state=0):
+    root.event_generate("<KeyPress>", keysym=keysym, state=state)
+    root.update()
+
+
+@pytest.fixture(scope="module")
+def recorder_root():
+    """The ONE mapped root of this module (gate 1's documented exception)."""
+    root = app_helpers.tk_root()
+    try:
+        root.overrideredirect(True)
+        root.geometry("1x1+32000+32000")
+        root.deiconify()
+        root.update()
+        yield root
+    finally:
+        try:
+            for job in root.tk.splitlist(root.tk.call("after", "info")):
+                try:
+                    root.after_cancel(job)
+                except Exception:              # noqa: BLE001 - the job already ran
+                    pass
+            root.withdraw()
+        finally:
+            root.destroy()
+
+
+@pytest.fixture
+def make_window(recorder_root, tmp_path, model):
+    """Build one real window on the mapped root; tear it down after the test."""
+    made = []
+
+    def build(**extra):
+        path = app_helpers.write_settings(
+            tmp_path / "settings.json", commands=ONE_COMMAND, **extra)
+        controller, hotkeys, starts = build_controller(path, model)
+        window = app_helpers.make_window(controller, root=recorder_root)
+        made.append((window, controller))
+        # StatusWindow withdraws its root; this module re-maps it ON PURPOSE.
+        recorder_root.overrideredirect(True)
+        recorder_root.geometry("1x1+32000+32000")
+        recorder_root.deiconify()
+        recorder_root.update()
+        recorder_root.focus_force()
+        recorder_root.update()
+        if recorder_root.focus_get() is None:
+            pytest.fail("the off-screen root could not take the focus, so real "
+                        "Tk key events cannot be delivered (gate 1)")
+        return window, controller, hotkeys, starts, path
+
+    try:
+        yield build
+    finally:
+        for window, controller in made:
+            window._stop_pause_recording()      # never leave a root binding
+            window._stop_recording()
+            app_helpers.discard_window(window, recorder_root)
+            controller.exit()
+
+
+# ---- the row's two modes -------------------------------------------------
+
+def test_the_row_defaults_to_the_recorder_field_and_swaps_to_the_entry(
+        make_window):
+    """Record mode shows the field; Type it instead shows entry + Save; back."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+
+    assert window.pause_hotkey_mode == "record"
+    assert window.pause_recorder_field.grid_info() != {}
+    assert window.pause_hotkey_entry.grid_info() == {}
+    assert window.pause_hotkey_save_button.grid_info() == {}
+    assert window.pause_type_instead_button.cget("text") == "Type it instead"
+
+    window.pause_type_instead_button.invoke()
+    assert window.pause_hotkey_mode == "type"
+    assert window.pause_recorder_field.grid_info() == {}
+    assert window.pause_hotkey_entry.grid_info() != {}
+    assert window.pause_hotkey_save_button.grid_info() != {}
+    assert window.pause_type_instead_button.cget("text") == "Record it instead"
+
+    window.pause_type_instead_button.invoke()
+    assert window.pause_hotkey_mode == "record"
+    assert window.pause_recorder_field.grid_info() != {}
+    assert window.pause_hotkey_entry.grid_info() == {}
+
+
+# ---- recording -----------------------------------------------------------
+
+def test_recording_a_valid_combo_saves_without_restarting_the_listener(
+        make_window):
+    """A real F9 KeyPress saves pause_hotkey and leaves the run alone."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    assert controller.start_listener() is True
+    assert app_helpers.wait_until(lambda: controller.listening)
+    assert len(starts) == 1
+    open_settings_tab(window)
+    require_pause_recorder(window)
+
+    arm_pause(window)
+    press(window.root, "F9")
+    editor_helpers.wait_for_apply(window, controller)
+
+    assert window.pause_recording is False
+    assert json.loads(path.read_text(encoding="utf-8"))["pause_hotkey"] == "f9"
+    assert controller.editor_state()["pause_hotkey"] == "f9"
+    assert controller.snapshot()["pause_hotkey"] == "f9"
+    assert hotkeys[-1].hotkey == "f9"
+    assert hotkeys[-1].registered is True
+    assert len(starts) == 1, "a pause-hotkey-only save restarted the listener"
+
+
+def test_a_bare_key_shows_the_rules_error_and_saves_nothing(make_window):
+    """'p' is refused by the REAL rule, with its own sentence, and no write."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+    before = path.read_bytes()
+    made_before = len(hotkeys)
+
+    arm_pause(window)
+    press(window.root, "p")
+
+    expected = settings.validate_pause_hotkey("p")
+    assert expected is not None
+    assert window.pause_recording is False
+    assert window.pause_hotkey_message_label.cget("text") == expected
+    assert window.pause_hotkey_message_label.cget("text_color") == ui_theme.BAD
+    assert path.read_bytes() == before
+    assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+    assert len(hotkeys) == made_before
+
+
+def test_escape_cancels_recording_and_keeps_the_saved_hotkey(make_window):
+    """Esc disarms without touching the value; a later key is not captured."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+    before = path.read_bytes()
+
+    arm_pause(window)
+    press(window.root, "Escape")
+
+    assert window.pause_recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
+    press(window.root, "F9", CTRL | ALT)
+    assert window.pause_hotkey_var.get() == "ctrl+alt+p"
+    assert path.read_bytes() == before
+
+
+# ---- both modes keep Clear ----------------------------------------------
+
+def test_clear_works_in_record_mode_and_in_type_mode(make_window):
+    """Clear saves '' from the recorder field and from the typed entry."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+
+    window.pause_hotkey_clear_button.invoke()
+    editor_helpers.wait_for_apply(window, controller)
+    assert controller.editor_state()["pause_hotkey"] == ""
+    assert controller.snapshot()["pause_hotkey"] == ""
+    assert '"ctrl+alt+p"' not in path.read_text(encoding="utf-8")
+
+    window.pause_type_instead_button.invoke()      # type mode
+    window.pause_hotkey_var.set("ctrl+alt+p")
+    window.pause_hotkey_save_button.invoke()
+    editor_helpers.wait_for_apply(window, controller)
+    assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+
+    window.pause_hotkey_clear_button.invoke()
+    editor_helpers.wait_for_apply(window, controller)
+    assert controller.editor_state()["pause_hotkey"] == ""
+    assert controller.snapshot()["pause_hotkey"] == ""
+
+
+# ---- one recorder at a time ---------------------------------------------
+
+def test_arming_either_recorder_disarms_the_other(make_window):
+    """The pause field and the Commands card share the window's KeyPress."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+
+    arm_pause(window)
+    window.add_command_clicked()               # the Commands card opens
+    assert window.form_open is True
+    window.start_recording()
+    assert window.recording is True
+    assert window.pause_recording is False, "two recorders armed at once"
+
+    window.start_pause_recording()
+    assert window.pause_recording is True
+    assert window.recording is False, "two recorders armed at once"
+
+
+def test_a_tab_switch_cancels_pause_recording(make_window):
+    """No exit path may leave the window's KeyPress binding behind."""
+    window, controller, hotkeys, starts, path = make_window(
+        pause_hotkey="ctrl+alt+p")
+    open_settings_tab(window)
+    require_pause_recorder(window)
+
+    arm_pause(window)
+    window.show_commands_tab()
+
+    assert window.pause_recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
diff --git a/tests/test_sound.py b/tests/test_sound.py
index 33a7184..cbb2282 100644
--- a/tests/test_sound.py
+++ b/tests/test_sound.py
@@ -270,3 +270,17 @@ def test_the_cue_has_no_click_at_its_edges_and_a_mid_peak():
 
     peak = max(abs(value) for value in samples) / full_scale
     assert 0.4 <= peak <= 0.8, f"the cue peaks at {peak:.2f} of full scale"
+
+
+def test_click_wav_is_byte_identical_after_the_tone_refactor():
+    """The v2-07 fired-command cue keeps its exact bytes (measured 2026-12-07).
+
+    `tone_wav()` must be a pure extraction: the same 4844 bytes / 2400 frames
+    and the same sha256 as before the refactor. This test passes pre-fix too;
+    it guards the refactor, not the feature.
+    """
+    import hashlib
+
+    sounds = app_helpers.tray_module("sounds")
+    assert hashlib.sha256(sounds.click_wav()).hexdigest() == (
+        "361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0")
diff --git a/window.py b/window.py
index 67ff7f1..b82cb71 100644
--- a/window.py
+++ b/window.py
@@ -170,6 +170,8 @@ CARD_PHRASE_MAX = 44
 RECORDER_IDLE = "Click, then press the keys"
 RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
 RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
+PAUSE_RECORDER_IDLE = "Click to record"
+PAUSE_RECORDER_ARMED = "Press keys\u2026"
 TYPE_INSTEAD = "Type it instead"
 RECORD_INSTEAD = "Record it instead"
 CLEAR_HOTKEY = "Clear"
@@ -495,6 +497,16 @@ class StatusWindow:
         self.pause_hotkey_save_button = None
         self.pause_hotkey_clear_button = None
         self.pause_hotkey_message_label = None
+        # v3-14: the click-to-record field (the Commands recorder's look) and
+        # its own arming state, kept apart from the Commands recorder.
+        self.pause_recorder_field = None
+        self.pause_recorder_body = None
+        self.pause_recorder_placeholder = None
+        self.pause_type_instead_button = None
+        self.pause_recording = False
+        self.pause_hotkey_mode = "record"
+        self._pause_recorder_binding = None
+        self._pause_recorder_key = None   # (hotkey, mode, armed) last drawn
         self.pause_hotkey_message = ""
         self.pause_hotkey_message_color = None
         self._pause_hotkey_shown = None     # the saved value last displayed
@@ -699,6 +711,7 @@ class StatusWindow:
         """The close button: hide to the tray, keep listening."""
         self._assert_main_thread()
         self._stop_recording()
+        self._stop_pause_recording()
         self.root.withdraw()
         self._visible = False
         self._sync_animation()
@@ -712,6 +725,8 @@ class StatusWindow:
         self._running = False
         self.refreshing = False          # a refresh in flight will never report back
         self._unbind_recorder()          # a stale root KeyPress binding is fatal
+        self.pause_recording = False
+        self._unbind_pause_recorder()
         self._forget_recent_appearance()
         for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
             try:
@@ -1168,6 +1183,20 @@ class StatusWindow:
         pause_row = self._setting_row(general, 10, PAUSE_TITLE, PAUSE_SUBTITLE,
                                       key="pause_hotkey")
         self.pause_hotkey_var = tkinter.StringVar(master=self.root)
+        self.pause_recorder_field = ctk.CTkFrame(
+            pause_row, width=110, height=28, fg_color=ui_theme.SURFACE_2,
+            corner_radius=ui_theme.RADIUS_S, border_width=1,
+            border_color=ui_theme.BORDER)
+        self.pause_recorder_field.grid(row=0, column=1, rowspan=2, sticky="e",
+                                       padx=(12, 0))
+        self.pause_recorder_field.grid_propagate(False)
+        self.pause_recorder_field.grid_columnconfigure(0, weight=1)
+        self.pause_recorder_body = ctk.CTkFrame(self.pause_recorder_field,
+                                                fg_color="transparent")
+        self.pause_recorder_body.grid(row=0, column=0, sticky="w", padx=8)
+        self._bind_pause_recorder_clicks(self.pause_recorder_field)
+        self.pause_recorder_field.bind(
+            "<FocusOut>", self._on_pause_recorder_focus_out)
         self.pause_hotkey_entry = ctk.CTkEntry(
             pause_row, textvariable=self.pause_hotkey_var, width=110, height=28,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
@@ -1190,12 +1219,21 @@ class StatusWindow:
             command=self._on_pause_hotkey_clear)
         self.pause_hotkey_clear_button.grid(row=0, column=3, rowspan=2,
                                             sticky="e", padx=(4, 0))
+        self.pause_type_instead_button = ctk.CTkButton(
+            pause_row, text=TYPE_INSTEAD, width=90, height=18,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(11),
+            command=self.pause_type_instead_clicked)
+        self.pause_type_instead_button.grid(row=2, column=1, columnspan=3,
+                                            sticky="e", padx=(0, 0))
         self.pause_hotkey_message_label = ctk.CTkLabel(
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.pause_hotkey_message_label.grid(row=11, column=0, columnspan=2,
                                              sticky="ew", padx=14,
                                              pady=(0, 12))
+        self._paint_pause_hotkey_mode()
 
         # ---- About -------------------------------------------------------
         about = self._settings_card(scroller, 2, "ABOUT", columns=3)
@@ -1338,6 +1376,7 @@ class StatusWindow:
         self._assert_main_thread()
         name = self._tab_name(value)
         self._stop_recording()           # leaving or re-entering disarms it too
+        self._stop_pause_recording()
         self.current_tab = name
         self._show_frame(name)
         if name == SETTINGS_TAB:
@@ -2164,6 +2203,7 @@ class StatusWindow:
         self._assert_main_thread()
         if not self.form_open or self.recording:
             return
+        self._stop_pause_recording()      # only one recorder may be armed
         self.recording = True
         self._recorder_hint = ""
         if self.recorder_hint_label is not None:
@@ -2300,6 +2340,164 @@ class StatusWindow:
         self.hotkey_mode = "record"
         self._paint_editor()
 
+    # ---- the pause hotkey recorder (v3-14, Settings -> General) -----------
+    def _bind_pause_recorder_clicks(self, widget):
+        """Make the pause recorder field and everything in it start recording."""
+        widget.bind("<Button-1>", self.pause_recorder_clicked)
+        for child in widget.winfo_children():
+            self._bind_pause_recorder_clicks(child)
+
+    def pause_recorder_clicked(self, event=None):
+        """A click on the pause recorder field."""
+        self._assert_main_thread()
+        self.start_pause_recording()
+        return "break"
+
+    def start_pause_recording(self):
+        """Arm the pause recorder: the next key press in this window is the hotkey.
+
+        Only this window's <KeyPress> binding is installed (never a global
+        hook), and the Commands recorder is disarmed first so two recorders are
+        never armed at once.
+        """
+        self._assert_main_thread()
+        if self.pause_recording:
+            return
+        self._stop_recording()
+        self.pause_recording = True
+        self._bind_pause_recorder()
+        self._refresh_pause_recorder()
+        try:
+            self.pause_recorder_field.focus_set()
+        except tkinter.TclError:
+            pass
+
+    def _bind_pause_recorder(self):
+        self._assert_main_thread()
+        self._unbind_pause_recorder()
+        self._pause_recorder_binding = self.root.bind(
+            "<KeyPress>", self._on_pause_recorder_key, add="+")
+
+    def _unbind_pause_recorder(self):
+        """Remove the window's KeyPress binding; safe on every exit path."""
+        self._assert_main_thread()
+        if self._pause_recorder_binding is None:
+            return
+        try:
+            self.root.unbind("<KeyPress>", self._pause_recorder_binding)
+        except tkinter.TclError:
+            pass
+        self._pause_recorder_binding = None
+
+    def _stop_pause_recording(self):
+        if not self.pause_recording and self._pause_recorder_binding is None:
+            return
+        self.pause_recording = False
+        self._unbind_pause_recorder()
+        self._refresh_pause_recorder()
+
+    def _on_pause_recorder_focus_out(self, event=None):
+        """Clicking away cancels recording without touching the saved hotkey."""
+        self._assert_main_thread()
+        if self.pause_recording:
+            self._stop_pause_recording()
+
+    def _on_pause_recorder_key(self, event):
+        """The armed pause recorder's one key: Esc/Tab cancels, else a combo."""
+        self._assert_main_thread()
+        if not self.pause_recording:
+            return None
+        if event.keysym in ("Escape", "Tab", "ISO_Left_Tab"):
+            self._stop_pause_recording()
+            return "break"
+        if widgets.is_modifier_key(event.keysym):
+            return "break"               # still waiting for the real key
+        try:
+            state = int(event.state)
+        except (TypeError, ValueError):
+            state = 0
+        hotkey = widgets.hotkey_from_event(event.keysym,
+                                           getattr(event, "char", ""), state)
+        if hotkey is None:
+            return self._refuse_pause_recording(RECORDER_HINT)
+        problem = settings.validate_pause_hotkey(hotkey)
+        if problem is not None:
+            return self._refuse_pause_recording(problem)
+        self._stop_pause_recording()
+        self._save_pause_hotkey(hotkey)
+        return "break"
+
+    def _refuse_pause_recording(self, message):
+        """Show the rule's own sentence, disarm, and save nothing."""
+        self._stop_pause_recording()
+        self._pause_hotkey_input_error = True
+        self._render_pause_hotkey_message(message, ui_theme.BAD)
+        return "break"
+
+    def _refresh_pause_recorder(self):
+        """Draw the pause field: armed, the saved keycaps, or the placeholder."""
+        self._assert_main_thread()
+        if (self.pause_recorder_body is None
+                or not self.pause_recorder_body.winfo_exists()):
+            return
+        hotkey = self.pause_hotkey_var.get().strip()
+        key = (hotkey, self.pause_hotkey_mode, self.pause_recording)
+        if key == self._pause_recorder_key:
+            return
+        self._pause_recorder_key = key
+        self._clear(self.pause_recorder_body)
+        self.pause_recorder_body.grid_columnconfigure(0, weight=1)
+        if self.pause_recording:
+            created = ctk.CTkLabel(
+                self.pause_recorder_body, text="\u25cf  " + PAUSE_RECORDER_ARMED,
+                anchor="w", font=ui_theme.font(11), text_color=ui_theme.BAD)
+            created.grid(row=0, column=0, sticky="w")
+            self.pause_recorder_placeholder = None
+        elif hotkey and self.pause_hotkey_mode == "record":
+            created = widgets.keycaps(self.pause_recorder_body, hotkey)
+            created.grid(row=0, column=0, sticky="w")
+            self.pause_recorder_placeholder = None
+        else:
+            created = ctk.CTkLabel(
+                self.pause_recorder_body, text=PAUSE_RECORDER_IDLE, anchor="w",
+                font=ui_theme.font(11), text_color=ui_theme.FAINT)
+            created.grid(row=0, column=0, sticky="w")
+            self.pause_recorder_placeholder = created
+        self._bind_pause_recorder_clicks(created)
+
+    def pause_type_instead_clicked(self):
+        """The 'Type it instead' link: show the text entry and Save."""
+        self._assert_main_thread()
+        self._stop_pause_recording()
+        self.pause_hotkey_mode = "type"
+        self._paint_pause_hotkey_mode()
+
+    def pause_record_instead_clicked(self):
+        """Back from the text entry to the click-to-record field."""
+        self._assert_main_thread()
+        self._stop_pause_recording()
+        self.pause_hotkey_mode = "record"
+        self._paint_pause_hotkey_mode()
+
+    def _paint_pause_hotkey_mode(self):
+        """Swap the recorder field and the entry/Save without row renumbering."""
+        self._assert_main_thread()
+        if self.pause_recorder_field is None:
+            return
+        if self.pause_hotkey_mode == "type":
+            self.pause_recorder_field.grid_remove()
+            self.pause_hotkey_entry.grid()
+            self.pause_hotkey_save_button.grid()
+            self.pause_type_instead_button.configure(
+                text=RECORD_INSTEAD, command=self.pause_record_instead_clicked)
+        else:
+            self.pause_hotkey_entry.grid_remove()
+            self.pause_hotkey_save_button.grid_remove()
+            self.pause_recorder_field.grid()
+            self.pause_type_instead_button.configure(
+                text=TYPE_INSTEAD, command=self.pause_type_instead_clicked)
+            self._refresh_pause_recorder()
+
     def step_cooldown(self, delta):
         """The stepper's +/-: 0.5 s per click, clamped to the design's 0-60 s."""
         self._assert_main_thread()
@@ -3625,6 +3823,7 @@ class StatusWindow:
             if self.pause_hotkey_message == self._pause_hotkey_shown_error:
                 self._render_pause_hotkey_message("", MUTED)
             self._pause_hotkey_shown_error = None
+        self._refresh_pause_recorder()
 
     def _pause_hotkey_entry_focused(self):
         """Is the keyboard focus in the row's entry (typing must not be reset)?"""
```

## Gate 1 decision (Architect)

APPROVE — plan and test radius are well-grounded and match the locked v3.2 spec.

Notes for builder:
- **Toggle button wording (answer to investigator question):** Reuse the existing shared constants `TYPE_INSTEAD` (`"Type it instead"`) and `RECORD_INSTEAD` (`"Record it instead"`) from `window.py:173-174` so the Commands and Settings recorders read identically, and pin those constants in the new tests.
- **Row layout in type mode:** When `"Type it instead"` switches to `pause_hotkey_entry` + `pause_hotkey_save_button`, keep `pause_type_instead_button` (showing `RECORD_INSTEAD`) accessible without colliding with Save/Clear or clipping in the 480 px window (e.g., place the toggle link cleanly below the controls or size the row so all visible buttons fit).
- **Modifier-only presses & disarm edges:** Mirror the Commands recorder on modifier-only `<KeyPress>` events (stay armed while the user holds Ctrl/Alt/Shift/Win for a combo), cancel cleanly on `Escape`, `Tab`/`ISO_Left_Tab`, `<FocusOut>`, tab switch, `hide()`, `close()`, Clear, mode toggle, and mutual disarm with the Commands recorder.
- **Controller concurrency:** In `_on_global_hotkey()`, read `was` under `_run_lock` (and bail out if `_closed`), call `now = self.toggle()`, and spawn the `vcv-sound` daemon thread only when `self.sound_on_trigger and not self._closed and now != was`.
- **Byte-identity pin:** Keep the `click_wav()` sha256 pin (`361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0`) in `tests/test_sound.py` and keep the new pause-recorder test on an off-screen mapped 1x1 root (same pattern as `tests/test_commands_recorder.py`) with `sound_player` and `hotkey_factory` injected.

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
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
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
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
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