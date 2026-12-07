All checks complete. Here is my audit report:

---

**Q1 — Does it fix the item completely? · PASS**

- Root cause verified at code level: pre-fix `settings.py` `load()` built `Settings` from a fixed key set, dropping `pause_hotkey` (fail-before output shows `Settings(...)` without the field), and no global-hotkey module existed. Fix: `settings.py:315-316` (`data.get("pause_hotkey", DEFAULT_PAUSE_HOTKEY)`), `settings.py:332-335` (invalid → one error + fallback `""`), `settings.py:368` (`_as_dict`), new `global_hotkey.py` (parse 117-160, `GlobalHotkey` 216-317, `MOD_*` 34-40).
- Siblings/callers: `settings.py:304` is the only file-data → `Settings` construction; `settings.py:266/277/280/284` use dataclass defaults (`pause_hotkey=""`). Grep shows `pause_hotkey` only in `settings.py`/`controller.py` — no other reader was missed. L63 three lists joined: `self_test.py:64`, `tests/test_packaging.py` `PRODUCT_MODULES`/`LOCAL_MODULES`.
- Controller integration per Gate 1 notes: `_apply_hotkey` invoked only outside `_toggle_lock`/`_run_lock` (`controller.py:291, 541, 574, 738`); no-op guard at `controller.py:443-449` prevents a resume-trigger from tearing down its own thread; self-join guard `global_hotkey.py:262`; `PeekMessageW` before `ready.set()` (`global_hotkey.py:286-294`, queue exists before `stop()` can post); `exit()` sets `_closed` → `_stop_hotkey()` → `stop_listener()` (`controller.py:416-419`); hotkey error re-appended after `_start_locked`'s `self.errors` reset (`controller.py:319-321`); `pause_hotkey` absent from `_restart_fields` (`controller.py:670-679`) → swap-without-restart; `snapshot()` `controller.py:947-948`, `editor_state()` `controller.py:600/605`; `exit()` join outside `_hotkey_lock` (`controller.py:486-495`). MSDN URLs for all 6 Win32 APIs in the module docstring (8 links); explicit `argtypes`/`restype` for every call (`global_hotkey.py:56-81`).
- Fail-before (read `04-failbefore.result.md`, not re-run): `ITEM12_REG` fails pre-fix with `assert None == 'ctrl+alt+p'` — `settings.load` dropping the key, i.e. THIS defect, not a tautology; a re-introduction of key-dropping fails it.

**Test commands + results**
1. `py -3 -m pytest -q -rf` → **420 passed, 2 skipped, exit 0** (334 s) — no failing test by name.
2. `py -3 -m pytest -q -rf tests/test_pause_hotkey.py` → **36 passed**.
3. `py -3 -m pytest -q -rf tests/test_packaging.py tests/test_settings.py tests/test_controller.py` → **60 passed**.

**Test-quality note**
- NEW-TESTS-CMD (`tests/test_pause_hotkey.py -rf` at e87f525): all 36 fail pre-fix; none vacuous-pass. Before-modes fit purpose: module tests fail via the named assertion "global_hotkey.py is not built yet" (L18-safe), controller tests via the new `hotkey_factory` arity, settings tests via the missing attribute — all feature-not-built modes that post-fix assert real behavior.
- Fakes are seam-only: every `GlobalHotkey` test passes `backend=FakeBackend()`; controller tests inject `hotkey_factory` which re-validates through the REAL `parse_pause_hotkey`; register args pinned exactly including `MOD_NOREPEAT` — no accept-anything fake of the measured contract. Autouse conftest guard (`tests/conftest.py:50-73`) fails any test reaching real `RegisterHotKey`. No test opens the mic, sends keys, or shows a window.

**Q2 findings (all minor)**
1. **minor** — NEW-TESTS-CMD covered only `tests/test_pause_hotkey.py`, but `tests/test_packaging.py` was also a copied file holding tests; its before-mode (missing `global_hotkey.py` → module-exists/import failures) is predictable and right-reason, so evidence is thin, not wrong.
2. **minor** — `start_listener` calls `_notify()` only when the start failed (`controller.py:292-296`); a registration failure after a successful start lands in `snapshot()["errors"]` but is not pushed to subscribers, where the spec says "notify subscribers". The hotkey-change path `apply_settings` does notify (`controller.py:738-740`), and the tray re-renders on the next listener event.
3. **minor** — `_apply_hotkey` joins the old thread (`old.stop()`, ≤2 s) while still holding `_hotkey_lock` (`controller.py:452-457`), unlike `_stop_hotkey` which joins outside the lock; a concurrent `exit()`/swap can block up to the bounded join+start budget (~4 s). All joins are timeout-bounded → no permanent deadlock; Gate 1 only required being outside `_toggle`/`_run` locks, which is obeyed.
4. **minor** — `snapshot()` reads `self._hotkey` twice (`controller.py:947-948`: condition, then `.hotkey`); a swap nulling it between the two reads would raise `AttributeError`. Theoretical (nanosecond window), no test covers it.

No blockers/majors: no out-of-scope files touched (commits contain only the 7 in-scope files; `window.py`/`tray.py`/`app.py` untouched), no new deps, no weakened tests, no protection violations (no `CLAUDE.md`/`.forge` edits by the builder, no paid calls, no real `RegisterHotKey`, no real-system probes), no destructive git operations.

**LESSONS PROPOSED**
- [runner] The runner could verify that a builder's NEW-TESTS-CMD names EVERY copied test file that holds tests (v3-12 copied `tests/test_packaging.py` but the command ran only `tests/test_pause_hotkey.py`).
- When a snapshot-style read dereferences a field a concurrent swap can set to `None`, copy the reference to a local once before the condition (`hotkey = self._hotkey; ... hotkey.hotkey`), not `self._hotkey` twice (controller.py:947).

VERDICT: ACCEPT
