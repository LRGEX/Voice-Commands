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
