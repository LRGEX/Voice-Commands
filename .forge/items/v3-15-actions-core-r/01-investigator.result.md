```
ITEM / TIER
v3-15-actions-core-r (re-run of v3-15-actions-core) — five non-hotkey action types + controller.test_command · TIER 1 · KIND code · risk: high · NEW-CODE.
Record code `710bac70` exists on branch `escalated/v3-15-actions-core`; it is NOT on `dev` (HEAD `f903afc`; merge-base --is-ancestor 710bac70 dev → false).

SYMPTOM
Reproduced in an OS-temp `git archive 710bac70` tree (model dir copied in, repo untouched):
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → `1 passed, 31 deselected, 1 warning in 1.42s`, EXIT=0.
- `py -3 -m pytest -rf -q tests/test_actions_core.py -t V315_REG` → `ERROR: usage: python -m pytest [options] ... python -m pytest: error: unrecognized arguments: -t`, EXIT=4 — byte-for-byte the escalation message.
Wider record-tree run: `tests/test_actions_core.py test_settings.py test_listener.py test_controller.py test_packaging.py test_self_test.py` → `101 passed, 1 skipped`, EXIT=0 (14 s).

ROOT CAUSE
MEASURED (product): pre-fix tree (`git archive f903afc` + the record's `tests/test_actions_core.py` copied in, model present) → the regression fails by ASSERTION on a pre-existing observable, not a load error: `assert errors == []` → `AssertionError: assert ['commands[0]... the default'] == [] / Left contains 4 more items, first extra item: 'commands[0]: hotkey must be text'` (`tests/test_actions_core.py:135`), EXIT=1. That matches `f903afc:listener.py:367 self._send_key(command.hotkey)` (the only action) and `settings.py:_parse_command` requiring a parseable hotkey for every entry, so a media/type/launch/url entry is dropped and the file falls back to the default command.
MEASURED (escalation): the escalated REGRESSION-CMD failure was a harness typo, not code — pytest 9 has no `-t` flag; the same tree with `-k` is green (above). Nothing to fix in the product code beyond reusing `710bac70`.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- Reuse `710bac70` as-is on current `dev` (straight cherry-pick: its parent `30641c6` is an ancestor of `dev` HEAD, and the 11-file diff is source+tests only: `actions.py`, `controller.py`, `listener.py`, `self_test.py`, `settings.py`, `tests/conftest.py`, `tests/test_actions_core.py`, `tests/test_packaging.py`, `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_mic_picker.py`).
- Keep L63 lists joined (`self_test.py:64 "actions"`, `test_packaging.py:19 PRODUCT_MODULES`, `:24 LOCAL_MODULES`) and the `ONE_COMMAND` exact-JSON pins updated (already in the record commit).
- Add EXACTLY one test containing the token `V315_REG` (currently 1 selected / 31 deselected).
- REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG   (MEASURED green at 710bac70, MEASURED assertion-fail pre-fix)
- NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py   (32 tests, all green at 710bac70)
- Suites that must stay green: `tests/test_settings.py test_listener.py test_controller.py test_packaging.py test_self_test.py` (measured 69 passed/1 skipped within the run above); builder runs full `py -3 -m pytest -q` (469 at the record commit).

ALTERNATIVES CONSIDERED
1. Fresh re-implementation from item.md — rejected: 1053 lines already measured green against all six affected suites; a rewrite adds regression risk with zero product gain (item explicitly allows reuse).
2. Drop a command whose action fails at runtime — rejected by gate-1 note 1 (warning + spent cooldown keeps the loop alive and the trigger card honest).
3. Single-string `action_value` parsed with `shlex` instead of the `action_value` + `action_args` pair — rejected: the record's pair is unambiguous, validated on Save (`validate_action(..., check_exists=True)`), and load() keeps a moved exe (`check_exists=False`).

RISK / BLAST RADIUS
`Command` gains `action_type/action_value/action_args` → `asdict` JSON changes (pins updated in the same commit, L63). `window.py:_form_command` (`window.py:1870-1885`) still builds a Command without action fields → editing a non-hotkey command in today's UI resets it to `hotkey` and drops `action_value`; belongs to `v3-16-actions-ui` (DOCS FOR ARCHITECT). Must NOT change: hotkey behaviour and `"commands[i]: hotkey <reason>"` prefix (`test_settings.py:141`, parsed by `window.py:1954`), `"hotkey"` in `triggered`, listener loop survival on action errors, no real `SendInput`/`Popen`/`webbrowser.open` in tests (`no_real_action` autouse guard patches `actions._win32_send_input`, `_start_process`, `_open_default_browser`).

QUESTION FOR ARCHITECT
Confirm the builder's job is a pure cherry-pick of `710bac70` onto `dev` with no product change (only the corrected REGRESSION-CMD/NEW-TESTS-CMD), and that the `_form_command` action-field loss is recorded for `v3-16-actions-ui` rather than fixed here.

## LESSONS PROPOSED
- pytest 9 removed the old `-t` flag: `-t V315_REG` exits 4 with "unrecognized arguments" while `-k` is green on the same tree — a one-token typo in REGRESSION-CMD cost a full item re-run of otherwise 469-green code. (measured exit 4 vs exit 0 at 710bac70)
- `model_locator.model_path` only finds the gitignored 68 MB Vosk model via `git rev-parse --git-common-dir`, so a plain `git archive` copy in OS temp has none: copy `vosk-model-small-en-us-0.15/` into the temp tree (measured: tests pass in 1-2 s after the copy, fail with FileNotFoundError before).
- [runner] The runner escalates on a REGRESSION-CMD that fails at the builder commit even when the failure is a pytest usage error (`exit 4`, "unrecognized arguments"), so an invalid flag in a fully green item is indistinguishable from a code failure and buys a whole re-run; a cheap pre-check (dry-run the REGRESSION-CMD at queue/rerun time) would have caught it.
```
