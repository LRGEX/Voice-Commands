```
ITEM / TIER
v0-05-window-status · Tier 2 · KIND code · NEW-CODE · risk high

SYMPTOM
not reproduced as a defect (feature item). MEASURED: `grep -rn "tkinter\|customtkinter" --include=*.py . | grep -v /tests/`
→ 0 hits; state exists only as tray.py:105-111 (3 menu items) + `controller.tooltip`; app.py:51 is an idle
`quit_event.wait(POLL_SEC)` loop (the main thread a window needs is spent waiting). Baseline `py -3 -m pytest -q`
→ 83 passed, 1 warning, 11.2 s (HEAD 1ef9331; `git status` unchanged by this role).

ROOT CAUSE
Feature gap, plus mechanisms that constrain the fix:
• MEASURED (docs + probe): Tk threading rule — local docs `C:\Program Files\Python312\Doc\html\library\tkinter.html`
  §Threading model: each interpreter "can be used only by the one thread that created it"; "If the Tcl interpreter is
  not running the event loop and processing events, any tkinter calls made from threads other than the one running the
  Tcl interpreter will fail." Probe (`$TEMP/vcv_inv_v005/tk_thread*.py`): cross-thread `root.after` while the main
  thread slept blocked 1.08 s, then `RuntimeError('main thread is not in main loop')`; with `mainloop()` running the
  same call returned in 0.00 s. A direct tray/dispatcher→Tk call is therefore not safe — it works only while Tk is in
  its event loop, and it blocks a controller thread meanwhile.
• MEASURED (code): the window cannot render the required content from today's controller. `_start_listener` loads the
  commands and keeps only `len(config.commands)` (controller.py:133-145); the "listening" event carries phrase+hotkey
  only (listener.py:127-129 → controller.py:243-248), so confidence/cooldown are lost; `_handle` drops `ignored`
  events (controller.py:257-259), so there is no history/outcome; there is no snapshot API.
• MEASURED (library): CTk 6.0.0 `__init__` already withdraws + `update()`s and leaves 3 pending `after` jobs
  (ctk_tk.py:265-300); destroying a root without cancelling them prints Tcl `invalid command name …update /
  check_dpi_scaling / _windows_set_titlebar_icon` on stderr (probe; clean after `after_cancel`). `CTkSwitch.toggle()`
  runs `command`, `select()/deselect()` do not (ctk_switch.py:407-427). `pystray.MenuItem(default=True)` is the
  left-click action (probe: `icon()` ran the default item; `_base.py:630-637`, `_win32.py:203-204`). `root.protocol
  ("WM_DELETE_WINDOW")` returns a Tcl command name, and `root.tk.call(that)` runs the real close handler (probe).
• MEASURED: v0-04's paused guarantee conflicts with "commands from settings" while never started: tests/test_app.py:71
  asserts the settings file is not even created, and `settings.load` writes it when missing (settings.py:120-126).
• Scope gap (HYPOTHESIS-free, from the code above): the item says "controller.py (history only)", but the controller
  must also retain the loaded command list — otherwise the window must load settings itself (second state owner).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
• window.py (new): wrap the root app.py creates; Tk-free entry points `request(kind)` / `on_state_changed()` do only
  `queue.put`; `drain()` (called by `root.after(100, drain)`) reads `controller.snapshot()` and rewrites only changed
  sections (status text, switch via select/deselect, commands tuple, `history_seq`); every Tk-touching method starts
  with `_assert_main_thread()` appending to `self.tk_violations`; close handler = `withdraw`, open = `deiconify`+`lift`.
• controller.py: add a short-held `_state_lock` (NOT `_run_lock`, which is held across `join()` at 158-181) + a
  `deque(maxlen=50)` history (triggered→fired, ignored→"ignored: <reason>", epoch time), retain the loaded
  `config.commands` for display, add `snapshot()` (state, status_text, listening, commands, history, warnings, errors,
  message) returning copies.
• tray.py: add `MenuItem("Open window", …, default=True)` before Exit; `_open`/`_exit` call injected queue-only
  callbacks (never Tk, never `root.after`).
• app.py: create `ctk.CTk()` on the main thread, `withdraw()` unless `--show`, arm `after(100, drain)`, `mainloop()`;
  the drain's exit path does controller.exit → root.quit/destroy → tray.stop → lock.release; keep `main(start_listening,
  lock_name)`; add a SIGINT handler that enqueues exit (Ctrl+C measured dead under mainloop: KeyboardInterrupt raised in
  an after callback is printed and `mainloop()` keeps running).
• tests: tests/test_window.py (real CTk root withdrawn + real pystray menu objects, drive `drain()`); update
  tests/test_tray.py:47-52 (4 items) and tests/test_app.py:46-55 (RecordingTray signature). REGRESSION:
  `tests/test_window.py::test_worker_thread_requests_never_touch_tk_REG` — run
  `py -3 -m pytest -q tests/test_window.py` (full suite: `py -3 -m pytest -q`). Fail-before is the L15-style
  "window.py is not built yet" assertion (NEW-CODE has no pre-fix window to call; the guard lines are review-pinned).
  Must stay green: all 8 suites / 83 tests (thread+UI item is cross-cutting).

ALTERNATIVES CONSIDERED
• Let the tray/dispatcher call `root.after(0, render)` directly: rejected — measured 1.08 s block + RuntimeError when
  the main thread is not in the event loop; it stalls the controller during shutdown/startup.
• Poll `controller` from a plain `root.after` timer instead of subscribe+queue: workable but needs a snapshot every
  100 ms and cannot deliver the exit/open requests; the queue gives exact wakeups and an idle no-op drain.
• Tk in a dedicated thread, pystray on the main thread: rejected — docs say an interpreter is usable only by its
  creating thread; it would need a second reverse queue and blocks the shutdown path for no gain.

RISK / BLAST RADIUS
• Ctrl+C stops working in `app.py` (measured) — add the SIGINT→queue handler; `--paused` must stay settings-free.
• Main-thread freeze: the switch calls `controller.toggle()` → `stop_listener` join up to 2 s (controller.py:170-172).
• Exit budget: stop_listener 2 s + dispatcher join 2 s (controller.py:172,201) can exceed the 3 s claim; the exit test
  must use a normal listener (a wedged run is refused by design, L18).
• Test hygiene: cancel `root.tk.call("after","info")` ids before `destroy()` (measured stderr noise otherwise); one Tk
  root at a time (docs) — 3 sequential create/destroy cycles measured fine.
• Must NOT change: recognition logic, listener.py/settings.py, the single-instance lock, tray cross-thread setters
  (L16), `_note_end`/refused-start notifications (L19).

QUESTION FOR ARCHITECT
In `--paused`/never-started state, should the window show the settings' commands (requires loading/creating
settings.json at startup and relaxing tests/test_app.py:71) or an empty "no commands loaded yet" list populated from
the last run? The latter keeps v0-04's guarantee and needs only "retain the loaded commands" in the controller.

## LESSONS PROPOSED
- CustomTkinter 6.0.0 leaves pending `after` jobs (`update`, `check_dpi_scaling`, `_windows_set_titlebar_icon`) on a
  root; destroying it prints Tcl `invalid command name …` on stderr unless `root.tk.call("after","info")` ids are
  cancelled first (measured; ctk 6.0.0 ctk_tk.py:265-300).
- `CTkSwitch.toggle()` runs its `command`; `select()/deselect()` do not (ctk_switch.py:407-427) — render with
  select/deselect, simulate a click with toggle().
- `pystray.MenuItem(default=True)` is what a left click runs (`_base.py:630-637`, `_win32.py:203-204`); measured
  `icon()` executes exactly that item.
- `settings.json` caps `min_confidence` at 1 (settings.py:87-90), so L1's 1.01 low-confidence setup is unreachable
  through settings; force a low-confidence row via the listener-factory seam, not the JSON file.
- A Python 3.12 Windows install ships the whole docs tree at `C:\Program Files\Python312\Doc\html` (cite the local
  `library/tkinter.html` §Threading model instead of guessing).
```
