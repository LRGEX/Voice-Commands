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

ITEM: v3-34-editor-keyboard — the command editor shows phrase + action first with the rest under "More options", every control has a visible keyboard focus ring, and the window has Esc/Enter/Ctrl+N/Ctrl+1-3 (Impeccable F4, F5, F23)
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; F4 "More options" confirmed with "Everything"; mockup design/ui-v3-refine.html scene 4 "Add command editor")
SYMPTOM (Impeccable critique 2026-12-12):
F4 (P1) The inline editor (window.py ~2226-2563) shows ~14 controls at once: phrase, action type, hotkey recorder + Clear
   + "Type it instead", confidence slider, cooldown stepper, only-in apps + "Pick running app", aliases, silence re-fire
   checkbox + delay, Cancel, Save. A first command needs only a phrase and an action.
F5 (P1) No visible focus ring on any CTk control (header switch, tab rail, card buttons/switches, editor fields); the
   hotkey recorders (editor and Settings › Pause hotkey) are CTkFrames bound only to <Button-1>, so Tab cannot reach or
   arm them.
F23 (P2) The window has no keyboard accelerators: no Esc to cancel the editor, no Enter to save, no Ctrl+N to add, no
   Ctrl+1/2/3 to switch tabs.
EXPECTED (match the mockup):
1. Editor order: Phrase (with its help/validation line) -> Action (type selector + its input: recorder / media / text /
   app + Browse / URL, with "Type it instead" for hotkeys) -> a "More options" disclosure button (chevron, ACCENT_TEXT)
   with a one-line summary of the hidden values when closed ("· fires at 90%+ · 3 s cooldown · any app") -> the hidden
   section: confidence, cooldown, only-in apps + "Pick running app", aliases, repeat-after-silence + delay ->
   right-aligned Cancel / Save.
2. "More options" starts OPEN when any hidden field differs from its default or has a validation error; otherwise
   CLOSED. Opening/closing never loses typed values, validation or the Save enabled state; a field error inside the
   hidden section opens it. Show/hide with grid()/grid_remove() (L64 pattern).
3. Focus: every focusable control (header switch, tab rail segments, card buttons and switches, editor fields and
   buttons, Settings controls) shows a visible 2 px ACCENT focus indicator on keyboard focus and removes it on focus out.
   The editor recorder and the Settings pause recorder get takefocus=1; Space or Enter on a focused recorder arms it
   exactly like a click (same code path, same Alt/F10 focus guard). Tab order follows the visual order.
4. Window keys (bound on the root, active only while the window is visible): Esc cancels an open editor (and disarms a
   recorder first if one is armed); Enter in an editor text entry = Save when Save is enabled (never while a recorder is
   armed — the key belongs to the recording); Ctrl+N opens a new command editor on the Commands tab; Ctrl+1/2/3 switch to
   Activity/Commands/Settings. None of these fire while a hotkey recorder is armed (it must record Ctrl+N etc. as a
   hotkey).
5. No global keyboard hook (CLAUDE.md, anti-cheat): only Tk bindings on the window. The global pause hotkey
   (RegisterHotKey) is unchanged.
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31..v3-33 behaviour,
  tokens and layout unchanged; the hotkey recorder's VK/modifier logic (v3-17) unchanged except the added keyboard
  arming; recognition logic frozen; the Tk thread never waits.
SCOPE: window.py, widgets.py, tests/test_v36_editor_keyboard.py (new). Existing tests only where they pin the old editor
  order or visibility. Do NOT touch icons.py, listener.py, controller.py, settings.py, global_hotkey.py, ui_theme.py token
  values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

## Builder diff (6ea147aea1fdccc0bcb700f24c8c030e7afa18e6..6f792db5a804398786c7d01593d66adf7c84ee73)

