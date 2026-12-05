# Gate 2 request — item v2-03-commands-ui (2026-12-05T17:00:55.026Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? — **PASS**

- **Space mis-map (round-2 major): fixed.** `widgets.py:118-124` now consults `NAMED_KEYSYMS` before `ev.char`. I measured a real generated Space event on this PC: `keysym='space', char=' '`, so the removed char-first order returned `' '`; now it returns `'space'`. All `NAMED_KEYSYMS` values plus `ctrl+`/`alt+` forms pass the real `keyboard.parse_hotkey` (installed 0.13.5). New test `tests/test_commands_recorder.py:172` drives a real Tk event and asserts value, keycaps, parser and no hook (`space`, `ctrl+space`, `alt+space`). No other named keysym has a printable `char` (checked table), so the precedence change has no sibling regression.
- **Stored cooldown > 60 (gate note 2): fixed.** `window.py:1330-1343` sets the field label to the problem text in `ui_theme.BAD` when `extra` exists and the field is untouched; `blocked`/`form_save_clicked` already include `extra`, so Save is disabled. `settings.py:99-102` stays 0-or-more and `settings.py`/`listener.py`/`controller.py` have **zero diff**. Test `tests/test_commands_cards.py:346` asserts text/colour/Save-disabled and that the file is not rewritten before Save, then the fixed help text and Save-normal.
- **Card phrase width: fixed** at `window.py:146,987` (44) with `tests/test_commands_cards.py:265`; the 25-char phrase stays intact, the 69-char one is truncated at that limit.
- Old v1 rows/form are gone on every path (`_build_editor`/`_render_editor`); DESIGN 1–4, the remaining item tests and the gate notes still hold.

## Tests I ran
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py` → **18 passed**, 29.76 s.
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py tests/test_commands_editor.py tests/test_activity.py tests/test_ui_shell.py tests/test_window.py` → **92 passed**, 110.12 s. No failures, none by name.

**Test-quality note.** `08-failbefore` covers only the REG ("the commands recorder is not built yet"), a valid absence guard for the recorder, not for the round-2 fixes. I judged those per test: the Space test fails pre-fix on the char-first line (measured `char=' '`), the cooldown test on the removed `_set_field_message(..., help_text=COOLDOWN_HELP)` line (label `"seconds"`/FAINT). Both target the real defect. `test_the_card_phrase_is_truncated...` asserts the card text against the same `CARD_PHRASE_MAX` the code uses, so it catches a return to 24 but cannot catch a wrong 44: I measured the real card (default window: phrase cell 403 px vs 405 px requested — just fits; at the 440 px minimum: 353 px vs 405 px, ~5 characters clipped with the ellipsis, buttons still visible). The recorder arms via `recorder_clicked()` because the 1×1 off-screen root drops clicks (documented; the canvas binding is asserted). `no_hook_installed` pins the real private names, verified against installed 0.13.5.

## Q2 — Findings
No blocker, no major.

- **minor** — design style leftovers, unchanged from the previous audit: quote glyphs use `TEXT` not `--faint`; `.recorder` border is solid `BORDER`, not dashed nor accent while armed; the stepper is three widgets, not one pill. No behaviour impact.
- **minor** — `close()` calls `_unbind_recorder()` directly and leaves `self.recording` True (the window is destroyed, no effect); hide/apply paths are tested.
- **minor** — the gate note's "unmappable" example `exclam` has no test; `Pause` covers the `None`→hint path, and shifted symbols (`!`, `_`) are real `keyboard` names, so the same hint shows for an unknown one.
- **minor** — at the 440 px minimum window a 44-char card phrase clips a few characters instead of ellipsizing earlier.
- Scope is clean: this delta touches only `window.py` Commands paths, `widgets.py` recorder mapping and tests; no `settings.py`/`listener.py`/`controller.py`, no forbidden paths, no new deps, no weakened tests.

## LESSONS PROPOSED
- A test that rebuilds the expected text from the constant under test (`text[:CONST-1] + "…"`) cannot catch a wrong constant; assert a hard-coded limit or measure the label's requested width against its cell. Evidence: `CARD_PHRASE_MAX=44`, real card cell 403 px (default) / 353 px (minimum) vs 405 px requested.
- [runner] Fail-before ran only the item's REG; the two round-2 fix tests (Space, stored cooldown) were never run pre-fix (both fail by inspection). Running every test the round adds/changes would make the "fails for THIS defect" judgment mechanical.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item completely? · **PASS**

Both majors from the previous audit are fixed at the source, not just at the test:

