## Audit — v3-05 New logo / header animation / footer removal / About logo (final fix round)

### Q1 — Does it fix the item?  PASS
Root cause re-verified in code: `window.py:2651-2665` `_start_reverse_morph` now takes the pending id (`job, self._anim_job = self._anim_job, None`) and `after_cancel`s it **before** scheduling the reverse chain. The other scheduling site is already safe:
- `anim_tick` cancels the id it replaces (`window.py:2669-2681`).
- `_start_animation` has exactly one caller, guarded by `if self._anim_job is None` (`window.py:2523-2525`), so it cannot overwrite a live job.
- `_cancel_animation` clears the stored id (`window.py:2711-2720`); `_reverse_tick` re-arms only after `anim_tick` cleared it.

Grep for sibling arms (`_anim_job = self.root.after`) finds only `_start_animation`, `_start_reverse_morph`, `anim_tick`, `_reverse_tick` — all accounted for. One job at most.

Fail-before judgement: the saved run (`12-failbefore.result.md`, base `70fb832`) fails the ONE_JOB test with **0** jobs, i.e. because the whole animation feature is absent, not because of the two-job defect. I verified the actual defect commit in a throwaway worktree (`git worktree` at `28a01cc`, latest test file copied in, removed + pruned afterwards):
`2 failed … assert 2 == 1` → `['after#6', 'after#5']`. So the test does fail for THIS defect and would catch a re-introduction; the test is valid, only the runner's before-base is weak.

### Test commands + results (read-only role: touched files only)
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → **18 passed** (12.6 s)
- `py -3 -m pytest -q tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py -rf` → **22 passed, 1 skipped** (18.1 s)
- `py -3 -m pytest -q tests/test_window.py -rf` → **20 passed** (27.9 s)
- per-frame cost: `mark frames: 53.0 ms one-off for 54 pre-rendered PIL frames; cached swap 0.103 ms/frame (max 0.239 ms, 36 frames)` — frame budget is `ANIM_MS=50` (20 fps ≤ 30 fps).

### Test-quality note
No accept-anything fakes. `animation_job_ids` counts real Tk `after` jobs whose script is `anim_tick` (deterministic count, L59), and the hide assertion checks the whole job list, not just `_anim_job`. The `getattr` fallbacks are L18 fail-before-safe. Every copied test file that holds tests is covered by the NEW-TESTS-CMD. One before-mode does not fit: the saved base run of `test_V3_05_ONE_JOB_REG_…` fails on feature absence (0 jobs); the real 2-job mode is only reachable at `28a01cc` (verified above).

### Q2 — Introduced anything?
- **minor** — `self_test.py:129-142`: the `1039x215` size guard was removed so the check is load-only. Nothing in the item or tests pins the source size, so this is compliant, but it is a weakened last guard against a wrong-but-loadable PNG; state it in the handoff.
- **minor** — `test_V3_05_REVERSE_REG` dropped its `_anim_mode == "loop"` assertion. Loop mode is still covered by `test_frames_are_scheduled_only_while_visible_and_listening` and the per-frame test; no behaviour is untested.
- **minor** — `test_a_build_without_assets_fails` exercises an empty `assets/` dir, not a missing folder; both take the same `isfile → SystemExit` path.
- No scope creep, no new deps, no destructive/git operations, no outside-repo state touched. Removed `ORB_*` tokens are dead (grep: no remaining references). No protection paths touched; `CLAUDE.md`/`.forge/` untouched.

## LESSONS PROPOSED
- `[runner]` For a fix-on-fix round, run fail-before at the parent of the fix commit, not the item's feature base: the saved run at `70fb832` fails with 0 jobs (feature absent), while the same test at `28a01cc` fails with the real `2 == 1` job defect.

VERDICT: ACCEPT
