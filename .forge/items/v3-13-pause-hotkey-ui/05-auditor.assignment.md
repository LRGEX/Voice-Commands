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

ITEM: v3-13 Pause/resume hotkey UI (Settings → General row + preserve pause_hotkey on all window applies)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I46 (locked): Settings → General card has a row to record, type, or clear the global pause/resume hotkey (blank = off), reusing the window's hotkey input pattern.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-12-pause-hotkey-core` added `global_hotkey.py`, `Settings.pause_hotkey`, `settings.validate_pause_hotkey()`, and `controller.py` registration/snapshot/editor_state support, but `window.py` has two gaps:
1. `window.py:2320 _start_apply()` rebuilds `settings.Settings(...)` field-by-field WITHOUT `pause_hotkey`, so any window apply (saving a command, changing mic, toggling theme or sound) silently resets `pause_hotkey` to `""` and unregisters it.
2. The Settings → General card has no UI control for the user to view, set, or clear `pause_hotkey`.

WANTED:
1. Preserve `pause_hotkey` on EVERY window apply (`window.py` `_start_apply`):
   - Pass `pause_hotkey=state["pause_hotkey"]` into `settings.Settings(...)` inside `_start_apply()` (L65) so saving commands, mic, theme, or sound never wipes `pause_hotkey`.
2. Settings → General card (`window.py`):
   - Add a **Pause / resume hotkey** row inside the General card (after Sound on trigger or Appearance, with a divider `_setting_rule`):
     - Title `"Pause hotkey"`, subtitle `"Toggle listening from anywhere (empty = off)"`.
     - Compact input control on the row: a `CTkEntry` (`self.pause_hotkey_entry`, bound to `self.pause_hotkey_var`) or clickable recorder + `"Save"` (`self.pause_hotkey_save_button`) + `"Clear"` (`self.pause_hotkey_clear_button`) buttons, plus a message label (`self.pause_hotkey_message_label`) below the row.
     - Keep it simple and rock-solid: support typing (e.g. `ctrl+alt+p`, `f9`) AND optional one-click key capture (window-only Tk key event, no global hook) OR a clean `CTkEntry` + Save + Clear with live validation via `settings.validate_pause_hotkey()`.
     - Validate via `settings.validate_pause_hotkey()` before saving: invalid input shows the error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and does NOT save; valid input (or `""` via Clear) saves via `_start_apply` (`closes_form=False`, passing `dict(state, pause_hotkey=wanted)`), which updates the global hotkey WITHOUT restarting the Vosk listener.
     - Populate `pause_hotkey_var` from `editor_state()["pause_hotkey"]` (the saved value); if registration failed (error present in `snapshot()["errors"]` while `snapshot()["pause_hotkey"] == ""` and saved value is non-empty), surface the registration error on `self.pause_hotkey_message_label` (or existing error banner) so the user knows why it is not active.
   - Use existing `ui_theme` tokens; keep theme switching fast and clean.

SCOPE: `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_pause_hotkey` + injected `hotkey_factory` / `conftest.py` `no_real_hotkey` guard; no visible window, no real OS hotkeys, no mic, no real keys):
- **REGRESSION**: when `settings.json` has `pause_hotkey="ctrl+alt+p"`, toggling `sound_on_trigger` (or theme/command) in the window and applying preserves `pause_hotkey="ctrl+alt+p"` in `settings.json` (fails pre-fix: `_start_apply` resets it to `""`).
- Settings tab displays saved `pause_hotkey` in `pause_hotkey_var`.
- Saving a valid `pause_hotkey` (e.g. `"ctrl+alt+p"` or `"f9"`) persists to `settings.json`, registers via the controller's hotkey factory, and does NOT restart the listener.
- Clicking Clear sets `pause_hotkey` to `""`, persists it, and unregisters the hotkey.
- Invalid input (e.g. bare `"p"` or `"ctrl+bogus"`) shows an error on `pause_hotkey_message_label` and does NOT overwrite `settings.json`.
- Existing `tests/test_settings_tab.py` stays green.

OUT OF SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER call real `RegisterHotKey` in tests (use injected factory / autouse guard); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (c4253b63851a3e7eda2d34b1db294cbe88c2e691..76d653eef40ba59579a951004f6ad69178c460c5)

