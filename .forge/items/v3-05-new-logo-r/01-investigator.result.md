All measurements are done and the repo is untouched. Here is the packet.

```
ITEM / TIER
v3-05-new-logo-r (re-run of v3-05-new-logo) / Tier 2 — code

SYMPTOM
Not a user-visible symptom; spec item. The three open audit findings reproduce by measurement on the
record code `escalated/v3-05-new-logo` (252c5ba), on a `git archive` copy in OS temp (repo untouched):
 1. `py -3 -m pytest -q -rf tests/test_logo_mark.py` → 18 passed. With the loop switch in
    `anim_tick` removed, it is still 18 passed — the bounce loop is unguarded.
 2. `window._start_animation(); window._start_animation()` → two live Tk jobs: `['after#4', 'after#3']`.
 3. `self_test._check_assets()` with two 10x10 PNGs → returns `"2 logo(s) in <tmp>/assets"` (no size guard);
    the real files are 1039x215. A garbled file does raise `UnidentifiedImageError` today.

ROOT CAUSE
1. MAJOR — no pin on the bounce loop. `tests/test_logo_mark.py:268-296`
   (`test_V3_05_REVERSE_REG_...`) settles 12 ticks through the forward morph and never asserts the
   `"loop"` transition; `git show 252c5ba -- tests/test_logo_mark.py` shows the deleted line
   `-    assert window._anim_mode == "loop"`. MEASURED: disabling the transition
   (`window.py:2685-2690`: drop `self._anim_frames = self._loop_images(); self._anim_mode = "loop"`)
   leaves 18/18 green. No other test greps loop mode (`grep _anim_mode tests/text_logo_mark.py` → only
   reverse assertions).
2. MINOR/MAJOR — `_start_animation` (`window.py:2643-2649`) assigns `self._anim_job = self.root.after(...)`
   with no cancel, unlike the now-fixed `_start_reverse_morph` (`window.py:2651-2669`). Safe only because
   its one caller (`_sync_animation`, `window.py:2524-2525`) tests `_anim_job is None`; a direct second
   arm leaves 2 jobs (MEASURED above).
3. MINOR — `self_test._check_assets` (`self_test.py:129-142`) only `handle.load()`s; the size guard was
   deleted in 252c5ba (same commit message: "self-test only loads the two PNGs (no exact source size)").
   MEASURED: 10x10 PNGs pass.
Confirmed intact (finding 4): reverse morph + `cubic_bezier` exist; MEASURED at c9b8df9 the reverse REG
fails at `tests/test_logo_mark.py:289` with `assert None is not None` = the pause-snap defect, not a
missing attribute. With the loop assertion restored, it passes at 28a01cc.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `window.py:2643` `_start_animation`: take `job, self._anim_job = self._anim_job, None` and
  `after_cancel(job)` before arming (same block as `_start_reverse_morph`).
- `self_test.py:126`: add `ASSET_SIZE = (1039, 215)`; in `_check_assets` raise
  `RuntimeError(f"{name} is {w}x{h}, expected 1039x215")` after `load()`; keep the `OK assets` detail.
- `tests/test_logo_mark.py:232` `test_V3_05_ONE_JOB_REG_...`: extend with a direct second
  `window._start_animation()` then `assert len(animation_job_ids(window)) == 1` (PRE-FIX: 2).
- `tests/test_logo_mark.py:268` `test_V3_05_REVERSE_REG_...`: restore
  `assert getattr(window, "_anim_mode", None) == "loop"` after the 12-tick settle (L18-safe form).
- Add `test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars`: after `ANIM_MORPH_FRAMES` ticks assert
  mode `"loop"`, `window._anim_frames is window._loop_images()`, and per bar measure the cut-out height in
  the frame's PIL image (`_light_image`, transparent run at x = 36/60/84 units): `min <= 0.75*full` and
  `max/min >= 1.7` (design scaleY .35↔1; MEASURED ranges: m1 8-16, m2 12-26, m3 6-12 px). This fails the
  loop-disabling mutation (MEASURED: mutation + this test → `test_candidate_bounce_loop` failed).
- Add `test_self_test_rejects_a_wrong_size_logo` (10x10 PNGs, `monkeypatch listener.app_dir`) →
  `pytest.raises(RuntimeError)`. MEASURED: fails before the guard, passes after.
- REGRESSION: `test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer` (extended) —
  file `tests/test_logo_mark.py`; run `py -3 -m pytest -q -rf tests/test_logo_mark.py`. Its pre-fix mode is
  the measured 2-job double arm, and the pause-then-hide path fails at 28a01cc (`2 == 1`); the bounce test's
  fail-before proof is the loop-disabling mutation (no earlier commit lacks the loop — c9b8df9 has it).
- NEW-TESTS-CMD must cover every copied test file: tests/test_logo_mark.py, test_self_test.py,
  test_tray.py, test_ui_shell.py, test_window.py. Keep those five green, then the full suite once.
- Per-frame cost (not re-measured this run): cached swap 0.103 ms/frame, one-off 53 ms / 54 frames
  (13-auditor); `ANIM_MS >= 34` and `< ANIM_MS/1000` per frame are still pinned at
  `tests/test_logo_mark.py:403-405`.

ALTERNATIVES CONSIDERED
- Pin the loop by pixel-equality of each frame against `icons.draw_mark(...)` recomputed with the design's
  stroke scales: rejected — re-implements the production math in the test (tautology) and is brittle to AA.
- Pin the loop by `_anim_frames is _loop_images()` only: rejected — a mutation that keeps the frames but
  stops advancing (static bar) would pass; the measured height ratio catches it.
- Leave `_start_animation` caller-guarded only: rejected — Gate 1 requires each arm to cancel the earlier
  job id, and a future direct call re-introduces the 2-job class (measured now).

RISK / BLAST RADIUS
Fixes touch only the header animation scheduler and the self-test asset check; the `_start_animation`
cancel is a no-op on the production path (caller already guards `_anim_job is None`). The size guard now
FAILS a wrong-but-loadable shipped PNG by design. Must NOT change: mark geometry/colours, halo, reverse
morph + bezier, timer predicate (`visible + listening + not minimised`, one job), footer removal, About
logo, tray stills/tooltip, `icons.py`, `build_exe.py` copy behaviour.

QUESTION FOR ARCHITECT
Should `build_exe.copy_assets` also reject a wrong-size PNG (build-time), or is presence at build +
size check in `--self-test` enough?

## LESSONS PROPOSED
- A "removed assertion" audit finding is not fixed by adding a sibling test: the pin must live where the
  old one was, or a loop-disabling mutation stays invisible (measured 18/18 green).
- Grep every scheduling site when fixing an overwrite-without-cancel bug (`_start_reverse_morph` was fixed
  but `_start_animation` kept the same shape two functions above).
```
