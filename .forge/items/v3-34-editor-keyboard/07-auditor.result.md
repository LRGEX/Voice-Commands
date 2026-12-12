## Audit — v3-34-editor-keyboard (df59e2c → 6ea147a)

**Q1 — Does it fix the item?** The three defects are genuinely addressed, but the change **breaks the project's own test suite**.

Claim-by-claim, verified in the code (not the message):
- F4: `window.py:2620-2632` builds the disclosure (`MORE_OPTIONS_*`, summary label, `more_frame` at grid row 13), the advanced controls are re-parented into `more` (`window.py:2640-2768`), Cancel/Save stay at card row 14 → visible order phrase → action → More options → Cancel/Save. State is on the window (`window.py:704-708`), not nulled in the rebuild path (`window.py:2117-2120`), set in `_open_form` (`window.py:3339`) and reset in `_close_form` (`window.py:3360`). Hidden-field error opens it via the real error strings + `_stored_confidence_note` (`window.py:3266-3274`), never label text — matches gate-1 note 3. Grid/`grid_remove` only (L64).
- F5: `widgets.FocusRings` (`widgets.py:565-697`) installs one root `<FocusIn>/<FocusOut>` pair, registers inner Tk targets (`_entry`/`_text_label`/`_canvas`, `focus_target` at `widgets.py:558-577`), paints `border_width=2` + `ACCENT` and restores the captured baseline; OptionMenus get a carrier frame (`window.py:3712-3725`); rebuilt tab segments re-register through `SelectedTextSegmented._create_button` (`widgets.py:423-429`), which matches the installed `ctk_segmented_button.py:167` signature. Recorders get `takefocus=1` and Space/Enter arming on the frame's own tag (`window.py:3727-3762`), returning `None` while armed so the key stays recordable — gate-1 note 5 obeyed.
- F23: accelerators bound on the root only while `_visible`, unbound while either recorder is armed and on both `close()` (`window.py:969-970`) and the body `<Destroy>` (`window.py:3846-3859`) — note 4 obeyed; Enter-to-save on all ten entries (`window.py:2801-2809`). No global hook; `global_hotkey`/`listener`/`controller`/`settings`/`icons.py`/`ui_theme` untouched.

**Test commands + results**
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **9 passed** (55 s)
- `py -3 -m pytest -q tests/test_suite_hygiene.py` → **1 failed**
- `py -3 -m pytest -q` (the item's TEST-CMD) → **1 failed, 632 passed, 2 skipped** (901 s)
  - `tests/test_suite_hygiene.py::test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root`: `these test modules build their own Tk root … ['test_v36_editor_keyboard.py']`

**Test-quality note** — Fail-before (`06-failbefore.result.md`) is sound: the REG test fails pre-fix on a plain assertion ("the More options disclosure is not built yet", not a load error), and 8/9 new tests fail pre-fix on feature assertions too. Level B (real `StatusWindow` on a mapped 1×1 root via `app_helpers.make_window`) is justified — Tk only delivers `KeyPress`/`FocusIn` to a mapped toplevel — so no level-A proof exists for these events; not a finding. Fakes (`FakeHotkey`, `SilentPlayer`) model the real seams (start→`(True, None)`), not accept-anything.

**Q2 — findings**
- **blocker** `tests/test_suite_hygiene.py:17-23` `MAPPED_ROOT_MODULES` still lists only the three recorder modules; the new module calls `app_helpers.tk_root()` (`tests/test_v36_editor_keyboard.py:46`) and was not added, so the suite's static guard fails. This is gate-1 note 7 ("reuse `shared_root` … (L68)") not followed, and it is the only full-suite failure — the builder's narrow radius (new file only) never runs that guard. Fix: register the module in the allow-list with its justification (the docstring's "three recorder modules" line needs updating too) or drive the mapped root from `shared_root`.
- minor `widgets.py:601-603`: `_targets` is never pruned; every editor rebuild adds entries for destroyed widgets (identity check keeps it correct, only growth).
- minor `window.py:161-163`: `MORE_DEFAULT_COOLDOWN`/`MORE_DEFAULT_SILENCE_DELAY` duplicate the literals in `add_command_clicked` (`window.py:3385-3390`) — one edit away from drift.
- No weakened/deleted tests, no deps, no protection violations; all 632 other tests (incl. layout/switch-ring/recorder suites) pass with the OptionMenu carriers and the `aliases_entry`/`silence_delay_entry` disable change.

## LESSONS PROPOSED
- A new test module that builds its own mapped root must be added to `tests/test_suite_hygiene.py::MAPPED_ROOT_MODULES` in the same change; running only the new file never executes that guard (this item: 9 passed narrow, 1 failed full suite).

VERDICT: REJECT: the item's TEST-CMD fails — new tests/test_v36_editor_keyboard.py builds its own CTk root and is missing from MAPPED_ROOT_MODULES (test_V3_18_SUITE_REG; full suite 1 failed / 632 passed)
