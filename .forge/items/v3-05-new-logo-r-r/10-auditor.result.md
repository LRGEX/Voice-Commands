## Audit — v3-05-new-logo-r-r (adversarial second auditor)

### Q1 — Does it fix the item completely? **PASS**

I verified the root cause and every shared path from the code, not the report:

- **Mark E / all icon paths.** `icons.py:53-60` (OFF V incl. both arms + dot, ON bars), `:83-149` (`draw_mark`/`mark`/`write_ico`, 4× mask, LANCZOS, six ICO sizes). `icons.logo` has no remaining callers. Tray is the STILL mark per state (`tray.py:53-69`), window/exe use `icons.window_icon_path()`/`write_ico`.
- **Header animation.** Constants `window.py:180-207`; `_sync_animation` `:2505-2535`; pre-rendered still/morph/loop caches `:2544-2641`; cancel-before-arm `_start_animation` `:2643-2659` and `_start_reverse_morph` `:2661-2677`; `anim_tick`/`_reverse_tick` `:2679-2754`; `<Map>/<Unmap>` gated to the root `:2479-2495`. `_bounce_active` requires visible + listening + not minimised + not closed (`:2496-2503`); reduced motion is read once per arm (`:269-279`). No `breathe`/`orb` symbols remain in product code.
- **Footer.** `_build` has header/tabs/body only; body row keeps the weight; no footer widgets or texts (`window.py` `_build` ~660). Test pins it.
- **About.** `window.py:1133-1190` "Developed by" + `_WindowImage` from the two assets at 77×16 LANCZOS; `_load_about_logo` resolves via `listener.app_dir()`; vanished file renders no image and does not raise. `build_exe.py:85-100,131` copies `assets/` and `SystemExit`s if a PNG is missing; `self_test.py:126-147,205` loads both and enforces `1039×215`, registered as `assets` in `run_self_test`.
- **New widget pins.** `tests/test_logo_mark.py:130-137` `assert_widget_shows_mark` is called after forward morph/error (`:205,:252`) and after a loop cycle (`:381`); About asserts `about_logo_label.cget("image") is image` (`:639`). Only two `configure(image=…)` sites exist and both are now pinned.

### Test commands + results (mine, serial)
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **22 passed** (24.68 s).
- `py -3 -m pytest -q -rf tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (61.03 s).
- Fail-before (`08-failbefore.result.md`): on dev `25225f0` the REGRESSION fails by `assert 255 == 0` on the pre-existing `tray.IMAGES`/`icons.mark` path; passes at `04ee52d`. Right defect, not a load error.
- Mutations in my own temp worktree (created and removed; only my own): dot-only `OFF_STROKES` → **3 failed** (`TRAY_REG`, `same_at_24_and_256`, `test_the_logo_draws_the_mark_e…`); loop transition removed → **3 failed** (`BOUNCE_REG`, `REVERSE_REG`, `animation_ticks…`); delete `mark_label.configure(image=…)` → **2 failed** (frames, BOUNCE); delete `about_logo_label.configure(image=…)` → **1 failed** (About).

### Test-quality note
Real Pillow + real CustomTkinter on the main thread; reduced motion is injected, the real SPI is never asserted; no accept-anything fakes. The per-frame test is deterministic (cached object identity, no `draw_mark` after warm-up). My run printed: 83.4 ms one-off for 54 pre-rendered frames; cached swap **2.216 ms/frame** (max 4.035 ms, 54 ticks). NEW-TESTS-CMD covers every copied test-holding file.

### Q2 — Findings by severity
No blocker, no major.

**Minors**
- The builder result does not report the measured per-frame cost numbers (Gate 1 explicitly asked for one-off/mean/max in the result); the test prints them, and I record them above.
- `test_self_test_reports_assets_and_fails_without_them` / `test_self_test_rejects_a_garbled_logo` assert the check function raises; they do not run `run_self_test` and assert the `FAIL assets` report line + exit 1 the item names. The generic `check()` wrapper makes it true by inspection, and the check's registration is pinned by `CHECK_NAMES`, but the end-to-end FAIL line is not exercised.
- `ui_theme.py:16-19` module docstring still describes the removed ORB tints (Gate 1's dead `ORB_*` comment itself was removed correctly).
- The reduced-motion and minimised tests assert `_anim_job is None`, not `animation_job_ids() == []`; the separate one-job test covers the no-orphan property, so this is only a weaker local assertion.
- Full suite 342.23 s vs the 320 s hygiene limit — the Architect's hygiene item is owed (Gate 1 acknowledged this).
- BUILD.md was edited although not in the item's SCOPE list; it is build documentation for the new asset step, no behaviour impact.

Scope is otherwise clean: 12 in-scope files, no new dependencies, no new committed images beyond the Architect's two PNGs, no weakened docs beyond the intentional breathe/footer removals.

## LESSONS PROPOSED
- A rendered-image guard must read the widget back (`label.cget("image")`), or deleting `configure(image=…)` leaves the primary deliverable blank with a green suite; the same is true for the self-test: pin the `FAIL` line/exit code, not only that the check raises.

VERDICT: ACCEPT
