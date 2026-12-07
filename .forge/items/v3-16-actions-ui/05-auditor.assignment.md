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

ITEM: v3-16 Non-hotkey actions UI (Commands editor Action Type selector + card/Activity display + Command Test button)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I51 (locked): Commands tab inline editor has an Action Type selector (`Hotkey` / `Media key` / `Type text` / `Launch app` / `Open URL`) that swaps the input control per type (hotkey recorder, media dropdown, text entry, executable path + optional arguments + Browse button, URL entry), command cards and Activity Last Trigger / Recent display the action cleanly, and each command card has a "Test" button that runs `controller.test_command()`.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-15-actions-core-r` added `actions.py`, `Command.action_type`/`action_value`/`action_args`, `settings.validate_action`, and `controller.test_command()`, but `window.py` has no UI for non-hotkey actions:
1. `window.py` `_form_command()` rebuilds `settings.Command(...)` without `action_type`/`action_value`/`action_args`, so editing and saving a non-hotkey command silently resets it to `hotkey` and wipes `action_value` (L67).
2. Command cards show empty keycaps for non-hotkey commands, have no "Test" button, and Activity Last Trigger / Recent show empty keycaps for non-hotkey triggers.

WANTED:
1. Inline command editor (`window.py`):
   - Add an **Action type** selector (`self.action_type_menu` / `CTkOptionMenu` or `CTkSegmentedButton`, bound to `self.action_type_var`) with the 5 choices: `Hotkey`, `Media key`, `Type text`, `Launch app`, `Open URL` (mapped to `actions.ACTION_HOTKEY`..`ACTION_URL`).
   - Swap the action input area cleanly via `grid_remove()` / `grid()` (L64) when the action type changes:
     - `hotkey`: existing hotkey recorder + "Type it instead" + entry (unchanged behaviour).
     - `media`: `CTkOptionMenu` (`self.media_key_menu`, bound to `self.media_key_var`) listing the 6 `actions.MEDIA_KEYS` with human-readable labels (`Play / Pause`, `Next track`, `Previous track`, `Mute`, `Volume up`, `Volume down`).
     - `type`: `CTkEntry` (`self.action_text_entry`, bound to `self.action_value_var`) for the text to type.
     - `launch`: `CTkEntry` (`self.action_path_entry`, bound to `self.action_value_var`) + `"Browse…"` button (`self.action_browse_button`, calling an injectable `browse_executable` seam on `StatusWindow.__init__` defaulting to `tkinter.filedialog.askopenfilename`, so tests NEVER open a real OS file dialog!) + optional `"Arguments (optional)"` `CTkEntry` (`self.action_args_entry`, bound to `self.action_args_var`).
     - `url`: `CTkEntry` (`self.action_url_entry`, bound to `self.action_value_var`) for `https://...` / `http://...`.
   - Switching away from `hotkey` disarms the hotkey recorder cleanly.
   - Update BOTH `_form_command()` AND `_update_form()` `by_field` (L67) so `action_type`, `action_value`, and `action_args` are populated on Edit, validated live via `settings.validate_command` / `settings.validate_action(..., check_exists=True)` (showing problems on an `action_problem_label` / `hotkey_problem_label` and disabling Save when invalid), and preserved on Save.
2. Command cards (`window.py`):
   - For `action_type == "hotkey"`: keep today's keycaps display byte-for-byte identical.
   - For non-hotkey actions (`media`, `type`, `launch`, `url`): display `command["action_label"]` (or `actions.action_summary(...)`) in a clean styled badge/label instead of empty keycaps.
   - Add a **"Test"** button (`entry["test_button"]`) in the card's `actions` row alongside Edit and Delete: clicking it calls `self.controller.test_command(command)` (with a clean non-blocking status/error notice if `controller.snapshot()["action_test_error"]` is set, never blocking Tk).
3. Activity tab (`window.py`):
   - In Last Trigger card and Recent rows: when `entry.get("action_type", "hotkey") == "hotkey"`, render keycaps as today; for non-hotkey entries, display `entry.get("action_label") or entry.get("hotkey", "")` cleanly (no empty keycaps).

SCOPE: `window.py`, tests. No changes to `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_command` + injected `action_runner` and `browse_executable`; NEVER open real OS dialogs, NEVER fire real actions, NEVER show a visible window):
- **REGRESSION**: editing and saving an existing non-hotkey command (e.g. `action_type="media"`, `action_value="play_pause"`, `hotkey=""`) preserves `action_type="media"` and `action_value="play_pause"` in `settings.json` (fails pre-fix: `_form_command` resets it to `hotkey` / `""`).
- Editor type switching: selecting each of the 5 types shows the right input control and hides the others; switching away from `hotkey` disarms the recorder; saving a `media`, `type`, `launch` (existing tmp file + args), and `url` command persists cleanly to `settings.json`.
- Live validation: invalid URL (`javascript:alert(1)`), missing launch file path, and empty `type` text show an error and disable `form_save_button`; `browse_executable` seam populates `action_value_var` without opening a real dialog.
- Command card display + Test button: non-hotkey card displays `action_label` instead of empty keycaps; clicking the card's Test button invokes the controller's injected `action_runner` with that command without restarting the listener.
- Activity tab: a triggered non-hotkey event renders its `action_label` in Last Trigger and Recent rows.
- Existing `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_activity.py`, and `tests/test_app_filter_ui.py` stay green.

OUT OF SCOPE: hotkey recorder VK fix (`v3-17`), `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER open real file dialogs or fire real actions in tests (use injected seams + conftest guards, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (c59fad2fd14c598680bc4f78ac7791183167da18..de24acd7c8f3829476a58bc2a4f172e55bbc1698)

```
diff --git a/tests/conftest.py b/tests/conftest.py
index cb1e724..1753e6c 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -104,6 +104,23 @@ def no_real_action(monkeypatch):
     assert guard["touched"] == [], f"real action used: {guard['touched']}"
 
 
+@pytest.fixture(autouse=True)
+def no_real_filedialog(monkeypatch):
+    """A test may never open a real OS file dialog (v3-16, F117/L42).
+
+    The launch-action Browse button resolves `tkinter.filedialog.askopenfilename`
+    in its handler, and every test injects the `browse_executable` seam; this is
+    the safety net for the one that forgets (stdlib tkinter/filedialog.py,
+    https://docs.python.org/3/library/dialog.html#tkinter.filedialog.askopenfilename).
+    """
+    import tkinter.filedialog
+
+    def forbidden(*args, **kwargs):
+        raise AssertionError("tests must inject the browse_executable seam")
+
+    monkeypatch.setattr(tkinter.filedialog, "askopenfilename", forbidden)
+
+
 TCL_INIT_ATTEMPTS = 5
 TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init
 