- **Space mis-mapping** — `widgets.py:120-121`: `NAMED_KEYSYMS` now wins over `ev.char`, so a real Space press (`keysym='space'`, `char=' '`) yields `space`. Only `space` carries both a named keysym and a printable char (`Return/Tab/BackSpace/Delete` carry non-printable chars), so no other key changes. Verified through the real recorder: `space`, `ctrl+space`, `alt+space` → hotkey, keycaps `Space`, `keyboard.parse_hotkey` OK (`tests/test_commands_recorder.py:172-194`).
- **Stored cooldown > 60 s** — `window.py:1329-1337`: when `extra` is set and the field is untouched, the label is painted with the problem text in `BAD` instead of the touched-only help; `blocked` already includes `extra` (`window.py:1352-1355`), so Save is disabled and the file is never rewritten (test asserts `written(path)["commands"][0]["cooldown_sec"] == 90` before and after the fix-to-60).
- **Card phrase width (minor)** — `window.py:146` `CARD_PHRASE_MAX = 44` used only by the card (`window.py:986-987`); the Recent tab still uses `RECENT_PHRASE_MAX` (`window.py:2290`, `2316`). Measured on the real window (480 CTk units = 600 px at the 1.25 widget scaling this PC uses): card 532 px, phrase label allocated 403 px, a 44-character bold-14 label requests 405 px — the "~44 characters" comment matches the measurement.
- The v1 rows/form stay gone; `_render_editor` is still the only list path; `_//` no edits to `settings.py`/`listener.py`/`controller.py` (`git diff --stat 1d31859..HEAD`: 5 files, window/widgets/tests only).

