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