diff --git a/tests/test_actions_ui.py b/tests/test_actions_ui.py
new file mode 100644
index 0000000..79a3fa0
--- /dev/null
+++ b/tests/test_actions_ui.py
@@ -0,0 +1,376 @@
+"""v3-16: the Commands tab's Action type selector, cards and Activity display.
+
+Everything real: real CustomTkinter widgets on the pytest main thread (one
+withdrawn root for this module), real settings files under tmp_path, the real
+AppController, the real Vosk model and the real `settings.validate_command`
+rules. Only the two seams this item adds are injected -- `action_runner` and
+`browse_executable` -- so no test opens an OS file dialog, fires a real action,
+sends a key, plays audio or opens the microphone (tests/conftest.py enforces
+that). No window is shown (L27).
+
+The new attributes are reached through `pytest.fail(...)` guards, so the
+fail-before tree fails each test as a plain assertion, never as a missing name
+(L18); the REGRESSION test touches only pre-fix code until its
+`_form_command()` assertion, which is the one that fails there.
+"""
+
+import json
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+
+PHRASE = "discord clip that"
+MEDIA_COMMANDS = [{"phrase": PHRASE, "hotkey": "", "min_confidence": 0.9,
+                   "cooldown_sec": 3, "apps": [],
+                   "action_type": "media", "action_value": "play_pause",
+                   "action_args": ""}]
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+                "cooldown_sec": 3, "apps": [],
+                "action_type": "hotkey", "action_value": "",
+                "action_args": ""}]
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+@pytest.fixture(scope="session")
+def actions_root():
+    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(actions_root):
+    with app_helpers.windows_on(actions_root) as build:
+        yield build
+
+
+def require_actions_ui(window):
+    """The OPEN editor card with the action selector and its panels (L18)."""
+    editor_helpers.require_form(window)
+    for name in ("action_type_menu", "action_type_var", "hotkey_panel",
+                 "action_panels", "media_key_menu", "media_key_var",
+                 "action_text_entry", "action_path_entry",
+                 "action_browse_button", "action_args_entry",
+                 "action_url_entry", "action_value_var", "action_args_var",
+                 "action_problem_label"):
+        if getattr(window, name, None) is None:
+            pytest.fail("the action type editor is not built yet", pytrace=False)
+    return window
+
+
+def make_actions_controller(path, model, runner=None):
+    """A real AppController with the injected action runner (no real action)."""
+    controller_module = app_helpers.tray_module("controller")
+
+    def factory(config, events, stop_event):
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(),
+            model=model, commands=config.commands)
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=factory, action_runner=runner)
+    controller.use_model(model)
+    return controller
+
+
+def switch(window, label):
+    """Pick an Action type, the variable write a real menu pick makes."""
+    window.action_type_var.set(label)
+    return window
+
+
+def shown_panels(window):
+    """The action panels currently gridded (the hidden ones are removed)."""
+    names = (["hotkey"] if window.hotkey_panel.grid_info() != {} else [])
+    for value, panel in window.action_panels.items():
+        if panel.grid_info() != {}:
+            names.append(value)
+    return names
+
+
+# ---- REGRESSION: Edit + Save must keep a non-hotkey action ----------------
+
+def test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action(
+        tmp_path, model, windows):
+    """REGRESSION: V3_16_ACTION_REG - Edit+Save keeps action_type/action_value.
+
+    Pre-fix `_form_command()` builds settings.Command without the three action
+    fields, so it is a hotkey command with an empty value and Save stays
+    disabled by the empty-hotkey rule (measured by the investigator).
+    """
+    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
+    controller = make_actions_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.edit_command_clicked(0)
+        assert window.form_open, "Edit opened no form"
+        command = window._form_command()
+        assert command.action_type == "media"
+        assert command.action_value == "play_pause"
+        assert editor_helpers.save_form(window, controller) == ""
+        on_disk = written(path)["commands"][0]
+        assert on_disk["action_type"] == "media"
+        assert on_disk["action_value"] == "play_pause"
+        assert on_disk["hotkey"] == ""
+    finally:
+        controller.exit()
+
+
+# ---- the selector swaps the input panels ---------------------------------
+
+def test_the_selector_swaps_the_input_panel_and_disarms_the_recorder(
+        tmp_path, model, windows):
+    """Each type shows exactly its panel; leaving hotkey disarms the recorder."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = make_actions_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        require_actions_ui(window)
+
+        assert shown_panels(window) == ["hotkey"]
+        assert window.action_type_menu.cget("values") == [
+            "Hotkey", "Media key", "Type text", "Launch app", "Open URL"]
+        assert window.media_key_menu.cget("values") == [
+            "Play / Pause", "Next track", "Previous track", "Mute",
+            "Volume up", "Volume down"]
+        assert window.media_key_var.get() == "Play / Pause"
+
+        window.start_recording()
+        assert window.recording is True
+        assert window.root.bind("<KeyPress>") not in ("", None)
+
+        for label, value in (("Media key", "media"), ("Type text", "type"),
+                             ("Launch app", "launch"), ("Open URL", "url")):
+            switch(window, label)
+            assert shown_panels(window) == [value], (label, shown_panels(window))
+            # the recorder was disarmed the moment hotkey was left
+            assert window.recording is False
+            assert window.root.bind("<KeyPress>") in ("", None)
+
+        switch(window, "Hotkey")
+        assert shown_panels(window) == ["hotkey"]
+        assert window.recorder_field.grid_info() != {}
+        assert window.hotkey_entry.grid_info() == {}
+    finally:
+        controller.exit()
+
+
+def test_saving_each_non_hotkey_type_persists_to_settings_json(
+        tmp_path, model, windows):
+    """media, type, launch (tmp exe + args) and url Save cleanly to the file."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = make_actions_controller(path, model)
+    executable = tmp_path / "tool.exe"
+    executable.write_bytes(b"")
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        cases = (
+            ("Media key", "media", "Mute", "", "play some music"),
+            ("Type text", "type", "hello world", "", "clip the kitchen"),
+            ("Launch app", "launch", str(executable), "a b",
+             "the weather is nice today"),
+            ("Open URL", "url", "https://example.com/page", "",
+             "open the browser"),
+        )
+        for label, value, action_value, args, phrase in cases:
+            window.add_command_clicked()
+            require_actions_ui(window)
+            switch(window, label)
+            if value == "media":
+                window.media_key_var.set(action_value)
+            else:
+                window.action_value_var.set(action_value)
+            if value == "launch":
+                window.action_args_var.set(args)
+            window.phrase_var.set(phrase)
+            window.hotkey_var.set("")
+            assert editor_helpers.save_form(window, controller) == "", label
+
+        saved = written(path)["commands"][-4:]
+        assert [(entry["action_type"], entry["action_value"],
+                 entry["action_args"], entry["hotkey"])
+                for entry in saved] == [
+            ("media", "mute", "", ""),
+            ("type", "hello world", "", ""),
+            ("launch", str(executable), "a b", ""),
+            ("url", "https://example.com/page", "", ""),
+        ]
+    finally:
+        controller.exit()
+
+
+# ---- live validation and the Browse seam ---------------------------------
+
+def test_invalid_actions_explain_themselves_and_disable_save(
+        tmp_path, model, windows):
+    """Empty text, a javascript: URL and a missing path each block Save."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = make_actions_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        require_actions_ui(window)
+        window.phrase_var.set("clip the kitchen")
+
+        switch(window, "Type text")
+        assert "must not be empty" in window.action_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+
+        switch(window, "Open URL")
+        window.action_value_var.set("javascript:alert(1)")
+        assert "http" in window.action_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+
+        switch(window, "Launch app")
+        window.action_value_var.set(str(tmp_path / "missing.exe"))
+        assert "not an existing file" in \
+            window.action_problem_label.cget("text")
+        assert window.form_save_button.cget("state") == "disabled"
+    finally:
+        controller.exit()
+
+
+def test_browse_uses_the_injected_seam_and_never_opens_a_dialog(
+        tmp_path, model, windows):
+    """The Browse button writes the seam's path; a cancelled dialog keeps it."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = make_actions_controller(path, model)
+    chosen = tmp_path / "chosen.exe"
+    chosen.write_bytes(b"")
+    calls = []
+
+    def browse_executable():
+        calls.append(True)
+        return str(chosen)
+
+    window = windows(controller, browse_executable=browse_executable)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        window.add_command_clicked()
+        require_actions_ui(window)
+        switch(window, "Launch app")
+        window.action_browse_button.invoke()
+
+        assert calls == [True]
+        assert window.action_value_var.get() == str(chosen)
+        assert window.action_problem_label.cget("text") == "What this command runs"
+
+        window._browse_executable = lambda: ""       # a cancelled dialog
+        window.action_browse_button.invoke()
+        assert window.action_value_var.get() == str(chosen)
+    finally:
+        controller.exit()
+
+
+# ---- the cards and their Test button -------------------------------------
+
+def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
+        tmp_path, model, windows):
+    """A media card shows "Play / Pause" instead of empty keycaps, plus Test."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
+    calls = []
+
+    def runner(command):
+        calls.append((command.action_type, command.action_value))
+
+    controller = make_actions_controller(path, model, runner=runner)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        run = controller._listener
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+
+        card = window.editor_rows[0]
+        assert card["keys"].grid_info() == {}
+        assert card["action"].cget("text") == "Play / Pause"
+        assert card["test_button"] is not None
+        assert card["test_button"].cget("text") == "Test"
+
+        card["test_button"].invoke()
+        assert app_helpers.wait_until(lambda: calls == [("media", "play_pause")],
+                                      timeout=5.0), calls
+        # a Test runs one action: it never restarts the listener
+        assert controller._listener is run
+        assert len(app_helpers.listener_threads()) == 1
+    finally:
+        controller.exit()
+
+
+def test_a_failed_test_names_itself_and_clears_on_the_next_test(
+        tmp_path, model, windows):
+    """A raising runner shows its error on the notice line, non-blockingly."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
+    failures = []
+
+    def failing(command):
+        failures.append(True)
+        raise RuntimeError("the media key was refused")
+
+    controller = make_actions_controller(path, model, runner=failing)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        card = window.editor_rows[0]
+        card["test_button"].invoke()
+
+        def painted_failure():
+            window.drain()
+            return "the media key was refused" in \
+                window.editor_notice_label.cget("text")
+
+        assert app_helpers.wait_until(painted_failure, timeout=5.0), \
+            window.editor_notice_label.cget("text")
+
+        controller._action_runner = lambda command: None
+        window.editor_rows[0]["test_button"].invoke()
+        assert window.editor_notice_label.cget("text") == ""
+        assert failures == [True]
+    finally:
+        controller.exit()
+
+
+# ---- the Activity tab shows a non-hotkey action cleanly ------------------
+
+def test_the_activity_tab_renders_a_non_hotkey_action_label(
+        tmp_path, model, windows):
+    """Last Trigger and Recent show the action label, never empty keycaps."""
+    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
+    controller = make_actions_controller(path, model)
+    window = windows(controller)
+    try:
+        moment = 1_700_000_000.0
+        entry = {"phrase": PHRASE, "hotkey": "", "confidence": 1.0,
+                 "time": moment, "outcome": "fired", "action_type": "media",
+                 "action_label": "Play / Pause"}
+        with controller._run_lock:
+            controller.last_trigger = dict(entry)
+            controller.history.append(entry)
+        window.drain()
+
+        assert window.last_detail.grid_info() != {}
+        assert window.keys_frame is not None
+        assert window.keys_frame.cget("text") == "Play / Pause"
+        assert window.recent_rows[0]["chip"].canvas.itemcget(
+            "chip_text", "text") == "Play / Pause"
+    finally:
+        controller.exit()
diff --git a/window.py b/window.py
index b82cb71..ae1d12d 100644
--- a/window.py
+++ b/window.py
@@ -96,6 +96,7 @@ import sys
 import threading
 import time
 import tkinter
