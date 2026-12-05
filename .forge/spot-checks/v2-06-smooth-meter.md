# Spot check — v2-06-smooth-meter (risk: high → Architect check, 2026-12-06)

Order: symptom → actual diff 9b43003..a8e5c6a (listener.py +98/-42, window.py +38, tests) → own mutation → packets.

- Recognition path: `_accept` is the old fire path verbatim (`continue` → `return`). The stream opens with
  `blocksize=MIC_BLOCK_FRAMES` (1600); level per FULL 3200-byte block; recognizer gets only 16000-byte pieces; the
  END_OF_AUDIO tail is fed as before; a stop (real mic) feeds no tail, as before. Chunk alignment starts at stream
  start in both versions → byte-identical recognizer input for the real mic.
- Own mutation (temp worktree at a8e5c6a, printed "applied: 1"): `RECOGNIZER_BYTES = LEVEL_BYTES * 4` (12800) →
  `test_the_recognizer_gets_identical_bytes_and_boundaries[*]` FAIL for every fixture and both source chunk sizes.
- Window cost: builder measured one repainting meter tick median 1.9 ms / worst 6.1 ms; hidden/other tab = no meter
  poll (only the 100 ms drain job).
- Scope: listener.py, window.py, tests (+ a test_app.py fix for CTk's mainloop prelude) — inside the item.
- Leaks: none. Side finding (11-auditor): `test_mic_picker.py` Refresh-click 100 ms budget is load-dependent (4/5
  failures on 9b43003) → backlog / v2-09.
