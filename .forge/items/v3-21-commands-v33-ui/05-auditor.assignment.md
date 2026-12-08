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

TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Commands tab UI cannot toggle individual commands on/off, cannot view or edit command aliases or "Fire again after silence" settings, and editing+saving a command in the inline editor currently drops `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` back to defaults.
REPRO: Open the Commands tab in `window.StatusWindow` with a command that has `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`. Click Edit, then click Save without changing anything. Inspect saved `settings.json`: all 4 v3.3 fields were silently reset to defaults (`enabled=True`, `aliases=()`, `refire_on_silence=False`, `silence_delay_sec=2.0`) because `window._form_command()` does not carry them. There is also no per-command ON/OFF switch on cards and no editor inputs for aliases or silence re-fire.
SCOPE: window.py, tests/test_commands_v33_ui.py (new), existing window tests only if a card/editor contract needs updating. Do NOT touch settings.py, listener.py, controller.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Per-command ON/OFF switch on each command card:
   - Each command card in `window.py` has a `widgets.Switch` (same high-contrast styling as the master Listening switch: `ui_theme.SWITCH_OFF` / `ui_theme.SWITCH_ON`, `border_width=0`, track-coloured ring) bound to `cmd.enabled`.
   - Toggling the switch calls `controller.set_command_enabled(index, enabled)` on the Tk main thread, persisting `enabled` atomically and restarting the listener if listening (disabled when `broken` settings).
   - A disabled command card shows a muted/dimmed appearance (e.g., `ui_theme.MUTED` phrase text color and an `"Off"` / `"Disabled"` status badge or visual cue) so disabled commands are unmistakably distinct from enabled ones in both Dark and Light themes.
2. Card badges for aliases and silence re-fire:
   - When `cmd.aliases` is non-empty, the card shows a compact aliases summary (e.g. `Also: "clip that"` or `Also: "a", "b"` — truncated cleanly if long) so the user can see extra phrases at a glance.
   - When `cmd.refire_on_silence` is `True`, the card shows a compact badge (e.g. `Auto-refire: 2s silence` or `Re-fire after 2s silence`, formatting integer seconds cleanly like `2s` and decimals like `1.5s`).
   - When `aliases` is empty and `refire_on_silence` is `False`, neither badge is shown (no extra clutter on existing commands).
3. Inline editor controls for Aliases and "Fire again after silence":
   - **Aliases (optional)**: `CTkEntry` (comma-separated phrases, e.g. `clip that, save clip`) with live inline problem label (wired through `_update_form` `by_field["aliases"]`) and vocabulary warning if any alias word is unknown to the loaded Vosk model (`unknown_words(model, alias)`).
   - **Fire again after silence**: `CTkCheckBox` (or `widgets.Switch`) bound to `refire_on_silence_var` + **Silence delay (s)** `CTkEntry` bound to `silence_delay_var` (default `"2.0"` / `"2"`), with live inline problem label (wired through `_update_form` `by_field["silence_delay_sec"]` / `by_field["refire_on_silence"]`). When the checkbox is unchecked, the delay entry is disabled (or hidden via `grid_remove()`/`grid()`, never rebuilding the editor card per L64) and does not block Save.
   - Editing a command populates `aliases_var`, `refire_on_silence_var`, `silence_delay_var`, and preserves the command's current `enabled` state (editing a disabled command does NOT re-enable it; adding a new command defaults `enabled=True`).