+import tkinter.filedialog
 
 import customtkinter as ctk
 import keyboard
@@ -104,6 +105,7 @@ from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker impor
 from PIL import Image, ImageTk
 from customtkinter.windows.widgets.scaling.scaling_tracker import ScalingTracker
 
+import actions
 import autostart
 import icons
 import settings
@@ -175,6 +177,28 @@ PAUSE_RECORDER_ARMED = "Press keys\u2026"
 TYPE_INSTEAD = "Type it instead"
 RECORD_INSTEAD = "Record it instead"
 CLEAR_HOTKEY = "Clear"
+# v3-16: the editor's Action type selector, one human label per action type.
+ACTION_TYPE_LABELS = {
+    actions.ACTION_HOTKEY: "Hotkey",
+    actions.ACTION_MEDIA: "Media key",
+    actions.ACTION_TYPE: "Type text",
+    actions.ACTION_LAUNCH: "Launch app",
+    actions.ACTION_URL: "Open URL",
+}
+ACTION_TYPE_VALUES = {label: value
+                      for value, label in ACTION_TYPE_LABELS.items()}
+ACTION_TYPE_CHOICES = tuple(ACTION_TYPE_LABELS.values())
+MEDIA_VALUES = {label: value for value, label in actions.MEDIA_LABELS.items()}
+MEDIA_CHOICES = tuple(actions.MEDIA_LABELS.values())
+ACTION_TYPE_FIELD_LABEL = "Action type"
+BROWSE_EXECUTABLE = "Browse\u2026"
+ACTION_ARGS_FIELD_LABEL = "Arguments (optional)"
+ACTION_HELP = "What this command runs"
+MEDIA_FIELD_LABEL = "Media key"
+TEXT_FIELD_LABEL = "Text to type"
+PATH_FIELD_LABEL = "Executable"
+URL_FIELD_LABEL = "URL"
+TEST_BUTTON = "Test"
 STORED_CONFIDENCE = "Stored {stored}% raised to 50% on save"
 COMMANDS_FOOTER = ("Say the phrase exactly. Anything else, in any language, is "
                    "ignored.")
@@ -396,7 +420,8 @@ class StatusWindow:
     """The one window of the app, for one AppController."""
 
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
-                 open_settings=None, list_running_apps=None):
+                 open_settings=None, list_running_apps=None,
+                 browse_executable=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
@@ -413,6 +438,10 @@ class StatusWindow:
         self._list_running_apps = (foreground_app.running_app_names
                                    if list_running_apps is None
                                    else list_running_apps)
+        # v3-16: the launch Browse button's file dialog. Resolved to the real
+        # `tkinter.filedialog.askopenfilename` in the click handler (L67), so a
+        # test injects its own and no test can open an OS dialog.
+        self._browse_executable = browse_executable
         self.requests = queue.Queue()   # written from any thread, read by drain()
         # The Activity tab (v2-02): the banners on show, the Recent rows (built
         # once, then UPDATED in place), and the last trigger the card shows.
@@ -422,7 +451,7 @@ class StatusWindow:
         self._recent_appearance_callback = None
         self.recent_rows = []
         self.keys_frame = None
-        self._keys_hotkey = None
+        self._keys_hotkey = None        # (action_type, hotkey, action_label)
         self._last_trigger = None
         # The Commands tab (v1-01a): one dict per row, the inline form's state.
         self.tabs = None
@@ -448,6 +477,23 @@ class StatusWindow:
         self.app_picker_buttons = []
         self.apps_problem_label = None
         self.app_picker_notice_label = None
+        # v3-16: the Action type selector and its per-type panels (built per
+        # open, reset on rebuild) plus the controller's Test failure notice.
+        self.action_type_menu = None
+        self.action_type_var = None
+        self.hotkey_panel = None
+        self.action_panels = {}
+        self.media_key_menu = None
+        self.media_key_var = None
+        self.action_text_entry = None
+        self.action_path_entry = None
+        self.action_browse_button = None
+        self.action_args_entry = None
+        self.action_url_entry = None
+        self.action_value_var = None
+        self.action_args_var = None
+        self.action_problem_label = None
+        self.action_test_message = ""
         self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
         self.touched = {}               # field -> the user changed it
         self._stored_confidence = None  # the edited command's stored value
@@ -1020,6 +1066,14 @@ class StatusWindow:
         self.cooldown_var = tkinter.StringVar(master=self.root)
         self.apps_var = tkinter.StringVar(master=self.root)
         self.confidence_var = tkinter.DoubleVar(master=self.root)
