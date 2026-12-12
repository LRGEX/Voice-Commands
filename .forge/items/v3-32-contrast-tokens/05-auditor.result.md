## Q1 — Does it fix the item completely? PASS

**F6 (FAINT)** — `ui_theme.py:45` now `("#646a77", "#8b93a1")`. Recomputed with the WCAG formula from the shipped constants: light WIN 5.06 / SURFACE 5.43 / SURFACE_2 4.84; dark 5.79 / 5.33 / 4.76. Matches the comment; every pre-fix 3.18/3.41 site is fixed by the token, so all "18 places" follow.

**F7 (semantic text)** — `ui_theme.py:76-79` adds `OK_TEXT/WARN_TEXT/BAD_TEXT/ACCENT_TEXT`; `TEXT_TOKENS` (`ui_theme.py:135`) feeds `widgets.py:300,355,376`. Cross-checked the pre-fix commit `f14a202:window.py`: all 17 text usages converted — OK (1079, 2907), WARN (2110, 2382, 2504 + `WARNING` const :259), BAD (1888, 2903, 2966, 2976, 2999, 3015, 3402, 3629), ACCENT (1564, 2076, 4650), ACCENT_2 (4540) → all now `*_TEXT`/`WARNING=WARN_TEXT`. Repo-wide grep finds no remaining `text_color=…OK|WARN|BAD|ACCENT` anywhere. Fills that must stay bright do: sliders/progress `ACCENT` (1534, 2503-2505), checkbox (2601), meter (4755/4761), `TOKENS` untouched for tint mixes.

Measured: OK_TEXT 5.02/5.38/4.80, WARN_TEXT 5.30/5.68/5.06, BAD_TEXT 5.07/5.44/4.85, ACCENT_TEXT 5.18/5.55/4.95 (light) — all ≥4.5 on all three surfaces. Gate 1's two deviations are justified: item's `#ef5d5d` dark = 4.488:1 and `#1f6fd6` light = 4.351:1 on SURFACE_2, i.e. below AA; shipped `#f26a6a`/`#1c66c8` pass (4.945 / 4.948).

**F20** — `PRIMARY/PRIMARY_HOVER` = `("#2f6fd1","#2f6fd1")` / `("#2a66c4",…)`; independent measurement: white on PRIMARY 4.87, on hover 5.53. All four primary buttons converted (1071, 1208, 1549, 2633) plus the banner button (4538); no remaining `fg_color=ACCENT` on a text-bearing button (only the refire checkbox fill, 2601).

**F19/F37** — `widgets.SelectedTextSegmented` (widgets.py:387-445) overrides `_select_button_by_value`/`_unselect_button_by_value`, the only two fill writers in ctk_segmented_button.py:153-165; checked the installed 6.0.0 `set()` (:377-393) and `configure(values=…)` rebuild (:298-318) both funnel through them, and a repeated same-value `set()` early-returns without damage. Both selectors use it (window.py:1011, 1401). Selected = `TEXT` + bold (13.7:1 light / 10.9:1 dark on SURFACE_3), unselected stay MUTED; tuple colours re-resolve on appearance change, so `apply_theme` follows.

## Test commands + results (run by me)
- `py -3 -m pytest -q tests/test_v36_contrast.py` → **6 passed** (8.82 s).
- `py -3 -m pytest -q` (full suite, L71 radius for window.py) → **619 passed, 2 skipped** (839.92 s).
- Fail-before (`04-failbefore.result.md`): REG fails pre-fix on the measurement itself — `FAINT on WIN (light): #8a919c on #f6f7f9 = 2.96:1` — and the NEW-TESTS pre-fix run fails at F37 first paint (`Dark draws #9ba2ae`) i.e. on this defect, not a load error.

## Test-quality note
Ratios are computed from the shipped tokens, never hard-coded, so a token regression fails the pin; the REG test is level A (no Tk) and the F19/F37/label tests are level B on the real `StatusWindow`/`AppController` — no level-C test, no `E2E because` needed. No fakes at all; the F19 test reads the *drawn* Tk label (`_text_label.cget("fg")`) and the weight, not a mock, and it is pinned across first paint, click/`set()`, both `apply_theme` calls and the `_sync_commands_tab` rebuild, with a loud `pytest.fail` if customtkinter's private names move. Existing-test edits are token renames only — no test weakened, deleted or folded.

## Q2 — Introduced anything?
- **minor (test hygiene):** `test_v36_contrast_f7_recent_chip_text_uses_the_text_tokens` (tests/test_v36_contrast.py:266-283) restores `ctk.set_appearance_mode("dark")` outside a `finally`; a failing assertion mid-loop leaks the mode into the rest of the session (the two other theme-touching tests do restore in `finally`).
- **minor:** `_selected_font` caches on first use (widgets.py:424-430); a later `configure(font=…)` on the segmented would leave a stale bold font. No caller does that today, and the non-CTkFont branch silently keeps normal weight.
- **scope note to REPORT (not a rejection):** two AA failures the Gate 1 notes explicitly deferred remain and contradict the item's headline "every text and button label": the ok-banner badge glyph white ✓ on `OK` (window.py:4521-4528) = 2.15:1, and Delete-confirm white "Delete" on `BAD` (window.py:2185-2187) = 3.28:1. Evidence measured here; Architect to track separately as stated.
- No scope creep: diff touches only `ui_theme.py`, `window.py`, `widgets.py` and token-pinning tests; `icons.py`, `MARK_*`, `SWITCH_*`, `ACCENT` on sliders/progress, listener/controller/settings, `CLAUDE.md`, `.forge/**` untouched. No deps added, no destructive operations, no Windows-specific hazard (private CTk paths are documented with installed-package lines and pinned).

## LESSONS PROPOSED
- Measure a text token on the surface it is ACTUALLY drawn on: two of the item's own hexes (`#ef5d5d` dark 4.49, `#1f6fd6` light 4.35 on SURFACE_2) missed AA there while passing on SURFACE — pin all three surfaces in the test.
- A per-segment state cue must hook the widget's private select/unselect methods, not a post-hoc `configure`, so `set()`, clicks and a `configure(values=…)` rebuild all repaint: pin the drawn label across every one of those paths (widgets.py:387-445, tests/test_v36_contrast.py:293-345).

VERDICT: ACCEPT
