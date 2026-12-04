# Gate 1 request — item v0-04-tray-app (2026-12-04T21:38:07.843Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

All measurements are in. Here is the gate packet.

```
ITEM / TIER
v0-04 tray app (app.py + tray.py + controller + lock) · Tier 2 · code · NEW-CODE · risk high

SYMPTOM
not a defect — no tray code exists at all. `grep -rn "pystray|tray|mutex" --include=*.py .` → zero hits;
`py -3 -m pytest -q --collect-only` → `56 tests collected in 0.05s`; deps present: pystray 0.19.5,
pillow 12.3.0, customtkinter 6.0.0 (`py -3 -c "import pystray,PIL,customtkinter;…"`). No .forge/specs/ dir;
the spec is ledger Decisions 2026-12-04 + Roadmap v0.4 (I5 "Locked").

ROOT CAUSE
The layer is missing, and six measured platform facts dictate its shape (all MEASURED unless marked):
 1. `Icon.run()` "must be called from the main thread" (_base.py:194) → unusable with Tk in v0-05.
    `run_detached()` spawns its OWN NON-daemon thread (_win32.py:130-131). m1: returns in 0.1 s, `icon._thread`
    daemon=False → a missed `stop()` hangs the process forever.
 2. `stop()` = `PostMessage(WM_STOP)` (_win32.py:133-134) → cross-thread safe: m1 stop() from another thread
    returned in 0.000 s, loop thread dead in <0.05 s. BUT `stop()` is guarded by `if self._running`
    (_base.py:249) which `_mark_ready` sets only once the loop is up (_base.py:299). m2: `run_detached(); stop()`
    → returned 0.0000 s, `_running=False`, and 0.4 s later the loop thread was ALIVE with `_running=True`
    (silent leak). ⇒ readiness must be recorded in the `setup` callback, which pystray runs on its setup thread
    after `_mark_ready` (_base.py:390-403), and Stop/Exit must wait on it.
 3. `icon.icon` / `icon.title` setters call `Shell_NotifyIcon` on the CALLING thread (_base.py:127-138, 146-153 →
    _win32.py:71-85); m1: set from another thread while the loop owned the window, 0.014 s, no error.
 4. `menu`/`update_menu` rebuilds the HMENU on the calling thread (_win32.py:99-112) while the loop thread uses that
    same handle in `TrackPopupMenuEx` (_win32.py:193-225) — the ONE call the dispatcher must NOT make. It is not
    needed: every menu click is wrapped by `_handler`, which re-runs `update_menu()` on the loop thread in a
    `finally` (_win32.py:283 + _base.py:314-332), re-evaluating `checked`. So the checked item follows the
    controller for free; only the status LINE text goes stale until the next click.
 5. `NOTIFYICONDATAW.szTip` is `WCHAR*128` (_util/win32.py:160). m8: `icon.title = "t"*129` on a visible icon
    raises `ValueError: string too long (129, maximum length 128)` inside the setter → would kill the dispatcher.
    127/128 chars pass. The tooltip must be capped (pystray pipes `title` straight into `szTip`, _win32.py:80-85).
 6. Mutex (m3/m4): a second `CreateMutexW` returns a VALID handle + last-error 183 ⇒ check the error, not the
    handle. `bInitialOwner=False` ⇒ `ReleaseMutex` fails with 288 ERROR_NOT_OWNER even on the creating thread, so
    "release" = `CloseHandle` (object dies with the last handle; OS closes it on a crash) — after CloseHandle the
    next acquire reports err 0. Use one `WinDLL("kernel32", use_last_error=True)` + `ctypes.get_last_error()`
    (mixing plain `windll` read 0 instead of 183). `CreateMutexW(None, False, "")` SUCCEEDS as an unnamed mutex ⇒
    reject an empty name.
 No listener seam is missing: `Listener(events=…, stop_event=…, send_key=…, audio_source=…, model=…)` (listener.py:94)
 already lets ONE controller-owned queue serve every new Listener, so the dispatcher never switches queues.
 listener.py / settings.py need no change.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
 • instance_lock.py — `LOCK_NAME = r"Local\VoiceCommands.Listener"`, `InstanceLock.acquire()` (set_last_error(0) →
   CreateMutexW(None, False, name) → handle and err==183 = "already running"; empty name → ValueError),
   `release()` = CloseHandle. Docs: CreateMutexW / GetLastError / CloseHandle (synchapi, errhandlingapi,
   handleapi) + ERROR_ALREADY_EXISTS 183 + "Local\" namespace (termserv/kernel-object-namespaces) +
   docs.python.org/3/library/ctypes.html#ctypes.get_last_error.
 • controller.py — `AppController`: ONE `queue.Queue` + ONE dispatcher thread (`get(timeout=0.25)`, L2) +
   `subscribe(fn)`; `start_listener()` from `settings.load(path)` via an injectable `listener_factory`; thread names
   "vcv-listener"/"vcv-dispatch" so tests can count them; `stop_listener()` = stop_event.set() + join(2) under one
   toggle lock (never a second listener); `toggle()`; `exit()`; `state`/`tooltip` ("listening (N commands)",
   "paused", "error: …", "last: <phrase> <conf>"); settings errors in `self.errors` → tooltip, never raised.
 • tray.py — 3 Pillow RGB 64×64 images built once (`Image.new` + `ImageDraw.Draw().ellipse`, docs pillow
   Image.html/ImageDraw.html); menu = disabled status line + "Listening" (`checked=lambda item: c.listening`) +
   "Exit"; `run()` = `run_detached(setup=…)` setting `visible=True` + a ready Event; `stop()` = wait ready (≤2 s)
   then `icon.stop()`; `refresh()` touches icon/title only on change, title capped ≤120 chars.
 • app.py — `main()`: lock → controller + tray → main thread `Event().wait()`; Exit releases the lock, returns 0.
 • discord_clip_voice.py — `main(settings_path=None, lock_name=None) -> int`: lock FIRST (a second start must not
   write settings.json), print "already running", return 0; `sys.exit(main())` at the bottom.
 REGRESSION: `test_toggle_10_cycles_ITEM04_REG_one_listener_thread` in `tests/test_app.py`;
   `py -3 -m pytest -q tests/test_app.py -k ITEM04` from the repo root.
   FAIL-BEFORE TRAP (L13/L18): a test file importing app/tray/controller at module level is a LOAD error in the
   before tree. Import them INSIDE the tests through `tests/app_helpers.py` (copied: path contains "test") whose
   ModuleNotFoundError handler raises `pytest.fail("tray item not built yet")` — no load-error words.
 Plus tests/test_lock.py (first/second/re-acquire, empty name, `discord_clip_voice.main(lock_name=…)` → 0 with the
 lock held), tests/test_tray.py (images + 3 menu entries + checked; never run()/run_detached), tests/test_controller.py
 (on→listening, off→dead ≤2 s, 10 cycles = ≤1 live listener thread, trigger/error → state, exit = all threads dead ≤3 s).
 Must stay green — all 56: test_listener, test_multi_command, test_model_path, test_settings, conftest guards.
 EDIT tests/test_settings.py:265-268 (call it with a test-unique `lock_name`; path-less main() then still hits the
 APPDATA guard) and keep tests/test_listener.py:151 true (importing the wrapper creates no mutex).

ALTERNATIVES CONSIDERED
 • `icon.run()` on a dedicated thread instead of `run_detached()`: the docstring forbids it (_base.py:194) and it
   blocks, leaving no main thread for v0-05's Tk. Rejected.
 • `ReleaseMutex` as the lock release: measured ERROR_NOT_OWNER (288) with the standard `bInitialOwner=False`
   create; `CloseHandle` is the correct release and also covers a crash. Rejected.
 • A dispatcher per listener (its own queue per toggle): needs re-pointing each cycle and briefly runs two
   dispatchers — the same class of bug as two listeners. One queue, one dispatcher. Rejected.

RISK / BLAST RADIUS
 Must NOT change: grammar/threshold/cooldown, the event dict shapes, `Listener.run()` semantics, the console
 wrapper's stop/join, the 56 tests. New visible behaviour: a second start exits 0 with "already running"
 (Start.bat too). The tray loop thread is non-daemon, so Exit must really stop the icon — the exit test asserts
 THREADS die, not that main() returned. `_IterableSource._feed` is a daemon thread (listener.py:208) that lingers
 while a generator blocks, so the exit test's source must end ≤50 ms after the stop. `Model()` costs 0.45 s per
 toggle (measured) → inject the session `model` fixture in tests; production toggle shows ~0.5 s before
 "listening". DestroyIcon/LoadImage inside a cross-thread `icon.icon` (_win32.py:344-366) racing the loop's paint
 is an accepted bounded race — HYPOTHESIS, not reproduced as a fault. Menu status text refreshes only on a click;
 the tooltip carries live status.

QUESTION FOR ARCHITECT
 An unexpected listener end (WAV EOF in tests, or `run()` returning without a stop request) — state "paused" or
 "error"? I propose "paused" + tooltip "listener ended" (red stays reserved for the `error` event / no command left).

## LESSONS PROPOSED
- pystray 0.19.5 `run_detached()` starts a NON-daemon thread (_win32.py:131) and `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`): the icon leaks and the process never exits. Record readiness in the `setup`
  callback and wait for it before stopping (measured).
- `NOTIFYICONDATAW.szTip` is 128 wide (`_util/win32.py:160`): setting `icon.title` to 129+ chars on a visible icon
  raises ValueError inside the setter (measured) — cap the tooltip.
- Win32 mutex singleton: the second `CreateMutexW` still returns a valid handle (err 183); with
  `bInitialOwner=False` `ReleaseMutex` always fails 288, so CloseHandle is the release (measured).
- [runner] An item's REGRESSION for a NEW-CODE item cannot fail by assertion on the before tree unless the new
  modules are imported inside the tests behind an existence check — a module-level import is graded a load error
  (L13/L18). State that in the item so the builder does not get a vacuous fail-before.
```

