## ITEM / TIER
v2-06 Smooth live level meter · TIER 2 · KIND code · risk high

## SYMPTOM
Measured, in a temp-dir probe against the real model + real WAV fixtures (scratch files in `%TEMP%\vcv-v206`, nothing written to the repo):
- `phrase.wav` (2.76 s) through the current `Listener`: **6 `level` events = 2.2/s**, and the recognizer receives 6 chunks `[16000,16000,16000,16000,16000,8320]` bytes. Cause: `RawInputStream(blocksize=MIC_BLOCKSIZE=8000)` (`listener.py:69`, `:356`) → one chunk per 0.5 s; the level is computed on the whole chunk (`listener.py:292-299`). The window only repaints what arrived (`window.py:436-441`, `_render_meter` `:2465-2481`), so the bar jumps twice a second.

## ROOT CAUSE
**MEASURED** — the meter's data resolution is the *mic block*, which is also the recognizer block, and the whole chunk is the level's unit:
- `listener.py:296-299`: `if frames >= LEVEL_FRAMES: … {"rms": input_level(chunk)}` — one level per chunk, RMS over the **entire** chunk (8000 frames = 0.5 s), not per 0.1 s.
- `listener.py:356-360`: `_open_source` opens the stream at `blocksize=MIC_BLOCKSIZE` (8000), the callback is `audio.put(bytes(indata))`, so a 0.1 s level is impossible from the current stream.
- `window.py:2465-2481`: no smoothing at all — `bar.set(level)` straight from `controller.level`, cache key `round(level,4)`.
- No coupling problem: the same `audio` queue feeds both `_IterableSource` and the mic (`listener.py:277`, `:284-289`), so a rejoin in the loop covers both paths.
- End-of-source today: the short final chunk **is** passed to `AcceptWaveform` as-is (measured last-chunk lengths 8320 / 11520 / 2560 / 11840 / 5920 bytes) and its endpoint result is processed — that behaviour must be kept.
- Cap: `queue.Queue()` default `maxsize=0` = unbounded → `events.put` never blocks (docs: "If maxsize is <= 0, the queue size is infinite"); `controller.py:93` is unbounded too. **MEASURED** by inspection, non-blocking by contract.
- sounddevice semantics cited: `sounddevice.py:1634-1642` ("the number of frames passed to the stream callback") and `:845-852` (the CFFI callback builds `bytes = frames*channels*samplesize` from what PortAudio passes).

**MEASURED equivalence of the proposed rejoin** (`probe3.py`): for all 5 fixture WAVs, source at 3200-byte blocks → level per 1600-frame block → rejoin into 16000-byte chunks → partial flush, gives `(len, sha256)`-identical `AcceptWaveform` sequences **and identical `Result()` JSON per endpoint** versus today's 16000-byte reading (`chunks identical=True results identical=True` ×5, endpoints 1/1/0/2/1).

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
- `listener.py` constants: keep `MIC_BLOCKSIZE = 8000` as the **recognizer** chunk; add `MIC_BLOCK_FRAMES = LEVEL_FRAMES` (1600) + byte helpers (`LEVEL_BYTES=3200`, `MIC_CHUNK_BYTES=16000`); `_open_source` (`:356`) opens the stream with `blocksize=MIC_BLOCK_FRAMES`; callback unchanged.
- Loop (`:283-325`): per incoming chunk, complete 3200-byte **level blocks** and `events.put({"type":"level","rms":input_level(block)})` for each **full** block (a trailing partial block emits none — measured: emitting it gives 28 events on `phrase.wav`, which breaks `tests/test_activity.py:127` `<= 10*2.76 = 27.6`); append bytes to a rejoin buffer and call `AcceptWaveform` only with complete 16000-byte chunks; on `END_OF_AUDIO`, flush a partial buffer through the **same** accept path, then break. Move `:300-325` verbatim into one `_accept(rec, chunk, by_phrase, last_fire)` helper so both call sites share the fire path.
- `window.py`: per-meter smoothed value keyed by the existing cache keys (`"level"`, `"level:settings"`) + a `_meter_clock` seam (`time.monotonic`); in `_render_meter` (`:2465`): `_listening` false → off at once (reset state); target ≥ drawn → draw target immediately; else `drawn = target + (drawn-target)*exp(-dt/0.1)` with a snap at `<5e-4`; cache key = the rounded **drawn** value (so a fall repaints, and a settled meter costs a cache hit: measured 0.004 ms).
- No new timer chain: tick on the existing 100 ms drain (measured per-tick cost 1.79 ms median / 5.78 ms max, ~1.8 % of the main thread; a 50 ms chain would cost ~3.6 %). Both meters go through the one `_build_meter`/`_render_meter` pair (`:700`, `:2451`, `:2462`).
- REGRESSION tests (new file, module-level imports must be **pre-existing** names only, L18): `tests/test_smooth_meter.py`
  `test_V2_06_LEVEL_REG_one_level_per_mic_block` (phrase.wav → ~27 events, today 6), `test_the_recognizer_gets_identical_chunks_and_results` (reference mini-loop at 16000-byte chunks + wrapping the REAL `KaldiRecognizer`, compare bytes/len/`Result()` per fixture), `test_each_level_is_the_rms_of_its_own_block`, `test_the_short_final_block_reaches_the_recognizer`, `test_the_mic_stream_opens_with_a_1600_frame_block` (allow-list `sd` fake: `blocksize==1600`, samplerate/dtype/channels/device unchanged, recognizer still sees 16000-byte chunks), and window: `test_the_meter_rises_at_once_and_falls_within_400_ms` (`monkeypatch.setattr(window,"_meter_clock",fake,raising=False)` — pre-fix that is an assertion failure, not an attribute error), `test_both_meters_smooth`, `test_the_meter_shows_off_at_once_when_listening_stops`, `test_no_meter_jobs_while_hidden_or_on_the_commands_tab` (pending `after info` id set unchanged; measured baseline 3 jobs).
  Run: `py -3 -m pytest -q -rf tests/test_smooth_meter.py`; full: `py -3 -m pytest -q`.
