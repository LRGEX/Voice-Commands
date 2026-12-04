**What changed (this round, on top of the 5 prior commits)**

- `controller.py` — verified the whole tray layer from the earlier attempts and found one real hole in it: `stop_listener()` cleared `_listener`/`_listener_thread` *before* the join, so a run that outlived the 2 s budget was forgotten and the next `start_listener()` added a **second** `vcv-listener` thread (two listeners → two Alt+C presses, the failure the item forbids). Measured on the pre-fix file: `stop_listener() -> False` then 2 live `vcv-listener` threads. Fix: the timed-out run stays registered under `_run_lock` (re-checked with `is_alive()` so a run ending in the gap is not resurrected) and `start_listener()` refuses while it is alive, putting "the previous listener has not stopped yet" in the tooltip.
- `tests/test_controller.py` — `test_a_run_that_misses_the_join_budget_is_never_doubled`: a run that ignores `stop_event` → stop returns False, still exactly ONE thread, next start returns False, tooltip explains. Verified non-vacuous (fails on the pre-fix `controller.py`, passes after).
- Docstrings of `start_listener`/`stop_listener` now state what `False` means (the fix changed it).

**Test radius**
- `py -3 -m pytest -q` → **78 passed** (56 pre-existing + 22 new), exit 0.
- `py -3 -m pytest -q tests/test_app.py -k ITEM04` (REGRESSION-CMD) → 1 passed, exit 0.
- No typecheck in this project.

**Gate notes 1–6: verified in code** — unexpected end → "paused (listener ended)" keeping a preceding error; `app.main(start_listening=True…)` + `--paused` (no Listener, no `sounddevice`); lock before `settings.load` in both entry points; `exit()` never joins its own thread (`current_thread()` guards, test present); main thread `while not quit_event.wait(0.5)`; subscriber exceptions recorded, dispatcher survives (test present).

**MANUAL CHECK** — driver ran the real `app.main(start_listening=False, lock_name=<unique>)`: `icon.visible True`, title "Voice Commands — paused", menu `['paused','Listening','Exit']`, pystray loop thread non-daemon; after 10 s the real Exit menu item returned `main()` 0, loop thread dead in 0.11 s, no `vcv-*` thread, mutex free again. CLI with the real name: `py -3 app.py --paused` stayed up (icon, listener off, no mic), a second `py -3 app.py --paused` printed "already running" and exited 0. Only my own processes were stopped (PID 40048, cmdline `app.py --paused`); none left.

**DOCS FOR ARCHITECT (CLAUDE.md, I never edit it)** — Files should add: `app.py` (tray entry, `--paused`), `tray.py`, `controller.py`, `instance_lock.py`; `discord_clip_voice.py` now also takes the single-instance mutex, so a second start (including `Start.bat`) prints "already running" and exits 0. Also: the currently running console listener (PIDs 40412/51088, started 22:02, i.e. before the mutex) does **not** hold the lock, so it must be restarted after this item or it can double-clip with the tray app; and no `%APPDATA%\VoiceCommands\settings.json` exists yet on this account, so the first listening start creates it.

## LESSONS PROPOSED
- A join timeout is a state, not a boolean: if `stop_listener()` forgets the run it could not join, the next start doubles the hotkey. Keep it registered and refuse the start (measured: 2 live `vcv-listener` threads after one refused-budget stop + one start).
- Manual tray checks need a driver: `py -3 app.py --paused` cannot be ended by a click in an agent run. Run the real `app.main(start_listening=False, lock_name=<unique>)` on a thread and fire the real `Exit` menu item (measured: main 0, loop dead 0.11 s, lock free).

REGRESSION: test_toggle_10_cycles_ITEM04_REG_one_listener_thread
REGRESSION-CMD: py -3 -m pytest -q tests/test_app.py -k ITEM04
DONE 8ad247d
