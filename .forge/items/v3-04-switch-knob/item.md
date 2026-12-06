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