4. Round-trip preservation (`_form_command` + `_update_form` + `_editor_key`):
   - `_form_command()` carries `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` onto `settings.Command(...)`.
   - `_update_form()` maps `settings.validate_command` / `settings.validate_commands` problems for `"aliases"`, `"refire_on_silence"`, and `"silence_delay_sec"` to their inline problem labels (including cross-command duplicate phrase/alias errors) and disables Save while any error exists.
   - `_editor_key` (card rebuild key) includes `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` so toggling or saving immediately updates cards without stale display.
   - Activity tab `refire` triggers (if `event.get("refire")` or normal `triggered` event) still render cleanly in Recent/Last trigger without crashing.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_commands_v33_ui.py`, create ONE module-scoped `StatusWindow` fixture (using `shared_root` from `conftest.py` and `close_controller()` in teardown), resetting controller settings/state between tests instead of constructing a fresh `StatusWindow` per test. Keep total runtime of `tests/test_commands_v33_ui.py` under ~5 seconds.
   - Never open real OS dialogs, real mic streams, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_commands_v33_ui.py` includes a `V321_REG` test that opens the inline editor on a command with `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`, saves it without modification, and asserts all 4 fields are preserved in `settings.json` (fails pre-fix because `_form_command()` drops them back to defaults).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG`

## Builder diff (1ea596e1a2ead1cd95a2c59ff8e76b50151b7e42..722e4c1dc7abd9e0c11d16c7090e67333d93df44)

```
diff --git a/tests/test_commands_v33_ui.py b/tests/test_commands_v33_ui.py
new file mode 100644
index 0000000..6b8797d
--- /dev/null
+++ b/tests/test_commands_v33_ui.py
@@ -0,0 +1,209 @@
+"""The Commands tab's v3.3 controls (v3-21): ON/OFF, aliases, silence re-fire.
+
+ONE module-scoped StatusWindow on the session's shared root (L68): the window
+and its controller are built once and every test reloads the settings file and
+resets the controller state instead. No listener is started, no microphone is
+opened and no OS dialog is ever shown (tests/conftest.py guards all three).
+
+The regression reaches the defect through the PRE-EXISTING editor path only
+(edit_command_clicked + form_save_clicked), so the fail-before run fails on the
+saved file, never on a missing widget or module (L18).
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import settings as settings_module
+
+PHRASE = "discord clip that"
+COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
+           "action_value": "", "action_args": "", "enabled": True,
+           "aliases": [], "refire_on_silence": False,
+           "silence_delay_sec": 2.0}
+V33_COMMAND = dict(COMMAND, enabled=False, aliases=["clip that"],
+                   refire_on_silence=True, silence_delay_sec=3.0)
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+@pytest.fixture(scope="module")
+def command_window(shared_root, model, tmp_path_factory):
+    """ONE real StatusWindow on the shared root, with its own settings file."""
+    folder = tmp_path_factory.mktemp("v321")
+    path = folder / "settings.json"
+    path.write_text(json.dumps({"commands": [COMMAND]}), encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = app_helpers.make_window(controller, root=shared_root)
+    try:
+        yield window, controller, path
+    finally:
+        app_helpers.close_controller(controller)
+        app_helpers.discard_window(window, shared_root)
+
+
+@pytest.fixture
+def window(command_window):
+    """The module window with every piece of per-test state reset."""
+    window, controller, path = command_window
+    if window.form_open:
+        window.form_cancel_clicked()
+    window.pending_delete = None
+    window.apply_message = ""
+    window.action_test_message = ""
+    window.touched = {}
+    controller.clear_history()
+    controller.last_trigger = None
+    return window, controller, path
+
+
+def load_commands(controller, window, path, commands):
+    """Write the file, load it through the real controller apply path, repaint."""
+    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
+    config, errors = settings_module.load(str(path))
+    assert errors == []
+    ok, message = controller.apply_settings(config)
+    assert ok, message
+    window._editor_key = None
+    window.drain()
+
+
+def row_for(window, index):
+    return next(row for row in window.editor_rows if row["index"] == index)
+
+
+# ---- the regression: edit+save must keep the v3.3 fields ------------------
+
+def test_V321_REG_edit_save_keeps_v33_fields(window):
+    """REGRESSION: V321_REG - saving an untouched edit keeps all four fields."""
+    window, controller, path = window
+    load_commands(controller, window, path, [V33_COMMAND])
+    editor_helpers.open_commands(window)
+    window.edit_command_clicked(0)
+    assert window.form_open
+    assert editor_helpers.save_form(window, controller) == ""
+
+    on_disk = written(path)["commands"][0]
+    assert on_disk["enabled"] is False
+    assert on_disk["aliases"] == ["clip that"]
+    assert on_disk["refire_on_silence"] is True
+    assert on_disk["silence_delay_sec"] == 3.0
+
+    # Editing a disabled command never re-enables it; a NEW one defaults to on.
+    window.add_command_clicked()
+    editor_helpers.fill_form(window, "save the clip", "ctrl+f2", 0.9, "3")
+    assert editor_helpers.save_form(window, controller) == ""
+    assert written(path)["commands"][-1]["enabled"] is True
+
+
+# ---- the card: switch, muted look and badges -----------------------------
+
+def test_the_card_switch_turns_a_command_off_and_on_again(window):
+    window, controller, path = window
+    load_commands(controller, window, path, [COMMAND])
+    editor_helpers.open_commands(window)
+    tokens = app_helpers.tray_module("ui_theme")
+    card = row_for(window, 0)
+    assert card["switch"].get() == 1
+    assert not card["status"].grid_info()
+
+    card["switch"].toggle()                     # the user's click
+    assert window.apply_running is True, "the switch started no apply"
+    editor_helpers.wait_for_apply(window, controller)
+
+    assert written(path)["commands"][0]["enabled"] is False
+    card = row_for(window, 0)
+    assert card["switch"].get() == 0
+    assert card["status"].grid_info()
+    assert card["status"].cget("text") == "Off"
+    assert card["phrase"].cget("text_color") == tokens.MUTED
+
+    card["switch"].toggle()
+    editor_helpers.wait_for_apply(window, controller)
+    assert written(path)["commands"][0]["enabled"] is True
+    card = row_for(window, 0)
+    assert card["switch"].get() == 1
+    assert not card["status"].grid_info()
+    assert card["phrase"].cget("text_color") == tokens.TEXT
+
+
+def test_cards_show_alias_and_refire_badges_only_when_set(window):
+    window, controller, path = window
+    load_commands(controller, window, path, [
+        dict(V33_COMMAND, enabled=True, silence_delay_sec=1.5)])
+    editor_helpers.open_commands(window)
+    card = row_for(window, 0)
+    assert card["aliases"].cget("text") == 'Also: "clip that"'
+    assert card["refire"].cget("text") == "Auto-refire: 1.5s silence"
+
+    load_commands(controller, window, path, [COMMAND])
+    card = row_for(window, 0)
+    assert card["aliases"] is None
+    assert card["refire"] is None
+
+
+# ---- the editor: aliases and silence re-fire -----------------------------
+
+def test_the_editor_round_trips_aliases_and_refire(window):
+    window, controller, path = window
+    load_commands(controller, window, path, [V33_COMMAND])
+    editor_helpers.open_commands(window)
+    window.edit_command_clicked(0)
+    assert window.aliases_var.get() == "clip that"
+    assert window.refire_on_silence_var.get() is True
+    assert window.silence_delay_var.get() == "3"
+    assert window.silence_delay_row.grid_info()
+
+    window.aliases_var.set(PHRASE)              # duplicates the command phrase
+    assert "duplicates the command phrase" in \
+        window.aliases_problem_label.cget("text")
+    assert window.form_save_button.cget("state") == "disabled"
+
+    window.aliases_var.set("zzqx foobar")       # unknown to the model
+    assert "zzqx" in window.aliases_problem_label.cget("text")
+    assert window.form_save_button.cget("state") == "disabled"
+
+    window.aliases_var.set("clip that")         # known words, no duplicate
+    assert window.form_save_button.cget("state") == "normal"
+
+    window.silence_delay_var.set("0")           # below the allowed minimum
+    assert window.silence_delay_problem_label.cget("text") != ""
+    assert window.form_save_button.cget("state") == "disabled"
+
+    window.silence_delay_var.set("3")
+    assert window.form_save_button.cget("state") == "normal"
+
+    # Unchecked: the delay row hides and unusable text must not block Save;
+    # the stored valid 3.0 is preserved.
+    window.refire_on_silence_var.set(False)
+    assert not window.silence_delay_row.grid_info()
+    window.silence_delay_var.set("not a number")
+    assert window.form_save_button.cget("state") == "normal"
+    assert editor_helpers.save_form(window, controller) == ""
+    on_disk = written(path)["commands"][0]
+    assert on_disk["aliases"] == ["clip that"]
+    assert on_disk["refire_on_silence"] is False
+    assert on_disk["silence_delay_sec"] == 3.0
+
+
+# ---- Activity: an automatic re-fire trigger renders cleanly --------------
+
+def test_activity_renders_an_auto_refire_trigger(window):
+    window, controller, path = window
+    load_commands(controller, window, path, [COMMAND])
+    controller.events.put({"type": "triggered", "phrase": PHRASE,
+                           "hotkey": "alt+c", "confidence": 0.9,
+                           "auto_refire": True})
+    assert app_helpers.wait_until(lambda: len(controller.history) == 1)
+    window.current_tab = app_helpers.tray_module("window").ACTIVITY_TAB
+    window._dirty = True
+    window.drain()
+    entry = controller.snapshot()["history"][0]
+    assert entry["auto_refire"] is True
+    assert window.recent_rows[0]["phrase"].cget("text") == PHRASE
+    assert window.recent_rows[0]["chip"]._text == "Pressed Alt+C"
diff --git a/window.py b/window.py
index 879943d..442036d 100644
--- a/window.py
+++ b/window.py
@@ -88,6 +88,7 @@ The v2 shell (v2-01), MEASURED in the same CustomTkinter 6.0.0:
 """
 
 import ctypes
