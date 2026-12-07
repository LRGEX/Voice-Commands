# Gate 1 request — item v3-17-hotkey-recorder-fix (2026-12-07T21:22:43.195Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-17 Reliable layout-independent hotkey recording (Win32 keycode/VK + GetKeyState modifiers + live modifier feedback + Alt/F10 focus guard) · TIER 1 · KIND code

SYMPTOM
Reproduced at the function level (repo HEAD d2466f0, read-only):
  py -3 -c "import widgets; print(widgets.hotkey_from_event('??','\x03',widgets.MOD_CTRL), widgets.hotkey_from_event('F13','',0), widgets.hotkey_from_event('Pause','',0))"
  -> None None None            (Arabic Ctrl+C, F13, Pause all unusable)
  widgets.is_modifier_key('??') -> False ; key_name('Pause','') -> None ; key_name('Scroll_Lock','') -> None
Not reproduced live: a real Arabic layout / real Alt-F10 / real Win press (changing the OS keyboard layout and sending real keystrokes are outside-repo state changes and forbidden to roles). Code path that explains "no modifier feedback": window.py:2610-2611 returns "break" on a modifier press without touching any widget (MEASURED by reading the executed branch; the same for window.py:2760-2761).

ROOT CAUSE
1. The recorder names a key from the LAYOUT-DEPENDENT Tk text, never from the Win32 key: widgets.py:166-187 `key_name(keysym, char)` accepts only NAMED_KEYSYMS (:150-156), a printable one-char `char`/keysym, and `f1`-`f12`. Under a non-Latin layout Tk's char is a control char (`'\x03'`, not printable) and the keysym is `'??'`, so both branches fail -> None (MEASURED above). Same three gaps kill F13-F24, `Pause`, `Scroll_Lock`; the 12-limit is at widgets.py:184-186.
2. Tk on Windows already hands us the layout-INDEPENDENT code, unused: `event.keycode` IS the Win32 virtual-key code. MEASURED (real Tk 8.6, `event_generate` round trip): A->0x41, 0->0x30, minus->0xBD, F1->0x70, F12->0x7B, F13->0x7C, F24->0x87, Pause->0x13, Scroll_Lock->0x91, Control_L->0x11, Alt_L->0x12, Shift_L->0x10, Win_L->0x5B, semicolon->0xBA, backslash->0xDC.
3. Win modifier: widgets.py:140 MOD_CTRL/MOD_SHIFT/MOD_ALT are the only masks (`widgets.py:135-140` comment: measured 0x4/0x1/0x20000, no Win mask), and hotkey_from_event (widgets.py:189-210) reads only `state`, so a Win press is silently dropped: `hotkey_from_event('c','c',0)` -> `'c'` (MEASURED).
4. Both handlers call the 3-arg form (window.py:2616-2617, window.py:2766-2767) and bind `<KeyPress>` only (window.py:2580-2581, window.py:2734-2735) -> no KeyRelease feedback and no break on release.
5. Premature disarm: window.py:2746-2750 `_on_pause_recorder_focus_out` disarms on ANY `<FocusOut>` of the field. MEASURED in pure Tk (offscreen 1x1 overrideredirect root, `focus -force`): moving focus from a frame to a CHILD label sends FocusOut to the frame (`FocusOut-on-frame` followed by `FocusIn-on-label`). HYPOTHESIS (user report, not measurable here): Windows' Alt/F10 window-menu activation moves focus off the frame, so the pause recorder disarms before the main key.
6. Preview cache trap for the fix: `_refresh_pause_recorder` returns early when `(hotkey, mode, armed)` is unchanged (window.py:2787-2795), so a held-modifier preview must join that key or it will never repaint (L66).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- widgets.py: add `VK_NAMES`/`vk_key_name(keycode)` (letters, digits, 0x70-0x87 f1-f24, the named VKs, OEM 0xBA-0xC0/0xDB-0xDF/0xE2 via an explicit US table; do NOT rely on MapVirtualKeyW alone: MEASURED `MapVirtualKeyW(0xDF, MAPVK_VK_TO_CHAR) == 0`), `win32_pressed_modifiers()` (GetKeyState, VK 0x10/0x11/0x12/0x5B/0x5C, `& 0x8000`, `argtypes`/`restype=c_short`, never raises), `is_modifier_key(keysym, keycode=0)`, `key_name` f1-f24 + Pause/Lock, `hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None)` (keycode first when `>0`, ordered ctrl/alt/shift/win, dedup vs `state`). Cite https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes, .../nf-winuser-getkeystate, .../nf-winuser-mapvirtualkeyw.
- window.py: `read_modifiers=None` kwarg on `__init__` (defaulted in the body, L67) + `self._read_modifiers`; pass `keycode=getattr(event,"keycode",0)` and `pressed_modifiers=self._read_modifiers()` at :2616 and :2766; add `_recorder_release_binding`/`_pause_recorder_release_binding`, bind `<KeyRelease>`, unbind both in `_unbind_*`; modifier-press preview text `"\u25cf  Ctrl + \u2026"` (commands keeps the Esc hint) and add the preview to `_pause_recorder_key`; FocusOut -> `after_idle` re-check: stay armed when `root.focus_get()` is the field or its descendant (`str(path).startswith(str(field)+".")`) or when `self._read_modifiers()` is non-empty.
- REGRESSION: `test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record` in the NEW `tests/test_hotkey_recorder_keys.py` (copy the documented 1x1 offscreen root fixture, tests/test_commands_recorder.py:45-75). Run: `py -3 -m pytest -q -rf tests/test_hotkey_recorder_keys.py`. Pre-fix it fails BY ASSERTION because it uses today's arity first: `hotkey_from_event("??","\x03",MOD_CTRL) == "ctrl+c"`, `("F13","",0) == "f13"`, `("F24","",0) == "f24"`, `("Pause","",0) == "pause"`, `("Scroll_Lock","",0) == "scroll lock"` (all MEASURED None today); the keycode/pressed_modifiers asserts follow in the same test (put them AFTER a pre-existing-observable assert so the pre-fix failure is an assertion, not a TypeError — L62). Same rule for the window tests: set `window._read_modifiers = lambda: ("ctrl",)` (or build with the kwarg only in the one dedicated seam test) so pre-fix they fail behaviourally.
- MUST CHANGE, do not "keep green": tests/test_commands_recorder.py:240-250 `test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint` presses `Pause` and pins `hotkey_var` unchanged + the hint — exactly the behaviour this item reverses (MEASURED: `Pause` must now record `pause`). Rewrite it to an unmapped key: keysym `Execute` (VK 0x2B, generatable, not in the table — MEASURED), and add a positive "Pause records pause" assert. Existing suite to stay green: test_commands_recorder.py (after that edit), test_pause_hotkey_recorder.py, test_pause_hotkey_ui.py, test_commands_cards.py, test_actions_ui.py:130, test_window.py, test_settings_tab.py; full TEST-CMD `py -3 -m pytest -q`.
- Cosmetic, optional: `pretty_key` (widgets.py:85-95) already yields `F13`; `pause`/`scroll lock` render lowercase.

