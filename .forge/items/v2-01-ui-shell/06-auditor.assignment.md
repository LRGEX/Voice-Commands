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

## Builder diff (cc6752ed19e69ff2068ada67ec42322a75d8f268..a8300f1a914122470ee956645b8867573a4688fe)

```
diff --git a/BUILD.md b/BUILD.md
index bc08dc8..c38f5aa 100644
--- a/BUILD.md
+++ b/BUILD.md
@@ -35,6 +35,10 @@ dist\VoiceCommands\vosk-model-small-en-us-0.15\   a COPY of the model
 build\                                        PyInstaller's working files
 ```
 
+The .exe's icon (also the window and tray logo) is drawn at build time by
+`icons.py` into the work folder and passed to PyInstaller with `--icon`; no image
+file is kept in the repo.
+
 `build\` and `dist\` are gitignored. The build copies the source model folder and
 never changes it.
 
@@ -54,7 +58,7 @@ dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.
 Exit code 0 means every check passed. The report lists one line per check:
 
 ```
-OK imports -- 10 modules
+OK imports -- 12 modules
 OK settings -- C:\Users\...\settings.json (1 command(s))
 OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
 OK grammar -- 1 phrase(s) + [unk]
diff --git a/build_exe.py b/build_exe.py
index 77f23e2..32c4afd 100644
--- a/build_exe.py
+++ b/build_exe.py
@@ -23,6 +23,11 @@ https://pyinstaller.org/en/stable/usage.html):
                  (#cmdoption-onedir); one-file mode is not used here
   --windowed     no console window on Windows (#cmdoption-windowed)
   --name         name of the program and its folder (#cmdoption-name)
+  --icon         the executable's icon, a Windows .ico (#cmdoption-icon); it is
+                 drawn by icons.py into the work folder at build time (the same
+                 logo the tray and the window show), so the .exe, the Start-menu
+                 shortcut and Apps & features show it -- the installer's
+                 UninstallDisplayIcon already points at the .exe
   --collect-all  collect a package's submodules, data AND binaries; vosk's native
                  DLLs (libvosk.dll, libstdc++-6.dll, libgcc_s_seh-1.dll,
                  libwinpthread-1.dll) live in its package folder and are loaded
@@ -53,6 +58,7 @@ import shutil
 import subprocess
 import sys
 
+import icons
 from settings import MODEL_PATH as MODEL_DIR
 
 REPO = os.path.dirname(os.path.abspath(__file__))
@@ -78,10 +84,13 @@ def build(dist=None, work=None, spec=None, model=None, entry=None):
     if not os.path.isdir(model):
         raise SystemExit(f"the model folder is missing: {model}")
     os.makedirs(spec, exist_ok=True)
+    os.makedirs(work, exist_ok=True)      # the icon is written there before PyInstaller
+    icon = icons.write_ico(os.path.join(work, NAME + ".ico"))
 
     command = [sys.executable, "-m", "PyInstaller",
                "--noconfirm", "--clean",
                "--onedir", "--windowed", "--name", NAME,
+               "--icon", icon,
                "--collect-all", "vosk",
                "--distpath", dist, "--workpath", work, "--specpath", spec]
     for module in EXCLUDES:
diff --git a/controller.py b/controller.py
index 4fe2c7b..af7e57f 100644
--- a/controller.py
+++ b/controller.py
@@ -394,6 +394,18 @@ class AppController:
         if not failed:
             self._start_model_load(model_path)
 
+    @property
+    def theme(self):
+        """The loaded settings' theme, or None before any settings were read.
+
+        The window must not resolve the settings path itself (the tests forbid
+        the real %APPDATA% path, and reading it on the Tk thread is the wrong
+        place anyway): the theme arrives with the settings the controller loads.
+        """
+        with self._run_lock:
+            config = self.settings
+        return None if config is None else config.theme
+
     def editor_state(self):
         """A COPY of the loaded settings for the editor; safe from any thread."""
         with self._run_lock:
@@ -401,10 +413,11 @@ class AppController:
             errors = tuple(self.settings_errors)
         if config is None:
             return {"commands": (), "errors": errors, "version": None,
-                    "mic_device": None, "model_path": None}
+                    "mic_device": None, "model_path": None,
+                    "theme": settings.DEFAULT_THEME}
         return {"commands": tuple(config.commands), "errors": errors,
                 "version": config.version, "mic_device": config.mic_device,
-                "model_path": config.model_path}
+                "model_path": config.model_path, "theme": config.theme}
 
     def _start_model_load(self, model_path):
         """Start the ONE `vcv-model` load for `model_path`; returns at once.
diff --git a/icons.py b/icons.py
new file mode 100644
index 0000000..ab723ca
--- /dev/null
+++ b/icons.py
@@ -0,0 +1,93 @@
+"""
+The v2 logo, drawn with Pillow -- the window icon, the tray icon and the .exe icon.
+
+The design (design/ui-v2.html, `.titlebar .logo`): a rounded square in the status
+colour with a dark vertical pill in the centre -- 14x14 px, radius 4, pill 4x7.
+Scaled: radius = size*4/14, pill = size*4/14 wide and size*7/14 high, pill radius
+size*2/14. No image file is committed: every icon is drawn here, and the one file
+that must exist on disk (the .ico for the window and the frozen .exe) is written
+into the OS temp dir at runtime (Gate 1 note 4: once per process, never beside the
+.exe nor in the repo).
+
+Pillow API used (installed pillow 12.3.0):
+  Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
+  ImageDraw.rounded_rectangle
+      -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
+  Image.save(..., format="ICO", sizes=[...])
+      -- https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#ico
+      MEASURED (pillow 12.3.0): the writer drops any `sizes` entry LARGER than
+      the source image, so the .ico is always drawn at 256 px -- a 64 px source
+      saved with all six sizes reads back five.
+"""
+
+import os
+import shutil
+import tempfile
+
+from PIL import Image, ImageColor, ImageDraw
+
+PILL = "#15171c"                  # the design's dark window colour, as drawn
+OK = "#35c97a"                    # the .exe / window icon uses the ok token
+ICO_SIZES = (16, 24, 32, 48, 64, 256)
+
+_icon_path = None
+
+
+def _rgba(colour):
+    """A Pillow colour (hex string or 3/4-tuple) as an opaque RGBA 4-tuple."""
+    if isinstance(colour, str):
+        red, green, blue = ImageColor.getrgb(colour)
+        return (red, green, blue, 255)
+    if len(colour) == 3:
+        return (*colour, 255)
+    return tuple(colour)
+
+
+def logo(size, colour):
+    """The logo at `size` px in `colour`: RGBA, rounded square + dark pill."""
+    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
+    draw = ImageDraw.Draw(image)
+    badge = _rgba(colour)
+    radius = size * 4 / 14
+    draw.rounded_rectangle((0, 0, size - 1, size - 1), radius=radius, fill=badge)
+    width = size * 4 / 14
+    height = size * 7 / 14
+    left = (size - width) / 2
+    top = (size - height) / 2
+    draw.rounded_rectangle((left, top, left + width - 1, top + height - 1),
+                           radius=size * 2 / 14, fill=_rgba(PILL))
+    return image
+
+
+def write_ico(path, colour=OK, sizes=ICO_SIZES):
+    """Write the multi-size .ico (drawn at 256 px so every size is kept)."""
+    image = logo(max(sizes), colour)
+    image.save(os.fspath(path), format="ICO", sizes=[(size, size) for size in sizes])
+    return os.fspath(path)
+
+
+def window_icon_path():
+    """The generated .ico for this process, written once into the OS temp dir.
+
+    `root.iconbitmap(path)` is the only route that sticks: CTk.__init__ schedules
+    `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) which replaces the
+    window icon unless `_iconbitmap_method_called` is set -- MEASURED: iconphoto
+    leaves that flag False, iconbitmap sets it (ctk_tk.py:62, 240-247).
+    """
+    global _icon_path
+    if _icon_path is None or not os.path.exists(_icon_path):
+        folder = tempfile.mkdtemp(prefix="vcv-icon-")
+        _icon_path = write_ico(os.path.join(folder, "voice-commands.ico"))
+    return _icon_path
+
+
+def discard_window_icon():
+    """Remove the generated temp folder on Exit; a failed delete is ignored."""
+    global _icon_path
+    path, _icon_path = _icon_path, None
+    if path is None:
+        return
+    try:
+        shutil.rmtree(os.path.dirname(path))
+    except OSError:
+        pass
diff --git a/self_test.py b/self_test.py
index 38847af..94c77f6 100644
--- a/self_test.py
+++ b/self_test.py
@@ -60,7 +60,7 @@ def _check_imports():
 
     names = ("listener", "settings", "controller", "tray", "window",
              "instance_lock", "autostart", "keyboard", "quit_request",
-             "version")
+             "version", "icons", "ui_theme")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
diff --git a/settings.py b/settings.py
index b7c337d..7b2fb93 100644
--- a/settings.py
+++ b/settings.py
@@ -32,6 +32,11 @@ from listener import (COOLDOWN_SEC, HOTKEY, MIC_DEVICE, MIN_CONFIDENCE,
                       MODEL_PATH, PHRASE, Command, default_commands)
 
 DEFAULT_VERSION = 1
+# The window's appearance (v2-01). CustomTkinter stores a mode, and
+# get_appearance_mode() only ever reports "Light"/"Dark" (customtkinter
+# __init__.py:60-65), so "system" is remembered here and resolved by Tk.
+THEMES = ("dark", "light", "system")
+DEFAULT_THEME = "dark"
 SETTINGS_FOLDER = "VoiceCommands"
 SETTINGS_FILE = "settings.json"
 # lowercase letters, single spaces, apostrophes; anchored by fullmatch below.
@@ -47,6 +52,7 @@ class Settings:
     version: int = DEFAULT_VERSION
     mic_device: int | str | None = MIC_DEVICE
     model_path: str = MODEL_PATH
+    theme: str = DEFAULT_THEME
 
 
 def default_path():
@@ -96,6 +102,13 @@ def _cooldown_problem(value):
     return None
 
 
+def _theme_problem(value):
+    """One rule: a stored theme is one of THEMES (anything else -> default)."""
+    if value in THEMES:
+        return None
+    return f"must be one of {', '.join(THEMES)}, using the default"
+
+
 def _mic_problem(value):
     """The one mic_device rule: null, an index >= 0, or a device name.
 
@@ -206,7 +219,13 @@ def load(path=None):
                         # unknown keys are ignored; version is kept as stored.
                         version=data.get("version", DEFAULT_VERSION),
                         mic_device=data.get("mic_device", MIC_DEVICE),
-                        model_path=data.get("model_path", MODEL_PATH))
+                        model_path=data.get("model_path", MODEL_PATH),
+                        # an old file without the key loads as the default (v2-01)
+                        theme=data.get("theme", DEFAULT_THEME))
+    theme_problem = _theme_problem(settings.theme)
+    if theme_problem is not None:
+        errors.append(f"theme {theme_problem}")
+        settings.theme = DEFAULT_THEME
     mic_problem = _mic_problem(settings.mic_device)
     if mic_problem is not None:
         errors.append(f"mic_device {mic_problem}, using the default")
@@ -244,5 +263,6 @@ def _as_dict(settings):
         "version": settings.version,
         "mic_device": settings.mic_device,
         "model_path": settings.model_path,
+        "theme": settings.theme,
         "commands": [dataclasses.asdict(command) for command in settings.commands],
     }
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index 61b1665..d1e9910 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -18,10 +18,10 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
 PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "controller.py",
                    "listener.py", "settings.py", "instance_lock.py", "autostart.py",
-                   "quit_request.py", "version.py"]
-LOCAL_MODULES = {"app", "autostart", "controller", "instance_lock", "listener",
-                 "model_locator", "quit_request", "self_test", "settings", "tray",
-                 "version", "window"}
+                   "quit_request.py", "version.py", "icons.py", "ui_theme.py"]
+LOCAL_MODULES = {"app", "autostart", "controller", "icons", "instance_lock",
+                 "listener", "model_locator", "quit_request", "self_test",
+                 "settings", "tray", "ui_theme", "version", "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_tray.py b/tests/test_tray.py
index 2a622a5..bc18530 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -30,18 +30,23 @@ def tray(controller):
 
 
 def test_images_are_64_square_and_differ_per_state():
-    """Green, grey and red at the centre -- the icon says which state it is in."""
-    centres = {}
+    """Green, amber and red on the logo's badge -- the icon says its state.
+
+    The v2 logo (icons.py) keeps the centre for the dark pill in every state, so
+    the state colour is sampled at the badge point (size//2, size//8), inside the
+    rounded square and above the pill.
+    """
+    colours = {}
     for state in ("listening", "paused", "error"):
         image = IMAGES[state]
         assert image.size == (tray_module.ICON_SIZE, tray_module.ICON_SIZE)
         assert image.mode == "RGBA"
-        centres[state] = image.getpixel((tray_module.ICON_SIZE // 2,
-                                         tray_module.ICON_SIZE // 2))
+        colours[state] = image.getpixel((tray_module.ICON_SIZE // 2,
+                                         tray_module.ICON_SIZE // 8))
 
-    assert len(set(centres.values())) == 3
-    assert centres["listening"][1] > centres["listening"][0]      # green dominates
-    assert centres["error"][0] > centres["error"][1]              # red dominates
+    assert len(set(colours.values())) == 3
+    assert colours["listening"][1] > colours["listening"][0]      # green dominates
+    assert colours["error"][0] > colours["error"][1]              # red dominates
 
 
 def test_menu_has_status_listening_autostart_open_and_exit(tray, controller):
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
new file mode 100644
index 0000000..7c13c60
--- /dev/null
+++ b/tests/test_ui_shell.py
@@ -0,0 +1,433 @@
+"""The v2 UI shell (v2-01): header, segmented tabs, theme, logo and breathe.
+
+Real CustomTkinter on the pytest main thread, with the root WITHDRAWN before it
+is ever mapped: no test here calls `deiconify()` / `show()` (L27), so nothing
+reaches the user's screen. The panels are selected the way a click selects them
+(`CTkSegmentedButton.set(value, from_button_callback=True)`, measured in
+customtkinter 6.0.0: only that flag runs the command), and the theme is read back
+from the real settings file under tmp_path.
+
+The modules this item ADDS (`ui_theme`, `icons`) are imported through
+`app_helpers.tray_module`, never at module level: the runner copies this file onto
+the pre-fix tree, where a module-level import would be a load error instead of an
+assertion (L18). The header test therefore fails there as
+"the v2 header is not built yet".
+"""
+
+import json
+import threading
+import tkinter
+
+import pytest
+from PIL import Image
+
+import app_helpers
+import editor_helpers
+
+PHRASE = "discord clip that"
+ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+BAD_COMMAND = [{"phrase": "zorbnic clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+ADDED_PHRASE = "the weather is nice today"
+# Everything a pre-fix window does not have: the v2 shell itself.
+SHELL_API = ("header_title", "header_subtitle", "status_orb", "orb_core",
+             "listening_switch", "tabs", "activity_tab", "commands_tab",
+             "settings_tab", "theme_selector", "current_theme", "breathe_tick",
+             "_breathe_job")
+
+
+def write_settings(path, commands, **extra):
+    data = {"commands": commands}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def require_shell(window):
+    """The window with the v2 header, or a plain assertion (never a load error)."""
+    for name in SHELL_API:
+        if not hasattr(window, name):
+            pytest.fail("the v2 header is not built yet", pytrace=False)
+    module = app_helpers.tray_module("window")
+    for name in ("ACTIVITY_TAB", "COMMANDS_TAB", "SETTINGS_TAB",
+                 "HEADER_PAUSED_HINT", "CORE_SIZE", "BREATHE_MS",
+                 "BREATHE_FRAMES", "BREATHE_MIN"):
+        if not hasattr(module, name):
+            pytest.fail("the v2 header is not built yet", pytrace=False)
+    return window
+
+
+def drained(window, predicate, timeout=10.0):
+    """Drain on the main thread until `predicate()` holds."""
+    def check():
+        window.drain()
+        return predicate()
+
+    return app_helpers.wait_until(check, timeout=timeout, step=0.02)
+
+
+def select_tab(window, index):
+    """Click a segment the way a real click does (measured: the flag runs it)."""
+    window.tabs.set(window.tabs.cget("values")[index], from_button_callback=True)
+    return window
+
+
+@pytest.fixture(scope="session")
+def shared_root():
+    """ONE CTk root for this module: never mapped, destroyed with the session."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(shared_root):
+    made = []
+
+    def build(made_controller, own_root=False, **kwargs):
+        window = app_helpers.make_window(
+            made_controller, root=None if own_root else shared_root, **kwargs)
+        made.append((window, own_root))
+        return window
+
+    yield build
+    for window, own_root in made:
+        if own_root:
+            window.close()
+        else:
+            app_helpers.discard_window(window, shared_root)
+
+
+@pytest.fixture(autouse=True)
+def dark_by_default():
+    """set_appearance_mode is process-wide: leave every test in the default."""
+    yield
+    import customtkinter
+
+    customtkinter.set_appearance_mode("dark")
+
+
+# ---- the regression: the header follows the real state --------------------
+
+def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
+                                                              windows):
+    """REGRESSION: V2_01_UI_SHELL_REG -- the header orb/title/switch per state.
+
+    Pre-fix the window has no header at all (a CTkTabview, no orb, no title and
+    no master switch there), so this fails as an assertion, never a load error.
+    """
+    window_module = app_helpers.tray_module("window")
+    ui_theme = app_helpers.tray_module("ui_theme")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        # paused: the design's title/subtitle, the warn orb, the switch OFF
+        assert window.header_title.cget("text") == "Paused"
+        assert window.header_subtitle.cget("text") == window_module.HEADER_PAUSED_HINT
+        assert window.orb_colour == ui_theme.ORB_WARN
+        assert window.orb_core.cget("fg_color") == ui_theme.WARN
+        assert window.listening_switch.get() == 0
+        assert window.listening_switch.cget("state") == "normal"
+        assert window.status_text == controller.status_text
+
+        # listening: "n commands · <mic>", the ok orb, the switch ON
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.header_title.cget("text")
+                       == "Listening")
+        assert window.header_subtitle.cget("text") == "1 command · Windows default"
+        assert window.orb_colour == ui_theme.ORB_OK
+        assert window.orb_core.cget("fg_color") == ui_theme.OK
+        assert window.listening_switch.get() == 1
+        assert window.status_text == controller.status_text
+
+        # paused again, this time from the CONTROLLER (not the switch)
+        assert controller.stop_listener() is True
+        assert drained(window, lambda: window.header_title.cget("text") == "Paused")
+        assert window.listening_switch.get() == 0
+        assert window.status_text == controller.status_text
+
+        # the master switch turns it on: a click flips the widget at once and
+        # the worker thread starts the listener, so wait for BOTH (L19).
+        window.listening_switch.toggle()
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.listening_switch.get() == 1
+                       and window.header_title.cget("text") == "Listening")
+        assert window.status_text == controller.status_text
+    finally:
+        controller.exit()
+
+    # an error state: the bad title/subtitle, the bad orb, the switch DISABLED
+    bad_path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
+    error_controller = app_helpers.make_controller(bad_path, model)
+    error_window = windows(error_controller)
+    try:
+        require_shell(error_window)
+        assert error_controller.start_listener() is True
+        assert app_helpers.wait_until(
+            lambda: error_controller.state == "error", timeout=5)
+        assert drained(error_window, lambda: error_window.header_title.cget("text")
+                       == "Microphone problem")
+        assert error_window.header_subtitle.cget("text")
+        assert error_window.orb_colour == ui_theme.ORB_BAD
+        assert error_window.orb_core.cget("fg_color") == ui_theme.BAD
+        assert error_window.listening_switch.cget("state") == "disabled"
+        assert error_window.status_text == error_controller.status_text
+
+        # A disabled CTkSwitch ignores toggle() (measured): the switch is not a
+        # retry path while the error stands (Gate 1 note 1).
+        error_window.listening_switch.toggle()
+        error_window.drain()
+        assert error_window.listening_switch.get() == 0
+        assert error_controller.listening is False
+
+        # The tray's Listening item is the retry path: fix the file, toggle from
+        # the tray, and the header follows the recovery (L19, L23).
+        write_settings(bad_path, ONE_COMMAND)
+        tray = app_helpers.make_tray(error_controller)
+        try:
+            item = list(tray.icon.menu)[1]
+            worker = threading.Thread(target=item, args=(tray.icon,))
+            worker.start()
+            worker.join(timeout=15)
+            assert app_helpers.wait_until(lambda: error_controller.listening,
+                                          timeout=15)
+            assert drained(error_window,
+                           lambda: error_window.header_title.cget("text")
+                           == "Listening")
+            assert error_window.listening_switch.cget("state") == "normal"
+            assert error_window.listening_switch.get() == 1
+            assert error_window.orb_colour == ui_theme.ORB_OK
+            assert error_window.status_text == error_controller.status_text
+        finally:
+            tray.stop()
+    finally:
+        error_controller.exit()
+
+
+# ---- the segmented tabs ---------------------------------------------------
+
+def test_the_segmented_tabs_swap_the_panels_and_count_the_commands(tmp_path, model,
+                                                                  windows):
+    """Activity/Commands/Settings swap three frames; "Commands (n)" follows."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        values = list(window.tabs.cget("values"))
+        assert values[0] == window_module.ACTIVITY_TAB
+        # The settings file is read lazily (the Commands tab / a start), so
+        # before either the app knows no commands.
+        assert values[1] == "Commands (0)"
+        assert values[2] == window_module.SETTINGS_TAB
+        assert window.current_tab == window_module.ACTIVITY_TAB
+        assert window.activity_tab.grid_info() != {}
+        assert window.commands_tab.grid_info() == {}
+        assert window.settings_tab.grid_info() == {}
+
+        select_tab(window, 2)                       # a click on Settings
+        assert window.current_tab == window_module.SETTINGS_TAB
+        assert window.settings_tab.grid_info() != {}
+        assert window.activity_tab.grid_info() == {}
+        assert window.commands_tab.grid_info() == {}
+
+        select_tab(window, 0)                       # back to Activity
+        assert window.activity_tab.grid_info() != {}
+        assert window.settings_tab.grid_info() == {}
+
+        select_tab(window, 1)                       # Commands: loads the file
+        assert window.current_tab == window_module.COMMANDS_TAB
+        assert window.commands_tab.grid_info() != {}
+        assert window.activity_tab.grid_info() == {}
+        assert [row["label"].cget("text") for row in window.editor_rows][0].startswith(
+            PHRASE)
+        window.request("refresh")
+        window.drain()
+        assert window.tabs.cget("values")[1] == "Commands (1)"
+
+        # an editor Save adds a command: the segment carries the new count
+        editor_helpers.add_command(window, ADDED_PHRASE, "ctrl+f1")
+        assert editor_helpers.save_form(window, controller) == ""
+        assert drained(window, lambda: window.tabs.cget("values")[1]
+                       == "Commands (2)")
+        # the selection survives the re-label (configure() leaves it stale)
+        assert window.tabs.get() == "Commands (2)"
+        assert window.current_tab == window_module.COMMANDS_TAB
+        assert window.commands_tab.grid_info() != {}
+    finally:
+        controller.exit()
+
+
+# ---- the theme ------------------------------------------------------------
+
+def test_the_theme_is_dark_by_default_and_light_is_applied_and_saved(tmp_path, model,
+                                                                    windows):
+    """Settings -> Light: get_appearance_mode() is Light and the file says light."""
+    import customtkinter
+
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        assert window.theme_selector.get() == "Dark"
+        assert window.current_theme == "dark"
+
+        select_tab(window, 2)
+        window.theme_selector.set("Light", from_button_callback=True)
+
+        assert customtkinter.get_appearance_mode() == "Light"
+        assert window.current_theme == "light"
+        editor_helpers.wait_for_apply(window, controller)
+        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
+
+        # A later command Save keeps the theme (Gate 1 note 2).
+        editor_helpers.open_commands(window)
+        editor_helpers.add_command(window, ADDED_PHRASE, "ctrl+f1")
+        assert editor_helpers.save_form(window, controller) == ""
+        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
+    finally:
+        controller.exit()
+
+
+def test_a_saved_light_theme_is_applied_when_the_settings_load(tmp_path, model,
+                                                             windows):
+    """The saved theme reaches the window with the settings the app loads."""
+    import customtkinter
+
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND, theme="light")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        assert window.current_theme == "dark"      # nothing loaded yet
+
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.current_theme == "light")
+        assert window.theme_selector.get() == "Light"
+        assert customtkinter.get_appearance_mode() == "Light"
+    finally:
+        controller.exit()
+
+
+def test_old_settings_load_as_dark_and_an_invalid_theme_as_dark_plus_one_error(
+        tmp_path):
+    """The settings.py pattern: missing key -> dark silently; invalid -> 1 error."""
+    import settings
+
+    assert settings.Settings().theme == "dark"
+    assert settings.DEFAULT_THEME == "dark"
+
+    old = write_settings(tmp_path / "old.json", ONE_COMMAND)
+    config, errors = settings.load(str(old))
+    assert errors == []
+    assert config.theme == "dark"
+    assert json.loads(old.read_text(encoding="utf-8")).get("theme") is None
+
+    bad = write_settings(tmp_path / "bad.json", ONE_COMMAND, theme="sepia")
+    config, errors = settings.load(str(bad))
+    assert config.theme == "dark"
+    assert len(errors) == 1
+    assert "theme" in errors[0]
+    # the file is never rewritten (settings.py's own rule)
+    assert json.loads(bad.read_text(encoding="utf-8"))["theme"] == "sepia"
+
+    light = write_settings(tmp_path / "light.json", ONE_COMMAND, theme="light")
+    config, errors = settings.load(str(light))
+    assert errors == []
+    assert config.theme == "light"
+    assert config.theme in settings.THEMES
+
+
+# ---- the logo -------------------------------------------------------------
+
+def test_the_logo_draws_the_badge_with_the_dark_pill_and_the_ico_holds_six_sizes(
+        tmp_path):
+    """icons.logo: RGBA, a transparent corner, the dark pill and the badge."""
+    icons = app_helpers.tray_module("icons")
+    tray = app_helpers.tray_module("tray")
+
+    image = icons.logo(64, "#35c97a")
+    assert image.mode == "RGBA"
+    assert image.size == (64, 64)
+    assert image.getpixel((0, 0))[3] == 0                     # corner: transparent
+    assert image.getpixel((32, 32)) == (21, 23, 28, 255)      # centre: the pill
+    assert image.getpixel((32, 8)) == (53, 201, 122, 255)     # badge: the colour
+
+    # A tuple colour works too (the tray passes RGBA tuples).
+    big = icons.logo(256, (53, 201, 122, 255))
+    assert big.size == (256, 256)
+    assert big.getpixel((128, 128)) == (21, 23, 28, 255)
+
+    # Pillow drops sizes larger than the source, so the .ico is drawn at 256.
+    path = icons.write_ico(tmp_path / "voice-commands.ico")
+    with Image.open(path) as handle:
+        assert handle.ico.sizes() == {(16, 16), (24, 24), (32, 32), (48, 48),
+                                      (64, 64), (256, 256)}
+
+    # The tray image per state is the logo in that state's colour.
+    for state in ("listening", "paused", "error"):
+        drawn = tray.IMAGES[state]
+        assert drawn.size == (tray.ICON_SIZE, tray.ICON_SIZE)
+        assert drawn.getpixel((tray.ICON_SIZE // 2, tray.ICON_SIZE // 8)) \
+            == tray.COLOURS[state]
+
+
+# ---- the breathe ----------------------------------------------------------
+
+def test_the_breathe_is_slow_and_stops_when_the_window_is_hidden(tmp_path, model,
+                                                                 windows):
+    """The orb breathes <= 10 frames/s while visible+listening, then stops."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_shell(window)
+        window.drain()
+        assert window._breathe_job is None               # paused and hidden
+        assert window_module.BREATHE_MS >= 100                  # <= 10 frames per second
+
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert drained(window, lambda: window.header_title.cget("text")
+                       == "Listening")
+        assert window._breathe_job is None               # still hidden
+
+        # What show() sets. The test never deiconifies the real window (L27).
+        window._visible = True
+        window.request("refresh")
+        window.drain()
+        assert window._breathe_job is not None
+        assert window._breathe_size == window_module.CORE_SIZE
+
+        sizes = []
+        for _ in range(window_module.BREATHE_FRAMES // 2):
+            previous = window._breathe_job
+            window.breathe_tick()                        # one plain frame
+            assert window._breathe_job is not None       # re-armed, not stacked
+            # The replaced job is gone: `after info <id>` raises TclError.
+            with pytest.raises(tkinter.TclError):
+                window.root.tk.call("after", "info", previous)
+            sizes.append(window._breathe_size)
+        assert min(sizes) == round(window_module.CORE_SIZE * window_module.BREATHE_MIN)
+
+        armed = window._breathe_job
+        window.hide()                                    # close hides to tray
+        assert window._breathe_job is None
+        assert window._breathe_size == window_module.CORE_SIZE
+        jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
+        assert armed not in jobs
+
+        window.breathe_tick()                            # a tick while hidden
+        assert window._breathe_job is None
+    finally:
+        controller.exit()
diff --git a/tray.py b/tray.py
index 963b301..27fd0fe 100644
--- a/tray.py
+++ b/tray.py
@@ -38,14 +38,16 @@ v0-05 hands them window/controller REQUESTS that only put something into a queue
 (`window.request`): no Tk call, no join, nothing that can wait for the main
 thread is done from this thread.
 
-Pillow (icons are drawn in code, no image files):
+Pillow images (the v2 logo, icons.py: a rounded square in the state colour
+with a dark pill in the centre -- design/ui-v2.html `.titlebar .logo`):
   Image.new -- https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.new
-  ImageDraw.Draw / ellipse -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html
+  ImageDraw.rounded_rectangle
+      -- https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html#PIL.ImageDraw.ImageDraw.rounded_rectangle
 """
 
 import threading
 
-from PIL import Image, ImageDraw
+import icons as icons_module
 import pystray
 
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
@@ -53,18 +55,17 @@ from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 ICON_SIZE = 64
 TITLE_MAX = 120          # szTip is 128 wide; leave room, never raise in the setter
 READY_TIMEOUT = 2.0      # the stop budget when the loop has not come up yet
+# The design's state colours (ui_theme ok/warn/bad): listening, paused, error.
 COLOURS = {
-    STATE_LISTENING: (46, 160, 67, 255),    # green: listening
-    STATE_PAUSED: (140, 140, 140, 255),     # grey: paused
-    STATE_ERROR: (200, 40, 40, 255),        # red: error / no command left
+    STATE_LISTENING: (53, 201, 122, 255),    # ok: listening
+    STATE_PAUSED: (242, 177, 62, 255),       # warn: paused
+    STATE_ERROR: (239, 93, 93, 255),         # bad: error / no command left
 }
 
 
 def icon_image(colour):
-    """A plain filled circle on a transparent 64x64 canvas."""
-    image = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
-    ImageDraw.Draw(image).ellipse((4, 4, ICON_SIZE - 5, ICON_SIZE - 5), fill=colour)
-    return image
+    """The v2 logo in `colour` on a transparent 64x64 canvas."""
+    return icons_module.logo(ICON_SIZE, colour)
 
 
 IMAGES = {state: icon_image(colour) for state, colour in COLOURS.items()}
diff --git a/ui_theme.py b/ui_theme.py
new file mode 100644
index 0000000..6198028
--- /dev/null
+++ b/ui_theme.py
@@ -0,0 +1,89 @@
+"""
+The v2 design tokens in ONE place: every widget reads its colours, radii and
+fonts from here.
+
+Source: design/ui-v2.html (approved by the user, ledger I13). Its `:root` block is
+the dark theme and its `:root.light` block the light one; a CustomTkinter colour
+accepts the `(light, dark)` tuple below and repaints itself when the appearance
+mode changes (customtkinter/windows/widgets/ctk_base_class.py resolves a tuple
+through AppearanceModeTracker on every draw). `:root.light` only redefines the
+surface colours, so the accents keep the dark values in both modes.
+
+Radii: `.window`/`.card`/`.tabs` use 10 px, `.input`/`.btn`/`.seg` 7 px.
+Type: `--font` is "Segoe UI Variable Text" with a "Segoe UI" fallback; body 13,
+`h1` 17, `.label` 11 bold uppercase.
+
+The orb tints are `color-mix(in srgb, <state> 16%, transparent)` over the window
+colour, precomputed with the same arithmetic the browser does
+(0.16 * state + 0.84 * win, per channel): measured #d7f0e5/#1a332b (ok),
+#f5ecdb/#383021 (warn), #f5dee0/#382226 (bad) as (light, dark).
+"""
+
+import tkinter
+import tkinter.font
+
+import customtkinter as ctk
+
+# (light, dark): the order CustomTkinter's colour tuples use.
+WIN = ("#f6f7f9", "#15171c")
+SURFACE = ("#ffffff", "#1c1f26")
+SURFACE_2 = ("#f0f2f5", "#242832")
+SURFACE_3 = ("#e6e9ee", "#2c313c")
+BORDER = ("#dde1e7", "#2f3440")
+TEXT = ("#1b1e24", "#e9ebf0")
+MUTED = ("#5d6573", "#9ba2ae")
+FAINT = ("#8a919c", "#6b7280")
+ACCENT = ("#4c9eff", "#4c9eff")
+ACCENT_2 = ("#3a86e8", "#3a86e8")
+OK = ("#35c97a", "#35c97a")
+WARN = ("#f2b13e", "#f2b13e")
+BAD = ("#ef5d5d", "#ef5d5d")
+
+# color-mix(state 16%, transparent) over win, per appearance mode.
+ORB_OK = ("#d7f0e5", "#1a332b")
+ORB_WARN = ("#f5ecdb", "#383021")
+ORB_BAD = ("#f5dee0", "#382226")
+
+# The design's card/tab radius and the smaller input/button one.
+RADIUS = 10
+RADIUS_S = 7
+
+FONT_FAMILY = "Segoe UI Variable Text"
+FONT_FALLBACK = "Segoe UI"
+FONT_BASE = 13
+FONT_H1 = 17
+FONT_LABEL = 11
+
+TOKENS = {"win": WIN, "surface": SURFACE, "surface-2": SURFACE_2,
+          "surface-3": SURFACE_3, "border": BORDER, "text": TEXT,
+          "muted": MUTED, "faint": FAINT, "accent": ACCENT,
+          "accent-2": ACCENT_2, "ok": OK, "warn": WARN, "bad": BAD}
+
+_family = None
+
+
+def family():
+    """The design family when Tk can see it installed, else its fallback.
+
+    tkinter.font.families() needs a Tk root (it asks Tk for the list), so the
+    answer is cached for the process and read lazily -- at import time there may
+    be no root (window.py imports this before it creates one).
+    """
+    global _family
+    if _family is None:
+        root = tkinter._default_root
+        installed = set()
+        if root is not None:
+            try:
+                installed = {name.lower()
+                             for name in tkinter.font.families(root)}
+            except tkinter.TclError:
+                installed = set()
+        _family = (FONT_FAMILY if FONT_FAMILY.lower() in installed
+                   else FONT_FALLBACK)
+    return _family
+
+
+def font(size=FONT_BASE, weight="normal"):
+    """A CTkFont in the design family (CTkFont, installed customtkinter 6.0.0)."""
+    return ctk.CTkFont(family=family(), size=size, weight=weight)
diff --git a/window.py b/window.py
index 0b47be2..7c305e7 100644
--- a/window.py
+++ b/window.py
@@ -31,13 +31,12 @@ Measured in the installed CustomTkinter 6.0.0
     command name (`root.tk.call(name)` runs the same handler).
 
 Commands editor (v1-01a), same installed CustomTkinter 6.0.0:
-  * `CTkTabview.add(name)` returns the tab's frame (ctk_tabview.py:384 ->
-    insert at :359); a tab's contents are ordinary widgets in that frame.
-  * A tab is only "clicked" through its segmented button: `CTkTabview.set(name)`
-    calls `CTkSegmentedButton.set` WITHOUT `from_button_callback`, and only that
-    flag runs the command (ctk_segmented_button.py:378-400). So `set()` selects
-    the tab silently and the window's own `show_commands_tab()` then runs the
-    same handler a click does.
+  * The editor lived in a `CTkTabview` until v2-01 replaced it with the design's
+    `CTkSegmentedButton` + three plain frames; the widget fact is the same and
+    is measured on the segmented button itself: `set(value)` WITHOUT
+    `from_button_callback` does not run the command (ctk_segmented_button.py:
+    378-400), so `show_commands_tab()` sets the segment silently and then runs
+    the window's own handler, exactly what a click runs.
   * `CTkEntry(textvariable=...)` binds the variable and traces it
     (ctk_entry.py:38, 75-76, 90); `StringVar.trace_add("write", cb)` (tkinter,
     https://docs.python.org/3/library/tkinter.html#tkinter.Variable) then fires
@@ -61,6 +60,23 @@ Microphone picker (v1-01b), same installed CustomTkinter 6.0.0:
     happens when this module is imported (listener.py imports it at line 48),
     while the first `query_devices()` is measured 0.2 ms. Refresh re-initializes
     PortAudio (57-262 ms), so it runs on DEVICES_THREAD through the controller.
+
+The v2 shell (v2-01), MEASURED in the same CustomTkinter 6.0.0:
+  * `CTkSegmentedButton.set(value)` does NOT run the command (:378-400, only a
+    real click passes `from_button_callback`); `configure(values=[...])` keeps
+    `_current_value` stale, so a changed "Commands (n)" label needs a second
+    `set()` of the selected value.
+  * `ctk.set_appearance_mode("system")` is accepted, but `get_appearance_mode()`
+    only ever reports "Light"/"Dark" (customtkinter/__init__.py:60-65); a tuple
+    colour repaints live when the mode changes.
+  * `root.iconbitmap(path)` sets `_iconbitmap_method_called`, so CTk's
+    `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) leaves it alone;
+    `iconphoto` does not, and is silently replaced (ctk_tk.py:62, 240-247).
+    Tk documents iconbitmap for Windows .ico icons:
+    https://docs.python.org/3/library/tkinter.html#tkinter.Wm.wm_iconbitmap
+  * A CTk root ALWAYS has a pending `after` job (the AppearanceModeTracker's
+    30 ms loop, appearance_mode_tracker.py:11/35/92), so an animation is pinned
+    by ITS job id, never by "after info is empty".
 """
 
 import gc
@@ -73,13 +89,15 @@ import tkinter
 import customtkinter as ctk
 
 import autostart
+import icons
 import settings
+import ui_theme
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
 from listener import input_device_names, unknown_words
 
 TITLE = "Voice Commands"
-GEOMETRY = "460x700"       # the whole inline form fits (item cap ~720)
-MIN_SIZE = (400, 440)
+GEOMETRY = "480x660"       # the v2 window (design/ui-v2.html .window)
+MIN_SIZE = (440, 560)
 DRAIN_MS = 100           # the drain timer: idle drain does no work at all
 HISTORY_ROWS = 20        # newest first, out of the controller's 50
 TOGGLE_THREAD = "vcv-toggle"
@@ -88,8 +106,9 @@ APPLY_THREAD = "vcv-apply"
 DEVICES_THREAD = "vcv-devices"
 MODEL_POLL_MS = 200      # how often the Commands tab re-checks the model load
 
-STATUS_TAB = "Status"
+ACTIVITY_TAB = "Activity"
 COMMANDS_TAB = "Commands"
+SETTINGS_TAB = "Settings"
 CHECKING_MODEL = "checking the model\u2026"
 MODEL_FAILED = "the model could not be loaded: "
 VOCABULARY_WARNING = "the model does not know: "
@@ -99,10 +118,34 @@ DELETE_LAST_REASON = "at least one command is needed, so this one cannot be dele
 FORM_ADD_TITLE = "Add command"
 FORM_EDIT_TITLE = "Edit command"
 
-ACCENT = "#3b8ed0"       # the one accent colour: a fired trigger, the status dot
-MUTED = "#8c8c8c"
-WARNING = "#d28b26"
-DOT_COLOURS = {STATE_LISTENING: "#2ea043", STATE_PAUSED: MUTED, STATE_ERROR: "#c82828"}
+# ---- the header (v2-01) ---------------------------------------------------
+TITLE_LISTENING = "Listening"
+TITLE_PAUSED = "Paused"
+TITLE_ERROR = "Microphone problem"
+HEADER_TITLES = {STATE_LISTENING: TITLE_LISTENING, STATE_PAUSED: TITLE_PAUSED,
+                 STATE_ERROR: TITLE_ERROR}
+HEADER_PAUSED_HINT = "Turn on to listen for your commands"
+ORB_SIZE = 42
+CORE_SIZE = 14
+BREATHE_MS = 150          # <= 10 frames/s (the item's cap); 16 frames = 2.4 s
+BREATHE_FRAMES = 16       # the design's 2.4 s breathe at 150 ms per frame
+BREATHE_MIN = 0.72        # `@keyframes breathe { 50% { transform: scale(.72) } }`
+FOOTER_OFFLINE = "Offline \u00b7 nothing leaves this PC"
+FOOTER_TRAY = "Close hides to tray"
+
+# The design's state colours (ui_theme ok/warn/bad), as (light, dark) tuples.
+ACCENT = ui_theme.ACCENT  # the one accent colour: a fired trigger
+MUTED = ui_theme.MUTED
+WARNING = ui_theme.WARN
+DOT_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.MUTED,
+               STATE_ERROR: ui_theme.BAD}
+ORB_COLOURS = {STATE_LISTENING: ui_theme.ORB_OK, STATE_PAUSED: ui_theme.ORB_WARN,
+               STATE_ERROR: ui_theme.ORB_BAD}
+CORE_COLOURS = {STATE_LISTENING: ui_theme.OK, STATE_PAUSED: ui_theme.WARN,
+                STATE_ERROR: ui_theme.BAD}
+# The Settings tab's theme control: label -> the stored value.
+THEME_VALUES = {"Dark": "dark", "Light": "light", "System": "system"}
+THEME_LABELS = {value: label for label, value in THEME_VALUES.items()}
 NO_COMMANDS = "No commands loaded yet \u2014 turn Listening on"
 NOTHING_YET = "nothing yet"
 
@@ -163,12 +206,32 @@ class StatusWindow:
         self._closed = False
         self._dirty = True
         self._exit_requested = False
-        ctk.set_appearance_mode("dark")
+        # The v2 shell (v2-01): the visible tab, the appearance and the breathe.
+        self.current_tab = ACTIVITY_TAB
+        # The saved theme arrives WITH the settings the controller loads (the
+        # window must never resolve the real %APPDATA% path itself); until then
+        # the design's default is shown.
+        self.current_theme = settings.DEFAULT_THEME
+        self.theme_selector = None      # built with the Settings panel
+        self._visible = False
+        self._listening = False
+        self._breathe_job = None
+        self._breathe_step = 0
+        self._breathe_size = CORE_SIZE
+        # The appearance mode must be set before a CTk root exists (CTk reads it
+        # when it builds); the saved one follows on the first render that sees
+        # the loaded settings.
+        ctk.set_appearance_mode(self.current_theme)
         self.root = ctk.CTk() if root is None else root
         self.root.title(TITLE)
         self.root.geometry(GEOMETRY)
         self.root.minsize(*MIN_SIZE)
         self.root.protocol("WM_DELETE_WINDOW", self._on_close)
+        try:
+            # iconbitmap is the route CTk's after(200) job respects (see above).
+            self.root.iconbitmap(icons.window_icon_path())
+        except tkinter.TclError:
+            pass                        # an icon is cosmetic, never fatal
         self._build()
         self.root.withdraw()
         controller.subscribe(self.on_state_changed)
@@ -184,6 +247,11 @@ class StatusWindow:
     def dot_colour(self):
         return self._rendered.get("dot", MUTED)
 
+    @property
+    def orb_colour(self):
+        """The header orb's background (the tint of the state colour)."""
+        return self._rendered.get("orb", ORB_COLOURS[STATE_PAUSED])
+
     # ---- what other threads may call: queue only --------------------------
     def request(self, kind):
         """Ask the window to do something. Tk-free, so the tray thread may call."""
