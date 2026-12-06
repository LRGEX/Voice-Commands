All probes ran read-only (HEAD `dbc4fd1` unchanged, only the runner's own `.forge` files untracked). Scratch scripts live in `%TEMP%\vcv-v303`. Report:

```
ITEM / TIER
v3-03 Window polish (knob visible in light, no duplicate rows on a fast scrollbar drag, faster theme
switch) / Tier 2, KIND code, risk high.

SYMPTOM
Not reproduced as pixels (a window may only be mapped fully transparent + off-screen, so no screenshot);
the three mechanisms were measured instead, on the real StatusWindow (real CTk 6.0.0, real Vosk model,
480x660 mapped at +32000+32000, alpha 0, withdrawn afterwards). Widget scaling on this PC = 1.25.
1. knob: real canvas item coords — knob bbox off [-2,0,32,30] / on [22,0,56,30]; visible track
   (inner_parts) [1,2,53,28] on a 55x30 canvas. The knob overhangs the track by 3 px at each end and
   2 px top/bottom, over a border ring painted in the CARD colour: white knob vs light card = 1.0:1
   (measured fills: knob #ffffff, ring #ffffff light / #1c1f26 dark). That is the "grey half-circle".
2. scroll: 30 drag motions (Button-1 + B1-Motion on the real scrollbar) -> 30 canvas moves, 1 per event.
   MEASURED after `canvas.yview("moveto",0.3)` returns: every Recent row's row-frame is still at its OLD
   screen y — offset error 482 px = exactly the scroll distance (161 px for moveto 0.1) — and only
   settles to 0 after one idle pass. One mapped drag frame costs 12.8 ms median (18 ms earlier run) with
   the 20 CTk rows; the drag reports every ~8-16 ms, so the paint/idle pass is outrun and a frame shows
   the scrolled background with the row windows ghosted at their old offsets.
3. theme: medians of 7 in one run: 247 ms with the 20 CTk Recent rows, 148 ms with the same 20 rows as
   plain Tk widgets, 129 ms with no rows at all. (Hidden Commands+Settings tabs would be another 87 ms:
   61 ms with them destroyed.) Titlebar DWM 0.1 ms, final repaint 0.3 ms.

ROOT CAUSE
1. MEASURED. window.py:614-620 / :937-941 / :956-960 pass corner_radius=12 and NO border_width, so CTk's
   theme default 3 applies (assets/themes/dark-blue.json:51, ctk_switch.py:75). CTk fills the 3 px border
   ring with the parent's bg because border_color defaults to "transparent" (ctk_switch.py:223-229), and
   the knob is always switch_height tall: _draw() passes corner_radius in the button_corner_radius slot
   (ctk_switch.py:204-216) and the font_shapes painter spans the knob from y=0 to y=height
   (draw_engine.py:938-1010). v3-01 checked knob/off and off/card but never knob/card: the knob's overhang
   is white on white in the light theme (1.0:1) — the 3:1 numbers in ui_theme.py:40-45 only hold where the
   knob overlaps the track.
   Fix geometry measured: border_width=0 -> knob bbox [-2,0,32,30] inside track [-2,-1,56,31] in both
   states and themes (the knob becomes exactly the track's cap; only track colours are ever under it:
   knob/off 3.76 light & 4.83 dark, knob/on 3.65 both).
2. MEASURED. ctk_scrollable_frame.py:60-62 hands the scrollbar the BOUND `self._parent_canvas.yview`
   captured at construction, and ctk_scrollbar.py:260-262 issues exactly one `moveto` per motion event —
   no coalescing anywhere. A canvas scroll moves the canvas' drawn content immediately but its window
   items (each Recent row = 13 Tk windows, 260 of the window's 492) only on the NEXT idle pass
   (measured lag = the whole scroll distance, above). Therefore the class the user sees is a frame where
   the content moved and the rows did not.
3. MEASURED. ctk.set_appearance_mode -> AppearanceModeTracker.update_callbacks -> every registered CTk
   widget runs CTkBaseClass._set_appearance_mode (ctk_base_class.py:220-223) = _draw() plus a FULL
   `update idletasks` (205 idle passes counted inside one switch). Cost is ~1.2 ms per registered widget;
   the 20 CTk Recent rows are 100 of the 203 observers (5 CTk widgets each) = ~200 ms of the 247.
   Suppressing the inner idle passes and doing one at the end is NOT faster (measured 249 vs 269 ms).
   The Architect's gc note does not apply: window.py:2720 gc.collect() (24 ms measured) is reached only
   from window.py:1213, 1918, 2381, 2479 (editor/banner/keys rebuilds), never from apply_theme or a scroll.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- window.py (:614-620, :937-941, :956-960): add `border_width=0` to all three switches; keep 44x24,
  corner_radius=12, fg=SWITCH_OFF, progress=SWITCH_ON, button #ffffff. Geometry: the knob is the track's
  own cap (no card-coloured ring in the product at all).
- widgets.py ScrollFrame: install our own scrollbar command (`self._scrollbar.configure(command=...)`) that
  does `self._parent_canvas.yview(*args)` then `self._parent_canvas.update_idletasks()`, and route
  `_mouse_wheel_all` through the same helper. Measured: row-window lag 482 px -> 0 px, drag frame
  12.8 -> 5.4 ms, queued burst 60.4 -> 38.9 ms.
- window.py _build_recent_row/_update_recent_row/apply_theme: build the 20 Recent rows from plain Tk
  widgets (Frame + 3 Labels, sharing one CTkFont — a CTkFont is a tkinter.font.Font) with the chip drawn
  on a 1-window tkinter.Canvas (rounded rect 10 px + text item), and recolour them from apply_theme.
  Measured: theme 247 -> 144 ms (<=150), observers 203 -> 103, Tk windows 492 -> 332, tray open
  393 -> 275 ms, drag frame 9-21 -> 0-9 ms. Keep the row dict keys (frame/time/phrase/confidence/chip),
  the reuse-in-place and the max-20 behaviour.
- REGRESSION tests, new file tests/test_window_polish.py (real CTk on the main thread; the scroll test must
  map the window transparent + off-screen — on a withdrawn root the window items never settle, measured):
  * test_V3_03_SWITCH_REG_knob_stays_inside_the_track — for all 3 switches, dark+light, on+off: read
    canvas.bbox("slider_parts") vs canvas.bbox("inner_parts") and the item fills; assert the knob bbox is
    inside the track bbox and every fill under the knob has contrast >= 3. Today: off [-2,0,32,30] vs
    [1,2,53,28] -> fails.
  * test_V3_03_SCROLL_REG_row_windows_do_not_trail_the_scroll — settle, record
    `frame.winfo_rooty() - (canvas.winfo_rooty() + frame.winfo_y() - yview0*content)` per row, call
    `scroller._scrollbar._command("moveto", 0.3)`, assert every offset moved by <= 1 px. Today: 482 px.
  * test_V3_03_THEME_REG_recent_rows_add_no_appearance_work — count the CTk appearance observers under
    window.recent_frame (today 100, must be 0) plus a same-run median ratio of 3: ms(switch with 20 rows) /
    ms(switch with the rows removed) <= 1.6 (today ~1.9-2.5, after ~1.1). The ratio is the noisy part; the
    observer count carries the deterministic fail-before.
  Run: `py -3 -m pytest -q -rf tests/test_window_polish.py`
- Must stay green: the whole suite (`py -3 -m pytest -q`), in particular tests/test_window_responsiveness.py
  (scroll step 48 px, no-flash open, switch tokens/contrast, theme save without listener restart),
  tests/test_unit? no — tests/test_activity.py (Recent rows), tests/test_window.py, tests/test_ui_shell.py.
  tests/test_activity.py:566-571 reads `row["chip"].cget("fg_color")/("text_color")`; a canvas chip changes
  that assertion to the canvas item fills — name the change in the result.

ALTERNATIVES CONSIDERED
- Knob COLOUR instead of geometry: to clear 3:1 against BOTH the white light card (luminance 1.0) and the
  #7c8494 track (0.229) the knob would have to be near-black (Y <= 0.043) in light mode — throws away the
  design's white knob and leaves a 3 px knob notch hanging outside the track's pill. Rejected: same edit
  size, worse look.
- Coalesce the scrollbar commands with after_idle (the item's first suggestion): MEASURED to coalesce
  nothing — 30 queued motions produced 31 applies, because Tk runs the idle callback between two queued
  motion events — and it would not remove the ghost rows anyway (the canvas still moves one idle pass
  before its window items). Rejected in favour of the flush command.
- Hide the window (alpha 0) during the theme switch and show it after: all of the cost is inside
  set_appearance_mode (130-260 ms of _draw + idle work), so hiding saves nothing — it swaps a progressive
  redraw for a same-length blank interval. Rejected.

RISK / BLAST RADIUS
- border_width=0 changes drawing only: no API/behaviour change; the colours, the 44x24 size, the header
  layout and the disabled (source-built) autostart switch are unchanged. Must NOT change: SWITCH_OFF /
  SWITCH_ON / the white knob, the 3:1 tokens, any other widget's look.
- The scroll flush runs `update idletasks` inside a Tk callback, so pending idle work (CTk geometry) runs
  earlier than before; the 48 px wheel step, the sub-notch remainder and every scrollbar drag must still
  land on the same positions (test_V3_01_SCROLL_REG covers the step). ScrollFrame serves all three tabs.
- Lighter rows must keep the Activity list's look (fonts, paddings, chip tint + 10 px radius, ellipsis),
  the "build once, update in place" reuse and the id-stability tests, and must be recoloured on a theme
  change (plain Tk widgets get no AppearanceModeTracker callback — if that is forgotten the rows stay
  dark on a white card). _clear's gc.collect discipline (L22) must keep working on the new row widgets.
- The theme switch must still save settings.json without restarting the listener (v3-01 test) and must not
  withdraw/deiconify the root.

QUESTION FOR ARCHITECT
The chip decides the target: all-plain rows land at 144 ms (<=150) but need the chip as our own 1-window
canvas and the 3 chip-colour assertions in tests/test_activity.py:566-571 adapted; keeping the chip a
CTkLabel keeps the exact look and those tests but lands at 174 ms (target missed). Which do you take?

## LESSONS PROPOSED
- A Tk canvas scrolls its DRAWN content at once but moves its embedded window items only on the next idle
  pass: measured 482 px of lag right after canvas.yview("moveto",0.3), 0 after one update_idletasks; a
  `yview` + `update_idletasks` in the scrollbar command also made the drag frame CHEAPER (12.8 -> 5.4 ms).
- after_idle does NOT coalesce queued Tk motion events: 30 queued B1-Motion events produced 31 applies.
  Do not plan a "one move per idle pass" fix without measuring the apply count first.
- CTk's appearance switch costs ~1.2 ms per registered widget and forces one full `update idletasks` per
  widget (205 counted in one switch); coalescing those into one pass is not faster (249 vs 269 ms). The
  only real lever is FEWER CTk widgets: 20 CTk rows = 100 observers = ~100 ms.
- window._clear()'s gc.collect() is ~24 ms here and is NOT on the theme-switch or scroll path (only the
  editor/banner/keys rebuilds call it).
- A CTkSwitch knob is always switch_height tall (corner_radius is passed as the knob's corner radius), so
  it can never be inset inside the track; `border_width=0` is the only way to keep it off the card colour.
```
