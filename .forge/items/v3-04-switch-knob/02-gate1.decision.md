The plan meets the item's intent and fits the locked design. Here are the facts I checked against the gate request:

- **Blocker in WANTED 1:** the investigator measured that a `border_width` ring cannot work. CTk draws the knob at full track height, and the border sits under the knob at the track's outer edge. That fits lesson L59. WANTED 1 says "e.g.", so the method is not part of the spec.
- **Smaller knob:** the 24 → 18 px knob is the geometry of `design/ui-v2.html`. The user locked that file as the UI spec (I13). I34 asks for a visible edge, and a 3 px ring needs a smaller knob. The question to the Architect does not need the user.
- **White knob:** the design's #c9ced8 off-knob gives 2.38:1 contrast against the off track. WANTED 2 allows the nearest colour that passes. The measured contrasts with a white knob are ≥ 3.41:1.
- **Blue halo trap:** shrinking the knob alone shows a blue circle under every OFF switch. The plan hides `progress_parts` when the switch is off and tests for it.
- **Files:** all edits stay in the allowed files (`window.py`, `widgets.py`, `ui_theme.py`, tests). The knob size goes against "same look otherwise", so I state the amended scope in full below.

APPROVE — plan accepted; the knob shrinks to the design's 18 px inset knob, white in both states.

AMENDED SCOPE: Every CTkSwitch in `window.py` (~626, ~957, ~976) becomes `widgets.Switch`. This subclass of `ctk.CTkSwitch` overrides `_draw`. After `super()._draw()`, it sets the knob aa-circle radius to `corner_radius - SWITCH_KNOB_GAP` (gap 3, through `_apply_widget_scaling`). It shows `progress_parts` only when checked. Track stays 44x24, r12, `border_width=0`, with tokens SWITCH_OFF/SWITCH_ON. The knob is 18x18 (r9), centred at (12,12) off and (32,12) on, with a 3 px ring of track colour at 100 % scaling. `ui_theme.SWITCH_KNOB = ("#ffffff", "#ffffff")` sets `button_color` and `button_hover_color`. Files: `window.py`, `widgets.py`, `ui_theme.py`, tests. Out of scope: everything else in item.md OUT OF SCOPE. FORBIDDEN PATHS and RULES do not change.

Notes for the builder:
1. Cite the installed CTk lines for each private hook: `CTkSwitch._draw`, the `canvas.coords` aa-circle override, the `slider_oval_1_a/_b` tags, `progress_parts`, and `_apply_widget_scaling`. Pin the behaviour to customtkinter 6.0.0 in a code comment.
2. In `widgets.Switch`, assert or document `switch_height == 2 * corner_radius`.
3. The REGRESSION test reads the real switches in the built window, not a new import. It must fail by assertion before the fix (light OFF gap = 0). Paste the failing assertion.
4. Compute the gap from the real scaled canvas values; do not hard-code 100 %. Also assert one case at widget scaling 1.25: gap ≥ 2 and every int radius > 0.
5. Assert that hover does not bring back the halo or change the ring. Read the canvas items after `_on_enter`/`_on_leave`.
6. Do not edit existing tests. If one has to change, name it and give the reason.
7. AFTER-BUILD: run `py -3 build_exe.py` and the exe `--self-test --report`, and paste RESULT ok. Run the full suite with `-rf` and report the suite time.
8. DOCS FOR ARCHITECT: propose the CLAUDE.md `window.py` wording for `widgets.Switch` and the inset knob.

Recommendation: Let the Builder start now. After the build, install it only with the user's OK, so they can check the knob by eye.
