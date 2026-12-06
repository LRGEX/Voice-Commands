# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (adace746a9e5403f8e60b4fa0d0a300f9920f1c9..b88a4829d9612ac9f58ae62082ed9ddbb42b6187)

```
diff --git a/tests/test_window_switch_ring.py b/tests/test_window_switch_ring.py
new file mode 100644
index 0000000..b8ee404
--- /dev/null
+++ b/tests/test_window_switch_ring.py
@@ -0,0 +1,333 @@
+"""The switch knob sits on a ring of TRACK colour (v3-04, user I34).
+
+Real CustomTkinter on the pytest main thread. Nothing here is mapped: the
+switches live in the window's own withdrawn root, so no window is ever shown.
+
+The geometry is read from the REAL canvas (customtkinter 6.0.0): the knob is
+two anti-aliased circle items, `slider_oval_1_a`/`_b`, whose centre is
+`canvas.coords(tag)[:2]` and whose radius is half the abs of the item's font
+size (ctk_canvas.py:82-95: `create_aa_circle` draws a font glyph of
+`-radius * 2`). The track's outer outline is the switch canvas itself
+(`canvas.cget("width"/"height")`, set from `switch_width`/`switch_height` in
+ctk_switch.py:108-111). The gap is therefore measured from scaled values, never
+hard-coded: this PC runs at 125 % widget scaling.
+
+`window` and `widgets` exist before this item's fix, so a missing class fails
+as a plain assertion (L18), never as a load error.
+"""
+
+import tkinter
+
+import customtkinter as ctk
+import pytest
+from customtkinter.windows.widgets.scaling.scaling_tracker import (
+    ScalingTracker)
+
+import app_helpers
+
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+write_settings = app_helpers.write_settings
+
+
+@pytest.fixture(scope="session")
+def shared_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def controller(tmp_path, model):
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    yield made
+    made.exit()
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+# ---- helpers (the v3-01/v3-03 patterns) ------------------------------------
+
+def find_widgets(widget, kind):
+    found = [widget] if isinstance(widget, kind) else []
+    for child in widget.winfo_children():
+        found.extend(find_widgets(child, kind))
+    return found
+
+
+def resolve(colour, mode):
+    if isinstance(colour, (tuple, list)):
+        return colour[0] if mode == "light" else colour[1]
+    return colour
+
+
+def _channel(value):
+    value = value / 255.0
+    return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4
+
+
+def luminance(hex_colour):
+    value = hex_colour.lstrip("#")
+    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
+    return (0.2126 * _channel(red) + 0.7152 * _channel(green)
+            + 0.0722 * _channel(blue))
+
+
+def contrast(first, second):
+    high, low = sorted((luminance(first), luminance(second)), reverse=True)
+    return (high + 0.05) / (low + 0.05)
+
+
+def tk_hex(widget, colour):
+    try:
+        red, green, blue = widget.winfo_rgb(colour)
+    except tkinter.TclError:
+        return colour
+    return "#%02x%02x%02x" % (red // 257, green // 257, blue // 257)
+
+
+def background_behind(widget, mode):
+    node = getattr(widget, "master", None)
+    while node is not None:
+        try:
+            colour = node.cget("fg_color")
+        except Exception:                  # noqa: BLE001 - not every widget has one
+            colour = None
+        if colour not in (None, "", "transparent"):
+            return tk_hex(node, resolve(colour, mode))
+        node = getattr(node, "master", None)
+    return None
+
+
+def knob_geometry(canvas):
+    """(centre x, centre y, radius) of the real aa-circle knob item."""
+    coords = canvas.coords("slider_oval_1_a")
+    assert len(coords) == 2, coords       # an aa circle keeps its radius in the font
+    centre_x, centre_y = float(coords[0]), float(coords[1])
+    font = str(canvas.itemcget("slider_oval_1_a", "font"))
+    radius = abs(int(font.split()[-1])) / 2.0
+    return centre_x, centre_y, radius
+
+
+def track_size(canvas):
+    return float(canvas.cget("width")), float(canvas.cget("height"))
+
+
+def ring_gap(canvas):
+    """The smallest distance from the knob's edge to the track's outer outline."""
+    centre_x, centre_y, radius = knob_geometry(canvas)
+    width, height = track_size(canvas)
+    return min(centre_x - radius, centre_y - radius,
+               width - (centre_x + radius),
+               height - (centre_y + radius))
+
+
+def visible_ring_gap(canvas):
+    """The gap the eye sees: the knob item's own bbox to the canvas outline.
+
+    CTkCanvas's shape glyph is a few px wider than its geometric radius
+    (measured: radius 9 -> bbox left 2 at 100 %), so the real ring is smaller
+    than `ring_gap`; the design's 3 px still leaves >= 2 px at 100 % and
+    125 %.
+    """
+    left, top, right, bottom = canvas.bbox("slider_parts")
+    width, height = track_size(canvas)
+    return min(left, top, width - right, height - bottom)
+
+
+def topmost_fill(canvas, x, y):
+    """The fill of the topmost visible canvas item at one point."""
+    for item in reversed(canvas.find_overlapping(x, y, x, y)):
+        if canvas.itemcget(item, "state") == "hidden":
+            continue
+        try:
+            fill = canvas.itemcget(item, "fill")
+        except tkinter.TclError:
+            continue
+        if fill:
+            return fill
+    return None
+
+
+def track_fill(canvas, checked):
+    """The track colour the knob's ring must sit on."""
+    return canvas.itemcget("progress_parts" if checked else "inner_parts",
+                           "fill")
+
+
+def assert_ring(switch, mode, checked):
+    """The real canvas: inset knob, ring of track colour, no card-coloured edge."""
+    canvas = switch._canvas
+    centre_x, centre_y, radius = knob_geometry(canvas)
+    width, height = track_size(canvas)
+    gap = ring_gap(canvas)
+    assert gap >= 2, (mode, checked, gap, centre_x, centre_y, radius,
+                      width, height)
+    visible_gap = visible_ring_gap(canvas)
+    assert visible_gap >= 2, (mode, checked, visible_gap, canvas.bbox(
+        "slider_parts"), width, height)
+    # The knob is entirely inside the track's outer outline.
+    assert centre_x - radius >= 0, (mode, checked, centre_x, radius)
+    assert centre_y - radius >= 0, (mode, checked, centre_y, radius)
+    assert centre_x + radius <= width, (mode, checked, centre_x, radius, width)
+    assert centre_y + radius <= height, (mode, checked, centre_y, radius, height)
+    # The OFF switch must not keep the accent circle that CTk paints under the
+    # full-height knob (progress_parts); it would show as a blue halo.
+    assert canvas.itemcget("progress_parts", "state") == (
+        "normal" if checked else "hidden"), (mode, checked)
+    # No parent-background border ring (the v3-03 rule: border_width 0).
+    assert not canvas.find_withtag("border_parts"), (mode, checked)
+    expected = track_fill(canvas, checked)
+    # ONE pixel outside the knob item's real bbox on each side: the visible ring.
+    left, top, right, bottom = canvas.bbox("slider_parts")
+    for x, y in ((left - 1, centre_y), (right + 1, centre_y),
+                 (centre_x, top - 1), (centre_x, bottom + 1)):
+        assert topmost_fill(canvas, x, y) == expected, (
+            mode, checked, x, y, topmost_fill(canvas, x, y), expected)
+    knob = tk_hex(switch, resolve(switch.cget("button_color"), mode))
+    card = background_behind(switch, mode)
+    assert contrast(knob, expected) >= 3.0, (
+        mode, checked, knob, expected, contrast(knob, expected))
+    assert card and contrast(expected, card) >= 3.0, (
+        mode, checked, expected, card, contrast(expected, card))
+
+
+def all_switches(window):
+    switches = find_widgets(window.root, ctk.CTkSwitch)
+    assert len(switches) == 3, switches
+    return switches
+
+
+# ---- the labelled REGRESSION ----------------------------------------------
+
+def test_V3_04_SWITCH_RING_REG_the_knob_sits_on_track_colour(controller,
+                                                              windows):
+    """REGRESSION: V3_04_SWITCH_RING_REG -- light OFF knob edge gap is 0.
+
+    Pre-fix a CTkSwitch knob is exactly `switch_height` tall (ctk_switch.py
+    :209/:217 pass `_corner_radius` as the button's corner radius;
+    draw_engine.py:996-997 put its centre at y=`button_corner_radius`), so with
+    `border_width=0` the white knob's outer edge IS the track's cap: the light
+    OFF gap measures 0 and the white knob touches the white card. The fix
+    shrinks the aa-circle radius to `corner_radius - 3`, leaving a ring of track
+    colour on all four sides in every theme and state.
+    """
+    window = windows(controller)
+    try:
+        switches = all_switches(window)
+        for mode in ("light", "dark"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            for checked in (False, True):
+                for switch in switches:
+                    switch.select() if checked else switch.deselect()
+                    window.root.update_idletasks()
+                    assert_ring(switch, mode, checked)
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+# ---- the ring follows every state path ------------------------------------
+
+def test_the_ring_follows_select_deselect_and_a_theme_switch(controller,
+                                                             windows):
+    window = windows(controller)
+    try:
+        switches = all_switches(window)
+        for switch in switches:
+            switch.select()
+            window.root.update_idletasks()
+            assert_ring(switch, "light" if ctk.get_appearance_mode() == "Light"
+                        else "dark", True)
+            switch.deselect()
+            window.root.update_idletasks()
+            assert_ring(switch, "light" if ctk.get_appearance_mode() == "Light"
+                        else "dark", False)
+        for mode in ("light", "dark"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            for switch in switches:
+                for checked in (False, True):
+                    switch.select() if checked else switch.deselect()
+                    window.root.update_idletasks()
+                    assert_ring(switch, mode, checked)
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+def test_the_ring_survives_a_refused_sound_toggle_that_reverts(tmp_path, model,
+                                                               windows):
+    """A click that cannot be saved is put back: the knob returns to OFF."""
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert window.sound_switch.get() == 0
+        window.sound_switch.toggle()          # the real click path
+        window.drain()
+        window.root.update_idletasks()
+        assert window.sound_switch.get() == 0
+        assert_ring(window.sound_switch, "light" if ctk.get_appearance_mode()
+                    == "Light" else "dark", False)
+    finally:
+        controller.exit()
+
+
+def test_hover_keeps_the_ring_and_the_knob_colour(controller, windows):
+    window = windows(controller)
+    try:
+        window.apply_theme("light")
+        window.root.update_idletasks()
+        for switch in all_switches(window):
+            switch.deselect()
+            window.root.update_idletasks()
+            switch._on_enter()
+            window.root.update_idletasks()
+            assert_ring(switch, "light", False)
+            canvas = switch._canvas
+            assert canvas.itemcget("slider_parts", "fill") == tk_hex(
+                switch, resolve(switch.cget("button_hover_color"), "light"))
+            switch._on_leave()
+            window.root.update_idletasks()
+            assert_ring(switch, "light", False)
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+def test_the_ring_at_widget_scaling_125(controller, windows):
+    """Scaled values only: the knob radius must stay a positive int and the
+    ring >= 2 px at 125 % TOTAL widget scaling.
+
+    `ScalingTracker.widget_scaling` multiplies the window's DPI factor
+    (scaling_tracker.py:18-20), so the user value is derived from the DPI
+    factor instead of assuming 100 %.
+    """
+    window = windows(controller)
+    saved = ScalingTracker.widget_scaling
+    try:
+        for switch in all_switches(window):
+            dpi = ScalingTracker.window_dpi_scaling_dict[
+                ScalingTracker.get_window_root_of_widget(switch)]
+            ScalingTracker.set_widget_scaling(1.25 / dpi)
+            window.root.update_idletasks()
+            assert ScalingTracker.get_widget_scaling(switch) == pytest.approx(
+                1.25, abs=0.01)
+            for checked in (False, True):
+                switch.select() if checked else switch.deselect()
+                window.root.update_idletasks()
+                _x, _y, radius = knob_geometry(switch._canvas)
+                assert float(radius).is_integer(), (radius,)
+                assert int(radius) > 0, (radius,)
+                assert_ring(switch, "light" if ctk.get_appearance_mode()
+                            == "Light" else "dark", checked)
+            ScalingTracker.set_widget_scaling(saved)
+            window.root.update_idletasks()
+    finally:
+        ScalingTracker.set_widget_scaling(saved)
+        window.root.update_idletasks()
+        ctk.set_appearance_mode("dark")
diff --git a/ui_theme.py b/ui_theme.py
index 74a5082..48e2164 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -45,6 +45,11 @@ ACCENT_2 = ("#3a86e8", "#3a86e8")
 # 3.65; dark knob/off 4.83, off/card 3.41, off/win 3.71, knob/on 3.65).
 SWITCH_OFF = ("#7c8494", "#6b7280")
 SWITCH_ON = ACCENT_2
+# The inset knob (v3-04): white in both themes, as measured against the ring it
+# now sits on -- knob/track 3.76 light-off, 4.83 dark-off, 3.65 on; ring/card
+# 3.76, 3.41, 3.65 (dark-on 4.52). The design's #c9ced8 off knob is only 2.38:1
+# against SWITCH_OFF, so white stays in both states.
+SWITCH_KNOB = ("#ffffff", "#ffffff")
 OK = ("#35c97a", "#35c97a")
 WARN = ("#f2b13e", "#f2b13e")
 BAD = ("#ef5d5d", "#ef5d5d")
diff --git a/widgets.py b/widgets.py
index ff31857..79144d6 100644
--- a/widgets.py
+++ b/widgets.py
@@ -29,6 +29,57 @@ CHIP_HEIGHT = 20         # design: .chip 2px 8px padding at font-size 11
 CHIP_RADIUS = 10
 CHIP_FONT_SIZE = 11
 
+# The design's .switch (design/ui-v2.html:66-70): a 3 px track-coloured gap
+# between the knob and the track's edge. The knob is drawn by CTkSwitch as two
+# anti-aliased font circles (`slider_oval_1_a`/`_b`, draw_engine.py:942-947);
+# its radius must be reduced after every draw to make that gap.
+SWITCH_KNOB_GAP = 3
+
+
+class Switch(ctk.CTkSwitch):
+    """A CTkSwitch whose knob is the design's inset knob (v3-04).
+
+    MEASURED on customtkinter 6.0.0: `CTkSwitch._draw` passes
+    `_corner_radius` as the knob's `button_corner_radius` (ctk_switch.py:209,
+    :217), and `draw_engine.py:996-997` centres the two circle halves at
+    y=`button_corner_radius`, so the knob is ALWAYS `switch_height` tall and
+    `border_width` only shrinks `inner_parts` (the track), never the knob
+    (ctk_switch.py:224-231). The knob is therefore shrunk here, after the
+    base's draw, by setting the aa-circle radius through `CTkCanvas.coords`
+    (ctk_canvas.py:82-95: the radius is the item's font size / 2).
+
+    `_apply_widget_scaling` (scaling_base_class.py:65-72) keeps the radius an
+    int, as CTkCanvas's radius->glyph table requires (ctk_canvas.py:65-72).
+    Every path that changes the state or the appearance goes through `_draw`
+    (ctk_switch.py:406-408 `set`, :419-422 `select`/`deselect`; theme and
+    scaling: ctk_base_class.py:220-222), so the ring follows clicks,
+    programmatic selects, reverts and a theme switch.
+
+    The geometry assumes the design's track: `switch_height == 2 *
+    corner_radius` (44 x 24, r12 here). With `border_width=0` the canvas IS
+    the track's outer outline.
+    """
+
+    def __init__(self, *args, **kwargs):
+        super().__init__(*args, **kwargs)
+        assert self._switch_height == 2 * self._corner_radius, (
+            "the inset knob assumes switch_height == 2 * corner_radius")
+
+    def _draw(self, no_color_updates=False):
+        super()._draw(no_color_updates)
+        radius = self._apply_widget_scaling(
+            self._corner_radius - SWITCH_KNOB_GAP)
+        for tag in ("slider_oval_1_a", "slider_oval_1_b"):
+            coords = self._canvas.coords(tag)
+            self._canvas.coords(tag, coords[0], coords[1], radius)
+        # In the OFF state CTk still paints the full accent circle under the
+        # knob (`progress_parts`); the full-height knob used to hide it. With
+        # the smaller knob it would show as a blue halo, so it follows the
+        # checked state. Only the item's `state` changes, never its fill, so
+        # CTk's colour invariant (ctk_switch.py:222) still holds.
+        self._canvas.itemconfig(
+            "progress_parts", state="normal" if self._check_state else "hidden")
+
 
 def pretty_key(key):
     """The keycap label for one part of a hotkey ("c" -> "C", "f1" -> "F1")."""
diff --git a/window.py b/window.py
index b47e804..a0b076f 100644
--- a/window.py
+++ b/window.py
@@ -621,16 +621,16 @@ class StatusWindow:
                                             text_color=ui_theme.MUTED)
         self.header_subtitle.grid(row=1, column=1, sticky="w")
         # The design's .switch: 44 x 24, the switch tracks when off/on (v3-01:
-        # readable in both themes), white knob.
-        self.listening_switch = ctk.CTkSwitch(header, text="",
-                                              width=44, switch_width=44,
-                                              switch_height=24, corner_radius=12,
-                                              border_width=0,
-                                              fg_color=ui_theme.SWITCH_OFF,
-                                              progress_color=ui_theme.SWITCH_ON,
-                                              button_color="#ffffff",
-                                              button_hover_color="#ffffff",
-                                              command=self._on_switch)
+        # readable in both themes), white knob. v3-04: widgets.Switch insets the
+        # knob by 3 px and keeps a ring of TRACK colour around it in every state.
+        self.listening_switch = widgets.Switch(
+            header, text="", width=44, switch_width=44,
+            switch_height=24, corner_radius=12, border_width=0,
+            fg_color=ui_theme.SWITCH_OFF,
+            progress_color=ui_theme.SWITCH_ON,
+            button_color=ui_theme.SWITCH_KNOB,
+            button_hover_color=ui_theme.SWITCH_KNOB,
+            command=self._on_switch)
         self.listening_switch.grid(row=0, column=2, rowspan=2, sticky="e")
 
     def _build_tabs(self, parent):
@@ -954,11 +954,12 @@ class StatusWindow:
         # at python.exe + app.py); the reason label says why.
         autostart_row = self._setting_row(general, 1, AUTOSTART_TITLE,
                                           AUTOSTART_SUBTITLE, key="autostart")
-        self.autostart_switch = ctk.CTkSwitch(
+        self.autostart_switch = widgets.Switch(
             autostart_row, text="", width=44, switch_width=44,
             switch_height=24, corner_radius=12, border_width=0,
             fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
-            button_color="#ffffff", button_hover_color="#ffffff",
+            button_color=ui_theme.SWITCH_KNOB,
+            button_hover_color=ui_theme.SWITCH_KNOB,
             command=self._on_autostart_switch)
         self.autostart_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                                    padx=(12, 0))
@@ -973,11 +974,12 @@ class StatusWindow:
         # by the controller on `vcv-sound`, never by the window.
         sound_row = self._setting_row(general, 4, SOUND_TITLE, SOUND_SUBTITLE,
                                       key="sound")
-        self.sound_switch = ctk.CTkSwitch(
+        self.sound_switch = widgets.Switch(
             sound_row, text="", width=44, switch_width=44,
             switch_height=24, corner_radius=12, border_width=0,
             fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
-            button_color="#ffffff", button_hover_color="#ffffff",
+            button_color=ui_theme.SWITCH_KNOB,
+            button_hover_color=ui_theme.SWITCH_KNOB,
             command=self._on_sound_switch)
         self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                                padx=(12, 0))
```

## Gate 1 decision (Architect)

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

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L54 Prove a change to how audio reaches Vosk OFFLINE: wrap the REAL KaldiRecognizer, hash every AcceptWaveform payload
  + keep every Result() JSON, diff against the real pre-change module. CTk 6.0.0 `mainloop()` runs an `update()` prelude
  before `_window_exists`: a test clicks Exit only after it. `time.monotonic()` steps ~15.6 ms on Windows. (v2-06)
  A silent cue is not an error: `PlaySound(SND_MEMORY)` returns OK for a 30 ms cue nobody hears. Gate cues on
  measurables (>= 120 ms, RMS vs a known-heard tone, raised-cosine edges) and confirm by ear. (v2-07)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L58 Time a test SERIALLY (xdist -n8 inflated tests 3-6x). A stuck-listener test may patch `JOIN_TIMEOUT` to 0.25 s when the
  run is held on a test Event (restore before cleanup). `window._clear()`'s `gc.collect()` costs ~60 ms per rebuild. (v3-02b)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).