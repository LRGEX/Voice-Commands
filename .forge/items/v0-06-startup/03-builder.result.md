## What changed

- **`Start.bat`** — lines 5–21 (find Python + winget fallback + model download) and `cd /d "%~dp0"` untouched. Added right after `cd /d`: the `VCV_DRY_RUN=1` block (prints the pip and launch commands, `exit /b 0`, no Python, no pause). `PYW` = `pyw`, or `%LOCALAPPDATA%\Programs\Python\Launcher\pyw.exe` when the winget fallback set `PY`. pip now installs the 6 packages; on failure it echoes the error, appends to `start-error.log`, pauses, `exit /b 1` (no launch). Success path: `start "" "%PYW%" -3 app.py` + `if errorlevel 1` report, no `pause`.
- **`Start-Console.bat`** (new) — old debug behaviour, same checks, `%PY% discord_clip_voice.py`, `pause`.
- **`Enable-Startup.bat`** — VBS window style `7` → `0`, `False`/name/path/`%~dp0` unchanged; message says "hidden".
- **`requirements.txt`** (new, the 6 runtime names), **`requirements-dev.txt`** = `-r requirements.txt` + `pytest`.
- **`.gitignore`** — `start-error.log` (the new runtime log lives in the repo folder).
- **`tests/test_startup_bats.py`** (new, no new helper module) — 4 tests.

Measured dry-run output (real cmd.exe, shims first on PATH, `python called: False`):
```
py -3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard pystray pillow customtkinter
start "" pyw -3 app.py
```
`Start-Console.bat`: same pip line + `py -3 discord_clip_voice.py`. VBS written with a temp APPDATA:
`CreateObject("WScript.Shell").Run """C:\Users\n1a1b1\Documents\DiscordClipVoice\Start.bat""", 0, False`.

## Test radius

- `py -3 -m pytest -q tests/test_startup_bats.py` → before the fix: 4 failed, all by assertion (`, 0, False` absent — got `, 7, False`; dry run output `''` and no shim call; `script is missing: Start-Console.bat`; `requirements.txt lists the runtime packages`). After: 4 passed.
- `py -3 -m pytest -q` → **105 passed** (101 pre-existing + 4 new), 23 s. No pre-existing red.
- `py -3 -m pytest -q tests/test_startup_bats.py -k start_bat_dry_run_names_tray_deps_and_pyw_app_REG` → 1 passed, 3 deselected, exit 0.

## Docs cited (all HTTP 200, text verified)

- `pyw` = "windowed version that avoids creating a console window" — https://docs.python.org/3/using/windows.html
- `start`'s first quoted token is the window title — https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/start
- VBS `Run` intWindowStyle: `SW_HIDE` = 0, `SW_SHOWMINNOACTIVE` = 7 — https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-showwindow (the old cc364502 URL 404s)
- `-r requirements.txt` resolves against the including file: measured with pip's own parser from a different cwd → `['vosk', …, 'customtkinter', 'pytest']`; page https://pip.pypa.io/en/stable/reference/requirements-file-format/ (the page itself does not spell the relative rule out — measured instead, no install run).

## Deviations from the notes

- The dry-run echo prints the canonical `py -3` / `pyw` (the normal path), because the block sits before the launcher probe and must not invoke Python; the real launch uses `"%PYW%"` (quoted, as note 2 asked).
- `errorlevel` handling: the pip/start failure lines log to `start-error.log` without an exit code (inside an `if` block `%ERRORLEVEL%` would be expanded too early).

## DOCS FOR ARCHITECT

For `CLAUDE.md` → Files, replace the Start.bat bullet and add two:
```
- `Start.bat`: finds Python (`py -3`, installs 3.12 via winget if missing), downloads the model if missing,
  pip-installs `requirements.txt` (vosk sounddevice keyboard pystray pillow customtkinter), then starts the tray app
  with NO console: `start "" pyw -3 app.py`. A pip/start failure writes `start-error.log` in this folder and pauses.
  (That pause is invisible when the VBS started it hidden at login — check `start-error.log` if the tray icon is missing.)
- `Start-Console.bat`: the old console behaviour for debugging — same checks, `py -3 discord_clip_voice.py`, then pause.
- `Start.bat` / `Start-Console.bat` honour `VCV_DRY_RUN=1` (tests only): they print the pip and launch commands and run
  nothing.
```
And in `Enable-Startup.bat`/VBS bullet: window style `0` (hidden), `False`; `DiscordClipVoice.vbs` name/path unchanged.
Also worth adding: `py -3 -m pytest -q` now has 105 tests.

## LESSONS PROPOSED

- Gate note 4 (`echo` escaping) was moot here: the dry-run echo lines contain no `& | > <`; verify the printed text instead of assuming escaping was needed.
- A hidden-start script cannot show `pause`: any user-facing failure needs a file (here `start-error.log`, gitignored) — a pause at login waits forever in an invisible window.
- pip resolves `-r <file>` against the including requirements file; pin it by parsing with `pip._internal.req.req_file.parse_requirements` from another cwd (read-only, no install).

```
REGRESSION: test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_startup_bats.py -k start_bat_dry_run_names_tray_deps_and_pyw_app_REG
DONE bb2e61d
```
