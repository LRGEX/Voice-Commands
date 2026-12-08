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
