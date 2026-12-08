APPROVE — root causes are measured and the plan is in scope for all three fixes.

Notes for the builder:
- `tray.py` lock re-entrancy: `threading.Lock` is non-reentrant, so do not call `self.refresh()` from inside `with self._lock:` in `_setup()` if `refresh()` also acquires `self._lock`. Use an internal `_refresh_locked()` helper called under `self._lock` from both `refresh()` and `_setup()` (with `icon.visible = True`, `self._image = None`, `self._title = None`, and `self._refresh_locked()` inside the lock, and `self._ready.set()` in `finally:` outside the lock). Keep `_ready.wait()` and `icon.stop()` outside `self._lock` in `stop()`.
- `installer/VoiceCommands.iss`: keep `[InstallDelete]` scoped strictly to `{app}\_internal` (`Type: filesandordirs; Name: "{app}\_internal"`), placed before `[Files]`, with the Inno Setup `[InstallDelete]` doc URL in a comment.
- `window.py` & `tests/test_v241_fixes.py`: follow L68 with a single module-scoped `StatusWindow` on `shared_root` + `close_controller()`, and pin `winfo_manager()` (`""` vs `"grid"`) so the test is DPI-independent.
