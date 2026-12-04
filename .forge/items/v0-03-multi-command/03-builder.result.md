## Result

**Changed**
- `listener.py` — `Command` + `default_commands()` moved here; `Listener(commands=…)`; `_known_commands()` vocabulary check via `Model.vosk_model_find_word` (vosk/__init__.py:62, -1 = unknown) emitting one `warning` per bad phrase, `error`+`stopped` when none is left; grammar = active phrases + `[unk]` in settings order; strict text equality kept; confidence + `last_fire` now per command; events gained `hotkey`, `listening` gained `commands`.
- `settings.py` — imports/re-exports `Command` and `default_commands` from listener; validation rules and file format untouched (1.01 in JSON still rejected).
- `discord_clip_voice.py` — passes all commands; prints the post-check list `"a" -> alt+c; "b" -> ctrl+f1`, each warning, phrase+hotkey on trigger/ignore.
- `tests/conftest.py` — suite-wide real-APPDATA guard (L8); `tests/test_settings.py` drops its local copy.
- `tests/test_multi_command.py` (new, 9 tests) + `tests/fixtures/{phrase_b,phrase_then_b}.wav` + `make_fixtures.ps1` (old three WAVs regenerate byte-for-byte).

**Changed test lines (old → new, no assertion weakened)**
- `test_listener.py:19` `from listener import Listener` → `from listener import COOLDOWN_SEC, HOTKEY, PHRASE, Command, Listener`
- `test_listener.py:108` `run_listener(…, min_confidence=1.01)` → `run_listener(…, commands=[Command(PHRASE, HOTKEY, 1.01, COOLDOWN_SEC)])`
- `test_settings.py:22-31` local `no_real_appdata` fixture removed (now autouse in conftest) + docstring sentence
- `test_settings.py:282` `test_build_listener_maps_commands_first_entry` → `test_build_listener_passes_every_command`; `built.phrase/hotkey/min_confidence/cooldown_sec` → `built.commands == config.commands` (+ hotkey list), config now holds two commands (stronger)

**Measured (real model, grammar `[A, B, "[unk]"]`)** — `phrase.wav` `"discord clip that"` 1.0 · `other.wav` `"the weather is nice today"` 1.0 (single-phrase grammar: `that [unk]`) · `phrase_b.wav` `"play some music"` 1.0 · `phrase_then_b.wav` A 1.0 then B 1.0 at 2.67 s (inside A's 3 s). `vosk_model_find_word`: discord/clip/that/play/some/music/weather/nice/today ≥ 0, zzzzq/lorem/zorbnic −1 (`qwerty` = 29585, known).

**Test radius** — `py -3 -m pytest -q` → **53 passed** (44 + 9 new); `py -3 -m pytest -q tests/test_multi_command.py -k ITEM03_REG` → 1 passed, exit 0. Pre-fix run of that test: `AssertionError: assert [('discord clip that', None)] == [...]` (not a load error).

**DOCS FOR ARCHITECT (proposed CLAUDE.md wording — not applied)**
- `listener.py`: grammar = every active phrase + `[unk]` (settings order); a result fires only when its text EQUALS a phrase exactly, confidence = min per-word vs that command's threshold, cooldown is per command; events carry the hotkey; `Command` and `default_commands()` live there (settings.py re-exports them).
- Vocab check at start (`Model.vosk_model_find_word`, -1 = unknown): a phrase with an unknown word is left out + `warning` event, no command left → `error` then `stopped`.
- `tests/conftest.py` holds the suite-wide guards (no real APPDATA/keys/mic); fixtures now include `phrase_b.wav` and `phrase_then_b.wav`.

## LESSONS PROPOSED
- Vosk silently drops grammar words the model lacks (measured `Ignoring word missing in vocabulary: 'zorbnic'`; the phrase then decodes `[unk] clip that`), so the app must check the vocabulary itself — `vosk_model_find_word` is -1 for unknown, but 'qwerty' is KNOWN (29585): measure any made-up test word. A second phrase also re-shapes the decoding of the existing WAVs (other.wav becomes a full phrase when it is in the grammar), so multi-phrase tests can be driven by pre-existing fixtures.
- [runner] A fail-before test that imports a symbol MOVED by the fix (`from listener import Command`) loads-error on the pre-fix tree and escalates; importing the pre-existing re-export (`settings.Command`) keeps the module importable and the failure an assertion.

REGRESSION: test_two_commands_ITEM03_REG_each_phrase_fires_own_hotkey
REGRESSION-CMD: py -3 -m pytest -q tests/test_multi_command.py -k ITEM03_REG
DONE 8cd5190
