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

ITEM: v2-04 Settings tab — the designed Settings tab: Microphone card (device select + refresh + test level meter), General card (Start with Windows, Sound on trigger, Appearance Dark/Light/System), About card (version, speech model, settings file + Open), and the tray menu in the designed order
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings`, `.set`, `.seg`, `.kv` and the tray menu mock `renderTray` (user: "everything approved", ledger I13) + Roadmap v2.4 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Settings frame (window.py `_build_settings` ~743) holds the v1-01b microphone section, the Start with Windows
switch and the v2-01 theme control, laid out plainly. The design adds a test meter, "Sound on trigger", an About card,
and orders the tray menu: status line, separator, Open window (default, bold), Listening ✓, Start with Windows ✓,
separator, Exit (tray.py `_menu` ~121 has a different order and no separators).

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`):
1. Microphone card ("MICROPHONE"): a device `CTkOptionMenu` (the existing MME list + "Windows default", the saved-but-
   missing "(not connected)" entry, Apply on change through the existing ONE apply path, L18/L32) + a refresh icon
   button (the existing Refresh path); below it the SAME level meter as the Activity tab (v2-02 latest-level read,
   polled only while this tab is visible) and the help "Speak to test. The bar should move; the app listens only for
   your phrases."
2. General card ("GENERAL"), rows with a title + subtitle and a switch/segmented control on the right:
   - "Start with Windows" / "Runs in the tray after you sign in" — the existing autostart switch (disabled from source
     with its reason, v1-03).
   - "Sound on trigger" / "A short click when a command fires" — NEW setting `sound_on_trigger: bool` in settings.json
     (default false; invalid → default + error, the settings.py pattern; old files load as false). When on, a FIRED
     command plays a short click ASYNCHRONOUSLY — the listener thread must never wait for sound (use `winsound.PlaySound`
     with `SND_ASYNC | SND_MEMORY` and an in-memory WAV of ~30 ms generated once with the stdlib `wave`/`array`, or an
     equally non-blocking stdlib call; cite the docs; numpy is excluded from the build, L49). Playing happens in the
     controller's event handling for `triggered`, never in the listener's recognition path; ignored events play nothing.
   - "Appearance" — the existing Dark/Light/System segmented control.
3. About card ("ABOUT"): Version (`version.VERSION`), Speech model ("vosk-model-small-en-us-0.15 · offline"), Settings
   file (the real path, ellipsized, full path on hover if CTk allows) + an "Open" link that opens the settings FOLDER
   in Explorer via an INJECTED opener (default `os.startfile(folder)`; cite the docs). Tests never open Explorer (L27).
4. Tray menu (tray.py): status line (disabled), separator, "Open window" (default), "Listening" ✓, "Start with Windows"
   ✓ (enabled only when available), separator, "Exit" — `pystray.Menu.SEPARATOR` (cite the source). Keep every existing
   tray behaviour and test (state which lines changed).

SCOPE: `window.py` (Settings frame), `tray.py` (menu order/separators), `settings.py` (sound_on_trigger),
`controller.py` (play on triggered), a small `sounds.py` if useful, tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; real Listener on WAV
fixtures with an injected sender; an INJECTED sound player that records calls — no real sound in tests; test-only
lock/quit names; all lessons):
- settings: `sound_on_trigger` default false, round trip, invalid value → false + one error, old file → false;
- sound: switch on → a fired WAV calls the player exactly once; cooldown/low-confidence → no call; switch off → no
  call; the player is called off the listener thread's recognition path and never blocks it (a player that sleeps
  2 s does not delay the next recognition result — measure); the generated click is a valid WAV (parse with `wave`);
- Settings tab: the 3 cards with the designed titles/subtitles; version text == `version.VERSION`; the settings path
  shown == the controller's settings path; Open calls the injected opener with the FOLDER;
- level meter in Settings moves only while the Settings tab is visible (poll count);
- mic select/refresh/apply keep their v1-01b behaviour (existing tests pass, moved not weakened);
- tray: the menu items in the designed order with 2 separators; Open window is the default; checks follow the
  controller;
- REGRESSION: the sound-on-fired test (pre-fix has no sound setting).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: Activity and Commands tabs, the level-meter block size (open question to the user), recognition
changes, the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player and Explorer opener (both are the user's
desktop: L27); cite docs or installed source lines for every NEW external API call; only the main thread touches Tk
(L22); never open the real mic, send real keys, play real sound, open Explorer, show a window, or touch the user's real
app, settings, Run value or install (L42, L46); mutations print that they applied; run pytest with `-rf` and report
any failing test BY NAME.

## Builder diff (7371075d24c73b0a26189d69daddcf23d173aaa6..eb4e7b67c898ecd1285b08d7d2f981093f9816ff)

```
diff --git a/BUILD.md b/BUILD.md
index c38f5aa..aab565f 100644
--- a/BUILD.md
+++ b/BUILD.md
@@ -58,7 +58,7 @@ dist\VoiceCommands\VoiceCommands.exe --self-test --report "%TEMP%\vcv-self-test.
 Exit code 0 means every check passed. The report lists one line per check:
 
 ```
-OK imports -- 12 modules
+OK imports -- 13 modules
 OK settings -- C:\Users\...\settings.json (1 command(s))
 OK model -- C:\Users\...\dist\VoiceCommands\vosk-model-small-en-us-0.15
 OK grammar -- 1 phrase(s) + [unk]
diff --git a/controller.py b/controller.py
index d2b6208..50b55a5 100644
--- a/controller.py
+++ b/controller.py
@@ -30,6 +30,7 @@ import time
 
 import autostart
 import settings
+import sounds
 from listener import (Listener, Model, input_device_names, reinitialize_audio,
                       resolve_model_path)
 
@@ -38,6 +39,7 @@ JOIN_TIMEOUT = 2.0    # the stop budget for a listener or dispatcher thread
 LISTENER_THREAD = "vcv-listener"
 DISPATCH_THREAD = "vcv-dispatch"
 MODEL_THREAD = "vcv-model"
+SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
@@ -142,6 +144,11 @@ class AppController:
         self._model_loaded = model is not None
         self._model_thread = None
         self._model_lock = threading.Lock()
+        # "Sound on trigger" (v2-04): the real player unless a test injects one
+        # (use_sound_player), and the loaded setting, both set by a start.
+        self._sound = sounds.SoundPlayer()
+        self._sound_error_logged = False
+        self.sound_on_trigger = False
         self._dispatcher = threading.Thread(target=self._dispatch,
                                             name=DISPATCH_THREAD, daemon=True)
         self._dispatcher.start()
@@ -301,6 +308,7 @@ class AppController:
             self.commands = _command_rows(config.commands)
             self.settings = config
             self.settings_errors = list(errors)
+            self.sound_on_trigger = bool(config.sound_on_trigger)
         thread.start()
         return True
 
@@ -379,6 +387,10 @@ class AppController:
         """Why the model could not be loaded, or None."""
         return self._model_error
 
+    def use_sound_player(self, player):
+        """Play the trigger click through `player` (the tests record the calls)."""
+        self._sound = player
+
     def use_model(self, model):
         """Adopt an already loaded model instead of loading one (the tests)."""
         with self._model_lock:
@@ -387,6 +399,36 @@ class AppController:
             self._model_error = None
             self._model_loaded = True
 
+    def ensure_settings_ready(self):
+        """Load settings.json ONCE for the Settings tab; NEVER load the model.
+
+        The Settings tab only shows the saved values (the sound switch, the
+        About card, the picker): it needs the file, not the 121 MB model, so
+        this is `ensure_editor_ready` without its `vcv-model` request. The file
+        is read on the calling thread (measured 1 ms), and a file that already
+        failed keeps its errors and is never written over.
+        """
+        with self._run_lock:
+            if self.settings is not None:
+                return
+        config, errors = settings.load(self.settings_path)
+        with self._run_lock:
+            if self.settings is None:          # another caller may have won
+                self.settings = config
+                self.settings_errors = list(errors)
+
+    @property
+    def settings_file(self):
+        """The settings path this app reads and writes (the About card).
+
+        An explicit path wins; only the production app (built with no path) asks
+        `settings.default_path()` -- the tests pass their own, so the real
+        %APPDATA% file is never resolved (tests/conftest.py forbids it).
+        """
+        if self.settings_path is not None:
+            return str(self.settings_path)
+        return settings.default_path()
+
     def ensure_editor_ready(self):
         """Load settings.json ONCE and start the model load; returns at once.
 
@@ -426,10 +468,12 @@ class AppController:
         if config is None:
             return {"commands": (), "errors": errors, "version": None,
                     "mic_device": None, "model_path": None,
-                    "theme": settings.DEFAULT_THEME}
+                    "theme": settings.DEFAULT_THEME,
+                    "sound_on_trigger": settings.DEFAULT_SOUND_ON_TRIGGER}
         return {"commands": tuple(config.commands), "errors": errors,
                 "version": config.version, "mic_device": config.mic_device,
-                "model_path": config.model_path, "theme": config.theme}
+                "model_path": config.model_path, "theme": config.theme,
+                "sound_on_trigger": config.sound_on_trigger}
 
     def _start_model_load(self, model_path):
         """Start the ONE `vcv-model` load for `model_path`; returns at once.
@@ -518,6 +562,7 @@ class AppController:
                          and self._listener_thread.is_alive())
                 self.settings = new_settings
                 self.settings_errors = []
+                self.sound_on_trigger = bool(new_settings.sound_on_trigger)
                 # The file changed, so the window's list follows it right away
                 # (gate: the Status tab agrees with the file after every apply).
                 self.commands = _command_rows(new_settings.commands)
@@ -618,6 +663,13 @@ class AppController:
                                  "time": time.time()}
             self._remember(event["phrase"], event.get("hotkey"),
                            event["confidence"], "fired")
+            if self.sound_on_trigger:
+                # A FIRED command only (an ignored one never reaches here) and
+                # its own daemon thread: `play_click()` is a blocking
+                # SND_MEMORY call, so the dispatcher must not wait for it and
+                # the listener's recognition path never sees it at all.
+                threading.Thread(target=self._play_click, name=SOUND_THREAD,
+                                 daemon=True).start()
         elif kind == "level":
             # The LATEST level only (the window polls this plain attribute): a
             # level arriving after a stop must not light the meter.
@@ -647,6 +699,15 @@ class AppController:
         # (this event arrives before that change is made). "ignored" only adds a
         # history row (v0-05); the run keeps listening.
 
+    def _play_click(self):
+        """On `vcv-sound`: the click; a broken sound device is logged once."""
+        try:
+            self._sound.play_click()
+        except Exception as exc:              # noqa: BLE001 - never on the UI path
+            if not self._sound_error_logged:
+                self._sound_error_logged = True
+                self.errors.append(f"sound: {exc}")
+
     def _remember(self, phrase, hotkey, confidence, outcome):
         """One bounded history row, under the lock snapshot() reads with."""
         entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
