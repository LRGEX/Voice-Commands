# Gate 2 request — item v3-19-command-enable-aliases-core (2026-12-08T01:04:55.744Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

# AUDIT — v3-19 per-command enabled flag and phrase aliases

## Q1 — Does it fix the item completely?

**PASS.**

Root cause verified independently:
- `settings._parse_command` (settings.py:305-346) previously built `Command` from only the legacy keys, so a JSON `"enabled"`/`"aliases"` was silently dropped — confirmed by the fail-before run firing the disabled command (`sender.calls == ['alt+c']`).
- `Listener._known_commands` (listener.py:419-443) previously checked only `command.phrase`, and `run()` (listener.py:304-334) built the grammar/`by_phrase`/`last_fire` from primary phrases only.

Every path that shared the faulty logic is covered:
- Listener: disabled commands are dropped before the word check, so no vocabulary warning (listener.py:426-433); a command survives through a known alias (listener.py:432-441); grammar/by_phrase include all known texts (listener.py:318-327); cooldown is keyed by `command.phrase` for every active command, so alias and primary share it (listener.py:329, listener.py:394); events report `command.phrase` (listener.py:412-416, listener.py:445).
- Settings: `_parse_command` (settings.py:329-337), `validate_aliases` (settings.py:165-194), `validate_command` (settings.py:362-390), atomic per-command collision check in `load()` (settings.py:424-434), and `save` via `dataclasses.asdict` (settings.py:506).
- Controller: `_command_rows` exposes both fields (controller.py:77-78); `set_command_enabled` replaces only `commands[index]` and delegates the save/restart to `apply_settings` (controller.py:778-800), whose `_restart_fields` includes the full `Command` tuple (controller.py:706-715), so a toggle restarts a listening run.

The regression is for the real defect, not a tautology: pre-fix it fails on `assert sender.calls == []` because the disabled command fires; post-fix it fails if `enabled` is re-ignored.

Commands run (read-only, real Vosk model, no mic/window):
- `py -3 -m pytest -q -rf tests/test_command_aliases.py` → **14 passed**
- `py -3 -m pytest -q -rf tests/test_settings.py tests/test_listener.py` → **53 passed**
- `py -3 -m pytest -q -rf tests/test_commands_editor.py tests/test_commands_cards.py tests/test_mic_picker.py` → **58 passed**
- `py -3 -m pytest -q -rf tests/test_activity.py tests/test_actions_ui.py` → **34 passed**

No failures by name.

**Test-quality note:** The new tests use the real `settings.load`, real `controller`, real model and injected audio/key sender; no accept-anything fake. The `ONE_COMMAND` exact-JSON pins were correctly updated for the new `asdict` keys (L63). One weakness: `04-failbefore.result.md`'s NEW-TESTS-CMD ran only `tests/test_command_aliases.py` although three modified test files holding tests were copied (`test_commands_cards.py`, `test_commands_editor.py`, `test_mic_picker.py`); nothing new is missed (their changed pins would also fail pre-fix), so this is advisory, not a finding against the fix.

## Q2 — Does it introduce anything?

No scope creep, no new dependency, no protection violation; changes are confined to `listener.py`, `settings.py`, `controller.py` and tests.

**Minor**
- `self_test._check_grammar` (self_test.py:87) still builds the grammar from every primary phrase, ignoring `enabled` and aliases — now inconsistent with the listener. Matches the Gate note's deferral, but should be tracked.
- `window._form_command` (window.py:2113) constructs `Command` without `enabled`/`aliases`, so saving an edited command resets both. This is the explicitly deferred `v3-21` wiring (Gate note/L67) and no UI test exercises aliases; still, the DOCS note must reach the Architect.
- `run()` treats an empty `commands` list as "no enabled command" (listener.py:305) rather than the old "no command left" (listener.py:312). Unreachable via `settings.load` (empty list falls back to defaults); cosmetic text change only.
- `set_command_enabled` (controller.py:778-800) does not consult `settings_errors`; if ever called against a file that failed to load (defaults + errors), it would save defaults over the broken file. Not reachable from today's UI (the form closes on errors) and not required by the item; worth guarding before `v3-21` wires the toggle.

## LESSONS PROPOSED
- A new `Command` field reaches the editor and the settings file through three separate paths (`_form_command`, `_update_form` `by_field`, `asdict`); a core-only item must name the deferred UI path in `DOCS FOR ARCHITECT` so `v3-21` cannot silently drop it (evidence: window.py:2113).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE bacc84d

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 619711 ms)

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
The runner writes .forge/items/v3-19-command-enable-aliases-core/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
