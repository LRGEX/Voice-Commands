APPROVE — round 2 cleanly resolves the F17 control-column alignment defect with a live-geometry fail-before proof, all 11 findings pass, guards hold, and the full suite is green at `bfb28a9`.

Notes:
- Round 2 audit verified all 11 items (F11–F17, F31–F33, F38, F40) with file:line evidence, confirmed `icons.py`, `ui_theme.py`, `listener.py`, `controller.py`, `settings.py`, and `CLAUDE.md` untouched, and confirmed `autostart.py` carries only the Gate 1–approved `AVAILABLE_IN_EXE` string.
- Runner-owned full test rerun (`py -3 -m pytest -q`) passed at `bfb28a9` (exit 0), and `tests/test_suite_hygiene.py` passed.
- Minor findings (`confidence_notice_label` / `_set_picker_notice` keeping local hide/show with correct 0 px behavior, editor link `cursor="hand2"` sharing `_link_button`, and Recent Clear reappear pin) are non-blocking.
- Architect follow-up after merge: update `CLAUDE.md:17` ("Play sample" / "Show in folder") and `BUILD.md:183` ("Only in the installed app"), and note that the full suite ran at 763 s (above `testHygiene.maxSuiteSec: 560`).
