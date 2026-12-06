## Audit — v3-05-new-logo-r-r

### Q1 — Does it fix the item completely? PASS
- **Mark E + still tray/icons** — `icons.py:57-60` (OFF V incl. both arms, ON bars), `97-149` (`draw_mark`/`mark`/`write_ico`, 4× supersample, cut-outs via mask), `tray.py:53-68` (ON bars / grey V / red V, no halo). Verified pixel probes at 24/256/64 px and `.ico` holds all `ICO_SIZES`.
- **Header animation** — `window.py:207` (`ANIM_MS = 50`), `2505-2535` (`_sync_animation`: motion gated, reverse on visible pause, still on error), `2583-2677` (pre-rendered loop/morph/unmorph caches), `2679-2754` (`anim_tick`, `_reverse_tick`, `_cancel_animation`, `_set_mark_image`). Timers exist only visible+listening+not-minimised (`_bounce_active`, `2496`); `<Map>/<Unmap>` gated to the root. Reduced motion returns the still mark.
- **Open finding 1 (bounce loop)** — pinned by `tests/test_logo_mark.py:332` (`_anim_mode == "loop"`, cache identity, 36 frames, per-bar cut heights/phases, halo).
- **Open finding 2 (asset-size guard)** — restored at `self_test.py:126-147` (`ASSET_SIZE=(1039,215)`, raises on wrong/garbled/missing), tests `test_logo_mark.py:682/694`.
- **Open finding 3 (cancel-before-arm)** — `window.py:2643-2659` cancels the pending job before arming; `_start_reverse_morph` likewise; pinned by `test_V3_05_ONE_JOB_REG` (`:258`) and `test_at_most_one_job…` (`:385`).
- **Footer** — removed from `_build`; `test_no_footer_and_the_body_fills_the_height` (`:594`) checks texts gone and body reaches window bottom.
- **About** — `window.py:1133-1190/1229` ("Developed by" + light/dark CTkImage 77×16, LANCZOS, no LRGEX text); `build_exe.py:85-100` copies `assets/` and fails if missing; `self_test.py:126-147` reads from `listener.app_dir()`. Tests at `:608/:628/:645/:653/:665`.

**Fail-before (04-failbefore.result.md, not re-run):** before `25225f0` → `assert 255 == 0` in `test_V3_05_TRAY_REG…` on the pre-existing `tray.IMAGES` path; after `e4548a5` → `1 passed`. Failure is by assertion for this defect, not a load error.

### Test commands + results
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **22 passed** (17.78 s)
- `… tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py` → **42 passed, 1 skipped** (54.57 s)
- Mutation in temp worktree (my own, removed + pruned):
  - dot-only `OFF_STROKES` → **2 failed** (`test_V3_05_TRAY_REG…`, `test_the_mark_reads_the_same_at_24_and_256_px`)
  - loop-disabling in `anim_tick` → **3 failed** (`test_V3_05_BOUNCE_REG…`, `test_V3_05_REVERSE_REG…`, `test_animation_ticks_reuse_the_prerendered_frames`)
  Both open-finding mutations now fail tests.

### Test-quality note
Real Pillow + real CustomTkinter; reduced motion injected, never the real SPI. No accept-anything fakes. The regression exercises the pre-existing `tray.IMAGES`/`icons.mark` path and dies on `assert 255 == 0`. NEW-TESTS-CMD covers all five copied test files. 

### Q2 findings
- **Minor** — Gate 1 note cites `test_self_test.py:649/:661` for the asset-size/garbled guards, but those tests live at `test_logo_mark.py:682/694` (that file has only 161 lines). Coverage is present; stale note reference only.
- **Minor** — About logo is placed `column=1, sticky="w"` (`window.py:1159`); other values use the same column/anchor (`_about_row:1237`), so "right side like the other values" is satisfied by the design's value column, not a separate finding.
- No scope creep, no new deps, no test/doc weakening beyond intentional breathe/footer removals, no protection violations; `.forge`/`CLAUDE.md` untouched.

### LESSONS PROPOSED
- None.

VERDICT: ACCEPT
