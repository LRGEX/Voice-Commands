Approve. The plan covers all three open audit findings, and each fix comes with a measured fail-before proof.

APPROVE — fix each finding where the old pin was; size check in `--self-test` only.
Notes:
1. Answer to the investigator's question: do not add a size check to `build_exe.copy_assets`. The build fails when a file is missing, and the `--self-test` after the build checks the size. Keep `build_exe.py` unchanged.
2. Bounce test: read every frame of one full loop cycle, not only the frames that come first. Keep the measured limits (`min <= 0.75*full`, `max/min >= 1.7`). Report the measured min and max per bar.
3. Item note 3 asks for "<= 1 pending job" across pause, resume, hide, show and theme change. Add one sequence test that covers all five actions, with a theme change in the middle, and assert zero jobs after `hide()`. If an existing test already covers this, name it and its line.
4. Self-test: the garbled-PNG FAIL is measured but not pinned by a test. Add a test for a garbled file (the result must be FAIL or a raised error), next to the wrong-size test.
5. In the result, list finding → fix → test → pre-fix mode, as item note 3 asks. Paste the mutation run that disables the bounce loop and makes the new test fail.
6. Lessons proposed: accept both. The Architect adds them to the lessons file.

Recommendation: let the builder start from 252c5ba on `escalated/v3-05-new-logo` with these notes.
