## Q1 — Does it fix the item completely? **PASS**

Root cause verified from code, not the commit message: pre-fix `listener._accept` called `self._send_key(command.hotkey)` only (`listener.py:383` now via `self._run_action`, warning path `:383-390`, `triggered` event `:394-397`). The fix removes the faulty logic on every path that shared it:

- `actions.py:265-301` `execute()` dispatches all five types; defaults resolved inside the body so monkeypatching works; hotkey `:274`.
- `settings.py:262-303` `_parse_command` now validates the action instead of requiring a hotkey (legacy entries default to `hotkey`, `:279-287`); `validate_command`/`validate_action` (`:222-260,306-334`) share one rule set; `save`'s `dataclasses.asdict` (`:445`) carries the new fields, so the pins had to move (they did).
- `actions.MEDIA_KEYS` values match MSDN exactly (`0xB3/0xB0/0xB1/0xAD/0xAF/0xAE`, `actions.py:66-73`); `SendInput` structs carry `MOUSEINPUT` so `sizeof(INPUT)==40` (`actions.py:88-125`, pinned by a test); `type` sends UTF‑16 code units with `KEYEVENTF_UNICODE` (`:198-206`); `launch` uses `shlex.split(posix=False)` + `os.path.isfile` and passes an argv list to `Popen(..., shell=False)` (`:239-244, 287-293`); `url` requires `http(s)` + non-empty netloc + no whitespace/controls (`:226-245`).
- `controller.py:69-74` rows, `:855-905` last-trigger/history, `:951-985` `test_command` on the `vcv-action-test` daemon thread with an injectable `action_runner`; `listener.py:276-280` keeps `send_key` injection working (default `run_action` wraps it), and `listener.py:383-390` warns instead of dying.
- Three module lists joined (`self_test.py:64`, `tests/test_packaging.py` `PRODUCT_MODULES`/`LOCAL_MODULES`), `no_real_action` autouse guard added (`tests/conftest.py:76-106`).

Commands + results (run by me on `eb83505`):
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → **1 passed, 31 deselected**
- `py -3 -m pytest -rf -q tests/test_actions_core.py` → **32 passed**
- `py -3 -m pytest -rf -q` → **469 passed, 2 skipped** in 416.71 s (no failures; no `-rf` names to report).

Fail-before (`04-failbefore.result.md`): before-tree exit 1 on `assert errors == []` with `'commands[0]: hotkey must be text'` — the pre-existing observable, i.e. the test fails for THIS defect (settings still requires a hotkey), not for a load error. After-tree exit 0. The regression also asserts `actions.calls` per arm, so a reverted `self._send_key(...)` would fail it.

Test quality: the side-effect seams are recorded and asserted exactly (`send_key` string, `MEDIA_KEYS` VK + `[0x0001,0x0003]` flags, UTF‑16 units `[0x41,0xD83D,0xDE00]` doubled, `shell=False` via the *real* `_start_process` with a fake `Popen`); the accept-anything recorder covers only the product `run_action` seam, whose real implementation is tested separately, so no external-contract fake is unvalidated. The guard's own canary test proves it refuses a defaulted `execute()`.

## Q2 — Findings, by severity

**blocker/major:** none. Scope matches the diff exactly (11 files, no `window.py`/`tray.py`/`CLAUDE.md`/`.forge`).

**minor**
1. History rows for `ignored` events are mislabeled for non-hotkey commands: `listener._ignore` (`listener.py:416-419`) emits no `action_type`/`action_label`, so `controller._remember(...)` falls back to `"hotkey"`/`""` (`controller.py:890-896`). The item only requires history for `triggered`, so this is cosmetic.
2. The item's controller bullet names `action_value` for history entries too, but neither the `triggered` event (`listener.py:394-397`, per WANTED #2) nor `_remember` carries it — only `_command_rows` does. This follows the item's own more specific TESTS line (`history` carries `action_type`/`action_label`); flag it for `v3-16` rather than call it incomplete.
3. `NEW-TESTS-CMD` runs only `tests/test_actions_core.py`, while 4 other copied test files carry changed `ONE_COMMAND` pins. I measured those by hand in a throwaway temp worktree at `f903afc3` (removed + pruned): `test_packaging` fails for the missing `actions.py`, `test_mic_picker::…open_command_draft` fails on `written(path)["commands"] == ONE_COMMAND` — the expected pre-fix mode, no hidden defect. Evidence coverage only.
4. `_parse_command` silently blanks `action_value`/`action_args` for an entry whose `action_type` is `"hotkey"` (`settings.py:284-287`); a hand-edited file loses them without an error. Validation-only, no runtime effect.
5. Coverage gaps: no test for `test_command` on a closed controller, and no 500-char accepted boundary for `type` (only 501 rejected).
6. Unrelated but useful: `AppController.test_command` spends the listener's cooldown after a failed action (`listener.py:386-388`); the item is silent, the code comment explains the anti-spam intent — acceptable.

The deferred `_form_command`/`_update_form` action-field loss is recorded in `DOCS FOR ARCHITECT` as Gate 1 required (verified), and the window does not crash on an empty `hotkey` (`widgets.keycaps("")` → empty frame), so no out-of-scope regression.

## LESSONS PROPOSED
- A new per-command metadata field should also be added to `listener._ignore`'s event: the controller's `_remember` default (`action_type="hotkey"`) otherwise mislabels an ignored non-hotkey command's history row (measured: `listener.py:416-419` vs `controller.py:890`).
- When a new dataclass field moves an exact-JSON pin in N test files, include those files in `NEW-TESTS-CMD`: their pre-fix failure mode is otherwise unmeasured (measured here by hand: pin `assert` failures, not load errors).

VERDICT: ACCEPT