diff --git a/self_test.py b/self_test.py
index 94c77f6..b015c85 100644
--- a/self_test.py
+++ b/self_test.py
@@ -60,7 +60,7 @@ def _check_imports():
 
     names = ("listener", "settings", "controller", "tray", "window",
              "instance_lock", "autostart", "keyboard", "quit_request",
-             "version", "icons", "ui_theme")
+             "version", "icons", "ui_theme", "sounds")
     for name in names:
         importlib.import_module(name)
     return f"{len(names)} modules"
diff --git a/settings.py b/settings.py
index 7b2fb93..8639752 100644
--- a/settings.py
+++ b/settings.py
@@ -37,6 +37,9 @@ DEFAULT_VERSION = 1
 # __init__.py:60-65), so "system" is remembered here and resolved by Tk.
 THEMES = ("dark", "light", "system")
 DEFAULT_THEME = "dark"
+# A short click when a command fires (v2-04). Off by default, and an old file
+# without the key means off too.
+DEFAULT_SOUND_ON_TRIGGER = False
 SETTINGS_FOLDER = "VoiceCommands"
 SETTINGS_FILE = "settings.json"
 # lowercase letters, single spaces, apostrophes; anchored by fullmatch below.
@@ -53,6 +56,7 @@ class Settings:
     mic_device: int | str | None = MIC_DEVICE
     model_path: str = MODEL_PATH
     theme: str = DEFAULT_THEME
+    sound_on_trigger: bool = DEFAULT_SOUND_ON_TRIGGER
 
 
 def default_path():
@@ -109,6 +113,13 @@ def _theme_problem(value):
     return f"must be one of {', '.join(THEMES)}, using the default"
 
 
+def _sound_problem(value):
+    """One rule: sound_on_trigger is a JSON boolean (anything else -> default)."""
+    if isinstance(value, bool):
+        return None
+    return "must be true or false, using false"
+
+
 def _mic_problem(value):
     """The one mic_device rule: null, an index >= 0, or a device name.
 
@@ -221,11 +232,18 @@ def load(path=None):
                         mic_device=data.get("mic_device", MIC_DEVICE),
                         model_path=data.get("model_path", MODEL_PATH),
                         # an old file without the key loads as the default (v2-01)
-                        theme=data.get("theme", DEFAULT_THEME))
+                        theme=data.get("theme", DEFAULT_THEME),
+                        # an old file without the key loads as false (v2-04)
+                        sound_on_trigger=data.get("sound_on_trigger",
+                                                  DEFAULT_SOUND_ON_TRIGGER))
     theme_problem = _theme_problem(settings.theme)
     if theme_problem is not None:
         errors.append(f"theme {theme_problem}")
         settings.theme = DEFAULT_THEME
+    sound_problem = _sound_problem(settings.sound_on_trigger)
+    if sound_problem is not None:
+        errors.append(f"sound_on_trigger {sound_problem}")
+        settings.sound_on_trigger = DEFAULT_SOUND_ON_TRIGGER
     mic_problem = _mic_problem(settings.mic_device)
     if mic_problem is not None:
         errors.append(f"mic_device {mic_problem}, using the default")
@@ -264,5 +282,6 @@ def _as_dict(settings):
         "mic_device": settings.mic_device,
         "model_path": settings.model_path,
         "theme": settings.theme,
+        "sound_on_trigger": settings.sound_on_trigger,
         "commands": [dataclasses.asdict(command) for command in settings.commands],
     }
diff --git a/sounds.py b/sounds.py
new file mode 100644
index 0000000..fe60dae
--- /dev/null
+++ b/sounds.py
@@ -0,0 +1,65 @@
+"""
+The "Sound on trigger" click (v2-04): a ~30 ms WAV held in memory, stdlib only.
+
+Why the caller needs a worker thread: CPython's winsound module "does not
+support playing from a memory image asynchronously, so a combination of this
+flag [SND_MEMORY] and SND_ASYNC will raise RuntimeError"
+(C:\\Program Files\\Python312\\Doc\\html\\library\\winsound.html, SND_MEMORY note;
+measured here: SND_MEMORY == 4, SND_ASYNC == 1). The blocking SND_MEMORY call is
+therefore the whole of `play_click()` and the controller runs it on its own
+`vcv-sound` daemon thread, never on the listener's recognition path.
+
+The WAV is generated once with the stdlib (`array` + `wave`); numpy is excluded
+from the frozen build (L49). `wave.open(file, "wb")` is documented at
+https://docs.python.org/3/library/wave.html#wave.open and
+`winsound.PlaySound` at
+https://docs.python.org/3/library/winsound.html#winsound.PlaySound.
+SND_NODEFAULT keeps a missing sound device from falling back to the system
+beep: a click that cannot play is silent, not a wrong noise.
+"""
+
+import array
+import io
+import math
+import wave
+
+import winsound
+
+SAMPLE_RATE = 16000          # the listener's rate; no resampling anywhere
+CLICK_SECONDS = 0.03         # ~30 ms: the design's "short click"
+CLICK_PEAK = 0.5             # of full scale, so it is audible but not harsh
+# A fast attack and a smooth decay (the ear hears a tick, not a pop).
+DECAY = 40.0
+
+
+def click_wav():
+    """A valid mono 16-bit WAV of ~30 ms, built once per call (measured 0.36 ms)."""
+    frames = int(SAMPLE_RATE * CLICK_SECONDS)
+    samples = array.array("h")
+    for index in range(frames):
+        envelope = math.exp(-DECAY * index / SAMPLE_RATE)
+        samples.append(int(CLICK_PEAK * envelope * 32767 *
+                           math.sin(2 * math.pi * 1000 * index / SAMPLE_RATE)))
+    buffer = io.BytesIO()
+    with wave.open(buffer, "wb") as handle:
+        handle.setnchannels(1)
+        handle.setsampwidth(2)
+        handle.setframerate(SAMPLE_RATE)
+        handle.writeframes(samples.tobytes())
+    return buffer.getvalue()
+
+
+class SoundPlayer:
+    """Plays the click: a BLOCKING SND_MEMORY call, so callers give it a thread.
+
+    The WAV is built lazily once and kept, so the second trigger onwards skips
+    the 0.36 ms build.
+    """
+
+    def __init__(self):
+        self._wav = None
+
+    def play_click(self):
+        if self._wav is None:
+            self._wav = click_wav()
+        winsound.PlaySound(self._wav, winsound.SND_MEMORY | winsound.SND_NODEFAULT)
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 409adde..ce271a4 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -43,8 +43,7 @@ REPO_ROOT = Path(__file__).resolve().parents[1]
 MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3}]
-MIC_COLUMNS = ("mic_menu", "mic_apply_button", "mic_refresh_button",
-               "mic_notice_label")
+MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")
 
 
 # ---- what this PC really has ---------------------------------------------
@@ -113,6 +112,16 @@ def require_picker(window):
     return window
 
 
+def pick(window, value):
+    """A real dropdown pick (v2-04: the pick IS the apply).
+
+    MEASURED (customtkinter 6.0.0, ctk_optionmenu.py:365-395): `set()` writes
+    the shown value and runs no command, while `_dropdown_callback` is what a
+    real pick runs -- it sets the value AND calls `command=`.
+    """
+    window.mic_menu._dropdown_callback(value)
+
+
 # ---- files ----------------------------------------------------------------
 
 def write_settings(path, **extra):
@@ -340,7 +349,12 @@ def test_the_picker_preselects_the_saved_name(tmp_path, model, windows):
 
 def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, model,
                                                                     windows):
-    """The "(not connected)" label is display only: Apply saves the NAME again."""
+    """The "(not connected)" label is display only: nothing is saved for it.
+
+    A pick of that label changes nothing (gate 1: the label stands for the value
+    already saved, so no write, no restart); the retained apply path still maps
+    it back to the NAME, never to the label.
+    """
     saved = "Microphone (gone)"
     path = write_settings(tmp_path / "settings.json", mic_device=saved)
     controller = make_controller(path, model)
@@ -354,12 +368,18 @@ def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, m
         assert label in window.mic_menu.cget("values")
         assert label not in input_device_names()
 
-        window.mic_apply_clicked()
-        editor_helpers.wait_for_apply(window, controller)
+        pick(window, label)                    # a real dropdown pick
+        window.drain()
 
         assert written(path)["mic_device"] == saved
         assert controller.snapshot()["listening"] is False   # paused stays paused
         assert app_helpers.listener_threads() == []
+        assert window.apply_running is False                 # no apply was started
+
+        window.mic_apply_clicked()             # the one apply path, on the label
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == saved
         assert window.mic_message == ""                      # a clean apply
     finally:
         controller.exit()
@@ -378,7 +398,12 @@ def test_a_legacy_index_is_shown_as_a_label_and_apply_keeps_it(tmp_path, model,
         assert window.mic_menu.get() == "device 4 (legacy index)"
         assert window.mic_menu.get() in window.mic_menu.cget("values")
 
-        window.mic_apply_clicked()
+        pick(window, "device 4 (legacy index)")   # already saved: a no-op
+        window.drain()
+        assert written(path)["mic_device"] == 4
+        assert window.apply_running is False
+
+        window.mic_apply_clicked()                 # the retained apply path
         editor_helpers.wait_for_apply(window, controller)
 
         assert written(path)["mic_device"] == 4
@@ -405,10 +430,8 @@ def test_apply_while_listening_restarts_one_listener_with_that_microphone(tmp_pa
         require_picker(window)
         assert window.mic_menu.get() == MIC_DEFAULT
 
-        # a dropdown pick writes the shown value and runs no command; set() is
-        # the same write without the command (ctk_optionmenu.py:365-395)
-        window.mic_menu.set(name)
-        window.mic_apply_clicked()
+        # a real dropdown pick (v2-04: no Apply button any more)
+        pick(window, name)
         editor_helpers.wait_for_apply(window, controller)
 
         assert written(path)["mic_device"] == name
@@ -671,7 +694,7 @@ def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
     try:
         window.show_commands_tab()
         require_picker(window)
-        window.mic_menu.set(name)              # picked, not applied yet
+        window.mic_menu.set(name)              # shown, not applied yet
 
         window.refresh_microphones_clicked()
         wait_for_refresh(window)
@@ -680,7 +703,7 @@ def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
         assert written(path).get("mic_device") is None
         assert window.mic_message == "microphones refreshed"
 
-        window.mic_apply_clicked()
+        pick(window, name)                     # the real pick applies it
         editor_helpers.wait_for_apply(window, controller)
 
         assert written(path)["mic_device"] == name
@@ -690,7 +713,11 @@ def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
 
 
 def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows):
-    """A mic Apply is not the form's Save: an open draft must survive it."""
+    """A mic pick is not the form's Save: an open draft must survive it."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
     path = write_settings(tmp_path / "settings.json")
     controller = make_controller(path, model)
     window = windows(controller)
@@ -700,9 +727,10 @@ def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows
         editor_helpers.add_command(window, "clip that now", "ctrl+shift+k")
         assert window.form_open is True
 
-        window.mic_apply_clicked()
+        pick(window, name)                     # a mic pick is not the form's Save
         editor_helpers.wait_for_apply(window, controller)
 
+        assert written(path)["mic_device"] == name
         assert window.form_open is True
         assert window.phrase_var.get() == "clip that now"
         assert window.hotkey_var.get() == "ctrl+shift+k"
@@ -744,3 +772,56 @@ def test_the_console_wrapper_prints_a_phraseless_warning(tmp_path, unique_lock_n
     assert code == 0
     assert 'Skipped "discord clip that": ignoring this command' in out
     assert message in out
+
+
+# ---- v2-04: the dropdown pick IS the apply --------------------------------
+
+def test_a_pick_of_the_device_in_use_starts_no_apply(tmp_path, model, windows):
+    """Gate 1: a pick that changes nothing writes nothing and restarts nothing."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json", mic_device=name)
+    before = path.read_text(encoding="utf-8")
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        assert window.mic_menu.get() == name
+
+        pick(window, name)
+
+        assert window.apply_running is False, "a pick of the device in use applied"
+        window.drain()
+        assert path.read_text(encoding="utf-8") == before
+        assert window.apply_message == ""
+    finally:
+        controller.exit()
+
+
+def test_a_pick_while_paused_saves_the_file_and_keeps_it_paused(tmp_path, model,
+                                                               windows):
+    """Gate 1: the pick applies through the one path; a paused app stays paused."""
+    inputs = mme_inputs()
+    if not inputs:
+        pytest.skip("this PC has no input device")
+    _, name = inputs[-1]
+    path = write_settings(tmp_path / "settings.json")          # mic_device: null
+    controller = make_controller(path, model)
+    window = windows(controller)
+    try:
+        window.show_commands_tab()
+        require_picker(window)
+        assert controller.listening is False
+
+        pick(window, name)
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["mic_device"] == name
+        assert controller.listening is False
+        assert controller.snapshot()["state"] == "paused"
+        assert app_helpers.listener_threads() == []
+    finally:
+        controller.exit()
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index 4485859..5d7984b 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -19,11 +19,11 @@ IMPORT_TO_PACKAGE = {"PIL": "pillow"}
 PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "widgets.py",
                    "controller.py", "listener.py", "settings.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
