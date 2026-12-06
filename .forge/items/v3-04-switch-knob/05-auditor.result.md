## Audit — v3-04 switch knob ring

**Q1 — fixes the item completely? PASS**

Root cause confirmed at code: a `CTkSwitch` knob is always `switch_height` tall — `ctk_switch.py:204-217` passes `_corner_radius` as `button_corner_radius`, and `draw_engine.py:993` centres the aa-circles at y=`button_corner_radius`; `border_width` only shrinks `inner_parts` (`ctk_switch.py:224-231`). With `border_width=0` the knob edge = track cap, so the light OFF white knob touches the white card. The fix (`widgets.py:39-81`) shrinks the real aa-circle radius to `corner_radius - 3` via `CTkCanvas.coords` (`ctk_canvas.py:83-96`: font size = −radius·2), and hides `progress_parts` when off (avoids the blue halo the full-height knob used to cover). Every state path routes through `_draw` (`ctk_switch.py:407-409` set, `:423-426` select/deselect, `ctk_base_class.py:220-222` theme/scaling), so the override runs on clicks, programmatic selects, reverts and theme switches. All three `CTkSwitch` consumers are converted (`window.py:626,957,977`); grep shows no other switch in product code. Geometry matches the design exactly: off knob bbox 3..21 (design top/left 3, 18×18), on 23..41. Track stays 44×24 r12 `border_width=0`.

Contrast verified: white/SWITCH_OFF 3.76, white/#6b7280 4.83, white/ACCENT_2 3.65; design's #c9ced8 off knob would be 2.38:1, so white-off is the allowed nearest-colour choice. `SWITCH_KNOB=("#ffffff","#ffffff")` is correct.

**Tests (I ran):**
- `py -3 -m pytest -q -rf tests/test_window_switch_ring.py tests/test_window.py tests/test_settings_tab.py tests/test_ui_shell.py tests/test_window_polish.py` → **52 passed** (60.10 s)
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **18 passed** (20.50 s)
- Fail-before read from `04-failbefore.result.md`: pre-fix `gap 0.0` (light OFF, radius 15/centre 15 at 1.25 scaling), post-fix exits 0 → fails for the actual defect, would catch a re-introduction (gap→0). NEW-TESTS-CMD runs all 5 new tests pre-fix (all fail at the same gap), so none is vacuous.

**Test-quality:** real CustomTkinter, real canvas, scaled values (not hard-coded); checks gap≥2 geometric and from the item bbox, fully-inside, track fill one px outside the knob on all four sides, hidden `progress_parts` when off, contrast knob↔ring and ring↔card, plus `select/deselect`, `toggle` revert, hover, and widget scaling 1.25 (radius positive int). No fakes; no mocks of the thing under test.

**Q2 — introduced anything?** No scope creep, no deps, no existing test edits, no docs/`.forge` edits. Found only minors:
- **minor** `tests/test_window_polish.py:139-142` docstring is now stale ("knob becomes the track's own cap"). Left untouched per Gate note 6; doc-only, assertions still hold.
- **minor** `widgets.Switch` assumes `button_length == 0` (only `slider_oval_1_a/_b` are resized). True for all current switches (theme default 0), but not documented in the class docstring — a future `button_length>0` switch would leave full-size cap circles.
- **minor** the `__init__` geometry assert is stripped under `python -O` (tests run normally, no runtime impact).

## LESSONS PROPOSED
- `border_width` on a CTkSwitch insets only the track; the knob stays `switch_height` tall. To inset the knob, override `_draw` and resize the `slider_oval_1_a/_b` aa-circles through `CTkCanvas.coords` (font size = 2×radius), and hide `progress_parts` when off or its accent circle shows as a halo. (v3-04)

VERDICT: ACCEPT