## Tests I ran
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py` → **18 passed**, 30.4 s
- `py -3 -m pytest -q -rf tests/test_commands_editor.py tests/test_window.py tests/test_ui_shell.py tests/test_activity.py` → **74 passed**, 78.5 s
- `py -3 -m pytest -q -rf` (TEST-CMD) → **237 passed, 2 skipped**, 148.5 s, no failures
- Fail-before (`08-failbefore.result.md`): before exit 1 "the commands recorder is not built yet", after exit 0 — a valid absence guard for the REG test. The two correction tests (`space`, stored-cooldown) have no per-test fail-before run, but each fails on the old code by construction: the old `key_name` returns `' '` for Space (`' ' != 'space'`), and the old `_set_field_message` path paints `COOLDOWN_HELP` (`'seconds' != 'must be 60 seconds or less'`). No further fail-before re-run per the assignment.

**Test-quality:** the Space case drives the real recorder with a real Tk event on the gate-1 mapped root and would catch a re-introduction of the ordering bug; the unbind test asserts `root.bind("<KeyPress>") in ("", None)` (the real binding, not just the flag) on Clear, Save and `hide()`; the private pins match installed `keyboard` 0.13.5 (`__init__.py:598 _hotkeys = {}`, `_generic.py` `listening`). The loosened `editor_helpers.states()` does not make the two existing assertions (`test_commands_editor.py:193,294`) vacuous — those rows always carry buttons; both still pass.

## Q2 — Findings
- **minor** — `test_the_card_phrase_is_truncated_only_past_the_cards_width` pins only `CARD_PHRASE_MAX > 25`: a drift to 60 would still pass, and two pixels past the measured fit (403 alloc vs 405 req) means a 44-char phrase can clip the ellipsis glyph itself; wide-glyph phrases overflow further. No behaviour impact (Tk has no text-overflow).
- **minor** — `COMMANDS_FOOTER` (DESIGN 4) is rendered (`window.py:154,708`) but no test pins its text.
- **minor (process)** — the correction's diff is clean: no scope creep, no new deps, no `CLAUDE.md`/`.forge` edits, no weakened tests; `states()` was loosened only for the inline-confirm rows, which is in scope. `CARD_PHRASE_MAX` is additive, not a rename.
- **no finding** — `_form_command`/`_update_form` still hide other stored-invalid values (e.g. a hand-edited negative cooldown) behind the help text until touched; that is the pre-existing touched-only rule and outside gate note 2 (which only requires the >60 window-cap case).

Note for the record: to measure the card width I mapped one scratch Tk window off-screen (1×1-style `overrideredirect` at +32000+32000 in a later run; the first scratch run deiconified at the default position for a few seconds before I corrected it) — test roots only, no repo writes, temp removed; `git status` shows only the runner-owned `.forge/` files.

## LESSONS PROPOSED
- A char-count ellipsis limit must be MEASURED against the real allocated pixel width (CTk widget scaling 1.25 here: 44 bold-14 chars = 405 px vs 403 px allocated), and the test should pin the measured value, not just `> old_limit` (evidence: `CARD_PHRASE_MAX`, `test_the_card_phrase_is_truncated_only_past_the_cards_width`).
- [runner] Fail-before should run per NEW test, not only `-k <REG>`: this round's two correction tests had no before-run; both would have failed for the right reason, but that was established by inspection only.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE a776237

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 150745 ms)

## Item

ITEM: v2-03 Commands tab — the designed Commands tab: command cards with keycaps, an inline editor (add at the top, edit in place), a hotkey RECORDER, a confidence slider and cooldown stepper with live per-field validation, and an inline delete confirm
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-commands`, `.cmd`, `.editor`, `.recorder`, `.stepper`, `.confirm` + `renderCommands`/`validate`/`renderEditor` and the keydown recorder JS (user: "everything approved", ledger I13) + Roadmap v2.3 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Commands frame still holds the v1-01a editor (window.py `_build_editor` ~612, `_open_form` ~1015): plain rows
"phrase → hotkey confidence 0.90 cooldown 3s" with Edit/Delete buttons, a plain form, typed hotkeys, immediate delete.
The approved design defines the new tab.

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`; keycaps from the v2-02 helper):
1. Header row: "Commands" + count (faint) left, "Add command" button (accent, plus icon) right — disabled while a
   form is open.
2. Cards (one per command): the phrase in quotes (semibold 14, ellipsized), a meta line: keycaps · "90% min" ·
   "3 s cooldown"; icon buttons Edit (pencil) and Delete (trash, hover `bad`). A command with an unknown word gets a
   `warn` outline and "Skipped: the model does not know “…”". Delete on the LAST command is disabled with the reason
   "Keep at least one command" (tooltip or a short label). Delete → inline "Delete? [Delete] [Keep]" in that card;
   only [Delete] removes it (then the existing Save/apply path).
3. Editor (Add = a card at the top; Edit = the form takes that card's place): title "New command" / "Edit command";
   - Phrase entry with live validation (the existing `settings.validate_command` + `listener.unknown_words` rules,
     unchanged): an error line in `bad` under the field once touched; "All words known to the speech model" in `ok`
     when valid; else the help text "Two or more English words. Longer, unusual phrases trigger by mistake less often."
   - Hotkey RECORDER: a field "Click, then press the keys"; on click it shows "Press the keys… (Esc to cancel)" with a
     red dot and captures the NEXT key press IN THE WINDOW (Tk `<KeyPress>` bindings on the window, active only while
     recording): modifiers ctrl/alt/shift from the event state + one non-modifier key → a `keyboard`-library hotkey
     string ("ctrl+shift+k", "f1", "m", "alt+c"); Esc cancels; the result is validated with the REAL
     `keyboard.parse_hotkey` (L6). Shown as keycaps with a "Clear" link. A small "Type it instead" link switches to a
     text entry (for keys Tk cannot capture, e.g. Win combos). The investigator MEASURES the Tk keysym → keyboard-name
     mapping on this PC for letters, digits, F1–F12, space, enter, tab, arrows, and the modifier state bits for
     Ctrl/Alt/Shift on Windows, and cites the Tk docs. The recorder uses NO global keyboard hook.
   - "Minimum confidence" slider 50–100 % (step 1) with the value shown ("90%") and the help "Higher = fewer false
     triggers, may miss you" (L23: `CTkSlider.set()` does not run its command).
   - "Cooldown" stepper: − / value / + (0.5 s steps, 0–60), typed values validated, help "seconds".
   - Cancel / "Add command" or "Save" (disabled while any field is invalid). Save keeps the existing atomic save +
     listener restart path (one apply path, L18/L32).
4. Footer help under the list: "Say the phrase exactly. Anything else, in any language, is ignored."

SCOPE: `window.py` (Commands frame), the v2-02 widgets helper if shared pieces are needed, tests. `settings.py` /
`listener.py` / `controller.py` only if a seam is missing, with no behaviour change (state each line).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings files under tmp_path; real Vosk model;
real Listener on WAV fixtures with an injected sender; test-only lock/quit names; all lessons):
- cards: 2 commands → 2 cards with quoted phrase, keycaps texts and "90% min"/"3 s cooldown"; unknown word → warn
  outline + message; last command → Delete disabled with the reason;
- delete: Delete → confirm shown, Keep restores, Delete removes the command from settings.json and the listener
  restarts with one command (ONE live listener thread, L18);
- recorder: real Tk key events delivered to the recording field (event_generate; the investigator measures how to
  deliver them to a withdrawn root) → "alt+c", "ctrl+shift+k", "f5", "m"; Esc cancels and keeps the old value;
  a key Tk cannot name → no change + a hint; every recorded string passes `keyboard.parse_hotkey`; no global hook is
  installed (assert `keyboard` has no hooks after recording);
- "Type it instead" → entry; a bad typed hotkey shows the error and disables Save;
- slider/stepper: values, bounds 0–60, typed "abc" → error; Save disabled until valid;
- add: the form opens at the top, Add disabled while open; Save adds the command (file + listener) and a WAV of the
  new phrase fires its hotkey through the injected sender; edit in place keeps the card order;
- REGRESSION: the recorder test ("alt+c" captured from real Tk key events; pre-fix has no recorder).

OUT OF SCOPE: Activity tab, Settings tab (v2-04), sound on trigger, global hotkey hooks, actions other than hotkeys,
recognition changes, the installer, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; only the main thread touches Tk (L22); never open the real mic, send real keys (the recorder
reads Tk events only — it must never call `keyboard.press`/`send` in tests), show a window (L27), or touch the user's
real app, settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf`
and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-03-commands-ui/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
