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

ITEM: v3-35-copy-help-icons — plain, consistent copy; drawn icons with text labels; card-local test errors; a help link; a low-confidence row that leads to the fix (Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 2, 3, 7)
SYMPTOM (Impeccable critique 2026-12-12):
F18 (P2) Command card actions mix a glyph "✎" and an emoji "🗑" (Segoe emoji fallback, other weight) with a text "Test";
   all muted, no labels or tooltips (window.py ~2120-2142).
F22 (P2) A Recent "Low confidence" row shows "84%" but not the command's threshold, and offers no way to fix it.
F24 (P2) Card meta jargon and spacing: "90% min", "Auto-refire: 3s silence" vs "3 s cooldown".
F25 (P2) Notice constants start in lower case (THEME_NOT_SAVED, SETTINGS_EXPORTED, MIC_REFRESHED, PAUSE_*, SOUND_* …).
F26 (P2) An action Test failure shows raw "action: <exception>" in the tab notice below all cards, far from the card.
F27 (P2) No help or "how it works" anywhere.
F28 (P2) The header master switch has no label; "Listening" appears only as the title when on.
F29 (P3) Sound subtitle says "A short click", but the cue is a two-note chime.
F34 (P3) The mic refresh "↻" is icon-only with no tooltip.
EXPECTED (match the mockup copy):
1. Card actions: drawn line icons (one stroke weight, rendered like icons.py renders the mark: PIL -> CTkImage, light
   and dark variants) WITH text labels: "Edit", "Delete" (and the existing Test, which v3-37 turns into "Test voice";
   keep its current behaviour here). Delete hover uses BAD_TEXT. No emoji or unicode glyphs as icons anywhere in the
   window (refresh, chevrons, card actions) (F18, F34: the refresh button gets an icon + a tooltip "Refresh the
   microphone list").
2. A small reusable tooltip (hover ~500 ms delay, Toplevel overrideredirect, theme colours, hides on leave/click/window
   hide) used for icon-only controls (F34) — must never steal focus.
3. Recent low-confidence row: chip text "84% · needs 90%" (that command's threshold); clicking the row opens that
   command's editor on the Commands tab (F22). Rows for deleted commands show the chip without the link.
4. Card meta: "fires at 90%+" and "3 s cooldown"; badges "Only in Wow.exe", "Repeats after 3 s silence"; one spacing
   style ("3 s") everywhere (F24).
5. Every user-facing message constant starts with a capital letter (sentence case) (F25).
6. An action Test failure shows a plain message ("Could not start <target>: file not found" style) in a label under THAT
   card; the raw exception goes to error_log (v3-30) (F26).
7. Commands tab lead line under the header: "Only these phrases are recognised. Any other speech, in any language, is
   ignored." About gains a row "Help — How it works and FAQ" with a link "Open on GitHub" to the repo README
   (https://github.com/LRGEX/Voice-Commands#readme), opened with the default browser (F27).
8. Header switch carries the visible label "Listening" (left of the track) in both states (F28).
9. Sound subtitle: "A short chime when a command fires" (F29).
GUARDS: no change to icons.py's existing mark/tray drawing or the V -> bars animation (user I66) — new action icons go in
  a NEW function or module; v3-31..v3-34 behaviour unchanged (incl. keyboard focus rings on the new buttons); recognition
  logic frozen. A new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, widgets.py, a new small icon module (e.g. ui_icons.py) if needed, controller.py (only to carry the
  per-command test error to the window, if needed), self_test.py + tests/test_packaging.py (registration only, L63),
  tests/test_v36_copy_icons.py (new). Existing tests only where they pin old copy. Do NOT touch icons.py, listener.py,
  settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

## Builder diff (cdee0206762b63869d3af72c7b91374a86c481d5..df623fda116fa687d5a4b4a2ccc7c946218d10b9)

```
diff --git a/controller.py b/controller.py
index e18ae72..5ea41d1 100644
--- a/controller.py
+++ b/controller.py
@@ -34,6 +34,7 @@ import time
 
 import actions
 import autostart
+import error_log
 import global_hotkey
 import settings
 import sounds
@@ -49,6 +50,13 @@ DISPATCH_THREAD = "vcv-dispatch"
 MODEL_THREAD = "vcv-model"
 SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
 ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
+# v3-35 (F26): a Test failure is explained in a PLAIN sentence under the card
+# that owns it; the raw exception goes to error_log (v3-30) and nowhere else.
+ACTION_TEST_FILE_NOT_FOUND = "Could not start {name}: file not found"
+ACTION_TEST_REFUSED = "Could not start {name}: Windows refused to run it"
+ACTION_TEST_REFUSED_ACTION = "Could not run the action: Windows refused it"
+ACTION_TEST_INVALID = "Could not run the action: the saved value is not valid"
+ACTION_TEST_FAILED = "Could not run the action (details are in the log)"
 RECONNECT_THREAD = "vcv-reconnect"       # the ONE microphone auto-reconnect poll
 UPDATE_THREAD = "vcv-update"             # the ONE update check/download/install
 UPDATE_POLL_THREAD = "vcv-update-poll"   # the periodic release check (v3-27)
@@ -74,6 +82,28 @@ def build_listener(config, events, stop_event, model=None):
                     stop_event=stop_event)
 
 
+def action_test_message(command, exc):
+    """The plain sentence a Test failure shows under its card (v3-35, F26).
+
+    The exception's own text never reaches the window: it names internals and
+    it is not a sentence a user can act on. A launch action names the file it
+    could not start; everything else stays general. The raw cause goes to
+    error_log.log_exception by the caller.
+    """
+    if command.action_type == actions.ACTION_LAUNCH:
+        name = (os.path.basename(str(command.action_value or ""))
+                or str(command.action_value or ""))
+        if isinstance(exc, FileNotFoundError):
+            return ACTION_TEST_FILE_NOT_FOUND.format(name=name)
+        if isinstance(exc, OSError):
+            return ACTION_TEST_REFUSED.format(name=name)
+    if isinstance(exc, ValueError):
+        return ACTION_TEST_INVALID
+    if isinstance(exc, OSError):
+        return ACTION_TEST_REFUSED_ACTION
+    return ACTION_TEST_FAILED
+
+
 def _command_rows(commands):
     """The window's plain-data copy of the commands, one dict per command."""
     return tuple({"phrase": command.phrase, "hotkey": command.hotkey,
@@ -213,6 +243,7 @@ class AppController:
         # text its vcv-action-test thread wrote (read and cleared by the cards).
         self._action_runner = action_runner
         self.action_test_error = None
+        self.action_test_phrase = None   # the card the sentence belongs to
         # The global pause/resume hotkey (v3-12): its OWN lock, never taken
         # while holding _toggle_lock or _run_lock -- stopping the registration
         # joins the `vcv-hotkey` thread, which reaches this controller through
@@ -1628,6 +1659,7 @@ class AppController:
         if self._closed:
             return
         self.action_test_error = None
+        self.action_test_phrase = None
         runner = self._action_runner
         if runner is None:
             runner = lambda command: actions.execute(command)
@@ -1639,7 +1671,9 @@ class AppController:
         try:
             runner(command)
         except Exception as exc:              # noqa: BLE001 - never on Tk's thread
-            self.action_test_error = f"action: {exc}"
+            error_log.log_exception("action test")   # the raw cause (v3-30)
+            self.action_test_error = action_test_message(command, exc)
+            self.action_test_phrase = command.phrase
             self._notify()
 
     def _remember(self, phrase, hotkey, confidence, outcome, action_type="hotkey",
diff --git a/self_test.py b/self_test.py
index 3e9cf30..23b9935 100644
--- a/self_test.py
+++ b/self_test.py
@@ -64,7 +64,7 @@ def _check_imports():
              "foreground_app", "global_hotkey", "actions",
              "instance_lock", "autostart", "keyboard", "quit_request",
              "error_log", "show_request",
-             "version", "icons", "ui_theme", "sounds", "updater")
+             "version", "icons", "ui_icons", "ui_theme", "sounds", "updater")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
diff --git a/tests/test_actions_core.py b/tests/test_actions_core.py
index 6864efc..97d1868 100644
--- a/tests/test_actions_core.py
+++ b/tests/test_actions_core.py
@@ -534,6 +534,10 @@ def test_test_command_reports_a_failure(tmp_path):
                                         action_type="url",
                                         action_value="https://example.com"))
         assert app_helpers.wait_until(lambda: controller.action_test_error)
-        assert "no browser here" in controller.action_test_error
+        # v3-35 (F26): a plain sentence for the card, never the raw error text.
+        assert controller.action_test_error == \
+            controller_module.ACTION_TEST_REFUSED_ACTION
+        assert controller.action_test_phrase == "open the site"
+        assert "no browser here" not in controller.action_test_error
     finally:
         app_helpers.close_controller(controller)
diff --git a/tests/test_actions_ui.py b/tests/test_actions_ui.py
index 39fa7c8..d0b27fd 100644
--- a/tests/test_actions_ui.py
+++ b/tests/test_actions_ui.py
@@ -317,7 +317,7 @@ def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
 
 def test_a_failed_test_names_itself_and_clears_on_the_next_test(
         tmp_path, model, windows):
-    """A raising runner shows its error on the notice line, non-blockingly."""
+    """A raising runner shows a plain sentence under THAT card, non-blockingly."""
     path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
     failures = []
 
@@ -335,15 +335,20 @@ def test_a_failed_test_names_itself_and_clears_on_the_next_test(
 
         def painted_failure():
             window.drain()
-            return "the media key was refused" in \
-                window.editor_notice_label.cget("text")
+            label = window.editor_rows[0].get("test_error")
+            return label is not None and label.cget("text") != ""
 
         assert app_helpers.wait_until(painted_failure, timeout=5.0), \
             window.editor_notice_label.cget("text")
+        shown = window.editor_rows[0]["test_error"].cget("text")
+        assert shown == app_helpers.tray_module("controller").ACTION_TEST_FAILED, shown
+        # the raw exception belongs to error_log, never to the window (F26)
+        assert "the media key was refused" not in shown
+        assert window.editor_notice_label.cget("text") == ""
 
         controller._action_runner = lambda command: None
         window.editor_rows[0]["test_button"].invoke()
-        assert window.editor_notice_label.cget("text") == ""
+        assert window.editor_rows[0]["test_error"].cget("text") == ""
         assert failures == [True]
     finally:
         app_helpers.close_controller(controller)
diff --git a/tests/test_activity.py b/tests/test_activity.py
index e3bea87..727e2ad 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -548,42 +548,53 @@ def test_the_age_hint_wording(seconds, text):
 
 # ---- the Recent card -----------------------------------------------------
 
-def test_the_recent_chips_name_the_outcome_and_its_colour(controller, windows):
+def test_the_recent_chips_name_the_outcome_and_its_colour(tmp_path, model,
+                                                          windows):
     """fired -> ok "Pressed Alt+C", cooldown -> warn, low confidence -> bad."""
     ui_theme = app_helpers.tray_module("ui_theme")
+    # v3-35 (F22): the low-confidence chip names the command's own threshold, so
+    # the controller must hold the settings (the real app loaded them to run).
+    path = write_settings(tmp_path / "chips.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    controller.ensure_settings_ready()
     window = windows(controller)
-    moment = time.time()
-    with controller._run_lock:
-        # Oldest first, as the controller appends them.
-        controller.history.extend([
-            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
-             "confidence": 0.4, "outcome": "ignored: low-confidence"},
-            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
-             "confidence": 1.0, "outcome": "ignored: cooldown"},
-            {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
-             "confidence": 1.0, "outcome": "fired"},
-        ])
-    window.drain()
+    try:
+        moment = time.time()
+        with controller._run_lock:
+            # Oldest first, as the controller appends them.
+            controller.history.extend([
+                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+                 "confidence": 0.4, "outcome": "ignored: low-confidence"},
+                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+                 "confidence": 1.0, "outcome": "ignored: cooldown"},
+                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+                 "confidence": 1.0, "outcome": "fired"},
+            ])
+        window.drain()
 
-    rows = window.recent_rows
-    assert len(rows) == 3, rows
-    assert [row["chip"].canvas.itemcget("chip_text", "text")
-            for row in rows] == [
-        "Pressed Alt+C", "Cooldown", "Low confidence"]
-    assert [row["confidence"].cget("text") for row in rows] == ["100%", "100%", "40%"]
-    # v3-03: the chip is ONE Tk canvas (`widgets.Chip`) instead of a CTkLabel,
-    # so the SAME two tokens are asserted on its drawn item fills.
-    mode = 0 if ctk.get_appearance_mode() == "Light" else 1
-    for row, token in zip(rows, ("ok", "warn", "bad")):
-        canvas = row["chip"].canvas
-        assert canvas.itemcget("inner_parts", "fill") == ui_theme.CHIP_BG[token][mode]
-        assert canvas.itemcget("chip_text", "fill") == \
-            ui_theme.TEXT_TOKENS[token][mode]
-    # An ignored row's phrase is muted, a fired one is normal text (the plain
-    # Tk label reports its RESOLVED colour, v3-03).
-    assert rows[0]["phrase"].cget("fg") == ui_theme.TEXT[mode]
-    assert rows[1]["phrase"].cget("fg") == ui_theme.MUTED[mode]
-    assert rows[2]["phrase"].cget("fg") == ui_theme.MUTED[mode]
+        rows = window.recent_rows
+        assert len(rows) == 3, rows
+        assert [row["chip"].canvas.itemcget("chip_text", "text")
+                for row in rows] == [
+            "Pressed Alt+C", "Cooldown", "40% \u00b7 needs 90%"]
+        assert [row["confidence"].cget("text") for row in rows] == [
+            "100%", "100%", "40%"]
+        # v3-03: the chip is ONE Tk canvas (`widgets.Chip`) instead of a
+        # CTkLabel, so the SAME two tokens are asserted on its drawn item fills.
+        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
+        for row, token in zip(rows, ("ok", "warn", "bad")):
+            canvas = row["chip"].canvas
+            assert canvas.itemcget("inner_parts", "fill") == \
+                ui_theme.CHIP_BG[token][mode]
+            assert canvas.itemcget("chip_text", "fill") == \
+                ui_theme.TEXT_TOKENS[token][mode]
+        # An ignored row's phrase is muted, a fired one is normal text (the plain
+        # Tk label reports its RESOLVED colour, v3-03).
+        assert rows[0]["phrase"].cget("fg") == ui_theme.TEXT[mode]
+        assert rows[1]["phrase"].cget("fg") == ui_theme.MUTED[mode]
+        assert rows[2]["phrase"].cget("fg") == ui_theme.MUTED[mode]
+    finally:
+        app_helpers.close_controller(controller)
 
 
 def test_clear_empties_the_recent_card(controller, windows):
diff --git a/tests/test_app_filter_ui.py b/tests/test_app_filter_ui.py
index 8c031b7..9dd1678 100644
--- a/tests/test_app_filter_ui.py
+++ b/tests/test_app_filter_ui.py
@@ -131,7 +131,7 @@ def test_edit_and_save_keeps_apps_APPFILTER_UI_REG(tmp_path, model, windows):
 # ---- the card badge --------------------------------------------------------
 
 def test_the_command_card_shows_the_app_filter_label(tmp_path, model, windows):
-    """A command with apps shows a muted "Only in: A, B" line on its card."""
+    """A command with apps shows a muted "Only in A, B" line on its card."""
     tokens = app_helpers.tray_module("ui_theme")
     path = app_helpers.write_settings(tmp_path / "settings.json", [
         {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
@@ -144,7 +144,7 @@ def test_the_command_card_shows_the_app_filter_label(tmp_path, model, windows):
         row = window.editor_rows[0]
         badge = row.get("apps")
         assert badge is not None, "the card shows no app-filter label"
-        assert badge.cget("text") == "Only in: Wow.exe, Discord.exe"
+        assert badge.cget("text") == "Only in Wow.exe, Discord.exe"
         assert badge.cget("text_color") == tokens.MUTED
         info = badge.grid_info()
         assert int(info["row"]) == 2
@@ -197,7 +197,7 @@ def test_the_app_filter_label_and_the_skip_line_share_the_card(tmp_path, model,
             row["warn"]._apply_widget_scaling(0),
             row["warn"]._apply_widget_scaling(10))
         assert "Skipped" in row["warn"].cget("text")
-        assert badge_texts(row["card"]) == ["Only in: Wow.exe"]
+        assert badge_texts(row["card"]) == ["Only in Wow.exe"]
     finally:
         app_helpers.close_controller(controller)
 
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index b2363d0..1198130 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -83,7 +83,7 @@ def widgets_module():
 # ---- the cards -----------------------------------------------------------
 
 def test_the_cards_show_the_phrase_keycaps_and_meta(tmp_path, model, windows):
-    """Two commands: a quoted phrase, keycaps, "90% min" and "3 s cooldown"."""
+    """Two commands: a quoted phrase, keycaps, "fires at 90%+" and "3 s cooldown"."""
     path = write_settings(tmp_path / "two.json", TWO_COMMANDS)
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
@@ -95,7 +95,7 @@ def test_the_cards_show_the_phrase_keycaps_and_meta(tmp_path, model, windows):
         first, second = window.editor_rows
         assert first["phrase"].cget("text") == "\u201cdiscord clip that\u201d"
         assert widgets_module().keycap_texts(first["keys"]) == ["Alt", "C"]
-        assert first["confidence"].cget("text") == "90% min"
+        assert first["confidence"].cget("text") == "fires at 90%+"
         assert first["cooldown"].cget("text") == "3 s cooldown"
         assert widgets_module().keycap_texts(second["keys"]) == ["Ctrl", "F1"]
         assert first["warn"] is None
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 1f582f9..29984a5 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -317,7 +317,7 @@ def test_save_stays_disabled_while_the_model_cannot_be_loaded(tmp_path, windows)
 
         editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
         message = window.phrase_problem_label.cget("text")
-        assert "the model could not be loaded" in message
+        assert "The model could not be loaded" in message
         assert window.form_save_button.cget("state") == "disabled"
         assert written(path)["commands"] == ONE_COMMAND
     finally:
@@ -658,7 +658,7 @@ def test_a_failed_model_load_is_retried_without_a_restart(tmp_path, model, windo
         window.check_model()
         assert controller.model is None and controller.model_error
         editor_helpers.add_command(window, EDITOR_PHRASE, "ctrl+f1")
-        assert "the model could not be loaded" in \
+        assert "The model could not be loaded" in \
             window.phrase_problem_label.cget("text")
         assert window.form_save_button.cget("state") == "disabled"
 
diff --git a/tests/test_commands_v33_ui.py b/tests/test_commands_v33_ui.py
index 6b8797d..1625368 100644
--- a/tests/test_commands_v33_ui.py
+++ b/tests/test_commands_v33_ui.py
@@ -139,7 +139,7 @@ def test_cards_show_alias_and_refire_badges_only_when_set(window):
     editor_helpers.open_commands(window)
     card = row_for(window, 0)
     assert card["aliases"].cget("text") == 'Also: "clip that"'
-    assert card["refire"].cget("text") == "Auto-refire: 1.5s silence"
+    assert card["refire"].cget("text") == "Repeats after 1.5 s silence"
 
     load_commands(controller, window, path, [COMMAND])
     card = row_for(window, 0)
diff --git a/tests/test_import_export_settings.py b/tests/test_import_export_settings.py
index 2435235..f6dbbcc 100644
--- a/tests/test_import_export_settings.py
+++ b/tests/test_import_export_settings.py
@@ -411,7 +411,7 @@ def test_ui_a_valid_import_is_applied_and_announced(ui, tmp_path):
     window.import_settings_clicked()
     wait_for_transfer(window)
 
-    assert window.settings_notice_label.cget("text") == "settings imported"
+    assert window.settings_notice_label.cget("text") == "Settings imported"
     assert window.sound_switch.get() == 0
     assert len(controller.editor_state()["commands"]) == 1
     saved = json.loads((folder / "settings.json").read_text(encoding="utf-8"))
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index c867dc1..af3f46e 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -541,7 +541,7 @@ def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, wind
         # global counter is 1 again whether or not the pair ran.
         assert window.mic_names == input_device_names()
         assert list(window.mic_menu.cget("values"))[0] == MIC_DEFAULT
-        assert window.mic_message == "microphones refreshed"
+        assert window.mic_message == "Microphones refreshed"
         assert controller.listening is True
         assert len(app_helpers.listener_threads()) == 1
     finally:
@@ -675,7 +675,7 @@ def test_refresh_terminates_and_reinitializes_portaudio_once(
         wait_for_refresh(window)
 
         assert counts == {"terminate": 1, "initialize": 1}
-        assert window.mic_message == "microphones refreshed"
+        assert window.mic_message == "Microphones refreshed"
     finally:
         app_helpers.close_controller(controller)
 
@@ -721,7 +721,7 @@ def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
 
         assert window.mic_menu.get() == name   # the pick survived the refresh
         assert written(path).get("mic_device") is None
-        assert window.mic_message == "microphones refreshed"
+        assert window.mic_message == "Microphones refreshed"
 
         pick(window, name)                     # the real pick applies it
         editor_helpers.wait_for_apply(window, controller)
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index bb5958c..9280607 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -20,13 +20,14 @@ PRODUCT_MODULES = ["app.py", "actions.py", "self_test.py", "tray.py", "window.py
                    "controller.py", "listener.py", "settings.py",
                    "foreground_app.py", "global_hotkey.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
-                   "version.py", "icons.py", "ui_theme.py", "sounds.py",
+                   "version.py", "icons.py", "ui_icons.py", "ui_theme.py",
+                   "sounds.py",
                    "updater.py", "error_log.py", "show_request.py"]
 LOCAL_MODULES = {"app", "actions", "autostart", "controller", "foreground_app", "global_hotkey",
                  "icons", "instance_lock", "listener", "model_locator",
                  "quit_request", "self_test", "settings", "sounds", "tray",
-                 "ui_theme", "updater", "version", "widgets", "window",
-                 "error_log", "show_request"}
+                 "ui_icons", "ui_theme", "updater", "version", "widgets",
+                 "window", "error_log", "show_request"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 4082ade..6dbe889 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -112,7 +112,7 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                           "appearance": "Appearance",
                           "pause_hotkey": "Pause hotkey"}
         assert subtitles == {"autostart": "Runs in the tray after you sign in",
-                             "sound": "A short click when a command fires",
+                             "sound": "A short chime when a command fires",
                              "appearance": "",
                              "pause_hotkey": "Toggle listening globally"}
     finally:
diff --git a/tests/test_v36_copy_icons.py b/tests/test_v36_copy_icons.py
new file mode 100644
index 0000000..7477850
--- /dev/null
+++ b/tests/test_v36_copy_icons.py
@@ -0,0 +1,262 @@
+"""v3.5 refine: plain consistent copy, drawn icons, a card-local test error and
+a help link (v3-35, Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34).
+
+F18 the card actions mixed a symbol glyph and a colour emoji with a text
+    "Test"; F24 the card meta said "90% min" / "Auto-refire: 3s silence";
+F25 message constants started in lower case; F26 a failed Test painted its raw
+    exception on the tab notice, far from the card; F27 nothing said how the
+    app works; F28 the master switch had no label; F29 the sound subtitle named
+    the wrong cue; F34 the refresh control was an icon-only glyph.
+F22 a low-confidence Recent row showed only its own "%" and was inert.
+
+Level B: the REAL StatusWindow on the ONE session root (tests/conftest.py
+`shared_root`, v3-18: no new Tcl interpreter) and a REAL AppController, with
+the injected `open_url` seam so no browser is opened and the injected action
+runner so no real action is fired. Tk is never mapped (L27).
+
+Everything this item ADDS is reached through `getattr` / `require(...)` here
+and `app_helpers.tray_module("ui_icons")`, which turns a missing module or
+attribute into a PLAIN assertion failure, so the pre-fix tree fails as an
+assertion, never as a load error (L18).
+"""
+
+import inspect
+import time
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import ui_theme
+
+PHRASE = "discord clip that"
+OTHER_PHRASE = "the weather is nice today"
+ONE_COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+               "cooldown_sec": 3, "apps": ["Wow.exe"],
+               "action_type": "hotkey", "action_value": "", "action_args": "",
+               "enabled": True, "aliases": [], "refire_on_silence": True,
+               "silence_delay_sec": 3.0}
+SECOND_COMMAND = {"phrase": OTHER_PHRASE, "hotkey": "ctrl+f1",
+                  "min_confidence": 0.9, "cooldown_sec": 3}
+COMMANDS_LEAD = ("Only these phrases are recognised. Any other speech, in any "
+                 "language, is ignored.")
+# Every glyph window.py used as an icon before this item (the measured fallback
+# set: absent from segoeui.ttf, present in the colour emoji font seguiemj.ttf).
+GLYPH_ICONS = "\u270e\U0001f5d1\u21bb\u25b8\u25be\u2713\u2715"
+MESSAGE_CONSTANTS = (
+    "CHECKING_MODEL", "MODEL_FAILED", "VOCABULARY_WARNING",
+    "THEME_NOT_SAVED", "THEME_BROKEN_SETTINGS", "THEME_SAVE_RUNNING",
+    "THEME_NOT_LOADED",
+    "SOUND_NOT_SAVED", "SOUND_BROKEN_SETTINGS", "SOUND_SAVE_RUNNING",
+    "SOUND_NOT_LOADED",
+    "PAUSE_NOT_SAVED", "PAUSE_BROKEN_SETTINGS", "PAUSE_SAVE_RUNNING",
+    "PAUSE_NOT_LOADED", "PAUSE_NOT_ACTIVE",
+    "SETTINGS_EXPORTED", "SETTINGS_IMPORTED", "SETTINGS_EXPORT_FAILED",
+    "SETTINGS_IMPORT_FAILED",
+    "MIC_REFRESHED", "MIC_UNREADABLE", "COOLDOWN_EXTRA",
+    "SOUND_SUBTITLE", "COMMANDS_LEAD")
+
+
+@pytest.fixture(scope="session")
+def copy_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
+
+
+@pytest.fixture
+def windows(copy_root):
+    with app_helpers.windows_on(copy_root) as build:
+        yield build
+
+
+def require(window, name):
+    """A window attribute this item adds, or a plain assertion (L18)."""
+    value = getattr(window, name, None)
+    if value is None:
+        pytest.fail(f"the window's {name} is not built yet", pytrace=False)
+    return value
+
+
+def settings_file(tmp_path, commands=None):
+    return app_helpers.write_settings(
+        tmp_path / "settings.json", commands or [ONE_COMMAND, SECOND_COMMAND])
+
+
+def test_V335_REG_copy_icons_help_and_local_test_error(tmp_path, model, windows):
+    """REGRESSION: V335_REG - drawn icons with labels, plain copy, help, F26."""
+    window_module = app_helpers.tray_module("window")
+    opened = []
+    controller = app_helpers.make_controller(settings_file(tmp_path), model)
+    window = windows(controller, open_url=opened.append)
+    try:
+        # ---- F18/F34: no glyph is used as an icon anywhere in the window
+        source = inspect.getsource(window_module)
+        assert [glyph for glyph in GLYPH_ICONS if glyph in source] == []
+
+        # ---- F28: the master switch carries its visible label
+        label = require(window, "listening_label")
+        assert label.cget("text") == "Listening"
+        assert int(label.grid_info()["row"]) == 0
+        assert int(label.grid_info()["column"]) == 2
+        assert int(window.listening_switch.grid_info()["column"]) == 3
+
+        # ---- F27: the Commands tab leads with the recognition rule
+        lead = require(window, "commands_lead_label")
+        assert lead.cget("text") == COMMANDS_LEAD
+        assert lead.cget("text_color") == ui_theme.MUTED
+
+        # ---- F18/F24: the card's actions and its plain meta line
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        first, second = window.editor_rows[:2]
+        assert first["edit"].cget("text") == "Edit"
+        assert first["delete"].cget("text") == "Delete"
+        assert first["test_button"].cget("text") == "Test"
+        for name in ("edit", "delete", "test_button"):
+            assert first[name].cget("image") is not None, name
+        assert first["confidence"].cget("text") == "fires at 90%+"
+        assert first["cooldown"].cget("text") == "3 s cooldown"
+        assert first["apps"].cget("text") == "Only in Wow.exe"
+        assert first["refire"].cget("text") == "Repeats after 3 s silence"
+        # F26: every card has its own error line, empty until a Test fails
+        error = first.get("test_error")
+        assert error is not None, "the card has no local Test error line"
+        assert error.cget("text") == ""
+        assert error.winfo_manager() == ""
+        # the Delete hover is the BAD TEXT token, on the label and the icon
+        hover = require(window, "_delete_hover")
+        hover(first["delete"], True)
+        assert first["delete"].cget("text_color") == ui_theme.BAD_TEXT
+        hover(first["delete"], False)
+        assert first["delete"].cget("text_color") == ui_theme.MUTED
+
+        # ---- F34: the mic refresh is a drawn icon with a tooltip
+        refresh = window.mic_refresh_button
+        assert refresh.cget("image") is not None
+        assert refresh.cget("text") == ""
+        tooltip = require(window, "mic_refresh_tooltip")
+        assert tooltip.text == "Refresh the microphone list"
+
+        # ---- F29 + F27: the Settings copy and the About Help row
+        assert window_module.SOUND_SUBTITLE == \
+            "A short chime when a command fires"
+        about_help = require(window, "about_help_label")
+        assert about_help.cget("text") == "How it works and FAQ"
+        help_button = require(window, "help_button")
+        assert help_button.cget("text") == "Open on GitHub"
+        help_button.invoke()
+        assert opened == ["https://github.com/LRGEX/Voice-Commands#readme"]
+
+        # ---- F25: every user-facing message constant is sentence case
+        lower = [name for name in MESSAGE_CONSTANTS
+                 if not getattr(window_module, name)[:1].isupper()]
+        assert lower == []
+
+        # ---- F22: a low-confidence row names the threshold and opens the fix
+        moment = time.time()
+        with controller._run_lock:
+            controller.history.extend([
+                {"time": moment, "phrase": "a phrase that was deleted",
+                 "hotkey": "alt+c", "confidence": 0.5,
+                 "outcome": "ignored: low-confidence"},
+                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
+                 "confidence": 0.84, "outcome": "ignored: low-confidence"},
+            ])
+        window.drain()
+        newest, deleted = window.recent_rows[0], window.recent_rows[1]
+        assert newest["chip"].canvas.itemcget("chip_text", "text") == \
+            "84% \u00b7 needs 90%"
+        assert newest["frame"].bind("<Button-1>") != ""
+        assert str(newest["frame"].cget("cursor")) == "hand2"
+        # a row whose command is gone keeps today's chip and no link
+        assert deleted["chip"].canvas.itemcget("chip_text", "text") == \
+            "Low confidence"
+        assert deleted["frame"].bind("<Button-1>") == ""
+        assert str(deleted["frame"].cget("cursor")) == ""
+        # clicking the row opens THAT command's editor on the Commands tab
+        require(window, "_recent_row_clicked")(newest)
+        assert window.current_tab == "Commands"
+        assert window.form_open is True
+        assert window.editing_index == 0
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_the_tooltip_is_a_drawn_popup_that_never_takes_the_focus(
+        tmp_path, model, windows):
+    """F34: 500 ms hover, a borderless Toplevel, theme colours, no focus grab."""
+    widgets = app_helpers.tray_module("widgets")
+    tooltip_class = getattr(widgets, "Tooltip", None)
+    assert tooltip_class is not None, "the tooltip is not built yet"
+    controller = app_helpers.make_controller(settings_file(tmp_path), model)
+    window = windows(controller)
+    try:
+        assert tooltip_class.DELAY_MS == 500
+        tooltip = tooltip_class(window.mic_refresh_button,
+                                "Refresh the microphone list")
+        assert tooltip.text == "Refresh the microphone list"
+        assert tooltip.delay == 500
+        before = window.root.focus_get()
+        tooltip.show()
+        toplevel = tooltip._window
+        assert toplevel is not None and toplevel.winfo_exists()
+        assert toplevel.overrideredirect() == 1
+        assert window.root.focus_get() is before
+        tooltip.hide()
+        assert tooltip._window is None
+        assert not toplevel.winfo_exists()
+        # a second hide is a no-op (the leave/destroy paths both call it)
+        tooltip.hide()
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_failed_test_shows_under_its_own_card_only(tmp_path, model, windows):
+    """F26: a plain sentence under THAT card; the raw cause goes to error_log."""
+    controller_module = app_helpers.tray_module("controller")
+    error_log = app_helpers.tray_module("error_log")
+    log_path = tmp_path / "error.log"
+    error_log.install(path=log_path)
+    failures = []
+
+    def failing_runner(command):
+        failures.append(command.phrase)
+        raise RuntimeError("the media key was refused")
+
+    controller = controller_module.AppController(
+        settings_path=settings_file(tmp_path), action_runner=failing_runner)
+    controller.use_model(model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        first, second = window.editor_rows[:2]
+        first["test_button"].invoke()
+
+        def painted():
+            window.drain()
+            label = window.editor_rows[0].get("test_error")
+            return label is not None and label.cget("text") != ""
+
+        assert app_helpers.wait_until(painted, timeout=5.0), (
+            window.editor_notice_label.cget("text"))
+        shown = window.editor_rows[0]["test_error"].cget("text")
+        assert shown == controller_module.ACTION_TEST_FAILED
+        assert "the media key was refused" not in shown
+        assert window.editor_rows[0]["test_error"].winfo_manager() == "grid"
+        assert second["test_error"].cget("text") == ""
+        assert second["test_error"].winfo_manager() == ""
+        # the tab notice below all the cards no longer carries it
+        assert window.editor_notice_label.cget("text") == ""
+        assert "the media key was refused" in log_path.read_text(
+            encoding="utf-8")
+        assert failures == [PHRASE]
+        # the next Test clears it again
+        window.editor_rows[0]["test_button"].invoke()
+        assert window.editor_rows[0]["test_error"].cget("text") == ""
+        assert window.editor_rows[0]["test_error"].winfo_manager() == ""
+    finally:
+        error_log.reset(None)
+        app_helpers.close_controller(controller)
+
+
diff --git a/tests/test_v36_editor_keyboard.py b/tests/test_v36_editor_keyboard.py
index 5a91a21..fc3ea85 100644
--- a/tests/test_v36_editor_keyboard.py
+++ b/tests/test_v36_editor_keyboard.py
@@ -43,8 +43,9 @@ ADVANCED_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                      "min_confidence": 0.8, "cooldown_sec": 5,
                      "apps": ["Discord.exe"], "aliases": ["clip that"]}]
 RING_WIDTH = 2                       # the item's 2 px ACCENT focus indicator
-CLOSED_TEXT = "\u25b8  More options"  # the chevron points right while closed
-OPEN_TEXT = "\u25be  More options"    # ... and down while open
+# v3-35 (F18): the disclosure's state is a DRAWN chevron, never a glyph; its
+# label stays "More options" in both states.
+MORE_TEXT = "More options"
 SUMMARY = "\u00b7 fires at 90%+ \u00b7 3 s cooldown \u00b7 any app"
 COMMANDS_TAB_INDEX = 1
 SETTINGS_TAB_INDEX = 2
@@ -375,7 +376,9 @@ def test_V336_REG_editor_more_options_focus_and_keys(window):
         "the More options disclosure is not built yet")
     more_frame = getattr(window, "more_frame", None)
     assert more_frame is not None, "the hidden section is not built yet"
-    assert more_button.cget("text") == CLOSED_TEXT
+    assert more_button.cget("text") == MORE_TEXT
+    closed_icon = more_button.cget("image")
+    assert closed_icon is not None, "the disclosure draws no icon"
     assert more_button.cget("text_color") == ui_theme.ACCENT_TEXT
     assert more_frame.grid_info() == {}, (
         "a fresh editor still shows every advanced control")
@@ -400,7 +403,9 @@ def test_V336_REG_editor_more_options_focus_and_keys(window):
     root.update_idletasks()
     assert window.more_open is True and more_frame.grid_info() != {}
     assert summary.winfo_manager() == "", "the summary still shows while open"
-    assert more_button.cget("text") == OPEN_TEXT
+    assert more_button.cget("text") == MORE_TEXT
+    assert more_button.cget("image") is not closed_icon, (
+        "the open and the closed disclosure show the same icon")
     for name in HIDDEN_WIDGETS:
         assert getattr(window, name).winfo_ismapped() == 1, name
     assert (window.phrase_var.get(), window.hotkey_var.get()) == (PHRASE, "alt+k")
diff --git a/tests/test_window.py b/tests/test_window.py
index 1f2e069..4db7842 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -113,7 +113,7 @@ def test_window_lists_every_command_from_settings(tmp_path, model, windows):
         assert "\u201cthe weather is nice" in rows[1]
         assert "Ctrl + F1" in rows[1]
         # confidence and cooldown are the settings' numbers, read-only.
-        assert "90% min" in rows[0] and "3 s cooldown" in rows[0]
+        assert "fires at 90%+" in rows[0] and "3 s cooldown" in rows[0]
         assert all(row.strip() for row in rows)
     finally:
         app_helpers.close_controller(controller)
diff --git a/ui_icons.py b/ui_icons.py
new file mode 100644
index 0000000..cdf829f
--- /dev/null
+++ b/ui_icons.py
@@ -0,0 +1,119 @@
+"""The window's drawn line icons (v3-35, Impeccable F18/F34).
+
+Segoe UI carries NONE of the glyphs the window used as icons: MEASURED with
+fontTools 4.63.0 `getBestCmap` on the installed segoeui.ttf and segoeuib.ttf,
+U+270E (pencil), U+1F5D1 (wastebasket), U+21BB (refresh), U+25B8/U+25BE
+(chevrons), U+2713 (check) and U+2715 (close) are all absent, while the COLOUR
+emoji font seguiemj.ttf carries all seven. Tk therefore silently switched font
+per glyph (a colour emoji at another weight), which is the defect F18/F34 name.
+These icons are DRAWN instead, exactly like `icons.py` draws the mark: one
+stroke weight, round caps, supersampled then LANCZOS-downscaled.
+
+The design source is the mockup's inline SVGs (design/ui-v3-refine.html:334,
+:299-318 and the scene-7 action buttons): a 24-unit viewBox, stroke-width 1.8,
+stroke-linecap/linejoin round, `fill: none`. Every path below is that SVG's
+`d` attribute as a polyline (an SVG arc is sampled here).
+
+`icons.py` is NOT touched: the mark/tray drawing and the V -> bars animation
+belong to user I66. This module only answers PIL images; the window wraps them
+in a per-theme `CTkImage`.
+
+Pillow API used:
+  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
+  Image.putalpha -- https://pillow.readthedocs.io/en/stable/reference/PIL/Image.html#PIL.Image.Image.putalpha
+  Image.resize -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.resize
+  ImageDraw.line -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.line
+  ImageDraw.ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.ellipse
+"""
+
+import math
+
+from PIL import Image, ImageColor, ImageDraw
+
+UNITS = 24                       # the design's viewBox side
+STROKE = 1.8                     # the design's stroke-width
+SUPERSAMPLE = 4                  # 4x mask, LANCZOS downscale: clean round caps
+
+NAMES = ("pencil", "trash", "refresh", "chevron_right", "chevron_down",
+         "check", "close")
+
+
+def _arc(cx, cy, radius, start_deg, end_deg, steps=32):
+    """Points along a circular arc; y grows DOWNWARDS, as SVG's does."""
+    points = []
+    for step in range(steps + 1):
+        angle = math.radians(start_deg + (end_deg - start_deg) * step / steps)
+        points.append((cx + radius * math.cos(angle),
+                       cy + radius * math.sin(angle)))
+    return points
+
+
+# Each icon is a tuple of polylines, in viewBox units. A closed shape repeats
+# its first point, so the round caps of the two ends meet seamlessly.
+SHAPES = {
+    # "M4 20h4L19 9l-4-4L4 16z" -- the mockup's Edit icon.
+    "pencil": ([(4, 20), (8, 20), (19, 9), (15, 5), (4, 16), (4, 20)],),
+    # "M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13" -- the mockup's Delete icon.
+    "trash": ([(4, 7), (20, 7)],
+              [(9, 7), (9, 4), (15, 4), (15, 7)],
+              [(6, 7), (7, 20), (17, 20), (18, 7)]),
+    # "M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5" -- the mockup's refresh icon.
+    "refresh": (_arc(12, 12, 8, 0, 315.5), [(20, 4), (20, 9), (15, 9)]),
+    # "M9 6l6 6-6 6" -- a closed disclosure's chevron.
+    "chevron_right": ([(9, 6), (15, 12), (9, 18)],),
+    # "M6 9l6 6 6-6" -- an open disclosure's chevron.
+    "chevron_down": ([(6, 9), (12, 15), (18, 9)],),
+    # "M5 13l4 4L19 7" -- a banner's ok badge.
+    "check": ([(5, 13), (9, 17), (19, 7)],),
+    # "M6 6l12 12M18 6L6 18" -- a banner's dismiss.
+    "close": ([(6, 6), (18, 18)], [(18, 6), (6, 18)]),
+}
+
+_cache = {}
+
+
+def _rgba(colour):
+    """A Pillow colour (hex string or 3/4-tuple) as an opaque RGBA 4-tuple."""
+    if isinstance(colour, str):
+        red, green, blue = ImageColor.getrgb(colour)
+        return (red, green, blue, 255)
+    if len(colour) == 3:
+        return (*colour, 255)
+    return tuple(colour)
+
+
+def _stroke(draw, points, width):
+    """One polyline with ROUND caps: PIL's line has no cap style."""
+    draw.line(points, fill=255, width=width, joint="curve")
+    radius = width / 2
+    for x, y in (points[0], points[-1]):
+        draw.ellipse((x - radius, y - radius, x + radius, y + radius),
+                     fill=255)
+
+
+def line_icon(name, size, colour):
+    """One icon as an RGBA PIL image `size` x `size` px, in `colour`.
+
+    `size` is the PIXEL side the image is drawn at (the window passes its own
+    widget-scaled side, so the CTkImage's resize is a no-op). The result is
+    cached per (name, size, colour) and must not be mutated by a caller.
+    """
+    if name not in SHAPES:
+        raise ValueError(f"unknown icon {name!r}")
+    size = max(1, int(round(size)))
+    key = (name, size, _rgba(colour))
+    cached = _cache.get(key)
+    if cached is not None:
+        return cached
+    big = max(1, size * SUPERSAMPLE)
+    mask = Image.new("L", (big, big), 0)
+    draw = ImageDraw.Draw(mask)
+    scale = big / UNITS
+    width = max(1, int(round(STROKE * scale)))
+    for shape in SHAPES[name]:
+        _stroke(draw, [(x * scale, y * scale) for x, y in shape], width)
+    mask = mask.resize((size, size), Image.LANCZOS)
+    icon = Image.new("RGBA", (size, size), _rgba(colour))
+    icon.putalpha(mask)
+    _cache[key] = icon
+    return icon
diff --git a/widgets.py b/widgets.py
index 06bb149..6b3f9fd 100644
--- a/widgets.py
+++ b/widgets.py
@@ -537,6 +537,129 @@ class ScrollFrame(ctk.CTkScrollableFrame):
             self._scroll_command("scroll", step, "units")
 
 
+# ---- icon-only controls: one hover tooltip (v3-35, F34) ------------------
+TOOLTIP_DELAY_MS = 500        # hover this long before the hint appears
+TOOLTIP_OFFSET = 6            # px between the control and the hint
+
+
+def resolve_colour(colour, mode=None):
+    """The real colour a `(light, dark)` token takes in `mode` (plain Tk)."""
+    if not isinstance(colour, (tuple, list)):
+        return colour
+    mode = str(mode or ctk.get_appearance_mode()).lower()
+    return colour[0] if mode == "light" else colour[1]
+
+
+def pointer_inside(widget, x_root, y_root):
+    """Is the pointer over `widget` or one of its descendants?
+
+    MEASURED (customtkinter 6.0.0): `CTkButton.bind()` binds the canvas AND
+    `_text_label`/`_image_label` (ctk_button.py:572-581), so ONE hover fires
+    <Enter>/<Leave> once per part -- a per-event toggle would flicker. The
+    tooltip and the Delete hover ask this instead; only a real exit counts.
+    """
+    target = widget.winfo_containing(x_root, y_root)
+    while target is not None:
+        if target is widget:
+            return True
+        target = getattr(target, "master", None)
+    return False
+
+
+class Tooltip:
+    """A small themed hint for an icon-only control (v3-35, F34).
+
+    It appears after `delay` ms of hovering (`after`, cancelled on any exit),
+    never takes the focus (`overrideredirect` + no `focus_force`, so the
+    keyboard stays where the user left it) and is a plain `tkinter.Toplevel`,
+    so it costs one widget and no CTk appearance subscriber. It is destroyed
+    on leave, on a click and when the control or its window goes away
+    (`<Destroy>`, `<Unmap>`), so nothing is left behind on a shared root.
+    """
+
+    DELAY_MS = TOOLTIP_DELAY_MS
+
+    def __init__(self, widget, text, delay=TOOLTIP_DELAY_MS):
+        self.widget = widget
+        self.text = text
+        self.delay = delay
+        self._job = None
+        self._window = None
+        for sequence in ("<Enter>", "<Leave>", "<ButtonPress>",
+                         "<Destroy>", "<Unmap>"):
+            widget.bind(sequence, self._on_event, add="+")
+
+    def _on_event(self, event):
+        kind = str(event.type)
+        if kind == "Enter":
+            self._schedule()
+        elif kind == "Leave":
+            self._cancel()
+            if not pointer_inside(self.widget, event.x_root, event.y_root):
+                self.hide()
+        else:                    # a click, the destroy, the window hiding
+            self.hide()
+
+    def _schedule(self):
+        if self._window is not None:
+            return
+        self._cancel()
+        self._job = self.widget.after(self.delay, self.show)
+
+    def _cancel(self):
+        if self._job is None:
+            return
+        try:
+            self.widget.after_cancel(self._job)
+        except tkinter.TclError:
+            pass
+        self._job = None
+
+    def show(self):
+        """Map the hint under its control; it never takes the focus."""
+        self._job = None
+        if self._window is not None:
+            return
+        try:
+            if not self.widget.winfo_exists():
+                return
+            window = tkinter.Toplevel(self.widget)
+            window.overrideredirect(True)
+            try:
+                window.attributes("-topmost", True)
+            except tkinter.TclError:
+                pass
+            hint = tkinter.Label(
+                window, text=self.text, justify="left", anchor="w",
+                bg=resolve_colour(ui_theme.SURFACE_3),
+                fg=resolve_colour(ui_theme.TEXT),
+                font=(ui_theme.family(self.widget), 9),
+                borderwidth=0, highlightthickness=1,
+                highlightbackground=resolve_colour(ui_theme.BORDER),
+                padx=8, pady=3)
+            hint.pack()
+            window.update_idletasks()
+            x = (self.widget.winfo_rootx()
+                 + (self.widget.winfo_width() - window.winfo_reqwidth()) // 2)
+            y = (self.widget.winfo_rooty() + self.widget.winfo_height()
+                 + TOOLTIP_OFFSET)
+            window.geometry(f"+{max(0, x)}+{max(0, y)}")
+        except tkinter.TclError:
+            return
+        self._window = window
+
+    def hide(self):
+        """Cancel the pending hover and destroy the hint (idempotent)."""
+        self._cancel()
+        window, self._window = self._window, None
+        if window is None:
+            return
+        try:
+            window.destroy()
+        except tkinter.TclError:
+            pass
+
+
 # ---- keyboard focus (v3-34, F5): a 2 px ACCENT ring on every control ------
 FOCUS_RING_WIDTH = 2          # the item's 2 px focus indicator
 
diff --git a/window.py b/window.py
index a85af97..ce15616 100644
--- a/window.py
+++ b/window.py
@@ -111,6 +111,7 @@ import autostart
 import error_log
 import icons
 import settings
+import ui_icons
 import ui_theme
 import version
 import widgets
@@ -140,10 +141,13 @@ MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
 ACTIVITY_TAB = "Activity"
 COMMANDS_TAB = "Commands"
 COMMANDS_HEADER = "Your commands"   # v3-33 (F31): no second count
+# v3-35 (F27): the lead line under the header (design/ui-v3-refine.html:290).
+COMMANDS_LEAD = ("Only these phrases are recognised. Any other speech, in any "
+                 "language, is ignored.")
 SETTINGS_TAB = "Settings"
-CHECKING_MODEL = "checking the model\u2026"
-MODEL_FAILED = "the model could not be loaded: "
-VOCABULARY_WARNING = "the model does not know: "
+CHECKING_MODEL = "Checking the model\u2026"
+MODEL_FAILED = "The model could not be loaded: "
+VOCABULARY_WARNING = "The model does not know: "
 SETTINGS_BROKEN = ("settings.json could not be loaded (see the messages above): "
                    "fix settings.json by hand, then restart")
 DELETE_LAST_REASON = "Keep at least one command"
@@ -153,8 +157,10 @@ FORM_SAVE_TITLE = "Save"
 ADD_BUTTON = "Add command"
 # v3-34 (F4): phrase and action first, everything else behind a disclosure
 # (design/ui-v3-refine.html scene 4, user I66 "Everything").
-MORE_OPTIONS_CLOSED = "\u25b8  More options"          # closed: chevron right
-MORE_OPTIONS_OPEN = "\u25be  More options"            # open: chevron down
+# v3-35 (F18): the state is a DRAWN chevron (ui_icons.py), never a glyph.
+MORE_OPTIONS_LABEL = "More options"
+MORE_OPTIONS_CLOSED_ICON = "chevron_right"
+MORE_OPTIONS_OPEN_ICON = "chevron_down"
 MORE_SUMMARY = "\u00b7 fires at {percent}%+ \u00b7 {cooldown} s cooldown \u00b7 {apps}"
 MORE_ANY_APP = "any app"
 # The hidden fields' defaults: any other value opens the section at once.
@@ -169,7 +175,7 @@ PHRASE_KNOWN = "All words known to the speech model"
 SKIPPED_PREFIX = "Skipped: the model does not know \u201c"
 CONFIDENCE_HELP = "Higher = fewer false triggers, may miss you"
 COOLDOWN_HELP = "seconds"
-COOLDOWN_EXTRA = "must be 60 seconds or less"
+COOLDOWN_EXTRA = "Must be 60 seconds or less"
 COOLDOWN_MAX = 60.0
 COOLDOWN_STEP = 0.5
 # v3-11: the per-command foreground app filter (I46): a comma-separated list
@@ -178,11 +184,11 @@ APPS_FIELD_LABEL = "Only in apps"
 PICK_APP_LABEL = "Pick running app"
 APPS_HELP = "Empty = any app (e.g. Wow.exe)"
 NO_RUNNING_APPS = "No running apps found"
-APPS_BADGE_PREFIX = "Only in: "
+APPS_BADGE_PREFIX = "Only in "
 # v3-21: the per-command ON/OFF switch, alias summary and silence re-fire badge.
 CARD_OFF_STATUS = "Off"
 ALIASES_BADGE_PREFIX = "Also: "
-REFIRE_BADGE = "Auto-refire: {delay:g}s silence"
+REFIRE_BADGE = "Repeats after {delay:g} s silence"
 CARD_ALIAS_MAX = 38
 ALIASES_FIELD_LABEL = "Aliases (optional)"
 ALIASES_HELP = "Comma-separated extra phrases (e.g. clip that, save clip)"
@@ -240,6 +246,11 @@ TEXT_FIELD_LABEL = "Text to type"
 PATH_FIELD_LABEL = "Executable"
 URL_FIELD_LABEL = "URL"
 TEST_BUTTON = "Test"
+EDIT_BUTTON = "Edit"
+DELETE_BUTTON = "Delete"
+# v3-35 (F18/F24): the design's plain card meta (design/ui-v3-refine.html:298).
+CARD_CONFIDENCE = "fires at {percent}%+"
+CARD_COOLDOWN = "{cooldown:g} s cooldown"
 STORED_CONFIDENCE = "Stored {stored}% raised to 50% on save"
 
 # ---- the header (v2-01) ---------------------------------------------------
@@ -249,6 +260,8 @@ TITLE_ERROR = "Microphone problem"
 HEADER_TITLES = {STATE_LISTENING: TITLE_LISTENING, STATE_PAUSED: TITLE_PAUSED,
                  STATE_ERROR: TITLE_ERROR}
 HEADER_PAUSED_HINT = "Turn on to listen for your commands"
+# v3-35 (F28): the master switch names itself in BOTH states (design .master).
+LISTENING_LABEL = "Listening"
 # The mark E (v3-05, design/Listening mode animation-html.zip): a 42 px header
 # cell holding a ~34 px mark, so the 1.25x halo only clips where its alpha is
 # near 0 (Gate 1 decision).
@@ -258,6 +271,8 @@ ANIM_MS = 50               # 20 fps: offsets 0.45/0.15/-0.15 s = 9/3/-3 frames
 ANIM_LOOP_FRAMES = 36      # bounce 0.9 s + halo 1.8 s = 36 frames, both periodic
 ANIM_MORPH_FRAMES = 9      # 0.45 s V -> bars (and bars -> V on pause)
 MORPH_BEZIER = (0.4, 0.0, 0.2, 1.0)   # cubic-bezier(.4,0,.2,1)
+# v3-35: the drawn line icons' own side (CTk px, scaled by CTk itself).
+ICON_SIZE = 14
 BAR_MIN = 0.35             # scaleY .35 to 1 around the bar's centre
 BAR_OFFSETS = (9, 3, -3)   # m1 +0.45 s, m2 +0.15 s, m3 -0.15 s
 HALO_MIN = 0.85            # scales .85 -> 1.25 while fading .5 -> 0
@@ -357,12 +372,12 @@ THEME_LABELS = {value: label for label, value in THEME_VALUES.items()}
 # A theme pick is applied live and saved through the serialised apply (L32); when
 # it cannot be saved the live mode is put back and the reason is shown, so the
 # window never claims a theme the file does not hold (audit m4).
-THEME_NOT_SAVED = "the theme was not saved"
-THEME_BROKEN_SETTINGS = ("the theme was not saved: settings.json could not be "
+THEME_NOT_SAVED = "The theme was not saved"
+THEME_BROKEN_SETTINGS = ("The theme was not saved: settings.json could not be "
                          "loaded, so nothing may be written over it")
-THEME_SAVE_RUNNING = ("the theme was not saved: a save is already running, so "
+THEME_SAVE_RUNNING = ("The theme was not saved: a save is already running, so "
                       "pick it again in a moment")
-THEME_NOT_LOADED = ("the theme was not saved: the settings are still loading, "
+THEME_NOT_LOADED = ("The theme was not saved: the settings are still loading, "
                     "so pick it again in a moment")
 
 # ---- the Settings tab (v2-04, design #p-settings) --------------------------
@@ -372,13 +387,18 @@ SETTINGS_HELP = ("Speak to test. The bar should move; the app listens only for "
 MIC_HELP_PAUSED = "Turn on Listening to test the microphone."
 AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
 SOUND_TITLE = "Sound on trigger"
-SOUND_SUBTITLE = "A short click when a command fires"
+SOUND_SUBTITLE = "A short chime when a command fires"
 SOUND_TEST = "Play sample"          # v2-07: hear the cue once (v3-33: a link)
 APPEARANCE_TITLE = "Appearance"
 ABOUT_VERSION_TITLE = "Version"
 ABOUT_MODEL_TITLE = "Speech model"
 ABOUT_SETTINGS_TITLE = "Settings file"
 ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
+# v3-35 (F27): the About card's Help row and its link (the repo's README).
+ABOUT_HELP_TITLE = "Help"
+ABOUT_HELP_VALUE = "How it works and FAQ"
+HELP_LINK = "Open on GitHub"
+HELP_URL = "https://github.com/LRGEX/Voice-Commands#readme"
 OPEN_SETTINGS = "Show in folder"
 # v3-33 (F17): ONE right-aligned control column of the mockup's `.set` row
 # (design/ui-v3-refine.html:194 `grid-template-columns: 1fr 150px`). The column
@@ -389,10 +409,10 @@ SETTING_CONTROL_WIDTH = 182
 EXPORT_SETTINGS = "Export\u2026"
 IMPORT_SETTINGS = "Import\u2026"
 SETTINGS_BACKUP_HELP = "Save or restore your commands and settings as JSON"
-SETTINGS_EXPORTED = "settings exported to "
-SETTINGS_IMPORTED = "settings imported"
-SETTINGS_EXPORT_FAILED = "could not export the settings: "
-SETTINGS_IMPORT_FAILED = "could not import the settings: "
+SETTINGS_EXPORTED = "Settings exported to "
+SETTINGS_IMPORTED = "Settings imported"
+SETTINGS_EXPORT_FAILED = "Could not export the settings: "
+SETTINGS_IMPORT_FAILED = "Could not import the settings: "
 # The .kv grid's value column, in DESIGN pixels (CTkFont sizes are unscaled
 # pixels, ctk_font.py:38-43; the widget scales both the column and the text).
 ABOUT_PATH_WIDTH = 240
@@ -414,12 +434,12 @@ UPDATE_FAILED = "Update check failed"
 UPDATE_SOURCE_NOTE = ("This copy was started from source, so it cannot "
                       "update itself.")
 # A sound pick that cannot be saved is put back and explained, like the theme.
-SOUND_NOT_SAVED = "the sound setting was not saved"
-SOUND_BROKEN_SETTINGS = ("the sound setting was not saved: settings.json could "
+SOUND_NOT_SAVED = "The sound setting was not saved"
+SOUND_BROKEN_SETTINGS = ("The sound setting was not saved: settings.json could "
                          "not be loaded, so nothing may be written over it")
-SOUND_SAVE_RUNNING = ("the sound setting was not saved: a save is already "
+SOUND_SAVE_RUNNING = ("The sound setting was not saved: a save is already "
                       "running, so flip it again in a moment")
-SOUND_NOT_LOADED = ("the sound setting was not saved: the settings are still "
+SOUND_NOT_LOADED = ("The sound setting was not saved: the settings are still "
                     "loading, so flip it again in a moment")
 # The global pause/resume hotkey row (v3-13): the same apply-path guards, and a
 # refused registration is explained on the row (nothing else reads it).
@@ -427,14 +447,14 @@ PAUSE_TITLE = "Pause hotkey"
 PAUSE_SUBTITLE = "Toggle listening globally"
 PAUSE_SAVE = "Save"
 PAUSE_CLEAR = "Clear"
-PAUSE_NOT_SAVED = "the pause hotkey was not saved"
-PAUSE_BROKEN_SETTINGS = ("the pause hotkey was not saved: settings.json could "
+PAUSE_NOT_SAVED = "The pause hotkey was not saved"
+PAUSE_BROKEN_SETTINGS = ("The pause hotkey was not saved: settings.json could "
                          "not be loaded, so nothing may be written over it")
-PAUSE_SAVE_RUNNING = ("the pause hotkey was not saved: a save is already "
+PAUSE_SAVE_RUNNING = ("The pause hotkey was not saved: a save is already "
                        "running, so try it again in a moment")
-PAUSE_NOT_LOADED = ("the pause hotkey was not saved: the settings are still "
+PAUSE_NOT_LOADED = ("The pause hotkey was not saved: the settings are still "
                     "loading, so try it again in a moment")
-PAUSE_NOT_ACTIVE = "the pause hotkey could not be registered"
+PAUSE_NOT_ACTIVE = "The pause hotkey could not be registered"
 
 # ---- the Activity tab (v2-02, design #p-activity) --------------------------
 LISTENING_STOPPED = "Listening stopped."
@@ -460,6 +480,8 @@ RECENT_LABEL_HEIGHT = 28
 RECENT_ROW_PAD = 7
 RECENT_TIME_WIDTH = 58
 RECENT_CONF_WIDTH = 34
+# v3-35 (F22): a low-confidence row names the command's own threshold.
+LOW_CONFIDENCE_CHIP = "{percent}% \u00b7 needs {threshold}%"
 
 REQUEST_REFRESH = "refresh"
 REQUEST_OPEN = "open"
@@ -491,8 +513,11 @@ def mic_display_name(name):
 
 MIC_NOT_CONNECTED = "{name} (not connected)"
 MIC_LEGACY = "device {index} (legacy index)"
-MIC_REFRESHED = "microphones refreshed"
-MIC_UNREADABLE = "could not read the microphones: {}"
+# v3-35 (F34): the refresh control is icon-only, so it carries a tooltip.
+REFRESH_MIC_TOOLTIP = "Refresh the microphone list"
+DISMISS_TOOLTIP = "Dismiss"
+MIC_REFRESHED = "Microphones refreshed"
+MIC_UNREADABLE = "Could not read the microphones: {}"
 
 # The App section (v1-03): the real HKCU Run key, so it needs a frozen build.
 AUTOSTART_TITLE = "Start with Windows"
@@ -505,12 +530,20 @@ class StatusWindow:
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
                  open_settings=None, list_running_apps=None,
                  browse_executable=None, read_modifiers=None,
-                 browse_export_path=None, browse_import_path=None):
+                 browse_export_path=None, browse_import_path=None,
+                 open_url=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
         self.on_exit = on_exit
         self.drain_ms = drain_ms
+        # v3-35 (F27): About's Help link opens the repo README. Stored raw and
+        # resolved in the click handler (L67), so a test injects its own opener
+        # and `tests/conftest.py`'s no_real_action guard covers the default.
+        self._open_url = open_url
+        # v3-35 (F18/F34): every drawn icon's CTkImage, per (name, colour,
+        # size, scaling); one image carries the light AND dark drawing.
+        self._icon_images = {}
         # About's Open shows the settings FOLDER: `os.startfile` hands it to the
         # shell (https://docs.python.org/3/library/os.html#os.startfile), and an
         # injected opener keeps Explorer out of the tests (L27).
@@ -589,6 +622,7 @@ class StatusWindow:
         self.action_args_var = None
         self.action_problem_label = None
         self.action_test_message = ""
+        self.action_test_phrase = None  # the card the message belongs to (F26)
         self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
         self.touched = {}               # field -> the user changed it
         self._stored_confidence = None  # the edited command's stored value
@@ -1031,10 +1065,17 @@ class StatusWindow:
                                          text_color=ui_theme.TEXT)
         self.header_title.grid(row=0, column=1, sticky="w")
         self.header_subtitle = ctk.CTkLabel(header, text="", anchor="w",
-                                            justify="left", wraplength=300,
+                                            justify="left", wraplength=270,
                                             font=ui_theme.font(ui_theme.FONT_SUB),
                                             text_color=ui_theme.MUTED)
         self.header_subtitle.grid(row=1, column=1, sticky="w")
+        # v3-35 (F28): the master switch names itself in both states, left of
+        # the track (design .master: muted 12.5 px).
+        self.listening_label = ctk.CTkLabel(
+            header, text=LISTENING_LABEL, anchor="e",
+            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.MUTED)
+        self.listening_label.grid(row=0, column=2, rowspan=2, sticky="e",
+                                  padx=(8, 10))
         # The design's .switch: 44 x 24, the switch tracks when off/on (v3-01:
         # readable in both themes), white knob. v3-04: widgets.Switch insets the
         # knob by 3 px and keeps a ring of TRACK colour around it in every state.
@@ -1046,7 +1087,34 @@ class StatusWindow:
             button_color=ui_theme.SWITCH_KNOB,
             button_hover_color=ui_theme.SWITCH_KNOB,
             command=self._on_switch)
-        self.listening_switch.grid(row=0, column=2, rowspan=2, sticky="e")
+        self.listening_switch.grid(row=0, column=3, rowspan=2, sticky="e")
+
+    def _icon_image(self, name, colour, size=ICON_SIZE):
+        """The drawn line icon `name` as ONE theme-aware CTkImage (v3-35).
+
+        Both sides are drawn at the widget-scaled pixel side, so CTk's own
+        resize is a no-op and the 1.8-unit strokes stay crisp (the mark uses
+        the same trick, `_mark_pixel_size`). Cached per (name, colours, size,
+        scaling): the card list rebuilds on every structural change.
+        """
+        self._assert_main_thread()
+        if not isinstance(colour, (tuple, list)):
+            colour = (colour, colour)
+        try:
+            scaling = ScalingTracker.get_window_scaling(self.root)
+        except Exception:                  # noqa: BLE001 - no tracker entry
+            scaling = 1.0
+        pixel = max(1, round(size * scaling))
+        key = (name, tuple(colour), size, pixel)
+        image = self._icon_images.get(key)
+        if image is None:
+            image = _WindowImage(
+                self.root,
+                light_image=ui_icons.line_icon(name, pixel, colour[0]),
+                dark_image=ui_icons.line_icon(name, pixel, colour[1]),
+                size=(size, size))
+            self._icon_images[key] = image
+        return image
 
     def _build_tabs(self, parent):
         """The segmented control that swaps the three body frames (design .tabs).
@@ -1260,6 +1328,13 @@ class StatusWindow:
             font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
             command=self.add_command_clicked)
         self.add_button.grid(row=0, column=2, sticky="e")
+        # v3-35 (F27): the lead line under the head (design .lead, :290).
+        self.commands_lead_label = ctk.CTkLabel(
+            header, text=COMMANDS_LEAD, anchor="w", justify="left",
+            wraplength=400, font=ui_theme.font(ui_theme.FONT_SUB),
+            text_color=ui_theme.MUTED)
+        self.commands_lead_label.grid(row=1, column=0, columnspan=3,
+                                      sticky="w", pady=(4, 0))
 
         self.editor_list = ctk.CTkFrame(scroller, fg_color="transparent")
         self.editor_list.grid(row=1, column=0, sticky="ew")
@@ -1354,16 +1429,18 @@ class StatusWindow:
             label.configure(text_color=color)
         self._update_visible(label, bool(text))
 
-    def _link_button(self, parent, text, command):
+    def _link_button(self, parent, text, command, image=None, width=1):
         """A text-only ACCENT link (v3-33, F16/F17): no fill, no centring.
 
         CTkButton centres its text in a fixed `width`, which pushed the old
         "Type it instead" off its field's axis; `anchor="w"` + a 1 px width
         makes the text start exactly at the button's left edge. CTkButton sets
-        `cursor="hand2"` itself (ctk_button.py:495-507).
+        `cursor="hand2"` itself (ctk_button.py:495-507). v3-35 (F18): a caller
+        may hand it a DRAWN icon and the width that icon plus its label needs.
         """
         return ctk.CTkButton(
-            parent, text=text, width=1, height=18, fg_color="transparent",
+            parent, text=text, image=image, width=width, height=18,
+            fg_color="transparent",
             hover_color=ui_theme.SURFACE_2, text_color=ui_theme.ACCENT_TEXT,
             border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
             anchor="w", command=command)
@@ -1401,14 +1478,18 @@ class StatusWindow:
             dropdown_text_color=ui_theme.TEXT)
         self.mic_menu.grid(row=0, column=0, sticky="ew")
         self.focus_rings.register(self.mic_menu, carrier=mic_menu_carrier)
-        # The design's .icon-btn: the refresh arrow, icon-only (no label).
+        # The design's .icon-btn: the refresh arrow, icon-only (v3-35: DRAWN,
+        # never a glyph, and it carries a tooltip -- F34).
         self.mic_refresh_button = ctk.CTkButton(
-            microphone, text="\u21bb", width=28, height=28,
+            microphone, text="", width=34, height=34,
+            image=self._icon_image("refresh", ui_theme.MUTED),
             fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
-            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            corner_radius=ui_theme.RADIUS_S,
             border_width=0, font=ui_theme.font(ui_theme.FONT_BASE),
             command=self.refresh_microphones_clicked)
         self.mic_refresh_button.grid(row=1, column=1, sticky="e", padx=(0, 14))
+        self.mic_refresh_tooltip = widgets.Tooltip(
+            self.mic_refresh_button, REFRESH_MIC_TOOLTIP)
         meter_row = ctk.CTkFrame(microphone, fg_color="transparent")
         meter_row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14,
                        pady=(10, 0))
@@ -1667,8 +1748,19 @@ class StatusWindow:
             command=self.open_settings_folder_clicked)
         self.open_settings_button.grid(row=3, column=2, sticky="e", padx=(6, 14),
                                        pady=(2, 14))
+        # v3-35 (F27): the Help row and its link to the repo README.
+        self.about_help_label = self._about_row(
+            about, 4, ABOUT_HELP_TITLE, ABOUT_HELP_VALUE)
+        self.help_button = ctk.CTkButton(
+            about, text=HELP_LINK, width=1, height=22,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.ACCENT_TEXT, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_SUB), anchor="w",
+            command=self.open_help_clicked)
+        self.help_button.grid(row=4, column=2, sticky="e", padx=(6, 14),
+                              pady=(0, 6))
         # v3-05 fold I37: "Developed by" + the LRGEX logo (one image per theme).
-        self._build_about_developer(about, 4)
+        self._build_about_developer(about, 5)
 
     def _build_about_developer(self, parent, row):
         """The About card's last row: the text and the shipped LRGEX logo.
@@ -2207,8 +2299,9 @@ class StatusWindow:
         column = 1
         confidence_label = None
         cooldown_label = None
-        for text in (f"{round(command.min_confidence * 100)}% min",
-                     f"{command.cooldown_sec:g} s cooldown"):
+        for text in (CARD_CONFIDENCE.format(
+                         percent=round(command.min_confidence * 100)),
+                     CARD_COOLDOWN.format(cooldown=command.cooldown_sec)):
             ctk.CTkLabel(meta, text="\u00b7", font=ui_theme.font(11),
                          text_color=ui_theme.FAINT).grid(row=0, column=column,
                                                          padx=(6, 6))
@@ -2243,8 +2336,7 @@ class StatusWindow:
         refire_badge = None
         if command.aliases or command.refire_on_silence:
             # v3-21: the badges live at card row 4: apps is row 2 and warn row 3
-            # (pinned by tests/test_app_filter_ui.py), and the actions column
-            # spans rows 0-3.
+            # (pinned by tests/test_app_filter_ui.py); row 5 is the actions row.
             badges = ctk.CTkFrame(card, fg_color="transparent")
             badges.grid(row=4, column=0, sticky="w", padx=(14, 6),
                         pady=(0, 10))
@@ -2272,16 +2364,23 @@ class StatusWindow:
                  "confidence": confidence_label,
                  "cooldown": cooldown_label,
                  "action": action_badge, "test_button": None,
+                 "test_error": None,
                  "switch": None, "status": None,
                  "confirm": None, "confirm_delete": None, "confirm_keep": None}
+        # v3-35 (F18): the mockup's `.acts` row (design/ui-v3-refine.html:141)
+        # -- the labelled action buttons sit UNDER the card's content, full
+        # width, so the phrase keeps the whole card: three labelled buttons in
+        # the old right-hand column cut a 44-character phrase by ten characters
+        # (measured live: 222 px left for the phrase, 26 characters).
         actions_row = ctk.CTkFrame(card, fg_color="transparent")
-        actions_row.grid(row=0, column=1, rowspan=4, sticky="ne", padx=8,
-                         pady=8)
+        actions_row.grid(row=5, column=0, columnspan=2, sticky="ew",
+                         padx=(14, 8), pady=(0, 10))
+        actions_row.grid_columnconfigure(0, weight=1)
         # v3-21: the per-command ON/OFF switch, same styling as the master
         # Listening switch; the status label makes a disabled card unmistakable.
-        toggle_row = ctk.CTkFrame(actions_row, fg_color="transparent")
-        toggle_row.grid(row=1, column=0, columnspan=3, sticky="e",
-                        pady=(6, 0))
+        toggle_row = ctk.CTkFrame(card, fg_color="transparent")
+        toggle_row.grid(row=0, column=1, sticky="ne", padx=(0, 8),
+                        pady=(8, 0))
         status = ctk.CTkLabel(toggle_row, text=CARD_OFF_STATUS, anchor="e",
                               font=ui_theme.font(11, "bold"),
                               text_color=ui_theme.MUTED)
@@ -2299,47 +2398,59 @@ class StatusWindow:
         entry["switch"] = switch
         entry["status"] = status
         if self.pending_delete == index and not broken and not last_one:
-            entry["confirm"] = ctk.CTkLabel(actions_row, text="Delete?",
+            confirm_row = ctk.CTkFrame(actions_row, fg_color="transparent")
+            confirm_row.grid(row=0, column=0, columnspan=3, sticky="w")
+            entry["confirm"] = ctk.CTkLabel(confirm_row, text="Delete?",
                                             font=ui_theme.font(11),
                                             text_color=ui_theme.MUTED)
             entry["confirm"].grid(row=0, column=0, padx=(0, 4))
             entry["confirm_delete"] = ctk.CTkButton(
-                actions_row, text="Delete", width=58, height=24,
+                confirm_row, text="Delete", width=58, height=24,
                 corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.BAD,
                 hover_color=ui_theme.BAD, text_color="#ffffff",
                 font=ui_theme.font(11, "bold"),
                 command=self.confirm_delete_clicked)
             entry["confirm_delete"].grid(row=0, column=1, padx=2)
             entry["confirm_keep"] = ctk.CTkButton(
-                actions_row, text="Keep", width=52, height=24,
+                confirm_row, text="Keep", width=52, height=24,
                 corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
                 hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
                 font=ui_theme.font(11), command=self.cancel_delete_clicked)
             entry["confirm_keep"].grid(row=0, column=2, padx=2)
         else:
+            entry["test_button"] = ctk.CTkButton(
+                actions_row, text=TEST_BUTTON, width=54, height=30,
+                image=self._icon_image("check", ui_theme.MUTED),
+                compound="left", corner_radius=ui_theme.RADIUS_S,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.MUTED, font=ui_theme.font(11),
+                command=lambda i=index: self.test_command_clicked(i))
+            entry["test_button"].grid(row=0, column=0, sticky="w", padx=2)
             entry["edit"] = ctk.CTkButton(
-                actions_row, text="\u270e", width=30, height=30,
-                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
-                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.MUTED,
-                font=ui_theme.font(14),
+                actions_row, text=EDIT_BUTTON, width=58, height=30,
+                image=self._icon_image("pencil", ui_theme.MUTED),
+                compound="left", corner_radius=ui_theme.RADIUS_S,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.MUTED, font=ui_theme.font(11),
                 command=lambda i=index: self.edit_command_clicked(i))
-            entry["edit"].grid(row=0, column=0, padx=2)
+            entry["edit"].grid(row=0, column=1, sticky="e", padx=2)
             entry["delete"] = ctk.CTkButton(
-                actions_row, text="\U0001f5d1", width=30, height=30,
-                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
-                # design .icon-btn.del:hover is the bad token; CTk recolours the
-                # background on hover, not the text, so the tint carries it.
-                hover_color=ui_theme.CHIP_BG["bad"], text_color=ui_theme.MUTED,
-                font=ui_theme.font(13),
-                command=lambda i=index: self.delete_command_clicked(i))
-            entry["delete"].grid(row=0, column=1, padx=2)
-            entry["test_button"] = ctk.CTkButton(
-                actions_row, text=TEST_BUTTON, width=48, height=30,
-                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
-                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.MUTED,
+                actions_row, text=DELETE_BUTTON, width=70, height=30,
+                image=self._icon_image("trash", ui_theme.MUTED),
+                compound="left", corner_radius=ui_theme.RADIUS_S,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                # design .act.del:hover: the BAD TEXT token on the label and
+                # the icon (F18), never a glyph and never a fill-only cue.
+                text_color=ui_theme.MUTED,
                 font=ui_theme.font(11),
-                command=lambda i=index: self.test_command_clicked(i))
-            entry["test_button"].grid(row=0, column=2, padx=(6, 2))
+                command=lambda i=index: self.delete_command_clicked(i))
+            entry["delete"].grid(row=0, column=2, sticky="e", padx=2)
+            for sequence, active in (("<Enter>", True), ("<Leave>", False)):
+                entry["delete"].bind(
+                    sequence,
+                    lambda event, button=entry["delete"], on=active:
+                    self._delete_hover(button, on, event),
+                    add="+")
             entry["test_button"].configure(
                 state="disabled" if broken else "normal")
             state = "disabled" if broken or last_one else "normal"
@@ -2347,9 +2458,52 @@ class StatusWindow:
             entry["delete"].configure(state=state)
             if last_one:
                 entry["delete_reason"] = DELETE_LAST_REASON
+        # v3-35 (F26): an action Test's failure is explained under ITS card,
+        # never on the tab notice below every card (design scene 7 `#vtSlot1`).
+        entry["test_error"] = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=300,
+            font=ui_theme.font(ui_theme.FONT_LABEL),
+            text_color=ui_theme.BAD_TEXT)
+        entry["test_error"].grid(row=6, column=0, columnspan=2, sticky="w",
+                                 padx=(14, 6), pady=(0, 10))
+        entry["test_error"].grid_remove()
         self.editor_rows.append(entry)
+        self._paint_card_test_error(entry)
         return entry
 
+    def _delete_hover(self, button, active, event=None):
+        """Paint a Delete button's BAD_TEXT hover on the label AND the icon.
+
+        CTk recolours only the background on hover and it fires <Enter>/<Leave>
+        once per part of the button, so the colour follows the real exit only:
+        a per-part event would flicker (v3-35, F18).
+        """
+        self._assert_main_thread()
+        if button is None or not button.winfo_exists():
+            return
+        if not active and event is not None and widgets.pointer_inside(
+                button, event.x_root, event.y_root):
+            return
+        colour = ui_theme.BAD_TEXT if active else ui_theme.MUTED
+        button.configure(text_color=colour,
+                         image=self._icon_image("trash", colour))
+
+    def _paint_card_test_error(self, entry=None):
+        """Show the Test failure under the card it belongs to (v3-35, F26).
+
+        The label is gridded only while it says something (v3-33 F11: an empty
+        label reserves its row), so a passed Test gives the space back.
+        """
+        self._assert_main_thread()
+        rows = [entry] if entry is not None else self.editor_rows
+        for row in rows:
+            label = row.get("test_error")
+            if label is None or not label.winfo_exists():
+                continue
+            mine = (self.action_test_message
+                    and row["command"].phrase == self.action_test_phrase)
+            self._notice(label, self.action_test_message if mine else "")
+
     def _render_command_switches(self, state):
         """Sync every card switch with the loaded commands (never runs apply).
 
@@ -2619,7 +2773,10 @@ class StatusWindow:
         # only). Its state is the window's `more_open`, so a structural rebuild
         # ("Type it instead") keeps whatever the user chose.
         self.more_options_button = self._link_button(
-            card, MORE_OPTIONS_CLOSED, self._toggle_more_options)
+            card, MORE_OPTIONS_LABEL, self._toggle_more_options,
+            image=self._icon_image(MORE_OPTIONS_CLOSED_ICON,
+                                   ui_theme.ACCENT_TEXT),
+            width=118)
         self.more_options_button.grid(row=11, column=0, sticky="w", padx=14,
                                       pady=(8, 0))
         self.more_summary_label = ctk.CTkLabel(
@@ -2870,9 +3027,11 @@ class StatusWindow:
             return
         button = self.more_options_button
         if button is not None and button.winfo_exists():
-            text = MORE_OPTIONS_OPEN if self.more_open else MORE_OPTIONS_CLOSED
-            if button.cget("text") != text:
-                button.configure(text=text)
+            icon = (MORE_OPTIONS_OPEN_ICON if self.more_open
+                    else MORE_OPTIONS_CLOSED_ICON)
+            image = self._icon_image(icon, ui_theme.ACCENT_TEXT)
+            if button.cget("image") is not image:
+                button.configure(image=image)
         if self.more_open:
             frame.grid()
         else:
@@ -3090,14 +3249,16 @@ class StatusWindow:
         if not 0 <= index < len(state["commands"]):
             return
         self.action_test_message = ""
-        self._paint_editor_notice()
+        self.action_test_phrase = None
+        self._paint_card_test_error()
         self.controller.test_command(state["commands"][index])
 
     def _adopt_action_test_error(self):
-        """Move the controller's Test failure into the editor notice (v3-16).
+        """Move the controller's Test failure under its card (v3-35, F26).
 
         Read and cleared like `sound_test_error`: never part of the rebuild
-        key, so a failed Test does not destroy every card.
+        key, so a failed Test does not destroy every card. The sentence and the
+        phrase it belongs to are painted on that card's own line.
         """
         self._assert_main_thread()
         failure = self.controller.action_test_error
@@ -3105,7 +3266,10 @@ class StatusWindow:
             return
         self.controller.action_test_error = None
         self.action_test_message = failure
-        self._paint_editor_notice()
+        self.action_test_phrase = getattr(self.controller,
+                                         "action_test_phrase", None)
+        self.controller.action_test_phrase = None
+        self._paint_card_test_error()
 
     def _paint_editor_notice(self):
         """The tab's notice line, updated in place (no card rebuild)."""
@@ -3119,8 +3283,6 @@ class StatusWindow:
             lines.append(SETTINGS_BROKEN)
         elif self.apply_message:
             lines.append(self.apply_message)
-        if self.action_test_message:
-            lines.append(self.action_test_message)
         notice = "\n".join(lines)
         if notice != self.editor_notice:
             self.editor_notice = notice
@@ -4960,13 +5122,16 @@ class StatusWindow:
             border_color=ui_theme.BANNER_BORDER[spec["kind"]])
         banner.grid(row=row, column=0, sticky="ew", pady=(0, 10))
         banner.grid_columnconfigure(1, weight=1)
+        icon = None
         if spec["kind"] == "ok":
-            icon, badge, icon_text = "\u2713", ui_theme.OK, "#ffffff"
+            text, badge, icon_text = "", ui_theme.OK, "#ffffff"
+            icon = self._icon_image("check", "#ffffff", size=11)
         elif error:
-            icon, badge, icon_text = "!", ui_theme.BAD, "#ffffff"
+            text, badge, icon_text = "!", ui_theme.BAD, "#ffffff"
         else:
-            icon, badge, icon_text = "!", ui_theme.WARN, "#1a1a1a"
-        ctk.CTkLabel(banner, text=icon, width=16, height=16, corner_radius=8,
+            text, badge, icon_text = "!", ui_theme.WARN, "#1a1a1a"
+        ctk.CTkLabel(banner, text=text, image=icon, width=16, height=16,
+                     corner_radius=8,
                      fg_color=badge, text_color=icon_text,
                      font=ui_theme.font(11, "bold")).grid(
             row=0, column=0, sticky="n", padx=(10, 8), pady=10)
@@ -4993,15 +5158,17 @@ class StatusWindow:
             retry.grid(row=0, column=2, sticky="e", padx=(4, 10), pady=10)
         if spec["dismiss"]:
             dismiss = ctk.CTkButton(
-                banner, text="\u2715", width=18, height=18, corner_radius=5,
+                banner, text="", image=self._icon_image("close",
+                                                         ui_theme.MUTED),
+                width=20, height=20, corner_radius=5,
                 fg_color="transparent", hover_color=ui_theme.SURFACE_2,
-                text_color=ui_theme.MUTED, border_width=0,
-                font=ui_theme.font(ui_theme.FONT_LABEL),
+                border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
                 command=(self.dismiss_update_clicked
                          if spec.get("update")
                          else self.dismiss_mic_warning_clicked))
             dismiss.grid(row=0, column=3 if install is not None else 2,
                          sticky="ne", padx=(4, 6), pady=6)
+            widgets.Tooltip(dismiss, DISMISS_TOOLTIP)
         return {"kind": spec["kind"], "frame": banner, "label": label,
                 "retry": retry, "dismiss": dismiss, "install": install}
 
@@ -5218,7 +5385,9 @@ class StatusWindow:
         key = tuple((entry["time"], entry["phrase"], entry["confidence"],
                      entry["outcome"], entry.get("hotkey"),
                      entry.get("action_type", "hotkey"),
-                     entry.get("action_label", "")) for entry in entries)
+                     entry.get("action_label", ""),
+                     self._recent_threshold(entry))
+                    for entry in entries)
         if key == self._rendered.get("recent"):
             return
         self._rendered["recent"] = key
