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

ITEM: v3-20 Per-command "Fire again after silence" core (frame-counted silence refire on 0.1 s RMS stream)
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked): per-command optional `refire_on_silence: bool = False` and `silence_delay_sec: float = 2.0` (0.5–10.0 s). When enabled on a command, after the command fires by voice, once the microphone RMS stays below a quiet threshold for `silence_delay_sec`, Voice Commands automatically fires that command's action ONE more time (e.g. stopping dictation without repeating the trigger phrase) and disarms. Cancelled if the user speaks the phrase/alias again manually before the timer expires, or if the listener stops/pauses.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
For toggle workflows like dictation ("listen now"), the user must say the trigger phrase both at the start AND at the end (which leaks the trigger phrase into the dictated text). There is no per-command automatic re-fire after a period of silence.

WANTED:
1. `listener.py`:
   - Constants: `DEFAULT_SILENCE_DELAY_SEC = 2.0`, `MIN_SILENCE_DELAY_SEC = 0.5`, `MAX_SILENCE_DELAY_SEC = 10.0`, `SILENCE_RMS_THRESHOLD = 0.02` (tunable via optional `silence_threshold=SILENCE_RMS_THRESHOLD` on `Listener.__init__` so tests stay deterministic).
   - Extend `Command` with `refire_on_silence: bool = False` and `silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC` (defaults preserve all existing callers).
   - **Frame-counted silence state machine inside `Listener.run()`** (count `0.1 s` `LEVEL_BYTES` blocks — NEVER wall-clock `time.time()` — so WAV fixtures running 46× faster than real time are 100% deterministic, L49!):
     - When a command with `command.refire_on_silence is True` fires normally in `_accept(...)`:
       - If the SAME command ALREADY had a pending silence re-fire armed (user manually spoke the phrase/alias again before the silence timer expired): **cancel** the pending silence re-fire (do NOT re-arm it, so manual toggle-off never double-toggles back ON!).
       - Otherwise: arm a single-shot pending silence re-fire for `command`, recording `quiet_blocks = 0` and `target_blocks = max(1, round(command.silence_delay_sec / 0.1))`.
     - On each `0.1 s` `LEVEL_BYTES` block in `Listener.run()` (right after `rms = input_level(block)`):
       - If a silence re-fire is armed:
         - If `rms < self._silence_threshold`: increment `quiet_blocks += 1`.
         - Else (speech/audio above threshold): reset `quiet_blocks = 0`.
         - Once `quiet_blocks >= target_blocks`: disarm FIRST (single-shot — never loops!), run `self._run_action(armed_cmd)` (with the same try/except warning handling as `_accept`, and checking `armed_cmd.apps` if needed — wait: for stopping dictation/toggles, fire the action even if user clicked another window? Actually check: firing the action unconditionally once armed ensures dictation always stops cleanly even if you switched windows; note that clearly in code/docstring!), update `last_fire[armed_cmd.phrase] = time.time()`, and emit `{"type": "triggered", "phrase": armed_cmd.phrase, "hotkey": armed_cmd.hotkey, "action_type": armed_cmd.action_type, "action_label": actions.action_summary(armed_cmd), "confidence": 1.0, "auto_refire": True}`.
     - On `stop_event` or `END_OF_AUDIO` (run ends / user pauses / exits): clear/discard any pending silence re-fire without firing!
2. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"refire_on_silence"` / `"silence_delay_sec"` load cleanly as `False` / `2.0` (update the 3 `ONE_COMMAND` exact-JSON pins per L63!).
   - Validation in `_parse_command`, `validate_command`, and reusable `validate_silence_refire(refire_on_silence, silence_delay_sec)`:
     - `refire_on_silence` must be a `bool` (reject ints/strings).
     - `silence_delay_sec` must be a finite number (`int | float`, not `bool`) in `[0.5, 10.0]`.
3. `controller.py`:
   - Include `"refire_on_silence": command.refire_on_silence` and `"silence_delay_sec": command.silence_delay_sec` in `_command_rows(commands)`.
   - In `_remember` / history for `"triggered"` events: carry `"auto_refire": bool(event.get("auto_refire", False))` (so `v3-21` or Activity can distinguish it if needed, while existing history tests stay green).
   - Note for `v3-21-commands-v33-ui` in `DOCS FOR ARCHITECT`: `window.py` `_form_command` and `_update_form` `by_field` will wire `refire_on_silence`/`silence_delay_sec` in `v3-21` (L67).

SCOPE: `listener.py`, `settings.py`, `controller.py`, tests (incl. `ONE_COMMAND` JSON pins). No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + synthetic PCM audio blocks: phrase WAV + loud sine blocks + silent zero blocks; no mic, no real keys, no visible window; use `close_controller` per L68):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with `refire_on_silence=True, silence_delay_sec=1.0` fed `[phrase WAV] + [0.5 s loud speech] + [1.2 s silence] + [1.0 s more silence]` fires the action TWICE (once on phrase, once after 1.0 s of silence with `auto_refire=True`), and does NOT fire a third time (single-shot) (fails pre-fix: `settings.load` drops `refire_on_silence`/`silence_delay_sec`).
- Speech resets the quiet counter: `[phrase WAV] + [0.6 s silence] + [0.3 s loud speech] + [0.6 s silence]` with `silence_delay_sec=1.0` fires ONLY ONCE (never reaches 1.0 s consecutive silence).
- Manual repeat cancels pending re-fire: `[phrase WAV] + [0.3 s silence] + [phrase WAV (cooldown=0)] + [2.0 s silence]` fires TWICE (the two manual utterances) and does NOT fire a 3rd time on silence.
- Stop/pause before delay expires cancels pending re-fire without firing a second time.
- `refire_on_silence=False` (default) fires only once even with 3 s of trailing silence.
- `settings.py` validation: rejects non-bool `refire_on_silence`, rejects `silence_delay_sec` `< 0.5`, `> 10.0`, `NaN`/`inf`, bool, or string; legacy JSON loads as `False` / `2.0`.
- `controller.py`: `_command_rows` carries `refire_on_silence` and `silence_delay_sec`.

OUT OF SCOPE: `v3-21` Commands UI (`window.py`), `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; use `close_controller` for teardown (L68); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (92a06de7183952b502f48033e75ef74ee923d8b8..9cb04989fdf9255d6e3c4c18fc9441d51257ed01)

