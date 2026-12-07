ITEM: v3-12 Global pause/resume hotkey core (Win32 RegisterHotKey + settings + controller)
TIER: 1
KIND: code
risk: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): one global pause/resume keyboard hotkey (blank = off) that toggles Listening ON/OFF from anywhere (including in-game), implemented via Win32 `RegisterHotKey` (official OS API, NO global `WH_KEYBOARD_LL` keyboard hook, anti-cheat safe).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot pause or resume voice listening while in-game without alt-tabbing to the tray or window.

WANTED:
1. New stdlib-only module `global_hotkey.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - `parse_pause_hotkey(text) -> tuple[int, int]`: parses a hotkey string (e.g. `"ctrl+alt+p"`, `"f9"`, `"ctrl+shift+f12"`) into `(modifiers, vk)` for Win32 `RegisterHotKey`:
     - Modifiers: `ctrl` (`MOD_CONTROL=0x0002`), `alt` (`MOD_ALT=0x0001`), `shift` (`MOD_SHIFT=0x0004`), `win` (`MOD_WIN=0x0008`), always OR'd with `MOD_NOREPEAT=0x4000` when registering.
     - Keys: `a`-`z` (`0x41`-`0x5A`), `0`-`9` (`0x30`-`0x39`), `f1`-`f24` (`0x70`-`0x87`), `space` (`0x20`), `tab` (`0x09`), `enter` (`0x0D`), `esc` (`0x1B`), `backspace` (`0x08`), `delete` (`0x2E`), `insert` (`0x2D`), `home` (`0x24`), `end` (`0x23`), `page up` (`0x21`), `page down` (`0x22`), `up`/`down`/`left`/`right` (`0x26`/`0x28`/`0x25`/`0x27`), `pause` (`0x13`), `scroll lock` (`0x91`).
     - Rejects (`ValueError` with a clear message): empty/whitespace-only, unknown token, duplicate modifiers, more than one main key, modifier-only (no main key), or a non-function key with no modifier (e.g. bare `"p"` or `"space"` would break normal typing; F1–F24 and `pause`/`scroll lock` are allowed bare).
   - `GlobalHotkey(hotkey, on_trigger, backend=None)`:
     - Runs a dedicated daemon thread (`vcv-hotkey`) that registers the hotkey on that thread via `user32.RegisterHotKey(None, HOTKEY_ID, mods | MOD_NOREPEAT, vk)`, runs a `GetMessageW` loop waiting for `WM_HOTKEY` (calling `on_trigger()` — catching and swallowing/reporting any exception so the loop never dies), and unregisters via `user32.UnregisterHotKey(None, HOTKEY_ID)` in `finally`.
     - Explicit `argtypes` / `restype` on every `ctypes` Win32 call; cite MSDN URLs for every new Win32 API (`RegisterHotKey`, `UnregisterHotKey`, `GetMessageW`, `PostThreadMessageW`, `PeekMessageW`).
     - `start()` waits (bounded timeout, e.g. 2 s) for the thread's registration result and returns `(ok: bool, error: str | None)` — when `RegisterHotKey` returns 0 (e.g. hotkey already in use by another app), returns `(False, "could not register pause hotkey ...")` cleanly without crashing.
     - `stop()` posts `WM_QUIT` (`PostThreadMessageW`) to the thread and joins it (idempotent; safe to call twice or when never started).
     - Injectable `backend` (allow-list fake in tests) so tests NEVER call real `RegisterHotKey` on the user's desktop (F117/L42).
2. `settings.py`:
   - Add `DEFAULT_PAUSE_HOTKEY = ""` and `pause_hotkey: str = DEFAULT_PAUSE_HOTKEY` to `Settings`.
   - Add reusable `validate_pause_hotkey(value) -> str | None` (`""` is valid = off; non-empty validates via `global_hotkey.parse_pause_hotkey`).
   - Load: absent `pause_hotkey` loads as `""` (backward compatible); invalid `pause_hotkey` appends an error and falls back to `""`.
   - Save: `_as_dict(settings)` includes `"pause_hotkey": settings.pause_hotkey` (update any exact saved-JSON test pins if needed).
3. `controller.py`:
   - `AppController.__init__` accepts optional `hotkey_factory=None` (defaults to `global_hotkey.GlobalHotkey`; tests may inject a fake factory or no-op so existing controller/window tests never register real OS hotkeys!).
   - Manage the active `GlobalHotkey` instance:
     - Start/update it when settings are loaded/applied (on `start_listener`, `ensure_editor_ready`, or `save_settings`).
     - Trigger callback calls `self.toggle()` (thread-safe via existing `_toggle_lock`).
     - Changing ONLY `pause_hotkey` in `save_settings` updates the registered hotkey WITHOUT restarting the Vosk listener (same skip-restart rule as `theme` / `sound_on_trigger`).
     - If registration fails, record a clear warning/error in `self.errors` / `snapshot()["errors"]` and notify subscribers (never raise or break listening).
     - `exit()` stops and unregisters the global hotkey cleanly (before or alongside stopping the listener).
   - Expose `"pause_hotkey"` in `snapshot()` and `editor_state()` (ready for `v3-13-pause-hotkey-ui`).

SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real `settings.py`, real `controller.py`, real `global_hotkey.parse_pause_hotkey`; injected `backend` / `hotkey_factory` — NEVER call real `RegisterHotKey` on the user's desktop!):
- **REGRESSION**: `settings.load` + `AppController` with `pause_hotkey="ctrl+alt+p"` registers the hotkey via the injected factory, firing the trigger toggles listening OFF then ON, and `exit()` unregisters it (fails pre-fix: `settings.load` drops `pause_hotkey`).
- `parse_pause_hotkey`: valid combos (`ctrl+alt+p`, `F9`, `ctrl+shift+f12`, `alt+space`, `pause`), rejects bare letter (`p`), bare `space`, modifier-only (`ctrl+alt`), unknown key (`ctrl+bogus`), duplicate modifier (`ctrl+ctrl+p`), empty/whitespace.
- `GlobalHotkey` lifecycle with allow-list fake backend: `start()` registers with `MOD_NOREPEAT`, `WM_HOTKEY` invokes `on_trigger` (and an exception in `on_trigger` does not kill the loop), `stop()` posts `WM_QUIT` and calls `UnregisterHotKey`, idempotent double `stop()`, failed `RegisterHotKey` returns `(False, error)` cleanly.
- `controller.py`: changing only `pause_hotkey` via `save_settings` swaps the hotkey without restarting the listener; clearing `pause_hotkey` to `""` unregisters without error; registration failure surfaces in `snapshot()["errors"]` without crashing; existing controller/window tests stay green and never call real `RegisterHotKey`.

OUT OF SCOPE: Settings UI (`v3-13`), `window.py`, `tray.py`, recognition logic, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER call real `RegisterHotKey` in tests (use injected backend/factory, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.
