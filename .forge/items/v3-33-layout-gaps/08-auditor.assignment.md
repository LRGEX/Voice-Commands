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

## Builder diff (59d883d0532a8d42eed10bbc3c18661f40aab51b..bfb28a9b19605a97cc60447a209e5b5452083544)

```
diff --git a/autostart.py b/autostart.py
index 1057ed7..d6b7494 100644
--- a/autostart.py
+++ b/autostart.py
@@ -16,8 +16,8 @@ the Tk thread may ever spend (v1-01a L31).
 
 `sys.executable` is the running .exe ONLY when PyInstaller froze the app; from
 source it is python.exe. A Run key must never point at python.exe + app.py, so
-`frozen()` gates the switch: from source it is shown disabled ("available in
-VoiceCommands.exe") and `enable()` refuses.
+`frozen()` gates the switch: from source it is shown disabled ("Only in the
+installed app") and `enable()` refuses.
 
 Every function takes `key_path` / `value_name`, so the tests use their own key
 under `HKCU\\Software\\VoiceCommandsTest\\...`: the real Run key and the real
diff --git a/tests/test_v36_layout.py b/tests/test_v36_layout.py
index b6ab19d..7b31201 100644
--- a/tests/test_v36_layout.py
+++ b/tests/test_v36_layout.py
@@ -99,12 +99,13 @@ def test_V336_REG_layout_gaps_are_closed(tmp_path, model, windows):
 
     Pre-fix, on the base commit: five empty Settings notice labels are `grid`ped
     (35 px each), the Commands header reads "Commands" + a separate "1", the
-    version appears three times, every setting row has its own control columns
-    (the Sound switch 73 px left of the others), the pause field's inner frame
-    sits at pady 0 (the border notch), "Type it instead" is MUTED, Clear is
-    gridded on an empty history, the About path ends in an ellipsis, the
-    Commands scrollbar is gridded with a full-height thumb, and the editor's
-    empty message rows and left-aligned button row are unchanged.
+    version appears three times, the pause row keeps its Save/Clear in columns
+    2-3 so its field ends 48 design px left of every other row's control (and
+    the Appearance column measures 182 px behind a 170 px minsize), the pause
+    field's inner frame sits at pady 0 (the border notch), "Type it instead" is
+    MUTED, Clear is gridded on an empty history, the About path ends in an
+    ellipsis, the Commands scrollbar is gridded with a full-height thumb, and
+    the editor's empty message rows and left-aligned button row are unchanged.
     """
     window_module = app_helpers.tray_module("window")
     path = settings_file(tmp_path)
@@ -115,34 +116,31 @@ def test_V336_REG_layout_gaps_are_closed(tmp_path, model, windows):
         window.drain()
         window.root.update_idletasks()
 
-        # F11 -- an empty notice takes no row at all
-        for name in EMPTY_NOTICES:
-            label = getattr(window, name)
-            assert label.cget("text") == "", name
-            assert label.winfo_manager() == "", f"{name} still reserves its row"
-
-        # F38 -- from source the reason reads as a sentence and stays shown
-        assert window.autostart_reason_label.cget("text") == (
-            "Only in the installed app")
-        assert window.autostart_reason_label.winfo_manager() == "grid"
-
-        # F14 -- the version appears ONCE, in About
-        texts = find_label_texts(window.settings_tab)
-        assert [text for text in texts if version.VERSION in text] == [
-            version.VERSION], [text for text in texts if version.VERSION in text]
-        assert window.update_status_label.cget("text") == UPDATE_IDLE
-
-        # F17 -- ONE right-aligned control column, the same width on every row
-        widths = {int(window.setting_rows[key][0].master.grid_columnconfigure(1)
-                      ["minsize"])
-                  for key in ("autostart", "sound", "appearance", "pause_hotkey")}
-        assert len(widths) == 1, widths
-        assert widths.pop() > 0, "the control column has no width of its own"
-        for control in (window.autostart_switch, window.sound_switch,
-                        window.theme_selector, window.pause_recorder_field):
-            info = control.grid_info()
-            assert int(info["column"]) == 1, (control, info)
-            assert "e" in str(info["sticky"]), (control, info)
+        # F17 -- ONE right-aligned control column, the same width on every row,
+        # read from the LIVE geometry (grid_bbox / winfo_x), never from the
+        # configured minsize/sticky: a trailing column that only one row owned
+        # moved the pause field 48 design px left while `sticky="e"` still read
+        # as "right-aligned" (audit r2).
+        frames = {key: window.setting_rows[key][0].master
+                  for key in ("autostart", "sound", "appearance",
+                              "pause_hotkey")}
+        columns = {}
+        for key, row in frames.items():
+            column = row.grid_bbox(1, 0)
+            trailing = [row.grid_bbox(index, 0) for index in range(2, 5)]
+            assert [box[2] for box in trailing] == [0, 0, 0], (
+                f"{key} still keeps a column right of its control: {trailing}")
+            columns[key] = column[0] + column[2]
+        assert len(set(columns.values())) == 1, columns
+        assert columns["autostart"] > 0, "the control column has no width"
+        for key, control in (("autostart", window.autostart_switch),
+                             ("sound", window.sound_switch),
+                             ("appearance", window.theme_selector),
+                             ("pause_hotkey", window.pause_recorder_field)):
+            right = control.winfo_x() + control.winfo_width()
+            assert right == columns[key], (
+                f"{key}'s control ends at {right} px, its column at "
+                f"{columns[key]} px")
         # the Sound Test is a link inside the Sound subtitle line now
         subtitle = window.setting_rows["sound"][1]
         assert window.sound_test_button.cget("text") == "Play sample"
@@ -161,6 +159,40 @@ def test_V336_REG_layout_gaps_are_closed(tmp_path, model, windows):
             assert info, (child, "the field's content is not gridded")
             assert int(info["pady"]) >= 2, (child, info)
         assert window.pause_recorder_placeholder.cget("text") == "Click to record"
+        # ... in every state, not just the empty placeholder (audit r2)
+        window.pause_hotkey_var.set("ctrl+alt+p")
+        window._refresh_pause_recorder()
+        window.root.update_idletasks()
+        keycaps = window.pause_recorder_field.winfo_children()[0]
+        assert int(keycaps.grid_info()["pady"]) >= 2, keycaps.grid_info()
+        assert int(keycaps.grid_info()["padx"]) >= 2, keycaps.grid_info()
+        window.start_pause_recording()
+        window.root.update_idletasks()
+        assert window.pause_recording is True
+        armed = window.pause_recorder_field.winfo_children()[0]
+        assert int(armed.grid_info()["pady"]) >= 2, armed.grid_info()
+        assert int(armed.grid_info()["padx"]) >= 2, armed.grid_info()
+        window._stop_pause_recording()
+        window.pause_hotkey_var.set("")
+        window._refresh_pause_recorder()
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
 
         # F16 -- the link is ACCENT text on the field's left edge
         link = window.pause_type_instead_button
diff --git a/window.py b/window.py
index dc53a74..e86e05b 100644
--- a/window.py
+++ b/window.py
@@ -371,9 +371,11 @@ ABOUT_SETTINGS_TITLE = "Settings file"
 ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
 OPEN_SETTINGS = "Show in folder"
 # v3-33 (F17): ONE right-aligned control column of the mockup's `.set` row
-# (design/ui-v3-refine.html:194 `grid-template-columns: 1fr 150px`), wide enough
-# for the widest control it holds -- the Appearance selector measures 167 px.
-SETTING_CONTROL_WIDTH = 170
+# (design/ui-v3-refine.html:194 `grid-template-columns: 1fr 150px`). The column
+# must fit the widest control PLUS that control's own leading pad: the
+# Appearance selector measures 167 px and its `padx=(12, 0)` scales to 15 px,
+# so a 170 px column let it push itself to 182 and the column went unequal.
+SETTING_CONTROL_WIDTH = 182
 EXPORT_SETTINGS = "Export\u2026"
 IMPORT_SETTINGS = "Import\u2026"
 SETTINGS_BACKUP_HELP = "Save or restore your commands and settings as JSON"
@@ -1475,7 +1477,7 @@ class StatusWindow:
             pause_row, width=110, height=32, fg_color=ui_theme.SURFACE_2,
             corner_radius=ui_theme.RADIUS_S, border_width=1,
             border_color=ui_theme.BORDER)
-        self.pause_recorder_field.grid(row=0, column=1, rowspan=2, sticky="ew",
+        self.pause_recorder_field.grid(row=0, column=1, sticky="ew",
                                        padx=(12, 0))
         self.pause_recorder_field.grid_propagate(False)
         self.pause_recorder_field.grid_columnconfigure(0, weight=1)
@@ -1491,24 +1493,29 @@ class StatusWindow:
             pause_row, textvariable=self.pause_hotkey_var, width=110, height=32,
             fg_color=ui_theme.SURFACE_2, border_color=ui_theme.BORDER,
             corner_radius=ui_theme.RADIUS_S)
-        self.pause_hotkey_entry.grid(row=0, column=1, rowspan=2, sticky="ew",
+        self.pause_hotkey_entry.grid(row=0, column=1, sticky="ew",
                                      padx=(12, 0))
+        # v3-33 (F17, audit r2): Save/Clear sit UNDER the field, inside the one
+        # control column and right-aligned. Gridded beside it they were columns
+        # 2 and 3 of this row alone, which put the field 48 design px left of
+        # every other row's control (two right edges on one card).
+        pause_actions = ctk.CTkFrame(pause_row, fg_color="transparent")
+        pause_actions.grid(row=1, column=1, sticky="e")
         self.pause_hotkey_save_button = ctk.CTkButton(
-            pause_row, text=PAUSE_SAVE, width=52, height=28,
+            pause_actions, text=PAUSE_SAVE, width=52, height=28,
             fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
             text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
             border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
             command=self._on_pause_hotkey_save)
-        self.pause_hotkey_save_button.grid(row=0, column=2, rowspan=2,
-                                           sticky="e", padx=(8, 0))
+        self.pause_hotkey_save_button.grid(row=0, column=0, sticky="e",
+                                           padx=(0, 4))
         self.pause_hotkey_clear_button = ctk.CTkButton(
-            pause_row, text=PAUSE_CLEAR, width=44, height=28,
+            pause_actions, text=PAUSE_CLEAR, width=44, height=28,
             fg_color="transparent", hover_color=ui_theme.SURFACE_2,
             text_color=ui_theme.MUTED, corner_radius=ui_theme.RADIUS_S,
             border_width=0, font=ui_theme.font(ui_theme.FONT_SUB),
             command=self._on_pause_hotkey_clear)
-        self.pause_hotkey_clear_button.grid(row=0, column=3, rowspan=2,
-                                            sticky="e", padx=(4, 0))
+        self.pause_hotkey_clear_button.grid(row=0, column=1, sticky="e")
         self.pause_type_instead_button = self._link_button(
             pause_row, TYPE_INSTEAD, self.pause_type_instead_clicked)
         self.pause_type_instead_button.grid(row=2, column=1,
@@ -1692,8 +1699,9 @@ class StatusWindow:
                    pady=(8, 4))
         frame.grid_columnconfigure(0, weight=1)
         # v3-33 (F17): ONE control column of equal width on every row, its
-        # control right-aligned; an extra button (the pause row's Save/Clear)
-        # goes to column 2, never into the main column's place.
+        # control right-aligned. Nothing is gridded right of it: a trailing
+        # column (the pause row's old Clear) moved that row's control off the
+        # common edge, so a row's extra buttons go UNDER its control instead.
         frame.grid_columnconfigure(1, minsize=SETTING_CONTROL_WIDTH)
         title_label = ctk.CTkLabel(frame, text=title, anchor="w",
                                    font=ui_theme.font(),
@@ -5469,10 +5477,7 @@ class StatusWindow:
         self._assert_main_thread()
         if self.settings_notice_label is None:
             return
-        self.settings_notice_label.configure(text=self.settings_notice,
-                                             text_color=color)
-        self._update_visible(self.settings_notice_label,
-                             bool(self.settings_notice))
+        self._notice(self.settings_notice_label, self.settings_notice, color)
 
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `07-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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