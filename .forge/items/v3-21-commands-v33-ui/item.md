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
