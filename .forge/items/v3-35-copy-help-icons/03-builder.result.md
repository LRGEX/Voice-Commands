## What changed

**`ui_icons.py` (new, L63 ×3)** — PIL line icons (24-unit viewBox, 1.8 stroke, 4× supersample + LANCZOS, round caps) for `pencil/trash/refresh/chevron_right/chevron_down/check/close`, cached per `(name, size, colour)`. `icons.py` untouched (I66). Registered in `self_test._check_imports` and `tests/test_packaging.py` `PRODUCT_MODULES` + `LOCAL_MODULES`.

**`window.py`** — one per-theme `_WindowImage` icon cache drawn at the widget-scaled pixel side; Edit/Delete/Test are labelled buttons with drawn icons (Delete hover = `BAD_TEXT` on label **and** icon, with a pointer-inside guard against CTk's per-part `<Enter>/<Leave>`); the actions row moved to the mockup's full-width row under the card content — **measured live** (off-screen mapped root): the old right column left the phrase 222 px ≈ 26 characters, the new row 405 px = the full 44-character limit; mic refresh is a drawn icon + tooltip; chevrons and banner ✓/✕ are drawn; meta `fires at 90%+` / `3 s cooldown` / `Only in X` / `Repeats after 3 s silence`; the 23 F25 constants are sentence case; `SOUND_SUBTITLE` names the chime; Commands lead line; About Help row + `Open on GitHub` through an injectable `open_url` seam (default `actions._open_default_browser`); header `Listening` label; a low-confidence Recent row shows `84% · needs 90%` and opens that command's editor (aliases matched, link/cursor removed for a deleted command); a failed Test paints under **its** card (`grid_remove()` when empty, cleared on the next Test).

**`widgets.py`** — `Tooltip` (500 ms, borderless Toplevel, theme colours, job cancelled and Toplevel destroyed on leave/click/`<Destroy>`/`<Unmap>`, never `focus_force`) + `pointer_inside()`.
**`controller.py`** — `action_test_message()` plain sentences, `error_log.log_exception("action test")` inside the `except`, `action_test_phrase`; the raw exception never reaches the window.

**Tests** — new `tests/test_v36_copy_icons.py` (3 tests); the 11 files that pinned old copy/behaviour updated (`90% min`, `Auto-refire:`, `Only in:`, `A short click`, lower-case messages, the More-options glyph text, the tab-notice Test error, the old row chip; `test_activity`'s chip test now loads settings, as the real app did when it produced that history).

## Test radius (all green, exit 0)
`tests/test_v36_copy_icons.py` 3 · `test_packaging` 2 · `test_commands_cards` 10 · `+commands_v33_ui/app_filter_ui/settings_tab/ui_shell/suite_hygiene` 45 · `mic_picker/import_export_settings/commands_editor` 60 · `activity/actions_ui/actions_core` 34 · `window/v36_editor_keyboard/v36_layout/v36_state_cues/v36_contrast/logo_mark/self_test` 75 pass +1 skip — **one pre-existing failure**: `test_logo_mark::test_a_minimised_window_has_no_timer` (`can't iconify ".": override-redirect flag is set`) when run after `test_v36_editor_keyboard`; reproduced identically in a temp worktree at `cdee020` (removed + `worktree prune`), so pre-existing, not this item. No typecheck configured.

## LESSONS PROPOSED
- A labelled three-button action column costs a 44-character phrase ~10 characters: measure a card with a mapped off-screen root (`grid_bbox` + `winfo_reqwidth`) before believing a column fits; the mockup's `.acts` row under the content is the fix.
- `CTkButton.bind()` reaches only its canvas + `_text_label`/`_image_label`, and fires once per part, so any hover/tooltip needs a pointer-inside check or it flickers.
- [runner] `test_v36_editor_keyboard` + `test_logo_mark` in one run fail on `overrideredirect` (`map_root` saves an already-true flag from the shared root) at every commit — an inter-module ordering flake, not an item defect.

REGRESSION: test_V335_REG_copy_icons_help_and_local_test_error
REGRESSION-CMD: py -3 -m pytest -q tests/test_v36_copy_icons.py::test_V335_REG_copy_icons_help_and_local_test_error
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v36_copy_icons.py
DONE df623fd