@@ -236,11 +304,15 @@ class StatusWindow:
         self._assert_main_thread()
         self.root.deiconify()
         self.root.lift()
+        self._visible = True
+        self._sync_breathe()
 
     def hide(self):
         """The close button: hide to the tray, keep listening."""
         self._assert_main_thread()
         self.root.withdraw()
+        self._visible = False
+        self._sync_breathe()
 
     def close(self):
         """Stop the Tk loop and destroy the root; safe to call twice."""
@@ -256,6 +328,8 @@ class StatusWindow:
             except Exception:                  # noqa: BLE001 - a job that already ran
                 pass
         self._poll_job = None
+        self._breathe_job = None
+        icons.discard_window_icon()      # the temp .ico; a failed delete is ignored
         self.root.quit()
         self.root.destroy()
         # The destroyed widgets' Tk objects (a font cycle each) die here, on
@@ -264,20 +338,90 @@ class StatusWindow:
 
     # ---- the widgets -------------------------------------------------------
     def _build(self):
+        """The v2 frame: header, segmented tabs, body with three panels, footer."""
         self._assert_main_thread()
         self.root.grid_columnconfigure(0, weight=1)
-        self.root.grid_rowconfigure(0, weight=1)
-        # ctk_tabview.add(name) returns the tab's frame (ctk_tabview.py:384).
-        self.tabs = ctk.CTkTabview(self.root, command=self._on_tab_changed)
-        self.tabs.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
-        self._build_status(self.tabs.add(STATUS_TAB))
-        self._build_editor(self.tabs.add(COMMANDS_TAB))
+        self.root.grid_rowconfigure(2, weight=1)      # the body grows
+        self._build_header(self.root)
+        self._build_tabs(self.root)
+        self.body = ctk.CTkFrame(self.root, fg_color="transparent")
+        self.body.grid(row=2, column=0, sticky="nsew")
+        self.body.grid_columnconfigure(0, weight=1)
+        self.body.grid_rowconfigure(0, weight=1)
+        self.activity_tab = ctk.CTkFrame(self.body, fg_color="transparent")
+        self.commands_tab = ctk.CTkFrame(self.body, fg_color="transparent")
+        self.settings_tab = ctk.CTkFrame(self.body, fg_color="transparent")
+        for frame in (self.activity_tab, self.commands_tab, self.settings_tab):
+            frame.grid(row=0, column=0, sticky="nsew")
+        self._build_status(self.activity_tab)
+        self._build_editor(self.commands_tab)
+        self._build_settings(self.settings_tab)
+        self._build_footer(self.root)
+        self._show_frame(ACTIVITY_TAB)
+        # Settle the layout ONCE, here: the v2 tree is bigger, and a later widget
+        # configure (e.g. the picker's state during Refresh) would otherwise pay
+        # the whole pending geometry pass inside a Tk callback (measured: 88 ms).
+        self.root.update_idletasks()
+
+    def _build_header(self, parent):
+        """The status orb, the title/subtitle and the MASTER Listening switch."""
+        self._assert_main_thread()
+        header = ctk.CTkFrame(parent, fg_color="transparent")
+        header.grid(row=0, column=0, sticky="ew", padx=18, pady=(12, 8))
+        header.grid_columnconfigure(1, weight=1)
+        # 42 px tinted circle with a 14 px core; grid_propagate(False) keeps the
+        # ring 42 px while the core's breathe changes its size.
+        self.status_orb = ctk.CTkFrame(header, width=ORB_SIZE, height=ORB_SIZE,
+                                       corner_radius=ORB_SIZE // 2,
+                                       fg_color=ORB_COLOURS[STATE_PAUSED])
+        self.status_orb.grid(row=0, column=0, rowspan=2, padx=(0, 14))
+        self.status_orb.grid_propagate(False)
+        self.status_orb.grid_rowconfigure(0, weight=1)
+        self.status_orb.grid_columnconfigure(0, weight=1)
+        self.orb_core = ctk.CTkFrame(self.status_orb, width=CORE_SIZE,
+                                     height=CORE_SIZE,
+                                     corner_radius=CORE_SIZE // 2,
+                                     fg_color=CORE_COLOURS[STATE_PAUSED])
+        self.orb_core.grid(row=0, column=0)
+        self.header_title = ctk.CTkLabel(header, text=TITLE_PAUSED, anchor="w",
+                                         font=ui_theme.font(ui_theme.FONT_H1, "bold"))
+        self.header_title.grid(row=0, column=1, sticky="w")
+        self.header_subtitle = ctk.CTkLabel(header, text="", anchor="w",
+                                            justify="left", wraplength=300,
+                                            text_color=ui_theme.MUTED)
+        self.header_subtitle.grid(row=1, column=1, sticky="w")
+        self.listening_switch = ctk.CTkSwitch(header, text="",
+                                              command=self._on_switch)
+        self.listening_switch.grid(row=0, column=2, rowspan=2, sticky="e")
+
+    def _build_tabs(self, parent):
+        """The segmented control that swaps the three body frames."""
+        self._assert_main_thread()
+        self.tabs = ctk.CTkSegmentedButton(
+            parent,
+            values=[ACTIVITY_TAB, self._commands_label(0), SETTINGS_TAB],
+            command=self._on_tab_changed)
+        self.tabs.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 4))
+
+    def _build_footer(self, parent):
+        self._assert_main_thread()
+        footer = ctk.CTkFrame(parent, fg_color="transparent")
+        footer.grid(row=3, column=0, sticky="ew", padx=18, pady=(6, 10))
+        footer.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(footer, text=FOOTER_OFFLINE, anchor="w",
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=ui_theme.FAINT).grid(
+            row=0, column=0, sticky="w")
+        ctk.CTkLabel(footer, text=FOOTER_TRAY, anchor="e",
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=ui_theme.FAINT).grid(
+            row=0, column=1, sticky="e")
 
     def _build_status(self, tab):
