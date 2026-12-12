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
- Test level: a level-C test (full program run) where a level-A direct call gives the same proof is a finding (builder.md
  "Test levels", issue #107); so is a level-C file without an `E2E because` line.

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

ITEM: v3-31-state-paused-cues-r-r (re-run of v3-31-state-paused-cues-r) — v3-31-state-paused-cues-r (re-run of v3-31-state-paused-cues) — v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
ARCHITECT NOTE: v3-31 and v3-31-r escalated on Architect item errors (TEST-CMD narrower than the packet's window test radius, Gate 1 rejected twice each). Measured 2026-12-12: 41 of 49 test files touch the window, so for window.py items the honest radius is the FULL suite: TEST-CMD is the whole suite. Gate 1 round-1 design note stays binding: a deferred-only repaint does NOT satisfy first-paint F1/F2/F36 on a paused start.
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, all critique findings; mockup design/ui-v3-refine.html scene 1 "Paused start" + scene 2)
SYMPTOM (Impeccable critique 2026-12-12, F1 verified by the Architect at file:line):
F1 (P1) A paused start shows the tab "Commands (0)" above 2 command cards. `controller.ensure_editor_ready()` /
   `ensure_settings_ready()` load settings.json lazily and never notify; `_on_tab_changed` (window.py:1646) calls
   `_paint_editor()` (window.py ~1700), which never calls `_sync_commands_tab()`; only `_render()` (window.py:3782) does,
   and `drain()` renders only on `work or self._dirty`.
F2 (P1) Same cause: Activity › Microphone shows "Windows default" while Settings shows the saved device (HyperX).
F3 (P1) While NOT listening, Activity › Last trigger still says "Say one of your commands. It shows here." (LAST_EMPTY).
F9 (P2) Activity and Settings meters draw a green dot at 0 when off (`bar.set(0)` with progress_color OK).
F10 (P2) Settings › Microphone help says "Speak to test. The bar should move" while paused (the bar cannot move).
F21 (P2) The listening empty state does not name the phrases to say.
F35 (P3) Saving an edited command closes the form silently.
F36 (P3) The paused subtitle drops the "N commands · mic" context the listening subtitle has.
EXPECTED (match the mockup's copy and states):
1. From the FIRST paint of every tab (paused or listening start), the Commands tab label count and the Activity mic name
   equal the loaded settings (F1, F2). A lazy settings load must leave the window consistent (e.g. mark dirty / repaint
   the tab label and mic name), never wait on the Tk thread.
2. Not listening: Last trigger empty text = "Paused. Your commands do nothing until you turn on Listening." plus a
   primary "Start listening" button that does exactly what the header switch does (same path, same guards) (F3).
   Listening with no trigger yet: 'Say "<p1>" or "<p2>". The result shows here.' naming up to 3 ENABLED phrases, then
   "…" (F21). An existing last trigger is shown as today.
3. A meter that is off shows no coloured fill (track colour only); while listening it behaves exactly as today (F9).
4. Settings › Microphone help when not listening: "Turn on Listening to test the microphone."; when listening keep the
   current help text (F10).
5. After Save of an EDITED command, that command's card border shows ACCENT for ~1.5 s (`after()`), then returns (F35).
6. Paused subtitle: "Paused · <n> commands · <mic name>" in the same shape as the listening subtitle (F36).
GUARDS: no change to icons.py, the header mark frames or the V -> bars morph/bounce code (user I66); recognition logic
  frozen; the Tk thread never waits; existing behaviour outside these points unchanged.
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new), tests/test_app.py (the 1-line `settings_path` fixture edit the v3-31 Gate 1 named).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues, escalated — gate1 rejected twice (last: TEST-CMD in item.md still misses 7 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`, `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py`), and `SCOPE` does not yet include the 1-line `settings_path` fixture edit in `tests/test_app.py`.) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues-r, escalated — gate1 rejected twice (last: TEST-CMD in item.md misses 4 window test files from the packet's test radius (`tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, `tests/test_window_switch_ring.py`).) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues-r/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

## Builder diff (a964049f8e700bfe484cdbf2250109ff518792e4..20681084146dbb6eb347c88426a9bb67d8a86d45)

