## Q1 — Does it fix the item?

**Behaviour: PASS.** The pause now reverses instead of snapping:
- `_sync_animation` starts the reverse only while visible/not-minimised/not-error (`window.py:2524-2535`).
- `_start_reverse_morph` + `_reverse_tick` play 9 pre-rendered ON→V frames and then the still V (`window.py:2651-2695`).
- `cubic_bezier`/`morph_ease` implement `cubic-bezier(.4,0,.2,1)` and both morph directions use it (`window.py:239-266`, `_morph_frames` 2607-2627).
- Hidden/minimised/error cancel with no job (`_sync_animation`, `_reverse_tick`); reduced motion shows the end shape with no timer (`window.py:2519-2531`).
- Gate-1 `<Map>/<Unmap>` filter is present (`event.widget is not self.root`, `window.py:2479-2494`) and `_sync_animation` is idempotent.

**Regression evidence: FAIL.** The saved fail-before (`08-failbefore.result.md`) ran at `70fb832` — before the whole feature — and the test *errored in fixture setup* (`window` has no `reduced_motion`). I re-ran at the true pre-fix commit `c9b8df9`: the marked regression test fails at `tests/test_logo_mark.py:228` on `_anim_mode` (an attribute introduced by this very fix), **before** reaching the meaningful assertion at line 235 (`_anim_job is not None`). So it does not yet demonstrate catching the snap. (A sibling modified test, `tests/test_logo_mark.py:185-186`, does assert `_anim_job is not None` first and *would* fail pre-fix for the right reason — so the fix is one reorder away. The builder's docstring claim “fails on the PRE-EXISTING animation API” is false.)

**Commands / results**
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → **16 passed**, 10.6 s.
- `py -3 -m pytest -q tests/test_tray.py tests/test_ui_shell.py tests/test_self_test.py -rf` → **22 passed, 1 skipped**.
- `py -3 -m pytest -q tests/test_window.py -rf` → **20 passed**.
- `dist\VoiceCommands\VoiceCommands.exe --self-test --report <tmp>` → **RESULT: ok**, incl. `OK assets -- 2 logo(s) in …\dist\VoiceCommands\assets` (exit 0).
- Per-frame cost: **51.9 ms one-off** for 54 PIL frames; **0.105 ms/frame** cached swap (max 0.164 ms, 36 frames).

**Test-quality note**
- `## NEW-TESTS-CMD` ran only `tests/test_logo_mark.py`, but the fail-before copied `tests/test_self_test.py`, `tests/test_tray.py`, `tests/test_ui_shell.py`, `tests/test_window.py` (all changed and holding tests). Per the assignment that is a missed coverage finding.
- The tab-switch assertion (`tests/test_logo_mark.py:165-171`) calls `_sync_animation()` manually, so it passes via idempotency even if the `<Map>` child filter were removed; it does not actually pin the event path.
- `test_the_morph_uses_the_design_cubic_bezier` only tests the pure function, not that frames consume it.

## Q2 — Does it introduce anything?

**Major**
1. Dedicated regression test's pre-fix failure mode is the new `_anim_mode` API, not the pause-snap defect; saved fail-before is against the pre-feature base and errors in the fixture. This is the L18 vacuous-fail-before pattern and the builder docstring repeats the false claim.
2. `NEW-TESTS-CMD` omits four copied test files.

**Minor**
- Stale docstrings still say “footer” (`window.py:683`) and “breathe” (`window.py:439`); no behaviour impact.
- Pausing within the first 50 ms of listening jumps to full bars before reversing (visual only, untested).
- Tab-switch test doesn't distinguish the child-event filter (see above).

No scope creep, no protection violations, no weakened tests beyond the footer-token assertions correctly removed with the footer.

## LESSONS PROPOSED
- A REGRESSION test whose pre-fix failure is a missing *new* attribute proves nothing: assert a pre-existing observable (here `_anim_job is not None`) before any new API. Evidence: `tests/test_logo_mark.py:228` at `c9b8df9`.
- [runner] For a re-audit, fail-before must use the immediate previous builder commit, not the item's pre-feature base: v3-05's run at `70fb832` only proved the fixture could not load.

VERDICT: REJECT: regression test fails pre-fix on new `_anim_mode`, not the pause-snap defect (fail-before run at the pre-feature base), and NEW-TESTS-CMD skips four copied test files.