```
diff --git a/tests/test_pause_hotkey_ui.py b/tests/test_pause_hotkey_ui.py
new file mode 100644
index 0000000..aa32975
--- /dev/null
+++ b/tests/test_pause_hotkey_ui.py
@@ -0,0 +1,259 @@
+"""The pause/resume hotkey row in Settings -> General (v3-13).
+
+Real CustomTkinter on the pytest main thread with a withdrawn root, real files
+under tmp_path, the real controller and the REAL settings.validate_pause_hotkey.
+The controller's `hotkey_factory` is injected (and tests/conftest.py's
+`no_real_hotkey` guard is the safety net), so no test ever calls the real
+RegisterHotKey; no mic, no key, no visible window.
+"""
+
+import json
+import threading
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import settings
+import ui_theme
+
+try:
+    import global_hotkey
+except Exception:                      # noqa: BLE001 - a tree without the module
+    global_hotkey = None
+
+
+def require_hotkey_module():
+    """The v3-12 module, or a plain assertion (never an import failure)."""
+    assert global_hotkey is not None, "global_hotkey.py is not built yet"
+    return global_hotkey
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger, start_ok=True):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+        self.start_ok = start_ok
+        self.start_calls = 0
+        self.stop_calls = 0
+        self.registered = False
+
+    def start(self):
+        self.start_calls += 1
+        self.registered = self.start_ok
+        if self.start_ok:
+            return True, None
+        return False, (f"could not register pause hotkey {self.hotkey!r} "
+                       "(it may be in use by another program)")
+
+    def stop(self):
+        self.stop_calls += 1
+        self.registered = False
+
+
+def build_controller(path, model, start_ok=True):
+    """(controller, made_hotkeys, listener_starts): real AppController, both seams."""
+    controller_module = app_helpers.tray_module("controller")
+    made = []
+    starts = []
+
+    def listener_factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event,
+            send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands, mic_device=config.mic_device)
+
+    def hotkey_factory(hotkey, on_trigger):
+        # The real contract: only a string the real parser accepts may pass.
+        require_hotkey_module().parse_pause_hotkey(hotkey)
+        item = FakeHotkey(hotkey, on_trigger, start_ok=start_ok)
+        made.append(item)
+        return item
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=listener_factory,
+        hotkey_factory=hotkey_factory)
+    controller.use_model(model)
+    return controller, made, starts
+
+
+def write_settings(path, **extra):
+    return app_helpers.write_settings(path, **extra)
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def open_settings_tab(window):
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    return window
+
+
+def require_row(window):
+    """The row's widgets, or a plain assertion (L18)."""
+    for name in ("pause_hotkey_entry", "pause_hotkey_var",
+                 "pause_hotkey_save_button", "pause_hotkey_clear_button",
+                 "pause_hotkey_message_label"):
+        if not hasattr(window, name) or getattr(window, name) is None:
+            pytest.fail("the pause hotkey row is not built yet", pytrace=False)
+    return window
+
+
+@pytest.fixture(scope="session")
+def settings_root():
+    """ONE withdrawn CTk root for this module."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(settings_root):
+    with app_helpers.windows_on(settings_root) as build:
+        yield build
+
+
+# ---- REGRESSION: every window apply keeps the saved hotkey ----------------
+
+def test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG(
+        tmp_path, model, windows):
+    """Toggling Sound on trigger must not erase pause_hotkey (then "")."""
+    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model)
+    window = windows(controller)
+    try:
+        window.drain()
+        open_settings_tab(window)
+        window.drain()
+        assert [item.hotkey for item in made] == ["ctrl+alt+p"]
+        assert made[0].registered is True
+
+        window.sound_switch.toggle()             # what a real click runs
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["pause_hotkey"] == "ctrl+alt+p"
+        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"
+        assert made[0].registered is True
+    finally:
+        controller.exit()
+
+
+# ---- the row ------------------------------------------------------------
+
+def test_the_row_shows_the_saved_hotkey_and_its_wording(tmp_path, model, windows):
+    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings_tab(window)
+        window.drain()
+        require_row(window)
+
+        assert window.pause_hotkey_var.get() == "ctrl+alt+p"
+        assert window.pause_hotkey_entry.get() == "ctrl+alt+p"
+        assert window.setting_rows["pause_hotkey"][0].cget("text") == "Pause hotkey"
+        assert window.pause_hotkey_save_button.cget("text") == "Save"
+        assert window.pause_hotkey_clear_button.cget("text") == "Clear"
+        assert window.pause_hotkey_message_label.cget("text") == ""
+    finally:
+        controller.exit()
+
+
+def test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener(
+        tmp_path, model, windows):
+    path = write_settings(tmp_path / "settings.json")
+    controller, made, starts = build_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(starts) == 1
+        open_settings_tab(window)
+        window.drain()
+        require_row(window)
+        assert window.pause_hotkey_var.get() == ""
+
+        window.pause_hotkey_var.set("f9")
+        window._on_pause_hotkey_save()           # what a real press runs
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["pause_hotkey"] == "f9"
+        assert controller.editor_state()["pause_hotkey"] == "f9"
+        assert controller.snapshot()["pause_hotkey"] == "f9"
+        assert [item.hotkey for item in made] == ["f9"]
+        assert made[0].registered is True
+        assert len(starts) == 1, "a pause-hotkey-only save restarted the listener"
+    finally:
+        controller.exit()
+
+
+def test_clear_persists_and_unregisters(tmp_path, model, windows):
+    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings_tab(window)
+        window.drain()
+        require_row(window)
+        assert made[0].registered is True
+
+        window._on_pause_hotkey_clear()          # what a real press runs
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["pause_hotkey"] == ""
+        assert controller.editor_state()["pause_hotkey"] == ""
+        assert controller.snapshot()["pause_hotkey"] == ""
+        assert made[0].registered is False
+        assert made[0].stop_calls >= 1
+        assert window.pause_hotkey_var.get() == ""
+    finally:
+        controller.exit()
+
+
+def test_invalid_input_shows_the_parser_error_and_saves_nothing(
+        tmp_path, model, windows):
+    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
+    before = path.read_bytes()
+    controller, made, starts = build_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings_tab(window)
+        window.drain()
+        require_row(window)
+
+        for bad in ("p", "ctrl+bogus"):
+            window.pause_hotkey_var.set(bad)
+            window._on_pause_hotkey_save()
+
+            expected = settings.validate_pause_hotkey(bad)
+            assert expected is not None
+            assert window.pause_hotkey_message_label.cget("text") == expected
+            assert window.pause_hotkey_message_label.cget("text_color") == ui_theme.BAD
+            assert window.apply_running is False
+            assert path.read_bytes() == before
+            assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+    finally:
+        controller.exit()
+
+
+def test_a_refused_registration_is_surfaced_on_the_row(tmp_path, model, windows):
+    path = write_settings(tmp_path / "settings.json", pause_hotkey="ctrl+alt+p")
+    controller, made, starts = build_controller(path, model, start_ok=False)
+    window = windows(controller)
+    try:
+        open_settings_tab(window)
+        window.drain()
+        require_row(window)
+
+        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
+        assert controller.snapshot()["pause_hotkey"] == ""
+        text = window.pause_hotkey_message_label.cget("text")
+        assert "could not register pause hotkey" in text
+        assert window.pause_hotkey_message_label.cget("text_color") == ui_theme.BAD
+    finally:
+        controller.exit()
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 5477564..4ad0400 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -24,6 +24,9 @@ ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
 SETTINGS_API = ("mic_menu", "mic_refresh_button", "settings_level_bar",
                 "settings_level_db_label", "sound_switch", "sound_notice_label",
                 "sound_test_button",
+                "pause_hotkey_entry", "pause_hotkey_var",
+                "pause_hotkey_save_button", "pause_hotkey_clear_button",
+                "pause_hotkey_message_label",
                 "about_version_label", "about_model_label", "about_path_label",
                 "open_settings_button", "settings_file", "settings_titles",
                 "setting_rows", "theme_selector", "autostart_switch")
@@ -105,10 +108,13 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                      for key, row in window.setting_rows.items()}
         assert titles == {"autostart": "Start with Windows",
                           "sound": "Sound on trigger",
-                          "appearance": "Appearance"}
+                          "appearance": "Appearance",
+                          "pause_hotkey": "Pause hotkey"}
         assert subtitles == {"autostart": "Runs in the tray after you sign in",
                              "sound": "A short click when a command fires",
-                             "appearance": ""}
+                             "appearance": "",
+                             "pause_hotkey": "Toggle listening from anywhere "
+                                             "(empty = off)"}
     finally:
         controller.exit()
 
diff --git a/window.py b/window.py
index 8e2edfa..67ff7f1 100644
--- a/window.py
+++ b/window.py
@@ -322,6 +322,20 @@ SOUND_SAVE_RUNNING = ("the sound setting was not saved: a save is already "
                       "running, so flip it again in a moment")
 SOUND_NOT_LOADED = ("the sound setting was not saved: the settings are still "
                     "loading, so flip it again in a moment")
+# The global pause/resume hotkey row (v3-13): the same apply-path guards, and a
+# refused registration is explained on the row (nothing else reads it).
+PAUSE_TITLE = "Pause hotkey"
+PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"
+PAUSE_SAVE = "Save"
+PAUSE_CLEAR = "Clear"
+PAUSE_NOT_SAVED = "the pause hotkey was not saved"
+PAUSE_BROKEN_SETTINGS = ("the pause hotkey was not saved: settings.json could "
+                         "not be loaded, so nothing may be written over it")
+PAUSE_SAVE_RUNNING = ("the pause hotkey was not saved: a save is already "
+                       "running, so try it again in a moment")
+PAUSE_NOT_LOADED = ("the pause hotkey was not saved: the settings are still "
+                    "loading, so try it again in a moment")
+PAUSE_NOT_ACTIVE = "the pause hotkey could not be registered"
 
 # ---- the Activity tab (v2-02, design #p-activity) --------------------------
 LISTENING_STOPPED = "Listening stopped."
@@ -474,6 +488,19 @@ class StatusWindow:
         self.settings_titles = []       # the three card labels (MICROPHONE...)
         self.setting_rows = {}          # "autostart"/"sound"/"appearance" rows
         self._sound_requested = None    # the value the last switch click asked for
+        # The v3-13 pause hotkey row: the typed value, its message and the
+        # saved value last shown (a save/clear goes through the ONE apply path).
+        self.pause_hotkey_var = None
+        self.pause_hotkey_entry = None
+        self.pause_hotkey_save_button = None
+        self.pause_hotkey_clear_button = None
+        self.pause_hotkey_message_label = None
+        self.pause_hotkey_message = ""
+        self.pause_hotkey_message_color = None
+        self._pause_hotkey_shown = None     # the saved value last displayed
+        self._pause_hotkey_requested = None # the value the last save asked for
+        self._pause_hotkey_input_error = False   # an invalid typed value is shown
+        self._pause_hotkey_shown_error = None    # the registration line shown
         self.settings_level_bar = None
         self.settings_level_db_label = None
         self.about_version_label = None
@@ -1133,7 +1160,42 @@ class StatusWindow:
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.theme_notice_label.grid(row=8, column=0, columnspan=2, sticky="ew",
-                                     padx=14, pady=(0, 12))
+                                     padx=14, pady=(0, 4))
+
+        # Pause / resume hotkey (v3-13): typing + Save/Clear, validated by the
+        # REAL settings rule, saved through the SAME serialised apply path.
+        self._setting_rule(general, 9)
+        pause_row = self._setting_row(general, 10, PAUSE_TITLE, PAUSE_SUBTITLE,
+                                      key="pause_hotkey")
+        self.pause_hotkey_var = tkinter.StringVar(master=self.root)
+        self.pause_hotkey_entry = ctk.CTkEntry(
+            pause_row, textvariable=self.pause_hotkey_var, width=110, height=28,
+            fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
+            corner_radius=ui_theme.RADIUS_S)
+        self.pause_hotkey_entry.grid(row=0, column=1, rowspan=2, sticky="e",
+                                     padx=(12, 0))
+        self.pause_hotkey_save_button = ctk.CTkButton(
+            pause_row, text=PAUSE_SAVE, width=52, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self._on_pause_hotkey_save)
+        self.pause_hotkey_save_button.grid(row=0, column=2, rowspan=2,
+                                           sticky="e", padx=(8, 0))
+        self.pause_hotkey_clear_button = ctk.CTkButton(
+            pause_row, text=PAUSE_CLEAR, width=44, height=28,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self._on_pause_hotkey_clear)
+        self.pause_hotkey_clear_button.grid(row=0, column=3, rowspan=2,
+                                            sticky="e", padx=(4, 0))
+        self.pause_hotkey_message_label = ctk.CTkLabel(
+            general, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.pause_hotkey_message_label.grid(row=11, column=0, columnspan=2,
+                                             sticky="ew", padx=14,
+                                             pady=(0, 12))
 
         # ---- About -------------------------------------------------------
         about = self._settings_card(scroller, 2, "ABOUT", columns=3)
@@ -1379,6 +1441,7 @@ class StatusWindow:
         self._assert_main_thread()
         state = self.controller.editor_state()
         self._render_sound(state)
+        self._render_pause_hotkey(state)
         self._render_about(state)
 
     def _render_editor(self, state):
@@ -2324,7 +2387,8 @@ class StatusWindow:
                                                      else mic_device),
                                          model_path=state["model_path"],
                                          theme=state["theme"],
-                                         sound_on_trigger=state["sound_on_trigger"])
+                                         sound_on_trigger=state["sound_on_trigger"],
+                                         pause_hotkey=state["pause_hotkey"])
         self.apply_running = True
         self._apply_closes_form = closes_form
         # Only `mic_apply_clicked` passes a choice (`_KEEP_MIC` is module private),
@@ -3473,6 +3537,117 @@ class StatusWindow:
         self.sound_message = message
         self.sound_notice_label.configure(text=message)
 
+    # ---- pause / resume hotkey (v3-13) -------------------------------------
+    def _on_pause_hotkey_save(self):
+        """The row's Save: the typed value, validated then saved via _start_apply."""
+        self._assert_main_thread()
+        self._save_pause_hotkey(self.pause_hotkey_var.get().strip())
+
+    def _on_pause_hotkey_clear(self):
+        """The row's Clear: save "" (off); the entry shows it even while focused."""
+        self._assert_main_thread()
+        self._save_pause_hotkey("")
+
+    def _save_pause_hotkey(self, wanted):
+        """Validate and save one pause hotkey through the ONE apply path.
+
+        Invalid text never reaches the file: the REAL settings rule's own
+        sentence is shown in ui_theme.BAD. The same guards as the sound switch
+        (broken file, a save already running, settings still loading) keep the
+        serialised writes and never write over a broken file.
+        """
+        self._assert_main_thread()
+        problem = settings.validate_pause_hotkey(wanted)
+        if problem is not None:
+            self._pause_hotkey_input_error = True
+            self._render_pause_hotkey_message(problem, ui_theme.BAD)
+            return
+        self.controller.ensure_settings_ready()   # the commands a save must keep
+        state = self.controller.editor_state()
+        if state["errors"]:
+            reason = PAUSE_BROKEN_SETTINGS
+        elif self.apply_running:
+            reason = PAUSE_SAVE_RUNNING
+        elif not state["commands"]:
+            reason = PAUSE_NOT_LOADED
+        else:
+            reason = None
+        if reason is not None:
+            self._pause_hotkey_input_error = False
+            self._render_pause_hotkey_message(reason, ui_theme.BAD)
+            return
+        self._pause_hotkey_input_error = False
+        self._pause_hotkey_requested = wanted
+        self.pause_hotkey_var.set(wanted)   # Clear shows it even while focused
+        self._render_pause_hotkey_message("", MUTED)
+        self._start_apply(list(state["commands"]),
+                          dict(state, pause_hotkey=wanted),
+                          closes_form=False)
+
+    def _render_pause_hotkey(self, state):
+        """The entry follows the saved value; a lost save and a refusal explain.
+
+        Runs on every drain, so it reconfigures only on a change: the label
+        caches its text AND colour, and the entry is rewritten only when the
+        saved value changed and the user is not typing in it. A typed value's
+        validation error is never replaced by the registration state before the
+        next save/clear/saved-value change.
+        """
+        self._assert_main_thread()
+        if self.pause_hotkey_message_label is None:
+            return
+        if self.apply_running:
+            return                     # the worker still owns this value
+        saved = state["pause_hotkey"]
+        if self._pause_hotkey_requested is not None:
+            requested, self._pause_hotkey_requested = \
+                self._pause_hotkey_requested, None
+            self._pause_hotkey_input_error = False
+            if requested != saved:
+                self._render_pause_hotkey_message(PAUSE_NOT_SAVED, ui_theme.BAD)
+            else:
+                self._render_pause_hotkey_message("", MUTED)
+        if saved != self._pause_hotkey_shown:
+            self._pause_hotkey_shown = saved
+            self._pause_hotkey_input_error = False
+            self._pause_hotkey_shown_error = None
+            if not self._pause_hotkey_entry_focused():
+                self.pause_hotkey_var.set(saved)
+        if self._pause_hotkey_input_error:
+            return                     # keep the parser's message on screen
+        snapshot = self.controller.snapshot()
+        if saved and snapshot["pause_hotkey"] != saved:
+            line = next((error for error in snapshot["errors"]
+                         if "pause hotkey" in error), PAUSE_NOT_ACTIVE)
+            self._pause_hotkey_shown_error = line
+            self._render_pause_hotkey_message(line, ui_theme.BAD)
+        elif self._pause_hotkey_shown_error is not None:
+            if self.pause_hotkey_message == self._pause_hotkey_shown_error:
+                self._render_pause_hotkey_message("", MUTED)
+            self._pause_hotkey_shown_error = None
+
+    def _pause_hotkey_entry_focused(self):
+        """Is the keyboard focus in the row's entry (typing must not be reset)?"""
+        self._assert_main_thread()
+        if self.pause_hotkey_entry is None:
+            return False
+        try:
+            focused = self.root.focus_get()
+        except (KeyError, tkinter.TclError):
+            return False
+        inner = getattr(self.pause_hotkey_entry, "_entry", None)
+        return focused is not None and focused in (self.pause_hotkey_entry, inner)
+
+    def _render_pause_hotkey_message(self, message, color):
+        """Configure the row's message only when its text or colour changed."""
+        self._assert_main_thread()
+        if (message == self.pause_hotkey_message
+                and color == self.pause_hotkey_message_color):
+            return
+        self.pause_hotkey_message = message
+        self.pause_hotkey_message_color = color
+        self.pause_hotkey_message_label.configure(text=message, text_color=color)
+
     # ---- about (v2-04) ----------------------------------------------------
     def _render_about(self, state):
         """Version, the model folder's name and the settings path (ellipsized).
```

## Gate 1 decision (Architect)

APPROVE — solid plan; builder may update the two pinned structures in `tests/test_settings_tab.py`.

Notes for the builder:
- **Question answered**: Yes, update `tests/test_settings_tab.py` in those two spots — extend `SETTINGS_API` (lines 24-29) with the new pause-hotkey widgets and extend the exact `titles`/`subtitles` dicts (lines 106-111) with `"pause_hotkey"`. Keep all existing assertions in `tests/test_settings_tab.py` passing.
- **Clear + focus edge**: When `_on_pause_hotkey_clear()` completes (or is clicked), make sure `pause_hotkey_var` updates to `""` even if `pause_hotkey_entry` still holds focus; and when `_render_pause_hotkey(state)` runs on each drain, cache both message text and `text_color` so unchanged labels are never reconfigured, and avoid clobbering an active validation error before a new save/clear/saved-value change.
- **Guards**: Include `self.controller.ensure_settings_ready()` before reading `editor_state()` in the save/clear handler, matching `_on_sound_switch`.
- **Test safety**: Use an injected `hotkey_factory` (and `no_real_hotkey` guard) in `tests/test_pause_hotkey_ui.py`; never call real `RegisterHotKey`, never open the mic, and never show a visible window.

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
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)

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