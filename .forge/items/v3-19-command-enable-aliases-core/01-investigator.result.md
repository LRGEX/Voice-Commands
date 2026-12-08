**ITEM / TIER**
`v3-19-command-enable-aliases-core` · Tier 1 · KIND code.

**SYMPTOM**
MEASURED (read-only, scratch settings JSON in OS temp, real model, injected sender/audio):
```
errors: []            # settings.load accepts "enabled": false and "aliases": [...] silently
{'phrase': 'discord clip that', ..., 'apps': (), 'action_type': 'hotkey', 'action_value': '', 'action_args': ''}
{'phrase': 'play some music', ..., 'aliases' gone}
has enabled attr: False   has aliases attr: False   has command_phrases: False
phrase.wav      -> [listening, triggered 'discord clip that']  calls: ['alt+c']   <- disabled command FIRED
phrase_b.wav    -> [listening]                                 calls: []          <- spoken alias fired nothing
```

**ROOT CAUSE**
1. `Command` (listener.py:158-176) has no `enabled`/`aliases`; `_parse_command` (settings.py:283-303) reads a fixed key set and builds `Command(...)` from it, so `entry.get("enabled")`/`("aliases")` are never consulted and no error is raised. MEASURED above.
2. The grammar and the match map are phrase-only: `run()` builds `json.dumps([*(c.phrase for c in active), "[unk]"])` (listener.py:305-307) and `by_phrase = {command.phrase: command ...}` (:309-310); `_known_commands` (listener.py:394-408) vocabulary-checks only `command.phrase` and drops the whole command. MEASURED: alias speech decodes to `[unk]`, no warning, no fire.
3. No `command_phrases()` helper; `controller._command_rows` (controller.py:72-80) carries no `enabled`/`aliases`; `AppController` has no `set_command_enabled`.

**INVESTIGATOR AGREEMENT**
single investigator

**PLAN + TEST RADIUS**
- listener.py: add `enabled: bool = True`, `aliases: tuple[str, ...] = ()` to the frozen `Command`; add `command_phrases(command)`; rework `_known_commands` to (a) drop `enabled is False` *before* the word check (no warnings for disabled), (b) check phrase + each alias, warning + dropping only the bad text, keeping the command if ≥1 text is known; in `run()` emit `no enabled command: enable at least one command to listen` when no command is enabled (else keep the existing "no command left" message, which tests/test_controller.py:77, test_activity.py:449, test_window.py:287 pin), build the grammar from every known phrase+alias, `by_phrase[spoken] = command`, `last_fire[command.phrase]` shared; events keep `"phrase": command.phrase`.
- settings.py: `_parse_command` reads `entry.get("enabled", True)` (must be a real `bool`, else `commands[i]: enabled must be true or false`) and `entry.get("aliases", [])`; new `validate_aliases(aliases, primary_phrase=None)` → problems list (list/tuple, each `_phrase_problem`, no duplicate of primary or of another alias); cross-command collisions (this phrase vs another's aliases AND this alias vs another's phrase/aliases) checked in `load()` (extend the `first_index` map to phrases+aliases) and in `validate_command(others=...)`; save unchanged (`asdict` now emits both keys).
- controller.py: `_command_rows` gains `"enabled": command.enabled`, `"aliases": tuple(command.aliases)`; add `set_command_enabled(index, enabled)` = build `dataclasses.replace(command, enabled=bool(enabled))` inside a copy of `Settings` and hand it to the existing atomic `apply_settings` (returns `(ok, message)`; refuses a bad index; restarts only because `_restart_fields` compares the command tuple).
- REGRESSION: `test_v3_19_aliases_REG_disabled_command_never_fires_and_alias_fires` in **tests/test_command_aliases.py**, run `py -3 -m pytest -q tests/test_command_aliases.py -rf` from repo root. Commands come from a scratch `settings.json` (never `Command(..., enabled=...)`, so the pre-fix failure is an assertion, not a TypeError): disabled `"discord clip that"` + enabled `"the weather is nice today"` with alias `"play some music"`, audio = phrase.wav + phrase_b.wav → assert `sender.calls == ["ctrl+f1"]` and no `triggered` for the disabled phrase (pre-fix: `["alt+c"]`). Second REG: primary `"play some music"`, `aliases: ["discord clip that"]`, audio = phrase_then_b.wav → 1 triggered + 1 `ignored`/`cooldown` (pre-fix: alias not in grammar → no `ignored` row).
- Also pin (same file): all-disabled config → `["error","stopped"]` with the new message; unknown-word alias warns and drops while the primary fires, and unknown primary + known alias keeps the command alive; settings validation (non-bool `enabled`, 1-word/uppercase/double-space alias, alias = own phrase, duplicate alias, alias colliding with another command); legacy JSON loads as `enabled=True, aliases=()`; `_command_rows`/`snapshot()` + `set_command_enabled(0, False)` persists and restarts.
- Must stay green: `tests/test_settings.py`, `tests/test_listener.py`, `tests/test_multi_command.py`, `tests/test_controller.py`, `tests/test_activity.py`, `tests/test_window.py`, `tests/test_actions_core.py`, `tests/test_app_filter*.py`, and the three exact-JSON pin modules that MUST be updated (L63): `tests/test_commands_cards.py:21+150`, `tests/test_commands_editor.py:28+320+462`, `tests/test_mic_picker.py:44+755` (`settings._as_dict` at settings.py:445 emits every `Command` field — MEASURED: `asdict` prints all 8 fields today, so both new keys land in every saved entry). Builder runs the full `py -3 -m pytest -q -rf` once.

**ALTERNATIVES CONSIDERED**
- Keep `last_fire` per spoken phrase (alias = own cooldown): rejected — the user spec requires one shared cooldown; a per-phrase map lets an alias re-fire 0.1 s after the primary.
- Expand aliases into extra `Command` rows at `load()` time: rejected — duplicates rows in the UI/Activity history, breaks "one command" identity and the "last command cannot be deleted" invariant, and re-saves the duplicated entries into the file.

**RISK / BLAST RADIUS**
`window.py:2113 _form_command` builds a `Command` without the new fields, so saving any command through the current editor resets `enabled=True, aliases=()` (v3-21 owns the wiring — DOCS FOR ARCHITECT). `self_test._check_grammar` (self_test.py:87) still counts primary phrases only (no crash, but it no longer equals the listener grammar). The listener's `listening` event lists only enabled+known commands, so `controller.command_count` can differ from `len(settings.commands)`; `status_text` therefore reports active commands. Must NOT change: `"phrase": command.phrase` in `triggered`/`ignored`, the `listening` event shape, the existing "no command left" message, and any file written by an old build (legacy keys load as defaults).

**QUESTION FOR ARCHITECT**
May `set_command_enabled` disable the LAST enabled command (the run then restarts into the new `error: no enabled command…` state, cleared only by re-enabling or a pause), or must it refuse with a message and leave the file untouched?

## LESSONS PROPOSED
- A new `Command` field breaks the exact-JSON pins in THREE modules, not one: tests/test_commands_cards.py:21+150, tests/test_commands_editor.py:28+320+462, tests/test_mic_picker.py:44+755 (module-local `ONE_COMMAND` copies; `tests/app_helpers.py:62` is an input fixture, leave it bare as the legacy-JSON case).
- Fixtures for alias/cooldown proof already exist: primary `"play some music"` + alias `"discord clip that"` over `phrase_then_b.wav` gives fire-then-cooldown in one file, so no new TTS WAV is needed.
