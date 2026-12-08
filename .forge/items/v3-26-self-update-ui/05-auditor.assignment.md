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
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: `controller.py` and `updater.py` now support checking GitHub Releases and installing updates in place, but the UI (`window.py`) has no **UPDATES** card in Settings, no "Check for updates" or "Update now" button, no download progress display, and no update banner on the Activity tab.
REPRO: Open `window.StatusWindow` on the Settings tab and Activity tab while `controller.snapshot()["update"]["status"] == "available"`. Neither tab shows the available version, a Check for updates button, an Update button, or download progress.
SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order if updated). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Dedicated **UPDATES** card in Settings (`window.py`):
   - Add a dedicated **UPDATES** card in Settings between **BACKUP** and **ABOUT** (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **UPDATES** → **ABOUT**).
   - Shows the current version (`v<VERSION>`) and a live status label (`update_status_label`) driven by `snapshot["update"]`:
     - `"idle"` → neutral ready text (e.g. `"Current version: v2.3.0"`)
     - `"checking"` → `"Checking for updates\u2026"`
     - `"up_to_date"` → `"You're up to date"`
     - `"available"` → `"Update available: v<latest_version>"` (plus a clear note when `can_install` is `False`, e.g. dev/source copy cannot self-update)
     - `"downloading"` → `"Downloading v<latest_version>\u2026 <N>%"` (when `progress` is a float `0.0..1.0`) or `"Downloading v<latest_version>\u2026"` (when `progress is None`)
     - `"installing"` → `"Installing update\u2026"`
     - `"error"` → `update["message"]` in `ui_theme.BAD`
   - Buttons:
     - **Check for updates** (`check_updates_button`): calls `controller.check_for_update(silent=False)`; disabled while `status in ("checking", "downloading", "installing")`.
     - **Update to v<latest>** (`install_update_button`, accent styling): shown (via `grid()`/`grid_remove()`, never rebuilding the Settings tab!) ONLY when `status == "available"` and `can_install` is `True`; disabled while `status in ("downloading", "installing")`; clicking calls `controller.install_update(on_teardown=...)`.
   - Download progress bar (`update_progress_bar`, `CTkProgressBar`): shown (via `grid()`/`grid_remove()`) during `"downloading"` / `"installing"`, reflecting `update["progress"]`.
   - All widget updates guard against redundant `configure(...)` calls (L64 / no per-drain redraw churn when `snapshot["update"]` hasn't changed).
2. Dismissible update banner on the Activity tab (`window.py`):
   - When `snapshot["update"]["status"] == "available"` and not dismissed for that `latest_version`, display a clean banner on the Activity tab (`"Update available: v<latest_version>"`) with:
     - an **Update** button (when `can_install` is `True`, invoking the same `install_update_clicked` handler), and
     - a **Dismiss** button (hides the Activity banner for that `latest_version`; a subsequent manual Check for updates or a newer `latest_version` clears the dismissal).
   - While `status in ("downloading", "installing")`, the Activity banner (if visible) shows the download/install status without offering a second click.
3. Safe teardown on `install_update`:
   - Clicking **Update** invokes `controller.install_update(on_teardown=...)` cleanly off the Tk main thread (controller already runs on `vcv-update`); `on_teardown` never calls Tk widget methods from the worker thread (posts a quit/close request to Tk or stops the tray safely, matching `app.py`'s existing exit path).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_self_update_ui.py`, create ONE module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` and injected `update_checker` / `update_downloader` / `update_launcher` / `is_installed` seams (NEVER hit the real network or spawn a real installer).
   - Cover: Settings **UPDATES** card presence & order (`MICROPHONE → GENERAL → BACKUP → UPDATES → ABOUT`), Check for updates → `up_to_date`, Check for updates → `available` showing `install_update_button` + Activity banner, Dismiss hides Activity banner, clicking **Update** renders `downloading` (progress %) → `installing` → calls `update_launcher`, and `can_install=False` (source/dev build) hides/disables Update with clear notice.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_ui.py` includes a `V326_REG` test that triggers `check_updates_clicked()` with an injected checker returning a newer version, asserts the Settings **UPDATES** card and Activity banner display `"Update available: v9.9.9"` and the **Update** button, clicks **Update**, and verifies `downloading` progress renders and `update_launcher` is invoked cleanly (and verifies Dismiss hides the Activity banner).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`

## Builder diff (47279accc0870c05365f5d45f2ce6e6cad367a32..130084a3ede113f1eb889cbf6bafb38316f98906)

```
diff --git a/tests/test_self_update_ui.py b/tests/test_self_update_ui.py
new file mode 100644
index 0000000..af08c8c
--- /dev/null
+++ b/tests/test_self_update_ui.py
@@ -0,0 +1,229 @@
+"""The UPDATES card and the Activity update banner (v3-26, I59).
+
+Real CustomTkinter on ONE module-scoped `StatusWindow` built on `shared_root`
+(L68), the real AppController with the updater's seams injected (L67): the
+checker, downloader, launcher and install check never reach GitHub or start the
+user's setup. The downloader writes only under a tmp folder.
+
+`CTkProgressBar.set()`/`get()` are installed CustomTkinter 6.0.0
+(%APPDATA%\\Python\\Python312\\site-packages\\customtkinter\\windows\\widgets\\
+ctk_progressbar.py:232-262); the bar is hidden with `grid_remove()` and shown
+again with `grid()` (L64).
+"""
+
+import threading
+import time
+
+import pytest
+
+import app_helpers
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+CARD_TITLES = ["MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]
+
+
+def updater_module():
+    return app_helpers.tray_module("updater")
+
+
+def open_settings_tab(window):
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    return window
+
+
+def wait_update(window, predicate, timeout=5.0):
+    """Wait for the controller's update state, then paint it once."""
+    found = app_helpers.wait_until(
+        lambda: predicate(window.controller.snapshot()["update"]), timeout)
+    window.drain()
+    return found
+
+
+@pytest.fixture(scope="module")
+def updates(shared_root, model, tmp_path_factory):
+    """ONE window for the module: injected updater seams, no real network."""
+    update = updater_module()
+    state = {
+        "installed": True,
+        "mode": "available",
+        "latest": "v9.9.9",
+        "halfway": threading.Event(),
+        "release": threading.Event(),
+        "launched": threading.Event(),
+        "exited": threading.Event(),
+        "calls": [],
+    }
+    folder = tmp_path_factory.mktemp("vcv-update-ui")
+
+    def checker(current):
+        latest = state["latest"]
+        return update.UpdateInfo(
+            current_version=current, latest_version=latest,
+            update_available=state["mode"] != "up_to_date",
+            download_url="https://example.invalid/setup.exe",
+            sha256=None,
+            release_url="https://github.com/x/y/releases/" + latest)
+
+    def downloader(url, expected_sha256=None, on_progress=None,
+                   cancel_event=None):
+        assert url.startswith("https://")
+        on_progress(1, 2)
+        state["halfway"].set()
+        assert state["release"].wait(5.0), "the test never released the download"
+        path = folder / "vcv-update-test-setup.exe"
+        path.write_bytes(b"setup")
+        return str(path)
+
+    def launcher(setup_path, teardown=None, exit_fn=None):
+        assert exit_fn is None or callable(exit_fn)
+        state["calls"].append(("launch", setup_path))
+        state["launched"].set()
+        if teardown is not None:
+            teardown()
+
+    path = app_helpers.write_settings(folder / "settings.json",
+                                      commands=ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    controller._update_checker = checker
+    controller._update_downloader = downloader
+    controller._update_launcher = launcher
+    controller._is_installed = lambda: state["installed"]
+    window = app_helpers.make_window(controller, root=shared_root,
+                                     on_exit=state["exited"].set)
+    open_settings_tab(window)
+    try:
+        yield window, controller, state, folder
+    finally:
+        app_helpers.discard_window(window, shared_root)
+        app_helpers.close_controller(controller)
+
+
+# ---- the Settings card ----------------------------------------------------
+
+def test_the_updates_card_sits_between_backup_and_about(updates):
+    window, _controller, state, _folder = updates
+    state["mode"] = "up_to_date"
+    state["installed"] = True
+    assert [label.cget("text") for label in window.settings_titles] == \
+        CARD_TITLES
+    for name in ("update_status_label", "update_progress_bar",
+                 "check_updates_button", "install_update_button",
+                 "update_version_label"):
+        assert getattr(window, name) is not None, name
+    assert window.update_version_label.cget("text").startswith("v")
+    window.drain()
+    assert window.update_status_label.cget("text").startswith(
+        "Current version: v")
+
+
+def test_check_for_updates_reports_up_to_date(updates):
+    window, _controller, state, _folder = updates
+    state["mode"] = "up_to_date"
+    state["installed"] = True
+    window.check_updates_clicked()
+    assert wait_update(window, lambda u: u["status"] == "up_to_date")
+    assert window.update_status_label.cget("text") == "You're up to date"
+    assert window.install_update_button.winfo_manager() != "grid"
+    assert window.banner_texts == []
+
+
+def test_a_source_copy_shows_the_note_and_no_update_button(updates):
+    window, _controller, state, _folder = updates
+    state["mode"] = "available"
+    state["installed"] = False
+    window.check_updates_clicked()
+    assert wait_update(window, lambda u: u["status"] == "available")
+    assert window.update_status_label.cget("text") == \
+        "Update available: v9.9.9"
+    assert window.update_note_label.winfo_manager() == "grid"
+    assert "source" in window.update_note_label.cget("text")
+    assert window.install_update_button.winfo_manager() != "grid"
+    assert "Update available: v9.9.9" in window.banner_texts
+    state["installed"] = True
+
+
+def test_dismiss_hides_the_banner_and_a_manual_check_clears_it(updates):
+    window, _controller, state, _folder = updates
+    state["mode"] = "available"
+    state["installed"] = True
+    window.check_updates_clicked()
+    assert wait_update(window, lambda u: u["status"] == "available")
+    assert "Update available: v9.9.9" in window.banner_texts
+
+    window.dismiss_update_clicked()
+    assert window.banner_texts == []
+
+    # A manual check clears the dismissal, so the banner comes back.
+    window.check_updates_clicked()
+    assert wait_update(window, lambda u: u["status"] == "available")
+    assert "Update available: v9.9.9" in window.banner_texts
+
+
+def test_V326_REG_the_updates_card_and_banner_drive_a_clean_install(updates):
+    """REGRESSION: V326_REG -- Settings and Activity show the available update,
+    the download progress renders, and Update tears the app down cleanly.
+
+    Both pre-fix observables already exist and fail on the old tree:
+    `window.settings_titles` has no UPDATES card and `window.banner_texts` is
+    empty while the controller reports "available".
+    """
+    window, controller, state, folder = updates
+    state["mode"] = "available"
+    state["installed"] = True
+    state["latest"] = "v9.9.9"
+    state["halfway"].clear()
+    state["release"].clear()
+    state["launched"].clear()
+    state["calls"].clear()
+    state["exited"].clear()
+
+    # The card order is the pre-fix-failing observable (no handler yet in a
+    # before-tree, so drive the controller's OWN check there).
+    assert [label.cget("text") for label in window.settings_titles] == \
+        CARD_TITLES
+    if hasattr(window, "check_updates_clicked"):
+        window.check_updates_clicked()
+    else:                                   # pragma: no cover - pre-fix tree
+        controller.check_for_update(silent=False)
+    assert wait_update(window, lambda u: u["status"] == "available")
+    assert window.update_status_label.cget("text") == \
+        "Update available: v9.9.9"
+    assert "Update available: v9.9.9" in window.banner_texts
+    assert window.install_update_button.winfo_manager() == "grid"
+    assert window.install_update_button.cget("text") == "Update to v9.9.9"
+
+    # Dismiss hides the Activity banner for this latest version.
+    window.dismiss_update_clicked()
+    assert window.banner_texts == []
+    window.check_updates_clicked()
+    assert wait_update(window, lambda u: u["status"] == "available")
+    assert "Update available: v9.9.9" in window.banner_texts
+
+    # Update starts the injected downloader; 50 % must render live.
+    window.install_update_clicked()
+    assert state["halfway"].wait(5.0), "the downloader never started"
+    window.drain()
+    assert window.update_status_label.cget("text") == \
+        "Downloading v9.9.9\u2026 50%"
+    assert window.update_progress_bar.winfo_manager() == "grid"
+    assert abs(window.update_progress_bar.get() - 0.5) < 1e-6
+
+    state["release"].set()
+    assert app_helpers.wait_until(
+        lambda: controller.snapshot()["update"]["status"] == "installing")
+    window.drain()
+    assert window.update_status_label.cget("text") == "Installing update\u2026"
+
+    # The launcher calls the injected teardown; draining runs the app's exit.
+    assert state["launched"].wait(5.0), "the fake launcher never ran"
+    for _ in range(500):
+        window.drain()          # also consumes the queued exit request
+        if state["exited"].is_set():
+            break
+        time.sleep(0.01)
+    assert state["exited"].is_set(), "the window's exit path never ran"
+    assert app_helpers.wait_until(lambda: controller._closed)
+    assert state["calls"][0][0] == "launch"
+    assert state["calls"][0][1].startswith(str(folder))
+    assert window.tk_violations == []
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index e92078e..30cb3e2 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -1,4 +1,4 @@
-"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): four cards.
+"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): five cards (v3-26 adds UPDATES).
 
 Real CustomTkinter on the pytest main thread with a withdrawn root, real files
 under tmp_path, the real controller. The mic list is this PC's real one (a
@@ -91,7 +91,8 @@ def windows(settings_root):
 
 def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                                                                windows):
-    """MICROPHONE, GENERAL, BACKUP, ABOUT (v3-24), and the General rows' wording."""
+    """MICROPHONE, GENERAL, BACKUP, UPDATES, ABOUT (v3-26), and the General
+    rows' wording."""
     path = write_settings(tmp_path / "settings.json")
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
@@ -100,7 +101,7 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
         open_settings_tab(window)
 
         assert [label.cget("text") for label in window.settings_titles] == [
-            "MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]
+            "MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]
 
         titles = {key: row[0].cget("text")
                   for key, row in window.setting_rows.items()}
diff --git a/tests/test_v33_polish.py b/tests/test_v33_polish.py
index 704c99d..3d60bcb 100644
--- a/tests/test_v33_polish.py
+++ b/tests/test_v33_polish.py
@@ -232,9 +232,9 @@ def test_V324_REG_the_backup_card_holds_export_and_import(settings_window,
     # --- the Settings BACKUP card --------------------------------------
     cards = card_titles(window)
     assert [title for _card, title in cards] == [
-        "MICROPHONE", "GENERAL", "BACKUP", "ABOUT"]
+        "MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]
     backup = cards[2][0]
-    about = cards[3][0]
+    about = cards[4][0]
 
     for name in ("export_settings_button", "import_settings_button",
                  "settings_notice_label"):
diff --git a/window.py b/window.py
index 677ce6e..16af7f4 100644
--- a/window.py
+++ b/window.py
@@ -372,6 +372,21 @@ SETTINGS_IMPORT_FAILED = "could not import the settings: "
 # The .kv grid's value column, in DESIGN pixels (CTkFont sizes are unscaled
 # pixels, ctk_font.py:38-43; the widget scales both the column and the text).
 ABOUT_PATH_WIDTH = 240
+# The UPDATES card (v3-26): the controller's own update state, painted here.
+UPDATE_CHECK = "Check for updates"
+UPDATE_CHECKING = "Checking for updates\u2026"
+UPDATE_UP_TO_DATE = "You're up to date"
+UPDATE_CURRENT = "Current version: {version}"
+UPDATE_AVAILABLE = "Update available: {version}"
+UPDATE_DOWNLOADING = "Downloading {version}\u2026"
+UPDATE_DOWNLOADING_PCT = "Downloading {version}\u2026 {percent}%"
+UPDATE_INSTALLING = "Installing update\u2026"
+UPDATE_INSTALL = "Update to {version}"
+UPDATE_ACTION = "Update"
+UPDATE_DISMISS = "Dismiss"
+UPDATE_FAILED = "Update check failed"
+UPDATE_SOURCE_NOTE = ("This copy was started from source, so it cannot "
+                      "update itself.")
 # A sound pick that cannot be saved is put back and explained, like the theme.
 SOUND_NOT_SAVED = "the sound setting was not saved"
 SOUND_BROKEN_SETTINGS = ("the sound setting was not saved: settings.json could "
@@ -571,6 +586,10 @@ class StatusWindow:
         self._dirty = True
         self._draining = False
         self._exit_requested = False
+        # The updater's teardown callback runs on `vcv-update-teardown`, never
+        # on Tk's thread: it queues the exit request and waits here for the
+        # main thread's own shutdown to finish (updater.py joins it <= 8 s).
+        self._teardown_done = threading.Event()
         # The v2 shell (v2-01): the visible tab and the appearance.
         self.current_tab = ACTIVITY_TAB
         # The saved theme arrives WITH the settings the controller loads (the
@@ -631,6 +650,14 @@ class StatusWindow:
         self.settings_notice = ""
         self._settings_transfer_path = None
         self.settings_file = None       # the full path the About card names
+        # v3-26: the UPDATES card and the Activity banner's dismissal.
+        self.update_version_label = None
+        self.update_status_label = None
+        self.update_note_label = None
+        self.update_progress_bar = None
+        self.check_updates_button = None
+        self.install_update_button = None
+        self._update_dismissed = None   # the latest_version the user dismissed
         self._visible = False
         self._listening = False
         self._state = STATE_PAUSED
@@ -769,6 +796,16 @@ class StatusWindow:
             if work or self._dirty:
                 self._dirty = False
                 self._render()
+            elif self._rendered.get("update", {}).get("status") in (
+                    "checking", "downloading", "installing"):
+                # The controller writes update state WITHOUT notifying (a
+                # download tick up to 10/s). A full render would repaint the
+                # whole window, so only the update card and the banners read
+                # the snapshot -- and only while an update is in flight.
+                snapshot = self.controller.snapshot()
+                if snapshot["update"] != self._rendered.get("update"):
+                    self._render_update(snapshot["update"])
+                    self._render_banners(snapshot)
             if self._visible and self.current_tab == ACTIVITY_TAB:
                 # The meter and the age hint change WITHOUT an event (a level arrives
                 # up to 10 times a second), so they are polled here -- and only while
@@ -1403,8 +1440,54 @@ class StatusWindow:
         self.settings_notice_label.grid(row=3, column=0, columnspan=2,
                                         sticky="ew", padx=14, pady=(0, 12))
 
+        # ---- Updates (v3-26, I59) ------------------------------------------
+        # Built ONCE: every later state change toggles widgets with grid() /
+        # grid_remove(), so typing in another card is never lost (L64).
+        updates = self._settings_card(scroller, 3, "UPDATES")
+        self.update_version_label = ctk.CTkLabel(
+            updates, text=f"v{version.VERSION}", anchor="w",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
+        self.update_version_label.grid(row=1, column=0, columnspan=2,
+                                       sticky="w", padx=14, pady=(0, 4))
+        self.update_status_label = ctk.CTkLabel(
+            updates, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.TEXT)
+        self.update_status_label.grid(row=2, column=0, columnspan=2,
+                                      sticky="ew", padx=14, pady=(0, 4))
+        self.update_note_label = ctk.CTkLabel(
+            updates, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
+        self.update_note_label.grid(row=3, column=0, columnspan=2,
+                                    sticky="ew", padx=14, pady=(0, 4))
+        self.update_note_label.grid_remove()
+        self.update_progress_bar = ctk.CTkProgressBar(
+            updates, height=6, corner_radius=3,
+            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.ACCENT)
+        self.update_progress_bar.grid(row=4, column=0, columnspan=2,
+                                      sticky="ew", padx=14, pady=(2, 8))
+        self.update_progress_bar.set(0.0)
+        self.update_progress_bar.grid_remove()
+        self.check_updates_button = ctk.CTkButton(
+            updates, text=UPDATE_CHECK, width=120, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.check_updates_clicked)
+        self.check_updates_button.grid(row=5, column=0, sticky="w", padx=14,
+                                       pady=(0, 12))
+        self.install_update_button = ctk.CTkButton(
+            updates, text=UPDATE_INSTALL.format(version=""), width=120,
+            height=28, fg_color=ui_theme.ACCENT,
+            hover_color=ui_theme.ACCENT_2, text_color="#ffffff",
+            corner_radius=ui_theme.RADIUS_S, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.install_update_clicked)
+        self.install_update_button.grid(row=5, column=1, sticky="e", padx=14,
+                                        pady=(0, 12))
+        self.install_update_button.grid_remove()
+
         # ---- About -------------------------------------------------------
-        about = self._settings_card(scroller, 3, "ABOUT", columns=3)
+        about = self._settings_card(scroller, 4, "ABOUT", columns=3)
         about.grid_columnconfigure(0, weight=0, minsize=110)  # the .kv key column
         about.grid_columnconfigure(1, weight=1)         # the .kv value column
         self.about_version_label = self._about_row(
@@ -1650,6 +1733,141 @@ class StatusWindow:
         self._render_sound(state)
         self._render_pause_hotkey(state)
         self._render_about(state)
+        self._render_update(self.controller.snapshot()["update"])
+
+    @staticmethod
+    def _version_tag(tag):
+        """`v2.4.0` for either `2.4.0` or the release tag `v2.4.0`."""
+        text = str(tag or "")
+        return text if text.startswith("v") else "v" + text
+
+    @staticmethod
+    def _update_visible(widget, visible):
+        """Show/hide an inline widget without rebuilding its card (L64)."""
+        managed = widget.winfo_manager() == "grid"
+        if visible and not managed:
+            widget.grid()
+        elif not visible and managed:
+            widget.grid_remove()
+
+    @staticmethod
+    def _update_state(widget, disabled):
+        state = "disabled" if disabled else "normal"
+        if widget.cget("state") != state:
+            widget.configure(state=state)
+
+    def _render_update(self, update):
+        """The UPDATES card follows the controller's `update` dict.
+
+        One cache key (the whole dict) makes an unchanged snapshot free; each
+        widget is configured only when its own value changed, so a 10/s
+        download tick repaints only the label text and the bar.
+        """
+        self._assert_main_thread()
+        if self.update_status_label is None:
+            return
+        if update == self._rendered.get("update"):
+            return
+        self._rendered["update"] = dict(update)
+        status = update["status"]
+        latest = self._version_tag(update["latest_version"])
+        current = self._version_tag(update["current_version"])
+        progress = update["progress"]
+        busy = status in ("checking", "downloading", "installing")
+
+        if status == "checking":
+            text, color = UPDATE_CHECKING, ui_theme.MUTED
+        elif status == "up_to_date":
+            text, color = UPDATE_UP_TO_DATE, ui_theme.TEXT
+        elif status == "available":
+            text, color = UPDATE_AVAILABLE.format(version=latest), ui_theme.TEXT
+        elif status == "downloading":
+            if progress is None:
+                text = UPDATE_DOWNLOADING.format(version=latest)
+            else:
+                percent = int(round(max(0.0, min(1.0, progress)) * 100))
+                text = UPDATE_DOWNLOADING_PCT.format(version=latest,
+                                                     percent=percent)
+            color = ui_theme.TEXT
+        elif status == "installing":
+            text, color = UPDATE_INSTALLING, ui_theme.TEXT
+        elif status == "error":
+            text = update["message"] or UPDATE_FAILED
+            color = ui_theme.BAD
+        else:
+            text = UPDATE_CURRENT.format(version=current)
+            color = ui_theme.MUTED
+        if self.update_status_label.cget("text") != text:
+            self.update_status_label.configure(text=text)
+        if self.update_status_label.cget("text_color") != color:
+            self.update_status_label.configure(text_color=color)
+
+        note = (UPDATE_SOURCE_NOTE if status == "available"
+                and not update["can_install"] else "")
+        if self.update_note_label.cget("text") != note:
+            self.update_note_label.configure(text=note)
+        self._update_visible(self.update_note_label, bool(note))
+
+        install_text = UPDATE_INSTALL.format(version=latest)
+        if self.install_update_button.cget("text") != install_text:
+            self.install_update_button.configure(text=install_text)
+        self._update_visible(
+            self.install_update_button,
+            status == "available" and bool(update["can_install"]))
+        self._update_state(self.check_updates_button, busy)
+        self._update_state(self.install_update_button,
+                           status in ("downloading", "installing"))
+
+        show_bar = status in ("downloading", "installing")
+        self._update_visible(self.update_progress_bar, show_bar)
+        if show_bar:
+            if status == "installing":
+                value = 1.0
+            elif progress is None:
+                value = 0.0
+            else:
+                value = max(0.0, min(1.0, progress))
+            if abs(self.update_progress_bar.get() - value) > 1e-6:
+                self.update_progress_bar.set(value)
+
+    def _repaint_update(self):
+        """Repaint the update card and banners NOW (a click sets no notify)."""
+        self._assert_main_thread()
+        snapshot = self.controller.snapshot()
+        self._render_update(snapshot["update"])
+        self._render_banners(snapshot)
+
+    def check_updates_clicked(self):
+        """The manual check: it also clears a dismissed Activity banner."""
+        self._assert_main_thread()
+        self._update_dismissed = None
+        self.controller.check_for_update(silent=False)
+        self._repaint_update()
+
+    def install_update_clicked(self):
+        """Start the download/install; the window tears itself down from it."""
+        self._assert_main_thread()
+        self.controller.install_update(on_teardown=self.teardown_for_update)
+        self._repaint_update()
+
+    def dismiss_update_clicked(self):
+        """Hide the Activity update banner for THIS latest version only."""
+        self._assert_main_thread()
+        latest = self.controller.snapshot()["update"]["latest_version"]
+        if latest:
+            self._update_dismissed = latest
+        self._repaint_update()
+
+    def teardown_for_update(self):
+        """`install_update`'s teardown: NEVER touches Tk off the main thread.
+
+        It runs on `vcv-update-teardown` while the setup is still suspended.
+        It only queues the window's existing exit request and waits for
+        `_shutdown` to finish, so the app is really closing before the launcher
+        resumes the installer (updater.py joins this callback <= 8 s).
+        """
+        self.request(REQUEST_EXIT)
+        self._teardown_done.wait(5.0)
 
     def _render_editor(self, state):
         """Rebuild the Commands list: the editor card, then one card per command.
@@ -4021,7 +4239,9 @@ class StatusWindow:
         """Rebuild the banner stack only when a banner appears or changes."""
         self._assert_main_thread()
         specs = self._banner_specs(snapshot)
-        key = tuple((spec["kind"], spec["text"], spec["retry"], spec["dismiss"])
+        key = tuple((spec["kind"], spec["text"], spec["retry"],
+                     spec["dismiss"], spec.get("install", False),
+                     spec.get("update", False))
                     for spec in specs)
         if key == self.banner_key:
             return
@@ -4031,10 +4251,32 @@ class StatusWindow:
         for row, spec in enumerate(specs):
             self.banners.append(self._build_banner(spec, row))
 
-    @staticmethod
-    def _banner_specs(snapshot):
+    def _banner_specs(self, snapshot):
         """What the Activity tab must warn about, from the controller's state."""
         specs = []
+        update = snapshot.get("update") or {}
+        update_status = update.get("status")
+        latest = update.get("latest_version")
+        if (update_status in ("available", "downloading", "installing")
+                and latest != self._update_dismissed):
+            version = self._version_tag(latest)
+            if update_status == "available":
+                text = UPDATE_AVAILABLE.format(version=version)
+            elif update_status == "downloading":
+                progress = update.get("progress")
+                if progress is None:
+                    text = UPDATE_DOWNLOADING.format(version=version)
+                else:
+                    percent = int(round(max(0.0, min(1.0, progress)) * 100))
+                    text = UPDATE_DOWNLOADING_PCT.format(version=version,
+                                                         percent=percent)
+            else:
+                text = UPDATE_INSTALLING
+            specs.append({"kind": "ok", "text": text, "retry": False,
+                          "dismiss": update_status == "available",
+                          "install": (update_status == "available"
+                                      and bool(update.get("can_install"))),
+                          "update": True})
         if snapshot["state"] == STATE_ERROR:
             # While the automatic retry poll runs, the banner says so instead
             # of implying the user must act; "Try again" stays (v3-23).
@@ -4066,16 +4308,29 @@ class StatusWindow:
             border_color=ui_theme.BANNER_BORDER[spec["kind"]])
         banner.grid(row=row, column=0, sticky="ew", pady=(0, 10))
         banner.grid_columnconfigure(1, weight=1)
-        ctk.CTkLabel(banner, text="!", width=16, height=16, corner_radius=8,
-                     fg_color=ui_theme.BAD if error else ui_theme.WARN,
-                     text_color="#ffffff" if error else "#1a1a1a",
+        if spec["kind"] == "ok":
+            icon, badge, icon_text = "\u2713", ui_theme.OK, "#ffffff"
+        elif error:
+            icon, badge, icon_text = "!", ui_theme.BAD, "#ffffff"
+        else:
+            icon, badge, icon_text = "!", ui_theme.WARN, "#1a1a1a"
+        ctk.CTkLabel(banner, text=icon, width=16, height=16, corner_radius=8,
+                     fg_color=badge, text_color=icon_text,
                      font=ui_theme.font(11, "bold")).grid(
             row=0, column=0, sticky="n", padx=(10, 8), pady=10)
         label = ctk.CTkLabel(banner, text=spec["text"], anchor="w",
                              justify="left", wraplength=300,
                              font=ui_theme.font(12), text_color=ui_theme.TEXT)
         label.grid(row=0, column=1, sticky="ew", pady=10)
-        retry = dismiss = None
+        retry = dismiss = install = None
+        if spec.get("install"):
+            install = ctk.CTkButton(
+                banner, text=UPDATE_ACTION, width=64, height=20,
+                corner_radius=5, fg_color=ui_theme.ACCENT,
+                hover_color=ui_theme.ACCENT_2, text_color="#ffffff",
+                border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
+                command=self.install_update_clicked)
+            install.grid(row=0, column=2, sticky="e", padx=(4, 4), pady=10)
         if spec["retry"]:
             retry = ctk.CTkButton(
                 banner, text=TRY_AGAIN, width=64, height=20, corner_radius=5,
@@ -4090,10 +4345,13 @@ class StatusWindow:
                 fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                 text_color=ui_theme.MUTED, border_width=0,
                 font=ui_theme.font(ui_theme.FONT_LABEL),
-                command=self.dismiss_mic_warning_clicked)
-            dismiss.grid(row=0, column=2, sticky="ne", padx=(4, 6), pady=6)
+                command=(self.dismiss_update_clicked
+                         if spec.get("update")
+                         else self.dismiss_mic_warning_clicked))
+            dismiss.grid(row=0, column=3 if install is not None else 2,
+                         sticky="ne", padx=(4, 6), pady=6)
         return {"kind": spec["kind"], "frame": banner, "label": label,
-                "retry": retry, "dismiss": dismiss}
+                "retry": retry, "dismiss": dismiss, "install": install}
 
     def _render_last(self, snapshot):
         """The Last-trigger card: phrase, keycaps, pressed-at, the big %."""
@@ -4918,11 +5176,17 @@ class StatusWindow:
     def _shutdown(self):
         """The exit request, on the main thread: the app's own end-to-end stop."""
         self._running = False
-        if self.on_exit is not None:
-            self.on_exit()
-        else:
-            self.controller.exit()
-            self.close()
+        try:
+            if self.on_exit is not None:
+                self.on_exit()
+            else:
+                self.controller.exit()
+                self.close()
+        finally:
+            # An update teardown may be waiting on `vcv-update-teardown`; the
+            # app's own exit path has run, so it may let the setup resume.
+            self._exit_requested = False
+            self._teardown_done.set()
 
     # ---- the thread rule ---------------------------------------------------
     def _assert_main_thread(self):
```

## Gate 1 decision (Architect)

APPROVE — sound UI plan; amending scope to allow updating the second Settings card-order pin in `tests/test_v33_polish.py` and adding four binding implementation notes below.

AMENDED SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order), tests/test_v33_polish.py (update `V324_REG`'s Settings card-order list and `about` card index at lines 234–237). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, ui_theme.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.

Notes for the builder:
1. Live download progress & immediate state transitions (`controller.py` is read-only): `controller.check_for_update()`, `controller.install_update()`, and `on_progress()` update `self._update` without calling `self._notify()`, while `window.drain()` only calls `_render()` when `work or self._dirty`.
   - `check_updates_clicked()`, `install_update_clicked()`, and `dismiss_update_clicked()` must immediately repaint the update card and Activity banners (not wait for a future notify).
   - In `drain()`, when `not (work or self._dirty)` and `self._rendered.get("update", {}).get("status") in ("checking", "downloading", "installing")`, read `snapshot = self.controller.snapshot()` and if `snapshot["update"] != self._rendered.get("update")`, call only `_render_update(snapshot["update"])` and `_render_banners(snapshot)` — never full `_render()` (preserves `test_a_level_event_repaints_nothing` and costs zero snapshots while idle).
   - Guard `update_progress_bar.set(...)` when `progress is None` (set `0.0`, never pass `None`).
2. Activity update banner (`window.py`):
   - `ui_theme.py` is out of scope; use existing `"ok"` in `ui_theme.BANNER_BG`/`BANNER_BORDER` (with a non-warning icon badge rather than yellow `"!"`).
   - Do not collide **Update** and **Dismiss** in the same grid column in `_build_banner` (e.g. Update in `column=2`, Dismiss in `column=3`), and bind the update banner's Dismiss button to `self.dismiss_update_clicked` (not `self.dismiss_mic_warning_clicked`).
   - Include the update action/dismiss flags alongside `text` in `_render_banners`'s cache `key` tuple so transitions (`available` → `downloading` → `installing`) drop the buttons and repaint progress/install text cleanly.
3. `tests/test_v33_polish.py` (`V324_REG`): update both the expected title list at lines 234–235 (`["MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]`) and line 237 (`about = cards[4][0]` or lookup by title) so `V324_REG` keeps verifying Backup vs About widget containment.
4. Module-scoped window & teardown test isolation (`tests/test_self_update_ui.py`, L68):
   - Reset `self._exit_requested = False` in `_shutdown()` alongside setting `self._teardown_done` in `finally:`.
   - Remember `controller._install_update_worker`'s `teardown()` always calls `controller.exit()` (`controller._closed = True`). Keep ONE module-scoped `StatusWindow` on `shared_root` (with a non-destructive test `on_exit` stub when testing `teardown_for_update`), and ensure no test closes the shared controller before later tests in the same file run (either test `teardown_for_update()` via worker thread + `drain()` without invoking `controller.exit()` mid-module, or place the test that invokes `teardown()` last while ensuring `-k V326_REG` also passes standalone and fails pre-fix on pre-existing observables `window.settings_titles` / `window.banner_texts`).
   - Cite the installed CustomTkinter path/docs for `CTkProgressBar` (and any other new external API call) in your report.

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