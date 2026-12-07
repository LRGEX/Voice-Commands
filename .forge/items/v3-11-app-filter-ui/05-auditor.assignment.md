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

ITEM: v3-11 Per-command foreground app filter UI (Commands tab cards + inline editor + running-app picker)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I46 (locked): Commands tab displays each command's optional foreground app filter and lets the user edit it (comma-separated exe names or pick from running apps; empty = any app).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-10-app-filter-core` added `Command.apps`, `settings.validate_apps`, `foreground_app.running_app_names()`, and `controller.snapshot()["commands"][i]["apps"]`, but `window.py` has no UI for `apps`. Worse, `window.py:1697 _form_command()` constructs `settings.Command(...)` without `apps`, so editing and saving a command that already has `apps` silently wipes `apps` back to `()`.

WANTED:
1. Command cards on the Commands tab (`window.py`):
   - When `command["apps"]` is non-empty, display a subtle muted badge/label on the card showing the app filter (e.g. `"Only in: Wow.exe"` or `"Only in: Wow.exe, Discord.exe"`).
   - When `command["apps"]` is empty, show no extra badge (keep today's clean card layout unchanged).
2. Inline command editor (`window.py`):
   - Add an optional **"Only in apps"** field (between Cooldown and Cancel/Save buttons):
     - A `CTkEntry` (`self.apps_entry`, bound to `self.apps_var`) where the user can enter comma-separated executable names (e.g. `Wow.exe, Cyberpunk2077.exe`); empty = any app.
     - A **"Pick running app"** control (`self.pick_app_button` or `CTkOptionMenu` / popup menu) that reads `self._list_running_apps()` (an injectable seam on `StatusWindow.__init__` defaulting to `foreground_app.running_app_names`, so tests never depend on live desktop windows) and appends the chosen exe name to `apps_var` (skipping case-insensitive duplicates). When no running apps are returned, handle gracefully (e.g. show a muted status/disabled option, never crash).
     - A validation message label (`self.apps_problem_label`) using `settings.validate_apps(...)` on the parsed comma-separated list (live validation: disables Save when invalid, shows the error once touched or on Save, shows subtle help text `"Empty = any app (e.g. Wow.exe)"` when valid/empty).
   - Opening the editor for an existing command populates `apps_var` with `", ".join(command["apps"])`. Opening for a new command starts empty `""`.
   - `_form_command()` parses `apps_var` (split on `,`, strip each non-empty token; note: if a token is invalid or there are duplicates, pass the parsed list/tuple through `settings.Command(..., apps=...)` so `settings.validate_command` / `validate_apps` catches every invalid entry cleanly!) and preserves `apps` on Save.
3. Theme & layout hygiene:
   - Use existing `ui_theme` tokens (`SURFACE_2`, `SURFACE_3`, `BORDER`, `TEXT`, `MUTED`, `FAINT`, `BAD`, `RADIUS_S`, `font(...)`).
   - Do not break existing theme-switch speed, scrollbar drag, or switch knob behaviour.

SCOPE: `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `foreground_app.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_apps`, injected `list_running_apps`; no visible window, no mic, no real keys):
- **REGRESSION**: editing and saving an existing command that has `apps=("Wow.exe",)` preserves `apps=("Wow.exe",)` in `settings.json` (fails pre-fix: `_form_command` drops `apps` to `[]`).
- Card display: a command with `apps=("Wow.exe", "Discord.exe")` renders the app-filter label on its card; a command with `apps=()` renders no app-filter label.
- Editor live validation: invalid entry (e.g. `C:\Wow.exe` or duplicate `Wow.exe, wow.exe`) shows error on `apps_problem_label` and disables `form_save_button`; valid input enables Save and persists `apps` atomically to `settings.json` + restarts the listener.
- Running-app picker (with injected `list_running_apps=lambda: ["Discord.exe", "Wow.exe"]`): picking `"Wow.exe"` appends it to `apps_var`; picking `"Wow.exe"` a second time does not duplicate it; empty running-app list does not raise.
- Existing `tests/test_commands_cards.py` and `tests/test_commands_editor.py` stay green.

OUT OF SCOPE: pause hotkey (`v3-12`/`v3-13`), recognition logic, tray menu, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (a0f1ffafde82eb77a488fb4b4484860c6b14726a..4098f16f8c8caf9d768a60f8f4923ef86401dfb8)

```
diff --git a/tests/test_app_filter_ui.py b/tests/test_app_filter_ui.py
new file mode 100644
index 0000000..1a97246
--- /dev/null
+++ b/tests/test_app_filter_ui.py
@@ -0,0 +1,368 @@
+"""v3-11: the per-command app filter in the Commands tab (badge, field, picker).
+
+Everything real: real CustomTkinter widgets on the pytest main thread (one
+withdrawn root for this module), real settings files under tmp_path, the real
+AppController, the real Vosk model and the real `settings.validate_apps`
+rules. Only the seam this item adds is injected -- the running-app list -- so
+no test walks the live desktop. No window is shown, no key is sent and no
+microphone opens (tests/conftest.py enforces that).
+
+The new attributes are reached through `pytest.fail(...)` guards, so the
+fail-before tree fails each test as a plain assertion, never as a missing
+name (L18); the REGRESSION test touches only pre-fix code until its
+settings.json assertion, which is the one that fails there.
+"""
+
+import inspect
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import settings
+
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
+APPS_HELP = "Empty = any app (e.g. Wow.exe)"
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+@pytest.fixture(scope="session")
+def apps_root():
+    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(apps_root):
+    """Build real windows on the shared root and tear their rows down afterwards."""
+    with app_helpers.windows_on(apps_root) as build:
+        yield build
+
+
+def require_apps_form(window):
+    """The OPEN editor card with the app-filter field, or a plain assertion (L18)."""
+    editor_helpers.require_form(window)
+    for name in ("apps_var", "apps_entry", "pick_app_button",
+                 "apps_problem_label", "app_picker_frame",
+                 "app_picker_notice_label"):
+        if getattr(window, name, None) is None:
+            pytest.fail("the app-filter form is not built yet", pytrace=False)
+    return window
+
+
+def build_with_picker(windows, controller, running_apps):
+    """A window with the injectable running-app seam, or a plain assertion (L18)."""
+    window_module = app_helpers.tray_module("window")
+    parameters = inspect.signature(
+        window_module.StatusWindow.__init__).parameters
+    if "list_running_apps" not in parameters:
+        pytest.fail("the running-app picker seam is not built yet", pytrace=False)
+    return windows(controller, list_running_apps=running_apps)
+
+
+def badge_texts(widget):
+    """Every "Only in ..." label anywhere below a card (a stray badge shows here)."""
+    import customtkinter as ctk
+
+    texts = []
+    for child in widget.winfo_children():
+        if isinstance(child, ctk.CTkLabel):
+            text = child.cget("text")
+            if isinstance(text, str) and text.startswith("Only in"):
+                texts.append(text)
+        texts.extend(badge_texts(child))
+    return texts
+
+
+def start_recording_factory(controller_module, path, model, starts):
+    """A real AppController whose factory records every listener start (config)."""
+
+    def factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(),
+            model=model, commands=config.commands)
+
+    controller = controller_module.AppController(settings_path=path,
+                                                 listener_factory=factory)
+    controller.use_model(model)
+    return controller
+
+
+# ---- REGRESSION: one Edit+Save must not wipe the stored filter -------------
+
+def test_edit_and_save_keeps_apps_APPFILTER_UI_REG(tmp_path, model, windows):
+    """REGRESSION: APPFILTER_UI_REG - Edit+Save keeps the command's apps filter.
+
+    Pre-fix `_form_command()` builds settings.Command without `apps`, so one
+    Edit+Save silently rewrites the stored filter back to [].
+    """
+    path = app_helpers.write_settings(tmp_path / "settings.json", [
+        {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+         "cooldown_sec": 3, "apps": ["Wow.exe"]}])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.edit_command_clicked(0)
+        assert window.form_open, "Edit opened no form"
+        assert editor_helpers.save_form(window, controller) == ""
+        on_disk = written(path)["commands"][0]
+        # the fail-before: pre-fix Save wrote apps: [] here
+        assert on_disk["apps"] == ["Wow.exe"], on_disk
+        # pre-fix never reaches this line; the form really carried the filter
+        if getattr(window, "apps_var", None) is None:
+            pytest.fail("the app-filter form is not built yet", pytrace=False)
+        assert window.apps_var.get() == "Wow.exe"
+    finally:
+        controller.exit()
+
+
+# ---- the card badge --------------------------------------------------------
+
+def test_the_command_card_shows_the_app_filter_label(tmp_path, model, windows):
+    """A command with apps shows a muted "Only in: A, B" line on its card."""
+    tokens = app_helpers.tray_module("ui_theme")
+    path = app_helpers.write_settings(tmp_path / "settings.json", [
+        {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+         "cooldown_sec": 3, "apps": ["Wow.exe", "Discord.exe"]}])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        row = window.editor_rows[0]
+        badge = row.get("apps")
+        assert badge is not None, "the card shows no app-filter label"
+        assert badge.cget("text") == "Only in: Wow.exe, Discord.exe"
+        assert badge.cget("text_color") == tokens.MUTED
+        info = badge.grid_info()
+        assert int(info["row"]) == 2
+        # the badge is this card's last row: bottom pad kept, top pad 0
+        # (CTk scales pady at grid time, scaling_base_class.py:65)
+        assert info["pady"] == (badge._apply_widget_scaling(0),
+                                badge._apply_widget_scaling(10))
+        assert int(row["phrase"].grid_info()["row"]) == 0
+    finally:
+        controller.exit()
+
+
+def test_a_command_without_apps_has_no_app_filter_label(tmp_path, model, windows):
+    """apps=(): today's clean card, not one "Only in" widget anywhere."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        row = window.editor_rows[0]
+        assert row.get("apps") is None
+        assert badge_texts(row["card"]) == []
+        assert row["warn"] is None
+    finally:
+        controller.exit()
+
+
+def test_the_app_filter_label_and_the_skip_line_share_the_card(tmp_path, model,
+                                                               windows):
+    """Skipped + apps: the badge sits at row 2, the warn line shifts to row 3."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", [
+        {"phrase": "zzqx clip that", "hotkey": "alt+c",
+         "min_confidence": 0.9, "cooldown_sec": 3, "apps": ["Wow.exe"]}])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        row = window.editor_rows[0]
+        assert row["warn"] is not None, "the skip line is missing"
+        badge = row.get("apps")
+        assert badge is not None, "the card shows no app-filter label"
+        assert int(badge.grid_info()["row"]) == 2
+        # a row below it (the warn line) leaves only the small pad on the badge
+        assert badge.grid_info()["pady"] == (badge._apply_widget_scaling(0),
+                                             badge._apply_widget_scaling(2))
+        assert int(row["warn"].grid_info()["row"]) == 3
+        assert row["warn"].grid_info()["pady"] == (
+            row["warn"]._apply_widget_scaling(0),
+            row["warn"]._apply_widget_scaling(10))
+        assert "Skipped" in row["warn"].cget("text")
+        assert badge_texts(row["card"]) == ["Only in: Wow.exe"]
+    finally:
+        controller.exit()
+
+
+# ---- live validation + save + restart --------------------------------------
+
+def test_apps_live_validation_blocks_bad_input_and_saves_the_good(tmp_path, model,
+                                                                 windows):
+    """A bad list disables Save with the rule's message; a good one saves + restarts."""
+    controller_module = app_helpers.tray_module("controller")
+    tokens = app_helpers.tray_module("ui_theme")
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    starts = []
+    controller = start_recording_factory(controller_module, path, model, starts)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(starts) == 1
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.edit_command_clicked(0)
+        require_apps_form(window)
+
+        # a path is not a plain executable name
+        window.apps_var.set("C:\\Wow.exe")
+        assert "must be a plain executable name" in \
+            window.apps_problem_label.cget("text")
+        assert window.apps_problem_label.cget("text_color") == tokens.BAD
+        assert window.form_save_button.cget("state") == "disabled"
+
+        # case-insensitive duplicates are one app
+        window.apps_var.set("Wow.exe, wow.exe")
+        assert "duplicate app" in window.apps_problem_label.cget("text")
+        assert window.apps_problem_label.cget("text_color") == tokens.BAD
+        assert window.form_save_button.cget("state") == "disabled"
+
+        # a good list: the help line, Save enabled
+        window.apps_var.set("Wow.exe")
+        assert window.apps_problem_label.cget("text") == APPS_HELP
+        assert window.apps_problem_label.cget("text_color") == tokens.FAINT
+        assert window.form_save_button.cget("state") == "normal"
+
+        assert editor_helpers.save_form(window, controller) == ""
+        assert written(path)["commands"][0]["apps"] == ["Wow.exe"]
+        loaded, errors = settings.load(path)
+        assert errors == [], errors              # the file is valid after the save
+        assert loaded.commands[0].apps == ("Wow.exe",)
+        # an apps-only change restarts the listener, exactly one run at a time
+        assert len(starts) == 2, "the apps change did not restart the listener"
+        assert starts[1].commands[0].apps == ("Wow.exe",)
+        assert len(app_helpers.listener_threads()) == 1
+    finally:
+        controller.exit()
+
+
+# ---- the running-app picker ------------------------------------------------
+
+def test_the_running_app_picker_appends_and_deduplicates(tmp_path, model, windows):
+    """Pick appends to the field; a second pick never duplicates (case-insensitive)."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = build_with_picker(
+        windows, controller, lambda: ["Discord.exe", "Wow.exe"])
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        require_apps_form(window)
+        assert window.apps_var.get() == ""
+
+        window.pick_app_clicked()
+        assert window.app_picker_frame.grid_info() != {}
+        assert [button.cget("text") for button in window.app_picker_buttons] == [
+            "Discord.exe", "Wow.exe"]
+        assert window.app_picker_notice_label.cget("text") == ""
+
+        next(button for button in window.app_picker_buttons
+             if button.cget("text") == "Wow.exe").invoke()
+        assert window.apps_var.get() == "Wow.exe"
+        assert window.app_picker_frame.grid_info() == {}    # closes on a pick
+
+        # picking the same app again changes nothing
+        window.pick_app_clicked()
+        next(button for button in window.app_picker_buttons
+             if button.cget("text") == "Wow.exe").invoke()
+        assert window.apps_var.get() == "Wow.exe"
+
+        # a case-insensitive duplicate of what is already in the field skips
+        window.apps_var.set("discord.exe")
+        window.pick_app_clicked()
+        next(button for button in window.app_picker_buttons
+             if button.cget("text") == "Discord.exe").invoke()
+        assert window.apps_var.get() == "discord.exe"
+
+        # a second, different app joins the list, comma-separated
+        window.pick_app_clicked()
+        next(button for button in window.app_picker_buttons
+             if button.cget("text") == "Wow.exe").invoke()
+        assert window.apps_var.get() == "discord.exe, Wow.exe"
+        assert window.app_picker_notice_label.cget("text") == ""
+    finally:
+        controller.exit()
+
+
+def test_an_empty_running_app_list_shows_a_notice_and_never_raises(tmp_path, model,
+                                                                  windows):
+    """No running apps (or a broken probe): a muted notice, never a crash."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = build_with_picker(windows, controller, lambda: [])
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        require_apps_form(window)
+
+        window.pick_app_clicked()                  # must not raise
+        assert window.app_picker_frame.grid_info() == {}
+        assert window.app_picker_buttons == []
+        assert window.app_picker_notice_label.cget("text") == \
+            "No running apps found"
+
+        # a seam that raises is treated the same way as an empty list
+        def broken_probe():
+            raise OSError("window station gone")
+
+        window._list_running_apps = broken_probe
+        window.pick_app_clicked()
+        assert window.app_picker_frame.grid_info() == {}
+        assert window.app_picker_notice_label.cget("text") == \
+            "No running apps found"
+
+        # reopening the form clears the notice
+        window.form_cancel_clicked()
+        window.add_command_clicked()
+        require_apps_form(window)
+        assert window.app_picker_notice_label.cget("text") == ""
+        assert window.app_picker_frame.grid_info() == {}
+    finally:
+        controller.exit()
+
+
+# ---- the recorder arms: the field cannot take a key ------------------------
+
+def test_the_apps_field_disables_while_the_recorder_is_armed(tmp_path, model,
+                                                             windows):
+    """While the hotkey recorder is armed, the apps entry and picker are disabled."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        window.add_command_clicked()
+        require_apps_form(window)
+        assert window.apps_entry.cget("state") == "normal"
+        assert window.pick_app_button.cget("state") == "normal"
+
+        window.start_recording()
+        assert window.recording is True
+        assert window.apps_entry.cget("state") == "disabled"
+        assert window.pick_app_button.cget("state") == "disabled"
+
+        window._stop_recording()
+        assert window.apps_entry.cget("state") == "normal"
+        assert window.pick_app_button.cget("state") == "normal"
+    finally:
+        controller.exit()
diff --git a/window.py b/window.py
index eef3f6c..8e2edfa 100644
--- a/window.py
+++ b/window.py
@@ -156,6 +156,13 @@ COOLDOWN_HELP = "seconds"
 COOLDOWN_EXTRA = "must be 60 seconds or less"
 COOLDOWN_MAX = 60.0
 COOLDOWN_STEP = 0.5
+# v3-11: the per-command foreground app filter (I46): a comma-separated list
+# of executable names, empty = any app.
+APPS_FIELD_LABEL = "Only in apps"
+PICK_APP_LABEL = "Pick running app"
+APPS_HELP = "Empty = any app (e.g. Wow.exe)"
+NO_RUNNING_APPS = "No running apps found"
+APPS_BADGE_PREFIX = "Only in: "
 # Tk has no CSS text-overflow: in the 480 px window a card line fits ~44
 # characters at FONT 14 bold, so the card ellipsizes past that (design .cmd
 # .phrase :146 ellipsizes ON OVERFLOW). The Recent tab keeps its own limit.
@@ -373,7 +380,7 @@ class StatusWindow:
     """The one window of the app, for one AppController."""
 
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
-                 open_settings=None):
+                 open_settings=None, list_running_apps=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
@@ -384,6 +391,12 @@ class StatusWindow:
         # injected opener keeps Explorer out of the tests (L27).
         self._open_settings = (os.startfile if open_settings is None
                                else open_settings)
+        # v3-11: the running-app list the inline picker shows; a test injects
+        # its own list, so no test walks the live desktop.
+        import foreground_app
+        self._list_running_apps = (foreground_app.running_app_names
+                                   if list_running_apps is None
+                                   else list_running_apps)
         self.requests = queue.Queue()   # written from any thread, read by drain()
         # The Activity tab (v2-02): the banners on show, the Recent rows (built
         # once, then UPDATED in place), and the last trigger the card shows.
@@ -410,6 +423,15 @@ class StatusWindow:
         self.recorder_placeholder = None
         self.recorder_hint_label = None
         self.recording = False
+        # v3-11: the app-filter field and its inline running-app picker. The
+        # widgets live in the editor card (built per open, reset on rebuild);
+        # the frame starts hidden and the buttons list starts empty.
+        self.apps_entry = None
+        self.pick_app_button = None
+        self.app_picker_frame = None
+        self.app_picker_buttons = []
+        self.apps_problem_label = None
+        self.app_picker_notice_label = None
         self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
         self.touched = {}               # field -> the user changed it
         self._stored_confidence = None  # the edited command's stored value
@@ -954,6 +976,7 @@ class StatusWindow:
         self.phrase_var = tkinter.StringVar(master=self.root)
         self.hotkey_var = tkinter.StringVar(master=self.root)
         self.cooldown_var = tkinter.StringVar(master=self.root)
+        self.apps_var = tkinter.StringVar(master=self.root)
         self.confidence_var = tkinter.DoubleVar(master=self.root)
         # The slider works in whole percent (design 50-100 %) and this variable
         # is its ONLY input: CTkSlider.set() writes the variable but never calls
@@ -966,6 +989,8 @@ class StatusWindow:
             "write", lambda *args: self._field_changed("hotkey"))
         self.cooldown_var.trace_add(
             "write", lambda *args: self._field_changed("cooldown_sec"))
+        self.apps_var.trace_add(
+            "write", lambda *args: self._field_changed("apps"))
         self.confidence_var.trace_add("write", self._confidence_changed)
         self.confidence_pct_var.trace_add("write", self._confidence_pct_changed)
 
@@ -1383,6 +1408,12 @@ class StatusWindow:
         self.recorder_body = None
         self.recorder_placeholder = None
         self.recorder_hint_label = None
+        self.apps_entry = None
+        self.pick_app_button = None
+        self.app_picker_frame = None
+        self.app_picker_buttons = []
+        self.apps_problem_label = None
+        self.app_picker_notice_label = None
         commands = state["commands"]
         broken = bool(state["errors"])
         last_one = len(commands) <= 1
@@ -1434,7 +1465,8 @@ class StatusWindow:
         phrase.grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
         meta = ctk.CTkFrame(card, fg_color="transparent")
         meta.grid(row=1, column=0, sticky="w", padx=(14, 6),
-                  pady=(5, 10) if not skipped else (5, 2))
+                  pady=(5, 10) if not skipped and not command.apps
+                  else (5, 2))
         keys = widgets.keycaps(meta, command.hotkey)
         keys.grid(row=0, column=0)
         column = 1
@@ -1456,19 +1488,30 @@ class StatusWindow:
             else:
                 cooldown_label = label
         warn = None
+        apps_label = None
+        if command.apps:
+            # a subtle muted badge; no widget at all for apps=() (v3-11)
+            apps_label = ctk.CTkLabel(
+                card, text=APPS_BADGE_PREFIX + ", ".join(command.apps),
+                anchor="w", justify="left", wraplength=300,
+                font=ui_theme.font(11), text_color=ui_theme.MUTED)
+            apps_label.grid(row=2, column=0, sticky="w", padx=(14, 6),
+                            pady=(0, 2) if skipped else (0, 10))
         if skipped:
             warn = ctk.CTkLabel(card, text=skipped, anchor="w",
                                 justify="left", wraplength=300,
                                 font=ui_theme.font(11),
                                 text_color=ui_theme.WARN)
-            warn.grid(row=2, column=0, sticky="w", padx=(14, 6), pady=(0, 10))
+            warn.grid(row=3 if command.apps else 2, column=0, sticky="w",
+                      padx=(14, 6), pady=(0, 10))
         entry = {"index": index, "command": command, "card": card,
                  "phrase": phrase, "keys": keys, "warn": warn,
+                 "apps": apps_label,
                  "confidence": confidence_label,
                  "cooldown": cooldown_label,
                  "confirm": None, "confirm_delete": None, "confirm_keep": None}
         actions = ctk.CTkFrame(card, fg_color="transparent")
-        actions.grid(row=0, column=1, rowspan=3, sticky="ne", padx=8, pady=8)
+        actions.grid(row=0, column=1, rowspan=4, sticky="ne", padx=8, pady=8)
         if self.pending_delete == index and not broken and not last_one:
             entry["confirm"] = ctk.CTkLabel(actions, text="Delete?",
                                             font=ui_theme.font(11),
@@ -1643,8 +1686,47 @@ class StatusWindow:
         self.cooldown_plus_button.grid(row=0, column=2)
         self.cooldown_problem_label = self._form_message_label(card, 16)
 
+        # v3-11: the optional foreground app filter, between Cooldown and the
+        # buttons: a comma-separated entry plus an inline running-app picker
+        # (never a native popup menu: that posts a visible OS menu).
+        apps_head = ctk.CTkFrame(card, fg_color="transparent")
+        apps_head.grid(row=17, column=0, sticky="ew", padx=14, pady=(10, 0))
+        apps_head.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(apps_head, text=APPS_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0,
+                                                     sticky="w")
+        self.pick_app_button = ctk.CTkButton(
+            apps_head, text=PICK_APP_LABEL, width=112, height=22,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            font=ui_theme.font(11), command=self.pick_app_clicked)
+        self.pick_app_button.grid(row=0, column=1, sticky="e")
+        self.apps_entry = ctk.CTkEntry(
+            card, textvariable=self.apps_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.apps_entry.grid(row=18, column=0, sticky="ew", padx=14,
+                             pady=(4, 0))
+        # The picker panel: one button per running app, hidden until asked for.
+        self.app_picker_frame = ctk.CTkFrame(
+            card, fg_color=ui_theme.SURFACE_2, corner_radius=ui_theme.RADIUS_S,
+            border_width=1, border_color=ui_theme.BORDER)
+        self.app_picker_frame.grid(row=19, column=0, sticky="ew", padx=14,
+                                   pady=(4, 0))
+        self.app_picker_frame.grid_columnconfigure(0, weight=1)
+        self.app_picker_frame.grid_remove()
+        self.app_picker_buttons = []
+        self.app_picker_notice_label = ctk.CTkLabel(
+            card, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(11), text_color=ui_theme.MUTED)
+        self.app_picker_notice_label.grid(row=20, column=0, sticky="ew",
+                                          padx=14, pady=(4, 0))
+        self.app_picker_notice_label.grid_remove()
+        self.apps_problem_label = self._form_message_label(card, 21)
+
         buttons = ctk.CTkFrame(card, fg_color="transparent")
-        buttons.grid(row=17, column=0, sticky="w", padx=14, pady=(10, 12))
+        buttons.grid(row=22, column=0, sticky="w", padx=14, pady=(10, 12))
         self.form_cancel_button = ctk.CTkButton(
             buttons, text="Cancel", width=80, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -1661,7 +1743,7 @@ class StatusWindow:
         self.form_message_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             text_color=WARNING)
-        self.form_message_label.grid(row=18, column=0, sticky="ew", padx=14,
+        self.form_message_label.grid(row=23, column=0, sticky="ew", padx=14,
                                      pady=(0, 10))
         if self.hotkey_mode == "type":
             self.recorder_field.grid_remove()
@@ -1697,7 +1779,18 @@ class StatusWindow:
         return settings.Command(phrase=self.phrase_var.get(),
                                 hotkey=self.hotkey_var.get(),
                                 min_confidence=self.confidence_var.get(),
-                                cooldown_sec=cooldown)
+                                cooldown_sec=cooldown,
+                                apps=self._parsed_apps())
+
+    def _parsed_apps(self):
+        """The apps field as a tuple: split on commas, strip, drop empties.
+
+        Invalid and duplicate tokens are KEPT: settings.validate_command /
+        settings.validate_apps must see each one and name it (gate 1 note 4).
+        """
+        self._assert_main_thread()
+        text = self.apps_var.get()
+        return tuple(part.strip() for part in text.split(",") if part.strip())
 
     def _vocabulary_problem(self, phrase):
         """The editor's model check: the SAME rule Listener._known_commands uses."""
