Gate 1 check for v2-06-smooth-meter:

- **Evidence:** Two separate investigators found the same root cause, and I confirmed it in the code. The mic stream opens at `blocksize=MIC_BLOCKSIZE` (8000 frames, `listener.py:356`). The loop emits one `level` event per whole 0.5 s chunk (`listener.py:292-299`).
- **Recognition:** Both investigators measured that the rejoin is equivalent. All 5 fixtures gave byte-identical `AcceptWaveform` input with the same chunk boundaries and the same `Result()` JSON. The short final chunk still goes to the recognizer as it does today.
- **Plan:** The plan stays inside the item's scope and design. No re-scope is needed.
- **Rate limit:** The plan emits full level blocks only. A trailing partial block would give 28 events on `phrase.wav` and break `tests/test_activity.py:127`.
- **Fall smoothing:** The plan adds no new timer. The fall runs on the existing 100 ms drain at a measured 1.77 ms per tick.
- **Open risk:** The investigators could not measure the real-mic MME behaviour at a 1600-frame block. The ear test after the build covers it, and the rollback is one constant.

APPROVE — drain-only fall, no new timer chain; investigator 1's constants (TAU 0.08 s, snap below 0.005).
Notes for the builder:
1. Use the existing 100 ms drain for the fall. Add no 50 ms meter chain. Keep the pending `after` job count at the measured baseline of 3.
2. Use `TAU = 0.08 s` and snap when the gap is below 0.005. Key the cache on the rounded drawn value, so each step of a fall repaints and a settled meter is a cache hit.
3. Keep the level tail and the rejoin buffer as two separate buffers. Emit level events for full 3200-byte blocks only. Call `AcceptWaveform` only with complete 16000-byte chunks. At `END_OF_AUDIO`, flush the partial rejoin buffer through the shared `_accept` path, then break. On `stop_event`, drop the partial buffer. Today a stop also drops all unprocessed audio.
4. Move the fire path (`listener.py:300-320`) into `_accept` with no logic change. Keep the grammar, the confidence check, the cooldown, the exact-text match and the event shapes unchanged.
5. Write the equivalence test against the REAL `KaldiRecognizer` through a forwarding wrapper. Compare the byte chunks, the boundaries, the `Result()` JSON and the fire/ignore events for every fixture WAV.
6. Cite the installed `sounddevice.py` lines for the `blocksize` semantics in the result.
7. Put the new CLAUDE.md wording ("~10/s, 0.1 s blocks") under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.
8. After the build, run `py -3 build_exe.py` and the exe `--self-test`, and paste the RESULT line. The Architect does the real-mic ear test before install. Rollback = `MIC_BLOCKSIZE` back to 8000.

Recommendation: Run the builder with the approved plan, then do the real-mic ear test before the v2.1 install.
