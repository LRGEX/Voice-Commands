## Q1 — Does it fix the item completely?

**Root cause (verified at pre-fix code, not the message).** The stream and the level unit were the same number: `MIC_BLOCKSIZE = 8000` (`listener.py:69`) was both the `sd.RawInputStream(blocksize=...)` argument (`listener.py:356` pre-fix) and the size of the chunk that got one `level` event (`frames += len(chunk)//2; if frames >= 1600: reset` — resets per 8000-frame chunk, so ~2/s). `window.py` drew `controller.level` straight into `bar.set()` (pre-fix `_render_meter`). PASS.

**Every path removed:**
- Only one `RawInputStream(...)` construction exists (`listener.py:_open_source`, :378) and it now passes `MIC_BLOCK_FRAMES = 1600`; `MIC_BLOCKSIZE = 8000` survives only as `RECOGNIZER_BYTES` (`listener.py:78`), so no second stream/read site can still emit 0.5 s levels.
- Only two meter draws exist (`window.py:445/450` → `_render_level` / `_render_settings_level`); both now go through the single smoothed `_render_meter` (:2469), keyed per meter (`level` / `level:settings`). No other `level_bar` writer.
- Levels are per full 3200-byte block, trailing partial shared with `level_tail` emits none (cap = 10/s of audio). PASS.

**Recognition untouched:** `_accept` is the old fire path verbatim (`continue`→`return`); grammar `json.dumps([*phrases, "[unk]"])`, `SetWords(True)`, `min(conf)`, cooldown, exact-text match and every event shape are unchanged in the diff. `AcceptWaveform` is only called with 16000-byte pieces (5 × 3200) and the `END_OF_AUDIO` remainder through the same `_accept`; a stop drops the tail exactly as gate note 3 allows (no `FinalResult` exists anywhere, so no observable result differs). The `audio_source` path feeds the same loop, so the rejoin is shared. PASS.

**Tests I ran** (real model/fixtures, real CTk, no mic/key):
- `py -3 -m pytest -q -rf tests/test_smooth_meter.py` → **19 passed** (includes `test_V2_06_LEVEL_REG_…`: 27 levels for phrase.wav, 20 for 2 s; 5 fixtures × {3200, 5000}-byte sources vs the 16000-byte reference with the REAL recognizer; blocksize kwargs; both meters).
- `py -3 -m pytest -q -rf tests/test_activity.py tests/test_listener.py tests/test_multi_command.py` → **41 passed**.
- `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_window.py` → **27 passed**.
- Per-tick cost measured myself: `median 1.984 ms, worst 4.383 ms over 60 repainting ticks` (budget median<10 / worst<50).
- Fail-before file read: before 9b43003 the REG test fails **6 == 27** (assertion, not a load error) — the level-per-mic-block defect exactly; after 3c9fcc5 it passes.

**Test-quality note.** The equivalence reference (`reference_run`) reproduces the pre-fix mic reading (consecutive 16000-byte slices) against the real `KaldiRecognizer`; it is not tautological because the same listener is driven with 3200- and 5000-byte sources, so the code must actually regroup, and boundaries+sha256+`Result()` JSON+fire events are compared. The recorder is a forwarder to the real recognizer, not a mock of it. The only `sd` fake is the allow-list kwargs recorder, and it is substantive (asserts blocksize 1600, samplerate/dtype/channels/device, and that the callback only queues bytes) — not an accept-anything fake. Gap worth knowing: the REG test alone would not catch reverting the *stream* blocksize; the separate blocksize test does, so the pair covers both halves. Several new tests are pins that pass pre-fix (short tail, off-at-once, no timer chain, tick budget) — expected, not fake regressions.

## Q2 — Does it introduce anything?

Nothing blocking or major. Scope = `listener.py`, `window.py`, one new test file; no deps, no deleted/weakened tests, no `.forge/`/`CLAUDE.md` edits, no real mic/key/install.

- **minor** — stale comments after the split: `listener.py:91` says `input_level` "costs 0.54 ms per 8000-frame chunk" although the caller now passes 3200-byte blocks; `tests/test_listener.py:22,26-27`, `tests/app_helpers.py:28`, `tests/test_activity.py:170` still call 16000 bytes "what the mic callback delivers / the mic block".
- **minor** — `CLAUDE.md:17` still reads "≤ 10/s; ~2/s with the real mic's 0.5 s blocks". Expected (builder is forbidden to edit it); the Architect must apply the builder's DOCS wording.
- **minor (nit)** — the cited installed `sounddevice.py` ranges are ~2 lines off (blocksize text at :1635, buffering note at :1646 in 0.5.6). The semantics cited are correct.
- Residual risk, not a finding: MME at `blocksize=1600` needs the Architect's real-mic ear test; rollback is `MIC_BLOCK_FRAMES = MIC_BLOCKSIZE` as documented.

## LESSONS PROPOSED
- L49's "The real mic delivers 0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s" is now false: since v2-06 the stream block is the *level* unit (1600 frames) and 5 are rejoined into the recognizer's 8000-frame chunk; update L49 to name `MIC_BLOCK_FRAMES` vs `MIC_BLOCKSIZE`.
- Keep a test seam's clock injectable without `raising=False` on a name the module must define: a missing `_meter_clock` makes the fall assertion use the real clock and fail confusingly instead of failing at the seam.

VERDICT: ACCEPT
