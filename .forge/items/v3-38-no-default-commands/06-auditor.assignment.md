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

ITEM: v3-38-no-default-commands — a fresh install starts with 0 commands and guides the user to add one; 0 commands is a normal state, not an error; the last command may be deleted
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12, ledger I67 ("it should be shipped with no default commands"; answers: guide to add, allow deleting the last command; "Approve" after the restart)
SYMPTOM (Architect, measured at 3b353b2):
1. A fresh install writes the shipped default command "discord clip that" -> Alt+C: `settings.Settings.commands`
   default_factory = `listener.default_commands()` (settings.py:63, listener.py:218-220).
2. A settings file with an empty command list loads as the DEFAULT with an error "commands: no usable command left, using
   the default" (settings.py:470-472), and validation rejects an empty list: "commands: must be a non-empty list of
   commands" (settings.py:545) — so 0 commands can never be saved, imported or exported.
3. The window forbids deleting the last command (`DELETE_LAST_REASON = "Keep at least one command"`, window.py:153).
4. The listener treats 0 enabled commands as a permanent error "no enabled command: enable at least one …"
   (listener.py ~389): with 0 commands the app would show an error state.
EXPECTED:
1. Fresh install (no settings.json): the app writes settings with `commands: []`. `default_commands()` is no longer the
   Settings default for NEW files. EXISTING settings.json files load exactly as today and keep their commands; a file
   whose list is EMPTY loads as 0 commands with NO error (an empty list is valid). A file whose commands are all
   unusable (validation errors) still reports those errors; whether it then holds 0 commands or the old default is the
   investigator's call, stated in the packet (prefer 0 commands + the error, no silent default).
2. `commands: []` is valid for save, export and import (settings.py validation); every other rule unchanged.
3. 0 commands is a NORMAL state: the controller does not start a listener (never the "no enabled command" error, never
   opens the mic), state = paused-like "no commands"; header title "No commands yet", subtitle "Add a command to start";
   the master Listening switch is disabled with the hint "Add a command first"; tray icon grey (paused) with tooltip
   "No commands yet"; the global pause hotkey does nothing harmful (stays off / no listener).
4. Window: with 0 commands the window opens on the COMMANDS tab (first open and every show while 0), showing an empty
   state card "No commands yet" + one line "Say a short phrase, and the app presses the key you choose." + a primary
   "Add command" button (same path as the header "Add command"). Activity's empty state says "No commands yet." with a
   link "Add your first command" to that tab. A Test voice / Run action needs a command, so nothing to change there.
5. Deleting the LAST command is allowed (remove DELETE_LAST_REASON and its guard): after the save, 0 commands -> the
   listener stops, the state of point 3 shows, and v3-36's 8 s Undo restores it (Undo then restarts Listening only if it
   was on before the delete).
6. Adding the first command from the empty state: on Save, Listening becomes AVAILABLE; it turns ON only if the user
   had it on before (fresh install: turn it on automatically after the first Save, because the user has never paused it —
   state this rule in the packet and pin it).
7. Self-test (`--self-test`): a settings file with 0 commands reports OK (grammar line "0 phrase(s) + [unk]" or
   "no commands yet"), not FAIL.
8. README.md: "discord clip that" is no longer described as a shipped default; it becomes an EXAMPLE in "Your first
   command" ("for example: say 'discord clip that' -> Alt+C, Discord's clip shortcut"); the intro says the app starts
   with no commands. No other README change.
GUARDS: recognition logic frozen for 1+ commands (grammar, exact match, confidence, cooldown, aliases, app filter, silence
  re-fire, voice test); never two listeners; the Tk thread never waits; no change to icons.py's mark/tray drawing or the
  V -> bars animation (user I66) — the grey tray icon is the existing paused icon; v3-31..v3-37 behaviour unchanged for
  1+ commands; tests use the REAL Vosk model and test settings paths only (conftest guards), never the user's
  %APPDATA% file; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: settings.py, listener.py (only the default/0-command entry points; recognition untouched), controller.py,
  window.py, tray.py (tooltip/state for 0 commands), self_test.py, README.md (point 8), tests/test_v38_no_default_commands.py
  (new). Existing tests only where they pin the shipped default command, the non-empty rule or DELETE_LAST_REASON — and
  existing tests that RELY on the default command must create their command explicitly. Do NOT touch icons.py, actions.py,
  updater.py, installer/, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

## Builder diff (883961f13143fece2882ce66c27908ede76615f9..21b00c33fc405c4e28f902099f88b7d9a1ef8709)

