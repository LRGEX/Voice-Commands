**v3-11 builder report**

**What changed** (commit `4098f16`, 2 files, tree clean outside `.forge/`):
- `window.py` — root cause `window.py:1697-1700` (pre-fix `_form_command` built `settings.Command` without `apps=`, so one Edit+Save rewiped the filter to `[]`). Fix: `apps_var` + trace in `_build_editor`; `_parsed_apps()` (split/strip/drop empties, invalid+duplicate tokens kept so `settings.validate_command`/`validate_apps` name them) passed through `_form_command`; `"apps"` key + help line `"Empty = any app (e.g. Wow.exe)"` in `_update_form`; card badge `"Only in: A, B"` at row 2 (warn shifts to row 3, `actions` rowspan 4, **no widget** for `apps=()`); editor field rows 17-21 (`apps_head` label + `pick_app_button`, `apps_entry`, hidden `app_picker_frame`, notice label, `apps_problem_label`), buttons/message renumbered 22/23; constructor seam `list_running_apps` → `foreground_app.running_app_names`; `pick_app_clicked`/`pick_app`/`_set_picker_notice` (inline button panel, never `tk_popup`; empty or raising probe → muted "No running apps found", never raises); picker reset in `_render_editor`/`_close_form`; `apps_entry`+`pick_app_button` disabled while the recorder is armed. New tokens `APPS_*`, `NO_RUNNING_APPS` in the existing constants block.
- `tests/test_app_filter_ui.py` — 8 tests (REG + badge present/absent + skipped-coexistence + live validation/save/restart + picker append/dedupe + empty-list notice + recorder-disable), all through pre-existing helpers with `pytest.fail` guards (L18), injected `list_running_apps` seam, `pady` pins DPI-safe via `_apply_widget_scaling`.

**Test radius**
- Fail-before (my own pre-fix check; runner owns the official evidence): REG test failed by assertion at `tests/test_app_filter_ui.py:122` → `assert [] == ['Wow.exe']` (the wipe), no load-error text.
- `py -3 -m pytest -q -rf tests/test_app_filter_ui.py` → **8 passed** (post-fix); REG alone → 1 passed, exit 0.
- Radius `py -3 -m pytest -q -rf tests/test_commands_cards.py tests/test_commands_editor.py tests/test_commands_recorder.py tests/test_app_filter.py` → **73 passed**.
- Full suite ONCE after the fix: `py -3 -m pytest -q -rf` → **384 passed, 2 skipped** (both `VCV_BUILD_TEST`-gated, pre-existing), 279.8 s. No typecheck config exists in the project.

**DOCS FOR ARCHITECT** (I never edit `CLAUDE.md`): extend the `window.py` bullet in the Files section — Commands tab inline editor now also has the v3-11 app-filter field ("Only in apps" entry + "Pick running app" inline panel; card badge "Only in: …"; empty = any app).

## LESSONS PROPOSED
- CTk scales `pady`/`padx` at `grid()` time (`_apply_argument_scaling`, scaling_base_class.py:65): a `grid_info()["pady"]` pin must be `widget._apply_widget_scaling(n)`, never the literal — measured `(0,10)` → `(0,12)` at 125 % DPI.
- `grid_remove()` then plain `grid()` restores the remembered options and `grid_info()` returns `{}` in between — the safe hide/show pair for an inline panel (no row renumbering for rows below it).

REGRESSION: test_edit_and_save_keeps_apps_APPFILTER_UI_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_app_filter_ui.py -k APPFILTER_UI_REG
NEW-TESTS-CMD: py -3 -m pytest -q -rf tests/test_app_filter_ui.py
DONE 4098f16
