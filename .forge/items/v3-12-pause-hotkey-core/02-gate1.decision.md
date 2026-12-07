APPROVE — plan is grounded, complete, and within scope; keep `app.py` out of scope and mind the lock-ordering and Win32 queue-init details below.

Notes for the builder:
1. **Answer to investigator's question (`--paused` boot)**: Keep `app.py` out of scope for `v3-12`. Calling `_apply_hotkey` from `controller.py`'s settings-load/apply paths (`start_listener`, `apply_settings`, `ensure_editor_ready`, and `ensure_settings_ready`) is sufficient for this item.
2. **Deadlock & self-join prevention (critical)**:
   - Do **not** call `_apply_hotkey` (which calls `old.stop()` + `join()`) while holding `_toggle_lock` or `_run_lock`. If the `vcv-hotkey` thread is concurrently in `toggle()` waiting on `_toggle_lock`, joining it while holding `_toggle_lock` deadlocks. Guard hotkey state with its own lock and invoke `_apply_hotkey` outside `_toggle_lock` / `_run_lock` (and before `_notify()`).
   - If the requested `pause_hotkey` is already registered and active, `_apply_hotkey` must be a no-op — otherwise pressing the hotkey to resume (`vcv-hotkey` → `toggle()` → `start_listener()`) would tear down and join its own thread.
   - In `GlobalHotkey.stop()`, guard `if thread is not threading.current_thread(): thread.join(...)`.
   - In `exit()`, set `self._closed = True`, stop/unregister the hotkey **before** `stop_listener()`, and keep `self.errors` handling consistent with `_start_locked`'s `self.errors = list(errors)` reset (append any active hotkey registration error after the reset so it is not wiped on restart).
3. **Win32 message-queue race**: On the `vcv-hotkey` thread, call `PeekMessageW(..., PM_NOREMOVE)` before signalling `start()`'s ready event so the thread's message queue is guaranteed to exist before `stop()` can call `PostThreadMessageW(WM_QUIT)`.
4. **Test guard & regression coverage**:
   - Add an `autouse` safety guard in `tests/conftest.py` forbidding real `RegisterHotKey` calls on the default Win32 backend (F117/L42), matching `no_real_io` / `no_real_autostart`.
   - In the regression test `test_pause_hotkey_loads_registers_and_toggles`, verify both directions (listening ON → trigger → OFF → trigger → ON) before `exit()` unregisters.
   - Remember: never edit `CLAUDE.md` or `.forge/**`; put any doc updates under `DOCS FOR ARCHITECT` in the result.