ALTERNATIVES CONSIDERED
- Raw keysym table for Arabic (`Arabic_c_...` -> c) instead of VK: rejected — unbounded, per-layout, and Tk reports `'??'` (no keysym at all) for the reported case.
- `GetAsyncKeyState` instead of `GetKeyState`: rejected per item spec and MSDN (GetKeyState reflects the state at the message being handled, and the recorder runs on the window-owning main thread); GetAsyncKeyState is a viable fallback if a real-build check shows a stale Win bit.
- Reading `event.char` for punctuation only (no MapVirtualKeyW/table): rejected — under Ctrl the char is a control code (MEASURED `'\x03'`), the very failure being fixed.

RISK / BLAST RADIUS
Only two call sites exist (grep: window.py:2616, :2766; nothing else calls `key_name`/`hotkey_from_event`/`is_modifier_key`). Behaviour changes to expect: shifted punctuation now records `shift+1` instead of `shift+!` (MEASURED: `keyboard.parse_hotkey('shift+!')` normalizes to scan code 2 without the shift — the new form is the correct one); `Pause`/F13+ now record instead of hinting; a recorded comma is still refused because `keyboard.parse_hotkey('ctrl+,')` splits on "+" and raises `unexpected ''` (MEASURED, unchanged by this item — comma could be emitted as `comma`, which `keyboard.parse_hotkey('ctrl+comma')` accepts); the pause recorder's validator rejects ALL punctuation by design (`parse_pause_hotkey('ctrl+,')`: "unknown token ','"). Must NOT change: `listener.py`/`settings.py`/`global_hotkey.py`/`actions.py`/`controller.py`/`tray.py`, no global hook (`keyboard._hotkeys == {}`), no visible window, existing hotkey strings for letters/digits/F1-F12, and the "two recorders never armed at once" rule.

