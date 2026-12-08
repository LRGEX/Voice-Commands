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

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I57 (locked)
SYMPTOM: Two user-reported issues during `v3.3.CP` live testing:
1. "Fire again after silence" set to `5.0 s` fires much earlier than 5 seconds of real silence because `SILENCE_RMS_THRESHOLD = 0.02` (`-34 dBFS`) is a hard-coded cutoff too high for typical desk/condenser microphones (soft/normal speech dips below `-34 dB` and starts counting as silence while the user is still speaking).
2. In the Settings tab, the **Export…** and **Import…** buttons sit inside the **ABOUT** card below the "Developed by" logo instead of having their own dedicated **BACKUP** card alongside the other settings cards.
REPRO:
1. Feed `Listener` quiet-room background (`rms ~ 0.002`) followed by a trigger phrase and soft conversational speech (`rms ~ 0.012`, well above the room's noise floor but below `0.02`): with the current fixed `SILENCE_RMS_THRESHOLD = 0.02`, the silence counter advances during the soft speech and fires the auto-refire prematurely instead of waiting for real silence.
2. Open the Settings tab in `window.StatusWindow`: `export_settings_button` and `import_settings_button` are children of the **ABOUT** card rather than a dedicated **BACKUP** card between **GENERAL** and **ABOUT**.
SCOPE: listener.py, window.py, tests/test_v33_polish.py (new), existing tests only if a card-parent or fixed-threshold assumption needs updating. Do NOT touch settings.py, controller.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Adaptive noise-floor silence detection in `listener.py` (standard voice-app approach, zero new deps):
   - When `silence_threshold` is NOT explicitly passed (`silence_threshold=None`, the production default), `Listener.run()` uses an adaptive noise-floor tracker on the 0.1 s `rms` blocks:
     - Tracks a rolling ambient `noise_floor` estimate (asymmetric EMA: adapts quickly downward when `rms < noise_floor`, adapts very slowly upward when `rms > noise_floor` so sustained speech does not drag the floor up quickly, initialized conservatively low e.g. from the first quiet block / low initial seed).
     - Computes the active silence threshold as `min(MAX_SILENCE_RMS, max(MIN_SILENCE_RMS, noise_floor * SILENCE_SPEECH_MARGIN))` (e.g. `MIN_SILENCE_RMS = 0.004`, `MAX_SILENCE_RMS = 0.05`, `SILENCE_SPEECH_MARGIN = 2.5` ≈ `+8 dB` above ambient room noise).
     - Consequently:
       - On a quiet microphone (`noise_floor ~ 0.002`), soft speech (`rms ~ 0.012`) is ABOVE threshold (`~0.005`) and resets `quiet_blocks = 0` — silence only counts once the user actually stops speaking!
       - On a noisier microphone (`noise_floor ~ 0.012`), ambient room noise (`rms ~ 0.012`) is BELOW threshold (`~0.030`), so silence still counts and auto-refire still fires after `silence_delay_sec`!
   - Backward compatibility: when a caller explicitly passes a numeric `silence_threshold` (e.g. existing `tests/test_silence_refire.py` passing `silence_threshold=0.02`), `Listener` continues to use that exact fixed threshold so all existing deterministic tests remain valid. Keep `SILENCE_RMS_THRESHOLD` exported in `listener.py` if any test imports it.
2. Dedicated **BACKUP** card in Settings (`window.py`):
   - Move `export_settings_button`, `import_settings_button`, and `settings_notice_label` out of the **ABOUT** card into a new dedicated **BACKUP** card (`self._settings_card(scroller, 2, "BACKUP", ...)`), shifting **ABOUT** to row 3 (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **ABOUT**).
   - Keep **Export…** and **Import…** side-by-side in a clean row with standard Settings button styling (`fg_color=ui_theme.SURFACE_2`, `hover_color=ui_theme.SURFACE_3`, `text_color=ui_theme.TEXT`, matching `sound_test_button` / `pause_hotkey_save_button`) plus a brief subtitle (e.g. `"Save or restore your commands and settings as JSON"`), with `settings_notice_label` directly below them inside the **BACKUP** card.
   - Keep `export_settings_button`, `import_settings_button`, `settings_notice_label`, `export_settings_clicked`, `import_settings_clicked`, and the injectable `browse_export_path`/`browse_import_path` seams working identically.
   - **ABOUT** card returns to its clean 4-row layout (Version, Model, Settings file + Open folder, Developed by + LRGEX logo).
3. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v33_polish.py`:
     - Test adaptive noise-floor on BOTH a quiet mic (soft speech `rms ~ 0.012` does NOT trigger premature refire; real silence afterward DOES fire after `silence_delay_sec`) AND a noisy mic (ambient `rms ~ 0.012` DOES count as silence and fires after `silence_delay_sec` while louder speech `rms ~ 0.06` resets it).
     - Test that `export_settings_button` and `import_settings_button` live in the **BACKUP** card (separate from **ABOUT**, ordered between **GENERAL** and **ABOUT**) using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`.
   - Never open real microphones, real OS dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v33_polish.py` includes a `V324_REG` test that feeds quiet ambient audio (`rms ~ 0.002`), triggers a `refire_on_silence=True` command, then feeds continuous soft speech (`rms ~ 0.012`) longer than `silence_delay_sec` and asserts NO premature auto-refire occurs (fails pre-fix because fixed `SILENCE_RMS_THRESHOLD = 0.02` treats `0.012` as silence and fires immediately), followed by real silence (`rms ~ 0.002`) where auto-refire DOES fire once; AND asserts `export_settings_button` / `import_settings_button` are in the **BACKUP** card, not **ABOUT**.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG`

## Builder diff (c400d6f558373e417b7603cd9ed69df0dd15d077..8286af01c5c6adc8e686b5f268efb3e76a59fb3b)

```
diff --git a/listener.py b/listener.py
index a6d99cb..aba5678 100644
--- a/listener.py
+++ b/listener.py
@@ -88,7 +88,27 @@ DEFAULT_SILENCE_DELAY_SEC = 2.0
 MIN_SILENCE_DELAY_SEC = 0.5
 MAX_SILENCE_DELAY_SEC = 10.0
 # A quiet room measures well below this; speech and most music above it.
+# Kept for callers/tests that pass an explicit fixed threshold (v3-24, I57).
 SILENCE_RMS_THRESHOLD = 0.02
+# v3-24 (I57): the production default adapts to the room instead of using one
+# compile-time cutoff. A -34 dBFS cutoff counted soft speech on a quiet desk
+# microphone as silence. The active threshold is SILENCE_SPEECH_MARGIN above a
+# rolling ambient noise floor, clamped to a sane range: a quiet room (~0.002)
+# gives ~0.005, so soft speech (0.012) resets the counter while genuine silence
+# still counts; a noisy room (~0.012) gives ~0.030, so its ambient noise still
+# counts as silence. The floor falls fast (DOWN) and rises very slowly (UP, with
+# an absolute per-block cap) so sustained speech never drags it up.
+MIN_SILENCE_RMS = 0.004
+MAX_SILENCE_RMS = 0.05
+SILENCE_SPEECH_MARGIN = 2.5
+NOISE_FLOOR_SEED_CAP = MAX_SILENCE_RMS / SILENCE_SPEECH_MARGIN   # 0.02
+# A block below this is a DIGITAL gap (a WAV's zero padding), not room
+# ambience: letting it drag the floor down would then make a noisy room's own
+# hum read as speech until the slow upward adaptation recovers (~20 s).
+NOISE_FLOOR_MIN_RMS = MIN_SILENCE_RMS / SILENCE_SPEECH_MARGIN    # 0.0016
+NOISE_FLOOR_DOWN_ALPHA = 0.5                                   # per 0.1 s block
+NOISE_FLOOR_UP_ALPHA = 0.005                                   # per 0.1 s block
+NOISE_FLOOR_UP_STEP = 0.00004      # absolute cap per block (0.0004 RMS / s)
 
 
 def input_level(chunk):
@@ -297,14 +317,15 @@ class Listener:
     device name, or a legacy index -- resolved at every start) and the model
     directory (settings.py supplies them per run; the defaults are today's values).
     silence_threshold: the RMS below which a 0.1 s block counts as silence
-    (v3-20); the default is the production one, the tests pass a fixed value.
+    (v3-20); an explicit number is used exactly as given, while None (the
+    production default, v3-24) adapts to the room's noise floor.
     """
 
     def __init__(self, events=None, stop_event=None, send_key=None,
                  audio_source=None, model=None, commands=None,
                  mic_device=MIC_DEVICE, model_path=MODEL_PATH,
                  foreground_app=None, run_action=None,
-                 silence_threshold=SILENCE_RMS_THRESHOLD):
+                 silence_threshold=None):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
@@ -367,6 +388,10 @@ class Listener:
                 # the end of the audio discards it for free. It is armed only by
                 # a command with refire_on_silence, and it is single-shot.
                 refire = {"command": None, "quiet_blocks": 0, "target_blocks": 0}
+                # v3-24 (I57): the adaptive room estimate, run-local. None until
+                # the first level block seeds it, and unused when the caller
+                # passed an explicit fixed silence_threshold.
+                noise_floor = None
                 while True:
                     if self.stop_event.is_set():
                         break
@@ -399,10 +424,35 @@ class Listener:
                         level_tail = level_tail[LEVEL_BYTES:]
                         rms = input_level(block)
                         self.events.put({"type": "level", "rms": rms})
+                        # v3-24: the fixed cutoff is only for an explicit
+                        # caller; production follows the room. The floor seed is
+                        # capped so a stream opening on loud speech cannot pin
+                        # it high, and downward adaptation is fast while upward
+                        # is rate-limited so sustained speech never reads as
+                        # ambient noise.
+                        if self._silence_threshold is not None:
+                            silence_threshold = self._silence_threshold
+                        else:
+                            if noise_floor is None:
+                                noise_floor = min(
+                                    max(rms, NOISE_FLOOR_MIN_RMS),
+                                    NOISE_FLOOR_SEED_CAP)
+                            elif rms < noise_floor:
+                                if rms >= NOISE_FLOOR_MIN_RMS:
+                                    noise_floor += NOISE_FLOOR_DOWN_ALPHA * (
+                                        rms - noise_floor)
+                            else:
+                                noise_floor += min(
+                                    NOISE_FLOOR_UP_ALPHA * (rms - noise_floor),
+                                    NOISE_FLOOR_UP_STEP)
+                            silence_threshold = min(
+                                MAX_SILENCE_RMS,
+                                max(MIN_SILENCE_RMS,
+                                    noise_floor * SILENCE_SPEECH_MARGIN))
                         # The silence re-fire counts these blocks, never a clock:
                         # a fixture decoding faster than real time stays exact.
                         if refire["command"] is not None:
-                            if rms < self._silence_threshold:
+                            if rms < silence_threshold:
                                 refire["quiet_blocks"] += 1
                             else:
                                 refire["quiet_blocks"] = 0
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 4a455d7..e92078e 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -1,4 +1,4 @@
-"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): three cards.
+"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): four cards.
 
 Real CustomTkinter on the pytest main thread with a withdrawn root, real files
 under tmp_path, the real controller. The mic list is this PC's real one (a
@@ -87,11 +87,11 @@ def windows(settings_root):
         yield build
 
 
-# ---- the three cards -----------------------------------------------------
+# ---- the four cards ------------------------------------------------------
 
 def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                                                                windows):
-    """MICROPHONE, GENERAL, ABOUT, and the two new General rows' wording."""
+    """MICROPHONE, GENERAL, BACKUP, ABOUT (v3-24), and the General rows' wording."""
     path = write_settings(tmp_path / "settings.json")
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
@@ -100,7 +100,7 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
         open_settings_tab(window)
 
         assert [label.cget("text") for label in window.settings_titles] == [
-            "MICROPHONE", "GENERAL", "ABOUT"]
+            "MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]
 
         titles = {key: row[0].cget("text")
                   for key, row in window.setting_rows.items()}
diff --git a/tests/test_v33_polish.py b/tests/test_v33_polish.py
new file mode 100644
index 0000000..704c99d
--- /dev/null
+++ b/tests/test_v33_polish.py
@@ -0,0 +1,259 @@
+"""v3.3.CP polish (v3-24, I57): adaptive silence floor + the Settings Backup card.
+
+Two user-reported issues from live testing:
+
+1. "Fire again after silence" fired during soft speech because the silence
+   cutoff was one hard-coded 0.02 RMS (-34 dBFS). The production default now
+   follows the room's noise floor (listener.py) while an explicit numeric
+   `silence_threshold` keeps the old exact behaviour.
+2. Export/Import lived inside the ABOUT card; they now have their own BACKUP
+   card between GENERAL and ABOUT (window.py).
+
+The audio is plain bytes fed to the real Listener (a WAV fixture plus
+generated tones): no microphone, no key press. The UI uses ONE module-scoped
+StatusWindow on the session `shared_root` (L68), with both file-dialog seams
+untouched because no dialog is opened here.
+"""
+
+import json
+import math
+import queue
+import struct
+import threading
+import wave
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import listener
+
+FIXTURES = Path(__file__).parent / "fixtures"
+MIC_CHUNK = 16000       # bytes per fed chunk: 0.5 s of 16 kHz int16 mono
+RATE = 16000
+FULL_SCALE = 32768
+
+
+# ---- audio helpers --------------------------------------------------------
+
+def wav_bytes(name):
+    """The body of one fixture, exactly as the mic stream would deliver it."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        assert handle.getnchannels() == 1
+        assert handle.getframerate() == RATE
+        assert handle.getsampwidth() == 2
+        return handle.readframes(handle.getnframes())
+
+
+def tone_rms(seconds, rms, frequency=220.0):
+    """`seconds` of a sine whose measured RMS is `rms` (0..1 full scale)."""
+    amplitude = rms * math.sqrt(2.0) * FULL_SCALE
+    frames = int(RATE * seconds)
+    return b"".join(struct.pack("<h", int(amplitude * math.sin(
+        2.0 * math.pi * frequency * index / RATE))) for index in range(frames))
+
+
+def feed(*parts):
+    """Split the concatenated stream into mic-sized chunks."""
+    data = b"".join(parts)
+    return [data[start:start + MIC_CHUNK]
+            for start in range(0, len(data), MIC_CHUNK)]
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
+class Sender:
+    def __init__(self):
+        self.calls = []
+
+    def __call__(self, hotkey):
+        self.calls.append(hotkey)
+
+
+def run_listener(chunks, model, commands):
+    events = queue.Queue()
+    run = listener.Listener(events=events, stop_event=threading.Event(),
+                            model=model, audio_source=chunks,
+                            run_action=lambda command: None,
+                            send_key=Sender(), commands=commands)
+    run.run()
+    return drain(events)
+
+
+def triggered(events):
+    return [event for event in events if event["type"] == "triggered"]
+
+
+def levels_before_auto_refire(events):
+    """How many 0.1 s level blocks the listener saw before the automatic fire."""
+    levels = 0
+    for event in events:
+        if event["type"] == "level":
+            levels += 1
+        elif event["type"] == "triggered" and event.get("auto_refire"):
+            return levels
+    return None
+
+
+def command(**overrides):
+    fields = {"phrase": listener.PHRASE, "hotkey": listener.HOTKEY,
+              "min_confidence": 0.9, "cooldown_sec": 3,
+              "refire_on_silence": True, "silence_delay_sec": 1.0}
+    fields.update(overrides)
+    return listener.Command(**fields)
+
+
+QUIET_RMS = 0.002       # a quiet room
+SOFT_SPEECH_RMS = 0.012  # soft conversational speech, above the room floor
+NOISY_RMS = 0.012       # a hissy microphone's ambient level
+LOUD_SPEECH_RMS = 0.06  # clearly above the noisy ambient level
+
+
+# ---- the listener: adaptive noise floor -----------------------------------
+
+def test_silence_floor_follows_a_quiet_room_and_ignores_soft_speech(model):
+    """Quiet room 0.002: soft speech 0.012 is NOT silence; real silence is."""
+    quiet = tone_rms(0.2, QUIET_RMS, frequency=120.0)
+    soft = tone_rms(3.0, SOFT_SPEECH_RMS)
+    parts = [tone_rms(0.5, QUIET_RMS, frequency=120.0), wav_bytes("phrase.wav"),
+             quiet, soft, tone_rms(2.0, QUIET_RMS, frequency=120.0)]
+    events = run_listener(feed(*parts), model, [command()])
+
+    fires = triggered(events)
+    assert len(fires) == 2, [(event.get("auto_refire"), event["type"])
+                             for event in events
+                             if event["type"] == "triggered"]
+    assert "auto_refire" not in fires[0]
+    assert fires[1]["auto_refire"] is True
+
+    # The auto-fire must wait for the REAL silence, not fire inside the soft
+    # speech: the block counter proves when it happened.
+    soft_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
+    levels = levels_before_auto_refire(events)
+    assert levels is not None
+    assert levels >= soft_end_block, (levels, soft_end_block)
+
+
+def test_silence_floor_still_counts_a_noisy_room_as_silence(model):
+    """Noisy room 0.012: ambient counts as silence; 0.06 speech resets it."""
+    quiet = tone_rms(0.2, NOISY_RMS, frequency=120.0)
+    loud = tone_rms(0.5, LOUD_SPEECH_RMS)
+    parts = [tone_rms(0.5, NOISY_RMS, frequency=120.0), wav_bytes("phrase.wav"),
+             quiet, loud, tone_rms(2.0, NOISY_RMS, frequency=120.0)]
+    events = run_listener(feed(*parts), model, [command()])
+
+    fires = triggered(events)
+    assert len(fires) == 2, [(event.get("auto_refire"), event["type"])
+                             for event in events
+                             if event["type"] == "triggered"]
+    assert fires[1]["auto_refire"] is True
+
+    # The louder speech reset the counter: the fire comes after it ends.
+    loud_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
+    levels = levels_before_auto_refire(events)
+    assert levels is not None
+    assert levels >= loud_end_block, (levels, loud_end_block)
+
+
+def test_an_explicit_fixed_threshold_keeps_its_exact_behaviour(model):
+    """Backward compatibility: a numeric silence_threshold is used as given."""
+    # With the OLD 0.02 cutoff, this 0.012 stream counts as silence and fires.
+    events = queue.Queue()
+    run = listener.Listener(events=events, stop_event=threading.Event(),
+                            model=model,
+                            audio_source=feed(wav_bytes("phrase.wav"),
+                                              tone_rms(1.5, QUIET_RMS,
+                                                       frequency=120.0),
+                                              tone_rms(2.0, SOFT_SPEECH_RMS)),
+                            run_action=lambda command: None,
+                            send_key=Sender(), commands=[command()],
+                            silence_threshold=listener.SILENCE_RMS_THRESHOLD)
+    run.run()
+    fires = triggered(drain(events))
+    assert len(fires) == 2
+    assert fires[1]["auto_refire"] is True
+
+
+# ---- the Settings tab: a dedicated BACKUP card ----------------------------
+
+def card_titles(window):
+    """The Settings card widgets by their title label (order preserved)."""
+    return [(label.master, label.cget("text"))
+            for label in window.settings_titles]
+
+
+def card_containing(widget, cards):
+    """The Settings card an ancestor of `widget` is (inner rows allowed)."""
+    node = widget
+    while node is not None:
+        if node in cards:
+            return node
+        node = getattr(node, "master", None)
+    return None
+
+
+@pytest.fixture(scope="module")
+def settings_window(tmp_path_factory, model, shared_root):
+    """ONE module-scoped StatusWindow on the shared root (L68)."""
+    folder = tmp_path_factory.mktemp("v33_polish")
+    path = folder / "settings.json"
+    path.write_text(json.dumps({"commands": [
+        {"phrase": listener.PHRASE, "hotkey": listener.HOTKEY,
+         "min_confidence": 0.9, "cooldown_sec": 3}]}), encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = app_helpers.make_window(controller, root=shared_root)
+    try:
+        window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+        window.drain()
+        yield window, controller
+    finally:
+        app_helpers.discard_window(window, shared_root)
+        app_helpers.close_controller(controller)
+
+
+def test_V324_REG_the_backup_card_holds_export_and_import(settings_window,
+                                                          model):
+    """REGRESSION: V324_REG -- soft speech is not silence; Export/Import live
+    in the BACKUP card.
+
+    Both arms fail on the pre-fix tree: the fixed 0.02 cutoff fires the
+    auto-refire while soft speech is still playing, and both buttons are
+    children of the ABOUT card.
+    """
+    window, _controller = settings_window
+
+    # --- the Settings BACKUP card --------------------------------------
+    cards = card_titles(window)
+    assert [title for _card, title in cards] == [
+        "MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]
+    backup = cards[2][0]
+    about = cards[3][0]
+
+    for name in ("export_settings_button", "import_settings_button",
+                 "settings_notice_label"):
+        widget = getattr(window, name)
+        assert card_containing(widget, {backup, about}) is backup, name
+    assert card_containing(window.open_settings_button,
+                           {backup, about}) is about
+
+    # --- adaptive silence (quiet room) ---------------------------------
+    quiet = tone_rms(0.2, QUIET_RMS, frequency=120.0)
+    soft = tone_rms(3.0, SOFT_SPEECH_RMS)
+    parts = [tone_rms(0.5, QUIET_RMS, frequency=120.0), wav_bytes("phrase.wav"),
+             quiet, soft, tone_rms(2.0, QUIET_RMS, frequency=120.0)]
+    events = run_listener(feed(*parts), model, [command()])
+    fires = triggered(events)
+    assert len(fires) == 2
+    assert "auto_refire" not in fires[0]
+    assert fires[1]["auto_refire"] is True
+    soft_end_block = len(b"".join(parts[:4])) // (16000 * 2 // 10)
+    levels = levels_before_auto_refire(events)
+    assert levels is not None
+    assert levels >= soft_end_block, (levels, soft_end_block)
diff --git a/window.py b/window.py
index 7a77d67..677ce6e 100644
--- a/window.py
+++ b/window.py
@@ -364,6 +364,7 @@ ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offl
 OPEN_SETTINGS = "Open"
 EXPORT_SETTINGS = "Export\u2026"
 IMPORT_SETTINGS = "Import\u2026"
+SETTINGS_BACKUP_HELP = "Save or restore your commands and settings as JSON"
 SETTINGS_EXPORTED = "settings exported to "
 SETTINGS_IMPORTED = "settings imported"
 SETTINGS_EXPORT_FAILED = "could not export the settings: "
@@ -1180,7 +1181,7 @@ class StatusWindow:
         return label
 
     def _build_settings(self, tab):
-        """The Settings tab (design #p-settings): MICROPHONE, GENERAL, ABOUT.
+        """The Settings tab (design #p-settings): MICROPHONE, GENERAL, BACKUP, ABOUT.
 
         The Microphone card is the v1-01b picker (a saved device NAME, the
         Windows default, the "(not connected)" label) plus the design's refresh
@@ -1369,8 +1370,41 @@ class StatusWindow:
                                              pady=(0, 12))
         self._paint_pause_hotkey_mode()
 
+        # ---- Backup (v3-24, I57) ------------------------------------------
+        backup = self._settings_card(scroller, 2, "BACKUP")
+        ctk.CTkLabel(backup, text=SETTINGS_BACKUP_HELP, anchor="w",
+                     justify="left", wraplength=380,
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=MUTED).grid(row=1, column=0, columnspan=2,
+                                            sticky="ew", padx=14,
+                                            pady=(0, 6))
+        backup_row = ctk.CTkFrame(backup, fg_color="transparent")
+        backup_row.grid(row=2, column=0, columnspan=2, sticky="w", padx=14,
+                        pady=(0, 4))
+        # v3-22: back up / restore the whole settings file (a worker thread each).
+        self.export_settings_button = ctk.CTkButton(
+            backup_row, text=EXPORT_SETTINGS, width=84, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.export_settings_clicked)
+        self.export_settings_button.grid(row=0, column=0, sticky="w",
+                                         padx=(0, 8))
+        self.import_settings_button = ctk.CTkButton(
+            backup_row, text=IMPORT_SETTINGS, width=84, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.import_settings_clicked)
+        self.import_settings_button.grid(row=0, column=1, sticky="w")
+        self.settings_notice_label = ctk.CTkLabel(
+            backup, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.settings_notice_label.grid(row=3, column=0, columnspan=2,
+                                        sticky="ew", padx=14, pady=(0, 12))
+
         # ---- About -------------------------------------------------------
-        about = self._settings_card(scroller, 2, "ABOUT", columns=3)
+        about = self._settings_card(scroller, 3, "ABOUT", columns=3)
         about.grid_columnconfigure(0, weight=0, minsize=110)  # the .kv key column
         about.grid_columnconfigure(1, weight=1)         # the .kv value column
         self.about_version_label = self._about_row(
@@ -1388,28 +1422,6 @@ class StatusWindow:
                                        pady=(2, 14))
         # v3-05 fold I37: "Developed by" + the LRGEX logo (one image per theme).
         self._build_about_developer(about, 4)
-        # v3-22: back up / restore the whole settings file (a worker thread each).
-        self.export_settings_button = ctk.CTkButton(
-            about, text=EXPORT_SETTINGS, width=84, height=24,
-            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
-            text_color=ui_theme.ACCENT, border_width=0,
-            font=ui_theme.font(ui_theme.FONT_SUB),
-            command=self.export_settings_clicked)
-        self.export_settings_button.grid(row=5, column=0, columnspan=2,
-                                         sticky="w", padx=(14, 6), pady=(0, 4))
-        self.import_settings_button = ctk.CTkButton(
-            about, text=IMPORT_SETTINGS, width=84, height=24,
-            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
-            text_color=ui_theme.ACCENT, border_width=0,
-            font=ui_theme.font(ui_theme.FONT_SUB),
-            command=self.import_settings_clicked)
-        self.import_settings_button.grid(row=6, column=0, columnspan=2,
-                                         sticky="w", padx=(14, 6), pady=(0, 4))
-        self.settings_notice_label = ctk.CTkLabel(
-            about, text="", anchor="w", justify="left", wraplength=380,
-            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
-        self.settings_notice_label.grid(row=7, column=0, columnspan=2,
-                                        sticky="ew", padx=14, pady=(0, 12))
 
     def _build_about_developer(self, parent, row):
         """The About card's last row: the text and the shipped LRGEX logo.
```

## Gate 1 decision (Architect)

APPROVE — solid root-cause proof and clean plan; two implementation notes for the builder below.

Notes for the builder:
- **Noise-floor initialization & EMA tuning**: Reconcile the two points in the packet cleanly so both quiet-mic and noisy-mic cases pass without race/warmup fragility:
  - Cap the initial `noise_floor` seed from the first block at `MAX_SILENCE_RMS / SILENCE_SPEECH_MARGIN` (e.g. `min(rms, MAX_SILENCE_RMS / SILENCE_SPEECH_MARGIN)` = `0.02`), so a noisy mic (`~0.012`) calibrates immediately on block 1 while a stream opening on loud speech (`>= 0.05`) never pins the floor artificially high.
  - Use a fast downward alpha (e.g. `0.35`–`0.5` per 0.1 s block) so even a speech-first stream drops to the true quiet floor within a few 0.1 s blocks, and a slow upward alpha (e.g. `0.004`–`0.005` per 0.1 s block) so sustained soft speech (`0.012` for 3–5 s over a `0.002` floor) keeps `noise_floor * SILENCE_SPEECH_MARGIN < 0.012` while genuine ambient-noise increases still adapt over ~20–25 s.
  - Keep `SILENCE_RMS_THRESHOLD` exported in `listener.py`, default `silence_threshold=None` in `Listener.__init__`, and preserve exact fixed-threshold behavior whenever a caller passes a numeric `silence_threshold`.
- **BACKUP card widget hierarchy**: If you place `export_settings_button` and `import_settings_button` side-by-side inside an inner row `CTkFrame` within the `BACKUP` card, have tests verify card membership by walking `.master` ancestry (inside `BACKUP`, not inside `ABOUT`) rather than asserting direct `.master is backup_card`. Also remember to update `tests/test_settings_tab.py` for the 4-card order `["MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]` and reuse ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` in `tests/test_v33_polish.py` (L68).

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