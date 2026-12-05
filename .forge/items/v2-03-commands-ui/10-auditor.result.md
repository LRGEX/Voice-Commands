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
