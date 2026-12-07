# Gate 2 request — item v3-13-pause-hotkey-ui (2026-12-07T16:33:17.021Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

**Root cause** (verified at `window.py:2383-2391`): `_start_apply()` rebuilt `settings.Settings(...)` field-by-field and omitted `pause_hotkey`, so every apply wrote the `DEFAULT_PAUSE_HOTKEY=""` back. The diff adds `pause_hotkey=state["pause_hotkey"]` at `window.py:2390-2391`. All seven `_start_apply` call sites (`window.py:2112, 2134, 2579, 3456, 3493, 3583`) pass a `state` from `controller.editor_state()` (`controller.py:590-605`), which carries the saved `pause_hotkey`; `grep` found no other `settings.Settings(...)` builder outside tests/self_test. So the defect is removed on every apply path (commands save/delete, mic, theme, sound, pause row), not just the tested one.

**The row** (`window.py:1163-1200`) exists inside the General card with a `_setting_rule` divider, `pause_hotkey_entry` bound to `pause_hotkey_var`, Save/Clear buttons and a message label, using `ui_theme` tokens. Save/Clear (`window.py:3542-3587`) validate with the REAL `settings.validate_pause_hotkey` before any write, apply `ensure_settings_ready()` + the same broken-file/apply-running/not-loaded guards as the sound switch, and go through `_start_apply(..., closes_form=False)` with `dict(state, pause_hotkey=wanted)`, so the listener is not restarted (`controller._restart_fields` excludes it, `controller.py:670-679`). Registration failure is surfaced from `snapshot()["errors"]`/`snapshot()["pause_hotkey"]` (`window.py:3607-3619`), matching the item. Clear sets the var explicitly so focus cannot leave the old text (`window.py:3581`).

**Tests run**
- `py -3 -m pytest -q -rf tests/test_pause_hotkey_ui.py tests/test_settings_tab.py` → **16 passed** (21.9 s).
- `py -3 -m pytest -q -rf tests/test_pause_hotkey.py tests/test_ui_shell.py tests/test_window.py tests/test_window_responsiveness.py` → first run **2 failed / 83 passed** (`test_the_shell_paints_the_design_tokens` TclError, `test_the_exit_request_ends_every_thread_and_destroys_the_root`); both pass individually, and the identical group re-run gave **85 passed**. Unrelated suite-order/load flakes, not the diff.
- Full suite `py -3 -m pytest -q -rf` → **426 passed, 2 skipped** in 363 s (matches the builder’s count).

**Fail-before** (`04-failbefore.result.md`): the REG (`ITEM13_REG`) fails at `tests/test_pause_hotkey_ui.py:138` on `assert '' == 'ctrl+alt+p'` after a sound toggle — the exact defect, not a missing-attribute tautology (it asserts on settings.json, a pre-existing observable, before the fix). The `NEW-TESTS-CMD` pre-fix run fails all six for the right reasons (REG by assertion, the five row tests by "the pause hotkey row is not built yet").

**Test quality**: the fake `hotkey_factory` calls the REAL `global_hotkey.parse_pause_hotkey` before returning, so it is not an accept-anything fake; `tests/conftest.py:no_real_hotkey` patches `Win32Backend.register`; validation uses the real `settings.validate_pause_hotkey`; roots are withdrawn; no mic, no real keys. Every added test matches its purpose.

## Q2 — Introduced problems? No blocker/major. Minors:
- `CLAUDE.md:17` still enumerates the General card without the Pause hotkey row; the builder reported "DOCS FOR ARCHITECT: none" — the sentence is now incomplete (architect-owned file, so a doc note, not a builder edit). Same for `_render_settings`' docstring (`window.py:1435-1441`), which still says "the sound switch and the About card".
- No per-keystroke validation ("live validation" wording): validation runs on Save/Clear only. The item's binding instruction ("validate before saving") is met.
- A failed APPLY after Clear/Save leaves the entry showing the typed value with a "not saved" message (unlike the sound switch, which reverts). Rare (file-write failure) and explained on the row; `window.py:3600-3607`.
- A concurrent listener start could momentarily render `PAUSE_NOT_ACTIVE` for one drain while `_apply_hotkey` has cleared `self._hotkey` (`controller.py:456-469`); it self-clears on the next drain.
- Test gaps (not defects): no drain between invalid input and the assertion, so the "an input error survives a repaint" behaviour of `window.py:3609-3610` is not pinned; the Clear-while-focused edge (Gate 1 note) is coded (`window.py:3581`) but untested.

## LESSONS PROPOSED
- A new Settings row should be added to the `window.py` `_render_settings` docstring and the CLAUDE.md Settings-tab inventory in the same change; this item left both enumerations stale.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 76d653e

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 364044 ms)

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
The runner writes .forge/items/v3-13-pause-hotkey-ui/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
