What changed
- `window.py`: `_start_reverse_morph` now cancels the pending forward `anim_tick` job before arming the reverse chain (one job max); refreshed stale "breathe"/"footer" comments. Header mark remains 34 px in the 42 px cell; halo 28.9 → 42.5 px.
- `tests/test_logo_mark.py`: new regression counts live Tk `after` jobs whose script is `anim_tick` (1 armed, 0 after hide); reverse-morph test asserts the pre-existing `_anim_job` before any new attribute; child `<Map>/<Unmap>` filter test; `ANIM_MS >= 34` + per-frame budget; fixture tolerates the pre-feature base (`raising=False`).
- `self_test.py`: asset check loads both PNGs only (no pinned 1039×215).
- `ui_theme.py`: removed unused `ORB_OK/WARN/BAD`.
- No image files changed.

Test radius
- `py -3 -m pytest -q tests/test_logo_mark.py -rf` → 18 passed.
- `py -3 -m pytest -q tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py -rf` → 42 passed, 1 skipped.
- Full `py -3 -m pytest -q -rf` → 332 passed, 2 skipped. (First run had one order/load flake: `test_a_small_wheel_delta_is_not_dropped`; it passed alone, in its file, and in the green full rerun.)
- Per-frame cost: 57.4 ms one-off for 54 pre-rendered frames; 0.171 ms/frame cached swap (max 0.341 ms).
- `py -3 build_exe.py` → 177 MB; exe `--self-test` exit 0: `OK assets -- 2 logo(s) in ...\dist\VoiceCommands\assets`, `RESULT: ok`.

Per-finding replies
1. Major — forward job left pending: fixed + pinned by `after info` count.
2. Major — regression fail-before mode: fixed; pre-existing `_anim_job` asserted first, looping no longer reads `_anim_mode`.
3. Major — NEW-TESTS-CMD omitted four files: fixed below.
4. Minor — stale footer/breathe text and dead ORB tokens: fixed.
5. Minor — self-test exact source size: relaxed to load-only.
6. Minor — loose cost ceiling: now frame-budget relative + `ANIM_MS` pin.
7. Minor — tab-switch test didn't pin the child-event filter: added direct child-widget `<Map>/<Unmap>` test.
8. Minor — pause within the first 50 ms jumps to full bars before reversing: not changed (visual only; would need per-frame interpolation state outside this defect; user judges the look).

## LESSONS PROPOSED
- An animation job chain is only proven single by counting live Tk `after` jobs whose script contains the tick name; `_anim_job is None` cannot see an orphaned chain. (v3-05 audit)

REGRESSION: V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer
REGRESSION-CMD: py -3 -m pytest -q tests/test_logo_mark.py -k V3_05_ONE_JOB_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_logo_mark.py tests/test_self_test.py tests/test_tray.py tests/test_ui_shell.py tests/test_window.py
DONE 252c5ba
