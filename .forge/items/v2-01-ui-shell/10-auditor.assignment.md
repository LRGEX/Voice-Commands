# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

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

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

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

ITEM: v2-01 UI shell — design tokens from design/ui-v2.html, the new header (status orb + master Listening switch), segmented tabs Activity / Commands / Settings, footer, Dark/Light/System theme saved in settings, and the approved logo as the window, tray and .exe icon
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html (user: "everything approved the logo and everything", ledger I13) + Roadmap v2.1 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The window (window.py, ~1090 lines) uses CustomTkinter defaults: a CTkTabview with "Status" and "Commands", dark mode
fixed at window.py:166, the default CTk window icon, and a plain-circle tray icon (tray.py:63 `icon_image`). The user
approved the v2 design (design/ui-v2.html) as the locked spec. This item builds its FRAME; the tab contents are
rebuilt in v2-02 (Activity), v2-03 (Commands), v2-04 (Settings).

DESIGN (binding; the HTML is the reference — read its CSS tokens and layout, ignore its "Prototype controls" panel):
1. `ui_theme.py` (new): the design tokens as CustomTkinter colour tuples `(light, dark)` taken from the HTML's `:root`
   and `:root.light` blocks (win, surface, surface-2, surface-3, border, text, muted, faint, accent, accent-2, ok,
   warn, bad), radii (10 / 7) and the font family "Segoe UI Variable Text" → "Segoe UI" fallback with the HTML sizes
   (base 13, h1 17, label 11 bold uppercase). One place; every widget reads from it.
2. Window: 480 × 660 logical, min size 440 × 560, resizable. Top to bottom (HTML `.header`, `.tabs`, `.body`,
   `.footer`):
   - header: status orb (42 px circle, tinted background + 14 px core in ok/warn/bad by state; a slow breathe animation
     while listening via `root.after`, ≤ 10 frames/s, stopped when hidden), title "Listening"/"Paused"/"Microphone
     problem", subtitle ("2 commands · <mic name>" / "Turn on to listen for your commands" / the error), and the MASTER
     Listening switch on the right (`controller.toggle()`, follows the real state, disabled on error — L23).
   - a `CTkSegmentedButton` "Activity | Commands (n) | Settings" that swaps three frames (replace the CTkTabview).
   - footer: "Offline · nothing leaves this PC" left, "Close hides to tray" right (11 px, faint).
3. Content moves (no behaviour change; v2-02..04 restyle them): today's Status content → Activity; today's commands
   editor → Commands; today's Microphone section + Start with Windows switch → Settings. Every existing behaviour and
   test keeps working (state which test lines changed and why; no assertion weakened).
4. Theme: settings.json gains `"theme": "dark" | "light" | "system"` (default "dark"; invalid → default + error, the
   settings.py pattern; old files without the key load as "dark"). Settings tab gets the Dark/Light/System segmented
   control; `ctk.set_appearance_mode(...)` applies it live and Save persists it through the existing serialised save
   (L32). Replace the fixed `set_appearance_mode("dark")` at window.py:166.
5. Logo (HTML `.titlebar .logo`): a rounded square in the status colour with a dark vertical pill in the centre.
   - `icons.py` (new): draws it with Pillow at any size and colour (no image files committed except the generated
     `.ico`); tray icon = the logo in the state colour (ok/warn/bad) replacing tray.py's circle; window icon via
     `iconbitmap`/`iconphoto` (cite the docs; CTk may override the icon after start — the investigator MEASURES when to
     set it); `build_exe.py` passes `--icon <generated .ico>` (multi-size 16/24/32/48/64/256, ok colour) so the .exe,
     the Start-menu shortcut and Apps & features show it; the installer's `UninstallDisplayIcon` already points at the
     exe.
6. Footer/header text uses `version.VERSION` nowhere yet (About is v2-04).

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn; real settings under tmp_path; all
lessons; test-only lock/quit-event names, L46):
- the header shows the right title/subtitle/orb colour for listening, paused, error, and the master switch follows the
  state after toggles from the switch, the tray and the controller (L19);
- the segmented control shows each frame; "Commands (n)" follows the command count after an editor Save;
- theme: default dark; Settings → Light applies `get_appearance_mode() == "Light"` and saves `"theme": "light"`;
  old settings without the key load as dark; an invalid value → dark + one error;
