Q1 — Claim: the change delivers the v3-12 core completely within the approved scope · **PASS**

- Root cause (verified at code, not commit message): `settings.load` builds `Settings` from a fixed field set, so `pause_hotkey` was dropped. Fixed at `settings.py:315` (load), `settings.py:144-160` (`validate_pause_hotkey`), `settings.py:368` (`_as_dict`), field at `settings.py:65`. Fail-before (`04-failbefore.result.md`) shows the regression failing at exactly that defect: `settings.load` → `asdict(config).get("pause_hotkey") is None` (tests/test_pause_hotkey.py:154), pass after — this defect, not a tautology.
- All four controller apply sites wired outside `_toggle_lock`/`_run_lock`: `controller.py:291` (start_listener), `541` (ensure_settings_ready), `574` (ensure_editor_ready), `738` (apply_settings = the save path; `save_settings` in the item maps to it — it saves then applies, `controller.py:696`). `exit()` sets `_closed` and stops the hotkey first (`controller.py:415-417`); `_start_locked` re-appends the hotkey error after its reset (`controller.py:319-322`).
- Siblings sharing the logic: `editor_state()` (`controller.py:590-607`) and `snapshot()` (`controller.py:939-946`) both expose it; L63's three lists joined (`self_test.py:64`, `tests/test_packaging.py:21,24`). One sibling still drops the field: `window.py:2320 _start_apply` — out of scope, reported under Q2.
- Gate-1 notes all honored: joins outside the two locks; same-key no-op (`controller.py:437-441`); self-join guard in `GlobalHotkey.stop()`; PeekMessageW queue-init before `ready.set` (`global_hotkey.py` `_run`); conftest autouse guard; regression pins both directions before `exit()`.

**Test commands + results**
- `py -3 -m pytest -q tests/test_pause_hotkey.py -rf` → **36 passed**
- `py -3 -m pytest -q -rf` (full suite, TEST-CMD) → **420 passed, 2 skipped, 0 failed** (345 s)
- Fail-before per `04-failbefore.result.md`: before = 1 failed (the load assertion), after = 1 passed.
- NEW-TESTS-CMD covered only `tests/test_pause_hotkey.py` although `tests/test_packaging.py` was also copied; I ran it myself on a throwaway temp worktree at e87f525f: both tests fail pre-fix with `global_hotkey.py` missing (`assert ['global_hotkey.py'] == []`) — correct before-mode; worktree removed. All 36 new tests failed pre-fix, none vacuous; before-modes fit (missing module → named assertion via `require_hotkey_module()`, missing field/seam → AttributeError/TypeError = the feature absent).

**Test-quality note**: no accept-anything fakes — the controller factory re-parses with the REAL parser, `FakeBackend` models bool returns and WM_QUIT semantics, register args are pinned exactly (`HOTKEY_ID, mods|MOD_NOREPEAT, vk`), and the autouse conftest guard makes real `Win32Backend.register` raise and fails the test at teardown. Grep shows no test reaches `RegisterHotKey`.

**Q2 findings**
- **blocker/major: none.**
- minor (reported prominently): `window.py:2320 _start_apply` rebuilds `settings.Settings(...)` without `pause_hotkey`, so once a hotkey is in the file, any Settings-tab apply rewrites it to `""` and unregisters. `window.py` is forbidden scope; builder documented it (DOCS FOR ARCHITECT #1 + proposed lesson). Only reachable by hand-editing the JSON — no supported v3-12 path writes `pause_hotkey` (no UI until v3-13), which is why this stays minor; evidence that would make it major: any in-scope writer of `pause_hotkey` (none exists).
- minor: `GlobalHotkey.start()`'s 2 s timeout returns `(False, ...)` while the thread may register afterwards; the controller discards the instance on failure, leaving an unstoppable registered hotkey until process exit (needs >2 s in two fast syscalls).
- minor: `_apply_hotkey` joins `old.stop()` while holding `_hotkey_lock` (`controller.py:446-451`), unlike `_stop_hotkey` which joins outside; a trigger racing a settings apply stalls both sides up to the join budgets (~2 s each, bounded — no permanent deadlock).
- minor: on a *successful* `start_listener` with a refused registration, no `_notify()` fires (`controller.py:291-296` notifies only when not started), so tray subscribers hear it only on the next unrelated notify; the apply path does notify (`controller.py:739`).
- observation: three stale `vcv-audit-*` temp worktrees (v3-01-era commits) are still registered in `git worktree list` — not created by me, left untouched.

## LESSONS PROPOSED
- A new `Settings` field must be threaded through `window.py`'s hand-built `settings.Settings(...)` (`_start_apply`, window.py:2320) or every window apply silently resets it to the default (pause_hotkey; v3-13 carries `pause_hotkey=state["pause_hotkey"]`).
- [runner] Auditor temp worktrees outlive their item: `git worktree list` still shows `vcv-audit-before/after/wt` from the v3-01 hygiene run — wrap-up should verify removal of known temp worktrees.

VERDICT: ACCEPT
