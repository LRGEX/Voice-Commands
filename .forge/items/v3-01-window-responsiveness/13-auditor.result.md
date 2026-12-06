## Q1 — Does it fix the item?

**Scroll step — PASS.** `widgets.ScrollFrame._mouse_wheel_all` (widgets.py:181-204) replaces CTk's `-int(delta/6)=20 px` (installed `ctk_scrollable_frame.py:256-278`) with `-int(remainder/120*48)` plus remainder accumulation, calling the same `_parent_canvas.yview("scroll", step, "units")`. All three tabs use it (window.py:664,795,879; no `CTkScrollableFrame` left in window.py). Regression targets the real defect: `12-failbefore.result.md` shows 20.0 px pre-fix → `assert 20.0 >= 40`, and it passes now (48 px). Small-delta path also correct (120×delta −1 accumulates to 48 px).

**Open flash — PASS for the tray-open path.** `show()` (window.py:489-518) does alpha-0 → deiconify → `update()` → alpha-1 only for withdrawn/iconic, lift-only otherwise; `finally` restores alpha. Root + all three scroll canvases carry the theme bg before the first map (window.py:377; test reads real `bg`, dark+light). Tk `wm attributes -alpha` cited.

**Switch contrast — PASS.** `SWITCH_OFF=("#7c8494","#6b7280")`, `SWITCH_ON=ACCENT_2` (ui_theme.py:41-46). I recomputed the 3:1 check from the hex values: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83, 3.41, 3.71, 3.65 — matches the docstring; pre-fix light 1.22 / dark off 1.27 / knob-on 2.75.

**Theme switch without listener restart — PASS.** `_restart_fields` = (commands, mic_device, model_path) exactly matches `build_listener` (controller.py:55-60) → `Listener.__init__` (listener.py:248-258); those are the only settings-derived fields. Baseline `_started_settings` is set in `_start_locked` (controller.py:319-320), not `self.settings`, so the failed-restart retry works. `_restart_pending`, stale-stop and `_notify()` preserved.

## Tests I ran (all green)
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **14 passed**
- `tests/test_window.py tests/test_ui_shell.py` → **32 passed**
- `tests/test_controller.py tests/test_settings_tab.py tests/test_commands_editor.py` → **38 passed**
- `tests/test_activity.py tests/test_smooth_meter.py tests/test_tray.py` → **54 passed**
- `tests/test_mic_picker.py tests/test_app.py` → **36 passed**
174 passed, 0 failed, no `-rf` failures. (I did not run the full suite; builder/runner owns that.)

**Test quality:** SCROLL_REG is a real CTk measurement, not a mock of the thing under test, and fails for this defect. Switch test reads real `button_color`/`fg_color`/`progress_color` and computes contrast from them (not the constants); theme test counts real listener-factory starts. Only the scroll test was runner-fail-before verified; the folded ones fail pre-fix by construction (tokens absent → assertion; pre-fix apply restarts → starts 2; pre-fix `show()` writes no alpha) per the pre-fix source at 8f1f20e2. Gap: nothing checks mapping **during construction** (see Q2).

## Q2 — Findings

**MAJOR (blocker-candidate): the titlebar flag makes construction map an opaque, on-screen window.**
`window.py:117` sets `ctk.CTk._deactivate_windows_window_header_manipulation = True`. That flag also short-circuits CTk's *constructor* `withdraw()` (ctk_tk.py:277-286) — not just the appearance switch. Measured: a fresh `ctk.CTk()` is now `state=normal, alpha=1.0`, and `update_idletasks()` maps it (`winfo_ismapped()==1`). `_build()` calls `self.root.update_idletasks()` at **window.py:573**; the trailing `self.root.withdraw()` is only at **window.py:400**. Probe on the real `StatusWindow`: `BEFORE withdraw: wm_state=normal ismapped=1`. Production (`StatusWindow(root=None)`) and every `own_root=True` build (test_window_responsiveness.py:195,384,422,456,488,525,573; test_ui_shell.py:308; test_window.py:517) therefore map a 480×660, alpha-1 window at the default position before hiding it — a new startup flash and a direct violation of the item's rule "a window may be MAPped only when fully transparent (`-alpha 0`) and placed off-screen" / "never show a VISIBLE window". Pre-fix CTk withdrew in `__init__`, so this is a regression. Fix: `self.root.withdraw()` (or `-alpha 0`) immediately after line 377, before `_build`; add a test that `winfo_ismapped()` stays 0 through construction.

**Reported, not a reject reason:** "faster to fully painted" is unmet (~0.46 s; gate note 6 explicitly allows it) — belongs on v3.CP.

**Minor:** startup DWM write is only indirectly pinned (I verified `dark_mode=1` right after `__init__`); `test_ui_shell.py` had to re-aim `progress_color` ACCENT→SWITCH_ON (justified, ACCENT pinned); dark off-track #6b7280 is a visible move from the design's surface-3 (required for 3:1).

## LESSONS PROPOSED
- A CTk class flag can change more than the method you are replacing: `_deactivate_windows_window_header_manipulation` also skips CTk's constructor `withdraw()` (ctk_tk.py:277-286), so the root maps on the next `update_idletasks()` — withdraw it yourself before building.
- The "mapped only transparent + off-screen" rule must cover construction, not just `deiconify()`: assert `winfo_ismapped()==0` through `StatusWindow.__init__`.

VERDICT: REJECT: major — the CTk titlebar flag skips CTk's constructor withdraw, so StatusWindow maps an opaque on-screen window during _build (window.py:573) before its trailing withdraw() (window.py:400), flashing at startup and in every own-root test.
