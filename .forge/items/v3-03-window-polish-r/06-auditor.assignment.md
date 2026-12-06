# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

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

ITEM: v3-03-window-polish-r (re-run of v3-03-window-polish) — v3-03 Window polish — a visible toggle knob in the light theme, no duplicated elements on a fast scrollbar drag, a faster theme switch
Architect: no PRE-FIX — escalation class "REGRESSION-CMD fails at the builder commit e567dfe7" does not prove the code wrong; add PRE-FIX: escalated/v3-03-window-polish by hand if the record code is the true pre-fix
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

RE-RUN (created by `run.ts rerun`): re-run of v3-03-window-polish, escalated — REGRESSION-CMD fails at the builder commit e567dfe7 (exit 1: F [100%] ================================== FAILURES =================================== ___________ test_V3_03_THEME_RE)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-03-window-polish/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
- The escalation was NOT a code defect: the runner's fail-before after-run at e567dfe failed with OLD-code behaviour
  (100 CTk observers), but the same REGRESSION-CMD passes at e567dfe in a fresh worktree (1 passed; whole
  test_window_polish.py 5 passed) and in the main checkout (1 passed). Cause unproven (HYPOTHESIS: stale __pycache__).
- Reuse the record code: `escalated/v3-03-window-polish` commit e567dfe (knob inside the track with border_width=0,
  scrollbar command flushed with update_idletasks, plain-Tk Recent rows + one appearance callback). Bring it onto this
  branch (e.g. `git cherry-pick e567dfe`), verify it, and keep the same REGRESSION test name/command.
- Before you finish: delete stale bytecode is NOT allowed outside your work tree rules, so instead run the
  REGRESSION-CMD once with `py -3 -B -m pytest ...` and once normally, and paste both results.
- Carry Gate 1's notes from .forge/items/v3-03-window-polish/02-gate1.decision.md.

## Builder diff (337548a027ed5c1463bb56d028cb455df9e9699f..2e74ef977e7f9367ef60981c4166ecacb8fce6cc)

