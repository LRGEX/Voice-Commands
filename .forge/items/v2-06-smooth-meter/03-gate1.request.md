# Gate 1 request — item v2-06-smooth-meter (2026-12-05T21:23:17.106Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Input 2

### Investigator packet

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-06-smooth-meter/03-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 03)