-        """Everything v0-05 showed, unchanged, as the Status tab."""
+        """Everything v0-05 showed, as the Activity panel (v2-02 restyles it)."""
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
-        tab.grid_rowconfigure(5, weight=1)
+        tab.grid_rowconfigure(4, weight=1)
 
         header = ctk.CTkFrame(tab, fg_color="transparent")
         header.grid(row=0, column=0, sticky="ew", padx=16, pady=(6, 6))
@@ -285,39 +429,30 @@ class StatusWindow:
         self.dot_label = ctk.CTkLabel(header, text="\u25cf", width=18,
                                       font=ctk.CTkFont(size=18), text_color=MUTED)
         self.dot_label.grid(row=0, column=0, padx=(0, 8))
-        ctk.CTkLabel(header, text=TITLE,
-                     font=ctk.CTkFont(size=16, weight="bold")).grid(
-            row=0, column=1, sticky="w")
-        self.status_label = ctk.CTkLabel(header, text="paused", anchor="e")
-        self.status_label.grid(row=0, column=2, sticky="e")
-
-        switch_row = ctk.CTkFrame(tab, fg_color="transparent")
-        switch_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 10))
-        switch_row.grid_columnconfigure(0, weight=1)
-        ctk.CTkLabel(switch_row, text="Listening").grid(row=0, column=0, sticky="w")
-        self.listening_switch = ctk.CTkSwitch(switch_row, text="",
-                                              command=self._on_switch)
-        self.listening_switch.grid(row=0, column=1, sticky="e")
+        # The controller's own status line ("listening (1 command)", "paused
+        # (listener ended)", "error: ..."): the L19 agreement every test reads.
+        self.status_label = ctk.CTkLabel(header, text="paused", anchor="w")
+        self.status_label.grid(row=0, column=1, sticky="w")
 
         ctk.CTkLabel(tab, text="Commands", anchor="w",
-                     font=ctk.CTkFont(size=12, weight="bold")).grid(
-            row=2, column=0, sticky="ew", padx=16)
+                     font=ui_theme.font(12, "bold")).grid(
+            row=1, column=0, sticky="ew", padx=16)
         self.commands_frame = ctk.CTkFrame(tab, fg_color="transparent")
