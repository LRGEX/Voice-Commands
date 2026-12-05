All green, tree clean. Result:

**What changed**
- `controller.py` — under the existing `_run_lock` (Gate 1 correction 1, no new lock): `commands` (last loaded `config.commands`, kept after a stop) and `history` (`deque(maxlen=50)`); `_remember()` on `triggered`→`fired` and `ignored`→`ignored: <reason>`, fields straight from the existing events; new `snapshot()` returning copies of state, status_text, listening, command_count, commands, history, warnings, errors, message. `listener.py`/`settings.py` untouched.
- `window.py` (new) — `StatusWindow` wraps the root `app.py` creates. `request(kind)`/`on_state_changed()` only `queue.put`; `drain()` (armed with `root.after(100)`) reads the queue, calls `snapshot()` only when something arrived, repaints only changed sections (status dot/text, switch via `select()/deselect()`, command rows, newest 20 history rows — fired in the accent colour, ignored muted, notice line hidden when empty). Every Tk-touching method starts with `_assert_main_thread()` (records + raises on an off-main call). Switch click runs `controller.toggle()` on a short-lived thread (Tk thread never waits the 2 s join). Close button = `withdraw`; "exit" request runs `on_exit` on the main thread; `close()` cancels every pending `after` id before `quit()+destroy()` (CTk 6.0.0 leaves 3+ jobs).
- `tray.py` — "Open window" `MenuItem(default=True)` before Exit (left click runs it: `_win32.py:203-204` → `_base.py:630-637`); injected `on_open`/`on_exit` are queue-only.
- `app.py` — real CTk root + `mainloop()` on the main thread, `--show` (deiconify *after* the loop is up: `CTk.mainloop` re-withdraws a hidden root), SIGINT handler that only queues an exit, one main-thread exit path `controller.exit → window.close → tray.stop → lock.release`.
- Tests — `tests/test_window.py` (14, real withdrawn CTk root, real pystray menu objects, real Listener on WAV fixtures with the injected sender), tray menu assertions + 2 tray tests, `RecordingTray` signature, one session Tk root + a message-specific Tcl-init retry.

**Test radius**
- `py -3 -m pytest -q` → **99 passed** (83 before; +14 window, +2 tray), run repeatedly.
- `py -3 -m pytest -q tests/test_window.py -k ITEM05_REG` → 1 passed, 13 deselected.
- REG is not vacuous: making `request()` call `_assert_main_thread()` makes it fail (checked, reverted).
- Known pre-existing flake, not mine: `test_controller.py::test_unknown_word_warning_reaches_the_tooltip` failed once in ~30 post-fix runs (`command_count == 2` because it reads it after the `warning` event but before the listener's `listening` event, listener.py:112-118 vs 127-129); not reproducible in 14 runs on `1ef9331` (`git archive` copy + model junction), and that code path is untouched by this diff. Left as is (out of scope).

**Manual check** — `py -3 app.py --paused --show` (listening OFF, no mic, no keys): window client = 440×560 logical (568×747 px at 125 % DPI), screenshot `%TEMP%\vcv_v005_window_crop.png` (+ full screen `%TEMP%\vcv_v005_window.png`), WM_CLOSE → withdrawn with the process still running, Exit path covered by `test_app`/`test_window`; no leftover `app.py` process. RSS: **64,372 kB hidden** vs **66,704 kB shown → +2.3 MB** (target < 40 MB).
- Gate 1 corr. 5: an `ignored` event without `confidence` renders "—"; the real listener always sets it, so that branch is unreachable through `listener.py` (kept for the documented event contract).

**DOCS FOR ARCHITECT** (CLAUDE.md not edited)
- Files: add `window.py` — CustomTkinter status window (main thread): status dot/text, Listening switch, read-only commands, last 20 triggers, warnings/errors line; close = hide to tray.
- `app.py` entry is now `py -3 app.py [--paused] [--show]` and its main thread runs Tk's `mainloop()`; tray Exit and Ctrl+C only queue an exit that the window's drain performs (`controller.exit → root quit/destroy → tray.stop → lock.release`).
- `tray.py` menu is now status / Listening / Open window (default) / Exit, and its callbacks are queue-only.
- `controller.py` also owns `commands`, the 50-entry `history` and `snapshot()`; the window only ever reads a snapshot.
- `requirements-dev.txt` still lacks `customtkinter` (imported by `window.py`). Not in the item's SCOPE nor in Gate 1's amended scope, so I left it — needs a one-line addition by its owner.

## LESSONS PROPOSED
- This PC's `_tkinter.create` intermittently reports an EXISTING tcl file as unreadable ("Can't find a usable init.tcl/tk.tcl"); plain `tkinter.Tk()` reproduced it in 3/10 pytest runs of 13 roots, CustomTkinter not involved → share one root and retry only that error (tests/conftest.py).
- pystray 0.19.5 Win32 window class is `'%s%dSystemTrayIcon' % (name, id(self))` and is unregistered only inside `run()` (`_win32.py:173,384`): a never-run icon in tests leaks it, and address reuse with the same name dies with `WinError 1410` — name test icons uniquely.
- `CTkLabel.cget("text_color")` returns the `(light, dark)` tuple from `_check_color_type`, not the string passed in — assert on a tracked state value instead.
- `CTk.mainloop()`/`update()` deiconify a root that was never withdrawn (`ctk_tk.py:155-166`), so `--show` must deiconify after the loop is running.
- `pytest -k` on a token that only lives in a docstring selects nothing (L3 recurrence) — put `ITEMnn_REG` in the function name.

REGRESSION: test_worker_thread_requests_never_touch_tk_ITEM05_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_window.py -k ITEM05_REG
DONE 12de626
