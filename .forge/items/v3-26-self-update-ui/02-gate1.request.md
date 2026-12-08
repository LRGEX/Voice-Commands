# Gate 1 request — item v3-26-self-update-ui (2026-12-08T17:23:21.111Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-26-self-update-ui / Tier 2 (code)

SYMPTOM   MEASURED (OS-temp probe `/tmp/vcv_probe_ui.py`, real CTk root + real AppController on a temp settings.json, exit 0):
          has check_updates_button: False
          has install_update_button: False
          has update_status_label: False
          has update_progress_bar: False
          settings titles: ['MICROPHONE', 'GENERAL', 'BACKUP', 'ABOUT']
          controller has check_for_update/install_update: True True
          snapshot['update']: {'status':'available','current_version':'2.3.0','latest_version':'9.9.9',
                               'progress':None,'message':'','can_install':True,'release_url':None}
          activity banner specs (with status=='available'): []
          => controller state is reachable and carries "available"; the window simply never reads it.

ROOT CAUSE  The feature was never written on the UI side (absent code, not a defect):
          - window.py:1184 `_build_settings` docstring/body builds only rows 0..3: MICROPHONE (1201), GENERAL (1239),
            BACKUP (1374), ABOUT (1407); `_settings_card` (1483-1492) is the only card factory. No UPDATES card, no
            update attribute in `__init__` (window.py:614-620 ends at `settings_notice_label`).
          - The paint path has no update branch: `_render_settings` (1642-1652) calls sound/pause/about only, and
            `_render` (3495-3507) never passes `snapshot["update"]`.
          - The Activity banner engine ignores it: `_banner_specs` (4037-4056) returns error/mic/warning specs only
            (MEASURED [] above) and `_render_banners` (4020-4032) keys on kind/text/retry/dismiss only.
          - Data and actions exist: snapshot key at controller.py:1611, `check_for_update` 572, `install_update`
            616, progress at 657-659, teardown at 673-681, app-side silent startup check app.py:131-132.
          - Teardown contract: `install_update(on_teardown=...)` runs `on_teardown()` on `vcv-update-teardown`
            (updater.py:352-364, joined ≤8 s by the launcher BEFORE ResumeThread), so the callback must not call Tk
            (window.py:4925-4930 `_assert_main_thread`) but must still keep the app closing before the setup resumes
            (HYPOTHESIS, not measured: a fire-and-forget `request()` returns in µs and may let the suspended setup
            resume while the app is still alive; the installer sets `CloseApplications=no`, installer/VoiceCommands.iss:119).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
 1. window.py: add copy constants next to `SETTINGS_BACKUP_HELP` (~367); build the UPDATES card in `_build_settings`
    at scroller row 3 (`_settings_card(scroller, 3, "UPDATES")`), move ABOUT to row 4 — one-time build, later toggles
    via `grid()/grid_remove()` (L64). Widgets: `update_status_label`, `check_updates_button`,
    `install_update_button` (accent, hidden at build), `update_progress_bar` (CTkProgressBar, hidden at build);
    add the four attributes + `self._update_dismissed = None` to `__init__` next to `settings_notice_label`.
 2. New `_render_update(update)` called from `_render_settings` (1642): one cache key = the whole `update` dict in
    `self._rendered["update"]`; early return when unchanged, and per-widget "only configure what changed"
    (text/text_color/state/grid/grid_remove/bar.set) exactly like `_render_autostart` (3519-3533). Map the 7 statuses to
    the specified strings; `error` renders `update["message"]` in `ui_theme.BAD`; the `can_install is False` note when
    `available`; `check_updates_button` disabled while checking/downloading/installing; `install_update_button` shown
    only for `available` + `can_install` and disabled while downloading/installing.
 3. Handlers: `check_updates_clicked` clears the dismissal and calls `controller.check_for_update(silent=False)`;
    `install_update_clicked` calls `controller.install_update(on_teardown=self.teardown_for_update)`;
    `dismiss_update_clicked` stores `self._update_dismissed = latest_version`.
 4. Activity banner: add an update spec in `_banner_specs` when `status in ("available","downloading","installing")`
    and `latest_version != self._update_dismissed` (text per status, no action while downloading/installing); extend
    the `key` tuple in `_render_banners` (4024-4025) with the update text/action flags so the downloading→installing
    text change repaints; `_build_banner` gains an "Update" button (can_install) + "Dismiss" (available only).
 5. Teardown: `self._teardown_done = threading.Event()`; `_shutdown` (4916-4923) sets it in a `finally` (only after
    `on_exit()`/`close()` ran); `teardown_for_update()` posts the existing thread-safe `request(REQUEST_EXIT)`
    (window.py:722-724) then `self._teardown_done.wait(5.0)` — no Tk call on the worker thread, app.py's own exit path
    (app.py:99-105) does the closing, and the installer stays suspended until then (5 s < the launcher's 8 s join).
    No app.py change needed.
 REGRESSION: `test_V326_REG_...` in NEW `tests/test_self_update_ui.py`
   `py -3 -m pytest -q tests/test_self_update_ui.py -k V326_REG`
   One module-scoped `StatusWindow` on `shared_root` with `AppController(update_checker/update_downloader/
   update_launcher/is_installed=...)` + `close_controller()` in `finally` (L68/L57); fake downloader writes into tmp_path
   only (conftest already refuses urlopen/SuspendedProcess.create). The pre-fix-failing assertions must use PRE-EXISTING
   observables (L62): `[l.cget("text") for l in window.settings_titles]` and `window.banner_texts` — both exist today and
   both fail on the current code. Then: click Check (injected checker → newer) → assert Settings text and
   `"Update available: v9.9.9"` banner, click Update (fake downloader reports 0.5 then 1.0, fake launcher calls
   `teardown()`), drain until `downloading` progress is rendered → `installing`, assert launcher called + teardown ran
   and `window.tk_violations == []`; Dismiss hides the banner; `is_installed=False` hides Update + shows the note.
 Suites that must stay green: `tests/test_settings_tab.py` (its `SETTINGS_API` + card-order pin at
   tests/test_settings_tab.py:102-103 MUST be updated to the 5-card order), `tests/test_v33_polish.py`
   (V324_REG pins the same 4 titles at tests/test_v33_polish.py:234-235 — see the question),
   `tests/test_activity.py` + `tests/test_window.py` (empty-banner pins; idle status keeps them unchanged),
   `tests/test_self_update_core.py` (controller seams untouched), `tests/test_packaging.py` /
   `tests/test_suite_hygiene.py` (new test file hygiene).

ALTERNATIVES CONSIDERED
 - Rebuild the whole Settings tab on every update change: rejected — the item forbids it and it loses typed state in
   General/Commands (the reason `_settings_card` is build-once, and the reason `_render_microphone` caches).
 - Put Check/Update only in the Activity banner (no Settings card): rejected — the item and the tray/menu design keep
   the persistent controls in Settings; the banner is the ambient hint.
 - `on_teardown = self.on_exit` (reuse app.shutdown directly): rejected — it calls `window.close()`/`tray.stop()` from
   `vcv-update-teardown`, which trips `_assert_main_thread` (window.py:4925).

RISK / BLAST RADIUS
 - Adding a 5th card shifts ABOUT to scroller row 4 and appends to `settings_titles`; two existing order pins break
   (test_settings_tab.py:102-103, test_v33_polish.py:234-235).
 - `_render_settings` runs on every 100 ms drain: any un-cached configure would churn (L64); the single dict cache key
   must include progress, so a `downloading` tick repaints only the label/bar.
 - `_render_banners` key must cover the update text, else the banner freezes at "Update available" during download.
 - The dismissal must be cleared ONLY by a manual check or a newer `latest_version`, never by the silent startup check.
 - Must NOT change: controller.py/updater.py/settings.py/actions.py/tray.py/listener.py, installer, CLAUDE.md, .forge/**;
   no Tk call from `vcv-update*` threads; the existing error/mic banner behaviour and their texts.

QUESTION FOR ARCHITECT
May the builder also edit `tests/test_v33_polish.py:234-235` (V324_REG's exact 4-title Settings order pin, which the
mandated UPDATES card necessarily breaks)? SCOPE lists only `tests/test_settings_tab.py`, so without that permission the
suite cannot stay green.

DOCS FOR ARCHITECT: CLAUDE.md:17 names the Settings cards ("Microphone card … Backup card … About card") and needs the
UPDATES card sentence — left to you, the item forbids editing it.

## LESSONS PROPOSED
- A new Settings card breaks TWO order pins, not one: `tests/test_settings_tab.py:102` and `tests/test_v33_polish.py:235`
  both assert the exact `settings_titles` list, so every card-insertion item must budget both files.
- `AppController.exit()` deliberately skips joining the update thread while `status == "installing"` (controller.py:678-681),
  so an `on_teardown` that blocks on a main-thread shutdown Event cannot deadlock with it — reuse that wait instead of
  fire-and-forget (updater.py:352-364 resumes the setup as soon as the teardown callback returns).
```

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
The runner writes .forge/items/v3-26-self-update-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