@@ -1752,7 +1845,7 @@ class StatusWindow:
         command = self._form_command()
         problems = settings.validate_command(command, others)
         by_field = {"phrase": [], "hotkey": [], "min_confidence": [],
-                    "cooldown_sec": []}
+                    "cooldown_sec": [], "apps": []}
         for problem in problems:
             for name in by_field:
                 prefix = name + ": "
@@ -1786,6 +1879,9 @@ class StatusWindow:
         self._set_field_message(
             self.confidence_problem_label, confidence_problem, "min_confidence",
             help_text=CONFIDENCE_HELP)
+        self._set_field_message(
+            self.apps_problem_label, " ".join(by_field["apps"]), "apps",
+            help_text=APPS_HELP)
         value = self.confidence_var.get()
         self.confidence_value_label.configure(text=f"{round(value * 100)}%")
         note = self._stored_confidence_note(command)
@@ -1865,6 +1961,12 @@ class StatusWindow:
         self._stored_confidence = None
         self.hotkey_mode = "record"
         self._recorder_hint = ""
+        # v3-11: the picker goes back to its closed, quiet state
+        self.app_picker_buttons = []
+        if (self.app_picker_frame is not None
+                and self.app_picker_frame.winfo_exists()):
+            self.app_picker_frame.grid_remove()
+        self._set_picker_notice("")
 
     def add_command_clicked(self):
         """The Add command button: an empty editor card at the top of the list."""
