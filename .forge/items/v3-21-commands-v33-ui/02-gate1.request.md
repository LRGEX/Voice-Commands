# Gate 1 request — item v3-21-commands-v33-ui (2026-12-08T01:51:14.364Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-21-commands-v33-ui · TIER 2 · code · single investigator

SYMPTOM
Reproduced, read-only, on the pre-fix tree (scratch script in %TEMP%\v321_repro, never in the repo):
`py -3 %TEMP%\v321_repro\repro.py` → exit 0, output:
  LOADED    Command(... enabled=False, aliases=('clip that',), refire_on_silence=True, silence_delay_sec=3.0)
  FORM OPEN True editing 0
  FORM CMD enabled=True aliases=() refire=False delay=2.0
  SAVE BTN  normal
  ON DISK  enabled=True aliases=[] refire=False delay=2.0
  EDITOR VARS [False, False, False]      # aliases_var / refire_on_silence_var / silence_delay_var
  CARD KEYS ['action','apps','card','command','confidence','cooldown','confirm','delete',...,'index','keys','phrase','test_button','warn']
(The script builds the real StatusWindow on a withdrawn CTk root, real controller/settings file in temp, injected listener seams; nothing was started or clicked outside Tk.)

ROOT CAUSE  (all MEASURED)
1. `_form_command()` window.py:2089-2117 builds `settings.Command(phrase, hotkey, min_confidence, cooldown_sec, apps, action_type, action_value, action_args)` and nothing else; the four v3.3 fields fall back to their dataclass defaults (listener.py:169-175: enabled=True, aliases=(), refire_on_silence=False, silence_delay_sec=2.0). It is called from `_update_form` (window.py:2276) and `form_save_clicked` (window.py:2529), so every Edit+Save rewrites them.
2. Nothing on a card is bound to them: `_build_command_card` window.py:1640-1767 only builds phrase/meta keycaps/action badge/"Only in"/warn/Edit/Delete/Test; `_render_editor` window.py:1571-1638 reads only phrase/hotkey/confidence/cooldown/apps/action. Measured: the role dict has no `switch`/`status`/`aliases`/`refire` key.
3. No editor controls exist: var block window.py:1088-1102 has none of the three vars (measured False), `by_field` window.py:2278-2286 has no aliases/refire keys, `add_command_clicked`/`edit_command_clicked` (window.py:2422-2490) never touch `enabled` → a disabled command would be re-enabled by any edit even after fixing (1).
4. Requirement 4's `_editor_key` half needs NO code: the key already holds `state["commands"]` (window.py:1585) and `Command` equality compares all 12 fields — MEASURED `(Command(...),) != (Command(... enabled=False ...),)` is True. Only a pin is needed.
5. Trap for the delay field (MEASURED): `settings.validate_silence_refire(False, "")` → `['silence_delay_sec: must be a number of seconds']` — settings.py:174-192 validates the delay even when re-fire is off, so a hidden/disabled delay entry with unparseable text WOULD block Save unless `_form_command` substitutes a valid value when the box is unchecked.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `_build_command_card` (window.py:1640-1767): add `widgets.Switch` in `actions_row` (36x20 r10 — `widgets.Switch.__init__` asserts `switch_height == 2*corner_radius`, widgets.py:63-66; SWITCH_OFF/SWITCH_ON/SWITCH_KNOB, `border_width=0`), an "Off" `CTkLabel`, phrase `text_color=MUTED` when `not command.enabled`, and one badges frame at card **row 4** (rows 0-3 are used; the actions row spans 0-3). Do NOT put badges at row 2/3 — `tests/test_app_filter_ui.py:149-155,189-199` pin apps=row 2, warn=row 3. New entry keys `switch`/`status`/`aliases`/`refire`; alias text `Also: "a", "b"` (`_ellipsis`, CARD_ALIAS_MAX), re-fire text `Auto-refire: {delay:g}s silence` (measured `f"{2.0:g}s"`→"2s", `1.5`→"1.5s").
- `command_switch_clicked(index)` + `_render_command_switches(state)` (run on EVERY `_render_editor`, both the rebuild and the early-return path): guard `state["errors"]`/`apply_running`, `select()`/`deselect()` only on change (never `toggle()`, window.py:22), then `import dataclasses` + `dataclasses.replace(cmd, enabled=…)` handed to the ONE apply path `_start_apply(..., closes_form=False)` (window.py:3049-3076 → controller.apply_settings → settings.save os.replace settings.py:510-523, restart only when `_restart_fields` changed, controller.py:708-717,746-761) — non-blocking on Tk.
- Vars: `aliases_var` (StringVar), `refire_on_silence_var` (BooleanVar), `silence_delay_var` (StringVar) beside window.py:1088-1102 with traces → `_field_changed`; `self._editing_enabled` beside `_stored_confidence` (window.py:518, reset 2412, set 2459); `add_command_clicked`/`edit_command_clicked` populate them (`", ".join(aliases)`, `f"{delay:g}"`, add → True/""/False/"2").
- `_build_editor_card` (window.py:1778-2087): after `apps_problem_label` (row 22) add Aliases head/entry/label (23/24/25) and "Fire again after silence" `CTkCheckBox(variable=…, onvalue=True, offvalue=False)` + "Silence delay (s)" entry + its label (26-28), renumbering only buttons 23→29 and message 24→30. Delay row toggled with `grid_remove()`/`grid()` in a `_paint_silence_delay()` called from `_build_editor_card` and the checkbox trace (L64 — never a rebuild). ctk_checkbox.py:39-41 (onvalue/offvalue), :118-119 (variable trace), :414-426 (`set()` writes the variable, echo blocked).
- `_form_command` (window.py:2089-2117): add `enabled=self._editing_enabled`, `aliases=self._parsed_aliases()` (split/strip/drop empties, invalid kept like `_parsed_apps` 2124-2133), `refire_on_silence=bool(var.get())`, `silence_delay_sec=` parsed number when the box is on, else the parsed number or `DEFAULT_SILENCE_DELAY_SEC` (trap 5). `_update_form`: `by_field` += "aliases"/"refire_on_silence"/"silence_delay_sec" (2280-2286) + their `_form_message_label`s + a per-alias `_vocabulary_problem` (unknown_words over each alias, blocks Save like the phrase rule).
REGRESSION: `test_V321_REG_edit_save_keeps_v33_fields` in `tests/test_commands_v33_ui.py` — opens Edit on `enabled=False, aliases=("clip that",), refire_on_silence=True, silence_delay_sec=3.0`, saves untouched, asserts the four on-disk JSON values (pre-fix Save is enabled — measured "SAVE BTN normal" — so it fails on the file assertion, not a load error). Run: `py -3 -m pytest -q tests/test_commands_v33_ui.py -k V321_REG`.
Must stay green: test_commands_cards.py, test_commands_editor.py, test_commands_recorder.py, test_app_filter_ui.py, test_actions_ui.py, test_ui_shell.py, test_window.py, test_window_polish.py, test_window_switch_ring.py, test_window_responsiveness.py, plus test_command_aliases.py / test_silence_refire.py (core contracts the UI must not bypass).

