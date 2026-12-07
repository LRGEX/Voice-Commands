# Gate 1 request — item v3-10-app-filter-core (2026-12-07T02:09:53.770Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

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

## Item

ITEM: v3-10 Per-command foreground app filter (core: Win32 foreground exe + settings + listener + controller)
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): per-command optional `apps` list of foreground executable names (e.g. `["Wow.exe"]`, empty = any app). When a phrase is recognised while the foreground window's exe is not in `command.apps` (case-insensitive), do not send the hotkey and do not consume cooldown; stay silent in Activity Recent. Recognition grammar, confidence cutoff, and cooldown logic are unchanged.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Every voice command currently fires regardless of which Windows application is in the foreground. Users who only want a clip hotkey (e.g. "discord clip that" → Alt+C) to fire while gaming (e.g. `Wow.exe`) get accidental triggers when browsing or chatting outside the game.

WANTED:
1. New stdlib-only module `foreground_app.py`:
   - `foreground_exe() -> str | None`: uses `ctypes.windll.user32.GetForegroundWindow`, `GetWindowThreadProcessId`, `ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)`, `QueryFullProcessImageNameW`, and `CloseHandle` (always closed in `finally`) to return the foreground window's executable basename (e.g. `"Wow.exe"`), or `None` when there is no foreground window, PID is 0, or access fails (never raises). Cite MSDN URLs for every new Win32 API call.
   - `running_app_names() -> list[str]`: enumerates visible top-level windows via `EnumWindows` + `IsWindowVisible` (skipping zero-title windows and this process's own PID) and returns a sorted, case-insensitively deduplicated list of executable basenames (for `v3-11-app-filter-ui` to reuse). Never raises.
2. `listener.py`:
   - Add `apps: tuple[str, ...] = ()` to `Command` (default empty tuple so existing callers and tests stay unchanged and `Command` stays frozen/hashable).
   - Add injectable `foreground_app=None` parameter to `Listener.__init__` (defaults to `foreground_app.foreground_exe`).
   - In `Listener._accept`, AFTER exact phrase match and `conf < command.min_confidence`, and BEFORE the cooldown check and `send_key`: if `command.apps` is non-empty, call `self._foreground_app()`. If the returned name is `None` or its `.lower()` is not in `{a.lower() for a in command.apps}`, emit `{"type": "ignored", "phrase": command.phrase, "hotkey": command.hotkey, "confidence": conf, "reason": "wrong-app"}` and return WITHOUT calling `send_key` and WITHOUT updating `last_fire[command.phrase]`.
   - When `command.apps` is empty, do NOT call `self._foreground_app()` and preserve today's exact behaviour.
3. `settings.py`:
   - Support optional `"apps"` per command in `settings.json`: absent or `[]` loads as `()`.
   - Validation: `"apps"` must be a JSON list of non-empty strings; each entry must be a plain executable basename (stripped, no leading/trailing whitespace, no `/` or `\` or `:`, no empty/whitespace-only string, max 128 chars). Reject duplicates (case-insensitive) or invalid entries cleanly with clear error messages (same style as `_phrase_problem` / `_hotkey_problem`), and provide a reusable `validate_apps(apps)` helper for `v3-11-app-filter-ui`.
   - Backward compatibility: existing `settings.json` files without `"apps"` load with zero errors and `apps=()`. Saving writes `"apps": [...]` via `dataclasses.asdict` and round-trips cleanly.
4. `controller.py`:
   - Include `"apps": command.apps` in `_command_rows(commands)` so `snapshot()["commands"]` exposes it for the UI.
   - Ensure changing a command's `apps` triggers a listener restart on Save (verify existing `config.commands != running_config.commands` comparison already covers `Command.apps` since it is a dataclass field; pin it with a test).
   - Confirm `ignored` events (`reason == "wrong-app"`) do NOT appear in `snapshot()["history"]` (stay silent in Activity Recent) and do NOT fire sound-on-trigger.

SCOPE: `foreground_app.py`, `listener.py`, `settings.py`, `controller.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `ctypes` Win32 calls; no fake catch-alls; no mic, no real keys, no visible window):
- `foreground_app.foreground_exe()` on live Windows returns `str | None` without raising; unit tests with injectable/mocked Win32 handle failure (`hwnd=0`, `OpenProcess` returning 0 / access denied, `CloseHandle` always called).
- `settings.py`: old `settings.json` without `apps` loads cleanly (`apps=()`), round-trip save/load with `apps=("Wow.exe", "Discord.exe")`, rejects non-list, non-string entry, path separator (`C:\Wow.exe`, `a/b.exe`), empty/whitespace entry, and case-insensitive duplicates.
- `listener.py` (real Vosk WAV fixture + injectable `foreground_app` + injectable `send_key`):
  - **REGRESSION**: command with `apps=("Wow.exe",)` spoken while `foreground_app` returns `"chrome.exe"` does NOT send hotkey, emits `ignored` with `reason="wrong-app"`, does NOT consume cooldown (speaking again immediately when `foreground_app` returns `"wow.exe"` — case-insensitive — fires the hotkey).
  - `foreground_app` returning `None` blocks a filtered command and does not consume cooldown.
  - Command with `apps=()` fires regardless of foreground app and does not call `foreground_app`.
- `controller.py`: `snapshot()["commands"][0]["apps"]` carries `apps`; `wrong-app` ignored event leaves `history` empty and plays no sound; changing only `apps` on save restarts the listener.

OUT OF SCOPE: UI (`window.py`, `tray.py`), pause hotkey (`v3-12`), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-10-app-filter-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
