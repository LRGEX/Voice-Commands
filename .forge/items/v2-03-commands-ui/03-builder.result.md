## What changed

**`window.py`** — rebuilt the Commands frame to the approved design (the v1-01a plain-row editor is gone):
- header (`Commands` + faint count, accent `+ Add command` disabled while a form is open), one **card** per command (quoted ellipsized phrase, keycaps + `90% min` + `3 s cooldown`, `warn` outline + `Skipped: the model does not know “…”`, pencil/trash buttons, trash hover = bad tint), **inline `Delete? [Delete] [Keep]`**, last-command Delete disabled with `Keep at least one command`;
- one **editor card** inserted at row 0 (Add) or in the command's place (Edit): phrase live validation (unchanged `settings.validate_command` + `listener.unknown_words`, bad/ok/help lines once touched), **hotkey recorder** (`<KeyPress>` on this window's root only, pure mapping in widgets, Esc cancels, Clear, `Type it instead` entry, result validated by the real `keyboard.parse_hotkey`, no hook), **50–100 % slider** with its `%` label driven by the variable trace (L23), **−/+ stepper** 0.5 s steps clamped 0–60 s (window-only rule; `settings.py` untouched), Cancel / Add command / Save through the ONE existing apply path, footer help;
- a stored `min_confidence < 0.50` is raised to the slider floor **with** the warn line `Stored 42% raised to 50% on save` (gate 1 note 3);
- recording is disarmed on Esc, capture, Clear, Cancel, Save, tab switch, hide/close and apply, and the text fields are disabled while armed so no key leaks into an entry.
- `check_model` now repaints the cards once the model state changes (so the warn outline appears).

**`widgets.py`** — pure Tk→`keyboard` mapping (`hotkey_from_event`, state bits Ctrl 0x4 / Shift 0x1 / Alt 0x20000, keysym/char handling, F1–F12, named keys). **`ui_theme.py`** — the two design `color-mix` outlines (`.cmd.warn`, `.editor`).

**Tests** — `tests/editor_helpers.py` follows the card dicts (`require_cards`, `require_form`, `require_recorder`); existing wording assertions updated; two new files `tests/test_commands_recorder.py` (gate-1 mapped off-screen root) and `tests/test_commands_cards.py`.

## Test radius

- `py -3 -m pytest -q -rf` → **233 passed, 2 skipped, 0 failed** (142.5 s). No test failed by name.
- `py -3 -m pytest -q tests/test_commands_recorder.py` → 6 passed; `… test_commands_cards.py` → 8 passed; `test_commands_editor.py` 16, `test_window.py`/`test_ui_shell.py` green.
- `REGRESSION-CMD` run at HEAD → exit 0, `1 passed, 5 deselected`.
- Recorder exception honoured: only `tests/test_commands_recorder.py` maps its own `overrideredirect` 1×1 root at +32000+32000, `focus_force()`, asserts `focus_get() is not None` (fails, never skips), module fixture withdraws+destroys in `finally`. Measured finding: a generated **Button-1** on an unmapped child of that root is dropped, so the test asserts the field's `<Button-1>` binding and runs its bound command; the KeyPress events really are delivered to the window.

**Wording assertions updated (old → new):**
- `tests/test_commands_editor.py:199`: `window.confirm_label.cget("text") == f"Delete {EDITOR_PHRASE!r}?"` → `window.editor_rows[1]["confirm"].cget("text") == "Delete?"` (+ first card's `confirm is None`).
- `tests/editor_helpers.py:109-115`: `row_texts` returned `row["label"]` (the v1 line) → now composes `row["phrase"]` + keycap labels + `row["confidence"]`/`row["cooldown"]`; `states()` unchanged.
- `tests/test_ui_shell.py:264`: `[row["label"].cget("text") …].startswith(PHRASE)` → `window.editor_rows[0]["phrase"].cget("text").strip("“”").startswith(PHRASE)`.
- Extra (same cause): `test_commands_editor.py` valid-phrase label `== ""` → `== "All words known to the speech model"` (×3); `test_window.py` `"0.90"`/`"3s"` → `"90% min"`/`"3 s cooldown"`, and the 26-char phrase is now correctly ellipsized.

## DOCS FOR ARCHITECT
- `CLAUDE.md` → `window.py`: replace the "Commands: add / edit / delete with live validation (settings rules + vocabulary); Save writes settings.json atomically and restarts the listener." sentence with: cards (quoted phrase, keycaps, `N% min`/`N s cooldown`, warn outline + skip line), an inline editor card at the top (Add) or in place (Edit), a Tk-event hotkey recorder (no global hook, validated by `keyboard.parse_hotkey`), a 50–100 % confidence slider (trace-driven label), a 0.5 s cooldown stepper with a **window-only** 0–60 s cap, and an inline `Delete? [Delete] [Keep]`; a stored `< 50 %` confidence is raised with a warn line.
- `CLAUDE.md` → `tests/`: note that `tests/test_commands_recorder.py` is the one module allowed to map an off-screen `overrideredirect` root (gate 1) because Tk only delivers KeyPress to the focused, mapped window.
- Constants changed: `DELETE_LAST_REASON` = "Keep at least one command"; `FORM_ADD_TITLE` = "New command" (editor title) with the button reading "Add command".

## LESSONS PROPOSED
- `[runner]` A regression token for `pytest -k` must be in the test FUNCTION NAME; a token only in the docstring selects nothing (`exit 5`), which the runner would read as not-passing. (this item, measured)
- Tk `event_generate` on a `<Button-1>` is dropped for an unmapped child, while a KeyPress is delivered to the FOCUS window: a 1×1 off-screen root can carry real key-event tests but click tests must run the bound command (the binding itself is asserted). (measured)
- A CTkFrame/CTkLabel owns an internal canvas that `winfo_children()` does not report, so a `while winfo_children(): destroy()` loop never destroys a CTk widget's own canvas — but rebinding a frame's `bind()` on each repaint stacks duplicates on that canvas (`add=True`), so bind only the freshly created children. (measured)

REGRESSION: test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_commands_recorder.py -k COMMANDS_RECORDER_REG
DONE 1d31859
