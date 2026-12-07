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
