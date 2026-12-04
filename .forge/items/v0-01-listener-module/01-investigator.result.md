Repo untouched (only runner-owned files). Here is the gate packet.

```
ITEM / TIER
v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py · TIER 1 (code, new code)

SYMPTOM
Needed refactor, not a defect — confirmed by reading the tree: the whole app is `discord_clip_voice.py`
(65 lines: constants 27–31, loop 43–68) and there is no `tests/`, no `listener.py`, no dev requirements
(`ls` + `git ls-files` = 7 files). Current TEST-CMD state: `py -3 -m pytest -q` in an empty dir → exit 5
(no tests). Nothing to reproduce.

ROOT CAUSE
Not a bug; the blocking audio read is the one thing that makes the requested stop seam impossible AS-IS.
MEASURED, `discord_clip_voice.py:54`: `if not rec.AcceptWaveform(audio.get()):` — `Queue.get()` with no
timeout. Repro (temp, same loop shape): stop Event set after 0.1 s → `thread alive after 2s: True | loop
exited: False`. So "ends within 2 s after the stop event" requires a timed read; that is the only
behavioural edit the loop needs (a timeout never drops a chunk: `Empty` → loop again).
MEASURED fixture facts on the REAL model (temp dir, absolute MODEL_PATH, exact grammar/SetWords/blocksize):
 Zira "discord clip that" → one Result only: {"conf":1.0,"word":"discord"},{"conf":1.0,"word":"clip"},
 {"conf":1.0,"word":"that"}, text='discord clip that', min conf 1.0 (NOT below 0.90 → no threshold change;
 test (d) must set a threshold >1.0, e.g. 1.01 — 0.95/0.99 would pass and the test would fail)
 unrelated "the weather is nice today" → Result text='that [unk]' (final '[unk]'): the grammar emits a
 partial phrase, so the strict `text != PHRASE` check at :58 is load-bearing, not cosmetic.
 phrase+wav+silence+wav → exactly 2 Results, each text='discord clip that' min conf 1.0 → test (c) is sound.
 Zira output is 16 kHz/mono/int16 (wave: ch1 sr16000 sw2, 32160 frames), 46-byte header.
 Model load 0.49 s per instance → session-scoped fixture keeps the suite ~3 s.
 Scaffold mechanics MEASURED in a repo-shaped temp copy (`-m pytest` puts the repo root on sys.path):
 `import listener` from `tests/test_*.py` works with no conftest, exit 0; pytest leaves `.pytest_cache/`
 at rootdir, which is NOT in .gitignore (only `.forge/runner.local.json`, the model, `__pycache__/`).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. `listener.py`, new: constants moved verbatim from :27–31 (same names/values, relative MODEL_PATH);
   `class Listener` with ctor seams, defaults = today: `send_key=keyboard.press_and_release`,
   `audio_source=None` (default = private mic source: `sd.RawInputStream(16000, blocksize=8000, int16,
   channels=1, device=MIC_DEVICE, callback=on_audio)` + queue, bytes exactly as `on_audio`), `events=queue.Queue()`,
   `stop_event=threading.Event()`, plus `min_confidence/cooldown_sec/phrase/hotkey` defaulting to the constants
   (test (d) needs the raised threshold; v0.2 needs the same seam).
2. `run()` keeps: grammar `json.dumps([PHRASE,"[unk]"])`, `SetWords(True)`, `Result()` ONLY when
   `AcceptWaveform` is True (no FinalResult — it would add a second decision), skip when `text != PHRASE or
   not words`, `conf = min(w["conf"])`; then split :62 into equivalent guards — `conf < MIN` → ignored("low-confidence"),
   `now - last_fire <= COOLDOWN_SEC` → ignored("cooldown"), else `send_key(HOTKEY)`, `last_fire = now`, triggered.
   Read with a timeout (e.g. `queue.get(timeout=0.25)`) and emit `stopped` in `finally`; injected source
   exhaustion = same path. Emit `listening` after the source is open, `error(message)` on exception.
3. `discord_clip_voice.py` → thin wrapper: Listener in a Thread with all defaults, main thread drains `events`
   and prints today's three lines unchanged in meaning, Ctrl+C sets the stop event + join. No thread at import.
4. `tests/fixtures/make_fixtures.ps1` (System.Speech, Zira, 16k/mono/int16) + committed `phrase.wav`,
   `other.wav`, `phrase_twice.wav` (phrase + silence + phrase). Docs cited by the builder: System.Speech
   (learn.microsoft.com/en-us/dotnet/api/system.speech.synthesis.speechsynthesizer.setoutputtowavefile) and the
   installed vosk package `vosk/__init__.py` (Result/FinalResult — already used in the current script).
5. `.gitignore` += `.pytest_cache/`; `requirements-dev.txt` = `pytest`; update CLAUDE.md "Files"/"Settings"
   lines (2 lines) so the handoff doc doesn't point at a loop that moved.
REGRESSION (KIND: code) `tests/test_listener.py`: `test_trigger_on_tts_phrase` (exactly 1 triggered, sender
called once with "alt+c"), `test_unrelated_sentence_no_trigger`, `test_second_phrase_within_cooldown_ignored`
(1 triggered + 1 ignored/cooldown), `test_low_confidence_ignored` (min_confidence=1.01 → ignored/low-confidence,
sender not called), `test_stop_ends_loop_and_emits_stopped` (infinite silence source, stop set, finished <2 s,
`stopped` last). Run from repo root: `py -3 -m pytest -q`. Pre-fix these fail at `import listener`
(ModuleNotFoundError — a new module, and the runner config lists that pattern as a load error), so no
assertion-level pre-fix failure exists; see QUESTION. Existing suites to keep green: none (this is the repo's
first test suite). Non-test checks: `py -3 -c "import discord_clip_voice"` must not start a thread or open the mic.

ALTERNATIVES CONSIDERED
- Keep `main()` in `discord_clip_voice.py` and import it from the UI. Rejected: no stop/events seam, and the UI
  would import a script-named entry point; the item's architecture puts the loop in `listener.py`.
- Keep the blocking `queue.get()` and stop by closing/aborting the sounddevice stream or by pushing a sentinel
  chunk. Rejected: MEASURED that the blocked get never returns (thread alive after 2 s); closing the stream from
  another thread doesn't unblock it, and a sentinel couples every caller to the audio queue.
- Drive `FinalResult()`/partials to get results without endpoints (lower latency). Rejected: extra decisions =
  behaviour change; AS-IS means Result-on-endpoint only.

RISK / BLAST RADIUS
Only caller today: `discord_clip_voice.py` (grep over *.py/*.bat/*.md — no other references). Must NOT change:
grammar list, SetWords, 16000/8000/int16/mono/device, min-of-conf, strict `> COOLDOWN_SEC`, model path.
Splitting the combined branch is logically equivalent, but it makes the ignored *reason* order a choice
(confidence first is natural: today both cases print the same line). Default `send_key` presses a REAL key: a
test that forgets to inject would fire Alt+C on the desktop while the user's own listener may be running — the
tests must always inject. `keyboard`/`sounddevice` import at listener import time is safe (no hook, no stream).
".pytest_cache/" untracked at rootdir is a tree-dirt hazard for the runner if not ignored. Error handling turns a
sender exception into an event instead of a crash — the one deliberate behaviour change (required by the error seam).

QUESTION FOR ARCHITECT
The item's generic rule "REGRESSION fails on current code by assertion (not a load/import error)" cannot hold
for a NEW module: before the fix `import listener` raises ModuleNotFoundError (the runner config's
`loadErrorPatterns` accepts it). Accept that named pre-fix failure, or require the L18 guard
(try/except ImportError → `AssertionError("listener.py missing")`) so fail-before reports an assertion instead?

## LESSONS PROPOSED
- Zira TTS against the real small model gives conf exactly 1.0 for "discord clip that" (all 3 words), so a
  threshold-raised test must use >1.0 (1.01); 0.95–0.99 would pass and prove nothing. Unrelated speech yields
  `that [unk]`, so the strict full-text equality check stays.
- The as-is loop's blocking `queue.get()` cannot honour a stop Event (thread still alive after 2 s): the audio
  read needs a timeout, and the 2 s stop test is what pins it.
- `py -3 -m pytest` from the repo root leaves `.pytest_cache/` (not gitignored) untracked; `-m` is also what puts
  the repo root on sys.path, so `import listener` works with no conftest. [runner] The untracked cache dir can
  dirty the runner's before/after tree comparison.
```
