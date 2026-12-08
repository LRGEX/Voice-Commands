## AUDIT — v3-26-self-update-ui (130084a)

**Q1 — does it fix the item? PASS.**
Verified the defect in the pre-fix code: `window.py` built Settings cards only MICROPHONE/GENERAL/BACKUP/ABOUT (`_settings_card` calls at 1238/1276/1411/1490) and `_banner_specs` had no update source, so neither tab read `snapshot["update"]`. Post-fix:

1. UPDATES card between BACKUP and ABOUT (`window.py:1446`, ABOUT at `1490`), with `update_version_label`, status label, note, `update_progress_bar` (`1463`), `check_updates_button` (`1470`), `install_update_button` (`1478`). Every required status string maps correctly in `_render_update` (`1759-1836`); `error` uses `message` + `BAD`; `available` + `can_install=False` shows `UPDATE_SOURCE_NOTE` and hides Update; all `configure` calls are value-guarded; bar `set()` is guarded and `progress is None` → 0.0; visibility uses `grid()/grid_remove()` only.
2. Activity banner: `_banner_specs` (`4254`) emits an `"ok"` spec for available/downloading/installing, keyed to `_update_dismissed`; Update/Dismiss only in `available`; `_build_banner` (`4311`) uses the OK badge and separate columns (Update col 2, Dismiss col 3); `_render_banners` cache key includes `install`/`update` (`4238-4244`). `dismiss_update_clicked` (`1853`) keys by `latest_version`; `check_updates_clicked` (`1840`) clears the dismissal.
3. Teardown: `install_update_clicked` passes `on_teardown=self.teardown_for_update` (`1847`); `teardown_for_update` (`1861`) only calls Tk-free `request(REQUEST_EXIT)` and waits; `_shutdown` (`5176`) sets `_exit_requested=False` + `_teardown_done` in `finally`, matching `app.py`'s `shutdown()` path. No Tk call from `vcv-update-teardown`.
4. Drain-only polling branch (`window.py:799-808`) only reads the snapshot while an update is in flight, calls only `_render_update`/`_render_banners` (no full `_render`), so `test_a_level_event_repaints_nothing` stays intact.

Scope matches Gate 1's amendment exactly (window.py + the three test files); `controller.py`, `updater.py`, `app.py`, `ui_theme.py` untouched.

**Tests I ran (py -3, this machine):**
- `pytest -q tests/test_self_update_ui.py -k V326_REG` → 1 passed, 4 deselected (3.0 s)
- `pytest -q tests/test_self_update_ui.py` → 5 passed (4.5 s)
- `pytest -q tests/test_settings_tab.py tests/test_v33_polish.py` → 14 passed (19.8 s)
- `pytest -q tests/test_activity.py` → 26 passed (24.5 s)
- `pytest -q tests/test_self_update_core.py` → 27 passed (1.0 s)

**Fail-before:** `04-failbefore.result.md` shows exit 1 pre-fix / exit 0 post-fix on the exact REGRESSION-CMD. The pre-fix failure is `settings_titles == [... 'ABOUT']` vs `[..., 'UPDATES', 'ABOUT']` — a genuine pre-existing observable of THIS defect, not a new-attribute tautology; it would catch removal of the card, and the rest of the test pins banner/dismiss/download/install/teardown, so re-introduction of any part is caught.

**Test-quality note:** `test_self_update_ui.py` uses one module-scoped `StatusWindow` on `shared_root` (`updates` fixture), closes the controller in `finally`, and injects all four updater seams — no network, no installer, no real `os._exit` (the fake launcher never calls it). `CTkProgressBar` is cited to the installed package path in the module docstring. The downloader fake validates the `https://` URL contract and the launcher fake models the real `(path, teardown, exit_fn)` contract incl. calling teardown; adequate for a UI item (the deeper updater contracts stay in `test_self_update_core.py`). 04-failbefore has no `## NEW-TESTS-CMD run` section, so only the REG test's before-mode is evidenced; the other four tests assert booleans on pre-existing observables and none can pass vacuously on the old tree.

**Q2 — introduced issues.** None at blocker/major.
- minor: the startup silent check can finish before the first full render (drain's update-only branch is keyed on the last-painted status), so the transient "Checking…" of the app-start check may never paint; final state still renders via the worker's `_notify()` — no stuck/misleading state.
- minor: the Activity banner stack is destroyed/rebuilt by `_render_banners` whenever the download percentage text changes (bounded to integer-percent changes, buttons already gone at that point). The Settings card itself is fully configure-guarded as required.
No weakened tests: the two existing pins were updated only for the intended card order/index, and `V324_REG` still verifies Backup-vs-About widget containment.

## LESSONS PROPOSED
- [runner] `04-failbefore.result.md` for v3-26 contains no `NEW-TESTS-CMD` section although the new copied test file holds 4 more tests; their pre-fix failure mode is unrecorded, so "fail-before is per TEST" (L18) was only evidenced for the `-k V326_REG` one.

VERDICT: ACCEPT
