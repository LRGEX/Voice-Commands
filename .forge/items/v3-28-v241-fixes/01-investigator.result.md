```
ITEM / TIER
v3-28-v241-fixes (I62) · TIER 1 · KIND code — three independent bugs, all confirmed; one stated mechanism corrected.

SYMPTOM            All three reproduced with commands I ran (scratch scripts in $TEMP/v328, repo untouched):
1. Installer: `diff <(find %LOCALAPPDATA%\Programs\VoiceCommands\_internal -type f) <(find dist\VoiceCommands\_internal -type f)`
   → 58 files / 6 dirs exist ONLY in the live install: `setuptools/`, `tqdm-4.70.1.dist-info/`,
   `websockets-17.4.dist-info/`, 41 `api-ms-win-core-*` DLLs. The reported `_internal\backports\zstd`
   is no longer on this machine (a later clean install removed it) → that exact file not re-observed;
   the stale-file mechanism is measured.
2. Tray (real pystray 0.19.5 `Icon`, only `_message` stubbed so no shell call): after refresh→visible the
   recorded shell calls were `NIM_MODIFY`, `NIM_ADD` (handle built from the GREY image) and then NOTHING
   while `tray._image` and `icon.icon` were `IMAGES[listening]` → the tray stays grey forever.
3. Activity: CTk probe on a withdrawn root — the current `CTkFrame` (window.py:986-987) requests
   250 px (CTk default 200 × 1.25 DPI) and the row below sits at y=250; after `grid_remove()`
   `winfo_manager() == ""` and y=0.

ROOT CAUSE
1. `installer/VoiceCommands.iss`: no `[InstallDelete]` at all (grep → only `[UninstallDelete]` :147), and
   `[Files]` :127 is `ignoreversion recursesubdirs` = overwrite-only, so every file the new build no longer
   ships survives. MEASURED (diff above).
2. `tray.py:135-142` `_setup()` calls `self.refresh()` then `icon.visible = True`. MEASURED mechanism (pystray
   0.19.5): the image setter DROPS the shell update while hidden — `_base.py:127-138` "Setting this to an image
   while the icon is hidden has no effect until the icon is shown" — and `_visible` is assigned only AFTER
   `_show()` (`_base.py:174-189`). Any `refresh()` landing in that window (dispatcher notify,
   controller.py:1661) sets `_image`/`icon._icon` but never reaches NIM_ADD; every later refresh then
   short-circuits on `image is not self._image` (tray.py:113-119) → permanent grey. So the item's REPRO step 2
   ("cached before _setup") is NOT the trigger: a pre-setup refresh alone is harmless (measured: NIM_ADD uses
   the GREEN handle because `_show()` rebuilds the handle from `icon.icon`). The interleaving is what breaks it;
   the prescribed fix (visible FIRST, then invalidate `_image`/`_title`, then refresh) closes exactly that window.
   Same lost-update class applies to `_title`: `_base.py:146-153` also drops the title while hidden.
3. `window.py:986-987`: `CTkFrame(scroller)` with CTk's default `height=200` (`ctk_frame.py:20`) is always
   `grid()`ed at row 0, and `_render_banners` (window.py:4275-4283) only `_clear()`s children — it never
   unmaps the frame, so row 0 keeps its 200 px (250 px @125 %) request with zero children.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
- installer/VoiceCommands.iss: new `[InstallDelete]` between `[Files]`/`[Setup]` and `[Files]`, entry
  `Type: filesandordirs; Name: "{app}\_internal"` only (+ comment citing
  https://jrsoftware.org/ishelp/index.php?topic=installdeletesection; Inno processes it before `[Files]`,
  after `PrepareToInstall`, so the quit request still runs first). Nothing else may be named.
- tray.py: `self._lock = threading.Lock()`; `refresh()`/`_setup()` hold it around `_image`/`_title`/`icon`
  setters; `stop()` reads/sets `_stopped` under the lock but must NOT hold it across `_ready.wait()` /
  `icon.stop()`; `_setup`: `icon.visible = True` FIRST, then clear `self._image = self._title = None`,
  then `self.refresh()`, `_ready.set()` stays in `finally` outside the lock.
- window.py: `_build_activity_tab`: `CTkFrame(scroller, height=0, ...)` + `.grid(...)` then
  `.grid_remove()`; `_render_banners`: at the top of the changed-key path, `grid_remove()` when `specs`
  is empty, `grid()` after building when non-empty.
- tests/test_v241_fixes.py (new): `V328_REG_install_delete_wipes_internal_only` (parse the section text:
  `{app}\_internal` present, no `{userappdata}`, no bare `{app}`; also assert `[InstallDelete]` index < `[Files]`
  index), `V328_REG_tray_setup_shows_then_repaints` (FakeIcon recorder, `tray.icon = fake`, listening +
  `tray.refresh()` BEFORE `tray._setup(fake)`, assert `visible=True` index < last `IMAGES[listening]` index and
  `fake.icon is IMAGES[listening]` — pre-fix measured order is `[icon, title, visible]` → fails by assertion),
  `V328_REG_activity_banners_collapse_when_empty` (ONE module-scoped `StatusWindow` on `shared_root` +
  `close_controller()`; `controller._set_update(status="available", latest_version="v9.9.9", ...)` + `drain()`
  → `"grid"`, `window.dismiss_update_clicked()` + `drain()` → `""`, initial → `""`; pin `winfo_manager()`, not px).
  Run: `py -3 -m pytest -q tests/test_v241_fixes.py -k V328_REG`
- Must stay green: tests/test_tray.py (uses `tray._image`, `tray._stopped`), tests/test_installer.py
  (slow install uses `/DIR=<tmp>`, so [InstallDelete] only touches tmp; the model lives OUTSIDE `_internal`),
  tests/test_activity.py, tests/test_self_update_ui.py, tests/test_window.py. Full suite once, builder-side (RL8).

ALTERNATIVES CONSIDERED
- Installer: wipe the whole `{app}` in `[InstallDelete]` — rejected: re-extracts the ~1.9 GB Vosk model and
  overlaps with `[UninstallDelete]`; `_internal` is the only Python/DLL payload that can go stale.
- Tray: drop the `_image` cache and re-push the image on every `refresh()` — rejected: extra
  `NOTIFYICONDATA` round-trips on every controller notify and still leaves the same hidden-window hole
  between refresh and NIM_ADD; reordering after `visible = True` + invalidation fixes the cause.
- Banner: force the row's min-size to 0 / renumber Last-trigger to row 0 conditionally — rejected:
  `grid_remove()`/`grid()` is the project's established no-renumbering pattern (L64).

RISK / BLAST RADIUS
- `_title` has the same lost-update window (dropped while hidden) — the invalidation must cover both fields.
- `stop()` deadlock: holding `_lock` while waiting for `_ready` (which `_setup` sets under/after the lock)
  would hang Exit; keep the wait outside the lock.
- `[InstallDelete]` must never name `{userappdata}\{#SettingsFolder}`, `{app}` itself, or the bundled model /
  `assets`; first installs must stay a no-op (folders absent).
- Banner: the `key == self.banner_key` early return means the collapse only runs when the spec set changes —
  that is exactly the dismissal path, but the show branch needs `grid()` before the widgets, not after the loop.
- DPI: the empty gap is 200 px only at 100 %; 250 px here. The REG pins `winfo_manager()` so it stays DPI-safe.

QUESTION FOR ARCHITECT   none

## LESSONS PROPOSED
- Inno Setup: an upgrade only overwrites files the NEW build ships (`[Files] ignoreversion`), so removals need
  `[InstallDelete]`; measured 58 stale files (incl. 6 dirs) in the live 2.4.0 install vs `dist\VoiceCommands\_internal`.
- pystray 0.19.5 drops `icon.icon`/`icon.title` updates while `icon.visible` is False, and `_visible` is set
  AFTER `_show()` (`_base.py:127-138`, `174-189`): push state only after `visible = True`, and always invalidate
  the local image/title cache first.
- CTkFrame's default `height=200` request is scaled ×1.25 on this 125 % DPI PC (250 px); only `grid_remove()`
  reaches 0 px (a bare `height=0` frame still occupies 1 px).
```
