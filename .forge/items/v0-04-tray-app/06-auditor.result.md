## Q1 — Does it fix the item completely? PASS

Verified at HEAD (8ad247d), read-only.

- **Single listener / no double-start** — `controller.py:105-131` (start holds `_toggle_lock`, refuses while a previous `vcv-listener` is still alive), `:133-165` (stop sets `stop_event`, joins ≤2 s, re-registers a run that outlives the budget so the next start refuses). The builder's own intermediate commit 973d5e0 had this bug; I confirmed the fix is real and pinned (below).
- **One dispatcher, no other queue reader** — `controller.py:66-70`, `:206-226`; `grep` shows `self.events.get` only there.
- **Tray does not own the main thread** — `tray.py:77-80` uses `run_detached`, readiness gate `:82-93`. Citations check out in the installed pystray 0.19.5: `_base.py:214` `run_detached`, `_win32.py:130-131` non-daemon thread, `_base.py:249` `if self._running` (silent no-op stop), `:299/308` `_mark_ready`, `:390-403` setup thread, `:127-138/146-153` icon/title setters call the shell only when `visible`, `_util/win32.py:160` `szTip WCHAR*128` → `TITLE_MAX=120`.
- **Icon/status/menu/tooltip** — `tray.py:34-52` (green/grey/red Pillow circles), `:95-105`, `:107-113` (status line disabled, checked Listening, Exit). Settings errors + warnings reach the tooltip, never raise: `controller.py:88-98`, `:214-222`.
- **Exit** — `controller.py:176-184` never joins its own thread (also `:156`); `app.py:37-42,52-59` exit → controller, tray, lock.
- **Single instance** — `instance_lock.py:21-73` (CreateMutexW + `ERROR_ALREADY_EXISTS`183 via `use_last_error=True`, CloseHandle; `ReleaseMutex` correctly not used with `bInitialOwner=False`); both entry points take it first: `app.py:30-33`, `discord_clip_voice.py:43-46` (before `settings.load` at :57). "already running" → exit 0, no listener.
- **Gate notes 1–6** all honoured (`controller.py:194-202` keeps error through an end; `app.py:63-67` `--paused`; `:56` `quit_event.wait(0.5)`; subscriber exceptions caught `controller.py:223-226`).

**Tests run:**
- `py -3 -m pytest -q tests/test_app.py tests/test_controller.py tests/test_tray.py tests/test_lock.py` → **22 passed** (6.91 s)
- `py -3 -m pytest -q` (TEST-CMD) → **78 passed** (9.65 s)
- Fail-before (`05-failbefore.result.md`): before exit 1, `Failed: controller.py is not built yet` (plain assertion, no load-error wording), after exit 0. Valid "not built yet" failure for a NEW-CODE item (L18).
- Mutation check (temp copy of HEAD, `controller.py` from the known-buggy 973d5e0, model copied): `tests/test_app.py tests/test_controller.py` → **1 failed, 10 passed**; the failing test is `test_a_run_that_misses_the_join_budget_is_never_doubled` (`test_controller.py:181-215`). The ITEM04 10-cycle test passed on that buggy commit.

**Test-quality:** the real libraries are used (real Vosk, real pystray objects, real Windows mutex, real WAVs); the fakes are narrow seams (`Sender` records the hotkey; `_StuckListener` stubs only `run`/`stop_event` for the join-budget case), not catch-alls; no mic/key/mutex-real-name is touched (verified: tests use `unique_lock_name` only; your own `discord_clip_voice.py`, PID 51088, was left alone). Weakness: the ITEM04 10-cycle test alone would not catch the missed-join double (measured); the invariant is pinned by the sibling test, which does fail pre-fix.

## Q2 — Findings by severity

**blocker/major:** none.

**minor**
1. The designated REGRESSION test (`tests/test_app.py::…ITEM04_REG…`) cannot catch a re-introduction of the missed-join double-start: with the buggy 973d5e0 controller it passes (10 passed). `test_a_run_that_misses_the_join_budget_is_never_doubled` catches it; tag/drive that one through the regression too.
2. `tests/test_tray.py:12` and `tests/test_lock.py:13` import new modules at module level, contradicting `app_helpers.tray_module`'s stated fail-before rationale; a full-suite fail-before on a pre-fix tree would be a collection (load) error. Not hit because the runner targeted `tests/test_app.py`.
3. `tests/test_lock.py:70-79` asserts `not path.exists()` on a path `app.main` never receives — vacuous there (the real guard is the conftest `no_real_appdata` fixture); the same assertion in the wrapper test is meaningful because `settings.load` creates a missing file.
4. pystray/Pillow are not added to any install path (`requirements-dev.txt` has only pytest; `Start.bat` is out of scope) — v0-06 must install them or `py -3 app.py`/pythonw fails on a fresh machine.
5. `tray.stop()` gives up after `READY_TIMEOUT` (2 s); if pystray never reaches `_mark_ready`, `icon.stop()` is a no-op and the non-daemon loop thread can keep the process alive. Edge only.
6. A stale `error` event from a just-paused run can flip the state to red while a new run is listening (`controller.py:216-219` has no run identity). Cosmetic.
7. `test_checked_follows_the_controller` calls the MenuItem directly, so it re-evaluates the checked lambda rather than proving pystray's `update_menu` refresh (not observable without a tray) — acceptable.

Scope is clean: only the 12 listed files changed; `listener.py`, `settings.py`, `CLAUDE.md`, `.forge/`, `Start.bat`, the model and startup scripts are untouched. No destructive operations, no secrets, no server control.

## LESSONS PROPOSED
- A thread-count regression that waits for the old thread to die before counting cannot catch a missing join: on the known-buggy controller the 10-cycle test passed while the stuck-run test failed. Pin "never two threads" with a run that ignores `stop_event`.
- `settings.load` creates a missing file, so "lock before settings.load" is pinnable with `not path.exists()` only where a path is injectable; `app.main` has no `settings_path` seam, so its lock-first ordering rests on the conftest guard alone.
- [runner] Fail-before copies test files but only collects the command's paths; a new module imported at module level in a copied test is a load error if the fail-before command ever widens to the full suite.

VERDICT: ACCEPT
