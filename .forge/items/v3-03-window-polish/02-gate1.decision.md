Gate 1 review of v3-03-window-polish. The root CLAUDE.md has no gate-rules section, so I judged the plan against the item, its WANTED list and the ledger rules (L22, L42, L55-L57).

- **Knob:** the cause is measured and cited: border_width defaults to 3 and the ring takes the card colour. The fix `border_width=0` is the smallest change. It keeps the tokens and puts only track colours under the knob.
- **Scroll:** the 482 px lag of the row windows is measured. The rejected `after_idle` plan was also measured (31 applies for 30 motions). Flush-after-move is a sound fix with a test that fails today.
- **Theme:** the cost model is measured: about 1.2 ms for each CTk observer, and the Recent rows are 100 of the 203 observers. Fewer CTk widgets is the only real lever.
- **Chip question:** use the canvas chip. Only that option meets the ≤150 ms target, and the item allows a lighter-row change if the look stays. The look risks are below and must be controlled.

APPROVE — chip on a canvas (144 ms path); the conditions below are binding.

Conditions for the builder:
1. Draw the chip with CTk's own anti-aliased shape painter: a `customtkinter.CTkCanvas` plus `DrawEngine` rounded rect (radius 10, scaled). Do not use `create_polygon(smooth=True)`, because it gives jagged corners on Windows. Cite the installed source lines. Prove that the chip adds 0 appearance observers.
2. Scaling: a plain Tk widget gets no CTk widget scaling (1.25 on this PC). Give every font the scaled size, the way `CTkFont.create_scaled_tuple` does, and scale every padx/pady. Add a test that compares the new rows with a CTk-built reference row at the current scaling. Compare the row height (±1 px) and the font pixel size of the time, phrase and confidence labels.
3. Recolour on every appearance change, not only from `apply_theme`. "System" mode can flip when the OS theme changes. Register ONE callback for the whole list with `AppearanceModeTracker`, cite it, and unregister it on destroy. Add a test: after the switch, every row's frame, label and chip fill equals the new theme's tokens.
4. The test_activity.py:566-571 changes must assert the SAME colour values on the canvas item fills. Do not weaken them. Name the changes in the result.
5. Scroll flush: `test_V3_01_SCROLL_REG` (48 px step, sub-notch remainder) must stay unchanged and green. Report the drag positions for the same moveto burst before and after the change, and show that they are identical.
6. Knob test: also assert that no knob pixel column is outside the track's x-range in either state. Then the outer edge columns cannot show the card colour.
7. The theme test: the observer count (100 → 0) is the hard REG assertion. Keep the ratio assertion at ≤1.6, as the median of 3 in the same run (L55).
8. Known limit: a DPI change while the app runs (a window moved to another monitor) does not rescale the plain rows. State this in the result.
9. Report the open-time change (WANTED 4) and the exe `--self-test` RESULT.

The scope is unchanged: window.py, widgets.py, ui_theme.py and tests (test_activity.py edits included). This is not a re-scope.

Recommendation: let the item run; I will check conditions 1-3 most closely at gate 2.
