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

ITEM: v3-33-layout-gaps — no empty gaps, one control column, scrollbar only when needed, version shown once (Impeccable F11-F17, F31-F33, F38, F40)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 3, 4, 7)
SYMPTOM (Impeccable critique 2026-12-12; captures 618x872 from the source with the user's settings copy):
F11 (P2) Settings cards: empty notice CTkLabels still reserve ~28 px each (window.py ~1290, 1313, 1342, 1367, 1423,
   1458): dead gaps under the mic help, Sound, Appearance, Pause hotkey and Backup; Settings is ~4 screens tall.
F12 (P2) The same empty-label gaps in the inline editor (window.py ~2309, 2314, 2408, 2541, 2542, 2559).
F13 (P2) widgets.ScrollFrame shows its scrollbar with a full-height thumb when the content fits (Activity, Commands).
F14 (P2) The version shows 3 times (Updates "v2.4.1", "Current version: v2.4.1", About "Version 2.4.1").
F15 (P2) Settings › Pause hotkey field: an inner box breaks the field's right border (placeholder CTkLabel default width
   in a narrower `grid_propagate(False)` field, window.py ~1379-1389, 3563).
F16 (P2) "Type it instead" under the pause field floats off-axis and looks like static text.
F17 (P2) General card has no common control column (Start-with-Windows switch at the right edge, Sound switch ~75 px
   left because of its Test button, theme and pause controls their own widths).
F31 (P3) The Commands header "Commands 2" repeats the tab's count.
F32 (P3) Recent "Clear" is active on an empty list.
F33 (P3) About › Settings file: the end-ellipsis hides "settings.json"; the button says "Open".
F38 (P3) From source, Start with Windows shows "available in VoiceCommands.exe" as lower-case debug-looking text.
F40 (P3) The editor's Cancel/Save sit left-aligned at the bottom of the form.
EXPECTED (match the mockup):
1. One helper shows a notice label only when it has text (`grid()`) and removes it otherwise (`grid_remove()`); every
   Settings and editor notice uses it, so an empty notice takes 0 px (F11, F12). Messages still appear in place.
2. ScrollFrame hides its scrollbar while the content fits and shows it as soon as it does not (window resize, cards
   added/removed, theme switch); scrolling itself unchanged (F13).
3. Version appears ONCE, in About. The Updates card's idle status reads "You're on the latest version" (plus the
   last-check time if already known); update-available / progress / error states unchanged (F14).
4. Pause hotkey field draws one unbroken border at every state (empty, recording, set) (F15).
5. "Type it instead" (pause row and editor) is a link-style button: ACCENT_TEXT, aligned with its field's left edge,
   `cursor="hand2"` (F16).
6. General card: every row's main control sits in ONE right-aligned column of equal width; the Sound "Test" becomes a
   link "Play sample" inside the Sound subtitle line (F17). Mockup scene 7.
7. Commands header reads "Your commands" (no count; the tab keeps "Commands (n)") (F31).
8. Recent "Clear" hidden while the list is empty (F32).
9. About › Settings file: middle ellipsis that keeps the file name ("C:\Users\…\VoiceCommands\settings.json"), button
   "Show in folder" (F33).
10. From source: "Only in the installed app" in sentence case; in the exe no gap (helper of point 1) (F38).
11. Editor action row right-aligned, Save (primary) rightmost, Cancel left of it (F40).
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31/v3-32 behaviour and
  tokens unchanged; recognition logic frozen.
SCOPE: window.py, widgets.py, tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy.
  Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

## Builder diff (3a13a9d049c1c51565d38341504dad770176b4cb..59d883d0532a8d42eed10bbc3c18661f40aab51b)

