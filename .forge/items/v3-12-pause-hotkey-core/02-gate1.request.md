# Gate 1 request — item v3-12-pause-hotkey-core (2026-12-07T12:37:58.913Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER  v3-12 Global pause/resume hotkey core · Tier 1 · code (NEW-CODE)

SYMPTOM  not reproduced as a defect — the feature does not exist yet (new code). MEASURED: `grep -rn "pause_hotkey\|RegisterHotKey\|GetMessageW\|WH_KEYBOARD_LL" --include=*.py .` → 0 hits. Probe script run in OS temp (exit 0) against the real modules: a settings.json containing `"pause_hotkey": "ctrl+alt+p"` loads with `errors: []`, `hasattr(cfg,'pause_hotkey') = False`, `asdict keys = ['commands','mic_device','model_path','sound_on_trigger','theme','version']`, and `settings.save` drops the key (`saved has pause_hotkey: False`); `inspect.signature(AppController.__init__)` → `['self','settings_path','listener_factory','model','autostart_key_path','autostart_value_name']` (no hotkey seam). So the only toggles are tray/window clicks; in-game pause is impossible.

ROOT CAUSE  Absence of the whole feature, at exact sites: `settings.py:50-59` `Settings` ends at `sound_on_trigger` (no `pause_hotkey` field); `settings.py:277-290` load builds Settings from a fixed key set ("unknown keys are ignored", :280) so a stored pause_hotkey is silently dropped (MEASURED, probe above); `settings.py:329-337` `_as_dict` has a fixed key set, so save rewrites the file without it (MEASURED); `controller.py:87` has no `hotkey_factory` parameter and no hotkey lifecycle anywhere (grep 0); no `global_hotkey.py` exists (repo root listing). HYPOTHESIS (by code reading, not executed): once `controller.py` gains `import global_hotkey`, `tests/test_packaging.py:55-70` adds the unknown root to `imported` and `test_requirements_txt_covers_every_third_party_import` fails unless `LOCAL_MODULES` (:24-28) gains `"global_hotkey"`.

INVESTIGATOR AGREEMENT  single investigator

PLAN + TEST RADIUS
1. New `global_hotkey.py`: `parse_pause_hotkey` + `GlobalHotkey` (daemon `vcv-hotkey` thread, RegisterHotKey/GetMessageW/UnregisterHotKey/PostThreadMessageW, explicit argtypes/restype + MSDN URLs, `start() -> (ok, err)` with bounded 2 s wait, idempotent `stop()`, injectable allow-list backend). Template: `foreground_app.py:11-31` (the project's explicit-ctypes + MSDN-citation precedent).
2. `settings.py`: `DEFAULT_PAUSE_HOTKEY=""`, field after :56, `validate_pause_hotkey` mirroring `validate_apps` (:152), load at :277-290 (absent → `""`; invalid → error + `""`), `_as_dict` :329-337 gains the key. No exact saved-JSON pins exist (grepped: only per-key `json.loads(...)["theme"]` asserts) → no pin updates expected.
3. `controller.py`: `hotkey_factory=None` (:87); one `_apply_hotkey(config)` helper called after the `self.errors` reset in `_start_locked` (:288 — appended earlier would be wiped on the next start), in `apply_settings` (:566 — the item's "`save_settings`" is this method), and on editor-ready loads; trigger → `self.toggle()`; pause_hotkey-only change already skips the restart (`_restart_fields` :555-563 excludes it; `build_listener` :55-60 passes only commands/mic_device/model_path — MEASURED by reading); failure → append to `self.errors` + `_notify()`; `exit()` (:384) must stop the hotkey BEFORE `stop_listener()`, otherwise a deadlock: the hotkey thread blocked in `toggle()`→`_toggle_lock` while `exit()` holds `_toggle_lock` and joins it; add `pause_hotkey` to `snapshot()` :799 and `editor_state()` :477.
4. L63 lists in the same change: `self_test.py:63-66` names tuple, `tests/test_packaging.py:19-22` PRODUCT_MODULES, `:24-28` LOCAL_MODULES.
5. New `tests/test_pause_hotkey.py` with a guarded top-level `try: import global_hotkey / except ImportError: global_hotkey = None` (the file must never load-error pre-fix). **REGRESSION** `test_pause_hotkey_loads_registers_and_toggles`: first statement `assert dataclasses.asdict(settings.load(file_with_ctrl_alt_p)[0]).get("pause_hotkey") == "ctrl+alt+p"` — pre-fix AssertionError MEASURED (probe: asdict has no key), then the controller with an injected fake `hotkey_factory` (register seen incl. MOD_NOREPEAT; trigger → listening False→True; `exit()` → unregister). Plus parse cases, GlobalHotkey lifecycle on the fake backend, and the swap/clear/failure controller tests per the item. Run: `py -3 -m pytest -q tests/test_pause_hotkey.py -rf`. Baseline MEASURED: `py -3 -m pytest -q tests/test_settings.py tests/test_packaging.py -rf` → 48 passed, exit 0. Must stay green: test_settings, test_controller, test_packaging, test_self_test; builder runs the full `py -3 -m pytest -q` once.

ALTERNATIVES CONSIDERED  (1) `keyboard.add_hotkey` (keyboard 0.13.5 is already a dependency, `settings.py:26`): the library installs a `WH_KEYBOARD_LL` hook internally → violates the locked I46 spec (no LL hook, anti-cheat) and the stdlib-only requirement. (2) Tk `bind_all("<KeyPress>")` (the v2-03 recorder's route): fires only with our window focused, useless in-game → does not address the symptom.

RISK / BLAST RADIUS  The three L63 lists; the `exit()` ordering deadlock above; the `self.errors` reset at `controller.py:288`; snapshot/editor_state additions are additive (no exact key-set pins found by grep). Must NOT change: `_restart_fields` (a pause_hotkey-only save must not restart the listener), `window.py`/`tray.py`, recognition logic, and tests must never reach the real `RegisterHotKey` (injected backend/factory only; note `tests/conftest.py` has no user32 guard today — a monkeypatch guard is optional belt-and-braces).

QUESTION FOR ARCHITECT  With a `--paused` boot (`app.py:179` `start_listening=not options.paused`) no settings load runs until a tab opens, so on that boot path the hotkey would never register — are the item's three start sites enough for v3-12, or should a boot-time settings load be added (that needs `app.py`, outside SCOPE)?

## LESSONS PROPOSED
- `AppController._start_locked` resets `self.errors = list(errors)` on EVERY start (`controller.py:288`): a runtime error recorded elsewhere (hotkey failure) must be appended after that reset or it silently vanishes on the next restart.
- The settings file has no whole-JSON equality pins (only per-key `json.loads(...)["key"]` asserts): adding a key to `_as_dict` breaks no existing test; the L63 three-list update is the real coupling (controller importing the new module fails test_packaging unless LOCAL_MODULES gains it).

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-12-pause-hotkey-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
