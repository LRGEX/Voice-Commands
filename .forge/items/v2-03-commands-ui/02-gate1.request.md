# Gate 1 request — item v2-03-commands-ui (2026-12-05T15:50:04.299Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

**Investigation complete — read-only, no repo writes.** (Scratch scripts live in `%TEMP%\v203-inv`; `git status` untouched.)

```
ITEM / TIER        v2-03 Commands tab (design #p-commands) — Tier 2, risk: high, KIND: code

SYMPTOM            Observed by reading (not a defect, it is un-built work): window.py has no card, keycap,
                   recorder, slider-50–100 or stepper anywhere — `grep -c` on window.py: recorder 0, KeyPress 0,
                   stepper 0, parse_hotkey 0. What is there is the v1-01a editor: `_render_editor` window.py:897
                   builds one plain text row/command at :911-913 `f'{phrase}  →  {hotkey}   confidence {..:.2f}
                   cooldown {..:g}s'` with text Edit/Delete buttons (:919-926), a form BELOW the list
                   (`_build_editor` :612, `form_frame` :653, typed `hotkey_entry` :674-677), one shared confirm
                   frame (:633-651) and a 0.50–1.00 slider (:707). Design reference: design/ui-v2.html:144-158
                   (.cmd/.confirm/.editor/.recorder/.stepper), :258-267 (#p-commands), :414-431 renderCommands,
                   :448-479 renderEditor, :482-492 keydown recorder.

ROOT CAUSE         Not a defect — the design is simply not built. Two real findings for the plan:
                   1) MEASURED — **real Tk key events cannot be delivered to a withdrawn root**, so the item's
                      recorder-test recipe as written is impossible. Tk redirects KeyPress to the FOCUS window
                      (Tk 8.6 `event`/`bind` man, tcl-lang.org; tkEvent/TkFocusKeyEvent behaviour): with the
                      root mapped and the focus on an Entry, `event_generate("<KeyPress>",keysym="q")` on the
                      Entry AND on the root ran both the entry and root bindings; with the focus on the root,
                      the same generate on the Entry ran only the ROOT binding. A withdrawn toplevel cannot take
                      focus: `focus -force` on it leaves `focus` = '' (measured). Result: on a withdrawn root the
                      widget binding and a root binding both stay empty while a Button-1 on the same window
                      fires (control) — and on a mapped `overrideredirect` 1×1 CTk root at +32000+32000 with
                      `focus_force()` the identical generate delivers (focus → '.', mapped 1, screen 2560x1440).
                   2) MEASURED — the Tk→keyboard name mapping (prototype run, all four target strings built from
                      real events): keysyms a,z,m,0..9 → char, lowercase ('K' under Shift → 'k'); F1/F5/F12 →
                      'f1/f5/f12'; space/Return/Tab/Escape; Left/Right/Up/Down/Home/End/Prior/Next/Insert/
                      Delete/BackSpace; punctuation arrives as named keysyms ('minus','equal'…) with
                      `ev.char` = '-' etc.; Shift+1 arrives as keysym 'exclam' (unmappable → the
                      "no change + hint" path). State bits: Ctrl 0x4, Shift 0x1, Alt **0x20000** (tkWinX.c:1378
                      ALT_MASK; tkInt.h:1020 `ALT_MASK (AnyModifier<<2)`, AnyModifier 1<<15 → 0x20000; also
                      matched at 0x10). Produced 'alt+c','ctrl+shift+k','f5','m','ctrl+alt+delete' all pass
                      `keyboard.parse_hotkey`, and after them `keyboard._hotkeys == {}`, `_listener.listening
                      is False` (no hook). Related, MEASURED: CTkSlider `set()` writes its variable (a trace
                      fires) but never calls `command=` and CLAMPS out-of-range (42.4→50.0) — ctk_slider.py:336-341,
                      395-402 (L23 confirmed); a command stored below 0.5 is silently raised to 0.5 on Edit (pre-existing).
                   3) SEAM GAP: design caps cooldown at 60 s but settings._cooldown_problem (settings.py:99-101)
                      has no upper bound, so a UI-only cap makes the editor stricter than the file rule.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS 1. window.py: rebuild `_build_editor`(:612)/`_render_editor`(:897) into header (count + Add
                   disabled while open) → card per command (quoted phrase, `widgets.keycaps`, "90% min"/"3 s
                   cooldown", warn outline + "Skipped: the model does not know …" from listener.unknown_words,
                   Edit/Delete, last-one Delete disabled + reason, inline Delete?/Delete/Keep) → editor card
                   inserted at row 0 (Add) or the command's row (Edit) → footer help. KEEP every existing
                   attribute name (editor_rows, form_open, pending_delete, confirm_label, delete_reason_label,
                   add_button, editor_notice_label, phrase_var/hotkey_var/confidence_var/cooldown_var,
                   *_problem_label, form_save_button) so tests/editor_helpers.py and the 724-line editor test
                   file survive (L50); `_editor_key` must also key on controller.model/model_error or the warn
                   outline never appears.
                   2. Recorder in window.py (pure mapping helper in widgets.py so it is testable without Tk):
                   `root.bind("<KeyPress>", …)` only while recording, unbound in cancel/save/close/tab-switch;
                   Esc cancels; mods from state 0x4/0x20000/0x1; printable keys from `ev.char`, named keys
                   from the measured table; result validated by settings.validate_command
                   (keyboard.parse_hotkey); "Clear" + "Type it instead" entry; NO keyboard hook.
                   3. Slider from_=50 to=100, number_of_steps=50, "%" label driven by the variable trace (not
                   `command=`); cooldown stepper −/value/+ (0.5 s, 0–60, typed text validated) with the cap as a
                   window rule unless the Architect adds it to settings.
                   4. REGRESSION test: `tests/test_commands_recorder.py` (own mapped off-screen overrideredirect
                   CTk root, withdrawn+destroyed at the end), test name
                   `test_the_recorder_captures_alt_c_from_real_tk_key_events`; run from repo root:
                   `py -3 -m pytest -q -rf tests/test_commands_recorder.py`. Pre-fix it fails on the
                   `pytest.fail("the commands recorder is not built yet")` guard (assertion, no load error).
                   Cards/delete/add tests → new `tests/test_commands_cards.py`.
                   5. Suites that must stay green: tests/test_commands_editor.py (with the 3 wording assertions at
                   :199, editor_helpers.py:109-115, test_ui_shell.py:264 updated), test_ui_shell.py, test_window.py
                   (:147), test_mic_picker.py, test_activity.py (:635 pins widgets.keycaps and must not change).