```
diff --git a/autostart.py b/autostart.py
index 95ec0d9..1057ed7 100644
--- a/autostart.py
+++ b/autostart.py
@@ -33,7 +33,7 @@ RUN_VALUE = "VoiceCommands"
 VBS_NAME = "DiscordClipVoice.vbs"
 STARTUP_PATH = r"Microsoft\Windows\Start Menu\Programs\Startup"
 
-AVAILABLE_IN_EXE = "available in VoiceCommands.exe"
+AVAILABLE_IN_EXE = "Only in the installed app"
 OTHER_COPY = "points at another copy: {path}"
 VBS_NOT_OURS = ("{name} was left alone: it does not start Start.bat")
 AUTOSTART_MOVED = "moved autostart to VoiceCommands.exe"
diff --git a/tests/test_autostart.py b/tests/test_autostart.py
index 715b380..2b2eaa2 100644
--- a/tests/test_autostart.py
+++ b/tests/test_autostart.py
@@ -84,7 +84,7 @@ def test_from_source_the_switch_is_unavailable_and_enable_refuses(
 
     assert autostart.available() is False
     assert autostart.running_exe() is None
-    assert autostart.reason() == "available in VoiceCommands.exe"
+    assert autostart.reason() == "Only in the installed app"
 
     with pytest.raises(RuntimeError):
         autostart.enable(key_path=key)
diff --git a/tests/test_self_update_ui.py b/tests/test_self_update_ui.py
index af08c8c..1df72a1 100644
--- a/tests/test_self_update_ui.py
+++ b/tests/test_self_update_ui.py
@@ -17,6 +17,7 @@ import time
 import pytest
 
 import app_helpers
+import version
 
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
@@ -108,13 +109,16 @@ def test_the_updates_card_sits_between_backup_and_about(updates):
     assert [label.cget("text") for label in window.settings_titles] == \
         CARD_TITLES
     for name in ("update_status_label", "update_progress_bar",
-                 "check_updates_button", "install_update_button",
-                 "update_version_label"):
+                 "check_updates_button", "install_update_button"):
         assert getattr(window, name) is not None, name
-    assert window.update_version_label.cget("text").startswith("v")
+    # v3-33 (F14): the version is drawn ONCE, in About; the Updates card names
+    # the state (and, once a check finished, when).
+    assert not hasattr(window, "update_version_label"), (
+        "the Updates card still draws its own version")
     window.drain()
     assert window.update_status_label.cget("text").startswith(
-        "Current version: v")
+        app_helpers.tray_module("window").UPDATE_LATEST)
+    assert version.VERSION not in window.update_status_label.cget("text")
 
 
 def test_check_for_updates_reports_up_to_date(updates):
@@ -123,7 +127,10 @@ def test_check_for_updates_reports_up_to_date(updates):
     state["installed"] = True
     window.check_updates_clicked()
     assert wait_update(window, lambda u: u["status"] == "up_to_date")
-    assert window.update_status_label.cget("text") == "You're up to date"
+    # a finished check stamps its own time on the one line
+    assert window.update_status_label.cget("text").startswith(
+        app_helpers.tray_module("window").UPDATE_LATEST)
+    assert "checked " in window.update_status_label.cget("text")
     assert window.install_update_button.winfo_manager() != "grid"
     assert window.banner_texts == []
 
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 079b075..4082ade 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -2,9 +2,9 @@
 
 Real CustomTkinter on the pytest main thread with a withdrawn root, real files
 under tmp_path, the real controller. The mic list is this PC's real one (a
-query, never a stream) and About's "Open" goes through an INJECTED opener, so
-Explorer is never started (L27). A tree without the tab fails as a plain
-assertion (L18), never as a load error.
+query, never a stream) and About's "Show in folder" goes through an INJECTED
+opener, so Explorer is never started (L27). A tree without the tab fails as a
+plain assertion (L18), never as a load error.
 """
 
 import json
@@ -136,12 +136,12 @@ def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
             listener.resolve_model_path(listener.MODEL_PATH))
         assert window.about_model_label.cget("text") == expected + " \u00b7 offline"
 
-        # The path is the controller's own file; the label shows it or an
-        # ellipsized prefix of it (CTk 6.0.0 has no tooltip to hold the rest).
+        # The path is the controller's own file; the label shows it or a MIDDLE
+        # ellipsis that keeps the file name (v3-33/F33; CTk 6.0.0 has no tooltip).
         assert window.settings_file == str(path)
         shown = window.about_path_label.cget("text")
-        assert shown == str(path) or (shown.endswith("\u2026")
-                                      and str(path).startswith(shown[:-1]))
+        assert shown == str(path) or (shown.endswith(os.path.basename(str(path)))
+                                      and "\u2026" in shown)
         font = window.about_path_label.cget("font")
         assert font.measure(shown) <= app_helpers.tray_module(
             "window").ABOUT_PATH_WIDTH
@@ -152,8 +152,12 @@ def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
         app_helpers.close_controller(controller)
 
 
-def test_the_path_ellipsis_is_measured_in_pixels(tmp_path, model, windows):
-    """A long path is cut to the column width, not to a character count."""
+def test_the_path_ellipsis_keeps_the_name_inside_the_column(tmp_path, model,
+                                                           windows):
+    """A long path is cut in the MIDDLE to the column width (v3-33, F33).
+
+    The tail-only cut lost "settings.json" -- the one part a user looks up.
+    """
     window_module = app_helpers.tray_module("window")
     path = write_settings(tmp_path / "settings.json")
     controller = app_helpers.make_controller(path, model)
@@ -163,14 +167,17 @@ def test_the_path_ellipsis_is_measured_in_pixels(tmp_path, model, windows):
         font = window.about_path_label.cget("font")
         short = "%APPDATA%\\VoiceCommands\\settings.json"   # the design's own line
 
-        assert window._ellipsize_px(short, font, window_module.ABOUT_PATH_WIDTH) == short
+        assert window._ellipsize_middle_px(
+            short, font, window_module.ABOUT_PATH_WIDTH) == short
 
         long_text = "C:\\Users\\me\\" + ("a-very-long-folder-name\\" * 8) + "settings.json"
-        shown = window._ellipsize_px(long_text, font, window_module.ABOUT_PATH_WIDTH)
+        shown = window._ellipsize_middle_px(
+            long_text, font, window_module.ABOUT_PATH_WIDTH)
 
-        assert shown.endswith("\u2026")
+        assert shown.endswith("settings.json"), shown
+        assert "\u2026" in shown, shown
         assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
-        assert long_text.startswith(shown[:-1])
+        assert shown.startswith("C:"), shown
     finally:
         app_helpers.close_controller(controller)
 
@@ -250,7 +257,7 @@ def test_the_sound_test_button_plays_the_cue_once_off_the_tk_thread(
         open_settings_tab(window)
         window.drain()
         assert window.sound_switch.get() == 0
-        assert window.sound_test_button.cget("text") == "Test"
+        assert window.sound_test_button.cget("text") == "Play sample"
 
         window._on_sound_test()                  # what a real press runs
 
@@ -314,7 +321,7 @@ def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
         assert app_helpers.wait_until(lambda: player.calls > 0, timeout=5)
         assert player.threads == ["vcv-sound"]
         window.drain()                           # Tk is still usable meanwhile
-        assert window.sound_test_button.cget("text") == "Test"
+        assert window.sound_test_button.cget("text") == "Play sample"
 
         release.set()                            # positive control: the cue ends
         assert player.finished.wait(5.0), "the released cue never finished"
diff --git a/tests/test_v36_contrast.py b/tests/test_v36_contrast.py
index abb8f3a..b560a59 100644
--- a/tests/test_v36_contrast.py
+++ b/tests/test_v36_contrast.py
@@ -216,7 +216,6 @@ def test_v36_contrast_f6_f7_labels_use_the_text_tokens(tmp_path, model, windows)
         # Activity: the confidence figure (ok) and its two captions (faint)
         assert window.last_pct_label.cget("text_color") == ok_text
         assert window.last_conf_caption.cget("text_color") == faint
-        assert window.commands_count_label.cget("text_color") == faint
         # Settings > About: the open-folder link is ACCENT text
         assert window.open_settings_button.cget("text_color") == accent_text
 
diff --git a/tests/test_v36_layout.py b/tests/test_v36_layout.py
new file mode 100644
index 0000000..b6ab19d
--- /dev/null
+++ b/tests/test_v36_layout.py
@@ -0,0 +1,342 @@
+"""v3.6 refine layout gaps (v3-33, I66): no empty gaps, ONE control column, a
+scrollbar only when needed, and the version shown once.
+
+Impeccable F11-F17, F31-F33, F38 and F40 of the 2026-12-12 critique, against the
+approved mockup (design/ui-v3-refine.html scenes 3, 4 and 7):
+
+F11  an empty notice label reserved ~35 px of dead space on the Settings tab;
+F12  the same in the inline editor (6 empty message rows, 450 px);
+F13  a ScrollFrame showed its scrollbar (full-height thumb) while the content
+     fits;
+F14  the version was drawn three times (Updates "v2.4.1", "Current version:
+     v2.4.1", About "Version 2.4.1");
+F15  the pause hotkey field's inner frame cut a notch in its 1 px border;
+F16  "Type it instead" was a centred MUTED button off its field's left edge;
+F17  no common control column (the Sound switch sat 73 px left of the others
+     because of its Test button);
+F31  the Commands header repeated the tab's own count;
+F32  Recent "Clear" was active on an empty list;
+F33  the settings path lost its file name to a tail ellipsis ("Open" button);
+F38  "available in VoiceCommands.exe" read like debug text;
+F40  the editor's Cancel/Save sat left-aligned under the form.
+
+Level B: the REAL StatusWindow on the session root (L68) with the REAL
+AppController, an injected Vosk model and the injected listener seams of
+tests/app_helpers.py, so no microphone, key or network is touched. Every
+assertion reads a PRE-EXISTING observable (a label's text or `winfo_manager()`,
+`grid_info()`, the canvas' own `yview()`, a token colour), so the regression
+test fails as an assertion on the pre-fix tree (L18); the two NEW helpers are
+reached behind a `hasattr` check. The ScrollFrame test is level B on a bare
+`widgets.ScrollFrame` (no window): the defect is the frame's own wiring.
+"""
+
+import customtkinter as ctk
+import pytest
+
+import app_helpers
+import editor_helpers
+import ui_theme
+import version
+
+PHRASE = "discord clip that"
+COMMANDS_TAB_INDEX = 1
+SETTINGS_TAB_INDEX = 2
+UPDATE_IDLE = "You're on the latest version"
+# v3-32 (F6) tokens: the notice/help text and the link text this item rides on.
+ACCENT_TEXT = ui_theme.ACCENT_TEXT
+EMPTY_NOTICES = ("mic_notice_label", "sound_notice_label", "theme_notice_label",
+                 "pause_hotkey_message_label", "settings_notice_label")
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+                "cooldown_sec": 3}]
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+def settings_file(tmp_path):
+    return app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+
+
+def open_settings(window):
+    """Click the Settings segment the way a real click does."""
+    window.tabs.set(window.tabs.cget("values")[SETTINGS_TAB_INDEX],
+                    from_button_callback=True)
+    return window
+
+
+def open_commands(window):
+    window.show_commands_tab()
+    return window
+
+
+def find_widgets(widget, kind):
+    """Every descendant of `widget` that is an instance of `kind`."""
+    found = []
+    for child in widget.winfo_children():
+        found.extend(find_widgets(child, kind))
+        if isinstance(child, kind):
+            found.append(child)
+    return found
+
+
+def find_label_texts(widget):
+    """Every CTkLabel's text under `widget` (CTkLabel's winfo_class is Frame)."""
+    found = []
+    for child in widget.winfo_children():
+        found.extend(find_label_texts(child))
+        if type(child).__name__ == "CTkLabel":
+            found.append(child.cget("text"))
+    return found
+
+
+# ---- the regression: every layout gap of the critique is closed -----------
+
+def test_V336_REG_layout_gaps_are_closed(tmp_path, model, windows):
+    """REGRESSION: V336_REG -- no dead rows, one control column, version once.
+
+    Pre-fix, on the base commit: five empty Settings notice labels are `grid`ped
+    (35 px each), the Commands header reads "Commands" + a separate "1", the
+    version appears three times, every setting row has its own control columns
+    (the Sound switch 73 px left of the others), the pause field's inner frame
+    sits at pady 0 (the border notch), "Type it instead" is MUTED, Clear is
+    gridded on an empty history, the About path ends in an ellipsis, the
+    Commands scrollbar is gridded with a full-height thumb, and the editor's
+    empty message rows and left-aligned button row are unchanged.
+    """
+    window_module = app_helpers.tray_module("window")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings(window)
+        window.drain()
+        window.root.update_idletasks()
+
+        # F11 -- an empty notice takes no row at all
+        for name in EMPTY_NOTICES:
+            label = getattr(window, name)
+            assert label.cget("text") == "", name
+            assert label.winfo_manager() == "", f"{name} still reserves its row"
+
+        # F38 -- from source the reason reads as a sentence and stays shown
+        assert window.autostart_reason_label.cget("text") == (
+            "Only in the installed app")
+        assert window.autostart_reason_label.winfo_manager() == "grid"
+
+        # F14 -- the version appears ONCE, in About
+        texts = find_label_texts(window.settings_tab)
+        assert [text for text in texts if version.VERSION in text] == [
+            version.VERSION], [text for text in texts if version.VERSION in text]
+        assert window.update_status_label.cget("text") == UPDATE_IDLE
+
+        # F17 -- ONE right-aligned control column, the same width on every row
+        widths = {int(window.setting_rows[key][0].master.grid_columnconfigure(1)
+                      ["minsize"])
+                  for key in ("autostart", "sound", "appearance", "pause_hotkey")}
+        assert len(widths) == 1, widths
+        assert widths.pop() > 0, "the control column has no width of its own"
+        for control in (window.autostart_switch, window.sound_switch,
+                        window.theme_selector, window.pause_recorder_field):
+            info = control.grid_info()
+            assert int(info["column"]) == 1, (control, info)
+            assert "e" in str(info["sticky"]), (control, info)
+        # the Sound Test is a link inside the Sound subtitle line now
+        subtitle = window.setting_rows["sound"][1]
+        assert window.sound_test_button.cget("text") == "Play sample"
+        assert window.sound_test_button.cget("text_color") == ACCENT_TEXT
+        assert window.sound_test_button.master is subtitle.master
+        assert int(window.sound_test_button.grid_info()["row"]) == int(
+            subtitle.grid_info()["row"])
+        assert int(window.sound_test_button.grid_info()["column"]) == int(
+            subtitle.grid_info()["column"]) + 1
+
+        # F15 -- the pause field's content is inset, so the border is unbroken
+        children = window.pause_recorder_field.winfo_children()
+        assert children, "the pause field draws nothing"
+        for child in children:
+            info = child.grid_info()
+            assert info, (child, "the field's content is not gridded")
+            assert int(info["pady"]) >= 2, (child, info)
+        assert window.pause_recorder_placeholder.cget("text") == "Click to record"
+
+        # F16 -- the link is ACCENT text on the field's left edge
+        link = window.pause_type_instead_button
+        assert link.cget("text_color") == ACCENT_TEXT
+        assert link.cget("cursor") == "hand2"      # CTkButton's own default
+        assert link.winfo_x() == window.pause_recorder_field.winfo_x()
+
+        # F32 -- Clear is inactive while the list is empty
+        assert window.clear_button.winfo_manager() == ""
+
+        # F33 -- the path keeps its file name, and the button says what it does
+        shown = window.about_path_label.cget("text")
+        assert shown.endswith("settings.json"), shown
+        assert window.about_path_label.cget("font").measure(shown) <= (
+            window_module.ABOUT_PATH_WIDTH)
+        assert window.open_settings_button.cget("text") == "Show in folder"
+
+        # F13 -- a frame that fits reports (0.0, 1.0) and must lose its bar
+        open_commands(window)
+        window.drain()
+        window.root.update_idletasks()
+        scroller = find_widgets(window.commands_tab, ctk.CTkScrollableFrame)[0]
+        canvas = scroller._parent_canvas
+        canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 1.0)
+        assert scroller._scrollbar.winfo_manager() == "", (
+            "the scrollbar still shows while the whole content fits")
+        canvas.tk.call(canvas.cget("yscrollcommand"), 0.0, 0.5)
+        assert scroller._scrollbar.winfo_manager() == "grid", (
+            "the scrollbar stayed hidden while the content overflows")
+
+        # F31 -- the header names the list once; the tab keeps the count
+        texts = find_label_texts(window.commands_tab)
+        assert "Your commands" in texts
+        assert "Commands" not in texts, texts
+        assert window.tabs.cget("values")[COMMANDS_TAB_INDEX] == "Commands (1)"
+
+        # F12 + F40 -- the editor's empty rows are gone and its actions sit right
+        window.add_command_clicked()
+        assert window.form_open
+        window.root.update_idletasks()
+        assert window.hotkey_problem_label.cget("text") == ""
+        assert window.hotkey_problem_label.winfo_manager() == "", (
+            "an empty editor message still reserves its row")
+        assert window.type_instead_button.cget("text_color") == ACCENT_TEXT
+        row = window.form_save_button.master
+        assert str(row.grid_info()["sticky"]).endswith("e"), row.grid_info()
+        assert int(window.form_save_button.grid_info()["column"]) > int(
+            window.form_cancel_button.grid_info()["column"])
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- the notice helper never swallows a real message ---------------------
+
+def test_V336_a_notice_still_appears_in_place(tmp_path, model, windows):
+    """A notice with text is shown again, in place, without a rebuild (F11/F12).
+
+    The control for the whole item: hiding the empty rows must not hide the
+    real ones (a refused pause hotkey, a bad cooldown).
+    """
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings(window)
+        window.drain()
+        window.root.update_idletasks()
+
+        window.pause_hotkey_var.set("ctrl+")
+        window._on_pause_hotkey_save()
+        window.root.update_idletasks()
+        message = window.pause_hotkey_message_label
+        assert message.cget("text"), "the refused hotkey said nothing"
+        assert message.winfo_manager() == "grid"
+
+        # the editor's own field line comes back the same way
+        editor_helpers.add_command(window, PHRASE, "alt+c")
+        window.root.update_idletasks()
+        window.cooldown_var.set("70")
+        window.root.update_idletasks()
+        assert "60" in window.cooldown_problem_label.cget("text")
+        assert window.cooldown_problem_label.winfo_manager() == "grid"
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V336_the_notice_helper_hides_an_empty_line(tmp_path, model, windows):
+    """The ONE helper: text gridds the line, no text removes its row."""
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.drain()
+        notice = getattr(window, "_notice", None)
+        assert notice is not None, "the shared notice helper is not built yet"
+        label = window.mic_notice_label
+
+        notice(label, "no microphone was found")
+        window.root.update_idletasks()
+        assert label.cget("text") == "no microphone was found"
+        assert label.winfo_manager() == "grid"
+
+        notice(label, "")
+        window.root.update_idletasks()
+        assert label.cget("text") == ""
+        assert label.winfo_manager() == ""
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- the scrollbar follows the content, in both directions ----------------
+
+def test_V336_scrollbar_shows_only_while_the_content_overflows(shared_root):
+    """A ScrollFrame hides its bar while the content fits and shows it again.
+
+    Level B on the frame alone: the defect is the wrapper's own yscrollcommand
+    (CTk grids the bar unconditionally and starts at start/end = (0, 1)).
+    """
+    widgets = app_helpers.tray_module("widgets")
+    box = ctk.CTkFrame(shared_root, width=240, height=120)
+    box.grid_propagate(False)
+    box.grid(row=0, column=0, sticky="nsew")
+    frame = widgets.ScrollFrame(box, width=240, height=120,
+                               fg_color="transparent")
+    frame.grid(row=0, column=0, sticky="nsew")
+    frame.grid_columnconfigure(0, weight=1)
+    ctk.CTkLabel(frame, text="one line that fits").grid(row=0, column=0,
+                                                       sticky="ew")
+    try:
+        shared_root.update_idletasks()
+        shared_root.update()
+        assert frame._parent_canvas.yview() == (0.0, 1.0), (
+            "the fixture content no longer fits")
+        assert frame._scrollbar.winfo_manager() == ""
+
+        tall = ctk.CTkFrame(frame, fg_color="transparent", height=600)
+        tall.grid(row=1, column=0, sticky="ew")
+        shared_root.update_idletasks()
+        shared_root.update()
+        assert frame._parent_canvas.yview()[1] < 1.0, "the content did not grow"
+        assert frame._scrollbar.winfo_manager() == "grid", (
+            "the scrollbar stayed hidden while the content overflows")
+
+        tall.destroy()
+        shared_root.update_idletasks()
+        shared_root.update()
+        assert frame._parent_canvas.yview() == (0.0, 1.0)
+        assert frame._scrollbar.winfo_manager() == ""
+    finally:
+        box.destroy()
+
+
+# ---- the About path keeps the file name ----------------------------------
+
+def test_V336_the_path_ellipsis_keeps_the_file_name(tmp_path, model, windows):
+    """A middle ellipsis: the name stays readable inside the same 240 px."""
+    window_module = app_helpers.tray_module("window")
+    path = settings_file(tmp_path)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        open_settings(window)
+        window.drain()
+        font = window.about_path_label.cget("font")
+        middle = getattr(window, "_ellipsize_middle_px", None)
+        assert middle is not None, "the middle ellipsis is not built yet"
+
+        short = "%APPDATA%\\VoiceCommands\\settings.json"
+        assert middle(short, font, window_module.ABOUT_PATH_WIDTH) == short
+
+        long_text = ("C:\\Users\\n1a1b1\\AppData\\Roaming\\VoiceCommands"
+                     "\\settings.json")
+        shown = middle(long_text, font, window_module.ABOUT_PATH_WIDTH)
+        assert shown.endswith("settings.json"), shown
+        assert "\u2026" in shown, shown
+        assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
+        assert shown.startswith("C:"), shown
+    finally:
+        app_helpers.close_controller(controller)
diff --git a/tests/test_window.py b/tests/test_window.py
index e0307a0..1f2e069 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -743,4 +743,5 @@ def test_the_autostart_switch_is_disabled_from_source(controller, windows):
     assert controller.autostart_available is False
     assert window.autostart_switch.cget("state") == "disabled"
     assert window.autostart_switch.get() == 0
-    assert window.autostart_reason_label.cget("text") == "available in VoiceCommands.exe"
+    assert window.autostart_reason_label.cget("text") == (
+        "Only in the installed app")
diff --git a/widgets.py b/widgets.py
index 761b4c7..5e18860 100644
--- a/widgets.py
+++ b/widgets.py
@@ -468,12 +468,40 @@ class ScrollFrame(ctk.CTkScrollableFrame):
         # A high-resolution wheel/touchpad reports deltas below 120; CTk's own
         # `int(delta / 6)` throws those away entirely.
         self._wheel_remainder = 0
+        # v3-33 (F13): CTk grids the scrollbar unconditionally and starts it at
+        # `_start_value=0/_end_value=1` (ctk_scrollable_frame.py:128,
+        # ctk_scrollbar.py:63-64), so a list that FITS still shows a full-height
+        # thumb and always loses the 20 px gutter. The canvas' yscrollcommand
+        # already carries `first`/`last`: hide the bar while they span the whole
+        # content and show it as soon as they do not (resize, cards added or
+        # removed, theme switch). CTk's initial state is the gridded one.
+        self._scrollbar_shown = True
+        if self._orientation == "horizontal":
+            self._parent_canvas.configure(xscrollcommand=self._sync_scrollbar)
+        else:
+            self._parent_canvas.configure(yscrollcommand=self._sync_scrollbar)
 
     def _scroll_command(self, *args):
         """Move the canvas, then settle its window items in the SAME pass."""
         self._parent_canvas.yview(*args)
         self._parent_canvas.update_idletasks()
 
+    def _sync_scrollbar(self, first, last):
+        """The canvas' own scroll callback: set the thumb, show the bar if needed."""
+        self._scrollbar.set(first, last)
+        try:
+            fits = float(first) <= 0.0 and float(last) >= 1.0
+        except (TypeError, ValueError):
+            return                       # not a fraction: leave the bar alone
+        show = not fits
+        if show == self._scrollbar_shown:
+            return                       # only on a change: a scroll is free
+        self._scrollbar_shown = show
+        if show:
+            self._scrollbar.grid()
+        else:
+            self._scrollbar.grid_remove()
+
     def _mouse_wheel_all(self, event):
         if not sys.platform.startswith("win"):
             super()._mouse_wheel_all(event)
diff --git a/window.py b/window.py
index d31331c..dc53a74 100644
--- a/window.py
+++ b/window.py
@@ -139,6 +139,7 @@ MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
 
 ACTIVITY_TAB = "Activity"
 COMMANDS_TAB = "Commands"
+COMMANDS_HEADER = "Your commands"   # v3-33 (F31): no second count
 SETTINGS_TAB = "Settings"
 CHECKING_MODEL = "checking the model\u2026"
 MODEL_FAILED = "the model could not be loaded: "
@@ -186,6 +187,10 @@ RECORDER_ARMED = "Press the keys\u2026 (Esc to cancel)"
 RECORDER_HINT = "That key cannot be recorded. Try another one, or type it instead."
 PAUSE_RECORDER_IDLE = "Click to record"
 PAUSE_RECORDER_ARMED = "Press keys\u2026"
+# v3-33 (F15): the pause field's text is 20 design px (25 physical) tall, so it
+# and its 2 px inset stay INSIDE the field's 35 physical px and never cover the
+# 1 px border (a CTkLabel's default 28 is 35 physical = the whole field).
+PAUSE_FIELD_TEXT_H = 20
 # The live held-modifier preview of an armed recorder ("●  Ctrl + …").
 MODIFIER_ORDER = ("ctrl", "alt", "shift", "win")
 
@@ -358,13 +363,17 @@ MIC_HELP_PAUSED = "Turn on Listening to test the microphone."
 AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
 SOUND_TITLE = "Sound on trigger"
 SOUND_SUBTITLE = "A short click when a command fires"
-SOUND_TEST = "Test"                 # v2-07: hear the cue once
+SOUND_TEST = "Play sample"          # v2-07: hear the cue once (v3-33: a link)
 APPEARANCE_TITLE = "Appearance"
 ABOUT_VERSION_TITLE = "Version"
 ABOUT_MODEL_TITLE = "Speech model"
 ABOUT_SETTINGS_TITLE = "Settings file"
 ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
-OPEN_SETTINGS = "Open"
+OPEN_SETTINGS = "Show in folder"
+# v3-33 (F17): ONE right-aligned control column of the mockup's `.set` row
+# (design/ui-v3-refine.html:194 `grid-template-columns: 1fr 150px`), wide enough
+# for the widest control it holds -- the Appearance selector measures 167 px.
+SETTING_CONTROL_WIDTH = 170
 EXPORT_SETTINGS = "Export\u2026"
 IMPORT_SETTINGS = "Import\u2026"
 SETTINGS_BACKUP_HELP = "Save or restore your commands and settings as JSON"
@@ -378,8 +387,10 @@ ABOUT_PATH_WIDTH = 240
 # The UPDATES card (v3-26): the controller's own update state, painted here.
 UPDATE_CHECK = "Check for updates"
 UPDATE_CHECKING = "Checking for updates\u2026"
-UPDATE_UP_TO_DATE = "You're up to date"
-UPDATE_CURRENT = "Current version: {version}"
+# v3-33 (F14): the version is drawn ONCE, in About; the Updates card names the
+# state instead, and adds the check time once a check finished in this run.
+UPDATE_LATEST = "You're on the latest version"
+UPDATE_LATEST_CHECKED = "You're on the latest version \u00b7 checked {when}"
 UPDATE_AVAILABLE = "Update available: {version}"
 UPDATE_DOWNLOADING = "Downloading {version}\u2026"
 UPDATE_DOWNLOADING_PCT = "Downloading {version}\u2026 {percent}%"
@@ -620,6 +631,9 @@ class StatusWindow:
         self.sound_message = ""
         self.settings_titles = []       # the three card labels (MICROPHONE...)
         self.setting_rows = {}          # "autostart"/"sound"/"appearance" rows
+        # v3-33 (F17): each row's subtitle line is its own frame, so the Sound
+        # "Play sample" link can sit on that line.
+        self.subtitle_rows = {}
         self._sound_requested = None    # the value the last switch click asked for
         # The v3-13 pause hotkey row: the typed value, its message and the
         # saved value last shown (a save/clear goes through the ONE apply path).
@@ -667,13 +681,13 @@ class StatusWindow:
         self._settings_transfer_path = None
         self.settings_file = None       # the full path the About card names
         # v3-26: the UPDATES card and the Activity banner's dismissal.
-        self.update_version_label = None
         self.update_status_label = None
         self.update_note_label = None
         self.update_progress_bar = None
         self.check_updates_button = None
         self.install_update_button = None
         self._update_dismissed = None   # the latest_version the user dismissed
+        self._update_checked_at = None  # v3-33 (F14): when a check finished here
         self._visible = False
         self._listening = False
         self._state = STATE_PAUSED
@@ -1196,13 +1210,9 @@ class StatusWindow:
         header = ctk.CTkFrame(scroller, fg_color="transparent")
         header.grid(row=0, column=0, sticky="ew", padx=12, pady=(2, 10))
         header.grid_columnconfigure(1, weight=1)
-        ctk.CTkLabel(header, text=COMMANDS_TAB, anchor="w",
+        ctk.CTkLabel(header, text=COMMANDS_HEADER, anchor="w",
                      font=ui_theme.font(14, "bold"),
                      text_color=ui_theme.TEXT).grid(row=0, column=0, sticky="w")
-        self.commands_count_label = ctk.CTkLabel(
-            header, text="0", anchor="w", font=ui_theme.font(14),
-            text_color=ui_theme.FAINT)
-        self.commands_count_label.grid(row=0, column=1, sticky="w", padx=(6, 0))
         self.add_button = ctk.CTkButton(
             header, text="+  Add command", width=116, height=28,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.PRIMARY,
@@ -1219,11 +1229,13 @@ class StatusWindow:
             scroller, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.delete_reason_label.grid(row=2, column=0, sticky="ew", padx=12)
+        self.delete_reason_label.grid_remove()         # v3-33: empty = no row
         self.editor_notice_label = ctk.CTkLabel(
             scroller, text="", anchor="w", justify="left", wraplength=380,
             text_color=MUTED)
         self.editor_notice_label.grid(row=3, column=0, sticky="ew", padx=12,
                                      pady=(4, 0))
+        self.editor_notice_label.grid_remove()         # v3-33: empty = no row
 
         # The form's variables outlive the editor card: every rebuild restores
         # the fields from them, so a repaint never loses what was typed.
@@ -1274,14 +1286,48 @@ class StatusWindow:
         self.confidence_pct_var.trace_add("write", self._confidence_pct_changed)
 
     def _form_message_label(self, parent, row):
-        """One field's live message line under that field."""
+        """One field's live message line under that field (hidden while empty)."""
         label = ctk.CTkLabel(parent, text="", anchor="w", justify="left",
                              wraplength=380, font=ui_theme.font(11),
                              text_color=ui_theme.FAINT)
         label.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
                    pady=(4, 0))
+        label.grid_remove()
         return label
 
+    def _notice(self, label, text, color=None):
+        """A notice or message line: gridded only while it says something.
+
+        v3-33 (F11/F12): an empty CTkLabel still reserves its grid row --
+        measured 35 px each, 315 px of dead space on the Settings tab and 450 px
+        in the editor. `grid_remove()` gives the row back and `grid()` restores
+        the line IN PLACE (never a rebuild, so typed text survives, L64). This
+        is the same pattern the app picker's notice already used. `color` is
+        written only when given, so a caller keeps its own colour cache.
+        """
+        self._assert_main_thread()
+        if label is None or not label.winfo_exists():
+            return
+        if label.cget("text") != text:
+            label.configure(text=text)
+        if color is not None:
+            label.configure(text_color=color)
+        self._update_visible(label, bool(text))
+
+    def _link_button(self, parent, text, command):
+        """A text-only ACCENT link (v3-33, F16/F17): no fill, no centring.
+
+        CTkButton centres its text in a fixed `width`, which pushed the old
+        "Type it instead" off its field's axis; `anchor="w"` + a 1 px width
+        makes the text start exactly at the button's left edge. CTkButton sets
+        `cursor="hand2"` itself (ctk_button.py:495-507).
+        """
+        return ctk.CTkButton(
+            parent, text=text, width=1, height=18, fg_color="transparent",
+            hover_color=ui_theme.SURFACE_2, text_color=ui_theme.ACCENT_TEXT,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_LABEL),
+            anchor="w", command=command)
+
     def _build_settings(self, tab):
         """The Settings tab (design #p-settings): MICROPHONE, GENERAL, BACKUP, ABOUT.
 
@@ -1339,6 +1385,7 @@ class StatusWindow:
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.mic_notice_label.grid(row=4, column=0, columnspan=2, sticky="ew",
                                    padx=14, pady=(4, 12))
+        self.mic_notice_label.grid_remove()            # v3-33: empty = no row
 
         # ---- General -----------------------------------------------------
         general = self._settings_card(scroller, 1, "GENERAL", pady=(12, 4))
@@ -1362,6 +1409,7 @@ class StatusWindow:
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.autostart_reason_label.grid(row=2, column=0, columnspan=2,
                                          sticky="ew", padx=14, pady=(0, 4))
+        self.autostart_reason_label.grid_remove()      # v3-33: empty = no row
         self._setting_rule(general, 3)
 
         # Sound on trigger (v2-04): a saved boolean; the click itself is played
@@ -1378,19 +1426,17 @@ class StatusWindow:
         self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
                                padx=(12, 0))
         # v2-07: hear the cue once, through the SAME player on `vcv-sound`.
-        self.sound_test_button = ctk.CTkButton(
-            sound_row, text=SOUND_TEST, width=52, height=28,
-            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
-            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
-            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
-            command=self._on_sound_test)
-        self.sound_test_button.grid(row=0, column=2, rowspan=2, sticky="e",
-                                    padx=(8, 0))
+        # v3-33 (F17): a LINK on the subtitle line, so the switch keeps the one
+        # control column instead of being pushed 73 px left by a button.
+        self.sound_test_button = self._link_button(
+            self.subtitle_rows["sound"], SOUND_TEST, self._on_sound_test)
+        self.sound_test_button.grid(row=0, column=1, sticky="w", padx=(6, 0))
         self.sound_notice_label = ctk.CTkLabel(
             general, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.sound_notice_label.grid(row=5, column=0, columnspan=2,
                                      sticky="ew", padx=14, pady=(0, 4))
+        self.sound_notice_label.grid_remove()          # v3-33: empty = no row
         self._setting_rule(general, 6)
 
         # Appearance (v2-01): applied live, then saved through the SAME
@@ -1417,6 +1463,7 @@ class StatusWindow:
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.theme_notice_label.grid(row=8, column=0, columnspan=2, sticky="ew",
                                      padx=14, pady=(0, 4))
+        self.theme_notice_label.grid_remove()          # v3-33: empty = no row
 
         # Pause / resume hotkey (v3-13): typing + Save/Clear, validated by the
         # REAL settings rule, saved through the SAME serialised apply path.
@@ -1425,24 +1472,26 @@ class StatusWindow:
                                       key="pause_hotkey")
         self.pause_hotkey_var = tkinter.StringVar(master=self.root)
         self.pause_recorder_field = ctk.CTkFrame(
-            pause_row, width=110, height=28, fg_color=ui_theme.SURFACE_2,
+            pause_row, width=110, height=32, fg_color=ui_theme.SURFACE_2,
             corner_radius=ui_theme.RADIUS_S, border_width=1,
             border_color=ui_theme.BORDER)
-        self.pause_recorder_field.grid(row=0, column=1, rowspan=2, sticky="e",
+        self.pause_recorder_field.grid(row=0, column=1, rowspan=2, sticky="ew",
                                        padx=(12, 0))
         self.pause_recorder_field.grid_propagate(False)
         self.pause_recorder_field.grid_columnconfigure(0, weight=1)
-        self.pause_recorder_body = ctk.CTkFrame(self.pause_recorder_field,
-                                                fg_color="transparent")
-        self.pause_recorder_body.grid(row=0, column=0, sticky="w", padx=8)
+        # v3-33 (F15): NO inner body frame. A transparent CTkFrame still paints
+        # its own canvas (the parent's bg) over the field's 1 px border -- the
+        # measured notch was exactly the body's right edge -- so the recorder's
+        # labels go straight into the field, inset on every side.
+        self.pause_recorder_body = self.pause_recorder_field
         self._bind_pause_recorder_clicks(self.pause_recorder_field)
         self.pause_recorder_field.bind(
             "<FocusOut>", self._on_pause_recorder_focus_out)
         self.pause_hotkey_entry = ctk.CTkEntry(
-            pause_row, textvariable=self.pause_hotkey_var, width=110, height=28,
+            pause_row, textvariable=self.pause_hotkey_var, width=110, height=32,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.pause_hotkey_entry.grid(row=0, column=1, rowspan=2, sticky="e",
+        self.pause_hotkey_entry.grid(row=0, column=1, rowspan=2, sticky="ew",
                                      padx=(12, 0))
         self.pause_hotkey_save_button = ctk.CTkButton(
             pause_row, text=PAUSE_SAVE, width=52, height=28,
@@ -1460,12 +1509,8 @@ class StatusWindow:
             command=self._on_pause_hotkey_clear)
         self.pause_hotkey_clear_button.grid(row=0, column=3, rowspan=2,
                                             sticky="e", padx=(4, 0))
-        self.pause_type_instead_button = ctk.CTkButton(
-            pause_row, text=TYPE_INSTEAD, width=90, height=18,
-            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
-            text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
-            border_width=0, font=ui_theme.font(11),
-            command=self.pause_type_instead_clicked)
+        self.pause_type_instead_button = self._link_button(
+            pause_row, TYPE_INSTEAD, self.pause_type_instead_clicked)
         self.pause_type_instead_button.grid(row=2, column=1,
                                             sticky="w", padx=(12, 0))
         self.pause_hotkey_message_label = ctk.CTkLabel(
@@ -1474,6 +1519,7 @@ class StatusWindow:
         self.pause_hotkey_message_label.grid(row=11, column=0, columnspan=2,
                                              sticky="ew", padx=14,
                                              pady=(0, 12))
+        self.pause_hotkey_message_label.grid_remove()  # v3-33: empty = no row
         self._paint_pause_hotkey_mode()
 
         # ---- Backup (v3-24, I57) ------------------------------------------
@@ -1508,16 +1554,12 @@ class StatusWindow:
             font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
         self.settings_notice_label.grid(row=3, column=0, columnspan=2,
                                         sticky="ew", padx=14, pady=(0, 12))
+        self.settings_notice_label.grid_remove()       # v3-33: empty = no row
 
         # ---- Updates (v3-26, I59) ------------------------------------------
         # Built ONCE: every later state change toggles widgets with grid() /
         # grid_remove(), so typing in another card is never lost (L64).
         updates = self._settings_card(scroller, 3, "UPDATES")
-        self.update_version_label = ctk.CTkLabel(
-            updates, text=f"v{version.VERSION}", anchor="w",
-            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
-        self.update_version_label.grid(row=1, column=0, columnspan=2,
-                                       sticky="w", padx=14, pady=(0, 4))
         self.update_status_label = ctk.CTkLabel(
             updates, text="", anchor="w", justify="left", wraplength=380,
             font=ui_theme.font(ui_theme.FONT_SUB), text_color=ui_theme.TEXT)
@@ -1565,10 +1607,10 @@ class StatusWindow:
         self.about_path_label = self._about_row(
             about, 3, ABOUT_SETTINGS_TITLE, "")
         self.open_settings_button = ctk.CTkButton(
-            about, text=OPEN_SETTINGS, width=44, height=22,
+            about, text=OPEN_SETTINGS, width=1, height=22,
             fg_color="transparent", hover_color=ui_theme.SURFACE_2,
             text_color=ui_theme.ACCENT_TEXT, border_width=0,
-            font=ui_theme.font(ui_theme.FONT_SUB),
+            font=ui_theme.font(ui_theme.FONT_SUB), anchor="w",
             command=self.open_settings_folder_clicked)
         self.open_settings_button.grid(row=3, column=2, sticky="e", padx=(6, 14),
                                        pady=(2, 14))
@@ -1649,19 +1691,29 @@ class StatusWindow:
         frame.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
                    pady=(8, 4))
         frame.grid_columnconfigure(0, weight=1)
+        # v3-33 (F17): ONE control column of equal width on every row, its
+        # control right-aligned; an extra button (the pause row's Save/Clear)
+        # goes to column 2, never into the main column's place.
+        frame.grid_columnconfigure(1, minsize=SETTING_CONTROL_WIDTH)
         title_label = ctk.CTkLabel(frame, text=title, anchor="w",
                                    font=ui_theme.font(),
                                    text_color=ui_theme.TEXT)
         title_label.grid(row=0, column=0, sticky="w")
         subtitle_label = None
+        subtitle_row = None
         if subtitle:
+            # The subtitle has its own line frame, so a link can sit ON it
+            # (the Sound row's "Play sample", v3-33/F17).
+            subtitle_row = ctk.CTkFrame(frame, fg_color="transparent")
+            subtitle_row.grid(row=1, column=0, sticky="w", pady=(2, 0))
             subtitle_label = ctk.CTkLabel(
-                frame, text=subtitle, anchor="w",
+                subtitle_row, text=subtitle, anchor="w",
                 font=ui_theme.font(ui_theme.FONT_SUB),
                 text_color=ui_theme.MUTED)
-            subtitle_label.grid(row=1, column=0, sticky="w", pady=(2, 0))
+            subtitle_label.grid(row=0, column=0, sticky="w")
         if key is not None:
             self.setting_rows[key] = (title_label, subtitle_label)
+            self.subtitle_rows[key] = subtitle_row
         return frame
 
     def _setting_rule(self, parent, row):
@@ -1854,6 +1906,12 @@ class StatusWindow:
         if widget.cget("state") != state:
             widget.configure(state=state)
 
+    def _update_latest_text(self):
+        """The idle / up-to-date line; the check time once one finished here (F14)."""
+        if self._update_checked_at is None:
+            return UPDATE_LATEST
+        return UPDATE_LATEST_CHECKED.format(when=self._update_checked_at)
+
     def _render_update(self, update):
         """The UPDATES card follows the controller's `update` dict.
 
@@ -1869,14 +1927,16 @@ class StatusWindow:
         self._rendered["update"] = dict(update)
         status = update["status"]
         latest = self._version_tag(update["latest_version"])
-        current = self._version_tag(update["current_version"])
         progress = update["progress"]
         busy = status in ("checking", "downloading", "installing")
 
         if status == "checking":
             text, color = UPDATE_CHECKING, ui_theme.MUTED
         elif status == "up_to_date":
-            text, color = UPDATE_UP_TO_DATE, ui_theme.TEXT
+            # v3-33 (F14): a finished check stamps its time; the version itself
+            # is drawn ONCE, in About.
+            self._update_checked_at = time.strftime("%H:%M")
+            text, color = self._update_latest_text(), ui_theme.TEXT
         elif status == "available":
             text, color = UPDATE_AVAILABLE.format(version=latest), ui_theme.TEXT
         elif status == "downloading":
@@ -1893,7 +1953,7 @@ class StatusWindow:
             text = update["message"] or UPDATE_FAILED
             color = ui_theme.BAD_TEXT
         else:
-            text = UPDATE_CURRENT.format(version=current)
+            text = self._update_latest_text()
             color = ui_theme.MUTED
         if self.update_status_label.cget("text") != text:
             self.update_status_label.configure(text=text)
@@ -2038,13 +2098,12 @@ class StatusWindow:
                 self._build_command_card(self.editor_list, row, index, command,
                                          broken, last_one)
             row += 1
-        self.commands_count_label.configure(text=str(len(commands)))
         self.add_button.configure(
             state="disabled" if broken or self.form_open or self.apply_running
             else "normal")
         self._render_command_switches(state)
-        self.delete_reason_label.configure(
-            text=DELETE_LAST_REASON if last_one and not broken else "")
+        self._notice(self.delete_reason_label,
+                     DELETE_LAST_REASON if last_one and not broken else "")
         self._paint_editor_notice()
         if self.form_open:
             self._update_form()
@@ -2389,13 +2448,11 @@ class StatusWindow:
             text_color=ui_theme.WARN_TEXT)
         self.recorder_hint_label.grid(row=3, column=0, sticky="ew", padx=14,
                                       pady=(4, 0))
+        self.recorder_hint_label.grid_remove()         # v3-33: empty = no row
         self.hotkey_problem_label = self._form_message_label(self.hotkey_panel,
                                                             4)
-        self.type_instead_button = ctk.CTkButton(
-            self.hotkey_panel, text=TYPE_INSTEAD, width=90, height=18,
-            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
-            text_color=ui_theme.MUTED, font=ui_theme.font(11),
-            command=self.type_instead_clicked)
+        self.type_instead_button = self._link_button(
+            self.hotkey_panel, TYPE_INSTEAD, self.type_instead_clicked)
         self.type_instead_button.grid(row=5, column=0, sticky="w", padx=14,
                                       pady=(2, 0))
 
@@ -2620,7 +2677,7 @@ class StatusWindow:
         self.silence_delay_problem_label = self._form_message_label(card, 29)
 
         buttons = ctk.CTkFrame(card, fg_color="transparent")
-        buttons.grid(row=30, column=0, sticky="w", padx=14, pady=(10, 12))
+        buttons.grid(row=30, column=0, sticky="e", padx=14, pady=(10, 12))
         self.form_cancel_button = ctk.CTkButton(
             buttons, text="Cancel", width=80, height=30,
             corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.SURFACE_2,
@@ -2639,6 +2696,7 @@ class StatusWindow:
             text_color=WARNING)
         self.form_message_label.grid(row=31, column=0, sticky="ew", padx=14,
                                      pady=(0, 10))
+        self.form_message_label.grid_remove()          # v3-33: empty = no row
         if self.hotkey_mode == "type":
             self.recorder_field.grid_remove()
             self.type_instead_button.configure(text=RECORD_INSTEAD,
@@ -2663,8 +2721,8 @@ class StatusWindow:
             row.grid_remove()
             if (self.silence_delay_problem_label is not None
                     and self.silence_delay_problem_label.winfo_exists()):
-                self.silence_delay_problem_label.configure(
-                    text="", text_color=ui_theme.FAINT)
+                self._notice(self.silence_delay_problem_label, "",
+                             ui_theme.FAINT)
 
     def _refire_changed(self, *args):
         """The re-fire checkbox changed: show/hide the delay and re-validate."""
@@ -2867,7 +2925,7 @@ class StatusWindow:
         notice = "\n".join(lines)
         if notice != self.editor_notice:
             self.editor_notice = notice
-            label.configure(text=notice)
+            self._notice(label, notice)
 
     def _vocabulary_problem(self, phrase):
         """The editor's model check: the SAME rule Listener._known_commands uses."""
@@ -2907,13 +2965,13 @@ class StatusWindow:
         """One field's line: error in bad once touched, ok in ok, else help."""
         if problem:
             if self.touched.get(field):
-                label.configure(text=problem, text_color=ui_theme.BAD_TEXT)
+                self._notice(label, problem, ui_theme.BAD_TEXT)
             else:
-                label.configure(text=help_text, text_color=ui_theme.FAINT)
+                self._notice(label, help_text, ui_theme.FAINT)
         elif ok_text:
-            label.configure(text=ok_text, text_color=ui_theme.OK_TEXT)
+            self._notice(label, ok_text, ui_theme.OK_TEXT)
         else:
-            label.configure(text=help_text, text_color=ui_theme.FAINT)
+            self._notice(label, help_text, ui_theme.FAINT)
 
     def _stored_confidence_note(self, command):
         """Say so when the slider's 50 % floor is about to raise a stored value."""
@@ -2963,14 +3021,13 @@ class StatusWindow:
                           or self.touched.get("action_value")
                           or self.touched.get("action_args"))
         if self._current_action_type() == actions.ACTION_HOTKEY:
-            self.action_problem_label.configure(text="",
-                                                text_color=ui_theme.FAINT)
+            self._notice(self.action_problem_label, "", ui_theme.FAINT)
         elif action_problem and (action_touched
                                  or self.editing_index is not None):
             # A stored value the window cannot use is an error at once (a moved
             # launch exe), never only after the field is touched (gate 1 note 3).
-            self.action_problem_label.configure(text=action_problem,
-                                                text_color=ui_theme.BAD_TEXT)
+            self._notice(self.action_problem_label, action_problem,
+                         ui_theme.BAD_TEXT)
         else:
             self._set_field_message(self.action_problem_label, action_problem,
                                     "action_value", help_text=ACTION_HELP)
@@ -2979,8 +3036,8 @@ class StatusWindow:
             # Gate 1 note 2: a STORED value above the window's cap is an error
             # at once, not only once the field is touched; the file is never
             # rewritten for it (settings.py keeps its own 0-or-more rule).
-            self.cooldown_problem_label.configure(text=cooldown_problem,
-                                                 text_color=ui_theme.BAD_TEXT)
+            self._notice(self.cooldown_problem_label, cooldown_problem,
+                         ui_theme.BAD_TEXT)
         else:
             self._set_field_message(self.cooldown_problem_label,
                                     cooldown_problem, "cooldown_sec",
@@ -3002,27 +3059,26 @@ class StatusWindow:
         if alias_full and (self.touched.get("aliases")
                            or (self.editing_index is not None
                                and alias_problem)):
-            self.aliases_problem_label.configure(text=alias_full,
-                                                text_color=ui_theme.BAD_TEXT)
+            self._notice(self.aliases_problem_label, alias_full,
+                         ui_theme.BAD_TEXT)
         else:
-            self.aliases_problem_label.configure(text=ALIASES_HELP,
-                                                text_color=ui_theme.FAINT)
+            self._notice(self.aliases_problem_label, ALIASES_HELP,
+                         ui_theme.FAINT)
         refire_problem = " ".join(by_field["refire_on_silence"])
         self._set_field_message(self.refire_problem_label, refire_problem,
                                 "refire_on_silence")
         if not self.refire_on_silence_var.get():
             delay_problem = ""
-            self.silence_delay_problem_label.configure(text="",
-                                                      text_color=ui_theme.FAINT)
+            self._notice(self.silence_delay_problem_label, "", ui_theme.FAINT)
         else:
             delay_problem = " ".join(by_field["silence_delay_sec"])
             if delay_problem and (self.touched.get("silence_delay_sec")
                                   or self.editing_index is not None):
-                self.silence_delay_problem_label.configure(
-                    text=delay_problem, text_color=ui_theme.BAD_TEXT)
+                self._notice(self.silence_delay_problem_label, delay_problem,
+                             ui_theme.BAD_TEXT)
             else:
-                self.silence_delay_problem_label.configure(
-                    text="", text_color=ui_theme.FAINT)
+                self._notice(self.silence_delay_problem_label, "",
+                             ui_theme.FAINT)
         value = self.confidence_var.get()
         self.confidence_value_label.configure(text=f"{round(value * 100)}%")
         note = self._stored_confidence_note(command)
@@ -3039,6 +3095,8 @@ class StatusWindow:
         self.form_save_button.configure(
             text=ADD_BUTTON if self.editing_index is None else FORM_SAVE_TITLE)
         self.form_message_label.configure(text=self.apply_message)
+        self._update_visible(self.form_message_label,
+                             bool(self.apply_message))
 
     def _field_changed(self, field):
         """A field changed (trace): mark it touched and re-validate now."""
@@ -3281,7 +3339,7 @@ class StatusWindow:
         self.recording = True
         self._recorder_hint = ""
         if self.recorder_hint_label is not None:
-            self.recorder_hint_label.configure(text="")
+            self._notice(self.recorder_hint_label, "")
         self._bind_recorder()
         # A disabled entry cannot take a key even if it still holds the focus,
         # so the captured press can never leak into the phrase being typed.
@@ -3364,7 +3422,7 @@ class StatusWindow:
         if hotkey is None or not self._valid_hotkey(hotkey):
             self._recorder_hint = RECORDER_HINT
             if self.recorder_hint_label is not None:
-                self.recorder_hint_label.configure(text=RECORDER_HINT)
+                self._notice(self.recorder_hint_label, RECORDER_HINT)
             return "break"
         self.hotkey_var.set(hotkey)
         self._stop_recording()
@@ -3628,23 +3686,25 @@ class StatusWindow:
         self._pause_recorder_key = key
         self._clear(self.pause_recorder_body)
         self.pause_recorder_body.grid_columnconfigure(0, weight=1)
+        self.pause_recorder_body.grid_rowconfigure(0, weight=1)
         if self.pause_recording:
             text = (_modifier_preview_text(held) if held
                     else "\u25cf  " + PAUSE_RECORDER_ARMED)
             created = ctk.CTkLabel(
-                self.pause_recorder_body, text=text,
+                self.pause_recorder_body, text=text, height=PAUSE_FIELD_TEXT_H,
                 anchor="w", font=ui_theme.font(11), text_color=ui_theme.BAD_TEXT)
-            created.grid(row=0, column=0, sticky="w")
+            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
             self.pause_recorder_placeholder = None
         elif hotkey and self.pause_hotkey_mode == "record":
             created = widgets.keycaps(self.pause_recorder_body, hotkey)
-            created.grid(row=0, column=0, sticky="w")
+            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
             self.pause_recorder_placeholder = None
         else:
             created = ctk.CTkLabel(
                 self.pause_recorder_body, text=PAUSE_RECORDER_IDLE, anchor="w",
-                font=ui_theme.font(11), text_color=ui_theme.FAINT)
-            created.grid(row=0, column=0, sticky="w")
+                height=PAUSE_FIELD_TEXT_H, font=ui_theme.font(11),
+                text_color=ui_theme.FAINT)
+            created.grid(row=0, column=0, sticky="w", padx=10, pady=2)
             self.pause_recorder_placeholder = created
         self._bind_pause_recorder_clicks(created)
 
@@ -3924,7 +3984,7 @@ class StatusWindow:
             reason = snapshot["autostart_problem"]
         if self._rendered.get("autostart_reason") != reason:
             self._rendered["autostart_reason"] = reason
-            self.autostart_reason_label.configure(text=reason)
+            self._notice(self.autostart_reason_label, reason)
         wanted = 1 if snapshot["autostart_enabled"] else 0
         if self.autostart_switch.get() != wanted:
             if wanted:
@@ -3979,7 +4039,7 @@ class StatusWindow:
         if text == self._mic_notice:
             return
         self._mic_notice = text
-        self.mic_notice_label.configure(text=text)
+        self._notice(self.mic_notice_label, text)
 
     def _mic_choice(self):
         """The setting the picker's shown label means (a label is display only)."""
@@ -4787,6 +4847,8 @@ class StatusWindow:
             self.recent_empty.grid_remove()
         else:
             self.recent_empty.grid()
+        # v3-33 (F32): nothing to clear on an empty list, so no active button.
+        self._update_visible(self.clear_button, bool(entries))
 
     def _recent_row(self, index):
         """The row widget at `index`, built ONCE and then reused."""
@@ -5033,7 +5095,7 @@ class StatusWindow:
         if self.theme_message == message:
             return
         self.theme_message = message
-        self.theme_notice_label.configure(text=message)
+        self._notice(self.theme_notice_label, message)
 
     # ---- sound on trigger (v2-04) -----------------------------------------
     def _on_sound_switch(self):
@@ -5107,7 +5169,7 @@ class StatusWindow:
         if self.sound_message == message:
             return
         self.sound_message = message
-        self.sound_notice_label.configure(text=message)
+        self._notice(self.sound_notice_label, message)
 
     # ---- pause / resume hotkey (v3-13) -------------------------------------
     def _on_pause_hotkey_save(self):
@@ -5220,7 +5282,7 @@ class StatusWindow:
             return
         self.pause_hotkey_message = message
         self.pause_hotkey_message_color = color
-        self.pause_hotkey_message_label.configure(text=message, text_color=color)
+        self._notice(self.pause_hotkey_message_label, message, color)
 
     # ---- about (v2-04) ----------------------------------------------------
     def _render_about(self, state):
@@ -5240,8 +5302,8 @@ class StatusWindow:
         model_text = model + ABOUT_OFFLINE
         path = self.controller.settings_file
         self.settings_file = path
-        shown = self._ellipsize_px(path, self.about_path_label.cget("font"),
-                                   ABOUT_PATH_WIDTH)
+        shown = self._ellipsize_middle_px(path, self.about_path_label.cget("font"),
+                                          ABOUT_PATH_WIDTH)
         key = (model_text, path, shown)
         if key == self._rendered.get("about"):
             return
@@ -5252,22 +5314,55 @@ class StatusWindow:
             self.about_path_label.configure(text=shown)
 
     @staticmethod
-    def _ellipsize_px(text, font, width):
-        """`text` cut to `width` design pixels, ending in an ellipsis.
-
-        Measured with the REAL font (CTkFont subclasses tkinter.font.Font, so
-        `measure` is Tk's own pixel width): a character budget would be wrong
-        on a long path with narrow letters.
+    def _ellipsize_middle_px(text, font, width):
+        """`text` cut in the MIDDLE to `width` pixels, keeping the file name.
+
+        v3-33 (F33): the tail-only cut lost "settings.json" -- the one part a
+        user looks up -- because the real path measures 350 px against this
+        column's 240. The head keeps the drive and as many folders as fit, the
+        tail keeps the file name and its own folder. Measured with the REAL font
+        (CTkFont subclasses tkinter.font.Font, so `measure` is Tk's own pixel
+        width): a character budget would be wrong on a long path with narrow
+        letters.
         """
         if font.measure(text) <= width:
             return text
         ellipsis = "\u2026"
-        while text and font.measure(text + ellipsis) > width:
-            text = text[:-1]
-        return text + ellipsis
+        parts = [part for part in str(text).split(os.sep) if part]
+        if not parts:
+            return text
+        # The tail is the file name and its own folder -- the mockup's shape
+        # ("C:\Users\…\VoiceCommands\settings.json"); just the name if that
+        # folder does not fit beside the ellipsis.
+        if len(parts) > 1:
+            tail = os.sep + os.sep.join(parts[-2:])
+            head = parts[:-2]
+            if font.measure(ellipsis + tail) > width:
+                tail = os.sep + parts[-1]
+                head = parts[:-1]
+        else:
+            tail = parts[-1]
+            head = []
+        # Keep as much of the FRONT as fits: the drive, then its folders.
+        while head and font.measure(
+                os.sep.join(head) + os.sep + ellipsis + tail) > width:
+            head.pop()
+        if head:
+            shown = os.sep.join(head) + os.sep + ellipsis + tail
+            if font.measure(shown) <= width:
+                return shown
+        shown = ellipsis + tail
+        if font.measure(shown) <= width:
+            return shown
+        # Not even the name fits: cut it rather than return an empty column.
+        name = parts[-1]
+        while name and font.measure(ellipsis + name) > width:
+            name = name[1:]
+        return ellipsis + name
 
     def open_settings_folder_clicked(self):
-        """About's Open: show the settings FOLDER (the injected opener, L27).
+        """About's "Show in folder": show the settings FOLDER (the injected
+        opener, L27).
 
         `os.startfile` hands the folder to the shell, which opens it in Explorer
         (https://docs.python.org/3/library/os.html#os.startfile).
@@ -5376,6 +5471,8 @@ class StatusWindow:
             return
         self.settings_notice_label.configure(text=self.settings_notice,
                                              text_color=color)
+        self._update_visible(self.settings_notice_label,
+                             bool(self.settings_notice))
 
     def apply_theme(self, theme):
         """Apply an appearance mode now; the widgets read tuple colours.
```

