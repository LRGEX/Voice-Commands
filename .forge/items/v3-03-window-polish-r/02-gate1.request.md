# Gate 1 request — item v3-03-window-polish-r (2026-12-06T17:45:44.447Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v3-03-window-polish-r (re-run of v3-03-window-polish) — v3-03 Window polish — a visible toggle knob in the light theme, no duplicated elements on a fast scrollbar drag, a faster theme switch
Architect: no PRE-FIX — escalation class "REGRESSION-CMD fails at the builder commit e567dfe7" does not prove the code wrong; add PRE-FIX: escalated/v3-03-window-polish by hand if the record code is the true pre-fix
TIER: 2
KIND: code
risk: high
USER-SPEC: user 2026-12-06 I28 ("approved"), on the installed v3-01 build with a screenshot: "the light theme toggle still white", "dragging the scroll bar introduces duplication of elements when fast dragging", "switching dark to light or vice versa it's not instantaneous". The design (design/ui-v2.html, I13) stays: same look and layout; the design's switch has the knob INSIDE the track (CSS lines 66-70).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on the installed build, dev c7059dd):
1. Light theme: every CTkSwitch knob is white (`button_color` "#ffffff"). In CTk the knob is larger than the track and
   sticks out past its edges, so where it overlaps the card it is white on white: an OFF switch looks like a grey
   half-circle ("Sound on trigger" in the user's screenshot). v3-01 checked knob vs track and OFF track vs card, but NOT
   knob vs the card behind it — an Architect item gap (v3-01 item, fold 1, WANTED 5).
2. Dragging the scrollbar fast duplicates elements (stale copies of rows/cards stay painted for a moment). The mouse
   wheel is fine (v3-01: 48 px step).
3. Switching Dark <-> Light is visibly not instant (v3-01 measured: titlebar 187 ms + `set_appearance_mode` ~356-363 ms
   + ~165 ms repaint over ~790 Tk windows).

WANTED:
1. Knob visible in BOTH themes, ON and OFF: measured WCAG non-text contrast >= 3:1 between the knob and EVERY colour it
   touches when drawn — its track AND the card/background behind any part of the knob that is outside the track.
   Prefer the design's look: knob fully INSIDE the track (CTk geometry: e.g. `switch_height` / `button_length` /
   `border_width` with border = track colour — cite the installed ctk_switch.py / draw_engine.py lines), else a knob
   colour with the contrast. State the final geometry and colours.
2. Fast scrollbar drag: MEASURE the cause (cite CTk's ctk_scrollable_frame.py scrollbar command path; count redraws per
   drag step; Tk windows in the scrolled content). Fix so no stale copies remain visible: e.g. coalesce scroll commands
   to one per idle pass, `update_idletasks()` after each canvas move, or lighter rows (fewer Tk windows per Recent row:
   v3-01 investigator measured 14 Tk windows per row, CTk label 3.3-4.4 ms vs plain Tk label 1.2-1.6 ms per map) if the
   look stays the same. Prove the chosen fix with a measurable (redraw count / pending damage after a burst of
   scrollbar moves), not a screenshot.
3. Theme switch: measure the split again; target <= 150 ms to a fully repainted window, or explain the floor with
   numbers and make the switch ONE clean change (e.g. paint at alpha 0 then show, if that is shorter than the visible
   partial redraw — measure both).
4. If lighter Recent rows / Commands cards fix 2 and 3, apply them with the same look; report the open-time change too
   (v3-01: ~0.46 s to paint).
5. Keep: v3-01's open (no flash), the 48 px wheel step, the theme save without listener restart, the meter, tab
   switching, clicks, every existing test.

ARCHITECT NOTE (v3-02b investigator, measured): `window._clear()` calls `gc.collect()` (window.py ~2720), ~60-65 ms on
every editor/list rebuild — check whether it is on the theme-switch or scroll path before other fixes.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py`, tests.

TESTS (real CustomTkinter on the main thread; a window may be mapped only fully transparent AND off-screen and is always
withdrawn at alpha 0 afterwards; L56, L57):
- knob: for every CTkSwitch, dark + light, on + off: read the real drawn geometry (canvas item coords of knob and track)
  and colours; assert contrast >= 3:1 knob/track and knob/card wherever the knob extends beyond the track (or assert
  the knob is fully inside the track). REGRESSION: fails before the fix in light theme.
- scrollbar drag: a burst of N scrollbar `command` calls (moveto) — the measurable the investigator proves (e.g. one
  canvas move per idle pass, no pending stale region) — fails before the fix.
- theme: time to a fully repainted window, before vs after, as a same-run ratio (v3-00 style, L55); the listener is
  still not restarted.
- all existing tests green (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` -> RESULT ok (paste it). The Architect installs with
the user's OK; the user judges the look at v3.CP.

OUT OF SCOPE: recognition, listener, controller, the installer, the design's colours/layout/texts beyond the switch
knob, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, show a VISIBLE window, or
touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-03-window-polish, escalated — REGRESSION-CMD fails at the builder commit e567dfe7 (exit 1: F [100%] ================================== FAILURES =================================== ___________ test_V3_03_THEME_RE)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-03-window-polish/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
- The escalation was NOT a code defect: the runner's fail-before after-run at e567dfe failed with OLD-code behaviour
  (100 CTk observers), but the same REGRESSION-CMD passes at e567dfe in a fresh worktree (1 passed; whole
  test_window_polish.py 5 passed) and in the main checkout (1 passed). Cause unproven (HYPOTHESIS: stale __pycache__).
- Reuse the record code: `escalated/v3-03-window-polish` commit e567dfe (knob inside the track with border_width=0,
  scrollbar command flushed with update_idletasks, plain-Tk Recent rows + one appearance callback). Bring it onto this
  branch (e.g. `git cherry-pick e567dfe`), verify it, and keep the same REGRESSION test name/command.
- Before you finish: delete stale bytecode is NOT allowed outside your work tree rules, so instead run the
  REGRESSION-CMD once with `py -3 -B -m pytest ...` and once normally, and paste both results.
- Carry Gate 1's notes from .forge/items/v3-03-window-polish/02-gate1.decision.md.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-03-window-polish-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
