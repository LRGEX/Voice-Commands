**What changed** (one commit, `597ccd2`)

| file | why |
|---|---|
| `listener.py` (new) | the loop moved as-is from `discord_clip_voice.py:27–68`: same `MODEL_PATH`, `json.dumps([PHRASE, "[unk]"])`, `SetWords(True)`, 16000/int16/mono/blocksize 8000, min-of-`conf` ≥ 0.90, strict `now - last_fire > COOLDOWN_SEC`, `Result()` only on an endpoint (no `FinalResult`). Seams only: injected `send_key` and `audio_source`, events on a `queue.Queue`, `threading.Event` stop. One behavioural edit: the read is timed (`audio.get(timeout=0.25)`) — required by the stop seam; a timeout drops no audio. The ignore branch is split into the equivalent confidence-first / cooldown-second guards; an exception ends the loop with an `error` event then `stopped`. |
| `discord_clip_voice.py` | thin wrapper: `Listener` on a thread, main thread prints the same three lines (+ `Error: …`), Ctrl+C sets the stop event and joins. Nothing at import. |
| `tests/test_listener.py`, `tests/conftest.py` | 6 tests vs the REAL model; autouse guard makes a real keypress / the real mic a hard failure (and asserts afterwards that neither was reached, so a swallowed exception can't hide it). |
| `tests/fixtures/{make_fixtures.ps1,phrase.wav,other.wav,phrase_twice.wav}` | Zira TTS, 16 kHz mono int16 + trailing silence. |
| `.gitignore`, `requirements-dev.txt`, `CLAUDE.md` (2 lines) | housekeeping allowed by Gate 1 note 8. |

Gate 1 notes 2 and 7 are implemented as required: one read path (`get(timeout=…)` on a queue, every source puts into it) — the stop test uses a source that never delivers a chunk, so `stopped` + the 2 s bound can only come from the timed read; measured in a temp copy that the same test with an untimed `get()` leaves the thread alive (True).

**Test radius**
- `py -3 -m pytest -q` → **6 passed**, exit 0 (1.55 s; the pre-existing suite was empty — `pytest` on the pre-fix tree exits 5, no tests).
- `py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG` → **1 passed, 5 deselected**, exit 0.
- manual, uncommitted: wrapper output with a fake listener reproduces today's three lines + `Error:` path; `py -3 -c "import discord_clip_voice"` starts no thread (also pinned by `test_wrapper_module_import_starts_nothing`).

**Measured confidence (real model, TTS fixture):** `discord clip that` → exactly one Result, all 3 word confs **1.0** (min 1.0 ≥ 0.90 → threshold unchanged). So test (d) raises the threshold to **1.01**; 0.95–0.99 would pass and prove nothing. Unrelated sentence → `text='that [unk]'` (strict full-text check is load-bearing). phrase+silence+phrase → exactly 2 Results.

**Docs cited:** System.Speech `SetOutputToWaveFile` + `SpeechAudioFormatInfo` (learn.microsoft.com, in `make_fixtures.ps1`); the installed vosk package `C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\vosk\__init__.py` (in `listener.py`'s docstring) for `Model`/`KaldiRecognizer`/`SetWords`/`AcceptWaveform`/`Result`.

## LESSONS PROPOSED
- A `-k` regression filter matches the test NAME, not its docstring: put the `…_REG` token in the function name or `-k` selects nothing (exit 5) — hit here in `tests/test_listener.py`.
- `SetOutputToWaveFile` writes a 46-byte header (extra chunk before `data`), so appending silence by hand-editing offsets is wrong: put the silence in the SSML (`<break time='1500ms'/>`) and let the `wave` module read the file.

REGRESSION: test_ITEM01_REG_trigger_on_tts_phrase
REGRESSION-CMD: py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG
DONE 597ccd2
