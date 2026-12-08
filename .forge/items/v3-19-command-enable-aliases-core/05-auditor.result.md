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
