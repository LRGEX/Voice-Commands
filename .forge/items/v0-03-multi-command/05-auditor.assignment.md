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

ITEM: v0-03 multi-command — grammar = all command phrases + "[unk]"; each phrase presses its own hotkey with its own confidence + cooldown; vocabulary check against the model
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.3 + Design intake I4 (user: "add other phrases and hotkeys … make it a general app"; the user approved this one change to the recognition logic) + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`settings.json` already holds a list of commands (v0-02), but `Listener` recognises one phrase only and the console
wrapper passes `commands[0]`. Commands 2..N are ignored.

SCOPE (this item only):
1. `Listener` takes the list of `settings.Command` (phrase, hotkey, min_confidence, cooldown_sec):
   - grammar = `json.dumps([*phrases, "[unk]"])` in the settings order. This keeps the accuracy trick: any speech that is
     not a command phrase becomes "[unk]".
   - a result fires a command only when `result["text"]` EQUALS one command phrase exactly (today's strict match; a text
     holding two phrases or extra words fires nothing, as today).
   - confidence = min per-word `conf` (today's rule), compared with THAT command's min_confidence.
   - cooldown is PER COMMAND (`now - last_fire[phrase] > cooldown_sec`): command B may fire right after command A.
   - events gain the hotkey: triggered {phrase, hotkey, confidence}; ignored {phrase, hotkey, confidence, reason}.
     Existing event keys keep their names and meaning.
2. Vocabulary check at start, with the REAL model: Vosk silently drops grammar words it does not know, so a phrase with
   an unknown word can never match. Check every word of every phrase with the vosk vocabulary lookup
   (candidate: `Model.vosk_model_find_word` in the installed `vosk/__init__.py:62` — the investigator MEASURES its
   return values for a known and an unknown word before the plan relies on it). A command with an unknown word is left
   OUT of the grammar and emits one {"type": "warning", "phrase", "message"} event naming the unknown word(s). If no
   command is left → one error event, then stopped (no recognizer with an empty grammar).
3. The single-command behaviour is UNCHANGED: with today's one default command every existing listener test passes
   with only constructor-call changes in the tests (no assertion weakened). State in the result each test line changed.
4. `discord_clip_voice.py` passes all commands; its startup print lists every active command ("phrase" → hotkey) and
   prints each warning.
5. Move the suite-wide guards (no real `%APPDATA%\VoiceCommands`, no real keys, no mic) into `tests/conftest.py`
   (lesson L8) so every test module is protected.

TESTS (real Vosk model, Zira TTS fixtures made by extending `tests/fixtures/make_fixtures.ps1`; lessons L1, L4):
- two commands, e.g. "discord clip that" → alt+c and a second 3-word phrase of ordinary English words → another
  hotkey: each phrase fires only its own hotkey (injected sender records the calls);
- per-command cooldown: A then B inside A's cooldown → both fire; A twice inside A's cooldown → one fire + one
  ignored(cooldown);
- per-command confidence: B's threshold above 1.0 (L1) → B ignored(low-confidence) while A still fires;
- unknown word: a phrase with a made-up word → warning event, the other commands still fire; all commands unknown →
  error + stopped;
- an unrelated sentence → no fire (the [unk] trick with 2+ phrases);
- REGRESSION: the two-command fire test (it cannot pass on the pre-fix single-phrase Listener).

OUT OF SCOPE: tray, window, settings UI, new settings fields, any change to settings validation rules,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files, actions other than hotkeys.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT".

RULES (ledger Standing rules + lessons L1–L9):
- Tests import the REAL libraries; no catch-all mocks.
- Cite the docs or the installed source path for each NEW external API call (the vosk vocabulary lookup).
- Never run the real mic listener or send real keys during tests.

## Builder diff (0b6530fa0d1517935ef40be1016f534768b9ee7c..8cd51905c42f89a30e5fae5ea428c43dbb16f375)

```
diff --git a/discord_clip_voice.py b/discord_clip_voice.py
index 1074d08..5a58f13 100644
--- a/discord_clip_voice.py
+++ b/discord_clip_voice.py
@@ -23,11 +23,9 @@ from listener import Listener
 
 
 def build_listener(config, **kwargs):
-    """The Listener for commands[0]; construction loads no model and opens no mic."""
-    command = config.commands[0]
-    return Listener(phrase=command.phrase, hotkey=command.hotkey,
-                    min_confidence=command.min_confidence,
-                    cooldown_sec=command.cooldown_sec,
+    """The Listener for every configured command; construction loads no model and
+    opens no mic (run() does the vocabulary check and the recognition)."""
+    return Listener(commands=config.commands,
                     mic_device=config.mic_device,
                     model_path=config.model_path,
                     **kwargs)
@@ -38,7 +36,6 @@ def main(settings_path=None):
     for error in errors:
         print(f"Settings: {error}")
     listener = build_listener(config)
-    phrase = config.commands[0].phrase
     worker = threading.Thread(target=listener.run, daemon=True)
     worker.start()
     try:
@@ -49,11 +46,18 @@ def main(settings_path=None):
                 continue
             kind = event["type"]
             if kind == "listening":
-                print(f'Listening for "{phrase}"... (Ctrl+C to quit)')
+                # The post-vocabulary-check list: exactly what can fire now.
+                listing = "; ".join(f'"{command["phrase"]}" -> {command["hotkey"]}'
+                                    for command in event["commands"])
+                print(f"Listening for {listing}... (Ctrl+C to quit)")
+            elif kind == "warning":
+                print(f'Skipped "{event["phrase"]}": {event["message"]}')
             elif kind == "triggered":
-                print(f"Clipped! (confidence {event['confidence']:.2f})")
+                print(f'Clipped! "{event["phrase"]}" -> {event["hotkey"]} '
+                      f"(confidence {event['confidence']:.2f})")
             elif kind == "ignored":
-                print(f"Heard it but ignored (confidence {event['confidence']:.2f})")
+                print(f'Heard "{event["phrase"]}" but ignored: {event["reason"]} '
+                      f"(confidence {event['confidence']:.2f})")
             elif kind == "error":
                 print(f"Error: {event['message']}")
             elif kind == "stopped":
diff --git a/listener.py b/listener.py
index d1c7e42..d099a0c 100644
--- a/listener.py
+++ b/listener.py
@@ -6,9 +6,9 @@ The loop lives here so a UI can run it on a worker thread, watch what happens
 as plain-data events on a queue.Queue, and stop it with a threading.Event.
 `run()` is the whole loop; nothing happens at import time.
 
-Uses Vosk (offline speech recognition). Anything that isn't the exact
-trigger phrase is matched to "[unk]" (unknown) and ignored, so Arabic
-speech won't fire it.
+Uses Vosk (offline speech recognition). The grammar holds every active command
+phrase plus "[unk]": anything else is matched to "[unk]" (unknown) and ignored,
+so Arabic speech won't fire a command.
 
 Setup (once):
   pip install vosk sounddevice keyboard
@@ -18,10 +18,15 @@ Setup (once):
 Run:
   python discord_clip_voice.py      (console wrapper, Ctrl+C to quit)
 
-vosk API used here (Model, KaldiRecognizer, SetWords, AcceptWaveform, Result)
-is the installed package: %APPDATA%\\Python\\Python312\\site-packages\\vosk\\__init__.py
+vosk API used here (Model, KaldiRecognizer, SetWords, AcceptWaveform, Result and
+Model.vosk_model_find_word) is the installed package:
+%APPDATA%\\Python\\Python312\\site-packages\\vosk\\__init__.py
+vosk_model_find_word (:62) returns the model's word id, or -1 when the model does
+not know the word -- Vosk then silently drops it from the grammar, so a phrase
+with such a word could never match; run() checks every word and warns instead.
 """
 
+import dataclasses
 import json
 import queue
 import threading
@@ -49,17 +54,37 @@ MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 by
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
 
 
+@dataclasses.dataclass(frozen=True)
+class Command:
+    """One trigger phrase and the hotkey it presses."""
+
+    phrase: str
+    hotkey: str
+    min_confidence: float
+    cooldown_sec: float
+
+
+def default_commands():
+    """Today's single command, read from this module's constants."""
+    return [Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=MIN_CONFIDENCE,
+                    cooldown_sec=COOLDOWN_SEC)]
+
+
 class Listener:
     """The recognition loop, with injectable key sender / audio source / events.
 
     events: queue.Queue of plain dicts:
-      {"type": "listening"}
-      {"type": "triggered", "phrase": str, "confidence": float}
-      {"type": "ignored", "phrase": str, "confidence": float,
+      {"type": "listening", "commands": [{"phrase": str, "hotkey": str}, ...]}
+      {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float}
+      {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
        "reason": "low-confidence" | "cooldown"}
+      {"type": "warning", "phrase": str, "message": str}   (phrase with a word
+       this model does not know: left out of the grammar)
       {"type": "error", "message": str}
       {"type": "stopped"}                (always the last event of a run)
 
+    commands: the voice commands (settings.Command is this class). None means
+    today's single default command.
     audio_source: iterable of bytes chunks (the tests), or None for the real
     microphone. send_key: called with the hotkey string.
     mic_device / model_path: the real microphone and the model directory
@@ -67,18 +92,14 @@ class Listener:
     """
 
     def __init__(self, events=None, stop_event=None, send_key=None,
-                 audio_source=None, model=None, phrase=PHRASE, hotkey=HOTKEY,
-                 min_confidence=MIN_CONFIDENCE, cooldown_sec=COOLDOWN_SEC,
+                 audio_source=None, model=None, commands=None,
                  mic_device=MIC_DEVICE, model_path=MODEL_PATH):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
         self.audio_source = audio_source
         self.model = model
-        self.phrase = phrase
-        self.hotkey = hotkey
-        self.min_confidence = min_confidence
-        self.cooldown_sec = cooldown_sec
+        self.commands = list(default_commands() if commands is None else commands)
         self.mic_device = mic_device
         self.model_path = model_path
 
@@ -88,13 +109,25 @@ class Listener:
         source_done = threading.Event()
         try:
             model = self.model if self.model is not None else Model(self.model_path)
-            # Only two possible results: the phrase, or "[unk]" for everything else.
-            rec = KaldiRecognizer(model, 16000, json.dumps([self.phrase, "[unk]"]))
+            active = self._known_commands(model)
+            if not active:
+                self.events.put({"type": "error",
+                                 "message": "no command left: every phrase has a word "
+                                            "this model does not know"})
+                return
+            # Only two possible results: one command phrase, or "[unk]" for
+            # everything else -- so other speech (Arabic included) never matches.
+            rec = KaldiRecognizer(model, 16000,
+                                  json.dumps([*(c.phrase for c in active), "[unk]"]))
             rec.SetWords(True)
-            last_fire = 0.0
+            by_phrase = {command.phrase: command for command in active}
+            last_fire = {command.phrase: 0.0 for command in active}
 
             with self._open_source(audio, source_done):
-                self.events.put({"type": "listening"})
+                self.events.put({"type": "listening",
+                                 "commands": [{"phrase": command.phrase,
+                                               "hotkey": command.hotkey}
+                                              for command in active]})
                 while True:
                     if self.stop_event.is_set():
                         break
@@ -108,28 +141,50 @@ class Listener:
                         continue
                     result = json.loads(rec.Result())
                     words = result.get("result", [])
-                    if result.get("text") != self.phrase or not words:
+                    # Exact text equality with one command phrase: a result holding
+                    # two phrases or extra words fires nothing (load-bearing).
+                    command = by_phrase.get(result.get("text"))
+                    if command is None or not words:
                         continue
                     conf = min(w["conf"] for w in words)
-                    if conf < self.min_confidence:
-                        self._ignore(conf, "low-confidence")
+                    if conf < command.min_confidence:
+                        self._ignore(command, conf, "low-confidence")
                         continue
                     now = time.time()
-                    if now - last_fire <= self.cooldown_sec:
-                        self._ignore(conf, "cooldown")
+                    if now - last_fire[command.phrase] <= command.cooldown_sec:
+                        self._ignore(command, conf, "cooldown")
                         continue
-                    self._send_key(self.hotkey)
-                    last_fire = now
-                    self.events.put({"type": "triggered", "phrase": result.get("text"),
-                                     "confidence": conf})
+                    self._send_key(command.hotkey)
+                    last_fire[command.phrase] = now
+                    self.events.put({"type": "triggered", "phrase": command.phrase,
+                                     "hotkey": command.hotkey, "confidence": conf})
         except Exception as exc:                      # noqa: BLE001 - reported as an event
             self.events.put({"type": "error", "message": str(exc)})
         finally:
             self.events.put({"type": "stopped"})
 
-    def _ignore(self, conf, reason):
-        self.events.put({"type": "ignored", "phrase": self.phrase,
-                         "confidence": conf, "reason": reason})
+    def _known_commands(self, model):
+        """The commands whose every word this model knows; one warning each other.
+
+        Vosk drops grammar words that are missing from its vocabulary without a
+        sound (SetLogLevel(-1) mutes its log), so such a phrase could never match.
+        """
+        active = []
+        for command in self.commands:
+            unknown = [word for word in command.phrase.split(" ")
+                       if model.vosk_model_find_word(word) < 0]
+            if unknown:
+                self.events.put({"type": "warning", "phrase": command.phrase,
+                                 "message": "ignoring this command, the model does not "
+                                            "know: " + ", ".join(unknown)})
+                continue
+            active.append(command)
+        return active
+
+    def _ignore(self, command, conf, reason):
+        self.events.put({"type": "ignored", "phrase": command.phrase,
+                         "hotkey": command.hotkey, "confidence": conf,
+                         "reason": reason})
 
     def _open_source(self, audio, source_done):
         if self.audio_source is None:
diff --git a/settings.py b/settings.py
index cc959da..85148a5 100644
--- a/settings.py
+++ b/settings.py
@@ -25,8 +25,11 @@ import re
 
 import keyboard
 
+# Command (one phrase -> one hotkey) and the default command live in
+# listener.py, which recognises them; they are re-exported here, where the
+# settings file is read and written.
 from listener import (COOLDOWN_SEC, HOTKEY, MIC_DEVICE, MIN_CONFIDENCE,
-                      MODEL_PATH, PHRASE)
+                      MODEL_PATH, PHRASE, Command, default_commands)
 
 DEFAULT_VERSION = 1
 SETTINGS_FOLDER = "VoiceCommands"
@@ -35,22 +38,6 @@ SETTINGS_FILE = "settings.json"
 PHRASE_RE = re.compile(r"[a-z']+(?: [a-z']+)*")
 
 
-@dataclasses.dataclass(frozen=True)
-class Command:
-    """One trigger phrase and the hotkey it presses."""
-
-    phrase: str
-    hotkey: str
-    min_confidence: float
-    cooldown_sec: float
-
-
-def default_commands():
-    """Today's command, read from listener.py's constants (not copied)."""
-    return [Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=MIN_CONFIDENCE,
-                    cooldown_sec=COOLDOWN_SEC)]
-
-
 @dataclasses.dataclass
 class Settings:
     """Everything a run needs. `commands` first: a default field may not follow
diff --git a/tests/conftest.py b/tests/conftest.py
index 06f7397..668eff7 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -1,9 +1,11 @@
-"""Test-wide guard rails: the suite must never press a real key or open the mic.
+"""Test-wide guard rails: the suite must never press a real key, open the mic or
+resolve the real settings file.
 
 Every test injects its own key sender and audio source (see tests/test_listener.py).
-The two real entry points are replaced here and the test FAILS if one is reached,
-so a test that forgets to inject can never fire Alt+C on the desktop (a real
-listener may be running on this PC) and never opens a microphone.
+The real entry points are replaced here and the test FAILS if one is reached, so a
+test that forgets to inject can never fire Alt+C on the desktop (a real listener
+may be running on this PC) and never opens a microphone. The settings guard lives
+here too, so it protects every test module, not just the one that defined it.
 """
 
 import keyboard
@@ -11,6 +13,7 @@ import pytest
 import sounddevice as sd
 from vosk import Model
 
+import settings
 from listener import MODEL_PATH
 
 
@@ -28,6 +31,17 @@ def no_real_io(monkeypatch):
     assert touched == [], f"real keyboard/microphone used: {touched}"
 
 
+@pytest.fixture(autouse=True)
+def no_real_appdata(monkeypatch):
+    """Any path-less settings call must fail loudly, never touch the real file."""
+
+    def forbidden(*args, **kwargs):
+        raise AssertionError(
+            "a test resolved the real APPDATA settings path; pass an explicit path")
+
+    monkeypatch.setattr(settings, "default_path", forbidden)
+
+
 @pytest.fixture(scope="session")
 def model():
     """The real Vosk model, loaded once (~0.5 s) for the whole session."""
diff --git a/tests/fixtures/make_fixtures.ps1 b/tests/fixtures/make_fixtures.ps1
index 5f505aa..cd67333 100644
--- a/tests/fixtures/make_fixtures.ps1
+++ b/tests/fixtures/make_fixtures.ps1
@@ -38,3 +38,7 @@ Speak-Fixture "phrase.wav" "discord clip that$BREAK"
 Speak-Fixture "other.wav" "the weather is nice today$BREAK"
 # (c) the phrase twice, separated by silence -- both inside the 3 s cooldown
 Speak-Fixture "phrase_twice.wav" "discord clip that$BREAK discord clip that$BREAK"
+# (d) a second command phrase of ordinary English words
+Speak-Fixture "phrase_b.wav" "play some music$BREAK"
+# (e) command A then command B, separated by silence -- inside A's 3 s cooldown
+Speak-Fixture "phrase_then_b.wav" "discord clip that$BREAK play some music$BREAK"
diff --git a/tests/fixtures/phrase_b.wav b/tests/fixtures/phrase_b.wav
new file mode 100644
index 0000000..1e55ebe
Binary files /dev/null and b/tests/fixtures/phrase_b.wav differ
diff --git a/tests/fixtures/phrase_then_b.wav b/tests/fixtures/phrase_then_b.wav
new file mode 100644
index 0000000..306a2f4
Binary files /dev/null and b/tests/fixtures/phrase_then_b.wav differ
diff --git a/tests/test_listener.py b/tests/test_listener.py
index 3b4189b..30ff689 100644
--- a/tests/test_listener.py
+++ b/tests/test_listener.py
@@ -16,7 +16,7 @@ import time
 import wave
 from pathlib import Path
 
-from listener import Listener
+from listener import COOLDOWN_SEC, HOTKEY, PHRASE, Command, Listener
 
 FIXTURES = Path(__file__).parent / "fixtures"
 BLOCK = 16000  # bytes per chunk: what the mic callback delivers (8000 frames, int16 mono)
@@ -105,7 +105,9 @@ def test_low_confidence_ignored(model):
     The model gives the TTS phrase confidence 1.0, so the raised threshold must be
     above 1.0 -- a value like 0.95 would pass and prove nothing.
     """
-    sender, events = run_listener(wav_chunks("phrase.wav"), model, min_confidence=1.01)
+    sender, events = run_listener(
+        wav_chunks("phrase.wav"), model,
+        commands=[Command(PHRASE, HOTKEY, 1.01, COOLDOWN_SEC)])
 
     assert [event for event in events if event["type"] == "triggered"] == []
     ignored = [event for event in events if event["type"] == "ignored"]
diff --git a/tests/test_multi_command.py b/tests/test_multi_command.py
new file mode 100644
index 0000000..f4be4c6
--- /dev/null
+++ b/tests/test_multi_command.py
@@ -0,0 +1,214 @@
+"""Multi-command tests: every phrase presses its own hotkey, with its own
+confidence and cooldown, and phrases the model cannot decode are reported.
+
+Real Vosk model, Windows-TTS WAV fixtures from tests/fixtures/make_fixtures.ps1.
+tests/conftest.py forbids the real keyboard, microphone and APPDATA path, so the
+injected sender records the hotkeys and the injected source feeds the audio.
+
+Measured on the real `vosk-model-small-en-us-0.15` with the grammar
+["discord clip that", "the weather is nice today", "[unk]"]: phrase.wav decodes
+"discord clip that" (min conf 1.0), other.wav decodes "the weather is nice today"
+(1.0) -- under the single-phrase grammar other.wav decodes "that [unk]", so the
+two-command regression test cannot fire the second command before the fix.
+"""
+
+import itertools
+import queue
+import wave
+from pathlib import Path
+
+import discord_clip_voice
+import settings
+from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Listener
+
+# settings.Command pre-dates this item (listener.py re-exports the same class), so
+# this module still imports on a tree without the multi-command listener.
+Command = settings.Command
+
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000  # bytes per chunk: what the mic callback delivers
+
+
+def wav_chunks(name):
+    """Yield one fixture's WAV body in the mic's chunk size."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
+
+
+def chained(*names):
+    """One audio stream: the fixtures played back to back."""
+    return itertools.chain.from_iterable(wav_chunks(name) for name in names)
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
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+def commands(a_hotkey=HOTKEY, b_hotkey="ctrl+f1", b_min_confidence=MIN_CONFIDENCE):
+    """Command A (today's trigger) and command B: two phrases, two hotkeys."""
+    return [Command(PHRASE, a_hotkey, MIN_CONFIDENCE, COOLDOWN_SEC),
+            Command("the weather is nice today", b_hotkey, b_min_confidence, COOLDOWN_SEC)]
+
+
+def run_commands(chunks, model, command_list):
+    """Drive the real listener through the console wrapper's build_listener."""
+    config = settings.Settings(commands=command_list)
+    events = queue.Queue()
+    sender = Sender()
+    listen = discord_clip_voice.build_listener(
+        config, events=events, send_key=sender, audio_source=chunks, model=model)
+    listen.run()
+    return sender, drain(events)
+
+
+def of_type(events, kind):
+    return [event for event in events if event["type"] == kind]
+
+
+def test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey(model):
+    """REGRESSION: ITEM03_REG - saying A then B presses each command's own hotkey."""
+    sender, events = run_commands(chained("phrase.wav", "other.wav"), model, commands())
+
+    triggered = of_type(events, "triggered")
+    # event.get: a missing key must fail the assertion, not raise KeyError.
+    assert [(event["phrase"], event.get("hotkey")) for event in triggered] == [
+        ("discord clip that", "alt+c"),
+        ("the weather is nice today", "ctrl+f1"),
+    ]
+    assert [event["confidence"] for event in triggered] == [1.0, 1.0]
+    assert sender.calls == ["alt+c", "ctrl+f1"]
+    listening = of_type(events, "listening")
+    assert listening[0].get("commands") == [
+        {"phrase": "discord clip that", "hotkey": "alt+c"},
+        {"phrase": "the weather is nice today", "hotkey": "ctrl+f1"},
+    ]
+
+
+def test_command_b_alone_presses_only_its_hotkey(model):
+    """B on its own: B's hotkey, never A's."""
+    sender, events = run_commands(
+        wav_chunks("phrase_b.wav"), model,
+        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])
+
+    triggered = of_type(events, "triggered")
+    assert [(event["phrase"], event["hotkey"]) for event in triggered] == [
+        ("play some music", "ctrl+f1")]
+    assert sender.calls == ["ctrl+f1"]
+
+
+def test_command_b_right_after_a_inside_as_cooldown_both_fire(model):
+    """Per-command cooldown: B fires 2.7 s after A, inside A's 3 s window."""
+    sender, events = run_commands(
+        wav_chunks("phrase_then_b.wav"), model,
+        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])
+
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [
+        "discord clip that", "play some music"]
+    assert of_type(events, "ignored") == []
+    assert sender.calls == ["alt+c", "ctrl+f1"]
+
+
+def test_same_phrase_twice_inside_its_cooldown_ignored(model):
+    """A twice: one fire, the second one ignored for cooldown, carrying its hotkey."""
+    sender, events = run_commands(wav_chunks("phrase_twice.wav"), model, commands())
+
+    assert len(of_type(events, "triggered")) == 1
+    ignored = of_type(events, "ignored")
+    assert len(ignored) == 1
+    assert ignored[0]["reason"] == "cooldown"
+    assert ignored[0]["phrase"] == "discord clip that"
+    assert ignored[0]["hotkey"] == "alt+c"
+    assert sender.calls == ["alt+c"]
+
+
+def test_command_b_above_its_own_confidence_ignored_a_still_fires(model):
+    """B's threshold above the measured 1.0: B ignored, A still fires.
+
+    The model gives the TTS phrase confidence 1.0, so B's threshold must be above
+    1.0 (a value like 0.95 would pass and prove nothing).
+    """
+    sender, events = run_commands(chained("phrase.wav", "other.wav"), model,
+                                  commands(b_min_confidence=1.01))
+
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [
+        "discord clip that"]
+    ignored = of_type(events, "ignored")
+    assert len(ignored) == 1
+    assert ignored[0]["reason"] == "low-confidence"
+    assert ignored[0]["phrase"] == "the weather is nice today"
+    assert ignored[0]["hotkey"] == "ctrl+f1"
+    assert ignored[0]["confidence"] == 1.0
+    assert sender.calls == ["alt+c"]
+
+
+def test_unknown_word_warns_and_other_commands_still_fire(model):
+    """A phrase with a word this model does not know: warning, left out, A still fires."""
+    bogus = Command("zorbnic play music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)
+    sender, events = run_commands(wav_chunks("phrase.wav"), model,
+                                  [commands()[0], bogus])
+
+    warnings = of_type(events, "warning")
+    assert len(warnings) == 1
+    assert warnings[0]["phrase"] == "zorbnic play music"
+    assert "zorbnic" in warnings[0]["message"]
+    listening = of_type(events, "listening")
+    assert listening[0]["commands"] == [{"phrase": "discord clip that",
+                                         "hotkey": "alt+c"}]
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [
+        "discord clip that"]
+    assert sender.calls == ["alt+c"]
+
+
+def test_every_command_unknown_warns_then_errors_and_stops(model):
+    """No usable command: one warning each, then error, then stopped -- no listening."""
+    config = settings.Settings(commands=[
+        Command("zorbnic clip that", "alt+c", MIN_CONFIDENCE, COOLDOWN_SEC),
+        Command("lorem ipsum dolor", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])
+    events = queue.Queue()
+    sender = Sender()
+    listen = discord_clip_voice.build_listener(
+        config, events=events, send_key=sender, audio_source=iter([]), model=model)
+
+    listen.run()
+
+    seen = drain(events)
+    assert [event["type"] for event in seen] == ["warning", "warning", "error", "stopped"]
+    assert [event["phrase"] for event in seen if event["type"] == "warning"] == [
+        "zorbnic clip that", "lorem ipsum dolor"]
+    assert sender.calls == []
+
+
+def test_unrelated_sentence_ignored_with_two_commands(model):
+    """The [unk] trick with two phrases: "the weather ..." is not a command here."""
+    sender, events = run_commands(
+        wav_chunks("other.wav"), model,
+        [commands()[0], Command("play some music", "ctrl+f1", MIN_CONFIDENCE, COOLDOWN_SEC)])
+
+    assert of_type(events, "triggered") == []
+    assert of_type(events, "ignored") == []
+    assert sender.calls == []
+
+
+def test_default_listener_command_matches_the_settings_default():
+    """No commands given: today's single command, identical to the settings default."""
+    listen = Listener(send_key=Sender(), audio_source=iter([]))
+
+    assert listen.commands == settings.default_commands()
+    assert listen.commands == [Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]
diff --git a/tests/test_settings.py b/tests/test_settings.py
index 773456a..251dcc9 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -2,9 +2,9 @@
 
 Everything runs on real files under tmp_path and the real
 keyboard.parse_hotkey. tests/conftest.py already forbids the real keyboard and
-mic; the autouse fixture below adds the settings-side guard: any code that
-resolves %APPDATA%\\VoiceCommands instead of using the path it was given FAILS,
-so no test can read or write the real file.
+mic and the real APPDATA settings path: any code that resolves
+%APPDATA%\\VoiceCommands instead of using the path it was given FAILS, so no test
+can read or write the real file.
 """
 
 import json
@@ -18,17 +18,6 @@ import listener
 import settings
 
 
-@pytest.fixture(autouse=True)
-def no_real_appdata(monkeypatch):
-    """Any path-less settings call must fail loudly, never touch the real file."""
-
-    def forbidden(*args, **kwargs):
-        raise AssertionError(
-            "a test resolved the real APPDATA settings path; pass an explicit path")
-
-    monkeypatch.setattr(settings, "default_path", forbidden)
-
-
 def command_dict(**overrides):
     command = {"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}
@@ -279,20 +268,20 @@ def test_wrapper_main_without_a_path_is_guarded():
         discord_clip_voice.main()
 
 
-def test_build_listener_maps_commands_first_entry(tmp_path):
-    """The wrapper builds the real Listener from commands[0]; no model, no mic."""
+def test_build_listener_passes_every_command(tmp_path):
+    """The wrapper hands ALL commands to the real Listener; no model, no mic."""
     config = settings.Settings(
         commands=[settings.Command(phrase="clip that now", hotkey="ctrl+shift+k",
-                                   min_confidence=0.8, cooldown_sec=1.5)],
+                                   min_confidence=0.8, cooldown_sec=1.5),
+                  settings.Command(phrase="play some music", hotkey="ctrl+f1",
+                                   min_confidence=0.9, cooldown_sec=3)],
         mic_device=2, model_path="another-model")
 
     built = discord_clip_voice.build_listener(config)
 
     assert isinstance(built, listener.Listener)
-    assert built.phrase == "clip that now"
-    assert built.hotkey == "ctrl+shift+k"
-    assert built.min_confidence == 0.8
-    assert built.cooldown_sec == 1.5
+    assert built.commands == config.commands
+    assert [command.hotkey for command in built.commands] == ["ctrl+shift+k", "ctrl+f1"]
     assert built.mic_device == 2
     assert built.model_path == "another-model"
```

## Gate 1 decision (Architect)

APPROVE — the plan matches the item scope; the "listening" event gets an additive "commands" key.

Notes:
- Answer to the investigator's question: yes. Put the post-filter list in the "listening" event as `"commands": [{"phrase","hotkey"}, …]`. Do not print the configured list before the vocabulary check.
- Keep the exact-text match, the 0.90 default and the stop/timeout behaviour. Keep the `settings.json` validation rules (1.01 stays invalid).
- In the result, list every changed test line with its old and new text. No assertion may be weakened.
- Order of events when no command is left: warning(s), then error, then stopped. Assert that full order in the "all unknown" test, without "listening".
- Measure the new fixtures (`phrase_b.wav`, `phrase_then_b.wav`) after you generate them. Write the decoded text and confidence in the result.
- Put the proposed CLAUDE.md wording and the two lessons under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder on this plan now.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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