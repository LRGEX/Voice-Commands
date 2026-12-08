# Spot check: v3-25-self-update-core (2026-12-08)

Diff `96d0c41` inspected (`updater.py`, `installer/VoiceCommands.iss`, `controller.py`, `app.py`, `tests/conftest.py`).

## Findings
- `updater.py` (371 lines): stdlib-only, well-documented Win32/GitHub/Inno citations, strict `vcv-update-*-setup.exe` non-symlink temp sweep, streaming SHA-256 verification with cleanup on mismatch/cancel, properly typed `STARTUPINFOW` / `PROCESS_INFORMATION` / `CreateProcessW(CREATE_SUSPENDED)` with `use_last_error=True` and handle cleanup in `resume()` / `terminate()` / `__del__`, `AssertionError` re-raised so conftest guards stay visible.
- `installer/VoiceCommands.iss`: `HasRelaunchSwitch()` + `/RELAUNCH` `[Run]` entry cleanly isolated from existing `skipifsilent` entry.
- `tests/conftest.py`: autouse guards block real `urllib.request.urlopen` and real `SuspendedProcess.create`.
- Live-verified by the user in real `2.3.0` → `2.4.0` self-update (download, SHA-256 verify, quit, passive upgrade, relaunch all worked; the unrelated stale `_internal` file issue was fixed in `v3-28-v241-fixes`).

## Verdict
**CLEAN — no leaks, no scope creep.**
