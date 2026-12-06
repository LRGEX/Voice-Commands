I checked the plan against the item, the re-run notes and the ledger.

- **Baseline fixed:** The regression test now runs against `dev`. On `dev` it fails by a real assertion (`assert 255 == 0`, the old pill logo). It does not fail by a load error. On the record commit it passes.
- **All earlier findings are covered:** The V-arm checks, the bounce-loop check, the single animation job, the restored asset-size check and the reverse morph are all in 73e0487. The investigator ran the two required mutations in a temp copy, and each one fails 2 tests.
- **Scope unchanged:** The 12 files are inside the item's scope. No new code is added.
- **The question about the two minor leftovers:** The project's test rule forbids fixed-millisecond checks, so the per-frame time check must change. Deleting the dead comment is cheap and safe.

APPROVE — reuse the record 73e0487 as planned; clean up the two minor leftovers as described in the notes below.

Notes:
- Delete the dead colour-mix comment at `ui_theme.py:64-65`. Change nothing else in `ui_theme.py`.
- Replace the absolute ms bound in the per-frame test with a deterministic check. CLAUDE.md "Test hygiene" forbids fixed-ms timing checks. Assert that animation ticks reuse the pre-rendered frames: the same image objects, and no Pillow draw call after warm-up. Report the measured cost per frame (one-off ms, mean and max per frame) in the result as evidence, not as an assertion.
- Add no other tests. The suite is at the 320 s hygiene limit (320.29 s). Report the full-suite time from one serial run. The Architect writes a hygiene item if the time goes over the limit.
- In the result, paste the fail-before output of the REGRESSION test on `dev` (`assert 255 == 0`). Also paste the two mutation runs, each with the names of the failing tests.
- The runner copies `self_test.py` as a "test" file. Do not use it as REGRESSION evidence. The asset-size guard is covered by the tests in `test_self_test.py` (:649/:661).
- AFTER-BUILD stays the same: run `py -3 build_exe.py`, then the exe `--self-test`. Paste the `OK assets` line and the RESULT line.
- Both proposed lessons are valid. The Architect moves them to the runner inbox. The builder does not edit `.forge/**` or `CLAUDE.md`.

Recommendation: Approve. Make the per-frame check deterministic, delete the dead comment, and otherwise ship the record code unchanged.
