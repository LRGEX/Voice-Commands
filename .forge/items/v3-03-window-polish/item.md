ITEM: v3-03 Window polish — a visible toggle knob in the light theme, no duplicated elements on a fast scrollbar drag, a faster theme switch
TIER: 2
KIND: code
risk: high
USER-SPEC: user 2026-12-06 I28 ("approved"), on the installed v3-01 build with a screenshot: "the light theme toggle still white", "dragging the scroll bar introduces duplication of elements when fast dragging", "switching dark to light or vice versa it's not instantaneous". The design (design/ui-v2.html, I13) stays: same look and layout; the design's switch has the knob INSIDE the track (CSS lines 66-70).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on the installed build, dev c7059dd):
1. Light theme: every CTkSwitch knob is white (`button_color` "#ffffff"). In CTk the knob is larger than the track and
   sticks out past its edges, so where it overlaps the card it is white on white: an OFF switch looks like a grey
   half-circle ("Sound on trigger" in the user's screenshot). v3-01 checked knob vs track and OFF track vs card, but NOT
   knob vs the card behind it — an Architect item gap (v3-01 item, fold 1, WANTED 5).
2. Dragging the scrollbar fast duplicates elements (stale copies of rows/cards stay painted for a moment). The mouse
   wheel is fine (v3-01: 48 px step).
3. Switching Dark <-> Light is visibly not instant (v3-01 measured: titlebar 187 ms + `set_appearance_mode` ~356-363 ms
   + ~165 ms repaint over ~790 Tk windows).

WANTED:
1. Knob visible in BOTH themes, ON and OFF: measured WCAG non-text contrast >= 3:1 between the knob and EVERY colour it
   touches when drawn — its track AND the card/background behind any part of the knob that is outside the track.
   Prefer the design's look: knob fully INSIDE the track (CTk geometry: e.g. `switch_height` / `button_length` /
   `border_width` with border = track colour — cite the installed ctk_switch.py / draw_engine.py lines), else a knob
   colour with the contrast. State the final geometry and colours.
2. Fast scrollbar drag: MEASURE the cause (cite CTk's ctk_scrollable_frame.py scrollbar command path; count redraws per
   drag step; Tk windows in the scrolled content). Fix so no stale copies remain visible: e.g. coalesce scroll commands
   to one per idle pass, `update_idletasks()` after each canvas move, or lighter rows (fewer Tk windows per Recent row:
   v3-01 investigator measured 14 Tk windows per row, CTk label 3.3-4.4 ms vs plain Tk label 1.2-1.6 ms per map) if the
   look stays the same. Prove the chosen fix with a measurable (redraw count / pending damage after a burst of
   scrollbar moves), not a screenshot.
3. Theme switch: measure the split again; target <= 150 ms to a fully repainted window, or explain the floor with
   numbers and make the switch ONE clean change (e.g. paint at alpha 0 then show, if that is shorter than the visible
   partial redraw — measure both).
4. If lighter Recent rows / Commands cards fix 2 and 3, apply them with the same look; report the open-time change too
   (v3-01: ~0.46 s to paint).
5. Keep: v3-01's open (no flash), the 48 px wheel step, the theme save without listener restart, the meter, tab
   switching, clicks, every existing test.

ARCHITECT NOTE (v3-02b investigator, measured): `window._clear()` calls `gc.collect()` (window.py ~2720), ~60-65 ms on
every editor/list rebuild — check whether it is on the theme-switch or scroll path before other fixes.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py`, tests.

TESTS (real CustomTkinter on the main thread; a window may be mapped only fully transparent AND off-screen and is always
withdrawn at alpha 0 afterwards; L56, L57):
- knob: for every CTkSwitch, dark + light, on + off: read the real drawn geometry (canvas item coords of knob and track)
  and colours; assert contrast >= 3:1 knob/track and knob/card wherever the knob extends beyond the track (or assert
  the knob is fully inside the track). REGRESSION: fails before the fix in light theme.
- scrollbar drag: a burst of N scrollbar `command` calls (moveto) — the measurable the investigator proves (e.g. one
  canvas move per idle pass, no pending stale region) — fails before the fix.
- theme: time to a fully repainted window, before vs after, as a same-run ratio (v3-00 style, L55); the listener is
  still not restarted.
- all existing tests green (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it). The Architect installs with
the user's OK; the user judges the look at v3.CP.

OUT OF SCOPE: recognition, listener, controller, the installer, the design's colours/layout/texts beyond the switch
knob, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, show a VISIBLE window, or
touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.
