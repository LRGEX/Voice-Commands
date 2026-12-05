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

ITEM: v2-03 Commands tab — the designed Commands tab: command cards with keycaps, an inline editor (add at the top, edit in place), a hotkey RECORDER, a confidence slider and cooldown stepper with live per-field validation, and an inline delete confirm
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-commands`, `.cmd`, `.editor`, `.recorder`, `.stepper`, `.confirm` + `renderCommands`/`validate`/`renderEditor` and the keydown recorder JS (user: "everything approved", ledger I13) + Roadmap v2.3 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Commands frame still holds the v1-01a editor (window.py `_build_editor` ~612, `_open_form` ~1015): plain rows
"phrase → hotkey confidence 0.90 cooldown 3s" with Edit/Delete buttons, a plain form, typed hotkeys, immediate delete.
The approved design defines the new tab.

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`; keycaps from the v2-02 helper):
1. Header row: "Commands" + count (faint) left, "Add command" button (accent, plus icon) right — disabled while a
   form is open.
2. Cards (one per command): the phrase in quotes (semibold 14, ellipsized), a meta line: keycaps · "90% min" ·
   "3 s cooldown"; icon buttons Edit (pencil) and Delete (trash, hover `bad`). A command with an unknown word gets a
   `warn` outline and "Skipped: the model does not know “…”". Delete on the LAST command is disabled with the reason
   "Keep at least one command" (tooltip or a short label). Delete → inline "Delete? [Delete] [Keep]" in that card;
   only [Delete] removes it (then the existing Save/apply path).
3. Editor (Add = a card at the top; Edit = the form takes that card's place): title "New command" / "Edit command";
   - Phrase entry with live validation (the existing `settings.validate_command` + `listener.unknown_words` rules,
     unchanged): an error line in `bad` under the field once touched; "All words known to the speech model" in `ok`
     when valid; else the help text "Two or more English words. Longer, unusual phrases trigger by mistake less often."
   - Hotkey RECORDER: a field "Click, then press the keys"; on click it shows "Press the keys… (Esc to cancel)" with a
     red dot and captures the NEXT key press IN THE WINDOW (Tk `<KeyPress>` bindings on the window, active only while
     recording): modifiers ctrl/alt/shift from the event state + one non-modifier key → a `keyboard`-library hotkey
     string ("ctrl+shift+k", "f1", "m", "alt+c"); Esc cancels; the result is validated with the REAL
     `keyboard.parse_hotkey` (L6). Shown as keycaps with a "Clear" link. A small "Type it instead" link switches to a
     text entry (for keys Tk cannot capture, e.g. Win combos). The investigator MEASURES the Tk keysym → keyboard-name
     mapping on this PC for letters, digits, F1–F12, space, enter, tab, arrows, and the modifier state bits for
     Ctrl/Alt/Shift on Windows, and cites the Tk docs. The recorder uses NO global keyboard hook.
   - "Minimum confidence" slider 50–100 % (step 1) with the value shown ("90%") and the help "Higher = fewer false
     triggers, may miss you" (L23: `CTkSlider.set()` does not run its command).
   - "Cooldown" stepper: − / value / + (0.5 s steps, 0–60), typed values validated, help "seconds".
   - Cancel / "Add command" or "Save" (disabled while any field is invalid). Save keeps the existing atomic save +
     listener restart path (one apply path, L18/L32).
4. Footer help under the list: "Say the phrase exactly. Anything else, in any language, is ignored."

SCOPE: `window.py` (Commands frame), the v2-02 widgets helper if shared pieces are needed, tests. `settings.py` /
`listener.py` / `controller.py` only if a seam is missing, with no behaviour change (state each line).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings files under tmp_path; real Vosk model;
real Listener on WAV fixtures with an injected sender; test-only lock/quit names; all lessons):
- cards: 2 commands → 2 cards with quoted phrase, keycaps texts and "90% min"/"3 s cooldown"; unknown word → warn
  outline + message; last command → Delete disabled with the reason;
- delete: Delete → confirm shown, Keep restores, Delete removes the command from settings.json and the listener
  restarts with one command (ONE live listener thread, L18);
- recorder: real Tk key events delivered to the recording field (event_generate; the investigator measures how to
  deliver them to a withdrawn root) → "alt+c", "ctrl+shift+k", "f5", "m"; Esc cancels and keeps the old value;
  a key Tk cannot name → no change + a hint; every recorded string passes `keyboard.parse_hotkey`; no global hook is
  installed (assert `keyboard` has no hooks after recording);
- "Type it instead" → entry; a bad typed hotkey shows the error and disables Save;
- slider/stepper: values, bounds 0–60, typed "abc" → error; Save disabled until valid;
- add: the form opens at the top, Add disabled while open; Save adds the command (file + listener) and a WAV of the
  new phrase fires its hotkey through the injected sender; edit in place keeps the card order;
- REGRESSION: the recorder test ("alt+c" captured from real Tk key events; pre-fix has no recorder).

OUT OF SCOPE: Activity tab, Settings tab (v2-04), sound on trigger, global hotkey hooks, actions other than hotkeys,
recognition changes, the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; only the main thread touches Tk (L22); never open the real mic, send real keys (the recorder
reads Tk events only — it must never call `keyboard.press`/`send` in tests), show a window (L27), or touch the user's
real app, settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf`
and report any failing test BY NAME.

## Builder diff (53a75e3df507aac08f0afbd9c720116e96362916..1d318593e8cc8625792c09f5870a76482db870c6)

```
diff --git a/tests/editor_helpers.py b/tests/editor_helpers.py
index 993dd59..ede5a7b 100644
--- a/tests/editor_helpers.py
+++ b/tests/editor_helpers.py
@@ -26,12 +26,35 @@ EDITOR_API = (
     "confirm_delete_clicked", "cancel_delete_clicked",
     "form_save_clicked", "form_cancel_clicked",
     "phrase_var", "hotkey_var", "confidence_var", "cooldown_var",
+    "add_button", "delete_reason_label", "editor_notice_label",
+    "editor_list", "form_frame",
+)
+
+# These only exist while the editor card is open (the form is built with it).
+FORM_API = (
     "phrase_problem_label", "hotkey_problem_label",
     "confidence_problem_label", "cooldown_problem_label",
-    "form_save_button", "add_button", "delete_reason_label",
-    "editor_notice_label", "editor_list", "confirm_label",
+    "form_save_button", "form_cancel_button", "form_title",
 )
 
+# The v2-03 recorder state: present once the window is built.
+EDITOR_V2_API = ("start_recording", "recording", "hotkey_mode",
+                 "step_cooldown", "type_instead_clicked",
+                 "record_instead_clicked", "clear_hotkey_clicked")
+
+# The v2-03 editor card widgets: they exist only while the card is open.
+FORM_V2_API = (
+    "recorder_field", "recorder_body", "recorder_placeholder",
+    "recorder_hint_label", "recorder_clear_button", "type_instead_button",
+    "hotkey_entry", "confidence_slider", "confidence_value_label",
+    "confidence_pct_var", "confidence_notice_label", "cooldown_minus_button",
+    "cooldown_plus_button",
+)
+
+# The v2-03 card entries: every row dict carries these keys.
+CARD_KEYS = ("card", "phrase", "keys", "confidence", "cooldown", "warn",
+             "confirm")
+
 
 def require_editor(window):
     """The window with a working Commands editor, or a plain assertion."""
@@ -41,6 +64,35 @@ def require_editor(window):
     return window
 
 
+def require_form(window):
+    """The open editor card with every field line, or a plain assertion."""
+    require_recorder(window)
+    for name in FORM_API + FORM_V2_API:
+        if not hasattr(window, name):
+            pytest.fail("the command form is not built yet", pytrace=False)
+    return window
+
+
+def require_cards(window):
+    """The v2-03 command cards (quoted phrase, keycaps, meta), or an assertion."""
+    require_editor(window)
+    if not window.editor_rows:
+        pytest.fail("the command cards are not built yet", pytrace=False)
+    for key in CARD_KEYS:
+        if key not in window.editor_rows[0]:
+            pytest.fail("the command cards are not built yet", pytrace=False)
+    return window
+
+
+def require_recorder(window):
+    """The window with the v2-03 editor card, or a plain assertion (L18)."""
+    require_editor(window)
+    for name in EDITOR_V2_API:
+        if not hasattr(window, name):
+            pytest.fail("the commands recorder is not built yet", pytrace=False)
+    return window
+
+
 def open_commands(window):
     """Select the Commands tab, as the user's click does."""
     require_editor(window)
@@ -105,8 +157,16 @@ def wait_for_model(controller, timeout=20.0):
 
 
 def row_texts(window):