-                   "version.py", "icons.py", "ui_theme.py"]
+                   "version.py", "icons.py", "ui_theme.py", "sounds.py"]
 LOCAL_MODULES = {"app", "autostart", "controller", "icons", "instance_lock",
                  "listener", "model_locator", "quit_request", "self_test",
-                 "settings", "tray", "ui_theme", "version", "widgets",
-                 "window"}
+                 "settings", "sounds", "tray", "ui_theme", "version",
+                 "widgets", "window"}
 
 
 def test_every_product_module_exists():
diff --git a/tests/test_settings.py b/tests/test_settings.py
index b55a0ee..cf0c5b4 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -352,3 +352,47 @@ def drain_events(events):
             items.append(events.get_nowait())
         except queue.Empty:
             return items
+
+
+# ---- sound on trigger (v2-04) -------------------------------------------
+
+def test_sound_on_trigger_is_false_by_default_and_round_trips(tmp_path):
+    """A new file says false; save/load carries an explicit true back."""
+    path = tmp_path / "settings.json"
+
+    config, errors = settings.load(path)
+    assert errors == []
+    assert config.sound_on_trigger is False
+    assert json.loads(path.read_text(encoding="utf-8"))["sound_on_trigger"] is False
+
+    settings.save(settings.Settings(sound_on_trigger=True), path)
+    loaded, errors = settings.load(path)
+
+    assert errors == []
+    assert loaded.sound_on_trigger is True
+    assert json.loads(path.read_text(encoding="utf-8"))["sound_on_trigger"] is True
+
+
+def test_an_old_file_without_the_sound_key_loads_it_off(tmp_path):
+    """v2-03's file has no key: it loads as false, and nothing is rewritten."""
+    path = tmp_path / "settings.json"
+    before = write_settings(path, settings_dict())
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.sound_on_trigger is False
+    assert path.read_text(encoding="utf-8") == before
+
+
+@pytest.mark.parametrize("value", [1, 0, "true", None, [], {}])
+def test_an_invalid_sound_on_trigger_is_off_with_one_error(tmp_path, value):
+    """Only a JSON boolean is accepted: anything else -> false + ONE error."""
+    path = tmp_path / "settings.json"
+    before = write_settings(path, settings_dict(sound_on_trigger=value))
+
+    config, errors = settings.load(path)
+
+    assert errors == ["sound_on_trigger must be true or false, using false"]
+    assert config.sound_on_trigger is False
+    assert path.read_text(encoding="utf-8") == before      # never rewritten
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
new file mode 100644
index 0000000..2d49c43
--- /dev/null
+++ b/tests/test_settings_tab.py
@@ -0,0 +1,305 @@
+"""The Settings tab (v2-04, design/ui-v2.html `#p-settings`): three cards.
+
+Real CustomTkinter on the pytest main thread with a withdrawn root, real files
+under tmp_path, the real controller. The mic list is this PC's real one (a
+query, never a stream) and About's "Open" goes through an INJECTED opener, so
+Explorer is never started (L27). A tree without the tab fails as a plain
+assertion (L18), never as a load error.
+"""
+
+import json
+import os
+import threading
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import listener
+import version
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+SETTINGS_API = ("mic_menu", "mic_refresh_button", "settings_level_bar",
+                "settings_level_db_label", "sound_switch", "sound_notice_label",
+                "about_version_label", "about_model_label", "about_path_label",
+                "open_settings_button", "settings_file", "settings_titles",
+                "setting_rows", "theme_selector", "autostart_switch")
+
+
+def write_settings(path, commands=None, **extra):
+    data = {"commands": ONE_COMMAND if commands is None else commands}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def written(path):
+    return json.loads(path.read_text(encoding="utf-8"))
+
+
+def require_settings(window):
+    """The window with the Settings tab, or a plain assertion (L18)."""
+    for name in SETTINGS_API:
+        if not hasattr(window, name):
+            pytest.fail("the Settings tab is not built yet", pytrace=False)
+    return window
+
+
+def open_settings_tab(window):
+    """Click the Settings segment the way a real click does."""
+    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
+    return window
+
+
+@pytest.fixture(scope="session")
+def settings_root():
+    """ONE withdrawn CTk root for this module (a fresh interpreter per test flakes)."""
+    return app_helpers.tk_root()
+
+
+@pytest.fixture
+def windows(settings_root):
+    made = []
+
+    def build(made_controller, **kwargs):
+        window = app_helpers.make_window(made_controller, root=settings_root,
+                                         **kwargs)
+        made.append(window)
+        return window
+
+    yield build
+    for window in made:
+        app_helpers.discard_window(window, settings_root)
+
+
+# ---- the three cards -----------------------------------------------------
+
+def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
+                                                               windows):
+    """MICROPHONE, GENERAL, ABOUT, and the two new General rows' wording."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+
+        assert [label.cget("text") for label in window.settings_titles] == [
+            "MICROPHONE", "GENERAL", "ABOUT"]
+
+        titles = {key: row[0].cget("text")
+                  for key, row in window.setting_rows.items()}
+        subtitles = {key: row[1].cget("text") if row[1] is not None else ""
+                     for key, row in window.setting_rows.items()}
+        assert titles == {"autostart": "Start with Windows",
+                          "sound": "Sound on trigger",
+                          "appearance": "Appearance"}
+        assert subtitles == {"autostart": "Runs in the tray after you sign in",
+                             "sound": "A short click when a command fires",
+                             "appearance": ""}
+    finally:
+        controller.exit()
+
+
+def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
+                                                             windows):
+    """Version is version.VERSION; the model names the folder the app opens."""
+    path = write_settings(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    opened = []
+    window = windows(controller, open_settings=opened.append)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+
+        assert window.about_version_label.cget("text") == version.VERSION
+        expected = os.path.basename(
+            listener.resolve_model_path(listener.MODEL_PATH))
+        assert window.about_model_label.cget("text") == expected + " \u00b7 offline"
+
+        # The path is the controller's own file; the label shows it or an
+        # ellipsized prefix of it (CTk 6.0.0 has no tooltip to hold the rest).
+        assert window.settings_file == str(path)
+        shown = window.about_path_label.cget("text")
+        assert shown == str(path) or (shown.endswith("\u2026")
+                                      and str(path).startswith(shown[:-1]))
+        font = window.about_path_label.cget("font")
+        assert font.measure(shown) <= app_helpers.tray_module(
+            "window").ABOUT_PATH_WIDTH
+
+        window.open_settings_folder_clicked()
+        assert opened == [os.path.dirname(str(path))]
+    finally:
+        controller.exit()
+
+
+def test_the_path_ellipsis_is_measured_in_pixels(tmp_path, model, windows):
+    """A long path is cut to the column width, not to a character count."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        font = window.about_path_label.cget("font")
+        short = "%APPDATA%\\VoiceCommands\\settings.json"   # the design's own line
+
+        assert window._ellipsize_px(short, font, window_module.ABOUT_PATH_WIDTH) == short
+
+        long_text = "C:\\Users\\me\\" + ("a-very-long-folder-name\\" * 8) + "settings.json"
+        shown = window._ellipsize_px(long_text, font, window_module.ABOUT_PATH_WIDTH)
+
+        assert shown.endswith("\u2026")
+        assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
+        assert long_text.startswith(shown[:-1])
+    finally:
+        controller.exit()
+
+
+# ---- General: sound on trigger ------------------------------------------
+
+def test_the_sound_switch_follows_the_file_and_saves_through_the_one_apply(
+        tmp_path, model, windows):
+    """settled from settings.json; a click saves it and the controller obeys."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+        assert window.sound_switch.get() == 1          # the saved true
+
+        window.sound_switch.toggle()                   # what a real click runs
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["sound_on_trigger"] is False
+        assert controller.editor_state()["sound_on_trigger"] is False
+        assert window.sound_switch.get() == 0
+        assert window.sound_notice_label.cget("text") == ""
+
+        window.sound_switch.toggle()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert written(path)["sound_on_trigger"] is True
+        assert controller.sound_on_trigger is True
+    finally:
+        controller.exit()
+
+
+def test_a_sound_pick_over_a_broken_file_is_put_back_and_explained(
+        tmp_path, model, windows):
+    """No save over a broken file: the switch reverts and the notice says why."""
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+    window_module = app_helpers.tray_module("window")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+        window.drain()
+        assert controller.editor_state()["errors"]
+
+        window.sound_switch.toggle()
+
+        assert window.sound_switch.get() == 0
+        assert window.sound_notice_label.cget("text") == (
+            window_module.SOUND_BROKEN_SETTINGS)
+        assert path.read_text(encoding="utf-8") == "{not json"
+    finally:
+        controller.exit()
+
+
+# ---- the meter -----------------------------------------------------------
+
+def test_the_settings_meter_polls_only_while_its_tab_is_visible(tmp_path, model,
+                                                               windows):
+    """Its own `level:settings` key: hidden = 0 polls, visible = the latest level."""
+    window_module = app_helpers.tray_module("window")
+    path = write_settings(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        require_settings(window)
+        calls = []
+        real = window._render_settings_level
+
+        def counting():
+            calls.append(1)
+            real()
+
+        window._render_settings_level = counting
+
+        # Hidden (never mapped, L27): an idle drain must not touch it, and the
+        # first drain is the one that renders the controller's paused state.
+        window.drain()
+        assert calls == []
+        assert window.settings_level_bar.get() == 0
+
+        window._listening = True                 # the state the last render showed
+        controller.level = 0.4
+
+        # Visible on the Settings tab.
+        window._visible = True
+        window.current_tab = window_module.SETTINGS_TAB
+        window.drain()
+        assert calls == [1]
+        assert abs(window.settings_level_bar.get() - 0.4) < 1e-6
+        assert window.settings_level_db_label.cget("text") == "-8 dB"
+
+        # Another tab: the Activity meter is polled, this one is not.
+        window.current_tab = window_module.ACTIVITY_TAB
+        controller.level = 0.6
+        window.drain()
+        assert len(calls) == 1
+        assert abs(window.level_bar.get() - 0.6) < 1e-6
+    finally:
+        controller.exit()
+
+
+# ---- opening the tab costs no model load and no registry read -----------
+
+def test_opening_settings_loads_the_file_without_the_model_or_the_run_key(
+        tmp_path, monkeypatch):
+    """ensure_settings_ready: settings.json only -- no vcv-model, no Run key."""
+    autostart = app_helpers.tray_module("autostart")
+    settings_module = app_helpers.tray_module("settings")
+    touched = []
+
+    def forbidden(*args, **kwargs):
+        touched.append(args)
+        raise AssertionError("the Settings tab touched the autostart Run key")
+
+    for name in ("is_enabled", "reason", "read_value", "enable", "disable"):
+        monkeypatch.setattr(autostart, name, forbidden)
+
+    # The real %APPDATA% path is never resolved: the controller was given one.
+    appdata_reads = []
+
+    def forbid_path(*args, **kwargs):
+        appdata_reads.append(args)
+        raise AssertionError("the Settings tab resolved the real APPDATA path")
+
+    monkeypatch.setattr(settings_module, "default_path", forbid_path)
+
+    controller_module = app_helpers.tray_module("controller")
+    path = write_settings(tmp_path / "settings.json")
+    controller = controller_module.AppController(settings_path=path)
+    window = app_helpers.make_window(controller)
+    try:
+        require_settings(window)
+        open_settings_tab(window)
+
+        assert controller.settings is not None
+        assert controller.settings_errors == []
+        assert controller.model is None
+        assert [thread for thread in threading.enumerate()
+                if thread.name == "vcv-model"] == []
+        assert touched == []
+        assert appdata_reads == []
+    finally:
+        controller.exit()
+        window.close()
diff --git a/tests/test_sound.py b/tests/test_sound.py
new file mode 100644
index 0000000..c1548ab
--- /dev/null
+++ b/tests/test_sound.py
@@ -0,0 +1,232 @@
+"""Sound on trigger (v2-04): a FIRED command plays one click on `vcv-sound`.
+
+Everything is real except the sound itself: the real AppController, the real
+Listener on the session's real Vosk model and the WAV fixtures, and an INJECTED
+player that records its calls instead of playing (L27: a test never plays real
+sound). The player is installed through `use_sound_player`, reached through a
+guarded `getattr`, so a tree without the feature fails as a plain assertion and
+never as a load error (L18).
+
+The click itself: CPython's winsound "does not support playing from a memory
+image asynchronously, so a combination of this flag [SND_MEMORY] and SND_ASYNC
+will raise RuntimeError" (Python 3.12 docs, library/winsound.html, SND_MEMORY
+note), so `SoundPlayer.play_click()` is a BLOCKING call and the controller must
+run it on its own thread. The sleeping-player test measures that.
+"""
+
+import json
+import threading
+import time
+import wave
+import io
+
+import pytest
+
+import app_helpers
+
+ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
+                "min_confidence": 0.9, "cooldown_sec": 3}]
+
+
+def write_settings(path, **extra):
+    data = {"commands": ONE_COMMAND}
+    data.update(extra)
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path
+
+
+def make_controller(path, model, fixture):
+    """A real AppController whose Listener decodes one WAV fixture."""
+    controller_module = app_helpers.tray_module("controller")
+    listener_module = app_helpers.tray_module("listener")
+
+    def factory(config, events, stop_event):
+        return listener_module.Listener(
+            events=events, stop_event=stop_event, send_key=app_helpers.Sender(),
+            audio_source=app_helpers.wav_chunks(fixture), model=model,
+            commands=config.commands)
+
+    return controller_module.AppController(settings_path=path,
+                                           listener_factory=factory)
+
+
+class RecordingPlayer:
+    """The injected player: records the thread it ran on, never plays a sound."""
+
+    def __init__(self, sleep=0.0):
+        self.calls = []
+        self.sleep = sleep
+
+    def play_click(self):
+        self.calls.append(threading.current_thread().name)
+        if self.sleep:
+            time.sleep(self.sleep)
+
+
+class ExplodingPlayer:
+    """A sound device that refuses: the controller logs it, once."""
+
+    def __init__(self):
+        self.calls = 0
+
+    def play_click(self):
+        self.calls += 1
+        raise RuntimeError("no sound device")
+
+
+def record(controller, sleep=0.0):
+    """Install the recording player, or fail as a plain assertion (L18)."""
+    seam = getattr(controller, "use_sound_player", None)
+    if seam is None:
+        pytest.fail("sound on trigger is not built yet", pytrace=False)
+    player = RecordingPlayer(sleep)
+    seam(player)
+    return player
+
+
+# ---- the regression ------------------------------------------------------
+
+def test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once(tmp_path, model):
+    """REGRESSION: V2_04_SOUND_REG - one fired phrase, one click, off the listener.
+
+    The settings file asks for the click; the real Listener fires the real
+    phrase fixture exactly once, and the player is called once, from the
+    controller's own `vcv-sound` thread -- never from the recognition thread.
+    """
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = make_controller(path, model, "phrase.wav")
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.last_trigger is not None,
+                                      timeout=10)
+        assert app_helpers.wait_until(lambda: bool(player.calls), timeout=5), (
+            "the fired command played no click")
+        time.sleep(0.2)                        # room for a second, wrong, click
+    finally:
+        controller.exit()
+
+    assert player.calls == ["vcv-sound"]
+    assert controller.sound_on_trigger is True
+
+
+def test_the_switch_off_plays_nothing(tmp_path, model):
+    """sound_on_trigger false (the default): the same fire, no player call."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=False)
+    controller = make_controller(path, model, "phrase.wav")
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.last_trigger is not None,
+                                      timeout=10)
+        time.sleep(0.3)
+        assert player.calls == []
+    finally:
+        controller.exit()
+
+
+def test_a_cooldown_repeat_plays_nothing_extra(tmp_path, model):
+    """The phrase twice inside the cooldown: one fire, one click."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = make_controller(path, model, "phrase_twice.wav")
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: len(controller.history) >= 2,
+                                      timeout=10)
+        outcomes = [entry["outcome"] for entry in controller.history]
+        assert outcomes[0] == "fired"
+        assert outcomes[1].startswith("ignored")
+        time.sleep(0.3)
+        assert player.calls == ["vcv-sound"]
+    finally:
+        controller.exit()
+
+
+def test_an_ignored_event_plays_nothing(tmp_path, model):
+    """An "ignored" event is not a fired command: no click."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = make_controller(path, model, "other.wav")
+    player = record(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        controller.events.put({"type": "ignored", "phrase": "discord clip that",
+                               "hotkey": "alt+c", "confidence": 0.4,
+                               "reason": "low-confidence"})
+        assert app_helpers.wait_until(lambda: len(controller.history) == 1)
+        time.sleep(0.2)
+        assert controller.history[0]["outcome"].startswith("ignored")
+        assert player.calls == []
+    finally:
+        controller.exit()
+
+
+def test_a_sleeping_player_does_not_delay_the_next_recognition(tmp_path, model):
+    """A 2 s blocking player runs on `vcv-sound`; the listener moves on at once.
+
+    The two results of `phrase_twice.wav` (a fire, then the cooldown repeat) are
+    recorded with `time.time()`; if the click ran on the recognition path the
+    second entry would trail the first by the player's 2 s sleep. Measured here:
+    0.06 s apart with the sleeping player.
+    """
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = make_controller(path, model, "phrase_twice.wav")
+    player = record(controller, sleep=2.0)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: len(controller.history) >= 2,
+                                      timeout=10)
+        entries = list(controller.history)
+        assert entries[0]["outcome"] == "fired"
+        assert entries[1]["outcome"].startswith("ignored")
+        gap = entries[1]["time"] - entries[0]["time"]
+        assert gap < 0.5, f"the next result waited {gap:.2f}s for the sound"
+        assert app_helpers.wait_until(lambda: bool(player.calls))
+        assert player.calls == ["vcv-sound"]
+    finally:
+        controller.exit()
+
+
+def test_a_player_error_is_logged_once_and_never_breaks_the_dispatch(
+        tmp_path, model):
+    """A raising player: one error line, and the next event is still dispatched."""
+    path = write_settings(tmp_path / "settings.json", sound_on_trigger=True)
+    controller = make_controller(path, model, "other.wav")
+    seam = getattr(controller, "use_sound_player", None)
+    if seam is None:
+        pytest.fail("sound on trigger is not built yet", pytrace=False)
+    player = ExplodingPlayer()
+    seam(player)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        for _ in range(2):
+            controller.events.put({"type": "triggered", "phrase": "discord clip that",
+                                   "hotkey": "alt+c", "confidence": 1.0})
+        assert app_helpers.wait_until(lambda: player.calls == 2, timeout=5)
+        controller.events.put({"type": "warning", "message": "after the sound"})
+        assert app_helpers.wait_until(
+            lambda: "after the sound" in controller.snapshot()["warnings"])
+        sound_errors = [line for line in controller.errors
+                        if line.startswith("sound: ")]
+        assert len(sound_errors) == 1, controller.errors
+    finally:
+        controller.exit()
+
+
+# ---- the WAV itself ------------------------------------------------------
+
+def test_the_generated_click_is_a_valid_wav():
+    """~30 ms of mono 16-bit audio at the listener's rate, parseable by `wave`."""
+    sounds = app_helpers.tray_module("sounds")
+    data = sounds.click_wav()
+
+    with wave.open(io.BytesIO(data), "rb") as handle:
+        assert handle.getnchannels() == 1
+        assert handle.getsampwidth() == 2
+        assert handle.getframerate() == sounds.SAMPLE_RATE
+        frames = handle.getnframes()
+    duration_ms = frames / sounds.SAMPLE_RATE * 1000
+    assert 20 <= duration_ms <= 60, f"the click is {duration_ms:.0f} ms"
+    assert len(data) == 44 + frames * 2        # the canonical WAV header is 44 B
diff --git a/tests/test_tray.py b/tests/test_tray.py
index bc18530..396defa 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -50,19 +50,30 @@ def test_images_are_64_square_and_differ_per_state():
 
 
 def test_menu_has_status_listening_autostart_open_and_exit(tray, controller):
