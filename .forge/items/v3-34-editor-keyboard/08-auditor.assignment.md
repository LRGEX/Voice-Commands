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

## Builder diff (df59e2c9516591ea99b3ed25d9d98d26573a337b..6ea147aea1fdccc0bcb700f24c8c030e7afa18e6)

```
diff --git a/tests/test_v36_editor_keyboard.py b/tests/test_v36_editor_keyboard.py
new file mode 100644
index 0000000..a768ece
--- /dev/null
+++ b/tests/test_v36_editor_keyboard.py
@@ -0,0 +1,697 @@
+"""v3.6 refine: the editor's "More options" disclosure, visible keyboard focus
+and the window's keyboard accelerators (v3-34, Impeccable F4, F5, F23).
+
+F4  the inline editor showed ~14 controls (grid rows 0..30) at once; a first
+    command needs only a phrase and an action.
+F5  no CTk control could take the keyboard focus (every outer frame reports
+    `-takefocus 0`), so there was no focus ring and the two hotkey recorders
+    could not be reached or armed from the keyboard.
+F23 the window had no accelerators: no Esc, Enter, Ctrl+N, Ctrl+1-3.
+
+Level B: the REAL StatusWindow on this module's mapped 1x1 root (the SAME gate 1
+exception tests/test_commands_recorder.py documents: Tk delivers a KeyPress and
+a FocusIn only to a mapped toplevel, so the module maps its own root far
+off-screen), a REAL AppController with the injected Vosk model and the injected
+listener seams of tests/app_helpers.py, so no microphone, no real key, no
+network. Every assertion reads a PRE-EXISTING observable (a widget's
+`cget("takefocus")`/`cget("border_color")`, `grid_info()`, `winfo_ismapped()`,
+`root.bind(...)`, the Tcl focus chain), and the new attributes are reached
+through `getattr`, so the regression test fails on the pre-fix tree as a plain
+assertion (L18), never as a load error.
+"""
+
+import json
+import tkinter
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import settings
+import ui_theme
+
+PHRASE = "clip the kitchen"          # two known words, unlike ONE_COMMAND's
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+# A command that USES every advanced field, so Edit must open the section.
+ADVANCED_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                     "min_confidence": 0.8, "cooldown_sec": 5,
+                     "apps": ["Discord.exe"], "aliases": ["clip that"]}]
+RING_WIDTH = 2                       # the item's 2 px ACCENT focus indicator
+CLOSED_TEXT = "\u25b8  More options"  # the chevron points right while closed
+OPEN_TEXT = "\u25be  More options"    # ... and down while open
+SUMMARY = "\u00b7 fires at 90%+ \u00b7 3 s cooldown \u00b7 any app"
+COMMANDS_TAB_INDEX = 1
+SETTINGS_TAB_INDEX = 2
+CTRL = 0x4                          # the Tk state bit a real Ctrl press sets
+HIDDEN_WIDGETS = ("confidence_slider", "cooldown_entry", "apps_entry",
+                  "pick_app_button", "aliases_entry", "refire_checkbox")
+HIDDEN_LABELS = ("confidence_problem_label", "cooldown_problem_label",
+                 "apps_problem_label", "aliases_problem_label")
+
+
+@pytest.fixture(scope="module")
+def key_root():
+    """The ONE mapped root of this module (gate 1's documented exception)."""
+    root = app_helpers.tk_root()
+    try:
+        root.overrideredirect(True)
+        root.geometry("1x1+32000+32000")
+        root.deiconify()
+        root.update()
+        yield root
+    finally:
+        try:
+            for job in root.tk.splitlist(root.tk.call("after", "info")):
+                try:
+                    root.after_cancel(job)
+                except Exception:              # noqa: BLE001 - it already ran
+                    pass
+            root.withdraw()
+        finally:
+            root.destroy()
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering.
+
+    A recorded pause hotkey goes through the app's one apply path and would
+    otherwise reach the REAL `RegisterHotKey` (tests/conftest.py forbids it).
+    """
+
+    def __init__(self, hotkey, on_trigger):
+        self.hotkey = hotkey
+        self.registered = False
+
+    def start(self):
+        self.registered = True
+        return True, None
+
+    def stop(self):
+        self.registered = False
+
+
+class SilentPlayer:
+    def play_click(self):
+        pass
+
+    def play_pause(self):
+        pass
+
+    def play_resume(self):
+        pass
+
+
+def make_controller(path, model):
+    """A real AppController with every seam injected (no OS hotkey, no mic)."""
+    controller_module = app_helpers.tray_module("controller")
+
+    def listener_factory(config, events, stop_event):
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=lambda hotkey, on_trigger: FakeHotkey(hotkey,
+                                                            on_trigger))
+    controller.use_model(model)
+    controller.use_sound_player(SilentPlayer())
+    return controller
+
+
+@pytest.fixture
+def window(key_root, tmp_path, model):
+    """A real window on the mapped root, with its own settings file."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = make_controller(path, model)
+    window = app_helpers.make_window(controller, root=key_root)
+    try:
+        # StatusWindow withdraws its root; this module re-maps it ON PURPOSE.
+        key_root.overrideredirect(True)
+        key_root.geometry("1x1+32000+32000")
+        key_root.deiconify()
+        key_root.update()
+        key_root.focus_force()
+        key_root.update()
+        if key_root.focus_get() is None:
+            pytest.fail("the off-screen root could not take the focus, so real "
+                        "Tk key and focus events cannot be delivered")
+        yield window, key_root, controller, path
+    finally:
+        window._stop_recording()
+        window._stop_pause_recording()
+        app_helpers.discard_window(window, key_root)
+        app_helpers.close_controller(controller)
+
+
+# ---- helpers -------------------------------------------------------------
+
+def open_commands(window):
+    """Select the Commands tab the way a real click does."""
+    window.show_commands_tab()
+    window.drain()
+    window.root.update_idletasks()
+    return window
+
+
+def open_settings(window):
+    """Click the Settings segment the way a real click does."""
+    window.tabs.set(window.tabs.cget("values")[SETTINGS_TAB_INDEX],
+                    from_button_callback=True)
+    window.drain()
+    window.root.update_idletasks()
+    return window
+
+
+def load_commands(controller, window, path, commands):
+    """Write the file, load it through the real apply path, and repaint."""
+    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
+    config, errors = settings.load(str(path))
+    assert errors == [], errors
+    ok, message = controller.apply_settings(config)
+    assert ok, message
+    window._editor_key = None
+    window.drain()
+    return window
+
+
+def show(window, root):
+    """Map the window and assert the accelerators are live (F23's condition)."""
+    window.show()
+    root.update()
+    assert window._visible, "the window did not become visible"
+    return window
+
+
+def press(root, spec, **kwargs):
+    """A real Tk key event on the FOCUSED toplevel, as the OS delivers it."""
+    root.focus_force()
+    root.update()
+    root.event_generate(spec, **kwargs)
+    root.update()
+
+
+def press_on(root, widget, spec, **kwargs):
+    """A real Tk key event delivered to `widget` (so its own tag runs first)."""
+    widget.focus_set()
+    root.update()
+    widget.event_generate(spec, **kwargs)
+    root.update()
+
+
+def ring_state(carrier):
+    """The two border attributes a focus ring changes."""
+    return carrier.cget("border_width"), carrier.cget("border_color")
+
+
+def card_row(window, widget):
+    """The editor-card grid row of the card-level frame that holds `widget`."""
+    node = widget
+    while node is not None and node.master is not window.form_frame:
+        node = node.master
+    assert node is not None, "the widget is not inside the editor card"
+    return int(node.grid_info()["row"])
+
+
+def takefocus(widget):
+    """`-takefocus` of a plain Tk widget, a CTk widget's inner one, or a frame.
+
+    A CTkFrame keeps only `cursor` from tkinter.Frame (ctk_base_class.py:28), so
+    its own Tk option is read through the base class; Tk returns 1 as an int for
+    a label and "1" for an entry, so the value is compared as a string.
+    """
+    if isinstance(widget, tkinter.Frame):
+        try:
+            return str(tkinter.Frame.cget(widget, "takefocus"))
+        except tkinter.TclError:
+            return ""
+    return str(widget.cget("takefocus"))
+
+
+def focus_chain(root, start, limit=400):
+    """The Tab path Tk really walks (`tk_focusNext`), as widget paths."""
+    seen = []
+    first = None
+    for _ in range(limit):
+        name = str(root.tk.call("tk_focusNext",
+                                str(start) if not seen else seen[-1]))
+        if not name:
+            break
+        if first is None:
+            first = name
+        elif name == first:
+            break
+        seen.append(name)
+    return seen
+
+
+# ---- the regression: F4, F5 and F23 in one measured pass -----------------
+
+def test_V336_REG_editor_more_options_focus_and_keys(window):
+    """REGRESSION: V336_REG -- no disclosure, no focus, no window keys.
+
+    Pre-fix, on the base commit: the Add card grids all ~22 controls (no
+    "More options" widget exists), every control's `-takefocus` is 0 so Tab
+    never reaches one and nothing draws a focus cue, and `root.bind` returns ""
+    for <Escape>, <Control-Key-n> and <Control-Key-1/2/3>. Every assertion below
+    reads one of those pre-existing observables.
+    """
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    assert window.form_open, "the Add command click opened no editor card"
+    root.update_idletasks()
+
+    # ---- F4: phrase + action first, the advanced fields behind the button
+    more_button = getattr(window, "more_options_button", None)
+    assert more_button is not None, (
+        "the More options disclosure is not built yet")
+    more_frame = getattr(window, "more_frame", None)
+    assert more_frame is not None, "the hidden section is not built yet"
+    assert more_button.cget("text") == CLOSED_TEXT
+    assert more_button.cget("text_color") == ui_theme.ACCENT_TEXT
+    assert more_frame.grid_info() == {}, (
+        "a fresh editor still shows every advanced control")
+    for name in HIDDEN_WIDGETS:
+        assert getattr(window, name).winfo_ismapped() == 0, name
+    for name in HIDDEN_LABELS:
+        assert getattr(window, name).winfo_ismapped() == 0, name
+    summary = getattr(window, "more_summary_label", None)
+    assert summary is not None, "the closed section's summary is not built yet"
+    assert summary.cget("text") == SUMMARY
+    assert summary.winfo_manager() == "grid"
+    # the visible order: Phrase -> Action -> More options -> Cancel/Save
+    assert card_row(window, window.phrase_entry) < card_row(
+        window, window.action_type_menu) < card_row(
+        window, more_button) < card_row(
+        window, window.form_save_button)
+    # opening keeps every typed value and the Save state, and shows the fields
+    window.phrase_var.set(PHRASE)
+    window.hotkey_var.set("alt+k")
+    save_state = window.form_save_button.cget("state")
+    more_button.invoke()
+    root.update_idletasks()
+    assert window.more_open is True and more_frame.grid_info() != {}
+    assert summary.winfo_manager() == "", "the summary still shows while open"
+    assert more_button.cget("text") == OPEN_TEXT
+    for name in HIDDEN_WIDGETS:
+        assert getattr(window, name).winfo_ismapped() == 1, name
+    assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
+    assert window.form_save_button.cget("state") == save_state
+    more_button.invoke()
+    root.update_idletasks()
+    assert more_frame.grid_info() == {}
+    assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
+    assert window.form_save_button.cget("state") == save_state
+
+    # ---- F5: Tab reaches the controls and the keyboard draws the ring
+    assert takefocus(window.phrase_entry._entry) == "1"
+    assert takefocus(window.action_type_menu._text_label) == "1"
+    assert takefocus(window.recorder_field) == "1"
+    assert takefocus(window.listening_switch._canvas) == "1"
+    for segment in window.tabs._buttons_dict.values():
+        assert takefocus(segment._text_label) == "1"
+    before = ring_state(window.phrase_entry)
+    window.phrase_entry._entry.focus_set()
+    root.update()
+    assert int(window.phrase_entry.cget("border_width")) == RING_WIDTH
+    assert window.phrase_entry.cget("border_color") == ui_theme.ACCENT
+    root.focus_force()
+    root.update()
+    assert ring_state(window.phrase_entry) == before
+
+    # ---- F23: the window's keys exist and act while the window is visible
+    assert root.bind("<Escape>") != ""
+    assert root.bind("<Control-Key-n>") != ""
+    assert root.bind("<Control-N>") != ""
+    for index in (1, 2, 3):
+        assert root.bind(f"<Control-Key-{index}>") != ""
+    show(window, root)
+    press(root, "<Escape>")
+    assert window.form_open is False, "Esc did not cancel the open editor"
+    press(root, "<Control-Key-n>")
+    assert window.form_open is True, "Ctrl+N opened no editor"
+    assert window.current_tab == "Commands"
+    press(root, "<Control-Key-1>")
+    assert window.current_tab == "Activity"
+    press(root, "<Control-Key-3>")
+    assert window.current_tab == "Settings"
+    press(root, "<Control-Key-2>")
+    assert window.current_tab == "Commands"
+
+
+# ---- F4: when the section opens, and that it never loses anything --------
+
+def test_V336_more_options_opens_on_a_stored_value_and_on_a_field_error(
+        window):
+    """A stored non-default value opens the section; so does a hidden error."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.edit_command_clicked(0)
+    assert window.form_open
+    root.update_idletasks()
+    # the stored command is the default in every hidden field
+    assert window.more_open is False
+    assert getattr(window, "more_frame").grid_info() == {}
+
+    # a stored command that USES the advanced fields opens them on Edit
+    window.form_cancel_clicked()
+    load_commands(controller, window, path, ADVANCED_COMMAND)
+    window.edit_command_clicked(0)
+    assert window.form_open
+    root.update_idletasks()
+    assert window.more_open is True, (
+        "a stored 0.8 confidence / 5 s cooldown / apps / aliases stayed hidden")
+    assert getattr(window, "more_frame").grid_info() != {}
+    assert getattr(window, "more_summary_label").winfo_manager() == ""
+    assert window.apps_var.get() == "Discord.exe"
+
+    # the closed summary follows a value that is still valid
+    window.form_cancel_clicked()
+    window.add_command_clicked()
+    root.update_idletasks()
+    assert window.more_open is False, "an empty Add form opened the section"
+    window.cooldown_var.set("5")
+    root.update_idletasks()
+    assert window.more_open is False, (
+        "a valid hidden value opened the section by itself")
+    summary = getattr(window, "more_summary_label")
+    assert summary.cget("text") == (
+        "\u00b7 fires at 90%+ \u00b7 5 s cooldown \u00b7 any app")
+    assert summary.winfo_manager() == "grid"
+
+    # a hidden field's ERROR opens the section at once
+    window.cooldown_var.set("70")
+    root.update_idletasks()
+    assert "60" in window.cooldown_problem_label.cget("text")
+    assert window.more_open is True, (
+        "a hidden field's error left the section closed")
+    assert window.cooldown_problem_label.winfo_ismapped() == 1
+    for name in HIDDEN_WIDGETS:
+        assert getattr(window, name).winfo_ismapped() == 1, name
+    window.cooldown_var.set("3")
+    root.update_idletasks()
+    assert window.more_open is True, (
+        "the section closed itself under the user's cursor")
+
+
+def test_V336_more_options_survives_a_structural_rebuild(window):
+    """\"Type it instead\" rebuilds the card; the section stays as it was."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    window.phrase_var.set(PHRASE)
+    window._toggle_more_options()
+    root.update_idletasks()
+    assert window.more_open is True
+    frame = getattr(window, "more_frame")
+
+    window.type_instead_clicked()          # a structural rebuild (hotkey_mode)
+    root.update_idletasks()
+    assert window.more_open is True, "the rebuild collapsed the open section"
+    assert window.more_frame is not frame, "the card was not rebuilt"
+    assert window.more_frame.grid_info() != {}
+    assert window.phrase_var.get() == PHRASE
+    assert window.hotkey_entry.winfo_manager() == "grid"
+
+    window.record_instead_clicked()
+    root.update_idletasks()
+    assert window.more_open is True
+    assert window.more_frame.grid_info() != {}
+    assert window.recorder_field.winfo_manager() == "grid"
+
+
+# ---- F5: the ring follows the focus, on every control class --------------
+
+def test_V336_the_focus_ring_follows_focus_and_restores_the_baseline(window):
+    """Every control class draws a 2 px ACCENT ring in and removes it out."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    window._toggle_more_options()          # the checkbox and slider are visible
+    root.update_idletasks()
+
+    pairs = [
+        ("header switch", window.listening_switch._canvas,
+         window.listening_switch),
+        ("tab segment", window.tabs._buttons_dict[
+            window.tabs.cget("values")[COMMANDS_TAB_INDEX]]._text_label,
+         window.tabs._buttons_dict[window.tabs.cget("values")[
+             COMMANDS_TAB_INDEX]]),
+        ("card switch", window.editor_rows[0]["switch"]._canvas,
+         window.editor_rows[0]["switch"]),
+        ("card button", window.editor_rows[0]["edit"]._text_label,
+         window.editor_rows[0]["edit"]),
+        ("phrase entry", window.phrase_entry._entry, window.phrase_entry),
+        ("action menu", window.action_type_menu._text_label,
+         window.action_type_menu.master),
+        ("recorder field", window.recorder_field, window.recorder_field),
+        ("confidence slider", window.confidence_slider._canvas,
+         window.confidence_slider),
+        ("refire checkbox", window.refire_checkbox._text_label,
+         window.refire_checkbox),
+        ("more options", window.more_options_button._text_label,
+         window.more_options_button),
+        ("save button", window.form_save_button._text_label,
+         window.form_save_button),
+    ]
+    settings_pairs = [
+        ("mic menu", window.mic_menu._text_label, window.mic_menu.master),
+        ("sound switch", window.sound_switch._canvas, window.sound_switch),
+        ("appearance segment", window.theme_selector._buttons_dict[
+            window.theme_selector.cget("values")[0]]._text_label,
+         window.theme_selector._buttons_dict[
+             window.theme_selector.cget("values")[0]]),
+        ("pause recorder", window.pause_recorder_field,
+         window.pause_recorder_field),
+    ]
+
+    def check(pairs, where):
+        for name, target, carrier in pairs:
+            baseline = ring_state(carrier)
+            target.focus_set()
+            root.update()
+            assert int(carrier.cget("border_width")) == RING_WIDTH, (where, name)
+            assert carrier.cget("border_color") == ui_theme.ACCENT, (where, name)
+            root.focus_force()             # a neutral blur: the toplevel
+            root.update()
+            assert ring_state(carrier) == baseline, (where, name, baseline,
+                                                    ring_state(carrier))
+
+    check(pairs, "commands")
+    open_settings(window)
+    check(settings_pairs, "settings")
+    # the switch ring must leave NO border behind (v3-04's ring assertion)
+    assert window.sound_switch.cget("border_width") == 0
+    assert window.sound_switch._canvas.find_withtag("border_parts") == ()
+
+
+def test_V336_the_tab_rail_keeps_its_ring_after_a_value_rebuild(window):
+    """`configure(values=...)` re-creates every segment; they stay focusable."""
+    window, root, controller, path = window
+    open_commands(window)
+    window._sync_commands_tab(3)           # what the count change really runs
+    root.update_idletasks()
+    segments = list(window.tabs._buttons_dict.values())
+    assert len(segments) == 3, segments
+    for segment in segments:
+        assert takefocus(segment._text_label) == "1"
+    segment = segments[COMMANDS_TAB_INDEX]
+    baseline = ring_state(segment)
+    segment._text_label.focus_set()
+    root.update()
+    assert segment.cget("border_color") == ui_theme.ACCENT
+    assert int(segment.cget("border_width")) == RING_WIDTH
+    root.focus_force()
+    root.update()
+    assert ring_state(segment) == baseline
+
+
+# ---- F5: Tab order, and hidden fields drop out of it --------------------
+
+def test_V336_tab_reaches_the_editor_in_visual_order(window):
+    """The real Tcl focus chain: phrase -> action -> recorder -> Save."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    root.update_idletasks()
+    start = window.phrase_entry._entry
+    # the chain is walked FROM the phrase entry, so it comes back to it last
+    order = [str(widget) for widget in (
+        window.action_type_menu._text_label, window.recorder_field,
+        window.type_instead_button._text_label,
+        window.more_options_button._text_label,
+        window.form_cancel_button._text_label,
+        window.form_save_button._text_label)]
+    chain = focus_chain(root, start)
+    assert chain and chain[-1] == str(start), (
+        "the Tab chain does not come back to the phrase entry", chain)
+    indices = [chain.index(item) for item in order if item in chain]
+    assert len(indices) == len(order), (
+        "a visible editor control is not in the Tab chain",
+        [(item, item in chain) for item in order])
+    assert indices == sorted(indices), (indices, order)
+    # a closed section is skipped for free (tk8.6/focus.tcl:143)
+    assert str(window.cooldown_entry._entry) not in chain
+    assert str(window.refire_checkbox._text_label) not in chain
+    window._toggle_more_options()
+    root.update_idletasks()
+    chain = focus_chain(root, start)
+    assert chain[-1] == str(start), chain
+    for name in ("cooldown_entry", "apps_entry", "aliases_entry"):
+        assert str(getattr(window, name)._entry) in chain, name
+    assert str(window.refire_checkbox._text_label) in chain
+    assert str(window.confidence_slider._canvas) in chain
+    # the re-fire delay row is its own disclosure (v3-20): shown only when on
+    assert str(window.silence_delay_entry._entry) not in chain
+    window.refire_on_silence_var.set(True)
+    root.update_idletasks()
+    assert str(window.silence_delay_entry._entry) in focus_chain(root, start)
+    indices = [chain.index(item) for item in order if item in chain]
+    assert indices == sorted(indices), indices
+
+
+# ---- F5: Space/Enter arm a focused recorder, and stay recordable ---------
+
+def test_V336_space_and_enter_arm_a_focused_recorder(window):
+    """Space/Enter on the recorder arm it; once armed they RECORD as keys."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    root.update_idletasks()
+    assert takefocus(window.recorder_field) == "1"
+
+    press_on(root, window.recorder_field, "<space>")
+    assert window.recording is True, "Space on the focused recorder armed nothing"
+    assert window.hotkey_var.get() == "", "the arming key was recorded"
+    press_on(root, window.recorder_field, "<KeyPress>", keysym="space")
+    assert window.hotkey_var.get() == "space"
+    assert window.recording is False
+
+    press_on(root, window.recorder_field, "<Return>")
+    assert window.recording is True, "Enter on the focused recorder armed nothing"
+    assert window.hotkey_var.get() == "space"
+    press_on(root, window.recorder_field, "<KeyPress>", keysym="Return")
+    assert window.hotkey_var.get() == "enter"
+    assert window.recording is False
+
+    # the Settings pause recorder takes the same two keys; its own rule refuses
+    # a bare key (global_hotkey.parse_pause_hotkey), so the recorded one has a
+    # modifier. `_read_modifiers` is the recorder's own seam (no real key state).
+    open_settings(window)
+    root.update_idletasks()
+    window._read_modifiers = lambda: ()
+    assert takefocus(window.pause_recorder_field) == "1"
+    press_on(root, window.pause_recorder_field, "<space>")
+    assert window.pause_recording is True
+    press_on(root, window.pause_recorder_field, "<KeyPress>", keysym="space",
+             state=CTRL)
+    assert window.pause_hotkey_var.get() == "ctrl+space"
+    assert window.pause_recording is False
+    editor_helpers.wait_for_apply(window, controller)
+    window._stop_pause_recording()
+
+
+# ---- F23: the window's keys ---------------------------------------------
+
+def test_V336_window_keys_esc_ctrl_n_and_ctrl_digits(window):
+    """The accelerators act only while visible, and never while armed."""
+    window, root, controller, path = window
+    open_commands(window)
+    show(window, root)
+
+    # hidden window: nothing happens (the item's "only while visible")
+    window.hide()
+    root.update()
+    press(root, "<Control-Key-n>")
+    assert window.form_open is False, "Ctrl+N acted on a hidden window"
+    assert window.current_tab == "Commands"
+
+    show(window, root)
+    press(root, "<Control-Key-n>")
+    assert window.form_open is True, "Ctrl+N opened no editor"
+    assert window.current_tab == "Commands"
+    window.phrase_var.set(PHRASE)
+    # Ctrl+N with the editor already open keeps it (its Add button is disabled)
+    press(root, "<Control-Key-n>")
+    assert window.form_open is True
+    assert window.phrase_var.get() == PHRASE, "Ctrl+N discarded typed input"
+
+    press(root, "<Control-Key-1>")
+    assert window.current_tab == "Activity"
+    assert window.form_open is True, "switching tabs lost the open editor"
+    press(root, "<Control-Key-3>")
+    assert window.current_tab == "Settings"
+    press(root, "<Control-Key-2>")
+    assert window.current_tab == "Commands"
+
+    press(root, "<Escape>")
+    assert window.form_open is False, "Esc did not cancel the editor"
+    press(root, "<Escape>")                     # nothing open: no error
+    assert window.form_open is False
+
+    # armed recorder: the accelerators are unbound so the key is RECORDABLE
+    press(root, "<Control-Key-n>")
+    assert window.form_open is True
+    press_on(root, window.recorder_field, "<space>")
+    assert window.recording is True
+    assert root.bind("<Escape>") == "" and root.bind("<Control-Key-n>") == "", (
+        "a root accelerator would shadow the recorder's <KeyPress> capture")
+    press_on(root, window.recorder_field, "<Control-Key-n>")
+    assert window.hotkey_var.get() == "ctrl+n", (
+        "Ctrl+N was not recordable as a hotkey")
+    assert window.form_open is True
+    assert root.bind("<Escape>") != "" and root.bind("<Control-Key-n>") != ""
+
+    # an armed recorder's own Esc cancels the recording, not the editor
+    press_on(root, window.recorder_field, "<space>")
+    assert window.recording is True
+    press_on(root, window.recorder_field, "<Escape>")
+    assert window.recording is False
+    assert window.form_open is True, "the recorder's Esc cancelled the editor"
+
+
+def test_V336_enter_in_a_text_entry_saves_only_when_save_is_enabled(window):
+    """Enter in an editor entry is Save; never with Save disabled or recording."""
+    window, root, controller, path = window
+    open_commands(window)
+    window.add_command_clicked()
+    show(window, root)
+    root.update_idletasks()
+
+    # Save disabled (the phrase duplicates the stored one): Enter changes nothing
+    window.phrase_var.set("discord clip that")
+    window.hotkey_var.set("alt+c")
+    root.update_idletasks()
+    assert window.form_save_button.cget("state") == "disabled"
+    press_on(root, window.phrase_entry._entry, "<Return>")
+    assert window.apply_running is False, "Enter saved with Save disabled"
+    assert window.form_open is True
+
+    # a valid command: Enter in a text entry saves through the real apply path
+    window.phrase_var.set(PHRASE)
+    window.hotkey_var.set("alt+k")
+    root.update_idletasks()
+    assert window.form_save_button.cget("state") == "normal"
+    press_on(root, window.phrase_entry._entry, "<Return>")
+    assert window.apply_running is True, "Enter started no apply"
+    editor_helpers.wait_for_apply(window, controller)
+    assert window.form_open is False, "the saved editor stayed open"
+    assert window.apply_message == ""
+    saved = controller.editor_state()["commands"]
+    assert [command.phrase for command in saved] == ["discord clip that", PHRASE]
+
+    # an armed recorder owns the key: Enter records instead of saving
+    open_commands(window)
+    window.add_command_clicked()
+    root.update_idletasks()
+    press_on(root, window.recorder_field, "<space>")
+    assert window.recording is True
+    press_on(root, window.recorder_field, "<KeyPress>", keysym="Return")
+    assert window.apply_running is False, "an armed recorder let Enter save"
+    assert window.hotkey_var.get() == "enter"
+    assert window.form_open is True
diff --git a/widgets.py b/widgets.py
index 5e18860..06bb149 100644
--- a/widgets.py
+++ b/widgets.py
@@ -12,6 +12,7 @@ become `F1`-`F12`; anything else is shown as written.
 """
 
 import sys
+import tkinter
 
 import customtkinter as ctk
 from customtkinter.windows.widgets.core_rendering import CTkCanvas, DrawEngine
@@ -415,8 +416,18 @@ class SelectedTextSegmented(ctk.CTkSegmentedButton):
 
     def __init__(self, *args, **kwargs):
         self._bold_font = None
+        # v3-34 (F5): the window's focus rings, so a rebuilt segment keeps its
+        # Tab reachability and its focus ring.
+        self.focus_rings = None
         super().__init__(*args, **kwargs)
 
+    def _create_button(self, index: int, value: str):
+        """One segment; `configure(values=...)` rebuilds every one of them."""
+        button = super()._create_button(index, value)
+        if self.focus_rings is not None:
+            self.focus_rings.register(button)
+        return button
+
     def _selected_font(self):
         """The selected segment's font: the widget's own, in bold."""
         if self._bold_font is None:
@@ -524,3 +535,159 @@ class ScrollFrame(ctk.CTkScrollableFrame):
                 canvas.update_idletasks()
         elif canvas.yview() != (0.0, 1.0):
             self._scroll_command("scroll", step, "units")
+
+
+# ---- keyboard focus (v3-34, F5): a 2 px ACCENT ring on every control ------
+FOCUS_RING_WIDTH = 2          # the item's 2 px focus indicator
+
+# The CTk controls a Tab pass must reach. A CTkSegmentedButton is a FRAME whose
+# segments are CTkButtons (ctk_segmented_button.py:176), so the tree walk finds
+# them; a recorder field is a CTkFrame and is registered explicitly.
+FOCUSABLE_TYPES = (ctk.CTkButton, ctk.CTkEntry, ctk.CTkCheckBox, ctk.CTkSlider,
+                   ctk.CTkSwitch, ctk.CTkOptionMenu)
+
+
+def focus_target(widget):
+    """The inner Tk widget Tab must reach to focus one CTk control, or None.
+
+    MEASURED (customtkinter 6.0.0): `tk::FocusOK` returns 0 the moment a
+    widget's `-takefocus` is 0, BEFORE any binding check
+    (tcl/tk8.6/focus.tcl:129-136), and every CTk control leaves `-takefocus 0`
+    on its outer frame, so Tab only ever reached a CTkEntry's inner entry (it
+    has class key bindings). The one inner widget a key really lands in is
+    `_entry` (ctk_entry.py:84), `_text_label` (ctk_button.py:225,
+    ctk_checkbox.py, ctk_optionmenu.py:104) or `_canvas` (ctk_slider.py,
+    ctk_switch.py). A CTkFrame IS a tkinter.Frame (ctk_frame.py:23), so a
+    recorder field takes the focus itself.
+    """
+    if isinstance(widget, ctk.CTkEntry):
+        return getattr(widget, "_entry", None)
+    if isinstance(widget, (ctk.CTkButton, ctk.CTkCheckBox, ctk.CTkOptionMenu)):
+        return getattr(widget, "_text_label", None)
+    if isinstance(widget, (ctk.CTkSlider, ctk.CTkSwitch)):
+        return getattr(widget, "_canvas", None)
+    if isinstance(widget, ctk.CTkFrame):
+        return widget
+    return None
+
+
+class FocusRings:
+    """One root-level <FocusIn>/<FocusOut> dispatcher that draws the ring.
+
+    MEASURED on a mapped root: a root-level <FocusIn>/<FocusOut> bound with
+    `add="+"` sees every focus change in the window (inner entries, button text
+    labels, recorder frames) and keeps CTk's own handler (ctk_tk.py:81); a
+    binding installed through CTkFrame/CTkButton.bind lands on the internal
+    `_canvas`/label and never sees the frame's own focus event.
+
+    The ring is `border_width=2` + `border_color=ACCENT`, which
+    CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/CTkSwitch all accept and
+    draw as their border (`_draw` -> draw_engine border parts); the exact
+    baseline is restored on focus out. CTkOptionMenu and CTkSegmentedButton
+    refuse `border_color` (ValueError, measured), so an option menu's ring is
+    drawn on a CARRIER: the frame that encloses it.
+    """
+
+    def __init__(self, root):
+        self.root = root
+        self._targets = {}       # str(inner widget): (inner, carrier, baseline)
+        self._focused = None
+        self._closed = False
+        # add="+": CTk's own root handler must keep running (ctk_tk.py:81).
+        self._in_binding = root.bind("<FocusIn>", self._on_focus_in, add="+")
+        self._out_binding = root.bind("<FocusOut>", self._on_focus_out, add="+")
+
+    # ---- registration ----------------------------------------------------
+    def register(self, widget, carrier=None):
+        """Make one CTk control Tab-reachable and give it a focus ring."""
+        if self._closed or widget is None:
+            return None
+        target = focus_target(widget)
+        if target is None:
+            return None
+        key = str(target)
+        known = self._targets.get(key)
+        if known is not None and known[0] is target:
+            return target
+        carrier = widget if carrier is None else carrier
+        try:
+            if isinstance(target, ctk.CTkFrame):
+                # A CTkFrame passes only `cursor` on to tkinter.Frame
+                # (ctk_base_class.py:28), so the recorder frames' own Tk option
+                # is set through the base class.
+                tkinter.Frame.configure(target, takefocus=1)
+            else:
+                target.configure(takefocus=1)
+            baseline = (carrier.cget("border_width"),
+                        carrier.cget("border_color"))
+        except (tkinter.TclError, ValueError):
+            return None
+        self._targets[key] = (target, carrier, baseline)
+        return target
+
+    def register_tree(self, widget):
+        """Register every CTk control under `widget` (a rebuild re-runs it)."""
+        if self._closed:
+            return
+        for child in widget.winfo_children():
+            if isinstance(child, FOCUSABLE_TYPES):
+                self.register(child)
+            self.register_tree(child)
+
+    # ---- the dispatcher --------------------------------------------------
+    def _entry_for(self, event):
+        """The registration this focus event belongs to (a stale path is not).
+
+        Tk reuses a widget path once the widget is destroyed, so the OBJECT is
+        compared too: a rebuilt control never inherits the old one's baseline.
+        """
+        entry = self._targets.get(str(event.widget))
+        if entry is None or entry[0] is not event.widget:
+            return None
+        try:
+            if not entry[0].winfo_exists():
+                return None
+        except tkinter.TclError:
+            return None
+        return entry
+
+    @staticmethod
+    def _paint(entry, border_width, border_color):
+        try:
+            entry[1].configure(border_width=border_width,
+                               border_color=border_color)
+        except (tkinter.TclError, ValueError):
+            pass                     # a destroyed carrier has no ring to clear
+
+    def _on_focus_in(self, event):
+        entry = self._entry_for(event)
+        if entry is None:
+            return None
+        self._paint(entry, FOCUS_RING_WIDTH, ui_theme.ACCENT)
+        self._focused = entry
+        return None
+
+    def _on_focus_out(self, event):
+        entry = self._entry_for(event)
+        if entry is None:
+            return None
+        self._paint(entry, *entry[2])
+        if self._focused is entry:
+            self._focused = None
+        return None
+
+    def unbind(self):
+        """Remove this window's two root bindings (a shared root outlives it)."""
+        if self._closed:
+            return
+        self._closed = True
+        self._targets = {}
+        self._focused = None
+        for sequence, binding in (("<FocusIn>", self._in_binding),
+                                  ("<FocusOut>", self._out_binding)):
+            if not binding:
+                continue
+            try:
+                self.root.unbind(sequence, binding)
+            except tkinter.TclError:
+                pass
diff --git a/window.py b/window.py
index e86e05b..e005994 100644
--- a/window.py
+++ b/window.py
@@ -151,6 +151,16 @@ FORM_ADD_TITLE = "New command"
 FORM_EDIT_TITLE = "Edit command"
 FORM_SAVE_TITLE = "Save"
 ADD_BUTTON = "Add command"
+# v3-34 (F4): phrase and action first, everything else behind a disclosure
+# (design/ui-v3-refine.html scene 4, user I66 "Everything").
+MORE_OPTIONS_CLOSED = "\u25b8  More options"          # closed: chevron right
+MORE_OPTIONS_OPEN = "\u25be  More options"            # open: chevron down
+MORE_SUMMARY = "\u00b7 fires at {percent}%+ \u00b7 {cooldown} s cooldown \u00b7 {apps}"
+MORE_ANY_APP = "any app"
+# The hidden fields' defaults: any other value opens the section at once.
+MORE_DEFAULT_CONFIDENCE = 0.9
+MORE_DEFAULT_COOLDOWN = "3"
+MORE_DEFAULT_SILENCE_DELAY = "2"
 
 # ---- the Commands tab (v2-03, design #p-commands) -------------------------
 PHRASE_HELP = ("Two or more English words. Longer, unusual phrases trigger by "
@@ -691,6 +701,15 @@ class StatusWindow:
         self._update_dismissed = None   # the latest_version the user dismissed
         self._update_checked_at = None  # v3-33 (F14): when a check finished here
         self._visible = False
+        # v3-34 (F4): the "More options" disclosure's state lives on the
+        # window, not on the card, so a structural rebuild keeps it (the gate 1
+        # note: only the destroyed widget references are nulled there).
+        self.more_open = False
+        self.more_frame = None
+        self.more_options_button = None
+        self.more_summary_label = None
+        # v3-34 (F23): the root accelerators installed while the window lives.
+        self._accelerator_bindings = []
         self._listening = False
         self._state = STATE_PAUSED
         self._minimised = False         # <Unmap> with wm_state() == "iconic"
@@ -745,6 +764,8 @@ class StatusWindow:
         except tkinter.TclError:
             pass                        # an icon is cosmetic, never fatal
         self._set_titlebar_colour(self.current_theme)
+        # v3-34 (F5): ONE focus-ring dispatcher for the whole window.
+        self.focus_rings = widgets.FocusRings(self.root)
         self._build()
         # v3-05: a minimise must stop the header animation at once. Tk's
         # <Map>/<Unmap> fire for CHILD widgets too (the root is in every child's
@@ -752,6 +773,15 @@ class StatusWindow:
         self.root.bind("<Map>", self._on_root_map, add="+")
         self.root.bind("<Unmap>", self._on_root_unmap, add="+")
         self.root.withdraw()
+        # v3-34 (F23): the window's keyboard accelerators; each handler acts only
+        # while `_visible`. The body's <Destroy> takes them off a shared root
+        # when a discarded window (tests) never calls close().
+        self._bind_window_keys()
+        # MEASURED: CTkFrame.bind forwards to the internal `_canvas`
+        # (ctk_frame.py:185-190), so the body's own <Destroy> is bound through
+        # the tkinter base -- otherwise the discarded test window's root
+        # bindings would survive on a shared root.
+        tkinter.Frame.bind(self.body, "<Destroy>", self._on_body_destroy)
         controller.subscribe(self.on_state_changed)
 
     # ---- read-only view (used by the tests too) ---------------------------
@@ -936,6 +966,8 @@ class StatusWindow:
         self._running = False
         self.refreshing = False          # a refresh in flight will never report back
         self._unbind_recorder()          # a stale root KeyPress binding is fatal
+        self._unbind_window_keys()       # v3-34: so are stale accelerators
+        self.focus_rings.unbind()
         self.pause_recording = False
         self._unbind_pause_recorder()
         self._forget_recent_appearance()
@@ -974,6 +1006,9 @@ class StatusWindow:
         self._build_editor(self.commands_tab)
         self._build_settings(self.settings_tab)
         self._show_frame(ACTIVITY_TAB)
+        # v3-34 (F5): every CTk control the build created becomes Tab-reachable
+        # and gets its focus ring (a rebuilt subtree re-runs this).
+        self.focus_rings.register_tree(self.root)
         # Settle the layout ONCE, here: the v2 tree is bigger, and a later widget
         # configure (e.g. the picker's state during Refresh) would otherwise pay
         # the whole pending geometry pass inside a Tk callback (measured: 88 ms).
@@ -1037,6 +1072,9 @@ class StatusWindow:
             unselected_hover_color=ui_theme.SURFACE_2,
             text_color=ui_theme.MUTED)
         self.tabs.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
+        # v3-34 (F5): `configure(values=...)` rebuilds every segment, so the
+        # segmented button re-applies the ring itself (widgets.py).
+        self.tabs.focus_rings = self.focus_rings
         self.tabs.set(ACTIVITY_TAB)
 
     def _build_status(self, tab):
@@ -1349,8 +1387,10 @@ class StatusWindow:
 
         # ---- Microphone --------------------------------------------------
         microphone = self._settings_card(scroller, 0, "MICROPHONE")
+        mic_menu_carrier = self._focus_carrier(microphone)
+        mic_menu_carrier.grid(row=1, column=0, sticky="ew", padx=(14, 6))
         self.mic_menu = ctk.CTkOptionMenu(
-            microphone, values=[MIC_DEFAULT], dynamic_resizing=False,
+            mic_menu_carrier, values=[MIC_DEFAULT], dynamic_resizing=False,
             command=self._on_mic_selected,
             font=ui_theme.font(ui_theme.FONT_SUB),
             corner_radius=ui_theme.RADIUS_S,
@@ -1359,7 +1399,8 @@ class StatusWindow:
             dropdown_fg_color=ui_theme.SURFACE_2,
             dropdown_hover_color=ui_theme.SURFACE_3,
             dropdown_text_color=ui_theme.TEXT)
-        self.mic_menu.grid(row=1, column=0, sticky="ew", padx=(14, 6))
+        self.mic_menu.grid(row=0, column=0, sticky="ew")
+        self.focus_rings.register(self.mic_menu, carrier=mic_menu_carrier)
         # The design's .icon-btn: the refresh arrow, icon-only (no label).
         self.mic_refresh_button = ctk.CTkButton(
             microphone, text="\u21bb", width=28, height=28,
@@ -1460,6 +1501,7 @@ class StatusWindow:
         self.theme_selector.grid(row=0, column=1, sticky="e", padx=(12, 0))
         self.theme_selector.set(THEME_LABELS.get(self.current_theme,
                                                  THEME_LABELS[settings.DEFAULT_THEME]))
+        self.theme_selector.focus_rings = self.focus_rings
         self.theme_notice_label = ctk.CTkLabel(
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
@@ -1487,6 +1529,10 @@ class StatusWindow:
         # labels go straight into the field, inset on every side.
         self.pause_recorder_body = self.pause_recorder_field
         self._bind_pause_recorder_clicks(self.pause_recorder_field)
+        # v3-34 (F5): the recorder is a control: Tab reaches it and Space/Enter
+        # arms it, exactly like a click.
+        self.focus_rings.register(self.pause_recorder_field)
+        self._bind_recorder_arm_keys(self.pause_recorder_field, pause=True)
         self.pause_recorder_field.bind(
             "<FocusOut>", self._on_pause_recorder_focus_out)
         self.pause_hotkey_entry = ctk.CTkEntry(
@@ -1850,6 +1896,9 @@ class StatusWindow:
         values[1] = label
         self.tabs.configure(values=values)
         self.tabs.set(self._tab_label(self.current_tab))
+        # v3-34 (F5): `configure(values=...)` re-created every segment, so their
+        # focus rings and Tab reachability are applied again.
+        self.focus_rings.register_tree(self.tabs)
 
     def _paint_editor(self):
         """Repaint the rows, the picker and the form from the loaded settings."""
@@ -2065,6 +2114,11 @@ class StatusWindow:
         self.editor_rows = []                  # drop the old widgets FIRST
         self._clear(self.editor_list)          # so their fonts die in _clear
         self.form_frame = None
+        # v3-34 (F4): only the destroyed widgets are dropped here; `more_open`
+        # is the user's choice and survives a structural rebuild (gate 1 note 2).
+        self.more_frame = None
+        self.more_options_button = None
+        self.more_summary_label = None
         self.recorder_body = None
         self.recorder_placeholder = None
         self.recorder_hint_label = None
@@ -2115,6 +2169,8 @@ class StatusWindow:
         self._paint_editor_notice()
         if self.form_open:
             self._update_form()
+        # v3-34 (F5): the rebuilt cards' buttons and switches take focus too.
+        self.focus_rings.register_tree(self.editor_list)
 
     def _build_command_card(self, parent, row, index, command, broken, last_one):
         """One design .cmd card: quoted phrase, keycap meta, Edit/Delete."""
@@ -2402,15 +2458,19 @@ class StatusWindow:
         ctk.CTkLabel(action_head, text=ACTION_TYPE_FIELD_LABEL, anchor="w",
                      font=ui_theme.font(12),
                      text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w")
+        action_type_carrier = self._focus_carrier(action_head)
+        action_type_carrier.grid(row=0, column=1, sticky="e")
         self.action_type_menu = ctk.CTkOptionMenu(
-            action_head, values=list(ACTION_TYPE_CHOICES), width=130, height=28,
-            variable=self.action_type_var,
+            action_type_carrier, values=list(ACTION_TYPE_CHOICES), width=130,
+            height=28, variable=self.action_type_var,
             fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
             button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
             dropdown_fg_color=ui_theme.SURFACE_2,
             dropdown_hover_color=ui_theme.SURFACE_3,
             dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
-        self.action_type_menu.grid(row=0, column=1, sticky="e")
+        self.action_type_menu.grid(row=0, column=0, sticky="e")
+        self.focus_rings.register(self.action_type_menu,
+                                  carrier=action_type_carrier)
 
         self.hotkey_panel = ctk.CTkFrame(card, fg_color="transparent")
         self.hotkey_panel.grid(row=5, column=0, sticky="ew")
@@ -2473,16 +2533,18 @@ class StatusWindow:
                      font=ui_theme.font(12),
                      text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
                                                      padx=14, pady=(10, 0))
+        media_carrier = self._focus_carrier(media_panel)
+        media_carrier.grid(row=1, column=0, sticky="w", padx=14, pady=(4, 0))
         self.media_key_menu = ctk.CTkOptionMenu(
-            media_panel, values=list(MEDIA_CHOICES), width=160, height=30,
+            media_carrier, values=list(MEDIA_CHOICES), width=160, height=30,
             variable=self.media_key_var,
             fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
             button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
             dropdown_fg_color=ui_theme.SURFACE_2,
             dropdown_hover_color=ui_theme.SURFACE_3,
             dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
-        self.media_key_menu.grid(row=1, column=0, sticky="w", padx=14,
-                                 pady=(4, 0))
+        self.media_key_menu.grid(row=0, column=0, sticky="w")
+        self.focus_rings.register(self.media_key_menu, carrier=media_carrier)
         self.action_panels[actions.ACTION_MEDIA] = media_panel
 
         type_panel = ctk.CTkFrame(card, fg_color="transparent")
@@ -2550,8 +2612,28 @@ class StatusWindow:
 
         self.action_problem_label = self._form_message_label(card, 10)
 
-        confidence_head = ctk.CTkFrame(card, fg_color="transparent")
-        confidence_head.grid(row=11, column=0, sticky="ew", padx=14,
+        # v3-34 (F4): the "More options" disclosure. A first command needs only
+        # a phrase and an action, so the 19 advanced fields live in ONE container
+        # that starts grid_remove()d (L64): a fresh editor is short, and Tab skips
+        # the hidden fields for free (tk8.6/focus.tcl:143 walks viewable widgets
+        # only). Its state is the window's `more_open`, so a structural rebuild
+        # ("Type it instead") keeps whatever the user chose.
+        self.more_options_button = self._link_button(
+            card, MORE_OPTIONS_CLOSED, self._toggle_more_options)
+        self.more_options_button.grid(row=11, column=0, sticky="w", padx=14,
+                                      pady=(8, 0))
+        self.more_summary_label = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(11), text_color=ui_theme.MUTED)
+        self.more_summary_label.grid(row=12, column=0, sticky="ew", padx=14,
+                                     pady=(2, 0))
+        self.more_frame = ctk.CTkFrame(card, fg_color="transparent")
+        self.more_frame.grid(row=13, column=0, sticky="ew")
+        self.more_frame.grid_columnconfigure(0, weight=1)
+        more = self.more_frame
+
+        confidence_head = ctk.CTkFrame(more, fg_color="transparent")
+        confidence_head.grid(row=0, column=0, sticky="ew", padx=14,
                              pady=(10, 0))
         confidence_head.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(confidence_head, text="Minimum confidence", anchor="w",
@@ -2563,27 +2645,27 @@ class StatusWindow:
             font=ui_theme.font(12, "bold"), text_color=ui_theme.TEXT)
         self.confidence_value_label.grid(row=0, column=1, sticky="e")
         self.confidence_slider = ctk.CTkSlider(
-            card, from_=50, to=100, number_of_steps=50, height=16,
+            more, from_=50, to=100, number_of_steps=50, height=16,
             variable=self.confidence_pct_var,
             fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
             button_color=ui_theme.ACCENT,
             button_hover_color=ui_theme.ACCENT_2)
-        self.confidence_slider.grid(row=12, column=0, sticky="ew", padx=14,
+        self.confidence_slider.grid(row=1, column=0, sticky="ew", padx=14,
                                     pady=(4, 0))
-        self.confidence_problem_label = self._form_message_label(card, 13)
+        self.confidence_problem_label = self._form_message_label(more, 2)
         self.confidence_notice_label = ctk.CTkLabel(
-            card, text="", anchor="w", justify="left", wraplength=380,
+            more, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(11), text_color=ui_theme.WARN_TEXT)
-        self.confidence_notice_label.grid(row=14, column=0, sticky="ew",
+        self.confidence_notice_label.grid(row=3, column=0, sticky="ew",
                                           padx=14, pady=(4, 0))
         self.confidence_notice_label.grid_remove()
 
-        ctk.CTkLabel(card, text="Cooldown", anchor="w",
+        ctk.CTkLabel(more, text="Cooldown", anchor="w",
                      font=ui_theme.font(12),
                      text_color=ui_theme.MUTED).grid(
-            row=15, column=0, sticky="w", padx=14, pady=(10, 0))
-        stepper = ctk.CTkFrame(card, fg_color="transparent")
-        stepper.grid(row=16, column=0, sticky="w", padx=14, pady=(4, 0))
+            row=4, column=0, sticky="w", padx=14, pady=(10, 0))
+        stepper = ctk.CTkFrame(more, fg_color="transparent")
+        stepper.grid(row=5, column=0, sticky="w", padx=14, pady=(4, 0))
         self.cooldown_minus_button = ctk.CTkButton(
             stepper, text="\u2212", width=30, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -2604,13 +2686,13 @@ class StatusWindow:
             font=ui_theme.font(14),
             command=lambda: self.step_cooldown(COOLDOWN_STEP))
         self.cooldown_plus_button.grid(row=0, column=2)
-        self.cooldown_problem_label = self._form_message_label(card, 17)
+        self.cooldown_problem_label = self._form_message_label(more, 6)
 
         # v3-11: the optional foreground app filter, between Cooldown and the
         # buttons: a comma-separated entry plus an inline running-app picker
         # (never a native popup menu: that posts a visible OS menu).
-        apps_head = ctk.CTkFrame(card, fg_color="transparent")
-        apps_head.grid(row=18, column=0, sticky="ew", padx=14, pady=(10, 0))
+        apps_head = ctk.CTkFrame(more, fg_color="transparent")
+        apps_head.grid(row=7, column=0, sticky="ew", padx=14, pady=(10, 0))
         apps_head.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(apps_head, text=APPS_FIELD_LABEL, anchor="w",
                      font=ui_theme.font(12),
@@ -2623,53 +2705,53 @@ class StatusWindow:
             font=ui_theme.font(11), command=self.pick_app_clicked)
         self.pick_app_button.grid(row=0, column=1, sticky="e")
         self.apps_entry = ctk.CTkEntry(
-            card, textvariable=self.apps_var, height=34,
+            more, textvariable=self.apps_var, height=34,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.apps_entry.grid(row=19, column=0, sticky="ew", padx=14,
+        self.apps_entry.grid(row=8, column=0, sticky="ew", padx=14,
                              pady=(4, 0))
         # The picker panel: one button per running app, hidden until asked for.
         self.app_picker_frame = ctk.CTkFrame(
-            card, fg_color=ui_theme.SURFACE_2, corner_radius=ui_theme.RADIUS_S,
+            more, fg_color=ui_theme.SURFACE_2, corner_radius=ui_theme.RADIUS_S,
             border_width=1, border_color=ui_theme.BORDER)
-        self.app_picker_frame.grid(row=20, column=0, sticky="ew", padx=14,
+        self.app_picker_frame.grid(row=9, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
         self.app_picker_frame.grid_columnconfigure(0, weight=1)
         self.app_picker_frame.grid_remove()
         self.app_picker_buttons = []
         self.app_picker_notice_label = ctk.CTkLabel(
-            card, text="", anchor="w", justify="left", wraplength=380,
+            more, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(11), text_color=ui_theme.MUTED)
-        self.app_picker_notice_label.grid(row=21, column=0, sticky="ew",
+        self.app_picker_notice_label.grid(row=10, column=0, sticky="ew",
                                           padx=14, pady=(4, 0))
         self.app_picker_notice_label.grid_remove()
-        self.apps_problem_label = self._form_message_label(card, 22)
+        self.apps_problem_label = self._form_message_label(more, 11)
 
         # v3-21: the optional extra trigger phrases, comma-separated.
-        ctk.CTkLabel(card, text=ALIASES_FIELD_LABEL, anchor="w",
+        ctk.CTkLabel(more, text=ALIASES_FIELD_LABEL, anchor="w",
                      font=ui_theme.font(12),
                      text_color=ui_theme.MUTED).grid(
-            row=23, column=0, sticky="w", padx=14, pady=(10, 0))
+            row=12, column=0, sticky="w", padx=14, pady=(10, 0))
         self.aliases_entry = ctk.CTkEntry(
-            card, textvariable=self.aliases_var, height=34,
+            more, textvariable=self.aliases_var, height=34,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.aliases_entry.grid(row=24, column=0, sticky="ew", padx=14,
+        self.aliases_entry.grid(row=13, column=0, sticky="ew", padx=14,
                                 pady=(4, 0))
-        self.aliases_problem_label = self._form_message_label(card, 25)
+        self.aliases_problem_label = self._form_message_label(more, 14)
 
         # v3-20's per-command automatic re-fire; the delay row is shown/hidden
         # with grid_remove()/grid() (L64), never by rebuilding this card.
         self.refire_checkbox = ctk.CTkCheckBox(
-            card, text=REFIRE_FIELD_LABEL, variable=self.refire_on_silence_var,
+            more, text=REFIRE_FIELD_LABEL, variable=self.refire_on_silence_var,
             onvalue=True, offvalue=False, font=ui_theme.font(12),
             text_color=ui_theme.TEXT, fg_color=ui_theme.ACCENT,
             hover_color=ui_theme.ACCENT_2, border_color=ui_theme.BORDER,
             corner_radius=4, checkbox_width=18, checkbox_height=18)
-        self.refire_checkbox.grid(row=26, column=0, sticky="w", padx=14,
+        self.refire_checkbox.grid(row=15, column=0, sticky="w", padx=14,
                                   pady=(10, 0))
-        self.silence_delay_row = ctk.CTkFrame(card, fg_color="transparent")
-        self.silence_delay_row.grid(row=27, column=0, sticky="ew", padx=14,
+        self.silence_delay_row = ctk.CTkFrame(more, fg_color="transparent")
+        self.silence_delay_row.grid(row=16, column=0, sticky="ew", padx=14,
                                     pady=(4, 0))
         ctk.CTkLabel(self.silence_delay_row, text=SILENCE_DELAY_LABEL,
                      anchor="w", font=ui_theme.font(12),
@@ -2681,11 +2763,11 @@ class StatusWindow:
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
         self.silence_delay_entry.grid(row=0, column=1, sticky="w", padx=(8, 0))
-        self.refire_problem_label = self._form_message_label(card, 28)
-        self.silence_delay_problem_label = self._form_message_label(card, 29)
+        self.refire_problem_label = self._form_message_label(more, 17)
+        self.silence_delay_problem_label = self._form_message_label(more, 18)
 
         buttons = ctk.CTkFrame(card, fg_color="transparent")
-        buttons.grid(row=30, column=0, sticky="e", padx=14, pady=(10, 12))
+        buttons.grid(row=14, column=0, sticky="e", padx=14, pady=(10, 12))
         self.form_cancel_button = ctk.CTkButton(
             buttons, text="Cancel", width=80, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -2702,7 +2784,7 @@ class StatusWindow:
         self.form_message_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             text_color=WARNING)
-        self.form_message_label.grid(row=31, column=0, sticky="ew", padx=14,
+        self.form_message_label.grid(row=15, column=0, sticky="ew", padx=14,
                                      pady=(0, 10))
         self.form_message_label.grid_remove()          # v3-33: empty = no row
         if self.hotkey_mode == "type":
@@ -2716,6 +2798,19 @@ class StatusWindow:
         self._paint_action_panel()
         self._paint_silence_delay()
         self._refresh_recorder_ui()
+        # v3-34 (F5/F23): Tab reaches the recorder, Space/Enter arms it like a
+        # click, and Enter in a text entry saves.
+        self.focus_rings.register(self.recorder_field)
+        self._bind_recorder_arm_keys(self.recorder_field)
+        for entry in (self.phrase_entry, self.hotkey_entry,
+                      self.action_text_entry, self.action_path_entry,
+                      self.action_args_entry, self.action_url_entry,
+                      self.cooldown_entry, self.apps_entry, self.aliases_entry,
+                      self.silence_delay_entry):
+            for sequence in ("<Return>", "<KP_Enter>"):
+                entry.bind(sequence, self._on_form_enter)
+        self.focus_rings.register_tree(card)
+        self._paint_more_options()
 
     def _paint_silence_delay(self):
         """Show the delay row only while re-fire is on; never rebuild (L64)."""
@@ -2732,6 +2827,70 @@ class StatusWindow:
                 self._notice(self.silence_delay_problem_label, "",
                              ui_theme.FAINT)
 
+    # ---- the "More options" disclosure (v3-34, F4) ------------------------
+    def _hidden_fields_changed(self):
+        """Is a hidden field away from its default? Then the section opens.
+
+        Defaults: confidence 0.9, cooldown 3, apps and aliases empty, re-fire
+        off, silence delay 2. Read from the FORM's variables (not from a label:
+        every hidden message line carries help text even when the value is
+        valid), so a typed or stored value opens the section at once.
+        """
+        self._assert_main_thread()
+        try:
+            confidence = float(self.confidence_var.get())
+        except (tkinter.TclError, ValueError):
+            confidence = MORE_DEFAULT_CONFIDENCE
+        return (abs(confidence - MORE_DEFAULT_CONFIDENCE) > 1e-9
+                or self.cooldown_var.get().strip() != MORE_DEFAULT_COOLDOWN
+                or self.silence_delay_var.get().strip()
+                != MORE_DEFAULT_SILENCE_DELAY
+                or bool(self.apps_var.get().strip())
+                or bool(self.aliases_var.get().strip())
+                or bool(self.refire_on_silence_var.get()))
+
+    def _more_summary_text(self):
+        """The closed section's one line: "· fires at 90%+ · 3 s cooldown · any app"."""
+        self._assert_main_thread()
+        try:
+            percent = round(float(self.confidence_var.get()) * 100)
+        except (tkinter.TclError, ValueError):
+            percent = round(MORE_DEFAULT_CONFIDENCE * 100)
+        cooldown = self.cooldown_var.get().strip() or MORE_DEFAULT_COOLDOWN
+        apps = self._parsed_apps()
+        return MORE_SUMMARY.format(
+            percent=percent, cooldown=cooldown,
+            apps=", ".join(apps) if apps else MORE_ANY_APP)
+
+    def _paint_more_options(self):
+        """Show the advanced fields or the summary line; never rebuild (L64)."""
+        self._assert_main_thread()
+        frame = self.more_frame
+        if frame is None or not frame.winfo_exists():
+            return
+        button = self.more_options_button
+        if button is not None and button.winfo_exists():
+            text = MORE_OPTIONS_OPEN if self.more_open else MORE_OPTIONS_CLOSED
+            if button.cget("text") != text:
+                button.configure(text=text)
+        if self.more_open:
+            frame.grid()
+        else:
+            frame.grid_remove()
+        summary = self.more_summary_label
+        if summary is not None and summary.winfo_exists():
+            # The summary stands in for the values only while they ARE hidden.
+            self._notice(summary,
+                         "" if self.more_open else self._more_summary_text())
+
+    def _toggle_more_options(self):
+        """The disclosure's click: flip the section; no typed value is lost."""
+        self._assert_main_thread()
+        if not self.form_open:
+            return
+        self.more_open = not self.more_open
+        self._paint_more_options()
+
     def _refire_changed(self, *args):
         """The re-fire checkbox changed: show/hide the delay and re-validate."""
         self._assert_main_thread()
@@ -3054,8 +3213,9 @@ class StatusWindow:
         self._set_field_message(
             self.confidence_problem_label, confidence_problem, "min_confidence",
             help_text=CONFIDENCE_HELP)
+        apps_problem = " ".join(by_field["apps"])
         self._set_field_message(
-            self.apps_problem_label, " ".join(by_field["apps"]), "apps",
+            self.apps_problem_label, apps_problem, "apps",
             help_text=APPS_HELP)
         # v3-21: aliases (validation then vocabulary) and the silence re-fire
         # settings. A stored problem shows at once when editing (gate 1 note 3).
@@ -3105,6 +3265,15 @@ class StatusWindow:
         self.form_message_label.configure(text=self.apply_message)
         self._update_visible(self.form_message_label,
                              bool(self.apply_message))
+        # v3-34 (F4): a problem inside the hidden section opens it at once, and
+        # the closed summary follows every typed value. A section the user
+        # opened is never closed here.
+        hidden_problem = bool(confidence_problem or cooldown_problem
+                              or apps_problem or alias_full or refire_problem
+                              or delay_problem or note)
+        if hidden_problem:
+            self.more_open = True
+        self._paint_more_options()
 
     def _field_changed(self, field):
         """A field changed (trace): mark it touched and re-validate now."""
@@ -3158,6 +3327,9 @@ class StatusWindow:
         self.action_test_message = ""
         self.recording = False
         self._unbind_recorder()
+        # v3-34 (F4): a first command shows phrase + action only; a stored
+        # command whose advanced values differ from the defaults opens them.
+        self.more_open = self._hidden_fields_changed()
         self._paint_editor()
         self.check_model()
 
@@ -3166,6 +3338,7 @@ class StatusWindow:
         self.recording = False
         self._unbind_recorder()
         self.form_open = False
+        self.more_open = False
         self.editing_index = None
         self._stored_confidence = None
         self._stored_silence_delay = None
@@ -3366,7 +3539,8 @@ class StatusWindow:
                        self.pick_app_button, self.action_type_menu,
                        self.media_key_menu, self.action_text_entry,
                        self.action_path_entry, self.action_browse_button,
-                       self.action_args_entry, self.action_url_entry):
+                       self.action_args_entry, self.action_url_entry,
+                       self.aliases_entry, self.silence_delay_entry):
             if widget is not None and widget.winfo_exists():
                 widget.configure(state=state)
 
@@ -3380,6 +3554,10 @@ class StatusWindow:
         # keeps focus on the recorder until the real key arrives.
         self._recorder_release_binding = self.root.bind(
             "<KeyRelease>", self._on_recorder_release, add="+")
+        # v3-34 (F23): a root accelerator would shadow the recorder's own root
+        # <KeyPress> capture for that key, so Ctrl+N/Esc/Ctrl+1-3 leave while a
+        # recorder is armed (it must be able to record Ctrl+N as a hotkey).
+        self._unbind_window_keys()
 
     def _unbind_recorder(self):
         """Remove the window's key bindings; safe on every exit path."""
@@ -3394,6 +3572,8 @@ class StatusWindow:
             except tkinter.TclError:
                 pass
             setattr(self, attr, None)
+        if not self.recording and not self.pause_recording:
+            self._bind_window_keys()
 
     def _stop_recording(self):
         if (not self.recording and self._recorder_binding is None
@@ -3515,6 +3695,161 @@ class StatusWindow:
         self.hotkey_mode = "record"
         self._paint_editor()
 
+    # ---- the focus rings' carriers (v3-34, F5) --------------------------
+    def _focus_carrier(self, parent):
+        """A carrier frame that draws the focus ring of a control CTk cannot ring.
+
+        MEASURED (customtkinter 6.0.0): CTkOptionMenu and CTkSegmentedButton
+        reject `border_color` with a ValueError, so their 2 px ACCENT ring is
+        drawn on the frame that encloses them. The carrier is ALWAYS 2 px wide,
+        in the card's own SURFACE colour, so focusing never shifts the layout;
+        widgets.FocusRings turns it ACCENT on keyboard focus.
+        """
+        self._assert_main_thread()
+        return ctk.CTkFrame(parent, fg_color="transparent",
+                            border_width=widgets.FOCUS_RING_WIDTH,
+                            border_color=ui_theme.SURFACE)
+
+    def _bind_recorder_arm_keys(self, widget, pause=False):
+        """Space/Enter on a focused recorder arms it, exactly like a click (F5).
+
+        The binding is on the recorder frame's OWN tag (a CTkFrame is a
+        tkinter.Frame, ctk_frame.py:23), so it only arms the recorder that holds
+        the focus. While a recorder is ALREADY armed the handler returns None:
+        the key continues to the root <KeyPress> capture, so Space/Enter stay
+        recordable as hotkeys. It is the same `start_recording` code path as a
+        click, so the Alt/F10 focus guard is unchanged.
+        """
+        self._assert_main_thread()
+        start = self.start_pause_recording if pause else self.start_recording
+        for sequence in ("<space>", "<Return>", "<KP_Enter>"):
+            # MEASURED: CTkFrame.bind forwards to its `_canvas`
+            # (ctk_frame.py:185-190), so the key must be bound on the frame's OWN
+            # tag -- the widget that holds the focus -- via the tkinter base.
+            tkinter.Frame.bind(
+                widget, sequence,
+                lambda event, start=start: self._on_recorder_arm_key(event,
+                                                                    start))
+
+    def _on_recorder_arm_key(self, event=None, start=None):
+        """Space/Enter on an idle recorder: arm it, and swallow that key."""
+        self._assert_main_thread()
+        if self.recording or self.pause_recording:
+            return None                  # the armed recorder owns this key
+        try:
+            state = int(getattr(event, "state", 0) or 0)
+        except (TypeError, ValueError):
+            state = 0
+        if state & (widgets.MOD_CTRL | widgets.MOD_ALT):
+            return None                  # a Ctrl/Alt chord belongs to the window
+        start()
+        return "break"                   # the arming key is never the hotkey
+
+    # ---- the window's keyboard accelerators (v3-34, F23) ----------------
+    def _window_key_allowed(self):
+        """The accelerators act on a visible window with no recorder armed."""
+        return (self._visible and not self._closed and not self.recording
+                and not self.pause_recording)
+
+    def _bind_window_keys(self):
+        """Esc / Ctrl+N / Ctrl+1-3 on the root, live only while visible (F23).
+
+        MEASURED on a mapped root: Tk resolves keyboard bindings per bindtag and
+        runs only the most specific sequence, so a root <Control-Key-n> binding
+        makes the recorder's root <KeyPress> capture never fire for that key.
+        A recorder therefore unbinds these accelerators while it is armed
+        (`_bind_recorder`) and they come back when it is disarmed.
+        """
+        self._assert_main_thread()
+        if self._closed or self._accelerator_bindings:
+            return
+        pairs = (("<Escape>", self._on_window_escape),
+                 ("<Control-n>", self._on_window_new_command),
+                 ("<Control-N>", self._on_window_new_command))
+        for sequence, handler in pairs:
+            self._add_window_key(sequence, handler)
+        for index, name in enumerate((ACTIVITY_TAB, COMMANDS_TAB,
+                                      SETTINGS_TAB), start=1):
+            self._add_window_key(
+                f"<Control-Key-{index}>",
+                lambda event, name=name: self._on_window_tab(name, event))
+
+    def _add_window_key(self, sequence, handler):
+        """Bind one accelerator on the root; remember it for the unbind."""
+        self._assert_main_thread()
+        try:
+            binding = self.root.bind(sequence, handler, add="+")
+        except tkinter.TclError:
+            return
+        self._accelerator_bindings.append((sequence, binding))
+
+    def _unbind_window_keys(self):
+        """Remove this window's accelerators (a recorder or a destroyed body)."""
+        self._assert_main_thread()
+        bindings = self._accelerator_bindings
+        self._accelerator_bindings = []
+        for sequence, binding in bindings:
+            if not binding:
+                continue
+            try:
+                self.root.unbind(sequence, binding)
+            except tkinter.TclError:
+                pass
+
+    def _on_body_destroy(self, event=None):
+        """The body went away (close() or a discarded test window): unbind.
+
+        tests/app_helpers.discard_window destroys the root's children WITHOUT
+        close(), so a left-over <Control-Key-n>/<Escape> on a SHARED root would
+        shadow the next window's recorder <KeyPress> capture.
+        """
+        if event is not None and event.widget is not self.body:
+            return None
+        self._unbind_window_keys()
+        self.focus_rings.unbind()
+        return None
+
+    def _on_window_escape(self, event=None):
+        """Esc cancels the open editor (an armed recorder eats it itself)."""
+        self._assert_main_thread()
+        if not self._window_key_allowed() or not self.form_open:
+            return None
+        self.form_cancel_clicked()
+        return "break"
+
+    def _on_window_new_command(self, event=None):
+        """Ctrl+N: the Commands tab and a new editor (Add's own guards)."""
+        self._assert_main_thread()
+        if not self._window_key_allowed():
+            return None
+        self.show_commands_tab()
+        # add_command_clicked's `form_open` guard stands: an editor that is
+        # already open is SHOWN, never silently discarded with unsaved edits.
+        self.add_command_clicked()
+        return "break"
+
+    def _on_window_tab(self, name, event=None):
+        """Ctrl+1/2/3: Activity / Commands / Settings, as the rail's click does."""
+        self._assert_main_thread()
+        if not self._window_key_allowed():
+            return None
+        self.tabs.set(self._tab_label(name))
+        self._on_tab_changed(name)
+        return "break"
+
+    def _on_form_enter(self, event=None):
+        """Enter in an editor text entry saves, when Save is enabled (F23)."""
+        self._assert_main_thread()
+        if not self._window_key_allowed() or not self.form_open:
+            return None
+        button = self.form_save_button
+        if button is None or not button.winfo_exists():
+            return None
+        if button.cget("state") != "normal":
+            return "break"               # never a stray newline or a bell
+        self.form_save_clicked()
+        return "break"
+
     # ---- the pause hotkey recorder (v3-14, Settings -> General) -----------
     def _bind_pause_recorder_clicks(self, widget):
         """Make the pause recorder field and everything in it start recording."""
@@ -3555,6 +3890,8 @@ class StatusWindow:
         # v3-17: swallow the release too (see _bind_recorder).
         self._pause_recorder_release_binding = self.root.bind(
             "<KeyRelease>", self._on_pause_recorder_release, add="+")
+        # v3-34 (F23): see _bind_recorder -- an armed recorder owns every key.
+        self._unbind_window_keys()
 
     def _unbind_pause_recorder(self):
         """Remove the window's key bindings; safe on every exit path."""
@@ -3570,6 +3907,8 @@ class StatusWindow:
             except tkinter.TclError:
                 pass
             setattr(self, attr, None)
+        if not self.recording and not self.pause_recording:
+            self._bind_window_keys()
 
     def _cancel_pause_focus_job(self):
         """Cancel a pending FocusOut re-check (it runs on a disarmed recorder)."""
@@ -3806,6 +4145,8 @@ class StatusWindow:
             button.grid(row=row, column=0, sticky="ew", padx=6, pady=2)
             self.app_picker_buttons.append(button)
         self.app_picker_frame.grid()
+        # v3-34 (F5): the freshly built choices take focus too.
+        self.focus_rings.register_tree(self.app_picker_frame)
 
     def pick_app(self, name):
         """Append one running app to the field; duplicates skip (case-insensitive)."""
@@ -4527,6 +4868,8 @@ class StatusWindow:
         self.banners_frame.grid()
         for row, spec in enumerate(specs):
             self.banners.append(self._build_banner(spec, row))
+        # v3-34 (F5): a banner's Try again/Update button takes focus too.
+        self.focus_rings.register_tree(self.banners_frame)
 
     def _banner_specs(self, snapshot):
         """What the Activity tab must warn about, from the controller's state."""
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `06-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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