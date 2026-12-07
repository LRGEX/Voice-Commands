Implemented and committed `710bac7`.

## What changed

- **`actions.py` (new, stdlib + `keyboard`)** — `ACTION_*`/`ACTION_TYPES`, `MEDIA_KEYS` (6 Win32 VKs), `action_summary()`, shared rules (`media_problem`, `type_problem`, `launch_problem`, `args_problem`, `url_problem`, `parse_args`) and `execute(command, *, send_key, send_media, send_text, launch_proc, open_url)` with all defaults resolved in the body. Media/type use `SendInput` (INPUT union includes MOUSEINPUT → `sizeof == 40` on 64-bit; partial send raises `OSError`); launch checks `isfile` then `subprocess.Popen(argv, shell=False)`; url validates http(s)+host then `webbrowser.open`. MSDN/Python URLs cited.
- **`listener.py`** — `Command` gains `action_type`/`action_value`/`action_args` after `apps` (old positional callers unchanged); `Listener(run_action=...)` defaults to `actions.execute(cmd, send_key=self._send_key)`; `_accept` dispatches through it, adds `action_type`/`action_label` to `triggered`, and turns a raising action into a `warning` + spent cooldown (no `triggered`, loop alive).
- **`settings.py`** — new reusable `validate_action(...)`, `check_exists` on `validate_command` (on for Save, off for load); `_parse_command` defaults old entries to hotkey, skips the shortcut rule for non-hotkey types, keeps the exact `commands[i]: hotkey …` / `hotkey: …` messages.
- **`controller.py`** — action fields in `_command_rows`, `last_trigger`, history (missing keys default); `AppController.test_command` on daemon `vcv-action-test` with injectable `action_runner`, `action_test_error`, no history/last_trigger change.
- **`self_test.py`, `tests/test_packaging.py`** — module lists joined (L63); **`tests/conftest.py`** — `no_real_action` autouse guard on the 3 seams (guarded import for fail-before); 3 existing `ONE_COMMAND` pins updated for the new asdict keys.

## Test radius

- `tests/test_actions_core.py`: 32 passed (new).
- Radius (`test_settings`, `test_listener`, `test_multi_command`, `test_app_filter`, `test_controller`, `test_activity`, `test_commands_cards`, `test_commands_editor`, `test_mic_picker`, `test_packaging`, `test_self_test`, `test_app`, `test_quit`): **208 passed, 1 skipped**.
- Full suite `py -3 -m pytest -q -rf`: **469 passed, 2 skipped**, no failures.
- `git status`: clean apart from the runner's pre-existing `.forge/` files.

Gate 1 replies: warning+cooldown+no-trigger implemented; MOUSEINPUT/40-byte INPUT + `sent != len` → `OSError`; URL/launch pre-checks in `execute`; seams resolved in bodies; `action_args` validated via `shlex.split(posix=False)`; exact hotkey message prefixes preserved; non-hotkey entries may omit hotkey; controller defaults old events; guard imports `actions` guarded + canary test.

## DOCS FOR ARCHITECT

- **v3-16**: `window.py:_form_command` (≈1881-1885) rebuilds `Command(...)` without action fields, so editing any row resets it to `hotkey`/`""`; `_update_form`'s `by_field` also lacks action fields (a problem would be invisible). Both are v3-16, untouched here. Cards show blank keycaps for non-hotkey commands in the interim.

## LESSONS PROPOSED

- SendInput's `INPUT` union must include MOUSEINPUT: measured key-only union = 32 bytes, mi+ki = 40; a 32-byte INPUT makes `SendInput` return 0 silently.
- `shlex.split(posix=False)` keeps Windows backslashes but also the surrounding quotes — strip per token; `posix=True` mangles `C:\tmp\a.txt`.
- A function-signature default seam binds at def time and defeats conftest monkeypatching; resolve it inside the body (as listener.py already does).
- An autouse guard that must be canary-tested should yield its `touched` list (and originals) so the canary can prove the refusal and clear the record; otherwise the guard's teardown fails the canary test.

REGRESSION: V315_REG
REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -t V315_REG
NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py
DONE 710bac7
