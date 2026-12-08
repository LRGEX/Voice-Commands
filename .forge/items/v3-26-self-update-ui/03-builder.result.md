Implemented the Settings **UPDATES** card and Activity update banner.

**Changed**
- `window.py`
  - New build-once **UPDATES** card between **BACKUP** and **ABOUT** (`update_status_label`, `check_updates_button`, `install_update_button`, `update_progress_bar`, version label, source-build note).
  - `_render_update()` maps all seven statuses, uses the whole `update` dict as one cache key, and guards every per-widget `configure`/`grid`/`grid_remove`.
  - `check_updates_clicked()`, `install_update_clicked()`, `dismiss_update_clicked()` immediately repaint without waiting for a notify.
  - `drain()` polls only the update dict while checking/downloading/installing (never a full `_render()`).
  - Activity banner: available/downloading/installing spec, **Update** + **Dismiss**, progress-aware text, dismissal keyed by `latest_version`.
  - `teardown_for_update()` queues the existing `REQUEST_EXIT` and waits on `_teardown_done`; `_shutdown()` sets it in `finally`. No Tk call on `vcv-update-teardown`.
- `tests/test_settings_tab.py`, `tests/test_v33_polish.py`: updated the two Settings card-order pins to five cards.
- `tests/test_self_update_ui.py` (new): one module-scoped `StatusWindow` on `shared_root` with injected checker/downloader/launcher/install seams.

**Test radius**
- `py -3 -m pytest -q tests/test_self_update_ui.py` → 5 passed
- `py -3 -m pytest -q tests/test_settings_tab.py tests/test_v33_polish.py tests/test_activity.py tests/test_window.py tests/test_self_update_core.py` → 87 passed
- Full suite: `py -3 -m pytest -q` → 585 passed, 2 skipped (846 s)

**External API citation**: `CTkProgressBar.set()/get()` per installed CustomTkinter 6.0.0 at `%APPDATA%\Python\Python312\site-packages\customtkinter\windows\widgets\ctk_progressbar.py:232-262`.

DOCS FOR ARCHITECT: `CLAUDE.md` still lists only Mic/General/Backup/About; the UPDATES card sentence is left for you (item forbids editing it).

## LESSONS PROPOSED
- Inserting a Settings card still breaks both exact-order pins (`tests/test_settings_tab.py:104`, `tests/test_v33_polish.py:235`); budget both plus the `about` index in V324_REG.

REGRESSION: test_V326_REG_the_updates_card_and_banner_drive_a_clean_install
REGRESSION-CMD: py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG
DONE 130084a
