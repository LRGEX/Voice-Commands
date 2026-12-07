ITEM: v3-13 Pause/resume hotkey UI (Settings → General row + preserve pause_hotkey on all window applies)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I46 (locked): Settings → General card has a row to record, type, or clear the global pause/resume hotkey (blank = off), reusing the window's hotkey input pattern.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
`v3-12-pause-hotkey-core` added `global_hotkey.py`, `Settings.pause_hotkey`, `settings.validate_pause_hotkey()`, and `controller.py` registration/snapshot/editor_state support, but `window.py` has two gaps:
1. `window.py:2320 _start_apply()` rebuilds `settings.Settings(...)` field-by-field WITHOUT `pause_hotkey`, so any window apply (saving a command, changing mic, toggling theme or sound) silently resets `pause_hotkey` to `""` and unregisters it.
2. The Settings → General card has no UI control for the user to view, set, or clear `pause_hotkey`.

WANTED:
1. Preserve `pause_hotkey` on EVERY window apply (`window.py` `_start_apply`):
   - Pass `pause_hotkey=state["pause_hotkey"]` into `settings.Settings(...)` inside `_start_apply()` (L65) so saving commands, mic, theme, or sound never wipes `pause_hotkey`.
2. Settings → General card (`window.py`):
   - Add a **Pause / resume hotkey** row inside the General card (after Sound on trigger or Appearance, with a divider `_setting_rule`):
     - Title `"Pause hotkey"`, subtitle `"Toggle listening from anywhere (empty = off)"`.
     - Compact input control on the row: a `CTkEntry` (`self.pause_hotkey_entry`, bound to `self.pause_hotkey_var`) or clickable recorder + `"Save"` (`self.pause_hotkey_save_button`) + `"Clear"` (`self.pause_hotkey_clear_button`) buttons, plus a message label (`self.pause_hotkey_message_label`) below the row.
     - Keep it simple and rock-solid: support typing (e.g. `ctrl+alt+p`, `f9`) AND optional one-click key capture (window-only Tk key event, no global hook) OR a clean `CTkEntry` + Save + Clear with live validation via `settings.validate_pause_hotkey()`.
     - Validate via `settings.validate_pause_hotkey()` before saving: invalid input shows the error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and does NOT save; valid input (or `""` via Clear) saves via `_start_apply` (`closes_form=False`, passing `dict(state, pause_hotkey=wanted)`), which updates the global hotkey WITHOUT restarting the Vosk listener.
     - Populate `pause_hotkey_var` from `editor_state()["pause_hotkey"]` (the saved value); if registration failed (error present in `snapshot()["errors"]` while `snapshot()["pause_hotkey"] == ""` and saved value is non-empty), surface the registration error on `self.pause_hotkey_message_label` (or existing error banner) so the user knows why it is not active.
   - Use existing `ui_theme` tokens; keep theme switching fast and clean.

SCOPE: `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `settings.validate_pause_hotkey` + injected `hotkey_factory` / `conftest.py` `no_real_hotkey` guard; no visible window, no real OS hotkeys, no mic, no real keys):
- **REGRESSION**: when `settings.json` has `pause_hotkey="ctrl+alt+p"`, toggling `sound_on_trigger` (or theme/command) in the window and applying preserves `pause_hotkey="ctrl+alt+p"` in `settings.json` (fails pre-fix: `_start_apply` resets it to `""`).
- Settings tab displays saved `pause_hotkey` in `pause_hotkey_var`.
- Saving a valid `pause_hotkey` (e.g. `"ctrl+alt+p"` or `"f9"`) persists to `settings.json`, registers via the controller's hotkey factory, and does NOT restart the listener.
- Clicking Clear sets `pause_hotkey` to `""`, persists it, and unregisters the hotkey.
- Invalid input (e.g. bare `"p"` or `"ctrl+bogus"`) shows an error on `pause_hotkey_message_label` and does NOT overwrite `settings.json`.
- Existing `tests/test_settings_tab.py` stays green.

OUT OF SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER call real `RegisterHotKey` in tests (use injected factory / autouse guard); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.