```
diff --git a/tests/test_v36_editor_keyboard.py b/tests/test_v36_editor_keyboard.py
index a768ece..5a91a21 100644
--- a/tests/test_v36_editor_keyboard.py
+++ b/tests/test_v36_editor_keyboard.py
@@ -8,18 +8,22 @@ F5  no CTk control could take the keyboard focus (every outer frame reports
     could not be reached or armed from the keyboard.
 F23 the window had no accelerators: no Esc, Enter, Ctrl+N, Ctrl+1-3.
 
-Level B: the REAL StatusWindow on this module's mapped 1x1 root (the SAME gate 1
-exception tests/test_commands_recorder.py documents: Tk delivers a KeyPress and
-a FocusIn only to a mapped toplevel, so the module maps its own root far
-off-screen), a REAL AppController with the injected Vosk model and the injected
-listener seams of tests/app_helpers.py, so no microphone, no real key, no
-network. Every assertion reads a PRE-EXISTING observable (a widget's
+Level B: the REAL StatusWindow on the ONE session root tests/conftest.py shares
+(`shared_root`, v3-18: a new module never creates a 19th Tcl interpreter), a
+REAL AppController with the injected Vosk model and the injected listener seams
+of tests/app_helpers.py, so no microphone, no real key, no network. Tk delivers
+a KeyPress and a FocusIn only to a MAPPED toplevel (measured: `focus -force` on
+a withdrawn one leaves `focus` = ''), so this module maps that shared root as a
+1x1 `overrideredirect` window far off-screen for its own duration and puts it
+back (tests/test_commands_recorder.py maps its own root for the same reason).
+Every assertion reads a PRE-EXISTING observable (a widget's
 `cget("takefocus")`/`cget("border_color")`, `grid_info()`, `winfo_ismapped()`,
 `root.bind(...)`, the Tcl focus chain), and the new attributes are reached
 through `getattr`, so the regression test fails on the pre-fix tree as a plain
 assertion (L18), never as a load error.
 """
 
+import dataclasses
 import json
 import tkinter
 
@@ -51,26 +55,63 @@ HIDDEN_LABELS = ("confidence_problem_label", "cooldown_problem_label",
                  "apps_problem_label", "aliases_problem_label")
 
 
+def map_root(root):
+    """Map the shared root off-screen and assert it really took the focus.
+
+    Tk delivers a KeyPress only to the FOCUS window and a FocusIn only to a
+    widget of a MAPPED toplevel; a withdrawn toplevel can never take the focus
+    (measured: `focus -force` on it leaves `focus` = ''). 1x1 far off-screen and
+    `overrideredirect` so the window has no taskbar or Alt-Tab entry.
+    """
+    root.overrideredirect(True)
+    root.geometry("1x1+32000+32000")
+    root.deiconify()
+    root.update()
+    root.focus_force()
+    root.update()
+    if root.focus_get() is None:
+        pytest.fail("the off-screen root could not take the focus, so real "
+                    "Tk key and focus events cannot be delivered")
+    return root
+
+
 @pytest.fixture(scope="module")
-def key_root():
-    """The ONE mapped root of this module (gate 1's documented exception)."""
-    root = app_helpers.tk_root()
+def key_root(shared_root):
+    """The ONE session root, mapped for this module and put back afterwards.
+
+    L68/v3-18: no test module builds its own Tk root (tests/test_suite_hygiene
+    scans for that), so the module borrows `shared_root` and gives back every
+    attribute this module changes at the end (geometry through `wm_geometry`,
+    L56), leaving the withdrawn root the modules after it expect.
+    """
+    saved = (shared_root.wm_geometry(), shared_root.overrideredirect(),
+             shared_root.attributes("-alpha"))
     try:
-        root.overrideredirect(True)
-        root.geometry("1x1+32000+32000")
-        root.deiconify()
-        root.update()
-        yield root
+        yield shared_root
     finally:
         try:
-            for job in root.tk.splitlist(root.tk.call("after", "info")):
-                try:
-                    root.after_cancel(job)
-                except Exception:              # noqa: BLE001 - it already ran
-                    pass
-            root.withdraw()
+            shared_root.withdraw()
         finally:
-            root.destroy()
+            shared_root.overrideredirect(saved[1])
+            shared_root.wm_geometry(saved[0])
+            shared_root.attributes("-alpha", saved[2])
+
+
+@pytest.fixture(scope="module")
+def key_window(key_root, model, tmp_path_factory):
+    """ONE real StatusWindow for the module (L68: no window per test)."""
+    folder = tmp_path_factory.mktemp("v336")
+    path = app_helpers.write_settings(folder / "settings.json", ONE_COMMAND)
+    controller = make_controller(path, model)
+    window = app_helpers.make_window(controller, root=key_root)
+    try:
+        map_root(key_root)              # StatusWindow withdraws its root
+        yield window, key_root, controller, path
+    finally:
+        window._stop_recording()
+        window._stop_pause_recording()
+        app_helpers.discard_window(window, key_root)
+        app_helpers.close_controller(controller)
 
 
 class FakeHotkey:
@@ -124,32 +165,56 @@ def make_controller(path, model):
 
 
 @pytest.fixture
-def window(key_root, tmp_path, model):
-    """A real window on the mapped root, with its own settings file."""
-    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
-    controller = make_controller(path, model)
-    window = app_helpers.make_window(controller, root=key_root)
+def window(key_window):
+    """The module window, reset to a fresh Commands tab and ONE_COMMAND."""
+    window, root, controller, path = key_window
+    window._stop_recording()
+    window._stop_pause_recording()
+    if window.form_open:
+        window.form_cancel_clicked()
+    if window._visible:
+        window.hide()
+    window.pending_delete = None
+    window.apply_message = ""
+    window.action_test_message = ""
+    window.touched = {}
+    controller.clear_history()
+    reset_commands(controller, window, path)
+    open_commands(window)
+    map_root(root)                     # a previous test may have hidden it
     try:
-        # StatusWindow withdraws its root; this module re-maps it ON PURPOSE.
-        key_root.overrideredirect(True)
-        key_root.geometry("1x1+32000+32000")
-        key_root.deiconify()
-        key_root.update()
-        key_root.focus_force()
-        key_root.update()
-        if key_root.focus_get() is None:
-            pytest.fail("the off-screen root could not take the focus, so real "
-                        "Tk key and focus events cannot be delivered")
-        yield window, key_root, controller, path
+        yield window, root, controller, path
     finally:
         window._stop_recording()
         window._stop_pause_recording()
-        app_helpers.discard_window(window, key_root)
-        app_helpers.close_controller(controller)
 
 
 # ---- helpers -------------------------------------------------------------
 
+def commands_state(commands):
+    """The comparable form of a list of settings.Command rows."""
+    return [dataclasses.asdict(command) for command in commands]
+
+
+def reset_commands(controller, window, path):
+    """Put ONE_COMMAND back, through the real apply path, if a test moved it.
+
+    A fresh window per test used to pay a whole settings load (a listener
+    restart, ~2 s); the module-scoped window pays it only for the two tests
+    that really change the stored commands.
+    """
+    path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    config, errors = settings.load(str(path))
+    assert errors == [], errors
+    if commands_state(controller.editor_state()["commands"]) == \
+            commands_state(config.commands):
+        return
+    ok, message = controller.apply_settings(config)
+    assert ok, message
+    window._editor_key = None
+    window.drain()
+
+
 def open_commands(window):
     """Select the Commands tab the way a real click does."""
     window.show_commands_tab()
@@ -158,12 +223,28 @@ def open_commands(window):
     return window
 
 
+def canvases(widget):
+    """Every Tk canvas under `widget` (a ScrollFrame's viewport)."""
+    if isinstance(widget, tkinter.Canvas):
+        yield widget
+    for child in widget.winfo_children():
+        yield from canvases(child)
+
+
 def open_settings(window):
     """Click the Settings segment the way a real click does."""
     window.tabs.set(window.tabs.cget("values")[SETTINGS_TAB_INDEX],
                     from_button_callback=True)
     window.drain()
-    window.root.update_idletasks()
+    window.root.update()
+    # MEASURED (customtkinter 6.0.0, ctk_scrollable_frame.py:79/252-254): a
+    # canvas re-maps its embedded window item only on its next <Configure>. The
+    # Settings tab starts `grid_remove`d, so its cards stay UNVIEWABLE and Tk
+    # refuses them the focus (tk8.6/focus.tcl:143). A real click gets that
+    # <Configure> from the window manager; a hidden test window does not.
+    for canvas in canvases(window.settings_tab):
+        canvas.event_generate("<Configure>")
+    window.root.update()
     return window
 
 
@@ -232,13 +313,31 @@ def takefocus(widget):
     return str(widget.cget("takefocus"))
 
 
+def focus_next(root, path):
+    """One `tk_focusNext` step, retried over the measured Tcl file-read flake.
+
+    MEASURED (Tk 8.6.15, Windows): `tk_focusNext` is not defined by tk.tcl -- it
+    is auto-loaded from `tcl/tk8.6/focus.tcl` on FIRST use in an interpreter, so
+    the first call really reads that file, and a transient sharing violation (a
+    scanner holding it) surfaces as `TclError: couldn't read file ... No error`.
+    Only that transient form is retried; every other Tcl error still fails.
+    """
+    for attempt in range(5):
+        try:
+            return str(root.tk.call("tk_focusNext", path))
+        except tkinter.TclError as error:
+            if "couldn't read file" not in str(error) or attempt == 4:
+                raise
+            root.update()
+    return ""
+
+
 def focus_chain(root, start, limit=400):
     """The Tab path Tk really walks (`tk_focusNext`), as widget paths."""
     seen = []
     first = None
     for _ in range(limit):
-        name = str(root.tk.call("tk_focusNext",
-                                str(start) if not seen else seen[-1]))
+        name = focus_next(root, str(start) if not seen else seen[-1])
         if not name:
             break
         if first is None:
@@ -259,6 +358,10 @@ def test_V336_REG_editor_more_options_focus_and_keys(window):
     never reaches one and nothing draws a focus cue, and `root.bind` returns ""
     for <Escape>, <Control-Key-n> and <Control-Key-1/2/3>. Every assertion below
     reads one of those pre-existing observables.
+
+    The collapse pin (v3-34 audit r2): Tk keeps the focus on a `grid_remove`d
+    widget, so a section collapsed under the user's cursor must hand the
+    keyboard (and the ring) to the disclosure button.
     """
     window, root, controller, path = window
     open_commands(window)
