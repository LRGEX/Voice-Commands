Done. Re-applied only the 10 allowed paths from `597ccd2`, dropped the `CLAUDE.md` hunk, one commit.

**What changed**
- `listener.py` (new) — recognition loop moved as-is: same `MODEL_PATH`, grammar `json.dumps([PHRASE, "[unk]"])`, `SetWords(True)`, 16000 Hz / int16 / mono / blocksize 8000, min-of-word-`conf`, strict `now - last_fire > COOLDOWN_SEC`, confidence checked before cooldown. Seams only: injected key sender (default `keyboard.press_and_release`), injectable audio source (default `sd.RawInputStream`), plain-dict events on a `queue.Queue` (`listening`/`triggered`/`ignored`/`error`/`stopped`), `threading.Event` stop. One read path: mic callback and test feeder both `put` into the same queue; loop reads only `get(timeout=READ_TIMEOUT=0.25)` (gate-1 note 4).
- `discord_clip_voice.py` — thin wrapper: thread + identical console prints + Ctrl+C → stop/join. `Start.bat` and startup `.bat`/`.vbs` untouched.
- `tests/conftest.py` — autouse guard makes real `keyboard.press_and_release` / `sd.RawInputStream` raise `AssertionError`; session `Model` fixture.
- `tests/test_listener.py`, `tests/fixtures/{make_fixtures.ps1,phrase,other,phrase_twice}.wav`, `requirements-dev.txt`, `.gitignore` (`.pytest_cache/`).

**Measurements**
- Vosk confidence on the TTS phrase = **1.0** (min per-word; text `discord clip that`) → well above 0.90, no threshold change. `other.wav` → `that [unk]`. `phrase_twice.wav` → 2 Results (cooldown path real).
- `make_fixtures.ps1` re-run from a temp copy reproduced all three WAVs **byte-identical** (`cmp` clean).
- `git status` after commit: no `CLAUDE.md` change, no `.forge/` change (`git diff dev --name-status` = `.gitignore`, `discord_clip_voice.py` modified; the 8 new files).

**Test radius** — `py -3 -m pytest -q` → **6 passed** (EXIT=0); `py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG` → **1 passed, 5 deselected** (EXIT=0). Pre-fix stays dev HEAD `3e78a61` per Gate 1 note 1 (`ModuleNotFoundError: listener` at conftest load, EXIT=4) — not hand-run.

**DOCS FOR ARCHITECT** (not committed; `CLAUDE.md` "## Files", replace the first line)
```
- `listener.py`: the listener (recognition loop). Settings at the top: PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC, MODEL_PATH, MIC_DEVICE. Runs on a worker thread, reports events on a `queue.Queue`, stops via a `threading.Event`.
- `discord_clip_voice.py`: thin console wrapper — runs `listener.py` on a thread and prints its events. This is what Start.bat launches.
```

## LESSONS PROPOSED
- `[runner]` Re-running an item escalated only for a forbidden path needs no code change: measure the branch's suite, then re-apply just the allowed paths (here 10 of 11) and drop the forbidden hunk.
- `git diff dev <cut-branch>` lists newer `.forge/items/...` as `D` when the branch was cut from an older dev commit: path-level re-apply, never merge/checkout.

REGRESSION: test_ITEM01_REG_trigger_on_tts_phrase
REGRESSION-CMD: py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG
DONE ca3e0b3
