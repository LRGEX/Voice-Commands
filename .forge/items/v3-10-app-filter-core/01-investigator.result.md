ITEM / TIER
v3-10 Per-command foreground app filter (core) · TIER 1 · KIND code · NEW-CODE

SYMPTOM
`py -3 -m pytest tests/test_listener.py -q -rf` → `6 passed` (incl. `test_ITEM01_REG_trigger_on_tts_phrase`: phrase.wav → `sender.calls == ["alt+c"]`), while `grep -rn "foreground\|GetForegroundWindow" *.py tests/*.py` → no matches. MEASURED: no code path anywhere consults the foreground app; the fire path is unconditional. Not reproduced as a failure — the symptom is the absent gate itself.

ROOT CAUSE
New-code item; the gap is at exact sites (all MEASURED by reading + running):
1. `listener.py:324-346` `_accept`: confidence check `:336`, cooldown `:340`, then `self._send_key(command.hotkey)` `:343` — no app gate between them; `Command` (`listener.py:134-141`) has only 4 fields, no `apps`.
2. `settings.py:151-157` `_parse_command` checks only phrase/hotkey/confidence/cooldown. MEASURED script: a command entry carrying `"apps": ["Wow.exe"]` loads with `errors: []` and the key silently dropped (`asdict` keys = 4) → a hand-set filter is ignored today.
3. `controller.py:62-67` `_command_rows` omits `apps`. `controller.py:723-728` records **every** `ignored` event in history — MEASURED: calling `_handle({"type":"ignored",...,"reason":"wrong-app"})` on a bare controller yields `['ignored: wrong-app']`, so the item's "wrong-app stays silent in Activity Recent" requires a real `_handle` change, not just a confirming test.
4. Restart coverage: `controller.py:563` `_restart_fields` returns `tuple(config.commands)`; `Command` is a frozen dataclass → MEASURED `C("x") == C("x", ("Wow.exe",))` is `False`, tuple diff `True` → a new `apps` field is auto-covered; only a pin is missing (no existing test pins command-change restart; only theme-no-restart at `tests/test_window_responsiveness.py:825`).
5. ctypes trap for the new module: MEASURED `GetForegroundWindow.restype == c_long`, `OpenProcess.restype == c_long`, `argtypes is None` → 64-bit handle truncation unless restypes/argtypes are set explicitly.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `foreground_app.py` (new): `foreground_exe()` + `running_app_names()`; set restype/argtypes (item 5 above), `CloseHandle` in `finally`, never raise. MSDN (learn.microsoft.com/en-us/windows/win32/api/): `winuser/nf-winuser-getforegroundwindow`, `winuser/nf-winuser-getwindowthreadprocessid`, `processthreadsapi/nf-processthreadsapi-openprocess`, `psapi/nf-psapi-queryfullprocessimagenamew`, `handleapi/nf-handleapi-closehandle`, `winuser/nf-winuser-enumwindows`, `winuser/nf-winuser-iswindowvisible`.
- `listener.py`: `Command.apps: tuple[str, ...] = ()` (`:134-141`); `Listener.__init__` gains `foreground_app=None` — **the param name shadows the module of the same name inside `__init__`**: import it under an alias (e.g. `import foreground_app as foreground_app_module`); `_accept` gate after `:338`, before `:340`: only when `command.apps` non-empty, `None`/`.lower()` miss → `_ignore(command, conf, "wrong-app")`, return (no `send_key`, no `last_fire` write); `apps == ()` → never call the probe.
- `settings.py`: `_apps_problem` + reusable `validate_apps(apps)` (non-list, non-string, stripped, no `/ \ :`, non-empty, ≤128, case-insensitive dupes), wired into `_parse_command` (`absent`/`[]` → `()`); `_as_dict` unchanged (`asdict` includes the field automatically — MEASURED).
- `controller.py`: `_command_rows` adds `"apps": tuple(command.apps)`; `_handle:723` skips `_remember` only for `reason == "wrong-app"` (cooldown/low-confidence rows stay — pinned by `tests/test_window.py:226-227`, `tests/test_sound.py:136-158`); sound untouched (`:711` plays only on `triggered`); pin apps-only restart via factory-count.
- Tests: REGRESSION `test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown` in **`tests/test_listener.py`** (has `run_listener`/`wav_chunks`), plus `tests/test_app_filter.py` (foreground unit, settings, controller). Fail-before trick (measured): build commands via `settings.load` from JSON with `apps`, and put `assert dataclasses.asdict(cmd).get("apps") == ("Wow.exe",)` **before** the `foreground_app=` kwarg line — pre-fix that assert fails (asdict has no `apps` → `None`) so no TypeError/load error is ever reached; post-fix the whole behavioral test runs (deterministic fake: `"chrome.exe"` then `"wow.exe"` over `phrase_twice.wav` → 1 wrong-app ignored, 1 fired). New-module tests import `foreground_app` through a `tray_module`-style guard (`tests/app_helpers.py:26-36`) so a pre-fix run reads as an assertion. REG run command: `py -3 -m pytest tests/test_listener.py -q -rf` (item TEST-CMD: `py -3 -m pytest -q -rf`). Suites that must stay green: `test_listener`, `test_settings`, `test_controller`, `test_multi_command`, `test_activity`, `test_sound`, `test_window`, `test_commands_editor`, `test_commands_cards`, `test_mic_picker` — and the full suite once (cross-cutting: core dataclass + save format).