@@ -308,6 +411,28 @@ def test_V336_REG_editor_more_options_focus_and_keys(window):
     assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
     assert window.form_save_button.cget("state") == save_state
 
+    # collapsing while a HIDDEN field holds the focus must move the keyboard (and
+    # its ring) onto the visible disclosure: Tk keeps the focus on a
+    # `grid_remove`d widget, so the keystrokes would land in a field the user
+    # cannot see.
+    more_button.invoke()
+    root.update_idletasks()
+    cooldown_baseline = ring_state(window.cooldown_entry)
+    window.cooldown_entry._entry.focus_set()
+    root.update()
+    assert int(window.cooldown_entry.cget("border_width")) == RING_WIDTH
+    more_button.invoke()
+    root.update()
+    assert window.more_open is False
+    assert window.cooldown_var.get() == "3", "the collapse changed a hidden value"
+    focused = root.focus_get()
+    assert focused is not None
+    assert str(focused).startswith(str(more_button)), (
+        "the collapsed section kept the keyboard focus in a hidden field",
+        focused)
+    assert ring_state(window.cooldown_entry) == cooldown_baseline, (
+        "the hidden field kept its focus ring", ring_state(window.cooldown_entry))
+
     # ---- F5: Tab reaches the controls and the keyboard draws the ring
     assert takefocus(window.phrase_entry._entry) == "1"
     assert takefocus(window.action_type_menu._text_label) == "1"
