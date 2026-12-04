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
