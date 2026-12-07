Implemented the fix and committed.

## What changed
- **`widgets.py`** — Added the Win32 VK→`keyboard` name table (`vk_key_name`), explicit US OEM table (`0xBC` → `comma`), `f1`–`f24`/`Pause`/`Scroll_Lock` keysym fallbacks, Win32 modifier VKs, `win32_pressed_modifiers()` via `GetKeyState` (`& 0x8000`, explicit `argtypes`/`restype`, never raises), and keycode-first `hotkey_from_event(..., keycode=0, pressed_modifiers=None)` with ordered/deduplicated `ctrl, alt, shift, win`.
- **`window.py`** — Added the injectable `read_modifiers` seam (resolved in the body), passed `keycode` + pressed modifiers in both recorders, live held-modifier preview text, `<KeyRelease>` binding/swallowing and unbinding on disarm, modifier-preview cache participation for the pause recorder, and `after_idle` FocusOut re-checks for child focus / held modifiers. `_cancel_pause_focus_job` carries the required main-thread guard.
- **`tests/test_commands_recorder.py`** — Repurposed the old “Pause cannot be named” test to `Execute` (unmapped VK `0x2B`) and added the positive `Pause` → `pause` assertion.
- **`tests/test_hotkey_recorder_keys.py`** — New tests for the mapper, both recorders (Arabic Ctrl+C, F12/F13), release handling/unbinding, modifier preview, and the focus-out guards.

## Test radius
- `py -3 -m pytest -q -rf tests/test_hotkey_recorder_keys.py` → **6 passed**
- `py -3 -m pytest -q -rf tests/test_commands_recorder.py tests/test_pause_hotkey_recorder.py tests/test_hotkey_recorder_keys.py` → **21 passed**
- `py -3 -m pytest -q -rf` → **483 passed, 2 skipped**. (First run surfaced one failure in the static unguarded-root guard caused by the new `_cancel_pause_focus_job`; fixed by adding `_assert_main_thread()`, then the full suite above is green.)

## LESSONS PROPOSED
- Any new helper that touches `self.root` in `window.py` must call `_assert_main_thread()` first, even a tiny `after_cancel` cleanup: `editor_helpers.unguarded_root_calls()` is an AST check, not a runtime one (v3-17).
- Tk on Windows makes `event.keycode` the Win32 VK; for recorder fixes prefer the VK and keep Tk text as fallback, because `event_generate` cannot synthesize a keysym-less non-Latin key (`"??"`/`"Arabic_…"`).

REGRESSION: test_ARABIC_LAYOUT_REG_unnamed_layout_keys_record
REGRESSION-CMD: py -3 -m pytest -q tests/test_hotkey_recorder_keys.py -k ARABIC_LAYOUT_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_hotkey_recorder_keys.py tests/test_commands_recorder.py::test_a_key_tk_cannot_name_keeps_the_value_and_shows_a_hint
DONE 27d4caa