+        # v3-16: the Action type selector and the per-type input values. The
+        # media menu's label IS the selection; `_form_command` maps it back.
+        self.action_type_var = tkinter.StringVar(
+            master=self.root, value=ACTION_TYPE_LABELS[actions.ACTION_HOTKEY])
+        self.media_key_var = tkinter.StringVar(
+            master=self.root, value=actions.MEDIA_LABELS["play_pause"])
+        self.action_value_var = tkinter.StringVar(master=self.root)
+        self.action_args_var = tkinter.StringVar(master=self.root)
         # The slider works in whole percent (design 50-100 %) and this variable
         # is its ONLY input: CTkSlider.set() writes the variable but never calls
         # command= (ctk_slider.py:372-402, L23), so the % label reads the trace.
@@ -1033,6 +1087,13 @@ class StatusWindow:
             "write", lambda *args: self._field_changed("cooldown_sec"))
         self.apps_var.trace_add(
             "write", lambda *args: self._field_changed("apps"))
+        self.action_type_var.trace_add("write", self._action_type_changed)
+        self.media_key_var.trace_add(
+            "write", lambda *args: self._field_changed("action_value"))
+        self.action_value_var.trace_add(
+            "write", lambda *args: self._field_changed("action_value"))
+        self.action_args_var.trace_add(
+            "write", lambda *args: self._field_changed("action_args"))
         self.confidence_var.trace_add("write", self._confidence_changed)
         self.confidence_pct_var.trace_add("write", self._confidence_pct_changed)
 
