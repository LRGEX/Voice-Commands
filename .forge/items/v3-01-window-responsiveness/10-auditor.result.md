## AUDIT — v3-01 (second, adversarial)

I rebuilt the evidence from the code and my own runs (temp worktree at `8f1f20e`, removed).

### Q1 — does it fix the item?

**1. Scroll — PASS.** Root cause confirmed at the installed source: `yscrollincrement=1` + `-int(delta/6)` = 20 px/notch (`customtkinter/windows/widgets/ctk_scrollable_frame.py:256-278`). Fix is `widgets.py:169-204` (48 px step + sub-notch remainder) and all three scrollers use it (`window.py:659,790,874`; `grep CTkScrollableFrame` shows no unfixed sibling). The runner's fail-before (`08`) is genuine: `assert 20.0 >= 40` at `8f1f20e`, pass at `384502a`; it would catch a revert to stock CTk. The measurable (px/notch and notches vs the list's own height) is machine-independent.

**2. Flash-free open — PASS (flash), not faster (allowed).** `window.py:487-508`: withdrawn/iconic → `-alpha 0` → deiconify → lift → `update()` → `-alpha 1`; visible → `lift()` only. Tk `wm attributes -alpha` is the cited attribute. `"iconic"` is included (pre-fix always deiconified, so lift-only would have regressed a minimised window — fixed and tested). `drain()` guard at `window.py:443-447,485` keeps one 100 ms re-arm (test passes; pre-fix it armed twice). Open remains ~0.46 s to fully painted (gate note 6 allows that; not a defect, but the user's "slow" is not fixed).

**3. Switch contrast — PASS.** `ui_theme.py:44-46`; all three switches use `SWITCH_OFF`/`SWITCH_ON` (`window.py:601-610,924-951`); knob stays `#ffffff`, `ACCENT` untouched. I recomputed WCAG from the real colours: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65 — all ≥3. Pre-fix fails for the defect (dark knob/on 2.75, light knob/off 1.22).

**4. Theme save without restart — PASS.** Guard compares against `_started_settings` (set only in `_start_locked`, `controller.py:321`), fields = exactly what `build_listener` passes (`controller.py:55-60`: commands/mic_device/model_path), stale runs still stopped, save/`_notify`/`RESTART_MESSAGE` untouched (`controller.py:553-618`). Retry-after-failed-restart test exists and fails pre-fix (`listening is False`).

**5. Keep tab switch / clicks / meter / drain — PASS.** Existing assertions only changed where forced by the token (`test_ui_shell.py:323-326`).

### Tests I ran (real CTk, main thread; no app/exe normal start)
- `pytest -q -rf tests/test_window_responsiveness.py` → **14 passed**
- `pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_controller.py tests/test_settings_tab.py` → **54 passed**
- `pytest -q -rf tests/test_commands_editor.py tests/test_commands_cards.py tests/test_mic_picker.py tests/test_activity.py tests/test_smooth_meter.py` → **103 passed**
- Order check: `pytest ...::test_every_tab_wheel_step_is_os_like ...::test_the_exit_request_ends_every_thread_and_destroys_the_root` → **1 failed, 1 passed** (`assert [<Thread(vcv-dispatch…)>] == []`, `test_window.py:535`)
- Pre-fix worktree `8f1f20e` + current test file: **3 failed** for the right reasons (light/dark switch 2.75, theme save factory count 2≠1, retry `listening False`)
- `dist\VoiceCommands\VoiceCommands.exe --self-test --settings <temp> --report <temp>` → **RESULT: ok** (frozen 2.1.0)

**Test quality:** the scroll measure is real event→`yview`, not a mock; the switch test reads real widget colours; no fake accepts any request. Gaps below.

### Q2 — findings

**MAJOR — leaked dispatcher thread; order-dependent failure of an existing test.** `tests/test_window_responsiveness.py:185` builds its own `AppController` (whose `__init__` starts `vcv-dispatch`, `controller.py:161-163`) and the `finally` at `:223-225` only closes the window and resets the theme — never `controller.exit()`. Any run where this file precedes `test_window.py` fails the unchanged `test_the_exit_request_ends_every_thread_and_destroys_the_root` (reproduced above). Fix: `controller.exit()` in that `finally`.

**minors**
- The module docstring (`:9-16`) now claims only `test_V3_01_SCROLL_REG…` "must fail there"; 3+ tests fail pre-fix (switch, theme, retry — measured), and "REGRESSION" was dropped from the two folded tests (`:426`, `:573`). Substance is fine; the documentation is wrong.
- `test_the_switch_tokens_are_the_real_widget_colours` (`:459`) reads `ui_theme.SWITCH_OFF`, which does not exist pre-fix → `AttributeError`, contradicting "never as a load error". Harmless for the runner's `-k V3_01_SCROLL_REG` fail-before, misleading for a full-file one.
- `test_show_is_transparent_until_the_first_paint` (`:263`) and `test_show_of_a_visible_window_only_lifts_it` (`:319`) leave the shared session root at `-alpha 0` (the wrapper forwards 0.0 and never restores); the `test_window.py` park fix does not cover these.
- `show()` has no `try/finally` around `root.update()`; a raise there leaves the window mapped and transparent, and every later `show()` takes the visible branch → permanently invisible until restart.
- `test_a_theme_change_saves…` (`:571`) waits only for `apply_running is False`; a refused restart (`RESTART_MESSAGE`) still writes the file and keeps `starts == 1` + `listening is True`, so the test would pass on a failed apply. Assert the apply result/`apply_message` too.

Scope is clean: 7 files only, no `CLAUDE.md`/`.forge`/listener/design/installer/model edits, no new deps. The no-withdraw titlebar repaint still needs the v3.CP eye check (gate note 5) — unproven, not hidden.

## LESSONS PROPOSED
- A test that constructs its own `AppController` must `exit()` it in a `finally`: the dispatcher thread is not a fixture (and not `windows()`'s job), so a later `dispatcher_threads() == []` test fails under another file order (measured).
- [runner] A builder report with several folded `REGRESSION` tests is checked by fail-before only for the single `REGRESSION-CMD`; require the fail-before to run the whole new test file, or the folded regressions' pre-fix failure is never machine-checked (here 3 of 4 were unverified by the runner).

VERDICT: REJECT: major — `test_every_tab_wheel_step_is_os_like` never exits its controller, leaking a live `vcv-dispatch` thread that fails the existing exit test when the files run in the other order (reproduced).
