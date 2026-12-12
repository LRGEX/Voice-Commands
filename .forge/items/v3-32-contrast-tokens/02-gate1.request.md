# Gate 1 request — item v3-32-contrast-tokens (2026-12-12T04:05:46.876Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Baseline measured, mechanisms proven. Here is the packet.

---

ITEM / TIER
`v3-32-contrast-tokens` — Tier 1, KIND: code (F6, F7, F19, F20, F37; user I66).

SYMPTOM
Reproduced, all five, with the WCAG formula (temp script `cmeasure.py`, `py -3`):
- F6: FAINT light `#8a919c` on SURFACE `#ffffff` **3.18**, WIN **2.96**, SURFACE_2 **2.83**; dark `#6b7280` on SURFACE **3.41**, WIN **3.71**, SURFACE_2 **3.05**.
- F7 (light, on SURFACE): OK **2.15**, WARN **1.89**, BAD **3.28**, ACCENT **2.75**, ACCENT_2 **3.65**; dark all pass (OK 7.69 / WARN 8.74 / BAD 5.02 / ACCENT 6.00).
- F20: white on ACCENT `#4c9eff` = **2.75** (both themes).
- F19/F37: the selected segment's **drawn text is the same MUTED as the others** — measured on a real CTkSegmentedButton built with window.py:1006-1018's exact arguments: `after set: 'Activity' drawn=#5d6573 ... 'Commands (2)' drawn=#5d6573`; only fill differs, SURFACE_3/SURFACE = **1.22** light / **1.27** dark (item said ~1.4).
Extra sites in the same class, measured: Recent-row chip text (widgets.py:355/376 via `ui_theme.TOKENS`) light ok **1.92**, warn **1.73**, bad **2.80**, dark bad **4.20**; banner "Try again" link ACCENT_2 on `BANNER_*_BG` **3.19-3.39**. Out of the stated token rule but AA-failing: white on the ok badge `#ffffff`/OK **2.15** (window.py:4514), white on the delete confirm fill BAD **3.28** (window.py:2179).
Baseline green, repo untouched: `py -3 -m pytest -q -p no:cacheprovider tests/test_ui_shell.py tests/test_commands_cards.py tests/test_app_filter_ui.py` → **29 passed**; `… tests/test_activity.py tests/test_pause_hotkey_ui.py tests/test_pause_hotkey_recorder.py tests/test_v36_state_cues.py` → **48 passed**; `… tests/test_window.py` → **20 passed**. `git status --porcelain` unchanged, HEAD `f14a202`.

