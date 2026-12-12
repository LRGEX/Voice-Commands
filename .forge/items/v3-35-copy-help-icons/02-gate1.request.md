# Gate 1 request — item v3-35-copy-help-icons (2026-12-12T12:05:57.306Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

## ITEM / TIER
`v3-35-copy-help-icons` — Tier 1, KIND code (Impeccable F18, F22, F24–F29, F34).

## SYMPTOM
Not re-rendered (the critique's screenshots are the source). Every claim below was measured in the tree at HEAD `cdee020`. Baseline run: `py -3 -m pytest -q tests/test_commands_cards.py` → `10 passed … in 27.35s` (the old-copy pins are live).

## ROOT CAUSE
- **F18/F34 — glyph fallbacks (MEASURED).** `window.py:2321` `text="\u270e"` and `:2328` `text="\U0001f5d1"` (card Edit/Delete), `:1406` `text="\u21bb"` (mic refresh, icon-only, no tooltip), `:156-157` `MORE_OPTIONS_CLOSED/OPEN = "\u25b8/\u25be  More options"`, also `:4964` `"\u2713"` banner badge and `:4996` `"\u2715"` banner dismiss. Font measurement (fontTools 4.63.0, `getBestCmap`): `segoeui.ttf` **and** `segoeuib.ttf` contain **none** of U+270E, U+1F5D1, U+21BB, U+25B8, U+25BE, U+2713, U+2715; `seguiemj.ttf` (Segoe UI Emoji — colour font) contains **all seven**. So Tk renders every "icon" from a different font (mixed weight; the wastebasket as a colour emoji) → the F18/F34 defect is the fallback itself. No icon renderer for strokes exists: `icons.py` draws only the mark (`draw_mark`/`mark`/`write_ico`, filled rounded body + cut-out strokes); nothing for line icons, no `Tooltip` anywhere (`grep -n "Toplevel\|tooltip" window.py widgets.py` → nothing).
- **F22 (MEASURED).** `window.py:5343` paints the row's `%` from `entry["confidence"]` only; the chip is `_row_outcome` (`:5352-5364`) → `"Low confidence"`. `controller._remember` (`controller.py:1645-1651`) stores `time, phrase, hotkey, confidence, outcome, action_type, action_label, auto_refire` — **no threshold**. `_build_recent_row` (`:5243-5296`) binds no `<Button-1>`, so a row is inert. The threshold *is* available: `snapshot()["commands"]` (`controller.py:1680`) — no listener/controller change needed.
- **F24 (MEASURED).** `window.py:2210` `f"{…}% min"`, `:185` `REFIRE_BADGE = "Auto-refire: {delay:g}s silence"`, `:181` `APPS_BADGE_PREFIX = "Only in: "` — while `MORE_SUMMARY` (`:158`) already reads `"· fires at {percent}%+ · {cooldown} s cooldown · any app"`.
- **F25 (MEASURED).** 23 sentence constants start lowercase: `CHECKING_MODEL, MODEL_FAILED, VOCABULARY_WARNING` (`:144-146`), the 4 `THEME_*`/4 `SOUND_*`/5 `PAUSE_*` (`:360-437`), `SETTINGS_EXPORTED/IMPORTED/EXPORT_FAILED/IMPORT_FAILED` (`:392-396`), `MIC_REFRESHED`, `MIC_UNREADABLE` (`:494-495`), `COOLDOWN_EXTRA` (`:172`), plus inline `"unknown error"` (`:5836`).
- **F26 (MEASURED).** `controller.py:1642` `self.action_test_error = f"action: {exc}"` → `window.py:3103-3127` appends it to the **tab** notice (`editor_notice_label`, row 3 of the scroller) — no card association, no `error_log` call (`error_log.log_exception` exists, `error_log.py:126-129`, and must be called inside the `except`).
- **F27/F28/F29 (MEASURED).** No Help row: About is `ABOUT_VERSION/MODEL/SETTINGS` + developer (`window.py:1657-1692`); no Commands lead line (`_build_editor` `:1235-1266`); the header switch is bare (`:1041-1049`, `text=""`); `SOUND_SUBTITLE = "A short click when a command fires"` (`:375`) while `sounds.py:39-41` `CUE_NOTES = ((660.0,0.075),(990.0,0.075))` = a two-note chime.

## INVESTIGATOR AGREEMENT
single investigator

## PLAN + TEST RADIUS
1. **`ui_icons.py` (new, L63 ×3):** `line_icon(name, size, colour)` → PIL image (24-unit viewBox, 1.8 stroke, `supersample=4` + LANCZOS, round caps — the technique `icons.py` already measures), names `pencil/trash/refresh/chevron_right/chevron_down`; module-level PIL cache. Register in `self_test._check_imports` (`:63-67`), `tests/test_packaging.py::PRODUCT_MODULES` + `LOCAL_MODULES`. `icons.py` untouched.
2. **`widgets.py`:** `Tooltip(spacing≈500 ms)` (one per window, plain `tkinter.Toplevel` + `overrideredirect(True)`, colours from `ui_theme`, `after` job cancelled on leave/click/`hide()`/`<Unmap>`; never `focus_force`). Card actions become `CTkButton(image=…, text="Edit"/"Delete", compound="left")` with `_WindowImage` light/dark variants (per-`(name,mode,size)` CTkImage cache, L68); Delete hover swaps text **and** image to `BAD_TEXT` via `button.bind("<Enter>/<Leave>", add="+")` (CTkButton.bind reaches canvas + text + image label, `ctk_button.py:572-581`); pin via the handler so a per-part `<Leave>` flicker cannot mask it. Chevrons/banner `✓`/`✕` swapped for drawn icons.
3. **Copy sweep (window.py only):** `"fires at 90%+"`, `"3 s cooldown"`, `"Repeats after {delay:g} s silence"`, `"Only in " + apps`, the 23 constants of F25 (leave the value/fragment constants `"any app"`, `"off"`, `"seconds"`, `"device {index} (legacy index)"` — they are not sentences), `SOUND_SUBTITLE = "A short chime when a command fires"`, `COMMANDS_LEAD`, `ABOUT_HELP_*` + `HELP_URL`, `listening_label` ("Listening", header column 2 rowspan 2, switch → column 3), Commands lead line inside the existing header frame (scroller rows unchanged).
4. **F22:** `_update_recent_row` looks the row's phrase up in `snapshot()["commands"]` → chip `"84% · needs 90%"`; add the threshold to the `_rendered["recent"]` key; bind `<Button-1>` on frame+labels (`cursor="hand2"`) → `show_commands_tab()` + `edit_command_clicked(index)`; no command → keep today's chip, no binding.
5. **F26:** `controller._run_test_action` → `error_log.log_exception("action test")`, store `action_test_phrase` + a plain sentence (`launch`+`FileNotFoundError` → `"Could not start <basename>: file not found"`; other `OSError` → `"…Windows refused to run it"`; `ValueError` → `"Could not run the action: the saved value is not valid"`; else `"Could not run the action (details are in the log)"`); window paints it in a new label at card row 5 and clears it on the next Test.

**REGRESSION:** `test_V336_REG_copy_icons_help_and_local_test_error` in new `tests/test_v36_copy_icons.py` — `py -3 -m pytest -q tests/test_v36_copy_icons.py` — **Level B** (real `StatusWindow` on `shared_root` + `windows` fixture + real `AppController`, injected `action_runner`/`open_url`; no own root → **no** `MAPPED_ROOT_MODULES` entry). Every new name is reached through `getattr`/`app_helpers.tray_module` in a `pytest.fail("… is not built yet")` guard (repo precedent `test_ui_shell.require_shell`), so the pre-fix run fails by **assertion**, never by a load error: Edit/Delete `cget("text")` ≠ `"Edit"/"Delete"`, `cget("image") is None`, meta `"90% min"`, `"Auto-refire: 1.5s silence"`, `"Only in: "`, `"A short click…"`, `THEME_NOT_SAVED` lowercase, `listening_label is None`, chip `"Low confidence"`, no `<Button-1>` binding, and a failing Test still painting the tab notice.
**Must change in the same diff (they pin old copy/behaviour):** `tests/test_commands_cards.py:98`, `tests/test_window.py:116`, `tests/test_commands_v33_ui.py:142`, `tests/test_app_filter_ui.py:147,200`, `tests/test_settings_tab.py:115`, `tests/test_mic_picker.py:395,544,678,724`, `tests/test_import_export_settings.py:414`, `tests/test_commands_editor.py:320,661`, `tests/test_activity.py:558-575`, `tests/test_actions_ui.py:317-351`, `tests/test_actions_core.py:519-537`, `tests/test_v36_editor_keyboard.py:46-47`.
**Must stay green:** full suite (`py -3 -m pytest -q`) — window.py radius is the full suite (L71); specifically `test_v36_editor_keyboard` (focus rings on the new labelled buttons), `test_v36_layout`, `test_v36_state_cues`, `test_v36_contrast`, `test_activity`, `test_logo_mark` (I66 guard).

## ALTERNATIVES CONSIDERED
1. Bundle a symbol/icon TTF or use Segoe UI Symbol explicitly — Tk has no per-widget fallback control and a bundled font is a new asset + licence + PyInstaller data entry; the PIL path already exists in `icons.py`.
2. Keep the glyphs, add text labels only — leaves the measured F18 defect (emoji/symbol font, mixed weight) in place, and `listener.py`-free icon rendering costs nothing extra here.
3. Carry `min_confidence` in the history entry (controller `_remember` + listener event) — rejected: `listener.py` is frozen/out of scope and the current commands are already in `snapshot()`.

## RISK / BLAST RADIUS
Card width: three labelled action buttons + the toggle in one column squeeze the 480 px card — measure `phrase.winfo_width()` vs `winfo_reqwidth()`; header: the new switch label costs ~55 px, so re-measure `header_subtitle` (`wraplength=300` > free width ~279) and lower the wraplength if it clips. Hover on `CTkButton` fires `<Enter>/<Leave>` per part (canvas/label) — pin the guarded handler, not the raw event count. `error_log.log_exception` must stay inside the `except` (it reads `sys.exc_info()`); `action_test_error` changing from raw to plain text is a real behaviour change (two tests above). **Must NOT change:** `icons.py` output, the V→bars frames/morph, `listener.py`/`settings.py`/`ui_theme` token values, recognition, v3-31..v3-34 behaviour (focus rings, layout pins, accelerators, scrollbar), and the `Test` button's current action.

## QUESTION FOR ARCHITECT
The Help link target has no target: **no README has ever been committed** (`git ls-files` has none; `git log --all --diff-filter=A -- "README*"` is empty over 406 commits), so `https://github.com/LRGEX/Voice-Commands#readme` opens a repo page with an empty README. Should this item also add a minimal `README.md` (a docs path, no test), or should the Help row link somewhere else?

## LESSONS PROPOSED
- Segoe UI contains no icon glyphs: measured absent from `segoeui.ttf`/`segoeuib.ttf` (present in `seguiemj.ttf`, the colour emoji font): U+270E ✎, U+1F5D1 🗑, U+21BB ↻, U+25B8/U+25BE ▸▾, U+2713 ✓, U+2715 ✕. Any Tk text glyph from that set silently changes font — check `getBestCmap` before calling it an icon.
- This repo has never had a README (`git log --all --diff-filter=A -- "README*"` empty), so any in-app "help/readme" URL needs a shipped doc first.
- `CTkButton.bind()` binds its canvas **and** `_text_label`/`_image_label` (`ctk_button.py:572-581`), so one `<Enter>`/`<Leave>` pair reaches every part — and fires once per part, so a hover recolour needs an inside-the-button guard rather than a per-event toggle.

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
The runner writes .forge/items/v3-35-copy-help-icons/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
