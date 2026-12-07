## Output

**What changed** — cherry-picked the record commit `710bac70` as-is onto `dev` → **`eb83505`** (11 files, +1053/−27, no product changes, no conflict):
- `actions.py` (new): `ACTION_*`/`ACTION_TYPES`, `MEDIA_KEYS` (6 Win32 VKs), `execute(...)` with injectable `send_key/send_media/send_text/launch_proc/open_url` (defaults inside body), `action_summary()`; stdlib-only + `keyboard`; MSDN URLs cited.
- `listener.py`: `Command` gains `action_type/action_value/action_args` (defaults keep every old caller hotkey); `Listener.__init__` gains `run_action` (default `actions.execute(cmd, send_key=self._send_key)`); `_accept` dispatches through it, adds `action_type`/`action_label` to `triggered`, and turns a raised action into a `warning` + spent cooldown instead of killing the loop.
- `settings.py`: `_parse_command` defaults to `hotkey` and skips the hotkey rule for other types; new reusable `validate_action(..., check_exists=...)`; `validate_command` uses `check_exists=True` (load keeps a moved exe); legacy JSON without the keys loads as `hotkey`/`""`.
- `controller.py`: action fields in `_command_rows`, `last_trigger`, history; `AppController.test_command` on a `vcv-action-test` daemon thread with injectable `action_runner`.
- `self_test.py` + `tests/test_packaging.py`: `actions` joined in all three lists (L63); `ONE_COMMAND` exact-JSON pins updated for the 3 new `asdict` keys.
- `tests/conftest.py`: `no_real_action` autouse guard (patches `_win32_send_input`, `_start_process`, `_open_default_browser`); new `tests/test_actions_core.py` (32 tests, exactly one labelled `REGRESSION: V315_REG`, unique `-k` token — no `-t`).

**Test radius**
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → **1 passed, 31 deselected**, exit 0 (the selection count Gate 1 asked for).
- `py -3 -m pytest -rf -q tests/test_actions_core.py` (NEW-TESTS-CMD) → **32 passed**, exit 0.
- `py -3 -m pytest -rf -q` (full suite) → **469 passed, 2 skipped**, exit 0, 406.9 s. No failures, no pre-existing red.
- Root cause re-confirmed at file:line: `f903afc:listener.py:367` `self._send_key(command.hotkey)` and `settings.py:_parse_command` hard-requiring a hotkey (investigator's measured pre-fix assertion: `commands[0]: hotkey must be text`).

**Tree**: clean except the pre-existing, runner-owned `.forge/lessons-inbox.md` modification (present before I started; `.forge/**` is off-limits to roles and untouched by me). No temp files left; no GUI/real-system probes; no real `SendInput`/`Popen`/`webbrowser.open` fired.

## DOCS FOR ARCHITECT
- `window.py` `_form_command` (`window.py:1870-1885`) and `_update_form` (`by_field`) still build a `Command` without action fields: editing an existing non-hotkey command in today's UI silently resets it to `hotkey` and drops `action_value`. Deliberately **not** fixed here (scope, Gate 1 note 1) — belongs to `v3-16-actions-ui`. `tray.py`, `window.py`, `CLAUDE.md`, `.forge/**` untouched.

## LESSONS PROPOSED
- pytest 9 has no `-t` flag: `-t V315_REG` exits 4 ("unrecognized arguments") while `-k V315_REG` is green on the identical tree — a single-token REGRESSION-CMD typo cost a whole re-run of otherwise 469-green code. (measured exit 4 vs exit 0 at `710bac70`/`eb83505`)
- Reusing a recorded commit via `git cherry-pick --no-commit` + `git commit -C <sha>` preserves the ROOT CAUSE/evidence body verbatim without re-authoring it; the only thing to re-verify is the command line in the result.
- [runner] The runner escalates when REGRESSION-CMD fails at the builder commit even for a pytest *usage* error (`exit 4`), indistinguishable from a code failure; a cheap dry-run/argv check of REGRESSION-CMD at queue or rerun time would avoid the whole cycle.

REGRESSION: V315_REG
REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG
NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py
DONE eb83505
