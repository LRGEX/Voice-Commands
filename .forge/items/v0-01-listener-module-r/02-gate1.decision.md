I read the gate request, the ledger, and the first run's gate-1 decision. The repo-root `CLAUDE.md` has no gate rules, so I checked the plan against the item scope, the ledger's standing rules and the first gate-1 notes. The first run escalated only because it edited `CLAUDE.md`. The investigator measured the recorded branch: 6 tests pass. The recognition decisions match the old script on all three test recordings, and the timed read cannot drop audio. The plan re-applies only the 11 code paths and leaves out `CLAUDE.md` and `.forge/`. This is the correct fix.

APPROVE — PRE-FIX stays at dev HEAD 3e78a61; no re-scope.

Notes (binding on the builder):
1. **PRE-FIX answer.** Yes. The PRE-FIX is dev HEAD `3e78a61`, where the conftest import fails with `ModuleNotFoundError: listener` (EXIT=4). Do not set PRE-FIX to `escalated/v0-01-listener-module`. That branch is green, so it cannot show the failure.
2. **How to apply.** Copy only the 11 non-`.forge` paths from 597ccd2 onto dev. Do not merge, check out or wholesale-apply the escalated branch. Before you commit, run `git status`. It must show no change to `CLAUDE.md` and no deleted or changed file under `.forge/`.
3. **First gate-1 notes still apply.** Notes 1, 2, 3, 4, 5, 6, 7, 9 and 10 of `.forge/items/v0-01-listener-module/02-gate1.decision.md` stay binding. In note 8, only the `.gitignore` and `requirements-dev.txt` bullets stay. The `CLAUDE.md` bullet is VOID.
4. **Single read path.** The mic callback and the test feeder thread must both put chunks into the same queue. The loop must read only through `get(timeout=READ_TIMEOUT)`. The auditor checks this against note 2.
5. **Docs.** Put the proposed `CLAUDE.md` "Files" wording in the result under "DOCS FOR ARCHITECT". The Architect applies it after accept.
6. **Lessons.** Accept all 3 proposed lessons. Lesson 1 is tagged `[runner]` and goes to the runner lessons.

Recommendation: Run the builder now. Have the auditor check the `git status` from note 2 and the single read path from note 4.
