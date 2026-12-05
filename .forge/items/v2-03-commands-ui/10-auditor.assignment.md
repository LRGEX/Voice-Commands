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

## Builder diff (1d318593e8cc8625792c09f5870a76482db870c6..a7762377656968eb76baf291f059d36591dd866a)

```
diff --git a/tests/editor_helpers.py b/tests/editor_helpers.py
index ede5a7b..0bbf30e 100644
--- a/tests/editor_helpers.py
+++ b/tests/editor_helpers.py
@@ -170,8 +170,9 @@ def row_texts(window):
 
 
 def states(window):
-    """Every row's (edit, delete) button state."""
-    return [(row["edit"].cget("state"), row["delete"].cget("state"))
+    """Every row's (edit, delete) button state; None while a card asks Delete."""
+    return [((row["edit"].cget("state") if "edit" in row else None),
+             (row["delete"].cget("state") if "delete" in row else None))
             for row in window.editor_rows]
 
 
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index 464965f..43fd172 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -262,6 +262,35 @@ def test_edit_takes_the_cards_place_and_keeps_the_order(tmp_path, model, windows
         controller.exit()
 
 
+def test_the_card_phrase_is_truncated_only_past_the_cards_width(tmp_path, model,
+                                                                windows):
+    """The design's .cmd .phrase ellipsizes on OVERFLOW, not at 24 characters.
+
+    Tk has no text-overflow, so the card uses its own, wider limit; the Recent
+    tab's 24-character rule must not cut a 25-character command phrase.
+    """
+    window_module = app_helpers.tray_module("window")
+    limit = window_module.CARD_PHRASE_MAX
+    assert limit > len("the weather is nice today"), limit
+    long_phrase = ("the weather is nice today so clip that moment for me "
+                   "please right now")
+    assert len(long_phrase) > limit, len(long_phrase)
+    path = write_settings(tmp_path / "phrases.json", TWO_COMMANDS + [
+        {"phrase": long_phrase, "hotkey": "ctrl+f2",
+         "min_confidence": 0.9, "cooldown_sec": 3}])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert window.editor_rows[1]["phrase"].cget("text") == \
+            "\u201cthe weather is nice today\u201d"
+        shown = window.editor_rows[2]["phrase"].cget("text")
+        assert shown == "\u201c" + long_phrase[:limit - 1] + "\u2026\u201d"
+    finally:
+        controller.exit()
+
+
 # ---- the slider and the stepper -----------------------------------------
 
 def test_the_slider_and_stepper_hold_the_designs_bounds(tmp_path, model, windows):
@@ -314,6 +343,42 @@ def test_the_slider_and_stepper_hold_the_designs_bounds(tmp_path, model, windows
         controller.exit()
 
 
+def test_a_stored_cooldown_above_the_cap_is_an_error_on_open(tmp_path, model,
+                                                             windows):
+    """Gate 1 note 2: a stored 90 s cooldown shows the field error at once.
+
+    The window's 0-60 s cap is a window rule (settings.py keeps its 0-or-more
+    rule), so a file the window cannot show must be reported up front -- not
+    only after the field is touched -- and never rewritten silently.
+    """
+    window_module = app_helpers.tray_module("window")
+    tokens = app_helpers.tray_module("ui_theme")
+    commands = [dict(ONE_COMMAND[0], cooldown_sec=90)]
+    path = write_settings(tmp_path / "hot.json", commands)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.edit_command_clicked(0)
+        editor_helpers.require_form(window)
+
+        assert window.cooldown_var.get() == "90"
+        assert window.cooldown_problem_label.cget("text") == \
+            window_module.COOLDOWN_EXTRA
+        assert window.cooldown_problem_label.cget("text_color") == tokens.BAD
+        assert window.form_save_button.cget("state") == "disabled"
+        assert written(path)["commands"][0]["cooldown_sec"] == 90
+
+        window.cooldown_var.set("60")             # the user fixes it
+        assert window.cooldown_problem_label.cget("text") == \
+            window_module.COOLDOWN_HELP
+        assert window.form_save_button.cget("state") == "normal"
+        assert written(path)["commands"][0]["cooldown_sec"] == 90
+    finally:
+        controller.exit()
+
+
 def test_a_stored_confidence_below_half_is_raised_with_a_warning(tmp_path, model,
                                                                 windows):
     """A stored 42 % cannot sit on a 50-100 slider: say so, never silently."""
diff --git a/tests/test_commands_recorder.py b/tests/test_commands_recorder.py
index 14f45ac..4997068 100644
--- a/tests/test_commands_recorder.py
+++ b/tests/test_commands_recorder.py
@@ -169,6 +169,56 @@ def test_the_recorder_maps_letters_function_keys_and_modifiers(recorder):
         no_hook_installed()
 
 
+def test_space_is_recorded_as_the_named_key(recorder):
+    """A real Space press carries keysym 'space' AND char ' ' (measured).
+
+    The `keyboard` name is 'space', never the character ' ': the recorder must
+    show a Space keycap and must never store a binary-looking " " hotkey.
+    """
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    widgets = app_helpers.tray_module("widgets")
+    for state, expected, caps in ((0, "space", ["Space"]),
+                                  (CTRL, "ctrl+space", ["Ctrl", "Space"]),
+                                  (ALT, "alt+space", ["Alt", "Space"])):
+        arm(window)
+        press(root, "space", state)
+        assert window.hotkey_var.get() == expected
+        keyboard.parse_hotkey(expected)
+        assert widgets.keycap_texts(
+            window.recorder_body.winfo_children()[0]) == caps
+        no_hook_installed()
+
+
+def test_clear_hide_and_save_each_disarm_the_recorder(recorder):
+    """Every exit path unbinds: the Clear link, Save's apply and hide()."""
+    window, root = recorder
+    editor_helpers.require_recorder(window)
+    window.phrase_var.set("clip the kitchen")
+    window.hotkey_var.set("alt+m")
+
+    arm(window)
+    window.clear_hotkey_clicked()
+    assert window.recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
+    assert window.hotkey_var.get() == ""
+    assert window.form_save_button.cget("state") == "disabled"
+
+    window.hotkey_var.set("alt+m")
+    arm(window)
+    assert editor_helpers.save_form(window, window.controller) == ""
+    assert window.recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
+
+    window.add_command_clicked()
+    arm(window)
+    window.hide()
+    assert window.recording is False
+    assert window.root.bind("<KeyPress>") in ("", None)
+    root.deiconify()                           # the module root stays mapped
+    no_hook_installed()
+
+
 def test_escape_cancels_and_keeps_the_old_hotkey(recorder):
     """Esc disarms the recorder without touching the value."""
     window, root = recorder
diff --git a/widgets.py b/widgets.py
index ce75689..76b12dc 100644
--- a/widgets.py
+++ b/widgets.py
@@ -110,17 +110,19 @@ def is_modifier_key(keysym):
 def key_name(keysym, char):
     """The `keyboard` name for one Tk KeyPress, or None if it cannot be named.
 
-    Printable keys come from `ev.char` when Tk set it (measured: a punctuation
-    key reports keysym 'minus' with char '-'), and from a single-character
-    keysym otherwise (a generated KeyPress has an empty char, and Shift+K
-    reports keysym 'K'). Named keys use the table above.
+    A named key wins over `ev.char`: a real Space press carries keysym 'space'
+    AND char ' ' (measured), and its `keyboard` name is 'space', never ' '.
+    Printable keys then come from `ev.char` when Tk set it (measured: a
+    punctuation key reports keysym 'minus' with char '-'), and from a
+    single-character keysym otherwise (a generated KeyPress has an empty char,
+    and Shift+K reports keysym 'K').
     """
+    if keysym in NAMED_KEYSYMS:
+        return NAMED_KEYSYMS[keysym]
     if char and len(char) == 1 and char.isprintable():
         return char.lower() if char.isascii() and char.isalpha() else char
     if len(keysym) == 1 and keysym.isprintable():
         return keysym.lower() if keysym.isalpha() else keysym
-    if keysym in NAMED_KEYSYMS:
-        return NAMED_KEYSYMS[keysym]
     lower = keysym.lower()
     if len(lower) > 1 and lower[0] == "f" and lower[1:].isdigit():
         if 1 <= int(lower[1:]) <= 12:
diff --git a/window.py b/window.py
index 5cde57c..2b945b4 100644
--- a/window.py
+++ b/window.py
@@ -140,6 +140,10 @@ COOLDOWN_HELP = "seconds"
 COOLDOWN_EXTRA = "must be 60 seconds or less"
 COOLDOWN_MAX = 60.0
 COOLDOWN_STEP = 0.5
+# Tk has no CSS text-overflow: in the 480 px window a card line fits ~44
+# characters at FONT 14 bold, so the card ellipsizes past that (design .cmd
+# .phrase :146 ellipsizes ON OVERFLOW). The Recent tab keeps its own limit.
+CARD_PHRASE_MAX = 44
 RECORDER_IDLE = "Click, then press the keys"
 RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
 RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
@@ -979,7 +983,8 @@ class StatusWindow:
         card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
         card.grid_columnconfigure(0, weight=1)
         phrase = ctk.CTkLabel(
-            card, text="\u201c" + self._ellipsis(command.phrase) + "\u201d",
+            card, text="\u201c" + self._ellipsis(command.phrase,
+                                                CARD_PHRASE_MAX) + "\u201d",
             anchor="w", font=ui_theme.font(14, "bold"),
             text_color=ui_theme.TEXT)
         phrase.grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
@@ -1322,9 +1327,17 @@ class StatusWindow:
             ok_text=PHRASE_KNOWN if command.phrase else "", help_text=PHRASE_HELP)
         self._set_field_message(
             self.hotkey_problem_label, " ".join(by_field["hotkey"]), "hotkey")
-        self._set_field_message(
-            self.cooldown_problem_label, " ".join(by_field["cooldown_sec"]),
-            "cooldown_sec", help_text=COOLDOWN_HELP)
+        cooldown_problem = " ".join(by_field["cooldown_sec"])
+        if extra and not self.touched.get("cooldown_sec"):
+            # Gate 1 note 2: a STORED value above the window's cap is an error
+            # at once, not only once the field is touched; the file is never
+            # rewritten for it (settings.py keeps its own 0-or-more rule).
+            self.cooldown_problem_label.configure(text=cooldown_problem,
+                                                 text_color=ui_theme.BAD)
+        else:
+            self._set_field_message(self.cooldown_problem_label,
+                                    cooldown_problem, "cooldown_sec",
+                                    help_text=COOLDOWN_HELP)
         confidence_problem = " ".join(by_field["min_confidence"])
         self._set_field_message(
             self.confidence_problem_label, confidence_problem, "min_confidence",
@@ -2301,7 +2314,7 @@ class StatusWindow:
 
     @staticmethod
     def _ellipsis(text, limit=RECENT_PHRASE_MAX):
-        """The design's text-overflow: ellipsis for a Recent phrase."""
+        """The design's text-overflow: ellipsis for one line of text."""
         text = str(text)
         return text if len(text) <= limit else text[:limit - 1] + "\u2026"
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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