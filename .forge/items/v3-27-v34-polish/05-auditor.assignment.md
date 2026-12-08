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
USER-SPEC: user 2026-12-08 I60 (locked)
SYMPTOM: Four user-reported polish items during `v3.4.CP`:
1. The app only checks GitHub Releases once at startup; a long-running tray instance never checks periodically to surface the Activity update banner when a new release is published.
2. In Settings → GENERAL → Pause hotkey, `"Toggle listening from anywhere (empty = off)"` is horizontally clipped (`(empty = o`) next to the recorder box, and `"Type it instead"` drifts awkwardly to the right under Clear instead of aligning cleanly beneath the recorder box.
3. At the bottom of the Commands tab, `"Say the phrase exactly. Anything else, in any language, is ignored."` (`COMMANDS_FOOTER`) floats alone in empty space and is unneeded.
4. Toggling a single command's ON/OFF switch destroys and rebuilds all command cards on the Commands tab (visible full-page refresh/flash) because `enabled` is inside `_editor_key` and `_finish_apply` sets `self._editor_key = None`.
REPRO:
1. Inspect `controller.py` / `app.py`: there is no periodic update-check loop (`vcv-update-timer` / interval check).
2. Open Settings → GENERAL at default window width: `PAUSE_SUBTITLE` clips before `(empty = off)` and `pause_type_instead_button` spans columns 1–3 aligned right (`sticky="e"`).
3. Open the Commands tab: `COMMANDS_FOOTER` label is rendered at the bottom.
4. Toggle one command's ON/OFF switch on the Commands tab: `_rebuild_command_cards` destroys every card frame and constructs new card widgets instead of updating that card in place.
SCOPE: controller.py, app.py, window.py, tests/test_v34_polish.py (new), tests/test_settings_tab.py (if `PAUSE_SUBTITLE` text assertion updates), tests/test_commands_v33_ui.py / tests/test_window.py (only if a `COMMANDS_FOOTER` or rebuild assertion needs updating). Do NOT touch updater.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Periodic background update check (`controller.py`, `app.py`):
   - Add `UPDATE_CHECK_INTERVAL = 6 * 3600` (6 hours) and injectable `update_check_interval=UPDATE_CHECK_INTERVAL` on `AppController.__init__` (tests pass a small interval + `threading.Event` barriers — never fixed sleeps).
   - Add `controller.start_update_polling(interval=None)`: spawns at most ONE daemon thread (`vcv-update-poll`) that waits `interval` seconds on a cancel `threading.Event` (never blocking shutdown!), then calls `self.check_for_update(silent=True)` while not closed (skipping cleanly if a check/download/install is already in flight or if an update is already `"available"`).
   - `controller.exit()` sets the poll cancel event and joins `vcv-update-poll` (bounded by `JOIN_TIMEOUT`) so no thread leaks on exit.
   - `app.py`: calls `controller.start_update_polling()` after startup (never in `--self-test` or `--quit`, and keep `tests/test_app.py` / `tests/test_quit.py` safe with no real network hits).
   - When a periodic check finds a newer release, `snapshot()["update"]["status"]` becomes `"available"` and `window.py` automatically surfaces the Activity tab update banner (already wired in `v3-26`).
2. Pause hotkey row layout fix (`window.py`):
   - Shorten `PAUSE_SUBTITLE` to `"Toggle listening globally"` (unclipped at default window width, zero truncation).
   - Align `pause_type_instead_button` cleanly directly under the recorder / entry widget (`column=1`, `sticky="w"` or centered under `column=1`, NOT spanning across `Save`/`Clear` with `sticky="e"`).
3. Remove Commands tab bottom hint (`window.py`):
   - Remove the `COMMANDS_FOOTER` label (`"Say the phrase exactly. Anything else, in any language, is ignored."`) from the Commands tab so nothing floats at the bottom.
