What changed:
- `tests/test_window_responsiveness.py` — major: `test_every_tab_wheel_step_is_os_like` now calls `controller.exit()` in its `finally` (its own `AppController` leaked `vcv-dispatch`). Minors: accurate module docstring; switch-token test reads `SWITCH_OFF`/`SWITCH_ON` via `getattr` (assertion, not `AttributeError`); every test that maps the shared root restores `-alpha` + geometry; theme-save test now asserts `window.apply_message == ""`; `REGRESSION` label kept on the one runner-checked test (hard rule: exactly one).
- `window.py` — `show()` wraps `root.update()` in `try/finally`; `-alpha 1` is unconditional, so a paint raise can never leave the window mapped and transparent.

Per-finding replies:
- MAJOR leaked dispatcher thread — fixed (`controller.exit()`); the auditor's order pair now **2 passed**.
- docstring claimed only one test fails pre-fix / dropped REGRESSION wording — fixed: lists the folded tests measured failing at `8f1f20e` (switch, theme save, retry) and the ones failing by construction (small delta, transparent pre-paint).
- `SWITCH_OFF` AttributeError pre-fix — fixed with `getattr` + assertion.
- shared root left at `-alpha 0` — fixed: alpha and geometry saved/restored in all four mapping tests.
- no `try/finally` in `show()` — fixed in `window.py:501-514`.
- theme test only waited for `apply_running is False` — fixed: also asserts `apply_message == ""`.

Test radius:
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **14 passed**
- order pair (`test_every_tab_wheel_step_is_os_like` then `test_window.py::test_the_exit_request_ends_every_thread_and_destroys_the_root`) → **2 passed**
- `py -3 -m pytest -q -rf` (full suite) → **301 passed, 2 skipped**
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG` → **1 passed, 13 deselected**
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB; `dist\VoiceCommands\VoiceCommands.exe --self-test` → `RESULT: ok` (exit 0).
- Measurements unchanged from the approved fix: scroll 20 → 48 px/notch (50 → 21 notches, same total work); open still ~0.46 s to painted (flash removed, not faster — gate note 6); theme switch 561 → 187 ms plus no listener restart; switches `SWITCH_OFF ("#7c8494", "#6b7280")`, `SWITCH_ON ACCENT_2`, knob `#ffffff` → light knob/off 3.76, off/card 3.76, knob/on 3.65; dark 4.83 / 3.41 / 3.65.

## LESSONS PROPOSED
- A test that builds its own `AppController` must `exit()` it in a `finally`; closing the window does not stop `vcv-dispatch`, and the failure only appears under another file order.
- Pre-fix tests that read a NEW token read it via `getattr` + assertion: a bare attribute read is an `AttributeError` (load-error shape), not the intended fail-before assertion.

REGRESSION: test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG
DONE 9f4fc2a