-        self.commands_frame.grid(row=3, column=0, sticky="new", padx=16, pady=(2, 10))
+        self.commands_frame.grid(row=2, column=0, sticky="new", padx=16, pady=(2, 10))
         self.commands_frame.grid_columnconfigure(0, weight=1)
 
         ctk.CTkLabel(tab, text="Recent", anchor="w",
-                     font=ctk.CTkFont(size=12, weight="bold")).grid(
-            row=4, column=0, sticky="ew", padx=16)
+                     font=ui_theme.font(12, "bold")).grid(
+            row=3, column=0, sticky="ew", padx=16)
         self.recent_frame = ctk.CTkScrollableFrame(tab, fg_color="transparent",
                                                    height=200)
-        self.recent_frame.grid(row=5, column=0, sticky="nsew", padx=16, pady=(2, 6))
+        self.recent_frame.grid(row=4, column=0, sticky="nsew", padx=16, pady=(2, 6))
         self.recent_frame.grid_columnconfigure(0, weight=1)
 
         self.notice_label = ctk.CTkLabel(tab, text="", anchor="w",
                                          justify="left", wraplength=400,
                                          text_color=MUTED)
-        self.notice_label.grid(row=6, column=0, sticky="ew", padx=16, pady=(0, 12))
+        self.notice_label.grid(row=5, column=0, sticky="ew", padx=16, pady=(0, 12))
         self.notice_label.grid_remove()
 
     def _build_editor(self, tab):
