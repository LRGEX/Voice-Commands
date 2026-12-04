# Gate 1 request — item v0-02-settings (2026-12-04T21:02:29.647Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Everything measured; repo untouched (HEAD `4aa24cb`, `git status` identical to baseline).

```
ITEM / TIER
v0-02 settings (NEW-CODE, no defect) · TIER 1 · KIND code

SYMPTOM
Not a defect — the config surface does not exist. MEASURED on HEAD 4aa24cb:
  py -3 -c "importlib.util.find_spec('settings')"            -> None
  py -3 -m pytest -q                                          -> "6 passed, 1 warning in 1.46s" EXIT=0 (baseline green)
  Listener(mic_device=0) / Listener(model_path="x")           -> TypeError: unexpected keyword argument (both)
  listener.Model patched to record its argument, listener.MODEL_PATH="C:\no-such-model-dir",
    Listener(audio_source=iter([b""])).run()                  -> Model() called with: C:\no-such-model-dir
  sd.RawInputStream patched to record kwargs, listener.MIC_DEVICE=123, _open_source(...)
                                                              -> device=123, samplerate=16000
  discord_clip_voice.PHRASE is listener.PHRASE                -> True
  %APPDATA%\VoiceCommands                                     -> does not exist (ls fails)

ROOT CAUSE
The whole configuration is compile-time module state, read through module globals, so neither the console
wrapper nor a future window can vary it per run. MEASURED (grep + the probes above):
  listener.py:35-40  PHRASE/HOTKEY/MIN_CONFIDENCE/COOLDOWN_SEC/MODEL_PATH/MIC_DEVICE module constants
  listener.py:68-69  constructor takes phrase/hotkey/confidence/cooldown as defaults, but not model_path/mic_device
  listener.py:85     `model = ... else Model(MODEL_PATH)`          <- global, proven by the recorded call above
  listener.py:132    `dtype="int16", channels=1, device=MIC_DEVICE` <- global, proven (device=123)
  discord_clip_voice.py:21 `from listener import PHRASE`, :25 `Listener()` (no arguments), :36 prints that global
Only tests pass per-run values (tests/test_listener.py:58, :129). No settings.json anywhere; APPDATA dir absent.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- New `settings.py`: dataclass `Command` (frozen) + `Settings`; defaults built FROM listener's constants
  (`from listener import PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC, MODEL_PATH, MIC_DEVICE`) so the numbers
  exist once. `default_path()` = `os.path.join(os.environ["APPDATA"], "VoiceCommands", "settings.json")` and is the
  ONLY place that touches APPDATA; `load(path=None)`/`save(settings, path=None)` call it only when path is None.
- Field order must deviate from the item's literal signature: `version: int = 1` before a required `commands` is a
  dataclass error — MEASURED `TypeError: non-default argument 'commands' follows default argument` (and a plain
  `= []` gives `ValueError: mutable default ... use default_factory`). Use `commands: list[Command] =
  field(default_factory=default_commands)` after `version`, or `@dataclass(kw_only=True)`.
- Two measured traps to build in: (a) `path` arrives as `pathlib.Path` from tmp_path, `path + ".tmp"` raises
  `TypeError: unsupported operand type(s) for +: 'WindowsPath' and 'str'` (4 of my probe tests died on it) — use
  `os.fspath(path)`; (b) `keyboard.parse_hotkey` accepts non-strings, so validate `isinstance(str)` FIRST —
  MEASURED `parse_hotkey(5) -> (((5,),),)`, `True -> (((True,),),)`, `["alt","c"] -> ok`; `""`, `"alt+"`,
  `"alt+nope"` -> ValueError. Cite `C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\keyboard\__init__.py:328`
  (`def parse_hotkey`) and `:298 key_to_scan_codes` (raises the ValueError), package 0.13.5.
- `save`: temp file in the same folder (`os.fspath(path) + ".tmp"`), `json.dump(..., indent=2)` UTF-8, flush+fsync,
  `os.replace(temp, path)`, `finally` removes a leftover temp. `os.replace` semantics:
  https://docs.python.org/3/library/os.html#os.replace — MEASURED: failed `os.replace("missing.tmp","target.json")`
  -> FileNotFoundError and target still `{"old":1}`; successful replace -> new content, temp gone.
- Error text format to pin: `"commands[{i}]: <reason>"` (phrase / hotkey / min_confidence / cooldown / duplicate,
  duplicate names the first index). When EVERY entry is dropped, the per-entry line is followed by the empty-fallback
  line (MEASURED on a prototype: 2 lines, commands fall back to the default command, user file byte-identical).
  Broken JSON -> exactly 1 line naming the path; the file is never rewritten (only the missing-file branch writes).
- `listener.py`: add ONLY `mic_device=MIC_DEVICE, model_path=MODEL_PATH` to `__init__`, then `Model(self.model_path)`
  at :85 and `device=self.mic_device` at :132. Recognition code untouched; conftest's `MODEL_PATH` import still works.
- `discord_clip_voice.py`: `main()` calls `load()`, prints each error once, builds the Listener from `commands[0]` +
  `mic_device`/`model_path`. Add a pure `build_listener(settings)` mapper (assertable with a real Settings, no mock)
  and `main(settings_path=None)` so a test can point at tmp_path.
- REGRESSION: `test_settings_REG_defaults_written_when_missing` in `tests/test_settings.py` — missing file -> defaults
  equal listener.py's constants + file created; run `py -3 -m pytest -q` from repo root. PRE-FIX MODE (MEASURED on a
  `git archive HEAD` copy in %TEMP% with a probe test): collection `ImportError ... ModuleNotFoundError: No module
  named 'settings'`, EXIT=2 — the same "NEW-CODE: before did not build" verdict v0-01 got
  (v0-01…-r/04-failbefore.result.md). Other pins: round trip, each rule, atomic-failure leaves the old bytes and no
  `*.tmp` in tmp_path, unknown keys ignored + version kept, autouse `no_appdata` fixture monkeypatching
  `settings.default_path` (prototype run left `%APPDATA%\VoiceCommands` absent after 11 tests).
- Must stay green: the 6 existing tests in `tests/test_listener.py` (conftest autouse guard included). This is the
  only suite. Working prototype for reference: `%TEMP%\preV02\settings.py` (11 probe tests, 10 green; the 1 red was a
  wrong probe expectation, the design emits 2 error lines as above).

ALTERNATIVES CONSIDERED
1. Move the constants into `settings.py` and have `listener.py` import them (one home for defaults). Rejected: the
   item fixes the direction ("read FROM listener.py's constants") and it would make the frozen recognition module
   depend on the settings layer; also measured: `import listener` costs 0.59 s (vosk+sounddevice), which `settings`
   now pays once at startup either way.
2. Keep `Listener()` globals and write the file without new constructor args (assign attributes after construction).
   Rejected: instance attributes are the public seam the tray/window will use; assigning globals after construction
   is untestable without monkeypatching module state.
3. Flat single `Command` now, list in v0-03. Rejected: roadmap v0.2/I4 fix the list format; a later migration would
   rewrite the file format and these tests.

RISK / BLAST RADIUS
- Only `Listener.__init__` + the two global reads change; the grammar string, confidence/cooldown comparisons, the
  8000-frame 16 kHz int16 mono stream and the model directory are untouched. `Start.bat`/startup files untouched.
- First real run creates `%APPDATA%\VoiceCommands\settings.json` (outside the repo) — intended by the item; a write
  failure on that branch should return defaults + one error, never raise, so the app still starts.
- `settings.py` importing `listener` means importing the settings layer loads vosk+sounddevice (0.59 s measured, no
  threads, no model). If a later UI must be light, that import is the cost to revisit.
- MUST NOT change: recognition decisions, `vosk-model-small-en-us-0.15/`, the `.bat` files, `.forge/**`, `CLAUDE.md`.

QUESTION FOR ARCHITECT
Approve the dataclass signature deviation `Settings(commands: list[Command] = <defaults>, version: int = 1,
mic_device: int | None = None, model_path: str = MODEL_PATH)` (or `kw_only=True`) — the item's literal order
(`version: int = 1` before a required `commands`) cannot compile, measured `TypeError: non-default argument
'commands' follows default argument`?

## LESSONS PROPOSED
- `keyboard.parse_hotkey` accepts non-strings: `5`/`True` become raw scan codes and a list is accepted (measured), so a
  hotkey validator must reject non-`str` BEFORE calling it; `""`,`"alt+"`,`"alt+nope"` do raise ValueError. (v0-02)
- pytest `tmp_path` is a `pathlib.Path`: `path + ".tmp"` raises TypeError (measured, 4 probe tests); `os.fspath()` first. (v0-02)
- A dataclass field with a default may not precede a required one (`TypeError: non-default argument ... follows default
  argument`), and `= []` gives `ValueError: mutable default ... use default_factory` (measured). (v0-02)
- NEW-CODE items: pre-fix is a collection `ModuleNotFoundError` for the new module (measured EXIT=2 on a `git archive`
  copy) and the runner already grades that "fail-before ok (NEW-CODE: before did not build)" — v0-01 precedent.
```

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-02-settings/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
