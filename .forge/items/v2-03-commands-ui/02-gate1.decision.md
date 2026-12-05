The plan matches the design and keeps the one save path, the attribute names and the protected rules. The open question gets a narrow, bounded yes.

APPROVE — the recorder test may map its own off-screen overrideredirect root, under the limits below.

AMENDED SCOPE: item.md for v2-03-commands-ui stands in full (DESIGN 1-4, SCOPE, TESTS, OUT OF SCOPE, FORBIDDEN PATHS, RULES), with these changes only:
1. Recorder tests exception to "root withdrawn":
   - Only `tests/test_commands_recorder.py` may map its own CTk root.
   - That root is `overrideredirect(True)`, 1×1, at +32000+32000, with no taskbar or Alt-Tab entry, and it calls `focus_force()`.
   - A module-scoped fixture creates the root, then withdraws and destroys it in `finally`.
   - After `focus_force()` + `update()`, the test asserts that `focus_get()` is not None. If focus is not taken, the test fails with a clear message. It does not skip.
   - Every other test module keeps the withdrawn root.
2. Cooldown cap 0–60 s is a window rule only. `settings.py` stays unchanged. A stored value above 60 shows the field error and disables Save until the user fixes it. The file is never rewritten silently.
3. A stored `min_confidence` below 0.50 must not change silently on Edit. Show a line in `warn`, for example "Stored 42% raised to 50% on save". Test it.

Builder notes (not scope changes):
- When recording starts, move focus to the recorder field, which is not a text widget. The `<KeyPress>` handler returns `"break"`, so no key reaches the phrase entry or the "Type it instead" entry.
- Unbind on every exit path: Esc, a captured key, Clear, Cancel, Save, a tab switch, window hide or close, and the listener apply. Test that a KeyPress after each of Esc, Cancel and a tab switch leaves the hotkey unchanged.
- Map printable keys from `ev.char` and named keys from the measured keysym table. An unmappable key (for example `exclam`) leaves the value unchanged and shows the hint.
- Assert `keyboard._hotkeys == {}` and that `keyboard._listener.listening` is falsy after every recording. Cite `keyboard/__init__.py` lines for these private names.
- Drive the slider "%" label from the variable trace, not from `command=`.
- `widgets.keycaps` behaviour stays as test_activity.py:635 pins it.
- Report the three updated wording assertions (test_commands_editor.py:199, editor_helpers.py:109-115, test_ui_shell.py:264) in the result as old text → new text.
- Lessons proposed (Tk focus/KeyPress, win32 state bits, CTkSlider set/clamp): accepted for the lessons file. The Architect writes them; the builder does not.

Recommendation: Start the builder on this plan now. Watch the recorder test's focus-steal in the gate-2 review.