@@ -421,13 +556,33 @@ class StatusWindow:
         self.form_message_label.grid(row=12, column=0, columnspan=2, sticky="ew")
         self.form_frame.grid_remove()
 
+        # Live validation: every write to a field (typed, insert()ed, set() on
+        # the slider) runs _on_form_change (CTkEntry traces its variable,
+        # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
+        for variable in (self.phrase_var, self.hotkey_var, self.cooldown_var,
+                         self.confidence_var):
+            variable.trace_add("write", self._on_form_change)
+
+    def _build_settings(self, tab):
+        """The Settings panel: the microphone, the App section and the theme.
+
+        Moved here from the v1 editor (v2-01 item 3); every widget keeps its
+        name and behaviour, only its parent frame changed.
+        """
+        self._assert_main_thread()
+        tab.grid_columnconfigure(0, weight=1)
+        tab.grid_rowconfigure(0, weight=1)
+        scroller = ctk.CTkScrollableFrame(tab, fg_color="transparent")
+        scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
+        scroller.grid_columnconfigure(0, weight=1)
+
         # The Microphone section (v1-01b): one host API's input devices, the
         # Windows default, and an Apply that goes through the SAME apply path.
         microphone = ctk.CTkFrame(scroller, fg_color="transparent")
-        microphone.grid(row=6, column=0, sticky="ew", pady=(10, 2))
+        microphone.grid(row=0, column=0, sticky="ew", pady=(4, 2))
         microphone.grid_columnconfigure(0, weight=1)
         ctk.CTkLabel(microphone, text="Microphone", anchor="w",
-                     font=ctk.CTkFont(size=12, weight="bold")).grid(
+                     font=ui_theme.font(12, "bold")).grid(
             row=0, column=0, columnspan=3, sticky="ew")
         self.mic_menu = ctk.CTkOptionMenu(microphone, values=[MIC_DEFAULT],
                                           width=250, dynamic_resizing=False)
