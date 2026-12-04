Preamble: the root `CLAUDE.md` has no gate-rules section, so I judged against the item, the ledger and the anti-hallucination rules. The plan covers every DESIGN point and cites measured pystray, Win32 and ctypes facts. It keeps `listener.py` and `settings.py` unchanged and adds a real fail-before regression test. The scope matches `item.md`, so this is not a re-scope.

APPROVE — plan as written, plus the binding notes below.

Notes (binding on the builder):
1. Answer to the investigator's question: an unexpected listener end sets state "paused" with tooltip "listener ended", and `listening` becomes False. The next toggle ON then starts a new listener. Exception: if an `error` event came before the end, keep state "error". Do not overwrite it with "paused".
2. Manual check without the mic: `app.main()` must accept `start_listening: bool = True`, and `app.py` must accept a `--paused` CLI flag. The builder runs the manual check with `py -3 app.py --paused` only. In that mode no `Listener` and no `sounddevice` stream exist.
3. Lock order in `app.py`: take the lock before `settings.load`, the same as in `discord_clip_voice.py`. A second start must not write `settings.json`.
4. Exit path: `controller.exit()` must never join the thread it runs on. Exit comes from the tray loop thread and joins the listener and dispatcher threads. The tray loop then ends through `icon.stop()`. Add an assertion or guard for `threading.current_thread()`.
5. The main thread must not wait without a timeout. Use `while not done.wait(0.5): pass` so that Ctrl+C still works on Windows. v0-05 replaces this loop with Tk.
6. Subscriber exceptions: the dispatcher catches and records every exception a subscriber raises (for example in `tray.refresh`). The dispatcher thread must never die from one.
7. The `Model()` cost per toggle (~0.5 s) is accepted for v0. Do not cache the model in this item.
8. Lessons: accept all four proposed lessons for the ledger after gate 2.

Recommendation: send the item to the builder with notes 1–6 attached to the assignment.
