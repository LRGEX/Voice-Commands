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

TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Users cannot back up, share, or restore their Voice Commands configuration from the app; there is no Export or Import settings JSON workflow.
REPRO: Open the Settings tab in `window.StatusWindow`. There are no Export or Import buttons, and `settings.py` / `controller.py` provide no validated `export_settings` / `import_settings` helpers that refuse corrupt or invalid JSON files without touching active settings.
SCOPE: settings.py, controller.py, window.py, tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. `settings.py` export & import helpers:
   - `export_settings(config, path)` validates `config` (refusing invalid `Settings` with `ValueError`, matching `save()`) and writes it atomically to `path` via `save(config, path)` (temp file + `os.replace`, UTF-8 JSON).
   - `import_settings(path)` reads and validates the file strictly:
     - Missing file, unreadable file, invalid JSON, non-object JSON, or any settings/command validation error returns `(None, errors)` where `errors` is a non-empty list of human-readable strings (note: `settings.load()` returns defaults when a file does not exist — `import_settings()` MUST treat a missing file as an error, NOT silently import defaults!).
     - Valid file returns `(Settings, [])` with every field preserved (`commands` including `enabled`, `aliases`, `apps`, `action_type`/`action_value`/`action_args`, `refire_on_silence`, `silence_delay_sec`; plus `mic_device`, `model_path`, `theme`, `sound_on_trigger`, `pause_hotkey`, `version`).
2. `controller.py` export & import methods:
   - `controller.export_settings(path) -> tuple[bool, str]`: loads current settings if needed; if current settings have load errors (`self.settings_errors`), refuses with `(False, ...)` instead of exporting broken defaults; otherwise writes atomically to `path` via `settings.export_settings(...)` and returns `(True, "")` (or `(False, error_message)` on OS/write failure).
   - `controller.import_settings(path) -> tuple[bool, str]`: validates `path` via `settings.import_settings(path)` FIRST; on any error, leaves active in-memory settings, the active `settings.json`, and the running listener completely untouched and returns `(False, error_message)`. On success, applies the imported `Settings` through `self.apply_settings(imported)` (atomic save to `self.settings_path`, updates theme/sound/pause_hotkey, restarts listener if listening, stays paused if paused) and returns `(ok, message)`.
3. `window.py` Settings tab UI:
   - Add **Export…** and **Import…** buttons (and an inline status/error notice label) in the Settings tab's About card (near Settings file / Open folder, without disturbing existing About rows or the LRGEX developer logo).
   - Add optional injectable seams `browse_export_path=None` and `browse_import_path=None` on `StatusWindow.__init__`, resolved AT CLICK TIME (never bound in `__init__`, matching `action_browse_clicked` / L67) to `tkinter.filedialog.asksaveasfilename` (defaultextension `.json`, filetypes JSON) and `tkinter.filedialog.askopenfilename` (filetypes JSON).
   - Cancelling the dialog (`""` or `None`) is a clean no-op (no file written, no error).
   - Export and Import run off the Tk main thread (worker thread → `requests` queue, like `_start_apply`) so Tk never blocks on disk I/O or listener restart; buttons disable while an operation is in flight; completion shows a clear success or error message in the notice label and refreshes theme / Commands / Settings state on Import.
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_import_export_settings.py`, cover core round-trip, missing/corrupt/invalid JSON refusal (active `settings.json` byte-identical after failed import), controller pause-stays-paused / listening-restarts behavior, and UI Export/Import + cancel + error notice using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and injected `browse_export_path` / `browse_import_path` seams (NEVER open real OS dialogs, real mic streams, or touch real `%APPDATA%`).
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_import_export_settings.py` includes a `V322_REG` test that calls `controller.import_settings(bad_path)` on both a missing file and a corrupt/invalid JSON file, asserting `(False, msg)` is returned and the active `settings.json` is byte-identical afterward, AND calls `export_settings` + `import_settings` round-trip preserving all v3.3 command fields (`enabled`, `aliases`, `refire_on_silence`, `silence_delay_sec`).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_import_export_settings.py -k V322_REG`

## Builder diff (a7a49e76cba90458546b9a43017e0b5b40c669b2..e9dbb4f2ba436cb4ee4f8db82cf744d3480a78ca)

```
diff --git a/controller.py b/controller.py
index 46130c8..3e0da81 100644
--- a/controller.py
+++ b/controller.py
@@ -578,6 +578,43 @@ class AppController:
         # Outside _run_lock (the hotkey swap takes its own lock; gate 1 site).
         self._apply_hotkey(loaded)
 