@@ -448,10 +603,10 @@ class StatusWindow:
         # a Startup-folder script. From source the switch is DISABLED (a Run key
         # must never point at python.exe + app.py); the reason label says why.
         application = ctk.CTkFrame(scroller, fg_color="transparent")
-        application.grid(row=7, column=0, sticky="ew", pady=(10, 2))
+        application.grid(row=1, column=0, sticky="ew", pady=(10, 2))
         application.grid_columnconfigure(1, weight=1)
         ctk.CTkLabel(application, text="App", anchor="w",
-                     font=ctk.CTkFont(size=12, weight="bold")).grid(
+                     font=ui_theme.font(12, "bold")).grid(
             row=0, column=0, columnspan=2, sticky="ew")
         self.autostart_switch = ctk.CTkSwitch(application, text=AUTOSTART_TITLE,
                                               command=self._on_autostart_switch)
@@ -461,12 +616,19 @@ class StatusWindow:
             text_color=MUTED)
         self.autostart_reason_label.grid(row=1, column=1, sticky="ew", padx=(8, 0))
 
-        # Live validation: every write to a field (typed, insert()ed, set() on
-        # the slider) runs _on_form_change (CTkEntry traces its variable,
-        # ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340).
-        for variable in (self.phrase_var, self.hotkey_var, self.cooldown_var,
-                         self.confidence_var):
-            variable.trace_add("write", self._on_form_change)
+        # The theme (v2-01 item 4): applied live, then saved through the SAME
+        # serialised apply path (L32) so the file can never interleave.
+        appearance = ctk.CTkFrame(scroller, fg_color="transparent")
+        appearance.grid(row=2, column=0, sticky="ew", pady=(10, 2))
+        appearance.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(appearance, text="Appearance", anchor="w",
+                     font=ui_theme.font(12, "bold")).grid(
+            row=0, column=0, sticky="ew")
+        self.theme_selector = ctk.CTkSegmentedButton(
+            appearance, values=list(THEME_VALUES), command=self._on_theme_selected)
+        self.theme_selector.grid(row=1, column=0, sticky="w", pady=(4, 0))
+        self.theme_selector.set(THEME_LABELS.get(self.current_theme,
+                                                 THEME_LABELS[settings.DEFAULT_THEME]))
 
     def _form_message_label(self, row):
         label = ctk.CTkLabel(self.form_frame, text="", anchor="w", justify="left",
@@ -474,17 +636,20 @@ class StatusWindow:
         label.grid(row=row, column=0, columnspan=2, sticky="ew")
         return label
 
-    # ---- the Commands tab (main thread only) ------------------------------
+    # ---- the tabs (main thread only) --------------------------------------
     def show_commands_tab(self):
         """Select the Commands tab the way a click does; loads them on first use."""
         self._assert_main_thread()
-        self.tabs.set(COMMANDS_TAB)
-        self._on_tab_changed()
+        self.tabs.set(self._tab_label(COMMANDS_TAB))
+        self._on_tab_changed(COMMANDS_TAB)
 
-    def _on_tab_changed(self):
-        """The tabview's command: the first Commands selection loads the data."""
+    def _on_tab_changed(self, value=None):
+        """The segmented button's command: swap the panel, load on first use."""
         self._assert_main_thread()
-        if self.tabs.get() != COMMANDS_TAB:
+        name = self._tab_name(value)
+        self.current_tab = name
+        self._show_frame(name)
+        if name != COMMANDS_TAB:
             return
         self.controller.ensure_editor_ready()   # settings now, model on vcv-model
         if self.mic_names is None:
@@ -499,6 +664,56 @@ class StatusWindow:
         self._paint_editor()
         self.check_model()
 
+    def _show_frame(self, name):
+        """Show one body panel and hide the other two."""
+        self._assert_main_thread()
+        for tab_name, frame in ((ACTIVITY_TAB, self.activity_tab),
+                                (COMMANDS_TAB, self.commands_tab),
+                                (SETTINGS_TAB, self.settings_tab)):
+            if tab_name == name:
+                frame.grid()
+            else:
+                frame.grid_remove()
+
+    @staticmethod
+    def _tab_name(value):
+        """The tab a segmented value names ("Commands (2)" -> "Commands")."""
+        if value is None:
+            return ACTIVITY_TAB
+        return (COMMANDS_TAB if str(value).startswith(COMMANDS_TAB)
+                else str(value))
+
+    def _tab_label(self, name):
+        """The segmented value that names `name` (the Commands one has a count)."""
+        if name == COMMANDS_TAB:
+            return self.tabs.cget("values")[1]
+        return name
+
+    def _commands_label(self, count):
+        return f"{COMMANDS_TAB} ({count})"
+
+    def _count_commands(self, snapshot):
+        """The commands the app has: the run's, else the loaded settings'."""
+        count = len(snapshot["commands"])
+        if count == 0:
+            count = len(self.controller.editor_state()["commands"])
+        return count
+
+    def _sync_commands_tab(self, count):
+        """Re-label the Commands segment ("(n)") and keep its selection.
+
+        MEASURED (customtkinter 6.0.0): `configure(values=[...])` does not update
+        `_current_value`, so the selected value is re-`set()` silently.
+        """
+        self._assert_main_thread()
+        label = self._commands_label(count)
+        values = list(self.tabs.cget("values"))
+        if values[1] == label:
+            return
+        values[1] = label
+        self.tabs.configure(values=values)
+        self.tabs.set(self._tab_label(self.current_tab))
+
     def _paint_editor(self):
         """Repaint the rows, the picker and the form from the loaded settings."""
         self._assert_main_thread()
@@ -744,7 +959,8 @@ class StatusWindow:
                                          mic_device=(state["mic_device"]
                                                      if mic_device is _KEEP_MIC
                                                      else mic_device),
-                                         model_path=state["model_path"])
+                                         model_path=state["model_path"],
+                                         theme=state["theme"])
         self.apply_running = True
         self._apply_closes_form = closes_form
         self.apply_message = ""
