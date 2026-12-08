What changed
- `listener.py` — production default `silence_threshold=None` now drives an adaptive, run-local noise-floor tracker on the 0.1 s RMS blocks: seed `min(max(rms, MIN_FLOOR), 0.02)`, fast downward EMA (0.5) that ignores digital gaps below 0.0016, upward rate-limited to 0.00004 RMS/block (≈0.0004/s, ~20–25 s), threshold `min(0.05, max(0.004, floor*2.5))`. An explicit numeric threshold keeps the exact old fixed behaviour; `SILENCE_RMS_THRESHOLD` stays exported.
- `window.py` — added the BACKUP card at row 2 (ABOUT → row 3): Export…/Import… side-by-side in an inner row with `SURFACE_2`/`SURFACE_3` styling, subtitle, and `settings_notice_label` beneath. ABOUT is back to its 4-row layout. All public attributes, click handlers and dialog seams unchanged.
- `tests/test_settings_tab.py` — card order updated to MICROPHONE → GENERAL → BACKUP → ABOUT.
- `tests/test_v33_polish.py` (new) — adaptive quiet-mic and noisy-mic behaviour, explicit fixed-threshold backward compatibility, and the BACKUP-card ancestry/order assertions.

Test radius
- `py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG` → 1 passed
- `py -3 -m pytest -q tests/test_v33_polish.py` → 4 passed
- `py -3 -m pytest -q tests/test_silence_refire.py tests/test_import_export_settings.py tests/test_settings_tab.py tests/test_logo_mark.py tests/test_listener.py` → 63 passed
- `py -3 -m pytest -q` (full suite, once after the fix) → 553 passed, 2 skipped (no typecheck in this project)

Notes
- Added one constant beyond the plan (`NOISE_FLOOR_MIN_RMS = 0.0016`): without ignoring digital-gap blocks, a WAV's zero padding dragged the floor to ~0 and a noisy room's own hum then read as speech for ~20 s. This is inside the adaptive tracker only; the explicit fixed-threshold path is untouched.
- Digital-gap skipping is the only deviation that matters; it does not change any existing deterministic test (all radius suites green).

## LESSONS PROPOSED
- A downward-only EMA floor must ignore exact/near-digital silence: fixture zero padding drove the floor to ~0, so a noisy mic's ambient (0.012) read as speech until the slow upward adaptation recovered; guard with a minimum-RMS update threshold.
- Verify by grep which tests actually pass a seam before writing it into acceptance text: the item claimed `tests/test_silence_refire.py` passes `silence_threshold=0.02`, but the name occurs only in `listener.py`.

REGRESSION: V324_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG
DONE 8286af0
