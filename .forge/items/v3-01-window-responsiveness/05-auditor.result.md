## Q1 — Does it fix the item?

**1. Scrolling — PASS.** Root cause confirmed at source: `ctk_scrollable_frame.py:247-249` pins `yscrollincrement=1` (px) on Windows and `:256-278` `_mouse_wheel_all` scrolls `-int(delta/6)` = 20 units per 120 notch. Fix `widgets.py:173-193` (`ScrollFrame`, 48 px) wired into all three scrollers (`window.py:645, 776, 860`); `grep CTkScrollableFrame` shows no other scroll implementation in the app.

**2. Open flash — PASS.** `window.py:487-494`: alpha 0 → deiconify → lift → `update()` → alpha 1, only when withdrawn; already-visible only lifts. Test fails pre-fix (recorded sequence was `[('deiconify',)]`, no `alpha 0`).

**3. Switch contrast — PASS.** `ui_theme.py:44-47`, all three switches (`window.py:585-590, 908-914, 928-934`). Whitespace-corrected ratios I recompute from the tokens match the comment (light knob/off 3.76, off/card 3.76, off/win 3.50, knob/on 3.65; dark 4.83 / 3.42 / 3.71 / 3.65). Test fails pre-fix on **two** counts: light knob/off 1.22 **and** dark knob/on 2.75 (`ACCENT #4c9eff` with a white knob is itself <3:1) — so the `ACCENT_2` ON-track change is required, not scope creep.

**4. Theme switch — PASS (behaviour), FAIL (pinning).** Guard `controller.py:550-625` compares only `commands / mic_device / model_path`, which is exactly what `build_listener` (`controller.py:55-57`) hands `Listener.__init__`. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-stop are unchanged; `_started_settings` set in `_start_locked` (`controller.py:321`) matches Gate-note 1. The CTk withdraw win is real: class-level patch of `tkinter.Wm.withdraw/deiconify`, mapped root, `apply_theme()` → pre-fix `['withdraw','deiconify']`, post-fix `[]`. See major 1: no test catches a re-introduction.

## Tests I ran

- `py -3 -m pytest -q -rf` → **296 passed, 2 skipped** (206 s), no failure.
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **9 passed**.
- Runner's `04-failbefore` covers only `-k V3_01_SCROLL_REG` (20 px → 48 px): valid, targets this defect.
- I ran the other 8 new tests myself on a temp `git worktree` at `8f1f20e` (removed): **7 failed, 2 passed**. Failing for the right reason: alpha sequence absent, light knob/off + dark knob/on <3, `starts 1→2`, retry leaves `listening False`, nested drain arms twice. The 2 passes are `test_root_and_every_scroll_canvas…` (documented pin, legitimate) and the titlebar test (major 1).

## Q2 findings

**MAJOR 1 — vacuous test.** `tests/test_window_responsiveness.py:304-345` (`test_the_titlebar_is_coloured_dark_and_light_without_a_withdraw`) asserts `calls == []`, but it **passes on the pre-fix tree** (I ran it there: `1 passed`). It never maps the root, and CTk withdraws via `super().withdraw()` (`ctk_tk.py:285`), which no instance-level patch of `root.withdraw` can see; on a withdrawn root CTk never deiconifies. So the only test named for the theme-switch flash fix proves nothing, and the class flag (`window.py:117`) is unpinned. Fix: map the root first (`map_hidden()`), and/or patch `tkinter.Wm.withdraw/deiconify` at class level — with either, the pre-fix tree records `['withdraw','deiconify']` (probe above).

**MAJOR 2 — regression: `show()` no longer restores a minimised window.** `window.py:487` only deiconifies when `wm_state() == "withdrawn"`. Probe (off-screen alpha-0 root): mapped → `iconify()` → `show()` gives `iconic` **after** the fix vs `normal` **before**. The tray's "Open window" on a minimised window now silently does nothing. Fix: run the alpha sequence whenever `wm_state() != "normal"` (`-alpha 0` on an iconic window is harmless), else lift.

**minor**
- `show()`'s `root.attributes("-alpha", 0.0)` is outside any `try` (a TclError would break opening) — wrap it like the icon call.
- Session-scoped root is left at `-alpha 0.0` after `test_show_is_transparent…` (the wrapper forces 0.0, the `finally` does not restore) and after `tests/test_window.py:485`; harmless (windows stay hidden) but it leaks test state.
- `notches <= 25` is DPI-dependent (content scales, the 48 px step does not): 21 here at 1.25 scaling, would exceed 25 near 1.5-2.0. `moved >= 40` is the robust half; derive the notch bound from `content/48` in-run instead.
- `ScrollFrame` copies CTk's wheel branch verbatim — a CTk upgrade changing `_mouse_wheel_all` diverges silently (no fallback if the private API changes).
- `ctk.CTk._deactivate_windows_window_header_manipulation = True` at import is process-global; any future `CTkToplevel` would lose its titlebar colouring (documented, no toplevel today).
- `test_the_switch_tokens…` fails pre-fix only as `AttributeError` (token pin, fine — noted for the record).

Scope is clean: only `controller.py` (amended), `window.py`, `widgets.py`, `ui_theme.py`, tests (`git diff --stat`); no `CLAUDE.md`, no `.forge/`.

## LESSONS PROPOSED
- [runner] Fail-before with `-k <one test>` leaves the rest of the new file unchecked: here 8 of 9 new tests were never run pre-fix, and one of them passes there (vacuous).
- An instance-level patch (`root.withdraw = …`) never sees a `super().withdraw()` inside the library: pin an absence where the call is made (class-level patch, or the mapped state).
- Changing "deiconify always" to "deiconify only when withdrawn" silently drops restore-from-minimise: probe the iconic state beside the withdrawn one.

VERDICT: REJECT: titlebar/no-withdraw test passes on the pre-fix tree (vacuous), and show() no longer restores a minimised window (iconic stays iconic).