+import dataclasses
 import gc
 import math
 import os
@@ -165,6 +166,15 @@ PICK_APP_LABEL = "Pick running app"
 APPS_HELP = "Empty = any app (e.g. Wow.exe)"
 NO_RUNNING_APPS = "No running apps found"
 APPS_BADGE_PREFIX = "Only in: "
+# v3-21: the per-command ON/OFF switch, alias summary and silence re-fire badge.
+CARD_OFF_STATUS = "Off"
+ALIASES_BADGE_PREFIX = "Also: "
+REFIRE_BADGE = "Auto-refire: {delay:g}s silence"
+CARD_ALIAS_MAX = 38
+ALIASES_FIELD_LABEL = "Aliases (optional)"
+ALIASES_HELP = "Comma-separated extra phrases (e.g. clip that, save clip)"
+REFIRE_FIELD_LABEL = "Fire again after silence"
+SILENCE_DELAY_LABEL = "Silence delay (s)"
 # Tk has no CSS text-overflow: in the 480 px window a card line fits ~44
 # characters at FONT 14 bold, so the card ellipsizes past that (design .cmd
 # .phrase :146 ellipsizes ON OVERFLOW). The Recent tab keeps its own limit.
@@ -516,6 +526,8 @@ class StatusWindow:
         self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
         self.touched = {}               # field -> the user changed it
         self._stored_confidence = None  # the edited command's stored value
+        self._stored_silence_delay = None  # the edited command's stored delay
+        self._editing_enabled = True    # the edited command's enabled state
         self._loading_form = False      # populating the form, not the user
         self._syncing_confidence = False
         self._recorder_binding = None
@@ -1098,6 +1110,11 @@ class StatusWindow:
             master=self.root, value=actions.MEDIA_LABELS["play_pause"])
         self.action_value_var = tkinter.StringVar(master=self.root)
         self.action_args_var = tkinter.StringVar(master=self.root)