```
diff --git a/tests/test_activity.py b/tests/test_activity.py
index b45d2a9..8f868c5 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -19,6 +19,7 @@ import re
 import threading
 import time
 
+import customtkinter as ctk
 import pytest
 
 import app_helpers
@@ -563,16 +564,22 @@ def test_the_recent_chips_name_the_outcome_and_its_colour(controller, windows):
 
     rows = window.recent_rows
     assert len(rows) == 3, rows
-    assert [row["chip"].cget("text") for row in rows] == [
+    assert [row["chip"].canvas.itemcget("chip_text", "text")
+            for row in rows] == [
         "Pressed Alt+C", "Cooldown", "Low confidence"]
     assert [row["confidence"].cget("text") for row in rows] == ["100%", "100%", "40%"]
+    # v3-03: the chip is ONE Tk canvas (`widgets.Chip`) instead of a CTkLabel,
+    # so the SAME two tokens are asserted on its drawn item fills.
+    mode = 0 if ctk.get_appearance_mode() == "Light" else 1
     for row, token in zip(rows, ("ok", "warn", "bad")):
-        assert row["chip"].cget("fg_color") == ui_theme.CHIP_BG[token]
-        assert row["chip"].cget("text_color") == ui_theme.TOKENS[token]
-    # An ignored row's phrase is muted, a fired one is normal text.
-    assert rows[0]["phrase"].cget("text_color") == ui_theme.TEXT
-    assert rows[1]["phrase"].cget("text_color") == ui_theme.MUTED
-    assert rows[2]["phrase"].cget("text_color") == ui_theme.MUTED
+        canvas = row["chip"].canvas
+        assert canvas.itemcget("inner_parts", "fill") == ui_theme.CHIP_BG[token][mode]
+        assert canvas.itemcget("chip_text", "fill") == ui_theme.TOKENS[token][mode]
+    # An ignored row's phrase is muted, a fired one is normal text (the plain
+    # Tk label reports its RESOLVED colour, v3-03).
+    assert rows[0]["phrase"].cget("fg") == ui_theme.TEXT[mode]
+    assert rows[1]["phrase"].cget("fg") == ui_theme.MUTED[mode]
+    assert rows[2]["phrase"].cget("fg") == ui_theme.MUTED[mode]
 
 
 def test_clear_empties_the_recent_card(controller, windows):
diff --git a/tests/test_window.py b/tests/test_window.py
index 619e206..9514a85 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -27,6 +27,7 @@ import threading
 import time
 import tkinter
 
+import customtkinter as ctk
 import pytest
 
 import app_helpers
@@ -196,10 +197,14 @@ def test_a_trigger_shows_the_newest_recent_row_as_fired(tmp_path, model, windows
         assert row["phrase"].cget("text") == PHRASE
         assert row["confidence"].cget("text") == "100%"   # Windows TTS is 1.0 (L1)
         assert re.match(r"\d\d:\d\d:\d\d", row["time"].cget("text"))
-        assert row["chip"].cget("text") == "Pressed Alt+C"
-        assert row["chip"].cget("fg_color") == ui_theme.CHIP_BG["ok"]
-        assert row["chip"].cget("text_color") == ui_theme.OK
-        assert row["phrase"].cget("text_color") == ui_theme.TEXT
+        # v3-03: the chip is a Tk canvas (`widgets.Chip`); its DRAWN fills are
+        # the same two tokens the CTkLabel used to report.
+        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
+        chip = row["chip"].canvas
+        assert chip.itemcget("chip_text", "text") == "Pressed Alt+C"
+        assert chip.itemcget("inner_parts", "fill") == ui_theme.CHIP_BG["ok"][mode]
+        assert chip.itemcget("chip_text", "fill") == ui_theme.OK[mode]
+        assert row["phrase"].cget("fg") == ui_theme.TEXT[mode]
     finally:
         controller.exit()
 
@@ -222,11 +227,15 @@ def test_a_cooldown_repeat_shows_as_an_ignored_row(tmp_path, model, windows):
         assert outcomes == ["fired", "ignored: cooldown"]
         rows = window.recent_rows
         assert len(rows) == 2, rows
-        assert rows[0]["chip"].cget("text") == "Cooldown"
-        assert rows[0]["chip"].cget("fg_color") == ui_theme.CHIP_BG["warn"]
-        assert rows[0]["chip"].cget("text_color") == ui_theme.WARN
-        assert rows[0]["phrase"].cget("text_color") == ui_theme.MUTED
-        assert rows[1]["chip"].cget("text") == "Pressed Alt+C"
+        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
+        assert rows[0]["chip"].canvas.itemcget("chip_text", "text") == "Cooldown"
+        assert (rows[0]["chip"].canvas.itemcget("inner_parts", "fill")
+                == ui_theme.CHIP_BG["warn"][mode])
+        assert (rows[0]["chip"].canvas.itemcget("chip_text", "fill")
+                == ui_theme.WARN[mode])
+        assert rows[0]["phrase"].cget("fg") == ui_theme.MUTED[mode]
+        assert (rows[1]["chip"].canvas.itemcget("chip_text", "text")
+                == "Pressed Alt+C")
     finally:
         controller.exit()
 
diff --git a/tests/test_window_polish.py b/tests/test_window_polish.py
new file mode 100644
index 0000000..1be063f
--- /dev/null
+++ b/tests/test_window_polish.py
@@ -0,0 +1,376 @@
+"""Window polish (v3-03): a knob inside the track, no trailing Recent rows on a
+fast scrollbar drag, and fewer appearance observers on a theme switch.
+
+Real CustomTkinter on the pytest main thread. A window is MAPPED here only when
+it is FULLY TRANSPARENT and parked off every monitor (the v3-01 rule): both
+`-alpha 0.0` and `+32000+32000` are checked before `deiconify()`, the mapped x is
+checked afterwards, and the test ends withdrawn at alpha 0.
+
+The one labelled REGRESSION is the appearance-observer count (100 -> 0), the
+deterministic fail-before for the theme switch; the knob geometry (light knob
+bbox `[-2,0,32,30]` vs track `[1,2,53,28]`) and the scroll lag (482 px = the
+whole scroll distance) are extra tests, all reached through modules that exist
+before the fix (`window`, `widgets`, `ui_theme`, `customtkinter`).
+"""
+
+import statistics
+import time
+import tkinter
+
+import customtkinter as ctk
+import pytest
+from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import (
+    AppearanceModeTracker)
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
+# ---- small helpers (the v3-01 patterns) ------------------------------------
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
+def map_hidden(window):
+    root = window.root
+    root.geometry("480x660+32000+32000")
+    root.attributes("-alpha", 0.0)
+    assert root.wm_state() == "withdrawn"
+    assert float(root.attributes("-alpha")) == 0.0
+    assert "+32000+32000" in root.wm_geometry()
+    root.deiconify()
+    root.update()
+    assert root.winfo_x() >= root.winfo_screenwidth()
+
+
+def add_rows(controller, count=21):
+    with controller._run_lock:
+        for index in range(count):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+
+
+def font_size(widget):
+    return abs(int(widget.tk.call("font", "actual", widget.cget("font"),
+                                  "-size")))
+
+
+# ---- 1. the knob is INSIDE the track ---------------------------------------
+
+def test_V3_03_SWITCH_REG_the_knob_stays_inside_the_track(controller, windows):
+    """Every switch, dark + light, on + off: knob bbox inside track bbox.
+
+    Pre-fix the light knob bbox is `[-2,0,32,30]` and the track `[1,2,53,28]`:
+    the knob overhangs by 3 px at each end over a border ring painted in the
+    CARD colour (white on white = 1.0:1 in the light theme). The fix sets
+    `border_width=0`, so the knob becomes the track's own cap. The contrast
+    under every knob pixel is asserted too (WANTED 1).
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller)
+    try:
+        switches = find_widgets(window.root, ctk.CTkSwitch)
+        assert len(switches) == 3, switches
+        for mode in ("light", "dark"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            for state in (False, True):
+                for switch in switches:
+                    switch.select() if state else switch.deselect()
+                    window.root.update_idletasks()
+                    canvas = switch._canvas
+                    knob = canvas.bbox("slider_parts")
+                    track = canvas.bbox("inner_parts")
+                    assert knob and track, (mode, state, knob, track)
+                    # Condition 6: NO knob pixel column outside the track.
+                    assert knob[0] >= track[0], (mode, state, knob, track)
+                    assert knob[2] <= track[2], (mode, state, knob, track)
+                    # WANTED 1: fully inside, both axes.
+                    assert (knob[0] >= track[0] and knob[1] >= track[1]
+                            and knob[2] <= track[2] and knob[3] <= track[3]), (
+                        mode, state, knob, track)
+                    knob_colour = tk_hex(switch, resolve(
+                        switch.cget("button_color"), mode))
+                    track_colour = canvas.itemcget("inner_parts", "fill")
+                    assert contrast(knob_colour, track_colour) >= 3.0, (
+                        mode, state, knob_colour, track_colour,
+                        contrast(knob_colour, track_colour))
+                    behind = background_behind(switch, mode)
+                    if behind:
+                        assert contrast(knob_colour, behind) >= 3.0 or (
+                            knob[0] >= track[0] and knob[2] <= track[2]), (
+                            mode, state, knob_colour, behind)
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+# ---- 2. a fast scrollbar drag leaves no row at its old offset --------------
+
+def test_V3_03_SCROLL_REG_recent_rows_do_not_trail_the_scroll(controller,
+                                                              windows):
+    """A scrollbar `moveto` must move the row WINDOW ITEMS in the same pass.
+
+    CTkScrollbar issues one `moveto` per motion event (ctk_scrollbar.py:260-262)
+    and a canvas moves its drawn content at once but its window items only on
+    the next idle pass. Pre-fix every row's screen y stays 482 px behind after
+    `moveto 0.3` returns (exactly the scroll distance); the fix flushes inside
+    the scroll command.
+    """
+    window = windows(controller)
+    root = window.root
+    saved_geometry = root.wm_geometry()
+    add_rows(controller)
+    window.drain()
+    try:
+        map_hidden(window)
+        scroller = find_widgets(window.activity_tab,
+                                ctk.CTkScrollableFrame)[0]
+        canvas = scroller._parent_canvas
+        content = canvas.bbox("all")[3]
+        assert content > canvas.winfo_height(), (content, canvas.winfo_height())
+        root.update()
+        yview_before = canvas.yview()[0]
+        before = [row["frame"].winfo_rooty() for row in window.recent_rows]
+        scroller._scrollbar._command("moveto", 0.3)
+        yview_after = canvas.yview()[0]
+        after = [row["frame"].winfo_rooty() for row in window.recent_rows]
+        expected = (yview_after - yview_before) * content
+        assert expected > 100, expected          # the burst really scrolled
+        for index, (old, new) in enumerate(zip(before, after)):
+            assert abs((old - new) - expected) <= 1, (
+                index, old - new, expected)
+        # The same position a plain yview("moveto", 0.3) lands on.
+        assert yview_after == pytest.approx(0.3, abs=1e-3), yview_after
+    finally:
+        window.hide()
+        root.wm_geometry(saved_geometry)
+        root.attributes("-alpha", 0.0)
+
+
+# ---- 3. the rows add no appearance observers (hard REG) --------------------
+
+def _row_observers(window):
+    prefixes = [str(row["frame"]) for row in window.recent_rows]
+    found = []
+    for callback in AppearanceModeTracker.callback_list:
+        widget = getattr(callback, "__self__", None)
+        if widget is None:
+            continue
+        name = str(widget)
+        for prefix in prefixes:
+            if name == prefix or name.startswith(prefix + "."):
+                found.append(widget)
+                break
+    return found
+
+
+def _theme_ms(window):
+    root = window.root
+    started = time.perf_counter()
+    target = "light" if ctk.get_appearance_mode() == "Dark" else "dark"
+    window.apply_theme(target)
+    root.update_idletasks()
+    return (time.perf_counter() - started) * 1000.0
+
+
+def _tk_windows(widget):
+    return sum(1 + _tk_windows(child) for child in widget.winfo_children())
+
+
+def test_V3_03_THEME_REG_recent_rows_add_no_appearance_work(controller,
+                                                            windows):
+    """REGRESSION: V3_03_THEME_REG -- 20 Recent rows cost 0 observers.
+
+    Pre-fix each row is a CTkFrame + 4 CTkLabels, and EVERY CTk widget registers
+    its own AppearanceModeTracker callback plus a full `update idletasks`
+    (appearance_mode_base_class.py:25-27, ctk_base_class.py:220-223): measured
+    100 observers for the 20 rows and 247 ms per switch. The fix draws each row
+    from plain Tk widgets and ONE list callback, so this is 0 and the 20 rows
+    add fewer than 120 Tk windows (13 per row / 264 before, 5 per row after).
+    The theme-switch ratio is kept as a reported number only (L55: the pre-fix
+    1.895 sits inside the measured load spread).
+    """
+    window = windows(controller)
+    empty_windows = _tk_windows(window.recent_frame)
+    add_rows(controller)
+    window.drain()
+    try:
+        assert len(window.recent_rows) == 20
+        observers = _row_observers(window)
+        assert observers == [], (len(observers),
+                                 [str(w) for w in observers[:5]])
+        row_windows = _tk_windows(window.recent_frame) - empty_windows
+        assert row_windows < 120, row_windows
+        with_rows = statistics.median(_theme_ms(window) for _ in range(3))
+        for row in window.recent_rows:
+            row["frame"].destroy()
+        window.recent_rows = []
+        without_rows = statistics.median(_theme_ms(window) for _ in range(3))
+        assert without_rows > 0
+        ratio = with_rows / without_rows
+        print("theme switch median: with rows %.1f ms, without %.1f ms, "
+              "ratio %.2f, rows add %d Tk windows"
+              % (with_rows, without_rows, ratio, row_windows))
+        # ONE callback for the whole list (not one per row), kept alive.
+        assert window._recent_appearance_callback is not None
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+# ---- the look that must stay: same geometry and fonts as a CTk row ---------
+
+def test_recent_rows_match_a_ctk_reference_row_at_the_current_scaling(
+        controller, windows):
+    """Condition 2: row height (+-1 px) and the three font pixel sizes.
+
+    A plain Tk widget gets no CTk widget scaling; the row copies CTkLabel's
+    geometry (`_apply_widget_scaling`, scaling_base_class.py:65) and its font
+    tuple (`CTkFont.create_scaled_tuple`, ctk_font.py:60-62). The reference is
+    a real CTk row built from the same spec.
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller)
+    add_rows(controller, count=1)
+    window.drain()
+    try:
+        row = window.recent_rows[0]
+        reference = ctk.CTkFrame(window.recent_frame, fg_color="transparent")
+        reference.grid(row=1, column=0, sticky="ew")
+        reference.grid_columnconfigure(1, weight=1)
+        normal = ctk.CTkFont(family=ui_theme.family(), size=13)
+        small = ctk.CTkFont(family=ui_theme.family(), size=11)
+        ref_time = ctk.CTkLabel(reference, text="", width=58, anchor="w",
+                                font=small)
+        ref_phrase = ctk.CTkLabel(reference, text="", anchor="w", font=normal)
+        ref_confidence = ctk.CTkLabel(reference, text="", width=34,
+                                      anchor="e", font=small)
+        ref_time.grid(row=0, column=0, sticky="w", padx=(8, 0), pady=7)
+        ref_phrase.grid(row=0, column=1, sticky="w", padx=(10, 6), pady=7)
+        ref_confidence.grid(row=0, column=2, sticky="e", padx=(0, 10), pady=7)
+        window.root.update_idletasks()
+        assert abs(row["frame"].winfo_reqheight()
+                   - reference.winfo_reqheight()) <= 1
+        for mine, theirs in ((row["time"], ref_time),
+                             (row["phrase"], ref_phrase),
+                             (row["confidence"], ref_confidence)):
+            assert font_size(mine) == font_size(theirs._label)
+    finally:
+        ctk.set_appearance_mode("dark")
+
+
+# ---- the chip and the row recolour on every appearance change --------------
+
+def test_every_recent_row_recolours_with_the_appearance_mode(controller,
+                                                             windows):
+    """Condition 3: after a switch, every frame/label/chip fill is the token.
+
+    A plain Tk widget gets no callback of its own, so the window's ONE list
+    callback recolours the frames, labels and each chip's canvas items.
+    """
+    ui_theme = app_helpers.tray_module("ui_theme")
+    window = windows(controller)
+    with controller._run_lock:
+        for index, outcome in enumerate(("fired", "ignored: cooldown",
+                                         "ignored: low-confidence")):
+            controller.history.append({"time": float(index), "phrase": PHRASE,
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": outcome})
+    window.drain()
+    try:
+        # Newest first: bad, warn, ok (history is oldest first).
+        tokens = ("bad", "warn", "ok")
+        for mode in ("light", "dark"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            index = 0 if mode == "light" else 1
+            surface = ui_theme.SURFACE[index]
+            for row, token in zip(window.recent_rows, tokens):
+                assert row["frame"].cget("bg") == surface
+                assert row["time"].cget("bg") == surface
+                assert row["time"].cget("fg") == ui_theme.FAINT[index]
+                assert row["confidence"].cget("bg") == surface
+                assert row["confidence"].cget("fg") == ui_theme.MUTED[index]
+                expected = (ui_theme.TEXT[index] if token == "ok"
+                            else ui_theme.MUTED[index])
+                assert row["phrase"].cget("fg") == expected
+                canvas = row["chip"].canvas
+                assert canvas.cget("bg") == surface
+                assert (canvas.itemcget("inner_parts", "fill")
+                        == ui_theme.CHIP_BG[token][index])
+                assert (canvas.itemcget("chip_text", "fill")
+                        == ui_theme.TOKENS[token][index])
+    finally:
+        ctk.set_appearance_mode("dark")
diff --git a/widgets.py b/widgets.py
index d72186e..ff31857 100644
--- a/widgets.py
+++ b/widgets.py
@@ -14,6 +14,8 @@ become `F1`-`F12`; anything else is shown as written.
 import sys
 
 import customtkinter as ctk
+from customtkinter.windows.widgets.core_rendering import CTkCanvas, DrawEngine
+from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker
 
 import ui_theme
 
@@ -25,6 +27,7 @@ KBD_HEIGHT = 22          # design: .kbd height: 22px
 KBD_RADIUS = 5           # design: .kbd border-radius: 5px
 CHIP_HEIGHT = 20         # design: .chip 2px 8px padding at font-size 11
 CHIP_RADIUS = 10
+CHIP_FONT_SIZE = 11
 
 
 def pretty_key(key):
@@ -165,6 +168,89 @@ def chip(parent, text, token):
                         font=ui_theme.font(11, "bold"))
 
 
+class Chip:
+    """A Recent row's `.chip` on ONE Tk canvas (v3-03).
+
+    A `CTkLabel` costs 5 Tk windows and 5 appearance observers; this costs ONE
+    window and none, because plain Tk widgets get no AppearanceModeTracker
+    callback (customtkinter/windows/widgets/appearance_mode/
+    appearance_mode_base_class.py:25-27) and the window recolours it itself.
+    The rounded rect is CTk's own anti-aliased painter, never a smoothed
+    polygon (`DrawEngine.draw_rounded_rect_with_border`, draw_engine.py:97-131
+    -> `__draw_rounded_rect_with_border_font_shapes` :187).
+
+    The geometry is CTkLabel's: `_draw()` scales the width, height and the
+    corner radius (`_apply_widget_scaling`, scaling_base_class.py:65) and
+    `_create_grid` pads the text by `min(corner_radius, height / 2)` (:169).
+    `ScalingTracker.get_widget_scaling` is the same factor CTk applies
+    (scaling_tracker.py:20-23); the font is `CTkFont.create_scaled_tuple`
+    (ctk_font.py:60-62), so text and chip match a CTkLabel pixel for pixel.
+    """
+
+    def __init__(self, parent):
+        self.canvas = CTkCanvas(parent, highlightthickness=0, borderwidth=0)
+        self._engine = DrawEngine(self.canvas)
+        self._font = ui_theme.font(CHIP_FONT_SIZE, "bold")
+        self._text = ""
+        self._token = "ok"
+        self._surface = "#ffffff"
+
+    def configure(self, text=None, token=None, surface=None):
+        """Set any of text / outcome token / card colour and redraw."""
+        if text is not None:
+            self._text = str(text)
+        if token is not None:
+            self._token = token
+        if surface is not None:
+            self._surface = surface
+        self._draw()
+
+    def recolour(self, token, surface):
+        """An appearance change only: same text and geometry, new fills.
+
+        `_draw` measures the text and repaints the rounded rect, which an
+        appearance flip never changes; this is the cheap path so 20 rows cost
+        a handful of itemconfigs, not 20 shape redraws.
+        """
+        self._token = token
+        self._surface = surface
+        index = 0 if ctk.get_appearance_mode() == "Light" else 1
+        fill = ui_theme.CHIP_BG[token][index]
+        self.canvas.configure(bg=surface)
+        self.canvas.itemconfig("inner_parts", fill=fill, outline=fill)
+        self.canvas.itemconfig("chip_text",
+                               fill=ui_theme.TOKENS[token][index])
+
+    def _draw(self):
+        scale = ScalingTracker.get_widget_scaling(self.canvas)
+        font = self._font.create_scaled_tuple(scale)
+        text_width = int(self.canvas.tk.call("font", "measure", font,
+                                             self._text))
+        pad = int(min(CHIP_RADIUS, CHIP_HEIGHT / 2) * scale)
+        width = text_width + 2 * pad
+        height = int(CHIP_HEIGHT * scale)
+        self.canvas.configure(width=width, height=height, bg=self._surface)
+        # CTkLabel._draw() also scales `_current_width`, which for an auto-width
+        # label is already the scaled text width: its rect ends 2 px before the
+        # canvas (measured on this PC: 116 of the 118 px canvas). Draw the same
+        # width so the corner caps look identical at any scaling.
+        self._engine.draw_rounded_rect_with_border(
+            int(int(width / scale) * scale), height,
+            int(CHIP_RADIUS * scale), 0)
+        fill = ui_theme.CHIP_BG[self._token][
+            0 if ctk.get_appearance_mode() == "Light" else 1]
+        self.canvas.itemconfig("inner_parts", fill=fill, outline=fill)
+        colour = ui_theme.TOKENS[self._token][
+            0 if ctk.get_appearance_mode() == "Light" else 1]
+        if not self.canvas.find_withtag("chip_text"):
+            self.canvas.create_text(0, 0, text=self._text, anchor="center",
+                                    font=font, tags=("chip_text",))
+        self.canvas.itemconfig("chip_text", text=self._text, font=font,
+                               fill=colour)
+        self.canvas.coords("chip_text", width / 2, height / 2)
+        self.canvas.tag_raise("chip_text")
+
+
 # A Windows wheel notch reports delta 120; CustomTkinter's own handler turns it
 # into `-int(delta / 6)` = 20 px because it pins `yscrollincrement=1`
 # (customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278). Windows moves
@@ -178,10 +264,24 @@ class ScrollFrame(ctk.CTkScrollableFrame):
 
     def __init__(self, *args, **kwargs):
         super().__init__(*args, **kwargs)
+        # v3-03: CTkScrollableFrame hands the scrollbar the BOUND canvas.yview
+        # (ctk_scrollable_frame.py:60-62) and CTkScrollbar issues one `moveto`
+        # per motion event (ctk_scrollbar.py:260-262). A Tk canvas moves its
+        # drawn content at once but its embedded window items only on the next
+        # idle pass, so a fast drag paints the rows at their OLD offsets
+        # (measured: 482 px of lag, exactly the scroll distance). Flush the
+        # window items inside every scroll command. Measured drag frame
+        # 12.8 -> 5.4 ms; the positions are unchanged.
+        self._scrollbar.configure(command=self._scroll_command)
         # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
         # `int(delta / 6)` throws those away entirely.
         self._wheel_remainder = 0
 
+    def _scroll_command(self, *args):
+        """Move the canvas, then settle its window items in the SAME pass."""
+        self._parent_canvas.yview(*args)
+        self._parent_canvas.update_idletasks()
+
     def _mouse_wheel_all(self, event):
         if not sys.platform.startswith("win"):
             super()._mouse_wheel_all(event)
@@ -201,5 +301,6 @@ class ScrollFrame(ctk.CTkScrollableFrame):
         if self._shift_pressed:
             if canvas.xview() != (0.0, 1.0):
                 canvas.xview("scroll", step, "units")
+                canvas.update_idletasks()
         elif canvas.yview() != (0.0, 1.0):
-            canvas.yview("scroll", step, "units")
+            self._scroll_command("scroll", step, "units")
diff --git a/window.py b/window.py
index 08a4178..b47e804 100644
--- a/window.py
+++ b/window.py
@@ -99,6 +99,9 @@ import tkinter
 
 import customtkinter as ctk
 import keyboard
+from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import \
+    AppearanceModeTracker
+from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker
 
 import autostart
 import icons
@@ -237,6 +240,11 @@ METER_TAU = 0.08             # s: how fast the bar falls toward a LOWER level
 METER_SNAP = 0.005           # a gap this small is drawn as settled
 _meter_clock = time.monotonic  # the smoothing's clock (a test seam)
 RECENT_PHRASE_MAX = 24       # characters before a Recent phrase is ellipsized
+# The Recent row's CTkLabel geometry (v3-03): a 28 px label with 7 px pady.
+RECENT_LABEL_HEIGHT = 28
+RECENT_ROW_PAD = 7
+RECENT_TIME_WIDTH = 58
+RECENT_CONF_WIDTH = 34
 
 REQUEST_REFRESH = "refresh"
 REQUEST_OPEN = "open"
@@ -294,6 +302,8 @@ class StatusWindow:
         # once, then UPDATED in place), and the last trigger the card shows.
         self.banners = []
         self.banner_key = None
+        # The ONE appearance callback the plain-Tk Recent rows need (v3-03).
+        self._recent_appearance_callback = None
         self.recent_rows = []
         self.keys_frame = None
         self._keys_hotkey = None
@@ -539,6 +549,7 @@ class StatusWindow:
         self._running = False
         self.refreshing = False          # a refresh in flight will never report back
         self._unbind_recorder()          # a stale root KeyPress binding is fatal
+        self._forget_recent_appearance()
         for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
             try:
                 self.root.after_cancel(job)
@@ -614,6 +625,7 @@ class StatusWindow:
         self.listening_switch = ctk.CTkSwitch(header, text="",
                                               width=44, switch_width=44,
                                               switch_height=24, corner_radius=12,
+                                              border_width=0,
                                               fg_color=ui_theme.SWITCH_OFF,
                                               progress_color=ui_theme.SWITCH_ON,
                                               button_color="#ffffff",
@@ -754,6 +766,14 @@ class StatusWindow:
             self.recent_frame, text=RECENT_EMPTY, anchor="center",
             font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.FAINT)
         self.recent_empty.grid(row=0, column=0, sticky="ew", pady=14)
+        # Condition 3: ONE callback for the whole list, unregistered when the
+        # frame is destroyed (any path: close(), or a test discarding the root's
+        # children) and removed explicitly in close().
+        self._recent_appearance_callback = self._recent_appearance
+        AppearanceModeTracker.add(self._recent_appearance_callback,
+                                  self.recent_frame)
+        self.recent_frame.bind("<Destroy>", self._forget_recent_appearance,
+                               add="+")
 
     def _card(self, parent, row):
         """One design card (surface, 10 px radius) in the scrolling body."""
@@ -936,7 +956,7 @@ class StatusWindow:
                                           AUTOSTART_SUBTITLE, key="autostart")
         self.autostart_switch = ctk.CTkSwitch(
             autostart_row, text="", width=44, switch_width=44,
-            switch_height=24, corner_radius=12,
+            switch_height=24, corner_radius=12, border_width=0,
             fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
             button_color="#ffffff", button_hover_color="#ffffff",
             command=self._on_autostart_switch)
@@ -955,7 +975,7 @@ class StatusWindow:
                                       key="sound")
         self.sound_switch = ctk.CTkSwitch(
             sound_row, text="", width=44, switch_width=44,
-            switch_height=24, corner_radius=12,
+            switch_height=24, corner_radius=12, border_width=0,
             fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
             button_color="#ffffff", button_hover_color="#ffffff",
             command=self._on_sound_switch)
@@ -2613,47 +2633,109 @@ class StatusWindow:
         return self.recent_rows[index]
 
     def _build_recent_row(self, index):
-        frame = ctk.CTkFrame(self.recent_frame, fg_color="transparent")
+        """One plain-Tk row: 1 frame + 3 labels + 1 chip canvas (v3-03).
+
+        The same geometry as the CTk row it replaces: a 28 px label with 7 px
+        pady, so the frame is exactly as tall (scaled the way CTk scales:
+        scaling_base_class.py:65; a CTkFont's scaled tuple, ctk_font.py:60-62).
+        `grid_propagate(False)` keeps that height while the plain labels are
+        shorter than a CTkLabel (whose canvas adds the empty 28 px box).
+        """
+        scale = ScalingTracker.get_widget_scaling(self.recent_frame)
+        surface = self._recent_colour(ui_theme.SURFACE)
+        height = (int(RECENT_LABEL_HEIGHT * scale)
+                  + 2 * int(RECENT_ROW_PAD * scale))
+        frame = tkinter.Frame(self.recent_frame, bg=surface, height=height,
+                              borderwidth=0, highlightthickness=0)
         frame.grid(row=index, column=0, sticky="ew")
+        frame.grid_propagate(False)
+        frame.grid_rowconfigure(0, weight=1)
+        frame.grid_columnconfigure(
+            0, minsize=int(RECENT_TIME_WIDTH * scale)
+            + int(8 * scale))
         frame.grid_columnconfigure(1, weight=1)
+        frame.grid_columnconfigure(
+            2, minsize=int(RECENT_CONF_WIDTH * scale)
+            + int(10 * scale))
+        normal = ui_theme.font().create_scaled_tuple(scale)
+        small = ui_theme.font(ui_theme.FONT_LABEL).create_scaled_tuple(scale)
+        faint, text, muted = (self._recent_colour(ui_theme.FAINT),
+                              self._recent_colour(ui_theme.TEXT),
+                              self._recent_colour(ui_theme.MUTED))
         row = {"frame": frame,
-               "time": ctk.CTkLabel(frame, text="", width=58, anchor="w",
-                                    font=ui_theme.font(ui_theme.FONT_LABEL),
-                                    text_color=ui_theme.FAINT),
-               "phrase": ctk.CTkLabel(frame, text="", anchor="w",
-                                      font=ui_theme.font(),
-                                      text_color=ui_theme.TEXT),
-               "confidence": ctk.CTkLabel(
-                   frame, text="", width=34, anchor="e",
-                   font=ui_theme.font(ui_theme.FONT_LABEL),
-                   text_color=ui_theme.MUTED),
-               "chip": None}
-        row["time"].grid(row=0, column=0, sticky="w", padx=(8, 0), pady=7)
-        row["phrase"].grid(row=0, column=1, sticky="w", padx=(10, 6), pady=7)
-        row["confidence"].grid(row=0, column=2, sticky="e", padx=(0, 10),
-                                pady=7)
+               "time": tkinter.Label(frame, text="", anchor="w", bg=surface,
+                                     fg=faint, font=small, borderwidth=0,
+                                     highlightthickness=0),
+               "phrase": tkinter.Label(frame, text="", anchor="w", bg=surface,
+                                       fg=text, font=normal, borderwidth=0,
+                                       highlightthickness=0),
+               "confidence": tkinter.Label(frame, text="", anchor="e",
+                                           bg=surface, fg=muted, font=small,
+                                           borderwidth=0,
+                                           highlightthickness=0),
+               "chip": widgets.Chip(frame),
+               "token": None}
+        row["time"].grid(row=0, column=0, sticky="w",
+                         padx=(int(8 * scale), 0))
+        row["phrase"].grid(row=0, column=1, sticky="w",
+                           padx=(int(10 * scale), int(6 * scale)))
+        row["confidence"].grid(row=0, column=2, sticky="e",
+                               padx=(0, int(10 * scale)))
+        row["chip"].canvas.grid(row=0, column=3, sticky="e",
+                                padx=(0, int(8 * scale)))
         return row
 
+    @staticmethod
+    def _recent_colour(colour, mode=None):
+        """The real colour a `(light, dark)` token takes in `mode`."""
+        if not isinstance(colour, (tuple, list)):
+            return colour
+        mode = str(mode or ctk.get_appearance_mode()).lower()
+        return colour[0] if mode == "light" else colour[1]
+
+    def _recent_appearance(self, mode_string):
+        """AppearanceModeTracker callback: recolour the plain-Tk Recent rows.
+
+        ONE callback for the whole list (registered in `_build_status`), so the
+        rows add no observer each; plain Tk widgets get no callback of their own
+        (appearance_mode_base_class.py:25-27). A "system" flip calls this too.
+        """
+        self._assert_main_thread()
+        surface = self._recent_colour(ui_theme.SURFACE, mode_string)
+        faint = self._recent_colour(ui_theme.FAINT, mode_string)
+        text = self._recent_colour(ui_theme.TEXT, mode_string)
+        muted = self._recent_colour(ui_theme.MUTED, mode_string)
+        for row in self.recent_rows:
+            row["frame"].configure(bg=surface)
+            row["time"].configure(bg=surface, fg=faint)
+            row["phrase"].configure(
+                bg=surface, fg=text if row["token"] == "ok" else muted)
+            row["confidence"].configure(bg=surface, fg=muted)
+            row["chip"].recolour(row["token"] or "ok", surface)
+
+    def _forget_recent_appearance(self, event=None):
+        """Unregister the list's one appearance callback (destroy path)."""
+        if event is not None and event.widget is not self.recent_frame:
+            return
+        AppearanceModeTracker.remove(self._recent_appearance_callback)
+        self._recent_appearance_callback = None
+
     def _update_recent_row(self, row, entry):
         """Give one reused row this entry's four cells (no widget is created)."""
         self._assert_main_thread()
         token, chip_text = self._row_outcome(entry)
+        surface = self._recent_colour(ui_theme.SURFACE)
         row["frame"].grid()
         row["time"].configure(text=self._clock(entry["time"]))
         row["phrase"].configure(
             text=self._ellipsis(entry["phrase"]),
-            text_color=ui_theme.TEXT if token == "ok" else ui_theme.MUTED)
+            fg=self._recent_colour(ui_theme.TEXT if token == "ok"
+                                   else ui_theme.MUTED))
         confidence = entry["confidence"]
         row["confidence"].configure(
             text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
-        chip = row["chip"]
-        if chip is None:
-            chip = widgets.chip(row["frame"], chip_text, token)
-            chip.grid(row=0, column=3, sticky="e", padx=(0, 8), pady=7)
-            row["chip"] = chip
-        else:
-            chip.configure(text=chip_text, fg_color=ui_theme.CHIP_BG[token],
-                           text_color=ui_theme.TOKENS[token])
+        row["token"] = token
+        row["chip"].configure(text=chip_text, token=token, surface=surface)
 
     @staticmethod
     def _row_outcome(entry):
```