ALTERNATIVES CONSIDERED 1. Keep the withdrawn root and drive the recorder with a synthetic `tkinter.Event`
                   object — rejected: it skips the only risky part (real Tk delivery + bind/unbind lifecycle),
                   so the test would pass with a binding that never works.
                   2. Capture the keys with a global `keyboard` hook (hook_key/add_hotkey) — rejected: out of
                   scope in the item, and it starts keyboard's listener thread (measured: `_listener.listening`
                   turns True on the first hook) in the user's desktop.
                   3. Put the 60 s cooldown cap in settings (one rule everywhere) — rejected for now: it changes
                   load() semantics for a hand-edited file (a 90 s entry would become "broken"); window-level cap
                   is the no-behaviour-change route.

RISK / BLAST RADIUS window.py ~600-1140 (editor section) plus the _paint_editor/_editor_key cache; a stale root
                   `<KeyPress>` binding would swallow typing in the whole window if any exit path forgets unbind;
                   `focus_force()` in the recorder test steals focus briefly (one invisible window); ~1000 lines
                   of tests name editor attributes (L50: grep before removing any); the ONE apply path
                   `_start_apply`/`apply_settings` and `check_model` polling must not change; widgets.keycaps
                   behaviour is pinned by test_activity.py:635. Must NOT change: settings/listener/controller
                   rules, recognition, mic picker, Activity tab, frozen-build compatibility.
                   FYI/HYPOTHESIS: a stored min_confidence < 0.5 is silently clamped to 0.5 on Edit (pre-existing).

QUESTION FOR ARCHITECT  The recorder test needs a MAPPED window (measured: the only way to get real Tk key
                   events). May its test module map its own `overrideredirect` 1×1 CTk root far off-screen
                   (+32000+32000, no taskbar/Alt-Tab entry) and `focus_force()` it, as a documented exception to
                   "root withdrawn"/L27? If not, "real Tk key events" must be dropped from the item and the
                   recorder can only be tested through a synthetic event object.

## LESSONS PROPOSED
- Tk delivers `event generate` KeyPress only to the FOCUS window; a withdrawn toplevel can never take focus (`focus -force` leaves `focus` = ''), so key events to it are dropped while Button events fire. Key-event tests must map an `overrideredirect` off-screen root and `focus_force()` it. (measured)
- Real Tk state bits on win32: Ctrl 0x4, Shift 0x1, Alt 0x20000 (tkInt.h:1020 ALT_MASK, tkWinX.c:1378); Shift uppercases a letter keysym and Shift+1 arrives as keysym `exclam`, so map printable keys from `ev.char` and keep a keysym table for named keys. (measured)
- `CTkSlider(variable=…)`: `set()` writes the variable (traces fire) but never calls `command=`, clamps out-of-range instead of raising, and constructing it with an out-of-range variable leaves the variable unclamped while the slider shows `from_`. (measured; extends L23)
```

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
The runner writes .forge/items/v2-03-commands-ui/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