+        self.aliases_var = tkinter.StringVar(master=self.root)
+        self.refire_on_silence_var = tkinter.BooleanVar(master=self.root,
+                                                        value=False)
+        self.silence_delay_var = tkinter.StringVar(master=self.root,
+                                                   value="2")
         # The slider works in whole percent (design 50-100 %) and this variable
         # is its ONLY input: CTkSlider.set() writes the variable but never calls
         # command= (ctk_slider.py:372-402, L23), so the % label reads the trace.
@@ -1111,6 +1128,11 @@ class StatusWindow:
             "write", lambda *args: self._field_changed("cooldown_sec"))
         self.apps_var.trace_add(
             "write", lambda *args: self._field_changed("apps"))
+        self.aliases_var.trace_add(
+            "write", lambda *args: self._field_changed("aliases"))
+        self.refire_on_silence_var.trace_add("write", self._refire_changed)
+        self.silence_delay_var.trace_add(
+            "write", lambda *args: self._field_changed("silence_delay_sec"))
         self.action_type_var.trace_add("write", self._action_type_changed)
         self.media_key_var.trace_add(
             "write", lambda *args: self._field_changed("action_value"))
@@ -1586,6 +1608,7 @@ class StatusWindow:
                self.pending_delete, self.form_open, self.editing_index,
                self.hotkey_mode, model is None, self.controller.model_error)
         if key == self._editor_key:
+            self._render_command_switches(state)
             return
         self._editor_key = key
         self.recording = False                 # the widgets that showed it go
@@ -1602,6 +1625,13 @@ class StatusWindow:
         self.app_picker_buttons = []
         self.apps_problem_label = None
         self.app_picker_notice_label = None
+        self.aliases_entry = None
+        self.aliases_problem_label = None
+        self.refire_checkbox = None
+        self.refire_problem_label = None
+        self.silence_delay_row = None
+        self.silence_delay_entry = None
+        self.silence_delay_problem_label = None
         # v3-16: the action selector's widgets die with the card.
         self.action_type_menu = None
         self.hotkey_panel = None
@@ -1631,6 +1661,7 @@ class StatusWindow:
         self.add_button.configure(
             state="disabled" if broken or self.form_open or self.apply_running
             else "normal")
+        self._render_command_switches(state)
         self.delete_reason_label.configure(
             text=DELETE_LAST_REASON if last_one and not broken else "")
         self._paint_editor_notice()
@@ -1652,7 +1683,7 @@ class StatusWindow:
             card, text="\u201c" + self._ellipsis(command.phrase,
                                                 CARD_PHRASE_MAX) + "\u201d",
             anchor="w", font=ui_theme.font(14, "bold"),
-            text_color=ui_theme.TEXT)
+            text_color=ui_theme.TEXT if command.enabled else ui_theme.MUTED)
         phrase.grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
         meta = ctk.CTkFrame(card, fg_color="transparent")
         meta.grid(row=1, column=0, sticky="w", padx=(14, 6),
@@ -1704,16 +1735,65 @@ class StatusWindow:
                                 text_color=ui_theme.WARN)
             warn.grid(row=3 if command.apps else 2, column=0, sticky="w",
                       padx=(14, 6), pady=(0, 10))
+        aliases_badge = None
+        refire_badge = None
+        if command.aliases or command.refire_on_silence:
+            # v3-21: the badges live at card row 4: apps is row 2 and warn row 3
+            # (pinned by tests/test_app_filter_ui.py), and the actions column
+            # spans rows 0-3.
+            badges = ctk.CTkFrame(card, fg_color="transparent")
+            badges.grid(row=4, column=0, sticky="w", padx=(14, 6),
+                        pady=(0, 10))
+            badge_row = 0
+            if command.aliases:
+                text = ALIASES_BADGE_PREFIX + ", ".join(
+                    f'"{alias}"' for alias in command.aliases)
+                aliases_badge = ctk.CTkLabel(
+                    badges, text=self._ellipsis(text, CARD_ALIAS_MAX),
+                    anchor="w", justify="left", wraplength=300,
+                    font=ui_theme.font(11), text_color=ui_theme.MUTED)
+                aliases_badge.grid(row=badge_row, column=0, sticky="w")
+                badge_row += 1
+            if command.refire_on_silence:
+                refire_badge = ctk.CTkLabel(
+                    badges, text=REFIRE_BADGE.format(
+                        delay=command.silence_delay_sec),
+                    anchor="w", justify="left", wraplength=300,
+                    font=ui_theme.font(11), text_color=ui_theme.MUTED)
+                refire_badge.grid(row=badge_row, column=0, sticky="w")
         entry = {"index": index, "command": command, "card": card,
                  "phrase": phrase, "keys": keys, "warn": warn,
-                 "apps": apps_label,
+                 "apps": apps_label, "aliases": aliases_badge,
+                 "refire": refire_badge,
                  "confidence": confidence_label,
                  "cooldown": cooldown_label,
                  "action": action_badge, "test_button": None,
+                 "switch": None, "status": None,
                  "confirm": None, "confirm_delete": None, "confirm_keep": None}
         actions_row = ctk.CTkFrame(card, fg_color="transparent")
         actions_row.grid(row=0, column=1, rowspan=4, sticky="ne", padx=8,
                          pady=8)
