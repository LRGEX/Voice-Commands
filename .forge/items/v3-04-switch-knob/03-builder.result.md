## What changed

- `widgets.py` — new `Switch(ctk.CTkSwitch)` + `SWITCH_KNOB_GAP = 3`. After `super()._draw()` it sets the radius of the two aa-circle knob items (`slider_oval_1_a/_b`) to `_apply_widget_scaling(corner_radius - 3)`, and hides `progress_parts` when OFF (CTk paints an accent circle under the full-height knob; shrinking the knob would expose a blue halo). Comment cites customtkinter 6.0.0 lines (`ctk_switch.py:209/:217`, `draw_engine.py:996-997`, `ctk_canvas.py:82-95`, `scaling_base_class.py:65-72`, `ctk_base_class.py:220-222`). Documents/asserts `switch_height == 2 * corner_radius`.
- `ui_theme.py` — `SWITCH_KNOB = ("#ffffff", "#ffffff")` with the measured contrasts (knob/track 3.76 light-off, 4.83 dark-off, 3.65 on; ring/card 3.76, 3.41, 3.65, 4.52). Design's `#c9ced8` off knob is 2.38:1 → rejected; white stays.
- `window.py` — the 3 switches use `widgets.Switch`, `button_color`/`button_hover_color = ui_theme.SWITCH_KNOB`; geometry unchanged (44×24, r12, `border_width=0`).
- `tests/test_window_switch_ring.py` — new real-widget tests.

Final geometry: track 44×24 r12; knob 18×18 (r9) at (12,12) off / (32,12) on; visible ring ≥2 px (3 px nominal; the shape glyph overhangs its geometric radius).

## Evidence

Pre-fix REG failure (before the fix, real widget at 125 %):
```
AssertionError: ('light', False, 0.0, 15.0, 15.0, 15.0, ...)
assert 0.0 >= 2
```
Post-fix targeted: `py -3 -m pytest -q tests/test_window_polish.py tests/test_window_responsiveness.py tests/test_ui_shell.py tests/test_settings_tab.py tests/test_window.py -rf` → **65 passed**. No existing test changed.

Full suite: `py -3 -m pytest -q -rf` → **315 passed, 2 skipped, 232.36 s**.

New-file suite: **5 passed**.

AFTER-BUILD: `py -3 build_exe.py` → `dist\VoiceCommands\VoiceCommands.exe` (177 MB). Exe `--self-test --report`:
```
Voice Commands self-test
version: 2.1.0
frozen: True
executable: ...\dist\VoiceCommands\VoiceCommands.exe
OK imports -- 13 modules
OK settings -- ...\settings.json (1 command(s))
OK model -- ...\dist\VoiceCommands\vosk-model-small-en-us-0.15
OK grammar -- 1 phrase(s) + [unk]
OK devices -- 39 device(s)
OK tk -- withdrawn root created and destroyed
OK tray -- pystray 64x64 icon image
OK autostart -- ... VoiceCommands: off
RESULT: ok
```

## DOCS FOR ARCHITECT

Suggested `window.py` wording: “Since v3-04 the three 44×24 switches are `widgets.Switch`: `CTkSwitch` always draws its knob `switch_height` tall, so the subclass shrinks the `slider_oval_1_a/_b` radius to `corner_radius − 3` after every `_draw` (clicks, `select()/deselect()`, refused reverts, theme and scaling changes) and hides `progress_parts` when OFF. Knob white in both modes (`ui_theme.SWITCH_KNOB`); the track stays SWITCH_OFF/SWITCH_ON with `border_width=0`.”

## LESSONS PROPOSED

- A CTkCanvas aa-circle's visible glyph is ~2 px wider than its geometric radius; test the VISIBLE ring from `canvas.bbox("slider_parts")`, not only `coords` + font radius, or a “3 px” gap measures/renders smaller. (v3-04)
- `ScalingTracker.set_widget_scaling` multiplies the window DPI factor (1.25 here): to test 125 % total, set `1.25 / window_dpi_scaling_dict[root]`, not `1.25`. (v3-04)

REGRESSION: test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_switch_ring.py -k V3_04_SWITCH_RING_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_window_switch_ring.py
DONE b88a482
