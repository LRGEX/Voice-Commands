# Gate 2 request — item v3-04-switch-knob (2026-12-06T20:11:44.977Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE b88a482

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 223392 ms)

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
The runner writes .forge/items/v3-04-switch-knob/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