## Item

ITEM: v0-04 tray app — app.py + tray.py: the listener on a worker thread, a tray icon with status colour + tooltip, a Listening on/off toggle, Exit, and a single-instance lock shared with the console wrapper
TIER: 2
KIND: code
NEW-CODE: true
risk: high
USER-SPEC: ledger Decisions 2026-12-04 "UI = CustomTkinter + pystray" and "Architecture" (user "approved") + Roadmap v0.4 + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The app runs only as a console script. The user wants a tray app (v0) with a status window next (v0-05). This item
adds the tray and the thread structure the window will plug into.

DESIGN (binding, from the approved architecture):
- Threads: the MAIN thread is reserved for Tk (v0-05 puts the CustomTkinter window there). So the tray must NOT own
  the main thread: use pystray's detached mode or its own thread — the investigator MEASURES in the installed pystray
  0.19.5 source (`%APPDATA%\Python\Python312\site-packages\pystray\_win32.py` + `_base.py`) which calls are safe from
  which thread on Windows (run / run_detached / icon.icon / icon.title / icon.menu / update_menu / stop) and cites the
  lines. In this item the main thread runs a small loop (or `threading.Event.wait`) that v0-05 replaces with Tk.
- One `AppController` (in `app.py` or `controller.py`) owns the state: listening on/off, last status, the listener
  thread, the events queue. Only the controller starts/stops the listener. UI parts (tray now, window later) call
  controller methods and read its state; they never touch the listener or its thread directly.