ALTERNATIVES CONSIDERED
1. `controller.set_command_enabled(index, enabled)` on a new worker thread (`_switch_worker` → existing `REQUEST_APPLIED` handshake): the literal acceptance call, but duplicates the apply bookkeeping (`apply_running`, `_apply_closes_form`, `_apply_mic`, repaint) that `_start_apply` already owns — rejected as the smaller-risk plan, offered in the question.
2. Calling `controller.set_command_enabled` directly on the Tk thread: rejected — apply_settings may join a stop/start (up to ~2 s, window.py:3049-3051), the v3-01/v3-18 responsiveness contract.
3. Editing `Command` defaults / settings.py to tolerate missing fields: rejected — out of scope (settings.py/listener.py frozen) and it would hide, not fix, the window's data loss.

RISK / BLAST RADIUS
- `len(CTkSwitch) == 3` is pinned in test_window_responsiveness.py:661,693, test_window_polish.py:147, test_window_switch_ring.py:200-202; those windows use an UNLOADED controller (no cards), so a card switch is safe — but the switch must live on cards only, never in a header/settings card.
- Any card-row renumbering breaks the apps/warn grid pins (test_app_filter_ui.py:155,191-199) and their CTk `pady` scaling — hence badges at row 4.
- The card switch must be `widgets.Switch` (the `switch_height == 2*corner_radius` assert raises at build otherwise) and allow 3:1 contrast on SURFACE in both themes (already the measured ui_theme values).
- Must NOT change: settings.py / listener.py / controller.py / the apply+restart contract; the editor card must never be rebuilt while typing (L64); a click must never turn into a second apply while one runs. Activity rendering needs no change (it ignores unknown keys; events carry `auto_refire`, not `refire`) — only a pin.

QUESTION FOR ARCHITECT
Acceptance 1 names `controller.set_command_enabled(...)`; on the Tk thread it blocks up to ~2 s while listening. May the switch reuse `_start_apply` + `dataclasses.replace` (identical save/restart/non-blocking behaviour, no duplicate apply path), or do you require the literal controller call on a worker thread with the `REQUEST_APPLIED` handshake?

## LESSONS PROPOSED
- The Commands card's row layout is pinned by tests: apps badge = card row 2, warn line = row 3, `pady` measured through `_apply_widget_scaling` (tests/test_app_filter_ui.py:149-199). New card rows must go at row 4 — the actions column is `rowspan=4` (window.py:1715).
- `settings.validate_silence_refire` checks the delay even when re-fire is OFF (measured `(False, "")` → "silence_delay_sec: must be a number of seconds"), so any UI that hides/disables the delay entry must still hand Save a parseable value.
```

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
The runner writes .forge/items/v3-21-commands-v33-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
