ITEM: v3-34-editor-keyboard — the command editor shows phrase + action first with the rest under "More options", every control has a visible keyboard focus ring, and the window has Esc/Enter/Ctrl+N/Ctrl+1-3 (Impeccable F4, F5, F23)
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; F4 "More options" confirmed with "Everything"; mockup design/ui-v3-refine.html scene 4 "Add command editor")
SYMPTOM (Impeccable critique 2026-12-12):
F4 (P1) The inline editor (window.py ~2226-2563) shows ~14 controls at once: phrase, action type, hotkey recorder + Clear
   + "Type it instead", confidence slider, cooldown stepper, only-in apps + "Pick running app", aliases, silence re-fire
   checkbox + delay, Cancel, Save. A first command needs only a phrase and an action.
F5 (P1) No visible focus ring on any CTk control (header switch, tab rail, card buttons/switches, editor fields); the
   hotkey recorders (editor and Settings › Pause hotkey) are CTkFrames bound only to <Button-1>, so Tab cannot reach or
   arm them.
F23 (P2) The window has no keyboard accelerators: no Esc to cancel the editor, no Enter to save, no Ctrl+N to add, no
   Ctrl+1/2/3 to switch tabs.
EXPECTED (match the mockup):
1. Editor order: Phrase (with its help/validation line) -> Action (type selector + its input: recorder / media / text /
   app + Browse / URL, with "Type it instead" for hotkeys) -> a "More options" disclosure button (chevron, ACCENT_TEXT)
   with a one-line summary of the hidden values when closed ("· fires at 90%+ · 3 s cooldown · any app") -> the hidden
   section: confidence, cooldown, only-in apps + "Pick running app", aliases, repeat-after-silence + delay ->
   right-aligned Cancel / Save.
2. "More options" starts OPEN when any hidden field differs from its default or has a validation error; otherwise
   CLOSED. Opening/closing never loses typed values, validation or the Save enabled state; a field error inside the
   hidden section opens it. Show/hide with grid()/grid_remove() (L64 pattern).
3. Focus: every focusable control (header switch, tab rail segments, card buttons and switches, editor fields and
   buttons, Settings controls) shows a visible 2 px ACCENT focus indicator on keyboard focus and removes it on focus out.
   The editor recorder and the Settings pause recorder get takefocus=1; Space or Enter on a focused recorder arms it
   exactly like a click (same code path, same Alt/F10 focus guard). Tab order follows the visual order.
4. Window keys (bound on the root, active only while the window is visible): Esc cancels an open editor (and disarms a
   recorder first if one is armed); Enter in an editor text entry = Save when Save is enabled (never while a recorder is
   armed — the key belongs to the recording); Ctrl+N opens a new command editor on the Commands tab; Ctrl+1/2/3 switch to
   Activity/Commands/Settings. None of these fire while a hotkey recorder is armed (it must record Ctrl+N etc. as a
   hotkey).
5. No global keyboard hook (CLAUDE.md, anti-cheat): only Tk bindings on the window. The global pause hotkey
   (RegisterHotKey) is unchanged.
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31..v3-33 behaviour,
  tokens and layout unchanged; the hotkey recorder's VK/modifier logic (v3-17) unchanged except the added keyboard
  arming; recognition logic frozen; the Tk thread never waits.
SCOPE: window.py, widgets.py, tests/test_v36_editor_keyboard.py (new). Existing tests only where they pin the old editor
  order or visibility. Do NOT touch icons.py, listener.py, controller.py, settings.py, global_hotkey.py, ui_theme.py token
  values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q