ROOT CAUSE
1. **MEASURED** — `ui_theme.py:36` `FAINT = ("#8a919c", "#6b7280")`, `:38-40` OK/WARN/BAD/ACCENT are single hexes used for fills **and** `text_color`; there is no text variant. 17 `text_color=ui_theme.FAINT` + 2 Recent-row `_recent_colour(ui_theme.FAINT)` (window.py:4817, 4860) + widgets.py:118 all inherit the one tuple, so the token, not the sites, is the fix.
2. **MEASURED** — semantic text sites: OK window.py:1079, 2907; WARN :2110, 2382, 2504; BAD :2903, 2966, 2976, 2999, 3015, 3402, 3629; ACCENT :1564, 2076, 4650; ACCENT_2 link :4540 — counts match the item exactly (2/3/7/3).
3. **MEASURED** — white-on-ACCENT primaries: window.py:1066, 1203, 1543, 2626, 4531 (`fg_color=ui_theme.ACCENT`, `text_color="#ffffff"`).
4. **MEASURED (mechanism)** — CTkSegmentedButton has ONE `text_color` for all segments (customtkinter 6.0.0 `ctk_segmented_button.py:57,176`); window.py:1017 and :1404 pass `text_color=ui_theme.MUTED`. Per-segment styling is only reachable through `_buttons_dict` (`:220`), each value a CTkButton whose drawn text is a `tkinter.Label` (`ctk_button.py:225,242`). `configure(values=…)` **destroys and recreates every segment** (`ctk_segmented_button.py:298-318`) — the stale-label rebuild at window.py:1785 — and `set()` early-returns when the value is unchanged (`:378-380`), so build-time styling alone cannot survive it.
5. **MEASURED (fix feasibility)** — a 12-line subclass overriding `_select_button_by_value`/`_unselect_button_by_value` (the two places that change the selected fill, `:154-166`, also reached by the `values` rebuild at `:318`) holds on every path: `1 light after set {'Activity': ('#1b1e24','…bold…'), 'Commands (2)': ('#5d6573','…normal…')}` / `2 dark #e9ebf0` / `3 after values rebuild: Activity #1b1e24 bold` / `4 after click` / `5 after set` / `6 repeat set (early return)` unchanged; widget-level `cget("text_color")` stays MUTED.
6. **MEASURED (token arithmetic — two of the item's values are wrong)**: `ACCENT_TEXT` light `#1f6fd6` = **4.35** on SURFACE_2 (mockup claims "4.5:1+ on every light surface"); `BAD_TEXT` dark `#ef5d5d` = **4.49** on SURFACE_2 (4.20 on CHIP_BAD dark), and BAD text **does** sit on SURFACE_2 — the armed-recorder line, window.py:3402 on `recorder_field` `fg_color=SURFACE_2` (:2362) and :3629 (:1421). With `#1c66c8` / `#f26a6a`: ACCENT_TEXT 5.18/5.55/**4.95**, BAD_TEXT 6.02/5.53/**4.95**, chips 4.81/5.20/4.63, banner link ≥4.86.

INVESTIGATOR AGREEMENT
"single investigator".

PLAN + TEST RADIUS
- `ui_theme.py`: FAINT `("#646a77","#8b93a1")`; new `OK_TEXT/WARN_TEXT/BAD_TEXT/ACCENT_TEXT` = `("#187a43","#35c97a")`, `("#8f5c00","#f2b13e")`, **`("#c0392b","#f26a6a")`**, **`("#1c66c8","#4c9eff")`**; `TEXT_TOKENS = {"ok":OK_TEXT,"warn":WARN_TEXT,"bad":BAD_TEXT}` (`TOKENS` keeps the bright values — it is the tint mix source, test_activity.py:689); `PRIMARY ("#2f6fd1",…)` + `PRIMARY_HOVER ("#2a66c4",…)`.
- `widgets.py`: chip text reads `TEXT_TOKENS` (line 300 label, 355 `recolour`, 376 `_draw`); new `SelectedTextSegmented(ctk.CTkSegmentedButton)` = selected segment `TEXT` + bold font, others `MUTED` + given font, painted in both overrides.
- `window.py`: text swaps (OK/WARN/BAD/ACCENT→`*_TEXT` at the 15 sites above, ACCENT_2→ACCENT_TEXT at :4540); primaries :1066/1203/1543/2626/4531 → `PRIMARY` + `PRIMARY_HOVER`; tabs :1006 and theme_selector :1395 become `widgets.SelectedTextSegmented` (same colours/radius/font; slider 2497, progress 1528, meter 4748/4754, checkbox 2594, badge 4516/4518, border 3848, SWITCH_* and MARK_* untouched).
- REGRESSION: **`tests/test_v36_contrast.py`** (new) — `py -3 -m pytest -q tests/test_v36_contrast.py`, KIND: code, **level B** (real CTk widgets on the shared withdrawn `shared_root` + `controller`/`windows` fakes, L68). Tests: (a) pure-arithmetic pin of every text token on WIN/SURFACE/SURFACE_2 ≥4.5 in both themes + white on PRIMARY/PRIMARY_HOVER; (b) real window: add/form-Save/Update/Start-listening `fg_color==PRIMARY`, `hover_color==PRIMARY_HOVER`; (c) `*_TEXT` read back from the real labels (last_pct, warn, field messages, action badge, link); (d) selected tab/segment drawn `_text_label.cget("fg")==TEXT[mode]` + `font weight=="bold"`, unselected `==MUTED[mode]`, re-checked after a click, after `apply_theme`, and after the `_sync_commands_tab` rebuild. Pre-fix each fails by **assertion** (FAINT 3.18/3.41; selected draws MUTED); new token names are guarded `pytest.fail(..., pytrace=False)` (L18).
- Existing files that pin an old value and must be updated (7): `tests/test_ui_shell.py:334` (hover→PRIMARY_HOVER), `test_activity.py:525` (OK→OK_TEXT) and `:579` (TOKENS→TEXT_TOKENS), `test_window_polish.py:375` (same), `test_commands_cards.py:128,365`, `test_app_filter_ui.py:229,235`, `test_pause_hotkey_recorder.py:264`, `test_pause_hotkey_ui.py:236,257`, `test_window.py:206,235`. Everything else must stay green — TEST-CMD stays the **full suite** (`py -3 -m pytest -q`, L71).

ALTERNATIVES CONSIDERED
- Give the segmented buttons a custom look by dropping CTkSegmentedButton for hand-built CTkButtons (no private API): rejected — it re-implements `set()/values/state`, breaks 12 test files that call `window.tabs.set(...)`, and loses the rail's corner geometry.
- Keep the item's `#1f6fd6`/`#ef5d5d` and pin the test on WIN/SURFACE only: rejected — BAD_TEXT really is painted on SURFACE_2 (window.py:3402), so the test would pass while an AA fail ships.
- A hand-painted underline/marker instead of text colour (no private API): rejected — the mockup locks `color: var(--text); font-weight: 600` (design/ui-v3-refine.html:72,200) and the item asks for text, not a fill.

RISK / BLAST RADIUS
Selected-bold slightly changes segment metrics (no test pins geometry; `.tabs` columns are weight-1 thirds). Private API use is now pinned in tests: a customtkinter upgrade that renames `_buttons_dict`/`_text_label` breaks `test_v36_contrast.py` loudly (document it like v3-04's `_draw` override). `TOKENS` must keep the bright values or the banner/chip tint mixes (test_activity.py:689) drift. Must NOT change: icons.py, MARK_*/V→bars, SWITCH_*, meters/chips' fills, `test_logo_mark.py`. Not fixed here unless the Architect says so: white on the ok banner badge 2.15 and white on the red Delete confirm 3.28 (the mockup gives `.btn.danger #c0392b`, white 5.44). Note FAINT light `#646a77` now sits close to MUTED `#5d6573` (5.43 vs 5.88 on SURFACE) — hierarchy preserved but tighter.

QUESTION FOR ARCHITECT
Rule 5 as written cannot hold with the mockup's two hexes (measurements above): may `BAD_TEXT` dark become `#f26a6a` and `ACCENT_TEXT` light become `#1c66c8` (all pins then pass), and do the ok-badge glyph (2.15) and the Delete confirm fill (3.28) belong to this item or a follow-up?

## LESSONS PROPOSED
- `[runner]` A read-only role's `pytest` run needs `-p no:cacheprovider` (plus `__pycache__` already ignored) to leave `git status --porcelain` byte-identical to the pre-run list.
- In customtkinter 6.0.0 a CTkButton's text is a real `tkinter.Label` (`ctk_button.py:225,242`) — read the DRAWN text colour with `button._text_label.cget("fg")`, not `canvas.itemcget` (that raises "invalid boolean operator in tag search").
- `CTkSegmentedButton.configure(values=[...])` destroys and re-creates every segment button (`ctk_segmented_button.py:298-318`), and `set()` early-returns on the same value (`:378-380`): per-segment styling written at build time is lost on every label rebuild — override `_select_button_by_value`/`_unselect_button_by_value` (the only fill setters, also called by the rebuild at `:318`).
- CTkFont has only `weight="normal"|"bold"` (`font/ctk_font.py:30`); a mockup's `font-weight: 600` maps to `bold`.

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
The runner writes .forge/items/v3-32-contrast-tokens/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
