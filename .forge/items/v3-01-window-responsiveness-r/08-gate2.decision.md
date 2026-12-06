I checked the gate request, the builder result and the Gate 1 decision. Both audits ACCEPT and found no blocker and no major. The runner re-ran the full suite at `a22738c`: 305 passed, 2 skipped. The regression test fails before the fix and passes after it. The builder built the exe, and the exe `--self-test` gave `RESULT: ok`. The Gate 1 re-scope approved the change to `controller.py`, so it is not scope creep. CLAUDE.md has no gate-rule section, so I applied the item's rules and the Gate 1 notes.

APPROVE — both audits ACCEPT, full suite and exe self-test green, open-blocker regression proven fail-before; minors go to the backlog.

Notes:
1. Backlog (minor): the construct test records the state only at `iconbitmap`. Also check the state at `_build`'s `update_idletasks` (`window.py:581`).
2. Backlog (minor): add a test for a `--show` start with a saved light theme. The current pre-map theme test applies the theme by hand.
3. Backlog (minor): `_restart_pending` stays set after a failed restart and the end of that run. A later change to commands can then start a listener while the app shows "paused". Clear it on an explicit pause, or pin this as the intended retry with a test.
4. Backlog (minor): the class flag at `window.py:117` applies to the whole process, and the `SWITCH_ON=ACCENT_2` token differs from the design's `--accent`. Tell the user about both at checkpoint v3.CP.
5. Docs: put the builder's "DOCS FOR ARCHITECT" wording into CLAUDE.md. It covers `widgets.ScrollFrame` and the new `show()` sequence.
6. Install the new build only with the user's OK. The user judges the feel at v3.CP.

Recommendation: merge `a22738c`, file the four minors as one follow-up item, and ask the user before installing.
