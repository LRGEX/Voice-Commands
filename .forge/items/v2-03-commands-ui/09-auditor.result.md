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
