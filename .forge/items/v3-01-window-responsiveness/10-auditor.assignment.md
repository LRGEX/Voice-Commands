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

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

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

ITEM: v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
TIER: 2
KIND: code
risk: high
USER-SPEC: (folds: ledger I24 light-theme switch contrast, I25 slow theme switch) user 2026-12-06 I17 ("the new UI is perfect, although its responsiveness is somewhat lacking") + I22 ("v3.0 for now") + the user's report: "switching is kinda fine, clicking is fine, scrolling is slow, opening window from tray has visual white glitches and slow kinda". The design (design/ui-v2.html, I13) stays as it is: same look, same layout.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, on the installed 2.1.0):
1. Scrolling is slow. Each tab is a `ctk.CTkScrollableFrame` (`window.py:611` Activity, `:742` Commands, `:826`
   Settings); the Activity Recent list (up to 20 rows with chips) and the Commands cards are the long ones.
2. Opening the window from the tray (`window.py:457` `show()` → `root.deiconify()`) shows white areas for a moment
   (unpainted Tk/canvas backgrounds before CTk draws) and feels slow.
Tab switching and clicks are fine — do not regress them.

WANTED:
1. MEASURE first (investigator), on this PC, real CustomTkinter:
   - scroll: the Tk main-thread time per scroll step (`<MouseWheel>` event → idle) on each tab with realistic content
     (20 Recent rows; 6 command cards), and what CTk does per step (cite the installed
     customtkinter/windows/widgets/ctk_scrollable_frame.py lines: scroll increment, `_mouse_wheel_all`, canvas
     redraws). Say why it is slow: per-step cost, too small a scroll increment, or redraw of every child.
   - open: time from `show()` to the first fully painted frame, and which widgets are white first (root bg, canvas bg,
     titlebar). Cite the CTk/Tk lines (ctk_tk.py deiconify / titlebar code).
   Report numbers, not guesses.
2. FIX scrolling so it feels smooth: e.g. a larger, OS-like scroll step, cheaper rows (fewer nested CTk frames/canvases
   per row if a lighter widget gives the same look), no full re-layout per step. Same look.
3. FIX opening: no white flash (e.g. root/canvas backgrounds set to the theme colour before first map; show the window
   fully transparent, paint with `update_idletasks()`, then make it opaque; keep the built window and only deiconify),
   and faster to fully painted. Dark, light and system themes all without a flash.
