# Audit — v3-03-window-polish-r (HEAD 2e74ef9)

## Q1 — Does it fix the item?

**1. Knob visible (claim: knob fully inside the track). PASS.**
All three switches set `border_width=0` (`window.py:628`, `:959`, `:978`); pre-fix the CTk default 3 px border ring was painted in the card colour (`ctk_switch.py:75`, theme default 3), so the white knob overhung onto white. The regression reads real canvas geometry `slider_parts` vs `inner_parts` for dark+light, on+off, asserts no x-overhang and full containment, and asserts `knob/track >= 3:1` (`tests/test_window_polish.py:139-190`). It fails pre-fix (knob `[-2,0,32,30]` vs track `[1,2,53,28]`), so it catches a reintroduction of the border. 3:1 holds on the tokens (`#ffffff` vs `#7c8494` light = 3.76, dark = 4.83).

**2. Fast scrollbar drag (claim: window items move in the same pass). PASS.**
CTk hands the scrollbar the bound `canvas.yview` (`ctk_scrollable_frame.py:60-62`) and emits one `moveto` per motion (`ctk_scrollbar.py:260-262`); canvas window items settle only on the idle pass → 482 px lag (whole scroll distance). `ScrollFrame` now installs `_scroll_command` = `yview` + `update_idletasks` (`widgets.py:275,280-283`). The regression asserts every row's screen y moves by the exact canvas delta after `moveto 0.3` and fails pre-fix. Legit fix, positions unchanged.

**3. Theme switch (claim: fewer CTk appearance observers). PASS.**
Recent rows are plain Tk (`window.py:2634-2692`) with ONE `AppearanceModeTracker` callback (`window.py:772-775`, removed on `<Destroy>`/close `:2716-2721`). Observers 100 → 0; Tk windows/row 13 → 5. The hard fail-before is genuine: 100 observers at 337548a (`04-failbefore.result.md`), 0 at 2e74ef9. The escalation anomaly does **not** reproduce: the exact REGRESSION passes at HEAD both normally and with `-B`.

**Test commands / results (mine):**
- `py -3 -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG` → **1 passed**
- `py -3 -B -m pytest -q tests/test_window_polish.py -k V3_03_THEME_REG` → **1 passed**
- `py -3 -m pytest -q tests/test_window_polish.py` → **5 passed** (printed: with rows 226.3 ms / without 326.4 ms, ratio 0.69, 100 Tk windows) — confirms Gate 1's removal of the ratio assertion; the ratio is pure load noise.
- `py -3 -m pytest -q tests/test_activity.py tests/test_window.py tests/test_window_responsiveness.py` → **64 passed** (incl. v3-01's 48 px `test_V3_01_SCROLL_REG`).

**Test-quality note:** no fakes; all assertions run on real CTk/Vosk. The two extra polish tests (knob, scroll) also failed pre-fix (`04-failbefore` NEW-TESTS run), so the before-mode targets the defects rather than the API swap. Gate 1's 9 conditions are implemented.

## Q2 — Introduced issues (by severity)
- **minor** — NEW-TESTS-CMD (`tests/test_window_polish.py`) omits `tests/test_activity.py` and `tests/test_window.py`, which the diff also edits and fail-before copies. Their pre-fix failure is an `AttributeError` (`.canvas` on a CTkLabel), i.e. not a meaningful before-mode, but the runner rule asks the command to cover every copied test file. Evidence gap only.
- **minor** — Gate 1 cond. 5/9 deliverables missing from the builder report: the identical before/after drag positions were not pasted, and the open-time change (WANTED 4, v3-01 ~0.46 s) was not reported. Product is unaffected.
- No scope creep: diff is exactly `window.py`, `widgets.py`, tests; `ui_theme.py` untouched; no docs/`.forge`/model edits.
- Known limit (DPI change does not rescale plain rows) is stated and was pre-approved by Gate 1.

## LESSONS PROPOSED
- A theme-cost REGRESSION should pin a deterministic structural count (appearance observers, Tk-window count); the same-run ratio was 0.69–1.24 here and near 1.9 pre-fix, so it neither flakes safely nor proves the defect.
- For a diff that adapts existing tests to a new widget API, list those files in NEW-TESTS-CMD but note their pre-fix failure is an AttributeError, not an assertion.

VERDICT: ACCEPT