-    """Exactly five entries: status, the two toggles, the window and Exit."""
+    """The design's order: status, rule, Open window, the two toggles, rule, Exit.
+
+    `pystray.Menu.__iter__` keeps INTERIOR separators and drops head/tail or
+    consecutive ones (_base.py:657-691), so the two rules survive here exactly
+    as Explorer draws them (MFT_SEPARATOR, _win32.py:301-305).
+    """
+    import pystray
+
     items = list(tray.icon.menu)
 
-    assert [item.text for item in items] == ["paused", "Listening",
-                                             "Start with Windows", "Open window",
-                                             "Exit"]
+    assert [item.text for item in items] == ["paused", "- - - -", "Open window",
+                                             "Listening", "Start with Windows",
+                                             "- - - -", "Exit"]
+    assert [index for index, item in enumerate(items)
+            if item is pystray.Menu.SEPARATOR] == [1, 5]
     # "Start with Windows" is disabled here because this process is not the
     # frozen .exe (autostart.py: a Run key must never point at python.exe).
-    assert [item.enabled for item in items] == [False, True, False, True, True]
-    assert items[2].checked is False
+    assert [item.enabled for item in items] == [False, True, True, True, False,
+                                               True, True]
+    assert items[4].checked is False
     # A left click on the icon runs the default item: "Open window" (pystray's
     # Menu.__call__ picks the item whose `default` is true).