@@ -792,7 +1008,7 @@ class StatusWindow:
             return
         if self.form_open:
             self._update_form()
-        if self.tabs.get() != COMMANDS_TAB:
+        if self.current_tab != COMMANDS_TAB:
             return
         if self.controller.editor_state()["errors"]:
             return                         # no model load will ever start
@@ -802,12 +1018,14 @@ class StatusWindow:
     # ---- painting (only what changed) -------------------------------------
     def _render(self):
         self._assert_main_thread()
+        self._render_theme()
         snapshot = self.controller.snapshot()
         self._render_status(snapshot)
         self._render_commands(snapshot["commands"])
         self._render_history(snapshot["history"])
         self._render_autostart(snapshot)
         self._render_notice(snapshot)
+        self._sync_commands_tab(self._count_commands(snapshot))
         self._paint_editor()
 
     def _render_autostart(self, snapshot):
@@ -944,6 +1162,7 @@ class StatusWindow:
         if self._rendered.get("dot") != colour:
             self._rendered["dot"] = colour
             self.dot_label.configure(text_color=colour)
+        self._render_header(snapshot)
         # Compare with the WIDGET, never with the last snapshot: a click already
         # flips the switch before the controller answers, so a REFUSED start
         # (a run that missed its join budget, controller.py:134-139) leaves the