@@ -1879,6 +1981,7 @@ class StatusWindow:
             self.hotkey_var.set("")
             self.confidence_var.set(0.9)
             self.cooldown_var.set("3")
+            self.apps_var.set("")
         finally:
             self._loading_form = False
         self.touched = {}
@@ -1906,6 +2009,7 @@ class StatusWindow:
             self.confidence_var.set(min(1.0, max(0.5,
                                                 command.min_confidence)))
             self.cooldown_var.set(f"{command.cooldown_sec:g}")
+            self.apps_var.set(", ".join(command.apps))
         finally:
             self._loading_form = False
         self.touched = {}
@@ -2015,7 +2119,8 @@ class StatusWindow:
         """Stop/allow typing in the form's text fields while the recorder is armed."""
         state = "normal" if enabled else "disabled"
         for widget in (self.phrase_entry, self.hotkey_entry,
-                       self.cooldown_entry):
+                       self.cooldown_entry, self.apps_entry,
+                       self.pick_app_button):
             if widget is not None and widget.winfo_exists():
                 widget.configure(state=state)
 
@@ -2144,6 +2249,65 @@ class StatusWindow:
         value = round(min(COOLDOWN_MAX, max(0.0, value + delta)), 1)
         self.cooldown_var.set(f"{value:g}")
 