-    assert [item.default for item in items] == [False, False, False, True, False]
+    assert [item.default for item in items] == [False, False, True, False, False,
+                                                False, False]
 
 
 def test_open_window_calls_the_injected_callback(controller):
@@ -99,17 +110,21 @@ def test_exit_hands_the_shutdown_to_the_injected_callback(controller):
 
 def test_checked_follows_the_controller(tray, controller):
     """The checked state tracks `listening` without anyone rebuilding the menu."""
-    items = list(tray.icon.menu)
-    assert items[1].checked is False
+    def item(text):
+        return [entry for entry in tray.icon.menu if entry.text == text][0]
+
+    listening_item = item("Listening")
+    status_item = list(tray.icon.menu)[0]
+    assert listening_item.checked is False
 
-    items[1](tray.icon)                          # the menu's own action: toggle on
+    listening_item(tray.icon)                    # the menu's own action: toggle on
     assert app_helpers.wait_until(lambda: controller.state == "listening")
-    assert items[1].checked is True
-    assert items[0].text == "listening (1 command)"
+    assert listening_item.checked is True
+    assert status_item.text == "listening (1 command)"
 
-    items[1](tray.icon)                          # and off again
+    listening_item(tray.icon)                    # and off again
     assert app_helpers.wait_until(lambda: controller.listening is False)
-    assert items[1].checked is False
+    assert listening_item.checked is False
 
 
 def test_refresh_maps_the_error_state_to_the_red_image(controller, tray, tmp_path):
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index 7147db5..6279db7 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -205,7 +205,8 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
         write_settings(bad_path, ONE_COMMAND)
         tray = app_helpers.make_tray(error_controller)
         try:
-            item = list(tray.icon.menu)[1]
+            item = next(entry for entry in tray.icon.menu
+                        if entry.text == "Listening")
             worker = threading.Thread(target=item, args=(tray.icon,))
             worker.start()
             worker.join(timeout=15)
@@ -335,7 +336,7 @@ def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
         assert window.theme_selector.cget("fg_color") == tokens.SURFACE_2
         assert window.theme_selector.cget("selected_color") == tokens.SURFACE_3
         assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
-        assert window.mic_apply_button.cget("hover_color") == tokens.ACCENT_2
+        assert window.add_button.cget("hover_color") == tokens.ACCENT_2
         # the one-pixel footer rule carries --border
         rules = [child for child in window.root.winfo_children()
                  if child.cget("height") == 1]
