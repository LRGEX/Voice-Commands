# Gate 2 request — item v0-05-window-status (2026-12-05T00:28:29.213Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — does it fix the item?

**Claim 1 — the Listening switch follows the real state after a refused start · PASS.** `window.py:233-237` compares `listening_switch.get()` with the snapshot and calls `select()`/`deselect()` only on a mismatch, instead of caching the last snapshot value. The refused path it targets is real: `controller.py:180-186` keeps the unjoined run and `_start_listener` (`controller.py:134-139`) appends the error and leaves `listening` False. Verified myself: in a temp worktree at `41e6ca7` I restored the pre-fix snapshot cache in `_render_status`; `tests/test_window.py:350` then fails with the intended message `switch shows 1, listening False, errors ['the previous listener has not stopped yet']` (`test_window.py:381`), not an incidental error. Fix is complete on the widget path; `toggle()` still runs off Tk (`window.py:310-318`, Gate-1 corr. 2).

**Claim 2 — app.py's own tray→window bridge is now driven · PASS (with a perimeter gap, minor).** `tests/test_app.py:86-171` runs the real `app.main()` (`app.py:33-71`), the real `pystray` menu, and the real `on_open=lambda: window.request("open")` (`app.py:59`), replacing only `TrayIcon.run`; it asserts `tk_violations == []`, `controller.errors == []` and `shown_from == ["MainThread"]` **after** `mainloop` returns. Mutations I ran in a temp worktree: `on_open=window.show` → FAIL; `on_state_changed → self._render()` → FAIL (`controller.errors` non-empty). So the wiring is pinned. Gap: `on_open=lambda: window.root.after(0, window.show)` — a Tk call from the tray thread — **passes** the REG (verified); the guard wraps window methods, not `window.root`, so the item's literal "no Tk off main" claim is broader than the test.

**Item completeness (read at file:line):** history `deque(maxlen=50)` + `_remember` under `_run_lock` (`controller.py:69,283-299`), `snapshot()` copies (`:290`), last loaded commands kept after a stop (`:155`), tray "Open window" `default=True` (`tray.py:120`), close → `hide()` (`window.py:322-323`), exit path `app.py:47-54`, `--paused` still never loads settings, recent/commands/notice rendering (`window.py:200-300`). `git diff 1ef9331..HEAD` touches no forbidden path (`CLAUDE.md`, `.forge`, `listener.py`, `settings.py`, `Start.bat`, model) — checked empty.

**Test commands + results (mine, main checkout `41e6ca7`, clean tree):**
- `py -3 -m pytest -q tests/test_app.py -k ITEM05_REG` → **1 passed** (1.39 s)
- `py -3 -m pytest -q tests/test_window.py::test_the_switch_follows_a_refused_start tests/test_window.py::test_worker_thread_requests_only_queue` → **2 passed** (3.68 s)
- full `py -3 -m pytest -q` → **101 passed** (21.67 s)
- `08-failbefore.result.md`: before 1ef9331 exit 1 (`AttributeError: module 'app' has no attribute 'StatusWindow'`), after 41e6ca7 exit 0. That before-fail is feature absence only — at 12de626 the correct wiring already existed, so no before-tree can fail for the *wiring* defect. The new switch test is **not** in the runner's fail-before (`-k ITEM05_REG` selects the test_app test only); I proved its teeth by mutation, not by trusting it.
- RSS (my own measurement, window only, no tray): baseline 53.4 MB, hidden 60.8 MB, shown 62.4 MB → shown adds **1.62 MB** (target < 40 MB met).
- No process left by me (only pre-existing `discord_clip_voice.py` PIDs 40412/51088 and Hermes pythons); temp worktree removed, `git worktree list` clean.

**Test-quality note.** Real CustomTkinter/pystray/Listener/Vosk/WAV; injected sender and audio; conftest guards intact; no mocks of the thing under test. Two limits: the guard perimeter (root.after hole) and the app REG's failure mode for `on_open=window.show` is an incidental `TclError: ... application has been destroyed` in `wm_state`, not the intended `failures`/`shown_from` assertion (it still fails, so no false pass).

## Q2 — findings

**Blocker/major: none.**

**Minor**
1. `on_open=lambda: window.root.after(0, window.show)` — a Tk call from pystray's thread — survives `ITEM05_REG` (verified). Production callbacks are queue-only today (`app.py:59`, `tray.py:132-144`), so this is a coverage-perimeter gap, not a shipped defect.
2. App REG's mutation failure is incidental (Tcl text "application has been destroyed"), not the assertion the docstring claims; diagnostic quality only.
3. Exit's "within 3 s" is pinned only on the fast path: a concurrent tray toggle holds `_toggle_lock` across a 2 s listener join, so `controller.exit()`/`shutdown()` (`app.py:49`) can exceed 3 s. Bounded (no hang).
4. L19 "toggle from the window" checks window↔controller only (`test_window.py:317-345`); the tray title is asserted for the tray toggle, EOF and error, not at that instant.
5. `tests/conftest.py:50-91` session-wide Tcl retry is outside the Gate-1 file list (carry-over; retries only the exact marker, re-raises after 5 — cannot mask real breakage).
6. Fixed `wraplength=400` (`window.py:191`) on a resizable window: no rewrap on resize (UX only).
7. `test_worker_thread_requests_only_queue` lost the `_REG` token (superseded by the app-level REG); behavior still covered.
8. In the app REG, if "Exit" were removed/renamed, the `KeyError` is swallowed into `failures` in the `finally` (`tests/test_app.py:156-160`) and no exit request is queued → the suite hangs instead of failing. `test_tray.py` would catch the menu change first, so low risk.

