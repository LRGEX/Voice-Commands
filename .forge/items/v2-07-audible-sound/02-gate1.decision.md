I checked the plan's code references and they match the source: `sounds.py:29-40`, `controller.py:702`, `window.py:403`, `:892` and `:2751`. The plan stays within the item scope. The root cause is measured: a 30 ms cue with tau 25 ms holds 35x less energy than the tone the user heard. The plan also found a defect in the item spec: a linear fade fails the 5% edge rule, so the builder must use a raised-cosine fade.

APPROVE — recipe confirmed: 150 ms = 75 ms at 660 Hz + 75 ms at 990 Hz, peak 0.5, 5 ms raised-cosine fade in and out on each note.

Notes for the builder:
- Write the fade as raised-cosine only, `0.5 - 0.5*cos(pi*i/fade)`. Never use a linear `i/fade` fade, because the edge test then fails at 6.4% FS.
- Keep the names `click_wav()` and `play_click()`. Change only the docstrings and constants.
- `sound_test_error`: the `vcv-sound` thread only sets it, and the Tk thread reads and clears it in `_render_sound`. Keep it a single attribute assignment. Do not add a lock or a new poll.
- Test-button double press: let a second press start its own `vcv-sound` thread. Make sure no press blocks Tk. Do not add a queue.
- The notice label must stay in its present row. `test_a_sound_pick_over_a_broken_file_is_put_back_and_explained` must stay green.
- Prove that the REGRESSION test fails before the change with the assertion message (30.0 ms < 120 ms). An import error does not count. Run pytest with `-rf` and report any failing test by name.
- AFTER-BUILD: run `py -3 build_exe.py`, then the exe `--self-test --report`. Paste `RESULT ok`. The Architect then plays the approved cue once so the user can confirm it by ear.
- The three proposed lessons are measured. Accept them into the inbox when the item closes.

Recommendation: run the builder with this exact recipe. After the build, play the cue once for the user to confirm by ear.