```
diff --git a/README.md b/README.md
index 88d20dc..22a5622 100644
--- a/README.md
+++ b/README.md
@@ -3,8 +3,7 @@
 Voice Commands is an offline voice trigger for Windows 10 and 11. You say a short phrase and the
 app fires the action you chose: a hotkey, a media key, typed text, a launched app or a URL.
 
-The default command is **"discord clip that"** and it presses **Alt+C**, Discord's clip shortcut.
-Say it during a game and the clip is saved without leaving the game.
+The app starts with no commands: you add the ones you want, each with its own phrase and action.
 
 Your voice never leaves the PC. The speech model (Vosk's small English model) is bundled with the
 app, and the recognizer is given only your own phrases, so other speech in any language cannot
@@ -40,7 +39,8 @@ Settings and the error log live in `%APPDATA%\VoiceCommands\`.
    other speech, in any language, is ignored.
 3. Press **Add command**.
 4. Type a phrase of two or more English words. Longer, unusual phrases trigger by mistake less
-   often.
+   often. For example: say **"discord clip that"** to press **Alt+C**, Discord's clip shortcut.
+   Say it during a game and the clip is saved without leaving the game.
 5. Choose the **Action type** — Hotkey, Media key, Type text, Launch app or Open URL — and fill in
    the value below it.
 6. Press **Test voice** on the card to say the phrase and see its confidence against the
diff --git a/controller.py b/controller.py
index 2ac77e4..ac4fda7 100644
--- a/controller.py
+++ b/controller.py
@@ -72,6 +72,8 @@ RESTART_MESSAGE = "could not restart, try again"
 CLOSED_MESSAGE = "the app is closing"
 RECONNECT_MESSAGE = "Waiting for microphone\u2026"
 RECONNECT_INTERVAL = 3.0  # seconds between microphone presence polls
+# v3-38 (I67): 0 commands is a normal paused-like state, never an error.
+NO_COMMANDS_STATUS = "No commands yet"
 _ANY_MODEL = object()          # the key of a model the tests supplied ready-made
 
 
@@ -189,6 +191,11 @@ class AppController:
         # failed restart is still waiting for a run to become free.
         self._started_settings = None
         self._restart_pending = False
+        # v3-38 (I67): the user's INTENT to listen. start_listener() sets it,
+        # stop_listener() clears it; a transition from 0 commands to the first
+        # one auto-starts only when it is still True (a fresh install), never
+        # after the user paused.
+        self._want_listening = False
         self.history = collections.deque(maxlen=HISTORY_SIZE)
         # "Start with Windows" (v1-03). Nothing is read here: refresh_autostart()
         # reads the Run key once the app starts, so building a controller never
@@ -292,9 +299,23 @@ class AppController:
         self._dispatcher.start()
 
     # ---- what the UI reads ------------------------------------------------
+    @property
+    def no_commands(self):
+        """True for the NORMAL 0-commands state (v3-38, I67).
+
+        Only a healthy file with an EMPTY list: a broken settings.json keeps
+        its errors and its "fix settings.json by hand" path, so the UI never
+        tells that user to add a command.
+        """
+        config = self.settings
+        return (config is not None and not config.commands
+                and not self.settings_errors)
+
     @property
     def status_text(self):
         """The disabled menu line and the first part of the tooltip."""
+        if self.no_commands:
+            return NO_COMMANDS_STATUS
         if self.reconnecting:
             return RECONNECT_MESSAGE
         if self.state == STATE_ERROR:
@@ -395,6 +416,9 @@ class AppController:
         alive: a second listener would press the same hotkey twice.
         """
         with self._run_lock:
+            # v3-38 (I67): the user asked to listen; a later first command may
+            # auto-start on this intent (a fresh install, never --paused).
+            self._want_listening = True
             # "Try again" cancels a pending poll: a manual start always wins.
             # A run that is still winding down cannot be replaced yet (the
             # start is refused below): keep the recoverable error it already
@@ -407,7 +431,8 @@ class AppController:
         self._join_reconnect(pending)
         if not started and was_recoverable:
             with self._run_lock:
-                if not self._closed and not self.reconnecting:
+                if (not self._closed and not self.reconnecting
+                        and not self.no_commands):
                     # Restore the error the winding-down run already reported.
                     # Arming here is required: the run's end (_note_end) may
                     # already have run in the refusal gap, seen the cleared
@@ -451,6 +476,22 @@ class AppController:
         else:
             errors = []
         self.errors = list(errors)
+        if not config.commands:
+            # v3-38 (I67): 0 commands is a normal state, not an error. No model
+            # is loaded and no listener is built (the microphone never opens),
+            # and a prior STATE_ERROR cannot stick.
+            with self._run_lock:
+                self.state = STATE_PAUSED
+                self.message = None
+                self.command_count = 0
+                self.listening = False
+                self.commands = ()
+                self.settings = config
+                self.settings_errors = list(errors)
+                self.sound_on_trigger = bool(config.sound_on_trigger)
+                self._started_settings = None
+                self._restart_pending = False
+            return False
         if self._hotkey_error:
             # A registration problem recorded earlier survives this reset
             # (gate 1 note 2): _apply_hotkey re-syncs it on every apply.
@@ -535,6 +576,8 @@ class AppController:
         most one listener thread exists at any time.
         """
         with self._run_lock:
+            # v3-38 (I67): the user paused; a later first command stays off.
+            self._want_listening = False
             # A user pause always wins over the automatic retry (v3-23).
             was_reconnecting = self.reconnecting
             pending = self._cancel_reconnect_locked()
@@ -583,6 +626,11 @@ class AppController:
         with self._run_lock:              # every write of `listening` holds this
             listening = self.listening
             reconnecting = self.reconnecting
+        # v3-38 (I67): with no command there is nothing to start; a stray
+        # toggle (the pause hotkey included) is a safe no-op that changes no
+        # intent and plays no sound.
+        if not listening and not reconnecting and self.no_commands:
+            return False
         # While reconnecting `listening` is False; pause must CANCEL the poll
         # instead of starting a second listener (v3-23).
         if listening or reconnecting:
@@ -1230,6 +1278,10 @@ class AppController:
                     # is overwritten below even when the restart then fails.
                     restart = (self._restart_fields(new_settings)
                                != self._restart_fields(self._started_settings))
+                    # v3-38 (I67): the apply that adds the FIRST command to an
+                    # empty file may auto-start, but only on the user's intent.
+                    had_commands = (self.settings is not None
+                                    and bool(self.settings.commands))
                     self.settings = new_settings
                     self.settings_errors = []
                     self.sound_on_trigger = bool(new_settings.sound_on_trigger)
@@ -1237,7 +1289,29 @@ class AppController:
                     # (gate: the Status tab agrees with the file after every apply).
                     self.commands = _command_rows(new_settings.commands)
                 failed = False
-                if listening and restart:
+                if not new_settings.commands:
+                    # v3-38 (I67): 0 commands after a save (the last command was
+                    # deleted) is a NORMAL state: stop the run, never try to
+                    # start one. The intent to listen is preserved, so Undo
+                    # restarts only if the user had it on before the delete.
+                    if (listening or stale) and not self._stop_locked():
+                        failed = True
+                    else:
+                        with self._run_lock:
+                            self._started_settings = None
+                            self._restart_pending = False
+                            if not self.listening:
+                                self.state = STATE_PAUSED
+                                self.message = None
+                elif (not had_commands and not failed and not self.listening
+                      and self._want_listening
+                      and any(command.enabled
+                              for command in new_settings.commands)):
+                    # v3-38 (I67): the first command of a fresh install starts
+                    # listening automatically; after a user pause it stays off.
+                    if not self._start_locked(new_settings):
+                        failed = True
+                elif listening and restart:
                     if not self._stop_locked():
                         self._restart_pending = True
                         failed = True
@@ -1275,6 +1349,7 @@ class AppController:
                             # it in _start_locked and must not inherit it).
                             self._recoverable_error = True
                     elif ((was_listening or was_reconnecting)
+                          and new_settings.commands
                           and not self._closed):
                         # The run died DURING this apply, or the user was already
                         # waiting for the microphone, so the poll cancelled on
@@ -1850,6 +1925,7 @@ class AppController:
         with self._run_lock:
             return {"state": self.state,
                     "status_text": self.status_text,
+                    "no_commands": self.no_commands,
                     "listening": self.listening,
                     "reconnecting": self.reconnecting,
                     "command_count": self.command_count,
diff --git a/listener.py b/listener.py
index 1143440..818fea7 100644
--- a/listener.py
+++ b/listener.py
@@ -379,6 +379,12 @@ class Listener:
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
+        if not self.commands:
+            # v3-38 (I67): 0 commands is a normal state, not the "no enabled
+            # command" error: there is nothing to recognise, so the microphone
+            # is never opened (the controller does not even build a Listener).
+            self.events.put({"type": "stopped"})
+            return
         audio = queue.Queue()
         source_done = threading.Event()
         self._stream_finished = None
diff --git a/settings.py b/settings.py
index cf45fe0..de3e601 100644
--- a/settings.py
+++ b/settings.py
@@ -3,8 +3,8 @@ Voice-command settings for the Discord clip voice trigger.
 
 The commands (phrase -> hotkey), the confidence and cooldown, the microphone and
 the model path live in a JSON file -- %APPDATA%\\VoiceCommands\\settings.json by
-default -- so the app can load and save them. Today's single command is the
-default, built from the constants in listener.py so the numbers exist once.
+default -- so the app can load and save them. A fresh install starts with NO
+commands (v3-38, I67): the user adds the first one in the window.
 
 Every function takes an optional path; the tests pass a tmp_path, so the real
 file is never read or written.
@@ -32,10 +32,9 @@ import global_hotkey
 # Command (one phrase -> one hotkey) and the default command live in
 # listener.py, which recognises them; they are re-exported here, where the
 # settings file is read and written.
-from listener import (COOLDOWN_SEC, DEFAULT_SILENCE_DELAY_SEC, HOTKEY,
-                      MAX_SILENCE_DELAY_SEC, MIC_DEVICE, MIN_CONFIDENCE,
-                      MIN_SILENCE_DELAY_SEC, MODEL_PATH, PHRASE, Command,
-                      command_phrases, default_commands)
+from listener import (DEFAULT_SILENCE_DELAY_SEC, MAX_SILENCE_DELAY_SEC,
+                      MIC_DEVICE, MIN_CONFIDENCE, MIN_SILENCE_DELAY_SEC,
+                      MODEL_PATH, Command, command_phrases)
 
 DEFAULT_VERSION = 1
 # The window's appearance (v2-01). CustomTkinter stores a mode, and
@@ -60,7 +59,8 @@ class Settings:
     """Everything a run needs. `commands` first: a default field may not follow
     a required one (dataclass rule), and a list needs default_factory."""
 
-    commands: list[Command] = dataclasses.field(default_factory=default_commands)
+    # v3-38 (I67): a fresh file has NO command; 0 commands is a normal state.
+    commands: list[Command] = dataclasses.field(default_factory=list)
     version: int = DEFAULT_VERSION
     mic_device: int | str | None = MIC_DEVICE
     model_path: str = MODEL_PATH
@@ -468,10 +468,9 @@ def load(path=None):
         for text in texts:
             first_index[text] = index
         commands.append(command)
-    if not commands:
-        errors.append("commands: no usable command left, using the default")
-        commands = default_commands()
-
+    # v3-38 (I67): an empty list is a VALID settings file (0 commands). Entries
+    # that all failed simply leave 0 commands next to their own errors; the old
+    # silent fallback to a shipped default command is gone.
     settings = Settings(commands=commands,
                         # unknown keys are ignored; version is kept as stored.
                         version=data.get("version", DEFAULT_VERSION),
@@ -541,8 +540,9 @@ def _settings_problem(config):
     if not isinstance(config, Settings):
         return ["the settings must be a Settings object"]
     commands = config.commands
-    if not isinstance(commands, (list, tuple)) or not commands:
-        return ["commands: must be a non-empty list of commands"]
+    # v3-38 (I67): an empty list is valid (0 commands) for save/export/import.
+    if not isinstance(commands, (list, tuple)):
+        return ["commands: must be a list of commands"]
     problems = []
     accepted = []
     for index, command in enumerate(commands):
diff --git a/tests/test_activity.py b/tests/test_activity.py
index 727e2ad..c90dd88 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -75,9 +75,14 @@ def shared_root(shared_root):
     return shared_root
 
 
+def one_command_settings(tmp_path, name="settings.json"):
+    """v3-38 (I67): a settings file starts empty, so create its command here."""
+    return write_settings(tmp_path / name, ONE_COMMAND)
+
+
 @pytest.fixture
 def controller(tmp_path, model):
-    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    made = app_helpers.make_controller(one_command_settings(tmp_path), model)
     yield made
     app_helpers.close_controller(made)
 
@@ -225,7 +230,8 @@ def make_quiet_controller(settings_path, model):
 def test_the_controller_keeps_only_the_latest_level_and_never_notifies(tmp_path,
                                                                       model):
     """levels are data, not state changes: one value kept, zero subscriber calls."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     try:
         assert controller.start_listener() is True
         assert app_helpers.wait_until(lambda: controller.listening)
@@ -250,7 +256,8 @@ def test_the_controller_keeps_only_the_latest_level_and_never_notifies(tmp_path,
 
 def test_an_error_event_clears_the_level(tmp_path, model):
     """A dead stream must not leave the meter showing the last level it had."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     try:
         assert controller.start_listener() is True
         assert app_helpers.wait_until(lambda: controller.listening)
@@ -267,7 +274,8 @@ def test_an_error_event_clears_the_level(tmp_path, model):
 
 def test_clear_history_empties_only_the_history(tmp_path, model):
     """The Recent card's Clear: the rows go, the rest of the state stays."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     try:
         assert controller.start_listener() is True
         assert app_helpers.wait_until(lambda: controller.listening)
@@ -288,7 +296,8 @@ def test_clear_history_empties_only_the_history(tmp_path, model):
 
 def test_a_level_event_repaints_nothing(tmp_path, model, windows):
     """A level must not run _render (measured 47.6 ms) nor queue a request."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     window = windows(controller)
     try:
         assert controller.start_listener() is True
@@ -318,7 +327,8 @@ def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
     """-6 dB at half scale, warn above 85 %, "off" while not listening."""
     window_module = app_helpers.tray_module("window")
     ui_theme = app_helpers.tray_module("ui_theme")
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     window = windows(controller)
     try:
         window.drain()
@@ -347,7 +357,8 @@ def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
 
 def test_only_a_visible_activity_tab_polls_the_level(tmp_path, model, windows):
     """drain polls the latest level only while the window shows the Activity tab."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     window = windows(controller)
     try:
         window.drain()
@@ -402,7 +413,8 @@ def test_the_error_banner_offers_try_again_and_it_restarts(tmp_path, model, wind
 def test_the_microphone_warning_banner_dismisses_and_returns_on_a_restart(
         tmp_path, model, windows):
     """The v1-01b mic fallback becomes a dismissible warn banner."""
-    controller = make_quiet_controller(tmp_path / "settings.json", model)
+    controller = make_quiet_controller(one_command_settings(tmp_path),
+                                       model)
     window = windows(controller)
     try:
         assert controller.start_listener() is True
diff --git a/tests/test_app.py b/tests/test_app.py
index 5873996..bc34d0e 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -21,7 +21,8 @@ ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
 
 def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
     """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
     try:
         for cycle in range(10):
             assert controller.toggle() is True
diff --git a/tests/test_autostart.py b/tests/test_autostart.py
index 2b2eaa2..f27ba6f 100644
--- a/tests/test_autostart.py
+++ b/tests/test_autostart.py
@@ -294,7 +294,9 @@ def test_the_migration_line_survives_a_listener_restart(autostart_test_key, tmp_
     autostart = app_helpers.tray_module("autostart")
     monkeypatch.setattr(autostart, "frozen", lambda: True)
     folder, vbs = make_vbs(tmp_path)
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      app_helpers.ONE_COMMAND)
+    controller = app_helpers.make_controller(path, model)
     controller.autostart_key_path = autostart_test_key
     controller.autostart_value_name = autostart.RUN_VALUE
     try:
diff --git a/tests/test_command_aliases.py b/tests/test_command_aliases.py
index 91186d8..e30f47e 100644
--- a/tests/test_command_aliases.py
+++ b/tests/test_command_aliases.py
@@ -183,8 +183,8 @@ def test_non_bool_enabled_is_rejected(tmp_path):
             tmp_path, [command_dict("discord clip that", "alt+c",
                                     enabled=value)])
         assert errors[0] == "commands[0]: enabled must be true or false", value
-        assert len(errors) == 2, (value, errors)
-        assert config.commands == settings.default_commands()
+        assert len(errors) == 1, (value, errors)
+        assert config.commands == []
 
 
 def test_invalid_alias_syntax_is_rejected(tmp_path):
@@ -197,10 +197,10 @@ def test_invalid_alias_syntax_is_rejected(tmp_path):
         config, errors = load_commands(
             tmp_path, [command_dict("discord clip that", "alt+c",
                                     aliases=[alias])])
-        assert len(errors) == 2, (alias, errors)
+        assert len(errors) == 1, (alias, errors)
         assert errors[0].startswith("commands[0]: aliases alias 0 ")
         assert reason in errors[0], (alias, errors[0])
-        assert config.commands == settings.default_commands()
+        assert config.commands == []
 
 
 def test_alias_must_not_duplicate_its_own_phrase_or_another_alias(tmp_path):
@@ -210,14 +210,14 @@ def test_alias_must_not_duplicate_its_own_phrase_or_another_alias(tmp_path):
     ])
     assert errors[0] == \
         "commands[0]: aliases alias 'discord clip that' duplicates the command phrase"
-    assert config.commands == settings.default_commands()
+    assert config.commands == []
 
     config, errors = load_commands(tmp_path, [
         command_dict("discord clip that", "alt+c",
                      aliases=["play some music", "play some music"]),
     ])
     assert errors[0] == "commands[0]: aliases duplicate alias 'play some music'"
-    assert config.commands == settings.default_commands()
+    assert config.commands == []
 
 
 def test_alias_must_not_collide_with_another_command(tmp_path):
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index 1198130..b824caa 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -132,24 +132,24 @@ def test_an_unknown_word_gets_the_warn_outline_and_the_skip_line(tmp_path, model
         app_helpers.close_controller(controller)
 
 
-def test_the_last_command_cannot_be_deleted_and_the_reason_is_shown(tmp_path,
-                                                                    model,
-                                                                    windows):
-    """One command left: Delete is disabled and the tab says why."""
-    window_module = app_helpers.tray_module("window")
+def test_the_last_command_can_be_deleted_and_no_reason_is_shown(tmp_path,
+                                                                 model,
+                                                                 windows):
+    """v3-38 (I67): one command left, Delete stays enabled and asks inline."""
     path = write_settings(tmp_path / "one.json", ONE_COMMAND)
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
     try:
         editor_helpers.open_commands(window)
         editor_helpers.require_cards(window)
-        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
-        assert window.delete_reason_label.cget("text") == \
-            window_module.DELETE_LAST_REASON
+        assert window.editor_rows[0]["delete"].cget("state") == "normal"
+        assert window.delete_reason_label.cget("text") == ""
 
-        window.delete_command_clicked(0)          # a disabled control does nothing
+        window.delete_command_clicked(0)          # allowed: it is the last one
+        assert window.pending_delete == 0
+        assert written(path)["commands"] == ONE_COMMAND   # nothing saved yet
+        window.cancel_delete_clicked()
         assert window.pending_delete is None
-        assert written(path)["commands"] == ONE_COMMAND
     finally:
         app_helpers.close_controller(controller)
 
@@ -190,7 +190,9 @@ def test_delete_asks_inline_keep_restores_and_delete_removes(tmp_path, model,
 
         assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
         assert len(window.editor_rows) == 1
-        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
+        # v3-38 (I67): the last command stays deletable.
+        assert window.editor_rows[0]["delete"].cget("state") == "normal"
+        assert window.delete_reason_label.cget("text") == ""
         # ONE listener thread all along (L18): the apply restarted, not doubled
         assert len(app_helpers.listener_threads()) == 1
         assert controller.command_count == 1
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 29984a5..62f055f 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -199,13 +199,16 @@ def test_delete_removes_a_command_and_the_last_row_cannot_be_deleted(tmp_path, m
         assert [row["phrase"] for row in controller.commands] == [PHRASE]
         assert controller.command_count == 1
         assert len(window.editor_rows) == 1
-        assert window.editor_rows[0]["delete"].cget("state") == "disabled"
-        assert window.delete_reason_label.cget("text") == window_module.DELETE_LAST_REASON
+        # v3-38 (I67): the last command stays deletable, with no reason line.
+        assert window.editor_rows[0]["delete"].cget("state") == "normal"
+        assert window.delete_reason_label.cget("text") == ""
 
-        # Cancel leaves everything as it was; the click cannot delete the last row
+        # Cancel leaves everything as it was; Delete asks inline for the last row
         editor_helpers.edit_command(window, 0, PHRASE, "alt+c", 0.9, "3")
         window.form_cancel_clicked()
         window.delete_command_clicked(0)
+        assert window.pending_delete == 0
+        window.cancel_delete_clicked()
         assert window.pending_delete is None
         assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
     finally:
@@ -284,9 +287,10 @@ def test_a_broken_settings_file_is_shown_and_never_saved_over(tmp_path, model, w
         assert str(path) in notice
         assert window_module.SETTINGS_BROKEN in notice
         assert window.add_button.cget("state") == "disabled"
-        assert editor_helpers.states(window) and all(
-            state == ("disabled", "disabled")
-            for state in editor_helpers.states(window)), editor_helpers.states(window)
+        # v3-38 (I67): a broken file has no command cards (its own errors stay)
+        # and the 0-command empty-state card is NOT offered.
+        assert editor_helpers.states(window) == []
+        assert getattr(window, "empty_state_frame", None) is None
 
         window.add_command_clicked()              # a disabled button does nothing
         assert window.form_open is False
@@ -738,6 +742,7 @@ def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path,
         editor_helpers.open_commands(window)
         assert path.exists()
         assert controller.settings is not None
-        assert [command.phrase for command in controller.settings.commands] == [PHRASE]
+        # v3-38 (I67): the created file has NO command until the user adds one.
+        assert controller.settings.commands == []
     finally:
         app_helpers.close_controller(controller)
diff --git a/tests/test_controller.py b/tests/test_controller.py
index 4fced18..9f79c74 100644
--- a/tests/test_controller.py
+++ b/tests/test_controller.py
@@ -19,9 +19,16 @@ import settings
 NEVER = app_helpers.never_ending_audio
 
 
+def settings_with_one_command(tmp_path, name="settings.json"):
+    """v3-38 (I67): a settings file starts empty, so create the command here."""
+    return app_helpers.write_settings(tmp_path / name,
+                                      app_helpers.ONE_COMMAND)
+
+
 @pytest.fixture
 def controller(tmp_path, model):
-    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    made = app_helpers.make_controller(settings_with_one_command(tmp_path),
+                                       model)
     yield made
     app_helpers.close_controller(made)
 
@@ -48,7 +55,7 @@ def test_toggle_on_listens_and_toggle_off_pauses(controller):
 def test_trigger_event_reaches_the_tooltip(tmp_path, model):
     """A WAV trigger becomes the state's "last trigger", with its confidence."""
     controller = app_helpers.make_controller(
-        tmp_path / "settings.json", model,
+        settings_with_one_command(tmp_path), model,
         chunks=lambda: itertools.chain(app_helpers.wav_chunks("phrase.wav"),
                                        NEVER()))
     try:
@@ -84,7 +91,8 @@ def test_error_event_sets_the_error_state(tmp_path, model):
 def test_listener_ending_alone_pauses_but_keeps_an_error(tmp_path, model):
     """WAV EOF is not a stop request: paused + "listener ended", never a crash."""
     controller = app_helpers.make_controller(
-        tmp_path / "settings.json", model, chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
+        settings_with_one_command(tmp_path), model,
+        chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
     notified = threading.Event()
     try:
         # The run's own "stopped" event is dispatched BEFORE _note_end pauses the
@@ -161,7 +169,8 @@ def test_subscriber_that_raises_is_recorded_and_the_dispatcher_lives(controller)
 
 def test_exit_stops_every_thread_the_app_started(tmp_path, model):
     """Exit from another thread joins the listener and the dispatcher (<= 3 s)."""
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model, chunks=NEVER)
+    controller = app_helpers.make_controller(
+        settings_with_one_command(tmp_path), model, chunks=NEVER)
     controller.start_listener()
     assert app_helpers.wait_until(lambda: controller.state == "listening")
     assert app_helpers.listener_threads() != []
@@ -211,8 +220,8 @@ def test_a_run_that_ends_after_an_error_keeps_the_error(tmp_path):
             shown.wait(2.0)          # the dispatcher shows it before the run ends
         return _FakeRun(stop_event, body)
 
-    controller = controller_module.AppController(tmp_path / "settings.json",
-                                                 listener_factory=factory)
+    controller = controller_module.AppController(
+        settings_with_one_command(tmp_path), listener_factory=factory)
     try:
         controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
         assert controller.start_listener() is True
@@ -237,8 +246,8 @@ def test_stopping_a_run_that_reported_an_error_keeps_the_error(tmp_path):
             stop_event.wait(5.0)     # stays up until the test pauses it
         return _FakeRun(stop_event, body)
 
-    controller = controller_module.AppController(tmp_path / "settings.json",
-                                                 listener_factory=factory)
+    controller = controller_module.AppController(
+        settings_with_one_command(tmp_path), listener_factory=factory)
     try:
         controller.subscribe(lambda: shown.set() if controller.state == "error" else None)
         assert controller.start_listener() is True
@@ -275,8 +284,8 @@ def test_a_run_that_misses_the_join_budget_is_never_doubled(tmp_path, monkeypatc
     def factory(config, events, stop_event):
         return _StuckListener(stop_event, release)
 
-    controller = controller_module.AppController(tmp_path / "settings.json",
-                                                 listener_factory=factory)
+    controller = controller_module.AppController(
+        settings_with_one_command(tmp_path), listener_factory=factory)
     try:
         assert controller.start_listener() is True
         assert len(app_helpers.listener_threads()) == 1
diff --git a/tests/test_import_export_settings.py b/tests/test_import_export_settings.py
index f6dbbcc..5fedfb8 100644
--- a/tests/test_import_export_settings.py
+++ b/tests/test_import_export_settings.py
@@ -100,13 +100,14 @@ def test_settings_export_refuses_invalid_settings_without_writing(tmp_path):
         settings.export_settings(dict(commands=[]), exported)
     assert not exported.exists()
 
-    with pytest.raises(ValueError):
-        settings.export_settings(
-            settings.Settings(commands=[], version=1, mic_device=None,
-                              model_path=listener.MODEL_PATH, theme="dark",
-                              sound_on_trigger=False, pause_hotkey=""),
-            exported)
-    assert not exported.exists()
+    # v3-38 (I67): an EMPTY command list is a valid settings file for export.
+    settings.export_settings(
+        settings.Settings(commands=[], version=1, mic_device=None,
+                          model_path=listener.MODEL_PATH, theme="dark",
+                          sound_on_trigger=False, pause_hotkey=""),
+        exported)
+    assert json.loads(exported.read_text(encoding="utf-8"))["commands"] == []
+    exported.unlink()
 
     with pytest.raises(ValueError):
         settings.export_settings(
diff --git a/tests/test_mic_auto_reconnect.py b/tests/test_mic_auto_reconnect.py
index 2b378ee..15be07f 100644
--- a/tests/test_mic_auto_reconnect.py
+++ b/tests/test_mic_auto_reconnect.py
@@ -1059,7 +1059,13 @@ def test_V323_REG_real_listener_permanent_errors_are_not_recoverable(
     stream is opened: no microphone is touched.
     """
     cases = {
-        "no enabled command": dict(commands=[], model=model),
+        # v3-38 (I67): 0 commands is a normal state; the v3-19 error is a list
+        # with at least one command that is switched off.
+        "no enabled command": dict(
+            commands=[listener_module.Command(
+                phrase="clip it now", hotkey="", min_confidence=0.9,
+                cooldown_sec=1.0, enabled=False)],
+            model=model),
         "bad model_path": dict(commands=None, model=None,
                                model_path=str(tmp_path / "missing_model")),
         "unknown phrase": dict(
diff --git a/tests/test_multi_command.py b/tests/test_multi_command.py
index f4be4c6..17c480a 100644
--- a/tests/test_multi_command.py
+++ b/tests/test_multi_command.py
@@ -206,9 +206,8 @@ def test_unrelated_sentence_ignored_with_two_commands(model):
     assert sender.calls == []
 
 
-def test_default_listener_command_matches_the_settings_default():
-    """No commands given: today's single command, identical to the settings default."""
+def test_default_listener_command_is_its_own_single_command():
+    """No commands given: the Listener's own default (v3-38: a settings file starts empty)."""
     listen = Listener(send_key=Sender(), audio_source=iter([]))
 
-    assert listen.commands == settings.default_commands()
     assert listen.commands == [Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]
diff --git a/tests/test_settings.py b/tests/test_settings.py
index cf0c5b4..281123c 100644
--- a/tests/test_settings.py
+++ b/tests/test_settings.py
@@ -53,7 +53,7 @@ def load_broken(tmp_path, commands, **overrides):
 
 
 def test_settings_ITEM02_REG_defaults_written_when_missing(tmp_path):
-    """REGRESSION: ITEM02_REG - no file -> listener.py's values, and the file is created."""
+    """REGRESSION: ITEM02_REG - no file -> a file is created with NO commands (v3-38)."""
     path = tmp_path / "VoiceCommands" / "settings.json"
     assert not path.exists()
 
@@ -61,18 +61,12 @@ def test_settings_ITEM02_REG_defaults_written_when_missing(tmp_path):
 
     assert errors == []
     assert config.version == 1
-    assert len(config.commands) == 1
-    command = config.commands[0]
-    assert command.phrase == listener.PHRASE
-    assert command.hotkey == listener.HOTKEY
-    assert command.min_confidence == listener.MIN_CONFIDENCE
-    assert command.cooldown_sec == listener.COOLDOWN_SEC
+    assert config.commands == []
     assert config.mic_device == listener.MIC_DEVICE
     assert config.model_path == listener.MODEL_PATH
     assert path.exists()
     written = json.loads(path.read_text(encoding="utf-8"))
-    assert [entry["phrase"] for entry in written["commands"]] == [listener.PHRASE]
-    assert written["commands"][0]["hotkey"] == listener.HOTKEY
+    assert written["commands"] == []
     assert written["model_path"] == listener.MODEL_PATH
 
 
@@ -108,7 +102,7 @@ def test_unknown_keys_ignored_and_version_kept(tmp_path):
     assert errors == []
     assert config.version == 7
     assert config.commands[0].phrase == "discord clip that"
-    assert config.commands == settings.default_commands()
+    assert [command.hotkey for command in config.commands] == ["alt+c"]
 
 
 @pytest.mark.parametrize("phrase, reason", [
@@ -171,25 +165,24 @@ def test_duplicate_phrase_dropped(tmp_path):
     assert [command.hotkey for command in config.commands] == ["alt+c"]
 
 
-def test_empty_command_list_falls_back_to_default(tmp_path):
-    """An empty list is never a valid result: defaults plus one error."""
+def test_empty_command_list_is_a_valid_zero_command_file(tmp_path):
+    """v3-38 (I67): an empty list is valid: 0 commands, no error at all."""
     config, errors = load_broken(tmp_path, [])
 
-    assert errors == ["commands: no usable command left, using the default"]
-    assert config.commands == settings.default_commands()
+    assert errors == []
+    assert config.commands == []
 
 
-def test_all_commands_dropped_falls_back_to_default(tmp_path):
-    """Two broken entries: one line each, then the fallback line."""
+def test_all_commands_dropped_leaves_zero_commands_with_their_errors(tmp_path):
+    """v3-38 (I67): broken entries keep their own errors; no silent default."""
     config, errors = load_broken(tmp_path, [command_dict(phrase="one"),
                                             command_dict(min_confidence=9)])
 
     assert errors == [
         "commands[0]: phrase must be at least two words",
         "commands[1]: min_confidence must be a number between 0 and 1",
-        "commands: no usable command left, using the default",
     ]
-    assert config.commands == settings.default_commands()
+    assert config.commands == []
 
 
 def test_broken_json_defaults_and_file_unchanged(tmp_path):
@@ -227,9 +220,8 @@ def test_non_object_entry_is_dropped(tmp_path):
     """A command that is not a JSON object is dropped like any invalid entry."""
     config, errors = load_broken(tmp_path, [7])
 
-    assert errors == ["commands[0]: must be a JSON object",
-                      "commands: no usable command left, using the default"]
-    assert config.commands == settings.default_commands()
+    assert errors == ["commands[0]: must be a JSON object"]
+    assert config.commands == []
 
 
 def test_wrong_type_mic_device_and_model_path_use_defaults(tmp_path):
@@ -242,7 +234,7 @@ def test_wrong_type_mic_device_and_model_path_use_defaults(tmp_path):
                       "model_path must be a non-empty string, using the default"]
     assert config.mic_device is listener.MIC_DEVICE
     assert config.model_path == listener.MODEL_PATH
-    assert config.commands == settings.default_commands()
+    assert [command.phrase for command in config.commands] == ["discord clip that"]
 
 
 def test_atomic_save_failure_keeps_old_file(tmp_path, monkeypatch):
diff --git a/tests/test_tray.py b/tests/test_tray.py
index ba10d85..cab36b2 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -17,7 +17,9 @@ IMAGES = tray_module.IMAGES
 
 @pytest.fixture
 def controller(tmp_path, model):
-    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      app_helpers.ONE_COMMAND)
+    made = app_helpers.make_controller(path, model)
     yield made
     app_helpers.close_controller(made)
 
@@ -153,9 +155,10 @@ def test_title_is_capped_below_the_128_char_tip(tray):
 
 def test_tray_follows_a_listener_that_ends_on_its_own(tmp_path, model):
     """EOF: the icon turns grey and the title matches the controller (no stale icon)."""
+    path = app_helpers.write_settings(tmp_path / "settings.json",
+                                      app_helpers.ONE_COMMAND)
     controller = app_helpers.make_controller(
-        tmp_path / "settings.json", model,
-        chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
+        path, model, chunks=lambda: app_helpers.wav_chunks("phrase.wav"))
     tray = None
     try:
         tray = app_helpers.make_tray(controller)
diff --git a/tests/test_v36_undo_duplicate.py b/tests/test_v36_undo_duplicate.py
index cac0edd..38a59ea 100644
--- a/tests/test_v36_undo_duplicate.py
+++ b/tests/test_v36_undo_duplicate.py
@@ -343,9 +343,13 @@ def test_a_broken_settings_file_disables_duplicate(tmp_path, model, windows):
     folder = tmp_path / "broken"
     folder.mkdir()
     path = folder / "settings.json"
+    # v3-38 (I67): the first command is valid (one card survives); the second
+    # collides, so the file keeps an error and every card stays disabled.
     path.write_text(json.dumps({"commands": [
-        {"phrase": FIRST, "hotkey": "alt+c"},
-        {"phrase": FIRST, "hotkey": "ctrl+f1"},     # a phrase collision
+        {"phrase": FIRST, "hotkey": "alt+c",
+         "min_confidence": 0.9, "cooldown_sec": 3},
+        {"phrase": FIRST, "hotkey": "ctrl+f1",
+         "min_confidence": 0.9, "cooldown_sec": 3},     # a phrase collision
     ]}), encoding="utf-8")
     controller = app_helpers.make_controller(path, model)
     window = windows(controller)
diff --git a/tests/test_v38_no_default_commands.py b/tests/test_v38_no_default_commands.py
new file mode 100644
index 0000000..4c91851
--- /dev/null
+++ b/tests/test_v38_no_default_commands.py
@@ -0,0 +1,479 @@
+"""v3-38 (I67): a fresh install starts with 0 commands, and 0 is a NORMAL state.
+
+Before this item five places shared one assumption, "a command always exists":
+`Settings.commands` defaulted to `listener.default_commands()` (so a new file
+was written with "discord clip that"), load() turned an EMPTY list into the
+shipped default plus an error, `_settings_problem` refused an empty list, the
+window forbade deleting the last command (`DELETE_LAST_REASON`) and the
+controller built a listener (and loaded the model) for any config at all.
+
+The rules pinned here, one test each: a missing file loads 0 commands with no
+error; `commands: []` is valid for save/export/import; all-broken entries keep
+their own errors and leave 0 commands (no silent default); a 0-command
+controller starts no listener and loads no model and `toggle()` is a safe
+no-op; the window opens on Commands with the empty-state card and the header
+says "No commands yet"; the Activity card offers "Add your first command"; the
+tray stays on the grey paused icon with the Listening item disabled; the LAST
+command can be deleted and the 8 s Undo restarts listening only if it was on;
+the first command auto-starts a fresh install but never after a user pause;
+`--self-test` reports OK with a 0-command file; the README no longer ships a
+default command.
+
+Level B for the UI/controller cases (the REAL AppController and the REAL
+StatusWindow on the session `shared_root`, L68/L71), level A for the settings
+rules. No microphone, no real key, no network, no real %APPDATA% file
+(tests/conftest.py guards all of it) and the Vosk model is injected.
+"""
+
+import json
+import os
+import site
+import subprocess
+import sys
+from contextlib import contextmanager
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import settings
+
+REPO = Path(__file__).resolve().parent.parent
+COMMAND = {"phrase": "discord clip that", "hotkey": "alt+c",
+           "min_confidence": 0.9, "cooldown_sec": 3}
+
+
+def write_commands(path, commands):
+    path.write_text(json.dumps({"version": 1, "commands": commands}),
+                    encoding="utf-8")
+    return path
+
+
+def write_empty(path):
+    return write_commands(path, [])
+
+
+def saved_commands(path):
+    return json.loads(path.read_text(encoding="utf-8"))["commands"]
+
+
+def require(obj, name):
+    """An attribute this item adds, or a plain assertion (L18/L75)."""
+    value = getattr(obj, name, None)
+    if value is None:
+        pytest.fail(f"{name!r} is not built yet", pytrace=False)
+    return value
+
+
+def window_constant(module, name):
+    value = getattr(module, name, None)
+    if value is None:
+        pytest.fail(f"window.{name} is not built yet", pytrace=False)
+    return value
+
+
+def widget_texts(widget):
+    """Every text this widget tree carries (the empty-state card's copy)."""
+    texts = []
+    stack = [widget]
+    while stack:
+        current = stack.pop()
+        stack.extend(current.winfo_children())
+        try:
+            texts.append(str(current.cget("text")))
+        except Exception:                  # noqa: BLE001 - a frame has no text
+            continue
+    return texts
+
+
+@contextmanager
+def mapped(root):
+    """Map the shared root off-screen for `show()`, then restore it (L56)."""
+    saved = (root.wm_geometry(), root.overrideredirect(),
+             root.attributes("-alpha"))
+    root.overrideredirect(True)
+    root.geometry("1x1+32000+32000")
+    try:
+        yield root
+    finally:
+        try:
+            root.withdraw()
+        finally:
+            root.overrideredirect(saved[1])
+            root.wm_geometry(saved[0])
+            root.attributes("-alpha", saved[2])
+
+
+@pytest.fixture
+def windows(shared_root):
+    with app_helpers.windows_on(shared_root) as build:
+        yield build
+
+
+class FakeHotkey:
+    """The controller's hotkey_factory seam: records instead of registering."""
+
+    def __init__(self, hotkey, on_trigger):
+        self.hotkey = hotkey
+        self.on_trigger = on_trigger
+
+    def start(self):
+        return True, None
+
+    def stop(self):
+        pass
+
+
+def no_real_hotkey(controller):
+    """Register the pause hotkey through the injected seam, never the OS."""
+    controller._hotkey_factory = FakeHotkey
+    return controller
+
+
+# ---- the settings file (level A) -----------------------------------------
+
+def test_V38_REG_missing_file_loads_zero_commands(tmp_path):
+    """REGRESSION: V38_REG - a fresh install has NO default command.
+
+    Pre-fix the file is created with the shipped "discord clip that" command.
+    """
+    path = tmp_path / "VoiceCommands" / "settings.json"
+    assert not path.exists()
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.commands == []
+    assert saved_commands(path) == []
+
+
+def test_V38_empty_list_is_valid_for_save_export_import(tmp_path):
+    """`commands: []` is a valid file: save, export and import all accept it."""
+    config = settings.Settings(commands=[])
+    path = tmp_path / "settings.json"
+
+    settings.save(config, path)
+    loaded, errors = settings.load(path)
+    assert (errors, loaded.commands) == ([], [])
+
+    exported = tmp_path / "backup.json"
+    settings.export_settings(config, exported)
+    assert saved_commands(exported) == []
+
+    imported, errors = settings.import_settings(exported)
+    assert errors == []
+    assert imported.commands == []
+
+
+def test_V38_all_broken_entries_report_errors_without_default(tmp_path):
+    """Every entry broken: its own error, 0 commands, never the shipped default."""
+    path = write_commands(tmp_path / "settings.json",
+                          [{"phrase": "one", "hotkey": "alt+c",
+                            "min_confidence": 0.9, "cooldown_sec": 3}])
+
+    config, errors = settings.load(path)
+
+    assert errors == ["commands[0]: phrase must be at least two words"]
+    assert config.commands == []
+
+
+# ---- the controller -------------------------------------------------------
+
+def test_V38_controller_starts_no_listener_and_loads_no_model(tmp_path):
+    """0 commands: no listener built, no model load, no error, paused-like."""
+    controller_module = app_helpers.tray_module("controller")
+    path = write_empty(tmp_path / "settings.json")
+    built = []
+
+    def factory(config, events, stop_event):
+        built.append(config)
+        raise AssertionError("a listener was built for 0 commands")
+
+    controller = controller_module.AppController(settings_path=path,
+                                                listener_factory=factory)
+    try:
+        assert controller.start_listener() is False
+        assert built == []
+        assert controller.listening is False
+        assert controller.state == "paused"
+        assert controller.model is None, "a model was loaded for 0 commands"
+        assert controller.errors == []
+        no_commands = require(controller, "no_commands")
+        assert no_commands is True
+        assert required_snapshot(controller)["no_commands"] is True
+        assert "No commands yet" in controller.status_text
+        assert "No commands yet" in controller.tooltip
+        assert app_helpers.listener_threads() == []
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def required_snapshot(controller):
+    snapshot = controller.snapshot()
+    if "no_commands" not in snapshot:
+        pytest.fail("snapshot() has no 'no_commands' yet", pytrace=False)
+    return snapshot
+
+
+def test_V38_toggle_at_zero_commands_is_a_safe_noop(tmp_path, model):
+    """The pause hotkey / a stray toggle at 0 commands starts nothing."""
+    controller = app_helpers.make_controller(write_empty(
+        tmp_path / "settings.json"), model)
+    played = []
+    controller.use_sound_player(played.append)
+    try:
+        assert controller.start_listener() is False
+        assert controller._want_listening is True
+
+        assert controller.toggle() is False
+        controller._on_global_hotkey()
+
+        assert controller.listening is False
+        assert controller._want_listening is True, "the intent flipped"
+        assert played == []
+        assert app_helpers.listener_threads() == []
+
+        controller.stop_listener()
+        assert controller._want_listening is False
+        assert controller.toggle() is False
+        assert controller._want_listening is False
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V38_first_command_autostarts_unless_the_user_paused(tmp_path, model):
+    """The first Save turns Listening on for a fresh install, never after a pause."""
+    command = settings.Command(**COMMAND)
+    fresh_path = write_empty(tmp_path / "fresh.json")
+    fresh = app_helpers.make_controller(fresh_path, model)
+    try:
+        assert fresh.start_listener() is False     # app.py's startup, 0 commands
+        ok, message = fresh.apply_settings(
+            settings.Settings(commands=[command]))
+        assert (ok, message) == (True, None)
+        assert fresh.listening is True
+        assert app_helpers.wait_until(lambda: fresh.state == "listening")
+    finally:
+        app_helpers.close_controller(fresh)
+
+    paused_path = write_empty(tmp_path / "paused.json")
+    paused = app_helpers.make_controller(paused_path, model)
+    try:
+        assert paused.start_listener() is False
+        paused.stop_listener()                     # the user paused meanwhile
+        ok, message = paused.apply_settings(
+            settings.Settings(commands=[command]))
+        assert (ok, message) == (True, None)
+        assert paused.listening is False
+        assert app_helpers.listener_threads() == []
+    finally:
+        app_helpers.close_controller(paused)
+
+
+# ---- the window -----------------------------------------------------------
+
+def test_V38_window_opens_on_commands_tab_with_empty_state(tmp_path, model,
+                                                           windows):
+    """show(): the Commands tab, the 0-command header and the empty-state card."""
+    window_module = app_helpers.tray_module("window")
+    title = window_constant(window_module, "NO_COMMANDS_TITLE")
+    subtitle = window_constant(window_module, "NO_COMMANDS_SUBTITLE")
+    hint = window_constant(window_module, "NO_COMMANDS_SWITCH_HINT")
+    line = window_constant(window_module, "EMPTY_STATE_LINE")
+    path = write_empty(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        controller.ensure_settings_ready()   # window.start()'s own load
+        with mapped(window.root):
+            window.show()
+        window._render()                   # drain()'s own repaint pass
+
+        assert window.current_tab == window_module.COMMANDS_TAB
+        assert window.header_title.cget("text") == title
+        assert window.header_subtitle.cget("text") == subtitle
+        assert window.listening_switch.get() == 0
+        assert window.listening_switch.cget("state") == "disabled"
+        assert window.listening_label.cget("text") == hint
+
+        card = require(window, "empty_state_frame")
+        assert card is not None, "no empty-state card on the Commands tab"
+        texts = widget_texts(card)
+        assert title in texts
+        assert line in texts
+        button = require(window, "empty_state_button")
+        assert button.cget("text") == window_module.ADD_BUTTON
+        assert button.cget("state") == "normal"
+
+        # the card is replaced by the New command form, and Cancel brings it back
+        button.invoke()
+        assert window.form_open is True
+        assert window.empty_state_frame is None
+        window.form_cancel_clicked()
+        assert window.form_open is False
+        assert require(window, "empty_state_frame") is not None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V38_activity_offers_add_your_first_command(tmp_path, model, windows):
+    """The Activity empty card: "No commands yet." + the link, no Start button."""
+    window_module = app_helpers.tray_module("window")
+    copy = window_constant(window_module, "ACTIVITY_NO_COMMANDS")
+    link_text = window_constant(window_module, "ACTIVITY_ADD_FIRST")
+    path = write_empty(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        controller.ensure_settings_ready()   # window.start()'s own load
+        window._render()
+        assert window.last_empty_label.cget("text") == copy
+        assert window.last_start_button.winfo_manager() == ""
+        link = require(window, "last_add_link")
+        assert link.cget("text") == link_text
+        assert link.winfo_manager() == "grid"
+
+        link.invoke()
+        assert window.current_tab == window_module.COMMANDS_TAB
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V38_settings_saves_work_with_zero_commands(tmp_path, model, windows):
+    """Theme, sound and pause hotkey save at 0 commands (not "still loading")."""
+    path = write_empty(tmp_path / "settings.json")
+    controller = no_real_hotkey(app_helpers.make_controller(path, model))
+    window = windows(controller)
+    try:
+        controller.ensure_settings_ready()   # window.start()'s own load
+        window._on_theme_selected("Light")
+        editor_helpers.wait_for_apply(window, controller)
+        assert window.apply_message == ""
+        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
+
+        window.sound_switch.select()
+        window._on_sound_switch()
+        editor_helpers.wait_for_apply(window, controller)
+        assert window.apply_message == ""
+        assert json.loads(path.read_text(
+            encoding="utf-8"))["sound_on_trigger"] is True
+
+        window._save_pause_hotkey("alt+f9")
+        editor_helpers.wait_for_apply(window, controller)
+        assert window.apply_message == ""
+        assert json.loads(path.read_text(
+            encoding="utf-8"))["pause_hotkey"] == "alt+f9"
+        assert saved_commands(path) == []
+        assert controller.listening is False
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_V38_last_command_can_be_deleted_and_undo_restarts(tmp_path, model,
+                                                           windows):
+    """Deleting the LAST command is allowed; Undo restarts only if it was on."""
+    path = write_commands(tmp_path / "settings.json", [COMMAND])
+    controller = app_helpers.make_controller(path, model)
+    window = windows(controller)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        editor_helpers.open_commands(window)
+        editor_helpers.require_cards(window)
+        assert window.editor_rows[0]["delete"].cget("state") == "normal"
+        assert window.delete_reason_label.cget("text") == ""
+
+        window.delete_command_clicked(0)
+        window.confirm_delete_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+
+        assert window.apply_message == ""
+        assert saved_commands(path) == []
+        assert controller.listening is False
+        assert require(controller, "no_commands") is True
+        assert app_helpers.listener_threads() == []
+        assert window.undo_toast.winfo_manager() == "grid"
+
+        window.undo_button.invoke()
+        editor_helpers.wait_for_apply(window, controller)
+        assert [entry["phrase"] for entry in saved_commands(path)] == \
+            [COMMAND["phrase"]]
+        assert controller.listening is True, "Undo did not restart the run"
+        assert app_helpers.wait_until(lambda: controller.state == "listening")
+
+        # A delete while the user had PAUSED: Undo must stay paused.
+        assert controller.stop_listener() is True
+        assert controller.listening is False
+        window.delete_command_clicked(0)
+        window.confirm_delete_clicked()
+        editor_helpers.wait_for_apply(window, controller)
+        assert saved_commands(path) == []
+        assert controller.listening is False
+        assert app_helpers.listener_threads() == []
+
+        window.undo_button.invoke()
+        editor_helpers.wait_for_apply(window, controller)
+        assert saved_commands(path) != []
+        assert controller.listening is False, "a paused delete restarted it"
+        assert app_helpers.listener_threads() == []
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- the tray -------------------------------------------------------------
+
+def test_V38_tray_stays_grey_with_the_listening_item_disabled(tmp_path, model):
+    """0 commands: the grey paused icon, its tooltip and no way to start."""
+    tray_module = app_helpers.tray_module("tray")
+    path = write_empty(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    tray = app_helpers.make_tray(controller)
+    try:
+        assert controller.start_listener() is False
+        tray.refresh()
+        assert tray._image is tray_module.IMAGES[tray_module.STATE_PAUSED]
+        assert "No commands yet" in tray._title
+        assert "No commands yet" in controller.tooltip
+
+        items = list(tray.icon.menu)
+        assert items[0].text == "No commands yet"
+        listening = [item for item in items if item.text == "Listening"][0]
+        assert listening.enabled is False
+        assert listening.checked is False
+    finally:
+        tray.stop()
+        app_helpers.close_controller(controller)
+
+
+# ---- --self-test and the README ------------------------------------------
+
+def test_V38_self_test_reports_ok_without_commands(tmp_path):
+    """`--self-test` on a 0-command file: exit 0, grammar OK, RESULT ok."""
+    appdata = tmp_path / "appdata"
+    appdata.mkdir()
+    path = write_empty(tmp_path / "settings.json")
+    report = tmp_path / "report.txt"
+    env = dict(os.environ, APPDATA=str(appdata))
+    env["PYTHONPATH"] = site.getusersitepackages()
+
+    completed = subprocess.run(
+        [sys.executable, str(REPO / "app.py"), "--self-test",
+         "--settings", str(path), "--report", str(report)],
+        cwd=str(tmp_path), capture_output=True, text=True, timeout=600, env=env)
+
+    assert completed.returncode == 0, completed.stdout + completed.stderr
+    text = report.read_text(encoding="utf-8")
+    assert [line for line in text.splitlines() if line.startswith("FAIL")] == []
+    assert "OK grammar" in text
+    assert "RESULT: ok" in text
+    assert saved_commands(path) == []
+
+
+def test_V38_readme_documents_no_shipped_default_command():
+    """The README intro says the app starts empty and the phrase is an EXAMPLE."""
+    readme = (REPO / "README.md").read_text(encoding="utf-8")
+
+    assert "The default command is" not in readme
+    assert "The app starts with no commands" in readme
+    assert 'say **"discord clip that"**' in readme
diff --git a/tests/test_window.py b/tests/test_window.py
index 4db7842..bd17440 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -46,9 +46,14 @@ TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
 write_settings = app_helpers.write_settings
 
 
+def one_command_settings(tmp_path, name="settings.json"):
+    """v3-38 (I67): a settings file starts empty, so create its command here."""
+    return write_settings(tmp_path / name, ONE_COMMAND)
+
+
 @pytest.fixture
 def controller(tmp_path, model):
-    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    made = app_helpers.make_controller(one_command_settings(tmp_path), model)
     yield made
     app_helpers.close_controller(made)
 
@@ -561,7 +566,8 @@ def test_the_switch_reason_names_another_copy(autostart_test_key, tmp_path, mode
     monkeypatch.setattr(autostart, "frozen", lambda: True)
     other = r"D:\old\VoiceCommands.exe"
     autostart.enable(exe_path=other, key_path=autostart_test_key)
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller = app_helpers.make_controller(
+        one_command_settings(tmp_path), model)
     controller.autostart_key_path = autostart_test_key
     controller.autostart_value_name = autostart.RUN_VALUE
     controller.refresh_autostart()
@@ -588,7 +594,8 @@ def test_a_failed_write_shows_why_next_to_the_switch(autostart_test_key, tmp_pat
         raise OSError("access denied")
 
     monkeypatch.setattr(autostart, "enable", refuse)
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller = app_helpers.make_controller(
+        one_command_settings(tmp_path), model)
     controller.autostart_key_path = autostart_test_key
     controller.autostart_value_name = autostart.RUN_VALUE
     controller.refresh_autostart()
@@ -703,7 +710,8 @@ def test_a_tray_side_toggle_shows_in_the_window_switch(
     """
     autostart = app_helpers.tray_module("autostart")
     monkeypatch.setattr(autostart, "frozen", lambda: True)
-    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
+    controller = app_helpers.make_controller(
+        one_command_settings(tmp_path), model)
     controller.autostart_key_path = autostart_test_key
     controller.autostart_value_name = autostart.RUN_VALUE
     controller.refresh_autostart()
diff --git a/tray.py b/tray.py
index ddddaa1..89d8399 100644
--- a/tray.py
+++ b/tray.py
@@ -145,7 +145,9 @@ class TrayIcon:
             pystray.Menu.SEPARATOR,
             pystray.MenuItem("Open window", self._open, default=True),
             pystray.MenuItem("Listening", self._toggle,
-                             checked=lambda item: self.controller.listening),
+                             checked=lambda item: self.controller.listening,
+                             # v3-38 (I67): 0 commands, like the header switch.
+                             enabled=lambda item: not self.controller.no_commands),
             pystray.MenuItem("Start with Windows", self._autostart,
                              checked=lambda item: self.controller.autostart_enabled,
                              enabled=lambda item: self.controller.autostart_available),
diff --git a/window.py b/window.py
index a7b06d7..bab4a66 100644
--- a/window.py
+++ b/window.py
@@ -150,7 +150,14 @@ MODEL_FAILED = "The model could not be loaded: "
 VOCABULARY_WARNING = "The model does not know: "
 SETTINGS_BROKEN = ("settings.json could not be loaded (see the messages above): "
                    "fix settings.json by hand, then restart")
-DELETE_LAST_REASON = "Keep at least one command"
+# v3-38 (I67): 0 commands is a normal state with its own copy and one way out
+# (the same Add path as the header button).
+NO_COMMANDS_TITLE = "No commands yet"
+NO_COMMANDS_SUBTITLE = "Add a command to start"
+NO_COMMANDS_SWITCH_HINT = "Add a command first"
+EMPTY_STATE_LINE = "Say a short phrase, and the app presses the key you choose."
+ACTIVITY_NO_COMMANDS = "No commands yet."
+ACTIVITY_ADD_FIRST = "Add your first command"
 FORM_ADD_TITLE = "New command"
 FORM_EDIT_TITLE = "Edit command"
 FORM_SAVE_TITLE = "Save"
@@ -699,6 +706,9 @@ class StatusWindow:
         self._mic_notice = None
         self._poll_job = None
         self._editor_key = None
+        # v3-38 (I67): the Commands tab's 0-command card and its Add button.
+        self.empty_state_frame = None
+        self.empty_state_button = None
         self._rendered = {}
         self._meter_state = {}          # per meter cache key: {level, time}
         self._running = False
@@ -1014,6 +1024,11 @@ class StatusWindow:
         `wm` manual, "-alpha").
         """
         self._assert_main_thread()
+        # v3-38 (I67): with 0 commands the window opens on Commands, BEFORE the
+        # deiconify/paint pass, so the first mapped paint is already right.
+        if (self.controller.snapshot().get("no_commands")
+                and self.current_tab != COMMANDS_TAB):
+            self.show_commands_tab()
         if self.root.wm_state() in ("withdrawn", "iconic"):
             try:
                 self.root.attributes("-alpha", 0.0)
@@ -1250,6 +1265,17 @@ class StatusWindow:
         self.last_start_button.grid(row=2, column=0, columnspan=2,
                                     pady=(0, 14))
         self.last_start_button.grid_remove()
+        # v3-38 (I67): with 0 commands the empty card offers the way to the
+        # Commands tab instead of a switch that has nothing to start.
+        self.last_add_link = ctk.CTkButton(
+            last_card, text=ACTIVITY_ADD_FIRST, height=28, width=150,
+            corner_radius=ui_theme.RADIUS_S, fg_color="transparent",
+            hover_color=ui_theme.SURFACE_2, border_width=0,
+            text_color=ui_theme.ACCENT_TEXT,
+            font=ui_theme.font(ui_theme.FONT_SUB),
+            command=self.show_commands_tab)
+        self.last_add_link.grid(row=2, column=0, columnspan=2, pady=(0, 14))
+        self.last_add_link.grid_remove()
         self.last_phrase_label = ctk.CTkLabel(
             self.last_detail, text="", anchor="w",
             font=ui_theme.font(16, "bold"), text_color=ui_theme.TEXT)
@@ -2287,6 +2313,7 @@ class StatusWindow:
         if key == self._editor_key:
             self._render_command_switches(state)
             self._paint_voice_tests()
+            self._sync_empty_state_button()
             return
         self._editor_key = key
         # v3-37 (F8): the widgets the test's panel and the countdown wrote go
@@ -2297,6 +2324,8 @@ class StatusWindow:
         self._unbind_recorder()
         self.editor_rows = []                  # drop the old widgets FIRST
         self._clear(self.editor_list)          # so their fonts die in _clear
+        self.empty_state_frame = None
+        self.empty_state_button = None
         self.form_frame = None
         # v3-34 (F4): only the destroyed widgets are dropped here; `more_open`
         # is the user's choice and survives a structural rebuild (gate 1 note 2).
@@ -2332,24 +2361,28 @@ class StatusWindow:
         self.action_problem_label = None
         commands = state["commands"]
         broken = bool(state["errors"])
-        last_one = len(commands) <= 1
         row = 0
         if self.form_open and self.editing_index is None:
             self._build_editor_card(self.editor_list, row, None)
             row += 1
+        if not commands and not broken and not self.form_open:
+            # v3-38 (I67): 0 commands is a normal state: one empty-state card
+            # with the same Add path as the header button.
+            self._build_empty_state_card(self.editor_list, row)
+            row += 1
         for index, command in enumerate(commands):
             if self.form_open and self.editing_index == index:
                 self._build_editor_card(self.editor_list, row, index)
             else:
                 self._build_command_card(self.editor_list, row, index, command,
-                                         broken, last_one)
+                                         broken)
             row += 1
         self.add_button.configure(
             state="disabled" if broken or self.form_open or self.apply_running
             else "normal")
+        self._sync_empty_state_button()
         self._render_command_switches(state)
-        self._notice(self.delete_reason_label,
-                     DELETE_LAST_REASON if last_one and not broken else "")
+        self._notice(self.delete_reason_label, "")
         self._paint_editor_notice()
         self._paint_voice_tests()
         if self.form_open:
@@ -2357,7 +2390,42 @@ class StatusWindow:
         # v3-34 (F5): the rebuilt cards' buttons and switches take focus too.
         self.focus_rings.register_tree(self.editor_list)
 
-    def _build_command_card(self, parent, row, index, command, broken, last_one):
+    def _build_empty_state_card(self, parent, row):
+        """v3-38 (I67): the Commands tab's 0-command card (one way out)."""
+        self._assert_main_thread()
+        card = ctk.CTkFrame(parent, fg_color=ui_theme.SURFACE,
+                            corner_radius=ui_theme.RADIUS, border_width=1,
+                            border_color=ui_theme.BORDER)
+        card.grid(row=row, column=0, sticky="ew", padx=12, pady=(0, 8))
+        card.grid_columnconfigure(0, weight=1)
+        ctk.CTkLabel(card, text=NO_COMMANDS_TITLE, anchor="w",
+                     font=ui_theme.font(16, "bold"),
+                     text_color=ui_theme.TEXT).grid(
+            row=0, column=0, sticky="w", padx=14, pady=(12, 2))
+        ctk.CTkLabel(card, text=EMPTY_STATE_LINE, anchor="w", justify="left",
+                     wraplength=380, font=ui_theme.font(ui_theme.FONT_SUB),
+                     text_color=ui_theme.MUTED).grid(
+            row=1, column=0, sticky="w", padx=14, pady=(0, 10))
+        self.empty_state_button = ctk.CTkButton(
+            card, text=ADD_BUTTON, height=30,
+            corner_radius=ui_theme.RADIUS_S, fg_color=ui_theme.PRIMARY,
+            hover_color=ui_theme.PRIMARY_HOVER, text_color="#ffffff",
+            border_width=0, font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
+            command=self.add_command_clicked)
+        self.empty_state_button.grid(row=2, column=0, sticky="w", padx=14,
+                                     pady=(0, 12))
+        self.empty_state_frame = card
+
+    def _sync_empty_state_button(self):
+        """Disable the 0-command card's Add while an apply runs (idempotent)."""
+        self._assert_main_thread()
+        button = self.empty_state_button
+        if button is not None and button.winfo_exists():
+            state = "disabled" if self.apply_running else "normal"
+            if button.cget("state") != state:
+                button.configure(state=state)
+
+    def _build_command_card(self, parent, row, index, command, broken):
         """One design .cmd card: quoted phrase, keycap meta, Edit/Delete."""
         self._assert_main_thread()
         skipped = self._skipped_text(command.phrase)
@@ -2500,7 +2568,7 @@ class StatusWindow:
         switch.grid(row=0, column=1, sticky="e")
         entry["switch"] = switch
         entry["status"] = status
-        if self.pending_delete == index and not broken and not last_one:
+        if self.pending_delete == index and not broken:
             confirm_row = ctk.CTkFrame(actions_row, fg_color="transparent")
             confirm_row.grid(row=0, column=0, columnspan=5, sticky="w")
             entry["confirm"] = ctk.CTkLabel(confirm_row, text="Delete?",
@@ -2578,13 +2646,12 @@ class StatusWindow:
             # opens the microphone itself) -- only a broken file disables it.
             entry["voice_test_button"].configure(
                 state="disabled" if broken else "normal")
-            state = "disabled" if broken or last_one else "normal"
             entry["edit"].configure(state="disabled" if broken else "normal")
             entry["duplicate"].configure(
                 state="disabled" if broken else "normal")
-            entry["delete"].configure(state=state)
-            if last_one:
-                entry["delete_reason"] = DELETE_LAST_REASON
+            # v3-38 (I67): the LAST command may be deleted too.
+            entry["delete"].configure(
+                state="disabled" if broken else "normal")
         # v3-37 (F8): the inline voice-test panel (design scene 5 `#vtSlot1`):
         # "Say ... now", the 5 s line, a 0-100 % gauge with the command's own
         # threshold as a marker, and the verdict. Hidden until THIS card's test
