# Spot check — v0-05-window-status (runner-picked, 2026-12-05, after v1-01b accept)

Order followed: symptom → today's code (the window has grown in v1-01a/b) → own mutation run → packets.

- Need (verified): Tk must run only on the main thread; tray (pystray thread) and controller dispatcher must reach the
  window only through a queue. Today's code: `tray._open` → `on_open` → `app.py:66` `lambda: window.request("open")`
  → `window.requests.put` (window.py:182-184); controller subscriber `on_state_changed` only queues REQUEST_REFRESH
  (window.py:186-188). Grep of app.py / tray.py / controller.py: the only Tk call outside window.py is
  `window.root.mainloop()` on the main thread (app.py:77). No raw `root.after` from another thread (L22 residual
  gap is not exercised by today's code).
- Regression (verified by mutation, own run): temp worktree at 4e1b8de, `app.py` on_open changed to `window.show`
  (direct Tk call from the tray thread) → `test_the_app_bridge_queues_every_tray_click_ITEM05_REG` FAILS (1 failed).
  The test targets the defect class. Worktree removed.
- Scope: window.py, app.py, tray.py, controller.py (history + snapshot) — inside the item's scope.
- Packets vs code: the thread design in 07-builder.result.md matches the code. One unexplained difference: the RSS
  pair is 64 MB hidden / 67 MB shown in one round and 184 / 187 MB in the other; the rounds do not state the condition
  (model loaded or not). The claim that matters (window adds < 40 MB: +2.3 / +2.6 MB) holds in both. Minor
  misstatement by omission, not a leak.
- Leaks: none. Process fix: a measured number in a result names its conditions (model loaded? listening?) — lesson L36.
