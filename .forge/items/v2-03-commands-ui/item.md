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
