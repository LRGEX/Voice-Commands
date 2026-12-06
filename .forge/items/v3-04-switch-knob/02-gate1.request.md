# Gate 1 request — item v3-04-switch-knob (2026-12-06T19:55:07.322Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

All evidence gathered. Report:

```
ITEM / TIER
v3-04 Toggle knob with a visible edge — Tier 1 (code).

SYMPTOM
Reproduced (bare real widget, temp probe, customtkinter 6.0.0, widget scaling 1.25):
  PRE-FIX light on=0  knob bbox=(-2, 0, 32, 30)  track bbox=(-2, -1, 56, 31)
                      gaps (left, top, right, bottom) = (0, 1, 24, 1)
  PRE-FIX light on=1  knob bbox=(22, 0, 56, 30)  gaps = (24, 1, 0, 1)
i.e. the white knob's left/top/bottom (off) or right/top/bottom (on) edge IS the track's
own cap: ring = 0, white on white card. `py -3 -m pytest -q tests/test_window_polish.py
-k SWITCH` = 1 passed in 1.82s (the v3-03 test only proves "inside", and 0 >= 0 passes).

ROOT CAUSE
The knob can never be inset by configuration: CTkSwitch always draws it at exactly the
track's height.
- MEASURED ctk_switch.py:209/:217 pass `self._corner_radius` as BOTH the track's corner
  radius and the knob's `button_corner_radius`; draw_engine.py:996-997 place the knob
  halves at y=`button_corner_radius` and y=`height-button_corner_radius`, so the knob
  spans 0..switch_height always (font_shapes = this platform,
  core_rendering/__init__.py:10).
- REFUTES the item's WANTED 1: `border_width=2/3` does NOT inset the knob. MEASURED with
  bw=2: knob bbox still (-2,0,32,30), only inner_parts shrinks to (0,1,54,29); with bw=3
  knob stays (-2,0,32,30), inner_parts (1,2,53,28), border_parts=(-2,-1,56,31) filled
  with `border_color` (ctk_switch.py:224-231). The border ring sits at the track's OUTER
  edge (slider_parts is tag_raised over it), so `border_color=SWITCH_OFF` is invisible
  and the knob still flushes with the card. (= lesson L59.)
- MEASURED second trap: in the OFF state the base still paints a full accent circle
  exactly under the 24 px knob (`progress_parts` bbox (-2,-1,32,31), fill #3a86e8). It is
  hidden today only because knob r == that circle's r. Shrinking the knob alone exposes a
  ~4 px BLUE halo on every OFF switch.
- Design (design/ui-v2.html:67-70): track 44x24 r12, knob 18x18 at left/top 3 (off) /
  left 23 (on) = r9, centres x=12/x=32, y=12.

INVESTIGATOR AGREEMENT
single investigator.

PLAN + TEST RADIUS
1. widgets.py: `class Switch(ctk.CTkSwitch)` + `SWITCH_KNOB_GAP = 3`; override
   `_draw(no_color_updates=False)`: `super()._draw(no_color_updates)`, then
   `canvas.coords(tag, x, y, self._apply_widget_scaling(self._corner_radius - GAP))` for
   `slider_oval_1_a`/`_b` (keep the base's x,y; ctk_canvas.py:83-95 takes an INT radius,
   `_apply_widget_scaling` truncates: 9 -> 11 at 125%), then
   `canvas.itemconfig("progress_parts", state="normal" if self._check_state else "hidden")`.
   Every path calls `_draw`: click/`toggle` -> `set` (ctk_switch.py:406-408), select/
   deselect (:419-422), theme change (ctk_base_class.py:220-222), scaling, configure.
2. ui_theme.py: `SWITCH_KNOB = ("#ffffff", "#ffffff")` + comment. MEASURED contrasts:
   knob/track 3.76 light-off, 4.83 dark-off, 3.65 on; ring/card 3.76, 3.41, 3.65 (4.52
   dark-on). The design's #c9ced8 off knob is 2.38:1 -> rejected, white stays.
   Final geometry: track 44x24 r12; knob 18x18 (r9) at (12,12)/(32,12); 3 px ring
   (4 px at 125 %).
3. window.py:626/957/976 use `widgets.Switch(...)` + `button_color=ui_theme.SWITCH_KNOB`
   (hover too); `border_width` stays 0; docstring notes the invariant
   switch_height == 2*corner_radius.
4. REGRESSION (new file, no new-module import so it fails by ASSERTION pre-fix):
   `tests/test_window_switch_ring.py::test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour`
   run `py -3 -m pytest -q tests/test_window_switch_ring.py -rf`.
   Per switch x light/dark x off/on: knob centre+radius from `canvas.coords("slider_oval_1_a")`
   and the aa font size, track rect from `canvas.cget("width"/"height")`; assert
   min(gap) >= 2 (PRE-FIX 0 -> fails); `progress_parts` visible iff checked with fill ==
   SWITCH_ON, `inner_parts` fill == SWITCH_OFF, no `border_parts`; contrast(knob, track) and
   contrast(track, SURFACE) >= 3. Then the ring follows `toggle()`, `select()`,
   `deselect()`, a refused sound-switch toggle that reverts (test_settings_tab.py:205-219
   pattern), and a theme switch.
5. Stay green: tests/test_window_polish.py, tests/test_ui_shell.py,
   tests/test_settings_tab.py,
   tests/test_window_responsiveness.py::test_the_switch_tokens_are_the_real_widget_colours
   (it pins cget fg_color/progress_color, untouched). No existing test should need edits.

ALTERNATIVES CONSIDERED
1. The item's own `border_width` 2-3 + `border_color`=track colour: rejected, MEASURED
   above — the ring is at the outer edge and the knob covers it; ring stays 0.
2. A from-scratch canvas switch widget: rejected — it would re-implement variable/command/
   hover/disabled/appearance handling and break the `ctk.CTkSwitch` lookups the v3-03 and
   token tests rely on.
3. Re-implementing CTkSwitch._draw wholesale: rejected (≈40 duplicated lines) — post-
   processing the two aa-circle items is 6 lines and keeps CTk's colour machinery.

RISK / BLAST RADIUS
The knob shrinks 24 -> 18 px: the only intended visual change. Hiding `progress_parts`
when off only touches the canvas `state` option, never `fill`, so CTk's invariant
("item colours never depend on the checked state", ctk_switch.py:222) holds; our override
re-applies it after every draw (measured across toggle/select/deselect/theme/scaling/hover).
Must NOT change: switch size/position (44x24), `border_width=0`, knob white, the
SWITCH_OFF/SWITCH_ON tokens, get/select/deselect/toggle/state semantics, and no parent-bg
(border_parts) ring. A future switch with switch_height != 2*corner_radius loses the top/
bottom ring — the new test catches that.

QUESTION FOR ARCHITECT
WANTED 1 prescribes `border_width` + `border_color`, which cannot produce the ring
(measured). The ring needs the knob to shrink from 24 to 18 px, i.e. a visibly smaller
knob than v3-03 shipped — the design's own geometry. Confirm the user expects the smaller
knob before the Builder spends the cycle.

## LESSONS PROPOSED
- CTkSwitch's knob is always switch_height tall and `border_width` does NOT inset it
  (bw=3: knob bbox unchanged 0..30, only inner_parts shrinks 1..28) — an inset knob needs
  the aa-circle radius changed post-draw, and the OFF state then needs `progress_parts`
  hidden (its accent circle sits exactly under today's knob). (v3-04)
- CTkCanvas aa-circle radii must be ints (ctk_canvas.py:65-72 dict keys) and
  `_apply_widget_scaling` truncates: a 9 px knob radius renders 11 px at 125 % scaling. (v3-04)
```

