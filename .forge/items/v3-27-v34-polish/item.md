TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I60 (locked)
SYMPTOM: Four user-reported polish items during `v3.4.CP`:
1. The app only checks GitHub Releases once at startup; a long-running tray instance never checks periodically to surface the Activity update banner when a new release is published.
2. In Settings → GENERAL → Pause hotkey, `"Toggle listening from anywhere (empty = off)"` is horizontally clipped (`(empty = o`) next to the recorder box, and `"Type it instead"` drifts awkwardly to the right under Clear instead of aligning cleanly beneath the recorder box.
3. At the bottom of the Commands tab, `"Say the phrase exactly. Anything else, in any language, is ignored."` (`COMMANDS_FOOTER`) floats alone in empty space and is unneeded.
4. Toggling a single command's ON/OFF switch destroys and rebuilds all command cards on the Commands tab (visible full-page refresh/flash) because `enabled` is inside `_editor_key` and `_finish_apply` sets `self._editor_key = None`.
REPRO:
1. Inspect `controller.py` / `app.py`: there is no periodic update-check loop (`vcv-update-timer` / interval check).
2. Open Settings → GENERAL at default window width: `PAUSE_SUBTITLE` clips before `(empty = off)` and `pause_type_instead_button` spans columns 1–3 aligned right (`sticky="e"`).
3. Open the Commands tab: `COMMANDS_FOOTER` label is rendered at the bottom.
4. Toggle one command's ON/OFF switch on the Commands tab: `_rebuild_command_cards` destroys every card frame and constructs new card widgets instead of updating that card in place.
SCOPE: controller.py, app.py, window.py, tests/test_v34_polish.py (new), tests/test_settings_tab.py (if `PAUSE_SUBTITLE` text assertion updates), tests/test_commands_v33_ui.py / tests/test_window.py (only if a `COMMANDS_FOOTER` or rebuild assertion needs updating). Do NOT touch updater.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Periodic background update check (`controller.py`, `app.py`):
   - Add `UPDATE_CHECK_INTERVAL = 6 * 3600` (6 hours) and injectable `update_check_interval=UPDATE_CHECK_INTERVAL` on `AppController.__init__` (tests pass a small interval + `threading.Event` barriers — never fixed sleeps).
   - Add `controller.start_update_polling(interval=None)`: spawns at most ONE daemon thread (`vcv-update-poll`) that waits `interval` seconds on a cancel `threading.Event` (never blocking shutdown!), then calls `self.check_for_update(silent=True)` while not closed (skipping cleanly if a check/download/install is already in flight or if an update is already `"available"`).
   - `controller.exit()` sets the poll cancel event and joins `vcv-update-poll` (bounded by `JOIN_TIMEOUT`) so no thread leaks on exit.
   - `app.py`: calls `controller.start_update_polling()` after startup (never in `--self-test` or `--quit`, and keep `tests/test_app.py` / `tests/test_quit.py` safe with no real network hits).
   - When a periodic check finds a newer release, `snapshot()["update"]["status"]` becomes `"available"` and `window.py` automatically surfaces the Activity tab update banner (already wired in `v3-26`).
2. Pause hotkey row layout fix (`window.py`):
   - Shorten `PAUSE_SUBTITLE` to `"Toggle listening globally"` (unclipped at default window width, zero truncation).
   - Align `pause_type_instead_button` cleanly directly under the recorder / entry widget (`column=1`, `sticky="w"` or centered under `column=1`, NOT spanning across `Save`/`Clear` with `sticky="e"`).
3. Remove Commands tab bottom hint (`window.py`):
   - Remove the `COMMANDS_FOOTER` label (`"Say the phrase exactly. Anything else, in any language, is ignored."`) from the Commands tab so nothing floats at the bottom.
4. In-place command ON/OFF toggle (`window.py`):
   - Toggling a single command's ON/OFF switch MUST NOT destroy or recreate existing command card widgets (`entry["card"]` widget identities stay identical before and after the toggle!).
   - Exclude `enabled` from the structural rebuild key `_editor_key` (and when a command toggle completes via `_finish_apply`, do NOT force `self._editor_key = None` if only `enabled` changed!).
   - Instead, update each card's enabled presentation **in place** (`_sync_command_card_enabled` / in `_paint_editor` when the structural key matches): update phrase label color (`ui_theme.TEXT` vs `ui_theme.MUTED`), `"Off"` status label visibility (`grid()`/`grid_remove()`), and switch state (`select()`/`deselect()`, guarded by `.get()` so no redundant redraw).
   - Still rebuild cards normally when commands are added, deleted, edited (phrase/action/apps/aliases/refire changed), or imported.
5. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v34_polish.py`:
     - Test periodic update polling with an injected `update_checker` + small `update_check_interval` + `threading.Event` barriers: verifies it polls more than once while up-to-date, transitions to `"available"` when a release appears, and `exit()` cancels & joins `vcv-update-poll` cleanly with zero leaked threads.
     - Using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`:
       - Assert `PAUSE_SUBTITLE == "Toggle listening globally"` and `pause_type_instead_button` is placed in `column=1` (directly under the recorder/entry).
       - Assert no widget on the Commands tab displays `"Say the phrase exactly"`.
       - Toggle a command's ON/OFF switch and assert `entry["card"]` widget objects are IDENTICAL (`is`) before and after the toggle (zero card rebuild!), while the phrase color, `"Off"` label, and saved `settings.json` `enabled` value all update properly.
   - Never hit the real network, open real microphones/dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v34_polish.py` includes a `V327_REG` test that toggles a command's ON/OFF switch on the Commands tab and asserts the card frame widget identity (`entry["card"]`) is UNCHANGED (`is`) after the apply completes (fails pre-fix because `_editor_key` includes `enabled` and `_finish_apply` sets `_editor_key = None`, destroying and rebuilding every card), AND verifies periodic update polling fires and cancels cleanly on `exit()`, AND verifies `COMMANDS_FOOTER` is absent from the Commands tab.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG`