-    """The phrase/hotkey/confidence/cooldown line of every row."""
-    return [row["label"].cget("text") for row in window.editor_rows]
+    """One string per card: the quoted phrase, its keycaps and its meta line."""
+    widgets = app_helpers.tray_module("widgets")
+    texts = []
+    for row in window.editor_rows:
+        texts.append(" ".join([
+            row["phrase"].cget("text"),
+            " + ".join(widgets.keycap_texts(row["keys"])),
+            row["confidence"].cget("text"),
+            row["cooldown"].cget("text")]))
+    return texts
 
 
 def states(window):
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
new file mode 100644
index 0000000..464965f
--- /dev/null
+++ b/tests/test_commands_cards.py
@@ -0,0 +1,348 @@
+"""The Commands tab's cards, inline delete, editor card, slider and stepper.
+
+Real CustomTkinter on the pytest main thread (one withdrawn root per module),
+real settings files under tmp_path, the session's real Vosk model and a real
+Listener on the Windows-TTS WAV fixtures with an injected sender. No window is
+ever shown (L27) and no real key or microphone is touched.
+
+The v2-03 card entries are reached through `editor_helpers.require_cards`,
+which fails the pre-fix tree as a plain assertion, never a load error (L18).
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
+ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
+                               "hotkey": "ctrl+f1",
+                               "min_confidence": 0.9, "cooldown_sec": 3}]
+HISTORY_WAIT = 20.0
+GAP_BLOCKS = 10
+
+
+def write_settings(path, commands, **extra):
+    data = {"commands": commands}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def stream_forever(*names):
+    """The named WAV fixtures, then silence: one fresh iterator per listener run."""
+    def pieces():
+        for name in names:
+            yield from app_helpers.wav_chunks(name)
+            for _ in range(GAP_BLOCKS):
+                yield bytes(app_helpers.BLOCK)
+        yield from app_helpers.never_ending_audio()
+
+    return pieces()
+
+
+def wait_for_history(controller, count, timeout=HISTORY_WAIT):
+    return app_helpers.wait_until(
+        lambda: len(controller.snapshot()["history"]) >= count, timeout=timeout)
+
+
+def wait_for_status(controller, status, timeout=HISTORY_WAIT):
+    return app_helpers.wait_until(
+        lambda: controller.status_text.startswith(status), timeout=timeout)
+
+
+@pytest.fixture(scope="session")
+def cards_root():
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(cards_root):
+    made = []
+
+    def build(made_controller, **kwargs):
+        window = app_helpers.make_window(made_controller, root=cards_root,
+                                         **kwargs)
+        made.append(window)
+        return window
+
+    yield build
+    for window in made:
+        app_helpers.discard_window(window, cards_root)
+
+
+def widgets_module():
+    return app_helpers.tray_module("widgets")
+
+
+# ---- the cards -----------------------------------------------------------
+
+def test_the_cards_show_the_phrase_keycaps_and_meta(tmp_path, model, windows):
+    """Two commands: a quoted phrase, keycaps, "90% min" and "3 s cooldown"."""
+    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert len(window.editor_rows) == 2
+
+        first, second = window.editor_rows
+        assert first["phrase"].cget("text") == "\u201cdiscord clip that\u201d"
+        assert widgets_module().keycap_texts(first["keys"]) == ["Alt", "C"]
+        assert first["confidence"].cget("text") == "90% min"
+        assert first["cooldown"].cget("text") == "3 s cooldown"
+        assert widgets_module().keycap_texts(second["keys"]) == ["Ctrl", "F1"]
+        assert first["warn"] is None
+        assert first["card"].cget("border_width") == 0
+        assert first["edit"].cget("state") == "normal"
+        assert first["delete"].cget("state") == "normal"
+        assert window.delete_reason_label.cget("text") == ""
+    finally:
+        controller.exit()
+
+
+def test_an_unknown_word_gets_the_warn_outline_and_the_skip_line(tmp_path, model,
+                                                                 windows):
+    """A phrase the model cannot hear: warn outline + "Skipped: ..." line."""
+    window_module = app_helpers.tray_module("window")
+    tokens = app_helpers.tray_module("ui_theme")
+    path = write_settings(tmp_path / "warn.json",
+                          [{"phrase": "zzqx clip that", "hotkey": "alt+c",
+                            "min_confidence": 0.9, "cooldown_sec": 3}])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        card = window.editor_rows[0]
+        assert card["card"].cget("border_width") == 1
+        assert card["card"].cget("border_color") == tokens.CMD_WARN_OUTLINE
+        assert card["warn"].cget("text") == \
+            "Skipped: the model does not know \u201czzqx\u201d"
+        assert card["warn"].cget("text_color") == tokens.WARN
+        # the SAME phrase in the activity banner rule, one wording
+        assert window_module.SKIPPED_PREFIX in card["warn"].cget("text")
+    finally:
+        controller.exit()
+
+
+def test_the_last_command_cannot_be_deleted_and_the_reason_is_shown(tmp_path,
+                                                                    model,
+                                                                    windows):
+    """One command left: Delete is disabled and the tab says why."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
+        assert window.delete_reason_label.cget("text") == \
+            window_module.DELETE_LAST_REASON
+
+        window.delete_command_clicked(0)          # a disabled control does nothing
+        assert window.pending_delete is None
+        assert written(path)["commands"] == ONE_COMMAND
+    finally:
+        controller.exit()
+
+
+def test_delete_asks_inline_keep_restores_and_delete_removes(tmp_path, model,
+                                                            windows):
+    """Delete -> "Delete?" in that card; Keep changes nothing; Delete applies."""
+    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
+    sender = app_helpers.Sender()
+    controller = app_helpers.make_controller(
+        path, model, sender=sender,
+        chunks=lambda: stream_forever("other.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening (2 commands)")
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        window.delete_command_clicked(1)
+        assert window.pending_delete == 1
+        assert window.editor_rows[1]["confirm"].cget("text") == "Delete?"
+        assert window.editor_rows[1]["confirm_delete"] is not None
+        assert window.editor_rows[1]["confirm_keep"] is not None
+        assert window.editor_rows[0]["confirm"] is None
+
+        window.cancel_delete_clicked()            # Keep
+        assert window.pending_delete is None
+        assert window.editor_rows[1]["confirm"] is None
+        assert window.editor_rows[1]["edit"].cget("state") == "normal"
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [
+            PHRASE, "the weather is nice today"]
+
+        window.delete_command_clicked(1)
+        window.confirm_delete_clicked()
+        assert window.apply_running is True
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
+        assert len(window.editor_rows) == 1
+        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
+        # ONE listener thread all along (L18): the apply restarted, not doubled
+        assert len(app_helpers.listener_threads()) == 1
+        assert controller.command_count == 1
+    finally:
+        controller.exit()
+
+
+def test_add_opens_the_editor_card_at_the_top_and_add_is_disabled(tmp_path, model,
+                                                                  windows):
+    """Add -> the card is the list's first child; Save adds it and it fires."""
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    sender = app_helpers.Sender()
+    controller = app_helpers.make_controller(
+        path, model, sender=sender,
+        chunks=lambda: stream_forever("phrase_b.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening (1 command)")
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        window.add_command_clicked()
+        assert window.form_frame is not None
+        assert window.editor_list.winfo_children()[0] is window.form_frame
+        assert window.add_button.cget("state") == "disabled"
+        assert window.form_title.cget("text") == "New command"
+
+        editor_helpers.fill_form(window, ADDED_PHRASE, "ctrl+f2", 0.9, "3")
+        assert editor_helpers.save_form(window, controller) == ""
+
+        assert [entry["phrase"] for entry in written(path)["commands"]] == [
+            PHRASE, ADDED_PHRASE]
+        assert window.form_open is False
+        assert window.add_button.cget("state") == "normal"
+        # the restarted listener knows the new phrase: its WAV fires its hotkey
+        assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
+                                      timeout=HISTORY_WAIT), sender.calls
+    finally:
+        controller.exit()
+
+
+def test_edit_takes_the_cards_place_and_keeps_the_order(tmp_path, model, windows):
+    """Edit -> the editor card replaces that command's card, in place."""
+    path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        window.edit_command_clicked(1)
+        children = window.editor_list.winfo_children()
+        # the unedited command keeps its place and its card
+        assert children[0] is window.editor_rows[0]["card"]
+        assert children[1] is window.form_frame
+        assert window.form_title.cget("text") == "Edit command"
+        assert window.phrase_var.get() == "the weather is nice today"
+        assert window.hotkey_var.get() == "ctrl+f1"
+
+        window.form_cancel_clicked()
+        assert [row["command"].phrase for row in window.editor_rows] == [
+            PHRASE, "the weather is nice today"]
+    finally:
+        controller.exit()
+
+
+# ---- the slider and the stepper -----------------------------------------
+
+def test_the_slider_and_stepper_hold_the_designs_bounds(tmp_path, model, windows):
+    """Slider 50-100 % in 1 % steps; cooldown 0-60 s in 0.5 s steps."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        editor_helpers.require_form(window)
+
+        assert window.confidence_slider.cget("from_") == 50
+        assert window.confidence_slider.cget("to") == 100
+        assert window.confidence_slider.cget("number_of_steps") == 50
+        assert window.confidence_value_label.cget("text") == "90%"
+        window.confidence_pct_var.set(76)          # what a drag writes
+        assert window.confidence_var.get() == pytest.approx(0.76)
+        assert window.confidence_value_label.cget("text") == "76%"
+        window.confidence_var.set(0.42)            # below the design's floor
+        assert window.confidence_var.get() == pytest.approx(0.5)
+        assert window.confidence_value_label.cget("text") == "50%"
+
+        assert window.cooldown_var.get() == "3"
+        window.step_cooldown(window_module.COOLDOWN_STEP)
+        assert window.cooldown_var.get() == "3.5"
+        window.step_cooldown(-window_module.COOLDOWN_STEP)
+        assert window.cooldown_var.get() == "3"
+        for _ in range(200):                       # clamps at 60
+            window.step_cooldown(window_module.COOLDOWN_STEP)
+        assert float(window.cooldown_var.get()) == 60
+        for _ in range(200):                       # clamps at 0
+            window.step_cooldown(-window_module.COOLDOWN_STEP)
+        assert float(window.cooldown_var.get()) == 0
+
+        window.cooldown_var.set("abc")             # a typed non-number
+        assert "must be a number" in window.cooldown_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.cooldown_var.set("61")              # the window's own cap
+        assert window_module.COOLDOWN_EXTRA in \
+            window.cooldown_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+        window.cooldown_var.set("3")
+        window.phrase_var.set("clip the kitchen")
+        window.hotkey_var.set("alt+m")
+        assert window.form_save_button.cget("state") == "normal"
+    finally:
+        controller.exit()
+
+
+def test_a_stored_confidence_below_half_is_raised_with_a_warning(tmp_path, model,
+                                                                windows):
+    """A stored 42 % cannot sit on a 50-100 slider: say so, never silently."""
+    path = write_settings(tmp_path / "low.json",
+                          [{"phrase": PHRASE, "hotkey": "alt+c",
+                            "min_confidence": 0.42, "cooldown_sec": 3}])
+    sender = app_helpers.Sender()
+    controller = app_helpers.make_controller(path, model, sender=sender,
+                                             chunks=lambda: stream_forever(
+                                                 "phrase.wav"))
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert wait_for_status(controller, "listening")
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        window.edit_command_clicked(0)
+        editor_helpers.require_form(window)
+        assert window.confidence_var.get() == pytest.approx(0.5)
+        assert window.confidence_notice_label.cget("text") == \
+            "Stored 42% raised to 50% on save"
+        assert window.confidence_notice_label.grid_info() != {}
+
+        sender.calls.clear()                      # only the restarted run counts
+        assert editor_helpers.save_form(window, controller) == ""
+        assert written(path)["commands"][0]["min_confidence"] == \
+            pytest.approx(0.5)
+        assert app_helpers.wait_until(lambda: sender.calls == ["alt+c"],
+                                      timeout=HISTORY_WAIT), sender.calls
+    finally:
+        controller.exit()
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 939b63d..995ba59 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -116,7 +116,7 @@ def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windo
 
         editor_helpers.open_commands(window)          # the tab: loads file + model
         assert len(window.editor_rows) == 1
-        assert "alt+c" in editor_helpers.row_texts(window)[0]
+        assert "Alt + C" in editor_helpers.row_texts(window)[0]
 
         editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
         assert window.form_save_button.cget("state") == "normal"
@@ -137,7 +137,8 @@ def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windo
         window.drain()
         rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
-        assert EDITOR_PHRASE in rows[1] and "ctrl+f1" in rows[1]
+        assert "\u201cthe weather is nice" in rows[1]
+        assert "Ctrl + F1" in rows[1]
         assert window.form_open is False
     finally:
         controller.exit()
@@ -194,9 +195,10 @@ def test_delete_removes_a_command_and_the_last_row_cannot_be_deleted(tmp_path, m
 
         editor_helpers.require_editor(window)
         window.delete_command_clicked(1)
-        # the confirm lives in the tab: a label names the command, no OS dialog
+        # the confirm lives in the card: "Delete?" beside Delete/Keep, no dialog
         assert window.pending_delete == 1
-        assert window.confirm_label.cget("text") == f"Delete {EDITOR_PHRASE!r}?"
+        assert window.editor_rows[1]["confirm"].cget("text") == "Delete?"
+        assert window.editor_rows[0]["confirm"] is None
         window.confirm_delete_clicked()
         assert window.apply_running is True
         editor_helpers.wait_for_apply(window, controller)
@@ -264,7 +266,8 @@ def test_each_bad_field_is_shown_under_it_and_disables_save(tmp_path, model, win
         assert "zzqx" in window.phrase_problem_label.cget("text")
         assert window.form_save_button.cget("state") == "disabled"
         window.phrase_var.set("clip the kitchen")
-        assert window.phrase_problem_label.cget("text") == ""
+        assert window.phrase_problem_label.cget("text") == \
+            "All words known to the speech model"
         assert window.form_save_button.cget("state") == "normal"
 
         # a valid form is not saved by looking at it
@@ -421,7 +424,7 @@ def test_a_save_while_paused_keeps_paused_and_the_status_tab_follows(tmp_path, m
         window.drain()
         rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
-        assert EDITOR_PHRASE in rows[1]
+        assert "\u201cthe weather is nice" in rows[1]
         # L19 after an apply made outside the dispatcher: tray and window agree
         assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
         assert window.status_text == controller.status_text
@@ -557,7 +560,8 @@ def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model
         # the editor validates against the model the listener runs with
         editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
         assert window.form_save_button.cget("state") == "normal"
-        assert window.phrase_problem_label.cget("text") == ""
+        assert window.phrase_problem_label.cget("text") == \
+            "All words known to the speech model"
     finally:
         controller.exit()
 
@@ -650,7 +654,8 @@ def test_a_failed_model_load_is_retried_without_a_restart(tmp_path, model, windo
         assert controller.model_error is None
         assert flaky.calls == 2
         window.check_model()                     # the painter the timer would run
-        assert window.phrase_problem_label.cget("text") == ""
+        assert window.phrase_problem_label.cget("text") == \
+            "All words known to the speech model"
         assert window.form_save_button.cget("state") == "normal"
     finally:
         controller.exit()
diff --git a/tests/test_commands_recorder.py b/tests/test_commands_recorder.py
new file mode 100644
index 0000000..14f45ac
--- /dev/null
+++ b/tests/test_commands_recorder.py
@@ -0,0 +1,252 @@
+"""The Commands tab's hotkey recorder (v2-03, design .recorder).
+
+The recorder reads Tk key events only; it never installs a `keyboard` hook, so
+nothing here can press a key on the desktop (the suite's `no_real_io` guard
+forbids `keyboard.press_and_release` anyway).
+
+Gate 1 grants THIS module the one exception to the withdrawn root: Tk delivers a
+KeyPress only to the FOCUS window, and a withdrawn toplevel can never take the
+focus (measured: `focus -force` on it leaves `focus` = ''). The module therefore
+maps its own CTk root as a 1x1 `overrideredirect` window far off-screen
+(+32000+32000, so no taskbar or Alt-Tab entry), calls `focus_force()` and
+asserts that the focus was really taken. Every other test module keeps the
+withdrawn root.
+
+The modules this item's edit touches are reached through `app_helpers` /
+`editor_helpers`, and the v2 recorder attributes through
+`editor_helpers.require_recorder`: on the pre-fix tree that is the plain
+assertion "the commands recorder is not built yet", never a load error (L18).
+"""
+
+import keyboard
+import pytest
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+# Measured Tk modifier state bits on this PC (widgets.MOD_*):
+CTRL = 0x4
+SHIFT = 0x1
+ALT = 0x20000
+
+
+def write_settings(path):
+    import json
+
+    path.write_text(json.dumps({"commands": ONE_COMMAND}), encoding="utf-8")
+    return path
+
+
+@pytest.fixture(scope="module")
+def recorder_root():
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
+                except Exception:              # noqa: BLE001 - the job already ran
+                    pass
+            root.withdraw()
+        finally:
+            root.destroy()
+
+
+@pytest.fixture
+def recorder(recorder_root, tmp_path, model):
+    """A real window on the mapped root, on the Commands tab, Add form open."""
+    controller = app_helpers.make_controller(write_settings(
+        tmp_path / "settings.json"), model)
+    window = app_helpers.make_window(controller, root=recorder_root)
+    try:
+        # StatusWindow withdraws its root; this module re-maps it ON PURPOSE.
+        recorder_root.overrideredirect(True)
+        recorder_root.geometry("1x1+32000+32000")
+        recorder_root.deiconify()
+        recorder_root.update()
+        recorder_root.focus_force()
+        recorder_root.update()
+        if recorder_root.focus_get() is None:
+            pytest.fail("the off-screen root could not take the focus, so real "
+                        "Tk key events cannot be delivered (gate 1)")
+        editor_helpers.open_commands(window)
+        window.add_command_clicked()
+        assert window.form_open, "the Add command click opened no editor card"
+        yield window, recorder_root
+    finally:
+        app_helpers.discard_window(window, recorder_root)
+        controller.exit()
+
+
+def arm(window):
+    """Arm the recorder through the command its field's <Button-1> runs.
+
+    The field's binding is asserted first: a real click cannot reach a clipped
+    child of the 1x1 root (measured: an unmapped widget drops events), so the
+    bound command is run directly -- exactly like the suite runs
+    `form_save_clicked` for the Save button.
+    """
+    binding = window.recorder_field._canvas.bind("<Button-1>")
+    assert binding and "recorder_clicked" in binding, binding
+    assert window.recorder_clicked() == "break"
+    assert window.recording is True
+    assert window.phrase_entry.cget("state") == "disabled"
+    return window
+
+
+def press(root, keysym, state=0):
+    root.event_generate("<KeyPress>", keysym=keysym, state=state)
+    root.update()
+
+
+def no_hook_installed():
+    """The real `keyboard` package has no hooks (its private names, cited).
+
+    keyboard/__init__.py:598 `_hotkeys = {}` is what add_hotkey fills and what
+    `unhook_all()` empties; keyboard/__init__.py:296 `_listener` starts its
+    listener thread only inside `start_if_necessary` (keyboard/_generic.py:16
+    sets `listening = False`, :37 sets it True). The recorder must touch neither.
+    """
+    assert keyboard._hotkeys == {}
+    assert not getattr(keyboard._listener, "listening", False)
+
+
+# ---- the regression: "alt+c" comes from a real Tk key event --------------
+
+def test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG(
+        recorder):
+    """REGRESSION: COMMANDS_RECORDER_REG - a real KeyPress becomes alt+c.
+
+    The form is on the Commands tab with the Add card open. The recorder is
+    armed, focus is away from every text field, and a real Tk KeyPress for c
+    with the Alt state bit is delivered to the window: the field must hold
+    alt+c, the phrase must be untouched, and no keyboard hook may exist.
+    """
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    # the design's idle state: no hotkey yet
+    assert window.recorder_placeholder.cget("text") == "Click, then press the keys"
+    window.phrase_var.set("clip the kitchen")
+
+    arm(window)
+    press(root, "c", ALT)
+
+    assert window.hotkey_var.get() == "alt+c"
+    assert window.recording is False
+    assert window.phrase_var.get() == "clip the kitchen"   # the key never landed
+    assert window.phrase_entry.cget("state") == "normal"
+    widgets = app_helpers.tray_module("widgets")
+    keys = window.recorder_body.winfo_children()[0]
+    assert widgets.keycap_texts(keys) == ["Alt", "C"]
+    keyboard.parse_hotkey("alt+c")            # the REAL parser accepts it
+    no_hook_installed()
+
+
+# ---- the measured key map ------------------------------------------------
+
+def test_the_recorder_maps_letters_function_keys_and_modifiers(recorder):
+    """ctrl+shift+k, f5 and m are built from real events and pass the parser."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    for keysym, state, expected in (("K", CTRL | SHIFT, "ctrl+shift+k"),
+                                    ("F5", 0, "f5"),
+                                    ("m", 0, "m"),
+                                    ("0", CTRL | ALT, "ctrl+alt+0")):
+        arm(window)
+        press(root, keysym, state)
+        assert window.hotkey_var.get() == expected
+        keyboard.parse_hotkey(expected)
+        no_hook_installed()
+
+
+def test_escape_cancels_and_keeps_the_old_hotkey(recorder):
+    """Esc disarms the recorder without touching the value."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    window.hotkey_var.set("alt+m")
+
+    arm(window)
+    press(root, "Escape")
+
+    assert window.recording is False
+    assert window.hotkey_var.get() == "alt+m"
+    # a KeyPress after Esc is not captured any more
+    press(root, "z", CTRL)
+    assert window.hotkey_var.get() == "alt+m"
+    assert window.phrase_var.get() == ""
+    no_hook_installed()
+
+
+def test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint(recorder):
+    """Pause has no printable char and no `keyboard` name: nothing changes."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    window.hotkey_var.set("alt+m")
+
+    arm(window)
+    press(root, "Pause")
+
+    assert window.hotkey_var.get() == "alt+m"
+    assert window.recorder_hint_label.cget("text") == \
+        "That key cannot be recorded. Try another one, or type it instead."
+    no_hook_installed()
+
+
+def test_cancel_and_a_tab_switch_both_disarm_the_recorder(recorder):
+    """No exit path may leave the window's KeyPress binding behind."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+
+    arm(window)
+    window.form_cancel_clicked()               # Cancel closes the card
+    press(root, "z", CTRL)
+    assert window.hotkey_var.get() == ""
+    assert window.recording is False
+    # and the root binding is really gone, not just ignored
+    assert window.root.bind("<KeyPress>") in ("", None)
+
+    window.add_command_clicked()
+    arm(window)
+    window.show_commands_tab()                 # a tab switch disarms too
+    assert window.recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
+    press(root, "z", CTRL)
+    assert window.hotkey_var.get() == ""
+    no_hook_installed()
+
+
+# ---- "Type it instead" ---------------------------------------------------
+
+def test_type_it_instead_switches_to_an_entry_that_validates(recorder):
+    """The link shows the text entry; a bad typed hotkey disables Save."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    window.phrase_var.set("clip the kitchen")
+
+    window.type_instead_button.invoke()
+    assert window.hotkey_mode == "type"
+    assert window.hotkey_entry.grid_info() != {}
+    assert window.recorder_field.grid_info() == {}
+
+    window.hotkey_var.set("alt+nope")          # the REAL parser rejects it
+    assert "not a keyboard shortcut" in window.hotkey_problem_label.cget("text")
+    assert window.form_save_button.cget("state") == "disabled"
+
+    window.hotkey_var.set("alt+m")
+    assert window.hotkey_problem_label.cget("text") == ""
+    assert window.form_save_button.cget("state") == "normal"
+
+    window.type_instead_button.invoke()        # back to the recorder field
+    assert window.hotkey_mode == "record"
+    assert window.recorder_field.grid_info() != {}
+    no_hook_installed()
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 361a97f..7147db5 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -261,8 +261,8 @@ def test_the_segmented_tabs_swap_the_panels_and_count_the_commands(tmp_path, mod
         assert window.current_tab == window_module.COMMANDS_TAB
         assert window.commands_tab.grid_info() != {}
         assert window.activity_tab.grid_info() == {}
-        assert [row["label"].cget("text") for row in window.editor_rows][0].startswith(
-            PHRASE)
+        assert window.editor_rows[0]["phrase"].cget("text").strip(
+            "\u201c\u201d").startswith(PHRASE)
         window.request("refresh")
         window.drain()
         assert window.tabs.cget("values")[1] == "Commands (1)"
diff --git a/tests/test_window.py b/tests/test_window.py
index a7e69c0..faf0d45 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -123,10 +123,11 @@ def test_window_lists_every_command_from_settings(tmp_path, model, windows):
 
         rows = editor_helpers.row_texts(window)
         assert len(rows) == 2, rows
-        assert PHRASE in rows[0] and "alt+c" in rows[0]
-        assert "the weather is nice today" in rows[1] and "ctrl+f1" in rows[1]
+        assert PHRASE in rows[0] and "Alt + C" in rows[0]
+        assert "\u201cthe weather is nice" in rows[1]
+        assert "Ctrl + F1" in rows[1]
         # confidence and cooldown are the settings' numbers, read-only.
-        assert "0.90" in rows[0] and "3s" in rows[0]
+        assert "90% min" in rows[0] and "3 s cooldown" in rows[0]
         assert all(row.strip() for row in rows)
     finally:
         controller.exit()
diff --git a/ui_theme.py b/ui_theme.py
index 5b5f804..3a5d434 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -66,6 +66,12 @@ CHIP_OK_BG = ("#e3f7ec", "#203732")        # ok 14% over surface
 CHIP_WARN_BG = ("#fdf4e4", "#3a3329")      # warn 14% over surface
 CHIP_BAD_BG = ("#fde8e8", "#3a282e")       # bad 14% over surface
 
+# The Commands tab's outlines (v2-03), `color-mix(in srgb, <token> 45%,
+# transparent)` over the card's surface, precomputed the same way: .cmd.warn
+# and .editor (design/ui-v2.html:155, 140).
+CMD_WARN_OUTLINE = ("#f9dca8", "#7c6131")     # warn 45% over surface
+EDITOR_BORDER = ("#aed3ff", "#325888")        # accent 45% over surface
+
 BANNER_BG = {"ok": BANNER_OK_BG, "warn": BANNER_WARN_BG, "bad": BANNER_BAD_BG}
 BANNER_BORDER = {"ok": BANNER_OK_BORDER, "warn": BANNER_WARN_BORDER,
                  "bad": BANNER_BAD_BORDER}
diff --git a/widgets.py b/widgets.py
index 33e0d97..ce75689 100644
--- a/widgets.py
+++ b/widgets.py
@@ -1,4 +1,5 @@
-"""The small design widgets the tabs share (v2-02): keycaps and a chip.
+"""The small design widgets the tabs share (v2-02 keycaps/chip, v2-03 the
+hotkey recorder's pure Tk-event -> `keyboard` name mapping).
 
 Every colour comes from ui_theme; nothing here reads app state, starts a thread
 or touches Tk's event loop, so the window calls these on the main thread only.
@@ -76,6 +77,78 @@ def keycap_texts(frame):
             if child.cget("text") != "+"]
 
 
+# ---- the hotkey recorder's key mapping (v2-03) ----------------------------
+# MEASURED on this PC (Python 3.12, Tk 8.6, Windows 11): a real Ctrl press sets
+# state bit 0x4, Shift 0x1 and Alt 0x20000 (tkWinX.c:1378 ALT_MASK;
+# tkInt.h:1020 `#define ALT_MASK (AnyModifier<<2)`, AnyModifier 1<<15).
+MOD_CTRL = 0x4
+MOD_SHIFT = 0x1
+MOD_ALT = 0x20000
+
+# Key presses Tk reports as a named keysym with no printable character. The
+# values are the `keyboard` package's own key names (installed 0.13.5,
+# keyboard/__init__.py `key_to_scan_codes` :298). F1-F12 are matched by shape.
+NAMED_KEYSYMS = {"space": "space", "Return": "enter", "KP_Enter": "enter",
+                 "Tab": "tab", "Left": "left", "Right": "right",
+                 "Up": "up", "Down": "down", "Home": "home", "End": "end",
+                 "Prior": "page up", "Next": "page down",
+                 "Insert": "insert", "Delete": "delete",
+                 "BackSpace": "backspace"}
+
+# A press of one of these changes no value: the recorder keeps waiting.
+MODIFIER_KEYSYMS = frozenset({
+    "Control_L", "Control_R", "Alt_L", "Alt_R", "Shift_L", "Shift_R",
+    "Super_L", "Super_R", "Win_L", "Win_R", "Meta_L", "Meta_R",
+    "Caps_Lock", "Num_Lock", "ISO_Level3_Shift"})
+
+
+def is_modifier_key(keysym):
+    """Is this KeyPress only a modifier (so the recorder keeps waiting)?"""
+    return keysym in MODIFIER_KEYSYMS
+
+
+def key_name(keysym, char):
+    """The `keyboard` name for one Tk KeyPress, or None if it cannot be named.
+
+    Printable keys come from `ev.char` when Tk set it (measured: a punctuation
+    key reports keysym 'minus' with char '-'), and from a single-character
+    keysym otherwise (a generated KeyPress has an empty char, and Shift+K
+    reports keysym 'K'). Named keys use the table above.
+    """
+    if char and len(char) == 1 and char.isprintable():
+        return char.lower() if char.isascii() and char.isalpha() else char
+    if len(keysym) == 1 and keysym.isprintable():
+        return keysym.lower() if keysym.isalpha() else keysym
+    if keysym in NAMED_KEYSYMS:
+        return NAMED_KEYSYMS[keysym]
+    lower = keysym.lower()
+    if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
+        if 1 <= int(lower[1:]) <= 12:
+            return lower
+    return None
+
+
+def hotkey_from_event(keysym, char, state):
+    """A `keyboard` hotkey string for one Tk KeyPress, or None.
+
+    The design's modifier order (ctrl, alt, shift) then the one key. None means
+    "this press names no key": Esc and a modifier-only press are handled by the
+    caller, any other None is a key Tk cannot name.
+    """
+    key = key_name(keysym, char)
+    if key is None:
+        return None
+    parts = []
+    if state & MOD_CTRL:
+        parts.append("ctrl")
+    if state & MOD_ALT:
+        parts.append("alt")
+    if state & MOD_SHIFT:
+        parts.append("shift")
+    parts.append(key)
+    return "+".join(parts)
+
+
 def chip(parent, text, token):
     """A chip label in `token`'s colour over its 14 % tint (design .chip).
 
diff --git a/window.py b/window.py
index 7090924..5cde57c 100644
--- a/window.py
+++ b/window.py
@@ -45,8 +45,16 @@ Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
     command (ctk_slider.py:328-347), while `set()` writes the variable but does
     NOT call the command (:382-402). The form therefore validates on the
     variable's trace, never on the command alone.
-  * `CTkSlider` quantizes to `number_of_steps` (:375-381); 0.50-1.00 in 50 steps
-    gives the 0.01 step the design asks for.
+  * `CTkSlider` quantizes to `number_of_steps` (:375-381); 50-100 in 50 steps
+    gives the design's 1 % step. The % value label is driven by the form's own
+    trace on the slider's variable, never by `command=` (L23: `set()` writes the
+    variable but does not run the command).
+  * The hotkey recorder (v2-03) reads Tk key events ONLY: while armed it binds
+    `<KeyPress>` on this window's root and unbinds on every exit path; no
+    `keyboard` hook is ever installed. MEASURED on this PC: Tk delivers a
+    KeyPress to the FOCUS window, and the win32 state bits are Ctrl 0x4, Shift
+    0x1 and Alt 0x20000 (tkWinX.c:1378 ALT_MASK; tkInt.h:1020). The mapping
+    itself is pure and lives in widgets.py (`hotkey_from_event`).
 
 Microphone picker (v1-01b), same installed CustomTkinter 6.0.0:
   * `CTkOptionMenu.cget("values")` returns a copy of the list (:331-332) and
@@ -87,6 +95,7 @@ import time
 import tkinter
 
 import customtkinter as ctk
+import keyboard
 
 import autostart
 import icons
@@ -115,9 +124,31 @@ MODEL_FAILED = "the model could not be loaded: "
 VOCABULARY_WARNING = "the model does not know: "
 SETTINGS_BROKEN = ("settings.json could not be loaded (see the messages above): "
                    "fix settings.json by hand, then restart")
-DELETE_LAST_REASON = "at least one command is needed, so this one cannot be deleted"
-FORM_ADD_TITLE = "Add command"
+DELETE_LAST_REASON = "Keep at least one command"
+FORM_ADD_TITLE = "New command"
 FORM_EDIT_TITLE = "Edit command"
+FORM_SAVE_TITLE = "Save"
+ADD_BUTTON = "Add command"
+
+# ---- the Commands tab (v2-03, design #p-commands) -------------------------
+PHRASE_HELP = ("Two or more English words. Longer, unusual phrases trigger by "
+               "mistake less often.")
+PHRASE_KNOWN = "All words known to the speech model"
+SKIPPED_PREFIX = "Skipped: the model does not know \u201c"
+CONFIDENCE_HELP = "Higher = fewer false triggers, may miss you"
+COOLDOWN_HELP = "seconds"
+COOLDOWN_EXTRA = "must be 60 seconds or less"
+COOLDOWN_MAX = 60.0
+COOLDOWN_STEP = 0.5
+RECORDER_IDLE = "Click, then press the keys"
+RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
+RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
+TYPE_INSTEAD = "Type it instead"
+RECORD_INSTEAD = "Record it instead"
+CLEAR_HOTKEY = "Clear"
+STORED_CONFIDENCE = "Stored {stored}% raised to 50% on save"
+COMMANDS_FOOTER = ("Say the phrase exactly. Anything else, in any language, is "
+                   "ignored.")
 
 # ---- the header (v2-01) ---------------------------------------------------
 TITLE_LISTENING = "Listening"
@@ -227,6 +258,19 @@ class StatusWindow:
         self.apply_running = False
         self.apply_message = ""
         self.editor_notice = ""
+        # The v2-03 Commands tab: the inline editor card, the hotkey recorder
+        # (Tk KeyPress bindings on this window only) and the live field state.
+        self.form_frame = None
+        self.recorder_placeholder = None
+        self.recorder_hint_label = None
+        self.recording = False
+        self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
+        self.touched = {}               # field -> the user changed it
+        self._stored_confidence = None  # the edited command's stored value
+        self._loading_form = False      # populating the form, not the user
+        self._syncing_confidence = False
+        self._recorder_binding = None
+        self._recorder_hint = ""
         # The Microphone section (v1-01b): the names last read, the label ->
         # saved value map, and whether a refresh is in flight.
         self.mic_names = None
@@ -359,6 +403,7 @@ class StatusWindow:
     def hide(self):
         """The close button: hide to the tray, keep listening."""
         self._assert_main_thread()
+        self._stop_recording()
         self.root.withdraw()
         self._visible = False
         self._sync_breathe()
@@ -371,6 +416,7 @@ class StatusWindow:
         self._closed = True
         self._running = False
         self.refreshing = False          # a refresh in flight will never report back
+        self._unbind_recorder()          # a stale root KeyPress binding is fatal
         for job in self.root.tk.splitlist(self.root.tk.call("after", "info")):
             try:
                 self.root.after_cancel(job)
@@ -610,7 +656,12 @@ class StatusWindow:
                             text_color=ui_theme.MUTED)
 
     def _build_editor(self, tab):
-        """The Commands tab: the rows, the inline form and the delete confirm."""
+        """The Commands tab (design #p-commands): header, cards, inline editor.
+
+        The editor card is a child of `editor_list`, inserted at row 0 for Add
+        and in place of the edited card for Edit, exactly like the design's
+        `editorSlot` / `insertBefore` (ui-v2.html:448-479).
+        """
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
         tab.grid_rowconfigure(0, weight=1)
@@ -618,104 +669,72 @@ class StatusWindow:
         scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
         scroller.grid_columnconfigure(0, weight=1)
 
+        # The design's .list-head: title + faint count left, Add right.
+        header = ctk.CTkFrame(scroller, fg_color="transparent")
+        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(2, 10))
+        header.grid_columnconfigure(1, weight=1)
+        ctk.CTkLabel(header, text=COMMANDS_TAB, anchor="w",
+                     font=ui_theme.font(14, "bold"),
+                     text_color=ui_theme.TEXT).grid(row=0, column=0, sticky="w")
+        self.commands_count_label = ctk.CTkLabel(
+            header, text="0", anchor="w", font=ui_theme.font(14),
+            text_color=ui_theme.FAINT)
+        self.commands_count_label.grid(row=0, column=1, sticky="w", padx=(6, 0))
+        self.add_button = ctk.CTkButton(
+            header, text="+  Add command", width=116, height=28,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.ACCENT,
+            hover_color=ui_theme.ACCENT_2, text_color="#ffffff",
+            font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
+            command=self.add_command_clicked)
+        self.add_button.grid(row=0, column=2, sticky="e")
+
         self.editor_list = ctk.CTkFrame(scroller, fg_color="transparent")
-        self.editor_list.grid(row=0, column=0, sticky="ew")
+        self.editor_list.grid(row=1, column=0, sticky="ew")
         self.editor_list.grid_columnconfigure(0, weight=1)
 
-        self.add_button = ctk.CTkButton(scroller, text="Add command", width=120,
-                                        command=self.add_command_clicked)
-        self.add_button.grid(row=1, column=0, sticky="w", pady=(8, 2))
-        self.delete_reason_label = ctk.CTkLabel(scroller, text="", anchor="w",
-                                                justify="left", wraplength=380,
-                                                text_color=MUTED)
-        self.delete_reason_label.grid(row=2, column=0, sticky="ew")
-
-        self.confirm_frame = ctk.CTkFrame(scroller, fg_color="transparent")
-        self.confirm_frame.grid(row=3, column=0, sticky="ew", pady=(4, 2))
-        self.confirm_label = ctk.CTkLabel(self.confirm_frame, text="", anchor="w",
-                                          justify="left", wraplength=250)
-        self.confirm_label.grid(row=0, column=0, sticky="w")
-        self.confirm_button = ctk.CTkButton(self.confirm_frame, text="Delete",
-                                            width=70,
-                                            command=self.confirm_delete_clicked)
-        self.confirm_button.grid(row=0, column=1, padx=(6, 2))
-        self.confirm_cancel_button = ctk.CTkButton(
-            self.confirm_frame, text="Cancel", width=70, fg_color="transparent",
-            border_width=1, command=self.cancel_delete_clicked)
-        self.confirm_cancel_button.grid(row=0, column=2, padx=2)
-        self.confirm_frame.grid_remove()
-
-        self.editor_notice_label = ctk.CTkLabel(scroller, text="", anchor="w",
-                                                justify="left", wraplength=380,
-                                                text_color=MUTED)
-        self.editor_notice_label.grid(row=4, column=0, sticky="ew", pady=(4, 2))
-
-        self.form_frame = ctk.CTkFrame(scroller, fg_color="transparent")
-        self.form_frame.grid(row=5, column=0, sticky="ew", pady=(6, 2))
-        self.form_frame.grid_columnconfigure(1, weight=1)
-        self.form_title = ctk.CTkLabel(self.form_frame, text=FORM_ADD_TITLE,
-                                       font=ctk.CTkFont(size=12, weight="bold"),
-                                       anchor="w")
-        self.form_title.grid(row=0, column=0, columnspan=2, sticky="w")
+        self.delete_reason_label = ctk.CTkLabel(
+            scroller, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.delete_reason_label.grid(row=2, column=0, sticky="ew", padx=12)
+        self.editor_notice_label = ctk.CTkLabel(
+            scroller, text="", anchor="w", justify="left", wraplength=380,
+            text_color=MUTED)
+        self.editor_notice_label.grid(row=3, column=0, sticky="ew", padx=12,
+                                     pady=(4, 0))
+        ctk.CTkLabel(scroller, text=COMMANDS_FOOTER, anchor="w",
+                     justify="left", wraplength=380,
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=ui_theme.FAINT).grid(
+            row=4, column=0, sticky="ew", padx=12, pady=(10, 4))
 
+        # The form's variables outlive the editor card: every rebuild restores
+        # the fields from them, so a repaint never loses what was typed.
         self.phrase_var = tkinter.StringVar(master=self.root)
         self.hotkey_var = tkinter.StringVar(master=self.root)
         self.cooldown_var = tkinter.StringVar(master=self.root)
         self.confidence_var = tkinter.DoubleVar(master=self.root)
-
-        ctk.CTkLabel(self.form_frame, text="Phrase", anchor="w").grid(
-            row=1, column=0, columnspan=2, sticky="w")
-        self.phrase_entry = ctk.CTkEntry(self.form_frame, width=300,
-                                         textvariable=self.phrase_var)
-        self.phrase_entry.grid(row=2, column=0, columnspan=2, sticky="ew")
-        self.phrase_problem_label = self._form_message_label(3)
-
-        ctk.CTkLabel(self.form_frame, text="Hotkey", anchor="w").grid(
-            row=4, column=0, columnspan=2, sticky="w")
-        self.hotkey_entry = ctk.CTkEntry(self.form_frame, width=300,
-                                         textvariable=self.hotkey_var)
-        self.hotkey_entry.grid(row=5, column=0, columnspan=2, sticky="ew")
-        self.hotkey_problem_label = self._form_message_label(6)
-
-        self.confidence_caption = ctk.CTkLabel(self.form_frame, text="Confidence",
-                                               anchor="w")
-        self.confidence_caption.grid(row=7, column=0, sticky="w")
-        # 0.50-1.00 in 50 steps = a 0.01 step (ctk_slider.py:375-381).
-        self.confidence_slider = ctk.CTkSlider(
-            self.form_frame, from_=0.5, to=1.0, number_of_steps=50, width=200,
-            variable=self.confidence_var)
-        self.confidence_slider.grid(row=7, column=1, sticky="e")
-        self.confidence_problem_label = self._form_message_label(8)
-
-        ctk.CTkLabel(self.form_frame, text="Cooldown (s)", anchor="w").grid(
-            row=9, column=0, sticky="w")
-        self.cooldown_entry = ctk.CTkEntry(self.form_frame, width=80,
-                                         textvariable=self.cooldown_var)
-        self.cooldown_entry.grid(row=9, column=1, sticky="e")
-        self.cooldown_problem_label = self._form_message_label(10)
-
-        buttons = ctk.CTkFrame(self.form_frame, fg_color="transparent")
-        buttons.grid(row=11, column=0, columnspan=2, sticky="ew", pady=(4, 0))
-        self.form_save_button = ctk.CTkButton(buttons, text="Save", width=80,
-                                              command=self.form_save_clicked)
-        self.form_save_button.grid(row=0, column=0, padx=(0, 4))
-        self.form_cancel_button = ctk.CTkButton(buttons, text="Cancel", width=80,
-                                                fg_color="transparent",
-                                                border_width=1,
-                                                command=self.form_cancel_clicked)
-        self.form_cancel_button.grid(row=0, column=1)
-        self.form_message_label = ctk.CTkLabel(self.form_frame, text="", anchor="w",
-                                               justify="left", wraplength=380,
-                                               text_color=WARNING)
-        self.form_message_label.grid(row=12, column=0, columnspan=2, sticky="ew")
-        self.form_frame.grid_remove()
-
-        # Live validation: every write to a field (typed, insert()ed, set() on
-        # the slider) runs _on_form_change (CTkEntry traces its variable,
-        # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
-        for variable in (self.phrase_var, self.hotkey_var, self.cooldown_var,
-                         self.confidence_var):
-            variable.trace_add("write", self._on_form_change)
+        # The slider works in whole percent (design 50-100 %) and this variable
+        # is its ONLY input: CTkSlider.set() writes the variable but never calls
+        # command= (ctk_slider.py:372-402, L23), so the % label reads the trace.
+        self.confidence_pct_var = tkinter.DoubleVar(master=self.root,
+                                                    value=90)
+        self.phrase_var.trace_add(
+            "write", lambda *args: self._field_changed("phrase"))
+        self.hotkey_var.trace_add(
+            "write", lambda *args: self._field_changed("hotkey"))
+        self.cooldown_var.trace_add(
+            "write", lambda *args: self._field_changed("cooldown_sec"))
+        self.confidence_var.trace_add("write", self._confidence_changed)
+        self.confidence_pct_var.trace_add("write", self._confidence_pct_changed)
+
+    def _form_message_label(self, parent, row):
+        """One field's live message line under that field."""
+        label = ctk.CTkLabel(parent, text="", anchor="w", justify="left",
+                             wraplength=380, font=ui_theme.font(11),
+                             text_color=ui_theme.FAINT)
+        label.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
+                   pady=(4, 0))
+        return label
 
     def _build_settings(self, tab):
         """The Settings panel: the microphone, the App section and the theme.
@@ -802,12 +821,6 @@ class StatusWindow:
                                                text_color=MUTED)
         self.theme_notice_label.grid(row=2, column=0, sticky="ew", pady=(4, 0))
 
-    def _form_message_label(self, row):
-        label = ctk.CTkLabel(self.form_frame, text="", anchor="w", justify="left",
-                             wraplength=380, text_color=WARNING)
-        label.grid(row=row, column=0, columnspan=2, sticky="ew")
-        return label
-
     # ---- the tabs (main thread only) --------------------------------------
     def show_commands_tab(self):
         """Select the Commands tab the way a click does; loads them on first use."""
@@ -819,6 +832,7 @@ class StatusWindow:
         """The segmented button's command: swap the panel, load on first use."""
         self._assert_main_thread()
         name = self._tab_name(value)
+        self._stop_recording()           # leaving or re-entering disarms it too
         self.current_tab = name
         self._show_frame(name)
         if name != COMMANDS_TAB:
@@ -895,36 +909,50 @@ class StatusWindow:
         self._update_form()
 
     def _render_editor(self, state):
-        """One row per command (phrase, hotkey, confidence, cooldown) + buttons."""
+        """Rebuild the Commands list: the editor card, then one card per command.
+
+        Add puts the editor card at row 0 (the design's #editorSlot); Edit puts
+        it where that command's card was, so the list order never moves. The
+        whole list is rebuilt only when the key changes -- typing in the form
+        updates its labels in place (_update_form), so a keystroke never
+        recreates the entry it is in.
+        """
         self._assert_main_thread()
+        if state["errors"] and self.form_open:
+            self._close_form()                 # never edit over a broken file
+        model = self.controller.model
         key = (state["commands"], state["errors"], self.apply_message,
-               self.pending_delete)
+               self.pending_delete, self.form_open, self.editing_index,
+               self.hotkey_mode, model is None, self.controller.model_error)
         if key == self._editor_key:
             return
         self._editor_key = key