- logo: `icons.logo(size, colour)` returns an RGBA image whose centre pixel is the dark pill and whose corner pixel is
  transparent; the tray image per state uses the right colour; the generated `.ico` holds the 6 sizes;
- the breathe animation stops while the window is hidden (no `after` job pending) and runs ≤ 10 frames/s;
- all existing window/editor/mic/autostart tests pass (moved, not weakened);
- REGRESSION: the header-follows-state test (pre-fix has no header orb/switch).

MANUAL CHECK (builder): build the exe (`py -3 build_exe.py`) and run its `--self-test` (RESULT ok). No screenshots:
never show (deiconify) a window on the user's desktop (L27). The Architect checks the look after accept.

OUT OF SCOPE: the Activity/Commands/Settings tab CONTENT redesign (v2-02..04), level meter, hotkey recorder, sound
on trigger, the installer (except that it picks up the new exe icon automatically), recognition changes,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call (CTkSegmentedButton, set_appearance_mode, iconbitmap/iconphoto, PIL ImageDraw rounded_rectangle,
PyInstaller --icon); only the main thread touches Tk (L22); never show a window or dialog (L27); never touch the
user's real app, Run value, settings or install (L42, L46).

## Builder diff (a8300f1a914122470ee956645b8867573a4688fe..1a4952f2046acfd15198eb9923c36040220ad747)