4. In-place command ON/OFF toggle (`window.py`):
   - Toggling a single command's ON/OFF switch MUST NOT destroy or recreate existing command card widgets (`entry["card"]` widget identities stay identical before and after the toggle!).
   - Exclude `enabled` from the structural rebuild key `_editor_key` (and when a command toggle completes via `_finish_apply`, do NOT force `self._editor_key = None` if only `enabled` changed!).
   - Instead, update each card's enabled presentation **in place** (`_sync_command_card_enabled` / in `_paint_editor` when the structural key matches): update phrase label color (`ui_theme.TEXT` vs `ui_theme.MUTED`), `"Off"` status label visibility (`grid()`/`grid_remove()`), and switch state (`select()`/`deselect()`, guarded by `.get()` so no redundant redraw).
   - Still rebuild cards normally when commands are added, deleted, edited (phrase/action/apps/aliases/refire changed), or imported.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v34_polish.py`:
     - Test periodic update polling with an injected `update_checker` + small `update_check_interval` + `threading.Event` barriers: verifies it polls more than once while up-to-date, transitions to `"available"` when a release appears, and `exit()` cancels & joins `vcv-update-poll` cleanly with zero leaked threads.
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`:
       - Assert `PAUSE_SUBTITLE == "Toggle listening globally"` and `pause_type_instead_button` is placed in `column=1` (directly under the recorder/entry).
       - Assert no widget on the Commands tab displays `"Say the phrase exactly"`.
       - Toggle a command's ON/OFF switch and assert `entry["card"]` widget objects are IDENTICAL (`is`) before and after the toggle (zero card rebuild!), while the phrase color, `"Off"` label, and saved `settings.json` `enabled` value all update properly.
   - Never hit the real network, open real microphones/dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v34_polish.py` includes a `V327_REG` test that toggles a command's ON/OFF switch on the Commands tab and asserts the card frame widget identity (`entry["card"]`) is UNCHANGED (`is`) after the apply completes (fails pre-fix because `_editor_key` includes `enabled` and `_finish_apply` sets `_editor_key = None`, destroying and rebuilding every card), AND verifies periodic update polling fires and cancels cleanly on `exit()`, AND verifies `COMMANDS_FOOTER` is absent from the Commands tab.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`

## Builder diff (ad439f6b41d29a86c87952d30c3c3536e49de870..c38eb6416c0a1472c75a0fbaec4eb717a6947dc4)