```
diff --git a/controller.py b/controller.py
index 09e0633..46130c8 100644
--- a/controller.py
+++ b/controller.py
@@ -76,6 +76,8 @@ def _command_rows(commands):
                   "action_args": command.action_args,
                   "enabled": command.enabled,
                   "aliases": tuple(command.aliases),
+                  "refire_on_silence": command.refire_on_silence,
+                  "silence_delay_sec": command.silence_delay_sec,
                   "action_label": actions.action_summary(command)}
                  for command in commands)
 
@@ -892,7 +894,8 @@ class AppController:
             self._remember(event["phrase"], event.get("hotkey"),
                            event["confidence"], "fired",
                            action_type=action_type,
-                           action_label=action_label)
+                           action_label=action_label,
+                           auto_refire=bool(event.get("auto_refire", False)))
             if self.sound_on_trigger:
                 # A FIRED command only (an ignored one never reaches here) and
                 # its own daemon thread: `play_click()` is a blocking
@@ -1004,11 +1007,12 @@ class AppController:
             self._notify()
 
     def _remember(self, phrase, hotkey, confidence, outcome, action_type="hotkey",
-                  action_label=""):
+                  action_label="", auto_refire=False):
         """One bounded history row, under the lock snapshot() reads with."""
         entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
                  "confidence": confidence, "outcome": outcome,
-                 "action_type": action_type, "action_label": action_label}
+                 "action_type": action_type, "action_label": action_label,
+                 "auto_refire": auto_refire}
         with self._run_lock:
             self.history.append(entry)
 
diff --git a/listener.py b/listener.py
index c64ffa1..385b67c 100644
--- a/listener.py
+++ b/listener.py
@@ -79,6 +79,16 @@ LEVEL_FRAMES = MIC_BLOCK_FRAMES
 LEVEL_BYTES = LEVEL_FRAMES * 2         # 3200 bytes: one level block
 RECOGNIZER_BYTES = MIC_BLOCKSIZE * 2   # 16000 bytes: one AcceptWaveform chunk
 FULL_SCALE = 32768                     # int16 samples: -32768..32767
+# v3-20: the per-command automatic re-fire after a stretch of microphone
+# silence. LEVEL_SEC is the length of one level block (the only clock the
+# state machine uses: a WAV fixture decodes ~46x faster than real time, so a
+# wall clock would make it untestable, L49).
+LEVEL_SEC = LEVEL_FRAMES / 16000       # 0.1 s per LEVEL_BYTES block
+DEFAULT_SILENCE_DELAY_SEC = 2.0
+MIN_SILENCE_DELAY_SEC = 0.5
+MAX_SILENCE_DELAY_SEC = 10.0
+# A quiet room measures well below this; speech and most music above it.
+SILENCE_RMS_THRESHOLD = 0.02
 
 
 def input_level(chunk):
@@ -158,6 +168,11 @@ class Command:
     # cooldown. Defaults keep every old caller correct.
     enabled: bool = True
     aliases: tuple[str, ...] = ()
+    # v3-20: fire the action ONE more time after the microphone stays quiet for
+    # silence_delay_sec (a toggle such as dictation stops without the user
+    # saying the phrase again). Off by default, so every old caller is unchanged.
+    refire_on_silence: bool = False
+    silence_delay_sec: float = DEFAULT_SILENCE_DELAY_SEC
 
 
 def command_phrases(command):
@@ -249,8 +264,10 @@ class Listener:
     events: queue.Queue of plain dicts:
       {"type": "listening", "commands": [{"phrase": str, "hotkey": str}, ...]}
       {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float,
-       "action_type": str, "action_label": str}   (action_label: the card's
-       short label, e.g. "Play / Pause"; the action's own error is a warning)
+       "action_type": str, "action_label": str}[, "auto_refire": True]
+       (action_label: the card's
+       short label, e.g. "Play / Pause"; the action's own error is a warning;
+       auto_refire marks the v3-20 automatic re-fire after silence)
       {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
        "reason": "low-confidence" | "cooldown" | "wrong-app"}
       {"type": "warning", "phrase": str | absent, "message": str}   (a
@@ -276,12 +293,15 @@ class Listener:
     mic_device / model_path: the real microphone (None = Windows default, a
     device name, or a legacy index -- resolved at every start) and the model
     directory (settings.py supplies them per run; the defaults are today's values).
+    silence_threshold: the RMS below which a 0.1 s block counts as silence
+    (v3-20); the default is the production one, the tests pass a fixed value.
     """
 
     def __init__(self, events=None, stop_event=None, send_key=None,
                  audio_source=None, model=None, commands=None,
                  mic_device=MIC_DEVICE, model_path=MODEL_PATH,
-                 foreground_app=None, run_action=None):
+                 foreground_app=None, run_action=None,
+                 silence_threshold=SILENCE_RMS_THRESHOLD):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
@@ -297,6 +317,7 @@ class Listener:
         self.commands = list(default_commands() if commands is None else commands)
         self.mic_device = mic_device
         self.model_path = resolve_model_path(model_path)
+        self._silence_threshold = silence_threshold
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
@@ -335,6 +356,10 @@ class Listener:
                                               for command, _ in active]})
                 level_tail = b""
                 chunk_tail = b""
+                # v3-20: ONE pending automatic re-fire, run-local, so a stop or
+                # the end of the audio discards it for free. It is armed only by
+                # a command with refire_on_silence, and it is single-shot.
+                refire = {"command": None, "quiet_blocks": 0, "target_blocks": 0}
                 while True:
                     if self.stop_event.is_set():
                         break
@@ -348,7 +373,8 @@ class Listener:
                         # real mic in 8000-frame blocks and handed the last
                         # partial chunk to AcceptWaveform too.
                         if chunk_tail:
-                            self._accept(rec, chunk_tail, by_phrase, last_fire)
+                            self._accept(rec, chunk_tail, by_phrase, last_fire,
+                                         refire)
                         break
                     # The level of each 0.1 s block, on the SAME bytes that go
                     # to AcceptWaveform below: no second stream, no extra mic
@@ -357,8 +383,26 @@ class Listener:
                     while len(level_tail) >= LEVEL_BYTES:
                         block = level_tail[:LEVEL_BYTES]
                         level_tail = level_tail[LEVEL_BYTES:]
-                        self.events.put({"type": "level",
-                                         "rms": input_level(block)})
+                        rms = input_level(block)
+                        self.events.put({"type": "level", "rms": rms})
+                        # The silence re-fire counts these blocks, never a clock:
+                        # a fixture decoding faster than real time stays exact.
+                        if refire["command"] is not None:
+                            if rms < self._silence_threshold:
+                                refire["quiet_blocks"] += 1
+                            else:
+                                refire["quiet_blocks"] = 0
+                            if refire["quiet_blocks"] >= refire["target_blocks"]:
+                                # A stop arriving mid-chunk wins: the pending
+                                # re-fire is dropped, never fired.
+                                if self.stop_event.is_set():
+                                    break
+                                command = refire["command"]
+                                # Disarm FIRST: one re-fire per arm, never a loop.
+                                refire["command"] = None
+                                refire["quiet_blocks"] = 0
+                                refire["target_blocks"] = 0
+                                self._refire(command, last_fire)
                     # Rejoin the blocks into the recognizer's 0.5 s chunks, so
                     # its input (bytes AND boundaries) is what the 8000-frame
                     # stream gave before.
@@ -366,13 +410,13 @@ class Listener:
                     while len(chunk_tail) >= RECOGNIZER_BYTES:
                         piece = chunk_tail[:RECOGNIZER_BYTES]
                         chunk_tail = chunk_tail[RECOGNIZER_BYTES:]
-                        self._accept(rec, piece, by_phrase, last_fire)
+                        self._accept(rec, piece, by_phrase, last_fire, refire)
         except Exception as exc:                      # noqa: BLE001 - reported as an event
             self.events.put({"type": "error", "message": str(exc)})
         finally:
             self.events.put({"type": "stopped"})
 
-    def _accept(self, rec, chunk, by_phrase, last_fire):
+    def _accept(self, rec, chunk, by_phrase, last_fire, refire):
         """Feed ONE recognizer chunk and run today's fire path on its result."""
         if not rec.AcceptWaveform(chunk):
             return
@@ -415,6 +459,43 @@ class Listener:
                          "hotkey": command.hotkey, "confidence": conf,
                          "action_type": command.action_type,
                          "action_label": actions.action_summary(command)})
+        # v3-20 arm/cancel. A second manual fire of the SAME command before the
+        # silence delay expires CANCELS the pending re-fire and never re-arms
+        # it, so a manual toggle-off can never be toggled back ON by silence.
+        # A command without refire_on_silence never arms and never clears
+        # another command's pending re-fire (its speech resets the counter).
+        if command.refire_on_silence:
+            if refire["command"] is command:
+                refire["command"] = None
+                refire["quiet_blocks"] = 0
+                refire["target_blocks"] = 0
+            else:
+                refire["command"] = command
+                refire["quiet_blocks"] = 0
+                refire["target_blocks"] = max(
+                    1, round(command.silence_delay_sec / LEVEL_SEC))
+
+    def _refire(self, command, last_fire):
+        """Fire `command` ONE more time after a stretch of microphone silence.
+
+        Deliberately ignores `command.apps` and the cooldown: this is the other
+        half of a toggle (stop dictation after the user switched windows), so it
+        must reach the action their own trigger reached. Same warning handling as
+        the normal fire path: a broken action warns instead of stopping the loop.
+        """
+        try:
+            self._run_action(command)
+        except Exception as exc:                      # noqa: BLE001 - a bad action is data
+            last_fire[command.phrase] = time.time()
+            self.events.put({"type": "warning", "phrase": command.phrase,
+                             "message": str(exc)})
+            return
+        last_fire[command.phrase] = time.time()
+        self.events.put({"type": "triggered", "phrase": command.phrase,
+                         "hotkey": command.hotkey, "confidence": 1.0,
+                         "action_type": command.action_type,
+                         "action_label": actions.action_summary(command),
+                         "auto_refire": True})
 
     def _known_commands(self, model):
         """The enabled commands with at least one known phrase/alias.
diff --git a/settings.py b/settings.py
index 5389648..ccea70b 100644
--- a/settings.py
+++ b/settings.py
@@ -20,6 +20,7 @@ External API used here (both real, no fallback):
 
 import dataclasses
 import json
+import math
 import os
 import re
 
@@ -31,9 +32,10 @@ import global_hotkey
 # Command (one phrase -> one hotkey) and the default command live in
 # listener.py, which recognises them; they are re-exported here, where the
 # settings file is read and written.
-from listener import (COOLDOWN_SEC, HOTKEY, MIC_DEVICE, MIN_CONFIDENCE,
-                      MODEL_PATH, PHRASE, Command, command_phrases,
-                      default_commands)
+from listener import (COOLDOWN_SEC, DEFAULT_SILENCE_DELAY_SEC, HOTKEY,
+                      MAX_SILENCE_DELAY_SEC, MIC_DEVICE, MIN_CONFIDENCE,
+                      MIN_SILENCE_DELAY_SEC, MODEL_PATH, PHRASE, Command,
+                      command_phrases, default_commands)
 
 DEFAULT_VERSION = 1
 # The window's appearance (v2-01). CustomTkinter stores a mode, and
@@ -169,6 +171,27 @@ def _enabled_problem(value):
     return "must be true or false"
 
 
+def validate_silence_refire(refire_on_silence, silence_delay_sec):
+    """Every problem with one command's silence re-fire settings; [] = usable.
+
+    The ONE rule load(), validate_command() (Save) and the v3-21 editor share:
+    refire_on_silence is a JSON boolean (never 0/1 or "true") and
+    silence_delay_sec is a finite number (never a bool, which is an int in
+    Python) in [MIN_SILENCE_DELAY_SEC, MAX_SILENCE_DELAY_SEC]. The delay is
+    checked even when the feature is off, so a stored value can never be
+    silently unusable later. Problems are field-prefixed (the v3-11 shape).
+    """
+    problems = []
+    if not isinstance(refire_on_silence, bool):
+        problems.append("refire_on_silence: must be true or false")
+    if not _is_number(silence_delay_sec) or not math.isfinite(silence_delay_sec):
+        problems.append("silence_delay_sec: must be a number of seconds")
+    elif not MIN_SILENCE_DELAY_SEC <= silence_delay_sec <= MAX_SILENCE_DELAY_SEC:
+        problems.append(f"silence_delay_sec: must be between "
+                        f"{MIN_SILENCE_DELAY_SEC} and {MAX_SILENCE_DELAY_SEC}")
+    return problems
+
+
 def validate_aliases(aliases, primary_phrase=None):
     """Every problem with one command's aliases; [] means they are usable.
 
@@ -334,6 +357,13 @@ def _parse_command(index, entry):
     problems = validate_aliases(aliases, entry["phrase"])
     if problems:
         return None, f"commands[{index}]: aliases {problems[0]}"
+    # v3-20: both keys are optional; an old file without them never re-fires.
+    refire_on_silence = entry.get("refire_on_silence", False)
+    silence_delay_sec = entry.get("silence_delay_sec", DEFAULT_SILENCE_DELAY_SEC)
+    problems = validate_silence_refire(refire_on_silence, silence_delay_sec)
+    if problems:
+        field, reason = problems[0].split(": ", 1)
+        return None, f"commands[{index}]: {field} {reason}"
     # "apps" is optional: an old file without the key (or with []) is ().
     apps = entry.get("apps", [])
     reason = _apps_problem(apps)
@@ -344,7 +374,9 @@ def _parse_command(index, entry):
                    cooldown_sec=entry["cooldown_sec"],
                    apps=tuple(apps), action_type=action_type,
                    action_value=action_value, action_args=action_args,
-                   enabled=enabled, aliases=tuple(aliases)), None
+                   enabled=enabled, aliases=tuple(aliases),
+                   refire_on_silence=refire_on_silence,
+                   silence_delay_sec=silence_delay_sec), None
 
 
 def validate_command(command, others=(), *, check_exists=True):
@@ -369,6 +401,8 @@ def validate_command(command, others=(), *, check_exists=True):
     problems.extend(validate_action(command.action_type, command.hotkey,
                                     command.action_value, command.action_args,
                                     check_exists=check_exists))
+    problems.extend(validate_silence_refire(command.refire_on_silence,
+                                            command.silence_delay_sec))
     checks = (("min_confidence", _confidence_problem, command.min_confidence),
               ("cooldown_sec", _cooldown_problem, command.cooldown_sec),
               ("apps", _apps_problem, command.apps))
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index 8ecd273..9318134 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -21,7 +21,8 @@ ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                 "action_type": "hotkey", "action_value": "", "action_args": "",
-                "enabled": True, "aliases": []}]
+                "enabled": True, "aliases": [],
+                "refire_on_silence": False, "silence_delay_sec": 2.0}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                                "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 2c39d85..1f582f9 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -28,7 +28,8 @@ EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                 "action_type": "hotkey", "action_value": "", "action_args": "",
-                "enabled": True, "aliases": []}]
+                "enabled": True, "aliases": [],
+                "refire_on_silence": False, "silence_delay_sec": 2.0}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
                                "apps": []}]
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 0fcc187..c867dc1 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -44,7 +44,8 @@ MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
                 "action_type": "hotkey", "action_value": "", "action_args": "",
-                "enabled": True, "aliases": []}]
+                "enabled": True, "aliases": [],
+                "refire_on_silence": False, "silence_delay_sec": 2.0}]
 MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")
 
 
diff --git a/tests/test_silence_refire.py b/tests/test_silence_refire.py
new file mode 100644
index 0000000..b2e719d
--- /dev/null
+++ b/tests/test_silence_refire.py
@@ -0,0 +1,291 @@
+"""Per-command "fire again after silence" (v3-20) against the REAL Vosk model.
+
+The listener counts 0.1 s LEVEL_BYTES blocks of the RMS stream it already
+produces: NEVER a wall clock, so a WAV fixture that decodes ~46x faster than
+real time stays 100% deterministic (L49). Every Listener here gets an injected
+bytes source and an injected action runner: no microphone, no key press, no
+window (tests/conftest.py turns the real ones into a hard failure).
+
+Top-level imports stay PRE-EXISTING names only (L18): the new
+settings.validate_silence_refire is reached through the module object inside
+the tests, so the fail-before run fails on an assertion, not an ImportError.
+"""
+
+import json
+import math
+import queue
+import struct
+import threading
+import wave
+from pathlib import Path
+
+import settings
+from listener import HOTKEY, PHRASE, Command, Listener
+
+FIXTURES = Path(__file__).parent / "fixtures"
+MIC_CHUNK = 16000       # bytes per fed chunk: 0.5 s of 16 kHz int16 mono
+RATE = 16000
+TONE_AMPLITUDE = 8000   # rms ~0.17, far above the default 0.02 threshold
+
+
+def wav_bytes(name):
+    """The body of one fixture, exactly as the mic stream would deliver it."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        assert handle.getnchannels() == 1
+        assert handle.getframerate() == RATE
+        assert handle.getsampwidth() == 2
+        return handle.readframes(handle.getnframes())
+
+
+def tone(seconds, amplitude=TONE_AMPLITUDE, frequency=440.0):
+    """`seconds` of a loud sine: audio clearly above the silence threshold."""
+    frames = int(RATE * seconds)
+    return b"".join(struct.pack("<h", int(amplitude * math.sin(
+        2.0 * math.pi * frequency * index / RATE))) for index in range(frames))
+
+
+def silence(seconds):
+    """`seconds` of digital silence: rms 0.0, below any threshold."""
+    return b"\x00\x00" * int(RATE * seconds)
+
+
+def feed(*parts):
+    """Split the concatenated stream into mic-sized chunks."""
+    data = b"".join(parts)
+    return [data[start:start + MIC_CHUNK]
+            for start in range(0, len(data), MIC_CHUNK)]
+
+
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+def triggered(events):
+    return [event for event in events if event["type"] == "triggered"]
+
+
+class Sender:
+    """Stand-in for keyboard.press_and_release: records instead of pressing."""
+
+    def __init__(self):
+        self.calls = []
+
+    def __call__(self, hotkey):
+        self.calls.append(hotkey)
+
+
+def run_listener(chunks, model, run_action=None, stop_event=None, **kwargs):
+    """Run one real Listener over `chunks`; return (triggers, all events)."""
+    events = queue.Queue()
+    if stop_event is None:
+        stop_event = threading.Event()
+    listener = Listener(events=events, stop_event=stop_event, model=model,
+                        audio_source=chunks, run_action=run_action,
+                        send_key=Sender(), **kwargs)
+    listener.run()
+    collected = drain(events)
+    return triggered(collected), collected
+
+
+def write_settings(path, **overrides):
+    """A settings.json with one voice command; overrides are extra JSON keys."""
+    entry = {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
+             "cooldown_sec": 3}
+    entry.update(overrides)
+    path.write_text(json.dumps({"commands": [entry]}), encoding="utf-8")
+    return path
+
+
+def loaded_command(path):
+    """The ONE command the REAL settings.load builds from `path`."""
+    config, errors = settings.load(path)
+    assert errors == []
+    assert len(config.commands) == 1
+    return config.commands[0]
+
+
+# ---- the regression: a fire, then one automatic re-fire after the silence --
+
+def test_SILENCE_REFIRE_REG_fires_once_more_after_the_delay(tmp_path, model):
+    """REGRESSION: SILENCE_REFIRE_REG - 1.0 s of quiet re-fires the action once.
+
+    The command comes from the REAL settings.load (a pre-fix loader drops the
+    two new keys, so the silence never re-fires), the audio is the phrase
+    fixture followed by 0.5 s of loud audio and 2.2 s of silence.
+    """
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence=True, silence_delay_sec=1.0)
+    command = loaded_command(path)
+    fires, events = run_listener(
+        feed(wav_bytes("phrase.wav"), tone(0.5), silence(2.2)), model,
+        commands=[command])
+
+    assert len(fires) == 2
+    assert fires[0]["phrase"] == PHRASE
+    assert "auto_refire" not in fires[0]
+    assert fires[1]["phrase"] == PHRASE
+    assert fires[1]["auto_refire"] is True
+    assert fires[1]["confidence"] == 1.0
+    # single-shot: the trailing 2.2 s of silence never fires a third time.
+    assert [event["type"] for event in events].count("triggered") == 2
+
+
+def test_speech_resets_the_quiet_counter(tmp_path, model):
+    """Two 0.6 s quiet gaps split by speech never reach the 1.0 s delay."""
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence=True, silence_delay_sec=1.0)
+    command = loaded_command(path)
+    fires, _ = run_listener(
+        feed(wav_bytes("phrase.wav"), silence(0.6), tone(0.3), silence(0.6)),
+        model, commands=[command])
+
+    assert len(fires) == 1
+    assert "auto_refire" not in fires[0]
+
+
+def test_manual_repeat_cancels_the_pending_refire(tmp_path, model):
+    """Speaking the phrase again before the delay cancels it (no double toggle).
+
+    silence_delay_sec=2.0, above Vosk's ~1.3-1.5 s endpointing lag: at 1.0 s the
+    pending re-fire would fire BEFORE the recogniser reports the repeat.
+    """
+    path = write_settings(tmp_path / "settings.json", cooldown_sec=0,
+                          refire_on_silence=True, silence_delay_sec=2.0)
+    command = loaded_command(path)
+    fires, _ = run_listener(
+        feed(wav_bytes("phrase.wav"), silence(0.3), wav_bytes("phrase.wav"),
+             silence(3.0)), model, commands=[command])
+
+    assert len(fires) == 2
+    assert [event.get("auto_refire") for event in fires] == [None, None]
+
+
+def test_end_of_audio_discards_the_pending_refire(tmp_path, model):
+    """The source ends before the delay expires: no second fire."""
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence=True, silence_delay_sec=1.0)
+    command = loaded_command(path)
+    fires, _ = run_listener(feed(wav_bytes("phrase.wav"), silence(0.5)), model,
+                            commands=[command])
+
+    assert len(fires) == 1
+
+
+def test_stop_event_discards_the_pending_refire(tmp_path, model):
+    """A stop arriving after the fire (here set by the action) never re-fires."""
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence=True, silence_delay_sec=1.0)
+    command = loaded_command(path)
+    stop_event = threading.Event()
+    fires, _ = run_listener(
+        feed(wav_bytes("phrase.wav"), silence(3.0)), model,
+        run_action=lambda fired: stop_event.set(), stop_event=stop_event,
+        commands=[command])
+
+    assert len(fires) == 1
+
+
+def test_disabled_by_default_fires_once(tmp_path, model):
+    """refire_on_silence absent: 3 s of trailing silence fires nothing more."""
+    command = loaded_command(write_settings(tmp_path / "settings.json"))
+    fires, _ = run_listener(feed(wav_bytes("phrase.wav"), silence(3.0)), model,
+                            commands=[command])
+
+    assert len(fires) == 1
+
+
+# ---- settings: defaults, validation, legacy files -------------------------
+
+def test_legacy_json_loads_the_defaults(tmp_path):
+    """A file without the two keys loads as False / 2.0 (old files keep working)."""
+    command = loaded_command(write_settings(tmp_path / "settings.json"))
+
+    assert command.refire_on_silence is False
+    assert command.silence_delay_sec == settings.DEFAULT_SILENCE_DELAY_SEC == 2.0
+
+
+def test_validate_silence_refire_accepts_and_rejects():
+    """The one rule load(), Save and the v3-21 editor share."""
+    validate = settings.validate_silence_refire
+
+    assert validate(True, 2.0) == []
+    assert validate(False, getattr(settings, "MIN_SILENCE_DELAY_SEC", 0.5)) == []
+    assert validate(False, getattr(settings, "MAX_SILENCE_DELAY_SEC", 10.0)) == []
+
+    bad_flags = (1, 0, "true", None, 1.0)
+    for flag in bad_flags:
+        problems = validate(flag, 2.0)
+        assert problems, flag
+        assert problems[0].startswith("refire_on_silence: "), (flag, problems)
+
+    bad_delays = (0.4, 10.1, float("nan"), float("inf"), float("-inf"),
+                  True, False, "2", None)
+    for delay in bad_delays:
+        problems = validate(True, delay)
+        assert problems, delay
+        assert problems[0].startswith("silence_delay_sec: "), (delay, problems)
+    # the delay is validated even when the feature is off (v3-21 by_field)
+    assert validate(False, 99.0)
+
+
+def test_load_reports_a_bad_silence_setting(tmp_path):
+    """settings.load rejects the command and names the field."""
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence="yes", silence_delay_sec=1.0)
+    _, errors = settings.load(path)
+    assert any(error.startswith("commands[0]: refire_on_silence ")
+               for error in errors), errors
+
+    path = write_settings(tmp_path / "settings.json",
+                          refire_on_silence=True, silence_delay_sec=0.1)
+    _, errors = settings.load(path)
+    assert any(error.startswith("commands[0]: silence_delay_sec ")
+               for error in errors), errors
+
+
+def test_validate_command_carries_the_silence_fields():
+    """The editor's Save path uses the same rule."""
+    command = Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=1)
+    problems = settings.validate_command(command)
+    assert any(problem.startswith("refire_on_silence: ")
+               for problem in problems), problems
+
+    command = Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=True,
+                      silence_delay_sec=20.0)
+    problems = settings.validate_command(command)
+    assert any(problem.startswith("silence_delay_sec: ")
+               for problem in problems), problems
+
+
+# ---- the controller's plain-data copies -----------------------------------
+
+def test_command_rows_carry_the_silence_fields():
+    """The window's plain-data copy of a command carries both new fields."""
+    import controller
+
+    rows = controller._command_rows(
+        [Command(PHRASE, HOTKEY, 0.9, 3, refire_on_silence=True,
+                 silence_delay_sec=1.5)])
+    assert rows[0]["refire_on_silence"] is True
+    assert rows[0]["silence_delay_sec"] == 1.5
+
+
+def test_triggered_history_marks_an_auto_refire(tmp_path, model):
+    """Activity's history row keeps the auto_refire flag, off by default."""
+    import app_helpers
+
+    made = app_helpers.make_controller(tmp_path / "settings.json", model)
+    try:
+        made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
+                      "confidence": 1.0, "auto_refire": True})
+        made._handle({"type": "triggered", "phrase": PHRASE, "hotkey": HOTKEY,
+                      "confidence": 1.0})
+        assert made.history[-2]["auto_refire"] is True
+        assert made.history[-1]["auto_refire"] is False
+    finally:
+        app_helpers.close_controller(made)
```

