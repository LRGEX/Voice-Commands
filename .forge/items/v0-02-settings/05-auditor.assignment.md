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

ITEM: v0-02 settings — settings.py + settings.json holding a LIST of voice commands; today's command is entry 1; the console wrapper reads it
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: ledger Roadmap v0.2 + Design intake I4 ("add other phrases and hotkeys … make it a general app") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The phrase, hotkey, confidence, cooldown and mic live as constants at the top of `listener.py`. The general app
(several commands, a settings UI later) needs them in a settings file that the app loads and saves.

SCOPE (this item only):
1. New `settings.py`:
   - data model: `Command(phrase: str, hotkey: str, min_confidence: float, cooldown_sec: float)` and
     `Settings(version: int = 1, commands: list[Command], mic_device: int | None, model_path: str)`.
   - defaults = today's constants from `listener.py`: one command "discord clip that" → "alt+c", 0.90, 3 s;
     mic_device None; model_path "vosk-model-small-en-us-0.15". Read the values FROM `listener.py`'s constants, do not
     copy the numbers.
   - file location: `%APPDATA%\VoiceCommands\settings.json` by default; every function takes an optional path so tests
     use `tmp_path` and NEVER touch the real APPDATA file.
   - `load(path=None) -> (Settings, list[str] errors)`:
     missing file → defaults, no errors, and the defaults are written to the file;
     invalid JSON or an invalid entry → the result stays usable: an invalid command entry is dropped with an error
     line naming its index and reason; a broken file → defaults + one error. A broken user file is NEVER overwritten
     by load; it is left as it is.
   - `save(settings, path=None)`: atomic (write a temp file in the same folder, then `os.replace`), UTF-8, indented.
   - validation, one rule each, each with an error message: phrase = lowercase letters, spaces and apostrophes only,
     2+ words, stripped; hotkey accepted by the REAL `keyboard.parse_hotkey` (cite its docs/source); min_confidence in
     [0, 1]; cooldown_sec >= 0; duplicate phrases → the later one is dropped; commands list may not end empty (empty →
     defaults' command + an error).
   - unknown keys are ignored (forward compatibility), and `version` is kept.
2. `discord_clip_voice.py` loads the settings and runs the `Listener` with commands[0] (phrase, hotkey, confidence,
   cooldown), mic_device and model_path; it prints each load error once at start. One command only in this item;
   several phrases are v0-03.
3. `Listener` gains NO new behaviour. If it needs the mic_device / model_path as constructor arguments, add only those
   parameters with today's values as defaults.

TESTS (real `keyboard.parse_hotkey`, real files under `tmp_path`, no APPDATA access, no real keys, no mic):
- missing file → defaults equal listener.py's constants, file created;
- round trip save → load gives equal settings;
- each validation rule has one test (bad phrase, bad hotkey, confidence 1.5, cooldown -1, duplicate phrase, empty
  list, broken JSON) with the expected error text and the broken file unchanged on disk;
- atomic save: a failure during write leaves the old file intact (simulate by making the temp write fail);
- a guard test that fails if any test resolves the real `%APPDATA%\VoiceCommands` path.

OUT OF SCOPE: several phrases in the recognizer (v0-03), tray, window, any change to recognition behaviour,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT".

RULES (ledger Standing rules + lessons L1–L5):
- Tests import the REAL libraries; no catch-all mocks.
- Cite the docs (URL or installed package path) for each NEW external API call (`keyboard.parse_hotkey`, `os.replace`).
- Never run the real mic listener or send real keys during tests.

## Builder diff (4aa24cb92f306781874d1f40e19e40d848a819cd..fc21aa4980dc7712b38844c867655717f3065002)

```
diff --git a/discord_clip_voice.py b/discord_clip_voice.py
index b3039f0..1074d08 100644
--- a/discord_clip_voice.py
+++ b/discord_clip_voice.py
@@ -4,7 +4,7 @@ Say the trigger phrase -> presses Alt+C.
 
 Console wrapper around listener.Listener: the recognition loop runs on a worker
 thread and this file only prints the events and turns Ctrl+C into a clean stop.
-The loop, the settings and the seams live in listener.py.
+The loop and its seams live in listener.py; the commands live in settings.py.
 
 Setup (once):
   pip install vosk sounddevice keyboard
@@ -18,11 +18,27 @@ Run:
 import queue
 import threading
 
-from listener import PHRASE, Listener
+import settings
+from listener import Listener
 
 
-def main():
-    listener = Listener()
+def build_listener(config, **kwargs):
+    """The Listener for commands[0]; construction loads no model and opens no mic."""
+    command = config.commands[0]
+    return Listener(phrase=command.phrase, hotkey=command.hotkey,
+                    min_confidence=command.min_confidence,
+                    cooldown_sec=command.cooldown_sec,
+                    mic_device=config.mic_device,
+                    model_path=config.model_path,
+                    **kwargs)
+
+
+def main(settings_path=None):
+    config, errors = settings.load(settings_path)
+    for error in errors:
+        print(f"Settings: {error}")
+    listener = build_listener(config)
+    phrase = config.commands[0].phrase
     worker = threading.Thread(target=listener.run, daemon=True)
     worker.start()
     try:
@@ -33,7 +49,7 @@ def main():
                 continue
             kind = event["type"]
             if kind == "listening":
-                print(f'Listening for "{PHRASE}"... (Ctrl+C to quit)')
+                print(f'Listening for "{phrase}"... (Ctrl+C to quit)')
             elif kind == "triggered":
                 print(f"Clipped! (confidence {event['confidence']:.2f})")
             elif kind == "ignored":
diff --git a/listener.py b/listener.py
index f523d46..d1c7e42 100644
--- a/listener.py
+++ b/listener.py
@@ -62,11 +62,14 @@ class Listener:
 
     audio_source: iterable of bytes chunks (the tests), or None for the real
     microphone. send_key: called with the hotkey string.
+    mic_device / model_path: the real microphone and the model directory
+    (settings.py supplies them per run; the defaults are today's values).
     """
 
     def __init__(self, events=None, stop_event=None, send_key=None,
                  audio_source=None, model=None, phrase=PHRASE, hotkey=HOTKEY,
-                 min_confidence=MIN_CONFIDENCE, cooldown_sec=COOLDOWN_SEC):
+                 min_confidence=MIN_CONFIDENCE, cooldown_sec=COOLDOWN_SEC,
+                 mic_device=MIC_DEVICE, model_path=MODEL_PATH):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
@@ -76,13 +79,15 @@ class Listener:
         self.hotkey = hotkey
         self.min_confidence = min_confidence
         self.cooldown_sec = cooldown_sec
+        self.mic_device = mic_device
+        self.model_path = model_path
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
         audio = queue.Queue()
         source_done = threading.Event()
         try:
-            model = self.model if self.model is not None else Model(MODEL_PATH)
+            model = self.model if self.model is not None else Model(self.model_path)
             # Only two possible results: the phrase, or "[unk]" for everything else.
             rec = KaldiRecognizer(model, 16000, json.dumps([self.phrase, "[unk]"]))
             rec.SetWords(True)
@@ -129,7 +134,7 @@ class Listener:
     def _open_source(self, audio, source_done):
         if self.audio_source is None:
             return sd.RawInputStream(samplerate=16000, blocksize=MIC_BLOCKSIZE,
-                                     dtype="int16", channels=1, device=MIC_DEVICE,
+                                     dtype="int16", channels=1, device=self.mic_device,
                                      callback=lambda indata, frames, time_info, status:
                                      audio.put(bytes(indata)))
         return _IterableSource(self.audio_source, audio, source_done)
diff --git a/settings.py b/settings.py
new file mode 100644
index 0000000..cc959da
--- /dev/null
+++ b/settings.py
@@ -0,0 +1,216 @@
+"""
+Voice-command settings for the Discord clip voice trigger.
+
+The commands (phrase -> hotkey), the confidence and cooldown, the microphone and
+the model path live in a JSON file -- %APPDATA%\\VoiceCommands\\settings.json by
+default -- so the app can load and save them. Today's single command is the
+default, built from the constants in listener.py so the numbers exist once.
+
+Every function takes an optional path; the tests pass a tmp_path, so the real
+file is never read or written.
+
+External API used here (both real, no fallback):
+  keyboard.parse_hotkey -- installed package 0.13.5,
+  %APPDATA%\\Python\\Python312\\site-packages\\keyboard\\__init__.py:328
+  (it calls key_to_scan_codes at :298, which raises ValueError for an unknown
+  key name, so an unknown hotkey is rejected by the REAL parser).
+  os.replace -- https://docs.python.org/3/library/os.html#os.replace
+  (a failed replace leaves the target untouched; the swap is atomic).
+"""
+
+import dataclasses
+import json
+import os
+import re
+
+import keyboard
+
+from listener import (COOLDOWN_SEC, HOTKEY, MIC_DEVICE, MIN_CONFIDENCE,
+                      MODEL_PATH, PHRASE)
+
+DEFAULT_VERSION = 1
+SETTINGS_FOLDER = "VoiceCommands"
+SETTINGS_FILE = "settings.json"
+# lowercase letters, single spaces, apostrophes; anchored by fullmatch below.
+PHRASE_RE = re.compile(r"[a-z']+(?: [a-z']+)*")
+
+
+@dataclasses.dataclass(frozen=True)
+class Command:
+    """One trigger phrase and the hotkey it presses."""
+
+    phrase: str
+    hotkey: str
+    min_confidence: float
+    cooldown_sec: float
+
+
+def default_commands():
+    """Today's command, read from listener.py's constants (not copied)."""
+    return [Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=MIN_CONFIDENCE,
+                    cooldown_sec=COOLDOWN_SEC)]
+
+
+@dataclasses.dataclass
+class Settings:
+    """Everything a run needs. `commands` first: a default field may not follow
+    a required one (dataclass rule), and a list needs default_factory."""
+
+    commands: list[Command] = dataclasses.field(default_factory=default_commands)
+    version: int = DEFAULT_VERSION
+    mic_device: int | None = MIC_DEVICE
+    model_path: str = MODEL_PATH
+
+
+def default_path():
+    """%APPDATA%\\VoiceCommands\\settings.json -- the only place APPDATA is read."""
+    return os.path.join(os.environ["APPDATA"], SETTINGS_FOLDER, SETTINGS_FILE)
+
+
+def _is_number(value):
+    # True is an int in Python, so bools are rejected on purpose.
+    return isinstance(value, (int, float)) and not isinstance(value, bool)
+
+
+def _phrase_problem(phrase):
+    if not isinstance(phrase, str):
+        return "must be text"
+    if phrase != phrase.strip():
+        return "must not start or end with a space"
+    if "  " in phrase:
+        # Vosk returns single-spaced text, so a double space can never match.
+        return "must use single spaces"
+    if PHRASE_RE.fullmatch(phrase) is None:
+        return "may only use lowercase letters, spaces and apostrophes"
+    if len(phrase.split(" ")) < 2:
+        return "must be at least two words"
+    return None
+
+
+def _hotkey_problem(hotkey):
+    if not isinstance(hotkey, str):
+        return "must be text"
+    try:
+        keyboard.parse_hotkey(hotkey)
+    except ValueError:
+        return f"{hotkey!r} is not a keyboard shortcut"
+    return None
+
+
+def _confidence_problem(value):
+    if not _is_number(value) or not 0 <= value <= 1:
+        return "must be a number between 0 and 1"
+    return None
+
+
+def _cooldown_problem(value):
+    if not _is_number(value) or value < 0:
+        return "must be a number 0 or more"
+    return None
+
+
+def _parse_command(index, entry):
+    """(Command, None) or (None, 'commands[i]: <reason>') for one entry."""
+    if not isinstance(entry, dict):
+        return None, f"commands[{index}]: must be a JSON object"
+    checks = (("phrase", _phrase_problem), ("hotkey", _hotkey_problem),
+              ("min_confidence", _confidence_problem),
+              ("cooldown_sec", _cooldown_problem))
+    for name, problem in checks:
+        reason = problem(entry.get(name))
+        if reason is not None:
+            return None, f"commands[{index}]: {name} {reason}"
+    return Command(phrase=entry["phrase"], hotkey=entry["hotkey"],
+                   min_confidence=entry["min_confidence"],
+                   cooldown_sec=entry["cooldown_sec"]), None
+
+
+def load(path=None):
+    """Return (Settings, list[str] errors). Never raises for a bad file, never
+    rewrites an existing one: a broken file is left exactly as it is."""
+    target = os.fspath(default_path() if path is None else path)
+    errors = []
+    if not os.path.exists(target):
+        settings = Settings()
+        try:
+            save(settings, target)
+        except OSError as exc:
+            errors.append(f"{target}: could not be created ({exc})")
+        return settings, errors
+
+    try:
+        with open(target, encoding="utf-8") as handle:
+            data = json.load(handle)
+    except (OSError, ValueError) as exc:
+        return Settings(), [f"{target}: {exc}"]
+
+    if not isinstance(data, dict):
+        return Settings(), [f"{target}: the file must contain a JSON object"]
+
+    entries = data.get("commands")
+    if not isinstance(entries, list):
+        return Settings(), [f"{target}: 'commands' must be a JSON list"]
+
+    commands = []
+    first_index = {}
+    for index, entry in enumerate(entries):
+        command, problem = _parse_command(index, entry)
+        if problem is not None:
+            errors.append(problem)
+            continue
+        if command.phrase in first_index:
+            errors.append(f"commands[{index}]: duplicate phrase {command.phrase!r} "
+                          f"(first at index {first_index[command.phrase]})")
+            continue
+        first_index[command.phrase] = index
+        commands.append(command)
+    if not commands:
+        errors.append("commands: no usable command left, using the default")
+        commands = default_commands()
+
+    settings = Settings(commands=commands,
+                        # unknown keys are ignored; version is kept as stored.
+                        version=data.get("version", DEFAULT_VERSION),
+                        mic_device=data.get("mic_device", MIC_DEVICE),
+                        model_path=data.get("model_path", MODEL_PATH))
+    if not (settings.mic_device is None
+            or (isinstance(settings.mic_device, int)
+                and not isinstance(settings.mic_device, bool))):
+        errors.append("mic_device must be an integer device index or null, "
+                      "using the default")
+        settings.mic_device = MIC_DEVICE
+    if not isinstance(settings.model_path, str) or not settings.model_path:
+        errors.append("model_path must be a non-empty string, using the default")
+        settings.model_path = MODEL_PATH
+    return settings, errors
+
+
+def save(settings, path=None):
+    """Write atomically: a temp file next to the target, then os.replace."""
+    target = os.fspath(default_path() if path is None else path)
+    folder = os.path.dirname(target)
+    if folder:
+        os.makedirs(folder, exist_ok=True)
+    temp = target + ".tmp"
+    try:
+        with open(temp, "w", encoding="utf-8") as handle:
+            json.dump(_as_dict(settings), handle, indent=2, ensure_ascii=False)
+            handle.write("\n")
+            handle.flush()
+            os.fsync(handle.fileno())
+        os.replace(temp, target)
+    finally:
+        if os.path.exists(temp):
+            try:
+                os.remove(temp)
+            except OSError:
+                pass
+
+
+def _as_dict(settings):
+    return {
+        "version": settings.version,
+        "mic_device": settings.mic_device,
+        "model_path": settings.model_path,
+        "commands": [dataclasses.asdict(command) for command in settings.commands],
+    }
diff --git a/tests/test_settings.py b/tests/test_settings.py
new file mode 100644
index 0000000..773456a
--- /dev/null
+++ b/tests/test_settings.py
@@ -0,0 +1,344 @@
+"""Tests for settings.py: the voice-command file, its validation and its saving.
+
+Everything runs on real files under tmp_path and the real
+keyboard.parse_hotkey. tests/conftest.py already forbids the real keyboard and
+mic; the autouse fixture below adds the settings-side guard: any code that
+resolves %APPDATA%\\VoiceCommands instead of using the path it was given FAILS,
+so no test can read or write the real file.
+"""
+
+import json
+import queue
+import threading
+
+import pytest
+
+import discord_clip_voice
+import listener
+import settings
+
+
+@pytest.fixture(autouse=True)
+def no_real_appdata(monkeypatch):
+    """Any path-less settings call must fail loudly, never touch the real file."""
+
+    def forbidden(*args, **kwargs):
+        raise AssertionError(
+            "a test resolved the real APPDATA settings path; pass an explicit path")
+
+    monkeypatch.setattr(settings, "default_path", forbidden)
+
+
+def command_dict(**overrides):
+    command = {"phrase": "discord clip that", "hotkey": "alt+c",
+               "min_confidence": 0.9, "cooldown_sec": 3}
+    command.update(overrides)
+    return command
+
+
+def settings_dict(commands=None, **overrides):
+    data = {"version": 1, "mic_device": None, "model_path": listener.MODEL_PATH,
+            "commands": [command_dict()] if commands is None else commands}
+    data.update(overrides)
+    return data
+
+
+def write_settings(path, data):
+    path.write_text(json.dumps(data), encoding="utf-8")
+    return path.read_text(encoding="utf-8")
+
+
+def load_broken(tmp_path, commands, **overrides):
+    """Write a file with a bad entry, load it, and prove the file is untouched."""
+    path = tmp_path / "settings.json"
+    before = write_settings(path, settings_dict(commands=commands, **overrides))
+    config, errors = settings.load(path)
+    assert path.read_text(encoding="utf-8") == before
+    return config, errors
+
+
+def test_settings_ITEM02_REG_defaults_written_when_missing(tmp_path):
+    """REGRESSION: ITEM02_REG - no file -> listener.py's values, and the file is created."""
+    path = tmp_path / "VoiceCommands" / "settings.json"
+    assert not path.exists()
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.version == 1
+    assert len(config.commands) == 1
+    command = config.commands[0]
+    assert command.phrase == listener.PHRASE
+    assert command.hotkey == listener.HOTKEY
+    assert command.min_confidence == listener.MIN_CONFIDENCE
+    assert command.cooldown_sec == listener.COOLDOWN_SEC
+    assert config.mic_device == listener.MIC_DEVICE
+    assert config.model_path == listener.MODEL_PATH
+    assert path.exists()
+    written = json.loads(path.read_text(encoding="utf-8"))
+    assert [entry["phrase"] for entry in written["commands"]] == [listener.PHRASE]
+    assert written["commands"][0]["hotkey"] == listener.HOTKEY
+    assert written["model_path"] == listener.MODEL_PATH
+
+
+def test_round_trip_save_then_load(tmp_path):
+    """A saved Settings loads back equal, including the second command."""
+    path = tmp_path / "settings.json"
+    original = settings.Settings(
+        commands=[settings.Command(phrase="discord clip that", hotkey="alt+c",
+                                   min_confidence=0.9, cooldown_sec=3),
+                  settings.Command(phrase="clip it now", hotkey="ctrl+shift+k",
+                                   min_confidence=0.75, cooldown_sec=1.5)],
+        version=2, mic_device=3, model_path="some-model")
+
+    settings.save(original, path)
+    loaded, errors = settings.load(path)
+
+    assert errors == []
+    assert loaded == original
+    assert loaded.version == 2
+    assert loaded.mic_device == 3
+    assert loaded.model_path == "some-model"
+
+
+def test_unknown_keys_ignored_and_version_kept(tmp_path):
+    """Forward compatibility: unknown keys everywhere are ignored, version survives."""
+    path = tmp_path / "settings.json"
+    data = settings_dict(version=7, something_new={"a": 1})
+    data["commands"][0]["volume"] = 11
+    write_settings(path, data)
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.version == 7
+    assert config.commands[0].phrase == "discord clip that"
+    assert config.commands == settings.default_commands()
+
+
+@pytest.mark.parametrize("phrase, reason", [
+    ("discord  clip that", "must use single spaces"),
+    (" discord clip that", "must not start or end with a space"),
+    ("discord clip that ", "must not start or end with a space"),
+    ("discord", "must be at least two words"),
+    ("discord clip 2", "may only use lowercase letters, spaces and apostrophes"),
+    ("discord clip THAT", "may only use lowercase letters, spaces and apostrophes"),
+    (5, "must be text"),
+])
+def test_bad_phrase_dropped(tmp_path, phrase, reason):
+    """One broken phrase rule each: the entry is dropped, the reason names it."""
+    config, errors = load_broken(tmp_path, [command_dict(), command_dict(phrase=phrase)])
+
+    assert errors == [f"commands[1]: phrase {reason}"]
+    assert [command.phrase for command in config.commands] == ["discord clip that"]
+
+
+@pytest.mark.parametrize("hotkey, reason", [
+    ("alt+nope", "'alt+nope' is not a keyboard shortcut"),
+    ("", "'' is not a keyboard shortcut"),
+    ("alt+", "'alt+' is not a keyboard shortcut"),
+    (5, "must be text"),
+])
+def test_bad_hotkey_dropped(tmp_path, hotkey, reason):
+    """The REAL keyboard.parse_hotkey rejects it; the entry is dropped."""
+    config, errors = load_broken(tmp_path, [command_dict(), command_dict(hotkey=hotkey)])
+
+    assert errors == [f"commands[1]: hotkey {reason}"]
+    assert [command.hotkey for command in config.commands] == ["alt+c"]
+
+
+@pytest.mark.parametrize("value", [1.5, -0.1, True, "0.9", None])
+def test_bad_confidence_dropped(tmp_path, value):
+    """min_confidence must be a real number in [0, 1]; True is not a number here."""
+    config, errors = load_broken(tmp_path, [command_dict(),
+                                            command_dict(min_confidence=value)])
+
+    assert errors == ["commands[1]: min_confidence must be a number between 0 and 1"]
+    assert len(config.commands) == 1
+
+
+@pytest.mark.parametrize("value", [-1, True, "3", None])
+def test_bad_cooldown_dropped(tmp_path, value):
+    """cooldown_sec must be a real number >= 0."""
+    config, errors = load_broken(tmp_path, [command_dict(),
+                                            command_dict(cooldown_sec=value)])
+
+    assert errors == ["commands[1]: cooldown_sec must be a number 0 or more"]
+    assert len(config.commands) == 1
+
+
+def test_duplicate_phrase_dropped(tmp_path):
+    """The later duplicate goes, and the error names the first index."""
+    config, errors = load_broken(tmp_path, [command_dict(),
+                                            command_dict(hotkey="ctrl+j")])
+
+    assert errors == ["commands[1]: duplicate phrase 'discord clip that' (first at index 0)"]
+    assert [command.hotkey for command in config.commands] == ["alt+c"]
+
+
+def test_empty_command_list_falls_back_to_default(tmp_path):
+    """An empty list is never a valid result: defaults plus one error."""
+    config, errors = load_broken(tmp_path, [])
+
+    assert errors == ["commands: no usable command left, using the default"]
+    assert config.commands == settings.default_commands()
+
+
+def test_all_commands_dropped_falls_back_to_default(tmp_path):
+    """Two broken entries: one line each, then the fallback line."""
+    config, errors = load_broken(tmp_path, [command_dict(phrase="one"),
+                                            command_dict(min_confidence=9)])
+
+    assert errors == [
+        "commands[0]: phrase must be at least two words",
+        "commands[1]: min_confidence must be a number between 0 and 1",
+        "commands: no usable command left, using the default",
+    ]
+    assert config.commands == settings.default_commands()
+
+
+def test_broken_json_defaults_and_file_unchanged(tmp_path):
+    """A file that is not JSON: defaults, exactly one error naming the path."""
+    path = tmp_path / "settings.json"
+    path.write_text("{not json", encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert config == settings.Settings()
+    assert len(errors) == 1
+    assert str(path) in errors[0]
+    assert path.read_text(encoding="utf-8") == "{not json"
+
+
+@pytest.mark.parametrize("body, message", [
+    ("[1, 2, 3]", "the file must contain a JSON object"),
+    ('{"version": 1, "commands": "discord clip that"}', "'commands' must be a JSON list"),
+    ('{"version": 1}', "'commands' must be a JSON list"),
+])
+def test_broken_shape_is_one_error(tmp_path, body, message):
+    """A wrong top-level shape is a broken file: defaults, one error, file intact."""
+    path = tmp_path / "settings.json"
+    path.write_text(body, encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert config == settings.Settings()
+    assert len(errors) == 1
+    assert message in errors[0]
+    assert path.read_text(encoding="utf-8") == body
+
+
+def test_non_object_entry_is_dropped(tmp_path):
+    """A command that is not a JSON object is dropped like any invalid entry."""
+    config, errors = load_broken(tmp_path, [7])
+
+    assert errors == ["commands[0]: must be a JSON object",
+                      "commands: no usable command left, using the default"]
+    assert config.commands == settings.default_commands()
+
+
+def test_wrong_type_mic_device_and_model_path_use_defaults(tmp_path):
+    """A bad device/path falls back field by field, adds one error, rewrites nothing."""
+    config, errors = load_broken(tmp_path, None,
+                                 mic_device="0", model_path=42)
+
+    assert errors == ["mic_device must be an integer device index or null, "
+                      "using the default",
+                      "model_path must be a non-empty string, using the default"]
+    assert config.mic_device is listener.MIC_DEVICE
+    assert config.model_path == listener.MODEL_PATH
+    assert config.commands == settings.default_commands()
+
+
+def test_atomic_save_failure_keeps_old_file(tmp_path, monkeypatch):
+    """A failure while writing the temp file leaves the old bytes and no *.tmp."""
+    path = tmp_path / "settings.json"
+    settings.save(settings.Settings(), path)
+    before = path.read_bytes()
+
+    def boom(*args, **kwargs):
+        raise RuntimeError("disk full")
+
+    monkeypatch.setattr(settings.json, "dump", boom)
+    with pytest.raises(RuntimeError, match="disk full"):
+        settings.save(settings.Settings(version=9), path)
+
+    assert path.read_bytes() == before
+    assert list(tmp_path.glob("*.tmp")) == []
+
+
+def test_guard_real_appdata_path_is_forbidden():
+    """The guard itself: a path-less load must fail, never reach the real file."""
+    with pytest.raises(AssertionError, match="real APPDATA"):
+        settings.load()
+
+
+def test_wrapper_main_without_a_path_is_guarded():
+    """main() with no path still goes through default_path, so the guard covers it."""
+    with pytest.raises(AssertionError, match="real APPDATA"):
+        discord_clip_voice.main()
+
+
+def test_build_listener_maps_commands_first_entry(tmp_path):
+    """The wrapper builds the real Listener from commands[0]; no model, no mic."""
+    config = settings.Settings(
+        commands=[settings.Command(phrase="clip that now", hotkey="ctrl+shift+k",
+                                   min_confidence=0.8, cooldown_sec=1.5)],
+        mic_device=2, model_path="another-model")
+
+    built = discord_clip_voice.build_listener(config)
+
+    assert isinstance(built, listener.Listener)
+    assert built.phrase == "clip that now"
+    assert built.hotkey == "ctrl+shift+k"
+    assert built.min_confidence == 0.8
+    assert built.cooldown_sec == 1.5
+    assert built.mic_device == 2
+    assert built.model_path == "another-model"
+
+
+def test_run_uses_instance_model_path_not_the_global(monkeypatch):
+    """run() hands the instance's model path to Model(); the module global is unused."""
+    seen = {}
+
+    class Stop(Exception):
+        pass
+
+    def fake_model(path):
+        seen["path"] = path
+        raise Stop("stopped before recognition")
+
+    monkeypatch.setattr(listener, "Model", fake_model)
+    events = queue.Queue()
+    listen = listener.Listener(events=events, send_key=lambda hotkey: None,
+                               audio_source=iter([]), model_path="elsewhere")
+
+    listen.run()
+
+    assert seen["path"] == "elsewhere"
+    assert [event["type"] for event in drain_events(events)] == ["error", "stopped"]
+
+
+def test_mic_stream_uses_instance_mic_device(monkeypatch):
+    """_open_source passes the instance's device index, never the module global."""
+    seen = {}
+
+    class Recorder:
+        def __init__(self, **kwargs):
+            seen.update(kwargs)
+
+    monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)
+    listen = listener.Listener(mic_device=4)
+
+    listen._open_source(queue.Queue(), threading.Event())
+
+    assert seen["device"] == 4
+
+
+def drain_events(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
```

## Gate 1 decision (Architect)

APPROVE — signature deviation accepted: `commands: list[Command] = field(default_factory=default_commands)` after `version`, or `@dataclass(kw_only=True)`. Either form is fine. This is not a re-scope.

Notes for the builder:
- **APPDATA guard.** The autouse `no_appdata` fixture must make `settings.default_path` raise, so the test fails. It must not redirect silently. That turns it into the guard test the item asks for. Also pin that `main(settings_path=None)` stays covered by the guard.
- **Phrase rule.** After the strip check, reject runs of more than one space. Vosk returns single-spaced text, so a phrase like `"a  b"` can never match.
- **Number rules.** Reject `bool` for `min_confidence` and `cooldown_sec`, because `True` is an `int` in Python. NaN fails the range check already; keep it that way.
- **Top-level shape.** A JSON top level that is not an object, or a `commands` value that is not a list, counts as a broken file. The result is defaults plus one error, and the file stays unchanged.
- **Wrong-type `mic_device` or `model_path`.** Use the default for that field and add one error line. Do not raise, and do not rewrite the file.
- **Atomic-save test.** Make the real temp write fail, for example by patching `json.dump` in `settings` to raise. Then assert the old bytes are on disk and no `*.tmp` file is left.
- **`build_listener` test.** Build a real `Listener` and assert its attributes. Construction must not load the model or open the mic (`Model` is loaded in `run()`).
- **Lessons.** The 4 proposed lessons are fine for the Architect to file. The builder must not edit `.forge/**` or `CLAUDE.md`; put docs under "DOCS FOR ARCHITECT".

Recommendation: let the builder start now and follow the notes above.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L2 The listener's audio read must use a timeout (`queue.get(timeout=…)`): a blocking `get()` never sees the stop
  Event. The 2 s stop test with a silent source pins this. (v0-01)
- L3 `pytest -k` matches the test NAME, not its docstring: put the `…_REG` token in the function name, or `-k` selects
  nothing (exit 5). (v0-01)
- L4 TTS fixtures: `SetOutputToWaveFile` writes a 46-byte header with an extra chunk before `data`. Put silence in the
  SSML (`<break time='1500ms'/>`) and read WAVs with the `wave` module, never by byte offset.
  `tests/fixtures/make_fixtures.ps1` re-creates the committed WAVs byte-for-byte. (v0-01)
- L5 Re-running an escalated item: `git diff dev escalated/<id>` lists newer `.forge/` files as deleted. Re-apply only the
  product paths, path by path; never merge or check out the escalated branch. (v0-01-r)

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