@@ -1493,6 +1554,7 @@ class StatusWindow:
         recreates the entry it is in.
         """
         self._assert_main_thread()
+        self._adopt_action_test_error()
         if state["errors"] and self.form_open:
             self._close_form()                 # never edit over a broken file
         model = self.controller.model
@@ -1516,6 +1578,17 @@ class StatusWindow:
         self.app_picker_buttons = []
         self.apps_problem_label = None
         self.app_picker_notice_label = None
+        # v3-16: the action selector's widgets die with the card.
+        self.action_type_menu = None
+        self.hotkey_panel = None
+        self.action_panels = {}
+        self.media_key_menu = None
+        self.action_text_entry = None
+        self.action_path_entry = None
+        self.action_browse_button = None
+        self.action_args_entry = None
+        self.action_url_entry = None
+        self.action_problem_label = None
         commands = state["commands"]
         broken = bool(state["errors"])
         last_one = len(commands) <= 1
@@ -1536,15 +1609,7 @@ class StatusWindow:
             else "normal")
         self.delete_reason_label.configure(
             text=DELETE_LAST_REASON if last_one and not broken else "")
-        lines = list(state["errors"])
-        if broken:
-            lines.append(SETTINGS_BROKEN)
-        elif self.apply_message:
-            lines.append(self.apply_message)
-        notice = "\n".join(lines)
-        if notice != self.editor_notice:
-            self.editor_notice = notice
-            self.editor_notice_label.configure(text=notice)
+        self._paint_editor_notice()
         if self.form_open:
             self._update_form()
 
@@ -1570,7 +1635,16 @@ class StatusWindow:
                   pady=(5, 10) if not skipped and not command.apps
                   else (5, 2))
         keys = widgets.keycaps(meta, command.hotkey)
-        keys.grid(row=0, column=0)
+        action_badge = None
+        if command.action_type == actions.ACTION_HOTKEY:
+            keys.grid(row=0, column=0)
+        else:
+            # v3-16: a non-hotkey action has no keycaps; a styled badge says
+            # what it does (the empty keycap frame stays for CARD_KEYS).
+            action_badge = ctk.CTkLabel(
+                meta, text=actions.action_summary(command), anchor="w",
+                font=ui_theme.font(11, "bold"), text_color=ui_theme.ACCENT)
+            action_badge.grid(row=0, column=0)
         column = 1
         confidence_label = None
         cooldown_label = None
@@ -1611,37 +1685,39 @@ class StatusWindow:
                  "apps": apps_label,
                  "confidence": confidence_label,
                  "cooldown": cooldown_label,
+                 "action": action_badge, "test_button": None,
                  "confirm": None, "confirm_delete": None, "confirm_keep": None}
-        actions = ctk.CTkFrame(card, fg_color="transparent")
-        actions.grid(row=0, column=1, rowspan=4, sticky="ne", padx=8, pady=8)
+        actions_row = ctk.CTkFrame(card, fg_color="transparent")
+        actions_row.grid(row=0, column=1, rowspan=4, sticky="ne", padx=8,
+                         pady=8)
         if self.pending_delete == index and not broken and not last_one:
-            entry["confirm"] = ctk.CTkLabel(actions, text="Delete?",
+            entry["confirm"] = ctk.CTkLabel(actions_row, text="Delete?",
                                             font=ui_theme.font(11),
                                             text_color=ui_theme.MUTED)
             entry["confirm"].grid(row=0, column=0, padx=(0, 4))
             entry["confirm_delete"] = ctk.CTkButton(
-                actions, text="Delete", width=58, height=24,
+                actions_row, text="Delete", width=58, height=24,
                 corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.BAD,
                 hover_color=ui_theme.BAD, text_color="#ffffff",
                 font=ui_theme.font(11, "bold"),
                 command=self.confirm_delete_clicked)
             entry["confirm_delete"].grid(row=0, column=1, padx=2)
             entry["confirm_keep"] = ctk.CTkButton(
-                actions, text="Keep", width=52, height=24,
+                actions_row, text="Keep", width=52, height=24,
                 corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
                 hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
                 font=ui_theme.font(11), command=self.cancel_delete_clicked)
             entry["confirm_keep"].grid(row=0, column=2, padx=2)
         else:
             entry["edit"] = ctk.CTkButton(
-                actions, text="\u270e", width=30, height=30,
+                actions_row, text="\u270e", width=30, height=30,
                 corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
                 hover_color=ui_theme.SURFACE_3, text_color=ui_theme.MUTED,
                 font=ui_theme.font(14),
                 command=lambda i=index: self.edit_command_clicked(i))
             entry["edit"].grid(row=0, column=0, padx=2)
             entry["delete"] = ctk.CTkButton(
-                actions, text="\U0001f5d1", width=30, height=30,
+                actions_row, text="\U0001f5d1", width=30, height=30,
                 corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
                 # design .icon-btn.del:hover is the bad token; CTk recolours the
                 # background on hover, not the text, so the tint carries it.
@@ -1649,6 +1725,15 @@ class StatusWindow:
                 font=ui_theme.font(13),
                 command=lambda i=index: self.delete_command_clicked(i))
             entry["delete"].grid(row=0, column=1, padx=2)
+            entry["test_button"] = ctk.CTkButton(
+                actions_row, text=TEST_BUTTON, width=48, height=30,
+                corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
+                hover_color=ui_theme.SURFACE_3, text_color=ui_theme.MUTED,
+                font=ui_theme.font(11),
+                command=lambda i=index: self.test_command_clicked(i))
+            entry["test_button"].grid(row=0, column=2, padx=(6, 2))
+            entry["test_button"].configure(
+                state="disabled" if broken else "normal")
             state = "disabled" if broken or last_one else "normal"
             entry["edit"].configure(state="disabled" if broken else "normal")
             entry["delete"].configure(state=state)
@@ -1684,8 +1769,29 @@ class StatusWindow:
                                pady=(4, 0))
         self.phrase_problem_label = self._form_message_label(card, 3)
 
-        hotkey_head = ctk.CTkFrame(card, fg_color="transparent")
-        hotkey_head.grid(row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
+        # v3-16: the Action type selector. Its variable swaps the input panel
+        # with grid_remove()/grid() (L64): one panel per type, never a rebuild.
+        action_head = ctk.CTkFrame(card, fg_color="transparent")
+        action_head.grid(row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
+        action_head.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(action_head, text=ACTION_TYPE_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w")
+        self.action_type_menu = ctk.CTkOptionMenu(
+            action_head, values=list(ACTION_TYPE_CHOICES), width=130, height=28,
+            variable=self.action_type_var,
+            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
+            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            dropdown_fg_color=ui_theme.SURFACE_2,
+            dropdown_hover_color=ui_theme.SURFACE_3,
+            dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
+        self.action_type_menu.grid(row=0, column=1, sticky="e")
+
+        self.hotkey_panel = ctk.CTkFrame(card, fg_color="transparent")
+        self.hotkey_panel.grid(row=5, column=0, sticky="ew")
+        self.hotkey_panel.grid_columnconfigure(0, weight=1)
+        hotkey_head = ctk.CTkFrame(self.hotkey_panel, fg_color="transparent")
+        hotkey_head.grid(row=0, column=0, sticky="ew", padx=14, pady=(10, 0))
         hotkey_head.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(hotkey_head, text="Hotkey", anchor="w",
                      font=ui_theme.font(12),
@@ -1701,10 +1807,10 @@ class StatusWindow:
         # The recorder field is a frame with a click binding, not a text widget:
         # keys pressed while it is armed must never reach an entry.
         self.recorder_field = ctk.CTkFrame(
-            card, height=34, fg_color=ui_theme.SURFACE_2,
+            self.hotkey_panel, height=34, fg_color=ui_theme.SURFACE_2,
             corner_radius=ui_theme.RADIUS_S, border_width=1,
             border_color=ui_theme.BORDER)
-        self.recorder_field.grid(row=5, column=0, sticky="ew", padx=14,
+        self.recorder_field.grid(row=1, column=0, sticky="ew", padx=14,
                                  pady=(4, 0))
         self.recorder_field.grid_propagate(False)
         self.recorder_field.grid_columnconfigure(0, weight=1)
@@ -1714,26 +1820,114 @@ class StatusWindow:
         self._bind_recorder_clicks(self.recorder_field)
 
         self.hotkey_entry = ctk.CTkEntry(
-            card, textvariable=self.hotkey_var, height=34,
+            self.hotkey_panel, textvariable=self.hotkey_var, height=34,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.hotkey_entry.grid(row=6, column=0, sticky="ew", padx=14,
+        self.hotkey_entry.grid(row=2, column=0, sticky="ew", padx=14,
                                pady=(4, 0))
         self.recorder_hint_label = ctk.CTkLabel(
-            card, text="", anchor="w", justify="left", wraplength=380,
-            font=ui_theme.font(11), text_color=ui_theme.WARN)
-        self.recorder_hint_label.grid(row=7, column=0, sticky="ew", padx=14,
+            self.hotkey_panel, text="", anchor="w", justify="left",
+            wraplength=380, font=ui_theme.font(11), text_color=ui_theme.WARN)
+        self.recorder_hint_label.grid(row=3, column=0, sticky="ew", padx=14,
                                       pady=(4, 0))
-        self.hotkey_problem_label = self._form_message_label(card, 8)
+        self.hotkey_problem_label = self._form_message_label(self.hotkey_panel,
+                                                            4)
         self.type_instead_button = ctk.CTkButton(
-            card, text=TYPE_INSTEAD, width=90, height=18, fg_color="transparent",
-            hover_color=ui_theme.SURFACE_2, text_color=ui_theme.MUTED,
-            font=ui_theme.font(11), command=self.type_instead_clicked)
-        self.type_instead_button.grid(row=9, column=0, sticky="w", padx=14,
+            self.hotkey_panel, text=TYPE_INSTEAD, width=90, height=18,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED, font=ui_theme.font(11),
+            command=self.type_instead_clicked)
+        self.type_instead_button.grid(row=5, column=0, sticky="w", padx=14,
                                       pady=(2, 0))
 
+        # One panel per non-hotkey type; _paint_action_panel shows exactly one.
+        self.action_panels = {}
+        media_panel = ctk.CTkFrame(card, fg_color="transparent")
+        media_panel.grid(row=6, column=0, sticky="ew")
+        media_panel.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(media_panel, text=MEDIA_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
+                                                     padx=14, pady=(10, 0))
+        self.media_key_menu = ctk.CTkOptionMenu(
+            media_panel, values=list(MEDIA_CHOICES), width=160, height=30,
+            variable=self.media_key_var,
+            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_3,
+            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            dropdown_fg_color=ui_theme.SURFACE_2,
+            dropdown_hover_color=ui_theme.SURFACE_3,
+            dropdown_text_color=ui_theme.TEXT, font=ui_theme.font(11))
+        self.media_key_menu.grid(row=1, column=0, sticky="w", padx=14,
+                                 pady=(4, 0))
+        self.action_panels[actions.ACTION_MEDIA] = media_panel
+
+        type_panel = ctk.CTkFrame(card, fg_color="transparent")
+        type_panel.grid(row=7, column=0, sticky="ew")
+        type_panel.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(type_panel, text=TEXT_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
+                                                     padx=14, pady=(10, 0))
+        self.action_text_entry = ctk.CTkEntry(
+            type_panel, textvariable=self.action_value_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.action_text_entry.grid(row=1, column=0, sticky="ew", padx=14,
+                                    pady=(4, 0))
+        self.action_panels[actions.ACTION_TYPE] = type_panel
+
+        launch_panel = ctk.CTkFrame(card, fg_color="transparent")
+        launch_panel.grid(row=8, column=0, sticky="ew")
+        launch_panel.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(launch_panel, text=PATH_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
+                                                     padx=14, pady=(10, 0))
+        path_row = ctk.CTkFrame(launch_panel, fg_color="transparent")
+        path_row.grid(row=1, column=0, sticky="ew", padx=14, pady=(4, 0))
+        path_row.grid_columnconfigure(0, weight=1)
+        self.action_path_entry = ctk.CTkEntry(
+            path_row, textvariable=self.action_value_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.action_path_entry.grid(row=0, column=0, sticky="ew")
+        self.action_browse_button = ctk.CTkButton(
+            path_row, text=BROWSE_EXECUTABLE, width=84, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            font=ui_theme.font(11), command=self.action_browse_clicked)
+        self.action_browse_button.grid(row=0, column=1, padx=(6, 0))
+        ctk.CTkLabel(launch_panel, text=ACTION_ARGS_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=2, column=0, sticky="w",
+                                                     padx=14, pady=(8, 0))
+        self.action_args_entry = ctk.CTkEntry(
+            launch_panel, textvariable=self.action_args_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.action_args_entry.grid(row=3, column=0, sticky="ew", padx=14,
+                                    pady=(4, 0))
+        self.action_panels[actions.ACTION_LAUNCH] = launch_panel
+
+        url_panel = ctk.CTkFrame(card, fg_color="transparent")
+        url_panel.grid(row=9, column=0, sticky="ew")
+        url_panel.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(url_panel, text=URL_FIELD_LABEL, anchor="w",
+                     font=ui_theme.font(12),
+                     text_color=ui_theme.MUTED).grid(row=0, column=0, sticky="w",
+                                                     padx=14, pady=(10, 0))
+        self.action_url_entry = ctk.CTkEntry(
+            url_panel, textvariable=self.action_value_var, height=34,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.action_url_entry.grid(row=1, column=0, sticky="ew", padx=14,
+                                   pady=(4, 0))
+        self.action_panels[actions.ACTION_URL] = url_panel
+
+        self.action_problem_label = self._form_message_label(card, 10)
+
         confidence_head = ctk.CTkFrame(card, fg_color="transparent")
-        confidence_head.grid(row=10, column=0, sticky="ew", padx=14,
+        confidence_head.grid(row=11, column=0, sticky="ew", padx=14,
                              pady=(10, 0))
         confidence_head.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(confidence_head, text="Minimum confidence", anchor="w",
@@ -1750,22 +1944,22 @@ class StatusWindow:
             fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
             button_color=ui_theme.ACCENT,
             button_hover_color=ui_theme.ACCENT_2)
-        self.confidence_slider.grid(row=11, column=0, sticky="ew", padx=14,
+        self.confidence_slider.grid(row=12, column=0, sticky="ew", padx=14,
                                     pady=(4, 0))
-        self.confidence_problem_label = self._form_message_label(card, 12)
+        self.confidence_problem_label = self._form_message_label(card, 13)
         self.confidence_notice_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(11), text_color=ui_theme.WARN)
-        self.confidence_notice_label.grid(row=13, column=0, sticky="ew",
+        self.confidence_notice_label.grid(row=14, column=0, sticky="ew",
                                           padx=14, pady=(4, 0))
         self.confidence_notice_label.grid_remove()
 
         ctk.CTkLabel(card, text="Cooldown", anchor="w",
                      font=ui_theme.font(12),
                      text_color=ui_theme.MUTED).grid(
-            row=14, column=0, sticky="w", padx=14, pady=(10, 0))
+            row=15, column=0, sticky="w", padx=14, pady=(10, 0))
         stepper = ctk.CTkFrame(card, fg_color="transparent")
-        stepper.grid(row=15, column=0, sticky="w", padx=14, pady=(4, 0))
+        stepper.grid(row=16, column=0, sticky="w", padx=14, pady=(4, 0))
         self.cooldown_minus_button = ctk.CTkButton(
             stepper, text="\u2212", width=30, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -1786,13 +1980,13 @@ class StatusWindow:
             font=ui_theme.font(14),
             command=lambda: self.step_cooldown(COOLDOWN_STEP))
         self.cooldown_plus_button.grid(row=0, column=2)
-        self.cooldown_problem_label = self._form_message_label(card, 16)
+        self.cooldown_problem_label = self._form_message_label(card, 17)
 
         # v3-11: the optional foreground app filter, between Cooldown and the
         # buttons: a comma-separated entry plus an inline running-app picker
         # (never a native popup menu: that posts a visible OS menu).
         apps_head = ctk.CTkFrame(card, fg_color="transparent")
-        apps_head.grid(row=17, column=0, sticky="ew", padx=14, pady=(10, 0))
+        apps_head.grid(row=18, column=0, sticky="ew", padx=14, pady=(10, 0))
         apps_head.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(apps_head, text=APPS_FIELD_LABEL, anchor="w",
                      font=ui_theme.font(12),
@@ -1808,13 +2002,13 @@ class StatusWindow:
             card, textvariable=self.apps_var, height=34,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.apps_entry.grid(row=18, column=0, sticky="ew", padx=14,
+        self.apps_entry.grid(row=19, column=0, sticky="ew", padx=14,
                              pady=(4, 0))
         # The picker panel: one button per running app, hidden until asked for.
         self.app_picker_frame = ctk.CTkFrame(
             card, fg_color=ui_theme.SURFACE_2, corner_radius=ui_theme.RADIUS_S,
             border_width=1, border_color=ui_theme.BORDER)
-        self.app_picker_frame.grid(row=19, column=0, sticky="ew", padx=14,
+        self.app_picker_frame.grid(row=20, column=0, sticky="ew", padx=14,
                                    pady=(4, 0))
         self.app_picker_frame.grid_columnconfigure(0, weight=1)
         self.app_picker_frame.grid_remove()
@@ -1822,13 +2016,13 @@ class StatusWindow:
         self.app_picker_notice_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(11), text_color=ui_theme.MUTED)
-        self.app_picker_notice_label.grid(row=20, column=0, sticky="ew",
+        self.app_picker_notice_label.grid(row=21, column=0, sticky="ew",
                                           padx=14, pady=(4, 0))
         self.app_picker_notice_label.grid_remove()
-        self.apps_problem_label = self._form_message_label(card, 21)
+        self.apps_problem_label = self._form_message_label(card, 22)
 
         buttons = ctk.CTkFrame(card, fg_color="transparent")
-        buttons.grid(row=22, column=0, sticky="w", padx=14, pady=(10, 12))
+        buttons.grid(row=23, column=0, sticky="w", padx=14, pady=(10, 12))
         self.form_cancel_button = ctk.CTkButton(
             buttons, text="Cancel", width=80, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -1845,7 +2039,7 @@ class StatusWindow:
         self.form_message_label = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=380,
             text_color=WARNING)
-        self.form_message_label.grid(row=23, column=0, sticky="ew", padx=14,
+        self.form_message_label.grid(row=24, column=0, sticky="ew", padx=14,
                                      pady=(0, 10))
         if self.hotkey_mode == "type":
             self.recorder_field.grid_remove()
@@ -1855,6 +2049,7 @@ class StatusWindow:
             self.hotkey_entry.grid_remove()
             self.type_instead_button.configure(text=TYPE_INSTEAD,
                                                command=self.type_instead_clicked)
+        self._paint_action_panel()
         self._refresh_recorder_ui()
 
     def _skipped_text(self, phrase):
@@ -1878,11 +2073,27 @@ class StatusWindow:
         else:
             if not math.isfinite(cooldown):
                 cooldown = text       # "nan"/"inf" is not a cooldown either
+        action_type = self._current_action_type()
+        if action_type == actions.ACTION_HOTKEY:
+            hotkey = self.hotkey_var.get()
+            action_value = ""
+            action_args = ""
+        elif action_type == actions.ACTION_MEDIA:
+            hotkey = ""
+            action_value = MEDIA_VALUES.get(self.media_key_var.get(), "")
+            action_args = ""
+        else:
+            hotkey = ""
+            action_value = self.action_value_var.get()
+            action_args = self.action_args_var.get()
         return settings.Command(phrase=self.phrase_var.get(),
-                                hotkey=self.hotkey_var.get(),
+                                hotkey=hotkey,
                                 min_confidence=self.confidence_var.get(),
                                 cooldown_sec=cooldown,
-                                apps=self._parsed_apps())
+                                apps=self._parsed_apps(),
+                                action_type=action_type,
+                                action_value=action_value,
+                                action_args=action_args)
 
     def _parsed_apps(self):
         """The apps field as a tuple: split on commas, strip, drop empties.
