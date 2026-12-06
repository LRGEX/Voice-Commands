## Audit — v3-03-window-polish-r (second/adversarial)

**Q1 — does it fix the item? (PASS, with one reporting gap)**

- **Knob inside the track — PASS.** Root cause is real: CTk `border_width` defaults to 3 and the border ring is painted in the card colour (`ctk_switch.py:200-220` → `draw_engine.py:872-902`; the ring is `border_parts`, filled with `_bg_color`). The fix sets `border_width=0` on all three switches (`window.py:628,960,979`), and `draw_engine.py:917-929` then deletes the ring, so the track is the full rect and the knob is its end cap. I read the drawn bboxes myself in a throwaway worktree: pre-fix light `knob=(-2,0,32,30)` vs `track=(1,2,53,28)` (overhang onto white — the user's screenshot); post-fix knob is inside on both axes, on/off, light/dark. Knob/track contrast is 3.65–3.83 (white vs `#7c8494` / `#3a86e8`, `ui_theme.py:46-47`).
- **Scrollbar drag — PASS.** Fix is `ScrollFrame._scroll_command` = `yview(*args)` + `update_idletasks()`, installed as the scrollbar command (`widgets.py:270-291`). Pre-fix I reproduced the stale row offset in a temp worktree: after `moveto 0.3` each row moved **0 px** while the canvas expected **482 px**; post-fix they move 482 px and `yview()==0.3`. Same command the real drag (`ctk_scrollbar.py:247-262`) and the wheel path use.
- **Theme switch — PARTIAL (reported, not pinned).** Row observers 100→0 and Tk windows 264→100 for 20 rows. My run: 153.9 ms with rows / 137.3 ms empty (ratio 1.12); pre-fix in a temp worktree at 337548a: 214.3 / 111.7 (ratio 1.92). So ~60 ms real improvement, but the ~110–140 ms empty-window floor (CTk's own ~800-widget repaint) is untouched and the ≤150 ms target is marginal; the builder's own normal run recorded 355/327 ms. This matches what Gate 1 condition 4 sanctioned (report numbers, no timing bound), so it is a report item, not a reject.

**Fail-before / new tests**
- `04-failbefore.result.md`: REGRESSION `test_V3_03_THEME_REG…` fails before at `assert observers == []` with **100** observers and passes after — it targets the row-observer defect, not a side detail.
- I re-ran the pre-fix tree with the new test file: `SWITCH_REG` fails at `-2 >= 1` (light, off) — the exact defect; `SCROLL_REG` fails with `old-new = 0` vs `expected 482` — the exact defect. The other new tests' before-modes: recolour fails on `ValueError 'bg'` (old CTkFrame lacks the plain-Tk API) and the reference-row test fails `7 == 8` because it compared a CTkLabel against `._label` — an object-type artefact of the old code, not a look defect; both are evidence-only and pass/fail for the right post-fix purpose.
- No fakes added.

**Commands / results (mine)**
- `py -3 -m pytest -q tests/test_window_polish.py -s` → **5 passed** (printed 153.9/137.3 ms, ratio 1.12, 100 Tk windows).
- `py -3 -B -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG` → **1 passed** (so the escalation's stale-bytecode theory is not reproducible).
- `py -3 -m pytest -q tests/test_activity.py tests/test_window.py tests/test_window_responsiveness.py tests/test_ui_shell.py` → **76 passed**; `tests/test_commands_editor.py` → **16 passed**.
- `py -3 -m pytest -q -rf` → **310 passed, 2 skipped in 256.71 s**; no failures by name.
- Temp worktrees created and removed; tree left clean.

**Q2 — findings (all minor)**
1. Gate 1 condition 9 / WANTED 4: the builder's result **never reports the open-time change** (no ms number), although condition 9 is binding and explicitly asks for it. No product impact found — rows are built lazily only when history exists, and I measured row height 51 px == CTk reference at scaling 1.25 — but the deliverable is missing.
2. The new knob test's ON-state contrast reads `inner_parts` (the OFF colour under the progress fill), not `progress_parts`, so it does not itself prove knob/on contrast. Net coverage is not lost: the existing v3-01 test pins `knob` vs `progress_color` in both themes.
3. Gate 1 condition 3 also says “unregister it on destroy”; the implementation does (`window.py:2716-2721`, `AppearanceModeTracker.remove` swallows `ValueError` for the `close()`+`<Destroy>` double call) but no test pins the unregister.
4. `row_windows < 120` is loose (5/row = 100, so a 6th window/row = 120 just fails, 119 passes); chip geometry is checked only indirectly through row height/fonts, not against a reference CTk chip.
5. `widgets.chip()` is now dead code; minor clutter.
6. Documented known limit (condition 8): a live DPI change does not rescale the plain rows — a small real behaviour regression vs CTk labels, disclosed in the result.
7. No protection violations: diff touches only `window.py`, `widgets.py`, `tests/*`; product is byte-identical to record `e567dfe` (`git diff e567dfe 4e5491a -- window.py widgets.py tests/test_activity.py tests/test_window.py` is empty); `2e74ef9` changes only the theme test.

**Test hygiene:** N/A (not a `test hygiene` item); no mutation proofs required.

## LESSONS PROPOSED
- A contrast assertion must read the item actually painted under the knob: at ON that is `progress_parts`, not the `inner_parts` used for the track bbox.
- Measure a theme switch on an EMPTY window first: the residual floor is CTk's own widget repaint, so “faster” claims need the floor number beside the with-rows number.

VERDICT: ACCEPT