```
diff --git a/tests/test_activity.py b/tests/test_activity.py
index 048566a..72045b3 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -496,9 +496,10 @@ def test_the_last_trigger_card_is_empty_before_any_trigger(controller, windows):
     window.drain()
 
     assert window.last_empty_label.grid_info() != {}
-    # The design's own words (ui-v2.html:396), not the module constant that drew it.
+    # The design's own words (ui-v3-refine.html #emptyPaused, F3), not the module
+    # constant that drew it: a paused app says it is paused.
     assert window.last_empty_label.cget("text") == (
-        "Say one of your commands. It shows here.")
+        "Paused. Your commands do nothing until you turn on Listening.")
     assert window.last_detail.grid_info() == {}
     assert window.last_age_label.cget("text") == ""
 
diff --git a/tests/test_app.py b/tests/test_app.py
index e143f41..5873996 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -221,8 +221,13 @@ def test_app_main_migrates_the_old_start_bat_vbs(
     real_controller = app.AppController
 
     def make_controller():
-        """The REAL AppController, its Run key taken from the patched RUN_KEY."""
-        made = real_controller()
+        """The REAL AppController, its Run key taken from the patched RUN_KEY.
+
+        v3-31: an explicit `settings_path` (the window's start() now loads the
+        saved settings, and a path-less controller would resolve the real
+        %APPDATA% file the suite forbids).
+        """
+        made = real_controller(settings_path=tmp_path / "settings.json")
         controllers.append(made)
         return made
 
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 7f2bb9c..c88ef9c 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -127,10 +127,15 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
     window = windows(controller)
     try:
         require_shell(window)
+        # v3-31 (F36): the paused subtitle names the loaded count and device, so
+        # the saved settings are read first (start() does this in the app; a test
+        # never runs the loop).
+        controller.ensure_settings_ready()
         window.drain()
         # paused: the design's title/subtitle, the grey V, the switch OFF
         assert window.header_title.cget("text") == "Paused"
-        assert window.header_subtitle.cget("text") == window_module.HEADER_PAUSED_HINT
+        assert window.header_subtitle.cget("text") == (
+            "Paused \u00b7 1 command \u00b7 Windows default")
         assert window.mark_state == "off"
         assert window.mark_colour == (138, 144, 153, 255)
         assert window.listening_switch.get() == 0
diff --git a/tests/test_v36_state_cues.py b/tests/test_v36_state_cues.py
new file mode 100644
index 0000000..b16a123
--- /dev/null
+++ b/tests/test_v36_state_cues.py
@@ -0,0 +1,324 @@
+"""v3.6 refine state cues (v3-31, I66): the window tells the truth from the
+FIRST paint, and a paused app says it is paused.
+
+One test per finding of the 2026-12-12 Impeccable critique (design/ui-v3-refine
+scene 1 "Paused start" + scene 2):
+
+F1   the Commands segment counts the loaded commands on the first paint, and a
+     lazy settings load never leaves the window inconsistent;
+F2   Activity > Microphone names the saved device from that same first paint;
+F3   not listening: the Last-trigger card says so and offers "Start listening";
+F9   a meter that is off shows the track colour only (no green fill at 0);
+F10  Settings > Microphone help says to turn Listening on while it is off;
+F21  listening with no trigger yet names up to three ENABLED phrases;
+F35  saving an EDITED command flashes that card's border in ACCENT;
+F36  the paused subtitle keeps the "<n> commands · <mic>" context.
+
+Level B: the REAL StatusWindow on the session root (L68) with the REAL
+AppController, an injected Vosk model and the injected listener seams of
+tests/app_helpers.py, so no microphone, key or network is touched. Every
+assertion reads a PRE-EXISTING observable (the segmented values, a label's text,
+`progress_color`, `grid_info()`, the card's border), never a new attribute, so
+the regression test fails as an assertion on the pre-fix tree (L62/L18).
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+SECOND = "clip this"
+THIRD = "listen now"
+FOURTH = "stop listening"
+DISABLED = "never say this"
+MIC_DEVICE = "Microphone (HyperX QuadCast S)"
+MIC_NAME = "HyperX QuadCast S"
+COMMANDS_TAB_INDEX = 1
+
+COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
+           "action_value": "", "action_args": "", "enabled": True,
+           "aliases": [], "refire_on_silence": False, "silence_delay_sec": 2.0}
+SECOND_COMMAND = dict(COMMAND, phrase=SECOND, hotkey="alt+v")
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+def settings_file(tmp_path, commands=None, name="settings.json"):
+    """A settings.json with two commands and a saved (named) microphone."""
+    data = {"commands": (list(commands) if commands is not None
+                         else [COMMAND, SECOND_COMMAND]),
+            "mic_device": MIC_DEVICE}
+    path = tmp_path / name
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def tab_label(window):
+    """The Commands segment's own value, "Commands (n)"."""
+    return window.tabs.cget("values")[COMMANDS_TAB_INDEX]
+
+
+def drained(window, predicate, timeout=10.0):
+    """Drain on the main thread until `predicate()` holds."""
+    def check():
+        window.drain()
+        return predicate()
+
+    return app_helpers.wait_until(check, timeout=timeout, step=0.02)
+
+
+def first_paint(window):
+    """The paint `app.main()` gets: start() arms the after(0) drain, the loop runs it."""
+    window.start()
+    window.root.update()
+
+
+def find_label_texts(widget):
+    """Every CTkLabel's text under `widget` (a widget-class filter finds none:
+    CTkLabel reports winfo_class() == "Frame")."""
+    found = []
+    for child in widget.winfo_children():
+        found.extend(find_label_texts(child))
+        if type(child).__name__ == "CTkLabel":
+            found.append(child.cget("text"))
+    return found
+
+
+def row_for(window, index):
+    return next(row for row in window.editor_rows if row["index"] == index)
+
+
+# ---- F1: the tab count is true from the first paint ----------------------
+
+def test_v36_state_F1_REG_first_paint_counts_the_loaded_commands(
+        tmp_path, model, windows):
+    """REGRESSION: V36_STATE_REG -- a paused start's first paint shows the truth.
+
+    Pre-fix the lazy settings load is armed only when a tab is opened, so the
+    first paint draws "Commands (0)" above the two loaded command cards and the
+    Microphone card says "Windows default" (measured on the base commit).
+    """
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+
+        assert tab_label(window) == "Commands (2)", tab_label(window)
+        assert controller.settings is not None, (
+            "start() painted before the saved settings were loaded")
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_v36_state_f1_lazy_load_keeps_the_tab_label_and_the_mic_name(
+        tmp_path, model, windows):
+    """A lazy load (the first Commands selection) leaves the window consistent."""
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.drain()                           # nothing loaded yet
+        assert controller.settings is None
+        assert tab_label(window) == "Commands (0)"
+
+        editor_helpers.open_commands(window)     # the lazy load
+        assert controller.settings is not None
+        window.drain()
+
+        assert tab_label(window) == "Commands (2)", tab_label(window)
+        assert window.mic_name_label.cget("text") == MIC_NAME
+        assert [row["command"].phrase for row in window.editor_rows] == [
+            PHRASE, SECOND]
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F2: the Activity microphone card names the saved device ------------
+
+def test_v36_state_f2_first_paint_names_the_saved_microphone(
+        tmp_path, model, windows):
+    """The first paint's Activity card names the device the settings saved."""
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+
+        assert window.mic_name_label.cget("text") == MIC_NAME
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F3: not listening says so, and offers the fix ----------------------
+
+def test_v36_state_f3_paused_empty_says_paused_and_offers_start_listening(
+        tmp_path, model, windows):
+    """Paused: the Last-trigger card says paused and its button starts the run."""
+    window_module = app_helpers.tray_module("window")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+
+        assert window.last_detail.grid_info() == {}
+        assert window.last_empty_label.grid_info() != {}
+        assert window.last_empty_label.cget("text") == (
+            "Paused. Your commands do nothing until you turn on Listening.")
+        assert window.last_start_button.grid_info() != {}
+        assert window.last_start_button.cget("state") == "normal"
+
+        # the button runs the SAME toggle as the header switch
+        window.last_start_button.invoke()
+        assert app_helpers.wait_until(lambda: controller.listening, timeout=15)
+        assert drained(window, lambda: window.header_title.cget("text")
+                       == "Listening")
+        assert window.listening_switch.get() == 1
+        assert window.last_start_button.grid_info() == {}
+        assert window.last_empty_label.cget("text") != (
+            window_module.LAST_PAUSED)
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F21: listening with no trigger yet names the phrases ---------------
+
+def test_v36_state_f21_listening_empty_names_up_to_three_enabled_phrases(
+        tmp_path, model, windows):
+    """Listening: the invitation names 3 ENABLED phrases, then "…"."""
+    commands = [dict(COMMAND, phrase=DISABLED, hotkey="alt+x", enabled=False),
+                COMMAND,
+                dict(COMMAND, phrase=SECOND, hotkey="alt+v"),
+                dict(COMMAND, phrase=THIRD, hotkey="alt+n"),
+                dict(COMMAND, phrase=FOURTH, hotkey="alt+s")]
+    path = settings_file(tmp_path, commands)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.header_title.cget("text")
+                       == "Listening")
+
+        assert window.last_detail.grid_info() == {}
+        assert window.last_empty_label.cget("text") == (
+            'Say \u201cdiscord clip that\u201d, \u201cclip this\u201d or '
+            '\u201clisten now\u201d\u2026 The result shows here.')
+        assert window.last_start_button.grid_info() == {}
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F9: an off meter shows no coloured fill ----------------------------
+
+def test_v36_state_f9_off_meter_has_no_coloured_fill(tmp_path, model, windows):
+    """Both meters draw the track colour only while not listening."""
+    ui_theme = app_helpers.tray_module("ui_theme")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+
+        for bar in (window.level_bar, window.settings_level_bar):
+            assert bar.get() == 0
+            assert bar.cget("progress_color") == ui_theme.SURFACE_2, (
+                bar.cget("progress_color"))
+
+        # listening is unchanged: the level fills it, the off colour waits
+        window._listening = True                 # what _render_status sets
+        window._render_level()
+        assert window.level_bar.cget("progress_color") == ui_theme.OK
+        controller.level = 0.5
+        window._render_level()
+        assert window.level_bar.get() > 0
+        assert window.level_bar.cget("progress_color") == ui_theme.OK
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F10: the Settings help follows the listening state -----------------
+
+def test_v36_state_f10_mic_help_says_to_turn_listening_on(
+        tmp_path, model, windows):
+    """Paused: the meter cannot move, so the help says how to enable it."""
+    window_module = app_helpers.tray_module("window")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+        texts = find_label_texts(window.settings_tab)
+        assert "Turn on Listening to test the microphone." in texts
+        assert window_module.SETTINGS_HELP not in texts
+
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window_module.SETTINGS_HELP
+                       in find_label_texts(window.settings_tab))
+        assert "Turn on Listening to test the microphone." not in (
+            find_label_texts(window.settings_tab))
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F35: saving an edited command flashes its card ---------------------
+
+def test_v36_state_f35_saved_edit_flashes_the_card_border(
+        tmp_path, model, windows):
+    """After Save of an EDIT, that card shows ACCENT for ~1.5 s, then returns."""
+    ui_theme = app_helpers.tray_module("ui_theme")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+        editor_helpers.open_commands(window)
+        window.drain()
+        assert len(window.editor_rows) == 2
+
+        editor_helpers.edit_command(window, 0, "discord clip this", "alt+c",
+                                    0.9, "3")
+        editor_helpers.save_form(window, controller)
+        assert window.apply_message == ""
+
+        row = row_for(window, 0)
+        assert row["command"].phrase == "discord clip this"
+        assert row["card"].cget("border_width") == 1
+        assert row["card"].cget("border_color") == ui_theme.ACCENT
+
+        def settled():
+            window.root.update()                 # the after(1500) restore job
+            card = row_for(window, 0)["card"]
+            return (card.cget("border_width") == 0
+                    and card.cget("border_color") == ui_theme.BORDER)
+
+        assert app_helpers.wait_until(settled, timeout=4.0)
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- F36: the paused subtitle keeps the count and the mic ---------------
+
+def test_v36_state_f36_paused_subtitle_names_count_and_microphone(
+        tmp_path, model, windows):
+    """Paused shows "Paused · <n> commands · <mic>", like the listening copy."""
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        first_paint(window)
+
+        assert window.header_subtitle.cget("text") == (
+            "Paused \u00b7 2 commands \u00b7 " + MIC_NAME)
+    finally:
+        app_helpers.close_controller(controller)
diff --git a/window.py b/window.py
index e2437cd..b97c7c3 100644
--- a/window.py
+++ b/window.py
@@ -351,6 +351,8 @@ THEME_NOT_LOADED = ("the theme was not saved: the settings are still loading, "
 # ---- the Settings tab (v2-04, design #p-settings) --------------------------
 SETTINGS_HELP = ("Speak to test. The bar should move; the app listens only for "
                  "your phrases.")
+# v3-31 (F10): while not listening the meter cannot move, so the help says how.
+MIC_HELP_PAUSED = "Turn on Listening to test the microphone."
 AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
 SOUND_TITLE = "Sound on trigger"
 SOUND_SUBTITLE = "A short click when a command fires"
@@ -415,6 +417,12 @@ TRY_AGAIN = "Try again"
 # v3-23: the controller is polling for a disconnected microphone itself.
 RECONNECT_WAITING = "Waiting for microphone\u2026"
 LAST_EMPTY = "Say one of your commands. It shows here."
+# v3-31 (F3/F21): the empty Last-trigger card follows the listening state.
+LAST_PAUSED = "Paused. Your commands do nothing until you turn on Listening."
+LAST_PHRASES = "Say {phrases}{stop} The result shows here."   # F21, up to 3
+LAST_PHRASES_MAX = 3
+START_LISTENING = "Start listening"      # F3: the same toggle as the header
+LAST_FLASH_MS = 1500                     # F35: the saved card's ACCENT border
 RECENT_EMPTY = "No activity yet"
 LEVEL_OFF = "off"            # the meter's dB cell while not listening
 LEVEL_HOT = 0.85             # above this share the meter turns warn
@@ -514,6 +522,7 @@ class StatusWindow:
         self.keys_frame = None
         self._keys_hotkey = None        # (action_type, hotkey, action_label)
         self._last_trigger = None
+        self.last_start_button = None   # v3-31 (F3), built with the card
         # The Commands tab (v1-01a): one dict per row, the inline form's state.
         self.tabs = None
         self.editor_rows = []
@@ -574,6 +583,10 @@ class StatusWindow:
         self._apply_closes_form = True   # the form's own Save/Delete closes it
         self._apply_mic = False          # this apply carried a picker choice
         self._apply_enabled_only = False  # a card switch: only `enabled` moved
+        # v3-31 (F35): the flash after a saved EDIT (the card's own border).
+        self._apply_flash_index = None
+        self._flash_job = None
+        self._flash_restore = None
         self._mic_values = {}
         self._mic_key = None
         self._mic_notice = None
@@ -634,6 +647,7 @@ class StatusWindow:
         self._pause_hotkey_shown_error = None    # the registration line shown
         self.settings_level_bar = None
         self.settings_level_db_label = None
+        self.settings_help_label = None     # v3-31 (F10): follows the state
         self.about_version_label = None
         self.about_model_label = None
         self.about_path_label = None
@@ -756,9 +770,20 @@ class StatusWindow:
 
     # ---- the main thread's side -------------------------------------------
     def start(self, show=False):
-        """Arm the drain timer; called right before root.mainloop()."""
+        """Arm the drain timer; called right before root.mainloop().
+
+        v3-31 (F1/F2/F36): the saved settings are loaded HERE, before the first
+        drain, so the first paint already shows the true command count, the
+        saved microphone and the paused subtitle. An existing file only (a
+        first run must not create one: settings.load writes the defaults out),
+        and `ensure_settings_ready` reads settings.json alone (measured 1 ms,
+        never the 121 MB model), so the Tk thread never waits on a load.
+        """
         self._assert_main_thread()
         self._running = True
+        if os.path.exists(self.controller.settings_file):
+            self.controller.ensure_settings_ready()
+            self._dirty = True      # a pre-start() drain must not skip the repaint
         if show:
             # After the loop is up: CTk.mainloop() re-withdraws on its first pass.
             self.root.after(0, self.show)
@@ -1033,6 +1058,18 @@ class StatusWindow:
                               padx=14, pady=(0, 14))
         self.last_detail.grid_columnconfigure(0, weight=1)
         self.last_detail.grid_remove()
+        # v3-31 (F3): the paused empty state offers the fix. The SAME toggle as
+        # the header switch (`_on_switch` queues it on TOGGLE_THREAD), and the
+        # same guards (disabled on an error, synced in _render_status).
+        self.last_start_button = ctk.CTkButton(
+            last_card, text=START_LISTENING, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.ACCENT,
+            hover_color=ui_theme.ACCENT_2, text_color="#ffffff",
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
+            command=self._on_switch)
+        self.last_start_button.grid(row=2, column=0, columnspan=2,
+                                    pady=(0, 14))
+        self.last_start_button.grid_remove()
         self.last_phrase_label = ctk.CTkLabel(
             self.last_detail, text="", anchor="w",
             font=ui_theme.font(16, "bold"), text_color=ui_theme.TEXT)
@@ -1113,12 +1150,14 @@ class StatusWindow:
         ONE builder for both copies of the meter (Activity and Settings): the
         bar height, radius and colours stay the design's, and the two views
         differ only in which (bar, label) pair they poll and under which cache
-        key, so the Activity meter's behaviour is unchanged.
+        key, so the Activity meter's behaviour is unchanged. The START colour is
+        the track's (v3-31, F9): an off meter shows no coloured fill, and the
+        first render decides the colour from the state.
         """
         self._assert_main_thread()
         bar = ctk.CTkProgressBar(
             row_frame, height=8, corner_radius=4, border_width=0,
-            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.OK)
+            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.SURFACE_2)
         bar.grid(row=0, column=0, sticky="ew")
         bar.set(0)
         label = ctk.CTkLabel(
@@ -1282,11 +1321,14 @@ class StatusWindow:
         meter_row.grid_columnconfigure(0, weight=1)
         self.settings_level_bar, self.settings_level_db_label = \
             self._build_meter(meter_row)
-        ctk.CTkLabel(microphone, text=SETTINGS_HELP, anchor="w",
-                     justify="left", wraplength=380,
-                     font=ui_theme.font(ui_theme.FONT_LABEL),
-                     text_color=ui_theme.MUTED).grid(
-            row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(6, 0))
+        # v3-31 (F10): kept, so _render_mic_help can follow the state (the label
+        # was a local before, reachable only by walking the widget tree).
+        self.settings_help_label = ctk.CTkLabel(
+            microphone, text=SETTINGS_HELP, anchor="w", justify="left",
+            wraplength=380, font=ui_theme.font(ui_theme.FONT_LABEL),
+            text_color=ui_theme.MUTED)
+        self.settings_help_label.grid(row=3, column=0, columnspan=2,
+                                      sticky="ew", padx=14, pady=(6, 0))
         self.mic_notice_label = ctk.CTkLabel(
             microphone, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
@@ -1657,14 +1699,28 @@ class StatusWindow:
             self.controller.ensure_settings_ready()
             self._read_microphones()
             self._paint_settings()
+            self._after_lazy_load()
             return
         if name != COMMANDS_TAB:
             return
         self.controller.ensure_editor_ready()   # settings now, model on vcv-model
         self._read_microphones()
         self._paint_editor()
+        self._after_lazy_load()
         self.check_model()
 
+    def _after_lazy_load(self):
+        """v3-31 (F1/F2): a lazy settings load leaves the window consistent.
+
+        Only `_render()` re-labels the Commands segment and paints the Activity
+        microphone card, and `drain()` renders only on work or `_dirty`, so the
+        load marks the window dirty and syncs the count NOW: the next drain
+        repaints both, and the Tk thread never waits on anything.
+        """
+        self._assert_main_thread()
+        self._sync_commands_tab(self._count_commands(self.controller.snapshot()))
+        self._dirty = True
+
     def _read_microphones(self):
         """Read the device list ONCE (the Tk thread never waits on a query)."""
         self._assert_main_thread()
@@ -1754,7 +1810,22 @@ class StatusWindow:
         self._render_sound(state)
         self._render_pause_hotkey(state)
         self._render_about(state)
-        self._render_update(self.controller.snapshot()["update"])
+        snapshot = self.controller.snapshot()
+        self._render_update(snapshot["update"])
+        self._render_mic_help(snapshot["listening"])
+
+    def _render_mic_help(self, listening):
+        """v3-31 (F10): the Microphone help follows the listening state.
+
+        The meter cannot move while paused, so the help says how to turn it on;
+        while listening the original test-help copy stays (design:336).
+        """
+        self._assert_main_thread()
+        text = SETTINGS_HELP if listening else MIC_HELP_PAUSED
+        if text == self._rendered.get("mic_help"):
+            return
+        self._rendered["mic_help"] = text
+        self.settings_help_label.configure(text=text)
 
     @staticmethod
     def _version_tag(tag):
@@ -3165,7 +3236,8 @@ class StatusWindow:
             commands.append(command)
         else:
             commands[self.editing_index] = command
-        self._start_apply(commands, state)
+        # v3-31 (F35): only an EDIT flashes its card (Add has no card yet).
+        self._start_apply(commands, state, flash_index=self.editing_index)
 
     def form_cancel_clicked(self):
         """The form's Cancel: close it and change nothing."""
@@ -3674,7 +3746,7 @@ class StatusWindow:
             self.app_picker_frame.grid_remove()
 
     def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True,
-                     enabled_only=False):
+                     enabled_only=False, flash_index=None):
         """Save + restart on a worker thread: stopping a run may take 2 s.
 
         mic_device: the picker's choice; omitted, the loaded setting is kept.
@@ -3683,6 +3755,9 @@ class StatusWindow:
         enabled_only: a card's ON/OFF switch (v3-27): only that Command field
         changed, so `_finish_apply` keeps the structural editor key and the
         cards are repainted in place instead of rebuilt.
+        flash_index: the EDITED command (v3-31, F35): its card flashes ACCENT
+        for `LAST_FLASH_MS` once the save succeeded; Add/Delete/card switches
+        never pass one.
         """
         self._assert_main_thread()
         self._stop_recording()
@@ -3702,6 +3777,7 @@ class StatusWindow:
         # is what tells a picker save's failure apart from theirs (v2-05).
         self._apply_mic = mic_device is not _KEEP_MIC
         self._apply_enabled_only = enabled_only
+        self._apply_flash_index = flash_index
         self.apply_message = ""
         self._paint_editor()
         threading.Thread(target=self._apply_worker, args=(new_settings,),
@@ -3723,6 +3799,8 @@ class StatusWindow:
         self._apply_mic = False
         enabled_only = self._apply_enabled_only
         self._apply_enabled_only = False
+        flash_index = self._apply_flash_index
+        self._apply_flash_index = None
         self.apply_message = "" if ok else (message or "")
         if not ok and from_mic:
             # A refused pick reports in the Microphone card, never on the
@@ -3739,8 +3817,50 @@ class StatusWindow:
         if not enabled_only:
             self._editor_key = None            # the commands may have changed
         self._paint_editor()
+        if ok and flash_index is not None:
+            self._flash_card(flash_index)
         self._dirty = True
 
+    def _flash_card(self, index):
+        """v3-31 (F35): a saved EDIT's card shows its ACCENT border for 1.5 s.
+
+        ONE job at a time (a second save cancels the first), the card's own
+        values are restored, a card a repaint destroyed is skipped, and a
+        skipped-word WARN outline is never clobbered (it is the louder cue).
+        """
+        self._assert_main_thread()
+        if self._flash_job is not None:
+            try:
+                self.root.after_cancel(self._flash_job)
+            except Exception:              # noqa: BLE001 - the job already ran
+                pass
+            self._flash_job = None
+        self._flash_restore = None
+        entry = next((row for row in self.editor_rows if row["index"] == index),
+                     None)
+        card = entry.get("card") if entry is not None else None
+        if card is None or not card.winfo_exists():
+            return
+        if entry.get("warn") is not None:
+            return                         # the WARN outline wins
+        self._flash_restore = (card, card.cget("border_width"),
+                               card.cget("border_color"))
+        card.configure(border_width=1, border_color=ui_theme.ACCENT)
+        self._flash_job = self.root.after(LAST_FLASH_MS, self._end_flash)
+
+    def _end_flash(self):
+        """The 1.5 s is up: put the card's own border back (v3-31, F35)."""
+        self._assert_main_thread()
+        self._flash_job = None
+        restore = self._flash_restore
+        self._flash_restore = None
+        if restore is None:
+            return
+        card, width, colour = restore
+        if not card.winfo_exists():
+            return                         # a repaint replaced it: nothing to do
+        card.configure(border_width=width, border_color=colour)
+
     def check_model(self):
         """Re-check the model load on a timer; an idle drain stays free.
 
@@ -3953,8 +4073,22 @@ class StatusWindow:
         if self.listening_switch.cget("state") != state:
             self.listening_switch.configure(state=state)
         self._listening = snapshot["state"] == STATE_LISTENING
+        self._render_last_start(snapshot)
         self._sync_animation()
 
+    def _render_last_start(self, snapshot):
+        """v3-31 (F3): the Start-listening button, with the header's guards.
+
+        Offered only while paused with no last trigger (a trigger of its own
+        replaces the empty card), and disabled exactly when the header switch
+        is (an error state), so the two controls can never disagree.
+        """
+        self._assert_main_thread()
+        visible = snapshot["last_trigger"] is None and not self._listening
+        self._update_visible(self.last_start_button, visible)
+        self._update_state(self.last_start_button,
+                           snapshot["state"] == STATE_ERROR)
+
     def _render_theme(self):
         """Adopt the loaded settings' theme once; a LOST save reverts with a why.
 
@@ -3988,7 +4122,7 @@ class StatusWindow:
             self.header_subtitle.configure(text=subtitle)
 
     def _header_subtitle(self, snapshot):
-        """"2 commands \u00b7 <mic>" / the paused hint / the error text."""
+        """"<n> command(s) \u00b7 <mic>", paused with the same shape, or the error."""
         state = snapshot["state"]
         if snapshot.get("reconnecting"):
             # v3-23: the controller is polling for the microphone itself.
@@ -3996,7 +4130,12 @@ class StatusWindow:
         if state == STATE_ERROR:
             return snapshot["message"] or snapshot["status_text"]
         if state != STATE_LISTENING:
-            return HEADER_PAUSED_HINT
+            # v3-31 (F36): the paused copy keeps the count and the device the
+            # listening copy shows, so the header never loses the context.
+            count = self._count_commands(snapshot)
+            suffix = "" if count == 1 else "s"
+            return (f"{TITLE_PAUSED} \u00b7 {count} command{suffix} \u00b7 "
+                    f"{self._mic_label(snapshot, MIC_DEFAULT)}")
         count = snapshot["command_count"]
         suffix = "" if count == 1 else "s"
         return (f"{count} command{suffix} \u00b7 "
@@ -4426,12 +4565,18 @@ class StatusWindow:
                                          last.get("time"),
                                          last.get("action_type", "hotkey"),
                                          last.get("action_label", ""))
-        if key == self._rendered.get("last"):
+        # v3-31 (F3/F21): the EMPTY card's copy follows the state and the
+        # commands, so it joins the cache key (a state or phrase change must
+        # repaint it); an existing trigger keeps its own key.
+        empty = None if last is not None else (self._listening,
+                                               self._last_empty_text(snapshot))
+        if (empty, key) == self._rendered.get("last"):
             return
-        self._rendered["last"] = key
+        self._rendered["last"] = (empty, key)
         if last is None:
             self.last_detail.grid_remove()
             self.last_empty_label.grid()
+            self.last_empty_label.configure(text=empty[1])
             self._rendered["age"] = ""
             self.last_age_label.configure(text="")
             return
@@ -4449,6 +4594,35 @@ class StatusWindow:
                           last.get("action_label", ""))
         self._render_age()
 
+    def _last_empty_text(self, snapshot):
+        """The empty Last-trigger copy for the CURRENT state (v3-31, F3/F21).
+
+        Paused: the app says it is paused. Listening: the invitation names up to
+        three ENABLED phrases (then an ellipsis); with none enabled the old
+        invitation stays. A trigger already shown is never touched.
+        """
+        self._assert_main_thread()
+        if not self._listening:
+            return LAST_PAUSED
+        phrases = [row["phrase"] for row in snapshot["commands"]
+                   if row["enabled"]]
+        if not phrases:
+            phrases = [command.phrase
+                       for command in self.controller.editor_state()["commands"]
+                       if command.enabled]
+        if not phrases:
+            return LAST_EMPTY
+        shown = ["\u201c" + phrase + "\u201d"
+                 for phrase in phrases[:LAST_PHRASES_MAX]]
+        if len(shown) == 1:
+            listed = shown[0]
+        else:
+            listed = ", ".join(shown[:-1]) + " or " + shown[-1]
+        if len(phrases) > LAST_PHRASES_MAX:
+            # the ellipsis takes the sentence's place: 'Say "a", "b" or "c"…'
+            return LAST_PHRASES.format(phrases=listed + "\u2026", stop="")
+        return LAST_PHRASES.format(phrases=listed, stop=".")
+
     def _set_keycaps(self, hotkey, action_type="hotkey", action_label=""):
         """Draw the trigger once per hotkey/action (rebuilt only on a change).
 
@@ -4562,13 +4736,17 @@ class StatusWindow:
                 level = target
             state["level"] = level
         state["time"] = now
-        key = None if level is None else round(level, 4)
+        # v3-31 (F9): an off meter must show NO coloured fill, and "off" is
+        # `level is None` -- which is ALSO listening-with-no-chunk yet, so the
+        # colour keys on `_listening` and that joins the cache key.
+        key = (None, self._listening) if level is None else round(level, 4)
         if key == self._rendered.get(cache_key):
             return
         self._rendered[cache_key] = key
         if level is None:
             bar.set(0)
-            bar.configure(progress_color=ui_theme.OK)
+            bar.configure(progress_color=(ui_theme.OK if self._listening
+                                          else ui_theme.SURFACE_2))
             label.configure(text=LEVEL_OFF)
             return
         bar.set(level)
```

