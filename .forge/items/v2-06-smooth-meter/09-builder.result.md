Correction round done. Report:

## What changed
- `tests/test_app.py` (only file; commit `421d06c`): the ITEM05 worker's `finally` now waits for CTk's `root._window_exists` before clicking Exit. No production file, no assertion, no seam changed.
  Why: the runner's red suite. Measured with a temp probe (`%TEMP%\vcv-v206c`, nothing written to the repo): `CTk.mainloop()`'s first-run Windows titlebar prelude calls `super().update()` (`ctk_tk.py:162,292`), which dispatches the pending `after(0)` drain; an Exit read there makes `StatusWindow.close()` destroy the root, and `ctk_tk.py:325 self.state(...)` raises the runner's `TclError: can't invoke "wm" command: application has been destroyed`. Control probe (Exit before the loop): reproduces 3/3; barrier probe: drain #1 in the prelude (`_window_exists=False`) → drain #2 (`True`) → `SHUTDOWN` → `code=0`. The audit saw the same failure at 9b43003, so the race is pre-existing; only the test raced (it polled `drains`, appended at drain's start).

## Test radius (exit codes)
- `py -3 -m pytest -q tests/test_smooth_meter.py -k V2_06_LEVEL_REG` → 1 passed (18 deselected).
- `py -3 -m pytest -q -rf tests/test_smooth_meter.py tests/test_app.py tests/test_activity.py tests/test_settings_tab.py tests/test_listener.py tests/test_window.py tests/test_ui_shell.py tests/test_mic_picker.py tests/test_controller.py tests/test_multi_command.py` → **147 passed**.
- `py -3 -m pytest -q tests/test_app.py` 5× → 4 passed each.
- Full suite, the exact TEST-CMD `py -3 -m pytest -q` → **283 passed, 2 skipped, exit 0** (246 s).
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB; `dist\VoiceCommands\VoiceCommands.exe --self-test --report …` → exit 0, `RESULT: ok` (imports 13, settings, model, grammar 1+[unk], 39 devices, tk, tray, autostart).
- Tree clean (`dist/`, `build/` ignored); no existing test assertion weakened; `sounddevice.py:1633-1642` ("the number of frames passed to the stream callback function") still the citation for blocksize 1600.

## Per-finding replies (audit minors, for completeness)
1. **BLOCKER — runner suite exit 1 (`test_the_app_bridge_queues_every_tray_click_ITEM05_REG`)**: fixed as above (test-only barrier); full suite green.
2. stop_event discards up to 0.5 s buffered audio — no change: gate note 3 approved it (today a stop drops unprocessed audio too).
3. 10/s levels reach `discord_clip_voice.py`'s debug print — no change: debug-only, no consumer depends on the rate.
4. dB cell shows the smoothed value — no change: implied by "smooth the drawn level".
5. `LEVEL_FRAMES` is now a pure alias — no change: harmless; removing it is a "while I'm here" edit.
6. no-meter-timer test would pass an extra *same-rate* chain — no change: the real check (`polls == []`) is sound; tightening it is outside the defect.
7. `TAU 0.08 s` fall feels fast — no change: exactly gate note 2; the Architect's ear/eye test judges it.
8. Pre-existing flakes (`test_the_level_work_is_under_a_millisecond_per_chunk` max > 1 ms, `test_mic_picker` click_ms > 100) — not reproducible in this run's full suite; untouched, they are pre-existing budget flakes.

## LESSONS PROPOSED
- CTk 6.0.0 `mainloop()` runs a first-run Windows titlebar prelude that calls `update()`: a drain processing Exit inside it destroys the root and `self.state()` then raises `TclError: application has been destroyed`; wait for `root._window_exists` before an off-thread Exit. (v2-06)
- [runner] A pre-existing flake that makes the TEST-CMD rerun exit 1 still has to be fixed in the correction round (test-only, documented), even when the audit marked it unrelated — the suite gate is part of acceptance. (v2-06)

DOCS FOR ARCHITECT: `CLAUDE.md` (unchanged by me) — `live mic level meter (listener \`level\` events, stdlib RMS, ≤ 10/s; ~2/s with the real mic's 0.5 s blocks)` → `live mic level meter (listener \`level\` events, stdlib RMS, ~10/s = one per 0.1 s block; the bar rises at once and decays over ~0.4 s on the existing 100 ms drain, and the recognizer still receives the same 0.5 s chunks)`.

REGRESSION: test_V2_06_LEVEL_REG_one_level_event_per_100ms_block
REGRESSION-CMD: py -3 -m pytest -q tests/test_smooth_meter.py -k V2_06_LEVEL_REG
DONE 421d06c