+        self.recording = False                 # the widgets that showed it go
+        self._unbind_recorder()
         self.editor_rows = []                  # drop the old widgets FIRST
         self._clear(self.editor_list)          # so their fonts die in _clear
+        self.form_frame = None
+        self.recorder_body = None
+        self.recorder_placeholder = None
+        self.recorder_hint_label = None
         commands = state["commands"]
         broken = bool(state["errors"])
         last_one = len(commands) <= 1
+        row = 0
+        if self.form_open and self.editing_index is None:
+            self._build_editor_card(self.editor_list, row, None)
+            row += 1
         for index, command in enumerate(commands):
-            text = (f'{command.phrase}  \u2192  {command.hotkey}   '
-                    f'confidence {command.min_confidence:.2f}   '
-                    f'cooldown {command.cooldown_sec:g}s')
-            row = {"index": index, "command": command,
-                   "label": self._label(self.editor_list, text)}
-            row["label"].grid(row=index, column=0, sticky="w", pady=1)
-            row["edit"] = ctk.CTkButton(self.editor_list, text="Edit", width=52,
-                                        command=lambda i=index: self.edit_command_clicked(i))
-            row["edit"].grid(row=index, column=1, padx=2)
-            row["delete"] = ctk.CTkButton(self.editor_list, text="Delete", width=60,
-                                          command=lambda i=index: self.delete_command_clicked(i))
-            row["delete"].grid(row=index, column=2, padx=2)
-            row["edit"].configure(state="disabled" if broken else "normal")
-            row["delete"].configure(
-                state="disabled" if broken or last_one else "normal")
-            self.editor_rows.append(row)
-        self.add_button.configure(state="disabled" if broken else "normal")
+            if self.form_open and self.editing_index == index:
+                self._build_editor_card(self.editor_list, row, index)
+            else:
+                self._build_command_card(self.editor_list, row, index, command,
+                                         broken, last_one)
+            row += 1
+        self.commands_count_label.configure(text=str(len(commands)))
+        self.add_button.configure(
+            state="disabled" if broken or self.form_open or self.apply_running
+            else "normal")
         self.delete_reason_label.configure(
             text=DELETE_LAST_REASON if last_one and not broken else "")
         lines = list(state["errors"])