@@ -4201,7 +4268,7 @@ class StatusWindow:
         """A card's Delete: ask inline in that card (never an OS dialog)."""
         self._assert_main_thread()
         state = self.controller.editor_state()
-        if state["errors"] or self.apply_running or len(state["commands"]) <= 1:
+        if state["errors"] or self.apply_running:
             return
         if not 0 <= index < len(state["commands"]):
             return
@@ -4231,8 +4298,6 @@ class StatusWindow:
         command = state["commands"][index]
         commands = [other for position, other in enumerate(state["commands"])
                     if position != index]
-        if not commands:
-            return                         # the list may never become empty
         self.pending_delete = None
         self._start_apply(commands, state, undo_deleted=(index, command))
 
@@ -5349,9 +5414,15 @@ class StatusWindow:
                 self.listening_switch.deselect()
         # Gate 1 (v2-01): the master switch is disabled on an error; the
         # Activity tab's error banner carries the "Try again" retry (v2-02).
-        state = "disabled" if snapshot["state"] == STATE_ERROR else "normal"
+        # v3-38 (I67): and with 0 commands there is nothing to switch on.
+        no_commands = bool(snapshot.get("no_commands"))
+        state = ("disabled" if no_commands or snapshot["state"] == STATE_ERROR
+                 else "normal")
         if self.listening_switch.cget("state") != state:
             self.listening_switch.configure(state=state)