@@ -1894,6 +2105,100 @@ class StatusWindow:
         text = self.apps_var.get()
         return tuple(part.strip() for part in text.split(",") if part.strip())
 
+    # ---- the action type selector (v3-16) --------------------------------
+    def _current_action_type(self):
+        """The action type the selector shows (a missing value is a hotkey)."""
+        self._assert_main_thread()
+        return ACTION_TYPE_VALUES.get(self.action_type_var.get(),
+                                      actions.ACTION_HOTKEY)
+
+    def _action_type_changed(self, *args):
+        """The selector changed: swap the input panel and re-validate live."""
+        self._assert_main_thread()
+        if not self.form_open:
+            return
+        if not self._loading_form:
+            self.touched["action_type"] = True
+            self.touched["action_value"] = True
+            self.touched["action_args"] = True
+        if self._current_action_type() != actions.ACTION_HOTKEY:
+            # Leaving the recorder disarms it: a hidden field must never eat
+            # the next key press in this window.
+            self._stop_recording()
+        self._paint_action_panel()
+        self._update_form()
+
+    def _paint_action_panel(self):
+        """Show exactly one input panel for the selected action type (L64)."""
+        self._assert_main_thread()
+        panels = [self.hotkey_panel, *self.action_panels.values()]
+        for panel in panels:
+            if panel is not None and panel.winfo_exists():
+                panel.grid_remove()
+        wanted = self._current_action_type()
+        if wanted == actions.ACTION_HOTKEY:
+            panel = self.hotkey_panel
+        else:
+            panel = self.action_panels.get(wanted)
+        if panel is not None and panel.winfo_exists():
+            panel.grid()
+
+    def action_browse_clicked(self):
+        """The launch Browse button: the injected seam, else the OS file dialog.
+
+        The seam is resolved HERE (not in __init__), so a monkeypatch of
+        `tkinter.filedialog.askopenfilename` is intercepted too (L67). A
+        cancelled dialog ("" / None) leaves an existing path untouched.
+        """
+        self._assert_main_thread()
+        choose = self._browse_executable or tkinter.filedialog.askopenfilename
+        path = choose()
+        if path:
+            self.action_value_var.set(os.fspath(path))
+
+    def test_command_clicked(self, index):
+        """A card's Test button: run the action once, never restart the run."""
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if not 0 <= index < len(state["commands"]):
+            return
+        self.action_test_message = ""
+        self._paint_editor_notice()
+        self.controller.test_command(state["commands"][index])
+
+    def _adopt_action_test_error(self):
+        """Move the controller's Test failure into the editor notice (v3-16).
+
+        Read and cleared like `sound_test_error`: never part of the rebuild
+        key, so a failed Test does not destroy every card.
+        """
+        self._assert_main_thread()
+        failure = self.controller.action_test_error
+        if failure is None:
+            return
+        self.controller.action_test_error = None
+        self.action_test_message = failure
+        self._paint_editor_notice()
+
+    def _paint_editor_notice(self):
+        """The tab's notice line, updated in place (no card rebuild)."""
+        self._assert_main_thread()
+        label = self.editor_notice_label
+        if label is None or not label.winfo_exists():
+            return
+        state = self.controller.editor_state()
+        lines = list(state["errors"])
+        if state["errors"]:
+            lines.append(SETTINGS_BROKEN)
+        elif self.apply_message:
+            lines.append(self.apply_message)
+        if self.action_test_message:
+            lines.append(self.action_test_message)
+        notice = "\n".join(lines)
+        if notice != self.editor_notice:
+            self.editor_notice = notice
+            label.configure(text=notice)
+
     def _vocabulary_problem(self, phrase):
         """The editor's model check: the SAME rule Listener._known_commands uses."""
         self._assert_main_thread()