## Item

ITEM: v3-04 Toggle knob with a visible edge — a track-coloured ring around the knob in every theme and state (the design's inset knob)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-06 I34 ("approved"), on the installed v3-03-r build with a screenshot: "only problem the toggle is still white in light theme". design/ui-v2.html `.switch` (CSS lines 66-70): the knob sits INSIDE the track with a 3 px track-coloured gap (off knob #c9ced8, on knob #fff).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, measured by the v3-03-r investigator):
The 3 CTkSwitches (`window.py` ~626, ~958, ~977) use `switch_height=24, corner_radius=12, border_width=0`,
`button_color="#ffffff"`. A CTkSwitch knob is always switch_height tall, so with `border_width=0` the knob is exactly as
tall as the track: at the track's ends and top/bottom the white knob touches the light card directly. On an OFF switch
("Sound on trigger") the knob blends into the card. v3-03 required "knob inside the track" but not a visible edge
between knob and card — an Architect item gap (second time on this point).
CTk facts (installed customtkinter/windows/widgets/ctk_switch.py): `border_color` defaults to "transparent" (line 30),
which paints the border ring in the parent background (lines 224-231); `border_width` (line 75) draws that ring around
the track AND insets the knob; `configure(border_color=...)` is supported (line 286).

WANTED:
1. Give every switch a ring of TRACK colour around the knob (e.g. `border_width` 2-3 with `border_color` = the current
   track colour): grey `SWITCH_OFF` when off, blue `SWITCH_ON` when on. The ring must follow every state change: user
   click, programmatic `select()/deselect()` (the Listening and autostart switches are set from controller state),
   a refused change that reverts, and a theme change. Cite the CTk lines you rely on.
2. Knob colour: keep the design (white on, light grey #c9ced8-like off) only if the contrast rule below holds; else pick
   the nearest colour that does. State the final geometry and colours.
3. Same size and position of the switches as today (44 x 24); same look otherwise.

SCOPE: `window.py` (the 3 switches + one shared helper), `widgets.py` if a small switch helper belongs there,
`ui_theme.py` (knob colours), tests.

TESTS (real CustomTkinter on the main thread; a window may be mapped only fully transparent AND off-screen; L56, L57):
- For every CTkSwitch, dark + light, on + off: read the real canvas items. Assert that the knob is fully inside the
  track's outer outline with a ring of >= 2 px, that EVERY canvas item touching the knob's outline is filled with the
  current TRACK colour (never the card/parent colour), and contrast >= 3:1 knob vs ring and ring vs card.
  REGRESSION: the light OFF case fails before the fix (knob touches the card).
- The ring colour follows: click, `select()`, `deselect()`, a refused toggle that reverts, and a theme switch.
- Existing switch/theme tests stay green (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it). The Architect installs with
the user's OK; the user judges the look by eye.

OUT OF SCOPE: anything but the switch look; recognition, listener, controller, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite installed source lines for every NEW CTk API use; only the main thread
touches Tk (L22); never open the real mic, send real keys, play real sound, show a VISIBLE window, or touch the user's
real app, settings, Run value or install (L42, L46, F117); never start app.py or the exe in normal mode; prefer
deterministic checks (colours, coordinates) to timing (L59); run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-04-switch-knob/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
