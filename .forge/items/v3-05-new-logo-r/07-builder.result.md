## Report

**What changed**
- `tests/test_logo_mark.py`: added OFF V-arm cut-out probes at viewBox (46,59) and (74,59) to the tray test, the 24/256 px mark test, and the bounce test (body/dot probes existed); pinned `BAR_OFFSETS == (9,3,-3)` and added a halo assertion (frame 9 paints outside the body). Added a phase pin.
- `tests/test_ui_shell.py`: added the same two V-arm probes to the UI logo test.
- `self_test.py`: `_check_tray` now draws the ON (bars) image, `on=True`.

**Finding → fix → test → pre-fix/mutation**
1. **MAJOR — OFF V arms unpinned.** Added (46,59)/(74,59) transparent probes in all three mark paths. Mutation `OFF_STROKES=(((60,88),(60,88)),)` → `3 failed` (tray, mark, UI); before mutation `3 passed`.
2. Bounce loop pin (prior finding): `assert _anim_mode == "loop"`, `_anim_frames is _loop_images()`, full 36-frame cycle. Loop-disabling mutation (`window.py` anim_tick loop transition removed) → `FAILED test_V3_05_BOUNCE_REG… assert 'forward' == 'loop'`.
3. `_start_animation` cancel-before-arm (prior): direct second arm → 1 job; sequence test covers pause/resume/theme/hide/show and zero after hide.
4. Asset-size guard (prior): restored `ASSET_SIZE=(1039,215)`; wrong-size test raises.
- Minors: phases now pinned; halo now asserted; per-frame cost measured below; re-show grey-V flash left unchanged (behavioural, outside this defect's blast radius); suite time 320.29 s is a hygiene decision for the Architect.

**Test radius**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py` → **64 passed, 1 skipped**.
- Full `py -3 -m pytest -q -rf` → **336 passed, 2 skipped** in **320.29 s**.
- Per-frame cost: **53.6 ms one-off** for 54 pre-rendered PIL frames; **0.091 ms/frame** cached swap (max 0.101 ms, 36 frames).
- Build + `VoiceCommands.exe --self-test` → `RESULT: ok`, exit 0, including `OK assets -- 2 logo(s) in …\dist\VoiceCommands\assets`.

Working tree clean (only runner-owned untracked `.forge`).

REGRESSION: test_V3_05_TRAY_REG_the_tray_listening_image_is_the_green_bars_mark
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_TRAY_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py tests/test_self_test.py
DONE 73e0487
