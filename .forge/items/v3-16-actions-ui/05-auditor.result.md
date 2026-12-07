## Audit — v3-16 Non-hotkey actions UI

### Q1 — Does it fix the item completely? **PASS**

Root cause verified in the pre-fix code: `window.py` had one `settings.Command(...)` construction site, and it omitted `action_type` / `action_value` / `action_args` (`window.py:2089` today). There is no sibling path: `grep "settings.Command("` in `window.py` returns only `_form_command` (`:2065-2096`), now carrying all three fields (`:2094-2096`, media mapped through `MEDIA_VALUES`, hotkey/media forcing the other fields empty).

- Editor preserved on Edit+Save: `_form_command` :2076-2096 + `_update_form` `by_field` `:2252-2258`, live `settings.validate_command` (check_exists default True) `:2249`, Save blocked on any problem `:2304-2309`, action problems on `action_problem_label` (hotkey problems stay on `hotkey_problem_label`) `:2274-2292`, stored-invalid shown immediately when editing `:2283-2288` (gate note 3).
- Selector + panels: `action_type_menu` 5 labels `:1787-1802`, `_paint_action_panel` via `grid_remove()/grid()` `:2130-2145`, disarm on leaving hotkey `:2115-2128`; media/text/launch(+args, Browse)/url panels `:1834-1930`.
- Browse seam: `browse_executable=None` in `__init__` `:423-441`, resolved in the handler so a monkeypatch intercepts `:2146-2157`, cancel keeps the old path; autouse guard `tests/conftest.py:108-122`.
- Cards: non-hotkey badge from `actions.action_summary` (`:1638-1647`), hotkey keycaps path byte-identical (`:1639-1641`); `entry["keys"]` retained; Test button `:1728-1737` → `test_command_clicked` → `controller.test_command` `:2159-2166`; failure adopted read-and-clear into the notice, outside the rebuild key `:2169-2201` (as gate note 1 directs).
- Activity: cache keys include `action_type`/`action_label` `:3611-3620`, `:3775-3781`; `_set_keycaps` keys on the triple and renders the label `:3626-3652`; `_row_outcome` returns the label for non-hotkey fired `:3902-3907`.
- Full suite green; scope respected (`git diff --stat`: `window.py`, `tests/conftest.py`, `tests/test_actions_ui.py` only — no `actions/settings/controller/listener/tray`, no `CLAUDE.md`, no `.forge/`).

### Test commands + results (run by me)
- `py -3 -m pytest -q -rf tests/test_actions_ui.py` → **8 passed** (14.98 s).
- `py -3 -m pytest -q -rf tests/test_commands_cards.py tests/test_commands_editor.py tests/test_activity.py tests/test_app_filter_ui.py` → **60 passed** (95.74 s).
- `py -3 -m pytest -q -rf tests/test_actions_core.py` → **32 passed**.
- Full `py -3 -m pytest -q -rf` (the item's TEST-CMD) → **477 passed, 2 skipped, 0 failed** (363 s).
- Fail-before (`04-failbefore.result.md`): before `c59fad2` exit 1 at `assert command.action_type == "media"` — the exact defect, not a tautology; after `de24acd` exit 0. NEW-TESTS-CMD ran the whole file pre-fix: 8/8 failed; the copied set (`conftest.py` + `test_actions_ui.py`) covers every file that holds tests.

### Test-quality note
Real CTk widgets on one withdrawn root, real `AppController`, real `settings.validate_command`, only `action_runner`/`browse_executable` injected; `no_real_action` plus the new `no_real_filedialog` guard mean no key/media/launch/browser/dialog can escape. The REG test asserts a pre-existing observable (`_form_command().action_type`) before touching any new attribute, so its pre-fix failure mode fits its purpose; the other seven fail pre-fix as guarded assertions or on real observables (`keys_frame is None`). No masks/tautologies found.

### Q2 — Introduces anything? Only minors
- **minor** `action_type_menu` is disabled while the recorder is armed (`_set_form_fields_enabled` list `:2566-2572`, called from `start_recording` `:2558`), so the user cannot actually "switch away from hotkey" mid-recording — they must press Esc first. The disarm handler (`:2124-2127`) and its test (`test_actions_ui.py:130`) drive the variable directly, so the tested path is currently not user-reachable. Allow the selector while armed, or state the Esc-first rule.
- **minor** a `media` command whose stored `action_args` is non-empty (load() accepts it) is silently reset to `""` on Edit+Save (`:2081-2084`) because no args field is shown for media; inconsistent with load() preserving it. Low impact.
- **minor** `type` action labels are unbounded (`actions.action_summary` → `Type "<up to 500 chars>"`), and both the card badge (`:1641-1646`) and the Recent chip (`widgets.py:275-302` auto-sizes) render them uncapped; could overflow the row. Cosmetic only.
- No scope creep, no weakened/deleted tests, no docs touched, no protection violations; the `_render_editor` notice refactor is behaviour-identical (only the new Test message line is appended).

## LESSONS PROPOSED
- Adding new form controls to `_set_form_fields_enabled` can disable the very switch a "switching away disarms it" requirement tests: v3-16's `action_type_menu` is disabled while recording, so the test had to set the variable directly (`window.py:2566-2572`, `test_actions_ui.py:130`). Drive such a switch through the widget, or keep it enabled while armed.

VERDICT: ACCEPT
