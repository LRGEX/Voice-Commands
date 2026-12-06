## Report

**What changed**
- Cherry-picked record commit `e567dfe` (now `4e5491a`), product identical: `window.py` switches get `border_width=0` (knob is the track's cap; light/dark knob/track contrast 3.65–4.83:1, knob fully inside the track `[-2,0,32,30]` in `[-2,-1,56,31]`); `widgets.py` `ScrollFrame` scrollbar command does `yview` + `update_idletasks` (row lag 482 px → 0 px); Recent rows are plain-Tk + one `AppearanceModeTracker` list callback (100 observers → 0, 13 → 5 Tk windows/row).
- `tests/test_window_polish.py` (`2e74ef9`): Gate 1 condition 7 amendment only. Kept hard `observers == []` and `_recent_appearance_callback is not None`; added `row_windows < 120` (100 after, 264 before); removed the flaky `ratio <= 1.6`; the with/without theme time + ratio is now a printed number (median of 3, same run).

**Gate 1 conditions**
- 1–6, 8, 9 from the original Gate 1 are in the record code and unchanged.
- 7 (new): deterministic assertions as above. Measured report: normal run ratio 1.09 (355.0 vs 326.8 ms, rows add 100 Tk windows); `-B` run ratio 1.24 (140.7 vs 113.5 ms, 100 Tk windows). Zero-row floor 113–327 ms depending on load.
- Known limit kept: a live DPI change does not rescale plain rows.

**Test radius**
- `py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG` → 1 passed.
- `py -3 -B -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG -s` → 1 passed (ratio 1.24, 100 Tk windows).
- `py -3 -m pytest -q tests/test_window_polish.py -s` → 5 passed (reported ratio 1.09).
- `py -3 -m pytest -q tests/test_window_responsiveness.py tests/test_activity.py tests/test_window.py` → 64 passed.
- `py -3 -m pytest -q -rf` → **310 passed, 2 skipped** in 258 s. No failures by name.

**After-build**
- `py -3 build_exe.py` → `built: ...\dist\VoiceCommands\VoiceCommands.exe`, 177 MB.
- `VoiceCommands.exe --self-test --report %TEMP%\vcv-self-test-r.txt` → `RESULT: ok`, `EXIT:0` (13 modules, model, 1 phrase, 39 devices, Tk, tray, Run value off).

**Tree**: clean except the runner's `.forge/` files; HEAD `2e74ef9`.

## LESSONS PROPOSED
- [runner] The fail-before after-run log is authoritative: at e567dfe the observer assert passed and only the ratio assert failed, so a stale-`__pycache__` cause is contradicted by the log.
- A theme ratio built from per-widget Tk `configure` calls is load-unstable (1.15–1.29 typical, 1.62/2.22 spikes) while the observer count is deterministic; use the count in the REGRESSION and report the ratio only.

```
REGRESSION: test_V3_03_THEME_REG_recent_rows_add_no_appearance_work
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_window_polish.py
DONE 2e74ef9
```
