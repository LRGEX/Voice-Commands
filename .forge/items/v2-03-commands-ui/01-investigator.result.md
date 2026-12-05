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