4. Keep: tab switching and click behaviour, the 100 ms drain, the meter (v2-06), every existing test.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py` if needed, tests.

TESTS (real CustomTkinter on the main thread; all lessons):
- A window may be MAPPED in tests only when it is fully transparent (`-alpha 0`) AND placed off-screen, so nothing ever
  appears on the user's desktop; it is always destroyed afterwards. State how you check both before mapping.
- scroll: main-thread time per scroll step on the Recent list with 20 rows, before vs after (REGRESSION: the
  per-step cost or the step count to scroll the list must fail before the fix — choose the measurable the investigator
  proves is the cause; make it machine-independent, v3-00 style: compare against a baseline measured in the same run
  or count work (redraws/configure calls), not a fixed ms bound).
- open: the root and every scroll canvas have the theme background BEFORE the first map (dark + light) — read the
  real Tk `bg` values; the window is never opaque before its first idle paint (record the `-alpha` sequence).
- tab switch / clicks / meter / drain: existing tests stay green unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it). The Architect installs
only with the user's OK; the user judges the feel at checkpoint v3.CP.

FOLDED REQUIREMENTS (binding, same weight as the sections above; numbering continues them):
FOLD into v3-01 (user I24, 2026-12-06): "like it loads white and changes to dark when [opening], also light theme has the toggles colored, the button itself is white so it merges with the background"
Add to SYMPTOM:
3. Light theme: the CTkSwitch knob (white / design #c9ced8 off-knob on --surface-3) merges with the light card
   background, so a switch's state and position are hard to see. (The design CSS lines 66-70 have the same weakness in
   light mode: knob #c9ced8 on a light surface-3.)
Add to WANTED:
5. Switches readable in BOTH themes: measured WCAG non-text contrast >= 3:1 between the knob and its track, and
   between the OFF track and the card behind it, in dark AND light, on and off (compute from the real CTk widget
   colours read back from the widgets, L47). Keep the design's look otherwise (accent track when on); the smallest
   token change that reaches 3:1 (e.g. a darker light-theme off-track, or a knob border/shade). State the colours chosen.
Add to TESTS:
- switches: read the real `button_color`/`fg_color`/`progress_color` of every CTkSwitch in both themes and assert the
  contrast ratios >= 3:1 (REGRESSION: fails before the fix in light theme).
Add to SCOPE: `ui_theme.py` light tokens for the switch.

FOLD 2 into v3-01 (user I25, 2026-12-06): "switching themes is slow also"
Add to SYMPTOM:
4. Switching the theme (Settings → Appearance Dark/Light/System) is slow. CTk's `set_appearance_mode` redraws every
   widget; the app may also rebuild or re-key its own views (`_render_theme`) and saves settings + restarts the
   listener through the ONE apply path (window.py ~2680 `_start_apply(..., theme=...)`) — a listener restart for a
   theme change may be part of the delay.
Add to WANTED:
6. Measure the theme switch: total time, split into CTk redraw, app re-render, and the save/apply path (does a theme
   change restart the listener? if yes, it must not: a theme is a UI-only setting — save it without a listener
   restart, keeping the atomic save and the "never claims what the file does not hold" rule). Then make it faster.
Add to TESTS:
- a theme change saves settings.json and does NOT restart the listener (count listener starts; REGRESSION if the
  pre-fix restarts it); the switch is applied to every widget (existing theme tests stay green).

OUT OF SCOPE: recognition, listener, controller logic, the installer, the design itself (colours, layout, texts),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call (Tk
`wm attributes -alpha`: cite the Tk docs or tkinter source); only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a VISIBLE window, or touch the user's real app, settings, Run value or
install (L42, L46); the user's installed VoiceCommands.exe is running and holds the mutex — never start app.py or the
exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (d59287c4184c2f9069f2a69aecda05063a713b5b..384502ae28e03ae921684a3056a7c97412afa99f)

```
diff --git a/tests/test_window.py b/tests/test_window.py
index a8ebdba..ab343df 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -480,20 +480,28 @@ def test_the_close_button_hides_the_window_and_keeps_listening(controller, windo
     window = windows(controller)
     assert controller.start_listener() is True
     assert app_helpers.wait_until(lambda: controller.listening)
-    # v3-01 mapping rule: mapped off every monitor and fully transparent.
-    window.root.geometry("480x660+32000+32000")
-    window.root.attributes("-alpha", 0.0)
-    window.show()
-    assert window.root.wm_state() != "withdrawn"
-    assert window.root.winfo_x() >= window.root.winfo_screenwidth()
-
-    close_command = window.root.protocol("WM_DELETE_WINDOW")
-    assert close_command
-    window.root.tk.call(close_command)        # the window manager's close button
-
-    assert window.root.wm_state() == "withdrawn"
-    assert controller.listening is True
-    assert app_helpers.listener_threads() != [] or controller.listening
+    # v3-01 mapping rule: mapped off every monitor and fully transparent. The
+    # shared session root is restored afterwards, so later tests can still top
+    # it (it was left at alpha 0 / +32000+32000 before).
+    saved_alpha = window.root.attributes("-alpha")
+    saved_geometry = window.root.wm_geometry()
+    try:
+        window.root.geometry("480x660+32000+32000")
+        window.root.attributes("-alpha", 0.0)
+        window.show()
+        assert window.root.wm_state() != "withdrawn"
+        assert window.root.winfo_x() >= window.root.winfo_screenwidth()
+
+        close_command = window.root.protocol("WM_DELETE_WINDOW")
+        assert close_command
+        window.root.tk.call(close_command)    # the window manager's close button
+
+        assert window.root.wm_state() == "withdrawn"
+        assert controller.listening is True
+        assert app_helpers.listener_threads() != [] or controller.listening
+    finally:
+        window.root.attributes("-alpha", saved_alpha)
+        window.root.geometry(saved_geometry)
     controller.exit()
 
 
diff --git a/tests/test_window_responsiveness.py b/tests/test_window_responsiveness.py
index a0bcf89..5a1a356 100644
--- a/tests/test_window_responsiveness.py
+++ b/tests/test_window_responsiveness.py
@@ -9,8 +9,11 @@ after mapping and withdraws the window again. Nothing can appear on the user's
 desktop.
 
 The modules this file exercises (`window`, `widgets`, `ui_theme`, `controller`)
-already exist before the fix, so every test reaches the defect through code the
-pre-fix tree has: a regression fails as an assertion, never as a load error.
+already exist before the fix, so each test reaches the code under change
+without importing anything new: a defect shows as an assertion, never as a load
+error. Tests that PIN behaviour that was already correct (the pre-map background
+and the visible-path show) pass before the fix by design; only
+`test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines` must fail there.
 """
 
 import ctypes
@@ -168,6 +171,93 @@ def test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines(controller, win
         root.attributes("-alpha", 1.0)
 
 
+def test_every_tab_wheel_step_is_os_like(tmp_path, model, windows):
+    """The same 48 px step on all three tabs, not only the Recent list.
+
+    Each scroller gets a tall filler so it really overflows at 480x660; one
+    notch must then move >= 40 px of content on Activity, Commands and Settings.
+    """
+    window_module = app_helpers.tray_module("window")
+    commands = [{"phrase": f"phrase number {index}", "hotkey": "alt+f9",
+                 "min_confidence": 0.9, "cooldown_sec": 3}
+                for index in range(6)]
+    path = write_settings(tmp_path / "settings.json", commands)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller, own_root=True)
+    root = window.root
+    try:
+        for index in range(21):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+        window.drain()
+        scrollers = (find_widgets(window.activity_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.commands_tab, ctk.CTkScrollableFrame)
+                     + find_widgets(window.settings_tab, ctk.CTkScrollableFrame))
+        assert len(scrollers) == 3, scrollers
+        for scroller in scrollers:
+            tall = ctk.CTkFrame(scroller, width=10, height=1200,
+                                fg_color="transparent")
+            tall.grid(row=100, column=0, sticky="ew")
+        map_hidden(window)
+        measured = 0
+        for tab, attribute in ((window_module.ACTIVITY_TAB, "activity_tab"),
+                               (window_module.COMMANDS_TAB, "commands_tab"),
+                               (window_module.SETTINGS_TAB, "settings_tab")):
+            window.tabs.set(tab, from_button_callback=True)
+            root.update()
+            scroller = find_widgets(getattr(window, attribute),
+                                    ctk.CTkScrollableFrame)[0]
+            canvas = scroller._parent_canvas
+            content = canvas.bbox("all")[3]
+            view = canvas.winfo_height()
+            assert content > view, (tab, content, view)
+            before = canvas.yview()[0]
+            canvas.event_generate("<MouseWheel>", delta=-120, when="now")
+            root.update()
+            moved = (canvas.yview()[0] - before) * content
+            assert moved >= 40, f"{tab}: one notch moved {moved:.1f} px"
+            measured += 1
+        assert measured == 3
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
+def test_a_small_wheel_delta_is_not_dropped(controller, windows):
+    """120 one-unit wheel reports move the same 48 px as one notch.
+
+    CTk's own handler floors a sub-6 delta report to 0 px and the first fix
+    floored anything below 3 delta units (`int(delta / 120 * 48)`), so a
+    high-resolution wheel moved at a fraction of the intended step; the fix
+    accumulates the remainder. Pre-fix this moves 0 px.
+    """
+    window = windows(controller)
+    root = window.root
+    with controller._run_lock:
+        for index in range(21):
+            controller.history.append({"time": float(index),
+                                       "phrase": f"phrase {index}",
+                                       "hotkey": "alt+c", "confidence": 1.0,
+                                       "outcome": "fired"})
+    window.drain()
+    try:
+        map_hidden(window)
+        scroller = find_widgets(window.activity_tab, ctk.CTkScrollableFrame)[0]
+        canvas = scroller._parent_canvas
+        content = canvas.bbox("all")[3]
+        before = canvas.yview()[0]
+        for _ in range(120):
+            canvas.event_generate("<MouseWheel>", delta=-1, when="now")
+        root.update()
+        moved = (canvas.yview()[0] - before) * content
+        assert moved >= 40, f"120 one-unit reports moved {moved:.1f} px of content"
+    finally:
+        window.hide()
+        root.attributes("-alpha", 1.0)
+
+
 # ---- opening from the tray: transparent until the first paint ----------------
 
 def test_show_is_transparent_until_the_first_paint(controller, windows):
@@ -226,6 +316,79 @@ def test_show_is_transparent_until_the_first_paint(controller, windows):
             < events.index(("update",)) < events.index(("alpha", 1.0)))
 
 
+def test_show_of_a_visible_window_only_lifts_it(controller, windows):
+    """An already visible window must not blink: no alpha write, lift only.
+
+    The window is first mapped transparent and off every monitor (map_hidden),
+    so it stays invisible while `show()` takes the visible branch.
+    """
+    window = windows(controller)
+    root = window.root
+    map_hidden(window)
+    events = []
+    original_attributes = root.attributes
+    original_lift = root.lift
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            events.append(("alpha", args[1]))
+        return original_attributes(*args)
+
+    def lift(*args, **kwargs):
+        events.append(("lift",))
+        return original_lift(*args, **kwargs)
+
+    root.attributes = attributes
+    root.lift = lift
+    try:
+        window.show()
+        assert root.wm_state() == "normal"
+        assert root.winfo_x() >= root.winfo_screenwidth()
+    finally:
+        root.attributes = original_attributes
+        root.lift = original_lift
+        window.hide()
+
+    assert events == [("lift",)], events
+
+
+def test_show_restores_a_minimised_window(controller, windows):
+    """A minimised window is deiconified again, transparent and off-screen.
+
+    `lift()` alone leaves an iconic window iconic (measured on this PC); the
+    pre-fix show() always deiconified, so a state branch that treats "iconic" as
+    visible is a regression. The alpha writes are recorded but forwarded as 0.0,
+    so the mapped window stays fully transparent as well as off-screen.
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    map_hidden(window)
+    events = []
+    original_attributes = root.attributes
+
+    def attributes(*args):
+        if len(args) > 1 and args[0] == "-alpha":
+            events.append(("alpha", float(args[1])))
+            return original_attributes("-alpha", 0.0)
+        return original_attributes(*args)
+
+    try:
+        root.iconify()
+        root.update()
+        assert root.wm_state() == "iconic"
+        root.attributes = attributes
+        window.show()
+        root.attributes = original_attributes
+        assert root.wm_state() == "normal"
+        assert root.winfo_x() >= root.winfo_screenwidth()
+        assert events[0] == ("alpha", 0.0), events
+        assert ("alpha", 1.0) in events, events
+    finally:
+        root.attributes = original_attributes
+        window.close()
+        ctk.set_appearance_mode("dark")
+
+
 def test_root_and_every_scroll_canvas_are_theme_coloured_before_first_map(
         controller, windows):
     """The real Tk `bg` of the root and all three scroll canvases, dark + light.
@@ -260,7 +423,7 @@ def test_root_and_every_scroll_canvas_are_theme_coloured_before_first_map(
 # ---- switches readable in both themes ---------------------------------------
 
 def test_switches_keep_3_to_1_contrast_in_both_themes(controller, windows):
-    """REGRESSION (fold I24): knob/off, knob/on and off/backdrop are all >= 3:1.
+    """(fold I24): knob/off, knob/on and off/backdrop are all >= 3:1 in both.
 
     The colours are the real ones CTk returns from `button_color`, `fg_color`
     and `progress_color`; they are resolved for the mode actually applied, and
@@ -293,39 +456,63 @@ def test_switches_keep_3_to_1_contrast_in_both_themes(controller, windows):
         ctk.set_appearance_mode("dark")
 
 
-def test_the_switch_tokens_keep_the_accent_and_add_readable_tracks():
-    """The design's accent is unchanged; only the switch tracks get new tokens."""
+def test_the_switch_tokens_are_the_real_widget_colours(controller, windows):
+    """L47: the switch tokens are pinned by MEASURING the real CTk widgets.
+
+    Every one of the three switches must carry SWITCH_OFF / SWITCH_ON in both
+    modes (the knob stays the design's white); the accent itself is unchanged
+    and is pinned by test_ui_shell.py.
+    """
     ui_theme = app_helpers.tray_module("ui_theme")
-    assert ui_theme.ACCENT == ("#4c9eff", "#4c9eff")
-    assert ui_theme.SWITCH_ON == ui_theme.ACCENT_2
-    assert ui_theme.SWITCH_OFF != ui_theme.SURFACE_3
+    window = windows(controller, own_root=True)
+    try:
+        switches = find_widgets(window.root, ctk.CTkSwitch)
+        assert len(switches) == 3, switches
+        for mode in ("dark", "light"):
+            window.apply_theme(mode)
+            window.root.update_idletasks()
+            off = resolve(ui_theme.SWITCH_OFF, mode)
+            on = resolve(ui_theme.SWITCH_ON, mode)
+            for switch in switches:
+                assert resolve(switch.cget("fg_color"), mode) == off, (mode, off)
+                assert resolve(switch.cget("progress_color"), mode) == on, (mode, on)
+        assert ui_theme.SWITCH_ON == ui_theme.ACCENT_2
+        assert ui_theme.SWITCH_OFF != ui_theme.SURFACE_3
+    finally:
+        window.close()
+        ctk.set_appearance_mode("dark")
 
 
-def test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw(controller,
-                                                                   windows):
-    """Gate 1 note 5: DWM attribute 20 reads back 1 (dark) / 0 (light).
+def test_a_theme_change_never_withdraws_or_redeiconifies_the_window(
+        controller, windows):
+    """Gate 1 note 5: DWM attribute 20 reads back 1 (dark) / 0 (light), and no
+    Tk-level withdraw/deiconify runs on the way.
 
     The class flag stops CTk withdrawing the root on an appearance change
     (ctk_tk.py:276-331), so the window's own DwmSetWindowAttribute call keeps
     the titlebar correct. DwmGetWindowAttribute reads the value back on the
-    real HWND. The visual repaint itself cannot be observed in a hidden test;
-    what is pinned is the attribute and the absence of a withdraw/deiconify.
+    real HWND. The calls are recorded at the Tk layer (`tkinter.Wm.withdraw` /
+    `deiconify`), because CTk bypasses a Tk-instance patch with
+    `super().withdraw()` and `self.state(...)` (ctk_tk.py:284-325). Patching an
+    instance method would not see the 561 -> 187 ms withdraw this pins out.
     https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
     """
     window = windows(controller, own_root=True)
     root = window.root
     hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
     calls = []
-    original_deiconify = root.deiconify
-    original_withdraw = root.withdraw
+    original_deiconify = tkinter.Wm.deiconify
+    original_withdraw = tkinter.Wm.withdraw
 
-    def deiconify(*args, **kwargs):
-        calls.append("deiconify")
-        return original_deiconify(*args, **kwargs)
+    def deiconify(widget, *args, **kwargs):
+        if widget is root:
+            calls.append("deiconify")
+        return original_deiconify(widget, *args, **kwargs)
 
-    def withdraw(*args, **kwargs):
-        calls.append("withdraw")
-        return original_withdraw(*args, **kwargs)
+    def withdraw(widget, *args, **kwargs):
+        if widget is root:
+            calls.append("withdraw")
+        return original_withdraw(widget, *args, **kwargs)
 
     def titlebar():
         value = ctypes.c_int(-1)
@@ -334,16 +521,47 @@ def test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw(controller,
             ctypes.sizeof(value))
         return result, value.value
 
-    root.deiconify = deiconify
-    root.withdraw = withdraw
+    tkinter.Wm.deiconify = deiconify
+    tkinter.Wm.withdraw = withdraw
     try:
-        for mode, expected in (("dark", 1), ("light", 0)):
+        for mode, expected in (("light", 0), ("dark", 1), ("light", 0)):
             window.apply_theme(mode)
             assert titlebar() == (0, expected), mode
-        assert calls == [], calls
     finally:
-        root.deiconify = original_deiconify
-        root.withdraw = original_withdraw
+        tkinter.Wm.deiconify = original_deiconify
+        tkinter.Wm.withdraw = original_withdraw
+        window.close()
+        ctk.set_appearance_mode("dark")
+    assert calls == [], calls
+
+
+def test_a_system_theme_change_still_recolours_the_titlebar(controller,
+                                                           windows):
+    """The class flag must not lose the titlebar on a live OS theme change.
+
+    In "system" mode the appearance tracker calls the root's
+    `_set_appearance_mode` (ctk_tk.py:333-337); with the flag set, CTk's own
+    body is skipped, so the window routes that call to its DWM write. Driving
+    the root callback directly is exactly the path the tracker uses.
+    https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
+    """
+    window = windows(controller, own_root=True)
+    root = window.root
+    hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
+
+    def titlebar():
+        value = ctypes.c_int(-1)
+        result = ctypes.windll.dwmapi.DwmGetWindowAttribute(
+            ctypes.c_void_p(hwnd), ctypes.c_uint(20), ctypes.byref(value),
+            ctypes.sizeof(value))
+        return result, value.value
+
+    try:
+        window.apply_theme("system")
+        for resolved, expected in (("Dark", 1), ("Light", 0), ("Dark", 1)):
+            root._set_appearance_mode(resolved)    # the tracker's callback
+            assert titlebar() == (0, expected), resolved
+    finally:
         window.close()
         ctk.set_appearance_mode("dark")
 
@@ -352,7 +570,7 @@ def test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw(controller,
 
 def test_a_theme_change_saves_the_file_and_starts_no_listener(tmp_path, model,
                                                             windows):
-    """REGRESSION (fold I25): the theme is UI-only, so the run keeps running.
+    """(fold I25): the theme is UI-only, so the run keeps running.
 
     Pre-fix `controller.apply_settings` stops and starts the listener for every
     save, including this one: the factory count goes 1 -> 2.
diff --git a/widgets.py b/widgets.py
index 857bf20..d72186e 100644
--- a/widgets.py
+++ b/widgets.py
@@ -176,15 +176,27 @@ SCROLL_STEP_PX = 48
 class ScrollFrame(ctk.CTkScrollableFrame):
     """A CTkScrollableFrame whose Windows wheel step is an OS-like 3 lines."""
 
+    def __init__(self, *args, **kwargs):
+        super().__init__(*args, **kwargs)
+        # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
+        # `int(delta / 6)` throws those away entirely.
+        self._wheel_remainder = 0
+
     def _mouse_wheel_all(self, event):
         if not sys.platform.startswith("win"):
             super()._mouse_wheel_all(event)
             return
         if not self._check_if_valid_scroll(event.widget):
             return
-        step = -int(event.delta / 120 * SCROLL_STEP_PX)
+        # Keep the part of a notch that is not yet a whole pixel step, and start
+        # a new direction from zero so a leftover never reverses the first notch.
+        if self._wheel_remainder and (event.delta > 0) != (self._wheel_remainder > 0):
+            self._wheel_remainder = 0
+        self._wheel_remainder += event.delta
+        step = -int(self._wheel_remainder / 120 * SCROLL_STEP_PX)
         if not step:
             return
+        self._wheel_remainder -= -step * 120 / SCROLL_STEP_PX
         canvas = self._parent_canvas
         if self._shift_pressed:
             if canvas.xview() != (0.0, 1.0):
diff --git a/window.py b/window.py
index 695e2d5..0ec80ef 100644
--- a/window.py
+++ b/window.py
@@ -375,6 +375,17 @@ class StatusWindow:
         ctk.set_appearance_mode(self.current_theme)
         # The design's --win is the CTk root's fg_color (ui-v2.html:12).
         self.root = ctk.CTk(fg_color=ui_theme.WIN) if root is None else root
+        # Pin the flag on the class of the ROOT actually built, not only on
+        # `ctk.CTk`: a test harness (or any wrapper) may replace that name with
+        # a factory function, and the flag is read on every appearance switch
+        # (ctk_tk.py:276). In the app the module-level line above already covers
+        # the pre-root window; this keeps the switch withdraw-free anyway.
+        type(self.root)._deactivate_windows_window_header_manipulation = True
+        # The flag also silences CTk's own titlebar call on a live OS dark/light
+        # change in "system" mode (the tracker calls the root's
+        # _set_appearance_mode, ctk_tk.py:333-337). Keep that call path, routed
+        # to our withdraw-free DWM write.
+        self.root._windows_set_titlebar_color = self._set_titlebar_colour
         self.root.title(TITLE)
         self.root.geometry(GEOMETRY)
         self.root.minsize(*MIN_SIZE)
@@ -476,15 +487,18 @@ class StatusWindow:
     def show(self):
         """The tray's "Open window" (on the main thread).
 
-        A withdrawn root is mapped FULLY TRANSPARENT, painted (root.update(), the
-        same prelude CTk runs at ctk_tk.py:96), and only then made opaque, so an
-        unpainted flash is impossible. An already visible window is only lifted
-        (no blink). Tk's `wm attributes -alpha` is the per-toplevel opacity
-        attribute (tkinter source `wm_attributes`, C:\\Program Files\\Python312\\
-        Lib\\tkinter\\__init__.py:2033-2054; Tk 8.6 `wm` manual, "-alpha").
+        A withdrawn (or minimised) root is mapped FULLY TRANSPARENT, painted
+        (root.update(), the same prelude CTk runs at ctk_tk.py:96), and only
+        then made opaque, so an unpainted flash is impossible. A window that is
+        already visible is only lifted (no blink); `lift()` does NOT restore a
+        minimised window (measured: state stays "iconic"), which is why
+        "iconic" takes the deiconify branch too. Tk's `wm attributes -alpha` is
+        the per-toplevel opacity attribute (tkinter source `wm_attributes`,
+        C:\\Program Files\\Python312\\Lib\\tkinter\\__init__.py:2033-2054; Tk 8.6
+        `wm` manual, "-alpha").
         """
         self._assert_main_thread()
-        if self.root.wm_state() == "withdrawn":
+        if self.root.wm_state() in ("withdrawn", "iconic"):
             self.root.attributes("-alpha", 0.0)
             self.root.deiconify()
             self.root.lift()
@@ -2910,15 +2924,18 @@ class StatusWindow:
         The same call as customtkinter/windows/ctk_tk.py:300-320: attribute 20
         (DWMWA_USE_IMMERSIVE_DARK_MODE), 19 before Win10 20H1; the class flag
         set at import stops CTk's own withdraw (investigator: 561 -> 187 ms;
-        this PC, off-screen alpha-0 root: 321 -> 207 ms).
+        this PC, off-screen alpha-0 root: 321 -> 207 ms). It is also the root's
+        `_windows_set_titlebar_color`, which CTk calls with "Dark"/"Light" on a
+        live OS change in "system" mode, hence the case-insensitive read.
         https://learn.microsoft.com/windows/win32/api/dwmapi/ne-dwmapi-dwmwindowattribute
         """
         self._assert_main_thread()
         if not sys.platform.startswith("win"):
             return
         try:
-            mode = theme if theme in ("dark", "light") else \
-                str(ctk.get_appearance_mode()).lower()
+            mode = str(theme).lower()
+            if mode not in ("dark", "light"):
+                mode = str(ctk.get_appearance_mode()).lower()
             value = ctypes.c_int(1 if mode == "dark" else 0)
             hwnd = ctypes.windll.user32.GetParent(self.root.winfo_id())
             for attribute in (20, 19):
```

## Gate 1 decision (Architect)

APPROVE — controller guard allowed (re-scope); open strategy = alpha-0 paint; keep-mapped park rejected.

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests (including the one-line park + alpha-0 fix at `tests/test_window.py:483`), and `controller.py::apply_settings` ONLY for a restart guard. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Guard baseline: compare against the settings the RUNNING listener started with, not `self.settings`. `apply_settings` overwrites `self.settings` before the restart, even when the restart fails. After a failed restart, a retry with the same settings would then skip the restart and report success while the old hotkeys still run. Keep that baseline in the controller and set it in `_start_locked`. Add a REG test: failed restart → retry with the same settings → restart happens. Always stop a stale run, whatever the diff.
2. Take the restart field list from what `_start_locked` / the listener factory actually reads. Cite the lines. Do not trust the list in this note.
3. `show()`: do the alpha-0 → deiconify → update → alpha-1 sequence only when the window was withdrawn. If the window is already visible, only lift it, so there is no blink. Cite Tk `wm attributes -alpha` (Tk docs or the tkinter source).
4. `show()` calls `root.update()` from inside `drain()`. Prove `drain` cannot run re-entrantly, and that the 100 ms re-arm is unchanged.
5. Titlebar flag: set `_deactivate_windows_window_header_manipulation` before the root is created. Then your own DWM call must also colour the titlebar at startup for every theme. Read the DWM attribute back in a test (`DwmGetWindowAttribute`) for dark and light. Report whether the titlebar repaints without a withdraw. If it does not, say so: do not hide it.
6. Open speed: this plan removes the flash but does not make the open faster (~0.46 s). Do not claim "faster open" in the result. Report the measured before/after. The user judges the feel at v3.CP; lighter Recent rows can become a follow-up item.
7. Switch colours: state the final hex values and the ratios read back from the widgets, for dark and light, on and off.

Recommendation: run the builder with the amended scope; put the open-speed gap on the v3.CP checklist.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)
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