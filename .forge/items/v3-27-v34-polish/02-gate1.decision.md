The investigation, measurements, and plan cover all four `v3-27-v34-polish` requirements cleanly within scope and follow L68 test hygiene.

APPROVE — solid plan, proceed to build.

Notes for the builder:
1. **Answer to Question for Architect:** Yes, guarding the new `start_update_polling` method (and the new `update_check_interval` init parameter, if checked via `inspect.signature`) with `pytest.fail(...)` so the pre-fix run fails cleanly by assertion rather than `AttributeError`/`TypeError` is acceptable.
2. **Shutdown order in `controller.exit()`:** Set `self._update_poll_cancel` under `self._update_lock` right alongside `self._update_cancel` (before joining `_dispatcher` / `_update_thread`) so `vcv-update-poll` wakes immediately and exits in parallel, then join `poll_thread` with `timeout=JOIN_TIMEOUT` (skipping if `current is poll_thread`).
3. **In-place toggle safety:** Remember to check `phrase.winfo_exists()` / `status.winfo_exists()` in `_sync_command_card_enabled` just like `switch.winfo_exists()` in `_render_command_switches`.
