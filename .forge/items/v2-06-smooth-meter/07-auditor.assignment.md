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

ITEM: v2-06 Smooth live level meter — 0.1 s mic blocks for the level, rejoined into the SAME 0.5 s blocks for Vosk; a fast-rise / slow-fall bar in the window
TIER: 2
KIND: code
risk: high
hard: true
USER-SPEC: user 2026-12-05 "I want it to be smooth, triggers perfectly. So the user knows when he's talking how his voice is working" + "Approved on all" (the Architect's proposal: 0.1 s mic blocks, rejoined to 0.5 s for the recognizer, smoothed bar). Recognition must not change (Standing rule: frozen).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The level meter updates ~2/s. Cause: the mic stream is opened with `blocksize=MIC_BLOCKSIZE` (8000 frames = 0.5 s,
`listener.py:69`, `:356`), and the loop emits at most one `level` event per chunk (`listener.py:292-299`, capped by
`LEVEL_FRAMES = 1600`). The window draws the latest level on its 100 ms drain (`window.py:113`, `_render_meter ~2451`),
so the bar jumps twice a second and lags speech.

DESIGN (binding):
1. Listener (`listener.py`): open the real mic stream with a 1600-frame block (0.1 s). Emit ONE `level` event per
   1600-frame block, computed on that block's bytes (`input_level`), as the block is read. Accumulate blocks and pass
   them to `rec.AcceptWaveform` ONLY as 8000-frame chunks, byte-identical to what the 8000-frame stream gave: the
   recognizer's input (bytes AND chunk boundaries) must be the same as before. Recognition, grammar, confidence, cooldown,
   the exact-text match and the fire path stay byte-for-byte unchanged.
   - The `audio_source` (WAV fixtures / iterable) path must go through the SAME rejoin logic, so tests prove it.
   - Stop/END_OF_AUDIO: a partial buffer (< 8000 frames) at the end of an iterable source must be passed to the
     recognizer exactly as today (state today's behaviour for a source whose last chunk is short, and keep it).
   - Level events stay capped at 10/s (one per 0.1 s of audio) and never block the audio thread (`events.put` is
     non-blocking on an unbounded queue — confirm).
   - The callback stays tiny (`audio.put(bytes(indata))`); no work in the PortAudio callback.
2. Window (`window.py`): smooth the drawn level. Fast rise (the bar jumps up to a new higher level at once), slow fall
   (decay toward a lower level over ~300 ms, e.g. exponential per tick), on BOTH meters (Activity and Settings). The
   smoothing runs only while a meter is visible and listening; when not listening the bar shows "off" at once, as
   today. No extra timer chain while the window is hidden or the meter tab is not shown; the idle drain stays free.
   If a faster tick than the 100 ms drain is needed for smooth motion, it must run only while a meter is visible —
   measure and report Tk main-thread time per tick (the user already finds the window not very responsive).
3. Remove nothing the controller/window contract depends on (`controller.level`, the `level` event shape).

SCOPE: `listener.py` (stream blocksize + rejoin + level per block), `window.py` (meter smoothing), tests.
The recognizer's chunk size (8000 frames) is NOT changed.

TESTS (real Vosk model, real WAV fixtures via the audio_source path; real CustomTkinter on the main thread, root
withdrawn; no real mic, keys, sound, window; all lessons):
- EQUIVALENCE (the key proof): for every fixture WAV, record the exact sequence of byte chunks passed to
  `AcceptWaveform` (wrap the REAL KaldiRecognizer, forward every call) when the source yields 1600-frame blocks, and
  compare with the sequence produced by the pre-change 8000-frame reading of the same WAV: identical bytes and
  identical boundaries. Also identical recognizer results (text, words, conf) and identical fire/ignore events.
- REGRESSION: a 2 s fixture yields ~20 level events (one per 0.1 s), not ~4. Must fail before the change.
- Level events never exceed one per 1600 frames; each level equals `input_level` of its own block.
- Short final block / END_OF_AUDIO: same recognizer input as before (pin it).
- The stream is opened with blocksize 1600 (inspect the RawInputStream kwargs via an allow-list fake of `sd` that
  rejects unknown attributes — the ONLY fake; never open the real mic) and the recognizer still gets 8000-frame chunks.
- Window: rise is immediate; fall decays monotonically to the new level within ~300-400 ms of ticks; not listening →
  "off" at once; no meter ticks while hidden or on the Commands tab (count after() jobs); per-tick main-thread time
  measured and reported.
- All existing listener, activity and settings-tab tests pass unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: recognition settings, the grammar, the 8000-frame recognizer chunk, window responsiveness in general
(backlog), the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries (vosk, sounddevice, customtkinter); the one `sd` fake is an allow-list; cite
docs or installed source lines for every NEW external API call (sounddevice RawInputStream blocksize semantics: cite
the installed sounddevice.py); only the main thread touches Tk (L22); never open the real mic, send real keys, play
real sound, show a window, or touch the user's real app, settings, Run value or install (L42, L46); the user's
installed VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; run pytest
with `-rf` and report any failing test BY NAME.

## Builder diff (9b43003b57c0a5b6d90bf5049b4887e42747496f..3c9fcc541528d6fb13de94762b2646b957313b3b)

```
diff --git a/listener.py b/listener.py
index 92a29ca..169a27c 100644
--- a/listener.py
+++ b/listener.py
@@ -66,13 +66,16 @@ SetLogLevel(-1)
 # How long a read waits before re-checking the stop event. A timeout never loses
 # a chunk of audio: nothing arrived, so there is nothing to skip.
 READ_TIMEOUT = 0.25
-MIC_BLOCKSIZE = 8000                   # frames per mic callback (16000 int16 bytes)
+MIC_BLOCKSIZE = 8000                   # frames per recognizer chunk (16000 int16 bytes)
+MIC_BLOCK_FRAMES = 1600                # frames per mic callback (3200 int16 bytes)
 END_OF_AUDIO = object()                # sentinel: the injected source is exhausted
-# The level meter's cap: 1600 frames are 0.1 s of 16 kHz audio, so at most 10
-# level events per second however fast the chunks arrive (the real 8000-frame
-# callback gives 2/s; a WAV fixture decodes faster than real time, so counting
-# FRAMES is the only cap a fixture can measure).
-LEVEL_FRAMES = 1600
+# The level meter's unit: 1600 frames are 0.1 s of 16 kHz audio, so at most 10
+# level events per second however fast the chunks arrive (a WAV fixture decodes
+# faster than real time, so counting FRAMES is the only cap a fixture can
+# measure). One event per FULL block: a trailing partial block emits none.
+LEVEL_FRAMES = MIC_BLOCK_FRAMES
+LEVEL_BYTES = LEVEL_FRAMES * 2         # 3200 bytes: one level block
+RECOGNIZER_BYTES = MIC_BLOCKSIZE * 2   # 16000 bytes: one AcceptWaveform chunk
 FULL_SCALE = 32768                     # int16 samples: -32768..32767
 
 
@@ -227,9 +230,9 @@ class Listener:
       {"type": "warning", "phrase": str | absent, "message": str}   (a
        phrase with a word this model does not know: left out of the grammar;
        the microphone warning has no phrase at all)
-      {"type": "level", "rms": float}   (the input level of the chunk just
-       read, 0..1, at most 10 times per second; the meter only, it changes no
-       decision and every other consumer ignores it)
+      {"type": "level", "rms": float}   (the input level of the 0.1 s block
+       just read, 0..1, at most 10 times per second; the meter only, it changes
+       no decision and every other consumer ignores it)
       {"type": "error", "message": str}
       {"type": "stopped"}                (always the last event of a run)
 
@@ -279,7 +282,8 @@ class Listener:
                                  "commands": [{"phrase": command.phrase,
                                                "hotkey": command.hotkey}
                                               for command in active]})
-                frames = 0
+                level_tail = b""
+                chunk_tail = b""
                 while True:
                     if self.stop_event.is_set():
                         break
@@ -288,41 +292,59 @@ class Listener:
                     except queue.Empty:
                         continue
                     if chunk is END_OF_AUDIO:
+                        # A short tail (< 0.5 s) is passed to the recognizer
+                        # exactly as it always was: the pre-v2-06 loop read the
+                        # real mic in 8000-frame blocks and handed the last
+                        # partial chunk to AcceptWaveform too.
+                        if chunk_tail:
+                            self._accept(rec, chunk_tail, by_phrase, last_fire)
                         break
-                    # The level of this very chunk, on the SAME bytes that go to
-                    # AcceptWaveform below: no second stream, no extra mic
+                    # The level of each 0.1 s block, on the SAME bytes that go
+                    # to AcceptWaveform below: no second stream, no extra mic
                     # access, and recognition is untouched.
-                    frames += len(chunk) // 2
-                    if frames >= LEVEL_FRAMES:
-                        frames = 0
+                    level_tail += chunk
+                    while len(level_tail) >= LEVEL_BYTES:
+                        block = level_tail[:LEVEL_BYTES]
+                        level_tail = level_tail[LEVEL_BYTES:]
                         self.events.put({"type": "level",
-                                         "rms": input_level(chunk)})
-                    if not rec.AcceptWaveform(chunk):
-                        continue
-                    result = json.loads(rec.Result())
-                    words = result.get("result", [])
-                    # Exact text equality with one command phrase: a result holding
-                    # two phrases or extra words fires nothing (load-bearing).
-                    command = by_phrase.get(result.get("text"))
-                    if command is None or not words:
-                        continue
-                    conf = min(w["conf"] for w in words)
-                    if conf < command.min_confidence:
-                        self._ignore(command, conf, "low-confidence")
-                        continue
-                    now = time.time()
-                    if now - last_fire[command.phrase] <= command.cooldown_sec:
-                        self._ignore(command, conf, "cooldown")
-                        continue
-                    self._send_key(command.hotkey)
-                    last_fire[command.phrase] = now
-                    self.events.put({"type": "triggered", "phrase": command.phrase,
-                                     "hotkey": command.hotkey, "confidence": conf})
+                                         "rms": input_level(block)})
+                    # Rejoin the blocks into the recognizer's 0.5 s chunks, so
+                    # its input (bytes AND boundaries) is what the 8000-frame
+                    # stream gave before.
+                    chunk_tail += chunk
+                    while len(chunk_tail) >= RECOGNIZER_BYTES:
+                        piece = chunk_tail[:RECOGNIZER_BYTES]
+                        chunk_tail = chunk_tail[RECOGNIZER_BYTES:]
+                        self._accept(rec, piece, by_phrase, last_fire)
         except Exception as exc:                      # noqa: BLE001 - reported as an event
             self.events.put({"type": "error", "message": str(exc)})
         finally:
             self.events.put({"type": "stopped"})
 
+    def _accept(self, rec, chunk, by_phrase, last_fire):
+        """Feed ONE recognizer chunk and run today's fire path on its result."""
+        if not rec.AcceptWaveform(chunk):
+            return
+        result = json.loads(rec.Result())
+        words = result.get("result", [])
+        # Exact text equality with one command phrase: a result holding
+        # two phrases or extra words fires nothing (load-bearing).
+        command = by_phrase.get(result.get("text"))
+        if command is None or not words:
+            return
+        conf = min(w["conf"] for w in words)
+        if conf < command.min_confidence:
+            self._ignore(command, conf, "low-confidence")
+            return
+        now = time.time()
+        if now - last_fire[command.phrase] <= command.cooldown_sec:
+            self._ignore(command, conf, "cooldown")
+            return
+        self._send_key(command.hotkey)
+        last_fire[command.phrase] = now
+        self.events.put({"type": "triggered", "phrase": command.phrase,
+                         "hotkey": command.hotkey, "confidence": conf})
+
     def _known_commands(self, model):
         """The commands whose every word this model knows; one warning each other.
 
@@ -353,7 +375,7 @@ class Listener:
             device, warning = resolve_input_device(self.mic_device)
             if warning is not None:
                 self.events.put({"type": "warning", "message": warning})
-            return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCKSIZE,
+            return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCK_FRAMES,
                                      dtype="int16", channels=1, device=device,
                                      callback=lambda indata, frames, time_info, status:
                                      audio.put(bytes(indata)))
diff --git a/tests/test_smooth_meter.py b/tests/test_smooth_meter.py
new file mode 100644
index 0000000..9b891f7
--- /dev/null
+++ b/tests/test_smooth_meter.py
@@ -0,0 +1,419 @@
+"""The smooth live level meter (v2-06): 0.1 s levels, same 0.5 s recognizer chunks.
+
+The microphone is opened with a 1600-frame block (0.1 s) and every full block
+becomes one `level` event, while the bytes are rejoined into the SAME 16000-byte
+chunks the recognizer received before this change: the equivalence test wraps the
+REAL `KaldiRecognizer` and compares the byte sequence, the boundaries, every
+`Result()` JSON and the fire/ignore events against the pre-change reading.
+
+Real Vosk model, real WAV fixtures through the `audio_source` path, real
+CustomTkinter on the pytest main thread with the root WITHDRAWN. No microphone,
+no key, no window is ever opened (tests/conftest.py turns the real ones into a
+hard failure); the ONE fake is the allow-list `sd.RawInputStream` recorder.
+
+Module-level imports are pre-existing names only (L18): the runner copies this
+file onto the pre-fix tree, where anything this item adds does not exist yet.
+"""
+
+import hashlib
+import json
+import queue
+import threading
+import time
+import wave
+
+import pytest
+
+import app_helpers
+import listener as listener_module
+from listener import Listener, PHRASE, input_level
+
+FIXTURES = ("phrase.wav", "other.wav", "phrase_b.wav", "phrase_then_b.wav",
+            "phrase_twice.wav")
+
+BLOCK_FRAMES = 1600             # 0.1 s of 16 kHz mono int16 = the level's block
+BLOCK_BYTES = BLOCK_FRAMES * 2  # 3200
+CHUNK_BYTES = 16000             # 0.5 s = the recognizer's chunk (NOT changed)
+TWO_SECONDS_FRAMES = 32000      # a 2 s source has exactly 20 level blocks
+
+
+# ---- helpers ---------------------------------------------------------------
+
+def wav_bytes(name):
+    with wave.open(str(app_helpers.FIXTURES / name), "rb") as handle:
+        return handle.readframes(handle.getnframes())
+
+
+def blocks(data, size):
+    for start in range(0, len(data), size):
+        yield data[start:start + size]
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
+def run_listener(model, chunks):
+    """(all events, the key sender's calls) of one real Listener run."""
+    events = queue.Queue()
+    sender = app_helpers.Sender()
+    Listener(events=events, send_key=sender, audio_source=chunks,
+             model=model).run()
+    return drain(events), sender.calls
+
+
+def levels_of(events):
+    return [event["rms"] for event in events if event["type"] == "level"]
+
+
+def without_levels(events):
+    return [event for event in events if event["type"] != "level"]
+
+
+class RecordingRecognizer:
+    """Forwards every call to the REAL KaldiRecognizer and records the payload.
+
+    Vosk's results are endpoint-driven, so identical (bytes, boundaries, call
+    order) imply identical behaviour: this records `(len, sha256, accepted)` per
+    `AcceptWaveform` and the JSON of every `Result()`.
+    """
+
+    calls = None
+    results = None
+
+    def __init__(self, real, *args, **kwargs):
+        self._real = real(*args, **kwargs)
+
+    def SetWords(self, flag):
+        return self._real.SetWords(flag)
+
+    def AcceptWaveform(self, data):
+        accepted = self._real.AcceptWaveform(data)
+        RecordingRecognizer.calls.append(
+            (len(data), hashlib.sha256(data).hexdigest(), accepted))
+        return accepted
+
+    def Result(self):
+        payload = self._real.Result()
+        RecordingRecognizer.results.append(payload)
+        return payload
+
+    def __getattr__(self, name):
+        return getattr(self._real, name)
+
+
+def record_run(model, chunks, monkeypatch):
+    """Run the Listener with a recording wrapper around the real recognizer."""
+    real = listener_module.KaldiRecognizer
+    RecordingRecognizer.calls = []
+    RecordingRecognizer.results = []
+
+    monkeypatch.setattr(
+        listener_module, "KaldiRecognizer",
+        lambda *args, **kwargs: RecordingRecognizer(real, *args, **kwargs))
+    events, calls_sent = run_listener(model, chunks)
+    return (RecordingRecognizer.calls, RecordingRecognizer.results,
+            events, calls_sent)
+
+
+def reference_run(model, data):
+    """The PRE-change reading: the WAV in 16000-byte chunks, one AcceptWaveform each."""
+    rec = listener_module.KaldiRecognizer(
+        model, 16000, json.dumps([PHRASE, "[unk]"]))
+    rec.SetWords(True)
+    calls, results = [], []
+    for chunk in blocks(data, CHUNK_BYTES):
+        accepted = rec.AcceptWaveform(chunk)
+        calls.append((len(chunk), hashlib.sha256(chunk).hexdigest(), accepted))
+        if accepted:
+            results.append(rec.Result())
+    return calls, results
+
+
+# ---- the regression: one level per 0.1 s block -----------------------------
+
+def test_V2_06_LEVEL_REG_one_level_event_per_100ms_block(model):
+    """REGRESSION: V2_06_LEVEL_REG -- a 2.76 s WAV reports ~27 levels, not ~6.
+
+    The meter's data resolution used to be the mic/recognizer block (0.5 s), so
+    `phrase.wav` gave 6 levels and the bar jumped twice a second. One level per
+    full 1600-frame block gives 27 (2.76 s / 0.1 s); the trailing 960-frame
+    partial block emits none, because `tests/test_activity.py` pins the rate at
+    `<= 10 * seconds`. Pre-fix this is an assertion failure (6 != 27), never a
+    load error.
+    """
+    data = wav_bytes("phrase.wav")
+    full_blocks = len(data) // BLOCK_BYTES
+    assert full_blocks == 27, f"the fixture changed: {len(data)} bytes"
+
+    events, _ = run_listener(model, app_helpers.wav_chunks("phrase.wav"))
+    assert len(levels_of(events)) == full_blocks
+
+    # The count follows the AUDIO, not the size of the source's chunks.
+    for size in (BLOCK_BYTES, 5000):
+        events, _ = run_listener(model, blocks(data, size))
+        assert len(levels_of(events)) == full_blocks
+
+    # 2 s of the same speech = exactly 20 blocks of 0.1 s.
+    two_seconds = data[:TWO_SECONDS_FRAMES * 2]
+    events, _ = run_listener(model, blocks(two_seconds, BLOCK_BYTES))
+    assert len(levels_of(events)) == 20
+
+
+def test_each_level_is_the_rms_of_its_own_1600_frame_block(model):
+    """Every level value is `input_level` of its own block; a partial tail emits none."""
+    data = wav_bytes("phrase.wav")[:BLOCK_BYTES * 20 + 1600]   # 20 blocks + 800 frames
+    expected = [input_level(block) for block in blocks(data, BLOCK_BYTES)
+                if len(block) == BLOCK_BYTES]
+    assert len(expected) == 20
+
+    events, _ = run_listener(model, blocks(data, 5000))
+
+    assert levels_of(events) == expected
+
+
+# ---- the key proof: the recognizer's input is unchanged --------------------
+
+@pytest.mark.parametrize("fixture", FIXTURES)
+@pytest.mark.parametrize("source_size", (BLOCK_BYTES, 5000))
+def test_the_recognizer_gets_identical_bytes_and_boundaries(model, monkeypatch,
+                                                            fixture, source_size):
+    """1600-frame reading rejoined == the pre-change 16000-byte reading, byte for byte."""
+    data = wav_bytes(fixture)
+    reference_calls, reference_results = reference_run(model, data)
+
+    calls, results, events, sent = record_run(
+        model, blocks(data, source_size), monkeypatch)
+
+    assert calls == reference_calls
+    assert results == reference_results
+    assert any(call[0] == CHUNK_BYTES for call in calls)
+    # The fire/ignore events follow the recognizer's results, so they are equal
+    # too: compare against the same run fed at the pre-change chunk size.
+    old_events, old_sent = run_listener(model, blocks(data, CHUNK_BYTES))
+    assert without_levels(events) == without_levels(old_events)
+    assert sent == old_sent
+
+
+def test_the_short_final_block_reaches_the_recognizer(model, monkeypatch):
+    """The 8320-byte tail is still passed through (today's END_OF_AUDIO behaviour)."""
+    data = wav_bytes("phrase.wav")
+    calls, results, events, sent = record_run(
+        model, app_helpers.wav_chunks("phrase.wav"), monkeypatch)
+
+    assert len(data) % CHUNK_BYTES == 8320
+    assert calls[-1][0] == 8320
+    assert results, "the short final block produced no result"
+    assert "triggered" in [event["type"] for event in events]
+    assert sent == ["alt+c"]
+
+
+# ---- the stream's block size (the only fake: an allow-list recorder) --------
+
+STREAM_API = ("samplerate", "blocksize", "dtype", "channels", "device", "callback")
+
+
+class RecordingStream:
+    """Records RawInputStream's arguments and rejects anything the real one lacks."""
+
+    opened = []
+
+    def __init__(self, **kwargs):
+        unexpected = sorted(set(kwargs) - set(STREAM_API))
+        assert not unexpected, f"RawInputStream got unknown arguments: {unexpected}"
+        self.kwargs = kwargs
+        RecordingStream.opened.append(self)
+
+
+def test_the_mic_stream_opens_with_a_1600_frame_block(monkeypatch):
+    """blocksize 1600 (0.1 s) for the callback; the recognizer still gets 16000 bytes."""
+    RecordingStream.opened = []
+    monkeypatch.setattr(listener_module.sd, "RawInputStream", RecordingStream)
+    run = Listener(events=queue.Queue(), send_key=app_helpers.Sender(),
+                   audio_source=None, mic_device=None)
+    audio = queue.Queue()
+
+    source = run._open_source(audio, threading.Event())
+
+    assert len(RecordingStream.opened) == 1
+    kwargs = source.kwargs
+    assert kwargs["blocksize"] == BLOCK_FRAMES
+    assert kwargs["samplerate"] == 16000
+    assert kwargs["dtype"] == "int16"
+    assert kwargs["channels"] == 1
+    assert kwargs["device"] is None
+    # The callback stays tiny: it only queues the block's bytes.
+    kwargs["callback"](bytes(BLOCK_BYTES), BLOCK_FRAMES, None, None)
+    assert audio.get_nowait() == bytes(BLOCK_BYTES)
+
+
+# ---- the window: fast rise, slow fall --------------------------------------
+
+class _QuietRun:
+    """A listener thread that emits nothing until the controller stops it."""
+
+    def __init__(self, stop_event):
+        self.stop_event = stop_event
+
+    def run(self):
+        self.stop_event.wait(5.0)
+
+
+def make_quiet_controller(settings_path, model):
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        return _QuietRun(stop_event)
+
+    controller = controller_module.AppController(
+        settings_path=settings_path, listener_factory=factory)
+    controller.use_model(model)
+    return controller
+
+
+@pytest.fixture(scope="session")
+def meter_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def meter(tmp_path, model, meter_root):
+    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    window = app_helpers.make_window(controller, root=meter_root)
+    try:
+        yield window, controller
+    finally:
+        app_helpers.discard_window(window, meter_root)
+        controller.exit()
+
+
+@pytest.mark.parametrize("render_name,bar_name", (
+    ("_render_level", "level_bar"),
+    ("_render_settings_level", "settings_level_bar"),
+))
+def test_the_meter_rises_at_once_and_falls_within_400_ms(meter, monkeypatch,
+                                                         render_name, bar_name):
+    """Both meters jump to a higher level and decay to a lower one in 4 drain ticks."""
+    window_module = app_helpers.tray_module("window")
+    window, controller = meter
+    bar = getattr(window, bar_name)
+    render = getattr(window, render_name)
+    now = [100.0]
+    monkeypatch.setattr(window_module, "_meter_clock", lambda: now[0],
+                        raising=False)
+
+    window._listening = True
+    controller.level = 0.8
+    render()
+    assert bar.get() == pytest.approx(0.8, abs=1e-9), "the rise was not immediate"
+
+    controller.level = 0.1
+    drawn = []
+    for _ in range(4):                    # 4 x 100 ms = the existing drain
+        now[0] += 0.1
+        render()
+        drawn.append(bar.get())
+
+    assert all(value >= 0.1 for value in drawn), drawn
+    assert drawn == sorted(drawn, reverse=True), drawn
+    assert drawn[0] > 0.25, "the fall happened in one jump"
+    assert bar.get() == pytest.approx(0.1, abs=1e-9), drawn
+
+    # And it stays settled: a fifth tick changes nothing.
+    now[0] += 0.1
+    render()
+    assert bar.get() == pytest.approx(0.1, abs=1e-9)
+
+
+def test_the_meter_is_off_at_once_when_listening_stops(meter):
+    """Paused draws 0 / "off" on the very next tick, and a rise starts from zero."""
+    window_module = app_helpers.tray_module("window")
+    window, controller = meter
+
+    window._listening = True
+    controller.level = 0.6
+    window._render_level()
+    assert window.level_bar.get() == pytest.approx(0.6, abs=1e-9)
+
+    window._listening = False
+    window._render_level()
+    assert window.level_bar.get() == 0
+    assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
+
+    controller.level = 0.4
+    window._listening = True
+    window._render_level()
+    assert window.level_bar.get() == pytest.approx(0.4, abs=1e-9)
+
+
+def test_no_meter_timer_chain_while_hidden_or_on_another_tab(meter, monkeypatch):
+    """No meter polling and no faster-than-drain job while the meter is off screen."""
+    window_module = app_helpers.tray_module("window")
+    window, controller = meter
+    polls = []
+    monkeypatch.setattr(window, "_render_meter",
+                        lambda *args, **kwargs: polls.append(args))
+    scheduled = []
+    real_after = window.root.after
+
+    def recording_after(ms, func=None, *args):
+        scheduled.append(ms)
+        if func is None:
+            return real_after(ms)
+        return real_after(ms, func, *args)
+
+    monkeypatch.setattr(window.root, "after", recording_after)
+    window._running = True
+
+    window._listening = True
+    controller.level = 0.5
+    window.drain()                        # hidden: never mapped (L27)
+    assert polls == []
+    assert scheduled == [window_module.DRAIN_MS], scheduled
+
+    scheduled.clear()
+    window._visible = True
+    window.current_tab = window_module.COMMANDS_TAB
+    controller.level = 0.9
+    window.drain()
+    assert polls == []
+    # Only the idle drain's own 100 ms job: a meter chain would be a faster one.
+    assert all(ms >= window_module.DRAIN_MS for ms in scheduled), scheduled
+
+
+def test_the_meter_tick_costs_under_the_budget(meter, monkeypatch):
+    """One meter tick that REPAINTS: measured median < 10 ms, worst < 50 ms."""
+    window_module = app_helpers.tray_module("window")
+    window, controller = meter
+    # A clock that advances one drain tick per render, so every call repaints
+    # (alternating levels: a rise, then a fall of 0.1 s, then a rise again).
+    now = [0.0]
+
+    def clock():
+        now[0] += 0.1
+        return now[0]
+
+    monkeypatch.setattr(window_module, "_meter_clock", clock, raising=False)
+    window._listening = True
+    controller.level = 0.2
+    window._render_level()
+
+    timings = []
+    for index in range(60):
+        controller.level = 0.9 if index % 2 else 0.2
+        start = time.perf_counter()
+        window._render_level()
+        timings.append((time.perf_counter() - start) * 1000)
+
+    timings.sort()
+    median = timings[len(timings) // 2]
+    worst = timings[-1]
+    print(f"\nV2-06 meter tick: median {median:.3f} ms, "
+          f"worst {worst:.3f} ms over {len(timings)} ticks")
+    assert median < 10.0, f"median meter tick {median:.3f} ms"
+    assert worst < 50.0, f"worst meter tick {worst:.3f} ms"
diff --git a/window.py b/window.py
index 087cf1c..102d8d2 100644
--- a/window.py
+++ b/window.py
@@ -223,6 +223,9 @@ LAST_EMPTY = "Say one of your commands. It shows here."
 RECENT_EMPTY = "No activity yet"
 LEVEL_OFF = "off"            # the meter's dB cell while not listening
 LEVEL_HOT = 0.85             # above this share the meter turns warn
+METER_TAU = 0.08             # s: how fast the bar falls toward a LOWER level
+METER_SNAP = 0.005           # a gap this small is drawn as settled
+_meter_clock = time.monotonic  # the smoothing's clock (a test seam)
 RECENT_PHRASE_MAX = 24       # characters before a Recent phrase is ellipsized
 
 REQUEST_REFRESH = "refresh"
@@ -320,6 +323,7 @@ class StatusWindow:
         self._poll_job = None
         self._editor_key = None
         self._rendered = {}
+        self._meter_state = {}          # per meter cache key: {level, time}
         self._running = False
         self._closed = False
         self._dirty = True
@@ -2444,8 +2448,8 @@ class StatusWindow:
         """Poll the controller's LATEST level (a plain attribute, no snapshot).
 
         Called from drain while the Activity tab is on screen, so up to 10 times
-        a second: one `set()` and one label, never a whole _render (measured
-        47.6 ms). `self._listening` is the state the last render showed.
+        a second: one smoothed `set()` and one label, never a whole _render
+        (measured 47.6 ms). `self._listening` is the state the last render showed.
         """
         self._assert_main_thread()
         self._render_meter("level", self.level_bar, self.level_db_label)
@@ -2463,9 +2467,35 @@ class StatusWindow:
                            self.settings_level_db_label)
 
     def _render_meter(self, cache_key, bar, label):
-        """Draw one meter pair from the controller's latest level (cached)."""
+        """Draw one meter pair, smoothed: fast rise, slow fall (cached).
+
+        The controller hands over the LATEST 0.1 s level (up to 10/s). The bar
+        jumps at once to a HIGHER level and decays toward a lower one with
+        `METER_TAU` per elapsed second, snapping when the gap is below
+        `METER_SNAP`; on the existing 100 ms drain that settles in ~0.4 s, so no
+        faster timer chain exists while a meter is visible and none otherwise.
+        The cache key is the DRAWN value, so each step of a fall repaints and a
+        settled meter costs one dict lookup. Not listening draws "off" at once
+        and forgets the drawn level.
+        """
         self._assert_main_thread()
-        level = self.controller.level if self._listening else None
+        target = self.controller.level if self._listening else None
+        now = _meter_clock()
+        state = self._meter_state.setdefault(cache_key, {"level": 0.0, "time": now})
+        if target is None:
+            level = None
+            state["level"] = 0.0
+        elif target >= state["level"]:
+            level = target                 # fast rise: no delay at all
+            state["level"] = level
+        else:
+            elapsed = now - state["time"]
+            gap = state["level"] - target
+            level = target + gap * math.exp(-max(0.0, elapsed) / METER_TAU)
+            if level - target < METER_SNAP:
+                level = target
+            state["level"] = level
+        state["time"] = now
         key = None if level is None else round(level, 4)
         if key == self._rendered.get(cache_key):
             return
```

## Gate 1 decision (Architect)

APPROVE — drain-only fall, no new timer chain; investigator 1's constants (TAU 0.08 s, snap below 0.005).
Notes for the builder:
1. Use the existing 100 ms drain for the fall. Add no 50 ms meter chain. Keep the pending `after` job count at the measured baseline of 3.
2. Use `TAU = 0.08 s` and snap when the gap is below 0.005. Key the cache on the rounded drawn value, so each step of a fall repaints and a settled meter is a cache hit.
3. Keep the level tail and the rejoin buffer as two separate buffers. Emit level events for full 3200-byte blocks only. Call `AcceptWaveform` only with complete 16000-byte chunks. At `END_OF_AUDIO`, flush the partial rejoin buffer through the shared `_accept` path, then break. On `stop_event`, drop the partial buffer. Today a stop also drops all unprocessed audio.
4. Move the fire path (`listener.py:300-320`) into `_accept` with no logic change. Keep the grammar, the confidence check, the cooldown, the exact-text match and the event shapes unchanged.
5. Write the equivalence test against the REAL `KaldiRecognizer` through a forwarding wrapper. Compare the byte chunks, the boundaries, the `Result()` JSON and the fire/ignore events for every fixture WAV.
6. Cite the installed `sounddevice.py` lines for the `blocksize` semantics in the result.
7. Put the new CLAUDE.md wording ("~10/s, 0.1 s blocks") under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.
8. After the build, run `py -3 build_exe.py` and the exe `--self-test`, and paste the RESULT line. The Architect does the real-mic ear test before install. Rollback = `MIC_BLOCKSIZE` back to 8000.

Recommendation: Run the builder with the approved plan, then do the real-mic ear test before the v2.1 install.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `05-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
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