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
