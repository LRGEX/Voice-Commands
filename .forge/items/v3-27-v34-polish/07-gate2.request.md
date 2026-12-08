# Gate 2 request — item v3-27-v34-polish (2026-12-08T19:21:08.374Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely?

**Claim 1 — periodic update polling: PASS.** Root cause (no timer loop after the single startup `check_for_update`) is removed at `app.py:136` (`controller.start_update_polling()` after `window.start`/startup check, unreachable from `--self-test`/`--quit`, which return earlier at `app.py:54-71`). Controller: `UPDATE_CHECK_INTERVAL = 6*3600` + injectable `update_check_interval` (`controller.py:55-56,130,237-239`); one guarded daemon thread `vcv-update-poll` (`controller.py:579-611`) that waits on a cancel `Event` (not a sleep), skips while `_update_busy_locked()`/`"available"`/closed; `exit()` sets the poll cancel inside `_update_lock` beside `_update_cancel` before joining dispatcher/update threads and joins the poll last with `JOIN_TIMEOUT`, skipping self (`controller.py:753-773`). Race check: `_closed` is set before the `_update_lock` block, so a poll waking late cannot spawn a fresh `vcv-update`; a check already spawned is captured under the lock and joined.

**Claim 2 — pause row: PASS.** `PAUSE_SUBTITLE = "Toggle listening globally"` (`window.py:399`); `pause_type_instead_button.grid(row=2, column=1, sticky="w", padx=(12,0))` (`window.py:1394-1395`) puts it in the recorder's column instead of `columnspan=3, sticky="e"`. The old ~280 px subtitle in a ~194 px column was the clip; the new ~130 px text fits inside the 480 px window (control columns ≈ 230 px).

**Claim 3 — footer: PASS.** `COMMANDS_FOOTER` constant and its label gone (`window.py:228, 1153`); no remaining reference (`grep` clean, only the new test string).

**Claim 4 — in-place toggle: PASS.** `enabled` is masked out of the structural key via `dataclasses.replace(command, enabled=True)` (`window.py:1880-1884`); `_finish_apply` keeps the key when `enabled_only` (`window.py:3697-3713`); `command_switch_clicked` passes `enabled_only=True` (`window.py:2197`); the matched-key path repaints in place via `_render_command_switches` → `_sync_command_card_enabled` (`window.py:1887-1889, 2126-2172`) which updates phrase colour, `"Off"` label `grid()/grid_remove()` and the switch, guarded by `winfo_exists()`/`.get()`. Add/delete/form edits/import still change the key (phrase/action/apps/aliases/refire and `form_open`/`editing_index` all remain), so rebuilds still happen there. No sibling `enabled` mutation path exists (`grep`: only the form's preserved `_editing_enabled`, whose save also closes the form → key changes).

## Tests run
- `py -3 -m pytest -q tests/test_v34_polish.py -k V327_REG` → **3 passed** (repeated 3×, stable: 3 passed each).
- `py -3 -m pytest -q tests/test_settings_tab.py tests/test_commands_v33_ui.py tests/test_window.py tests/test_app.py tests/test_quit.py` → **42 passed**.
- Fail-before file read: before `ad439f6b` the same command fails all 3 tests (card-identity `assert False` in the toggle test, plus the two guards); after `c38eb64` 3 passed. The toggle REG fails on the real pre-existing observable (`entry["card"] is` identity), not a new attribute.

**Test quality.** The update checker fake returns the real `updater.UpdateInfo` contract, so it cannot "accept anything"; synchronization uses `threading.Event`/`wait_until`, no fixed sleeps. Poll test pins >1 check while up-to-date, the `"available"` transition, no further checks once available, and zero leaked `vcv-update-poll` after `exit()`. The poll test's pre-fix failure is the `hasattr`/`TypeError` guard — authorized by Gate 1 note 1 (deviation from L62 otherwise noted below). No test removed; `test_settings_tab` assertion updated to the new text.

## Q2 — Introduced issues
- **minor** — The subtitle test only pins the new string and the button column; it does not measure label width vs available column, so a future layout/font change that clips the shortened text would pass. (`window.py:399`, `tests/test_v34_polish.py:143`).
- **minor** — The app-level wiring (`app.py:136` calling `start_update_polling`) has no test; removing that one line restores the user's symptom while all new tests still pass (the item's test spec only demanded controller-level polling, so this is a coverage gap, not scope).
- No scope creep: the commit touches only the 5 scoped files; no protection violations, no new deps, no Windows-specific pitfalls, no weakened tests.

## LESSONS PROPOSED
- A REG whose only pre-fix failure is a missing NEW attribute/method (`hasattr` → `pytest.fail`) proves nothing about behaviour (L62); it is acceptable only when the Gate 1 decision explicitly authorizes it, as here.
- UI-layout fixes should pin the geometry the defect was (label `winfo_reqwidth` vs its cell width), else a text shortening is pinned but the clipping guarantee is not.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE c38eb64

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 857465 ms)

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-27-v34-polish/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