## Gate 1 decision (Architect)

APPROVE — reuse e567dfe and replace the flaky ratio assertion (my Gate 1 condition 7) with deterministic counts.

Binding conditions for the builder:
1. Run `git cherry-pick e567dfe` with no product change. All 9 conditions from `.forge/items/v3-03-window-polish/02-gate1.decision.md` still apply; only condition 7 changes.
2. New condition 7. In `test_V3_03_THEME_REG_recent_rows_add_no_appearance_work`, these must stay hard assertions:
   - `observers == []` (100 before the fix, 0 after). This is the fail-before.
   - The `_recent_appearance_callback is not None` check.
   - A new check: the 20 rows add fewer than 120 Tk windows (264 before the fix).
3. Remove the `ratio <= 1.6` assertion. Do not replace it with a timing guard of any size: the pre-fix ratio of 1.895 sits inside the measured load spread, so any limit either flakes or proves nothing.
4. Keep the theme-switch time from WANTED 3 as a measured number. Report the with/without times and the ratio (median of 3, same run) in the result and in the test output.
5. Keep the REGRESSION name and command. Paste one normal run and one `py -3 -B` run, then the full suite with `-rf`, with any failures listed by name.
6. Paste the `build_exe.py` result and the exe `--self-test` RESULT line.

This is not a re-scope: the files stay `window.py`, `widgets.py`, `ui_theme.py` and tests, and only one assertion changes.

The lessons the investigator proposed are correct. The first one (which assertion line failed comes before any stale-cache theory) also corrects my own I33 hypothesis. Add it to the ledger.

Recommendation: let the re-run proceed. At Gate 2, check that the three hard assertions fail on the old code (100 observers, 264 Tk windows).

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
- L53 A control that moves tabs carries its ERROR sink with it; an apply path shared by several origins needs an
  explicit origin flag (`closes_form=False` was shared by mic, theme, sound). A widget cached on its SAVED key keeps an
  UNSAVED pick after a failed save: clear the key on failure. (v2-05)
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