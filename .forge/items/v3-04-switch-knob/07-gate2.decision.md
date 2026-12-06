The work matches the amended scope approved at gate 1. I checked the following:

- **Fix:** `widgets.Switch` at `widgets.py:39-81` makes the knob 18 px with a 3 px ring in the track colour. It hides `progress_parts` when the switch is off. All 3 switches in `window.py` now use it. The track is still 44×24, r12, `border_width=0`.
- **State changes:** clicks, `select()`/`deselect()`, a refused change that reverts, a theme switch and a scaling change all run through `_draw`. The audit traced each of these paths to the installed CTk source lines.
- **Colours:** the knob is white in both states. The design's #c9ced8 knob gives only 2.38:1 contrast, so it fails the rule. White passes everywhere (lowest 3.41:1), and the item allows the nearest colour that passes.
- **Regression test:** before the fix it failed by assertion with a gap of 0.0 (light theme, switch off). After the fix it passes. Each of the 5 new tests also failed before the fix, so none of them passes regardless of the fix.
- **Tests:** the runner's own full-suite run passed (exit 0, 223 s). That is under the 320 s limit, so no hygiene item is due. No existing test was edited.
- **After-build:** the exe `--self-test` printed `RESULT: ok`.
- **Minor issues (not blocking):**
  - The docstring at `tests/test_window_polish.py:139-142` is out of date.
  - The class assumes `button_length == 0` but its docstring does not say so.
  - `python -O` removes the size assert in `__init__`.

APPROVE — fixes the item within the gate-1 amended scope; tests and the exe self-test pass.

Notes:
- Next item: add one sentence to the `widgets.Switch` docstring that says the class assumes `button_length == 0`. Fix the old docstring at `tests/test_window_polish.py:139-142` in the same change.
- Add the builder's `widgets.Switch` text to the `window.py` notes in CLAUDE.md.
- Save the 3 proposed lessons to the ledger: `border_width` does not inset the knob, the aa-circle glyph is wider than its radius, and the DPI factor multiplies widget scaling.

Recommendation: Ask the user before you install the v3-04 build, so they can check the knob by eye. Release 2.2.0 only after they say "release".