@@ -955,6 +1174,115 @@ class StatusWindow:
                 self.listening_switch.select()
             else:
                 self.listening_switch.deselect()
+        # Gate 1 (v2-01): the master switch is disabled on an error; the tray's
+        # Listening item is the retry path until v2-02 adds "Try again".
+        state = "disabled" if snapshot["state"] == STATE_ERROR else "normal"
+        if self.listening_switch.cget("state") != state:
+            self.listening_switch.configure(state=state)
+        self._listening = snapshot["state"] == STATE_LISTENING
+        self._sync_breathe()
+
+    def _render_theme(self):
+        """Adopt the loaded settings' theme (never while a save is in flight)."""
+        self._assert_main_thread()
+        if self.apply_running:
+            return
+        theme = self.controller.theme
+        if theme is not None and theme != self.current_theme:
+            self.apply_theme(theme)
+
+    def _render_header(self, snapshot):
+        """The v2 header: orb (tint + core), title and subtitle (design .header)."""
+        self._assert_main_thread()
+        state = snapshot["state"]
+        title = HEADER_TITLES.get(state, TITLE_PAUSED)
+        if self._rendered.get("header_title") != title:
+            self._rendered["header_title"] = title
+            self.header_title.configure(text=title)
+        subtitle = self._header_subtitle(snapshot)
+        if self._rendered.get("header_subtitle") != subtitle:
+            self._rendered["header_subtitle"] = subtitle
+            self.header_subtitle.configure(text=subtitle)
+        orb = ORB_COLOURS.get(state, ORB_COLOURS[STATE_PAUSED])
+        core = CORE_COLOURS.get(state, CORE_COLOURS[STATE_PAUSED])
+        if self._rendered.get("orb") != orb:
+            self._rendered["orb"] = orb
+            self.status_orb.configure(fg_color=orb)
+            self.orb_core.configure(fg_color=core)
+
+    def _header_subtitle(self, snapshot):
+        """"2 commands \u00b7 <mic>" / the paused hint / the error text."""
+        state = snapshot["state"]
+        if state == STATE_ERROR:
+            return snapshot["message"] or snapshot["status_text"]
+        if state != STATE_LISTENING:
+            return HEADER_PAUSED_HINT
+        count = snapshot["command_count"]
+        suffix = "" if count == 1 else "s"
+        return f"{count} command{suffix} \u00b7 {self._mic_label()}"
+
+    def _mic_label(self):
+        """The saved microphone as the subtitle names it (no device query)."""
+        device = self.controller.editor_state()["mic_device"]
+        if device is None:
+            return MIC_DEFAULT
+        if isinstance(device, str):
+            return device
+        return MIC_LEGACY.format(index=device)
+
+    # ---- the breathe (v2-01) ----------------------------------------------
+    def _sync_breathe(self):
+        """Arm the orb's breathe while visible AND listening, else stop it.
+
+        A CTk root always has one pending `after` job (the AppearanceModeTracker,
+        appearance_mode_tracker.py:11/35/92), so the animation is tracked by its
+        OWN id; "after info is empty" proves nothing (measured).
+        """
+        self._assert_main_thread()
+        active = self._visible and self._listening and not self._closed
+        if active and self._breathe_job is None:
+            self._breathe_step = 0
+            self._set_core_size(CORE_SIZE)
+            self._breathe_job = self.root.after(BREATHE_MS, self.breathe_tick)
+        elif not active and self._breathe_job is not None:
+            self._cancel_breathe()
+
+    def breathe_tick(self):
+        """One breathe frame (plain method: a test calls it, no Tk loop needed)."""
+        self._assert_main_thread()
+        # Cancel the job this call replaces, so a manual tick can never stack a
+        # second chain (the same rule check_model's poll chain follows).
+        pending, self._breathe_job = self._breathe_job, None
+        if pending is not None:
+            try:
+                self.root.after_cancel(pending)
+            except Exception:               # noqa: BLE001 - this call IS that job
+                pass
+        if not (self._visible and self._listening and not self._closed):
+            self._set_core_size(CORE_SIZE)
+            return
+        self._breathe_step = (self._breathe_step + 1) % BREATHE_FRAMES
+        wave = math.cos(2 * math.pi * self._breathe_step / BREATHE_FRAMES)
+        middle = (1 + BREATHE_MIN) / 2            # 0.86
+        amplitude = (1 - BREATHE_MIN) / 2         # 0.14
+        self._set_core_size(round(CORE_SIZE * (middle + amplitude * wave)))
+        self._breathe_job = self.root.after(BREATHE_MS, self.breathe_tick)
+
+    def _set_core_size(self, size):
+        self._breathe_size = size
+        self.orb_core.configure(width=size, height=size,
+                                corner_radius=max(1, size // 2))
+
+    def _cancel_breathe(self):
+        self._assert_main_thread()
+        job, self._breathe_job = self._breathe_job, None
+        if job is not None:
+            try:
+                self.root.after_cancel(job)
+            except Exception:               # noqa: BLE001 - the job already ran
+                pass
+        self._breathe_step = 0
+        self._set_core_size(CORE_SIZE)
 
     def _render_commands(self, commands):
         if self._rendered.get("commands") == commands:
@@ -1069,6 +1397,34 @@ class StatusWindow:
         finally:
             self.request(REQUEST_REFRESH)     # paint the REAL state, even on failure
 
+    # ---- the appearance (v2-01) -------------------------------------------
+    def _on_theme_selected(self, value):
+        """The Settings tab's Dark/Light/System control: apply live, then save."""
+        self._assert_main_thread()
+        theme = THEME_VALUES.get(value, settings.DEFAULT_THEME)
+        self.apply_theme(theme)
+        self.controller.ensure_editor_ready()   # the commands a save must keep
+        state = self.controller.editor_state()
+        if state["errors"] or self.apply_running or not state["commands"]:
+            # Never save over a broken file (the settings.py rule); the live
+            # mode still changed, so the user sees what they picked.
+            return
+        self._start_apply(list(state["commands"]), dict(state, theme=theme),
+                          closes_form=False)
+
+    def apply_theme(self, theme):
+        """Apply an appearance mode now; the widgets read tuple colours.
+
+        CustomTkinter accepts "system" but get_appearance_mode() only reports
+        the resolved "Light"/"Dark" (customtkinter/__init__.py:60-65).
+        """
+        self._assert_main_thread()
+        self.current_theme = theme
+        ctk.set_appearance_mode(theme)
+        if self.theme_selector is not None:
+            self.theme_selector.set(THEME_LABELS.get(
+                theme, THEME_LABELS[settings.DEFAULT_THEME]))
+
     def _on_close(self):
         self.hide()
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

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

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