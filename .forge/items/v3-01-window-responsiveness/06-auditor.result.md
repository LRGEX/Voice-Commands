## AUDIT — v3-01 (second, adversarial)

**Reviewer note:** I did not read the builder/investigator reports; all evidence below is from the diff, the code, my own runs, and my own temp worktree at `8f1f20e` (created and removed under `/tmp`; the repo was not modified).

### Q1 — does it fix the item?

**1. Scroll — PASS.** Root cause is confirmed at the installed source: `ctk_scrollable_frame.py:256-258` pins `yscrollincrement=1` on Windows and `:264-278` turns a 120-delta notch into `-int(delta/6)` = 20 units = 20 px, so a 1606 px list needs ~50 notches. `widgets.py:172-193` (`SCROLL_STEP_PX = 48`, `int(delta/120*48)`) widens only that step and keeps CTk's `_shift_pressed`/`_check_if_valid_scroll` semantics; all three tabs now use `widgets.ScrollFrame` (`window.py:645,776,860`). Measured by the test: 20 px/notch → 48 px/notch. Per-step *cost* is untouched (no cheaper rows); that matches the item's "e.g." and gate note 6's follow-up.

**2. Open — PASS for the withdrawn path, FAIL for the minimized one.** `window.py:487-492` does alpha 0 → deiconify → lift → `update()` → alpha 1 only for `wm_state() == "withdrawn"`, else `lift()` only (`:493-494`). Pre-fix always called `deiconify()`. **`lift()` does not restore an iconic window** — proved on this PC with a plain Tk root (alpha 0, `+32000+32000`): `mapped: normal / iconify: iconic / lift: iconic / deiconify: normal`. The window has a titlebar (`minsize` only, no `overrideredirect`/`resizable(False)`), so "minimize, then tray → Open window" leaves it minimized — a regression in the exact function under change, and no test covers `iconic`.

**3. Switch contrast — PASS.** `ui_theme.py:46-47`; I recomputed WCAG from the real token pairs: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65; pre-fix light knob/surface-3 1.22; `ACCENT` knob/on 2.75 (so `SWITCH_ON = ACCENT_2` is the minimal reachable change). `ACCENT` itself is unchanged and still pinned by `test_ui_shell.py:325`.

**4. Theme save without restart — PASS.** `controller.py:553-563` compares `(commands, mic_device, model_path)` — exactly what `build_listener` (`:55-60`) hands `Listener.__init__` (`listener.py:248-258`); `_started_settings` is written in `_start_locked` (`:321`), `_restart_pending` clears on a real stop/start (`:322,342`). Atomic save, `_notify()`, `RESTART_MESSAGE`, stale-stop are unchanged. Pre-existing command-change tests (`test_commands_editor.py:89-121`, `test_commands_cards.py:189-224`) still prove the positive control.

### Tests I ran

- `py -3 -m pytest -q -rf` → **296 passed, 2 skipped** (3:01). No failures by name.
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **9 passed**.
- My own before-tree run (`git worktree add --detach … 8f1f20e`, after test files copied, then removed) of the 5 non-scroll new tests: **4 failed, 1 passed** — scroll (`20.0 < 40`), switches, theme-restart and retry fail for the right defect; `test_a_drain_inside...` also fails pre-fix (`[100,100]`). **`test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw` PASSES pre-fix.**

### Test-quality note (the big one)

The titlebar test is **vacuous for the claim in its own docstring** ("the absence of a withdraw/deiconify"). It patches `root.withdraw` / `root.deiconify` instances (`test_window_responsiveness.py:319-343`), but CTk's path calls `super().withdraw()` (`ctk_tk.py:284-288`) and `self.state(...)` (`:318-325`), which bypass instance attributes — so the 561→187 ms withdraw it is supposed to guard is invisible to it. It passes on the pre-fix tree (DWM attribute 20 read back correctly, set by CTk itself), i.e. it cannot catch a re-introduced withdraw/stutter. The scroll test's fail-before mode is genuine (`test_window_responsiveness.py:161`); the stack-token and drain tests are genuine too.

### Q2 findings

**major** — `window.py:487-494`: a minimized ("iconic") window is treated as "already visible"; `lift()` leaves it iconic (measured). Pre-fix `deiconify()` restored it. Untested.
**major** — `tests/test_window_responsiveness.py:304-349`: as above, the only test for gate note 5's "without a withdraw" passes pre-fix; the theme-switch speed fix has no effective pin.
**minor** — `show()`'s `else` (already visible → lift only, no blink) is untested; the alpha test forces `-alpha 0.0` for every call, so it cannot observe the visible path either.
**minor** — `tests/test_window.py:483-488` leaves the shared session root at `-alpha 0.0` / `+32000+32000` without restoring it; later tests on that root are silently invisible.
**minor** — `_deactivate_windows_window_header_manipulation` also suppresses CTk's titlebar update on a live OS dark/light change in "system" mode; `_set_titlebar_colour` is only called from `__init__` and `apply_theme`.
**minor** — `ScrollFrame` duplicates CTk's private wheel handler (version-locked) and drops deltas `< 3`; scroll regression covers only the Activity tab.
**minor** — `test_the_switch_tokens...` asserts constants against constants; the file docstring's "every test fails as an assertion" is inaccurate (the titlebar test does not fail pre-fix).
**Unproven, needs a visible check (no test can settle it):** whether the DWM attribute repaints the visible titlebar without CTk's withdraw — that is the v3.CP eye check gate note 5 asks about.

## LESSONS PROPOSED
- Patching a Tk *instance* method does not observe a library's `super().method()` call: CTk withdraws via `super().withdraw()`/`self.state(...)` (ctk_tk.py:284-325), so a no-withdraw pin must wrap the Tk layer (`tkinter.Tk.withdraw`/`wm state`) or assert the real widget/window state change.
- A `if wm_state() == "withdrawn" else: lift()` shortcut loses the pre-fix `deiconify()` contract for "iconic"; state-branching fixes need a case per real wm state (normal/iconic/withdrawn/zoomed), measured.

VERDICT: REJECT: tray-open no longer restores a minimized window (show() takes the lift-only branch for "iconic"; measured), and the titlebar "no withdraw" test passes pre-fix because it patches methods CTk bypasses.
