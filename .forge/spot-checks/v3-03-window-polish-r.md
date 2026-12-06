# Spot check — v3-03-window-polish-r (risk: high → Architect check, 2026-12-06)

- First escalation (v3-03): my first diagnosis (stale __pycache__) was WRONG. 04-failbefore after-run passed the
  observer assertion and failed the same-run timing ratio (2.22 > 1.6): a load-sensitive REG. The re-run replaced it with
  a deterministic count (2e74ef9). Corrected in the runner inbox.
- Diff 337548a..3b5bd33: widgets.py +103, window.py +136, tests (test_window_polish.py +376). Knob: `border_width=0` on
  the 3 CTkSwitches (CTk's default 3 px ring painted in the parent bg made the knob overhang onto the card). Scroll:
  scrollbar command flushes `update_idletasks()`. Recent rows: plain Tk + ONE AppearanceModeTracker callback.
- Mutation A (temp worktree, "applied: 2"): drop `border_width=0` → `test_V3_03_SWITCH_REG_the_knob_stays_inside_the_track` FAILS.
- Mutation B (temp worktree, "applied: 1"): `_recent_appearance` returns at once → `test_every_recent_row_recolours_with_the_appearance_mode` FAILS.
- Scope: window.py, widgets.py, tests — inside the item. Leaks: none.
