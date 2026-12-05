## ITEM / TIER
v2-06 Smooth live level meter · TIER 2 · KIND code · risk high · hard.

## SYMPTOM
Measured, not a defect. Probe in `%TEMP%\vcv-v206b` (nothing written to the repo), real model + real WAV fixtures:
`phrase.wav` (44160 frames = 2.76 s) through the current `Listener`: **6 `level` events (2.17/s)**, values `[0.119, 0.088, 0.042, 0, 0, 0]`; recognizer gets 6 calls `[16000×5, 8320]` bytes (`other.wav`: 6 levels, last call 11520 B). Cause confirmed below.

## ROOT CAUSE
**MEASURED** — one level per *mic block*, and the mic block is the recognizer block:
- `listener.py:296-299`: `if frames >= LEVEL_FRAMES: … {"rms": input_level(chunk)}` — RMS over the **whole** chunk (8000 frames = 0.5 s), so 2/s.
- `listener.py:356-360`: `sd.RawInputStream(…, blocksize=MIC_BLOCKSIZE=8000, …)`, callback `audio.put(bytes(indata))` — a 0.1 s level cannot come from this stream.
- `window.py:2465-2481`: `bar.set(level)` straight from `controller.level`; cache key `round(level,4)`, no smoothing → the bar is a 0.5 s staircase.

**MEASURED — the proposed rejoin is exactly equivalent** (real `KaldiRecognizer` wrapped, per-call `(len, sha256)` + every `Result()` JSON): source at 3200-byte blocks → level per 1600-frame block → rejoin to 16000 B → partial flush at EOF gives `identical chunks: True, identical results: True` for all 5 fixtures (`phrase, other, phrase_b, phrase_then_b, phrase_twice`; last call lengths 8320/11520/2560/5920/11840 — the short tail is passed through as today).

**MEASURED — 0.1 s blocks keep the existing assertions green**: `phrase.wav` has 27 full 1600-frame blocks (tail 960 frames / 1920 B), per-block RMS max 0.194, min 0.000 → `tests/test_activity.py:115-131` (`<= 10*2.76 = 27.6`, `max>0.05`, `min<0.01`) still passes. Emitting a **trailing partial** block would give 28 > 27.6 and break it → full blocks only.

**MEASURED — window cost** (real withdrawn CTk window, 60 ticks): `_render_level` median **1.771 ms**, max **3.578 ms**; cache-hit drain median **0.0012 ms**; pending `after` jobs = **3** whether visible/Activity, Commands tab, or hidden (no meter chain exists today).

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
- `listener.py` constants: `MIC_BLOCKSIZE = 1600` (stream callback), `LEVEL_FRAMES = 1600` (0.1 s level block), `RECOGNIZER_FRAMES = 8000` (rejoin target, unchanged); byte helpers 3200 / 16000. `_open_source` (`:356`) opens at `blocksize=MIC_BLOCKSIZE`; callback untouched.
- Loop (`:283-325`): split each incoming chunk into full 3200-byte level blocks (carry an odd tail to the next chunk), `events.put({"type":"level","rms":input_level(block)})` per full block; append the same bytes to a rejoin buffer and call `AcceptWaveform` only on complete 16000-byte chunks; at `END_OF_AUDIO` flush a partial buffer through the **same** path, then break. Move `:300-325` verbatim into `_accept(...)` so both call sites share the fire path; update the docstrings at `:73-77`, `:229-232`. The `audio_source` path uses that same loop (it already feeds the same `audio` queue, `:277`, `:284-289`). `events.put` on the unbounded `queue.Queue()` (`controller.py` too) never blocks — **MEASURED** by construction (maxsize 0).
- `window.py`: per-meter drawn value + monotonic seam `_meter_clock = time.monotonic`; in `_render_meter` (`:2465`): not listening → off + reset; target ≥ drawn → draw target at once; else `drawn = target + (drawn-target)*exp(-dt/TAU)` with `TAU = 0.08 s` and snap when the gap `< 0.005` (settles in ~0.37 s = 4 ticks at the existing 100 ms drain, **no new timer chain** — recommended; a visible-only 50 ms chain would cost ~2× the measured 1.77 ms/tick ≈ 3.5 % of the main thread). Cache key = rounded **drawn** value so a fall repaints and a settled meter is a cache hit.
- REGRESSION `tests/test_smooth_meter.py` (module-level imports: pre-existing names only, L18; `_meter_clock` via `monkeypatch.setattr(…, raising=False)`; numbers from the spec, not the constant under test): `test_V2_06_LEVEL_REG_one_level_per_1600_frames` (`phrase.wav` → 27; a 32000-frame truncation → 20; today 6 → **fails before**), `test_each_level_is_the_rms_of_its_own_block`, `test_the_recognizer_gets_identical_bytes_and_boundaries` (recording proxy via `monkeypatch.setattr(listener, "KaldiRecognizer", …)`, compare against a 16000-byte reference reading), `test_the_short_final_block_reaches_the_recognizer` (last call 8320 B + the phrase still fires), `test_the_mic_stream_opens_with_a_1600_frame_block` (allow-list `sd.RawInputStream` fake, as `tests/test_mic_picker.py:171`; blocksize 1600, samplerate/dtype/channels/device unchanged), `test_the_meter_rises_at_once_and_falls_within_400_ms` (both meters; pre-fix draws 0.2 on the first tick → **fails before**), `test_the_meter_is_off_at_once_when_listening_stops`, `test_no_meter_jobs_while_hidden_or_on_another_tab` (baseline: 3 pending `after` jobs), `test_the_meter_tick_costs_under_the_budget` (median < 10 ms, max < 50 ms; measured 1.77/3.58).
  Run: `py -3 -m pytest -q -rf tests/test_smooth_meter.py`; full `py -3 -m pytest -q`.
