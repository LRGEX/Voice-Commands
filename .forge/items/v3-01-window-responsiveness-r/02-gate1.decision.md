The investigator's evidence holds up. The iconbitmap-time check is a real regression test: it fails on the record code and passes after the fix. A check of `winfo_ismapped()==0` after construction proves nothing, because the record code's trailing `withdraw()` already makes it 0. The real risk is the titlebar colour: on a root that has never been shown, the DWM write may go to a window handle that Tk replaces at the first show.

APPROVE — accept the iconbitmap-time `state == "withdrawn"` test as proof that blocker 1 is fixed; the withdraw goes right after the root is obtained, not "before `_build`".

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests, and `controller.py::apply_settings` ONLY for a restart guard. The restart guard and its tests stay as in the original Gate 1 notes 1–2. The tests include the one-line fix at `tests/test_window.py:483+`. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, `app.py`, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Carry the original Gate 1 notes 1–7 (`.forge/items/v3-01-window-responsiveness/02-gate1.decision.md`).
2. Withdraw the root immediately after `StatusWindow` gets it, on BOTH paths: the root it creates and a root passed in. Do this before `title`, `geometry` and `iconbitmap`. Keep the trailing `withdraw()`.
3. Titlebar risk: on Windows, Tk can create the wrapper window handle only at the first map. A DWM write on a never-mapped root can then be lost.
   - Add a test: construct (withdrawn) → `show()` (off-screen, alpha 0) → `DwmGetWindowAttribute` on the real wrapper handle. Run it for dark and light.
   - If the value does not match the theme, re-apply the DWM attribute in `show()` before alpha goes to 1. Report which case you measured.
4. Read `app.py` and report whether anything maps the shared root before `StatusWindow` withdraws it. Do not edit `app.py`. If something maps it, report this under "OPEN" and do not hide it.
5. Regression tests as planned: `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` (own root and shared root, dark and light), `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises`, and `test_geometry_restore_round_trips`. For the geometry test, state that it cannot fail before the fix, and give the 600→750 measurement as the evidence.
6. Mapped tests: replace `geometry(saved)` with `wm_geometry(saved)` at all 5 sites. End every mapped root withdrawn at alpha 0, then destroy it.
7. Do not change the titlebar flag, the 48 px scroll step, the switch tokens, the no-restart theme guard, the drain or the meter.
8. Report the 5 findings as a list: finding → fix lines → test name → failure before the fix. Paste the full `pytest -q -rf` summary (baseline: 301 passed, 2 skipped). Paste the exe `--self-test` RESULT.

Recommendation: run the builder with these notes. Check the titlebar read-back after `show()` first, because it is the one open risk.
