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
