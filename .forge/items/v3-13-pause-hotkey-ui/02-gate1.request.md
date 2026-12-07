# Gate 1 request — item v3-13-pause-hotkey-ui (2026-12-07T16:00:33.665Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-13-pause-hotkey-ui / Tier 1 / KIND: code

SYMPTOM
Reproduced (script in %TEMP%, hidden root, injected hotkey_factory, repo untouched):
`py -3 %TEMP%/v3-13-repro.py` → exit 0, output:
  loaded pause_hotkey: 'ctrl+alt+p' registered: 'ctrl+alt+p'
  on disk after apply:            <- ""
  editor_state after apply: ''
  snapshot after apply: ''
(a `_start_apply(..., dict(state, sound_on_trigger=True), closes_form=False)` = the
sound-switch path). Gap 2: `grep -c pause_hotkey window.py` → 0 (no UI control exists).
Baseline green: `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_pause_hotkey.py`
→ 46 passed in 14.53s.

ROOT CAUSE
MEASURED — window.py:2320-2327 `_start_apply` rebuilds the dataclass field-by-field and
never passes `pause_hotkey`, so `settings.Settings.pause_hotkey` falls back to
`DEFAULT_PAUSE_HOTKEY` (settings.py:65 → ""), settings.save writes "", and
`controller.apply_settings` → `_apply_hotkey(new_settings)` (controller.py:739) unregisters.
Every apply is affected: `_start_apply` call sites window.py:2049 (delete), 2071 (form save),
2515 (mic), 3392 (theme), 3429 (sound).
MEASURED — all five pass `state = self.controller.editor_state()`, and editor_state always
carries the key (controller.py:590-606, both None and loaded config), so
`state["pause_hotkey"]` is safe to use (no KeyError).
MEASURED — registration failure state the UI must surface already exists: with a factory whose
`start()` returns False, `editor_state()["pause_hotkey"]=="ctrl+alt+p"` while
`snapshot()["pause_hotkey"]==""` and `snapshot()["errors"]` holds
"could not register pause hotkey 'ctrl+alt+p' (it may be in use by another program)".
MEASURED — window.py never reads `snapshot()["errors"]` (grep: 0 hits; `_banner_specs`
window.py:2934-2952 only builds state-error/mic/warnings), so today a refused hotkey is
invisible in the whole UI.
MEASURED — settings.validate_pause_hotkey returns the parser's own text:
'p' → "key 'p' needs a modifier (ctrl, alt, shift or win)"; 'ctrl+bogus' → "unknown token
'bogus' in 'ctrl+bogus' (use ctrl, alt, shift, win or a key name)".

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1. window.py:2320 `_start_apply`: add `pause_hotkey=state["pause_hotkey"]` to
   `settings.Settings(...)` — one line, fixes all five call sites.
2. Constants near window.py:305-330: `PAUSE_TITLE = "Pause hotkey"`,
   `PAUSE_SUBTITLE = "Toggle listening from anywhere (empty = off)"`, `PAUSE_SAVE`,
   `PAUSE_CLEAR`, and the three "not saved" reasons mirroring `SOUND_NOT_SAVED` /
   `SOUND_BROKEN_SETTINGS` / `SOUND_SAVE_RUNNING`.
3. General card (`_build_settings`, window.py:1112-1137, appended after Appearance so rows
   1-8 stay put): `_setting_rule(general, 9)`; `row = self._setting_row(general, 10,
   PAUSE_TITLE, PAUSE_SUBTITLE, key="pause_hotkey")`; inside `row` a `ctk.CTkEntry`
   (`self.pause_hotkey_entry`, textvariable `self.pause_hotkey_var`, width ~110, column 1),
   `self.pause_hotkey_save_button` (PAUSE_SAVE) and `self.pause_hotkey_clear_button`
   (PAUSE_CLEAR, transparent style like `mic_refresh_button`) at columns 2/3;
   `self.pause_hotkey_message_label` at row 11 (`pady=(0,12)`, MUTED default). Drop the theme
   notice's bottom pad (row 8) to `(0,4)` so the new rule matches rows 3/6. Build once —
   no per-drain widget creation (theme switch stays cheap).
4. Handlers: `_on_pause_hotkey_save()` — `wanted = self.pause_hotkey_var.get().strip()`;
   `problem = settings.validate_pause_hotkey(wanted)`; if problem → set the message label to
   it with `text_color=ui_theme.BAD` and RETURN (no save, file untouched). Else reset the
   label colour to MUTED, run the `_on_sound_switch` guards (state["errors"] → broken file,
   `apply_running`, no commands), then
   `self._start_apply(list(state["commands"]), dict(state, pause_hotkey=wanted), closes_form=False)`
   and record `self._pause_hotkey_requested` like `_sound_requested`.
   `_on_pause_hotkey_clear()` reuses the same path with `wanted=""` (clearing must persist ""
   and unregister: covered by tests/test_pause_hotkey.py:341-366).