+    def _set_picker_notice(self, text):
+        """The picker's muted line: gridded only while it says something."""
+        label = self.app_picker_notice_label
+        if label is None or not label.winfo_exists():
+            return
+        label.configure(text=text)
+        if text:
+            label.grid()
+        else:
+            label.grid_remove()
+
+    def pick_app_clicked(self):
+        """The Pick running app button: an inline list of the running apps.
+
+        Never a native popup menu (tkinter.Menu.tk_popup posts a visible OS
+        menu and grabs the pointer); the choices are CTkButtons inside the
+        editor card. The names come from `self._list_running_apps`, the
+        injectable seam, so a test never walks the live desktop.
+        """
+        self._assert_main_thread()
+        if (not self.form_open or self.app_picker_frame is None
+                or not self.app_picker_frame.winfo_exists()):
+            return
+        self._clear(self.app_picker_frame)
+        self.app_picker_buttons = []
+        self._set_picker_notice("")
+        try:
+            names = list(self._list_running_apps() or [])
+        except Exception:               # noqa: BLE001 - a broken probe: none
+            names = []
+        names = [name for name in names if isinstance(name, str) and name]
+        if not names:
+            self.app_picker_frame.grid_remove()
+            self._set_picker_notice(NO_RUNNING_APPS)
+            return
+        for row, name in enumerate(names):
+            button = ctk.CTkButton(
+                self.app_picker_frame, text=name, height=26,
+                corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+                font=ui_theme.font(11),
+                command=lambda chosen=name: self.pick_app(chosen))
+            button.grid(row=row, column=0, sticky="ew", padx=6, pady=2)
+            self.app_picker_buttons.append(button)
+        self.app_picker_frame.grid()
+
+    def pick_app(self, name):
+        """Append one running app to the field; duplicates skip (case-insensitive)."""
+        self._assert_main_thread()
+        if not self.form_open or self.apps_var is None:
+            return
+        current = list(self._parsed_apps())
+        if name.lower() not in {token.lower() for token in current}:
+            self.apps_var.set(", ".join(current + [name]))
+        self._set_picker_notice("")
+        if (self.app_picker_frame is not None
+                and self.app_picker_frame.winfo_exists()):
+            self.app_picker_frame.grid_remove()
+
     def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True):
         """Save + restart on a worker thread: stopping a run may take 2 s.
```

## Gate 1 decision (Architect)

APPROVE — root cause and scope verified; pin the inline running-app picker design, card row layout with `skipped`, and fail-before seam guard in the notes below.

Notes for the builder:
1. **Inline running-app picker (no native popup menu)**: the packet left how `pick_app_clicked()` lets the user choose one app out of multiple running apps underspecified. Implement an inline toggle panel inside the editor card (`self.app_picker_frame`, hidden by default via `grid_remove()`), toggled by `self.pick_app_button` (`pick_app_clicked()`). Do not use `tkinter.Menu.tk_popup()` (posts a visible OS popup / grabs pointer and violates headless test safety).
   - When `pick_app_clicked()` opens the picker, call `self._list_running_apps()` fresh (wrapped defensively so an unexpected exception yields `[]`).
   - If the list is empty, keep `self.app_picker_frame` hidden and display a muted notice (e.g. `"No running apps found"` in `ui_theme.MUTED` / `FAINT`, cleared on next open/edit/pick), never raising.
   - If non-empty, populate `self.app_picker_frame` with one clickable `CTkButton` per returned exe name (using `ui_theme` tokens `SURFACE_2`, `SURFACE_3`, `TEXT`, `RADIUS_S`, `font(...)`, stored e.g. in `self.app_picker_buttons`). Clicking an app button calls `self.pick_app(name)` (appends `name` to `self.apps_var` formatted as `", ".join(...)`, skipping case-insensitive duplicates against the already-parsed tokens, clears any picker notice, and closes `self.app_picker_frame`).
   - Initialize `self.apps_entry`, `self.pick_app_button`, `self.app_picker_frame`, `self.app_picker_buttons`, `self.apps_problem_label` cleanly in `__init__`, reset them in `_render_editor` / `_close_form`, and disable `self.apps_entry` and `self.pick_app_button` in `_set_form_fields_enabled(False)` while the hotkey recorder is armed.
2. **Constructor seam**: in `StatusWindow.__init__`, import `foreground_app` and set `self._list_running_apps = (foreground_app.running_app_names if list_running_apps is None else list_running_apps)` (matching `open_settings` at [window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py#L385-L386)).
3. **Command card layout (`_build_command_card`)**:
   - Set `entry["apps"] = None` and create no extra widget when `command.apps` is empty (cards with `apps=()` stay byte-for-byte identical).
   - When `command.apps` is non-empty, place the muted badge (`"Only in: " + ", ".join(command.apps)`, `font=ui_theme.font(11)`, `text_color=ui_theme.MUTED`, `anchor="w"`, `justify="left"`, `wraplength=300`) at row 2, and shift `warn` (`skipped`) to row 3 when both are present. Put bottom `pady=(0, 10)` on whichever row is last (`warn` > `apps` > `meta`) and increase `actions`'s `rowspan` to `4` so Edit/Delete buttons remain top-right aligned.
4. **Parsing, validation, and thread guard**:
   - Parse `apps_var.get()` as `tuple(part.strip() for part in text.split(",") if part.strip())` so non-empty invalid/duplicate tokens flow straight through `settings.Command(..., apps=...)` into `settings.validate_command` / `settings.validate_apps`.
   - Start every new Tk-touching method with `self._assert_main_thread()`.
   - Remember to cite installed-package paths or doc URLs for any new external API calls if any are added, and put any `CLAUDE.md` updates under `DOCS FOR ARCHITECT` (never edit `CLAUDE.md` or `.forge/**`).
5. **Test & fail-before hygiene (`tests/test_app_filter_ui.py`)**:
   - In the picker test helper, check `"list_running_apps" in inspect.signature(window_module.StatusWindow.__init__).parameters` (failing via `pytest.fail(...)` if absent) before passing `list_running_apps=...`, so fail-before fails as a named assertion rather than `TypeError`.
   - Cover all item test requirements: regression (`test_edit_and_save_keeps_apps_APPFILTER_UI_REG`), card badge present vs absent (and clean coexistence with `skipped`), live validation (invalid path + case-insensitive duplicate disable Save and populate `apps_problem_label`; valid input enables Save, writes `settings.json`, and restarts a running listener), and running-app picker (pick appends, second pick does not duplicate case-insensitively, empty list does not raise). Reuse the session `app_helpers.tk_root()` and `model` fixtures to keep suite time low.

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
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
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
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)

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