## Q1 — Does it fix the item?

- **Construction / white-flash blocker — PASS.** `window.py:385` withdraws the root immediately after it is obtained, before `title`/`geometry`/`iconbitmap`/`_build`; `window.py:391` pins the class flag on the concrete root; the trailing withdraw at `window.py:408` remains. The new REG test fails at 9f4fc2a with `('normal', 0, '1.0')` at the `iconbitmap` call and passes after (`04-failbefore.result.md`: before exit 1, after exit 0). My own read-only construction probe with a real controller gave `state=withdrawn, ismapped=0, viewable=0` after `StatusWindow.__init__`, for the created root.
- **Scroll — PASS.** `widgets.py:173-202` replaces CTk's Windows `-int(delta/6)` (20 px) with a 48 px, remainder-accumulating handler; all three tabs use `widgets.ScrollFrame` (`window.py:672,803,887`). `test_V3_01_SCROLL_REG...` (>= 40 px per notch, <= 25 notches), `test_every_tab_wheel_step...` and `test_a_small_wheel_delta...` pass. The prior round measured 20 px/notch on the record code.
- **Open — PASS.** `window.py:495-520` does alpha 0 → deiconify/lift → `update()` → alpha 1, all inside `try/finally`; a visible window only lifts, minimised takes the map branch. `test_show_is_transparent...`, `test_show_of_a_visible...`, `test_show_restores_a_minimised...`, `test_V3_01_SHOW_REG...` pass.
- **Pre-map theme background / titlebar — PASS.** `test_root_and_every_scroll_canvas...` reads the real Tk `bg` in dark and light; `test_the_titlebar...` and `test_a_system...` read DWM attribute 20; `test_a_theme_change_never...` records no Tk withdraw/deiconify. Independently verified that `iconbitmap` creates the wrapper handle before the first map, so the cached `hwnd` in the titlebar tests is not stale.
- **Switch contrast — PASS.** `ui_theme.py:46-47`; measured ratios light knob/off 3.76, off/card 3.76, knob/on 3.65; dark 4.83 / 3.41 / 3.65. `test_switches...` reads the real `button_color`/`fg_color`/`progress_color`.
- **Theme save without listener restart — PASS.** `controller.py:554-618`; `_restart_fields` is exactly `commands`, `mic_device`, `model_path`, matching `build_listener` (`controller.py:55-60`). `test_a_theme_change...` shows factory starts 1 → 1 and the file theme light.
- **Tab/click/drain/meter — PASS.** Existing tests stay green; `_draining` prevents the second 100 ms chain, pinned by `test_a_drain_inside_a_drain...`.

## Tests run

- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **18 passed** (23.50 s).
- `py -3 -m pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_commands_editor.py` → **48 passed** (63.09 s).
- `py -3 -m pytest -q -rf` → **305 passed, 2 skipped** (195.95 s). No `-rf` failures.
- Fail-before read from `04-failbefore.result.md`: `test_V3_01_CONSTRUCT_REG...` exit 1 before (`AssertionError: ('normal',0)`), exit 0 after. It fails for the actual blocker, not a side detail.

## Test-quality note

The construct REG uses the real CTk class flag and a fake `iconbitmap` that calls no Tk, so the recorded state is the proof; it is not a mock of the unit. The scroll test measures real canvas content movement, not time; the contrast test computes WCAG ratios from real widget colours; the theme test counts real listener-factory starts; the retry test drives a real stuck controller. Mapped windows are alpha 0 and off-screen; shared session roots end withdrawn at alpha 0. Gaps are listed below. The runner's re-run fail-before covers only the construct test; the other new tests are pins from the earlier rounds except `SHOW_REG`/geometry.

## Q2 findings

- **No blocker, no major.**
- **minor — construction REG only pins `iconbitmap`.** The withdraw is at `window.py:385`; the test records state only at the fake `iconbitmap`, never at `_build`'s `update_idletasks` (`window.py:581`). A future move of the withdraw to after `_build` would still pass the test while restoring the flash. Instrument `update_idletasks` or assert unmapped at that point.
- **minor — pre-map theme test applies the theme manually.** `test_root_and_every_scroll_canvas...` calls `window.apply_theme(mode)`; `StatusWindow.__init__` still builds under `settings.DEFAULT_THEME` and `_render_theme` returns while `controller.theme is None`. The tray-open path loads the saved theme while hidden, but a saved-light `--show`/`--paused` startup is not covered. A saved-light `--show` probe would settle it.
- **minor — reverting a failed restart.** Probe: after a failed restart (pending=True), applying the *previously started* settings returns `(True, None)` with `_restart_pending=True` and no listener. The approved same-settings retry works; clarify whether reverting should resume. Arguably correct while paused.
- **minor — doc line drift:** test docstring cites `window.py:585` (actual 581) and `ctk_tk.py:96`; no behaviour impact.

## LESSONS PROPOSED

- A constructor-mapping regression must pin the first mapping call (`iconbitmap` / `update_idletasks`), not post-construction state: the trailing withdraw masks the flash.
- A UI-only apply guard needs a test for reverting to the previously started settings, not only the same-settings retry.

VERDICT: ACCEPT
