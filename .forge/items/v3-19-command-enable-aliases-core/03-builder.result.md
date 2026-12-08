**What changed**
- `listener.py`: `Command` gains `enabled: bool = True` and `aliases: tuple[str, ...] = ()`; new `command_phrases()`. `run()` emits `no enabled command: enable at least one command to listen` when every command is disabled (old `no command left` message untouched for unknown vocabulary). `_known_commands()` skips disabled commands before the vocabulary check, warns/drops per phrase/alias, keeps a command alive while one text is known; grammar and `by_phrase` cover every known phrase+alias; `last_fire[command.phrase]` is shared, and events keep `"phrase": command.phrase`.
- `settings.py`: strict-bool `enabled`, `validate_aliases()` (same `_phrase_problem` rule, no duplicate of own phrase/alias), cross-command collisions over phrases *and* aliases checked atomically per command in `load()` and in `validate_command(others=...)`; legacy JSON loads as `enabled=True, aliases=()`, save round-trips via `asdict`.
- `controller.py`: `_command_rows` carries `enabled`/`aliases`; new `set_command_enabled(index, enabled)` (loads settings, validates index/bool, `dataclasses.replace` + atomic `apply_settings`); disabling the last command is allowed.
- Tests: `tests/test_command_aliases.py` (14 tests) plus the three `ONE_COMMAND` exact-JSON pins (L63). No UI/self_test changes (v3-21 scope).

**Test radius**
- `py -3 -m pytest -q -rf` → 498 passed, 2 skipped in 616.66 s (full suite, no failures).
- `py -3 -m pytest -q tests/test_command_aliases.py -rf` → 14 passed.

**DOCS FOR ARCHITECT**
- `window.py` `_form_command` / `_update_form` `by_field` still need to wire `enabled`/`aliases` in `v3-21`; saving through the current editor resets them to defaults.
- `self_test._check_grammar` still counts primary phrases only, so it no longer equals the listener's phrase+alias grammar.

## LESSONS PROPOSED
- A language-model grammar must be built from the same filtered per-text list used by the match map: an unknown primary phrase left in the grammar (`command.phrase`) while only its alias is known re-introduces the dead word (caught while building v3-19).
- `snapshot()["commands"]` is only populated by a start/apply, not by `ensure_editor_ready()`; pin controller command rows after `start_listener()`.

REGRESSION: test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires
REGRESSION-CMD: py -3 -m pytest -q tests/test_command_aliases.py -k ITEM19_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_command_aliases.py
DONE bacc84d
