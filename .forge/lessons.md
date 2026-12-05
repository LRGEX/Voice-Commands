# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L1 Windows TTS "Microsoft Zira Desktop" gives Vosk confidence 1.0 (min per word) for "discord clip that" on the small
  en-us model. A low-confidence test must set the threshold ABOVE 1.0 (e.g. 1.01); 0.95–0.99 passes and proves nothing.
  Unrelated speech can still decode as `that [unk]`, so the strict full-text equality check is load-bearing. (v0-01)
- L16 pystray 0.19.5: `run_detached()` starts a NON-daemon thread (`_win32.py:131`); `stop()` before the loop is ready
  is a silent no-op (`_base.py:249`). Tooltip `szTip` holds 128 chars: a longer `icon.title` raises ValueError — cap it.
  No Windows API used here can see the icon; "icon appears" is checked by eye. (v0-04)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
- L20 A test guard that a deleted check must break: assert the guard's side effect (e.g. `controller.errors == []`),
  because subscriber `except` blocks swallow failures. Test helpers that turn a missing module into `pytest.fail` must
  log the swallowed exception. (v0-04 auditors)
- L22 Tk thread rule: only the main thread touches Tk/CustomTkinter; other threads put requests on a queue that the
  window drains with `root.after`. A guard that wraps the window's methods misses a raw `window.root.after(...)` called
  from another thread — grep every `root.` call site too. (v0-05 auditors)
- L23 CustomTkinter 6.0.0: `CTkSwitch.toggle()` runs its command, `select()/deselect()` do not; render a self-flipping
  widget from its own state (`widget.get()`), never from a cached snapshot (a refused toggle desyncs it).
  `mainloop()/update()` deiconify a root: `--show` must deiconify after the loop runs. `cget("text_color")` returns a
  (light, dark) tuple. (v0-05)
- L24 A test that injects its own copy of a production callback does not cover the app's wiring: drive the real
  `app.py` wiring. Assert thread-rule tests AFTER the dispatcher has notified. (v0-05 auditors)
- L27 Never run a command that opens GUI on the user's real desktop (`start` of a missing program, `explorer`,
  message boxes): `start` reports a missing program as a modal dialog. The user plays games while the loop runs. Probe
  .bat failure paths with `VCV_DRY_RUN=1` or console-only commands. (v0-06 auditor; user saw 2 dialogs)
- L29 .bat probes: Git Bash rewrites a `/hidden` argument into a Windows path (`cmd //c Start.bat /hidden` silently
  tests the no-arg path) — run .bat files from Python `subprocess` or PowerShell. Set `VCV_DRY_RUN=1` in the SAME call
  as every Start.bat run (a v1-00 probe forgot it and ran the real install in a temp copy). `pause` with empty stdin
  returns at once, so it cannot prove a "no pause" path. Patch .bat copies by bytes (CRLF). (v1-00)
- L31 One shared Vosk Model (0.51 s, 121 MB): every path asks `controller._request_model`; the Tk thread never waits on
  the loader's lock. Pin "never block Tk" with a load ALREADY in flight, timing the caller and counting Model builds.
  Measure the FIRST call in a fresh process (cold `keyboard.parse_hotkey` ~110 ms). (v1-01a auditors)
- L32 `AppController._toggle_lock` is non-reentrant: compose start/stop with `_stop_locked`/`_start_locked`, never
  nest the public methods (deadlock). `settings.save()` uses one fixed `.tmp` name: serialise saves. (v1-01a)
- L33 Tk finalizers: `tkinter.font.Font.__del__` makes a Tcl call on whichever thread runs GC — collect widget garbage
  on the main thread after destroying widgets. `CTkSlider.set()` does not run its command. (v1-01a)
- L34 Two WAV fixtures back to back merge into ONE utterance; put >= 1 s of silence between them. (v1-01a)
- L35 Pin the PRODUCTION wiring (app.py → build_listener(model=…)), not only an injected factory; re-check an editor's
  target at Save time (the list can change under an open form). (v1-01a auditor)
