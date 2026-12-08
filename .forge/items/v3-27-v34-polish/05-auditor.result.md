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
