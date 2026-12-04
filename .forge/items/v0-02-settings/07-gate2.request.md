# Gate 2 request — item v0-02-settings (2026-12-04T21:08:26.259Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v0-02 settings

### Q1 — Does it fix the item completely? **PASS**

Symptom verified at file:line on the committed tree: the five run values were module constants (`listener.py:35-40`); they now come from a settings model. Every path that used the globals is covered:

- Model/load/save: `settings.py:39-67` (data model + `default_path` = `%APPDATA%\VoiceCommands\settings.json`), `:128-186` `load`, `:188-208` `save` (temp beside target → `os.replace`, temp removed in `finally`).
- Defaults read from `listener.py`'s constants, not copied: `settings.py:30-31,48-52`.
- Validation, one rule each: phrase `:75-88`, hotkey via real `keyboard.parse_hotkey` `:90-97`, confidence `:100-104`, cooldown `:106-110`, duplicate phrase `:157-162`, empty→defaults `:163-165`, broken JSON/shape → defaults + one error and no rewrite `:140-154`, unknown keys ignored / `version` kept `:167-174`.
- Wrapper maps `commands[0]` + mic/model and prints errors once: `discord_clip_voice.py:25-38`; `main(settings_path=None)` still goes through `default_path`, so the guard covers it.
- `Listener` gained only `mic_device`/`model_path` constructor params with today's defaults (`listener.py:72,82-83`), used at the two former global reads (`:90,137`). No recognition change.

I verified the cited external APIs, not just the comment: `keyboard.parse_hotkey` is at `%APPDATA%\Python\Python312\site-packages\keyboard\__init__.py:328`, which calls `key_to_scan_codes` at `:298`; live probe shows it raises `ValueError` for `alt+nope`, `""`, `alt+`, `alt+f25` and accepts `alt+c`, so the hotkey rule truly delegates to the real parser. `os.replace` docs citation is the right API.

**Tests I ran:**
- `py -3 -m pytest -q` → **44 passed**, 1 warning, 1.99 s, exit 0.
- `py -3 -m pytest -q tests/test_settings.py` → 38 passed.
- `py -3 -m pytest -q tests/test_listener.py` → 6 passed.
- `py -3 -m pytest -q tests/test_settings.py -k ITEM02_REG` → 1 passed, 37 deselected (L3 token is in the name).
- Side checks in an OS-temp scratch copy: UTF-8 bytes present (`C3 A8`), 2-space indent, save→load equality, wrong-type `mic_device`/`model_path` fall back field-by-field, directory-as-target → one error. `%APPDATA%\VoiceCommands` is absent before and after the suite; no test resolved it.

**Test-quality:** real `keyboard`, real files under `tmp_path`, no mic/keys (conftest); the `json.dump` patch only simulates a disk failure (not an accept-anything fake), and it pins old bytes + no `*.tmp`. Fail-before (`04-failbefore.result.md`) is a collection `ModuleNotFoundError` because the module is new — inherent to NEW-CODE, so no pre-fix assertion ran. The REG test still pins the item's core (defaults equal `listener.py`'s constants, file created), and each rule has its own dropped-entry assertion with the exact message and the file-unchanged check, so a re-introduction would fail.

### Q2 — Findings

**Blockers/majors:** none.

**Minors**
1. The APPDATA guard lives in `tests/test_settings.py:22-29`, not `conftest.py`: a future test in another module that calls `settings.load()` without a path would not fail. Suite-wide guards belong in conftest.
2. Save format is not pinned by any test (UTF-8 + `indent=2` held only by the ASCII round trip); I verified it by hand. A non-ASCII round trip would pin it.
3. The Gate-1 property "construction loads no model" is unpinned: `test_build_listener_maps_commands_first_entry` would still pass if `Listener.__init__` loaded the model (the mic is guarded by conftest, `Model` is not).
4. `default_path` uses `os.environ["APPDATA"]` (`settings.py:67`) → `KeyError` if unset; acceptable for this Windows-only app.
5. Fixed temp name `target + ".tmp"` (`settings.py:193`) would collide under concurrent saves to one path; single-process app, so cosmetic.
6. The phrase regex accepts apostrophe-only "words" (`"'' ''"`); matches the literal letter-set spec, cosmetic.
7. Item lists `Settings(version, commands, …)` first; the builder put `commands` first — Gate 1 approved this expressly, so reported, not rejected.
8. Out-of-repo housekeeping: the builder disclosed moving a stray prototype `%APPDATA%\VoiceCommands\settings.json`; I confirmed the backup exists (`%TEMP%\vc_settings_backup_149113`) and the real directory is gone. Nothing lost, disclosed.

No scope creep: diff touches only `settings.py`, `tests/test_settings.py`, `listener.py`, `discord_clip_voice.py`; no new deps; `CLAUDE.md`/`.forge/**` untouched.

## LESSONS PROPOSED
- Project: put suite-wide guards (APPDATA, real keyboard/mic) in `tests/conftest.py`; the guard at `test_settings.py:22` cannot protect another test module. 
- [runner] A NEW-CODE fail-before is always a collection error, so require at least one assertion that a wrong default would break (here `test_settings.py:71-81` against `listener.py`'s constants).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE fc21aa4

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 3592 ms)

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
The runner writes .forge/items/v0-02-settings/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