@@ -5281,7 +5450,9 @@ class StatusWindow:
                                            borderwidth=0,
                                            highlightthickness=0),
                "chip": widgets.Chip(frame),
-               "token": None}
+               "token": None,
+               "entry": None,
+               "link": False}
         row["time"].grid(row=0, column=0, sticky="w",
                          padx=(int(8 * scale), 0))
         row["phrase"].grid(row=0, column=1, sticky="w",
@@ -5331,6 +5502,16 @@ class StatusWindow:
         """Give one reused row this entry's four cells (no widget is created)."""
         self._assert_main_thread()
         token, chip_text = self._row_outcome(entry)
+        # v3-35 (F22): a low-confidence row names ITS command's threshold and
+        # opens that command's editor; a deleted command keeps today's chip.
+        index = None
+        if token == "bad" and entry["confidence"] is not None:
+            match = self._recent_command(entry["phrase"])
+            if match is not None:
+                index, command = match
+                chip_text = LOW_CONFIDENCE_CHIP.format(
+                    percent=round(entry["confidence"] * 100),
+                    threshold=round(command.min_confidence * 100))
         surface = self._recent_colour(ui_theme.SURFACE)
         row["frame"].grid()
         row["time"].configure(text=self._clock(entry["time"]))
@@ -5342,7 +5523,66 @@ class StatusWindow:
         row["confidence"].configure(
             text="\u2014" if confidence is None else f"{round(confidence * 100)}%")
         row["token"] = token
+        row["entry"] = entry
         row["chip"].configure(text=chip_text, token=token, surface=surface)
+        self._set_recent_link(row, index)
+
+    def _recent_command(self, phrase):
+        """(index, command) the row's phrase names, or None (never raises).
+
+        The editor's own command list, so an index clicked from a row is the
+        index `edit_command_clicked` expects (the running listener's copy is a
+        different shape and may be empty while paused).
+        """
+        wanted = str(phrase or "").strip().lower()
+        if not wanted:
+            return None
+        for index, command in enumerate(
+                self.controller.editor_state()["commands"]):
+            phrases = [command.phrase]
+            phrases.extend(getattr(command, "aliases", ()) or ())
+            if any(str(name).strip().lower() == wanted
+                   for name in phrases if name):
+                return index, command
+        return None
+
+    def _recent_threshold(self, entry):
+        """The matching command's threshold, part of the render key (F22)."""
+        match = self._recent_command(entry["phrase"])
+        return None if match is None else match[1].min_confidence
+
+    def _set_recent_link(self, row, index):
+        """Make a row clickable only while its command exists (F22).
+
+        Rows are reused in place, so a row that switches to a fired or a
+        deleted command must lose the binding AND the hand cursor.
+        """
+        self._assert_main_thread()
+        clickable = index is not None
+        if bool(row.get("link")) == clickable:
+            return
+        row["link"] = clickable
+        parts = (row["frame"], row["time"], row["phrase"], row["confidence"],
+                 row["chip"].canvas)
+        for widget in parts:
+            if clickable:
+                widget.configure(cursor="hand2")
+                widget.bind("<Button-1>",
+                            lambda event, target=row:
+                            self._recent_row_clicked(target))
+            else:
+                widget.configure(cursor="")
+                widget.unbind("<Button-1>")
+
+    def _recent_row_clicked(self, row):
+        """A clickable Recent row: open that command's editor (F22)."""
+        self._assert_main_thread()
+        entry = row.get("entry")
+        match = None if entry is None else self._recent_command(entry["phrase"])
+        if match is None:
+            return
+        self.show_commands_tab()
+        self.edit_command_clicked(match[0])
 
     @staticmethod
     def _row_outcome(entry):
@@ -5756,6 +5996,16 @@ class StatusWindow:
         folder = os.path.dirname(path) or path
         self._open_settings(folder)
 
+    def open_help_clicked(self):
+        """About's Help link: open the repo README in the default browser.
+
+        The opener is the injected `open_url` seam, resolved HERE (L67) so a
+        test injects it and the real `actions._open_default_browser` is guarded
+        by tests/conftest.py's no_real_action fixture.
+        """
+        self._assert_main_thread()
+        (self._open_url or actions._open_default_browser)(HELP_URL)
+
     # ---- export / import the whole settings file (v3-22) -------------------
     def export_settings_clicked(self):
         """About's Export: pick a file, then write it on a worker thread.
@@ -5829,7 +6079,7 @@ class StatusWindow:
                                         + (self._settings_transfer_path or ""))
             else:
                 self.settings_notice = (SETTINGS_EXPORT_FAILED
-                                        + (message or "unknown error"))
+                                        + (message or "Unknown error"))
         elif ok:
             # Adopt the imported theme BEFORE the next repaint, so _render_theme
             # does not report a theme change the file does not hold.
@@ -5840,7 +6090,7 @@ class StatusWindow:
             self.settings_notice = SETTINGS_IMPORTED
         else:
             self.settings_notice = (SETTINGS_IMPORT_FAILED
-                                    + (message or "unknown error"))
+                                    + (message or "Unknown error"))
         self._render_settings_notice(MUTED if ok else WARNING)
         if kind == REQUEST_IMPORTED and ok:
             self._paint_editor()
```

## Gate 1 decision (Architect)

APPROVE — plan covers all F18/F22/F24–F29/F34 requirements cleanly within scope and guards.

Notes for builder:
- **Help URL (answering Question for Architect):** Keep `https://github.com/LRGEX/Voice-Commands#readme` as specified in EXPECTED #7, and do not add `README.md` in this item (out of scope; the Architect will handle `README.md` before the next release). Use an injectable `open_url` seam defaulting to `actions._open_default_browser` so `tests/conftest.py`'s `no_real_action` guard covers it automatically.
- **`ui_icons.py` icon set:** Include `check` and `close` alongside `pencil`, `trash`, `refresh`, `chevron_right`, and `chevron_down` so the banner `✓`/`✕` glyphs (plan step 2) are also drawn icons.
- **Recent row pooling (F22):** Look up `entry["phrase"]` across both `cmd.phrase` and `cmd.aliases` (case-insensitive). Because Recent rows are updated in place, explicitly unbind `<Button-1>` and reset `cursor=""` whenever a row switches to a non-clickable state (fired or deleted command).
- **Card-local test error (F26):** Collapse the card row-5 error label with `grid_remove()` when empty so it takes no vertical space (consistent with v3-33 F11).
- **Tooltip lifecycle:** Cancel any pending `after` job and hide/clean up on `<Destroy>` as well as leave/click/`hide()`/`<Unmap>` so no `Toplevel` leaks on `shared_root` during tests.
- **Regression test name:** Prefer `test_V335_REG_copy_icons_help_and_local_test_error` to match item `v3-35`.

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
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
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
- L74 A new test file with its own mapped root joins `tests/test_suite_hygiene.py::MAPPED_ROOT_MODULES` in the same change.
  Tk focus: CTk outer frames report takefocus 0; `grid_remove()` keeps focus on the hidden child (hand it to the disclosure);
  CTkOptionMenu/SegmentedButton refuse border_color (use a carrier frame). An armed recorder owns every key. (v3-34)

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