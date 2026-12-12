APPROVE — revised plan, show-event guard, and rectified `TEST-CMD` match `item.md` and cover the full failure mode cleanly.

Notes for the builder and auditor:
- **`window.py` `drain()`**: Keep the guarded `_shutdown()` block with best-effort guarded `self.root.quit()` so a raising `on_exit` still lets `app.py`'s idempotent `finally` complete teardown rather than stranding a timerless `mainloop()`. Keep the single re-arm (`if not self._exit_requested and self._running: self.root.after(self.drain_ms, self.drain)`) outside the pass's `try/except`, and keep `finally: self._draining = False` unchanged.
- **`error_log.py`**:
  - Resolve `settings.default_path()` at call time inside `default_path()` (`import settings`, never `from settings import default_path`, L67) so `tests/conftest.py`'s `no_real_appdata` intercepts it; `install(path=None, root=None)` catches `Exception` (including `AssertionError` under pytest) and disables file writing without raising.
  - Guard against double `install()` overwriting the saved original `threading.excepthook` / `root.report_callback_exception`. In `reset(root=None)`, restore `threading.excepthook`, restore/remove `root.report_callback_exception` cleanly (avoid leaving an extra bound-method cycle if it was not originally in `root.__dict__`), and clear dedup state so tests stay isolated.
  - Keep all file I/O and dedup state under one `threading.Lock`, never assume `sys.stderr`/`sys.stdout` are non-`None`, and bound the file (truncate to the last ~64 KB after any append pushing it over 256 KB, keeping UTF-8 / line boundaries clean).
- **`show_request.py` & root `conftest.py`**:
  - Resolve `EVENT_NAME` in function bodies (L67). In `request_show()`, close every opened handle in `finally` (L46), return `False` on `ERROR_FILE_NOT_FOUND` / `OSError`, and never swallow `AssertionError` so the root `conftest.py` guard always fails tests loudly.
  - Root `conftest.py`: keep the `try: import show_request except ImportError:` guard so fail-before loads cleanly, and include a canary in `VC330F_REG` covering `create()`, `_open()`, and `request_show()` on `show_request.EVENT_NAME`.
- **`app.py`**:
  - Initialize `show_event = None` and `show_watcher = None` before `try:`, create `show_event` inside `try:`, and install `error_log` right after `StatusWindow(...)`.
  - In `finally:`, stop and join both watchers (`vcv-quit-watch` and `vcv-show-watch`), call `error_log.reset(window.root if window is not None else None)` before `window.close()`, close `show_event`, release `lock`, and close `quit_event` LAST (L39).
- **Tests (`tests/test_window_loop_resilience.py`)**:
  - In `VC330B_REG`, also pin that a raising queue item (e.g. `show()` raising once on `"open"`) is popped and not retried forever while a later `"open"`/`"exit"` is still handled.
  - In `VC330D_REG` / `VC330E_REG`, override `show()` in the recording window so no window is mapped onto the user's screen (L27), use the CTk `_window_exists` barrier before triggering exit (as in `tests/test_app.py`), and verify hooks are restored after `app.main()` returns.
  - Cite official library/Win32 doc URLs or installed-package paths for every new external API call (`CreateEventW`, `OpenEventW`, `SetEvent`, `WaitForSingleObject`, `CloseHandle`, `threading.excepthook`, `tkinter.Misc.report_callback_exception`, `traceback.format_exception`). Do not edit `CLAUDE.md` or `.forge/**` (put any doc updates under `DOCS FOR ARCHITECT`).
