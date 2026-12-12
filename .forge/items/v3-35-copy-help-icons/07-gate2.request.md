# Gate 2 request — item v3-35-copy-help-icons (2026-12-12T13:26:01.261Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE df623fd

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 956426 ms)

## Item

ITEM: v3-35-copy-help-icons — plain, consistent copy; drawn icons with text labels; card-local test errors; a help link; a low-confidence row that leads to the fix (Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 2, 3, 7)
SYMPTOM (Impeccable critique 2026-12-12):
F18 (P2) Command card actions mix a glyph "✎" and an emoji "🗑" (Segoe emoji fallback, other weight) with a text "Test";
   all muted, no labels or tooltips (window.py ~2120-2142).
F22 (P2) A Recent "Low confidence" row shows "84%" but not the command's threshold, and offers no way to fix it.
F24 (P2) Card meta jargon and spacing: "90% min", "Auto-refire: 3s silence" vs "3 s cooldown".
F25 (P2) Notice constants start in lower case (THEME_NOT_SAVED, SETTINGS_EXPORTED, MIC_REFRESHED, PAUSE_*, SOUND_* …).
F26 (P2) An action Test failure shows raw "action: <exception>" in the tab notice below all cards, far from the card.
F27 (P2) No help or "how it works" anywhere.
F28 (P2) The header master switch has no label; "Listening" appears only as the title when on.
F29 (P3) Sound subtitle says "A short click", but the cue is a two-note chime.
F34 (P3) The mic refresh "↻" is icon-only with no tooltip.
EXPECTED (match the mockup copy):
1. Card actions: drawn line icons (one stroke weight, rendered like icons.py renders the mark: PIL -> CTkImage, light
   and dark variants) WITH text labels: "Edit", "Delete" (and the existing Test, which v3-37 turns into "Test voice";
   keep its current behaviour here). Delete hover uses BAD_TEXT. No emoji or unicode glyphs as icons anywhere in the
   window (refresh, chevrons, card actions) (F18, F34: the refresh button gets an icon + a tooltip "Refresh the
   microphone list").
2. A small reusable tooltip (hover ~500 ms delay, Toplevel overrideredirect, theme colours, hides on leave/click/window
   hide) used for icon-only controls (F34) — must never steal focus.
3. Recent low-confidence row: chip text "84% · needs 90%" (that command's threshold); clicking the row opens that
   command's editor on the Commands tab (F22). Rows for deleted commands show the chip without the link.
4. Card meta: "fires at 90%+" and "3 s cooldown"; badges "Only in Wow.exe", "Repeats after 3 s silence"; one spacing
   style ("3 s") everywhere (F24).
5. Every user-facing message constant starts with a capital letter (sentence case) (F25).
6. An action Test failure shows a plain message ("Could not start <target>: file not found" style) in a label under THAT
   card; the raw exception goes to error_log (v3-30) (F26).
7. Commands tab lead line under the header: "Only these phrases are recognised. Any other speech, in any language, is
   ignored." About gains a row "Help — How it works and FAQ" with a link "Open on GitHub" to the repo README
   (https://github.com/LRGEX/Voice-Commands#readme), opened with the default browser (F27).
8. Header switch carries the visible label "Listening" (left of the track) in both states (F28).
9. Sound subtitle: "A short chime when a command fires" (F29).
GUARDS: no change to icons.py's existing mark/tray drawing or the V -> bars animation (user I66) — new action icons go in
  a NEW function or module; v3-31..v3-34 behaviour unchanged (incl. keyboard focus rings on the new buttons); recognition
  logic frozen. A new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, widgets.py, a new small icon module (e.g. ui_icons.py) if needed, controller.py (only to carry the
  per-command test error to the window, if needed), self_test.py + tests/test_packaging.py (registration only, L63),
  tests/test_v36_copy_icons.py (new). Existing tests only where they pin old copy. Do NOT touch icons.py, listener.py,
  settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-35-copy-help-icons/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
