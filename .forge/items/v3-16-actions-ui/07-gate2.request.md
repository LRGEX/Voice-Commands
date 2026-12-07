# Gate 2 request — item v3-16-actions-ui (2026-12-07T21:14:00.026Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE de24acd

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 353798 ms)

## Item

ITEM: v3-16 Non-hotkey actions UI (Commands editor Action Type selector + card/Activity display + Command Test button)
TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-07 I51 (locked): Commands tab inline editor has an Action Type selector (`Hotkey` / `Media key` / `Type text` / `Launch app` / `Open URL`) that swaps the input control per type (hotkey recorder, media dropdown, text entry, executable path + optional arguments + Browse button, URL entry), command cards and Activity Last Trigger / Recent display the action cleanly, and each command card has a "Test" button that runs `controller.test_command()`.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-15-actions-core-r` added `actions.py`, `Command.action_type`/`action_value`/`action_args`, `settings.validate_action`, and `controller.test_command()`, but `window.py` has no UI for non-hotkey actions:
1. `window.py` `_form_command()` rebuilds `settings.Command(...)` without `action_type`/`action_value`/`action_args`, so editing and saving a non-hotkey command silently resets it to `hotkey` and wipes `action_value` (L67).
2. Command cards show empty keycaps for non-hotkey commands, have no "Test" button, and Activity Last Trigger / Recent show empty keycaps for non-hotkey triggers.

WANTED:
1. Inline command editor (`window.py`):
   - Add an **Action type** selector (`self.action_type_menu` / `CTkOptionMenu` or `CTkSegmentedButton`, bound to `self.action_type_var`) with the 5 choices: `Hotkey`, `Media key`, `Type text`, `Launch app`, `Open URL` (mapped to `actions.ACTION_HOTKEY`..`ACTION_URL`).
   - Swap the action input area cleanly via `grid_remove()` / `grid()` (L64) when the action type changes:
     - `hotkey`: existing hotkey recorder + "Type it instead" + entry (unchanged behaviour).
     - `media`: `CTkOptionMenu` (`self.media_key_menu`, bound to `self.media_key_var`) listing the 6 `actions.MEDIA_KEYS` with human-readable labels (`Play / Pause`, `Next track`, `Previous track`, `Mute`, `Volume up`, `Volume down`).
     - `type`: `CTkEntry` (`self.action_text_entry`, bound to `self.action_value_var`) for the text to type.
     - `launch`: `CTkEntry` (`self.action_path_entry`, bound to `self.action_value_var`) + `"Browse…"` button (`self.action_browse_button`, calling an injectable `browse_executable` seam on `StatusWindow.__init__` defaulting to `tkinter.filedialog.askopenfilename`, so tests NEVER open a real OS file dialog!) + optional `"Arguments (optional)"` `CTkEntry` (`self.action_args_entry`, bound to `self.action_args_var`).
     - `url`: `CTkEntry` (`self.action_url_entry`, bound to `self.action_value_var`) for `https://...` / `http://...`.
   - Switching away from `hotkey` disarms the hotkey recorder cleanly.
   - Update BOTH `_form_command()` AND `_update_form()` `by_field` (L67) so `action_type`, `action_value`, and `action_args` are populated on Edit, validated live via `settings.validate_command` / `settings.validate_action(..., check_exists=True)` (showing problems on an `action_problem_label` / `hotkey_problem_label` and disabling Save when invalid), and preserved on Save.
2. Command cards (`window.py`):
   - For `action_type == "hotkey"`: keep today's keycaps display byte-for-byte identical.
   - For non-hotkey actions (`media`, `type`, `launch`, `url`): display `command["action_label"]` (or `actions.action_summary(...)`) in a clean styled badge/label instead of empty keycaps.
   - Add a **"Test"** button (`entry["test_button"]`) in the card's `actions` row alongside Edit and Delete: clicking it calls `self.controller.test_command(command)` (with a clean non-blocking status/error notice if `controller.snapshot()["action_test_error"]` is set, never blocking Tk).
3. Activity tab (`window.py`):
   - In Last Trigger card and Recent rows: when `entry.get("action_type", "hotkey") == "hotkey"`, render keycaps as today; for non-hotkey entries, display `entry.get("action_label") or entry.get("hotkey", "")` cleanly (no empty keycaps).

SCOPE: `window.py`, tests. No changes to `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_command` + injected `action_runner` and `browse_executable`; NEVER open real OS dialogs, NEVER fire real actions, NEVER show a visible window):
- **REGRESSION**: editing and saving an existing non-hotkey command (e.g. `action_type="media"`, `action_value="play_pause"`, `hotkey=""`) preserves `action_type="media"` and `action_value="play_pause"` in `settings.json` (fails pre-fix: `_form_command` resets it to `hotkey` / `""`).
- Editor type switching: selecting each of the 5 types shows the right input control and hides the others; switching away from `hotkey` disarms the recorder; saving a `media`, `type`, `launch` (existing tmp file + args), and `url` command persists cleanly to `settings.json`.
- Live validation: invalid URL (`javascript:alert(1)`), missing launch file path, and empty `type` text show an error and disable `form_save_button`; `browse_executable` seam populates `action_value_var` without opening a real dialog.
- Command card display + Test button: non-hotkey card displays `action_label` instead of empty keycaps; clicking the card's Test button invokes the controller's injected `action_runner` with that command without restarting the listener.
- Activity tab: a triggered non-hotkey event renders its `action_label` in Last Trigger and Recent rows.
- Existing `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_activity.py`, and `tests/test_app_filter_ui.py` stay green.

OUT OF SCOPE: hotkey recorder VK fix (`v3-17`), `actions.py`, `listener.py`, `settings.py`, `controller.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER open real file dialogs or fire real actions in tests (use injected seams + conftest guards, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-16-actions-ui/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
