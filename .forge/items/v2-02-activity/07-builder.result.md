## What changed

**window.py** — the major fix: `_mic_label(snapshot, fallback)` now returns the device **in use**; when `snapshot["mic_warning"]` is set it returns the fallback (`"Windows default"` for the card, `"Windows default mic"` for the header subtitle) instead of the saved, missing name. `mic_display_name()` strips the `Microphone (` wrapper like the design's `replace(/^Microphone \(|\)$/g, "")`. `_render_mic_card(snapshot)` passes the snapshot; `last_conf_caption` exposed (pinned sizes); dead `_place` removed.
**widgets.py** — keycap docstring corrected (CTk pads 5 px, not the design's 7 px).
**tests/test_activity.py** — new mic-card/fallback test (positive control: `"Gone Mic"` before the warning, `"Windows default"` + `"Windows default mic"` after); rate-cap test with 800-frame chunks (56 chunks → 27 levels; per-chunk would give 56); perf test now asserts `max` and mean; empty states assert the design's literal words; caption/22-16-11 px sizes pinned.
**tests/test_commands_editor.py** — the L22 font-collector test grids its probe labels itself (same intent) now that `_place` is gone.

## Test radius

- `py -3 -m pytest -q -rf` → **219 passed, 2 skipped** (103 s; skips are the `VCV_BUILD_TEST` opt-ins).
- `py -3 -m pytest -q -rf tests/test_activity.py -k V2_02_LEVEL_REG` → 1 passed.
- `… tests/test_activity.py tests/test_ui_shell.py tests/test_window.py tests/test_mic_picker.py tests/test_commands_editor.py` → 102 passed.
- Pre-fix (my new mic test, run before the fix) failed by assertion: `'Microphone (Gone Mic)' == 'Gone Mic'`. No failures left, none intermittent.

## Per-finding replies

- **Major — mic card/subtitle name the saved device after the fallback:** fixed + tested (card and subtitle, both states).
- Minor — `autostart_message` / controller `errors` unrendered: not fixed; design's banner list (386-392) and item DESIGN 1 name exactly three; load errors show in the Commands tab, autostart state belongs to v2-04.
- Minor — `status_text` is a render cache (self-echo assertions): not fixed; the plan requires it stay a property, and the header widget is pinned directly (`test_ui_shell:145/157/190`, plus my new `header_subtitle.cget` assertions).
- Minor — `_place` dead: removed; its only caller was the L22 guard test, updated.
- Minor — keycap padding comment wrong: corrected (5 px, cited `ctk_label.py:174`).
- Minor — Python `round` vs `Math.round`: not fixed; exact `.5` cannot arise from recognizer floats and a half-up helper would touch the Commands tab (out of scope).
- Gaps — cap unexercised: pinned; perf `min` only: now `max`+mean (measured max 0.57 ms); empty-state constants: now design literals; caption/fonts untested: pinned.

## LESSONS PROPOSED

- A design fallback state must be pinned on **every** widget that renders it, not just the banner: `mic_warning` drove only the banner, so the card and subtitle kept naming the missing device (`design:374/497`, `window.py:1591/1389`).
- Test a rate cap with a chunk size that **exceeds** it: `phrase.wav`'s 8000-frame chunks give 2 events/s, so deleting `LEVEL_FRAMES` still passed the ≤10/s bound; 800-frame chunks make the cap load-bearing.
- A performance-budget test must assert the worst case (`max`/mean), not `min`: a regression with min 0.9 ms and mean >1 ms passes a min-only bound.
- `build_exe.py:67` EXCLUDES numpy from the frozen app (installed in dev), so listener-side DSP must be stdlib; `array('h')`+`math` RMS of one 8000-frame chunk measures 0.54 ms (measured here: max 0.57 ms).
- The WAV fixtures decode ~46× faster than real time (0.06 s for 2.76 s), so an event-rate cap must count audio frames, not wall clock, or fixture tests see ≤1 event.

REGRESSION: test_V2_02_LEVEL_REG_reports_the_input_level
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_activity.py -k V2_02_LEVEL_REG
DONE df560ce