QUESTION FOR ARCHITECT
Comma: mapping VK_OEM_COMMA to `","` keeps Ctrl+, UNRECORDABLE in the Commands tab (keyboard's `parse_hotkey` splits on "+", MEASURED) — map 0xBC to the `keyboard` alias `comma` (parses to scan code 51, MEASURED) or keep `","` and accept the known limitation?

## LESSONS PROPOSED
- Tk on Windows `event.keycode` is already the Win32 virtual-key code (MEASURED: F13=0x7C, Pause=0x13, Scroll_Lock=0x91, semicolon=0xBA, Win_L=0x5B via `event_generate` + `%k`); `event_generate(keysym='Arabic_…'/'??')` is impossible ("no keycode for keysym"), so non-Latin layout tests must pass a synthetic event object or call the pure mapper.
- `keyboard.parse_hotkey` splits the string on "+", so a bare `,` main key ("ctrl+,") raises `Can only normalize non-empty string names. Unexpected ''` while `keyboard.parse_hotkey("ctrl+comma")` works (MEASURED) — punctuation hotkeys need the package's alias, not the glyph, for comma only.
- Tk sends `<FocusOut>` to a container when focus moves to one of its CHILDREN (MEASURED: frame -> label gives `FocusOut-on-frame` then `FocusIn-on-label`); a FocusOut-disarm handler is therefore only safe with an `after_idle` re-check of `focus_get()`.
- `MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR)` returns 0 for 0xDF (VK_OEM_8) (MEASURED), so an OEM mapping needs an explicit table, not the API alone.
```
</｜DSML｜ parameter>
</｜DSML｜ invoke>

## Item

ITEM: v3-17 Reliable layout-independent hotkey recording (Win32 keycode/VK + GetKeyState modifiers + live modifier feedback + Alt/F10 focus guard)
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I53 (approved): fix fragile hotkey recording in both the Commands tab recorder and the Settings Pause hotkey recorder so Ctrl+key, F1-F24, Pause/Scroll Lock, Win modifier, and non-Latin (Arabic) active keyboard layouts record reliably without focus theft or silent drops.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on installed build):
Hotkey recording in `widgets.py` + `window.py` is fragile: `Ctrl+key` fails under Arabic/non-Latin keyboard layouts (where Tk sends `keysym='??'` / `'Arabic_...'` and non-printable `char='\x03'`), `Ctrl+symbol` fails, `F13–F24` and `Pause`/`Scroll_Lock` are rejected, `Win` modifier is unsupported, holding `Ctrl` gives no visual feedback, and pressing `Alt` or `F10` triggers Windows' system menu / `<FocusOut>` and disarms the recorder before the main key arrives.

WANTED:
1. Layout-independent key & modifier mapping in `widgets.py`:
   - Add Win32 Virtual-Key (`event.keycode`) mapping (`vk_key_name(keycode)`) used FIRST when `keycode` is provided (integer > 0), with existing `key_name(keysym, char)` as fallback (keeps all existing synthetic-event tests with `keycode=0` or omitted `keycode` working unchanged!):
     - `0x41`–`0x5A` → `"a"`–`"z"`, `0x30`–`0x39` → `"0"`–`"9"`, `0x70`–`0x87` → `"f1"`–`"f24"`, `0x20` → `"space"`, `0x09` → `"tab"`, `0x0D` → `"enter"`, `0x08` → `"backspace"`, `0x2E` → `"delete"`, `0x2D` → `"insert"`, `0x24` → `"home"`, `0x23` → `"end"`, `0x21` → `"page up"`, `0x22` → `"page down"`, `0x25`–`0x28` → `"left"`/`"up"`/`"right"`/`"down"`, `0x13` → `"pause"`, `0x91` → `"scroll lock"`.
     - OEM punctuation VKs (`0xBA`–`0xC0`, `0xDB`–`0xDF`, `0xE2`) mapped via explicit US-layout table or `user32.MapVirtualKeyW(vk, MAPVK_VK_TO_CHAR)` (explicit `argtypes`/`restype`, MSDN URL cited) returning printable ASCII punctuation (e.g. `'-'`, `'='`, `'['`, `']'`, `';'`, `"'"`, `','`, `'.'`, `'/'`, ``'`'``, `'\\'`).
     - Also extend `key_name(keysym, char)` fallback to accept `F1`–`F24` (not just `F1`–`F12`), `"Pause"` → `"pause"`, and `"Scroll_Lock"` → `"scroll lock"`.
     - Recognize Win32 modifier VKs (`0x10`/`0xA0`/`0xA1` Shift, `0x11`/`0xA2`/`0xA3` Ctrl, `0x12`/`0xA4`/`0xA5` Alt, `0x5B`/`0x5C` Win) in `is_modifier_key(keysym, keycode=0)` so pressing a modifier alone never fails or stops recording regardless of layout.
   - Update `hotkey_from_event(keysym, char, state, keycode=0, pressed_modifiers=None)`:
     - Keep signature backward compatible (`keycode=0, pressed_modifiers=None` optional!).
     - Combine modifier bits from `state` (`MOD_CTRL`, `MOD_ALT`, `MOD_SHIFT`) with any extra modifiers reported by `pressed_modifiers` (iterable of `"ctrl"`, `"alt"`, `"shift"`, `"win"` — ordered `ctrl`, `alt`, `shift`, `win`, deduplicated).
   - Provide `win32_pressed_modifiers()` helper using `ctypes.windll.user32.GetKeyState` (`VK_CONTROL=0x11`, `VK_MENU=0x12`, `VK_SHIFT=0x10`, `VK_LWIN=0x5B`, `VK_RWIN=0x5C`, checking `& 0x8000`, explicit `argtypes`/`restype`, MSDN URL cited; never raises).
2. Robust window-only recording in `window.py` (BOTH Commands recorder and Settings Pause hotkey recorder):
   - Add injectable `read_modifiers=None` seam on `StatusWindow.__init__` (defaults in body to `widgets.win32_pressed_modifiers`, so tests can inject deterministic modifier sets without touching real OS key state!).
   - Pass `keycode=getattr(event, "keycode", 0)` and `pressed_modifiers=self._read_modifiers()` into `widgets.hotkey_from_event(...)` in both `_on_recorder_key` and `_on_pause_recorder_key`.
   - **Live held-modifier feedback:** when a modifier-only key is pressed while armed (`is_modifier_key(...)` is True), update the armed recorder's label to show the held modifiers (e.g. `"Ctrl + …"`, `"Ctrl + Alt + …"`) and return `"break"`, so the user immediately sees `Ctrl`/`Alt`/`Shift`/`Win` is detected! On `<KeyRelease>` of a modifier while still armed, refresh back to remaining held modifiers or `"Press keys…"` and return `"break"`.
   - **Prevent `Alt`/`F10` menu theft & premature disarm:**
     - Bind BOTH `<KeyPress>` AND `<KeyRelease>` while armed and return `"break"` on both (stops Windows' default `F10`/`Alt` menu activation from stealing focus!).
     - In `_on_pause_recorder_focus_out`, do NOT disarm when focus merely moved to a child widget of `pause_recorder_field` (or while a modifier key is currently held for `Alt`/`F10` combo entry).

SCOPE: `widgets.py`, `window.py`, tests. No changes to `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`.

TESTS (real CustomTkinter + real `widgets.py` + injected `read_modifiers`; no visible window, no global hook, no real OS hotkeys):
- **REGRESSION**: `widgets.hotkey_from_event(keysym="??", char="\x03", state=widgets.MOD_CTRL, keycode=0x43)` (simulating Arabic layout `Ctrl+C`) returns `"ctrl+c"`, and `keycode=0x7B` (`VK_F12`) / `0x7C` (`VK_F13`) / `0x13` (`VK_PAUSE`) return `"f12"`, `"f13"`, `"pause"` (fails pre-fix: `keysym="??"` with `char="\x03"` returns `None`, `F13` returns `None`).
- `widgets.hotkey_from_event` with `pressed_modifiers=("ctrl", "win")` and `keycode=0x43` returns `"ctrl+win+c"`; `is_modifier_key("??", keycode=0x11)` returns `True`.
- Window recorder tests (Commands recorder + Pause hotkey recorder) with injected `read_modifiers`:
  - Pressing `Ctrl` alone updates armed text to show `"Ctrl + …"` and stays armed; pressing `C` with `keycode=0x43` and Arabic `keysym="??"` records `"ctrl+c"`.
  - Pressing `F12` (`keycode=0x7B`) and `F13` (`keycode=0x7C`) record `"f12"` / `"f13"`.
  - `<KeyRelease>` returns `"break"` while armed and updates held-modifier preview cleanly; unbinds `<KeyRelease>` on disarm.
  - Focus staying inside `pause_recorder_field` children (or modifier held during `Alt`/`F10`) does not prematurely disarm the pause recorder.
- Existing `tests/test_commands_recorder.py` and `tests/test_pause_hotkey_recorder.py` stay green.

OUT OF SCOPE: `v3.3` features, `listener.py`, `settings.py`, `controller.py`, `global_hotkey.py`, `actions.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-17-hotkey-recorder-fix/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