## Gate 1 decision (Architect)

APPROVE — solid plan and strong real-model measurement; manual-cancel at `silence_delay_sec=2.0` accepted.

Notes for the builder:
1. **Manual-cancel test delay (`silence_delay_sec=2.0`)**: Approved. Use `silence_delay_sec=2.0` (the default) with a docstring noting Vosk's ~1.3–1.5 s endpointing lag requires a delay above that lag for manual repeat cancellation. Use at least `2.5 s` (e.g. `3.0 s`) of trailing silence after the second `phrase.wav` so that even with up to `0.5 s` chunk quantisation, a bug that re-armed on the second utterance would reliably trigger a 3rd fire.
2. **Guard arm/cancel in `_accept`**: Wrap the arm/cancel step in `if command.refire_on_silence:` so a normal command with `refire_on_silence=False` never arms re-fire and never clears another command's armed state (its speech already resets `quiet_blocks = 0`).
3. **`stop_event` check before `_refire()`**: Inside the `while len(level_tail) >= LEVEL_BYTES:` loop, check `if self.stop_event.is_set(): break` before invoking `_refire()` so a stop arriving mid-chunk (or set by an action) can never fire a pending re-fire.
4. **`validate_silence_refire` shape**: Follow `validate_action`'s field-prefixed list shape (`"refire_on_silence: ..."`, `"silence_delay_sec: ..."`) and validate `silence_delay_sec` unconditionally (even when `refire_on_silence` is `False`, using `math.isfinite` and rejecting `bool`), so `_parse_command`, `validate_command`, and future `v3-21` `by_field` stay consistent.
5. **Pre-fix import hygiene**: Keep `tests/test_silence_refire.py` top-level imports to pre-existing names only (access new symbols like `settings.validate_silence_refire` via module attributes inside test functions) so fail-before runs cleanly as an assertion failure.
6. **DOCS FOR ARCHITECT**: Include the `window.py` `_form_command` / `_update_form` `by_field` handoff note for `v3-21` (do not edit `window.py`, `CLAUDE.md`, or `.forge/`).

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