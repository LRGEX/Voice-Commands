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