@@ -1947,7 +2252,8 @@ class StatusWindow:
         command = self._form_command()
         problems = settings.validate_command(command, others)
         by_field = {"phrase": [], "hotkey": [], "min_confidence": [],
-                    "cooldown_sec": [], "apps": []}
+                    "cooldown_sec": [], "apps": [],
+                    "action_type": [], "action_value": [], "action_args": []}
         for problem in problems:
             for name in by_field:
                 prefix = name + ": "
@@ -1966,6 +2272,24 @@ class StatusWindow:
             ok_text=PHRASE_KNOWN if command.phrase else "", help_text=PHRASE_HELP)
         self._set_field_message(
             self.hotkey_problem_label, " ".join(by_field["hotkey"]), "hotkey")
+        action_problem = " ".join(by_field["action_type"]
+                                  + by_field["action_value"]
+                                  + by_field["action_args"])
+        action_touched = (self.touched.get("action_type")
+                          or self.touched.get("action_value")
+                          or self.touched.get("action_args"))
+        if self._current_action_type() == actions.ACTION_HOTKEY:
+            self.action_problem_label.configure(text="",
+                                                text_color=ui_theme.FAINT)
+        elif action_problem and (action_touched
+                                 or self.editing_index is not None):
+            # A stored value the window cannot use is an error at once (a moved
+            # launch exe), never only after the field is touched (gate 1 note 3).
+            self.action_problem_label.configure(text=action_problem,
+                                                text_color=ui_theme.BAD)
+        else:
+            self._set_field_message(self.action_problem_label, action_problem,
+                                    "action_value", help_text=ACTION_HELP)
         cooldown_problem = " ".join(by_field["cooldown_sec"])
         if extra and not self.touched.get("cooldown_sec"):
             # Gate 1 note 2: a STORED value above the window's cap is an error
@@ -2049,6 +2373,7 @@ class StatusWindow:
         self._assert_main_thread()
         self.form_open = True
         self.apply_message = ""
+        self.action_test_message = ""
         self.recording = False
         self._unbind_recorder()
         self._paint_editor()
@@ -2084,6 +2409,10 @@ class StatusWindow:
             self.confidence_var.set(0.9)
             self.cooldown_var.set("3")
             self.apps_var.set("")
+            self.action_type_var.set(ACTION_TYPE_LABELS[actions.ACTION_HOTKEY])
+            self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
+            self.action_value_var.set("")
+            self.action_args_var.set("")
         finally:
             self._loading_form = False
         self.touched = {}
@@ -2112,6 +2441,19 @@ class StatusWindow:
                                                 command.min_confidence)))
             self.cooldown_var.set(f"{command.cooldown_sec:g}")
             self.apps_var.set(", ".join(command.apps))
+            action_type = command.action_type
+            self.action_type_var.set(ACTION_TYPE_LABELS.get(
+                action_type, ACTION_TYPE_LABELS[actions.ACTION_HOTKEY]))
+            if action_type == actions.ACTION_MEDIA:
+                self.media_key_var.set(actions.MEDIA_LABELS.get(
+                    command.action_value,
+                    actions.MEDIA_LABELS["play_pause"]))
+                self.action_value_var.set("")
+                self.action_args_var.set("")
+            else:
+                self.media_key_var.set(actions.MEDIA_LABELS["play_pause"])
+                self.action_value_var.set(command.action_value)
+                self.action_args_var.set(command.action_args)
         finally:
             self._loading_form = False
         self.touched = {}
@@ -2128,6 +2470,7 @@ class StatusWindow:
             return
         self.pending_delete = index
         self.apply_message = ""
+        self.action_test_message = ""
         self._paint_editor()
 
     def cancel_delete_clicked(self):
@@ -2155,6 +2498,7 @@ class StatusWindow:
         self._assert_main_thread()
         if not self.form_open or self.apply_running:
             return
+        self.action_test_message = ""
         state = self.controller.editor_state()
         if state["errors"]:
             return                         # never save over a broken file
@@ -2223,7 +2567,10 @@ class StatusWindow:
         state = "normal" if enabled else "disabled"
         for widget in (self.phrase_entry, self.hotkey_entry,
                        self.cooldown_entry, self.apps_entry,
-                       self.pick_app_button):
+                       self.pick_app_button, self.action_type_menu,
+                       self.media_key_menu, self.action_text_entry,
+                       self.action_path_entry, self.action_browse_button,
+                       self.action_args_entry, self.action_url_entry):
             if widget is not None and widget.winfo_exists():
                 widget.configure(state=state)
 
@@ -3259,7 +3606,9 @@ class StatusWindow:
         self._last_trigger = last
         key = None if last is None else (last.get("phrase"), last.get("hotkey"),
                                          last.get("confidence"),
-                                         last.get("time"))
+                                         last.get("time"),
+                                         last.get("action_type", "hotkey"),
+                                         last.get("action_label", ""))
         if key == self._rendered.get("last"):
             return
         self._rendered["last"] = key
@@ -3278,21 +3627,39 @@ class StatusWindow:
         moment = last.get("time")
         self.last_time_label.configure(
             text="" if moment is None else "pressed at " + self._clock(moment))
