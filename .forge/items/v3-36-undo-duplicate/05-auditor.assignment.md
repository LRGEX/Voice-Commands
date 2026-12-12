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

ITEM: v3-36-undo-duplicate — a deleted command can be restored with Undo for 8 s, and any command can be duplicated into a new editor (Impeccable F30, F39)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 3 and 6)
SYMPTOM (Impeccable critique 2026-12-12):
F30 (P3) Delete has an inline confirm ("Delete? Delete / Keep", window.py delete_command_clicked ~3624) but no undo: a
   wrong click loses the command, its aliases, app filter and thresholds.
F39 (P3) No way to duplicate a command: a variant (same action, other phrase) must be typed again from scratch.
EXPECTED (match the mockup):
1. After a confirmed delete is SAVED (settings.json written through the existing apply path), a notice shows
   'Deleted "<phrase>" · Undo' for 8 s (the window's existing notice area or a toast at the bottom of the Commands tab,
   keyboard-reachable, focus ring per v3-34). Undo re-inserts the SAME Command (all fields, same list position) through
   the same apply path (one more settings write + listener restart rule unchanged). After 8 s, a new delete, or a tab
   change, the Undo disappears. The last-command rule ("Keep at least one command") is unchanged.
2. Each command card gets a "Duplicate" action (drawn icon + label, same style as v3-35's Edit/Delete). It opens the NEW
   command editor prefilled with every field of that command EXCEPT the phrase (empty, focused) and aliases (empty), so
   validation forces a unique phrase. Cancel discards it; nothing is written until Save.
3. Undo and Duplicate never run while a recorder is armed or another editor is open with unsaved changes (Duplicate
   while an editor is open behaves like Edit does today).
GUARDS: no change to icons.py's mark/tray drawing or the V -> bars animation (user I66); v3-31..v3-35 behaviour
  unchanged; settings.json written only by the existing atomic save; recognition logic frozen. New test file with its
  own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, the v3-35 icon module (new Duplicate icon only), controller.py (only if Undo needs an insert-at-index
  apply), tests/test_v36_undo_duplicate.py (new). Existing tests only where they pin the old card actions. Do NOT touch
  icons.py, listener.py, settings.py (format), ui_theme.py token values, README.md, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

## Builder diff (1c9bd96c8721e8228dc56f89e2c19e01632a748e..db97cae0566703e426f8bb6db5f0bee931a81b22)

```
diff --git a/tests/test_v36_undo_duplicate.py b/tests/test_v36_undo_duplicate.py
new file mode 100644
index 0000000..57cc44b
--- /dev/null
+++ b/tests/test_v36_undo_duplicate.py
@@ -0,0 +1,359 @@
+"""v3.6 refine: Undo a saved delete, duplicate a command (v3-36, F30, F39).
+
+F30 the inline confirm ("Delete? Delete / Keep") dropped the command, its
+    aliases, its app filter and its thresholds for good: no Undo anywhere
+    (`grep -in undo window.py` was empty before this item).
+F39 there was no way to make a variant of a command: every field had to be
+    typed again from scratch (`_build_command_card`'s entry dict had no
+    "duplicate" key, and `ui_icons.NAMES` had no copy glyph).
+
+The item's rules, all pinned below:
+1. the toast appears only AFTER the delete's own apply SAVED the file; it says
+   `Deleted "<phrase>"` + Undo for `UNDO_MS` (8 s); Undo re-inserts the SAME
+   Command at the SAME list position through the SAME apply path; the toast
+   goes on its own, on a new delete and on a tab change; a FAILED save arms
+   nothing (no stale Undo for a later, unrelated apply to pop up).
+2. Duplicate opens the NEW-command editor prefilled with every field EXCEPT
+   the phrase and the aliases (both empty), so the form's own validation forces
+   a unique phrase; Cancel writes nothing, Save appends at the end.
+3. neither runs while the recorder is armed or an editor is open; a broken
+   settings file disables Duplicate like it disables Edit/Delete.
+
+Level B: the REAL StatusWindow on the ONE session root tests/conftest.py
+shares (`shared_root`, v3-18: a new module never creates a Tcl interpreter), a
+REAL AppController with the injected Vosk model and the injected listener seams
+of tests/app_helpers.py, so no microphone, no real key, no network. The
+"phrase is focused" rule is only measurable on a MAPPED toplevel (measured:
+`focus_get()` is None on a withdrawn root), so the module maps that shared root
+as a 1x1 `overrideredirect` window far off-screen for the ONE assertion that
+needs it and puts it back (tests/test_v36_editor_keyboard.py:60-78 does the
+same). It never CALLS a root constructor, so it needs no `MAPPED_ROOT_MODULES`
+entry (tests/test_suite_hygiene.py).
+
+Everything this item ADDS is reached through `getattr` / `require(...)` here or
+`app_helpers.tray_module`, which turns a missing module or attribute into a
+PLAIN assertion failure, so the pre-fix tree fails as an assertion, never as a
+load error (L18).
+"""
+
+import dataclasses
+import json
+from contextlib import contextmanager
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import settings as settings_module
+import ui_theme
+
+FIRST = "discord clip that"          # the suite's ONE_COMMAND phrase
+SECOND = "the weather is nice today"
+THIRD = "listen now"
+COPY_PHRASE = "clip the kitchen"     # known words: the form's Save accepts it
+COMMANDS = [
+    {"phrase": FIRST, "hotkey": "alt+c", "min_confidence": 0.9,
+     "cooldown_sec": 3, "apps": ["Wow.exe"], "aliases": ["clip that"],
+     "action_type": "hotkey", "action_value": "", "action_args": "",
+     "enabled": True, "refire_on_silence": True, "silence_delay_sec": 3.0},
+    {"phrase": SECOND, "hotkey": "ctrl+f1", "min_confidence": 0.8,
+     "cooldown_sec": 5, "apps": ["Discord.exe"], "aliases": [],
+     "action_type": "hotkey", "action_value": "", "action_args": "",
+     "enabled": True, "refire_on_silence": False, "silence_delay_sec": 2.0},
+    {"phrase": THIRD, "hotkey": "ctrl+f2", "min_confidence": 0.9,
+     "cooldown_sec": 3},
+]
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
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
+def constant(module, name):
+    """A module constant this item adds, or a plain assertion (L18)."""
+    value = getattr(module, name, None)
+    if value is None:
+        pytest.fail(f"{module.__name__}.{name} is not built yet",
+                    pytrace=False)
+    return value
+
+
+def saved(path):
+    """The settings.json on disk, as its raw dict."""
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def phrases(path):
+    return [entry["phrase"] for entry in saved(path)["commands"]]
+
+
+def toast_shown(window):
+    return window.undo_toast.winfo_manager() == "grid"
+
+
+@contextmanager
+def mapped(root):
+    """Map the shared root off-screen for a real Tk focus assertion.
+
+    Restores everything it changed (geometry through `wm_geometry`, L56), so
+    the withdrawn root the other modules expect comes back.
+    """
+    saved_state = (root.wm_geometry(), root.overrideredirect(),
+                   root.attributes("-alpha"))
+    root.overrideredirect(True)
+    root.geometry("1x1+32000+32000")
+    root.deiconify()
+    root.update()
+    root.focus_force()
+    root.update()
+    try:
+        yield root
+    finally:
+        try:
+            root.withdraw()
+        finally:
+            root.overrideredirect(saved_state[1])
+            root.wm_geometry(saved_state[0])
+            root.attributes("-alpha", saved_state[2])
+
+
+def test_V336_UNDO_REG_delete_undo_and_duplicate(tmp_path, model, windows):
+    """REGRESSION: V336_UNDO_REG - a saved delete is undoable, a card duplicates.
+
+    Pre-fix: a confirmed delete writes settings.json and keeps NOTHING (no
+    toast, no retained Command: the phrase is unrecoverable), the card's entry
+    dict has no "duplicate" key and `ui_icons` has no copy icon.
+    """
+    window_module = app_helpers.tray_module("window")
+    icons = app_helpers.tray_module("ui_icons")
+    widgets = app_helpers.tray_module("widgets")
+    assert constant(window_module, "UNDO_MS") == 8000
+    assert constant(window_module, "UNDO_BUTTON") == "Undo"
+    assert constant(window_module, "DUPLICATE_BUTTON") == "Duplicate"
+    template = constant(window_module, "UNDO_DELETED")
+    assert template.format(phrase="clip it") == "Deleted \u201cclip it\u201d"
+    # F39: the icon is DRAWN (no glyph: L75), the mockup's copy sheet.
+    assert "copy" in getattr(icons, "NAMES", ())
+    icon = icons.line_icon("copy", 16, ui_theme.MUTED[1])
+    assert icon.size == (16, 16)
+    assert icon.getchannel("A").getextrema()[1] > 0
+
+    path = app_helpers.write_settings(tmp_path / "settings.json", COMMANDS)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert [row["command"].phrase for row in window.editor_rows] == \
+            [FIRST, SECOND, THIRD]
+        original = json.loads(json.dumps(
+            [dataclasses.asdict(row["command"]) for row in window.editor_rows]))
+        toast = require(window, "undo_toast")
+        label = require(window, "undo_label")
+        button = require(window, "undo_button")
+        assert toast.winfo_manager() == "", "the empty toast reserves a row"
+        assert button.cget("text") == "Undo"
+
+        # ---- F39: every card carries a drawn Duplicate, in the design order
+        for row in window.editor_rows:
+            duplicate = row.get("duplicate")
+            assert duplicate is not None, "the card has no Duplicate action"
+            assert duplicate.cget("text") == "Duplicate"
+            assert duplicate.cget("image") is not None, "Duplicate has no icon"
+            assert duplicate.cget("compound") == "left"
+            assert duplicate.cget("state") == "normal"
+        columns = [int(window.editor_rows[0][name].grid_info()["column"])
+                   for name in ("edit", "duplicate", "delete")]
+        assert columns == [1, 2, 3], columns
+
+        # ---- F30: the confirm's own apply SAVES first, then the toast shows
+        window.delete_command_clicked(1)
+        assert window.pending_delete == 1
+        window.confirm_delete_clicked()
+        assert window.apply_running is True, "the delete started no apply"
+        assert toast.winfo_manager() == "", (
+            "the toast showed before the file was saved")
+        editor_helpers.wait_for_apply(window, controller)
+        assert window.apply_message == ""
+        assert phrases(path) == [FIRST, THIRD]
+        assert toast.winfo_manager() == "grid", "the saved delete showed no Undo"
+        assert label.cget("text") == f"Deleted \u201c{SECOND}\u201d"
+        assert widgets.focus_target(button).cget("takefocus") == 1, (
+            "the Undo button is not Tab-reachable (v3-34 ring)")
+
+        # ---- Undo puts the SAME Command back at the SAME position
+        button.invoke()
+        assert window.apply_running is True, "Undo started no apply"
+        assert toast.winfo_manager() == "", (
+            "the toast survived the undo it performed")
+        editor_helpers.wait_for_apply(window, controller)
+        assert saved(path)["commands"] == original
+        assert phrases(path) == [FIRST, SECOND, THIRD]
+        assert getattr(window, "_undo", "missing") is None
+        assert app_helpers.listener_threads() == []
+
+        # ---- the 8 s window really closes by itself (timer shortened)
+        monkeypatch = pytest.MonkeyPatch()
+        try:
+            monkeypatch.setattr(window_module, "UNDO_MS", 60, raising=False)
+            window.delete_command_clicked(2)
+            window.confirm_delete_clicked()
+            editor_helpers.wait_for_apply(window, controller)
+            assert phrases(path) == [FIRST, SECOND]
+            assert toast.winfo_manager() == "grid"
+
+            def expired():
+                window.root.update()
+                window.drain()
+                return toast.winfo_manager() == ""
+
+            assert app_helpers.wait_until(expired, timeout=5.0), (
+                "the toast never expired")
+            assert label.cget("text") == ""
+            before = saved(path)
+            window.undo_clicked()
+            assert window.apply_running is False, "an expired Undo wrote again"
+            assert saved(path) == before
+        finally:
+            monkeypatch.undo()
+
+        # ---- a FAILED save arms nothing, so no stale Undo pops up later
+        real_save = settings_module.save
+        broken = {"on": True}
+
+        def maybe_failing(*args, **kwargs):
+            if broken["on"]:
+                raise OSError("the disk is full")
+            return real_save(*args, **kwargs)
+
+        monkeypatch = pytest.MonkeyPatch()
+        try:
+            monkeypatch.setattr(settings_module, "save", maybe_failing)
+            window.delete_command_clicked(1)
+            window.confirm_delete_clicked()
+            editor_helpers.wait_for_apply(window, controller)
+            assert window.apply_message != "", "a failed save reported nothing"
+            assert toast.winfo_manager() == "", (
+                "a failed delete armed a toast for a command still in the file")
+            assert getattr(window, "_undo", "missing") is None
+            assert phrases(path) == [FIRST, SECOND]
+            broken["on"] = False
+        finally:
+            monkeypatch.undo()
+
+        # ---- a tab change ends it too
+        window.delete_command_clicked(1)
+        window.confirm_delete_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+        assert phrases(path) == [FIRST]
+        assert toast.winfo_manager() == "grid"
+        window.show_commands_tab()
+        assert toast.winfo_manager() == "", "a tab change kept the Undo"
+        assert getattr(window, "_undo", "missing") is None
+        before = saved(path)
+        window.undo_clicked()
+        assert window.apply_running is False
+        assert saved(path) == before
+
+        # ---- F39: Duplicate prefills every field but the phrase and aliases
+        source = window.controller.editor_state()["commands"][0]
+        with mapped(window.root):
+            window.editor_rows[0]["duplicate"].invoke()
+            assert window.form_open is True, "Duplicate opened no editor"
+            assert window.root.focus_get() is widgets.focus_target(
+                window.phrase_entry), "the empty phrase does not take the focus"
+        assert window.editing_index is None, "the copy would REPLACE the source"
+        assert window.form_title.cget("text") == "New command"
+        assert window.phrase_var.get() == ""
+        assert window.aliases_var.get() == ""
+        assert window.hotkey_var.get() == source.hotkey
+        assert window.confidence_var.get() == pytest.approx(
+            min(1.0, max(0.5, source.min_confidence)))
+        assert window.cooldown_var.get() == f"{source.cooldown_sec:g}"
+        assert window.apps_var.get() == ", ".join(source.apps)
+        assert window.refire_on_silence_var.get() == source.refire_on_silence
+        assert window.silence_delay_var.get() == \
+            f"{source.silence_delay_sec:g}"
+        assert window.action_type_var.get() == "Hotkey"
+        assert window.action_value_var.get() == source.action_value
+        assert window.action_args_var.get() == source.action_args
+        # the form's OWN validation still forces a unique phrase
+        assert window.form_save_button.cget("state") == "disabled"
+        window.phrase_var.set(source.phrase)
+        assert window.form_save_button.cget("state") == "disabled", (
+            "the same phrase was accepted twice")
+        window.phrase_var.set(COPY_PHRASE)
+        assert window.form_save_button.cget("state") == "normal"
+        # Cancel writes nothing at all
+        before = saved(path)
+        window.form_cancel_button.invoke()
+        assert window.form_open is False
+        assert saved(path) == before
+
+        # ---- Save appends the copy at the END (never replaces the source)
+        window.duplicate_command_clicked(0)
+        window.phrase_var.set(COPY_PHRASE)
+        editor_helpers.save_form(window, controller)
+        assert window.apply_message == ""
+        assert phrases(path) == [FIRST, COPY_PHRASE]
+        copy_row = window.editor_rows[-1]["command"]
+        assert copy_row.min_confidence == source.min_confidence
+        assert copy_row.apps == source.apps
+        assert copy_row.aliases == ()
+
+        # ---- rule 3: an open editor keeps both actions out
+        window.add_command_clicked()
+        assert window.form_open is True
+        window.duplicate_command_clicked(0)
+        assert window.form_title.cget("text") == "New command"
+        assert window.phrase_var.get() == "", "Duplicate refilled an open form"
+        # the defensive guard the Architect kept: an undo armed by hand while
+        # the editor is open must not write over the draft.
+        window._undo = (0, window.controller.editor_state()["commands"][0])
+        window._paint_undo_toast()
+        before = saved(path)
+        window.undo_clicked()
+        assert window.apply_running is False
+        assert saved(path) == before
+        assert window._undo is not None, "the guard consumed the pending undo"
+        window.form_cancel_clicked()
+        window._disarm_undo()
+        assert toast.winfo_manager() == ""
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_broken_settings_file_disables_duplicate(tmp_path, model, windows):
+    """F39 + rule 3: broken cards disable Duplicate exactly like Edit/Delete."""
+    folder = tmp_path / "broken"
+    folder.mkdir()
+    path = folder / "settings.json"
+    path.write_text(json.dumps({"commands": [
+        {"phrase": FIRST, "hotkey": "alt+c"},
+        {"phrase": FIRST, "hotkey": "ctrl+f1"},     # a phrase collision
+    ]}), encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert window.controller.editor_state()["errors"]
+        row = window.editor_rows[0]
+        assert row["duplicate"].cget("state") == "disabled"
+        assert row["edit"].cget("state") == "disabled"
+        before = path.read_text(encoding="utf-8")
+        row["duplicate"].invoke()
+        assert window.form_open is False, "a broken file opened the editor"
+        assert path.read_text(encoding="utf-8") == before
+    finally:
+        app_helpers.close_controller(controller)
diff --git a/ui_icons.py b/ui_icons.py
index cdf829f..e7b9833 100644
--- a/ui_icons.py
+++ b/ui_icons.py
@@ -34,8 +34,8 @@ UNITS = 24                       # the design's viewBox side
 STROKE = 1.8                     # the design's stroke-width
 SUPERSAMPLE = 4                  # 4x mask, LANCZOS downscale: clean round caps
 
-NAMES = ("pencil", "trash", "refresh", "chevron_right", "chevron_down",
-         "check", "close")
+NAMES = ("pencil", "trash", "copy", "refresh", "chevron_right",
+         "chevron_down", "check", "close")
 
 
 def _arc(cx, cy, radius, start_deg, end_deg, steps=32):
@@ -57,6 +57,18 @@ SHAPES = {
     "trash": ([(4, 7), (20, 7)],
               [(9, 7), (9, 4), (15, 4), (15, 7)],
               [(6, 7), (7, 20), (17, 20), (18, 7)]),
+    # The mockup's Duplicate icon (design/ui-v3-refine.html:306): the back
+    # sheet "M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3" and a
+    # rounded front square "rect x8 y8 w12 h12 rx2" (its corners sampled).
+    "copy": ([(16, 8), (16, 5)] + _arc(15, 5, 1, 0, -90, steps=8)
+             + [(5, 4)] + _arc(5, 5, 1, -90, -180, steps=8)
+             + [(4, 15)] + _arc(5, 15, 1, 180, 90, steps=8)
+             + [(8, 16)],
+             _arc(10, 10, 2, 180, 270, steps=8)
+             + _arc(18, 10, 2, 270, 360, steps=8)
+             + _arc(18, 18, 2, 0, 90, steps=8)
+             + _arc(10, 18, 2, 90, 180, steps=8)
+             + [(8, 10)]),
     # "M20 12a8 8 0 1 1-2.3-5.6M20 4v5h-5" -- the mockup's refresh icon.
     "refresh": (_arc(12, 12, 8, 0, 315.5), [(20, 4), (20, 9), (15, 9)]),
     # "M9 6l6 6-6 6" -- a closed disclosure's chevron.
diff --git a/window.py b/window.py
index ce15616..8d3bf00 100644
--- a/window.py
+++ b/window.py
@@ -248,6 +248,11 @@ URL_FIELD_LABEL = "URL"
 TEST_BUTTON = "Test"
 EDIT_BUTTON = "Edit"
 DELETE_BUTTON = "Delete"
+# v3-36 (F30/F39): the delete toast and the card's Duplicate action.
+UNDO_MS = 8000                    # how long a saved delete keeps its Undo
+UNDO_DELETED = "Deleted \u201c{phrase}\u201d"
+UNDO_BUTTON = "Undo"
+DUPLICATE_BUTTON = "Duplicate"
 # v3-35 (F18/F24): the design's plain card meta (design/ui-v3-refine.html:298).
 CARD_CONFIDENCE = "fires at {percent}%+"
 CARD_COOLDOWN = "{cooldown:g} s cooldown"
@@ -646,6 +651,15 @@ class StatusWindow:
         self._apply_flash_index = None
         self._flash_job = None
         self._flash_restore = None
+        # v3-36 (F30): a confirmed delete's Undo. `_apply_undo` is the delete
+        # THIS apply carried; `_undo` is the live (index, command) after the
+        # save succeeded, and `_undo_job` its `UNDO_MS` timer.
+        self._apply_undo = None
+        self._undo = None
+        self._undo_job = None
+        self.undo_toast = None
+        self.undo_label = None
+        self.undo_button = None
         self._mic_values = {}
         self._mic_key = None
         self._mic_notice = None
@@ -1352,6 +1366,33 @@ class StatusWindow:
                                      pady=(4, 0))
         self.editor_notice_label.grid_remove()         # v3-33: empty = no row
 
+        # v3-36 (F30): the delete toast (design .toast, ui-v3-refine.html:161).
+        # It is a child of the TAB, never of `editor_list`: a structural key
+        # change destroys every scroller child (`_render_editor`), and the
+        # toast must outlive the delete that causes one. Hidden while empty, so
+        # it reserves no row (v3-33 F11); `register_tree(self.root)` in _build
+        # in `_build` makes its Undo button Tab-reachable with the v3-34 ring.
+        self.undo_toast = ctk.CTkFrame(
+            tab, fg_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S)
+        self.undo_toast.grid(row=1, column=0, sticky="s", pady=(0, 18))
+        self.undo_label = ctk.CTkLabel(
+            self.undo_toast, text="", anchor="w",
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            text_color=ui_theme.WIN)     # the toast is the inverted TEXT fill
+        self.undo_label.grid(row=0, column=0, padx=(14, 14), pady=9)
+        self.undo_button = ctk.CTkButton(
+            self.undo_toast, text=UNDO_BUTTON, width=54, height=24,
+            corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
+            hover_color=(ui_theme.WIN[1], ui_theme.WIN[0]),
+            # On the inverted TEXT fill the accent must be inverted too: the
+            # plain ACCENT is 2.3:1 here, the reversed ACCENT_TEXT 5.18 (light)
+            # / 6.52 (dark).
+            text_color=(ui_theme.ACCENT_TEXT[1], ui_theme.ACCENT_TEXT[0]),
+            font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
+            command=self.undo_clicked)
+        self.undo_button.grid(row=0, column=1, padx=(0, 10), pady=6)
+        self.undo_toast.grid_remove()          # v3-33 F11: no dead row
+
         # The form's variables outlive the editor card: every rebuild restores
         # the fields from them, so a repaint never loses what was typed.
         self.phrase_var = tkinter.StringVar(master=self.root)
@@ -1895,6 +1936,7 @@ class StatusWindow:
         name = self._tab_name(value)
         self._stop_recording()           # leaving or re-entering disarms it too
         self._stop_pause_recording()
+        self._disarm_undo()             # v3-36: a tab change ends the Undo
         self.current_tab = name
         self._show_frame(name)
         if name == SETTINGS_TAB:
@@ -1999,6 +2041,7 @@ class StatusWindow:
         self._render_editor(state)
         self._render_microphone(state)
         self._update_form()
+        self._paint_undo_toast()
 
     def _paint_settings(self):
         """Paint the Settings tab from the loaded settings (main thread only)."""
@@ -2366,6 +2409,7 @@ class StatusWindow:
                  "action": action_badge, "test_button": None,
                  "test_error": None,
                  "switch": None, "status": None,
+                 "duplicate": None,
                  "confirm": None, "confirm_delete": None, "confirm_keep": None}
         # v3-35 (F18): the mockup's `.acts` row (design/ui-v3-refine.html:141)
         # -- the labelled action buttons sit UNDER the card's content, full
@@ -2399,7 +2443,7 @@ class StatusWindow:
         entry["status"] = status
         if self.pending_delete == index and not broken and not last_one:
             confirm_row = ctk.CTkFrame(actions_row, fg_color="transparent")
-            confirm_row.grid(row=0, column=0, columnspan=3, sticky="w")
+            confirm_row.grid(row=0, column=0, columnspan=4, sticky="w")
             entry["confirm"] = ctk.CTkLabel(confirm_row, text="Delete?",
                                             font=ui_theme.font(11),
                                             text_color=ui_theme.MUTED)
@@ -2434,6 +2478,15 @@ class StatusWindow:
                 text_color=ui_theme.MUTED, font=ui_theme.font(11),
                 command=lambda i=index: self.edit_command_clicked(i))
             entry["edit"].grid(row=0, column=1, sticky="e", padx=2)
+            # v3-36 (F39): a variant of this command without retyping it.
+            entry["duplicate"] = ctk.CTkButton(
+                actions_row, text=DUPLICATE_BUTTON, width=86, height=30,
+                image=self._icon_image("copy", ui_theme.MUTED),
+                compound="left", corner_radius=ui_theme.RADIUS_S,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.MUTED, font=ui_theme.font(11),
+                command=lambda i=index: self.duplicate_command_clicked(i))
+            entry["duplicate"].grid(row=0, column=2, sticky="e", padx=2)
             entry["delete"] = ctk.CTkButton(
                 actions_row, text=DELETE_BUTTON, width=70, height=30,
                 image=self._icon_image("trash", ui_theme.MUTED),
@@ -2444,7 +2497,7 @@ class StatusWindow:
                 text_color=ui_theme.MUTED,
                 font=ui_theme.font(11),
                 command=lambda i=index: self.delete_command_clicked(i))
-            entry["delete"].grid(row=0, column=2, sticky="e", padx=2)
+            entry["delete"].grid(row=0, column=3, sticky="e", padx=2)
             for sequence, active in (("<Enter>", True), ("<Leave>", False)):
                 entry["delete"].bind(
                     sequence,
@@ -2455,6 +2508,8 @@ class StatusWindow:
                 state="disabled" if broken else "normal")
             state = "disabled" if broken or last_one else "normal"
             entry["edit"].configure(state="disabled" if broken else "normal")
+            entry["duplicate"].configure(
+                state="disabled" if broken else "normal")
             entry["delete"].configure(state=state)
             if last_one:
                 entry["delete_reason"] = DELETE_LAST_REASON
@@ -3524,6 +3579,9 @@ class StatusWindow:
         # v3-34 (F4): a first command shows phrase + action only; a stored
         # command whose advanced values differ from the defaults opens them.
         self.more_open = self._hidden_fields_changed()
+        # v3-36 (F30): Undo never runs while an editor is open, so the toast
+        # goes with it: a visible control that does nothing is worse.
+        self._disarm_undo()
         self._paint_editor()
         self.check_model()
 
@@ -3621,6 +3679,60 @@ class StatusWindow:
         self.hotkey_mode = "record"
         self._open_form()
 
+    def duplicate_command_clicked(self, index):
+        """A card's Duplicate: a NEW editor prefilled with every other field.
+
+        The phrase and the aliases stay empty (v3-36, F39), so the form's own
+        validation forces a unique phrase and Save ADDS a second command
+        instead of replacing the source one. Nothing is written until Save.
+        """
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if (state["errors"] or self.apply_running or self.form_open
+                or self.recording):
+            return
+        if not 0 <= index < len(state["commands"]):
+            return
+        command = state["commands"][index]
+        self.editing_index = None
+        # The same honest notes Edit opens with: a stored 42 % is shown raised.
+        self._stored_confidence = command.min_confidence
+        self._stored_silence_delay = command.silence_delay_sec
+        self._editing_enabled = command.enabled
+        self._loading_form = True
+        try:
+            self.phrase_var.set("")
+            self.hotkey_var.set(command.hotkey)
+            self.confidence_var.set(min(1.0, max(0.5,
+                                                command.min_confidence)))
+            self.cooldown_var.set(f"{command.cooldown_sec:g}")
+            self.apps_var.set(", ".join(command.apps))
+            self.aliases_var.set("")
+            self.refire_on_silence_var.set(command.refire_on_silence)
+            self.silence_delay_var.set(f"{command.silence_delay_sec:g}")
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
+        finally:
+            self._loading_form = False
+        self.touched = {}
+        self.hotkey_mode = "record"
+        self._open_form()
+        try:
+            self.phrase_entry.focus_set()
+        except tkinter.TclError:
+            pass                    # a withdrawn root (tests) takes no focus
+
     def delete_command_clicked(self, index):
         """A card's Delete: ask inline in that card (never an OS dialog)."""
         self._assert_main_thread()
@@ -3629,6 +3741,7 @@ class StatusWindow:
             return
         if not 0 <= index < len(state["commands"]):
             return
+        self._disarm_undo()          # v3-36: a new delete ends the old Undo
         self.pending_delete = index
         self.apply_message = ""
         self.action_test_message = ""
@@ -3647,11 +3760,85 @@ class StatusWindow:
         state = self.controller.editor_state()
         if index is None or state["errors"] or self.apply_running:
             return
-        commands = [command for position, command in enumerate(state["commands"])
+        if not 0 <= index < len(state["commands"]):
+            return
+        # v3-36 (F30): the Command leaves the list WHOLE, and rides along with
+        # THIS apply, so the toast can only appear once the save succeeded.
+        command = state["commands"][index]
+        commands = [other for position, other in enumerate(state["commands"])
                     if position != index]
         if not commands:
             return                         # the list may never become empty
         self.pending_delete = None
+        self._start_apply(commands, state, undo_deleted=(index, command))
+
+    # ---- the delete toast's Undo (v3-36, F30) ----------------------------
+    def _paint_undo_toast(self):
+        """Show or hide the delete toast from the pending undo (idempotent)."""
+        self._assert_main_thread()
+        toast = self.undo_toast
+        if toast is None or not toast.winfo_exists():
+            return
+        pending = self._undo
+        if pending is None:
+            if self.undo_label.cget("text") != "":
+                self.undo_label.configure(text="")
+            if toast.winfo_manager() == "grid":
+                toast.grid_remove()
+            return
+        text = UNDO_DELETED.format(
+            phrase=self._ellipsis(pending[1].phrase, CARD_PHRASE_MAX))
+        if self.undo_label.cget("text") != text:
+            self.undo_label.configure(text=text)
+        if toast.winfo_manager() != "grid":
+            toast.grid()
+
+    def _disarm_undo(self):
+        """Drop the pending undo: its window closed, or another action came."""
+        self._assert_main_thread()
+        self._undo = None
+        if self._undo_job is not None:
+            try:
+                self.root.after_cancel(self._undo_job)
+            except Exception:              # noqa: BLE001 - the job already ran
+                pass
+            self._undo_job = None
+        self._paint_undo_toast()
+
+    def _arm_undo(self, index, command):
+        """A SAVED delete keeps its Command and position for `UNDO_MS`."""
+        self._assert_main_thread()
+        self._disarm_undo()
+        self._undo = (index, command)
+        self._undo_job = self.root.after(UNDO_MS, self._end_undo)
+        self._paint_undo_toast()
+
+    def _end_undo(self):
+        """The 8 s window closed: the toast goes and Undo does nothing."""
+        self._assert_main_thread()
+        self._undo_job = None
+        self._undo = None
+        self._paint_undo_toast()
+
+    def undo_clicked(self):
+        """The toast's Undo: put the SAME Command back at the SAME position."""
+        self._assert_main_thread()
+        if self._undo is None:
+            return
+        # An armed recorder owns every key and an open editor owns its draft:
+        # neither may be overwritten by a resurrected list.
+        if self.recording or self.form_open or self.apply_running:
+            return
+        state = self.controller.editor_state()
+        if state["errors"]:
+            return
+        index, command = self._undo
+        if command.phrase in {other.phrase for other in state["commands"]}:
+            self._disarm_undo()            # it is back already: nothing to add
+            return
+        commands = list(state["commands"])
+        commands.insert(min(index, len(commands)), command)
+        self._disarm_undo()            # ONE more write, then the toast goes
         self._start_apply(commands, state)
 
     def form_save_clicked(self):
@@ -4356,7 +4543,7 @@ class StatusWindow:
             self.app_picker_frame.grid_remove()
 
     def _start_apply(self, commands, state, mic_device=_KEEP_MIC, closes_form=True,
-                     enabled_only=False, flash_index=None):
+                     enabled_only=False, flash_index=None, undo_deleted=None):
         """Save + restart on a worker thread: stopping a run may take 2 s.
 
         mic_device: the picker's choice; omitted, the loaded setting is kept.
@@ -4368,6 +4555,10 @@ class StatusWindow:
         flash_index: the EDITED command (v3-31, F35): its card flashes ACCENT
         for `LAST_FLASH_MS` once the save succeeded; Add/Delete/card switches
         never pass one.
+        undo_deleted: the CONFIRMED delete's `(index, command)` (v3-36, F30):
+        `_finish_apply` arms the toast only when THIS save succeeded. It rides
+        with the apply like flash_index, so a failed delete leaves no stale
+        Undo behind for a later, unrelated save to pop up.
         """
         self._assert_main_thread()
         self._stop_recording()
@@ -4388,6 +4579,7 @@ class StatusWindow:
         self._apply_mic = mic_device is not _KEEP_MIC
         self._apply_enabled_only = enabled_only
         self._apply_flash_index = flash_index
+        self._apply_undo = undo_deleted
         self.apply_message = ""
         self._paint_editor()
         threading.Thread(target=self._apply_worker, args=(new_settings,),
@@ -4411,6 +4603,8 @@ class StatusWindow:
         self._apply_enabled_only = False
         flash_index = self._apply_flash_index
         self._apply_flash_index = None
+        undo_deleted = self._apply_undo
+        self._apply_undo = None
         self.apply_message = "" if ok else (message or "")
         if not ok and from_mic:
             # A refused pick reports in the Microphone card, never on the
@@ -4429,6 +4623,8 @@ class StatusWindow:
         self._paint_editor()
         if ok and flash_index is not None:
             self._flash_card(flash_index)
+        if ok and undo_deleted is not None:
+            self._arm_undo(*undo_deleted)
         self._dirty = True
 
     def _flash_card(self, index):
```

## Gate 1 decision (Architect)

APPROVE — solid plan within scope (`window.py`, `ui_icons.py`, `tests/test_v36_undo_duplicate.py`; `controller.py` not needed) and full-suite `TEST-CMD` covers the entire `window.py` + guard test radius.

Notes for the builder:
- Answer to Question for Architect: disarm and hide the undo toast in `_open_form()` (a dead Undo button while an editor is open is worse than hiding it), and still keep the defensive early-return guard in `undo_clicked()` for `self.recording or self.form_open or self.apply_running`.
- Tie the pending undo payload to the apply call (e.g. `_start_apply(..., undo_deleted=(index, command))` / `self._apply_undo`, matching `flash_index` / `_apply_flash_index`) and consume it in `_finish_apply`: only arm `self._undo` and schedule `UNDO_MS` when `ok and undo_deleted is not None`. Otherwise a failed delete leaves a stale `self._undo` that could pop a bogus toast on a later unrelated apply. Also clear `self._undo` and cancel the timer inside `undo_clicked()` before calling `_start_apply`.
- Toast button contrast: `ui_theme.ACCENT` (`#4c9eff`) on `ui_theme.TEXT` (`#e9ebf0` in dark mode) is ~2.3:1. Keep `ui_theme.py` untouched, and either use reversed `(ui_theme.ACCENT_TEXT[1], ui_theme.ACCENT_TEXT[0])` on the inverted `TEXT` toast, or style the toast with `fg_color=ui_theme.SURFACE_2`, `border_width=1`, `border_color=ui_theme.BORDER`, `text_color=ui_theme.TEXT`, and `ui_theme.ACCENT_TEXT` on the Undo button (passes WCAG AA in both themes).
- In `duplicate_command_clicked`, also copy `self._stored_silence_delay = command.silence_delay_sec` (matching `edit_command_clicked`), and bump `confirm_row` in `actions_row` to `columnspan=4` for the 4-button row.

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
- L75 Segoe UI has no icon glyphs (✎ 🗑 fall back to the colour emoji font): draw icons (PIL -> CTkImage). CTkButton.bind()
  fires once per part (canvas, _text_label, _image_label): hover/tooltips need a pointer-inside check. A new seam reached
  via a NEW constructor kwarg dies fail-before as TypeError, not an assertion: reach it with getattr + require(). (v3-35)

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