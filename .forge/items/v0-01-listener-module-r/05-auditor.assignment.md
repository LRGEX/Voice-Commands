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

ITEM: v0-01-listener-module-r (re-run of v0-01-listener-module) — v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py (queue events, injectable key sender) + equivalence test on real Vosk
Architect: no PRE-FIX — escalation class "builder diff touches forbidden path: CLAUDE.md" does not prove the code wrong; add PRE-FIX: escalated/v0-01-listener-module by hand if the record code is the true pre-fix
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: ledger Roadmap v0.1 + Decisions 2026-12-04 "Architecture" (user "approved") + Design intake I5 (user "Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The whole app is one script, `discord_clip_voice.py`: `main()` opens the mic, runs the Vosk loop and calls
`keyboard.press_and_release` directly. The UI (tray + window, later items) needs the loop as a module that runs in a
worker thread, reports what happens as events, and can be stopped. There are no tests at all yet.

SCOPE (this item only):
1. New `listener.py` holding the recognition loop MOVED AS-IS: same model path, same grammar
   `json.dumps([PHRASE, "[unk]"])`, `SetWords(True)`, 16000 Hz, int16 mono, blocksize 8000, same confidence rule
   (min of the per-word `conf` >= MIN_CONFIDENCE), same cooldown rule (`now - last_fire > COOLDOWN_SEC`). The
   recognition behaviour must not change by one decision. Settings stay the current constants (settings.json is v0.2).
2. Seams the UI needs, nothing more:
   - the key sender is injected (default = `keyboard.press_and_release`); tests NEVER send real keystrokes;
   - the audio source is injectable (default = the `sounddevice.RawInputStream` mic as today; tests feed WAV bytes);
   - events go to a `queue.Queue` as plain data: listening, triggered (phrase, confidence), ignored (phrase,
     confidence, reason: low-confidence | cooldown), stopped, error (message);
   - a stop mechanism (e.g. `threading.Event`) so a thread can end the loop cleanly; `run()` can be called on a
     `threading.Thread`.
3. `discord_clip_voice.py` keeps working from `Start.bat` exactly as today (console prints unchanged in meaning,
   Ctrl+C quits): it becomes a thin wrapper over `listener.py`. Do not touch `Start.bat` or the startup `.bat` files.
4. pytest scaffold: `tests/` folder, `requirements-dev.txt` (pytest), and `pytest.ini` or `pyproject.toml` only if
   needed. TEST-CMD runs from the repo root with `py -3` (Python 3.12, vosk/sounddevice/keyboard already installed).
5. Equivalence tests on the REAL Vosk model in `vosk-model-small-en-us-0.15/` (no fake recognizer):
   - fixture WAVs (16 kHz, mono, int16) generated ONCE with Windows TTS (System.Speech, voice "Microsoft Zira
     Desktop") and committed under `tests/fixtures/`, plus the small generator script used to make them:
     (a) "discord clip that" → exactly one triggered event, the injected sender called once with "alt+c";
     (b) an unrelated English sentence → no trigger;
     (c) the phrase twice inside the cooldown → one trigger + one ignored(cooldown);
     (d) MIN_CONFIDENCE raised above the measured confidence → ignored(low-confidence), sender not called.
   - measure and write in the result the confidence Vosk gives the TTS phrase; if TTS cannot reach 0.90, say so
     with the number — do NOT lower MIN_CONFIDENCE in product code (test (a) may set the threshold for the test run).
   - a stop test: the loop ends within 2 s after the stop event, and emits `stopped`.

OUT OF SCOPE: settings.json, multiple phrases, tray, window, pythonw, any change to the grammar, threshold or
cooldown values, any change to `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS (runner-enforced; the first run escalated on this): the builder must NOT edit `CLAUDE.md` or anything
under `.forge/`. Gate 1 note 8's third bullet ("update the 2 lines in the CLAUDE.md Files section") of the first run is
VOID. Put the proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT"; the Architect applies it after accept.
`.gitignore` (add `.pytest_cache/`) and `requirements-dev.txt` stay allowed.

RULES (ledger Standing rules, anti-hallucination):
- Tests import the REAL vosk; no catch-all mocks. A fake audio source is a plain bytes iterator.
- Cite the docs (URL or installed package path) for each NEW external API call (e.g. System.Speech for the
  fixture generator, any vosk method not already used in `discord_clip_voice.py`).
- Never run the real mic listener or send real keys during tests; a running user listener may be active on this PC.

RE-RUN (created by `run.ts rerun`): re-run of v0-01-listener-module, escalated — builder diff touches forbidden path: CLAUDE.md
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v0-01-listener-module/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

## Builder diff (3e78a61fbe274e305e962ef4fbe363a1b502faec..ca3e0b30ac23964dd95415581e3b218f02547032)

```
diff --git a/.gitignore b/.gitignore
index bc3a4a6..8770061 100644
--- a/.gitignore
+++ b/.gitignore
@@ -3,3 +3,4 @@
 # Vosk model (Start.bat downloads it)
 vosk-model-small-en-us-0.15/
 __pycache__/
+.pytest_cache/
diff --git a/discord_clip_voice.py b/discord_clip_voice.py
index 16efbe1..b3039f0 100644
--- a/discord_clip_voice.py
+++ b/discord_clip_voice.py
@@ -2,9 +2,9 @@
 Voice trigger for Discord clips.
 Say the trigger phrase -> presses Alt+C.
 
-Uses Vosk (offline speech recognition). Anything that isn't the exact
-trigger phrase is matched to "[unk]" (unknown) and ignored, so Arabic
-speech won't fire it.
+Console wrapper around listener.Listener: the recognition loop runs on a worker
+thread and this file only prints the events and turns Ctrl+C into a clean stop.
+The loop, the settings and the seams live in listener.py.
 
 Setup (once):
   pip install vosk sounddevice keyboard
@@ -15,56 +15,36 @@ Run:
   python discord_clip_voice.py
 """
 
-import json
 import queue
-import time
+import threading
 
-import keyboard
-import sounddevice as sd
-from vosk import Model, KaldiRecognizer, SetLogLevel
-
-# ---- Settings ----
-PHRASE = "discord clip that"          # trigger phrase (lowercase English words)
-HOTKEY = "alt+c"                       # Discord clip shortcut
-MIN_CONFIDENCE = 0.90                  # raise if it still false-triggers, lower if it misses you
-COOLDOWN_SEC = 3                       # ignore repeats within this many seconds
-MODEL_PATH = "vosk-model-small-en-us-0.15"
-MIC_DEVICE = None                      # None = Windows default mic; or set an index from sd.query_devices()
-# ------------------
-
-SetLogLevel(-1)
-audio = queue.Queue()
-
-
-def on_audio(indata, frames, time_info, status):
-    audio.put(bytes(indata))
+from listener import PHRASE, Listener
 
 
 def main():
-    model = Model(MODEL_PATH)
-    # Only two possible results: the phrase, or "[unk]" for everything else.
-    rec = KaldiRecognizer(model, 16000, json.dumps([PHRASE, "[unk]"]))
-    rec.SetWords(True)
-    last_fire = 0.0
-
-    with sd.RawInputStream(samplerate=16000, blocksize=8000, dtype="int16",
-                           channels=1, device=MIC_DEVICE, callback=on_audio):
-        print(f'Listening for "{PHRASE}"... (Ctrl+C to quit)')
+    listener = Listener()
+    worker = threading.Thread(target=listener.run, daemon=True)
+    worker.start()
+    try:
         while True:
-            if not rec.AcceptWaveform(audio.get()):
-                continue
-            result = json.loads(rec.Result())
-            words = result.get("result", [])
-            if result.get("text") != PHRASE or not words:
+            try:
+                event = listener.events.get(timeout=0.25)
+            except queue.Empty:
                 continue
-            conf = min(w["conf"] for w in words)
-            now = time.time()
-            if conf >= MIN_CONFIDENCE and now - last_fire > COOLDOWN_SEC:
-                keyboard.press_and_release(HOTKEY)
-                last_fire = now
-                print(f"Clipped! (confidence {conf:.2f})")
-            else:
-                print(f"Heard it but ignored (confidence {conf:.2f})")
+            kind = event["type"]
+            if kind == "listening":
+                print(f'Listening for "{PHRASE}"... (Ctrl+C to quit)')
+            elif kind == "triggered":
+                print(f"Clipped! (confidence {event['confidence']:.2f})")
+            elif kind == "ignored":
+                print(f"Heard it but ignored (confidence {event['confidence']:.2f})")
+            elif kind == "error":
+                print(f"Error: {event['message']}")
+            elif kind == "stopped":
+                break
+    finally:
+        listener.stop_event.set()
+        worker.join(timeout=2)
 
 
 if __name__ == "__main__":
diff --git a/listener.py b/listener.py
new file mode 100644
index 0000000..f523d46
--- /dev/null
+++ b/listener.py
@@ -0,0 +1,163 @@
+"""
+Recognition loop for the Discord clip voice trigger.
+Say the trigger phrase -> sends the clip hotkey (Alt+C by default).
+
+The loop lives here so a UI can run it on a worker thread, watch what happens
+as plain-data events on a queue.Queue, and stop it with a threading.Event.
+`run()` is the whole loop; nothing happens at import time.
+
+Uses Vosk (offline speech recognition). Anything that isn't the exact
+trigger phrase is matched to "[unk]" (unknown) and ignored, so Arabic
+speech won't fire it.
+
+Setup (once):
+  pip install vosk sounddevice keyboard
+  Download https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip
+  and unzip it next to this file.
+
+Run:
+  python discord_clip_voice.py      (console wrapper, Ctrl+C to quit)
+
+vosk API used here (Model, KaldiRecognizer, SetWords, AcceptWaveform, Result)
+is the installed package: %APPDATA%\\Python\\Python312\\site-packages\\vosk\\__init__.py
+"""
+
+import json
+import queue
+import threading
+import time
+
+import keyboard
+import sounddevice as sd
+from vosk import Model, KaldiRecognizer, SetLogLevel
+
+# ---- Settings ----
+PHRASE = "discord clip that"          # trigger phrase (lowercase English words)
+HOTKEY = "alt+c"                       # Discord clip shortcut
+MIN_CONFIDENCE = 0.90                  # raise if it still false-triggers, lower if it misses you
+COOLDOWN_SEC = 3                       # ignore repeats within this many seconds
+MODEL_PATH = "vosk-model-small-en-us-0.15"
+MIC_DEVICE = None                      # None = Windows default mic; or set an index from sd.query_devices()
+# ------------------
+
+SetLogLevel(-1)
+
+# How long a read waits before re-checking the stop event. A timeout never loses
+# a chunk of audio: nothing arrived, so there is nothing to skip.
+READ_TIMEOUT = 0.25
+MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
+END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
+
+
+class Listener:
+    """The recognition loop, with injectable key sender / audio source / events.
+
+    events: queue.Queue of plain dicts:
+      {"type": "listening"}
+      {"type": "triggered", "phrase": str, "confidence": float}
+      {"type": "ignored", "phrase": str, "confidence": float,
+       "reason": "low-confidence" | "cooldown"}
+      {"type": "error", "message": str}
+      {"type": "stopped"}                (always the last event of a run)
+
+    audio_source: iterable of bytes chunks (the tests), or None for the real
+    microphone. send_key: called with the hotkey string.
+    """
+
+    def __init__(self, events=None, stop_event=None, send_key=None,
+                 audio_source=None, model=None, phrase=PHRASE, hotkey=HOTKEY,
+                 min_confidence=MIN_CONFIDENCE, cooldown_sec=COOLDOWN_SEC):
+        self.events = events if events is not None else queue.Queue()
+        self.stop_event = stop_event if stop_event is not None else threading.Event()
+        self._send_key = send_key if send_key is not None else keyboard.press_and_release
+        self.audio_source = audio_source
+        self.model = model
+        self.phrase = phrase
+        self.hotkey = hotkey
+        self.min_confidence = min_confidence
+        self.cooldown_sec = cooldown_sec
+
+    def run(self):
+        """Run the loop until the stop event is set, the source ends, or an error."""
+        audio = queue.Queue()
+        source_done = threading.Event()
+        try:
+            model = self.model if self.model is not None else Model(MODEL_PATH)
+            # Only two possible results: the phrase, or "[unk]" for everything else.
+            rec = KaldiRecognizer(model, 16000, json.dumps([self.phrase, "[unk]"]))
+            rec.SetWords(True)
+            last_fire = 0.0
+
+            with self._open_source(audio, source_done):
+                self.events.put({"type": "listening"})
+                while True:
+                    if self.stop_event.is_set():
+                        break
+                    try:
+                        chunk = audio.get(timeout=READ_TIMEOUT)
+                    except queue.Empty:
+                        continue
+                    if chunk is END_OF_AUDIO:
+                        break
+                    if not rec.AcceptWaveform(chunk):
+                        continue
+                    result = json.loads(rec.Result())
+                    words = result.get("result", [])
+                    if result.get("text") != self.phrase or not words:
+                        continue
+                    conf = min(w["conf"] for w in words)
+                    if conf < self.min_confidence:
+                        self._ignore(conf, "low-confidence")
+                        continue
+                    now = time.time()
+                    if now - last_fire <= self.cooldown_sec:
+                        self._ignore(conf, "cooldown")
+                        continue
+                    self._send_key(self.hotkey)
+                    last_fire = now
+                    self.events.put({"type": "triggered", "phrase": result.get("text"),
+                                     "confidence": conf})
+        except Exception as exc:                      # noqa: BLE001 - reported as an event
+            self.events.put({"type": "error", "message": str(exc)})
+        finally:
+            self.events.put({"type": "stopped"})
+
+    def _ignore(self, conf, reason):
+        self.events.put({"type": "ignored", "phrase": self.phrase,
+                         "confidence": conf, "reason": reason})
+
+    def _open_source(self, audio, source_done):
+        if self.audio_source is None:
+            return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCKSIZE,
+                                     dtype="int16", channels=1, device=MIC_DEVICE,
+                                     callback=lambda indata, frames, time_info, status:
+                                     audio.put(bytes(indata)))
+        return _IterableSource(self.audio_source, audio, source_done)
+
+
+class _IterableSource:
+    """Feed the chunks of a plain bytes iterable into the audio queue."""
+
+    def __init__(self, chunks, audio, source_done):
+        self.chunks = chunks
+        self.audio = audio
+        self.source_done = source_done
+        self.thread = None
+
+    def __enter__(self):
+        self.thread = threading.Thread(target=self._feed, daemon=True)
+        self.thread.start()
+        return self
+
+    def __exit__(self, exc_type, exc, tb):
+        self.source_done.set()
+        return False
+
+    def _feed(self):
+        try:
+            for chunk in self.chunks:
+                if self.source_done.is_set():
+                    return
+                self.audio.put(chunk)
+        finally:
+            self.audio.put(END_OF_AUDIO)
diff --git a/requirements-dev.txt b/requirements-dev.txt
new file mode 100644
index 0000000..e079f8a
--- /dev/null
+++ b/requirements-dev.txt
@@ -0,0 +1 @@
+pytest
diff --git a/tests/conftest.py b/tests/conftest.py
new file mode 100644
index 0000000..06f7397
--- /dev/null
+++ b/tests/conftest.py
@@ -0,0 +1,34 @@
+"""Test-wide guard rails: the suite must never press a real key or open the mic.
+
+Every test injects its own key sender and audio source (see tests/test_listener.py).
+The two real entry points are replaced here and the test FAILS if one is reached,
+so a test that forgets to inject can never fire Alt+C on the desktop (a real
+listener may be running on this PC) and never opens a microphone.
+"""
+
+import keyboard
+import pytest
+import sounddevice as sd
+from vosk import Model
+
+from listener import MODEL_PATH
+
+
+@pytest.fixture(autouse=True)
+def no_real_io(monkeypatch):
+    touched = []
+
+    def forbidden(*args, **kwargs):
+        touched.append((args, kwargs))
+        raise AssertionError("tests must inject a key sender and an audio source")
+
+    monkeypatch.setattr(keyboard, "press_and_release", forbidden)
+    monkeypatch.setattr(sd, "RawInputStream", forbidden)
+    yield
+    assert touched == [], f"real keyboard/microphone used: {touched}"
+
+
+@pytest.fixture(scope="session")
+def model():
+    """The real Vosk model, loaded once (~0.5 s) for the whole session."""
+    return Model(MODEL_PATH)
diff --git a/tests/fixtures/make_fixtures.ps1 b/tests/fixtures/make_fixtures.ps1
new file mode 100644
index 0000000..5f505aa
--- /dev/null
+++ b/tests/fixtures/make_fixtures.ps1
@@ -0,0 +1,40 @@
+# Generates the WAV fixtures used by tests/test_listener.py with Windows TTS
+# (offline, System.Speech, voice "Microsoft Zira Desktop"). Run once:
+#
+#   powershell -NoProfile -ExecutionPolicy Bypass -File tests\fixtures\make_fixtures.ps1
+#
+# Output is 16000 Hz / mono / int16 -- exactly what the listener's mic stream
+# delivers (sounddevice.RawInputStream(samplerate=16000, dtype="int16", channels=1)).
+# Each file ends with trailing silence so Vosk sees the end of speech and emits a
+# Result(); the listener deliberately does not use FinalResult().
+#
+# API docs: System.Speech.Synthesis.SpeechSynthesizer.SetOutputToWaveFile
+#   https://learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer.setoutputtowavefile
+#   https://learn.microsoft.com/en-us/dotnet/api/system.speech.audioformat.speechaudioformatinfo
+Add-Type -AssemblyName System.Speech
+
+$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(
+    16000,
+    [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,
+    [System.Speech.AudioFormat.AudioChannel]::Mono)
+
+$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
+$synth.SelectVoice("Microsoft Zira Desktop")
+
+function Speak-Fixture([string]$Name, [string]$Inner) {
+    $path = Join-Path $PSScriptRoot $Name
+    $ssml = "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'>$Inner</speak>"
+    $synth.SetOutputToWaveFile($path, $format)
+    $synth.SpeakSsml($ssml)
+    $synth.SetOutputToNull()
+    Write-Host "wrote $path"
+}
+
+$BREAK = "<break time='1500ms'/>"
+
+# (a) the trigger phrase
+Speak-Fixture "phrase.wav" "discord clip that$BREAK"
+# (b) unrelated English speech
+Speak-Fixture "other.wav" "the weather is nice today$BREAK"
+# (c) the phrase twice, separated by silence -- both inside the 3 s cooldown
+Speak-Fixture "phrase_twice.wav" "discord clip that$BREAK discord clip that$BREAK"
diff --git a/tests/fixtures/other.wav b/tests/fixtures/other.wav
new file mode 100644
index 0000000..cdc980d
Binary files /dev/null and b/tests/fixtures/other.wav differ
diff --git a/tests/fixtures/phrase.wav b/tests/fixtures/phrase.wav
new file mode 100644
index 0000000..dae44c9
Binary files /dev/null and b/tests/fixtures/phrase.wav differ
diff --git a/tests/fixtures/phrase_twice.wav b/tests/fixtures/phrase_twice.wav
new file mode 100644
index 0000000..528c861
Binary files /dev/null and b/tests/fixtures/phrase_twice.wav differ
diff --git a/tests/test_listener.py b/tests/test_listener.py
new file mode 100644
index 0000000..3b4189b
--- /dev/null
+++ b/tests/test_listener.py
@@ -0,0 +1,156 @@
+"""Equivalence tests for listener.py against the REAL Vosk model.
+
+The recognition loop was moved out of discord_clip_voice.py without changing a
+single decision; these tests pin that behaviour using WAV fixtures made by
+tests/fixtures/make_fixtures.ps1 (Windows TTS, 16 kHz mono int16).
+
+No test touches the microphone or presses a key: every Listener gets an injected
+audio source (a plain bytes iterator) and key sender, and tests/conftest.py turns
+the real ones into a hard failure.
+"""
+
+import importlib
+import queue
+import threading
+import time
+import wave
+from pathlib import Path
+
+from listener import Listener
+
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000  # bytes per chunk: what the mic callback delivers (8000 frames, int16 mono)
+
+
+def wav_chunks(name):
+    """Yield the WAV body in the same chunk size the real mic stream delivers."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        assert handle.getnchannels() == 1
+        assert handle.getframerate() == 16000
+        assert handle.getsampwidth() == 2
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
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
+def run_listener(chunks, model, **kwargs):
+    events = queue.Queue()
+    sender = Sender()
+    listener = Listener(events=events, send_key=sender, audio_source=chunks,
+                        model=model, **kwargs)
+    listener.run()
+    return sender, drain(events)
+
+
+def kinds(events):
+    return [event["type"] for event in events]
+
+
+def test_ITEM01_REG_trigger_on_tts_phrase(model):
+    """REGRESSION: ITEM01_REG - the TTS phrase fires exactly one clip via the injected sender."""
+    sender, events = run_listener(wav_chunks("phrase.wav"), model)
+
+    assert kinds(events)[0] == "listening"
+    assert kinds(events)[-1] == "stopped"
+    triggered = [event for event in events if event["type"] == "triggered"]
+    assert len(triggered) == 1
+    assert triggered[0]["phrase"] == "discord clip that"
+    assert triggered[0]["confidence"] >= 0.90
+    assert sender.calls == ["alt+c"]
+
+
+def test_unrelated_sentence_no_trigger(model):
+    """Unrelated English speech is matched to "[unk]" and never fires."""
+    sender, events = run_listener(wav_chunks("other.wav"), model)
+
+    assert [event for event in events if event["type"] in ("triggered", "ignored")] == []
+    assert sender.calls == []
+
+
+def test_second_phrase_within_cooldown_ignored(model):
+    """Two phrases back to back: one clip, the second one ignored for cooldown."""
+    sender, events = run_listener(wav_chunks("phrase_twice.wav"), model)
+
+    triggered = [event for event in events if event["type"] == "triggered"]
+    ignored = [event for event in events if event["type"] == "ignored"]
+    assert len(triggered) == 1
+    assert len(ignored) == 1
+    assert ignored[0]["reason"] == "cooldown"
+    assert ignored[0]["phrase"] == "discord clip that"
+    assert sender.calls == ["alt+c"]
+
+
+def test_low_confidence_ignored(model):
+    """A threshold above the measured confidence ignores the phrase, no key press.
+
+    The model gives the TTS phrase confidence 1.0, so the raised threshold must be
+    above 1.0 -- a value like 0.95 would pass and prove nothing.
+    """
+    sender, events = run_listener(wav_chunks("phrase.wav"), model, min_confidence=1.01)
+
+    assert [event for event in events if event["type"] == "triggered"] == []
+    ignored = [event for event in events if event["type"] == "ignored"]
+    assert len(ignored) == 1
+    assert ignored[0]["reason"] == "low-confidence"
+    assert ignored[0]["confidence"] == 1.0
+    assert sender.calls == []
+
+
+def test_stop_ends_loop_and_emits_stopped(model):
+    """A source that never delivers a chunk: only the timed read plus the stop event can end it."""
+    release = threading.Event()
+
+    def silent_source():
+        release.wait(10)
+        return
+        yield b""  # pragma: no cover - never reached, keeps this a generator
+
+    events = queue.Queue()
+    stop = threading.Event()
+    listener = Listener(events=events, stop_event=stop, send_key=Sender(),
+                        audio_source=silent_source(), model=model)
+    worker = threading.Thread(target=listener.run)
+    worker.start()
+    time.sleep(0.3)  # let it get into the read
+    stopped_at = time.time()
+    stop.set()
+    worker.join(timeout=2)
+    still_running = worker.is_alive()
+    elapsed = time.time() - stopped_at
+    release.set()
+
+    assert still_running is False
+    assert elapsed < 2
+    seen = kinds(drain(events))
+    assert seen[0] == "listening"
+    assert seen[-1] == "stopped"
+    assert seen.count("stopped") == 1
+
+
+def test_wrapper_module_import_starts_nothing():
+    """The console entry point stays importable: no thread, no mic, no key handler."""
+    before = threading.active_count()
+
+    module = importlib.import_module("discord_clip_voice")
+
+    assert callable(module.main)
+    assert threading.active_count() == before
```

## Gate 1 decision (Architect)

APPROVE — PRE-FIX stays at dev HEAD 3e78a61; no re-scope.

Notes (binding on the builder):
1. **PRE-FIX answer.** Yes. The PRE-FIX is dev HEAD `3e78a61`, where the conftest import fails with `ModuleNotFoundError: listener` (EXIT=4). Do not set PRE-FIX to `escalated/v0-01-listener-module`. That branch is green, so it cannot show the failure.
2. **How to apply.** Copy only the 11 non-`.forge` paths from 597ccd2 onto dev. Do not merge, check out or wholesale-apply the escalated branch. Before you commit, run `git status`. It must show no change to `CLAUDE.md` and no deleted or changed file under `.forge/`.
3. **First gate-1 notes still apply.** Notes 1, 2, 3, 4, 5, 6, 7, 9 and 10 of `.forge/items/v0-01-listener-module/02-gate1.decision.md` stay binding. In note 8, only the `.gitignore` and `requirements-dev.txt` bullets stay. The `CLAUDE.md` bullet is VOID.
4. **Single read path.** The mic callback and the test feeder thread must both put chunks into the same queue. The loop must read only through `get(timeout=READ_TIMEOUT)`. The auditor checks this against note 2.
5. **Docs.** Put the proposed `CLAUDE.md` "Files" wording in the result under "DOCS FOR ARCHITECT". The Architect applies it after accept.
6. **Lessons.** Accept all 3 proposed lessons. Lesson 1 is tagged `[runner]` and goes to the runner lessons.

Recommendation: Run the builder now. Have the auditor check the `git status` from note 2 and the single read path from note 4.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)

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