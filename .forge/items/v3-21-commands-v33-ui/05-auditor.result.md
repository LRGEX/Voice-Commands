## Q1 — Does it fix the item completely?

**Claim: PASS.** Root cause verified in the pre-fix code: `_form_command()` rebuilt `settings.Command(...)` without the four v3.3 fields, so every Save reset them. Verified at `window.py:2306-2317`; the command now carries `enabled` (from `_editing_enabled`), `aliases` (`_parsed_aliases`), `refire_on_silence`, `silence_delay_sec` (`_form_silence_delay`). Editing preserves state (`window.py:2751-2760`, reset to defaults for Add/close at `:2697-2698`, `:2733-2734`), and `_update_form` maps `by_field["aliases"|"refire_on_silence"|"silence_delay_sec"]` and blocks Save (`window.py:2529-2532`, `:2588-2630`).

Acceptance coverage:
1. Card switch is `widgets.Switch` with `SWITCH_OFF/SWITCH_ON/SWITCH_KNOB`, `border_width=0`, `switch_height == 2*corner_radius` (`window.py:1780-1800`); toggle goes through `_start_apply(..., closes_form=False)` on APPLY_THREAD (`window.py:1871-1894`), disabled on errors/apply, re-synced on both render paths (`:1848-1869`); phrase muted + "Off" badge (`:1689`, `:1786-1791`).
2. Badges only when set, row 4, ellipsized alias summary and `{delay:g}s` format (`window.py:1738-1775`); `apps`/`warn` row pins untouched.
3. Aliases entry + inline label, refire checkbox + delay row hidden via `grid_remove()`/`grid()` (`window.py:2175-2220`, `:2245-2276`), no card rebuild.
4. `_editor_key` uses `state["commands"]`, which includes all four dataclass fields (`window.py:1605-1608`); Activity re-fire renders (test pinned).

## Tests run (all green)

- `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG` → **1 passed, 4 deselected** (9.8 s).
- `py -3 -m pytest -q tests/test_commands_v33_ui.py` → **5 passed** (7.0–12.8 s; 5.74 s call time).
- `tests/test_commands_cards.py tests/test_app_filter_ui.py tests/test_commands_editor.py tests/test_activity.py tests/test_commands_recorder.py` → **68 passed**.
- `tests/test_window.py tests/test_ui_shell.py tests/test_window_switch_ring.py` → **36 passed**.
- `tests/test_suite_hygiene.py` → **1 passed**.

Fail-before file (`04-failbefore.result.md`): before exit 1 with `assert True is False` on the saved `enabled` (real defect, not a missing widget); after exit 0. NEW-TESTS-CMD pre-fix: 4 fail on the new feature/attribute, 1 (Activity auto-refire) passes pre-fix — that test is an evidence-only pin of existing rendering, so its before-mode is expected and fits its stated purpose.

## Test-quality note

No fakes; the regression drives the real editor path (`edit_command_clicked` → `form_save_clicked`) into a real `settings.json`, so it catches reintroduction of the dropped fields. One module-scoped `StatusWindow` on `shared_root` with `close_controller()` teardown (L68) as required. Cross-command alias duplicate errors are not directly pinned (only same-command alias/phrase duplicate); the routing is the same `aliases:` prefix.

## Q2 — Findings

- **minor (gate/item divergence, not a defect):** Acceptance 1 literally names `controller.set_command_enabled`; the code uses `_start_apply(..., closes_form=False)` (`window.py:1894`). This obeys Gate 1 note 1, which overrides the item; reported, not rejected.
- **minor (perf):** `_render_command_switches` calls `switch.select()/deselect()` and `configure(state=...)` unconditionally on every `_render_editor` early-return, i.e. each ~100 ms drain (`window.py:1855-1869`; `drain_ms`); the master switch guards with `get()`/`cget()` first (`window.py:3606-3616`) and `CTkSwitch.configure(state=...)` forces a redraw. No correctness impact.
- **minor (gate note 3 edge):** A stored alias with unknown-model words makes Save disabled while editing (blocked by `bool(alias_vocabulary)`, `window.py:2627`) but the label shows help text until the field is touched: the immediate-display branch requires `alias_problem`, not `alias_vocabulary` (`window.py:2590-2599`). Settling evidence: a test editing a hand-written command with an unknown alias word and checking `aliases_problem_label` before touching the field.
- **minor:** Module runtime measured 7.0–12.8 s vs the "~5 s" target (acceptance 5); the cost is real applies/model fixture, not per-test window construction, and the shared-window requirement is met.

## LESSONS PROPOSED

- Guard a CTk widget re-render with a current-value check (`cget`/`get`) before `select()/deselect()/configure(state=...)`: CTkSwitch redraws on every `configure(state=...)`, and an unguarded per-drain sync redraws every card switch 10×/s (`window.py:1855-1869` vs `:3606-3616`).

VERDICT: ACCEPT
