Correction round complete.

## What changed
- `widgets.py` — `key_name()` now consults `NAMED_KEYSYMS` **before** `ev.char` (a real Space press carries keysym `space` *and* char `" "`). → audit major 1.
- `window.py` — (a) `_update_form` paints the window's 0–60 s cooldown cap in `BAD` **before** the field is touched, so a stored `cooldown_sec = 90` is an error on open (Save disabled, file never rewritten; `settings.py` untouched); (b) new `CARD_PHRASE_MAX = 44`, used by the card phrase instead of the Recent tab's `RECENT_PHRASE_MAX = 24`; (c) `_ellipsis` docstring de-Recent-ised.
- `tests/editor_helpers.py` — `states()` returns `None` for a card showing its inline Delete confirm instead of raising `KeyError`.
- `tests/test_commands_recorder.py` — `test_space_is_recorded_as_a_named_key` (space / ctrl+space / alt+space, keycaps, `keyboard.parse_hotkey`, no hook) and `test_clear_hide_and_save_each_disarm_the_recorder`.
- `tests/test_commands_cards.py` — `test_a_stored_cooldown_above_the_cap_is_an_error_on_open` and `test_the_card_phrase_is_truncated_only_past_the_cards_width`.
- No `settings.py` / `listener.py` / `controller.py` edits, no new deps, no doc sentences made false.

## Test radius
- Before the fix: `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_commands_cards.py` → **3 failed, 15 passed** for exactly the right reasons (`' ' == 'space'`; `'seconds' != 'must be 60 seconds or less'`; a 25-char phrase cut at 24).
- After: same command → **18 passed**.
- `py -3 -m pytest -q -rf` (TEST-CMD) → **237 passed, 2 skipped** (first round: 233 passed, 2 skipped), no failures.
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py -k COMMANDS_RECORDER_REG` → **1 passed**, exit 0.

## Per-finding replies
- **major — Space mapping**: FIXED. Named-key table first; the test drives the real recorder with real Tk Space events and asserts `space`/`ctrl+space`/`alt+space`, keycaps `Space`, `parse_hotkey` success and `keyboard._hotkeys == {}`.
- **major — stored cooldown > 60**: FIXED. Shown in `BAD` at once with `COOLDOWN_EXTRA`, Save disabled, file untouched; typing 60 clears it (test above). Gate 1 note 2 satisfied without touching `settings.py`.
- **minor — phrase cut at `RECENT_PHRASE_MAX`**: FIXED (`CARD_PHRASE_MAX = 44` = ellipsis on overflow for the 480 px card; 25-char example now whole).
- **minor — quote glyphs `TEXT` not `FAINT`**: why not — a `CTkLabel` has one text colour; splitting the phrase into quote+text+quote labels would re-write 5 pins in 4 test files for a glyph tint, with no behaviour change.
- **minor — recorder border not dashed/accent-tinted while armed**: why not — `CTkFrame` has no dashed border style; the armed state is carried by the red dot + `RECORDER_ARMED` text.
- **minor — stepper is three widgets, not one pill**: why not — CTk has no segmented pill control; −/entry/+ give the same 0.5 s, 0–60 behaviour the design specifies.
- **minor — `editor_helpers.states()` KeyError**: FIXED (returns `None` for a card in inline confirm).
- **minor — Clear / hide / close / apply unbinds untested**: Clear, `hide()` and Save's apply are now pinned; `close()` shares the same `_unbind_recorder()` call (`window.py:419`) and is driven by its own close test.

## LESSONS PROPOSED
- A Tk Space press carries `ev.char == ' '`; a keysym→`keyboard`-name mapper must consult its named-key table before a printable `char`, or `space`/`ctrl+space` become `' '`/`'ctrl+ '` (evidence: `widgets.key_name`, measured event, `keyboard.parse_hotkey`).
- A window-only rule applied to a *stored* value needs its own up-front error line: `_set_field_message`'s touched-only error hides it behind the help text (evidence: stored `cooldown_sec = 90`).

REGRESSION: test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_commands_recorder.py -k COMMANDS_RECORDER_REG
DONE a776237
