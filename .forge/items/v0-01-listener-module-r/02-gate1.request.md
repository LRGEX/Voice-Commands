# Gate 1 request — item v0-01-listener-module-r (2026-12-04T20:53:37.323Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v0-01-listener-module-r (re-run of v0-01-listener-module) · TIER 1 · KIND code · NEW-CODE true

SYMPTOM
not reproduced as a code defect: the escalation class is "builder diff touches forbidden path: CLAUDE.md".
MEASURED on a `git archive escalated/v0-01-listener-module` copy in %TEMP%:
  py -3 -m pytest -q   ->  "6 passed, 1 warning in 1.45s"  EXIT=0
  record diff vs dev (excluding .forge) = 11 paths, only CLAUDE.md is forbidden:
    M .gitignore  M CLAUDE.md  M discord_clip_voice.py  A listener.py  A requirements-dev.txt
    A tests/conftest.py  A tests/test_listener.py  A tests/fixtures/{make_fixtures.ps1,other,phrase,phrase_twice}.wav
Equivalence check, MEASURED: I ran the ORIGINAL `dev:discord_clip_voice.py` `main()` (fake RawInputStream replaying the
same WAVs) and the record `Listener` on all three fixtures — identical decisions:
  phrase.wav      old: "Clipped! (confidence 1.00)" keys=['alt+c'] | new: listening, triggered(1.0), stopped  keys=['alt+c']
  other.wav       old: no print, keys=[]                        | new: listening, stopped                    (text='that [unk]')
  phrase_twice    old: 1 Clipped + 1 "Heard it but ignored"      | new: triggered(1.0), ignored(reason='cooldown')
Vosk confidence for the TTS phrase = 1.0 (min per-word conf, text 'discord clip that') — well above 0.90, no threshold change needed.

ROOT CAUSE
Process violation, not a code fault (MEASURED). The record builder edited `CLAUDE.md` (record CLAUDE.md:11-12, the two
"Files" lines of gate-1 note 8 bullet 3, which the re-run item declares VOID), and nothing else is wrong.
Recognition decisions are preserved exactly, line for line:
  dev discord_clip_voice.py:46 vs listener.py:87  `KaldiRecognizer(model, 16000, json.dumps([PHRASE, "[unk]"]))` + SetWords(True):88
  dev :62 `conf >= MIN_CONFIDENCE and now - last_fire > COOLDOWN_SEC` == listener.py:109 `conf < min_confidence` -> ignore
        low-confidence, then :113 `now - last_fire <= cooldown_sec` -> ignore cooldown (same strictness, same order, confidence first)
  mic stream identical: dev :50 blocksize=8000 == listener.py:131 MIC_BLOCKSIZE=8000, 16000 Hz, int16, mono, device=MIC_DEVICE
Only new decision is the timed read `audio.get(timeout=READ_TIMEOUT=0.25)` (listener.py:97) — gate-1 note 2 required it.
  MEASURED: cannot drop audio (fires only when the queue is empty); stop latency 0.29 s, `alive=False`, events ['listening','stopped'].
Fixtures provenance MEASURED: rerunning the committed `tests/fixtures/make_fixtures.ps1` in the temp copy reproduced all three
WAVs BYTE-IDENTICAL (cmp clean), headers 16000 Hz / 1 ch / 2 bytes, 2.76 s / 2.86 s / 5.37 s.
PRE-FIX, MEASURED: dev HEAD 3e78a61 + the new tests -> "ImportError while loading conftest ... ModuleNotFoundError: No module
named 'listener'", EXIT=4, 0 tests collected (exactly what gate-1 note 1 accepted). The record branch cannot be the pre-fix: it is green.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- Re-apply ONLY the 11 non-`.forge` paths from 597ccd2 onto current dev; drop the CLAUDE.md hunk; do NOT merge or
  `git checkout` the escalated branch — `git diff dev escalated/v0-01-listener-module` also reports 15 `D .forge/...`
  paths (it was cut from 13c8d43), so a wholesale apply would delete the current item folders and dirty `.forge/`.
- Files: `listener.py` (new, the loop as measured), `discord_clip_voice.py` (thin wrapper: thread + event prints +
  Ctrl+C -> stop_event/join), `tests/conftest.py` (autouse guard: keyboard.press_and_release + sd.RawInputStream raise
  AssertionError; session `Model` fixture), `tests/test_listener.py`, `tests/fixtures/*`, `requirements-dev.txt`, `.gitignore`.
- REGRESSION: `test_ITEM01_REG_trigger_on_tts_phrase` in `tests/test_listener.py` (phrase -> exactly one triggered, sender
  called once with "alt+c"); RADIUS: the other 5 pins in the same file (unrelated, cooldown, low-confidence at 1.01,
  stop <2 s + `stopped` last, wrapper import starts no thread). Run: `py -3 -m pytest -q` from repo root.
- Must stay green: this is the ONLY suite (dev has no tests); pre-fix mode is the conftest ModuleNotFoundError above.
- Leave the proposed CLAUDE.md wording (record CLAUDE.md:11-12) in the result under "DOCS FOR ARCHITECT" — not in the commit.

ALTERNATIVES CONSIDERED
1. Keep the loop in `discord_clip_voice.py` and let the UI import that module. Rejected: the ledger "Architecture (user
   approved)" names `listener.py`/`app.py` as the app's modules, and the script's `main()` still opens the mic directly.
2. Callback/observer API instead of a `queue.Queue`. Rejected: the same decision says "queue only, no cross-thread calls"
   (Tk main thread), and a queue is the one seam the tray and window both need.
3. Keep the old script and parse its stdout from the UI. Rejected: no clean stop, no injectable sender, text parsing.

RISK / BLAST RADIUS
- `Start.bat` and the startup `.bat`/`.vbs` stay untouched and keep launching `discord_clip_voice.py`; nothing else in the
  repo calls `keyboard`/`sd` (git grep: only the old script). A user listener already running is unaffected until restart.
- Behaviour change accepted by gate-1 note 5: an exception inside the loop now prints "Error: ..." and exits 0, where the old
  script dumped a traceback with a non-zero exit. Everything else (prints, thresholds, grammar, model path, 8000-frame blocks) is identical.
- MUST NOT change: the recognition decisions, the grammar string, MIN_CONFIDENCE/COOLDOWN values, MODEL_PATH, the `.bat` files,
  `vosk-model-small-en-us-0.15/`. The injected-source path adds a daemon feeder thread; unused with the real mic (callback path).

QUESTION FOR ARCHITECT
Confirm PRE-FIX = dev HEAD `3e78a61` (the record branch cannot be the pre-fix: 6 tests pass there, measured) — i.e. do not
hand-set PRE-FIX to `escalated/v0-01-listener-module`?

## LESSONS PROPOSED
- [runner] An item escalated ONLY for a forbidden path has no code defect: measure the escalated branch's suite (here 6 passed) and that
  green result IS the answer that the re-run's PRE-FIX stays at the base branch.
- An escalated branch cut from an older dev commit makes `git diff dev <branch>` list the newer `.forge/...` files as `D` (15 here):
  re-apply the non-`.forge` paths only; a merge/checkout deletes the live item folders.
- `tests/fixtures/make_fixtures.ps1` reproduces the committed WAVs byte-for-byte (system TTS is deterministic) — fixtures can be
  re-derived and audited, not just trusted.
```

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-01-listener-module-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
