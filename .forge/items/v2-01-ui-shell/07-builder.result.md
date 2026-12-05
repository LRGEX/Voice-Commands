Full suite green and the tree is clean. Final report:

## What changed
- **`window.py`** — the shell now paints the approved palette instead of CTk defaults:
  - root `fg_color = ui_theme.WIN` (`ui-v2.html:12`); `.tabs` = SURFACE rail, SURFACE_3 selected, SURFACE/SURFACE_2 unselected/hover, MUTED text, `corner_radius = RADIUS` (10).
  - **M2**: `tabs.set(ACTIVITY_TAB)` right after build — a fresh `CTkSegmentedButton` has `_current_value == ""` (`ctk_segmented_button.py:60`), so no segment was highlighted.
  - header title `--text`, subtitle `.sub` 12 px `--muted` (**m1**), master switch the design's 44×24; footer `border-top` as a 1 px BORDER frame; `.seg` theme control + `.btn`/`.btn.ghost` (ACCENT/ACCENT_2/RADIUS_S) — every token group is now read.
  - **m4**: a theme pick that cannot be saved is put back to the stored theme with the reason in the new `theme_notice_label`; `_render_theme` reports a lost save instead of silently reverting.
- **`ui_theme.py`** — **m6**: `family()` no longer touches `tkinter._default_root` and no longer caches the fallback before a root exists (public `tkinter.font.families(root)`, uncached on `RuntimeError`).
- **`tests/conftest.py`** — **m3**: session fixture discards the per-process temp `.ico` (no `vcv-icon-*` folder after a run).
- **`tests/test_ui_shell.py`** — new tests + breathe test fix (below). `tests/test_tray.py` was already on the badge point `(size//2, size//8)` (Gate 1 note 3, previous round).

## Test radius
- `py -3 -m pytest -q` → **193 passed, 2 skipped** (86 s).
- `py -3 -m pytest -q tests/test_ui_shell.py` → 12 passed; `-k header` (REGRESSION-CMD) → 1 passed, exit 0.
- `py -3 -m pytest -q tests/test_window.py tests/test_commands_editor.py tests/test_mic_picker.py tests/test_tray.py tests/test_settings.py tests/test_packaging.py tests/test_autostart.py` → 130 passed.
- New tests and their pre-fix mode (all read back from real widgets, no mocks): `test_the_shell_paints_the_design_tokens` (pre-fix measured `selected_color ['#3B8ED0','#1F6AA5']`, radius 6, title `#DCE4EE` → assertion), `test_the_segmented_control_starts_on_the_activity_segment` (pre-fix `tabs.get() == ''` → assertion), `test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported` (`require_shell` → plain `pytest.fail`), `test_the_window_icon_is_written_once_and_its_temp_folder_is_discarded` (passes pre-fix: it pins existing `icons.py` behaviour), `test_the_font_family_is_not_frozen_before_a_root_exists` (pre-fix caches the fallback → assertion). Breathe test: `_breathe_size` reads replaced by `orb_core.cget("width")` plus a new `max(sizes) == CORE_SIZE`; no assertion weakened.
- Manual check (**m5**): `py -3 build_exe.py` → `dist\VoiceCommands\VoiceCommands.exe` **16:43** (post-change), PE `.rsrc` holds **6 RT_ICON + 1 RT_GROUP_ICON**, `--self-test --report` → `RESULT: ok` (12 modules), exit 0.

## Per-finding replies
- **M1** tokens never applied — fixed + pinned (`WIN`, `SURFACE`, `SURFACE_2/3`, `BORDER`, `TEXT`, `ACCENT`, `ACCENT_2`, `RADII`, `MUTED` all read and asserted).
- **M2** no initial segment — fixed (`tabs.set(ACTIVITY_TAB)`) + pinned.
- **m1** subtitle font — now `.sub` 12, asserted.
- **m2** breathe asserted bookkeeping — now asserts the widget (`cget("width")`).
- **m3** leaked temp `.ico` — conftest session teardown + a lifecycle test (one path, 6 sizes, discarded, second discard safe).
- **m4** unsaved theme silent — reason shown (`THEME_BROKEN_SETTINGS` / `THEME_SAVE_RUNNING` / `THEME_NOT_LOADED` / `THEME_NOT_SAVED`) and the live mode reverted; test proves the broken file is untouched.
- **m5** stale evidence — rebuilt, verified icon resources + self-test (`dist` is gitignored; no tracked artifact).
- **m6** private root + poisoned cache — fixed; subprocess test proves the family resolves after a root appears.

## DOCS FOR ARCHITECT (CLAUDE.md is forbidden to me)
- `window.py` sentence: “two tabs” → “three tabs (Activity / Commands / Settings) swapped by a CTkSegmentedButton, with a header (status orb, title/subtitle, master Listening switch) and a footer; the design tokens live in `ui_theme.py`”.

## LESSONS PROPOSED
- A design-token module must be pinned by measuring the real widgets (root `fg_color`, segmented `selected_color`/`corner_radius`, a label's `text_color`/font size): a correct token module coexists happily with a chrome painted entirely by CTk defaults.
- [runner] `REGRESSION-CMD` with one selector records the before-mode of ONE test only; the assignment's “each new test's pre-fix mode” then rests on the builder reasoning from measured pre-fix state — say so explicitly in the result.
- CTk 6.0.0: a fresh `CTkSegmentedButton` has `_current_value == ""`, and `.set()` without `from_button_callback` does not run the command — select the start value at build time and re-`set` after `configure(values=…)`.

REGRESSION: test_the_header_shows_the_state_and_the_switch_follows_it (V2_01_UI_SHELL_REG)
REGRESSION-CMD: py -3 -m pytest -q tests/test_ui_shell.py -k header
DONE 1a4952f
