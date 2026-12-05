# Gate 1 request — item v0-05-window-status (2026-12-04T23:08:39.924Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v0-05 status window — a CustomTkinter window on the main thread, opened from the tray: status, Listening switch, the command list (read-only), recent triggers, warnings/errors; close = hide to tray
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" + "Architecture" (user "approved") + Roadmap v0.5 + I3 (user: "add the window in v0") + I2 ("small, beautiful, doesn't take time") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The tray app (v0-04) shows state only as an icon colour and a 128-char tooltip. The user wants a window in v0 that
shows what the app hears and does.

DESIGN (binding, from the approved architecture + lessons L16–L20):
- Tk runs ONLY on the main thread: `app.py` creates the CustomTkinter root on the main thread and runs `mainloop()`
  there (replacing v0-04's main-thread wait). The root starts hidden (`withdraw`) unless `--show` is given.
- NO thread other than the main thread calls Tk/CustomTkinter. The tray thread and the controller's dispatcher thread
  only put requests into a `queue.Queue`; the window drains it with `root.after(<=100 ms, …)` on the main thread.
  ("open window", "state changed", "exit"). The investigator measures and cites the Tkinter threading rule (Python
  docs `tkinter` "Threading model") and confirms no Tk call path from another thread exists (grep every call site).
- The controller stays the single owner of state (v0-04). Add to the controller, under its existing lock, a bounded
  history (e.g. `collections.deque(maxlen=50)`) of recent events: time, phrase, hotkey, confidence, outcome
  (fired | ignored: low-confidence | ignored: cooldown), plus current warnings and the last error. The window READS
  a snapshot; it never mutates controller state except through `toggle()` / `exit()`.
- Tray menu gains "Open window" (default item = double-click). The window close button HIDES it (the app keeps
  running in the tray); tray "Exit" ends everything (listener joined, dispatcher stopped, Tk `quit` + `destroy` on the
  main thread, tray stopped, lock released).
- Window content (dark theme, CustomTkinter defaults, one accent colour; about 440×560, resizable, a minimum size):
  1. header: app name + a coloured status dot (green listening / grey paused / red error) + status text;
  2. a "Listening" switch bound to `controller.toggle()` that follows the real state (also when toggled from the tray);
  3. "Commands": one row per command — phrase → hotkey, confidence, cooldown (read-only; editing is v1);
  4. "Recent": newest first, the last 20 history entries — time (HH:MM:SS), phrase, confidence (2 decimals), outcome;
     fired rows in the accent colour, ignored rows muted;
  5. a warnings/errors line (unknown words, settings errors, listener error), hidden when empty.
- Performance: the window rebuilds only what changed; the drain loop does no work when the queue is empty. Measure
  the app's RSS (working set) with the window hidden vs shown and write both numbers in the result (target: shown
  adds < 40 MB).

SCOPE: `window.py` (new), `app.py`, `tray.py` (menu item + default action), `controller.py` (history only), tests.
`listener.py` / `settings.py` unchanged.

TESTS (real CustomTkinter on the pytest main thread with the root withdrawn, real pystray menu objects without
`icon.run()`, real Listener on WAV fixtures with an injected sender; L1–L20):
- the window shows the commands from settings (2 commands → 2 rows with phrase and hotkey);
- a triggered event from a WAV fixture → after draining, the newest Recent row shows the phrase, confidence and
  "fired"; a cooldown repeat → an "ignored: cooldown" row;
- state agreement after every terminal state (EOF, error, toggle from the window, toggle from the tray): window
  status text == controller status == tray title (L19);
- thread rule: a test that calls the tray's "Open window" handler and the controller notify FROM A WORKER THREAD and
  asserts no Tk call happened off the main thread (e.g. wrap the window's Tk-touching methods with a check of
  `threading.current_thread() is threading.main_thread()` that records violations; assert the list is empty);
- close button hides (window withdrawn, app and listener still running); Exit ends every thread the app started
  within 3 s and the root is destroyed;
- REGRESSION: the off-main-thread test (it cannot pass on a design that calls Tk from the tray thread).

MANUAL CHECK (builder, once): `py -3 app.py --paused --show` with listening OFF (never the real mic, never real keys;
the user's old console listener PID 51088 may be running and does not hold the lock — do NOT start listening), take
a screenshot of the window to the item result as evidence (save it under the scratch/temp folder, NOT in the repo),
open/hide it from the tray handler, Exit; confirm no python process from this check is left.

OUT OF SCOPE: editing commands or settings (v1), pythonw/startup (v0-06), recognition changes, sounds/notifications,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (customtkinter widgets used, `after`, `withdraw`/`deiconify`, `protocol("WM_DELETE_WINDOW")`, pystray
`MenuItem(default=True)`); test-only helpers live under `tests/` (L15); never open the real mic or send real keys.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-05-window-status/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
