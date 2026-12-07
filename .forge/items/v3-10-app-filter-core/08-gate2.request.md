# Gate 2 request — item v3-10-app-filter-core (2026-12-07T04:21:09.802Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE 252f2eb

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 257224 ms)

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
The runner writes .forge/items/v3-10-app-filter-core/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
