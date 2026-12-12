# Gate 2 request — item v3-32-contrast-tokens (2026-12-12T04:58:28.697Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE 00967d4

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 824676 ms)

## Item

ITEM: v3-32-contrast-tokens — every text and button label meets WCAG AA in both themes, and the selected tab/segment reads by text, not only by fill (Impeccable F6, F7, F19, F20, F37)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; values from the mockup design/ui-v3-refine.html, measured by the Architect)
SYMPTOM (measured with the WCAG 2.x relative-luminance formula from ui_theme.py, 2026-12-12):
F6 (P1) FAINT text fails AA in both themes: light #8a919c on SURFACE #ffffff = 3.18:1; dark #6b7280 on #1c1f26 = 3.41:1.
   FAINT is a text_color in 18 places (window.py/widgets.py: empty states, captions, field help, Recent time, counts).
F7 (P1) Light theme semantic colours used as TEXT fail: OK #35c97a on #ffffff = 2.15:1, WARN #f2b13e = 1.89:1,
   BAD #ef5d5d = 3.28:1, ACCENT #4c9eff = 2.75:1 (OK/WARN/BAD/ACCENT used as text_color 2/3/7/3 times). Dark passes.
F20 (P2) Primary buttons (Add command, form Save, Update, Start listening) draw white text on ACCENT #4c9eff = 2.75:1.
F19 (P2) The tab rail's selected tab uses the same MUTED text as the others; selection shows only by a ~1.4:1 fill.
F37 (P3) The Appearance segmented selector has the same selected-state problem.
EXPECTED (values measured; keep them unless a measurement shows a better one):
1. FAINT becomes ("#646a77", "#8b93a1"): >= 4.5:1 on WIN, SURFACE and SURFACE_2 in its theme (light 5.3 / 4.9 / 4.6;
   dark 5.33 / 5.79 / 4.76 measured on SURFACE / WIN / SURFACE_2).
2. New text tokens in ui_theme.py, (light, dark): OK_TEXT ("#187a43", "#35c97a"), WARN_TEXT ("#8f5c00", "#f2b13e"),
   BAD_TEXT ("#c0392b", "#ef5d5d"), ACCENT_TEXT ("#1f6fd6", "#4c9eff"). Every place that uses OK/WARN/BAD/ACCENT as a
   TEXT colour (CTkLabel/CTkButton text_color, link-style buttons) uses the *_TEXT token instead. Fills, meters, chips'
   backgrounds, switch tracks, banners' borders and the mark keep the bright values.
3. New PRIMARY ("#2f6fd1", "#2f6fd1") with hover PRIMARY_HOVER ("#2a66c4", ...): white text 4.87:1. Every primary
   CTkButton fg_color that is ACCENT today uses PRIMARY (hover PRIMARY_HOVER). Sliders/progress keep ACCENT.
4. The selected tab (tab rail) and the selected Appearance segment show TEXT colour at semibold weight; unselected stay
   MUTED. It follows every selection change, the theme switch, and the stale-label rebuild of "Commands (n)".
5. A test computes the contrast of the shipped token pairs (the formula, not hard-coded results) and pins >= 4.5:1 for
   every text token on WIN/SURFACE/SURFACE_2 in both themes, and >= 4.5:1 white-on-PRIMARY.
GUARDS: no change to icons.py, the header mark frames/colours (MARK_*) or the V -> bars animation (user I66); switch
  colours (SWITCH_*) unchanged (v3-01/v3-04 measured them); recognition logic frozen.
SCOPE: ui_theme.py, window.py, widgets.py, tests/test_v36_contrast.py (new). Existing tests only where they pin an old
  token value. Do NOT touch icons.py, listener.py, controller.py, settings.py, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-32-contrast-tokens/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
