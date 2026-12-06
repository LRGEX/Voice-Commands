# Spot check — v3-05-new-logo-r-r (risk: high → Architect check, 2026-12-07)

- Three runs: v3-05 escalated (3 audit REJECT rounds, converging: reverse morph, timer leak, loop pin), v3-05-r escalated
  "test cannot fail" (PRE-FIX = record code while the finding was a missing test — Architect item error; `forge rerun`
  also copied the parent's PRE-FIX, runner inbox), v3-05-r-r accepted in round 2 (round 1: widget-level image pin missing).
- Mutation (temp worktree at 427bfd3, "applied: 1"): `self.mark_label.configure(image=image)` → `pass` →
  `test_frames_are_scheduled_only_while_visible_and_listening` and `test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars`
  FAIL. Auditors also ran: dot-only OFF_STROKES, loop-disabling, About `configure(image=…)` deletion — all caught.
- Scope: icons.py, window.py, tray images, build_exe.py (assets), self_test.py (OK assets + size), tests — inside the item.
- Leaks: none. The user judges the look (v3.CP).
