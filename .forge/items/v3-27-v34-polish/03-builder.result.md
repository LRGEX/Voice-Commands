Implemented all four v3.4.CP polish items and committed.

**What changed**
- `controller.py`: added `UPDATE_CHECK_INTERVAL` (6 h), injectable `update_check_interval`, `start_update_polling()` (ONE `vcv-update-poll` daemon thread waiting on a cancel `Event`, skipping while closed/busy/already available), and an `exit()` cancel + bounded join for that thread.
- `app.py`: calls `controller.start_update_polling()` after the startup check; `--self-test` and `--quit` still return before it.
- `window.py`: `PAUSE_SUBTITLE` shortened to “Toggle listening globally”; “Type it instead” moved to `column=1`, `sticky="w"` under the recorder; `COMMANDS_FOOTER` removed; `enabled` projected out of `_editor_key`; new `_sync_command_card_enabled` repaints phrase color, “Off” label and switch in place; only a switch-only apply (`enabled_only=True`) keeps the editor key.
- `tests/test_v34_polish.py` (new): `V327_REG` polling/cancel test, pause-row + footer test, and command-card identity test.
- `tests/test_settings_tab.py`: subtitle expectation updated.

**Tests**
- `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG` → 3 passed.
- Full suite `py -3 -m pytest -q` → 588 passed, 2 skipped (834 s). No new failures; no typecheck configured in the project.

**Hygiene**
- No `.forge/**`, `CLAUDE.md`, updater/listener/settings/actions/tray/installer changes.
- No real network, mic, dialog or hotkey registration; polling uses an injected checker and event barriers.

## LESSONS PROPOSED
- A Command field painted in place must be projected out of window.py’s structural `_editor_key`, and its apply must skip `_editor_key = None`; otherwise one switch toggle destroys and rebuilds every card (measured identities differ pre-fix, stable after).

REGRESSION: V327_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG
DONE c38eb64