```
diff --git a/tests/conftest.py b/tests/conftest.py
index 74f4551..801b595 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -299,3 +299,21 @@ def model():
     gitignored, so a worktree has none of its own: the main checkout is used).
     """
     return Model(str(model_path(MODEL_PATH)))
+
+
+@pytest.fixture(autouse=True, scope="session")
+def discard_the_temp_window_icon():
+    """Remove the one `.ico` temp folder a window writes per process (m3).
+
+    StatusWindow.close() discards it (Gate 1 note 4), but a test window built on
+    the shared root is torn down with app_helpers.discard_window(), so without
+    this each pytest process would leave one `vcv-icon-*` folder in %TEMP%.
+    Imported inside the fixture: a tree without icons.py must not fail to load.
+    """
+    yield
+    try:
+        import icons
+
+        icons.discard_window_icon()
+    except Exception:                       # noqa: BLE001 - cleanup is best effort
+        pass
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 7c13c60..361a97f 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -15,8 +15,12 @@ assertion (L18). The header test therefore fails there as
 """
 
 import json
+import os
+import subprocess
+import sys
 import threading
 import tkinter
+from pathlib import Path
 
 import pytest
 from PIL import Image
@@ -34,7 +38,10 @@ ADDED_PHRASE = "the weather is nice today"
 SHELL_API = ("header_title", "header_subtitle", "status_orb", "orb_core",
              "listening_switch", "tabs", "activity_tab", "commands_tab",
              "settings_tab", "theme_selector", "current_theme", "breathe_tick",
-             "_breathe_job")
+             "theme_notice_label", "_breathe_job")
+TOKEN_API = ("WIN", "SURFACE", "SURFACE_2", "SURFACE_3", "BORDER", "TEXT",
+             "MUTED", "ACCENT", "ACCENT_2", "RADIUS", "RADIUS_S",
+             "FONT_SUB")
 
 
 def write_settings(path, commands, **extra):
@@ -52,12 +59,22 @@ def require_shell(window):
     module = app_helpers.tray_module("window")
     for name in ("ACTIVITY_TAB", "COMMANDS_TAB", "SETTINGS_TAB",
                  "HEADER_PAUSED_HINT", "CORE_SIZE", "BREATHE_MS",
-                 "BREATHE_FRAMES", "BREATHE_MIN"):
+                 "BREATHE_FRAMES", "BREATHE_MIN", "THEME_NOT_SAVED",
+                 "THEME_BROKEN_SETTINGS"):
         if not hasattr(module, name):
             pytest.fail("the v2 header is not built yet", pytrace=False)
     return window
 
 
+def require_tokens():
+    """The design tokens, or a plain assertion on a tree without them."""
+    module = app_helpers.tray_module("ui_theme")
+    for name in TOKEN_API:
+        if not hasattr(module, name):
+            pytest.fail("the design tokens are not built yet", pytrace=False)
+    return module
+
+
 def drained(window, predicate, timeout=10.0):
     """Drain on the main thread until `predicate()` holds."""
     def check():
@@ -263,6 +280,70 @@ def test_the_segmented_tabs_swap_the_panels_and_count_the_commands(tmp_path, mod
         controller.exit()
 
 
+# ---- the design tokens on the real widget tree ----------------------------
+
+def test_the_segmented_control_starts_on_the_activity_segment(tmp_path, model,
+                                                             windows):
+    """Right after build one segment IS selected (audit M2).
+
+    MEASURED (customtkinter 6.0.0): a fresh CTkSegmentedButton has
+    `_current_value == ""` (ctk_segmented_button.py:60), so without an explicit
+    `set()` the Activity panel is shown with no segment highlighted at all.
+    """
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        assert window.tabs.get() == window_module.ACTIVITY_TAB
+        window.drain()
+        assert window.tabs.get() == window_module.ACTIVITY_TAB
+        assert window.activity_tab.grid_info() != {}
+    finally:
+        controller.exit()
+
+
+def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
+    """The approved palette IS what the chrome paints (audit M1, measured).
+
+    A green `ui_theme` module can coexist with a shell painted entirely by CTk's
+    defaults, so every token group the shell uses is read back from the real
+    widget: the root (--win), the tab rail/selected segment (.tabs + --radius),
+    the header title/.sub (--text/--muted + 12 px) and the footer rule
+    (--border).
+    """
+    tokens = require_tokens()
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller, own_root=True)     # --win is the root's fg_color
+    try:
+        require_shell(window)
+        window.drain()
+        assert window.root.cget("fg_color") == tokens.WIN
+        assert window.tabs.cget("fg_color") == tokens.SURFACE
+        assert window.tabs.cget("selected_color") == tokens.SURFACE_3
+        assert window.tabs.cget("selected_hover_color") == tokens.SURFACE_3
+        assert window.tabs.cget("unselected_color") == tokens.SURFACE
+        assert window.tabs.cget("unselected_hover_color") == tokens.SURFACE_2
+        assert window.tabs.cget("text_color") == tokens.MUTED
+        assert window.tabs.cget("corner_radius") == tokens.RADIUS
+        assert window.header_title.cget("text_color") == tokens.TEXT
+        assert window.header_subtitle.cget("text_color") == tokens.MUTED
+        assert window.header_subtitle.cget("font").cget("size") == tokens.FONT_SUB
+        assert window.listening_switch.cget("progress_color") == tokens.ACCENT
+        assert window.theme_selector.cget("fg_color") == tokens.SURFACE_2
+        assert window.theme_selector.cget("selected_color") == tokens.SURFACE_3
+        assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
+        assert window.mic_apply_button.cget("hover_color") == tokens.ACCENT_2
+        # the one-pixel footer rule carries --border
+        rules = [child for child in window.root.winfo_children()
+                 if child.cget("height") == 1]
+        assert [rule.cget("fg_color") for rule in rules] == [tokens.BORDER]
+    finally:
+        controller.exit()
+
+
 # ---- the theme ------------------------------------------------------------
 
 def test_the_theme_is_dark_by_default_and_light_is_applied_and_saved(tmp_path, model,
@@ -347,6 +428,35 @@ def test_old_settings_load_as_dark_and_an_invalid_theme_as_dark_plus_one_error(
     assert config.theme in settings.THEMES
 
 
+def test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported(tmp_path, model,
+                                                                   windows):
+    """A theme pick is never left applied when the file cannot take it (m4)."""
+    import customtkinter
+
+    window_module = app_helpers.tray_module("window")
+    path = tmp_path / "broken.json"
+    path.write_text("{ this is not json", encoding="utf-8")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        select_tab(window, 2)
+        window.theme_selector.set("Light", from_button_callback=True)
+
+        # back to the stored theme, with the reason on screen
+        assert window.current_theme == "dark"
+        assert customtkinter.get_appearance_mode() == "Dark"
+        assert window.theme_selector.get() == "Dark"
+        assert window.theme_notice_label.cget("text") == \
+            window_module.THEME_BROKEN_SETTINGS
+        # and nothing was written over the broken file
+        assert path.read_text(encoding="utf-8") == "{ this is not json"
+        assert window.apply_running is False
+    finally:
+        controller.exit()
+
+
 # ---- the logo -------------------------------------------------------------
 
 def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes(
@@ -385,7 +495,11 @@ def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes
 
 def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model,
                                                                  windows):
-    """The orb breathes <= 10 frames/s while visible+listening, then stops."""
+    """The orb breathes <= 10 frames/s while visible+listening, then stops.
+
+    The frame size is read from the WIDGET (`orb_core.cget("width")`), never from
+    the window's own counter: a no-op `_set_core_size` must fail here (audit m2).
+    """
     window_module = app_helpers.tray_module("window")
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
     controller = app_helpers.make_controller(path, model)
@@ -407,7 +521,7 @@ def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model
         window.request("refresh")
         window.drain()
         assert window._breathe_job is not None
-        assert window._breathe_size == window_module.CORE_SIZE
+        assert window.orb_core.cget("width") == window_module.CORE_SIZE
 
         sizes = []
         for _ in range(window_module.BREATHE_FRAMES // 2):
@@ -417,13 +531,14 @@ def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model
             # The replaced job is gone: `after info <id>` raises TclError.
             with pytest.raises(tkinter.TclError):
                 window.root.tk.call("after", "info", previous)
-            sizes.append(window._breathe_size)
+            sizes.append(window.orb_core.cget("width"))
         assert min(sizes) == round(window_module.CORE_SIZE * window_module.BREATHE_MIN)
+        assert max(sizes) == window_module.CORE_SIZE
 
         armed = window._breathe_job
         window.hide()                                    # close hides to tray
         assert window._breathe_job is None
-        assert window._breathe_size == window_module.CORE_SIZE
+        assert window.orb_core.cget("width") == window_module.CORE_SIZE
         jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
         assert armed not in jobs
 
@@ -431,3 +546,48 @@ def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model
         assert window._breathe_job is None
     finally:
         controller.exit()
+
+
+# ---- the generated window icon (Gate 1 note 4) ----------------------------
+
+def test_the_window_icon_is_written_once_and_its_temp_folder_is_discarded():
+    """The .ico lives in ONE temp folder per process and is removed on discard."""
+    icons = app_helpers.tray_module("icons")
+
+    first = icons.window_icon_path()
+    assert os.path.isfile(first)
+    assert icons.window_icon_path() == first          # written once, not per call
+    folder = os.path.dirname(first)
+    with Image.open(first) as handle:
+        assert handle.ico.sizes() == {(16, 16), (24, 24), (32, 32), (48, 48),
+                                      (64, 64), (256, 256)}
+
+    icons.discard_window_icon()
+    assert os.path.exists(folder) is False
+    assert icons.window_icon_path() != first          # a fresh one is drawn
+    icons.discard_window_icon()
+    icons.discard_window_icon()                       # a second discard is a no-op
+
+
+def test_the_font_family_is_not_frozen_before_a_root_exists():
+    """A `family()` call with no root must not cache the fallback (audit m6)."""
+    tokens = require_tokens()
+    repo = Path(__file__).resolve().parent.parent
+    script = ("import tkinter.font\n"
+              "import ui_theme\n"
+              "print(ui_theme.family())\n"
+              "import customtkinter\n"
+              "root = customtkinter.CTk()\n"
+              "installed = ui_theme.FONT_FAMILY.lower() in "
+              "{name.lower() for name in tkinter.font.families()}\n"
+              "print('installed' if installed else 'missing')\n"
+              "print(ui_theme.family())\n"
+              "root.destroy()\n")
+    result = subprocess.run([sys.executable, "-c", script], cwd=str(repo),
+                            capture_output=True, text=True, timeout=120)
+    assert result.returncode == 0, "the font-family check could not run"
+    lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
+    before, installed, after = lines
+    assert before == tokens.FONT_FALLBACK             # no root yet: the fallback
+    assert after == (tokens.FONT_FAMILY if installed == "installed"
+                     else tokens.FONT_FALLBACK)       # a root was seen: no stale cache
diff --git a/ui_theme.py b/ui_theme.py
index 6198028..7e590f8 100644
--- a/ui_theme.py
+++ b/ui_theme.py
@@ -11,7 +11,7 @@ surface colours, so the accents keep the dark values in both modes.
 
 Radii: `.window`/`.card`/`.tabs` use 10 px, `.input`/`.btn`/`.seg` 7 px.
 Type: `--font` is "Segoe UI Variable Text" with a "Segoe UI" fallback; body 13,
-`h1` 17, `.label` 11 bold uppercase.
+`h1` 17, `.sub` 12, `.label` 11 bold uppercase.
 
 The orb tints are `color-mix(in srgb, <state> 16%, transparent)` over the window
 colour, precomputed with the same arithmetic the browser does
@@ -52,6 +52,7 @@ FONT_FAMILY = "Segoe UI Variable Text"
 FONT_FALLBACK = "Segoe UI"
 FONT_BASE = 13
 FONT_H1 = 17
+FONT_SUB = 12
 FONT_LABEL = 11
 
 TOKENS = {"win": WIN, "surface": SURFACE, "surface-2": SURFACE_2,
@@ -62,25 +63,26 @@ TOKENS = {"win": WIN, "surface": SURFACE, "surface-2": SURFACE_2,
 _family = None
 
 
-def family():
+def family(root=None):
     """The design family when Tk can see it installed, else its fallback.
 
-    tkinter.font.families() needs a Tk root (it asks Tk for the list), so the
-    answer is cached for the process and read lazily -- at import time there may
-    be no root (window.py imports this before it creates one).
+    `tkinter.font.families(root)` asks Tk for the list, so it needs a live root
+    (tkinter.font.families calls tkinter._get_default_root and raises
+    RuntimeError when there is none --
+    https://docs.python.org/3/library/tkinter.font.html#tkinter.font.families).
+    window.py imports this before it creates a root, so a call that finds no root
+    answers with the fallback and caches NOTHING: a cached guess would pin the
+    fallback for the whole process even after a root exists.
     """
     global _family
-    if _family is None:
-        root = tkinter._default_root
-        installed = set()
-        if root is not None:
-            try:
-                installed = {name.lower()
-                             for name in tkinter.font.families(root)}
-            except tkinter.TclError:
-                installed = set()
-        _family = (FONT_FAMILY if FONT_FAMILY.lower() in installed
-                   else FONT_FALLBACK)
+    if _family is not None:
+        return _family
+    try:
+        installed = {name.lower() for name in tkinter.font.families(root)}
+    except (RuntimeError, tkinter.TclError):
+        return FONT_FALLBACK          # no root yet (or no font list): don't cache
+    _family = (FONT_FAMILY if FONT_FAMILY.lower() in installed
+               else FONT_FALLBACK)
     return _family
 
 
diff --git a/window.py b/window.py
index 7c305e7..6a9111f 100644
--- a/window.py
+++ b/window.py
@@ -146,6 +146,16 @@ CORE_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.WARN,
 # The Settings tab's theme control: label -> the stored value.
 THEME_VALUES = {"Dark": "dark", "Light": "light", "System": "system"}
 THEME_LABELS = {value: label for label, value in THEME_VALUES.items()}
+# A theme pick is applied live and saved through the serialised apply (L32); when
+# it cannot be saved the live mode is put back and the reason is shown, so the
+# window never claims a theme the file does not hold (audit m4).
+THEME_NOT_SAVED = "the theme was not saved"
+THEME_BROKEN_SETTINGS = ("the theme was not saved: settings.json could not be "
+                         "loaded, so nothing may be written over it")
+THEME_SAVE_RUNNING = ("the theme was not saved: a save is already running, so "
+                      "pick it again in a moment")
+THEME_NOT_LOADED = ("the theme was not saved: the settings are still loading, "
+                    "so pick it again in a moment")
 NO_COMMANDS = "No commands loaded yet \u2014 turn Listening on"
 NOTHING_YET = "nothing yet"
 
@@ -218,11 +228,14 @@ class StatusWindow:
         self._breathe_job = None
         self._breathe_step = 0
         self._breathe_size = CORE_SIZE
+        self._theme_loaded = False      # the loaded theme was adopted once
+        self.theme_message = ""         # a theme pick that could not be saved
         # The appearance mode must be set before a CTk root exists (CTk reads it
         # when it builds); the saved one follows on the first render that sees
         # the loaded settings.
         ctk.set_appearance_mode(self.current_theme)
-        self.root = ctk.CTk() if root is None else root
+        # The design's --win is the CTk root's fg_color (ui-v2.html:12).
+        self.root = ctk.CTk(fg_color=ui_theme.WIN) if root is None else root
         self.root.title(TITLE)
         self.root.geometry(GEOMETRY)
         self.root.minsize(*MIN_SIZE)
@@ -384,29 +397,56 @@ class StatusWindow:
                                      fg_color=CORE_COLOURS[STATE_PAUSED])
         self.orb_core.grid(row=0, column=0)
         self.header_title = ctk.CTkLabel(header, text=TITLE_PAUSED, anchor="w",
-                                         font=ui_theme.font(ui_theme.FONT_H1, "bold"))
+                                         font=ui_theme.font(ui_theme.FONT_H1, "bold"),
+                                         text_color=ui_theme.TEXT)
         self.header_title.grid(row=0, column=1, sticky="w")
         self.header_subtitle = ctk.CTkLabel(header, text="", anchor="w",
                                             justify="left", wraplength=300,
+                                            font=ui_theme.font(ui_theme.FONT_SUB),
                                             text_color=ui_theme.MUTED)
         self.header_subtitle.grid(row=1, column=1, sticky="w")
+        # The design's .switch: 44 x 24, surface-3 rail when off, accent when on.
         self.listening_switch = ctk.CTkSwitch(header, text="",
+                                              width=44, switch_width=44,
+                                              switch_height=24, corner_radius=12,
+                                              fg_color=ui_theme.SURFACE_3,
+                                              progress_color=ui_theme.ACCENT,
+                                              button_color="#ffffff",
+                                              button_hover_color="#ffffff",
                                               command=self._on_switch)
         self.listening_switch.grid(row=0, column=2, rowspan=2, sticky="e")
 
     def _build_tabs(self, parent):
-        """The segmented control that swaps the three body frames."""
+        """The segmented control that swaps the three body frames (design .tabs).
+
+        MEASURED (customtkinter 6.0.0): a new CTkSegmentedButton has
+        `_current_value == ""` (ctk_segmented_button.py:60) and nothing is drawn
+        selected until a `set()`, so the start tab is selected here explicitly.
+        """
         self._assert_main_thread()
         self.tabs = ctk.CTkSegmentedButton(
             parent,
             values=[ACTIVITY_TAB, self._commands_label(0), SETTINGS_TAB],
-            command=self._on_tab_changed)
+            command=self._on_tab_changed,
+            font=ui_theme.font(),
+            corner_radius=ui_theme.RADIUS,
+            fg_color=ui_theme.SURFACE,               # the rail behind the segments
+            selected_color=ui_theme.SURFACE_3,
+            selected_hover_color=ui_theme.SURFACE_3,
+            unselected_color=ui_theme.SURFACE,
+            unselected_hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.MUTED)
         self.tabs.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
+        self.tabs.set(ACTIVITY_TAB)
 
     def _build_footer(self, parent):
         self._assert_main_thread()
+        # The design's .footer has border-top: 1px solid var(--border); a Tk frame
+        # has no per-side border, so the rule is its own one-pixel frame.
+        ctk.CTkFrame(parent, height=1, corner_radius=0,
+                     fg_color=ui_theme.BORDER).grid(row=3, column=0, sticky="ew")
         footer = ctk.CTkFrame(parent, fg_color="transparent")
-        footer.grid(row=3, column=0, sticky="ew", padx=18, pady=(6, 10))
+        footer.grid(row=4, column=0, sticky="ew", padx=18, pady=(6, 10))
         footer.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(footer, text=FOOTER_OFFLINE, anchor="w",
                      font=ui_theme.font(ui_theme.FONT_LABEL),
@@ -588,10 +628,16 @@ class StatusWindow:
                                           width=250, dynamic_resizing=False)
         self.mic_menu.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 4))
         self.mic_refresh_button = ctk.CTkButton(
-            microphone, text="Refresh", width=70, fg_color="transparent",
-            border_width=1, command=self.refresh_microphones_clicked)
+            microphone, text="Refresh", width=70, fg_color=ui_theme.SURFACE_2,
+            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            corner_radius=ui_theme.RADIUS_S, border_width=0,
+            command=self.refresh_microphones_clicked)
         self.mic_refresh_button.grid(row=1, column=2, padx=(4, 0))
         self.mic_apply_button = ctk.CTkButton(microphone, text="Apply", width=70,
+                                             fg_color=ui_theme.ACCENT,
+                                             hover_color=ui_theme.ACCENT_2,
+                                             text_color="#ffffff",
+                                             corner_radius=ui_theme.RADIUS_S,
                                              command=self.mic_apply_clicked)
         self.mic_apply_button.grid(row=2, column=0, sticky="w")
         self.mic_notice_label = ctk.CTkLabel(microphone, text="", anchor="w",
@@ -625,10 +671,22 @@ class StatusWindow:
                      font=ui_theme.font(12, "bold")).grid(
             row=0, column=0, sticky="ew")
         self.theme_selector = ctk.CTkSegmentedButton(
-            appearance, values=list(THEME_VALUES), command=self._on_theme_selected)
+            appearance, values=list(THEME_VALUES), command=self._on_theme_selected,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            corner_radius=ui_theme.RADIUS_S,
+            fg_color=ui_theme.SURFACE_2,             # the design's .seg rail
+            selected_color=ui_theme.SURFACE_3,
+            selected_hover_color=ui_theme.SURFACE_3,
+            unselected_color=ui_theme.SURFACE_2,
+            unselected_hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.MUTED)
         self.theme_selector.grid(row=1, column=0, sticky="w", pady=(4, 0))
         self.theme_selector.set(THEME_LABELS.get(self.current_theme,
                                                  THEME_LABELS[settings.DEFAULT_THEME]))
+        self.theme_notice_label = ctk.CTkLabel(appearance, text="", anchor="w",
+                                               justify="left", wraplength=380,
+                                               text_color=MUTED)
+        self.theme_notice_label.grid(row=2, column=0, sticky="ew", pady=(4, 0))
 
     def _form_message_label(self, row):
         label = ctk.CTkLabel(self.form_frame, text="", anchor="w", justify="left",
@@ -1183,13 +1241,23 @@ class StatusWindow:
         self._sync_breathe()
 
     def _render_theme(self):
-        """Adopt the loaded settings' theme (never while a save is in flight)."""
+        """Adopt the loaded settings' theme once; a LOST save reverts with a why.
+
+        The first adoption (the saved theme arrives with the loaded settings) is
+        silent; a change the file does not hold is never left applied without a
+        message, which is what the audit's m4 measured.
+        """
         self._assert_main_thread()
         if self.apply_running:
             return
         theme = self.controller.theme
-        if theme is not None and theme != self.current_theme:
+        if theme is None:
+            return
+        if theme != self.current_theme:
             self.apply_theme(theme)
+            if self._theme_loaded:
+                self._render_theme_message(THEME_NOT_SAVED)
+        self._theme_loaded = True
 
     def _render_header(self, snapshot):
         """The v2 header: orb (tint + core), title and subtitle (design .header)."""
@@ -1399,19 +1467,42 @@ class StatusWindow:
 
     # ---- the appearance (v2-01) -------------------------------------------
     def _on_theme_selected(self, value):
-        """The Settings tab's Dark/Light/System control: apply live, then save."""
+        """The Settings tab's Dark/Light/System control: apply live, then save.
+
+        A pick that cannot be saved is put back to the stored theme with the
+        reason shown: the appearance never claims more than the file holds
+        (audit m4).
+        """
         self._assert_main_thread()
         theme = THEME_VALUES.get(value, settings.DEFAULT_THEME)
         self.apply_theme(theme)
         self.controller.ensure_editor_ready()   # the commands a save must keep
         state = self.controller.editor_state()
-        if state["errors"] or self.apply_running or not state["commands"]:
-            # Never save over a broken file (the settings.py rule); the live
-            # mode still changed, so the user sees what they picked.
+        if state["errors"]:
+            reason = THEME_BROKEN_SETTINGS
+        elif self.apply_running:
+            reason = THEME_SAVE_RUNNING
+        elif not state["commands"]:
+            reason = THEME_NOT_LOADED
+        else:
+            reason = None
+        if reason is not None:
+            # Never save over a broken file (the settings.py rule) and never
+            # interleave a second save (L32): go back to what the file holds.
+            self.apply_theme(self.controller.theme or settings.DEFAULT_THEME)
+            self._render_theme_message(reason)
             return
+        self._render_theme_message("")
         self._start_apply(list(state["commands"]), dict(state, theme=theme),
                           closes_form=False)
 
+    def _render_theme_message(self, message):
+        self._assert_main_thread()
+        if self.theme_message == message:
+            return
+        self.theme_message = message
+        self.theme_notice_label.configure(text=message)
+
     def apply_theme(self, theme):
         """Apply an appearance mode now; the widgets read tuple colours.
```

