Report:

**What changed** (commit `a22738c`, on `forge/v3-01-window-responsiveness-r`)
- `window.py`: the root is now withdrawn immediately after it is obtained (both own-root and passed-in), before `title`/`geometry`/`iconbitmap`/`_build`; `show()` wraps the whole transparent→map→paint sequence in `try`/`finally` with alpha restored to 1.0. The v3-01 record code (scroll step, widgets.py `ScrollFrame`, SWITCH tokens, titlebar write, theme-save-without-restart, non-re-entrant drain) was carried over unchanged.
- `tests/test_window_responsiveness.py` (new): the record suite + 4 new pins; every mapped root is transparent, off-screen and ends withdrawn at alpha 0.
- `tests/test_window.py`: the one mapped test restores raw pixels and ends withdrawn at alpha 0.
- `controller.py`, `widgets.py`, `ui_theme.py`, `tests/test_ui_shell.py`: the record code, unmodified.

**Open findings (13/14 audit) — fix → test → pre-fix failure**
1. BLOCKER: root mapped opaque during `_build` — `window.py:385` withdraw (trailing `:408` kept) → `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` → at `iconbitmap` records `('normal', 0, '1.0')`, assertion `('withdrawn', 0)` fails. Verified on both the record code `9f4fc2a` and the base `0d4945e` in read-only `git archive` copies in OS temp (assertion failure, no load error; `iconbitmap` is replaced, so nothing maps).
2. minor: raw-px restore — 6 sites use `wm_geometry()` (5 here, 1 in `test_window.py`) → `test_geometry_restore_round_trips` → cannot fail pre-fix (changed test files are copied); evidence: `CTk.geometry()` double-scales 600x825 → 750x1031 at 1.25.
3. minor: raise in `deiconify`/`lift` left alpha 0 — `window.py:509-518` (full sequence in `try`, `finally` alpha 1.0) → `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises` → record code leaves 0.0 (verified: `assert 0.0 == 1.0`).
4. minor: mapped tests ended opaque — the `finally` of all four shared-root tests and `test_window.py:500+` now `hide(); wm_geometry(saved); -alpha 0`.
5. This list.

**Gate 1 notes** — 2: done both paths. 3: measured DWM attr 20 = 1 dark / 0 light both before and after the first map, with and without a re-apply → `show()` does not rewrite it; pinned by `test_the_titlebar_keeps_the_theme_after_the_first_map` (off-screen, alpha forced 0). 4: `app.py` creates only `StatusWindow(controller, on_exit=shutdown)` with `root=None` and schedules `show` via `after(0)` after `mainloop()` starts — nothing maps the root before the withdraw. 7: flag, 48 px step, switch tokens, no-restart theme guard, drain and meter unchanged.

**Test radius**
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → 18 passed.
- `py -3 -m pytest -q -rf` → **305 passed, 2 skipped** (baseline 301 passed, 2 skipped + 4 new tests).
- AFTER-BUILD: `py -3 build_exe.py` → 177 MB; `dist\VoiceCommands\VoiceCommands.exe --self-test` → `RESULT: ok`, exit 0 (footer: `OK tk -- withdrawn root created and destroyed`).

**DOCS FOR ARCHITECT** — CLAUDE.md now says each tab is a `ctk.CTkScrollableFrame` (`window.py:611/:742/:826`) and cites `show()` at `:457`. Proposed wording: “each tab is a `widgets.ScrollFrame` (a CTkScrollableFrame subclass with a 48 px Windows wheel step, ~`:672/:803/:887`)” and “`show()` (~`:495`) maps the withdrawn root at `-alpha 0`, paints with `update()`, then makes it opaque; the root is withdrawn before any widget is built.”

## LESSONS PROPOSED
- A construction defect masked by a class flag is MASKED BY THE TEST HARNESS too when a session fixture replaces `customtkinter.CTk` with a factory: set the real class flag in the test or the pin is vacuous.
- `wm_geometry()` on a withdrawn Tk root reports the last mapped size; map it (transparent, off-screen) and `update_idletasks()` before asserting a geometry round-trip.
- Tk maps a `normal` CTk root on `iconbitmap()`; withdraw it right after creation — "before `_build`" is too late.

REGRESSION: test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap
REGRESSION-CMD: py -3 -m pytest -q tests/test_window_responsiveness.py -k V3_01_CONSTRUCT_REG
DONE a22738c
