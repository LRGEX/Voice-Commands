# Gate 1 request — item v3-34-editor-keyboard (2026-12-12T07:20:11.091Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-34-editor-keyboard — Tier 2, `risk: high`, GATE-EFFORT: high (F4, F5, F23)

SYMPTOM
Measured with a temp probe (real `StatusWindow` on the real `AppController`, injected Vosk model + listener seams, root withdrawn — the repo's own level-B harness; no listener, mic or key):
- F4 — open Add editor: **22 interactive descendants** (CTkEntry/Button/OptionMenu/Slider/CheckBox) on the card itself, **grid rows 0..30**: Phrase label/entry = rows 1-2, action = rows 4-5, then confidence slider row 12, cooldown stepper row 16, apps rows 18-21, aliases 23-25, re-fire 26-29 all gridded on open. `grep "More options"` over `*.py` → 0 hits.
- F5 — `cget -takefocus` = **'0'** on all 16 probed controls *and* on `listening_switch`, `tabs`, `sound_switch`, `theme_selector`; recorders are bare CTkFrames with only `<Button-1>` (window.py:3325, 3521) and `bind <space>/<Return>` = `''`. `grep "<FocusIn>"` in window.py + widgets.py → **0**; the only focus handlers in play are CustomTkinter's (`ctk_tk.py:81`, `ctk_entry.py:103`).
- F23 — `root.bind()` returns `''` for `<Escape>`, `<Return>`, `<Control-n>`, `<Control-Key-1/2/3>`; root keys today are only `<Map>/<Unmap>` (window.py:752-753) and the recorders' `<KeyPress>/<KeyRelease>` (3376-3382, 3553-3560).

ROOT CAUSE (all MEASURED)
1. **F4**: `_build_editor_card` (window.py:2370-2722) grids every field straight onto the card; there is no container and no disclosure state, so opening the editor always paints rows 0-30.
2. **F5, Tab**: Tk's `tk::FocusOK` returns 0 the moment `-takefocus` is 0, *before* any binding check (`tcl/tk8.6/focus.tcl:129-136`), and CTk leaves `-takefocus 0` on every outer Frame. Only `CTkEntry`'s inner `tkinter.Entry` (`_entry`, takefocus `''`) passes via its class Key bindings. After setting `-takefocus 1` on the targets, `tk_focusNext` walked **frame → inner entry → button label in creation order** (mapped off-screen root) — i.e. the fix is per-target takefocus, and `grid_remove`d fields drop out of Tab for free (`focus.tcl:143` requires `winfo viewable`).
3. **F5, ring**: no CTk class draws a focus cue (`ctk_entry.py:325-331` only touches the placeholder). Ring carriers measured: CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/Switch accept `border_width=2, border_color=ACCENT`; **CTkOptionMenu and CTkSegmentedButton reject `border_color` (ValueError)** — the type selector and the tab rail need another carrier (segment CTkButtons accept it, `SelectedTextSegmented._buttons_dict`).
4. **F23 trap**: keyboard bindings resolve **per bindtag, most specific sequence only**: with `root.bind("<Return>")` or `root.bind("<Control-Key-n>")` present, the recorder's `root.bind("<KeyPress>")` **never runs** for that key (measured on a mapped root) — so the accelerators must be unbound while a recorder is armed (both recorders already have symmetric `_bind_recorder`/`_unbind_recorder`). A binding on the focused widget's own tag runs *in addition* (entry `<Return>` then root `<Return>`, measured) — the clean route for "Enter in a text entry saves".
5. Measured for the ring dispatcher: a root-level `<FocusIn>/<FocusOut>` bound with `add="+"` **sees every focus change** in the window (inner entry, button label, frames) and keeps CTk's own handler (`ctk_tk.py:81`); a binding installed through `CTkFrame/CTkButton.bind` lands on the internal `_canvas`/label and never sees the frame's own focus event.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `window.py _build_editor_card`: move the 19 advanced widgets (confidence head/slider/problems/notice, cooldown label+stepper+problem, apps head/entry/picker/notice/problem, aliases+problem, re-fire checkbox + delay row + both problems) into **one** `self.more_frame`; add `self.more_options_button` (chevron + `ACCENT_TEXT`, summary `· fires at N%+ · X s cooldown · <apps|any app>`) between the action block and that frame; show/hide only the container via `grid()/grid_remove()` (L64), renumber rows inside it.
- Open state = instance attr (`self.more_open`), reset in `_close_form`/`_open_form` and in `_render_editor`'s attribute-nulling block (window.py:2065-2105, it rebuilds the card), re-applied in `_build_editor_card`; start CLOSED unless a hidden field ≠ its default (0.9 / 3 / "" / "" / False / 2) or a hidden problem label has text; `_update_form` (2993, already called after a build) recomputes the summary and forces open on a new hidden-field error, never auto-closes.
- `widgets.py`: one `focus_ring(...)` helper + one root `<FocusIn>/<FocusOut>` dispatcher (`add="+"`, registered per focus target) that applies `border_width=2/border_color=ACCENT` and restores the exact baseline; set `-takefocus 1` on the real target per class (`CTkEntry._entry`; `CTkButton/CTkOptionMenu/CTkCheckBox._text_label`; `CTkSlider/Switch._canvas`; the recorder frames and the segment CTkButtons' frames). Recorder frames: bind `<space>/<Return>` on their own path (base `tkinter.Frame.bind`) → `start_recording()`/`start_pause_recording()` (the click path, Alt/F10 guard untouched). CTkOptionMenu/tab rail: ring on the enclosing frame / segment button (border_color refused).
- `window.py`: bind Esc / Ctrl+N / Ctrl+1-3 on the root with `add="+"`, each guarded by `self._visible` (window.py:918/927); Esc = disarm an armed recorder and stop, else `form_cancel_clicked()`; Ctrl+N = `show_commands_tab()` + `add_command_clicked()` (Add's guard at 3183-3187 stands); Ctrl+1/2/3 = `tabs.set(label)` **then** `_on_tab_changed(name)` (the segmented `set()` does not run the command, window.py:1751-1752). Enter: bind `<Return>` on the editor's text entries only (`CTkEntry.bind` forwards to `_entry`, add enforced), save when `form_save_button` is `normal`. Unbind the four root accelerators in `_bind_recorder`/`_bind_pause_recorder`, rebind in `_unbind_recorder`/`_unbind_pause_recorder`.
- REGRESSION: `tests/test_v36_editor_keyboard.py::test_V336_REG_editor_more_options_focus_and_keys`, level B (real `StatusWindow` on `shared_root`, injected model/seams like `tests/test_v36_layout.py`); run `py -3 -m pytest -q tests/test_v36_editor_keyboard.py`. Fails pre-fix by assertion on pre-existing observables: `getattr(window, "more_options_button", None) is None`, `window.recorder_field.cget("takefocus") == "0"`, `window.root.bind("<Escape>") == ""`, hidden-field `grid_info()` non-empty on open.
- Keep green: the **full suite** (`py -3 -m pytest -q`; L71 — 41/49 files build the window), especially `test_v36_layout` (F12/F40 editor rows), `test_v36_state_cues` (F35 card border flash), `test_commands_recorder`, `test_pause_hotkey_recorder`, `test_hotkey_recorder_keys` (root `<KeyPress>` capture on a mapped root), `test_commands_editor`, `test_commands_cards`, `test_actions_ui`, `test_app_filter_ui`, `test_commands_v33_ui`, `test_window_switch_ring`, `test_logo_mark`.

ALTERNATIVES CONSIDERED
- Bind Ctrl+1-3/Esc on the editor's widgets instead of the root — rejected: they must fire with focus anywhere in the window, only the toplevel tag has that reach; kept for Enter only, where the item itself says "in an editor text entry" (measured: an entry-tag binding runs in addition, so it cannot shadow the recorder).
- Hide the advanced fields by not building them / rebuilding the card — rejected: `_render_editor` rebuilds destroy the focused entry mid-keystroke and drop typed values; L64's `grid_remove()` is the project pattern and free Tab-skipping.
- Draw every ring as a canvas rectangle — rejected: bigger per-class change; `border_width`/`border_color` covers 6 of 8 classes (measured), the two exceptions need one carrier each.

RISK / BLAST RADIUS
- The card is rebuilt on a structural-key change (window.py:2065): `more_open` and the new attributes must be reset there (a stale reference otherwise) and re-applied in the builder, or an open section collapses on a type-instead/apply rebuild.
- `test_window_switch_ring.py:183` asserts **no `border_parts` item** on the switch canvas: the switch ring must restore `border_width` 0 exactly on focus out (the new test is the only thing that focuses it).
- The F35 flash pin (`test_v36_state_cues.py:296-303`, `border_width` 1 + ACCENT → 0 + BORDER) must not be reused for card focus rings.
- `grid_info()` assertions on the picker frame / delay row (`test_app_filter_ui.py:273-339`, `test_commands_v33_ui.py:160-184`) keep passing because `grid_info` is parent-relative — a builder must not "fix" them to `winfo_ismapped`.
- Must NOT change: `icons.py`, the header mark frames/morph (`test_logo_mark`), the recorder VK/modifier logic (v3-17), recognition, the `RegisterHotKey` pause hotkey, token values, and the Tk thread must never wait.

QUESTION FOR ARCHITECT
Ctrl+N while an editor is already open: the Add button refuses (`form_open`, window.py:3184-3187) but the mockup's `openEditor()` closes the current editor first — which behaviour should the item (and its new test) pin?

## LESSONS PROPOSED
- Tk resolves keyboard bindings per bindtag and runs **only the most specific sequence**: a root `<Return>`/`<Control-Key-n>` makes a root `<KeyPress>` capture (the recorder) never fire — unbind accelerators while recording. (mapped-root measurement)
- Every CTk widget reports `-takefocus 0` on its outer Frame; `tk::FocusOK` (`tk8.6/focus.tcl:129`) returns before the binding check, so Tab only ever reaches `CTkEntry._entry` — reachability needs `-takefocus 1` on the specific inner target.
- A root `<FocusIn>/<FocusOut>` with `add="+"` sees every focus change in the window (inner entries, button labels, frames); `CTkFrame/CTkButton.bind` forwards to the internal `_canvas`/label and never sees the frame's own focus event.
- CTkOptionMenu and CTkSegmentedButton refuse `border_color` (ValueError); CTkButton/CTkFrame/CTkEntry/CTkCheckBox/CTkSlider/Switch accept `border_width` + `border_color`.
- `grid_remove`d widgets are skipped by Tab for free (`focus.tcl:143` requires `winfo viewable`).

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-34-editor-keyboard/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