## Gate 1 decision (Architect)

APPROVE — solid measured plan covering all 11 findings; re-scoped to allow the single-string update in `autostart.py`.

AMENDED SCOPE: window.py, widgets.py, autostart.py (`AVAILABLE_IN_EXE` string only), tests/test_v36_layout.py (new). Existing tests only where they pin the old layout/copy (including `tests/test_autostart.py` and `tests/test_window.py`). Do NOT touch icons.py, listener.py, controller.py, settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.

Notes:
- Answer to Question for Architect: yes, update `autostart.py:36` (`AVAILABLE_IN_EXE = "Only in the installed app"`) and its test pins (`tests/test_autostart.py`, `tests/test_window.py`, and any other test pinning the old string) so `window.py:476` keeps its single source of truth. Do not touch any other logic in `autostart.py`.
- Updates idle copy (F14): keep `"You're on the latest version"` (plus the window-stamped last-check time once a check completes) as specified in `item.md` EXPECTED #3; do not touch `controller.py`.
- Regression test (`tests/test_v36_layout.py`): follow L68 (module-scoped `StatusWindow` on `shared_root`), verify `ScrollFrame` both hides when content fits and shows when content overflows, and verify `cursor="hand2"` on both `"Type it instead"` links.
- Guards: `icons.py`, header mark frames/morph, `ui_theme.py` token values, and recognition logic remain untouched; full `py -3 -m pytest -q` (including `tests/test_logo_mark.py`) must pass.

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
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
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