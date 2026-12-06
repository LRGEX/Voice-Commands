Done. The fix is committed as `d59287c`; the tree is clean apart from the runner's own `.forge/` files.

## What changed
- **`widgets.py`** — new `ScrollFrame(ctk.CTkScrollableFrame)`: Windows wheel step `-int(delta/120*48)` = 48 px (3 OS lines) instead of CTk's 20 px; other platforms and the canvas increment unchanged.
- **`window.py`** — the three tab scrollers use `ScrollFrame`; `show()` maps a withdrawn root at `-alpha 0`, paints with `root.update()`, then goes opaque (already-visible window only lifts); `drain()` gets a re-entrancy guard so exactly one 100 ms re-arm survives a paint from inside it; `CTk._deactivate_windows_window_header_manipulation` is set before the root and the window colours the DWM titlebar itself (attributes 20/19); switches use the new tokens.
- **`ui_theme.py`** — `SWITCH_OFF = ("#7c8494", "#6b7280")`, `SWITCH_ON = ACCENT_2`; `ACCENT` unchanged.
- **`controller.py`** — `apply_settings` restarts only when `commands`/`mic_device`/`model_path` differ from the config the **running** run started with (`to restart fields`: `build_listener` controller.py:55-60 → `Listener.__init__` listener.py:248-258); always stops a stale run; a retry after a failed restart starts once the old run is gone.
- **Tests** — new `tests/test_window_responsiveness.py` (9 tests); `test_window.py:483` parks its mapped root off-screen at alpha 0; `test_ui_shell.py` switch-token assertion follows the folded `SWITCH_ON` (that is the only existing assertion changed, because the switch on-track colour intentionally changed).

## Measured
- Scroll: pre-fix 20.0 px/notch, 50 notches, ~3.6 ms/notch → 48.0 px/notch, 21 notches, 5.8 ms/notch (cost is per pixel; total work unchanged).
- Open: no flash by construction (alpha 0 → paint → alpha 1; test records `[0.0, 1.0]` around deiconify/update). `show()` now returns after the paint (~317 ms measured here; pre-fix returned in 20.8 ms and needed 464 ms to be fully painted). **No “faster open” claim** — paint cost is unchanged; the gap stays on v3.CP.
- Theme: `apply_theme` 207 ms vs 321 ms for CTk's withdraw path; DWM read-back 1 (dark) / 0 (light), no withdraw/deiconify observed; the listener no longer restarts (factory count stays 1).
- Switches, real widgets: light knob/off 3.76, knob/on 3.65, off/card 3.76, off/win 3.51; dark 4.83 / 3.65 / 3.41 / 3.71.

## Test radius
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **9 passed**
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG` → **1 passed**
- `py -3 -m pytest -q -rf` (full) → **296 passed, 2 skipped**
- `py -3 build_exe.py` + `VoiceCommands.exe --self-test --report …` → **RESULT: ok** (all 8 checks OK)
- No failing tests.

## DOCS FOR ARCHITECT
`CLAUDE.md:17` says “Save writes settings.json atomically and restarts the listener” — now only for a command/mic/model change. Proposed: “Save writes settings.json atomically and restarts the listener only when a command, the microphone or the model path changed; a theme/sound save only writes the file.” Optionally add: the tabs use `widgets.ScrollFrame` (48 px Windows wheel step) and `show()` paints at alpha 0 before going opaque.

## LESSONS PROPOSED
- CTk 6.0.0 scroll: `yscrollincrement=1` and `-int(delta/6)` = 20 px/notch; overriding `_mouse_wheel_all` to 48 px needs no new canvas and costs nothing extra in total work.
- `ctk.set_appearance_mode` withdraws and re-deiconifies the root (ctk_tk.py:276-331); the class flag plus an own `DwmSetWindowAttribute` avoids it, and `DwmGetWindowAttribute` reads the value back even on a withdrawn root.
- An apply path that saves several setting kinds needs a restart baseline of the config the RUNNING run started with, not `self.settings` (which is overwritten before a failed restart).

REGRESSION: tests/test_window_responsiveness.py::test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG
DONE d59287c
