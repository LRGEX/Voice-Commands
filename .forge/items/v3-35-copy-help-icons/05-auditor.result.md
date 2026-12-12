## Q1 — Does it fix the item?

**Claim: yes, on every path I could find.** PASS.

- **F18/F34 drawn icons + labels:** `window.py:2413-2450` (Test/Edit/Delete are `CTkButton(text=…, image=self._icon_image(...), compound="left")`, Delete hover recolours label+icon via `_delete_hover` `window.py:2470-2484`), `window.py:1483-1495` (refresh = drawn icon, no text, `widgets.Tooltip`), `window.py:2776-2779` (More-options chevron drawn, label constant), `window.py:5140-5175` (banner ✓/✕ drawn). Icons: `ui_icons.py:1-119` (PIL mask, 4× supersample, LANCZOS, per-theme `CTkImage` in `window.py:1092-1120`).
- **No glyph icons left:** I scanned every product `.py`; only `window.py:223` `"●  "` remains — a bullet inside the recorder's text preview, not an icon control.
- **F22:** chip `window.py:5502-5518` (`84% · needs 90%`, threshold = that command's `min_confidence`), alias-aware lookup `_recent_command:5529-5548`, link/unlink + `cursor=""` on reused rows `_set_recent_link:5551-5573`, click → `show_commands_tab()` + `edit_command_clicked` `:5575-5583`; threshold in the render key `:5385-5390` so a renamed threshold repaints.
- **F24/F25/F29:** `window.py:250-254` (`fires at {p}%+`, `{c} s cooldown`), `:186-192` (`Only in `, `Repeats after {d} s silence`), all named message constants capitalised (`:148-152, 376-380, 389-415, 447-458, 516-522`), `SOUND_SUBTITLE:390`.
- **F26:** plain sentence by exception type `controller.py:85-105`; raw cause to `error_log.log_exception` + phrase carried `controller.py:1670-1677`; per-card label `window.py:2495-2506`, adopt/clear `:3259-3272`, tab notice no longer carries it `:3278-3286`.
- **F27:** `COMMANDS_LEAD` `window.py:145-147` + label `:1332`; About Help row + `Open on GitHub` `:1750-1762`, `open_help_clicked:5999-6008` (seam resolved in the body, L67).
- **F28:** `LISTENING_LABEL:263`, label col 2 / switch col 3 `:1073-1090`.
- Guards honoured: `icons.py`/`--animation`/`ui_theme` tokens/`settings.py`/`listener.py` untouched (`git diff --name-only`); `register_tree(card)`/`root` still gives the new buttons focus rings; `ui_icons` joined `self_test.py:67` + both `test_packaging` lists; no new test file with its own root, so `MAPPED_ROOT_MODULES` correctly unchanged.

## Commands + results
- `py -3 -m pytest -q tests/test_v36_copy_icons.py` → **3 passed**.
- the 14 changed test files → **194 passed** (369 s).
- 14 further UI files → **96 passed, 1 failed**: `test_window_responsiveness.py::test_geometry_restore_round_trips` (600x700 → 550x700). Reproduced identically in a temp worktree at the **before** commit `cdee020` (same file, same order) → pre-existing, order-dependent, not this diff.
- 25 remaining files → **345 passed, 2 skipped**. Total 638 tests, no new failure.
- `ui_icons.line_icon` probe (7 icons × 11/14/18 px): non-empty alpha everywhere (36–177 ink px) — icons render, not blank.
- Facet sensitivity in a temp worktree at `df623fd`: reverting only `SOUND_SUBTITLE` → REG test fails at that assertion; reverting only `LOW_CONFIDENCE_CHIP` → fails at the chip assertion. Worktrees removed, tree clean.

## Test-quality note
- `test_a_failed_test_…` and `test_the_tooltip_…` fail pre-fix on real assertions (notice text; absent `Tooltip`) — fit their purpose.
- `test_V335_REG_…` before-mode **does not fit its purpose**: `04-failbefore.result.md` shows `TypeError: StatusWindow.__init__() got an unexpected keyword argument 'open_url'` — an arity error *before* its first assertion, contradicting its docstring ("fails as an assertion, never as a load error (L18)") and commit `df623fd`'s message ("already failed pre-fix at its first assertion (the glyph scan)"). It still detects every facet (mutation probe above), so this is a hygiene defect, not a vacuous test: construct the window, then set `window._open_url = opened.append`.
- No accept-anything fake; `open_url` injected and the conftest `no_real_action` guard covers the default; level B with `shared_root`, no E2E claim.

## Q2 — Introduced
No blocker, no major. Minors:
1. **F25 residual (outside the item's SCOPE):** `controller.py:69-72` `AUTOSTART_FAILED/ENDED_MESSAGE/RESTART_MESSAGE/CLOSED_MESSAGE` stay lowercase yet are painted (`window.py:4741` header subtitle on error; `:5100` `"Listening stopped. <message>"`). SCOPE limited `controller.py` to the test-error carry — report to the Architect, do not blame the builder.
2. `SETTINGS_BROKEN` (`window.py:151`) and `MIC_LEGACY` (`:515`) start lowercase and are not in the test's hand-kept `MESSAGE_CONSTANTS`, so a *new* lowercase constant in `window.py` would pass F25.
3. Tooltip lifecycle is only half-pinned: `show()/hide()` are called directly; the 500 ms `<Enter>` timer, `<Leave>`/click/`<Unmap>`/`<Destroy>` and the `pointer_inside` de-flicker have no test. Also the hint is a separate `Toplevel`, so "hides on window hide" relies on `<Unmap>` reaching a child of a withdrawn root — an untested Tk assumption.
4. `window.py:3264-3271`: message and phrase are two separate assignments written by the worker and read by the Tk thread; an interleaved `drain()` can take the message with `phrase=None` and drop it. Narrow; writing the phrase first (or one tuple) removes it.
5. `_recent_row_clicked` silently does nothing while a form is already open (`edit_command_clicked:3600` early return) although the row shows `hand2`.
6. `HELP_URL` targets a README this repo has never had (investigator bullet in `.forge/lessons-inbox.md`); Gate 1 defers `README.md` to the Architect, so the link 404s until then.
7. Header subtitle `wraplength` 300→270 (`window.py:1066`) — small layout change inside the F28 radius; the glyph scan covers only `window.py`, so a glyph reintroduced in `widgets.py` would pass.

## LESSONS PROPOSED
- A regression test that reaches a NEW seam through a constructor kwarg dies fail-before as `TypeError: unexpected keyword argument`, before any `require()`/assertion (`04-failbefore.result.md`) — set the seam attribute after construction so the pre-fix red is the defect.
- [runner] Fail-before graded `TypeError: … unexpected keyword argument` as "fail-before ok" (no `LOAD_ERROR_RE` word matched); a new-seam kwarg in the REG test is the cheap way this stays vacuous — consider arity/`TypeError` in the load-error check.

VERDICT: ACCEPT
