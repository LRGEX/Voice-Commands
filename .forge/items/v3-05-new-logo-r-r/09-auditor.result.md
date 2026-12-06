## Audit — v3-05-new-logo-r-r (correction round)

### Q1 — Does it fix the item completely? **PASS**

The correction commit `04ee52d` changes only `tests/test_logo_mark.py` (+16 lines); the product code is the reused record `e4548a5`, audited fresh.

- **Widget-level image wiring (06-auditor MAJOR) — PASS.** New `assert_widget_shows_mark` (`tests/test_logo_mark.py:130-137`) asserts `mark_label.cget("image") is window._mark_image`, called after the forward morph, after error (`:205`, `:252`) and after a full bounce cycle (`:381`). About now asserts `about_logo_label.cget("image") is image` (`:641`). These are the only two `configure(image=...)` sites in the window (`window.py:1172`, `:2752`; grep confirms no sibling left unpinned). Reading the option back is not tautological — it catches deleting the configure call, which the cached-object assertions miss.
- **Bounce loop — PASS.** `test_V3_05_BOUNCE_REG…` pins `_anim_mode == "loop"`, cache identity, 36 frames, `BAR_OFFSETS == (9,3,-3)`, halo ring and per-bar cut heights (`:332-417`); the whole loop is shown via `_mark_image`.
- **Asset-size guard — PASS.** `self_test.py:126-147` `ASSET_SIZE=(1039,215)`, raises on wrong size/garbled/missing; tests `:694`, `:704`, `:714`.
- **Cancel-before-arm / one job — PASS.** `_start_animation` (`window.py:2643-2659`) and `_start_reverse_morph` (`:2661-2677`) cancel before arming; pinned by `test_V3_05_ONE_JOB_REG` (`:258`) and `test_at_most_one_job…` (`:385`); zero jobs after hide.
- **Mark / footer / About / assets / executable** all present: mark E `icons.py:51-149`, static tray `tray.py:56-68`, footer gone from `_build` (`window.py:~660`, test `:600`), About 77×16 LANCZOS + `app_dir()` (`window.py:1133-1190`), `build_exe.copy_assets` fails without PNGs (`build_exe.py:85-100`, called `:131`), `OK assets` (`self_test.py:205`).

### Test commands + results (my own)
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **22 passed** (18.58 s)
- `py -3 -m pytest -q -rf tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **42 passed, 1 skipped** (55.06 s)
- Fail-before (`08-failbefore.result.md`): at dev `25225f0` the REGRESSION fails by **`assert 255 == 0`** on the pre-existing `tray.IMAGES` path (old opaque pill), passes at `04ee52d` — right defect, not a load error.
- NEW-TESTS-CMD (`04-failbefore.result.md`) covers every copied test-holding file (`test_logo_mark/tray/ui_shell/window/self_test`).
- Mutations in my own temp worktree (removed + pruned):
  - delete `mark_label.configure(image=…)` → **2 failed** (`frames_are_scheduled…`, `BOUNCE_REG`)
  - delete `about_logo_label.configure(image=…)` → **1 failed** (`about_shows…`)
  - dot-only `OFF_STROKES` → **2 failed** (`TRAY_REG`, `same_at_24_and_256`)
  - loop-disabled in `anim_tick` → **3 failed** (`BOUNCE_REG`, `REVERSE_REG`, `animation_ticks…`)

**Test-quality note:** real Pillow + real CustomTkinter; reduced motion injected, never the real SPI; no accept-anything fakes. The per-frame check is deterministic (cache-object identity + no `draw_mark` after warm-up), cost printed only as evidence (`:565-600`).

### Q2 — Findings by severity
No blocker, no major.

**Minors**
- Full suite is **342.23 s** (builder) vs the 320 s hygiene threshold — hygiene decision owed by the Architect (Gate 1 acknowledged; not this KIND).
- Stale docstring `ui_theme.py:16-19` still describes the removed `ORB_*` tints (dead comment at `:64-65` was correctly deleted).
- Some new tests' pre-fix mode is a generic `AttributeError` (new-feature tests); acceptable, and not used as defect evidence.
- About logo row uses `pady=(0,14)` vs the other value rows' `(0,6)` (`window.py:1148/1247`) — cosmetic; user judges by eye.

Scope is clean: only the 12 in-scope files; no product change in the correction; no new deps or committed images beyond the Architect's two PNGs; `.forge/`/`CLAUDE.md` untouched.

## LESSONS PROPOSED
- Asserting `label.cget("image")` is the cheapest pin for a rendered image: deleting both `configure(image=…)` calls left 33 + 2 tests green until these assertions were added (evidence: header → 2 fail, About → 1 fail under mutation).

VERDICT: ACCEPT