- Must stay green unchanged: `tests/test_activity.py`, `tests/test_settings_tab.py`, `tests/test_listener.py`, `tests/test_multi_command.py`, `tests/test_mic_picker.py` (`Recorder(**kwargs)` at `:175`, `:462`), `tests/test_settings.py:340`, `tests/test_window.py`, `tests/test_ui_shell.py`. (Baseline measured now: `tests/test_activity.py + tests/test_settings_tab.py` → 33 passed.)

## ALTERNATIVES CONSIDERED
1. Pass 1600-frame chunks straight to `AcceptWaveform` (no rejoin) — rejected: changes the recognizer's chunk boundaries; recognition is frozen (the equivalence proof exists precisely to forbid it).
2. Keep blocksize 8000 and interpolate/park the bar over the 0.5 s chunk — rejected: shows the past up to 0.5 s with a new timer chain; the user asked to see his voice *now*.
3. A second 1600-frame stream for the meter only — rejected: two streams on one MME device, double mic access, and the meter would not show the audio the recognizer hears.

## RISK / BLAST RADIUS
- Recognition is provably unchanged **on fixtures**; the real-mic risk is not measurable here: MME at a 1600-frame block may add host buffering (`sounddevice.py:1644-1652` note) and, if the driver cannot keep up, drop input → different recognition. Needs the Architect/user's ear test; rollback = one constant (`blocksize` back to 8000) plus the interpolating meter.
- Level *values* change (0.1 s RMS instead of 0.5 s): `LEVEL_HOT` and the dB cell follow the smoothed value; `controller.level` semantics (latest, ≤10/s) and the `{"type":"level","rms"}` shape must NOT change (`controller.py:673-677`, `:745`).
- Must NOT change: grammar/confidence/cooldown/exact-text match/fire path, the 8000-frame recognizer chunk, the "one result per endpoint" order (the flush path must process a `True` result exactly like today), and the idle drain cost.
- Docs drift for the Architect: `CLAUDE.md` says "~2/s with the real mic's 0.5 s blocks" (and `listener.py:73-77`, docstring `:229-232`).

## QUESTION FOR ARCHITECT
Decay at 10 fps (existing drain, measured 1.79 ms median per tick, zero new chain) or a 50 ms meter-only chain (smoother fall, measured ~3.6 % of the main thread while visible — the user already finds the window sluggish)? I recommend the drain-only version.

## LESSONS PROPOSED
- The level/window contract is "latest level as data": extra `level` events are free (unbounded queue, no notify, `controller.py:644-646`), but their *rate* bound is pinned by `tests/test_activity.py:127` (`<= 10 * seconds`); a trailing partial block is the difference between 27 and 28 events on `phrase.wav` — count frames before adding an emission. (v2-06)
- A quicker tick than the 100 ms drain costs measurably: one meter tick = 1.79 ms median / 5.78 ms max, cache-hit idle drain = 0.004 ms (measured on a real withdrawn CTk window). Quote these instead of guessing. (v2-06)
- The whole equivalence of a "rejoin" change can be proven offline: wrap the real `KaldiRecognizer`, record `(len, sha256)` per `AcceptWaveform` and the JSON of every `Result()`, and diff two runs. Vosk's results are endpoint-driven, so equal bytes+boundaries+call order ⇒ equal behaviour. (v2-06)