+        # v3-21: the per-command ON/OFF switch, same styling as the master
+        # Listening switch; the status label makes a disabled card unmistakable.
+        toggle_row = ctk.CTkFrame(actions_row, fg_color="transparent")
+        toggle_row.grid(row=1, column=0, columnspan=3, sticky="e",
+                        pady=(6, 0))
+        status = ctk.CTkLabel(toggle_row, text=CARD_OFF_STATUS, anchor="e",
+                              font=ui_theme.font(11, "bold"),
+                              text_color=ui_theme.MUTED)
+        status.grid(row=0, column=0, padx=(0, 6))
+        if command.enabled:
+            status.grid_remove()
+        switch = widgets.Switch(
+            toggle_row, text="", width=36, switch_width=36,
+            switch_height=20, corner_radius=10, border_width=0,
+            fg_color=ui_theme.SWITCH_OFF, progress_color=ui_theme.SWITCH_ON,
+            button_color=ui_theme.SWITCH_KNOB,
+            button_hover_color=ui_theme.SWITCH_KNOB,
+            command=lambda i=index: self.command_switch_clicked(i))
+        switch.grid(row=0, column=1, sticky="e")
+        entry["switch"] = switch
+        entry["status"] = status
         if self.pending_delete == index and not broken and not last_one:
             entry["confirm"] = ctk.CTkLabel(actions_row, text="Delete?",
                                             font=ui_theme.font(11),
@@ -1766,6 +1846,53 @@ class StatusWindow:
         self.editor_rows.append(entry)
         return entry
 
+    def _render_command_switches(self, state):
+        """Sync every card switch with the loaded commands (never runs apply).
+
+        Called on BOTH _render_editor paths: the rebuild and the early return, so
+        a refused click and an applied change both show the real saved state.
+        """
+        self._assert_main_thread()
+        commands = state["commands"]
+        blocked = bool(state["errors"]) or self.apply_running
+        for entry in self.editor_rows:
+            switch = entry.get("switch")
+            if switch is None or not switch.winfo_exists():
+                continue
+            index = entry["index"]
+            if not 0 <= index < len(commands):
+                continue
+            if commands[index].enabled:
+                switch.select()
+            else:
+                switch.deselect()
+            switch.configure(state="disabled" if blocked else "normal")
+
+    def command_switch_clicked(self, index):
+        """A card's ON/OFF switch: save `enabled` on APPLY_THREAD (non-blocking).
+
+        The same single apply path as the form's Save, but it leaves an unrelated
+        open editor card alone. A click while the file is broken, while an apply
+        runs, out of range, or that changes nothing only reverts the widget.
+        """
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        commands = state["commands"]
+        entry = next((row for row in self.editor_rows
+                      if row["index"] == index), None)
+        widget = entry.get("switch") if entry is not None else None
+        if (state["errors"] or self.apply_running
+                or not 0 <= index < len(commands) or widget is None):
+            self._render_command_switches(state)
+            return
+        wanted = bool(widget.get())
+        command = commands[index]
+        if wanted == command.enabled:
+            return
+        updated = list(commands)
+        updated[index] = dataclasses.replace(command, enabled=wanted)
+        self._start_apply(updated, state, closes_form=False)
+
     def _build_editor_card(self, parent, row, index):
         """The inline editor (design .editor): phrase, recorder, slider, stepper."""
         self._assert_main_thread()
@@ -2045,8 +2172,47 @@ class StatusWindow:
         self.app_picker_notice_label.grid_remove()
         self.apps_problem_label = self._form_message_label(card, 22)
 
+        # v3-21: the optional extra trigger phrases, comma-separated.
+        ctk.CTkLabel(card, text=ALIASES_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(
+            row=23, column=0, sticky="w", padx=14, pady=(10, 0))
+        self.aliases_entry = ctk.CTkEntry(
+            card, textvariable=self.aliases_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.aliases_entry.grid(row=24, column=0, sticky="ew", padx=14,
+                                pady=(4, 0))
+        self.aliases_problem_label = self._form_message_label(card, 25)
+
+        # v3-20's per-command automatic re-fire; the delay row is shown/hidden
+        # with grid_remove()/grid() (L64), never by rebuilding this card.
+        self.refire_checkbox = ctk.CTkCheckBox(
+            card, text=REFIRE_FIELD_LABEL, variable=self.refire_on_silence_var,
+            onvalue=True, offvalue=False, font=ui_theme.font(12),
+            text_color=ui_theme.TEXT, fg_color=ui_theme.ACCENT,
+            hover_color=ui_theme.ACCENT_2, border_color=ui_theme.BORDER,
+            corner_radius=4, checkbox_width=18, checkbox_height=18)
+        self.refire_checkbox.grid(row=26, column=0, sticky="w", padx=14,
+                                  pady=(10, 0))
+        self.silence_delay_row = ctk.CTkFrame(card, fg_color="transparent")
+        self.silence_delay_row.grid(row=27, column=0, sticky="ew", padx=14,
+                                    pady=(4, 0))
+        ctk.CTkLabel(self.silence_delay_row, text=SILENCE_DELAY_LABEL,
+                     anchor="w", font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0,
+                                                      sticky="w")
+        self.silence_delay_entry = ctk.CTkEntry(
+            self.silence_delay_row, textvariable=self.silence_delay_var,
+            width=72, height=30, justify="center",
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.silence_delay_entry.grid(row=0, column=1, sticky="w", padx=(8, 0))
+        self.refire_problem_label = self._form_message_label(card, 28)
+        self.silence_delay_problem_label = self._form_message_label(card, 29)
+
         buttons = ctk.CTkFrame(card, fg_color="transparent")
-        buttons.grid(row=23, column=0, sticky="w", padx=14, pady=(10, 12))
+        buttons.grid(row=30, column=0, sticky="w", padx=14, pady=(10, 12))
         self.form_cancel_button = ctk.CTkButton(
             buttons, text="Cancel", width=80, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -2063,7 +2229,7 @@ class StatusWindow:
         self.form_message_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             text_color=WARNING)
-        self.form_message_label.grid(row=24, column=0, sticky="ew", padx=14,
+        self.form_message_label.grid(row=31, column=0, sticky="ew", padx=14,
                                      pady=(0, 10))
         if self.hotkey_mode == "type":
             self.recorder_field.grid_remove()
@@ -2074,8 +2240,34 @@ class StatusWindow:
             self.type_instead_button.configure(text=TYPE_INSTEAD,
                                                command=self.type_instead_clicked)
         self._paint_action_panel()
+        self._paint_silence_delay()
         self._refresh_recorder_ui()
 
+    def _paint_silence_delay(self):
+        """Show the delay row only while re-fire is on; never rebuild (L64)."""
+        self._assert_main_thread()
+        row = self.silence_delay_row
+        if row is None or not row.winfo_exists():
+            return
+        if self.refire_on_silence_var.get():
+            row.grid()
+        else:
+            row.grid_remove()
+            if (self.silence_delay_problem_label is not None
+                    and self.silence_delay_problem_label.winfo_exists()):
+                self.silence_delay_problem_label.configure(
+                    text="", text_color=ui_theme.FAINT)
+
+    def _refire_changed(self, *args):
+        """The re-fire checkbox changed: show/hide the delay and re-validate."""
+        self._assert_main_thread()
+        if not self.form_open:
+            return
+        if not self._loading_form:
+            self.touched["refire_on_silence"] = True
+        self._paint_silence_delay()
+        self._update_form()
+
     def _skipped_text(self, phrase):
         """The design's warn line for a phrase the model cannot hear."""
         model = self.controller.model
@@ -2117,7 +2309,53 @@ class StatusWindow:
                                 apps=self._parsed_apps(),
                                 action_type=action_type,
                                 action_value=action_value,
-                                action_args=action_args)
+                                action_args=action_args,
+                                enabled=self._editing_enabled,
+                                aliases=self._parsed_aliases(),
+                                refire_on_silence=bool(
+                                    self.refire_on_silence_var.get()),
+                                silence_delay_sec=self._form_silence_delay())
+
+    def _parsed_aliases(self):
+        """The aliases field as a tuple: split on commas, strip, drop empties.
+
+        Invalid and duplicate tokens are KEPT so settings.validate_command names
+        each one (the same rule as _parsed_apps).
+        """
+        self._assert_main_thread()
+        text = self.aliases_var.get()
+        return tuple(part.strip() for part in text.split(",") if part.strip())
+
+    def _form_silence_delay(self):
+        """The delay value Save hands settings; a raw string when checked.
+
+        settings.validate_silence_refire checks the delay even when re-fire is
+        off, so an unchecked box whose text is unusable must not block Save:
+        keep a valid parsed value (so a stored 3.0 round-trips), else the stored
+        valid delay, else the default.
+        """
+        self._assert_main_thread()
+        text = self.silence_delay_var.get().strip()
+        try:
+            delay = float(text)
+        except ValueError:
+            delay = text
+        else:
+            if not math.isfinite(delay):
+                delay = text
+        if self.refire_on_silence_var.get():
+            return delay
+        if isinstance(delay, float):
+            if (settings.MIN_SILENCE_DELAY_SEC <= delay
+                    <= settings.MAX_SILENCE_DELAY_SEC):
+                return delay
+        stored = self._stored_silence_delay
+        if isinstance(stored, (int, float)) and not isinstance(stored, bool):
+            if (math.isfinite(stored)
+                    and settings.MIN_SILENCE_DELAY_SEC <= stored
+                    <= settings.MAX_SILENCE_DELAY_SEC):
+                return stored
+        return settings.DEFAULT_SILENCE_DELAY_SEC
 
     def _parsed_apps(self):
         """The apps field as a tuple: split on commas, strip, drop empties.
@@ -2235,6 +2473,19 @@ class StatusWindow:
         unknown = unknown_words(model, phrase)
         return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""
 
+    def _alias_vocabulary_problem(self, aliases):
+        """The editor's model check for every alias word (one helper, two callers)."""
+        self._assert_main_thread()
+        model = self.controller.model
+        if model is None or not aliases:
+            return ""
+        unknown = []
+        for alias in aliases:
+            for word in unknown_words(model, alias):
+                if word not in unknown:
+                    unknown.append(word)
+        return VOCABULARY_WARNING + ", ".join(unknown) if unknown else ""
+
     @staticmethod
     def _cooldown_extra(command):
         """The window's own 0-60 s cap (settings.py keeps its 0-or-more rule)."""
@@ -2276,7 +2527,8 @@ class StatusWindow:
         command = self._form_command()
         problems = settings.validate_command(command, others)
         by_field = {"phrase": [], "hotkey": [], "min_confidence": [],
-                    "cooldown_sec": [], "apps": [],
+                    "cooldown_sec": [], "apps": [], "aliases": [],
+                    "refire_on_silence": [], "silence_delay_sec": [],
                     "action_type": [], "action_value": [], "action_args": []}
         for problem in problems:
             for name in by_field:
@@ -2332,6 +2584,37 @@ class StatusWindow:
         self._set_field_message(
             self.apps_problem_label, " ".join(by_field["apps"]), "apps",
             help_text=APPS_HELP)
+        # v3-21: aliases (validation then vocabulary) and the silence re-fire
+        # settings. A stored problem shows at once when editing (gate 1 note 3).
+        alias_problem = " ".join(by_field["aliases"])
+        alias_vocabulary = ("" if alias_problem
+                            else self._alias_vocabulary_problem(command.aliases))
+        alias_full = " ".join(part for part in (alias_problem,
+                                                alias_vocabulary) if part)
+        if alias_full and (self.touched.get("aliases")
+                           or (self.editing_index is not None
+                               and alias_problem)):
+            self.aliases_problem_label.configure(text=alias_full,
+                                                text_color=ui_theme.BAD)
+        else:
+            self.aliases_problem_label.configure(text=ALIASES_HELP,
+                                                text_color=ui_theme.FAINT)
+        refire_problem = " ".join(by_field["refire_on_silence"])
+        self._set_field_message(self.refire_problem_label, refire_problem,
+                                "refire_on_silence")
+        if not self.refire_on_silence_var.get():
+            delay_problem = ""
+            self.silence_delay_problem_label.configure(text="",
+                                                      text_color=ui_theme.FAINT)
+        else:
+            delay_problem = " ".join(by_field["silence_delay_sec"])
+            if delay_problem and (self.touched.get("silence_delay_sec")
+                                  or self.editing_index is not None):
+                self.silence_delay_problem_label.configure(
+                    text=delay_problem, text_color=ui_theme.BAD)
+            else:
+                self.silence_delay_problem_label.configure(
+                    text="", text_color=ui_theme.FAINT)
         value = self.confidence_var.get()
         self.confidence_value_label.configure(text=f"{round(value * 100)}%")
         note = self._stored_confidence_note(command)
@@ -2341,6 +2624,7 @@ class StatusWindow:
         else:
             self.confidence_notice_label.grid_remove()
         blocked = (bool(problems) or bool(extra) or bool(vocabulary)
+                   or bool(alias_vocabulary) or bool(delay_problem)
                    or self.apply_running or bool(state["errors"]))
         self.form_save_button.configure(
             state="disabled" if blocked else "normal")
@@ -2410,6 +2694,8 @@ class StatusWindow:
         self.form_open = False
         self.editing_index = None
         self._stored_confidence = None
+        self._stored_silence_delay = None
+        self._editing_enabled = True
         self.hotkey_mode = "record"
         self._recorder_hint = ""
         # v3-11: the picker goes back to its closed, quiet state
@@ -2433,6 +2719,9 @@ class StatusWindow:
             self.confidence_var.set(0.9)
             self.cooldown_var.set("3")
             self.apps_var.set("")
+            self.aliases_var.set("")
+            self.refire_on_silence_var.set(False)
+            self.silence_delay_var.set("2")
             self.action_type_var.set(ACTION_TYPE_LABELS[actions.ACTION_HOTKEY])
             self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
             self.action_value_var.set("")
@@ -2441,6 +2730,8 @@ class StatusWindow:
             self._loading_form = False
         self.touched = {}
         self._stored_confidence = None
+        self._stored_silence_delay = None
+        self._editing_enabled = True
         self.hotkey_mode = "record"
         self._open_form()
 
@@ -2457,6 +2748,8 @@ class StatusWindow:
         # The slider cannot go below 50 %: a stored 42 % is raised by the form,
         # and _update_form says so instead of changing it silently (gate 1).
         self._stored_confidence = command.min_confidence
+        self._stored_silence_delay = command.silence_delay_sec
+        self._editing_enabled = command.enabled
         self._loading_form = True
         try:
             self.phrase_var.set(command.phrase)
@@ -2465,6 +2758,9 @@ class StatusWindow:
                                                 command.min_confidence)))
             self.cooldown_var.set(f"{command.cooldown_sec:g}")
             self.apps_var.set(", ".join(command.apps))
