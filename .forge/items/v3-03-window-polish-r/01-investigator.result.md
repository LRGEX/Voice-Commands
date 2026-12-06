```
ITEM / TIER
v3-03-window-polish-r (re-run of v3-03-window-polish) / Tier 2, KIND code, risk high.

SYMPTOM
All 3 reproduced by measurement, on read-only `git archive` copies in %TEMP% (pre = dbc4fd1, record = e567dfe);
the repo was never touched (HEAD 337548a, `git status --porcelain` = only the runner's .forge files before/after).
1. Knob: pre, every CTkSwitch light+dark/on+off draws knob `[-2,0,32,30]` vs track `[1,2,53,28]` (inside=False,
   a 3 px overhang each end + 2 px top/bottom over a border ring painted in the card colour → white-on-white).
   Post: knob `[-2,0,32,30]` (on `[22,0,56,30]`) inside track `[-2,-1,56,31]`, all 3 switches, both themes/states.
2. Scroll: pre, right after `_scrollbar._command("moveto",0.3)` (yview 0.000→0.300, content 482 px) the 20 row
   windows still sit at their OLD y: lag 482.00 px = exactly the scroll distance; the command itself costs 0.01 ms
   (nothing settles). Post: lag 0.00 px, command 7.79 ms; 30 movetos = 154.9 ms (5.2 ms each), final yview 0.290.
3. Theme: pre `apply_theme` with 20 CTk rows 233.5 ms vs 123.2 without (ratio 1.895); post 154.5–163.9 vs
   127.1–134.8 (ratio 1.15–1.29), the list callback itself 24–35 ms; zero-row floor 127–135 ms.
Escalation reproduced exactly once: the REGRESSION failed on the RATIO only, 1.6166 > 1.6. Then 10/10 normal,
5/5 under 4 CPU hogs, 5/5 whole file, 5/5 `-B`. Pre-fix tree + the new tests fails at the observer assert (100).

ROOT CAUSE
MEASURED. (a) Knob: window.py:628/:959/:978 in e567dfe add `border_width=0`; CTk's default is 3
(ctk_switch.py:75) and the border ring is filled with the parent bg because border_color defaults to transparent
(ctk_switch.py:223-229), so the knob overhangs onto the card: white #ffffff vs light card 1.0:1. With
border_width=0 the knob becomes the track's cap; contrast measured: knob/off 3.76 light, 4.83 dark, knob/on 3.65
(white vs progress #3a86e8). Track: off #7c8494 light / #6b7280 dark.
(b) Scroll: CTkScrollableFrame binds the scrollbar straight to `canvas.yview` (ctk_scrollable_frame.py:60-62) and
CTkScrollbar sends one `moveto` per motion (ctk_scrollbar.py:262); a Tk canvas moves drawn content at once but its
window items only on the next idle pass. widgets.py:275-283 wraps the command: `yview(*args)` then
`update_idletasks()` (wheel at :306 uses the same helper). Tk windows in the list 264 → 104 (13 → 5 per row).
(c) Theme: CTkBaseClass._set_appearance_mode does `_draw()` + a full `update idletasks` per registered widget
(ctk_base_class.py:220-223); 20 CTk rows = 100 observers. e567dfe draws rows from plain Tk widgets with ONE
AppearanceModeTracker callback (window.py:772-775, :2696-2714, unregistered :2716-2721, close :552); total Tk
windows 492 → 332.
(d) THE ESCALATION IS THE TEST, NOT THE CODE, and not stale bytecode: the pasted after-run log in
04-failbefore.result.md fails at tests/test_window_polish.py:275 (`assert ratio <= 1.6`, 231.1/104.0 = 2.22).
The observer assert is line 266 and PASSED (0 observers). An old window.py would have failed line 266 with 100.
MEASURED: the ratio is not load-stable (1.15, 1.29, 1.62, 2.22) while the observer count is deterministic 0.
_clear()'s gc.collect() is not on the theme/scroll path (not called by apply_theme).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `git cherry-pick e567dfe` (record code; direct child of dbc4fd1, dev has no source change since). Product:
  window.py:628,959,978 (`border_width=0`), widgets.py:275-306 (ScrollFrame flush), window.py:2635-2721 (plain rows
  + Chip + one list callback).
- Fix the flake in the SAME REGRESSION: keep `assert observers == []` (line 266) and the
  `_recent_appearance_callback is not None` check as the hard, deterministic fail-before (100 → 0); REPLACE the
  `ratio <= 1.6` assert (line 275) with a deterministic count: 20 rows add ≤ 5 Tk windows each (< 120 for the list;
  pre 264). Keep the with/without measurement as a reported number (optionally a gross ≥ 2.0 guard, never the
  fail-before). This is the only change needed for the escalation.
- REGRESSION name/command unchanged: `test_V3_03_THEME_REG_recent_rows_add_no_appearance_work`,
  `py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG`.
- I ran it at e567dfe as instructed: normal → `1 passed ... in 2.66s`; `py -3 -B` → `1 passed ... in 2.67s`.
  Pre-fix: `FAILED ... [100] observ`, assertion at line 266, 1 failed.
- Must stay green: test_window_responsiveness.py (48 px step / no-flash open / save without listener restart),
  test_activity.py, test_window.py (I ran these three on e567dfe: 64 passed), test_ui_shell.py,
  test_commands_cards.py, and the full suite at the builder. All Gate 1 conditions 1-9 are in e567dfe; condition 7
  (ratio ≤1.6) is the one this plan amends.

ALTERNATIVES CONSIDERED
- Knob colour instead of geometry: to clear 3:1 against the white light card (Y=1.0) AND the #7c8494 track (0.229)
  the knob must be near-black (Y≤0.043) in light mode — loses the design's white knob and still leaves a 3 px notch
  outside the pill. Rejected.
- `after_idle` coalescing of scrollbar commands (the item's suggestion): coalesces nothing (queued motion events
  run between idle passes — 30 queued motions → 31 applies per the record) and cannot move the window items before
  the idle pass. Rejected for the flush.

RISK / BLAST RADIUS
- border_width=0 is drawing-only: must not change SWITCH_OFF/SWITCH_ON, the white knob, 44×24, corner_radius 12,
  the header layout or any other widget's look.
- ScrollFrame serves all 3 tabs; the flush runs `update_idletasks` inside a Tk callback (pending idle work runs
  earlier). The 48 px wheel step, the sub-notch remainder and `moveto` positions (0.3 → 0.3 both trees) must not
  change; test_V3_01_SCROLL_REG pins them.
- Plain rows get no CTk widget scaling, so a live DPI/monitor change does not rescale them (known limit, Gate 1
  cond 8); they MUST be recoloured by the one callback on every mode change (system flip) and the callback
  unregistered on destroy/close.
- The test change is assertion-only: the observer count stays the pre-fix discriminator.

QUESTION FOR ARCHITECT
Gate 1 condition 7 (ratio ≤1.6) is the assertion that flaked at e567dfe — do you accept replacing it with the
deterministic observer + Tk-window assertions (ratio kept as a reported number) in this re-run? My recommendation
is yes; keeping 1.6 risks a repeat of this escalation, and the record's own after-run proves the observer assert
already passed (so "stale __pycache__" is contradicted by the log).

## LESSONS PROPOSED
- [runner] The fail-before after-run log is authoritative: at e567dfe the observer assert (test line 266) passed and
  the RATIO assert (line 275, 231/104=2.22) failed. Old bytecode would have failed line 266 with 100 observers.
  Check which assertion line failed before naming a stale-cache cause.
- A theme ratio whose numerator is per-widget Tk `configure` calls is not stable: 1.15–1.29 typical, 1.62 once,
  2.22 in the runner's after-run, while the observer count stayed 0. Put the deterministic count in the REGRESSION
  and report the ratio only.
- CTkSwitch's default border_width=3 paints its ring in the parent bg (ctk_switch.py:75,223-229), so a knob taller
  than the track overhangs onto the card; border_width=0 makes the knob the track's cap
  (knob [-2,0,32,30] inside track [-2,-1,56,31]).
- A plain-Tk Recent row is 5 Tk windows (13 for the CTk row; whole window 492→332) and 0 appearance observers
  (20 CTk rows = 100): that, not the titlebar, is the theme-switch lever.
```
