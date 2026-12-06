## Q1 — Does it fix the item completely?

**Claim:** `_start_animation` armed an `after` job without cancelling a pending one (the 14-auditor minor, promoted by the re-run notes). **PASS** — current `window.py:2643-2659` cancels first (`job, self._anim_job = self._anim_job, None` + `after_cancel`) before arming, mirroring `_start_reverse_morph` (`window.py:2661-2677`). `anim_tick` (`2679`), `_cancel_animation` (`2721`), `_sync_animation` (`2505`), `hide()`/`show()` all keep ≤1 job.

**Bounce-loop pin (the MAJOR).** PASS — `test_V3_05_BOUNCE_REG` (`tests/test_logo_mark.py`) asserts `_anim_mode == "loop"` / `_anim_frames is _loop_images()`, steps a full 36-frame cycle, and measures each bar's cut-out. `test_V3_05_REVERSE_REG` restored `_anim_mode == "loop"`. I disabled the loop in a throwaway worktree (`anim_tick` wraps onto morph frames instead of `_loop_images()`): **BOUNCE + REVERSE both FAIL** by assertion.

**Asset-size guard (minor).** PASS — `self_test.py:127-147` restored `ASSET_SIZE = (1039, 215)`; `_check_assets` raises on wrong size and keeps `OK assets`. Wrong-size and garbled tests exist.

**Earlier fixes intact:** reverse morph uses `cubic-bezier(.4,0,.2,1)` (`morph_ease`), hide leaves no timer, reduced motion shows the end shape with no timer.

## Test commands + results (run myself)
- `py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py` → **64 passed, 1 skipped (74.2 s)**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py -k "per_frame or BOUNCE_REG" -s` → 2 passed. Measured: **0.097 ms/frame cached** swap (max 0.127 ms, 36 frames), 81.3 ms one-off for 54 pre-rendered frames; bar cut-outs m1 8–16 px, m2 12–26 px, m3 8–16 px (full 16.1 / 26.0 / 16.1).
- Loop-disabling mutation in temp worktree → 2 failed (`V3_05_BOUNCE_REG`, `V3_05_REVERSE_REG`).
- Cancel-block removed in temp worktree → 1 failed (`V3_05_ONE_JOB_REG`, `2 == 1`).
- Frozen `dist\VoiceCommands\VoiceCommands.exe --self-test --report …` → exit 0, `OK assets -- 2 logo(s) in …\dist\VoiceCommands\assets`, `RESULT: ok`.
- Fail-before (`04-failbefore.result.md`): ONE_JOB fails at 252c5ba with **2 live jobs vs 1** — targets this defect, not the feature's absence.

**Test-quality note:** real Pillow + real CustomTkinter; reduced motion is deliberately injected (allowed). No accept-anything fakes. NEW-TESTS-CMD covers all five changed test files; its two extra `test_self_test` failures in the temp tree come from the gitignored model being absent in that worktree (environmental), not the fix.

## Q2 — Findings by severity

No blocker, no major.

**Minors**
- Halo is implemented but **not pinned** by any test; dropping it entirely would still pass the suite.
- Bar **phase offsets** are not pinned: `BAR_OFFSETS = (0,0,0)` still satisfies the min/max/frame-set assertions.
- `test_the_per_frame_main_thread_cost_is_measured` asserts an **absolute** bound (`average < ANIM_MS/1000`), against L55's same-run-ratio guidance; low flake risk but style.
- Dangling comment `ui_theme.py:64-65` (“color-mix(state 16%…)”) now heads nothing after `ORB_*` removal (already noted by 14-auditor, still present).
- Cosmetic: re-showing the window while already listening replays the OFF→ON morph (starts at a near-V frame) rather than showing the still bars; user judges look.
- Build report gap: the builder does not name the footer test change (`tests/test_ui_shell.py::test_the_shell_paints_the_design_tokens` lost the footer-rule assertion). No test ever pinned the footer *texts*, so nothing was silently dropped.
- Observation: builder's full-suite time is 324.77 s, at/over the project's 320 s test-hygiene threshold (not this item's KIND; Architect may owe a hygiene item or a limit raise).

Scope is otherwise clean: only `window.py`, `icons.py`, `tray.py`, `ui_theme.py`, `self_test.py`, `build_exe.py`, `BUILD.md`, tests; `build_exe.py`/`BUILD.md` were untouched in the fix commit per Gate 1 note 1; no `CLAUDE.md`/`.forge/` edits by the builder, no new image files, no new deps, `ORB_*`/`icons.logo`/breathe have no remaining references.

## LESSONS PROPOSED
- Restoring a removed pin with `getattr(..., None) == "loop"` plus a full-cycle measured bounce test does catch a loop-disabling mutation (evidence: mutation → both BOUNCE and REVERSE fail).
- [runner] In a re-run worktree, gitignored assets (the model) are absent, so pre-existing self-test tests fail for the environment: grade only the marked regression, not those failures (evidence: NEW-TESTS-CMD had 2 `model folder not found` failures).

VERDICT: ACCEPT
