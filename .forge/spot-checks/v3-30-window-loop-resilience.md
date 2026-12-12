# Spot check v3-30-window-loop-resilience (risk: high) — 2026-12-12, Architect

- Symptom verified first-hand before the item: installed 2.4.1 PID 42848, py-spy MainThread idle in mainloop, `--quit` ignored 8 s; re-arm inside the `try` at window.py:821-822 (pre-fix).
- Diff read before the packet: window.py drain pass wrapped in try/except -> `error_log.log_exception("drain")`; the ONE re-arm is outside the guard; `_shutdown` failure still ends via `root.quit()`. A popped item that raised is not retried; later queued items run next pass.
- Scope: window.py, app.py, show_request.py (new), error_log.py (new), conftest.py (show guard), self_test.py + test_packaging.py (registration), new test file — inside the item SCOPE.
- REGRESSION: VC330A_REG targets the dead chain (after-job count); the logging wiring and the 2-poke watcher are pinned after the audit REJECT.
- Canary risk (13-auditor): final test file never calls `request_show` on the real event (create/open + close only).
- Leaks: none. Open edge (backlog): a second start racing the first start before the show event exists is a silent no-op (app.py:135).
