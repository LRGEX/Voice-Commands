ASK_USER: The revised investigator plan (Input 1) addresses every finding from Gate 1 round 1 and is ready to go, but [item.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/.forge/items/v3-30-window-loop-resilience/item.md) still carries the pre-reject `TEST-CMD` (missing 4 test files in the packet's test radius) and omits `conftest.py` from `SCOPE`, and roles cannot edit `.forge/**`. Please update `item.md` with the rectified `TEST-CMD` and `SCOPE` below, then resume so Gate 1 can approve without a second reject/escalation.

Required updates to [item.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/.forge/items/v3-30-window-loop-resilience/item.md#L35-L39):

1. **`SCOPE`** — add `conftest.py (show-event guard only)`:
   `SCOPE: window.py, app.py, quit_request.py or a new small module for the show event, a new small error-log module (if any), conftest.py (show-event guard only), self_test.py + tests/test_packaging.py (registration only), tests/test_window_loop_resilience.py (new). Existing tests only where an assertion conflicts. Do NOT touch listener.py, controller.py, settings.py, actions.py, updater.py, installer/, CLAUDE.md, or .forge/**.`

2. **`TEST-CMD`** — include the 4 missing test-radius files per [CLAUDE.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/CLAUDE.md#L32-L33):
   `TEST-CMD: py -3 -m pytest -q tests/test_window_loop_resilience.py tests/test_window.py tests/test_app.py tests/test_quit.py tests/test_self_test.py tests/test_packaging.py tests/test_window_responsiveness.py tests/test_lock.py tests/test_logo_mark.py tests/test_commands_editor.py`

Implementation notes verified on Input 1 (for the builder once `item.md` is updated):
- In [app.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/app.py#L140-L159)'s `finally`, guard `error_log.reset(window.root if window is not None else None)` so an early startup failure before `StatusWindow(...)` does not raise `AttributeError`, and stop/join both `vcv-quit-watch` and `vcv-show-watch` before `show_request.close(show_event)` and final `quit_request.close(quit_event)`.
- In [window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py#L766-L824)'s `drain()`, keep `if self._exit_requested: <guarded _shutdown + best-effort root.quit()> elif self._running: self.root.after(self.drain_ms, self.drain)` outside the pass `try/except`, with `finally: self._draining = False`.
- Cite library/Win32 docs for each new external API call (`threading.excepthook`, `tkinter.Misc.report_callback_exception`, auto-reset `CreateEventW`) per [.forge/ledger.md](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/.forge/ledger.md#L17-L20).
