## Q1 — Does it fix the item?

**Scroll — PASS.** Root cause verified in the installed lib: `ctk_scrollable_frame.py:254-258` pins `yscrollincrement=1` on Windows and `_mouse_wheel_all` (`:260-278`) scrolls `-int(delta/6)` = 20 px per 120-notch. `widgets.py:173-205` (`SCROLL_STEP_PX=48`, remainder accumulation) replaces that on the real canvas path; all three tabs use `widgets.ScrollFrame` (`window.py:664,795,879`), no `CTkScrollableFrame` left. Failure is real: `12-failbefore.result.md` shows `one notch moved 20.0 px` before, pass after.

**Open (tray) — the alpha sequence is right, but the fix introduces a worse mapping path — FAIL.**
`show()` (`window.py:489-518`) correctly does alpha-0 → deiconify → `update()` → alpha-1 only for withdrawn/iconic, and the new `finally` restores alpha on a paint raise. Tk `-alpha` cite is valid.
**But** `window.py:117` sets `ctk.CTk._deactivate_windows_window_header_manipulation = True` at import. That flag does not only silence the appearance-switch titlebar call — it also silences the constructor's withdraw (`ctk_tk.py:277-286`, called from `__init__:79`). Measured in a throwaway process:
- flag off (pre-fix): `ctk.CTk()` → `withdrawn`, `ismapped 0`; after `update_idletasks()` still withdrawn/0.
- flag on (what window.py does): `ctk.CTk()` → `normal`, `ismapped 0`; after `update_idletasks()` → `normal, ismapped 1, viewable 1, alpha 1.0` (I parked it off-screen + alpha 0 only for safety; mapping is what I measured).

`StatusWindow._build()` calls `self.root.update_idletasks()` at `window.py:573`, and `self.root.withdraw()` is only at `window.py:400`. So construction maps a 480×660, alpha-1, default-position root on screen before hiding it — at app startup in production, and on every `own_root=True` build in the suite. That is a new startup flash (the user's own symptom) and a violation of the item's rule "mapped only when fully transparent AND off-screen" / "never show a VISIBLE window". Fix: withdraw (or alpha-0) immediately after `window.py:377`, before `_build`, and pin `winfo_ismapped()==0` through construction.

**Switch contrast — PASS.** Recomputed from `ui_theme.py:46`: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65 — ≥3:1 in both. Pre-fix light SURFACE_3/white is 1.22. Tokens are read back from the real widgets, not from the constants.

**Theme save without restart — PASS.** `_restart_fields` = (commands, mic_device, model_path) exactly matches `build_listener` (`controller.py:55-60`) → `Listener.__init__` (`listener.py:248-258`); theme/sound are excluded, sound still applied via `self.sound_on_trigger`. Baseline is `_started_settings` (set in `_start_locked`), so the failed-restart retry and stale-stop behave as gate note 1 requires.

## Tests run
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **14 passed** (19.7 s).
- `py -3 -m pytest -q -rf` → **301 passed, 2 skipped** (198 s). No failures, no `-rf` names.
- Fail-before: not re-run; read `12-failbefore.result.md` (1 failed at 20.0 px before, 1 passed after).

## Test-quality note
The scroll REG is a real CTk measurement (real canvas, px of content, machine-independent) and fails for this defect. Folded tests are not mocks of the unit: contrast is computed from real `button_color/fg_color/progress_color`; the theme test counts real listener-factory starts; the retry drives a real stuck run; the DWM/withdraw test now patches `tkinter.Wm` class methods, which CTk really calls (`super().withdraw()` at `ctk_tk.py:284`, `self.deiconify()` at `:325`) — not the vacuous instance patch of the last round. Gaps: nothing asserts unmapped-through-construction (the blocker), and the geometry cleanup does not truly restore (below).

## Q2 — findings

- **BLOCKER — construction maps an opaque, on-screen window.** `window.py:117` flag + `window.py:573` `update_idletasks()` before `window.py:400` `withdraw()`. Production startup flash; every `own_root=True` test maps a visible window on the desktop (rule L46/item mapping rule). Add `self.root.withdraw()`/`-alpha 0` before `_build()` and a `winfo_ismapped()==0` pin.
- **MINOR — geometry cleanup double-scales.** Tests save `root.wm_geometry()` (raw px) and restore with `root.geometry(saved)`, which CTk re-scales (`scaling_base_class.py:144-156`; window scaling is 1.25 on this PC), so the "restored" size grows ×1.25. Harmless only because every later build re-sets geometry; not a real restore.
- **MINOR —** `show()`'s `try` wraps only `update()`; a raise in `deiconify()`/`lift()` leaves alpha 0 with no reset (and no test covers the new `finally`).
- **MINOR —** `tests/test_window.py:483+` maps at alpha 0 but ends opaque off-screen; intent respected, letter of the mapping rule not.

## LESSONS PROPOSED
- A CTk class flag can change more than the method you target: `_deactivate_windows_window_header_manipulation` also skips CTk's constructor withdraw (`ctk_tk.py:277-286`), so the first `update_idletasks()` maps the root — withdraw before `_build`.
- The "mapped only transparent + off-screen" rule must cover construction: assert `winfo_ismapped()==0` through `StatusWindow.__init__`, not only before `deiconify()`. (Both propose untagged/project entries; the first auditor reached the same conclusion independently.)

VERDICT: REJECT: blocker — window.py:117's CTk titlebar flag skips the constructor withdraw, so StatusWindow._build's update_idletasks (window.py:573) maps an opaque on-screen window before the trailing withdraw (window.py:400), flashing at startup and in every own_root test.
