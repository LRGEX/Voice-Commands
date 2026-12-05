All green. Final state: full suite 283 passed / 2 skipped, tree clean, one commit.

## What changed
- **`listener.py`** — the mic stream now opens with `MIC_BLOCK_FRAMES = LEVEL_FRAMES = 1600` (0.1 s); `MIC_BLOCKSIZE = 8000` stays the *recognizer* chunk. `run()` keeps **two separate buffers**: a level tail that emits one `{"type":"level","rms"}` per **full** 3200-byte block (partial tail emits none — `test_activity.py:127` pins `<= 10*seconds`), and a rejoin buffer that calls `AcceptWaveform` only with complete **16000-byte** chunks; at `END_OF_AUDIO` the short tail goes through the same path, then break. The fire path moved verbatim into `_accept()` (grammar/confidence/cooldown/exact-text/event shapes untouched). The `audio_source` path feeds the same queue, so tests cover it. Docstrings updated.
- **`window.py`** — per-meter fast rise / slow fall: `METER_TAU = 0.08 s`, snap below `METER_SNAP = 0.005`, clock seam `_meter_clock = time.monotonic`, state in `self._meter_state`. Drawn value is the cache key (each fall step repaints, a settled meter is a cache hit). Not listening → "off" + reset at once. **No new timer chain** (existing 100 ms drain only).
- **`tests/test_smooth_meter.py`** — 19 tests (1 labelled `V2_06_LEVEL_REG`): equivalence vs a real `KaldiRecognizer` forwarding wrapper for 5 fixtures × 2 source chunk sizes, per-block RMS, short tail (8320 B + still fires), allow-list `sd.RawInputStream` kwargs (`blocksize=1600`, samplerate/dtype/channels/device, tiny callback), rise/fall on BOTH meters, "off" at once, no extra `after` jobs, per-tick cost.

## Test radius
- `py -3 -m pytest -q -rf tests/test_smooth_meter.py -k V2_06_LEVEL_REG` → **1 passed**; on the pre-fix tree it fails by assertion `6 == 27` (runner's fail-before).
- `py -3 -m pytest -q -rf tests/test_smooth_meter.py` → **19 passed**.
- `py -3 -m pytest -q -rf` (full) → **283 passed, 2 skipped, exit 0** (232.98 s).
  - Two earlier full runs had flakes: `test_mic_picker.py::test_refresh_rereads_the_device_list_off_the_tk_thread` (168 ms vs a 100 ms budget) and `test_app.py::test_the_app_bridge_queues_every_tray_click_ITEM05_REG`. Both pass in isolation here, and on a `git archive HEAD` copy of the **pre-fix** commit the refresh test failed the same assertion at 105 ms and `test_app` failed with `TclError: can't destroy ... application has been destroyed` → pre-existing/environmental, not this change. No existing test was edited.
- Measured: one repainting meter tick **median 1.945 ms / worst 6.077 ms** over 60 ticks; hidden/other tab → zero meter polls and only the single 100 ms drain job (`after` calls recorded).
- `sounddevice` 0.5.6 `sounddevice.py:1633-1642` ("the number of frames passed to the stream callback function"), callback byte build `:845-852`; the non-zero-blocksize host-buffering note `:1644-1652` is the real-mic risk — rollback is one constant.

## AFTER-BUILD
`py -3 build_exe.py` → 177 MB, and `dist\VoiceCommands\VoiceCommands.exe --self-test --report …` → `RESULT: ok` (exit 0; imports, settings, model, grammar 1+[unk], devices, tk, tray, autostart all OK).

## DOCS FOR ARCHITECT
`CLAUDE.md` line 17, replace: `live mic level meter (listener \`level\` events, stdlib RMS, ≤ 10/s; ~2/s with the real mic's 0.5 s blocks)` → `live mic level meter (listener \`level\` events, stdlib RMS, ~10/s = one per 0.1 s block; the bar rises at once and decays over ~0.4 s, and the recognizer still receives the same 0.5 s chunks)`.

## LESSONS PROPOSED
- A mic-block change must keep the recognizer's chunk bytes *and* boundaries: prove it by wrapping the REAL `KaldiRecognizer`, hashing every `AcceptWaveform` payload and keeping every `Result()` JSON, then diffing against the pre-change reading — measured identical for all 5 fixtures at two source chunk sizes (v2-06).
- The `level` contract's rate bound is `tests/test_activity.py:127` (`<= 10*seconds`): `phrase.wav` has 27.6 blocks, so a trailing partial 0.1 s block (28 events) breaks it — emit per FULL 1600-frame block only (v2-06).
- A regression test that feeds the fix's own new chunk size passes pre-fix for the wrong reason (`phrase.wav` at 3200-byte chunks already gave 27 levels); it must feed the OLD contract's chunk size (16000 B, 6 events) to fail before (v2-06).

REGRESSION: test_V2_06_LEVEL_REG_one_level_event_per_100ms_block
REGRESSION-CMD: py -3 -m pytest -q tests/test_smooth_meter.py -k V2_06_LEVEL_REG
DONE 3c9fcc5