- Events flow: Listener → its `queue.Queue` → ONE dispatcher thread in the controller → state update → notify
  subscribers (the tray). No other thread reads the listener queue.
- Toggle OFF = set the listener's stop event and join it (≤ 2 s); the mic stream is closed. Toggle ON = a NEW Listener
  on a new thread with the current settings (settings.load). Toggling twice quickly must never leave two listener
  threads (two listeners = double hotkeys).
- Exit = stop the listener (join ≤ 2 s), stop the dispatcher, stop the tray icon, release the lock, process ends.
- Status → icon: green = listening, grey = paused (off), red = error (listener error event or no command left), plus
  a short tooltip ("Voice Commands — listening (2 commands)" / "paused" / "error: <message>"). Icons are drawn with
  Pillow in code (no image files needed). Last trigger shown in the tooltip ("last: discord clip that 1.00").
- Menu: a disabled status line, "Listening" (checked item = toggle), "Exit". ("Open window" comes in v0-05.)
- Single instance: a Windows named mutex via ctypes (`CreateMutexW` + `GetLastError() == ERROR_ALREADY_EXISTS`;
  cite the Microsoft docs) named e.g. `Local\VoiceCommands.Listener`. BOTH `app.py` and `discord_clip_voice.py`
  take it, so the tray app and the console wrapper can never run together. A second start prints / shows
  "already running" and exits with code 0 without starting a listener. The mutex is released at exit (and by the OS
  on a crash).
- Settings errors and listener warnings (unknown words) appear in the tooltip/status line, never as a crash.

SCOPE: `app.py` (entry: `py -3 app.py`), `tray.py`, the controller module, the lock helper, the lock call in
`discord_clip_voice.py`, tests. `listener.py` / `settings.py` only if a seam is missing, and then no behaviour
change (state each line changed).

TESTS (real pystray/Pillow objects, real Listener on WAV sources with an injected sender, real Windows mutex; lessons
L1–L15):
- controller: toggle on → listening event → state "listening"; toggle off → listener thread dead within 2 s and state
  "paused"; on/off/on/off fast (10 cycles) → never more than ONE live listener thread (count threads);
- dispatcher: a triggered event from a WAV fixture updates "last trigger"; an error event → state "error";
- exit: every thread the app started is dead within 3 s;
- tray: the icon image per state is created (size, colour of the centre pixel differs per state); the menu has the
  3 entries and the checked state follows the controller. Do NOT call `icon.run()` in tests (no real tray icon).
- single instance: first acquire OK, a second acquire with the same (test-unique) name reports "already running",
  release then re-acquire OK; `discord_clip_voice.main` exits 0 without a listener when the lock is held;
- REGRESSION: the 10-cycle toggle test (no second listener thread).

MANUAL CHECK (builder, once, write the result): start `py -3 app.py` for ~10 s with a fake/WAV audio source or with
the listener OFF (do NOT open the real mic, do NOT send real keys — the user's own listener may be running), confirm
the tray icon appears and Exit ends the process; then confirm no python process from this check is left.

OUT OF SCOPE: the window (v0-05), pythonw/startup (v0-06), settings editing, recognition changes,
`vosk-model-small-en-us-0.15/` (protected), `Start.bat` and the startup `.bat` files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed).

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (pystray, Pillow ImageDraw, ctypes CreateMutexW/GetLastError/ReleaseMutex/CloseHandle); test-only helpers
live under `tests/` (L15); never open the real mic or send real keys.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-04-tray-app/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
