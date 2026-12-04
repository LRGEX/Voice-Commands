## Audit — v0-04 tray app (HEAD 8ad247d)

### Q1 — does it fix the item?
| Claim | Result | Evidence |
|---|---|---|
| Tray does not own the main thread | PASS | `tray.py:77-80` `run_detached(setup=_)`; pystray 0.19.5 `_win32.py:130-131` spawns its own thread. I ran a contained probe in a temp copy (real `AppController` paused + `TrayIcon.run()`): ready in 0.12 s, `icon.visible=True`, `stop()` ended the non-daemon thread, process exit 0. |
| Controller owns listener/thread/queue, one reader | PASS | `controller.py:92-100` (one `Queue`, one `vcv-dispatch`), `207-218` (`_dispatch` is the only `events.get`), `135-167` start/stop serialized by `_toggle_lock`. |
| No two listeners on fast toggles | PASS | `controller.py:103-167`; REG test. Mutation A (remove `stop_event.set()`+`join`+the refusal guard) makes `test_app.py` fail (`2` live threads) — the REG test really targets double hotkeys. |
| Exit joins listener + dispatcher, guard for own thread | PASS (code) / see Q2 | `controller.py:177-185`, `app.py:37-44`, timeout `app.py:49`. |
| Single-instance mutex shared by both entries | PASS | `instance_lock.py:53-72` (`set_last_error`/`CreateMutexW`/183/`CloseHandle`); first in `app.py:30-33` and `discord_clip_voice.py:43-46`. Note 3 is pinned non-vacuously: `settings.load` creates a missing file (`settings.py:134-138`), so `not path.exists()` in `test_lock.py` does prove lock-before-load. |
| Gate note 1 (error survives the run ending) | implemented, **UNTESTED** | `controller.py:150` and `:202`. Mutation B (`_note_end` always pauses) and mutation D (`stop_listener` always pauses, dropping `if self.state != STATE_ERROR`) each leave the whole controller+tray suite green (16/16, ×3). |
| Gate note 4 (never join own thread) | implemented, **test vacuous** | `controller.py:183`. `test_exit_from_the_dispatcher_never_joins_itself` (`tests/test_controller.py:184-196`) still passes with the guard removed: the `RuntimeError: cannot join current thread` is swallowed by `_notify`'s `except` (`controller.py:239-243`), and `_done` was already set, so the dispatcher exits anyway. Nothing asserts `controller.errors`. |

Tests run (read-only, `-p no:cacheprovider`, `PYTHONDONTWRITEBYTECODE=1`):
`pytest tests/test_app.py test_controller.py test_tray.py test_lock.py test_settings.py` → **60 passed** (7.2 s); `tests/test_listener.py test_multi_command.py test_model_path.py` → **18 passed** (2.9 s) — the full 8-file suite in two batches.
Fail-before: the before-tree fails only as `Failed: controller.py is not built yet` (assertion, not a load error). For NEW code that proves collection, not that the REG catches the double-listener — mutation A supplies that.
Test quality: real pystray/Pillow, real Vosk model injected, real bytes source, recording sender, real mutex with per-test names; no mic/key/`icon.run()` in the suite. `tests/app_helpers.py::tray_module` catches every Exception → a genuinely broken module reports as "not built yet" (masks the real import failure).

### Q2 — findings
**major**
1. Gate note 1 is unpinned at both sites (`controller.py:150`, `:202`): no test ever ends/stops a run while `state == "error"`, so "keep error, do not overwrite with paused" can regress silently — exactly the L40/RL2 "guard with no assertion" trap. Fix: wait until the listener thread is gone (`listener_threads() == []`) and assert `state == "error"`; plus a `stop_listener()`-while-error case.
2. `test_exit_from_the_dispatcher_never_joins_itself` claims coverage it does not have (passes with the guard deleted — measured). It must assert `"cannot join current thread" not in controller.errors` (or `errors == []`) so the guard is load-bearing.

**minor**
- Tray repaint is driven only by `_notify`. A state/error set directly (`start_listener`'s refusal at `:110-117`, `app.py`'s settings error) never refreshes the tooltip/icon until the next listener event; the pause path only repaints thanks to the queued `"stopped"` event.
- `pystray`/`Pillow` are not declared anywhere (`requirements-dev.txt` is `pytest` only; `Start.bat` — out of scope — installs `vosk sounddevice keyboard`). A fresh checkout cannot run `py -3 app.py` or these tests.
- `app.py`: `AppController()`/`TrayIcon`/`tray.run()` sit outside the `try/finally`, so a setup exception skips `lock.release()`/`controller.exit()` (OS closes the mutex, so no lasting effect; the dispatcher thread is just left to process exit).
- `toggle()` reads `self.listening` outside `_toggle_lock` (`:171`). Harmless while only the pystray loop calls it; v0-05's Tk thread makes it a real cross-thread read.

No scope creep: only the listed files; `listener.py`/`settings.py`/`CLAUDE.md`/`.forge/`/`Start.bat`/model untouched; no deleted or weakened tests; pystray/Pillow/ctypes source and MS-doc citations check out against the installed 0.19.5 line numbers.

## LESSONS PROPOSED
- A self-join in `AppController.exit` is swallowed by `_notify`'s subscriber `except`: an "exit never joins itself" test must assert `controller.errors` is empty, or it passes with the guard deleted (measured).
- Pin "an error run keeps state error" by first waiting for the listener thread to be gone; asserting while the run is still ending races the dispatcher and passes with the guard removed (measured, 16/16).
- [runner] For a NEW module the fail-before is only `X.py is not built yet`; the auditor should re-introduce the defect (mutation) to prove the REG test is not vacuous.

VERDICT: REJECT: gate note 1 (error must survive the run ending) and gate note 4 (exit must not join its own thread) are implemented but no test fails when either guard is removed — one ships a test named for the guard it does not pin.