@@ -936,15 +964,275 @@ class StatusWindow:
         if notice != self.editor_notice:
             self.editor_notice = notice
             self.editor_notice_label.configure(text=notice)
-        if broken:
-            self._close_form()
-        pending = self.pending_delete
-        if pending is not None and pending < len(commands):
-            self.confirm_label.configure(text=f"Delete {commands[pending].phrase!r}?")
-            self.confirm_frame.grid()
+        if self.form_open:
+            self._update_form()
+
+    def _build_command_card(self, parent, row, index, command, broken, last_one):
+        """One design .cmd card: quoted phrase, keycap meta, Edit/Delete."""
+        self._assert_main_thread()
+        skipped = self._skipped_text(command.phrase)
+        card = ctk.CTkFrame(
+            parent, fg_color=ui_theme.SURFACE, corner_radius=ui_theme.RADIUS,
+            border_width=1 if skipped else 0,
+            border_color=ui_theme.CMD_WARN_OUTLINE if skipped
+            else ui_theme.BORDER)
+        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
+        card.grid_columnconfigure(0, weight=1)
+        phrase = ctk.CTkLabel(
+            card, text="\u201c" + self._ellipsis(command.phrase) + "\u201d",
+            anchor="w", font=ui_theme.font(14, "bold"),
+            text_color=ui_theme.TEXT)
+        phrase.grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
+        meta = ctk.CTkFrame(card, fg_color="transparent")
+        meta.grid(row=1, column=0, sticky="w", padx=(14, 6),
+                  pady=(5, 10) if not skipped else (5, 2))
+        keys = widgets.keycaps(meta, command.hotkey)
+        keys.grid(row=0, column=0)
+        column = 1
+        confidence_label = None
+        cooldown_label = None
+        for text in (f"{round(command.min_confidence * 100)}% min",
+                     f"{command.cooldown_sec:g} s cooldown"):
+            ctk.CTkLabel(meta, text="\u00b7", font=ui_theme.font(11),
+                         text_color=ui_theme.FAINT).grid(row=0, column=column,
+                                                         padx=(6, 6))
+            column += 1
+            label = ctk.CTkLabel(meta, text=text, anchor="w",
+                                 font=ui_theme.font(11),
+                                 text_color=ui_theme.MUTED)
+            label.grid(row=0, column=column, sticky="w")
+            column += 1
+            if confidence_label is None:
+                confidence_label = label
+            else:
+                cooldown_label = label
+        warn = None
+        if skipped:
+            warn = ctk.CTkLabel(card, text=skipped, anchor="w",
+                                justify="left", wraplength=300,
+                                font=ui_theme.font(11),
+                                text_color=ui_theme.WARN)
+            warn.grid(row=2, column=0, sticky="w", padx=(14, 6), pady=(0, 10))
+        entry = {"index": index, "command": command, "card": card,
+                 "phrase": phrase, "keys": keys, "warn": warn,
+                 "confidence": confidence_label,
+                 "cooldown": cooldown_label,
+                 "confirm": None, "confirm_delete": None, "confirm_keep": None}
+        actions = ctk.CTkFrame(card, fg_color="transparent")
+        actions.grid(row=0, column=1, rowspan=3, sticky="ne", padx=8, pady=8)
+        if self.pending_delete == index and not broken and not last_one:
+            entry["confirm"] = ctk.CTkLabel(actions, text="Delete?",
+                                            font=ui_theme.font(11),
+                                            text_color=ui_theme.MUTED)
+            entry["confirm"].grid(row=0, column=0, padx=(0, 4))
+            entry["confirm_delete"] = ctk.CTkButton(
+                actions, text="Delete", width=58, height=24,
+                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.BAD,
+                hover_color=ui_theme.BAD, text_color="#ffffff",
+                font=ui_theme.font(11, "bold"),
+                command=self.confirm_delete_clicked)
+            entry["confirm_delete"].grid(row=0, column=1, padx=2)
+            entry["confirm_keep"] = ctk.CTkButton(
+                actions, text="Keep", width=52, height=24,
+                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+                font=ui_theme.font(11), command=self.cancel_delete_clicked)
+            entry["confirm_keep"].grid(row=0, column=2, padx=2)
         else:
-            self.pending_delete = None
-            self.confirm_frame.grid_remove()
+            entry["edit"] = ctk.CTkButton(
+                actions, text="\u270e", width=30, height=30,
+                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
+                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.MUTED,
+                font=ui_theme.font(14),
+                command=lambda i=index: self.edit_command_clicked(i))
+            entry["edit"].grid(row=0, column=0, padx=2)
+            entry["delete"] = ctk.CTkButton(
+                actions, text="\U0001f5d1", width=30, height=30,
+                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
+                # design .icon-btn.del:hover is the bad token; CTk recolours the
+                # background on hover, not the text, so the tint carries it.
+                hover_color=ui_theme.CHIP_BG["bad"], text_color=ui_theme.MUTED,
+                font=ui_theme.font(13),
+                command=lambda i=index: self.delete_command_clicked(i))
+            entry["delete"].grid(row=0, column=1, padx=2)
+            state = "disabled" if broken or last_one else "normal"
+            entry["edit"].configure(state="disabled" if broken else "normal")
+            entry["delete"].configure(state=state)
+            if last_one:
+                entry["delete_reason"] = DELETE_LAST_REASON
+        self.editor_rows.append(entry)
+        return entry
+
+    def _build_editor_card(self, parent, row, index):
+        """The inline editor (design .editor): phrase, recorder, slider, stepper."""
+        self._assert_main_thread()
+        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
+                            corner_radius=ui_theme.RADIUS, border_width=1,
+                            border_color=ui_theme.EDITOR_BORDER)
+        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
+        card.grid_columnconfigure(0, weight=1)
+        self.form_frame = card
+        self.form_title = ctk.CTkLabel(
+            card, text=FORM_ADD_TITLE if index is None else FORM_EDIT_TITLE,
+            anchor="w", font=ui_theme.font(14, "bold"),
+            text_color=ui_theme.TEXT)
+        self.form_title.grid(row=0, column=0, sticky="w", padx=14, pady=(12, 8))
+
+        ctk.CTkLabel(card, text="Phrase", anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(
+            row=1, column=0, sticky="w", padx=14)
+        self.phrase_entry = ctk.CTkEntry(
+            card, textvariable=self.phrase_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.phrase_entry.grid(row=2, column=0, sticky="ew", padx=14,
+                               pady=(4, 0))
+        self.phrase_problem_label = self._form_message_label(card, 3)
+
+        hotkey_head = ctk.CTkFrame(card, fg_color="transparent")
+        hotkey_head.grid(row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
+        hotkey_head.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(hotkey_head, text="Hotkey", anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w")
+        self.recorder_clear_button = ctk.CTkButton(
+            hotkey_head, text=CLEAR_HOTKEY, width=40, height=16,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED, font=ui_theme.font(11),
+            command=self.clear_hotkey_clicked)
+        self.recorder_clear_button.grid(row=0, column=1, sticky="e")
+        self.recorder_clear_button.grid_remove()
+
+        # The recorder field is a frame with a click binding, not a text widget:
+        # keys pressed while it is armed must never reach an entry.
+        self.recorder_field = ctk.CTkFrame(
+            card, height=34, fg_color=ui_theme.SURFACE_2,
+            corner_radius=ui_theme.RADIUS_S, border_width=1,
+            border_color=ui_theme.BORDER)
+        self.recorder_field.grid(row=5, column=0, sticky="ew", padx=14,
+                                 pady=(4, 0))
+        self.recorder_field.grid_propagate(False)
+        self.recorder_field.grid_columnconfigure(0, weight=1)
+        self.recorder_body = ctk.CTkFrame(self.recorder_field,
+                                          fg_color="transparent")
+        self.recorder_body.grid(row=0, column=0, sticky="w", padx=10, pady=5)
+        self._bind_recorder_clicks(self.recorder_field)
+
+        self.hotkey_entry = ctk.CTkEntry(
+            card, textvariable=self.hotkey_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.hotkey_entry.grid(row=6, column=0, sticky="ew", padx=14,
+                               pady=(4, 0))
+        self.recorder_hint_label = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(11), text_color=ui_theme.WARN)
+        self.recorder_hint_label.grid(row=7, column=0, sticky="ew", padx=14,
+                                      pady=(4, 0))
+        self.hotkey_problem_label = self._form_message_label(card, 8)
+        self.type_instead_button = ctk.CTkButton(
+            card, text=TYPE_INSTEAD, width=90, height=18, fg_color="transparent",
+            hover_color=ui_theme.SURFACE_2, text_color=ui_theme.MUTED,
+            font=ui_theme.font(11), command=self.type_instead_clicked)
+        self.type_instead_button.grid(row=9, column=0, sticky="w", padx=14,
+                                      pady=(2, 0))
+
+        confidence_head = ctk.CTkFrame(card, fg_color="transparent")
+        confidence_head.grid(row=10, column=0, sticky="ew", padx=14,
+                             pady=(10, 0))
+        confidence_head.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(confidence_head, text="Minimum confidence", anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0,
+                                                     sticky="w")
+        self.confidence_value_label = ctk.CTkLabel(
+            confidence_head, text="90%", anchor="e",
+            font=ui_theme.font(12, "bold"), text_color=ui_theme.TEXT)
+        self.confidence_value_label.grid(row=0, column=1, sticky="e")
+        self.confidence_slider = ctk.CTkSlider(
+            card, from_=50, to=100, number_of_steps=50, height=16,
+            variable=self.confidence_pct_var,
+            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
+            button_color=ui_theme.ACCENT,
+            button_hover_color=ui_theme.ACCENT_2)
+        self.confidence_slider.grid(row=11, column=0, sticky="ew", padx=14,
+                                    pady=(4, 0))
+        self.confidence_problem_label = self._form_message_label(card, 12)
+        self.confidence_notice_label = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(11), text_color=ui_theme.WARN)
+        self.confidence_notice_label.grid(row=13, column=0, sticky="ew",
+                                          padx=14, pady=(4, 0))
+        self.confidence_notice_label.grid_remove()
+
+        ctk.CTkLabel(card, text="Cooldown", anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(
+            row=14, column=0, sticky="w", padx=14, pady=(10, 0))
+        stepper = ctk.CTkFrame(card, fg_color="transparent")
+        stepper.grid(row=15, column=0, sticky="w", padx=14, pady=(4, 0))
+        self.cooldown_minus_button = ctk.CTkButton(
+            stepper, text="\u2212", width=30, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            font=ui_theme.font(14),
+            command=lambda: self.step_cooldown(-COOLDOWN_STEP))
+        self.cooldown_minus_button.grid(row=0, column=0)
+        self.cooldown_entry = ctk.CTkEntry(
+            stepper, textvariable=self.cooldown_var, width=64, height=30,
+            justify="center", fg_color=ui_theme.SURFACE_2,
+            border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.cooldown_entry.grid(row=0, column=1, padx=4)
+        self.cooldown_plus_button = ctk.CTkButton(
+            stepper, text="+", width=30, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            font=ui_theme.font(14),
+            command=lambda: self.step_cooldown(COOLDOWN_STEP))
+        self.cooldown_plus_button.grid(row=0, column=2)
+        self.cooldown_problem_label = self._form_message_label(card, 16)
+
+        buttons = ctk.CTkFrame(card, fg_color="transparent")
+        buttons.grid(row=17, column=0, sticky="w", padx=14, pady=(10, 12))
+        self.form_cancel_button = ctk.CTkButton(
+            buttons, text="Cancel", width=80, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            font=ui_theme.font(12), command=self.form_cancel_clicked)
+        self.form_cancel_button.grid(row=0, column=0, padx=(0, 6))
+        self.form_save_button = ctk.CTkButton(
+            buttons, text=ADD_BUTTON if index is None else FORM_SAVE_TITLE,
+            width=100, height=30, corner_radius=ui_theme.RADIUS_S,
+            fg_color=ui_theme.ACCENT, hover_color=ui_theme.ACCENT_2,
+            text_color="#ffffff", font=ui_theme.font(12, "bold"),
+            command=self.form_save_clicked)
+        self.form_save_button.grid(row=0, column=1)
+        self.form_message_label = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=380,
+            text_color=WARNING)
+        self.form_message_label.grid(row=18, column=0, sticky="ew", padx=14,
+                                     pady=(0, 10))
+        if self.hotkey_mode == "type":
+            self.recorder_field.grid_remove()
+            self.type_instead_button.configure(text=RECORD_INSTEAD,
+                                               command=self.record_instead_clicked)
+        else:
+            self.hotkey_entry.grid_remove()
+            self.type_instead_button.configure(text=TYPE_INSTEAD,
+                                               command=self.type_instead_clicked)
+        self._refresh_recorder_ui()
+
+    def _skipped_text(self, phrase):
+        """The design's warn line for a phrase the model cannot hear."""
+        model = self.controller.model
+        if model is None:
+            return ""
+        unknown = unknown_words(model, phrase)
+        if not unknown:
+            return ""
+        return SKIPPED_PREFIX + "\u201d, \u201c".join(unknown) + "\u201d"
 
     def _form_command(self):
         """The command the form describes; any field may still be invalid."""
@@ -974,10 +1262,40 @@ class StatusWindow:
         unknown = unknown_words(model, phrase)
         return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""
 
+    @staticmethod
+    def _cooldown_extra(command):
+        """The window's own 0-60 s cap (settings.py keeps its 0-or-more rule)."""
+        value = command.cooldown_sec
+        if isinstance(value, (int, float)) and not isinstance(value, bool) \
+                and value > COOLDOWN_MAX:
+            return COOLDOWN_EXTRA
+        return ""
+
+    def _set_field_message(self, label, problem, field, ok_text="", help_text=""):
+        """One field's line: error in bad once touched, ok in ok, else help."""
+        if problem:
+            if self.touched.get(field):
+                label.configure(text=problem, text_color=ui_theme.BAD)
+            else:
+                label.configure(text=help_text, text_color=ui_theme.FAINT)
+        elif ok_text:
+            label.configure(text=ok_text, text_color=ui_theme.OK)
+        else:
+            label.configure(text=help_text, text_color=ui_theme.FAINT)
+
+    def _stored_confidence_note(self, command):
+        """Say so when the slider's 50 % floor is about to raise a stored value."""
+        stored = self._stored_confidence
+        if stored is None or stored >= 0.5:
+            return ""
+        if abs(command.min_confidence - 0.5) > 1e-9:
+            return ""
+        return STORED_CONFIDENCE.format(stored=round(stored * 100))
+
     def _update_form(self):
         """Live validation: every problem under its field, Save disabled if any."""
         self._assert_main_thread()
-        if not self.form_open:
+        if not self.form_open or self.form_frame is None:
             return
         state = self.controller.editor_state()
         others = [command for index, command in enumerate(state["commands"])
@@ -992,73 +1310,153 @@ class StatusWindow:
                 if problem.startswith(prefix):
                     by_field[name].append(problem[len(prefix):])
                     break
+        extra = self._cooldown_extra(command)
+        if extra:
+            by_field["cooldown_sec"].append(extra)
         vocabulary = "" if by_field["phrase"] else self._vocabulary_problem(
             command.phrase)
-        self.phrase_problem_label.configure(
-            text=" ".join(by_field["phrase"] + ([vocabulary] if vocabulary else [])))
-        self.hotkey_problem_label.configure(text=" ".join(by_field["hotkey"]))
-        self.confidence_problem_label.configure(
-            text=" ".join(by_field["min_confidence"]))
-        self.cooldown_problem_label.configure(text=" ".join(by_field["cooldown_sec"]))
-        self.confidence_caption.configure(
-            text=f"Confidence {self.confidence_var.get():.2f}")
-        blocked = (bool(problems) or bool(vocabulary) or self.apply_running
-                   or bool(state["errors"]))
-        self.form_save_button.configure(state="disabled" if blocked else "normal")
+        phrase_problem = " ".join(by_field["phrase"]
+                                  + ([vocabulary] if vocabulary else []))
+        self._set_field_message(
+            self.phrase_problem_label, phrase_problem, "phrase",
+            ok_text=PHRASE_KNOWN if command.phrase else "", help_text=PHRASE_HELP)
+        self._set_field_message(
+            self.hotkey_problem_label, " ".join(by_field["hotkey"]), "hotkey")
+        self._set_field_message(
+            self.cooldown_problem_label, " ".join(by_field["cooldown_sec"]),
+            "cooldown_sec", help_text=COOLDOWN_HELP)
+        confidence_problem = " ".join(by_field["min_confidence"])
+        self._set_field_message(
+            self.confidence_problem_label, confidence_problem, "min_confidence",
+            help_text=CONFIDENCE_HELP)
+        value = self.confidence_var.get()
+        self.confidence_value_label.configure(text=f"{round(value * 100)}%")
+        note = self._stored_confidence_note(command)
+        if note:
+            self.confidence_notice_label.configure(text=note)
+            self.confidence_notice_label.grid()
+        else:
+            self.confidence_notice_label.grid_remove()
+        blocked = (bool(problems) or bool(extra) or bool(vocabulary)
+                   or self.apply_running or bool(state["errors"]))
+        self.form_save_button.configure(
+            state="disabled" if blocked else "normal")
+        self.form_save_button.configure(
+            text=ADD_BUTTON if self.editing_index is None else FORM_SAVE_TITLE)
         self.form_message_label.configure(text=self.apply_message)
 
-    def _on_form_change(self, *args):
-        """A field changed (trace): re-validate now, not only on a click."""
+    def _field_changed(self, field):
+        """A field changed (trace): mark it touched and re-validate now."""
         self._assert_main_thread()
+        if not self.form_open:
+            return
+        if not self._loading_form:
+            self.touched[field] = True
         self._update_form()
 
+    def _confidence_changed(self, *args):
+        """The 0-1 value changed: mirror it into the slider's whole percent."""
+        self._assert_main_thread()
+        if self._syncing_confidence:
+            return
+        value = self.confidence_var.get()
+        self._syncing_confidence = True
+        try:
+            if value < 0.5:
+                self.confidence_var.set(0.5)   # the design slider starts at 50
+                value = 0.5
+            elif value > 1.0:
+                self.confidence_var.set(1.0)
+                value = 1.0
+            self.confidence_pct_var.set(round(value * 100))
+        finally:
+            self._syncing_confidence = False
+        self._field_changed("min_confidence")
+
+    def _confidence_pct_changed(self, *args):
+        """The slider's percent changed: write the settings value back."""
+        self._assert_main_thread()
+        if self._syncing_confidence:
+            return
+        try:
+            percent = round(float(self.confidence_pct_var.get()))
+        except (tkinter.TclError, ValueError):
+            return
+        self._syncing_confidence = True
+        try:
+            self.confidence_var.set(percent / 100.0)
+        finally:
+            self._syncing_confidence = False
+        self._field_changed("min_confidence")
+
     def _open_form(self):
-        """Show the inline form; the caller filled the three variables first."""
+        """Show the inline editor card; the caller filled the variables first."""
         self._assert_main_thread()
         self.form_open = True
         self.apply_message = ""
-        self.form_frame.grid()
+        self.recording = False
+        self._unbind_recorder()
         self._paint_editor()
         self.check_model()
 
     def _close_form(self):
         self._assert_main_thread()
+        self.recording = False
+        self._unbind_recorder()
         self.form_open = False
         self.editing_index = None
-        self.form_frame.grid_remove()
+        self._stored_confidence = None
+        self.hotkey_mode = "record"
+        self._recorder_hint = ""
 
     def add_command_clicked(self):
-        """The Add command button: an empty form that appends a new command."""
+        """The Add command button: an empty editor card at the top of the list."""
         self._assert_main_thread()
-        if self.controller.editor_state()["errors"] or self.apply_running:
+        if (self.controller.editor_state()["errors"] or self.apply_running
+                or self.form_open):
             return
         self.editing_index = None
-        self.form_title.configure(text=FORM_ADD_TITLE)
-        self.phrase_var.set("")
-        self.hotkey_var.set("")
-        self.confidence_var.set(0.9)
-        self.cooldown_var.set("3")
+        self._loading_form = True
+        try:
+            self.phrase_var.set("")
+            self.hotkey_var.set("")
+            self.confidence_var.set(0.9)
+            self.cooldown_var.set("3")
+        finally:
+            self._loading_form = False
+        self.touched = {}
+        self._stored_confidence = None
+        self.hotkey_mode = "record"
         self._open_form()
 
     def edit_command_clicked(self, index):
-        """A row's Edit button: the form filled with that command."""
+        """A card's Edit: the editor card takes that command's place."""
         self._assert_main_thread()
         state = self.controller.editor_state()
-        if state["errors"] or self.apply_running:
+        if state["errors"] or self.apply_running or self.form_open:
             return
         if not 0 <= index < len(state["commands"]):
             return
         command = state["commands"][index]
         self.editing_index = index
-        self.form_title.configure(text=FORM_EDIT_TITLE)
-        self.phrase_var.set(command.phrase)
-        self.hotkey_var.set(command.hotkey)
-        self.confidence_var.set(command.min_confidence)
-        self.cooldown_var.set(f"{command.cooldown_sec:g}")
+        # The slider cannot go below 50 %: a stored 42 % is raised by the form,
+        # and _update_form says so instead of changing it silently (gate 1).
+        self._stored_confidence = command.min_confidence
+        self._loading_form = True
+        try:
+            self.phrase_var.set(command.phrase)
+            self.hotkey_var.set(command.hotkey)
+            self.confidence_var.set(min(1.0, max(0.5,
+                                                command.min_confidence)))
+            self.cooldown_var.set(f"{command.cooldown_sec:g}")
+        finally:
+            self._loading_form = False
+        self.touched = {}
+        self.hotkey_mode = "record"
         self._open_form()
 
     def delete_command_clicked(self, index):
-        """A row's Delete button: ask in the tab first (never an OS dialog)."""
+        """A card's Delete: ask inline in that card (never an OS dialog)."""
         self._assert_main_thread()
         state = self.controller.editor_state()
         if state["errors"] or self.apply_running or len(state["commands"]) <= 1:
@@ -1070,13 +1468,13 @@ class StatusWindow:
         self._paint_editor()
 
     def cancel_delete_clicked(self):
-        """The delete confirm's Cancel: nothing changes."""
+        """The inline confirm's Keep: nothing changes."""
         self._assert_main_thread()
         self.pending_delete = None
         self._paint_editor()
 
     def confirm_delete_clicked(self):
-        """The delete confirm's Delete: drop that row and apply the rest."""
+        """The inline confirm's Delete: drop that card and apply the rest."""
         self._assert_main_thread()
         index = self.pending_delete
         state = self.controller.editor_state()
@@ -1100,9 +1498,9 @@ class StatusWindow:
         command = self._form_command()
         others = [other for index, other in enumerate(state["commands"])
                   if index != self.editing_index]
-        if settings.validate_command(command, others):
-            return
-        if self._vocabulary_problem(command.phrase):
+        if (settings.validate_command(command, others)
+                or self._cooldown_extra(command)
+                or self._vocabulary_problem(command.phrase)):
             return
         commands = list(state["commands"])
         if self.editing_index is None:
@@ -1118,6 +1516,177 @@ class StatusWindow:
         self._close_form()
         self._paint_editor()
 
+    # ---- the hotkey recorder (Tk events only, never a global hook) --------
+    def _bind_recorder_clicks(self, widget):
+        """Make a field and everything drawn in it start the recorder."""
+        widget.bind("<Button-1>", self.recorder_clicked)
+        for child in widget.winfo_children():
+            self._bind_recorder_clicks(child)
+
+    def recorder_clicked(self, event=None):
+        """A click on the recorder field (the design's .recorder button)."""
+        self._assert_main_thread()
+        self.start_recording()
+        return "break"
+
+    def start_recording(self):
+        """Arm the recorder: the NEXT key press in this window is the hotkey.
+
+        Only this window's <KeyPress> binding is installed (root.bind, never
+        keyboard.hook/add_hotkey), so nothing reaches the desktop outside the
+        app. Focus moves to the recorder field, a frame rather than a text
+        widget, so the key never lands in an entry.
+        """
+        self._assert_main_thread()
+        if not self.form_open or self.recording:
+            return
+        self.recording = True
+        self._recorder_hint = ""
+        if self.recorder_hint_label is not None:
+            self.recorder_hint_label.configure(text="")
+        self._bind_recorder()
+        # A disabled entry cannot take a key even if it still holds the focus,
+        # so the captured press can never leak into the phrase being typed.
+        self._set_form_fields_enabled(False)
+        self._refresh_recorder_ui()
+        try:
+            self.recorder_field.focus_set()
+        except tkinter.TclError:
+            pass
+
+    def _set_form_fields_enabled(self, enabled):
+        """Stop/allow typing in the form's text fields while the recorder is armed."""
+        state = "normal" if enabled else "disabled"
+        for widget in (self.phrase_entry, self.hotkey_entry,
+                       self.cooldown_entry):
+            if widget is not None and widget.winfo_exists():
+                widget.configure(state=state)
+
+    def _bind_recorder(self):
+        self._assert_main_thread()
+        self._unbind_recorder()
+        self._recorder_binding = self.root.bind(
+            "<KeyPress>", self._on_recorder_key, add="+")
+
+    def _unbind_recorder(self):
+        """Remove the window's KeyPress binding; safe on every exit path."""
+        self._assert_main_thread()
+        if self._recorder_binding is None:
+            return
+        try:
+            self.root.unbind("<KeyPress>", self._recorder_binding)
+        except tkinter.TclError:
+            pass
+        self._recorder_binding = None
+
+    def _stop_recording(self):
+        if not self.recording and self._recorder_binding is None:
+            return
+        self.recording = False
+        self._unbind_recorder()
+        self._set_form_fields_enabled(True)
+        self._refresh_recorder_ui()
+
+    def _on_recorder_key(self, event):
+        """The armed recorder's one key: Esc cancels, else modifiers + a key."""
+        self._assert_main_thread()
+        if not self.recording:
+            return None
+        if event.keysym == "Escape":
+            self._stop_recording()
+            return "break"
+        if widgets.is_modifier_key(event.keysym):
+            return "break"               # still waiting for the real key
+        try:
+            state = int(event.state)
+        except (TypeError, ValueError):
+            state = 0
+        hotkey = widgets.hotkey_from_event(event.keysym,
+                                           getattr(event, "char", ""), state)
+        if hotkey is None or not self._valid_hotkey(hotkey):
+            self._recorder_hint = RECORDER_HINT
+            if self.recorder_hint_label is not None:
+                self.recorder_hint_label.configure(text=RECORDER_HINT)
+            return "break"
+        self.hotkey_var.set(hotkey)
+        self._stop_recording()
+        return "break"
+
+    @staticmethod
+    def _valid_hotkey(hotkey):
+        """The REAL parser settings.py uses (keyboard/__init__.py:328)."""
+        try:
+            keyboard.parse_hotkey(hotkey)
+        except ValueError:
+            return False
+        return True
+
+    def _refresh_recorder_ui(self):
+        """Draw the recorder field: armed, the keycaps, or the placeholder."""
+        self._assert_main_thread()
+        if self.recorder_body is None or not self.form_open:
+            return
+        self._clear(self.recorder_body)
+        hotkey = self.hotkey_var.get().strip()
+        self.recorder_body.grid_columnconfigure(0, weight=1)
+        if self.recording:
+            created = ctk.CTkLabel(
+                self.recorder_body, text="\u25cf  " + RECORDER_ARMED,
+                anchor="w", font=ui_theme.font(12), text_color=ui_theme.BAD)
+            created.grid(row=0, column=0, sticky="w")
+            self.recorder_placeholder = None
+        elif hotkey and self.hotkey_mode == "record":
+            created = widgets.keycaps(self.recorder_body, hotkey)
+            created.grid(row=0, column=0, sticky="w")
+            self.recorder_placeholder = None
+        else:
+            created = ctk.CTkLabel(
+                self.recorder_body, text=RECORDER_IDLE, anchor="w",
+                font=ui_theme.font(12), text_color=ui_theme.FAINT)
+            created.grid(row=0, column=0, sticky="w")
+            self.recorder_placeholder = created
+        # Bind only the new contents: the body itself was bound at build, so a
+        # record/cancel cycle does not stack a second copy of the same binding.
+        self._bind_recorder_clicks(created)
+        if hotkey:
+            self.recorder_clear_button.grid()
+        else:
+            self.recorder_clear_button.grid_remove()
+
+    def clear_hotkey_clicked(self):
+        """The Clear link: empty the hotkey; Save disables until one is set."""
+        self._assert_main_thread()
+        self._stop_recording()
+        self.touched["hotkey"] = True
+        self.hotkey_var.set("")
+        self._refresh_recorder_ui()
+
+    def type_instead_clicked(self):
+        """The 'Type it instead' link: a text entry for keys Tk cannot name."""
+        self._assert_main_thread()
+        self._stop_recording()
+        self.hotkey_mode = "type"
+        self._paint_editor()
+
+    def record_instead_clicked(self):
+        """Back from the text entry to the recorder field."""
+        self._assert_main_thread()
+        self._stop_recording()
+        self.hotkey_mode = "record"
+        self._paint_editor()
+
+    def step_cooldown(self, delta):
+        """The stepper's +/-: 0.5 s per click, clamped to the design's 0-60 s."""
+        self._assert_main_thread()
+        try:
+            value = float(self.cooldown_var.get().strip())
+        except ValueError:
+            return                       # a typed non-number: leave it for the
+        if not math.isfinite(value):     # field's own error line
+            return
+        value = round(min(COOLDOWN_MAX, max(0.0, value + delta)), 1)
+        self.cooldown_var.set(f"{value:g}")
+
     def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True):
         """Save + restart on a worker thread: stopping a run may take 2 s.
 
@@ -1126,6 +1695,7 @@ class StatusWindow:
         not discard an unrelated draft that is open at the same time.
         """
         self._assert_main_thread()
+        self._stop_recording()
         new_settings = settings.Settings(commands=commands,
                                          version=state["version"],
                                          mic_device=(state["mic_device"]
@@ -1178,10 +1748,11 @@ class StatusWindow:
             self._poll_job = None
         if self._closed or self.tabs is None:
             return
-        if self.form_open:
-            self._update_form()
         if self.current_tab != COMMANDS_TAB:
             return
+        # The cards' skipped-word warning appears as soon as the model is known
+        # (_render_editor is keyed, so this repaints only on that transition).
+        self._paint_editor()
         if self.controller.editor_state()["errors"]:
             return                         # no model load will ever start
         if self.controller.model is None and self.controller.model_error is None:
```

## Gate 1 decision (Architect)

APPROVE — the recorder test may map its own off-screen overrideredirect root, under the limits below.

AMENDED SCOPE: item.md for v2-03-commands-ui stands in full (DESIGN 1-4, SCOPE, TESTS, OUT OF SCOPE, FORBIDDEN PATHS, RULES), with these changes only:
1. Recorder tests exception to "root withdrawn":
   - Only `tests/test_commands_recorder.py` may map its own CTk root.
   - That root is `overrideredirect(True)`, 1×1, at +32000+32000, with no taskbar or Alt-Tab entry, and it calls `focus_force()`.
   - A module-scoped fixture creates the root, then withdraws and destroys it in `finally`.
   - After `focus_force()` + `update()`, the test asserts that `focus_get()` is not None. If focus is not taken, the test fails with a clear message. It does not skip.
   - Every other test module keeps the withdrawn root.
2. Cooldown cap 0–60 s is a window rule only. `settings.py` stays unchanged. A stored value above 60 shows the field error and disables Save until the user fixes it. The file is never rewritten silently.
3. A stored `min_confidence` below 0.50 must not change silently on Edit. Show a line in `warn`, for example "Stored 42% raised to 50% on save". Test it.

Builder notes (not scope changes):
- When recording starts, move focus to the recorder field, which is not a text widget. The `<KeyPress>` handler returns `"break"`, so no key reaches the phrase entry or the "Type it instead" entry.
- Unbind on every exit path: Esc, a captured key, Clear, Cancel, Save, a tab switch, window hide or close, and the listener apply. Test that a KeyPress after each of Esc, Cancel and a tab switch leaves the hotkey unchanged.
- Map printable keys from `ev.char` and named keys from the measured keysym table. An unmappable key (for example `exclam`) leaves the value unchanged and shows the hint.
- Assert `keyboard._hotkeys == {}` and that `keyboard._listener.listening` is falsy after every recording. Cite `keyboard/__init__.py` lines for these private names.
- Drive the slider "%" label from the variable trace, not from `command=`.
- `widgets.keycaps` behaviour stays as test_activity.py:635 pins it.
- Report the three updated wording assertions (test_commands_editor.py:199, editor_helpers.py:109-115, test_ui_shell.py:264) in the result as old text → new text.
- Lessons proposed (Tk focus/KeyPress, win32 state bits, CTkSlider set/clamp): accepted for the lessons file. The Architect writes them; the builder does not.

Recommendation: Start the builder on this plan now. Watch the recorder test's focus-steal in the gate-2 review.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L48 A mutation prints that it APPLIED before its test result is read (a CRLF mismatch silently skipped one). The
  Architect cannot screenshot CTk off-screen (PrintWindow shows stale/white canvases) or on a locked screen. (spot v1-02)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)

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