-        self._set_keycaps(last.get("hotkey"))
+        self._set_keycaps(last.get("hotkey"),
+                          last.get("action_type", "hotkey"),
+                          last.get("action_label", ""))
         self._render_age()
 
-    def _set_keycaps(self, hotkey):
-        """Draw the hotkey's keycaps once per hotkey (rebuilt only on a change)."""
+    def _set_keycaps(self, hotkey, action_type="hotkey", action_label=""):
+        """Draw the trigger once per hotkey/action (rebuilt only on a change).
+
+        A hotkey trigger keeps the keycaps; a non-hotkey one has no keycaps, so
+        its action label is shown instead (v3-16).
+        """
         self._assert_main_thread()
-        if hotkey == self._keys_hotkey:
+        cache_key = (action_type, hotkey, action_label)
+        if cache_key == self._keys_hotkey:
             return
-        self._keys_hotkey = hotkey
+        self._keys_hotkey = cache_key
         self._clear(self.keys_holder)
-        if hotkey:
-            self.keys_frame = widgets.keycaps(self.keys_holder, hotkey)
-            self.keys_frame.grid(row=0, column=0, sticky="w")
+        if action_type == actions.ACTION_HOTKEY:
+            if hotkey:
+                self.keys_frame = widgets.keycaps(self.keys_holder, hotkey)
+                self.keys_frame.grid(row=0, column=0, sticky="w")
+            else:
+                self.keys_frame = None
         else:
-            self.keys_frame = None
+            text = action_label or hotkey or ""
+            if text:
+                self.keys_frame = ctk.CTkLabel(
+                    self.keys_holder, text=text, anchor="w",
+                    font=ui_theme.font(ui_theme.FONT_SUB),
+                    text_color=ui_theme.ACCENT)
+                self.keys_frame.grid(row=0, column=0, sticky="w")
+            else:
+                self.keys_frame = None
 
     def _render_age(self):
         """The age hint; repainted only when its text changes (at most 1/s)."""
@@ -3404,7 +3771,9 @@ class StatusWindow:
         self._assert_main_thread()
         entries = list(history)[-HISTORY_ROWS:][::-1]        # newest first
         key = tuple((entry["time"], entry["phrase"], entry["confidence"],
-                     entry["outcome"], entry.get("hotkey")) for entry in entries)
+                     entry["outcome"], entry.get("hotkey"),
+                     entry.get("action_type", "hotkey"),
+                     entry.get("action_label", "")) for entry in entries)
         if key == self._rendered.get("recent"):
             return
         self._rendered["recent"] = key
@@ -3533,6 +3902,9 @@ class StatusWindow:
         """(token, chip text) for one history row (design .chip.*)."""
         outcome = str(entry["outcome"])
         if outcome == "fired":
+            if entry.get("action_type", "hotkey") != actions.ACTION_HOTKEY:
+                return "ok", (entry.get("action_label")
+                              or entry.get("hotkey") or "")
             keys = "+".join(widgets.hotkey_label(entry.get("hotkey") or ""))
             return "ok", ("Pressed " + keys).rstrip()
         if outcome.endswith("cooldown"):
```

## Gate 1 decision (Architect)

APPROVE — read `controller.action_test_error` directly (`controller.py` stays untouched and out of scope); follow the notes below.

Notes for the builder:

1. **Answer to Question (`controller.action_test_error`)**: Read `controller.action_test_error` directly rather than modifying `controller.py`. Follow the existing `sound_test_error` read-and-clear pattern ([window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py#L3706-L3712), [controller.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/controller.py#L177-L180)):
   - Do **not** put `controller.action_test_error` into `_render_editor`'s rebuild `key` (that would destroy/rebuild every card on a Test failure and leave the error stuck on the controller).
   - Instead, adopt and clear `self.controller.action_test_error` into a window attribute (e.g. `self.action_test_message`) and update `editor_notice_label` in place before the `if key == self._editor_key: return` early exit.
   - Clear `self.action_test_message = ""` when clicking a card's Test button (before calling `self.controller.test_command(command)`), and on form open/save/delete so stale test errors do not linger.
   - Pin both the success path (injected `action_runner` called without restarting the listener) and the failure path (raising `action_runner` populates `editor_notice_label` non-blockingly and clears on the next Test click).

2. **`browse_executable` seam and `conftest.py` guard (F117/L42)**:
   - Add `browse_executable=None` to `StatusWindow.__init__`, add an explicit `import tkinter.filedialog`, and resolve `(self._browse_executable or tkinter.filedialog.askopenfilename)` inside the Browse click handler so both injected seams and monkeypatches intercept.
   - If `browse_executable()` returns `""` or `None` (cancelled dialog), leave `action_value_var` untouched (do not wipe an existing path).
   - Add an autouse `no_real_filedialog` guard in [tests/conftest.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/conftest.py) blocking `tkinter.filedialog.askopenfilename` so no test can ever pop an OS file dialog.
   - Cite stdlib `tkinter/filedialog.py` (`askopenfilename`) per standing rule 3.

3. **Editor state, panel swap, widget cleanup, and live validation**:
   - On `add_command_clicked()`: initialize `action_type_var` to `"Hotkey"`, `media_key_var` to `"Play / Pause"` (valid default), `action_value_var` to `""`, and `action_args_var` to `""`.
   - On `edit_command_clicked(index)`: populate `action_type_var` from `command.action_type`; for `media`, set `media_key_var` via `actions.MEDIA_LABELS` (and `action_value_var`/`action_args_var` to `""`); for `type`/`launch`/`url`, set `action_value_var` to `command.action_value` and `action_args_var` to `command.action_args` (and `media_key_var` to `"Play / Pause"`).
   - Call `_paint_action_panel()` at the end of `_build_editor_card()` so a background model-load repaint preserves the currently selected non-hotkey panel; switching away from `hotkey` must call `_stop_recording()` and unbind `<KeyPress>`.
   - Reset all new editor widget references (`action_type_menu`, `hotkey_panel`, `action_panels`, `media_key_menu`, `action_text_entry`, `action_path_entry`, `action_browse_button`, `action_args_entry`, `action_url_entry`, `action_problem_label`) in `_render_editor`'s cleanup block before rebuilding `editor_list`, and include the new input controls in `_set_form_fields_enabled`.
   - In `_update_form`: add `"action_type"`, `"action_value"`, `"action_args"` to `by_field`. Keep `hotkey` errors on `hotkey_problem_label` (and hide/clear `action_problem_label` in `hotkey` mode); for non-hotkey modes, show `action_type`/`action_value`/`action_args` problems on `action_problem_label`. If an edited existing command already has an invalid stored `action_value` or `action_args` (e.g. a moved `launch` executable), display the problem immediately without waiting for `touched`, mirroring `cooldown_extra`.

4. **Cards and Activity cache keys**:
   - Keep `entry["keys"]` present on every card (for `editor_helpers.CARD_KEYS` compatibility) and keep hotkey cards byte-for-byte unchanged; place `entry["test_button"]` in the card's `actions` row alongside Edit/Delete (and `None` while inline delete confirm is active).
   - In `_render_last`: include `action_type` and `action_label` in `_rendered["last"]`, and key `_set_keycaps` on `(action_type, hotkey, action_label)` (not `hotkey` alone, since consecutive non-hotkey triggers both have `hotkey=""` and would otherwise skip repainting `keys_holder`).
   - In `_render_recent`: include `action_type` and `action_label` in `_rendered["recent"]`; in `_row_outcome`, keep hotkey `"Pressed " + keys` byte-identical and return `entry.get("action_label") or entry.get("hotkey") or ""` for non-hotkey fired entries.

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
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)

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