diff --git a/tests/test_window.py b/tests/test_window.py
index faf0d45..a86dd4c 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -362,7 +362,8 @@ def test_the_switch_click_returns_at_once_and_follows_the_state(controller, wind
     tray_module = app_helpers.tray_module("tray")
     tray = app_helpers.make_tray(controller)
     try:
-        listening_item = list(tray.icon.menu)[1]
+        listening_item = next(entry for entry in tray.icon.menu
+                              if entry.text == "Listening")
         worker = threading.Thread(target=listening_item, args=(tray.icon,))
         worker.start()
         worker.join(timeout=10)
diff --git a/tray.py b/tray.py
index 27fd0fe..cd48c50 100644
--- a/tray.py
+++ b/tray.py
@@ -119,15 +119,26 @@ class TrayIcon:
             self.icon.title = title
 
     def _menu(self):
+        """The design's menu order (design/ui-v2.html `renderTray`, :507-511).
+
+        status (disabled), separator, Open window (default), Listening,
+        Start with Windows, separator, Exit. `pystray.Menu.SEPARATOR` is one
+        shared `MenuItem('- - - -', None)` (_base.py:607); `Menu.__iter__`
+        keeps interior separators and drops head/tail or consecutive ones
+        (_visible_items, _base.py:657-691), and Windows draws it as
+        MFT_SEPARATOR (_win32.py:301-305).
+        """
         return pystray.Menu(
             pystray.MenuItem(lambda item: self.controller.status_text, None,
                              enabled=False),
+            pystray.Menu.SEPARATOR,
+            pystray.MenuItem("Open window", self._open, default=True),
             pystray.MenuItem("Listening", self._toggle,
                              checked=lambda item: self.controller.listening),
             pystray.MenuItem("Start with Windows", self._autostart,
                              checked=lambda item: self.controller.autostart_enabled,
                              enabled=lambda item: self.controller.autostart_available),
-            pystray.MenuItem("Open window", self._open, default=True),
+            pystray.Menu.SEPARATOR,
             pystray.MenuItem("Exit", self._exit))
 
     def _setup(self, icon):
diff --git a/window.py b/window.py
index 2b945b4..f520ef0 100644
--- a/window.py
+++ b/window.py
@@ -89,6 +89,7 @@ The v2 shell (v2-01), MEASURED in the same CustomTkinter 6.0.0:
 
 import gc
 import math
+import os
 import queue
 import threading
 import time
@@ -101,9 +102,10 @@ import autostart
 import icons
 import settings
 import ui_theme
+import version
 import widgets
 from controller import STATE_ERROR, STATE_LISTENING, STATE_PAUSED
-from listener import input_device_names, unknown_words
+from listener import input_device_names, resolve_model_path, unknown_words
 
 TITLE = "Voice Commands"
 GEOMETRY = "480x660"       # the v2 window (design/ui-v2.html .window)
@@ -190,6 +192,30 @@ THEME_SAVE_RUNNING = ("the theme was not saved: a save is already running, so "
 THEME_NOT_LOADED = ("the theme was not saved: the settings are still loading, "
                     "so pick it again in a moment")
 
+# ---- the Settings tab (v2-04, design #p-settings) --------------------------
+SETTINGS_HELP = ("Speak to test. The bar should move; the app listens only for "
+                 "your phrases.")
+AUTOSTART_SUBTITLE = "Runs in the tray after you sign in"
+SOUND_TITLE = "Sound on trigger"
+SOUND_SUBTITLE = "A short click when a command fires"
+APPEARANCE_TITLE = "Appearance"
+ABOUT_VERSION_TITLE = "Version"
+ABOUT_MODEL_TITLE = "Speech model"
+ABOUT_SETTINGS_TITLE = "Settings file"
+ABOUT_OFFLINE = " \u00b7 offline"      # the design's `.v`: "<model> \u00b7 offline"
+OPEN_SETTINGS = "Open"
+# The .kv grid's value column, in DESIGN pixels (CTkFont sizes are unscaled
+# pixels, ctk_font.py:38-43; the widget scales both the column and the text).
+ABOUT_PATH_WIDTH = 240
+# A sound pick that cannot be saved is put back and explained, like the theme.
+SOUND_NOT_SAVED = "the sound setting was not saved"
+SOUND_BROKEN_SETTINGS = ("the sound setting was not saved: settings.json could "
+                         "not be loaded, so nothing may be written over it")
+SOUND_SAVE_RUNNING = ("the sound setting was not saved: a save is already "
+                      "running, so flip it again in a moment")
+SOUND_NOT_LOADED = ("the sound setting was not saved: the settings are still "
+                    "loading, so flip it again in a moment")
+
 # ---- the Activity tab (v2-02, design #p-activity) --------------------------
 LISTENING_STOPPED = "Listening stopped."
 TRY_AGAIN = "Try again"
@@ -238,12 +264,18 @@ AUTOSTART_UNAVAILABLE = autostart.AVAILABLE_IN_EXE   # ONE copy of the user stri
 class StatusWindow:
     """The one window of the app, for one AppController."""
 
-    def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS):
+    def __init__(self, controller, root=None, on_exit=None, drain_ms=DRAIN_MS,
+                 open_settings=None):
         self.tk_violations = []         # (thread name, method) for an off-main Tk call
         self._assert_main_thread()
         self.controller = controller
         self.on_exit = on_exit
         self.drain_ms = drain_ms
+        # About's Open shows the settings FOLDER: `os.startfile` hands it to the
+        # shell (https://docs.python.org/3/library/os.html#os.startfile), and an
+        # injected opener keeps Explorer out of the tests (L27).
+        self._open_settings = (os.startfile if open_settings is None
+                               else open_settings)
         self.requests = queue.Queue()   # written from any thread, read by drain()
         # The Activity tab (v2-02): the banners on show, the Recent rows (built
         # once, then UPDATED in place), and the last trigger the card shows.
@@ -298,6 +330,22 @@ class StatusWindow:
         # the design's default is shown.
         self.current_theme = settings.DEFAULT_THEME
         self.theme_selector = None      # built with the Settings panel
+        # The v2-04 Settings tab: the sound switch, its notice, the About card
+        # (the real settings path, ellipsized by pixel width) and the tab's own
+        # meter pair (its cache key is "level:settings", the Activity one keeps
+        # "level").
+        self.sound_switch = None
+        self.sound_message = ""
+        self.settings_titles = []       # the three card labels (MICROPHONE...)
+        self.setting_rows = {}          # "autostart"/"sound"/"appearance" rows
+        self._sound_requested = None    # the value the last switch click asked for
+        self.settings_level_bar = None
+        self.settings_level_db_label = None
+        self.about_version_label = None
+        self.about_model_label = None
+        self.about_path_label = None
+        self.open_settings_button = None
+        self.settings_file = None       # the full path the About card names
         self._visible = False
         self._listening = False
         self._breathe_job = None
@@ -391,6 +439,10 @@ class StatusWindow:
             # reads plus a cached configure, never a whole repaint.
             self._render_level()
             self._render_age()
+        elif self._visible and self.current_tab == SETTINGS_TAB:
+            # The Settings tab's copy of the meter, polled on its OWN cache key
+            # and only while THAT tab is on screen (0 polls while hidden).
+            self._render_settings_level()
         if self._exit_requested:
             self._shutdown()
         elif self._running:
@@ -613,15 +665,7 @@ class StatusWindow:
         meter_row.grid(row=1, column=0, columnspan=2, sticky="ew", padx=14,
                        pady=(0, 14))
         meter_row.grid_columnconfigure(0, weight=1)
-        self.level_bar = ctk.CTkProgressBar(
-            meter_row, height=8, corner_radius=4, border_width=0,
-            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.OK)
-        self.level_bar.grid(row=0, column=0, sticky="ew")
-        self.level_bar.set(0)
-        self.level_db_label = ctk.CTkLabel(
-            meter_row, text=LEVEL_OFF, width=44, anchor="e",
-            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
-        self.level_db_label.grid(row=0, column=1, padx=(10, 0))
+        self.level_bar, self.level_db_label = self._build_meter(meter_row)
 
         # ---- Recent ------------------------------------------------------
         recent_card = self._card(scroller, 3)
@@ -652,6 +696,26 @@ class StatusWindow:
         card.grid_columnconfigure(0, weight=1)
         return card
 
+    def _build_meter(self, row_frame):
+        """The design's .meter-row (bar + dB cell) inside `row_frame`.
+
+        ONE builder for both copies of the meter (Activity and Settings): the
+        bar height, radius and colours stay the design's, and the two views
+        differ only in which (bar, label) pair they poll and under which cache
+        key, so the Activity meter's behaviour is unchanged.
+        """
+        self._assert_main_thread()
+        bar = ctk.CTkProgressBar(
+            row_frame, height=8, corner_radius=4, border_width=0,
+            fg_color=ui_theme.SURFACE_2, progress_color=ui_theme.OK)
+        bar.grid(row=0, column=0, sticky="ew")
+        bar.set(0)
+        label = ctk.CTkLabel(
+            row_frame, text=LEVEL_OFF, width=44, anchor="e",
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=ui_theme.MUTED)
+        label.grid(row=0, column=1, padx=(10, 0))
+        return bar, label
+
     @staticmethod
     def _card_label(parent, text):
         """The design's .label: 11 px bold uppercase, muted."""
@@ -741,10 +805,14 @@ class StatusWindow:
         return label
 
     def _build_settings(self, tab):
-        """The Settings panel: the microphone, the App section and the theme.
-
-        Moved here from the v1 editor (v2-01 item 3); every widget keeps its
-        name and behaviour, only its parent frame changed.
+        """The Settings tab (design #p-settings): MICROPHONE, GENERAL, ABOUT.
+
+        The Microphone card is the v1-01b picker (a saved device NAME, the
+        Windows default, the "(not connected)" label) plus the design's refresh
+        icon and its own copy of the Activity meter; a dropdown pick applies at
+        once through the SAME serialised apply path (`mic_apply_clicked`). The
+        General card keeps the Start-with-Windows switch (v1-03) and the
+        Dark/Light/System control (v2-01) and adds Sound on trigger (v2-04).
         """
         self._assert_main_thread()
         tab.grid_columnconfigure(0, weight=1)
@@ -753,62 +821,93 @@ class StatusWindow:
         scroller.grid(row=0, column=0, sticky="nsew", padx=4, pady=4)
         scroller.grid_columnconfigure(0, weight=1)
 
-        # The Microphone section (v1-01b): one host API's input devices, the
-        # Windows default, and an Apply that goes through the SAME apply path.
-        microphone = ctk.CTkFrame(scroller, fg_color="transparent")
-        microphone.grid(row=0, column=0, sticky="ew", pady=(4, 2))
-        microphone.grid_columnconfigure(0, weight=1)
-        ctk.CTkLabel(microphone, text="Microphone", anchor="w",
-                     font=ui_theme.font(12, "bold")).grid(
-            row=0, column=0, columnspan=3, sticky="ew")
-        self.mic_menu = ctk.CTkOptionMenu(microphone, values=[MIC_DEFAULT],
-                                          width=250, dynamic_resizing=False)
-        self.mic_menu.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 4))
+        # ---- Microphone --------------------------------------------------
+        microphone = self._settings_card(scroller, 0, "MICROPHONE")
+        self.mic_menu = ctk.CTkOptionMenu(
+            microphone, values=[MIC_DEFAULT], dynamic_resizing=False,
+            command=self._on_mic_selected,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            corner_radius=ui_theme.RADIUS_S,
+            fg_color=ui_theme.SURFACE_2, button_color=ui_theme.SURFACE_2,
+            button_hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
+            dropdown_fg_color=ui_theme.SURFACE_2,
+            dropdown_hover_color=ui_theme.SURFACE_3,
+            dropdown_text_color=ui_theme.TEXT)
+        self.mic_menu.grid(row=1, column=0, sticky="ew", padx=(14, 6))
+        # The design's .icon-btn: the refresh arrow, icon-only (no label).
         self.mic_refresh_button = ctk.CTkButton(
-            microphone, text="Refresh", width=70, fg_color=ui_theme.SURFACE_2,
-            hover_color=ui_theme.SURFACE_3, text_color=ui_theme.TEXT,
-            corner_radius=ui_theme.RADIUS_S, border_width=0,
+            microphone, text="\u21bb", width=28, height=28,
+            fg_color=ui_theme.SURFACE_2, hover_color=ui_theme.SURFACE_3,
+            text_color=ui_theme.TEXT, corner_radius=ui_theme.RADIUS_S,
+            border_width=0, font=ui_theme.font(ui_theme.FONT_BASE),
             command=self.refresh_microphones_clicked)
-        self.mic_refresh_button.grid(row=1, column=2, padx=(4, 0))
-        self.mic_apply_button = ctk.CTkButton(microphone, text="Apply", width=70,
-                                             fg_color=ui_theme.ACCENT,
-                                             hover_color=ui_theme.ACCENT_2,
-                                             text_color="#ffffff",
-                                             corner_radius=ui_theme.RADIUS_S,
-                                             command=self.mic_apply_clicked)
-        self.mic_apply_button.grid(row=2, column=0, sticky="w")
-        self.mic_notice_label = ctk.CTkLabel(microphone, text="", anchor="w",
-                                             justify="left", wraplength=260,
-                                             text_color=MUTED)
-        self.mic_notice_label.grid(row=2, column=1, columnspan=2, sticky="ew")
-
-        # The App section (v1-03): "Start with Windows" is the HKCU Run key, not
-        # a Startup-folder script. From source the switch is DISABLED (a Run key
-        # must never point at python.exe + app.py); the reason label says why.
-        application = ctk.CTkFrame(scroller, fg_color="transparent")
-        application.grid(row=1, column=0, sticky="ew", pady=(10, 2))
-        application.grid_columnconfigure(1, weight=1)
-        ctk.CTkLabel(application, text="App", anchor="w",
-                     font=ui_theme.font(12, "bold")).grid(
-            row=0, column=0, columnspan=2, sticky="ew")
-        self.autostart_switch = ctk.CTkSwitch(application, text=AUTOSTART_TITLE,
-                                              command=self._on_autostart_switch)
-        self.autostart_switch.grid(row=1, column=0, sticky="w")
+        self.mic_refresh_button.grid(row=1, column=1, sticky="e", padx=(0, 14))
+        meter_row = ctk.CTkFrame(microphone, fg_color="transparent")
+        meter_row.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14,
+                       pady=(10, 0))
+        meter_row.grid_columnconfigure(0, weight=1)
+        self.settings_level_bar, self.settings_level_db_label = \
+            self._build_meter(meter_row)
+        ctk.CTkLabel(microphone, text=SETTINGS_HELP, anchor="w",
+                     justify="left", wraplength=380,
+                     font=ui_theme.font(ui_theme.FONT_LABEL),
+                     text_color=ui_theme.MUTED).grid(
+            row=3, column=0, columnspan=2, sticky="ew", padx=14, pady=(6, 0))
+        self.mic_notice_label = ctk.CTkLabel(
+            microphone, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.mic_notice_label.grid(row=4, column=0, columnspan=2, sticky="ew",
+                                   padx=14, pady=(4, 12))
+
+        # ---- General -----------------------------------------------------
+        general = self._settings_card(scroller, 1, "GENERAL", pady=(12, 4))
+
+        # Start with Windows (v1-03): the HKCU Run key, not a Startup-folder
+        # script. From source the switch is DISABLED (a Run key must never point
+        # at python.exe + app.py); the reason label says why.
+        autostart_row = self._setting_row(general, 1, AUTOSTART_TITLE,
+                                          AUTOSTART_SUBTITLE, key="autostart")
+        self.autostart_switch = ctk.CTkSwitch(
+            autostart_row, text="", width=44, switch_width=44,
+            switch_height=24, corner_radius=12,
+            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
+            button_color="#ffffff", button_hover_color="#ffffff",
+            command=self._on_autostart_switch)
+        self.autostart_switch.grid(row=0, column=1, rowspan=2, sticky="e",
+                                   padx=(12, 0))
         self.autostart_reason_label = ctk.CTkLabel(
-            application, text="", anchor="w", justify="left", wraplength=200,
-            text_color=MUTED)
-        self.autostart_reason_label.grid(row=1, column=1, sticky="ew", padx=(8, 0))
+            general, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.autostart_reason_label.grid(row=2, column=0, columnspan=2,
+                                         sticky="ew", padx=14, pady=(0, 4))
+        self._setting_rule(general, 3)
+
+        # Sound on trigger (v2-04): a saved boolean; the click itself is played
+        # by the controller on `vcv-sound`, never by the window.
+        sound_row = self._setting_row(general, 4, SOUND_TITLE, SOUND_SUBTITLE,
+                                      key="sound")
+        self.sound_switch = ctk.CTkSwitch(
+            sound_row, text="", width=44, switch_width=44,
+            switch_height=24, corner_radius=12,
+            fg_color=ui_theme.SURFACE_3, progress_color=ui_theme.ACCENT,
+            button_color="#ffffff", button_hover_color="#ffffff",
+            command=self._on_sound_switch)
+        self.sound_switch.grid(row=0, column=1, rowspan=2, sticky="e",
+                               padx=(12, 0))
+        self.sound_notice_label = ctk.CTkLabel(
+            general, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.sound_notice_label.grid(row=5, column=0, columnspan=2,
+                                     sticky="ew", padx=14, pady=(0, 4))
+        self._setting_rule(general, 6)
 
-        # The theme (v2-01 item 4): applied live, then saved through the SAME
+        # Appearance (v2-01): applied live, then saved through the SAME
         # serialised apply path (L32) so the file can never interleave.
-        appearance = ctk.CTkFrame(scroller, fg_color="transparent")
-        appearance.grid(row=2, column=0, sticky="ew", pady=(10, 2))
-        appearance.grid_columnconfigure(0, weight=1)
-        ctk.CTkLabel(appearance, text="Appearance", anchor="w",
-                     font=ui_theme.font(12, "bold")).grid(
-            row=0, column=0, sticky="ew")
+        appearance_row = self._setting_row(general, 7, APPEARANCE_TITLE,
+                                           key="appearance")
         self.theme_selector = ctk.CTkSegmentedButton(
-            appearance, values=list(THEME_VALUES), command=self._on_theme_selected,
+            appearance_row, values=list(THEME_VALUES),
+            command=self._on_theme_selected,
             font=ui_theme.font(ui_theme.FONT_SUB),
             corner_radius=ui_theme.RADIUS_S,
             fg_color=ui_theme.SURFACE_2,             # the design's .seg rail
@@ -817,13 +916,84 @@ class StatusWindow:
             unselected_color=ui_theme.SURFACE_2,
             unselected_hover_color=ui_theme.SURFACE_3,
             text_color=ui_theme.MUTED)
-        self.theme_selector.grid(row=1, column=0, sticky="w", pady=(4, 0))
+        self.theme_selector.grid(row=0, column=1, sticky="e", padx=(12, 0))
         self.theme_selector.set(THEME_LABELS.get(self.current_theme,
                                                  THEME_LABELS[settings.DEFAULT_THEME]))
-        self.theme_notice_label = ctk.CTkLabel(appearance, text="", anchor="w",
-                                               justify="left", wraplength=380,
-                                               text_color=MUTED)
-        self.theme_notice_label.grid(row=2, column=0, sticky="ew", pady=(4, 0))
+        self.theme_notice_label = ctk.CTkLabel(
+            general, text="", anchor="w", justify="left", wraplength=380,
+            font=ui_theme.font(ui_theme.FONT_LABEL), text_color=MUTED)
+        self.theme_notice_label.grid(row=8, column=0, columnspan=2, sticky="ew",
+                                     padx=14, pady=(0, 12))
+
+        # ---- About -------------------------------------------------------
+        about = self._settings_card(scroller, 2, "ABOUT", columns=3)
+        about.grid_columnconfigure(0, weight=0, minsize=110)  # the .kv key column
+        about.grid_columnconfigure(1, weight=1)         # the .kv value column
+        self.about_version_label = self._about_row(
+            about, 1, ABOUT_VERSION_TITLE, version.VERSION)
+        self.about_model_label = self._about_row(about, 2, ABOUT_MODEL_TITLE, "")
+        self.about_path_label = self._about_row(
+            about, 3, ABOUT_SETTINGS_TITLE, "")
+        self.open_settings_button = ctk.CTkButton(
+            about, text=OPEN_SETTINGS, width=44, height=22,
+            fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+            text_color=ui_theme.ACCENT, border_width=0,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.open_settings_folder_clicked)
+        self.open_settings_button.grid(row=3, column=2, sticky="e", padx=(6, 14),
+                                       pady=(2, 14))
+
+    def _settings_card(self, scroller, row, title, columns=2, pady=(12, 8)):
+        """One design card whose .label names it; the label is kept for tests."""
+        self._assert_main_thread()
+        card = self._card(scroller, row)
+        label = self._card_label(card, title)
+        label.grid(row=0, column=0, columnspan=columns, sticky="w", padx=14,
+                   pady=pady)
+        self.settings_titles.append(label)
+        return card
+
+    def _setting_row(self, parent, row, title, subtitle="", key=None):
+        """One design .set row: title + subtitle left, the control right."""
+        self._assert_main_thread()
+        frame = ctk.CTkFrame(parent, fg_color="transparent")
+        frame.grid(row=row, column=0, columnspan=2, sticky="ew", padx=14,
+                   pady=(8, 4))
+        frame.grid_columnconfigure(0, weight=1)
+        title_label = ctk.CTkLabel(frame, text=title, anchor="w",
+                                   font=ui_theme.font(),
+                                   text_color=ui_theme.TEXT)
+        title_label.grid(row=0, column=0, sticky="w")
+        subtitle_label = None
+        if subtitle:
+            subtitle_label = ctk.CTkLabel(
+                frame, text=subtitle, anchor="w",
+                font=ui_theme.font(ui_theme.FONT_SUB),
+                text_color=ui_theme.MUTED)
+            subtitle_label.grid(row=1, column=0, sticky="w", pady=(2, 0))
+        if key is not None:
+            self.setting_rows[key] = (title_label, subtitle_label)
+        return frame
+
+    def _setting_rule(self, parent, row):
+        """The design's `.set + .set { border-top: 1px solid var(--border) }`."""
+        self._assert_main_thread()
+        ctk.CTkFrame(parent, height=1, corner_radius=0,
+                     fg_color=ui_theme.BORDER).grid(
+            row=row, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 0))
+
+    def _about_row(self, parent, row, key, value):
+        """One `.kv` line: a muted key and its value; returns the value label."""
+        self._assert_main_thread()
+        ctk.CTkLabel(parent, text=key, anchor="w",
+                     font=ui_theme.font(ui_theme.FONT_SUB),
+                     text_color=ui_theme.MUTED).grid(
+            row=row, column=0, sticky="w", padx=(14, 10), pady=(0, 6))
+        label = ctk.CTkLabel(parent, text=value, anchor="w",
+                             font=ui_theme.font(ui_theme.FONT_SUB),
+                             text_color=ui_theme.TEXT)
+        label.grid(row=row, column=1, sticky="ew", padx=(0, 6), pady=(0, 6))
+        return label
 
     # ---- the tabs (main thread only) --------------------------------------
     def show_commands_tab(self):
@@ -839,21 +1009,34 @@ class StatusWindow:
         self._stop_recording()           # leaving or re-entering disarms it too
         self.current_tab = name
         self._show_frame(name)
+        if name == SETTINGS_TAB:
+            # The Settings tab shows saved values only: settings.json, never the
+            # 121 MB model (ensure_settings_ready), and the device list.
+            self.controller.ensure_settings_ready()
+            self._read_microphones()
+            self._paint_settings()
+            return
         if name != COMMANDS_TAB:
             return
         self.controller.ensure_editor_ready()   # settings now, model on vcv-model
-        if self.mic_names is None:
-            # Measured: sounddevice's 262 ms import is paid when this module is
-            # imported, the first query_devices() is 0.2 ms -- so the list is
-            # read here and the Tk thread never waits on a device query (L31).
-            try:
-                self.mic_names = input_device_names()
-            except Exception as exc:              # noqa: BLE001 - shown in the tab
-                self.mic_names = []
-                self.mic_message = MIC_UNREADABLE.format(exc)
+        self._read_microphones()
         self._paint_editor()
         self.check_model()
 
+    def _read_microphones(self):
+        """Read the device list ONCE (the Tk thread never waits on a query)."""
+        self._assert_main_thread()
+        if self.mic_names is not None:
+            return
+        # Measured: sounddevice's 262 ms import is paid when this module is
+        # imported, the first query_devices() is 0.2 ms -- so the list is read
+        # here and the Tk thread never waits on a device query (L31).
+        try:
+            self.mic_names = input_device_names()
+        except Exception as exc:              # noqa: BLE001 - shown in the tab
+            self.mic_names = []
+            self.mic_message = MIC_UNREADABLE.format(exc)
+
     def _show_frame(self, name):
         """Show one body panel and hide the other two."""
         self._assert_main_thread()
@@ -912,6 +1095,23 @@ class StatusWindow:
         self._render_microphone(state)
         self._update_form()
 
+    def _paint_settings(self):
+        """Paint the Settings tab from the loaded settings (main thread only)."""
+        self._assert_main_thread()
+        self._render_microphone(self.controller.editor_state())
+        self._render_settings()
+
+    def _render_settings(self):
+        """The Settings tab's own values: the sound switch and the About card.
+
+        Cheap and cached: it runs on every drain, but a value that did not change
+        is never reconfigured.
+        """
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        self._render_sound(state)
+        self._render_about(state)
+
     def _render_editor(self, state):
         """Rebuild the Commands list: the editor card, then one card per command.
 
@@ -1715,7 +1915,8 @@ class StatusWindow:
                                                      if mic_device is _KEEP_MIC
                                                      else mic_device),
                                          model_path=state["model_path"],
-                                         theme=state["theme"])
+                                         theme=state["theme"],
+                                         sound_on_trigger=state["sound_on_trigger"])
         self.apply_running = True
         self._apply_closes_form = closes_form
         self.apply_message = ""
@@ -1784,6 +1985,7 @@ class StatusWindow:
         self._render_autostart(snapshot)
         self._sync_commands_tab(self._count_commands(snapshot))
         self._paint_editor()
+        self._render_settings()
 
     def _render_autostart(self, snapshot):
         """The App section's switch follows the REAL Run-key state (L19).
@@ -1821,8 +2023,7 @@ class StatusWindow:
         self._set_mic_notice(self.mic_message)
         wanted = "disabled" if (bool(state["errors"]) or self.apply_running
                                 or self.refreshing) else "normal"
-        for widget in (self.mic_menu, self.mic_apply_button,
-                       self.mic_refresh_button):
+        for widget in (self.mic_menu, self.mic_refresh_button):
             # Only on a change: an option menu redraws on every configure (:225-230)
             # and an idle drain must stay free.
             if widget.cget("state") != wanted:
@@ -1863,6 +2064,26 @@ class StatusWindow:
         label = self.mic_menu.get()
         return self._mic_values.get(label, label)
 
+    def _on_mic_selected(self, label):
+        """A dropdown pick applies at once, through the ONE apply path.
+
+        A pick that changes nothing does nothing -- no write, no listener
+        restart: the device already in use, or the "(not connected)" label that
+        stands for the saved name. A pick while paused saves the file and the
+        app stays paused, because `apply_settings` restarts only a run that was
+        listening. The one exception is a broken settings file / a save already
+        running: the shared guards in `mic_apply_clicked` refuse it, exactly as
+        they refused the v1 Apply button.
+        """
+        self._assert_main_thread()
+        choice = self._mic_values.get(label, label)
+        state = self.controller.editor_state()
+        if state["errors"] or self.apply_running or self.refreshing:
+            return
+        if choice == state["mic_device"]:
+            return
+        self.mic_apply_clicked()
+
     def mic_apply_clicked(self):
         """The Microphone section's Apply: save this choice via the one apply path."""
         self._assert_main_thread()
@@ -2212,20 +2433,37 @@ class StatusWindow:
         47.6 ms). `self._listening` is the state the last render showed.
         """
         self._assert_main_thread()
+        self._render_meter("level", self.level_bar, self.level_db_label)
+
+    def _render_settings_level(self):
+        """The Settings tab's meter: the same data, its OWN cache key.
+
+        A shared key would keep this copy at 0 whenever the Activity copy had
+        already drawn that level; `level:settings` is polled only while the
+        Settings tab is visible (drain does that), so a hidden tab costs zero
+        polls.
+        """
+        self._assert_main_thread()
+        self._render_meter("level:settings", self.settings_level_bar,
+                           self.settings_level_db_label)
+
+    def _render_meter(self, cache_key, bar, label):
+        """Draw one meter pair from the controller's latest level (cached)."""
+        self._assert_main_thread()
         level = self.controller.level if self._listening else None
         key = None if level is None else round(level, 4)
-        if key == self._rendered.get("level"):
+        if key == self._rendered.get(cache_key):
             return
-        self._rendered["level"] = key
+        self._rendered[cache_key] = key
         if level is None:
-            self.level_bar.set(0)
-            self.level_bar.configure(progress_color=ui_theme.OK)
-            self.level_db_label.configure(text=LEVEL_OFF)
+            bar.set(0)
+            bar.configure(progress_color=ui_theme.OK)
+            label.configure(text=LEVEL_OFF)
             return
-        self.level_bar.set(level)
-        self.level_bar.configure(
+        bar.set(level)
+        bar.configure(
             progress_color=ui_theme.WARN if level > LEVEL_HOT else ui_theme.OK)
-        self.level_db_label.configure(text=self._level_db(level))
+        label.configure(text=self._level_db(level))
 
     @staticmethod
     def _level_db(level):
@@ -2434,6 +2672,117 @@ class StatusWindow:
         self.theme_message = message
         self.theme_notice_label.configure(text=message)
 
+    # ---- sound on trigger (v2-04) -----------------------------------------
+    def _on_sound_switch(self):
+        """The Sound on trigger switch: saved through the ONE apply path.
+
+        Like the theme: a pick that cannot be saved is put back to the stored
+        value with the reason shown, so the switch never claims a setting the
+        file does not hold (v2-01 audit m4).
+        """
+        self._assert_main_thread()
+        wanted = bool(self.sound_switch.get())
+        self.controller.ensure_settings_ready()   # the commands a save must keep
+        state = self.controller.editor_state()
+        if state["errors"]:
+            reason = SOUND_BROKEN_SETTINGS
+        elif self.apply_running:
+            reason = SOUND_SAVE_RUNNING
+        elif not state["commands"]:
+            reason = SOUND_NOT_LOADED
+        else:
+            reason = None
+        if reason is not None:
+            # Never save over a broken file and never interleave a second save.
+            self._render_sound(state)
+            self._render_sound_message(reason)
+            return
+        self._sound_requested = wanted
+        self._render_sound_message("")
+        self._start_apply(list(state["commands"]),
+                          dict(state, sound_on_trigger=wanted),
+                          closes_form=False)
+
+    def _render_sound(self, state):
+        """The switch follows the saved value; a LOST save reverts with a why."""
+        self._assert_main_thread()
+        if self.apply_running:
+            return                     # the worker still owns this value
+        if self._sound_requested is not None:
+            requested, self._sound_requested = self._sound_requested, None
+            if requested != bool(state["sound_on_trigger"]):
+                self._render_sound_message(SOUND_NOT_SAVED)
+            else:
+                self._render_sound_message("")
+        wanted = 1 if state["sound_on_trigger"] else 0
+        if self.sound_switch.get() != wanted:
+            if wanted:
+                self.sound_switch.select()
+            else:
+                self.sound_switch.deselect()
+
+    def _render_sound_message(self, message):
+        self._assert_main_thread()
+        if self.sound_message == message:
+            return
+        self.sound_message = message
+        self.sound_notice_label.configure(text=message)
+
+    # ---- about (v2-04) ----------------------------------------------------
+    def _render_about(self, state):
+        """Version, the model folder's name and the settings path (ellipsized).
+
+        The model label is `basename(resolve_model_path(...))`: it names the
+        folder the app really opens, so it cannot claim another model. The path
+        is the controller's own file, and it is shortened by MEASURING pixels
+        (CTkFont.measure); CTk 6.0.0 has no tooltip class, so there is no hover
+        text to fall back on.
+        """
+        self._assert_main_thread()
+        if state["model_path"] is None:
+            return                     # the settings are not loaded yet
+        model = os.path.basename(resolve_model_path(state["model_path"]))
+        model_text = model + ABOUT_OFFLINE
+        path = self.controller.settings_file
+        self.settings_file = path
+        shown = self._ellipsize_px(path, self.about_path_label.cget("font"),
+                                   ABOUT_PATH_WIDTH)
+        key = (model_text, path, shown)
+        if key == self._rendered.get("about"):
+            return
+        self._rendered["about"] = key
+        if model_text != self.about_model_label.cget("text"):
+            self.about_model_label.configure(text=model_text)
+        if shown != self.about_path_label.cget("text"):
+            self.about_path_label.configure(text=shown)
+
+    @staticmethod
+    def _ellipsize_px(text, font, width):
+        """`text` cut to `width` design pixels, ending in an ellipsis.
+
+        Measured with the REAL font (CTkFont subclasses tkinter.font.Font, so
+        `measure` is Tk's own pixel width): a character budget would be wrong
+        on a long path with narrow letters.
+        """
+        if font.measure(text) <= width:
+            return text
+        ellipsis = "\u2026"
+        while text and font.measure(text + ellipsis) > width:
+            text = text[:-1]
+        return text + ellipsis
+
+    def open_settings_folder_clicked(self):
+        """About's Open: show the settings FOLDER (the injected opener, L27).
+
+        `os.startfile` hands the folder to the shell, which opens it in Explorer
+        (https://docs.python.org/3/library/os.html#os.startfile).
+        """
+        self._assert_main_thread()
+        path = self.settings_file or self.controller.settings_file
+        self.settings_file = path
+        folder = os.path.dirname(path) or path
+        self._open_settings(folder)
+
     def apply_theme(self, theme):
         """Apply an appearance mode now; the widgets read tuple colours.
```

## Gate 1 decision (Architect)

APPROVE — the mic pick applies on change through `mic_apply_clicked()`, and the Apply button is removed per design/ui-v2.html.
Notes for the builder:
- Mic select: a pick of the device already in use does nothing (no apply, no listener restart). A pick of the "(not connected)" entry does nothing. A pick while paused keeps the app paused. Move the 5 v1-01b tests and the `MIC_COLUMNS`/`mic_apply_button` pins to drive the dropdown pick. Keep each assertion; do not weaken any.
- Sound: one daemon `vcv-sound` thread per FIRED event only. A player exception is caught, logged once, and never reaches vcv-dispatch. Test that a 2 s sleeping player does not delay the next recognition result (measure).
- Cite the CPython winsound doc lines (SND_MEMORY note) and the `os.startfile` doc in the result.
- `ensure_settings_ready()` never loads the model, never reads the real `%APPDATA%` in tests, and never touches the Run value. Assert all three in a test.
- The Settings meter uses its own `level:settings` key. The Activity meter's keys, attributes and ≤10/s cap stay byte-identical in behaviour. Poll count is 0 while the Settings tab is hidden.
- The About model label comes from `basename(resolve_model_path())`. The path label is ellipsized with `.measure` and shows no tooltip (CTk 6.0.0 has none).
- Tray: list each changed line in `tests/test_tray.py` in the result.
- Accept the 3 proposed lessons for the ledger after gate 2.

Recommendation: let the builder start now, and check the dropdown-apply no-op cases and the sound-thread isolation first at gate 2.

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
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L44 pystray bakes menu `text/checked/enabled` at menu build: a window-side change shows in the tray at the next
  click (no `update_menu()`, which may destroy an open HMENU). (v1-03)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L47 CTk 6.0.0 shell: set root `fg_color` and CTkSegmentedButton colours EXPLICITLY (defaults gray14/gray29/#1F6AA5);
  a fresh segmented button has no value — select one after build (`set(v)` does not run the command). `iconphoto` is
  replaced by CTk's after(200) icon job: use `iconbitmap`. Pin a token module by MEASURING real widget colours against
  `ui_theme`, never an image against the constant that drew it. PIL ICO drops sizes larger than the source. (v2-01)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. The real mic delivers
  0.5 s blocks (blocksize 8000), so per-chunk values update ~2/s. Tk font sizes are integers. (v2-02)
- L50 Rebuilding a tab: grep `tests/` for EVERY attribute removed. A perf-budget test asserts the worst case
  (max/median), never `min()`. An optional key/state (mic_warning) is traced into every view that names it. (v2-02)
- L51 Tk keys on Windows: `event_generate` KeyPress reaches only the FOCUS window (tests use a 1x1 off-screen focusable
  toplevel); state bits Ctrl 0x4, Shift 0x1, Alt 0x20000; Space has `char == " "` — map named keys BEFORE printable
  chars. CTk widgets own an internal canvas `winfo_children()` does not list; a test helper that discards a window
  also drops its toplevel bindings. (v2-03)
- L52 A rule that applies to a STORED value needs its own up-front error (touched-only messages hide it). Measure a
  char-count ellipsis against real pixel width (CTk scaling 1.25); never derive a test's expected text from the
  constant under test. (v2-03 auditors)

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