+            self.aliases_var.set(", ".join(command.aliases))
+            self.refire_on_silence_var.set(command.refire_on_silence)
+            self.silence_delay_var.set(f"{command.silence_delay_sec:g}")
             action_type = command.action_type
             self.action_type_var.set(ACTION_TYPE_LABELS.get(
                 action_type, ACTION_TYPE_LABELS[actions.ACTION_HOTKEY]))
@@ -2531,7 +2827,8 @@ class StatusWindow:
                   if index != self.editing_index]
         if (settings.validate_command(command, others)
                 or self._cooldown_extra(command)
-                or self._vocabulary_problem(command.phrase)):
+                or self._vocabulary_problem(command.phrase)
+                or self._alias_vocabulary_problem(command.aliases)):
             return
         commands = list(state["commands"])
         if self.editing_index is None:
```

## Gate 1 decision (Architect)

APPROVE — solid root-cause analysis and plan; reuse `_start_apply(..., closes_form=False)` for the card switch (off the Tk thread) and apply the edge-case guards below.

Notes for Builder and Auditor:
1. **Answer to Question (Acceptance 1 — card switch apply path)**: Reuse `_start_apply(commands, state, closes_form=False)` with `dataclasses.replace(cmd, enabled=wanted)` instead of calling `controller.set_command_enabled(...)` synchronously on the Tk main thread. Calling `set_command_enabled` directly on Tk would block up to ~2 s while stopping/starting the listener, violating the non-blocking Tk invariant (`window.py:3050`). `_start_apply(..., closes_form=False)` runs on `APPLY_THREAD` through the single `controller.apply_settings` path (atomic `settings.save()` + restart if listening + `REQUEST_APPLIED` repaint) without closing an unrelated open editor form. In `command_switch_clicked(index)`: guard `state["errors"]`, `self.apply_running`, index bounds, and no-op (`wanted == cmd.enabled`), and revert the switch widget via `_render_command_switches(state)` whenever a click is refused. Run `_render_command_switches(state)` on both the rebuild and early-return paths of `_render_editor`, and guard `entry.get("switch") is not None` (e.g., while `pending_delete` replaces `actions_row`).
2. **`silence_delay_sec` guard when `refire_on_silence` is unchecked (Trap 5 extension)**: `settings.validate_silence_refire(False, 0.1)` also rejects out-of-range finite numbers, not just unparseable strings. In `_form_command()`, when the checkbox is unchecked, keep the parsed finite float only if `settings.MIN_SILENCE_DELAY_SEC <= delay <= settings.MAX_SILENCE_DELAY_SEC` (so a stored valid delay like `3.0` round-trips untouched); otherwise fall back to the command's stored valid delay (or `settings.DEFAULT_SILENCE_DELAY_SEC`) so an unchecked box never blocks Save. When checked, pass the parsed/raw value straight through to `settings.validate_command` so invalid/out-of-range delays show inline and block Save. Hide/clear the delay error when unchecked.
3. **Alias vocabulary check in both `_update_form()` and `form_save_clicked()`**: Put the per-alias `unknown_words(model, alias)` check in one helper and call it in both `_update_form()` and `form_save_clicked()` (so a direct Save call cannot bypass it). Skip the alias vocabulary check when `command.aliases` is empty, when `by_field["aliases"]` already has a validation error, or when `model is None` (avoid duplicating `CHECKING_MODEL`/`MODEL_FAILED` onto `aliases_problem_label` since `phrase_problem_label` already carries it and blocks Save). When editing an existing command (`editing_index is not None`) that already has a stored alias/delay problem, show the error immediately rather than leaving Save silently disabled until the field is touched (matching `action_problem` at `window.py:2308`).
4. **Card layout & existing test pins**:
   - Keep `row["phrase"]` at `row=0` (`tests/test_app_filter_ui.py:155`) with `text` equal to the quoted phrase only (`tests/test_commands_cards.py:96`); place the `"Off"` status label separately (e.g., beside `phrase` inside a row-0 frame or in `meta`/`actions_row`).
   - Keep `apps` at card `row=2` and `warn` at `row=3` (or `2` without `apps`) with their exact existing `pady` whenever `aliases` is empty and `refire_on_silence` is `False` (`tests/test_app_filter_ui.py:149-155, 189-199`). Place the aliases/re-fire badges frame at card `row=4` only when at least one badge is active.
   - Keep `widgets.Switch` on cards only (with `switch_height == 2 * corner_radius`, e.g. `36x20 r10`, `border_width=0`, `SWITCH_OFF`/`SWITCH_ON`/`SWITCH_KNOB`, `>= 3:1` contrast in both Dark and Light themes) so existing `len(CTkSwitch) == 3` tests on unloaded controllers remain green.
5. **Widget lifecycle & test hygiene (L68)**: Reset all new editor-card widget attributes (`aliases_entry`, `aliases_problem_label`, `refire_checkbox`, `silence_delay_row`, `silence_delay_entry`, `silence_delay_problem_label`) to `None` in `_render_editor()` alongside the existing resets (`window.py:1595-1615`). In `tests/test_commands_v33_ui.py`, use one module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` teardown (target `< 5 s` total), pin Activity rendering of an `auto_refire=True` trigger event, and cite installed `customtkinter` paths for any new widget API used (e.g. `CTkCheckBox`).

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
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)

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