+    def export_settings(self, path):
+        """Back up the loaded settings to `path`; (ok, message).
+
+        Refuses while the loaded file has errors: exporting the DEFAULTS a
+        broken file fell back to would silently replace the user's backup with
+        something the app never displayed. The current settings are loaded
+        first (without the model) when nothing has been read yet.
+        """
+        if self.settings is None:
+            self.ensure_settings_ready()
+        with self._run_lock:
+            config = self.settings
+            errors = list(self.settings_errors)
+        if errors:
+            return False, "the settings file has errors: " + "; ".join(errors)
+        if config is None:
+            return False, "the settings are not loaded"
+        try:
+            settings.export_settings(config, path)
+        except (OSError, ValueError) as exc:
+            return False, str(exc)
+        return True, ""
+
+    def import_settings(self, path):
+        """Import validated settings from `path`; (ok, message).
+
+        Validation runs FIRST: a missing/corrupt/invalid file leaves the active
+        settings, settings.json and the running listener completely untouched.
+        Only a fully valid file reaches apply_settings (atomic save + restart
+        when listening, stay paused while paused).
+        """
+        imported, errors = settings.import_settings(path)
+        if imported is None:
+            return False, "; ".join(errors)
+        ok, message = self.apply_settings(imported)
+        return ok, message or ""
+
     @property
     def settings_file(self):
         """The settings path this app reads and writes (the About card).
diff --git a/settings.py b/settings.py
index ccea70b..cf45fe0 100644
--- a/settings.py
+++ b/settings.py
@@ -529,6 +529,71 @@ def save(settings, path=None):
                 pass
 
 
+def _settings_problem(config):
+    """Every problem with a Settings about to be EXPORTED; [] means usable.
+
+    The SAME rules load() applies to a file: each command is checked with
+    validate_command (its own fields, and its phrase/aliases against every
+    earlier command) and each scalar field with load()'s own field rule. A
+    launch path is NOT required to exist (check_exists=False), because moving
+    an exe must not make a settings file that loaded fine impossible to back up.
+    """
+    if not isinstance(config, Settings):
+        return ["the settings must be a Settings object"]
+    commands = config.commands
+    if not isinstance(commands, (list, tuple)) or not commands:
+        return ["commands: must be a non-empty list of commands"]
+    problems = []
+    accepted = []
+    for index, command in enumerate(commands):
+        if not isinstance(command, Command):
+            problems.append(f"commands[{index}]: must be a Command")
+            continue
+        problems.extend(f"commands[{index}]: {problem}" for problem in
+                        validate_command(command, accepted, check_exists=False))
+        accepted.append(command)
+    checks = (("theme", _theme_problem(config.theme)),
+              ("sound_on_trigger", _sound_problem(config.sound_on_trigger)),
+              ("mic_device", _mic_problem(config.mic_device)),
+              ("pause_hotkey", validate_pause_hotkey(config.pause_hotkey)))
+    for name, reason in checks:
+        if reason is not None:
+            problems.append(f"{name}: {reason}")
+    if not isinstance(config.model_path, str) or not config.model_path:
+        problems.append("model_path: must be a non-empty string")
+    return problems
+
+
+def export_settings(config, path):
+    """Validate `config` and write it atomically to `path` (save's temp swap).
+
+    Raises ValueError, WITHOUT writing anything, when `config` is not a valid
+    Settings (see _settings_problem): an export must never hand the user a
+    file this app would load with errors.
+    """
+    problems = _settings_problem(config)
+    if problems:
+        raise ValueError("; ".join(problems))
+    save(config, path)
+
+
+def import_settings(path):
+    """(Settings, []) for a fully valid file, else (None, errors).
+
+    A MISSING file is an error here: load() would CREATE it with defaults,
+    which would turn "I picked the wrong file" into "import the defaults".
+    The picked file is only read -- nothing is written and no active settings
+    change; the caller decides what to do with the validated Settings.
+    """
+    target = os.fspath(path)
+    if not os.path.exists(target):
+        return None, [f"{target}: no such file"]
+    config, errors = load(target)
+    if errors:
+        return None, errors
+    return config, []
+
+
 def _as_dict(settings):
     return {
         "version": settings.version,
diff --git a/tests/conftest.py b/tests/conftest.py
index 83a995e..3a87618 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -119,6 +119,14 @@ def no_real_filedialog(monkeypatch):
         raise AssertionError("tests must inject the browse_executable seam")
 
     monkeypatch.setattr(tkinter.filedialog, "askopenfilename", forbidden)
+    # v3-22: the About card's Export dialog uses the SAVE dialog; without this
+    # the one test that forgets to inject `browse_export_path` would open a
+    # real OS Save dialog (stdlib tkinter/filedialog.py, asksaveasfilename).
+    def forbidden_save(*args, **kwargs):
+        raise AssertionError("tests must inject the browse_export_path seam")
+
+    monkeypatch.setattr(tkinter.filedialog, "asksaveasfilename",
+                        forbidden_save)
 
 
 TCL_INIT_ATTEMPTS = 5
diff --git a/tests/test_import_export_settings.py b/tests/test_import_export_settings.py
new file mode 100644
index 0000000..2435235
--- /dev/null
+++ b/tests/test_import_export_settings.py
@@ -0,0 +1,419 @@
+"""Export / Import the whole settings file (v3-22, I56).
+
+Real files under tmp_path and the real controller; the UI tests share ONE
+StatusWindow on the session `shared_root` (L68) and inject both file-dialog
+seams, so no test opens an OS dialog (tests/conftest.py also guards
+`tkinter.filedialog.askopenfilename`/`asksaveasfilename`:
+https://docs.python.org/3/library/dialog.html#tkinter.filedialog.asksaveasfilename)
+and no test touches the real %APPDATA% file.
+
+A tree before this item fails the REGRESSION test as a plain assertion (the
+controller has no import_settings yet), never as a load error.
+"""
+
+import copy
+import json
+import threading
+
+import pytest
+
+import app_helpers
+import listener
+import settings
+
+# Every v3.3 command field the round-trip must preserve.
+FULL_COMMANDS = [
+    {"phrase": "discord clip that", "hotkey": "alt+c",
+     "min_confidence": 0.9, "cooldown_sec": 3,
+     "enabled": True, "aliases": ["clip that"], "apps": ["Discord.exe"],
+     "action_type": "hotkey", "action_value": "", "action_args": "",
+     "refire_on_silence": True, "silence_delay_sec": 1.5},
+    {"phrase": "play my music", "hotkey": "",
+     "min_confidence": 0.7, "cooldown_sec": 1,
+     "enabled": False, "aliases": [], "apps": [],
+     "action_type": "media", "action_value": "play_pause", "action_args": "",
+     "refire_on_silence": False, "silence_delay_sec": 0.5},
+]
+
+
+def full_settings(**overrides):
+    data = {"version": 3, "mic_device": None, "model_path": listener.MODEL_PATH,
+            "theme": "dark", "sound_on_trigger": True, "pause_hotkey": "",
+            "commands": copy.deepcopy(FULL_COMMANDS)}
+    data.update(overrides)
+    return data
+
+
+def write_full(path, **overrides):
+    path.write_text(json.dumps(full_settings(**overrides)), encoding="utf-8")
+    return path
+
+
+def make_loaded_controller(path, model):
+    """A real controller whose settings.json is already loaded (no listener)."""
+    controller = app_helpers.make_controller(path, model)
+    controller.ensure_settings_ready()
+    return controller
+
+
+def wait_for_transfer(window, timeout=30.0):
+    def finished():
+        window.drain()
+        return window.settings_transfer_running is False
+
+    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
+        f"the settings transfer never finished; requests "
+        f"{list(window.requests.queue)}")
+    return window
+
+
+# ---- settings.py helpers --------------------------------------------------
+
+def test_settings_export_and_import_round_trip_every_field(tmp_path):
+    path = write_full(tmp_path / "settings.json", theme="light",
+                      sound_on_trigger=False, mic_device="Microphone (USB)",
+                      pause_hotkey="ctrl+alt+p")
+    config, errors = settings.load(path)
+    assert errors == []
+    exported = tmp_path / "backup.json"
+
+    settings.export_settings(config, exported)
+
+    imported, errors = settings.import_settings(exported)
+    assert errors == []
+    assert imported.version == config.version
+    assert imported.mic_device == config.mic_device
+    assert imported.model_path == config.model_path
+    assert imported.theme == config.theme
+    assert imported.sound_on_trigger == config.sound_on_trigger
+    assert imported.pause_hotkey == config.pause_hotkey
+    assert imported.commands == config.commands
+
+
+def test_settings_export_refuses_invalid_settings_without_writing(tmp_path):
+    path = write_full(tmp_path / "settings.json")
+    config, errors = settings.load(path)
+    assert errors == []
+    exported = tmp_path / "backup.json"
+
+    with pytest.raises(ValueError):
+        settings.export_settings(dict(commands=[]), exported)
+    assert not exported.exists()
+
+    with pytest.raises(ValueError):
+        settings.export_settings(
+            settings.Settings(commands=[], version=1, mic_device=None,
+                              model_path=listener.MODEL_PATH, theme="dark",
+                              sound_on_trigger=False, pause_hotkey=""),
+            exported)
+    assert not exported.exists()
+
+    with pytest.raises(ValueError):
+        settings.export_settings(
+            settings.Settings(commands=list(config.commands), theme="neon",
+                              mic_device=None, model_path=listener.MODEL_PATH,
+                              sound_on_trigger=False, pause_hotkey=""),
+            exported)
+    assert not exported.exists()
+
+
+def test_settings_import_refuses_missing_and_invalid_files(tmp_path):
+    missing = tmp_path / "nope.json"
+    imported, errors = settings.import_settings(missing)
+    assert imported is None
+    assert errors
+    assert not missing.exists()          # load()'s default creation never runs
+
+    corrupt = tmp_path / "corrupt.json"
+    corrupt.write_text("{not json", encoding="utf-8")
+    imported, errors = settings.import_settings(corrupt)
+    assert imported is None and errors
+
+    listed = tmp_path / "list.json"
+    listed.write_text("[1, 2, 3]", encoding="utf-8")
+    imported, errors = settings.import_settings(listed)
+    assert imported is None and errors
+
+    bad_command = tmp_path / "bad.json"
+    data = full_settings()
+    data["commands"][1]["silence_delay_sec"] = 99
+    bad_command.write_text(json.dumps(data), encoding="utf-8")
+    imported, errors = settings.import_settings(bad_command)
+    assert imported is None and errors
+
+
+# ---- the controller (REGRESSION) ------------------------------------------
+
+def test_V322_REG_import_refuses_and_roundtrip(tmp_path, model):
+    """V322_REG: bad imports change nothing; a good export/import keeps v3.3."""
+    path = write_full(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert callable(getattr(controller, "import_settings", None))
+        assert callable(getattr(controller, "export_settings", None))
+        assert callable(getattr(settings, "import_settings", None))
+        assert callable(getattr(settings, "export_settings", None))
+        controller.ensure_settings_ready()
+        assert controller.settings_errors == []
+        before = path.read_bytes()
+
+        missing = tmp_path / "missing.json"
+        ok, message = controller.import_settings(missing)
+        assert ok is False and message
+        assert not missing.exists()      # no defaults file created
+        assert path.read_bytes() == before
+
+        corrupt = tmp_path / "corrupt.json"
+        corrupt.write_text("{not json", encoding="utf-8")
+        ok, message = controller.import_settings(corrupt)
+        assert ok is False and message
+        assert path.read_bytes() == before
+
+        listed = tmp_path / "list.json"
+        listed.write_text("[]", encoding="utf-8")
+        ok, message = controller.import_settings(listed)
+        assert ok is False and message
+        assert path.read_bytes() == before
+
+        exported = tmp_path / "exported.json"
+        ok, message = controller.export_settings(exported)
+        assert ok is True and message == ""
+        assert exported.is_file()
+
+        imported, errors = settings.import_settings(exported)
+        assert errors == []
+        first, second = imported.commands
+        assert first.enabled is True
+        assert first.aliases == ("clip that",)
+        assert first.apps == ("Discord.exe",)
+        assert first.action_type == "hotkey"
+        assert first.action_value == "" and first.action_args == ""
+        assert first.refire_on_silence is True
+        assert first.silence_delay_sec == 1.5
+        assert second.enabled is False
+        assert second.action_type == "media"
+        assert second.action_value == "play_pause"
+        assert second.refire_on_silence is False
+        assert second.silence_delay_sec == 0.5
+        assert imported.mic_device is None
+        assert imported.model_path == listener.MODEL_PATH
+        assert imported.theme == "dark"
+        assert imported.sound_on_trigger is True
+        assert imported.pause_hotkey == ""
+        assert imported.version == 3
+
+        ok, message = controller.import_settings(exported)
+        assert ok is True and message == ""
+        assert controller.listening is False
+        assert controller.editor_state()["commands"] == tuple(imported.commands)
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_controller_export_refuses_a_file_that_loaded_with_errors(tmp_path, model):
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+    controller = make_loaded_controller(path, model)
+    exported = tmp_path / "backup.json"
+    try:
+        assert controller.settings_errors
+        ok, message = controller.export_settings(exported)
+        assert ok is False and message
+        assert not exported.exists()
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_failed_import_leaves_a_running_listener_untouched(tmp_path, model):
+    path = write_full(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        commands = controller.editor_state()["commands"]
+        before = path.read_bytes()
+        corrupt = tmp_path / "corrupt.json"
+        corrupt.write_text("{not json", encoding="utf-8")
+
+        ok, message = controller.import_settings(corrupt)
+
+        assert ok is False and message
+        assert controller.listening is True
+        assert controller.editor_state()["commands"] == commands
+        assert path.read_bytes() == before
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_import_while_paused_stays_paused_and_saves(tmp_path, model):
+    path = write_full(tmp_path / "settings.json")
+    imported_path = write_full(
+        tmp_path / "other.json",
+        commands=[FULL_COMMANDS[1]], sound_on_trigger=False, theme="light")
+    controller = make_loaded_controller(path, model)
+    try:
+        assert controller.listening is False
+
+        ok, message = controller.import_settings(imported_path)
+
+        assert ok is True and message == ""
+        assert controller.listening is False
+        saved, errors = settings.load(path)
+        assert errors == []
+        assert list(saved.commands) == list(controller.editor_state()["commands"])
+        assert saved.sound_on_trigger is False
+        assert saved.pause_hotkey == ""
+        assert saved.theme == "light"
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_import_while_listening_restarts_with_the_imported_commands(tmp_path, model):
+    path = write_full(tmp_path / "settings.json")
+    imported_path = write_full(
+        tmp_path / "other.json", commands=[FULL_COMMANDS[0]])
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert len(controller.editor_state()["commands"]) == 2
+
+        ok, message = controller.import_settings(imported_path)
+
+        assert ok is True and message == ""
+        assert controller.listening is True
+        assert controller.command_count == 1
+        assert len(controller.editor_state()["commands"]) == 1
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- the Settings tab's About card (ONE shared window, L68) ---------------
+
+class Seams:
+    """The two file-dialog seams and the paths they return (no OS dialog)."""
+
+    def __init__(self):
+        self.export_path = ""
+        self.import_path = ""
+        self.calls = []
+
+    def export(self, **kwargs):
+        self.calls.append(("export", kwargs))
+        return self.export_path
+
+    def import_(self, **kwargs):
+        self.calls.append(("import", kwargs))
+        return self.import_path
+
+
+def open_settings_tab(window):
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    return window
+
+
+@pytest.fixture(scope="module")
+def ui(tmp_path_factory, model, shared_root):
+    folder = tmp_path_factory.mktemp("import_export_ui")
+    path = write_full(folder / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    seams = Seams()
+    window = app_helpers.make_window(
+        controller, root=shared_root,
+        browse_export_path=seams.export, browse_import_path=seams.import_)
+    try:
+        open_settings_tab(window)
+        window.drain()
+        yield window, controller, seams, folder
+    finally:
+        app_helpers.discard_window(window, shared_root)
+        app_helpers.close_controller(controller)
+
+
+def test_ui_export_runs_off_the_tk_thread_and_shows_the_outcome(
+        ui, tmp_path, monkeypatch):
+    window, controller, seams, _folder = ui
+    seams.export_path = str(tmp_path / "backup.json")
+    release = threading.Event()
+    threads = []
+    original = controller.export_settings
+
+    def blocking(path):
+        threads.append(threading.current_thread().name)
+        release.wait(10)
+        return original(path)
+
+    monkeypatch.setattr(controller, "export_settings", blocking)
+
+    app_helpers.returns_while_blocked(release, window.export_settings_clicked,
+                                      "About's Export")
+    assert window.settings_transfer_running is True
+    assert str(window.export_settings_button.cget("state")) == "disabled"
+    assert str(window.import_settings_button.cget("state")) == "disabled"
+
+    release.set()
+    wait_for_transfer(window)
+
+    assert threads and threads[0] != threading.main_thread().name
+    assert (tmp_path / "backup.json").is_file()
+    assert str(window.export_settings_button.cget("state")) == "normal"
+    assert str(window.import_settings_button.cget("state")) == "normal"
+    notice = window.settings_notice_label.cget("text")
+    assert "backup.json" in notice
+    assert seams.calls[-1][0] == "export"
+    assert seams.calls[-1][1]["defaultextension"] == ".json"
+
+
+def test_ui_a_cancelled_export_is_a_clean_no_op(ui, tmp_path, monkeypatch):
+    window, controller, seams, _folder = ui
+    target = tmp_path / "never.json"
+    seams.export_path = ""
+    calls = []
+    before_notice = window.settings_notice_label.cget("text")
+    original = controller.export_settings
+
+    def recording(path):
+        calls.append(path)
+        return original(path)
+
+    monkeypatch.setattr(controller, "export_settings", recording)
+    window.export_settings_clicked()
+
+    assert calls == []
+    assert not target.exists()
+    assert window.settings_notice_label.cget("text") == before_notice
+    assert window.settings_transfer_running is False
+
+
+def test_ui_an_invalid_import_explains_itself_and_changes_nothing(ui, tmp_path):
+    window, controller, seams, folder = ui
+    active = folder / "settings.json"
+    before = active.read_bytes()
+    bad = tmp_path / "bad.json"
+    bad.write_text("{not json", encoding="utf-8")
+    seams.import_path = str(bad)
+
+    window.import_settings_clicked()
+    wait_for_transfer(window)
+
+    notice = window.settings_notice_label.cget("text")
+    assert notice
+    assert active.read_bytes() == before
+    assert window.settings_transfer_running is False
+    assert str(window.import_settings_button.cget("state")) == "normal"
+
+
+def test_ui_a_valid_import_is_applied_and_announced(ui, tmp_path):
+    window, controller, seams, folder = ui
+    imported_path = write_full(
+        tmp_path / "imported.json", theme="dark", sound_on_trigger=False,
+        commands=[FULL_COMMANDS[1]])
+    seams.import_path = str(imported_path)
+
+    window.import_settings_clicked()
+    wait_for_transfer(window)
+
+    assert window.settings_notice_label.cget("text") == "settings imported"
+    assert window.sound_switch.get() == 0
+    assert len(controller.editor_state()["commands"]) == 1
+    saved = json.loads((folder / "settings.json").read_text(encoding="utf-8"))
+    assert len(saved["commands"]) == 1
+    assert saved["sound_on_trigger"] is False
diff --git a/window.py b/window.py
index 442036d..2a833cb 100644
--- a/window.py
+++ b/window.py
@@ -133,6 +133,7 @@ TOGGLE_THREAD = "vcv-toggle"
 AUTOSTART_THREAD = "vcv-autostart"   # the Run-key write, never on Tk (L31)
 APPLY_THREAD = "vcv-apply"
 DEVICES_THREAD = "vcv-devices"
+SETTINGS_THREAD = "vcv-settings"   # export/import file I/O, never on Tk
 MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
 
 ACTIVITY_TAB = "Activity"
@@ -361,6 +362,12 @@ ABOUT_MODEL_TITLE = "Speech model"
 ABOUT_SETTINGS_TITLE = "Settings file"
 ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
 OPEN_SETTINGS = "Open"
+EXPORT_SETTINGS = "Export\u2026"
+IMPORT_SETTINGS = "Import\u2026"
+SETTINGS_EXPORTED = "settings exported to "
+SETTINGS_IMPORTED = "settings imported"
+SETTINGS_EXPORT_FAILED = "could not export the settings: "
+SETTINGS_IMPORT_FAILED = "could not import the settings: "
 # The .kv grid's value column, in DESIGN pixels (CTkFont sizes are unscaled
 # pixels, ctk_font.py:38-43; the widget scales both the column and the text).
 ABOUT_PATH_WIDTH = 240
@@ -409,6 +416,8 @@ REQUEST_OPEN = "open"
 REQUEST_EXIT = "exit"
 REQUEST_APPLIED = "applied"      # (REQUEST_APPLIED, ok, message) from APPLY_THREAD
 REQUEST_DEVICES = "devices"      # (REQUEST_DEVICES, names, message) from DEVICES_THREAD
+REQUEST_EXPORTED = "exported"    # (REQUEST_EXPORTED, ok, message) from SETTINGS_THREAD
+REQUEST_IMPORTED = "imported"    # (REQUEST_IMPORTED, ok, message) from SETTINGS_THREAD
 _KEEP_MIC = object()             # "use the loaded mic_device" for _start_apply
 
 # The Microphone section's labels; only "Windows default" and a real device name
@@ -445,7 +454,8 @@ class StatusWindow:
 
     def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
                  open_settings=None, list_running_apps=None,
-                 browse_executable=None, read_modifiers=None):
+                 browse_executable=None, read_modifiers=None,
+                 browse_export_path=None, browse_import_path=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
@@ -466,6 +476,11 @@ class StatusWindow:
         # `tkinter.filedialog.askopenfilename` in the click handler (L67), so a
         # test injects its own and no test can open an OS dialog.
         self._browse_executable = browse_executable
+        # v3-22: the About card's Export/Import file dialogs. Stored raw and
+        # resolved in the click handlers (L67), so a test injects its own and no
+        # test can open a real OS dialog.
+        self._browse_export_path = browse_export_path
+        self._browse_import_path = browse_import_path
         # v3-17: the Win32 modifier state the recorders read. Resolved in the
         # body (L67) so a test injects a deterministic set and no test touches
         # the real OS key state.
@@ -605,6 +620,13 @@ class StatusWindow:
         self.about_developer_image = None   # the CTkImage (an Image per theme)
         self._about_logo_sources = None      # (light, dark) PIL images, until shown
         self.open_settings_button = None
+        # v3-22: the About card's Export/Import buttons and their one notice.
+        self.export_settings_button = None
+        self.import_settings_button = None
+        self.settings_notice_label = None
+        self.settings_transfer_running = False
+        self.settings_notice = ""
+        self._settings_transfer_path = None
         self.settings_file = None       # the full path the About card names
         self._visible = False
         self._listening = False
@@ -734,6 +756,9 @@ class StatusWindow:
                         self._finish_apply(kind[1], kind[2])
                     elif kind[0] == REQUEST_DEVICES:
                         self._finish_refresh(kind[1], kind[2])
+                    elif kind[0] in (REQUEST_EXPORTED, REQUEST_IMPORTED):
+                        self._finish_settings_transfer(kind[0], kind[1],
+                                                       kind[2])
                 elif kind == REQUEST_OPEN:
                     self.show()
                 elif kind == REQUEST_EXIT:
@@ -1361,6 +1386,28 @@ class StatusWindow:
                                        pady=(2, 14))
         # v3-05 fold I37: "Developed by" + the LRGEX logo (one image per theme).
         self._build_about_developer(about, 4)
+        # v3-22: back up / restore the whole settings file (a worker thread each).
+        self.export_settings_button = ctk.CTkButton(
+            about, text=EXPORT_SETTINGS, width=84, height=24,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.ACCENT, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.export_settings_clicked)
+        self.export_settings_button.grid(row=5, column=0, columnspan=2,
+                                         sticky="w", padx=(14, 6), pady=(0, 4))
+        self.import_settings_button = ctk.CTkButton(
+            about, text=IMPORT_SETTINGS, width=84, height=24,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.ACCENT, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.import_settings_clicked)
+        self.import_settings_button.grid(row=6, column=0, columnspan=2,
+                                         sticky="w", padx=(14, 6), pady=(0, 4))
+        self.settings_notice_label = ctk.CTkLabel(
+            about, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.settings_notice_label.grid(row=7, column=0, columnspan=2,
+                                        sticky="ew", padx=14, pady=(0, 12))
 
     def _build_about_developer(self, parent, row):
         """The About card's last row: the text and the shipped LRGEX logo.
@@ -4702,6 +4749,105 @@ class StatusWindow:
         folder = os.path.dirname(path) or path
         self._open_settings(folder)
 
+    # ---- export / import the whole settings file (v3-22) -------------------
+    def export_settings_clicked(self):
+        """About's Export: pick a file, then write it on a worker thread.
+
+        The seam is resolved HERE (not in __init__), so a monkeypatch of
+        `tkinter.filedialog.asksaveasfilename` is intercepted too (L67). A
+        cancelled dialog ("" / None) is a clean no-op.
+        """
+        self._assert_main_thread()
+        choose = (self._browse_export_path
+                  or tkinter.filedialog.asksaveasfilename)
+        path = choose(defaultextension=".json",
+                      filetypes=[("JSON files", "*.json")])
+        if not path:
+            return
+        self._start_settings_transfer(REQUEST_EXPORTED, self._export_worker,
+                                      os.fspath(path))
+
+    def import_settings_clicked(self):
+        """About's Import: pick a file, then validate/apply it off the Tk thread."""
+        self._assert_main_thread()
+        choose = (self._browse_import_path
+                  or tkinter.filedialog.askopenfilename)
+        path = choose(filetypes=[("JSON files", "*.json")])
+        if not path:
+            return
+        self._start_settings_transfer(REQUEST_IMPORTED, self._import_worker,
+                                      os.fspath(path))
+
+    def _start_settings_transfer(self, kind, worker, path):
+        """Disable both buttons and run `worker(path)` on SETTINGS_THREAD."""
+        self._assert_main_thread()
+        self.settings_transfer_running = True
+        self._settings_transfer_path = path
+        self.settings_notice = ""
+        self._render_settings_notice(MUTED)
+        for button in (self.export_settings_button,
+                       self.import_settings_button):
+            if button is not None:
+                button.configure(state="disabled")
+        threading.Thread(target=worker, args=(path,), name=SETTINGS_THREAD,
+                         daemon=True).start()
+
+    def _export_worker(self, path):
+        """On SETTINGS_THREAD: no Tk; the result goes through the queue."""
+        try:
+            ok, message = self.controller.export_settings(path)
+        except Exception as exc:               # noqa: BLE001 - shown in the tab
+            ok, message = False, str(exc)
+        self.requests.put((REQUEST_EXPORTED, ok, message))
+
+    def _import_worker(self, path):
+        """On SETTINGS_THREAD: no Tk; apply_settings may join a listener run."""
+        try:
+            ok, message = self.controller.import_settings(path)
+        except Exception as exc:               # noqa: BLE001 - shown in the tab
+            ok, message = False, str(exc)
+        self.requests.put((REQUEST_IMPORTED, ok, message))
+
+    def _finish_settings_transfer(self, kind, ok, message):
+        """On the main thread: re-enable the buttons and show the outcome."""
+        self._assert_main_thread()
+        self.settings_transfer_running = False
+        for button in (self.export_settings_button,
+                       self.import_settings_button):
+            if button is not None:
+                button.configure(state="normal")
+        if kind == REQUEST_EXPORTED:
+            if ok:
+                self.settings_notice = (SETTINGS_EXPORTED
+                                        + (self._settings_transfer_path or ""))
+            else:
+                self.settings_notice = (SETTINGS_EXPORT_FAILED
+                                        + (message or "unknown error"))
+        elif ok:
+            # Adopt the imported theme BEFORE the next repaint, so _render_theme
+            # does not report a theme change the file does not hold.
+            theme = self.controller.theme
+            if theme is not None:
+                self.apply_theme(theme)
+            self._editor_key = None
+            self.settings_notice = SETTINGS_IMPORTED
+        else:
+            self.settings_notice = (SETTINGS_IMPORT_FAILED
+                                    + (message or "unknown error"))
+        self._render_settings_notice(MUTED if ok else WARNING)
+        if kind == REQUEST_IMPORTED and ok:
+            self._paint_editor()
+            self._paint_settings()
+        self._dirty = True
+
+    def _render_settings_notice(self, color):
+        """The one Export/Import notice line (success muted, failure warned)."""
+        self._assert_main_thread()
+        if self.settings_notice_label is None:
+            return
+        self.settings_notice_label.configure(text=self.settings_notice,
+                                             text_color=color)
+
     def apply_theme(self, theme):
         """Apply an appearance mode now; the widgets read tuple colours.
```

## Gate 1 decision (Architect)

APPROVE — plan is solid; export validation rule defined below and `tests/conftest.py` added to scope for the `asksaveasfilename` guard.

AMENDED SCOPE: settings.py, controller.py, window.py, tests/conftest.py (extend `no_real_filedialog` to also guard `tkinter.filedialog.asksaveasfilename`), tests/test_import_export_settings.py (new). Do NOT touch listener.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.

Builder notes:
- **Answer to `export_settings` validation question**: Raise `ValueError` (without writing `path`) if:
  1. `config` is not a `Settings` instance, OR
  2. `config.commands` is not a non-empty sequence of `Command` instances, or any command fails `validate_command` (including duplicate phrases/aliases across commands), OR
  3. any scalar field fails `load()`'s field rules (`_theme_problem`, `_sound_problem`, `_mic_problem`, non-empty `str` `model_path`, or `validate_pause_hotkey`).
  Then write atomically via `save(config, path)`. Keep `save()` and `load()` semantics unchanged.
- **`controller.export_settings` / `import_settings`**:
  - `export_settings(path)`: call `ensure_settings_ready()` when `self.settings is None`; if `self.settings_errors` is non-empty, return `(False, ...)` without writing; catch `(OSError, ValueError)` from `settings.export_settings` and return `(False, str(exc))`; on success return `(True, "")`.
  - `import_settings(path)`: call `settings.import_settings(path)` first; on failure return `(False, "; ".join(errors))` without touching `self.settings`, `self.settings_path`, or the listener. On success, delegate to `self.apply_settings(imported)` and return `(ok, message or "")`.
- **`window.py`**:
  - On successful Import completion in `drain`, adopt `self.controller.theme` via `self.apply_theme(...)` before `_render()` (avoiding the false `THEME_NOT_SAVED` notice), clear `self._editor_key = None`, and ensure Settings controls (mic, sound, pause hotkey, theme) and Commands cards refresh from the imported settings.
  - Ensure both Export… and Import… buttons disable while an export/import worker is in flight and always re-enable when the worker posts its completion tuple to `requests`.
- **`tests/conftest.py`**: Add `monkeypatch.setattr(tkinter.filedialog, "asksaveasfilename", forbidden)` inside `no_real_filedialog` so no test can ever open a real OS Save dialog.
- **Test hygiene (L68)**: Use ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()` and `discard_window()` in `tests/test_import_export_settings.py`, and cite stdlib docs for `tkinter.filedialog.asksaveasfilename`.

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