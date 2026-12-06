## Q1 — Does it fix the item?

**PASS for the rejected defect.** The ON→OFF morph and the design easing are now real:
- `window.py:247` `cubic_bezier` / `window.py:264` `morph_ease` implement `cubic-bezier(.4,0,.2,1)`; both directions use it (`_morph_frames`, `window.py:2611`).
- `window.py:2635` `_unmorph_images`, `window.py:2651` `_start_reverse_morph`, `window.py:2685` `_reverse_tick`: a visible pause plays bars→V over `ANIM_MORPH_FRAMES` (9 × 50 ms = 0.45 s), then the still V; error/hidden/minimised/reduced-motion still snap to a still state (2505–2534).
- Mark/footer/About from `c9b8df9` are intact: `icons.py:95` `draw_mark`, `window.py:715` header mark (34 px in the 42 px cell, halo 28.9→42.5 px), `window.py:683` no footer, `window.py:1140` "Developed by" + `_WindowImage`, `self_test.py:129` assets check.

**Commands / results (run by me)**
- `py -3 -m pytest -q -rf` → **330 passed, 2 skipped in 281.24 s** (under the 320 s hygiene limit).
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **16 passed in 10.99 s**.
- `py -3 -m pytest -q -s tests/test_logo_mark.py -k per_frame` → **58.0 ms one-off for 54 frames; 0.092 ms/frame (max 0.103, 36 frames)** — reported cost is accurate.
- `py -3 app.py --self-test --report %TEMP%\…` → exit 0, `RESULT: ok`, `OK assets -- 2 logo(s) in …\assets`.

**Test-quality note**
- The saved fail-before (`08`) uses `before = 70fb832f` (the *item* base, not the fix's parent `c9b8df9`). There the REG test errors in the `animating` fixture (`reduced_motion` missing) and never reaches the snap assertion, so the evidence does not prove the test catches the defect. Statically it would fail at `c9b8df9` on `assert window._anim_job is not None` (that `_sync_animation` cancels), so the test is valid — the runner's base is wrong. `[runner]` issue, not the builder's.
- No test counts Tk `after` jobs on the forward→reverse transition (Gate 1 explicitly required a job-id count); that gap is why the defect below passes.

## Q2 — Findings

**major**
1. `_start_reverse_morph` (`window.py:2651`) overwrites `self._anim_job` with the new reverse id **without cancelling the already-pending forward job**. Measured on a real window: pause mid-bounce leaves **two** animation jobs (`after#15` forward + `after#16` reverse); then `hide()` + `_sync_animation()` cancels only the reverse id, so `after#15` is **still pending while the window is hidden**. That contradicts the item ("hidden/minimised/paused = no timer at all, measured by counting `after` jobs") and Gate 1 ("Keep one animation job at most. Each arm cancels the earlier job id"). The new tests miss it because `drain_animation` only inspects `_anim_job`; the builder's claim "keeps one job" is false. Fix: `_start_reverse_morph` must cancel the current job id first (and the tests must count `after info` jobs across pause and hide).

**minor**
2. Stale text/dead tokens: `window.py:439` "…and the breathe", `window.py:683` "…footer"; `ui_theme.py:65-67` `ORB_OK/WARN/BAD` now unused.
3. `self_test._check_assets` pins the exact 1039×215 source size, beyond "both files load".
4. Cost test ceiling is `0.25 s` vs a measured 0.092 ms (cannot catch a regression); no pin on `ANIM_MS >= 34` (≤ 30 fps).
5. A pause during the *forward* morph restarts the reverse from the full bars, not the current shape (small visual jump); user judges the look.

## LESSONS PROPOSED
- `[runner]` Fail-before must use the fix commit's parent, not the item's base: a new fixture attribute (here `reduced_motion`) then errors at setup and the assertion under test is never exercised.
- A "one animation job" invariant needs an `after info` id count on the forward→reverse transition and after `hide()`, not just `_anim_job is None`.

VERDICT: REJECT: `_start_reverse_morph` leaves the prior forward animation `after` job pending; a hidden window keeps a timer after a pause-reverse (measured 2 jobs, 1 survives `hide()`)
