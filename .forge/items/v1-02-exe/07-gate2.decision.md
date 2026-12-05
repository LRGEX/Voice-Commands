Gate 2 for v1-02-exe passes. The repo-root CLAUDE.md contains no gate rules, so I checked the item against its scope, the standing rules in the ledger and the audit.

- **Audit:** verdict ACCEPT. The full suite has 158 passed and 1 skipped. The runner re-ran `py -3 -m pytest -q` with exit 0. The slow build test passed when run with `VCV_BUILD_TEST=1`.
- **Fail-before:** the run is valid. It failed on the raw relative model path, which is the defect this item fixes.
- **Frozen exe:** the auditor built it and ran `--self-test`. All checks were OK and the exit code was 0. A broken settings file gave exit 1. The folder size is 177 MB.
- **Code spot-check:** `listener.py:71-88` (`app_dir` and `resolve_model_path`) matches scope point 1. The resolver is used at `listener.py:225`, `controller.py:360` and `self_test.py:71`. No other place builds a `Model`.
- **Scope:** all 5 scope points are done. The audit found no scope creep and no changes to protected or forbidden files. The repo has no leftover `build/` or `dist/` folders.
- **Gaps (minor, not blockers):**
  - No test covers the model load at `controller.py:360`, which the exe uses.
  - No test covers the self-test failure path (exit 1).

APPROVE — scope complete, audit ACCEPT, 158/1 green, frozen self-test proven; carry two test gaps into v1-03.
v1-03 must add two tests:
- A fake-`Model` test of `controller._load_model_in_background` that checks it receives the resolved model path.
- A self-test run with a broken settings file that checks for exit 1 and `RESULT: failed`.
Apply the builder's "DOCS FOR ARCHITECT" text to CLAUDE.md. Update pending task 4: the .exe is built, but Start.bat and the VBS still start `pyw -3 app.py`.

Recommendation: Merge v1-02, then start v1-03-exe-startup with the two extra tests added to its scope.
