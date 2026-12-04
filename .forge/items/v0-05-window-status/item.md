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
