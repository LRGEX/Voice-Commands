## Report

**What changed**
- `listener.py` — new constants `DEFAULT_SILENCE_DELAY_SEC=2.0`, `MIN/MAX_SILENCE_DELAY_SEC=0.5/10.0`, `SILENCE_RMS_THRESHOLD=0.02`, `LEVEL_SEC=0.1`; `Command` gains `refire_on_silence: bool = False` + `silence_delay_sec: float = 2.0`; `Listener(silence_threshold=...)`; a **frame-counted, single-shot** silence state machine in `run()` that consumes the existing 0.1 s `LEVEL_BYTES` RMS blocks (no wall clock — L49), disarms *before* firing, checks `stop_event` before firing, and discards the arm on stop/`END_OF_AUDIO`; `_accept` arms only for `refire_on_silence` commands and **cancels instead of re-arming** on a second manual fire of the same command; `_refire()` mirrors the normal fire path's warning handling, ignores `apps`/cooldown by design (documented), and emits `auto_refire: True`. The `triggered` event docstring now names the optional key.
- `settings.py` — `math` import + `validate_silence_refire()` (bool-only flag; finite non-bool delay in [0.5, 10.0], validated even when off), used by `_parse_command` (`commands[i]: <field> …`) and `validate_command`; absent keys load as `False`/`2.0`.
- `controller.py` — `_command_rows` carries both fields; `_remember` carries `auto_refire` (default `False`) from the `triggered` event.
- `tests/test_silence_refire.py` — 12 tests (real Vosk model, injected bytes/sender/action, `close_controller`), one labelled `SILENCE_REFIRE_REG`.
- `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_mic_picker.py` — the three `ONE_COMMAND` exact-JSON pins gain `"refire_on_silence": false, "silence_delay_sec": 2.0` (L63).

**Test radius**
- `py -3 -m pytest -q tests/test_silence_refire.py -rf` → 12 passed (pre-fix: REG fails `assert 1 == 2`).
- `py -3 -m pytest -q tests/test_listener.py tests/test_settings.py tests/test_controller.py tests/test_multi_command.py tests/test_command_aliases.py tests/test_smooth_meter.py tests/test_activity.py` → 145 passed.
- Full suite once after the fix: `py -3 -m pytest -q -rf` → **510 passed, 2 skipped**, exit 0. No typecheck configured.

**DOCS FOR ARCHITECT**
- `window.py:2113 _form_command()` + `_update_form` `by_field` must wire `refire_on_silence`/`silence_delay_sec` (also the already-lost `enabled`/`aliases`) in **v3-21** (L67). Neither file was touched here.

## LESSONS PROPOSED
- MEASURED: with the fix, a real-Vosk manual repeat can only cancel a pending re-fire when `silence_delay_sec` exceeds the recogniser's ~1.3–1.5 s endpointing lag; at 1.0 s the re-fire fires before the repeat's result exists (investigator saw 4 fires), so 2.0 s + ≥3 s trailing silence is the feasible pin.

REGRESSION: SILENCE_REFIRE_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_silence_refire.py -k SILENCE_REFIRE_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_silence_refire.py
DONE 9cb0498
