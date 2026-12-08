# Gate 2 request — item v3-26-self-update-ui (2026-12-08T18:01:13.267Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE 130084a

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 840113 ms)

## Item

TIER: 2
KIND: code
GATE-EFFORT: high
USER-SPEC: user 2026-12-08 I59 (locked)
SYMPTOM: `controller.py` and `updater.py` now support checking GitHub Releases and installing updates in place, but the UI (`window.py`) has no **UPDATES** card in Settings, no "Check for updates" or "Update now" button, no download progress display, and no update banner on the Activity tab.
REPRO: Open `window.StatusWindow` on the Settings tab and Activity tab while `controller.snapshot()["update"]["status"] == "available"`. Neither tab shows the available version, a Check for updates button, an Update button, or download progress.
SCOPE: window.py, app.py (only if wiring a clean tray/window teardown callback for `install_update`), tests/test_self_update_ui.py (new), tests/test_settings_tab.py (Settings card order if updated). Do NOT touch updater.py, controller.py, listener.py, settings.py, actions.py, tray.py, installer/VoiceCommands.iss, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Dedicated **UPDATES** card in Settings (`window.py`):
   - Add a dedicated **UPDATES** card in Settings between **BACKUP** and **ABOUT** (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **UPDATES** → **ABOUT**).
   - Shows the current version (`v<VERSION>`) and a live status label (`update_status_label`) driven by `snapshot["update"]`:
     - `"idle"` → neutral ready text (e.g. `"Current version: v2.3.0"`)
     - `"checking"` → `"Checking for updates\u2026"`
     - `"up_to_date"` → `"You're up to date"`
     - `"available"` → `"Update available: v<latest_version>"` (plus a clear note when `can_install` is `False`, e.g. dev/source copy cannot self-update)
     - `"downloading"` → `"Downloading v<latest_version>\u2026 <N>%"` (when `progress` is a float `0.0..1.0`) or `"Downloading v<latest_version>\u2026"` (when `progress is None`)
     - `"installing"` → `"Installing update\u2026"`
     - `"error"` → `update["message"]` in `ui_theme.BAD`
   - Buttons:
     - **Check for updates** (`check_updates_button`): calls `controller.check_for_update(silent=False)`; disabled while `status in ("checking", "downloading", "installing")`.
     - **Update to v<latest>** (`install_update_button`, accent styling): shown (via `grid()`/`grid_remove()`, never rebuilding the Settings tab!) ONLY when `status == "available"` and `can_install` is `True`; disabled while `status in ("downloading", "installing")`; clicking calls `controller.install_update(on_teardown=...)`.
   - Download progress bar (`update_progress_bar`, `CTkProgressBar`): shown (via `grid()`/`grid_remove()`) during `"downloading"` / `"installing"`, reflecting `update["progress"]`.
   - All widget updates guard against redundant `configure(...)` calls (L64 / no per-drain redraw churn when `snapshot["update"]` hasn't changed).
2. Dismissible update banner on the Activity tab (`window.py`):
   - When `snapshot["update"]["status"] == "available"` and not dismissed for that `latest_version`, display a clean banner on the Activity tab (`"Update available: v<latest_version>"`) with:
     - an **Update** button (when `can_install` is `True`, invoking the same `install_update_clicked` handler), and
     - a **Dismiss** button (hides the Activity banner for that `latest_version`; a subsequent manual Check for updates or a newer `latest_version` clears the dismissal).
   - While `status in ("downloading", "installing")`, the Activity banner (if visible) shows the download/install status without offering a second click.
3. Safe teardown on `install_update`:
   - Clicking **Update** invokes `controller.install_update(on_teardown=...)` cleanly off the Tk main thread (controller already runs on `vcv-update`); `on_teardown` never calls Tk widget methods from the worker thread (posts a quit/close request to Tk or stops the tray safely, matching `app.py`'s existing exit path).
4. Test hygiene (L68 — MANDATORY):
   - In `tests/test_self_update_ui.py`, create ONE module-scoped `StatusWindow` fixture on `shared_root` with `close_controller()` and injected `update_checker` / `update_downloader` / `update_launcher` / `is_installed` seams (NEVER hit the real network or spawn a real installer).
   - Cover: Settings **UPDATES** card presence & order (`MICROPHONE → GENERAL → BACKUP → UPDATES → ABOUT`), Check for updates → `up_to_date`, Check for updates → `available` showing `install_update_button` + Activity banner, Dismiss hides Activity banner, clicking **Update** renders `downloading` (progress %) → `installing` → calls `update_launcher`, and `can_install=False` (source/dev build) hides/disables Update with clear notice.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_self_update_ui.py` includes a `V326_REG` test that triggers `check_updates_clicked()` with an injected checker returning a newer version, asserts the Settings **UPDATES** card and Activity banner display `"Update available: v9.9.9"` and the **Update** button, clicks **Update**, and verifies `downloading` progress renders and `update_launcher` is invoked cleanly (and verifies Dismiss hides the Activity banner).
REGRESSION-CMD: `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-26-self-update-ui/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
