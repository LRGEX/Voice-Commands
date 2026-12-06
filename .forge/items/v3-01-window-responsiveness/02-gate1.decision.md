Preamble: the plan matches the measurements and the folds. Two points need a decision: the `controller.py` edit, and the open strategy. I checked `controller.py:544-580`. The listener does not read the sound setting, because `controller.py:670` reads `self.sound_on_trigger` live. A guard on commands, mic and model is therefore correct, but only if it compares against the right baseline (see note 1).

APPROVE — controller guard allowed (re-scope); open strategy = alpha-0 paint; keep-mapped park rejected.

AMENDED SCOPE: `window.py`, `widgets.py`, `ui_theme.py` (switch tokens `SWITCH_OFF` / `SWITCH_ON`, both themes; `ACCENT` unchanged), tests (including the one-line park + alpha-0 fix at `tests/test_window.py:483`), and `controller.py::apply_settings` ONLY for a restart guard. The listener restarts only when a field changes that the listener reads at start (commands, mic_device, model_path), or when a stale run exists. Atomic save, `_notify()`, `RESTART_MESSAGE` and the stale-run stop stay unchanged. No other controller, listener or recognition change. Installer, design layout/texts and the model folder stay out of scope.

Notes for the builder:
1. Guard baseline: compare against the settings the RUNNING listener started with, not `self.settings`. `apply_settings` overwrites `self.settings` before the restart, even when the restart fails. After a failed restart, a retry with the same settings would then skip the restart and report success while the old hotkeys still run. Keep that baseline in the controller and set it in `_start_locked`. Add a REG test: failed restart → retry with the same settings → restart happens. Always stop a stale run, whatever the diff.
2. Take the restart field list from what `_start_locked` / the listener factory actually reads. Cite the lines. Do not trust the list in this note.
3. `show()`: do the alpha-0 → deiconify → update → alpha-1 sequence only when the window was withdrawn. If the window is already visible, only lift it, so there is no blink. Cite Tk `wm attributes -alpha` (Tk docs or the tkinter source).
4. `show()` calls `root.update()` from inside `drain()`. Prove `drain` cannot run re-entrantly, and that the 100 ms re-arm is unchanged.
5. Titlebar flag: set `_deactivate_windows_window_header_manipulation` before the root is created. Then your own DWM call must also colour the titlebar at startup for every theme. Read the DWM attribute back in a test (`DwmGetWindowAttribute`) for dark and light. Report whether the titlebar repaints without a withdraw. If it does not, say so: do not hide it.
6. Open speed: this plan removes the flash but does not make the open faster (~0.46 s). Do not claim "faster open" in the result. Report the measured before/after. The user judges the feel at v3.CP; lighter Recent rows can become a follow-up item.
7. Switch colours: state the final hex values and the ratios read back from the widgets, for dark and light, on and off.

Recommendation: run the builder with the amended scope; put the open-speed gap on the v3.CP checklist.