@@ -483,6 +608,11 @@ def test_V336_the_focus_ring_follows_focus_and_restores_the_baseline(window):
                                                     ring_state(carrier))
 
     check(pairs, "commands")
+    # the Media key selector's carrier (a CTkOptionMenu cannot ring itself)
+    window.action_type_var.set("Media key")
+    root.update_idletasks()
+    check([("media menu", window.media_key_menu._text_label,
+            window.media_key_menu.master)], "media")
     open_settings(window)
     check(settings_pairs, "settings")
     # the switch ring must leave NO border behind (v3-04's ring assertion)
@@ -695,3 +825,62 @@ def test_V336_enter_in_a_text_entry_saves_only_when_save_is_enabled(window):
     assert window.apply_running is False, "an armed recorder let Enter save"
     assert window.hotkey_var.get() == "enter"
     assert window.form_open is True
+
+
+def test_V336_more_options_survives_a_tab_switch(window):
+    """Leaving and re-entering Commands keeps the expanded section open (F4).
+
+    The audit's coverage gap: only a structural rebuild was pinned, not the
+    tab-rail route, which repaints the editor through `_paint_editor`.
+    """
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    window._toggle_more_options()
+    root.update_idletasks()
+    assert window.more_open is True
+    window.phrase_var.set(PHRASE)
+    save_state = window.form_save_button.cget("state")
+
+    show(window, root)
+    press(root, "<Control-Key-3>")
+    assert window.current_tab == "Settings"
+    press(root, "<Control-Key-2>")
+    assert window.current_tab == "Commands"
+    root.update_idletasks()
+    assert window.form_open is True, "the tab switch closed the editor"
+    assert window.more_open is True, "the tab switch collapsed the section"
+    assert window.more_frame.grid_info() != {}
+    assert window.phrase_var.get() == PHRASE
+    assert window.form_save_button.cget("state") == save_state
+
+
+def test_V336_esc_disarms_the_pause_recorder(window):
+    """Esc on an armed Settings pause recorder disarms it and saves nothing."""
+    window, root, controller, path = window
+    open_settings(window)
+    root.update_idletasks()
+    window._read_modifiers = lambda: ()
+    saved = window.pause_hotkey_var.get()
+    press_on(root, window.pause_recorder_field, "<space>")
+    assert window.pause_recording is True
+    press_on(root, window.pause_recorder_field, "<Escape>")
+    assert window.pause_recording is False, "Esc left the pause recorder armed"
+    assert window.pause_hotkey_var.get() == saved, "Esc saved a hotkey"
+    assert window.apply_running is False
+    # the window's own keys are back once the recorder is disarmed
+    assert root.bind("<Escape>") != ""
+    assert root.bind("<Control-Key-n>") != ""
+    window._stop_pause_recording()
+
+
+def test_V336_a_ctrl_chord_on_an_idle_recorder_arms_nothing(window):
+    """Ctrl+Space on a focused but idle recorder belongs to the window (F5)."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    root.update_idletasks()
+    before = window.hotkey_var.get()
+    press_on(root, window.recorder_field, "<space>", state=CTRL)
+    assert window.recording is False, "Ctrl+Space armed the recorder"
+    assert window.hotkey_var.get() == before
diff --git a/window.py b/window.py
index e005994..a85af97 100644
--- a/window.py
+++ b/window.py
@@ -2883,12 +2883,44 @@ class StatusWindow:
             self._notice(summary,
                          "" if self.more_open else self._more_summary_text())
 
+    def _focus_is_inside_more(self):
+        """Does the keyboard focus sit in the section that is about to hide?"""
+        self._assert_main_thread()
+        frame = self.more_frame
+        if frame is None or not frame.winfo_exists():
+            return False
+        try:
+            focused = self.root.focus_get()
+        except (KeyError, tkinter.TclError):
+            return False
+        if focused is None:
+            return False
+        path = str(focused)
+        return path == str(frame) or path.startswith(str(frame) + ".")
+
+    def _focus_more_options_button(self):
+        """Move the focus (and its ring) onto the visible disclosure button."""
+        self._assert_main_thread()
+        button = self.more_options_button
+        target = widgets.focus_target(button) if button is not None else None
+        try:
+            if target is not None and target.winfo_exists():
+                target.focus_set()
+        except tkinter.TclError:
+            pass
+
     def _toggle_more_options(self):
         """The disclosure's click: flip the section; no typed value is lost."""
         self._assert_main_thread()
         if not self.form_open:
             return
         self.more_open = not self.more_open
