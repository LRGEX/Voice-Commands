# Gate 1 request — item v3-19-command-enable-aliases-core (2026-12-08T00:38:01.209Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-19-command-enable-aliases-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