ALTERNATIVES CONSIDERED
1. Gate at the controller/send side (drop `triggered` events carrying a wrong app) — rejected: cooldown is already consumed in `Listener._accept` (`last_fire` write `:344`) and a `triggered` event would still exist; spec requires the gate before cooldown with no hotkey.
2. A cached/polling foreground watcher thread (one Win32 call per recognition is ~2/s) — rejected: adds staleness (an alt-tab between poll and fire sends the hotkey to the wrong app), a thread lifecycle to stop, and contradicts the item's "call `self._foreground_app()` in `_accept`".

RISK / BLAST RADIUS
- `save()` will start writing `"apps": []` → breaks 4 exact-equality pins: `tests/test_commands_cards.py:147`, `tests/test_commands_editor.py:318` & `:460`, `tests/test_mic_picker.py:754` — `ONE_COMMAND` fixtures must gain `"apps": []`. Must NOT change: `tests/test_window.py:226` (`["fired", "ignored: cooldown"]`).
- `window.py:1955` `_form_command` rebuilds a `Command` from form vars → an editor save drops an existing command's `apps` until v3-11 (window.py out of scope here; flag for v3-11).
- `window.py:1753/1958` call `settings.validate_command`, which (as specified now) won't check `apps`.
- Must NOT change: grammar/`listening` event, confidence-then-cooldown order, cooldown/low-confidence history rows, sound only on `triggered`, `Command` frozen/hashable (4-positional-arg constructions in `tests/test_listener.py:110`, `test_multi_command.py:66-67` keep working via the default).
- Positional-`Command` and `editor_state()` (`controller.py:486`, returns `Command` objects) need no change.

QUESTION FOR ARCHITECT
Should v3-10 also add the `apps` check to `settings.validate_command` (the editor save path, `window.py:1753/1958`) — harmless today since `_form_command` always sends `apps=()` — or leave that to v3-11?

## LESSONS PROPOSED
- [project] Any new key in a `Command` field breaks the 4 exact-equality saved-JSON pins (`written(path)["commands"] == ONE_COMMAND`) — `dataclasses.asdict` emits it automatically; update `ONE_COMMAND` in test_commands_cards/editor/mic_picker in the same change.
- [project] Fail-before-safe REG pattern for a new field: drive it through `settings.load` (unknown keys are silently ignored pre-fix, measured) and assert `.get("<newkey>")` **before** any line using the new API, so the pre-fix failure is an AssertionError, never a TypeError/ModuleNotFoundError.
- [runner] NEW-CODE waives a load-error before-run (`failbefore.ts` R16 → `fail-before ok (NEW-CODE: before did not build …)`) but an assertion fail before is still the stronger, preferred proof.