+        if not self.more_open and self._focus_is_inside_more():
+            # MEASURED: Tk keeps the focus on a widget whose parent is
+            # `grid_remove`d, so after the collapse every keystroke would land in
+            # a field the user cannot see. Move the keyboard (and its ring) onto
+            # the control that hid it. (v3-34 audit r2, F4/F5)
+            self._focus_more_options_button()
         self._paint_more_options()
 
     def _refire_changed(self, *args):
```

## Gate 1 decision (Architect)

APPROVE — solid measured plan and full-suite test radius; follow the notes below to avoid six Tk/CTk traps.

Notes for builder:
1. **Question (Ctrl+N while an editor is already open):** Keep `add_command_clicked()`'s existing `form_open` guard: `Ctrl+N` switches to Commands (`show_commands_tab()`) and calls `add_command_clicked()`, so an already-open editor is shown rather than silently discarding unsaved edits (matching the disabled Add button). Pin this behaviour in `tests/test_v36_editor_keyboard.py`.
2. **F4 `self.more_open` across rebuilds:** Do NOT reset `self.more_open` inside `_render_editor`'s attribute-nulling block (`window.py:2065-2105`). Null only the destroyed widget references (`self.more_frame`, `self.more_options_button`, summary label if separate) there; compute/set `self.more_open` in `_open_form()` and reset it to `False` in `_close_form()`. That way a structural rebuild while open (e.g., clicking "Type it instead" / "Record instead") preserves the user's open/closed state.
3. **F4 hidden-field error check (do NOT check label `.cget("text")`):** `cooldown_problem_label`, `confidence_problem_label`, `apps_problem_label`, and `aliases_problem_label` display `ui_theme.FAINT` help text even when valid (`window.py:3050-3074`). Check the actual error condition (non-empty validation/vocabulary error strings for hidden fields, or non-empty `_stored_confidence_note`), never non-empty label text. Hide the one-line summary text while `self.more_open` is True (show it only when closed, matching the spec/mockup).
4. **F23 `shared_root` binding cleanup (critical):** `tests/app_helpers.py:discard_window` destroys `root`'s children without calling `window.close()` and without clearing `root.bind(...)`. Unbind every root-level binding installed by this item (`<Escape>`, `<Control-n>`, `<Control-N>`, `<Control-Key-1/2/3>`, `<FocusIn>`, `<FocusOut>`) in BOTH `close()` AND a `<Destroy>` binding on `self.body` (the same pattern `self.recent_frame` uses at `window.py:1157`), and guard against rebinding accelerators when `self._closed` is True or while either recorder is armed. Otherwise a discarded test window's `<Control-n>`/`<Escape>` stays on `shared_root` and blocks the next window's recorder `<KeyPress>`.
5. **F5 recorder Space/Enter arming vs recording Space/Enter:** Bind `<space>` and `<Return>` on the recorder frame's own path (`tkinter.Frame.bind`). When the recorder is NOT armed (and no Ctrl/Alt modifier is held), call `start_recording()` / `start_pause_recording()` and return `"break"` so the arming keypress is not immediately captured as the hotkey. When the recorder IS already armed, return `None` (NOT `"break"`) so the keypress continues to `root`'s `<KeyPress>` binding and Space / Enter remain recordable as hotkeys.
6. **F5 dynamic segments & `widgets.Switch` ring safety:**
   - `self.tabs.configure(values=...)` (called by `_sync_commands_tab`) destroys and recreates every segment `CTkButton`. Re-apply `takefocus=1` and focus-ring registration whenever `SelectedTextSegmented` rebuilds its segments (e.g., inside `SelectedTextSegmented._create_button`), and prune/guard destroyed widgets on `<FocusOut>`.
   - Verify on the real `widgets.Switch` that after focusing and blurring a switch, `tests/test_window_switch_ring.py::assert_ring` (including `not canvas.find_withtag("border_parts")`) still passes; if CTk leaves `border_parts` behind on `border_width=0`, clear/avoid it cleanly.
   - Bind `<Control-n>` and `<Control-N>` (both cases), and bind `<Return>` + `<KP_Enter>` on all 10 editor text entries (`phrase_entry`, `hotkey_entry`, `action_text_entry`, `action_path_entry`, `action_args_entry`, `action_url_entry`, `cooldown_entry`, `apps_entry`, `aliases_entry`, `silence_delay_entry`), guarded by `self._visible and self.form_open and not self.recording and not self.pause_recording` and `form_save_button.cget("state") == "normal"`. Also add `aliases_entry` and `silence_delay_entry` to `_set_form_fields_enabled` so keys never leak into them while recording.
7. **Library citations & test hygiene:** Cite the installed `customtkinter` / `tkinter` paths for any new internal attributes/methods used (per standing anti-hallucination rule), reuse `shared_root` in `tests/test_v36_editor_keyboard.py` (L68), and pin every requirement (More options open/closed/summary/error-expand/preserve-on-toggle, focus ring on/off across controls incl. rebuilt tab segments and switch restore, Tab reachability + Space/Enter arming + recording Space/Enter + recording Ctrl+N/Esc, and Esc/Enter/Ctrl+N/Ctrl+1-3 visible-only & inactive while armed).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `12-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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
- L71 window.py test radius = the FULL suite (41/49 test files build the window via helpers/fixtures; grep by name misses
  them). A start()-time settings load must be existence-guarded (`settings.load` CREATES the file; conftest forbids the
  default path) and runs `ensure_settings_ready()` side effects (hotkey). A meter's "off" keys on `_listening`. (v3-31)
- L72 CTk 6.0.0: a CTkButton's text is a real `_text_label`; pin fg AND hover colours; CTkFont has only normal|bold. A
  segmented button's `configure(values=…)` rebuilds every segment and `get()` keeps a stale value: hook its select/
  unselect methods for state cues. Measure a text token on EVERY surface it is drawn on (WIN/SURFACE/SURFACE_2). (v3-32)
- L73 Layout pins read LIVE geometry (`grid_bbox`, `winfo_x()+winfo_width()`), never configured `minsize`/`sticky`. A
  control column = widest control + the row's scaled padx; extra buttons go UNDER the control. Drive ScrollFrame's bar via
  `canvas.tk.call(canvas.cget("yscrollcommand"), a, b)`. "Every notice" = grep every *_notice/*message label writer. (v3-33)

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