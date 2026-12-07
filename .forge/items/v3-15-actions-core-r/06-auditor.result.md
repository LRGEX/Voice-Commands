## Q1 — Does it fix the item completely? **PASS**

- **`actions.py`** — five constants/`ACTION_TYPES` (`actions.py:42-47`), 6-key `MEDIA_KEYS` with MSDN VK-codes (`:51-66`), `execute()` with one seam per action and defaults resolved inside the body (`:264-301`), validators `media/type/launch/args/url_problem` (`:183-248`), `action_summary` (`:250`). Real Win32 path: explicit `INPUT`/`KEYBDINPUT`, `argtypes/restype`, `KEYEVENTF_UNICODE` per UTF-16 unit and extended keyup for media (`:84-158`). Joined all three module lists: `self_test.py:64`, `tests/test_packaging.py:19,24`.
- **`listener.py`** — `Command.action_type/action_value/action_args` appended after `apps` with defaults, so old positional callers are untouched (`:153-155`); `run_action` seam defaulting to `actions.execute(..., send_key=self._send_key)` (`:277-281`); dispatch, `triggered.action_type`/`action_label` + `hotkey` kept, and a raise becomes a `warning` without killing the loop (`:383-397`).
- **`settings.py`** — legacy entries load as `hotkey` with empty action fields (`:272-303`); one shared `validate_action()` used by both `_parse_command` and `validate_command` (`:222-258`, `:306-320`); `check_exists` off in load, on for Save/UI (`:247-250`). Round-trip keeps non-hotkey fields (verified manually: media/type/url + a legacy hotkey command load, save, reload unchanged).
- **`controller.py`** — rows carry `action_type/value/args/label` (`:73-76`), history + `last_trigger` carry type/label (`:855-868`, `:979-984`), `test_command()` runs the injected runner on `vcv-action-test` and records failure off-Tk (`:954-977`).
- **Reuse is genuine**: `git diff 710bac70 eb83505` touches only `.forge` bookkeeping; the product tree is identical. Commit stages only product/test files (no `.forge`, no `CLAUDE.md`).

**Commands I ran**
- `py -3 -m pytest -rf -q tests/test_actions_core.py` → **32 passed**
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → **1 passed, 31 deselected**
- `py -3 -m pytest -rf -q` (TEST-CMD) → **469 passed, 2 skipped** (407 s)

**Fail-before** (`04-failbefore.result.md`): pre-fix the REG fails on a pre-existing observable, `assert errors == []` where real `settings.load` says `commands[0]: hotkey must be text` and falls back to the default — same defect, not a missing-new-attribute tautology. NEW-TESTS-CMD: all 32 fail pre-fix; module-absent tests fail with the named `actions.py is not built yet` (L18-safe), not a load error.

**Test-quality note**: the recorder seams are injected dispatchers, not accept-anything fakes of an external API; the real code paths are pinned (`_send_media` exact VK + extended keyup, `_send_text` surrogate-pair UTF-16 units, real `_start_process` with `shell=False`). The autouse `no_real_action` guard covers all three real seams (+ `keyboard.press_and_release` via `no_real_io`), and its canary proves it fires. Small gaps: nothing asserts `execute()`'s *default* launch routes through `_start_process`, and `test_command`'s "no restart" is implied (no listener built) rather than asserted — neither leaves the defect able to return.

## Q2 — New issues
- **minor** — WANTED 4 asks for `action_value` in history entries; it is present in `_command_rows` but absent from `_remember`/`last_trigger` (`controller.py:984`, `:861-864`). Display is unaffected (`action_label` carries it).
- **minor (must be reported for v3-16)** — `window.py:_form_command` (`:1881`) and `_update_form`'s `by_field` (`:1949`) have no action fields: opening a non-hotkey command shows "hotkey must not be empty", and `form_save_clicked` (`:2161-2171`) replaces it with a hotkey command, silently dropping `action_type/action_value/action_args`. Out of scope by Gate-1 note 1 — I verified the loss; the Architect must confirm the builder's `DOCS FOR ARCHITECT` records it (I did not read the builder report).
- **minor** — `validate_action` hotkey branch ignores non-string `action_value/action_args` (`settings.py:237-239`); no reachable behavior today.
- **minor** — `actions_module()` turns any import failure into "actions.py is not built yet", which would hide a real import error in a future tree.
- No scope creep (helpers/`check_exists` are load-bearing), no weakened pins (the three `ONE_COMMAND` edits are the required `asdict` pins), no protection violations, no destructive git ops.

## LESSONS PROPOSED
- A new `Command` field is not covered by the `_form_command`/`_update_form by_field` pair in `window.py`: any field missing from both is silently reset on edit (verified for v3-15's action fields). Deferred UI work must add the field to BOTH lists, not just the form builder.

VERDICT: ACCEPT
