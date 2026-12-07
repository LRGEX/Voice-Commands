All green and committed; non-`.forge` tree clean. Final report:

**What changed**
- `global_hotkey.py` (new, stdlib-only): `parse_pause_hotkey` (all spec keys/modifiers, the six rejection rules) + `GlobalHotkey` on the `vcv-hotkey` daemon thread — RegisterHotKey/GetMessageW/UnregisterHotKey/PostThreadMessageW/PeekMessageW/GetCurrentThreadId with explicit argtypes/restype and MSDN links, PeekMessageW queue-init before `start()` signals ready, `start() -> (ok, error)` bounded 2 s, idempotent `stop()` (posts WM_QUIT, never joins itself), allow-list `backend` seam.
- `settings.py`: `DEFAULT_PAUSE_HOTKEY`, `Settings.pause_hotkey`, `validate_pause_hotkey`, load (absent → `""`, invalid → one error + `""`), `_as_dict` carries the key.
- `controller.py`: `hotkey_factory=None`; `_apply_hotkey`/`_sync_hotkey_error`/`_stop_hotkey` under a dedicated `_hotkey_lock`, invoked **outside** `_toggle_lock`/`_run_lock` at the gate-1 sites (start_listener, apply_settings, ensure_editor_ready, ensure_settings_ready); same-hotkey no-op (a trigger can never join its own thread); `_start_locked` re-appends the active hotkey error after its reset; `exit()` stops the hotkey before `stop_listener()`; `snapshot()["pause_hotkey"]` = registered value, `editor_state()["pause_hotkey"]` = saved value.
- L63 same-change lists: `self_test._check_imports`, `tests/test_packaging.py` PRODUCT_MODULES/LOCAL_MODULES.
- `tests/test_pause_hotkey.py` (new, 36 tests) + autouse `no_real_hotkey` guard in `tests/conftest.py` (real `Win32Backend.register` refuses in every test, F117/L42).

**Test radius** (commands, exit codes)
- pre-fix REGRESSION run: `py -3 -m pytest -q tests/test_pause_hotkey.py -k ITEM12_REG` → fails `AssertionError: assert None == 'ctrl+alt+p'` (settings.load drops the key — right reason; never re-ran the runner's fail-before).
- `py -3 -m pytest -q tests/test_pause_hotkey.py -rf` → 36 passed.
- radius `... tests/test_settings.py tests/test_controller.py tests/test_packaging.py tests/test_self_test.py -rf` → 62 passed, 1 skipped (pre-existing `VCV_BUILD_TEST` build test).
- full suite `py -3 -m pytest -q -rf` → **420 passed, 2 skipped, 0 failed**, exit 0 (baseline before edits: 384 passed, 2 skipped). No failing tests.

**DOCS FOR ARCHITECT**
1. Scope gap left for v3-13: `window.py:2320 _start_apply` rebuilds `settings.Settings(...)` field-by-field without `pause_hotkey` — once a hotkey is saved, any window apply (theme/mic/commands) rewrites the file with `""` and unregisters it. Fixing it needs `window.py` (forbidden here): v3-13 must add `pause_hotkey=state["pause_hotkey"]`.
2. Contract to pin in v3-13: `snapshot()["pause_hotkey"]` = the REGISTERED hotkey (`""` = off or refused, with the reason in `errors`); `editor_state()["pause_hotkey"]` = the SAVED value.
3. Investigator's `--paused`-boot question: answered by Gate 1 — `app.py` untouched; apply sites are the four controller paths above. A refused registration is retried on the next start/apply.

**LESSONS PROPOSED**
- A new `Settings` field must be threaded through `window.py`'s hand-built `settings.Settings(...)` (`_start_apply`, window.py:2320) or every window apply silently resets it to the default (code-read proof for pause_hotkey; v3-13 carries the passthrough).
- The hotkey swap must run outside `_toggle_lock`: the `vcv-hotkey` thread reaches `start_listener` via `toggle()`, so joining it under the lock deadlocks — the same-hotkey no-op plus `stop()`'s current-thread guard are what make the resume path safe (gate 1 note 2, pinned by `stop_calls == 0` in the REGRESSION).

REGRESSION: test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_pause_hotkey.py -k ITEM12_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_pause_hotkey.py -rf
DONE 782dbf1
