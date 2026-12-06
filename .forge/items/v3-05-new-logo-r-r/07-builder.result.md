## Result — v3-05-new-logo-r-r (correction round)

**Finding (audit major) — widget-level image wiring unpinned.** Fixed by reading the rendered image back from the widget, not only the cache.
- `tests/test_logo_mark.py`: new helper `assert_widget_shows_mark()` asserts `window.mark_label.cget("image") is window._mark_image`; called after the first forward job (`test_frames_are_scheduled…`), after error (same test), and after one full bounce cycle (`test_V3_05_BOUNCE_REG…`).
- About: `test_about_shows_developed_by_and_the_real_logo` now asserts `window.about_logo_label.cget("image") is image`.

**Mutation proof (temp worktree, removed):**
- Delete `self.mark_label.configure(image=image)` (`window.py:2752`) → **2 failed**: `test_frames_are_scheduled_only_while_visible_and_listening`, `test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars` (`assert None is <_WindowImage>`).
- Delete `self.about_logo_label.configure(image=image)` (`window.py:1172`) → **1 failed**: `test_about_shows_developed_by_and_the_real_logo`.

**Gate 1 notes:** dead `ORB_*` colour-mix comment already absent in this tree (`ui_theme.py` diff shows removal); per-frame test already deterministic (cached-object identity + no `draw_mark` after warm-up, measured cost printed only). No other edits.

**Fail-before on `dev` (25225f0, `04-failbefore.result.md`):**
```
FAILED tests/test_logo_mark.py::test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
E       assert 255 == 0
1 failed, 21 deselected
```

**Test radius (serial):**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → 22 passed (20.58 s).
- `py -3 -m pytest -q -rf` (whole suite) → **336 passed, 2 skipped** in 342.23 s (over the 320 s hygiene limit; Architect writes the hygiene item).

**AFTER-BUILD:**
```
OK assets -- 2 logo(s) in ...\dist\VoiceCommands\assets
RESULT: ok
```
`py -3 build_exe.py` succeeded (177 MB, `dist\VoiceCommands\VoiceCommands.exe`), exe `--self-test` exit 0.

## LESSONS PROPOSED
- A rendered image needs a widget-level pin: deleting `configure(image=…)` passed 33 tests until `label.cget("image")` was asserted (both header and About).

REGRESSION: test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
DONE 04ee52d