## Gate 1 decision (Architect)

APPROVE — plan is measured, complete, and within scope; full-suite TEST-CMD covers the window test radius.

Notes for the builder:
- In `window.py` `start()`, also set `self._dirty = True` after the existence-guarded `ensure_settings_ready()` call so a pre-`start()` drain cannot skip the loaded repaint.
- Keep the F3 `"Start listening"` button's `state` synced with the header switch guard on every `_render_status` / `_render_last` pass, and ensure the button is `grid_remove()`d whenever listening or when `last_trigger` is present.
- Match the F21 phrase-list quote/punctuation style to `item.md` / `design/ui-v3-refine.html` consistently between implementation and `tests/test_v36_state_cues.py`.
- Keep `icons.py` and the header V → bars animation untouched (`tests/test_logo_mark.py` is covered by the full-suite `TEST-CMD`).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)
- L70 A periodic Tk `after` chain dies silently on one raise (windowed build: stderr is None): keep the re-arm OUTSIDE
  the guarded pass, log via `error_log`, pin the chain by counting live `after info` jobs AND pin the log call. A watcher
  for a repeated user action loops (pin 2 pokes); conftest guards EVERY event name incl. `.Show`; canaries never signal. (v3-30)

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
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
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
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs its narrow radius once and the runner's TEST-CMD rerun is the proof (F167: the full suite runs at batch end).
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).
- RL11 [F168/05,06,09,10,11 · F168-r/01,05 · F169b-r/05,06,07,09,10] A parser or classifier that decides PASS must be COMPLETE: use an
  ALLOW-list of measured shapes/options (never a deny-list of filters), treat any unrecognised line or option as fail/fallback, prove completeness by the tool's own marker on the stream that carries it; resolve a git rev before trusting an empty `git diff` (a bad rev = an EMPTY diff).
- RL12 [F168-test-env/01,03,04 · F169a-r/06,08 · F169b-r/07] Fixtures never depend on the caller's env (runner runs carry FORGE_RUNNER_ACTIVE=1); git helpers check exit codes; runRunner/fixture-commit cases set an explicit timeout.