ITEM: v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py (queue events, injectable key sender) + equivalence test on real Vosk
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

RULES (ledger Standing rules, anti-hallucination):
- Tests import the REAL vosk; no catch-all mocks. A fake audio source is a plain bytes iterator.
- Cite the docs (URL or installed package path) for each NEW external API call (e.g. System.Speech for the
  fixture generator, any vosk method not already used in `discord_clip_voice.py`).
- Never run the real mic listener or send real keys during tests; a running user listener may be active on this PC.
