APPROVE — plan verified; 1-line re-scope to `self_test.py:120` approved

AMENDED SCOPE: `icons.py`, `tray.py`, `self_test.py` (line 120 only: remove `on=True` from the `icon_image` call), tests. The header animation, `window.py` and the build are unchanged.

Notes for the builder:
- Yes, delete `on=True` at `self_test.py:120` so `tray.icon_image` has no stale callers and `--self-test` / `tests/test_self_test.py` stay green.
- In `tests/test_logo_mark.py`, run the full V probe set (both arms `(46, 59)` & `(74, 59)`, dot `(60, 88)`, outer-bar `(36, 60)`, centre `(60, 60)`, and per-state body colour) across ALL three tray states (`listening`, `paused`, `error`), not only `listening`.
- For the `.ico` check: at 256 px assert both V arms, the V dot `(60, 88)`, outer-bar `(36, 60)`, centre `(60, 60)`, and green body; at 24 px use the investigator's measured LANCZOS tolerances (both arms `< 32`, body `(16, 60)`).
- State in the result which `on` parameters/kwargs were removed, include the `py -3 build_exe.py` + exe `--self-test` `RESULT ok` output, and include a `DOCS FOR ARCHITECT` note to update `CLAUDE.md:17` ("tray STILL: grey V paused / green bars listening" → green V listening / grey V paused / red V error).
