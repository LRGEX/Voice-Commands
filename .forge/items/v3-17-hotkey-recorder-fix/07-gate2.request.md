# Gate 2 request — item v3-17-hotkey-recorder-fix (2026-12-07T21:58:50.218Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

Root cause verified at file:line, not from the commit message:

- `widgets.py:256-283` — `hotkey_from_event` now resolves the key from `vk_key_name(keycode)` first when `_vk_int(keycode) > 0`, then falls back to `key_name(keysym, char)`. The old code (`d2466f0:widgets.py` `key_name` alone) is exactly why Arabic-layout `keysym="??"`, `char="\x03"` returned `None`. Verified fixed: `py -3 -c "widgets.hotkey_from_event('??','\x03',MOD_CTRL,keycode=0x43)"` → `ctrl+c`; `keycode=0x7B/0x7C/0x13/0x91/0xBC` → `f12/f13/pause/scroll lock/comma`.
- `widgets.py:162-199` — VK table covers the item's whole ranges: `0x41–0x5A`, `0x30–0x39`, `0x70–0x87` (f1–f24), the named VKs, `0xBA–0xC0`, `0xDB–0xDE`, `0xE2`. `key_name` fallback widened to F1–F24 (`:226`) and `Pause`/`Scroll_Lock` (`:149-150`). Modifier VKs recognized in `is_modifier_key(keysym, keycode=0)` (`:203-205`).
- `widgets.py:231-253` — `win32_pressed_modifiers()` uses `GetKeyState` for `0x11/0xA2/0xA3, 0x12/0xA4/0xA5, 0x10/0xA0/0xA1, 0x5B/0x5C`, tests `& 0x8000`, sets explicit `argtypes`/`restype`, catches everything, MSDN URL cited.
- `window.py:460-462` — `read_modifiers=None` seam resolved in the body; `:2645-2657` and `:2873-2885` pass `keycode`/`pressed_modifiers` in *both* recorders; live modifier preview in `_refresh_recorder_ui`/`_refresh_pause_recorder`; `<KeyRelease>` bound/unbound alongside `<KeyPress>` (`:2603-2630`, `:2780-2823`); FocusOut defers to `after_idle` and re-checks `focus_get()` against `pause_recorder_field` and descendants plus held modifiers (`:2823-2861`). Sibling check: `grep` shows these are the only callers of `hotkey_from_event`/`is_modifier_key`, so no path retains the faulty logic.
- Backward compatibility holds: every existing test that omits `keycode` passes unchanged (`483 passed, 2 skipped`).

Fail-before (`04-failbefore.result.md`): the REG fails pre-fix by **AssertionError** (`assert None == 'f13'`), not a TypeError, matching the Gate-1 note ordering; the after run passes. The NEW-TESTS run shows all five new window tests plus the changed `Pause` test fail pre-fix. The window tests fail through the missing `_read_modifiers` seam, but their assertions are on pre-existing observables (`hotkey_var`, `pause_hotkey_var`, saved JSON, `recording` flags), so they would catch a re-introduction, not just the new attribute.

## Test commands + results
- `py -3 -m pytest -q -rf tests/test_hotkey_recorder_keys.py tests/test_commands_recorder.py tests/test_pause_hotkey_recorder.py` → **21 passed** (45 s).
- `py -3 -m pytest -q -rf` (TEST-CMD) → **483 passed, 2 skipped, 0 failed** (435 s; failures would be named per `-rf`, none).
- Extra probe: every `VK_NAMES` entry round-trips through `keyboard.parse_hotkey` (`bad []`), so no VK silently produces an "invalid hotkey" hint.

## Test-quality note
No accept-anything fake: `win32_pressed_modifiers` is exercised against the real Win32 API, and the recorders use an injected deterministic modifier set (no real OS keyboard state, no global hook, no visible window). The `FakeHotkey`/`SilentPlayer` seams are pre-existing patterns and are never asserted as proof of the defect. The one weak assertion — `win32_pressed_modifiers() == tuple(win32_pressed_modifiers())` — is a stability/never-raises check only, not the REG.

## Q2 — Anything introduced?

**minor**
- `VK_OEM_8 (0xDF)` is not in the OEM table (`widgets.py:170-175`) although the item names `0xDB–0xDF`. The comment cites a measured `MapVirtualKeyW(0xDF, MAPVK_VK_TO_CHAR) == 0`, so no printable ASCII exists to map; behavior is a silent hint on that one key, not a break.
- `_key_vk` in `global_hotkey.py` refuses `"comma"`/`"-"`/other punctuation, so a `Ctrl+<punct>` combo records in the Commands tab (which uses `keyboard.parse_hotkey`) but is refused by the Settings Pause recorder. `global_hotkey.py` is explicitly out of scope; reported, not a defect of this diff.
- `_recheck_pause_recorder_focus` returns without disarming when the field no longer exists; harmless on teardown, but the recorder state would stay armed if the widget vanished while the window lived.

No scope creep (4 files: `widgets.py`, `window.py`, the new test, the one approved test edit — no deps, no protected paths, no `listener/settings/controller/global_hotkey/actions/tray` changes). The one deleted assertion in `test_commands_recorder.py` is replaced for the same case (`Execute` still exercises the unnamable-key hint) plus a new positive `Pause` assertion, as Gate 1 approved. No Windows-specific pitfalls found: the VK path is layout-independent, bindings are removed on every exit path, and the deferred FocusOut callback is cancelled and guards `winfo_exists()`.

## LESSONS PROPOSED
- `win32_pressed_modifiers()` belongs with the recorder: MSDN `GetKeyState` returns the state of the *message queue's* last message, so it must never be called off the Tk thread; a future async use would silently read stale bits.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 27d4caa

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 468302 ms)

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
The runner writes .forge/items/v3-17-hotkey-recorder-fix/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