5. `_render_settings` (window.py:1373-1382): add `_render_pause_hotkey(state)` — show the
   saved value in `pause_hotkey_var` (only when it changed, never while the entry has focus),
   revert a lost save via `_pause_hotkey_requested` with PAUSE_NOT_SAVED, and surface a
   registration error: if `state["pause_hotkey"]` and
   `self.controller.snapshot()["pause_hotkey"] != state["pause_hotkey"]`, show the matching
   `snapshot()["errors"]` line (or a fixed sentence) on `pause_hotkey_message_label` in
   `ui_theme.BAD`; reconfigure only on a text change.
REGRESSION: `test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG` in
  `tests/test_pause_hotkey_ui.py` (`py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py`):
  settings.json with `pause_hotkey="ctrl+alt+p"`, real window + injected `hotkey_factory`,
  flip `sound_switch`, drain until the apply finishes, assert
  `written(path)["pause_hotkey"] == "ctrl+alt+p"` and both
  `editor_state()`/`snapshot()["pause_hotkey"] == "ctrl+alt+p"` (PRE-EXISTING observables, per
  L62 — never a new-attribute assert). Fails today with "" (measured above).
Same file: saved value shown in the var; save "f9" → file + fake factory record +
listener-start count unchanged; Clear → file "" + `stop()` on the fake; throwaway invalid
input "p"/"ctrl+bogus" → message text non-empty and `text_color == ui_theme.BAD`, file bytes
unchanged; refused registration (factory `start_ok=False`) → error text on the message label.
Must stay green: tests/test_settings_tab.py (see question), tests/test_pause_hotkey.py,
tests/test_window.py, tests/test_controller.py, tests/test_sound.py,
tests/test_mic_picker.py, tests/test_commands_editor.py; full suite once at the end
(`py -3 -m pytest -q -rf`). NOTE: tests/test_settings_tab.py:24-29 `SETTINGS_API` and
:106-111 the exact `titles`/`subtitles` dicts must gain the new widget names and the
`"pause_hotkey"` row — both live in the same file, so it is an in-scope edit, not a
regression.

ALTERNATIVES CONSIDERED
- Recorder-style control (clickable field + Tk `<KeyPress>`, reusing `widgets.hotkey_from_event`
  as the Commands recorder does at window.py:2080-2185) for one-click capture: rejected as the
  primary fix because that recorder arms `root.bind("<KeyPress>")` window-wide with its own
  arm/cancel/hint state and a Clear link; a focused entry + Save + Clear is the smallest
  complete fix (the item explicitly allows it) and adds no new key-event surface. Good follow-up.
- Fix in `controller.apply_settings` by merging omitted fields from `self.settings`: rejected —
  controller.py is out of SCOPE, and a silent merge hides the window's dropped field (the same
  class of bug would survive the next new Settings field, contradicting L65).

RISK / BLAST RADIUS
Behaviour that changes: settings.json keeps `pause_hotkey` across every window apply (that is
the point); a save/clear now also re-registers the hotkey through the controller (no listener
restart — `_restart_fields` controller.py:670-679 excludes it, measured by
tests/test_pause_hotkey.py:302). A new General row shifts nothing else (appended rows 9-11).
Must NOT change: the exact theme/sound/mic/commands save semantics and their guard messages,
`_restart_fields`, the listener start/stop count on a pause-hotkey-only change, the ABOUT rows,
and `settings.Settings` defaults/field order. The new entry is main-thread only (Tk), the entry
never triggers a key capture, and no save path may run while `apply_running`.

QUESTION FOR ARCHITECT
tests/test_settings_tab.py:106-111 pins the General card's `setting_rows` to an EXACT dict of
three keys (autostart/sound/appearance); adding the new row makes that assertion fail unless
the builder extends it (and `SETTINGS_API` at :24-29). Confirm the builder may edit those two
spots in tests/test_settings_tab.py, i.e. "stays green" means "still passes after the
in-scope update", not "unmodified".

## LESSONS PROPOSED
- `window.py` reads `snapshot()` only for state/history/warnings: `snapshot()["errors"]` is
  never consulted (`_banner_specs`, window.py:2934-2952), so a refused global-hotkey
  registration is invisible in the whole UI — a new Settings row has to surface it itself.
- `settings.validate_pause_hotkey` returns the parser's own sentence ("key 'p' needs a
  modifier …"), so a UI can print it verbatim; no separate wording table is needed.
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-13-pause-hotkey-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
