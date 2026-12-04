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