## Gate 1 decision (Architect)

APPROVE — disable the master switch on error as designed; the plan matches the item scope.
Notes for the Builder:
1. Switch on error: disable it as item.md says. The tray Listening item stays the retry path until v2-02 adds "Try again". No user sees the build between v2-01 and v2-02, because the install happens after v2-04. Pin it with a test: in the error state the switch is disabled, and a later recovery from the tray enables it again and it follows the state (L19, L23).
2. Theme persistence: `_start_apply` passes `theme=state["theme"]`. Add a test: set the theme to Light, save an edited command, reload settings.json, and assert `"theme": "light"` is still there. The listener restart on a theme Save is accepted.
3. Tray test change: replace the centre-pixel sample in `tests/test_tray.py` with the badge point `(size//2, size//8)`. Keep the assert that the 3 states give 3 different colours. List every changed test line and the reason in the result.
4. Window .ico: write it once per process to a unique temp path. Delete it on Exit if you can, and ignore a failed delete. Never write it beside the exe or into the repo.
5. Breathe: the tick is a plain method that re-arms only while the window is visible and listening, at an interval of 100 ms or more. Tests assert that the job id is cancelled; they do not assert that `after info` is empty (measured trap 4).

Recommendation: start the Builder on this plan.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `08-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L37 Audio on this PC: only MME (and DirectSound) accept 16000 Hz/1 ch/int16; WASAPI and WDM-KS refuse. MME cuts
  device names to 31 chars; one mic appears on 4 host APIs, so look names up on MME only. `import sounddevice` costs
  ~237 ms (Pa_Initialize) — never import it lazily in a Tk callback. Hot-plug needs `sd._terminate()`+`_initialize()`
  with no open stream. (v1-01b)
- L38 A new or OPTIONAL key in an event schema is traced through EVERY consumer (grep `event[`): the phrase-less mic
  warning crashed `discord_clip_voice.py`. Use `event.get(...)`. (v1-01b auditors)
- L39 When a gate names an ORDER (stop → re-init → read → restart), record the state AT the guarded call and count the
  API calls; mutate each clause in a temp worktree before accepting. (v1-01b auditors)
- L40 PyInstaller 6 onedir: `--add-data` lands in `_internal/`, never beside the .exe (the model is copied post-build).
  `--collect-all vosk` pulls tqdm → pandas/scipy (267 MB): exclude them (177 MB with the model). A `--windowed` exe has
  `sys.stdout = None`: the self-test's evidence is its `--report` file. Build: `py -3 build_exe.py` (~30 s). (v1-02)
- L41 A test subprocess with `APPDATA` pointed at tmp loses the `--user` site-packages: add
  `PYTHONPATH=site.getusersitepackages()`. A self-test needs a deliberately broken input test (exit 1). (v1-02)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L43 An "at app start" behaviour is pinned at its real `app.main()` call site. `dist/` is not evidence of a fresh
  build: check the exe's mtime against the change. (v1-03 auditors)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L45 Inno Setup: run ISCC with `MSYS2_ARG_CONV_EXCL='*'` from Git Bash; `/D` values cannot hold spaces (build
  multi-flag strings inside the .iss); AppId needs `{{GUID}` in both `#define` and `/D`. `ValueType: none` +
  `uninsdeletevalue` deletes exactly one Run value. The uninstaller deletes itself ~0.6 s after it returns: poll.
  Setup over the 179 MB dist = 62 MB, ~47 s. (v2-00)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)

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