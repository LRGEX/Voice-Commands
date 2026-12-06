## Q1 — does it fix the item?

**Claim 1, scrolling: PASS.** Root cause is CTk 6.0.0's own handler: `-int(event.delta / 6)` = 20 px for a 120-delta notch with `yscrollincrement=1` (`ctk_scrollable_frame.py:256-278`). Fix is `widgets.py:169-204` (`SCROLL_STEP_PX = 48`, remainder accumulation for sub-120 deltas) and all three scrollers use it (`window.py:659, 790, 874`; `grep CTkScrollableFrame` shows no un-fixed sibling). Fail-before (`08-failbefore.result.md`): `8f1f20e` → `assert 20.0 >= 40` (1 failed), `384502a` → pass; it fails *because* of the stock step and would catch a revert to `ctk.CTkScrollableFrame`.

**Claim 2, flash-free open: PASS.** Pre-fix `show()` was `deiconify(); lift()` with no paint (`git show 8f1f20e:window.py:457-463`) — the WM maps before Tk paints. Now `window.py:499-509`: `-alpha 0` → `deiconify` → `lift` → `update()` → `-alpha 1`, visible-branch only `lift()` (no blink), `iconic` restored (pre-fix bug). Root bg is `ui_theme.WIN` (`window.py:378`) and CTk scroll canvases take the parent bg (`ctk_scrollable_frame.py:94-98, 135-143`) — pinned per mode by `tests/test_window_responsiveness.py:389-421`. `-alpha` is `wm attributes` in tkinter (`__init__.py:2040-2054`).

**Claim 3, switches: PASS.** `ui_theme.py:44-46` `SWITCH_OFF = ("#7c8494","#6b7280")`, `SWITCH_ON = ACCENT_2`, `ACCENT` untouched; all three switches use them (`window.py:604, 927, 946`). I recomputed from the real colours: light knob/off 3.76 (was 1.22), off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65 — all ≥ 3:1.

**Claim 4, theme switch: PASS.** CTk's withdraw is gone via the class flag + instance `_windows_set_titlebar_color` (`window.py:117, 383-388, 2921-2944`; `ctk_tk.py:276-331`), DWM attribute 20/19 read back in both themes and on a live `_set_appearance_mode` call. Listener no longer restarts: `controller.py:554-562` compares commands/mic_device/model_path against `_started_settings`, which is exactly what `build_listener` (`controller.py:55-60`) hands `Listener` (`listener.py:248-258`); atomic `settings.save` and `_notify()` unchanged; stale runs still stopped. `drain` guard + one 100 ms re-arm: `window.py:443-447, 483`.

**Tests I ran** (real CTk, main thread; temp worktrees only, removed):
- `pytest -q -rf tests/test_window_responsiveness.py` → **14 passed**
- `pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_controller.py` → **44 passed**
- `pytest -q -rf` (TEST-CMD) → **301 passed, 2 skipped**, exit 0
- Pre-fix tree (`git worktree` at `8f1f20e` + HEAD test file, deleted after): `6 failed, 1 passed` — the switch-contrast, no-listener-restart, small-wheel, alpha-sequence and minimised-window tests all fail *for the defect* (light knob/off 1.22; listener starts 1→2; 0 px for small deltas); only the already-visible `show()` pin passed.
- `dist\VoiceCommands\VoiceCommands.exe --self-test --settings <temp>` → **RESULT: ok** (frozen, 2.1.0, model + grammar + tk + tray OK).

**Test quality:** no fake of the thing under test; the switch test reads real `button_color`/`fg_color`/`progress_color`; the scroll measurable is machine-independent (px per notch / notches vs the list's own height).

## Q2 — introduced?

**MAJOR — test leak / order-dependent failure.** `tests/test_window_responsiveness.py:183` builds its **own** controller and the `finally` at `:222-224` only does `window.close()` + `set_appearance_mode("dark")` — never `controller.exit()`. `AppController.__init__` starts the `vcv-dispatch` thread; only `exit()` (`controller.py:383-390`) stops it. Reproduced:
`py -3 -m pytest -q tests/test_window_responsiveness.py::test_every_tab_wheel_step_is_os_like tests/test_window.py::test_the_exit_request_ends_every_thread_and_destroys_the_root` → **FAILED tests/test_window.py::test_the_exit_request_ends_every_thread_and_destroys_the_root** (`assert [<Thread(vcv-dispatch…)>] == []`); the same file with that one test deselected + the exit test → **14 passed**. Every other inline controller in `tests/` exits in a `finally` (e.g. `test_settings_tab.py:402`). The default alphabetical order hides it (green), so it is green in CI but red for a natural reorder.

**Minors** (no behaviour impact, worth a line each):
- `test_show_is_transparent_until_the_first_paint` / `..._visible_window_only_lifts_it` leave the *shared* session root at `-alpha 0` (wrapper forwards 0.0, no restore) — safe direction only, but it is the leak the `test_window.py:483` fix just removed.
- `show()` has no `try/finally` around `update()`: a `TclError` there would leave the window transparent (self-heals on the next `show()`).
- `apply_theme` writes the DWM attribute twice (once via CTk's tracker, once explicitly) — harmless.
- The `-alpha` citation points at tkinter's `wm_attributes` source, which does not itself list `-alpha` (the Tk 8.6 `wm` manual does).

Nothing else: only the 7 in-scope files changed (`controller.py`, `window.py`, `widgets.py`, `ui_theme.py`, 3 test files); no `CLAUDE.md`, `.forge/`, listener, design layout, installer or model change; no new dependency (stdlib `ctypes`/`sys`); the exe self-test is real and ok.

## LESSONS PROPOSED
- A test that constructs its own `AppController` must `exit()` it in a `finally`: the dispatcher thread is not a fixture and outlives the test, so a later `dispatcher_threads() == []` assertion fails when files run in another order.
- A test that wraps `root.attributes("-alpha")` to keep a mapping transparent must restore the real alpha afterwards, or the shared session root stays invisible for every later module.

VERDICT: REJECT: major — `test_every_tab_wheel_step_is_os_like` never exits its controller, leaving a live `vcv-dispatch` thread that fails the existing `test_the_exit_request_ends_every_thread_and_destroys_the_root` when the two files run in the other order (add `controller.exit()` to the finally).
