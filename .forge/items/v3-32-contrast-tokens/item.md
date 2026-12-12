ITEM: v3-32-contrast-tokens — every text and button label meets WCAG AA in both themes, and the selected tab/segment reads by text, not only by fill (Impeccable F6, F7, F19, F20, F37)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; values from the mockup design/ui-v3-refine.html, measured by the Architect)
SYMPTOM (measured with the WCAG 2.x relative-luminance formula from ui_theme.py, 2026-12-12):
F6 (P1) FAINT text fails AA in both themes: light #8a919c on SURFACE #ffffff = 3.18:1; dark #6b7280 on #1c1f26 = 3.41:1.
   FAINT is a text_color in 18 places (window.py/widgets.py: empty states, captions, field help, Recent time, counts).
F7 (P1) Light theme semantic colours used as TEXT fail: OK #35c97a on #ffffff = 2.15:1, WARN #f2b13e = 1.89:1,
   BAD #ef5d5d = 3.28:1, ACCENT #4c9eff = 2.75:1 (OK/WARN/BAD/ACCENT used as text_color 2/3/7/3 times). Dark passes.
F20 (P2) Primary buttons (Add command, form Save, Update, Start listening) draw white text on ACCENT #4c9eff = 2.75:1.
F19 (P2) The tab rail's selected tab uses the same MUTED text as the others; selection shows only by a ~1.4:1 fill.
F37 (P3) The Appearance segmented selector has the same selected-state problem.
EXPECTED (values measured; keep them unless a measurement shows a better one):
1. FAINT becomes ("#646a77", "#8b93a1"): >= 4.5:1 on WIN, SURFACE and SURFACE_2 in its theme (light 5.3 / 4.9 / 4.6;
   dark 5.33 / 5.79 / 4.76 measured on SURFACE / WIN / SURFACE_2).
2. New text tokens in ui_theme.py, (light, dark): OK_TEXT ("#187a43", "#35c97a"), WARN_TEXT ("#8f5c00", "#f2b13e"),
   BAD_TEXT ("#c0392b", "#ef5d5d"), ACCENT_TEXT ("#1f6fd6", "#4c9eff"). Every place that uses OK/WARN/BAD/ACCENT as a
   TEXT colour (CTkLabel/CTkButton text_color, link-style buttons) uses the *_TEXT token instead. Fills, meters, chips'
   backgrounds, switch tracks, banners' borders and the mark keep the bright values.
3. New PRIMARY ("#2f6fd1", "#2f6fd1") with hover PRIMARY_HOVER ("#2a66c4", ...): white text 4.87:1. Every primary
   CTkButton fg_color that is ACCENT today uses PRIMARY (hover PRIMARY_HOVER). Sliders/progress keep ACCENT.
4. The selected tab (tab rail) and the selected Appearance segment show TEXT colour at semibold weight; unselected stay
   MUTED. It follows every selection change, the theme switch, and the stale-label rebuild of "Commands (n)".
5. A test computes the contrast of the shipped token pairs (the formula, not hard-coded results) and pins >= 4.5:1 for
   every text token on WIN/SURFACE/SURFACE_2 in both themes, and >= 4.5:1 white-on-PRIMARY.
GUARDS: no change to icons.py, the header mark frames/colours (MARK_*) or the V -> bars animation (user I66); switch
  colours (SWITCH_*) unchanged (v3-01/v3-04 measured them); recognition logic frozen.
SCOPE: ui_theme.py, window.py, widgets.py, tests/test_v36_contrast.py (new). Existing tests only where they pin an old
  token value. Do NOT touch icons.py, listener.py, controller.py, settings.py, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q
