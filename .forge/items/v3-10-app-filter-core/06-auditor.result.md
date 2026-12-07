All evidence gathered. Final audit report:

---

**Q1 — Does it fix the item completely? · PASS**

Root cause (verified from code, pre-fix `ea2ac7a:listener.py:324-344`): `Listener._accept` ran phrase match → confidence → cooldown → `self._send_key(command.hotkey)` with no foreground check, so every recognised phrase fired regardless of the foreground app. The diff removes it on every shared path: the product's only hotkey-send site is `listener.py:367` (grep: no other `send_key`/`press_and_release` call in product code), and both `_accept` call sites (`listener.py:315`, `:333`) funnel through the one gate at `listener.py:357-363` — placed after the confidence check (`:351`), before cooldown (`:364`) and send (`:367`), returning via `_ignore(..., "wrong-app")` (`:361`, `:389`) with no `send_key` and no `last_fire` write. `if command.apps:` (`:357`) means `apps=()` never probes; default probe resolved at `:267`.

- `settings.py:152-186` `validate_apps` (list/tuple only, non-empty, no whitespace edges, no `/ \ :`, ≤128, case-insensitive dupes); `:196-208` absent/`[]` → `()`; `:219-223` `validate_command` checks apps; save via `asdict` (`settings.py:336`) round-trips (test-pinned).
- `controller.py:67` rows carry `apps`; `:724-731` excludes only `wrong-app` from history; sound fires only in the `triggered` branch (`:710-717`); restart diff `_restart_fields` → `tuple(config.commands)` (`:555-563`) covers the `apps` dataclass field — pinned by `test_changing_only_apps_restarts_the_listener`.
- `foreground_app.py`: MSDN URLs cited for all 9 Win32 calls (docstring), explicit argtypes/restype incl. 64-bit `HANDLE`, `CloseHandle` in `finally` (`_exe_of_pid`), both probes never raise, `running_app_names` skips invisible/zero-title/own-PID, sorted case-insensitive dedup. `window.py`/`tray.py`/`.forge`/`CLAUDE.md` untouched (diff = 11 files, all in scope + tests).

**Fail-before** (`05-failbefore.result.md`): `ITEM10_REG` failed pre-fix at `asdict(command).get("apps") == None` — settings/Command carried no `apps`, i.e. this defect, not a tautology or mock; after the fix it passes. Its later assertions (`seen == ["chrome.exe","wow.exe"]`, exactly 1 trigger, exactly 1 send) also fail if the gate is removed or leaks cooldown, so it catches re-introduction.

**Tests run**: `py -3 -m pytest tests/test_app_filter.py tests/test_listener.py -rf -q` → **46 passed**; full suite `py -3 -m pytest -q -rf` → **376 passed, 2 skipped** (pre-existing environment skips: no input device / `VCV_BUILD_TEST` installer gate), **0 failed**, no failing test by name.

**Test quality**: no catch-all fakes — live Win32 round trips plus per-spec failure seams; real Vosk WAVs, injected sender/player/probe. NEW-TESTS-CMD: all 39 new `test_app_filter.py` tests failed pre-fix; before-modes: "not built yet" assertion (probe tests, module absent), assertion failures (settings/controller), and new-arity/new-field TypeErrors for `foreground_app=` (`test_foreground_none_blocks…`, `test_a_command_without_apps_never_probes…`) and `apps` (`test_changing_only_apps_restarts…`) — each fails because this defect's seam/field is absent; none passes vacuously.

**Q2 findings**
- **minor** — `self_test.py` (+1 line, adds `foreground_app` to `_check_imports`) is outside the item's listed SCOPE (`foreground_app.py, listener.py, settings.py, controller.py, tests`); it is consistent and behaviour-neutral, but strictly an out-of-scope edit.
- **minor (known, Gate-deferred)** — `window.py:1686` `_form_command` rebuilds `Command` without `apps`, so any editor Save of a hand-configured command drops its `apps` until v3-11; Gate 1 explicitly deferred this to `v3-11-app-filter-ui` — flag carried forward, not a rejection.
- **minor** — `validate_apps` rejects whitespace-padded entries rather than stripping them (stricter reading of the spec's "stripped"); tests pin the rejection, no behaviour surprise.
- No blockers/majors: no behaviour change outside the blast radius, no weakened/deleted tests or docs, no new deps, no protected-path or system-state writes (own-pid OpenProcess + read-only enumeration only).

## LESSONS PROPOSED
- A new product module needs THREE lists updated together: `self_test._check_imports` names, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES` (the last is test-enforced: an unlisted local import fails the requirements-coverage assertion) — v3-10.

VERDICT: ACCEPT
