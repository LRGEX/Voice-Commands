## Q1 — Does it fix the item completely?

**PASS (core)** — the v1 row list/inline form is replaced on every Commands-tab path; nothing from the old editor survives behind a flag.

- Header + count + Add: `window.py:658` (`_build_editor`), 679-689; Add disabled while a form is open / broken / applying: `window.py:953-955`; re-enabled after an apply (`_editor_key = None`, 1730).
- Cards (quoted phrase, keycaps, `90% min` / `3 s cooldown`, warn outline + `Skipped: the model does not know “…”`, inline `Delete? [Delete] [Keep]`, last-command disabled + reason): `window.py:970-1063`, `_skipped_text` 1227, tokens `ui_theme.py:72`.
- Editor at the top (Add) / in the edited card's place (Edit), order preserved: `window.py:911-968`, `_build_editor_card` 1066-1219.
- Recorder: Tk `<KeyPress>` on the toplevel only while armed, `add="+"`, unbound on Esc/capture/Clear/Cancel/Save/tab switch/hide/close/apply (`window.py:1532-1622`, 406, 419, 835, 931, 1697); result validated with the real `keyboard.parse_hotkey` (`_valid_hotkey` 1615); no `keyboard.hook/add_hotkey` call anywhere in `window.py` (only `parse_hotkey` at 1619).
- Slider 50-100 / step 1 with a trace-driven % label (L23), stepper 0-60 ×0.5 with a typed-value cap, per-field live messages, Save-blocked rule: `window.py:1160-1196`, `_update_form` 1295-1345, `step_cooldown` 1678; gate note 2 (window-only 60 s cap, file never rewritten): `_cooldown_extra` 1266.
- Stored confidence < 0.50 raised with the warn line (gate note 3): 1444, 1286-1293.
- Footer/help copy, keycap helper reuse: 658-731; `widgets.py:84-147`.

**One narrow FAIL inside the new recorder (not the defect's root cause):** Space. `widgets.key_name` prefers `ev.char`, and Tk reports `char == " "` for Space (`probe: ('space', "' '", 0)`), so the `NAMED_KEYSYMS["space"]` entry (widgets.py:91,122) is unreachable. Measured on the real widgets: pressing Space stores `hotkey_var == " "`, the field then shows the idle placeholder (`_refresh_recorder_ui` strips, 1631), no Clear link, and Save is **enabled** (`normal`); Ctrl+Space yields `"ctrl+ "`, which `keyboard.parse_hotkey` rejects → “That key cannot be recorded” and the recorder stays armed. The design's own JS maps `" " → "space"` (design/ui-v2.html:490).

## Test commands + results
- `py -3 -m pytest -q -rf tests/test_commands_cards.py tests/test_commands_recorder.py tests/test_commands_editor.py tests/test_window.py tests/test_ui_shell.py` → **62 passed**.
- `py -3 -m pytest -q -rf` → **233 passed, 2 skipped**, 0 failed (145 s); the 2 skips are the pre-existing slow-build tests.
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py -k COMMANDS_RECORDER_REG` → **1 passed** (fail-before file: before exit 1 at `require_recorder`, after exit 0).

## Test-quality note
Fail-before is judged valid: the regression test is not a tautology — it delivers a real `event_generate` KeyPress (Alt state 0x20000) to a really-focused root and asserts the stored string, the keycaps, and `keyboard.parse_hotkey("alt+c")`; pre-fix it fails on the L18-safe existence guard `require_recorder` (`editor_helpers.py:92`), i.e. for the missing recorder, and it would catch a re-introduction. Every new test is likewise behind `require_*`, so the whole new module fails pre-fix as a plain assertion. Hooks assertion is a weak-but-adequate pin (`keyboard._hotkeys`, `_listener.listening`; cited lines 598/296 are correct for 0.13.5). The **entire named-key table is untested** (tests cover letters, F5, digits, Esc, Pause only), which is exactly why the Space bug and any future change to `NAMED_KEYSYMS` go unseen.

## Q2 findings

**minor (test hygiene, hidden):** `tests/test_commands_recorder.py` leaves the recorder armed after `test_a_key_tk_cannot_name…`; `app_helpers.discard_window` (tests/app_helpers.py:74-97) destroys the widgets but never calls `_stop_recording()`/`_unbind_recorder()`, so the next test's `press()` runs the destroyed window's `_on_recorder_key`, which self-unbinds and then raises in `_refresh_recorder_ui`. Evidence: `py -3 -m pytest -q -s tests/test_commands_recorder.py` prints **2 “Exception in Tkinter callback”** (invisible by default). It also means test 5's `root.bind("<KeyPress>") in ("", None)` only holds because the stale handler unbound itself.

**minor (behaviour, narrow):** the Space mapping above.
**minor:** `self._recorder_hint` is dead state (written 1544/1607, never read).
**minor:** design deviations: Delete hover is `CHIP_BG["bad"]` (a tint, window.py:1054) rather than the `bad` colour (design :140); the Add button uses a text `"+"` (684) rather than a plus icon.
**minor:** a model load finishing while the recorder is armed changes the `_render_editor` key (927-929) and silently disarms/rebuilds the card mid-recording.
**minor:** no test for a stored `cooldown_sec > 60` (gate note 2; only the typed `"61"` path is pinned).

No scope creep (settings/listener/controller untouched; `CLAUDE.md`/`.forge/` untouched), no bookkeeping mutations, no destructive operations.

## LESSONS PROPOSED
- Tk reports `Space` as keysym `space` with `char == " "`: a char-first keysym mapper must special-case it, otherwise Ctrl+Space becomes `"ctrl+ "` and the real `keyboard.parse_hotkey` rejects it (measured, v2-03).
- A test helper that destroys a window's widgets must also drop its toplevel event bindings: `discard_window` left the previous window's `<KeyPress>` handler live and the next test printed two Tk callback tracebacks (`pytest -q -s` shows them; captured runs hide them).

VERDICT: ACCEPT
