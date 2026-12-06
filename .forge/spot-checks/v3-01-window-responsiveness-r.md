# Spot check — v3-01-window-responsiveness-r (risk: high → Architect check, 2026-12-06)

Order: symptom → actual diff 8f1f20e..5ba8f0a (controller.py +57, window.py +182, widgets.py +42, ui_theme.py +7, tests) →
own mutations → packets.

- Highest-risk change: `controller.apply_settings` now restarts the listener only when commands / mic_device /
  model_path differ from `_started_settings` (the config the RUNNING run started with). Read: a stale run is always
  stopped; a failed restart sets `_restart_pending` and a retry starts; a user pause clears pending. `Command` is a
  frozen dataclass → tuple comparison is by value.
- Mutation A (temp worktree, "applied: 1"): `restart = False and …` → `test_add_a_second_command_through_the_form_EDITOR_REG`
  FAILS (a command change must restart).
- Mutation B (temp worktree, "applied: 1"): `restart = True or …` → `test_a_theme_change_saves_the_file_and_starts_no_listener`
  FAILS (a theme change must not restart).
- Window: the root is withdrawn right after creation (before iconbitmap / _build); `show()` = alpha 0 → deiconify →
  update → alpha 1 in try/finally; REG `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap`.
- Scope: inside the amended Gate 1 scope (controller only for the restart guard).
- Packets vs measurements: scroll 20 → 48 px per notch (50 → 21 notches for the Recent list; total work unchanged);
  open: no flash by construction, paint time unchanged (~0.46 s; honest "no faster open" claim); theme: titlebar path
  561 → 187 ms, no listener restart; switch contrast >= 3:1 both themes (light 1.22 before).
- Leaks: none.