**Observation (not this item):** two `discord_clip_voice.py` listeners are running (PIDs 40412, 51088). `CLAUDE.md` warns that two listeners double-press Alt+C; neither holds the app lock (the tray app can still start). Pre-existing, untouched by me.

## LESSONS PROPOSED
- A thread-rule guard that wraps an object's methods misses a raw `window.root.after(...)` from another thread: `on_open=lambda: window.root.after(0, window.show)` passed v0-05's ITEM05_REG (verified in a temp worktree).
- A fix round that adds a second test for the audited defect must put the item's `_REG` token in that test's NAME; `test_the_switch_follows_a_refused_start` got no runner before-run, so its pre-fix failure was only proven by the auditor's mutation.
- [runner] `-k <ITEM>_REG` fail-before covers only the one named regression test; other new tests in the same diff (here the switch test) silently get no before/after evidence.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item? **PASS**

**Claim 1 — the switch follows the real state after a refused start.** PASS. `window.py:233-237` now compares the widget (`listening_switch.get()`) with the snapshot instead of a "last rendered" cache; `select()/deselect()` run only when they differ. Verified by mutation in a temp worktree: restoring the old snapshot-cache logic makes `test_the_switch_follows_a_refused_start` fail with `switch shows 1, listening False, errors ['the previous listener has not stopped yet']` — exactly the audited defect.

**Claim 2 — the REG drives app.py's real tray→window wiring.** PASS. `app.py:57-59` builds the real `StatusWindow` and real `on_open=lambda: window.request("open")`; `tests/test_app.py:86-171` runs the real `app.main()`, real pystray menu items, and replaces only `TrayIcon.run`. Mutation `on_open=window.show` makes `ITEM05_REG` FAIL (it passed the old, self-injected-callback test).

**Item completeness:** history `deque(maxlen=50)` under `_run_lock` (`controller.py:30,69,283-299`), `snapshot()` (`:290`), commands kept after stop (`:155`), tray "Open window" default (`tray.py:120`), close hides (`window.py:140-157`), Exit teardown (`app.py:47-54`, `window.py:325-332`), window content (`window.py:170-300`), main-thread root + `--show` (`app.py:57-66`), SIGINT queue-only (`app.py:43-45,63-64`). `git diff 1ef9331..HEAD -- listener.py settings.py CLAUDE.md .forge vosk-... Start.bat` is empty. RSS measured myself: baseline 53.0 MB, hidden 61.7 MB, shown 61.9 MB → **+0.27 MB** (< 40 MB target).

## Tests run
- `py -3 -m pytest -q` → **101 passed**, 21.40 s.
- `py -3 -m pytest -q tests/test_app.py -k ITEM05_REG` → **1 passed**.
- `08-failbefore.result.md`: before (1ef9331) exit 1, `AttributeError: module 'app' has no attribute 'StatusWindow'`; after (41e6ca7) exit 0. That before-failure proves the feature is absent, not the thread rule (unavoidable for NEW-CODE); my two mutation runs above are the real evidence the tests catch a re-introduction.

## Test-quality note
Real CustomTkinter / pystray / Listener / Vosk / WAV, injected sender and audio, no mic/keys, unique tray names. Fail-before is module-absence only; mutation covers the teeth.

**Minor gap (verified):** the thread guard wraps `StatusWindow` methods only. `on_open=lambda: window.root.after(0, window.show)` — a Tk call from pystray's thread, forbidden by the binding design — **passes ITEM05_REG** in my worktree run. The REG pins "no Tk call off main" at the window-method boundary, not at `root`. Also, under `on_open=window.show` the REG fails via an incidental CTk `TclError: ... application has been destroyed` (the aborted open skips the worker's waits, so Exit lands before `mainloop`), not via the intended `tk_violations`/`shown_from` assertions — still a failure, but indirectly.

## Q2 findings

**Minor**
- Guard perimeter above (`root.after` off-main passes the REG).
- `window.root` is created/withdrawn on the main thread and all production callbacks are queue-only (`app.py:59`, `tray.py:132-144`), so the gap is test-only today.
- Item's L19 "toggle from the window" checks window↔controller only (`tests/test_window.py:317-345`); tray title is asserted in the tray-toggle segment and in EOF/error tests, not for the window-off toggle.
- `Exit` worst case is 2 s listener join + 2 s dispatcher join (`controller.py:29`, `exit`), i.e. 4 s > the item's "within 3 s"; the test exercises only the fast path (passes, ~ms). L18 makes a wedged run unkillable anyway.
- `tests/conftest.py:50-91` session Tcl retry is outside the Gate-1 file list (carry-over; retries only the exact Tcl marker, re-raises after 5).
- Item says "default item = double-click"; pystray runs the default item on a single left click (`tray.py:19-21` cites `_win32.py:203-204`) — matches Gate-1, report only. Fixed `wraplength=400` on a resizable window (UX only).

No protected/forbidden path touched; no new deps; no leftover process from this audit (only the user's console listener PIDs 40412/51088 remain; no `app.py`). Temp worktree removed.

## LESSONS PROPOSED
- A thread-rule test that wraps only the object's methods misses Tk calls made through `root.after`: `on_open=lambda: window.root.after(0, window.show)` passed v0-05's ITEM05_REG while violating the queue-only rule (verified in a temp worktree).
- A mutation that aborts a worker's flow can make the REG fail through an incidental Tcl crash instead of the intended assertion: after `on_open=window.show` the test died in `CTk.mainloop` on a destroyed root, never reaching `tk_violations`/`shown_from`.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 41e6ca7

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 23196 ms)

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
The runner writes .forge/items/v0-05-window-status/12-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 12)
