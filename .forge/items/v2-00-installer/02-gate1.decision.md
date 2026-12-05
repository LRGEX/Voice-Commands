Gate 1 review for v2-00-installer. I checked the plan against `app.py`, the ledger and the item. CLAUDE.md has no separate gate rules, so I applied the item's DESIGN, RULES and lessons L22, L39 and L42.

APPROVE — approve both test-only seams (`--quit-event <name>`, and `/D`-overridable AppId, RunValue and QuitEvent; the defaults are the real values); this is not a re-scope.

Notes for the builder:
1. **Event timing.** Create the quit event right after `lock.acquire()` succeeds. Start the watcher thread only after `window` exists. A manual-reset event stays signalled, so an early `--quit` is still handled. This makes the "not running" window during startup smaller.
2. **Watcher thread.** The watcher only calls `request_exit()`. It never calls Tk, the controller or the tray. Make it a daemon with a 100 ms wait so it never blocks interpreter exit. Close the event handle as the last statement in `finally`, after `lock.release()` (L39).
3. **Run value.** The installer must not create or change the Run value at install. "Start with Windows" stays the app's own switch. Remove only the value at uninstall: use `ValueType: none` + `uninsdeletevalue`, or `RegDeleteValue` in `usUninstall`. Cite the Inno docs for the one you use. In the slow test, assert that the TEST RunValue does not exist after the silent install.
4. **Old exe without `--quit`.** The current manual install has no `--quit`, so argparse returns rc 2. `PrepareToInstall` must not hang or crash on any non-zero rc. Log the rc and continue, and let Inno's file-in-use handling take over. Describe this in "DOCS FOR ARCHITECT": before the first real setup run, the Architect exits the app from the tray.
5. **`request_quit` polling.** Close every handle that `OpenEventW` returns during polling. If the requester keeps a handle open, the event never disappears and every call times out.
6. **`version.py` and `instance_lock.py`.** Add both new modules to `PRODUCT_MODULES`/`LOCAL_MODULES` in `test_packaging.py` and to `_check_imports`. Pin `--quit` with no instance at < 2 s.
7. **Slow test cleanup.** If the slow test fails, a `finally` still runs the TEST uninstaller. It also deletes the tmp dir and the TEST Uninstall key. Paste the slow-test output in the result.
8. **Lessons.** The proposed lessons are measured and useful. The Architect files them after acceptance.

Recommendation: build as planned with notes 1-7. Notes 3 and 4 have the highest risk.