- Must stay green unchanged: `test_activity.py`, `test_settings_tab.py`, `test_listener.py`, `test_multi_command.py`, `test_mic_picker.py`, `test_settings.py`, `test_window.py`, `test_controller.py`. No existing test should need editing: every meter assertion (`test_activity.py:309-327`, `:339-354`; `test_settings_tab.py:240-258`) is a **rise** or "off", which fast-rise draws exactly; the `Recorder(**kwargs)` fakes accept a new blocksize. Only docs drift: `CLAUDE.md` ("~2/s … 0.5 s blocks") and the listener docstrings → "~10/s, 0.1 s blocks".

## ALTERNATIVES CONSIDERED
1. Feed the 1600-frame blocks straight to `AcceptWaveform` — rejected: changes the recognizer's chunk boundaries; recognition is frozen, and the equivalence proof exists precisely to forbid it.
2. Keep `blocksize=8000` and interpolate/decay the bar over each 0.5 s chunk — rejected: shows up to 0.5 s of the past; the user wants to see his voice *now*.
3. A second 1600-frame stream (or a visible-only 50 ms meter chain) — rejected for now: double mic access on one MME device / measured ~3.5 % main-thread cost while visible (user already finds the window sluggish) for a fall that is already 4 ticks with `TAU=0.08 s`.

## RISK / BLAST RADIUS
- Real-mic risk is **not measurable here**: MME at a 1600-frame block may add host buffering (`sounddevice.py:1633-1652` note) or, if the driver cannot keep up, drop input → different recognition. Needs the Architect/user's ear test after the build; rollback = `MIC_BLOCKSIZE` back to 8000 plus the interpolating meter.
- Level *values* change (0.1 s RMS instead of 0.5 s); `LEVEL_HOT` and the dB cell follow the smoothed value. The `{"type":"level","rms"}` shape, `controller.level` (latest, ≤10/s), and the no-notify rule (`controller.py:644-646`, `:673-677`) must NOT change.
- Must NOT change: grammar/confidence/cooldown/exact-text match/fire path, the 8000-frame recognizer chunk and its call order, the short-tail flush handling, the idle drain cost, the pending-`after` count.

## QUESTION FOR ARCHITECT
Drain-only fall (10 fps, `TAU=0.08 s`, **0** new timers, measured 1.77 ms/tick) — recommended — or a visible-only 50 ms meter chain (~3.5 % of the main thread) for a visually smoother decay?

## LESSONS PROPOSED
- The level contract's *rate* bound is pinned by `tests/test_activity.py:127` (`<= 10 * seconds`): `phrase.wav` has 27.6 blocks, so emitting a trailing partial 0.1 s block (28) breaks it — count full 1600-frame blocks only. (v2-06)
- A "rejoin" change's equivalence is provable offline: wrap the real `KaldiRecognizer` (monkeypatch `listener.KaldiRecognizer`), hash every `AcceptWaveform` payload and keep every `Result()` JSON, and diff against a reference mini-loop. Equal bytes+boundaries+call order ⇒ equal behaviour. (v2-06)
- Measured on a real withdrawn CTk window: one meter `_render_meter` tick = 1.77 ms median / 3.58 ms max, a cache-hit drain = 0.001 ms, and there are exactly 3 pending `after` jobs in any visibility/tab state. Quote these instead of guessing a timer budget. (v2-06)