```
diff --git a/app.py b/app.py
index 97663bb..cadd2f9 100644
--- a/app.py
+++ b/app.py
@@ -130,6 +130,10 @@ def main(start_listening=True, lock_name=None, show=False, self_test=False,
         # vcv-update thread never touches Tk; a silent failure stays invisible.
         updater.sweep_leftovers()
         controller.check_for_update(silent=True)
+        # v3-27: a long-running tray instance keeps checking (6 h), so a release
+        # published after this start still surfaces the Activity banner. Not
+        # reached by --self-test or --quit (both return before this).
+        controller.start_update_polling()
         window.root.mainloop()
     except KeyboardInterrupt:
         print("Voice Commands: exiting")
diff --git a/controller.py b/controller.py
index b1f888c..d23267b 100644
--- a/controller.py
+++ b/controller.py
@@ -51,6 +51,8 @@ SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the liste
 ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
 RECONNECT_THREAD = "vcv-reconnect"       # the ONE microphone auto-reconnect poll
 UPDATE_THREAD = "vcv-update"             # the ONE update check/download/install
+UPDATE_POLL_THREAD = "vcv-update-poll"   # the periodic release check (v3-27)
+UPDATE_CHECK_INTERVAL = 6 * 3600         # seconds between background checks
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
@@ -124,7 +126,8 @@ class AppController:
                  reinitialize_audio=None, list_input_devices=None,
                  reconnect_interval=RECONNECT_INTERVAL,
                  update_checker=None, update_downloader=None,
-                 update_launcher=None, is_installed=None):
+                 update_launcher=None, is_installed=None,
+                 update_check_interval=UPDATE_CHECK_INTERVAL):
         self.settings_path = settings_path
         self._factory = listener_factory
         self._reinitialize_audio = reinitialize_audio
@@ -231,6 +234,10 @@ class AppController:
         self._update_lock = threading.Lock()
         self._update_thread = None
         self._update_cancel = None
+        # v3-27: the periodic check -- ONE daemon thread, its own cancel event.
+        self.update_check_interval = update_check_interval
+        self._update_poll_thread = None
+        self._update_poll_cancel = None
         self._update = {"status": "idle",
                         "current_version": version.VERSION,
                         "latest_version": None,
@@ -569,6 +576,39 @@ class AppController:
                 or self._update["status"] in
                 ("checking", "downloading", "installing"))
 
+    def start_update_polling(self, interval=None):
+        """Start the ONE periodic release check; False when one already runs.
+
+        The thread waits `interval` seconds on a cancel event (never a fixed
+        sleep, so exit() wakes it), then asks in the background. It skips
+        cleanly while a check/download/install is in flight or an update is
+        already there; a close stops it without a full interval.
+        """
+        with self._update_lock:
+            if self._closed:
+                return False
+            thread = self._update_poll_thread
+            if thread is not None and thread.is_alive():
+                return False
+            cancel = threading.Event()
+            self._update_poll_cancel = cancel
+            wait = self.update_check_interval if interval is None else interval
+            thread = threading.Thread(target=self._update_poll_worker,
+                                      args=(wait, cancel),
+                                      name=UPDATE_POLL_THREAD, daemon=True)
+            self._update_poll_thread = thread
+        thread.start()
+        return True
+
+    def _update_poll_worker(self, interval, cancel):
+        """On vcv-update-poll: wait, then one silent check when it is useful."""
+        while not cancel.wait(interval):
+            with self._update_lock:
+                if (self._closed or self._update_busy_locked()
+                        or self._update["status"] == "available"):
+                    continue
+            self.check_for_update(silent=True)
+
     def check_for_update(self, silent=False):
         """Start ONE background release check; False when one is in flight."""
         with self._update_lock:
@@ -713,11 +753,19 @@ class AppController:
                 cancel.set()
             update_thread = self._update_thread
             update_status = self._update["status"]
+            # v3-27: the poll wakes with the same lock; joined last, so the
+            # dispatcher join above never waits on it.
+            poll_cancel = self._update_poll_cancel
+            if poll_cancel is not None:
+                poll_cancel.set()
+            poll_thread = self._update_poll_thread
         if current is not self._dispatcher:
             self._dispatcher.join(timeout=JOIN_TIMEOUT)
         if (update_thread is not None and current is not update_thread
                 and update_status != "installing"):
             update_thread.join(timeout=JOIN_TIMEOUT)
+        if poll_thread is not None and current is not poll_thread:
+            poll_thread.join(timeout=JOIN_TIMEOUT)
 
     # ---- the global pause/resume hotkey (v3-12) ---------------------------
     def _apply_hotkey(self, config):
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 30cb3e2..079b075 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -114,8 +114,7 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
         assert subtitles == {"autostart": "Runs in the tray after you sign in",
                              "sound": "A short click when a command fires",
                              "appearance": "",
-                             "pause_hotkey": "Toggle listening from anywhere "
-                                             "(empty = off)"}
+                             "pause_hotkey": "Toggle listening globally"}
     finally:
         app_helpers.close_controller(controller)
 
diff --git a/tests/test_v34_polish.py b/tests/test_v34_polish.py
new file mode 100644
index 0000000..d4db42b
--- /dev/null
+++ b/tests/test_v34_polish.py
@@ -0,0 +1,182 @@
+"""v3.4.CP polish (v3-27, I60): the four user-reported items during v3.4.
+
+1. The app only checked GitHub Releases at startup; a long-running tray instance
+   now polls every `UPDATE_CHECK_INTERVAL` (6 h) on ONE daemon thread that waits
+   on a cancel event (so exit() never blocks for an interval).
+2. Settings -> GENERAL's pause hotkey subtitle clipped `(empty = off)` and the
+   "Type it instead" button drifted under Save/Clear; the subtitle is shorter
+   and the button sits in the recorder's column.
+3. The Commands tab's bottom hint floated alone in empty space: it is gone.
+4. A card's ON/OFF switch destroyed and rebuilt every command card: `enabled`
+   is now painted in place, so `entry["card"]` keeps its widget identity.
+
+The update check is injected (`update_checker`) and the controller built with a
+tiny `update_check_interval` bounded by `threading.Event` barriers: no real
+network, no fixed sleeps for synchronization. The UI uses ONE module-scoped
+StatusWindow on the session `shared_root` (L68).
+"""
+
+import json
+import threading
+
+import pytest
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
+           "action_value": "", "action_args": "", "enabled": True,
+           "aliases": [], "refire_on_silence": False,
+           "silence_delay_sec": 2.0}
+SECOND_COMMAND = dict(COMMAND, phrase="second phrase", hotkey="alt+v")
+
+
+@pytest.fixture(scope="module")
+def polish_window(shared_root, model, tmp_path_factory):
+    """ONE real StatusWindow on the shared root, with its own settings file."""
+    folder = tmp_path_factory.mktemp("v327")
+    path = folder / "settings.json"
+    path.write_text(json.dumps({"commands": [COMMAND, SECOND_COMMAND]}),
+                    encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = app_helpers.make_window(controller, root=shared_root)
+    try:
+        yield window, controller, path
+    finally:
+        app_helpers.close_controller(controller)
+        app_helpers.discard_window(window, shared_root)
+
+
+def find_labels(widget):
+    """Every CTkLabel under `widget` (all tabs' frames are built up front)."""
+    found = []
+    for child in widget.winfo_children():
+        found.extend(find_labels(child))
+        if type(child).__name__ == "CTkLabel":
+            found.append(child)
+    return found
+
+
+def row_for(window, index):
+    return next(row for row in window.editor_rows if row["index"] == index)
+
+
+# ---- 1. periodic update polling -------------------------------------------
+
+def test_V327_REG_periodic_update_poll(tmp_path):
+    """REGRESSION: V327_REG - a long-running instance checks again, then stops."""
+    controller_module = app_helpers.tray_module("controller")
+    controller_class = controller_module.AppController
+    if not hasattr(controller_class, "start_update_polling"):
+        pytest.fail("periodic update polling is not built yet", pytrace=False)
+    updater = app_helpers.tray_module("updater")
+    checks = []
+    release_available = threading.Event()
+    two_checks = threading.Event()
+
+    def info(available):
+        return updater.UpdateInfo(
+            current_version="2.3.0",
+            latest_version="v2.4.0" if available else "2.3.0",
+            update_available=available,
+            download_url=("https://example.invalid/setup.exe"
+                          if available else None),
+            sha256=None,
+            release_url="https://github.com/x/y/releases/latest")
+
+    def checker(current):
+        checks.append(current)
+        if len(checks) >= 2:
+            two_checks.set()
+        return info(release_available.is_set())
+
+    try:
+        controller = controller_class(
+            settings_path=tmp_path / "settings.json",
+            update_checker=checker, is_installed=lambda: False,
+            update_check_interval=0.02)
+    except TypeError as exc:
+        pytest.fail(f"AppController lacks the poll interval seam: {exc}",
+                    pytrace=False)
+
+    try:
+        assert controller.start_update_polling() is True
+        assert controller.start_update_polling() is False, (
+            "a second poll thread was spawned")
+        assert two_checks.wait(5.0), (
+            f"the poll checked {len(checks)} time(s), expected more than once")
+        assert release_available.is_set() is False
+        assert controller.snapshot()["update"]["status"] == "up_to_date"
+
+        release_available.set()
+        assert app_helpers.wait_until(
+            lambda: controller.snapshot()["update"]["status"] == "available",
+            timeout=5.0), "a periodic check never surfaced the new release"
+        counted = len(checks)
+        # An available update must stop the checks; observation is bounded and
+        # returns at once if the poll keeps calling the checker.
+        assert app_helpers.wait_until(lambda: len(checks) > counted,
+                                      timeout=0.2) is False, (
+            "the poll kept checking after an update was available")
+    finally:
+        controller.exit()
+
+    leaked = [thread for thread in threading.enumerate()
+              if thread.name == "vcv-update-poll"]
+    assert leaked == [], "exit() left a vcv-update-poll thread behind"
+
+
+# ---- 2 + 3. the pause row layout and the removed Commands footer -----------
+
+def test_V327_REG_pause_row_layout_and_footer(shared_root, polish_window):
+    """REGRESSION: V327_REG - subtitle fits, button aligns, footer is gone."""
+    window, controller, path = polish_window
+    window_module = app_helpers.tray_module("window")
+
+    assert window_module.PAUSE_SUBTITLE == "Toggle listening globally"
+    assert window.setting_rows["pause_hotkey"][1].cget("text") == (
+        "Toggle listening globally")
+
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    window.drain()
+    shared_root.update_idletasks()
+
+    assert int(window.pause_type_instead_button.grid_info()["column"]) == 1
+    assert (window.pause_type_instead_button.winfo_x()
+            == window.pause_recorder_field.winfo_x()), (
+        "the type-instead button is not under the recorder")
+
+    texts = [label.cget("text") for label in find_labels(window.commands_tab)]
+    assert not any("Say the phrase exactly" in text for text in texts)
+
+
+# ---- 4. the ON/OFF switch keeps every card --------------------------------
+
+def test_V327_REG_command_toggle_keeps_cards(polish_window):
+    """REGRESSION: V327_REG - a switch toggle must not rebuild any card."""
+    window, controller, path = polish_window
+    tokens = app_helpers.tray_module("ui_theme")
+    editor_helpers.open_commands(window)
+    window.drain()
+    assert len(window.editor_rows) == 2
+    before = [entry["card"] for entry in window.editor_rows]
+
+    entry = row_for(window, 0)
+    assert entry["switch"].get() == 1
+    entry["switch"].toggle()                    # the user's click
+    assert window.apply_running is True, "the switch started no apply"
+    editor_helpers.wait_for_apply(window, controller)
+
+    after = [row["card"] for row in window.editor_rows]
+    assert len(after) == len(before)
+    assert all(now is old for now, old in zip(after, before)), (
+        "the ON/OFF toggle destroyed and rebuilt the command cards")
+
+    entry = row_for(window, 0)
+    assert entry["switch"].get() == 0
+    assert entry["status"].grid_info()
+    assert entry["phrase"].cget("text_color") == tokens.MUTED
+    saved = json.loads(path.read_text(encoding="utf-8"))
+    assert saved["commands"][0]["enabled"] is False
diff --git a/window.py b/window.py
index 16af7f4..392b4de 100644
--- a/window.py
+++ b/window.py
@@ -225,8 +225,6 @@ PATH_FIELD_LABEL = "Executable"
 URL_FIELD_LABEL = "URL"
 TEST_BUTTON = "Test"
 STORED_CONFIDENCE = "Stored {stored}% raised to 50% on save"
-COMMANDS_FOOTER = ("Say the phrase exactly. Anything else, in any language, is "
-                   "ignored.")
 
 # ---- the header (v2-01) ---------------------------------------------------
 TITLE_LISTENING = "Listening"
@@ -398,7 +396,7 @@ SOUND_NOT_LOADED = ("the sound setting was not saved: the settings are still "
 # The global pause/resume hotkey row (v3-13): the same apply-path guards, and a
 # refused registration is explained on the row (nothing else reads it).
 PAUSE_TITLE = "Pause hotkey"
-PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"
+PAUSE_SUBTITLE = "Toggle listening globally"
 PAUSE_SAVE = "Save"
 PAUSE_CLEAR = "Clear"
 PAUSE_NOT_SAVED = "the pause hotkey was not saved"
@@ -574,6 +572,7 @@ class StatusWindow:
         self.refreshing = False
         self._apply_closes_form = True   # the form's own Save/Delete closes it
         self._apply_mic = False          # this apply carried a picker choice
+        self._apply_enabled_only = False  # a card switch: only `enabled` moved
         self._mic_values = {}
         self._mic_key = None
         self._mic_notice = None
@@ -1154,11 +1153,6 @@ class StatusWindow:
             text_color=MUTED)
         self.editor_notice_label.grid(row=3, column=0, sticky="ew", padx=12,
                                      pady=(4, 0))
-        ctk.CTkLabel(scroller, text=COMMANDS_FOOTER, anchor="w",
-                     justify="left", wraplength=380,
-                     font=ui_theme.font(ui_theme.FONT_LABEL),
-                     text_color=ui_theme.FAINT).grid(
-            row=4, column=0, sticky="ew", padx=12, pady=(10, 4))
 
         # The form's variables outlive the editor card: every rebuild restores
         # the fields from them, so a repaint never loses what was typed.
@@ -1397,8 +1391,8 @@ class StatusWindow:
             text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
             border_width=0, font=ui_theme.font(11),
             command=self.pause_type_instead_clicked)
-        self.pause_type_instead_button.grid(row=2, column=1, columnspan=3,
-                                            sticky="e", padx=(0, 0))
+        self.pause_type_instead_button.grid(row=2, column=1,
+                                            sticky="w", padx=(12, 0))
         self.pause_hotkey_message_label = ctk.CTkLabel(
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
@@ -1883,7 +1877,11 @@ class StatusWindow:
         if state["errors"] and self.form_open:
             self._close_form()                 # never edit over a broken file
         model = self.controller.model
-        key = (state["commands"], state["errors"], self.apply_message,
+        # v3-27: `enabled` is painted in place (_sync_command_card_enabled), so
+        # it is projected OUT of the structural key: a toggle never rebuilds.
+        key = (tuple(dataclasses.replace(command, enabled=True)
+                     for command in state["commands"]),
+               state["errors"], self.apply_message,
                self.pending_delete, self.form_open, self.editing_index,
                self.hotkey_mode, model is None, self.controller.model_error)
         if key == self._editor_key:
@@ -2141,12 +2139,38 @@ class StatusWindow:
             index = entry["index"]
             if not 0 <= index < len(commands):
                 continue
-            if commands[index].enabled:
-                switch.select()
-            else:
-                switch.deselect()
+            self._sync_command_card_enabled(entry, commands[index])
             switch.configure(state="disabled" if blocked else "normal")
 
+    def _sync_command_card_enabled(self, entry, command):
+        """Paint one card's `enabled` look in place (never a rebuild).
+
+        The switch click changed only a Command field, so its card must keep its
+        widget identity: phrase color, the "Off" label and the switch itself are
+        updated only when they differ (no redundant redraw).
+        """
+        self._assert_main_thread()
+        entry["command"] = command
+        phrase = entry.get("phrase")
+        if phrase is not None and phrase.winfo_exists():
+            color = ui_theme.TEXT if command.enabled else ui_theme.MUTED
+            if phrase.cget("text_color") != color:
+                phrase.configure(text_color=color)
+        status = entry.get("status")
+        if status is not None and status.winfo_exists():
+            if command.enabled:
+                if status.grid_info():
+                    status.grid_remove()
+            elif not status.grid_info():
+                status.grid()
+        switch = entry.get("switch")
+        if switch is not None and switch.winfo_exists():
+            if command.enabled:
+                if not switch.get():
+                    switch.select()
+            elif switch.get():
+                switch.deselect()
+
     def command_switch_clicked(self, index):
         """A card's ON/OFF switch: save `enabled` on APPLY_THREAD (non-blocking).
 
@@ -2170,7 +2194,7 @@ class StatusWindow:
             return
         updated = list(commands)
         updated[index] = dataclasses.replace(command, enabled=wanted)
-        self._start_apply(updated, state, closes_form=False)
+        self._start_apply(updated, state, closes_form=False, enabled_only=True)
 
     def _build_editor_card(self, parent, row, index):
         """The inline editor (design .editor): phrase, recorder, slider, stepper."""
@@ -3622,12 +3646,16 @@ class StatusWindow:
                 and self.app_picker_frame.winfo_exists()):
             self.app_picker_frame.grid_remove()
 
-    def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True):
+    def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True,
+                     enabled_only=False):
         """Save + restart on a worker thread: stopping a run may take 2 s.
 
         mic_device: the picker's choice; omitted, the loaded setting is kept.
         closes_form: the form's Save means "I'm done"; a microphone Apply must
         not discard an unrelated draft that is open at the same time.
+        enabled_only: a card's ON/OFF switch (v3-27): only that Command field
+        changed, so `_finish_apply` keeps the structural editor key and the
+        cards are repainted in place instead of rebuilt.
         """
         self._assert_main_thread()
         self._stop_recording()
@@ -3646,6 +3674,7 @@ class StatusWindow:
         # and the theme/sound switch also apply with closes_form=False, so this
         # is what tells a picker save's failure apart from theirs (v2-05).
         self._apply_mic = mic_device is not _KEEP_MIC
+        self._apply_enabled_only = enabled_only
         self.apply_message = ""
         self._paint_editor()
         threading.Thread(target=self._apply_worker, args=(new_settings,),
@@ -3665,6 +3694,8 @@ class StatusWindow:
         self.apply_running = False
         from_mic = self._apply_mic
         self._apply_mic = False
+        enabled_only = self._apply_enabled_only
+        self._apply_enabled_only = False
         self.apply_message = "" if ok else (message or "")
         if not ok and from_mic:
             # A refused pick reports in the Microphone card, never on the
@@ -3678,7 +3709,8 @@ class StatusWindow:
             self.mic_message = ""          # the previous mic notice is stale now
             if self._apply_closes_form:
                 self._close_form()
-        self._editor_key = None                # the commands may have changed
+        if not enabled_only:
+            self._editor_key = None            # the commands may have changed
         self._paint_editor()
         self._dirty = True
```

## Gate 1 decision (Architect)

APPROVE — solid plan, proceed to build.

Notes for the builder:
1. **Answer to Question for Architect:** Yes, guarding the new `start_update_polling` method (and the new `update_check_interval` init parameter, if checked via `inspect.signature`) with `pytest.fail(...)` so the pre-fix run fails cleanly by assertion rather than `AttributeError`/`TypeError` is acceptable.
2. **Shutdown order in `controller.exit()`:** Set `self._update_poll_cancel` under `self._update_lock` right alongside `self._update_cancel` (before joining `_dispatcher` / `_update_thread`) so `vcv-update-poll` wakes immediately and exits in parallel, then join `poll_thread` with `timeout=JOIN_TIMEOUT` (skipping if `current is poll_thread`).
3. **In-place toggle safety:** Remember to check `phrase.winfo_exists()` / `status.winfo_exists()` in `_sync_command_card_enabled` just like `switch.winfo_exists()` in `_render_command_switches`.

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