+        hint = NO_COMMANDS_SWITCH_HINT if no_commands else LISTENING_LABEL
+        if self.listening_label.cget("text") != hint:
+            self.listening_label.configure(text=hint)
         self._listening = snapshot["state"] == STATE_LISTENING
         self._render_last_start(snapshot)
         self._sync_animation()
@@ -5364,10 +5435,18 @@ class StatusWindow:
         is (an error state), so the two controls can never disagree.
         """
         self._assert_main_thread()
-        visible = snapshot["last_trigger"] is None and not self._listening
+        # v3-38 (I67): with 0 commands the empty card offers the Commands tab,
+        # never a switch that has nothing to start.
+        no_commands = bool(snapshot.get("no_commands"))
+        visible = (snapshot["last_trigger"] is None and not self._listening
+                   and not no_commands)
         self._update_visible(self.last_start_button, visible)
         self._update_state(self.last_start_button,
                            snapshot["state"] == STATE_ERROR)
+        link = getattr(self, "last_add_link", None)
+        if link is not None:
+            self._update_visible(
+                link, snapshot["last_trigger"] is None and no_commands)
 
     def _render_theme(self):
         """Adopt the loaded settings' theme once; a LOST save reverts with a why.
@@ -5392,11 +5471,16 @@ class StatusWindow:
         """The header: the mark E, the title and the subtitle (design .header)."""
         self._assert_main_thread()
         state = snapshot["state"]
