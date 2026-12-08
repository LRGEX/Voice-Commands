# Gate 2 request — item v3-21-commands-v33-ui (2026-12-08T02:25:25.490Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE 722e4c1

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 627562 ms)

## Item

TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I56 (locked)
SYMPTOM: Commands tab UI cannot toggle individual commands on/off, cannot view or edit command aliases or "Fire again after silence" settings, and editing+saving a command in the inline editor currently drops `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` back to defaults.
REPRO: Open the Commands tab in `window.StatusWindow` with a command that has `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`. Click Edit, then click Save without changing anything. Inspect saved `settings.json`: all 4 v3.3 fields were silently reset to defaults (`enabled=True`, `aliases=()`, `refire_on_silence=False`, `silence_delay_sec=2.0`) because `window._form_command()` does not carry them. There is also no per-command ON/OFF switch on cards and no editor inputs for aliases or silence re-fire.
SCOPE: window.py, tests/test_commands_v33_ui.py (new), existing window tests only if a card/editor contract needs updating. Do NOT touch settings.py, listener.py, controller.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Per-command ON/OFF switch on each command card:
   - Each command card in `window.py` has a `widgets.Switch` (same high-contrast styling as the master Listening switch: `ui_theme.SWITCH_OFF` / `ui_theme.SWITCH_ON`, `border_width=0`, track-coloured ring) bound to `cmd.enabled`.
   - Toggling the switch calls `controller.set_command_enabled(index, enabled)` on the Tk main thread, persisting `enabled` atomically and restarting the listener if listening (disabled when `broken` settings).
   - A disabled command card shows a muted/dimmed appearance (e.g., `ui_theme.MUTED` phrase text color and an `"Off"` / `"Disabled"` status badge or visual cue) so disabled commands are unmistakably distinct from enabled ones in both Dark and Light themes.
2. Card badges for aliases and silence re-fire:
   - When `cmd.aliases` is non-empty, the card shows a compact aliases summary (e.g. `Also: "clip that"` or `Also: "a", "b"` — truncated cleanly if long) so the user can see extra phrases at a glance.
   - When `cmd.refire_on_silence` is `True`, the card shows a compact badge (e.g. `Auto-refire: 2s silence` or `Re-fire after 2s silence`, formatting integer seconds cleanly like `2s` and decimals like `1.5s`).
   - When `aliases` is empty and `refire_on_silence` is `False`, neither badge is shown (no extra clutter on existing commands).
3. Inline editor controls for Aliases and "Fire again after silence":
   - **Aliases (optional)**: `CTkEntry` (comma-separated phrases, e.g. `clip that, save clip`) with live inline problem label (wired through `_update_form` `by_field["aliases"]`) and vocabulary warning if any alias word is unknown to the loaded Vosk model (`unknown_words(model, alias)`).
   - **Fire again after silence**: `CTkCheckBox` (or `widgets.Switch`) bound to `refire_on_silence_var` + **Silence delay (s)** `CTkEntry` bound to `silence_delay_var` (default `"2.0"` / `"2"`), with live inline problem label (wired through `_update_form` `by_field["silence_delay_sec"]` / `by_field["refire_on_silence"]`). When the checkbox is unchecked, the delay entry is disabled (or hidden via `grid_remove()`/`grid()`, never rebuilding the editor card per L64) and does not block Save.
   - Editing a command populates `aliases_var`, `refire_on_silence_var`, `silence_delay_var`, and preserves the command's current `enabled` state (editing a disabled command does NOT re-enable it; adding a new command defaults `enabled=True`).
4. Round-trip preservation (`_form_command` + `_update_form` + `_editor_key`):
   - `_form_command()` carries `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` onto `settings.Command(...)`.
   - `_update_form()` maps `settings.validate_command` / `settings.validate_commands` problems for `"aliases"`, `"refire_on_silence"`, and `"silence_delay_sec"` to their inline problem labels (including cross-command duplicate phrase/alias errors) and disables Save while any error exists.
   - `_editor_key` (card rebuild key) includes `enabled`, `aliases`, `refire_on_silence`, and `silence_delay_sec` so toggling or saving immediately updates cards without stale display.
   - Activity tab `refire` triggers (if `event.get("refire")` or normal `triggered` event) still render cleanly in Recent/Last trigger without crashing.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_commands_v33_ui.py`, create ONE module-scoped `StatusWindow` fixture (using `shared_root` from `conftest.py` and `close_controller()` in teardown), resetting controller settings/state between tests instead of constructing a fresh `StatusWindow` per test. Keep total runtime of `tests/test_commands_v33_ui.py` under ~5 seconds.
   - Never open real OS dialogs, real mic streams, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_commands_v33_ui.py` includes a `V321_REG` test that opens the inline editor on a command with `enabled=False`, `aliases=("clip that",)`, `refire_on_silence=True`, `silence_delay_sec=3.0`, saves it without modification, and asserts all 4 fields are preserved in `settings.json` (fails pre-fix because `_form_command()` drops them back to defaults).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-21-commands-v33-ui/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
