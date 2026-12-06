## Q1 — Does it fix the item completely?

**PASS.** I verified the root cause in code (not the message):

- **Mark E / both states in code**: `icons.py:57-61` (OFF V + dot, ON bars), `icons.py:97` `draw_mark` (rounded body + cut-outs, 4× supersample, LANCZOS), `icons.py:142` `mark(on=…)`, `icons.py:148` `write_ico` draws the ON mark at 256 px. No image file is generated; the design values (viewBox 120, rx 28, stroke 14, `#8a9099`/`#3ddc84`) are present.
- **Window header + animation**: `window.py:184-185` (`MARK_SIZE 34`, `ANIM_MS 50` = 20 fps), `window.py:2472` `_sync_animation`, `window.py:2538`/`2562` pre-rendered loop/morph, `window.py:2455` `<Unmap>` → `_minimised`, `window.py:2463` predicate (visible + listening + not minimised + not closed). Reduced motion is read once per arm (`window.py:238`). Paused/hidden/minimised take `_cancel_animation` + `_show_still` (`window.py:2622`), so no timer survives. The old orb/breathe code is gone; `window.py:518` is the only mark colour source.
- **Footer removed**: `window.py:649` builds header/tabs/body only; `_build_footer` no longer exists; row 2 is the growing body.
- **About logo**: `window.py:1100` row "Developed by" + logo, `window.py:1129` CTkImage created on first paint, `window.py:1142` `app_dir()/assets` with LANCZOS to 16 px; a missing file returns None and cannot raise.
- **Ship/self-test**: `build_exe.py:85` `copy_assets` fails when `assets/` or either PNG is missing (SystemExit) and copies beside the exe; `self_test.py:129` loads both from `listener.app_dir()/assets`.
- **Tray**: `tray.py:69` still images, ON bars / OFF V / error V; tooltip unchanged.

**Commands/results (run by me)**
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → **14 passed** (twice; 9.7 s / 11.2 s)
- `... tests/test_tray.py tests/test_self_test.py` → **11 passed, 1 skipped**
- `... tests/test_ui_shell.py` → **11 passed**
- `... tests/test_window.py` → **20 passed**
- `... tests/test_activity.py tests/test_window_responsiveness.py` → **44 passed**
- `py -3 app.py --self-test --report %TEMP%\vcv-st-report.txt` → exit 0, `RESULT: ok`, `OK assets -- 2 logo(s) in …\assets`
- Fail-before (`04-failbefore.result.md`): REG fails pre-fix at the exact defect (`assert 255 == 0` on the old pill) and passes after — valid, not a tautology. The other new tests error pre-fix on new API; the `self_test` test passes pre-fix because `self_test.py` is copied into the before tree (evidence-only, not claimed as regression).

**Test-quality note**: real Pillow/CTk, real asset files, reduced motion injected, mapped window transparent + off-screen. No accept-anything fakes. Coverage gaps are minors (below).

## Q2 — Findings

**blocker/major**: none.

**minor**
1. No test pins the "<= 30 fps" cap (`ANIM_MS >= 34`); a regression to 10 ms would pass the suite. `test_ui_shell.require_shell` only checks `ANIM_MS` exists.
2. `test_the_per_frame_main_thread_cost_is_measured` asserts `average < 0.25 s` while the measured cost is ~0.093 ms — a ~2700× ceiling that cannot catch a real regression (L55 spirit).
3. "self-test without assets reports FAIL (exit 1)" is only unit-tested via `_check_assets` raising; no end-to-end FAIL-line/exit-code pin.
4. "either PNG missing" is only tested as an empty `assets/` folder (the loop covers one-missing, but not tested).
5. `copy_assets` runs after PyInstaller and the 121 MB model copy, so a missing logo wastes the full build before failing (item only requires failure).
6. Stale text: `window.py:408` ("…and the breathe"), `window.py:650` ("…and footer"); `ui_theme.ORB_OK/WARN/BAD` are now dead.
7. `self_test._check_assets` pins the exact source size (1039×215), beyond "both files load".
8. Visual approximations (linear morph instead of cubic-bezier, immediate reverse on pause) are within the Gate 1 note; the user judges the look.

SCOPE: edits stay inside the listed files plus `BUILD.md` (consistent with prior build changes); no new committed images; installer already ships `SourceDir\*` recursively (`VoiceCommands.iss:126`).

VERDICT: ACCEPT