-        title = HEADER_TITLES.get(state, TITLE_PAUSED)
+        if snapshot.get("no_commands"):
+            # v3-38 (I67): the header never says "Paused" with 0 commands.
+            title = NO_COMMANDS_TITLE
+        else:
+            title = HEADER_TITLES.get(state, TITLE_PAUSED)
         if self._rendered.get("header_title") != title:
             self._rendered["header_title"] = title
             self.header_title.configure(text=title)
-        subtitle = self._header_subtitle(snapshot)
+        subtitle = (NO_COMMANDS_SUBTITLE if snapshot.get("no_commands")
+                    else self._header_subtitle(snapshot))
         if self._rendered.get("header_subtitle") != subtitle:
             self._rendered["header_subtitle"] = subtitle
             self.header_subtitle.configure(text=subtitle)
@@ -5889,6 +5973,8 @@ class StatusWindow:
         invitation stays. A trigger already shown is never touched.
         """
         self._assert_main_thread()
+        if snapshot.get("no_commands"):
+            return ACTIVITY_NO_COMMANDS
         if not self._listening:
             return LAST_PAUSED
         phrases = [row["phrase"] for row in snapshot["commands"]
@@ -6369,7 +6455,7 @@ class StatusWindow:
             reason = THEME_BROKEN_SETTINGS
         elif self.apply_running:
             reason = THEME_SAVE_RUNNING
-        elif not state["commands"]:
+        elif state["version"] is None:
             reason = THEME_NOT_LOADED
         else:
             reason = None
@@ -6406,7 +6492,7 @@ class StatusWindow:
             reason = SOUND_BROKEN_SETTINGS
         elif self.apply_running:
             reason = SOUND_SAVE_RUNNING
-        elif not state["commands"]:
+        elif state["version"] is None:
             reason = SOUND_NOT_LOADED
         else:
             reason = None
@@ -6495,7 +6581,7 @@ class StatusWindow:
             reason = PAUSE_BROKEN_SETTINGS
         elif self.apply_running:
             reason = PAUSE_SAVE_RUNNING
-        elif not state["commands"]:
+        elif state["version"] is None:
             reason = PAUSE_NOT_LOADED
         else:
             reason = None
```

## Gate 1 decision (Architect)

APPROVE — sound architecture and full-suite test radius; follow the binding notes below

1. **Answer to Question for Architect — 0-length list only.** "No commands" covers ONLY `len(commands) == 0`. Leave the `>= 1` command, all switched off path on the existing v3-19 `"no enabled command"` error (`tests/test_command_aliases.py:334` and `tests/test_mic_auto_reconnect.py` stay intact).

2. **`controller.apply_settings` must handle the `>=1 -> 0` transition cleanly (critical bug fix).** Today `apply_settings` calls `_stop_locked()` and then `_start_locked(new_settings)` whenever `listening and restart`. If `_start_locked` returns `False` for `commands == []`, deleting the last command while listening would set `failed = True` and `_restart_pending = True`, return `(False, RESTART_MESSAGE)`, display an error on Commands, and prevent `_finish_apply` from arming the v3-36 Undo toast. Instead, when `not new_settings.commands`:
   - If `listening or stale`, call `_stop_locked()` only; if `_stop_locked()` returns `False`, return `(False, RESTART_MESSAGE)` as usual; otherwise clear `_started_settings = None`, `_restart_pending = False`, set `self.state = STATE_PAUSED` and `self.message = None`, and return `(True, None)`.
   - Never re-arm `vcv-reconnect` (`controller.py:1277-1292`) when `not new_settings.commands`.

3. **Auto-start intent tracking — use `_want_listening`, not one-way `_user_paused`.** Initialize `self._want_listening = False` on `AppController`:
   - `start_listener()` sets `self._want_listening = True` (under `_run_lock`, before the `not config.commands` early return in `_start_locked`, so normal fresh-install startup via `app.py` records intent to listen; `--paused` never calls `start_listener()`, so it stays `False`).
   - `stop_listener()` sets `self._want_listening = False`.
   - `toggle()`: when `not listening and not reconnecting and self.no_commands`, return `False` immediately without calling `start_listener()` (so the global pause hotkey or a stray toggle at 0 commands stays a safe no-op, plays no audio cue, and never flips `_want_listening`).
   - `apply_settings()` transitioning `>=1 -> 0` calls `_stop_locked()` (not `stop_listener()`), preserving `_want_listening` (`True` if it was on before delete, `False` if paused).
   - `apply_settings()` transitioning `0 -> >=1` (`had_commands` captured under `_run_lock` before overwriting `self.settings`) auto-starts iff `self._want_listening and any(c.enabled for c in new_settings.commands)`.

4. **`_start_locked` and `controller.no_commands` on errors / broken files.**
   - In `_start_locked`, when `not config.commands`, explicitly reset state under `_run_lock` (`self.state = STATE_PAUSED`, `self.message = None`, `self.command_count = 0`, `self.listening = False`, `self.commands = ()`, `self.settings = config`, `self.settings_errors = list(errors)`, `self.sound_on_trigger = bool(config.sound_on_trigger)`, `self._started_settings = None`, `self._restart_pending = False`) and return `False`, so a prior `STATE_ERROR` cannot stick. Also guard `start_listener()`'s reconnect re-arm (`controller.py:408`) with `and not self.no_commands`.
   - Define `no_commands` as `self.settings is not None and not self.settings.commands and not self.settings_errors`: on a broken `settings.json`, Add is disabled (`SETTINGS_BROKEN`), so the header, switch, and Activity tab must not instruct the user to `"Add a command to start"` / `"Add a command first"`. (`_start_locked` still checks `if not config.commands:`, so a broken file still never starts a listener or loads the model.)

5. **`tray.py` Listening item.** Disable the `"Listening"` menu item while `self.controller.no_commands` (`enabled=lambda item: not self.controller.no_commands`) so the tray menu matches the disabled header switch. Keep `icons.py` and the grey paused image untouched.

6. **`window.py` UI edge cases.**
   - `show()`: switch to Commands (`if self.controller.snapshot().get("no_commands") and self.current_tab != COMMANDS_TAB: self.show_commands_tab()`) BEFORE `deiconify()`/`root.update()` so the first mapped paint is already on Commands.
   - Commands empty-state card: render only when `not commands and not broken and not self.form_open` (clicking `"Add command"` replaces it with the New command form; Cancel brings it back). Disable its button while `self.apply_running`.
   - Delete guards: remove `DELETE_LAST_REASON` and all five `last_one` guards (`window.py:153`, `:2335/2351-2352`, `:2503`, `:2581-2587`, `:4204`, `:4234-4235`).
   - Activity Last Trigger card: in `_render_last_start`, HIDE `self.last_start_button` when `snapshot["no_commands"]` (do not show a disabled `"Start listening"` button next to `"Add your first command"`). Show `"No commands yet."` + the `"Add your first command"` link (calling `show_commands_tab`) only when `last is None and snapshot["no_commands"]`, hiding the link with `grid_remove()` otherwise.
   - Header: on `snapshot["no_commands"]`, show title `"No commands yet"`, subtitle `"Add a command to start"`, disable `listening_switch`, and set `listening_label` to `"Add a command first"`; restore `LISTENING_LABEL` and switch state as soon as a command exists.
   - Replace the three `not state["commands"]` proxies (`window.py:6372`, `:6409`, `:6498`) with `state["version"] is None` so theme, sound, and pause-hotkey saves work at 0 commands.

7. **Tests.** In addition to the planned `tests/test_v38_no_default_commands.py` cases, pin: (a) saving theme/sound/pause hotkey at 0 commands succeeds, (b) `_on_global_hotkey` / `toggle()` at 0 commands is a safe no-op (no listener, no sound, no `_want_listening` flip), (c) tray grey V icon + `"No commands yet"` tooltip + disabled `"Listening"` menu item, (d) Activity `"No commands yet."` + hidden `last_start_button` + `"Add your first command"` link, (e) empty-state card hides when `form_open` and returns on Cancel, (f) `--paused` / non-started 0-command controller stays paused after adding a command while a started fresh controller auto-starts, and (g) deleting the last command while listening returns `ok=True`, stops cleanly, arms Undo, and Undo restarts listening (while paused delete + Undo stays paused). Update any existing tests that relied on the old default fallback (including `tests/test_settings.py:55` and `tests/test_commands_editor.py:287`).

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
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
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
- L76 Commands tab has TWO surfaces: notice labels repainted in place from state vs `editor_list` rebuilt on render — put
  transient UI (Undo) on the right one. "Field is focused" is measurable only on a MAPPED toplevel. Pin a copied field
  with a value that differs from the default (e.g. a disabled command for Duplicate), or a dropped field passes. (v3-36)
- L77 The full suite is ~20 min serial (1148-1186 s, 2026-12-12) and prints nothing: watchdog.idleSec must stay above it
  (1800 since A4). Listener-timed features run on the AUDIO clock (level blocks), testable with WAV fixtures; WAV fixtures
  decode at confidence 1.0 on a small grammar. A test hold is armed by the user action only, never by auto-reconnect. (v3-37)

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