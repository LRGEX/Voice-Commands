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

ITEM: v3-19 Per-command enabled flag and phrase aliases (core: Command, settings, listener, controller)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I56 (locked): each command gains an optional `enabled: bool = True` toggle (disabled commands are excluded from the Vosk grammar without deleting them) and optional `aliases: tuple[str, ...] = ()` (extra trigger phrases for the same command sharing its action, confidence, app filter, and cooldown).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot temporarily disable a command without deleting it, and cannot bind multiple trigger phrasings (e.g. `"discord clip that"` and `"clip that"`) to one command without duplicating the entire command entry.

WANTED:
1. `listener.py`:
   - Extend `Command` with `enabled: bool = True` and `aliases: tuple[str, ...] = ()` (defaults preserve all existing callers and frozen/hashable dataclass semantics).
   - Add helper `command_phrases(command) -> tuple[str, ...]` returning `(command.phrase, *command.aliases)`.
   - In `Listener.run()` / `_known_commands(model)`:
     - Skip commands where `command.enabled is False` (do NOT add their phrases to the Vosk grammar, do NOT emit vocabulary warnings for disabled commands).
     - If NO enabled commands remain (e.g. every command is disabled), emit a clear `{"type": "error", "message": "no enabled command: enable at least one command to listen"}` and return cleanly (same shape as "no command left").
     - For each enabled command, check vocabulary (`vosk_model_find_word`) on `command.phrase` AND each alias individually: drop any phrase/alias containing an unknown word with a `warning` event naming that phrase, while keeping the command active as long as at least one of its phrases/aliases is known!
     - Register every known phrase and alias in the Vosk grammar (`json.dumps([*all_known_phrases, "[unk]"])`), mapping each spoken text in `by_phrase[spoken] = command` and sharing `last_fire[command.phrase]` across the primary phrase AND all its aliases (so saying the primary phrase and immediately saying an alias obeys the command's single cooldown!).
     - In `"triggered"` / `"ignored"` events, report `"phrase": spoken_text` (or `command.phrase` — pick one consistent rule: `"phrase": command.phrase` keeps Activity/cooldown tracking unified, and optionally `"matched_phrase": spoken` if useful; keep `"phrase": command.phrase` so all existing tests stay 100% consistent!).
2. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"enabled"` or `"aliases"` load cleanly as `enabled=True`, `aliases=()` (update `ONE_COMMAND` exact-JSON pins per L63!).
   - Validation in `_parse_command`, `validate_command`, and reusable `validate_aliases(aliases, primary_phrase=None)`:
     - `enabled` must be a `bool` (reject ints/strings).
     - `aliases` must be a JSON list (or `list | tuple` in `validate_aliases`) of valid phrases obeying the exact same `_phrase_problem` rule (lowercase letters, single spaces, apostrophes, at least two words).
     - Reject duplicates: an alias cannot duplicate `command.phrase`, another alias on the same command, OR any primary phrase / alias of another command (checked across the full command list in `load()` and `validate_command()`).
   - Saving writes `"enabled"` and `"aliases"` via `dataclasses.asdict` and round-trips cleanly.
3. `controller.py`:
   - Expose `"enabled": command.enabled` and `"aliases": command.aliases` in `_command_rows(commands)`.
   - Add `AppController.set_command_enabled(index, enabled)` (atomic `apply_settings` updating only `commands[index]`'s `enabled` flag and restarting the listener if listening; returns `(ok, message)`).
   - Note for `v3-21-commands-v33-ui` in `DOCS FOR ARCHITECT`: `window.py` `_form_command` and `_update_form` `by_field` will wire `enabled`/`aliases` in `v3-21` (L67).

SCOPE: `listener.py`, `settings.py`, `controller.py`, tests (incl. updating `ONE_COMMAND` JSON pins). No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `settings.py` + real `controller.py`; no mic, no real keys, no visible window; reuse `shared_root` / `close_controller` per L68):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with a disabled command (`enabled=False`) does NOT fire when its WAV is played, while an enabled command with `aliases=("discord clip that",)` fires when `"discord clip that"` is spoken and shares cooldown with its primary phrase (fails pre-fix: `settings.load` drops `enabled`/`aliases`).
- All commands disabled → `Listener` emits clear error event and stops cleanly without crashing.
- Vocabulary check: an alias with an unknown word emits a `warning` and is dropped while the known primary phrase still fires (and vice versa).
- `settings.py` validation: rejects non-bool `enabled`, invalid alias syntax (1 word, uppercase, double space), alias duplicating its own primary phrase, duplicate aliases within a command, and alias colliding with another command's phrase/alias. Legacy JSON without `enabled`/`aliases` loads as `enabled=True, aliases=()`.
- `controller.py`: `_command_rows` / `snapshot()["commands"]` carry `enabled` and `aliases`; `set_command_enabled(0, False)` persists to `settings.json` and restarts the listener.

OUT OF SCOPE: `v3-20` silence refire, `v3-21` Commands UI (`window.py`), `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; use `close_controller` for controller teardown (L68); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (1834dd5b4dbc5a39f955718c3dd26a0ea91d480c..bacc84df8a9056c76c76d1926fbf495319b9b6ab)

```
diff --git a/controller.py b/controller.py
index 4f949b8..09e0633 100644
--- a/controller.py
+++ b/controller.py
@@ -26,6 +26,7 @@ lock), and the model thread itself takes nothing else.
 """
 
 import collections
+import dataclasses
 import queue
 import threading
 import time
@@ -73,6 +74,8 @@ def _command_rows(commands):
                   "action_type": command.action_type,
                   "action_value": command.action_value,
                   "action_args": command.action_args,
+                  "enabled": command.enabled,
+                  "aliases": tuple(command.aliases),
                   "action_label": actions.action_summary(command)}
                  for command in commands)
 
@@ -772,6 +775,30 @@ class AppController:
         self._notify()
         return (False, RESTART_MESSAGE) if failed else (True, None)
 
+    def set_command_enabled(self, index, enabled):
+        """Switch ONE command on/off and save+restart through apply_settings.
+
+        (ok, message). The last enabled command may be turned off; the run then
+        restarts into the listener's "no enabled command" error state.
+        """
+        if not isinstance(index, int) or isinstance(index, bool):
+            return False, "invalid command index"
+        if not isinstance(enabled, bool):
+            return False, "enabled must be true or false"
+        with self._run_lock:
+            config = self.settings
+        if config is None:
+            self.ensure_editor_ready()
+            with self._run_lock:
+                config = self.settings
+        if config is None:
+            return False, "the settings are not loaded"
+        if not 0 <= index < len(config.commands):
+            return False, f"there is no command {index}"
+        commands = list(config.commands)
+        commands[index] = dataclasses.replace(commands[index], enabled=enabled)
+        return self.apply_settings(dataclasses.replace(config, commands=commands))
+
     def refresh_input_devices(self):
         """Re-read PortAudio's device list; (names, message) for the picker.
 
diff --git a/listener.py b/listener.py
index 6064dd4..c64ffa1 100644
--- a/listener.py
+++ b/listener.py
@@ -153,6 +153,16 @@ class Command:
     action_type: str = actions.ACTION_HOTKEY
     action_value: str = ""
     action_args: str = ""
+    # v3-19: a command can be switched off without deleting it, and can carry
+    # extra trigger phrasings that share its action, confidence, apps and
+    # cooldown. Defaults keep every old caller correct.
+    enabled: bool = True
+    aliases: tuple[str, ...] = ()
+
+
+def command_phrases(command):
+    """(primary phrase, *aliases): every spoken text that fires `command`."""
+    return (command.phrase, *command.aliases)
 
 
 def unknown_words(model, phrase):
@@ -294,25 +304,35 @@ class Listener:
         source_done = threading.Event()
         try:
             model = self.model if self.model is not None else Model(self.model_path)
+            if not any(command.enabled for command in self.commands):
+                self.events.put({"type": "error",
+                                 "message": "no enabled command: enable at least one "
+                                            "command to listen"})
+                return
             active = self._known_commands(model)
             if not active:
                 self.events.put({"type": "error",
                                  "message": "no command left: every phrase has a word "
                                             "this model does not know"})
                 return
-            # Only two possible results: one command phrase, or "[unk]" for
+            # Only two possible results: one known phrase/alias, or "[unk]" for
             # everything else -- so other speech (Arabic included) never matches.
+            # (command, its known spoken texts): a command with an unknown
+            # primary phrase stays active through a known alias.
+            phrases = [text for _, texts in active for text in texts]
             rec = KaldiRecognizer(model, 16000,
-                                  json.dumps([*(c.phrase for c in active), "[unk]"]))
+                                  json.dumps([*phrases, "[unk]"]))
             rec.SetWords(True)
-            by_phrase = {command.phrase: command for command in active}
-            last_fire = {command.phrase: 0.0 for command in active}
+            by_phrase = {text: command for command, texts in active
+                         for text in texts}
+            # One cooldown per command: an alias and the primary phrase share it.
+            last_fire = {command.phrase: 0.0 for command, _ in active}
 
             with self._open_source(audio, source_done):
                 self.events.put({"type": "listening",
                                  "commands": [{"phrase": command.phrase,
                                                "hotkey": command.hotkey}
-                                              for command in active]})
+                                              for command, _ in active]})
                 level_tail = b""
                 chunk_tail = b""
                 while True:
@@ -397,20 +417,29 @@ class Listener:
                          "action_label": actions.action_summary(command)})
 
     def _known_commands(self, model):
-        """The commands whose every word this model knows; one warning each other.
+        """The enabled commands with at least one known phrase/alias.
 
         Vosk drops grammar words that are missing from its vocabulary without a
         sound (SetLogLevel(-1) mutes its log), so such a phrase could never match.
+        A disabled command is dropped BEFORE the word check (no warning), and a
+        command stays active while at least one of its phrases is known.
         """
         active = []
         for command in self.commands:
-            unknown = unknown_words(model, command.phrase)
-            if unknown:
-                self.events.put({"type": "warning", "phrase": command.phrase,
-                                 "message": "ignoring this command, the model does not "
-                                            "know: " + ", ".join(unknown)})
+            if command.enabled is False:
+                continue
+            known = []
+            for text in command_phrases(command):
+                unknown = unknown_words(model, text)
+                if unknown:
+                    self.events.put({"type": "warning", "phrase": text,
+                                     "message": "ignoring this phrase, the model does "
+                                                "not know: " + ", ".join(unknown)})
+                    continue
+                known.append(text)
+            if not known:
                 continue
-            active.append(command)
+            active.append((command, known))
         return active
 
     def _ignore(self, command, conf, reason):
diff --git a/settings.py b/settings.py
index d5ef225..5389648 100644
--- a/settings.py
+++ b/settings.py
@@ -32,7 +32,8 @@ import global_hotkey
 # listener.py, which recognises them; they are re-exported here, where the
 # settings file is read and written.
 from listener import (COOLDOWN_SEC, HOTKEY, MIC_DEVICE, MIN_CONFIDENCE,
-                      MODEL_PATH, PHRASE, Command, default_commands)
+                      MODEL_PATH, PHRASE, Command, command_phrases,
+                      default_commands)
 
 DEFAULT_VERSION = 1
 # The window's appearance (v2-01). CustomTkinter stores a mode, and
@@ -161,6 +162,38 @@ def validate_pause_hotkey(value):
     return None
 
 
+def _enabled_problem(value):
+    """One rule: enabled is a JSON boolean, never 0/1 or a string."""
+    if isinstance(value, bool):
+        return None
+    return "must be true or false"
+
+
+def validate_aliases(aliases, primary_phrase=None):
+    """Every problem with one command's aliases; [] means they are usable.
+
+    Each alias obeys the same rule as a command phrase (`_phrase_problem`) and
+    may not duplicate the command's own primary phrase or an earlier alias. A
+    non-list/tuple (a JSON string, number, bool or null) is one problem: the
+    JSON form must be a list.
+    """
+    if not isinstance(aliases, (list, tuple)):
+        return ["must be a list of phrases"]
+    problems = []
+    seen = []
+    for index, alias in enumerate(aliases):
+        reason = _phrase_problem(alias)
+        if reason is not None:
+            problems.append(f"alias {index} {reason}")
+        elif primary_phrase is not None and alias == primary_phrase:
+            problems.append(f"alias {alias!r} duplicates the command phrase")
+        elif alias in seen:
+            problems.append(f"duplicate alias {alias!r}")
+        else:
+            seen.append(alias)
+    return problems
+
+
 def _duplicate_problem(phrase, phrases):
     """The one duplicate rule: a phrase belongs to exactly one command."""
     for other in phrases:
@@ -291,6 +324,16 @@ def _parse_command(index, entry):
         if problems:
             field, reason = problems[0].split(": ", 1)
             return None, f"commands[{index}]: {field} {reason}"
+    # v3-19: both keys are optional; an old file without them is enabled and
+    # alias-free.
+    enabled = entry.get("enabled", True)
+    reason = _enabled_problem(enabled)
+    if reason is not None:
+        return None, f"commands[{index}]: enabled {reason}"
+    aliases = entry.get("aliases", [])
+    problems = validate_aliases(aliases, entry["phrase"])
+    if problems:
+        return None, f"commands[{index}]: aliases {problems[0]}"
     # "apps" is optional: an old file without the key (or with []) is ().
     apps = entry.get("apps", [])
     reason = _apps_problem(apps)
@@ -300,7 +343,8 @@ def _parse_command(index, entry):
                    min_confidence=entry["min_confidence"],
                    cooldown_sec=entry["cooldown_sec"],
                    apps=tuple(apps), action_type=action_type,
-                   action_value=action_value, action_args=action_args), None
+                   action_value=action_value, action_args=action_args,
+                   enabled=enabled, aliases=tuple(aliases)), None
 
 
 def validate_command(command, others=(), *, check_exists=True):
@@ -316,6 +360,12 @@ def validate_command(command, others=(), *, check_exists=True):
     reason = _phrase_problem(command.phrase)
     if reason is not None:
         problems.append(f"phrase: {reason}")
+    reason = _enabled_problem(command.enabled)
+    if reason is not None:
+        problems.append(f"enabled: {reason}")
+    problems.extend(f"aliases: {problem}"
+                    for problem in validate_aliases(command.aliases,
+                                                    command.phrase))
     problems.extend(validate_action(command.action_type, command.hotkey,
                                     command.action_value, command.action_args,
                                     check_exists=check_exists))
@@ -326,10 +376,16 @@ def validate_command(command, others=(), *, check_exists=True):
         reason = problem(value)
         if reason is not None:
             problems.append(f"{name}: {reason}")
-    duplicate = _duplicate_problem(command.phrase,
-                                   [other.phrase for other in others])
+    # Cross-command uniqueness covers BOTH the primary phrases and the aliases
+    # of every other command (v3-19).
+    other_texts = [text for other in others for text in command_phrases(other)]
+    duplicate = _duplicate_problem(command.phrase, other_texts)
     if duplicate is not None:
         problems.append(f"phrase: {duplicate}")
+    for alias in command.aliases:
+        duplicate = _duplicate_problem(alias, other_texts)
+        if duplicate is not None:
+            problems.append(f"aliases: {duplicate}")
     return problems
 
 
@@ -366,12 +422,17 @@ def load(path=None):
         if problem is not None:
             errors.append(problem)
             continue
-        if command.phrase in first_index:
+        # Atomic per command: check the phrase AND every alias before adding
+        # any of them, so a rejected command never pollutes first_index.
+        texts = command_phrases(command)
+        collision = next((text for text in texts if text in first_index), None)
+        if collision is not None:
             errors.append(f"commands[{index}]: "
-                          f"{_duplicate_problem(command.phrase, first_index)} "
-                          f"(first at index {first_index[command.phrase]})")
+                          f"{_duplicate_problem(collision, first_index)} "
+                          f"(first at index {first_index[collision]})")
             continue
-        first_index[command.phrase] = index
+        for text in texts:
+            first_index[text] = index
         commands.append(command)
     if not commands:
         errors.append("commands: no usable command left, using the default")
diff --git a/tests/test_command_aliases.py b/tests/test_command_aliases.py
new file mode 100644
index 0000000..91186d8
--- /dev/null
+++ b/tests/test_command_aliases.py
@@ -0,0 +1,346 @@
+"""Per-command enabled flag and phrase aliases (v3-19).
+
+Real settings.py, real controller.py and the REAL Vosk model; the audio source
+and key sender are injected, so no microphone is opened and no key is pressed
+(tests/conftest.py enforces both). The commands always come from a scratch
+settings.json through settings.load(), so the pre-fix tree fails these tests by
+assertion, never by an unknown Command keyword.
+"""
+
+import itertools
+import json
+import queue
+import wave
+from pathlib import Path
+
+import app_helpers
+import settings
+from listener import Listener
+
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000  # bytes per chunk: what the mic callback delivers
+
+
+def wav_chunks(name):
+    """One fixture's WAV body in the mic's chunk size."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
+
+
+def chained(*names):
+    return itertools.chain.from_iterable(wav_chunks(name) for name in names)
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
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+def of_type(events, kind):
+    return [event for event in events if event["type"] == kind]
+
+
+def command_dict(phrase, hotkey, **overrides):
+    command = {"phrase": phrase, "hotkey": hotkey,
+               "min_confidence": 0.9, "cooldown_sec": 3}
+    command.update(overrides)
+    return command
+
+
+def write_settings(path, commands):
+    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
+    return path
+
+
+def run_from_settings(path, names, model):
+    """Load the scratch file and drive a real Listener over `names`."""
+    config, errors = settings.load(path)
+    assert errors == []
+    events = queue.Queue()
+    sender = Sender()
+    listener = Listener(events=events, send_key=sender,
+                        audio_source=chained(*names), model=model,
+                        commands=config.commands)
+    listener.run()
+    return sender, drain(events)
+
+
+def test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires(model,
+                                                                      tmp_path):
+    """REGRESSION: ITEM19_REG - a disabled command never fires; an enabled alias does."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c", enabled=False),
+        command_dict("the weather is nice today", "ctrl+f1",
+                     aliases=["play some music"]),
+    ])
+
+    # The disabled command's own speech does nothing at all...
+    sender, events = run_from_settings(path, ("phrase.wav",), model)
+    assert sender.calls == []
+    assert [event for event in events
+            if event["type"] in ("triggered", "ignored")] == []
+
+    # ...while the enabled command's alias fires with that command's hotkey.
+    sender, events = run_from_settings(path, ("phrase_b.wav",), model)
+    assert sender.calls == ["ctrl+f1"]
+    triggered = of_type(events, "triggered")
+    assert [event["phrase"] for event in triggered] == ["the weather is nice today"]
+
+
+def test_alias_shares_the_primary_phrase_cooldown(model, tmp_path):
+    """Alias then primary back to back: one fire and one cooldown ignore."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("play some music", "ctrl+f1",
+                     aliases=["discord clip that"]),
+    ])
+
+    sender, events = run_from_settings(path, ("phrase_then_b.wav",), model)
+
+    triggered = of_type(events, "triggered")
+    assert [event["phrase"] for event in triggered] == ["play some music"]
+    ignored = of_type(events, "ignored")
+    assert [event["reason"] for event in ignored] == ["cooldown"]
+    assert sender.calls == ["ctrl+f1"]
+
+
+def test_every_command_disabled_emits_the_new_error_and_stops(model, tmp_path):
+    """No enabled command: the clear error event, then a clean stop."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c", enabled=False),
+    ])
+
+    sender, events = run_from_settings(path, ("phrase.wav",), model)
+
+    assert kinds(events) == ["error", "stopped"]
+    assert events[0]["message"] == \
+        "no enabled command: enable at least one command to listen"
+    assert sender.calls == []
+
+
+def kinds(events):
+    return [event["type"] for event in events]
+
+
+def test_unknown_alias_warns_and_drops_while_the_primary_fires(model, tmp_path):
+    """An alias with a word the model lacks is dropped; the command stays."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["zorbulon clip that"]),
+    ])
+
+    sender, events = run_from_settings(path, ("phrase.wav",), model)
+
+    warnings = of_type(events, "warning")
+    assert [event["phrase"] for event in warnings] == ["zorbulon clip that"]
+    assert [event["phrase"] for event in of_type(events, "triggered")] == \
+        ["discord clip that"]
+    assert sender.calls == ["alt+c"]
+
+
+def test_unknown_primary_keeps_the_command_alive_through_a_known_alias(model,
+                                                                      tmp_path):
+    """A known alias alone keeps the command active; the event names the phrase."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("zorbulon clip that", "alt+c",
+                     aliases=["discord clip that"]),
+    ])
+
+    sender, events = run_from_settings(path, ("phrase.wav",), model)
+
+    assert [event["phrase"] for event in of_type(events, "warning")] == \
+        ["zorbulon clip that"]
+    assert [event["phrase"] for event in of_type(events, "triggered")] == \
+        ["zorbulon clip that"]
+    assert sender.calls == ["alt+c"]
+
+
+# ---- settings validation --------------------------------------------------
+
+def load_commands(tmp_path, commands):
+    path = write_settings(tmp_path / "settings.json", commands)
+    return settings.load(path)
+
+
+def test_non_bool_enabled_is_rejected(tmp_path):
+    for value in (0, 1, "true", None):
+        config, errors = load_commands(
+            tmp_path, [command_dict("discord clip that", "alt+c",
+                                    enabled=value)])
+        assert errors[0] == "commands[0]: enabled must be true or false", value
+        assert len(errors) == 2, (value, errors)
+        assert config.commands == settings.default_commands()
+
+
+def test_invalid_alias_syntax_is_rejected(tmp_path):
+    cases = {
+        "one": "must be at least two words",
+        "Discord Clip That": "may only use lowercase letters",
+        "discord  clip that": "must use single spaces",
+    }
+    for alias, reason in cases.items():
+        config, errors = load_commands(
+            tmp_path, [command_dict("discord clip that", "alt+c",
+                                    aliases=[alias])])
+        assert len(errors) == 2, (alias, errors)
+        assert errors[0].startswith("commands[0]: aliases alias 0 ")
+        assert reason in errors[0], (alias, errors[0])
+        assert config.commands == settings.default_commands()
+
+
+def test_alias_must_not_duplicate_its_own_phrase_or_another_alias(tmp_path):
+    config, errors = load_commands(tmp_path, [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["discord clip that"]),
+    ])
+    assert errors[0] == \
+        "commands[0]: aliases alias 'discord clip that' duplicates the command phrase"
+    assert config.commands == settings.default_commands()
+
+    config, errors = load_commands(tmp_path, [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["play some music", "play some music"]),
+    ])
+    assert errors[0] == "commands[0]: aliases duplicate alias 'play some music'"
+    assert config.commands == settings.default_commands()
+
+
+def test_alias_must_not_collide_with_another_command(tmp_path):
+    config, errors = load_commands(tmp_path, [
+        command_dict("discord clip that", "alt+c"),
+        command_dict("play some music", "ctrl+f1",
+                     aliases=["discord clip that"]),
+    ])
+    assert errors == [
+        "commands[1]: duplicate phrase 'discord clip that' (first at index 0)"]
+    assert [command.phrase for command in config.commands] == \
+        ["discord clip that"]
+
+    # ...and the other direction: a phrase colliding with an earlier alias.
+    config, errors = load_commands(tmp_path, [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["play some music"]),
+        command_dict("play some music", "ctrl+f1"),
+    ])
+    assert errors == [
+        "commands[1]: duplicate phrase 'play some music' (first at index 0)"]
+
+
+def test_legacy_json_without_the_new_keys_loads_enabled_and_alias_free(tmp_path):
+    """An old file without "enabled"/"aliases" keeps working unchanged."""
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c"),
+    ])
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.commands[0].enabled is True
+    assert config.commands[0].aliases == ()
+
+
+def test_save_writes_both_keys_and_round_trips(tmp_path):
+    config, errors = load_commands(tmp_path, [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["play some music"]),
+        command_dict("the weather is nice today", "ctrl+f1", enabled=False),
+    ])
+    assert errors == []
+    path = tmp_path / "saved.json"
+
+    settings.save(config, path)
+
+    written = json.loads(path.read_text(encoding="utf-8"))
+    assert written["commands"][0]["enabled"] is True
+    assert written["commands"][0]["aliases"] == ["play some music"]
+    assert written["commands"][1]["enabled"] is False
+    assert written["commands"][1]["aliases"] == []
+    reloaded, errors = settings.load(path)
+    assert errors == []
+    assert reloaded.commands == config.commands
+
+
+# ---- controller -----------------------------------------------------------
+
+def test_validate_command_covers_enabled_and_aliases():
+    good = settings.Command("discord clip that", "alt+c", 0.9, 3,
+                            aliases=("play some music",))
+    assert settings.validate_command(good) == []
+
+    bad_enabled = settings.Command("discord clip that", "alt+c", 0.9, 3,
+                                   enabled=1)
+    assert "enabled: must be true or false" in settings.validate_command(bad_enabled)
+
+    bad_alias = settings.Command("discord clip that", "alt+c", 0.9, 3,
+                                 aliases=("one",))
+    assert "aliases: alias 0 must be at least two words" in \
+        settings.validate_command(bad_alias)
+
+    other = settings.Command("play some music", "ctrl+f1", 0.9, 3,
+                             aliases=("the weather is nice today",))
+    collision = settings.Command("discord clip that", "alt+c", 0.9, 3,
+                                 aliases=("the weather is nice today",))
+    assert "aliases: duplicate phrase 'the weather is nice today'" in \
+        settings.validate_command(collision, others=(other,))
+
+
+def test_command_rows_carry_enabled_and_aliases(tmp_path, model):
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c",
+                     aliases=["play some music"]),
+        command_dict("the weather is nice today", "ctrl+f1", enabled=False),
+    ])
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "listening")
+        rows = controller.snapshot()["commands"]
+        assert [(row["enabled"], row["aliases"]) for row in rows] == [
+            (True, ("play some music",)),
+            (False, ()),
+        ]
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_set_command_enabled_persists_and_restarts(tmp_path, model):
+    path = write_settings(tmp_path / "settings.json", [
+        command_dict("discord clip that", "alt+c"),
+    ])
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.state == "listening")
+
+        ok, message = controller.set_command_enabled(0, False)
+
+        assert (ok, message) == (True, None)
+        assert app_helpers.wait_until(lambda: controller.state == "error")
+        assert "no enabled command" in controller.message
+        written = json.loads(path.read_text(encoding="utf-8"))
+        assert written["commands"][0]["enabled"] is False
+
+        # Disabling the last command is allowed; bad arguments are refused.
+        assert controller.set_command_enabled(1, False) == \
+            (False, "there is no command 1")
+        assert controller.set_command_enabled(0, 1) == \
+            (False, "enabled must be true or false")
+        assert controller.set_command_enabled(True, False) == \
+            (False, "invalid command index")
+    finally:
+        app_helpers.close_controller(controller)
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index bcb1af9..8ecd273 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -20,7 +20,8 @@ PHRASE = "discord clip that"
 ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
-                "action_type": "hotkey", "action_value": "", "action_args": ""}]
+                "action_type": "hotkey", "action_value": "", "action_args": "",
+                "enabled": True, "aliases": []}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                                "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 5305711..2c39d85 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -27,7 +27,8 @@ PHRASE = "discord clip that"
 EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
-                "action_type": "hotkey", "action_value": "", "action_args": ""}]
+                "action_type": "hotkey", "action_value": "", "action_args": "",
+                "enabled": True, "aliases": []}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
                                "apps": []}]
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 1a9c9b5..0fcc187 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -43,7 +43,8 @@ REPO_ROOT = Path(__file__).resolve().parents[1]
 MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                 "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
-                "action_type": "hotkey", "action_value": "", "action_args": ""}]
+                "action_type": "hotkey", "action_value": "", "action_args": "",
+                "enabled": True, "aliases": []}]
 MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")
```

## Gate 1 decision (Architect)

APPROVE — plan matches spec; allow disabling the last enabled command.

Notes for the builder:
- **Answer to Question for Architect**: Yes, `set_command_enabled` MAY disable the last enabled command. Persist `enabled=False` and let `apply_settings` restart the listener (if listening) into the new `"no enabled command: enable at least one command to listen"` error state cleanly; do not refuse disabling the last command.
- **`load()` collision check atomicity**: Check `command.phrase` and every alias in `command.aliases` against `first_index` before inserting any of that command's phrases into `first_index`, so a rejected command never pollutes `first_index` for later entries.
- **`validate_command()` completeness**: Validate `enabled` (strict `bool`), `validate_aliases(command.aliases, command.phrase)`, and cross-command collisions of both `command.phrase` and each alias against every phrase and alias of `others`.
- **`set_command_enabled(index, enabled)`**: Ensure settings are loaded (if `self.settings is None`, load via `ensure_editor_ready()` or return `(False, ...)` consistently with other mutators) and reject invalid/non-int/bool indices cleanly.
- **DOCS FOR ARCHITECT**: Include the note that `window.py` `_form_command` / `_update_form` will wire `enabled`/`aliases` in `v3-21` (and that `self_test._check_grammar` still counts primary phrases only).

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