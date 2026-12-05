# Gate 1 request — item v0-06-startup (2026-12-05T00:42:18.890Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

Measured everything I need. Writing the gate packet.

```
ITEM / TIER
v0-06 startup · Tier 1 · KIND code · single investigator packet (feature gap, no defect)

SYMPTOM (observed)
Pre-fix `Start.bat` with `VCV_DRY_RUN=1` ignores the switch entirely (stub `py.exe`/`pyw.exe`
= Git's echo.exe first on PATH so nothing real ran), exit 0:
  `-3 -m pip install --quiet --disable-pip-version-check vosk sounddevice keyboard`
  `-3 discord_clip_voice.py`
  `Press any key to continue . . .`
`where pyw` → `C:\Windows\pyw.exe`; `pyw -3 -c "import sys"` → 3.12.10. `requirements.txt` does
NOT exist; `requirements-dev.txt` = pytest, pystray, pillow (no customtkinter). Pre-fix VBS text
(APPDATA=temp, Startup dir pre-created): `CreateObject("WScript.Shell").Run
"""C:\...\DiscordClipVoice\Start.bat""", 7, False`. Pre-fix `Enable-Startup.bat` with the Startup
folder MISSING (what tmp_path gives) prints `The system cannot find the path specified.` then still
`Done. ...` and exits 0 — no VBS written. `py -3 -m pytest --collect-only -q` → 101 tests.

ROOT CAUSE
Feature gap, three independent parts, all MEASURED:
- Start.bat:23 pip-installs 3 packages; Start.bat:25 launches the console wrapper; :26 pauses.
  No branch reads VCV_DRY_RUN (measured above), no `start`/`pyw` anywhere.
- Enable-Startup.bat:3 hard-codes window style `7` (= minimized console). WSH `Run`'s
  intWindowStyle 0 = hidden, 7 = minimized; style 0 needs no console at all.
- requirements.txt absent; requirements-dev.txt:1-3 repeats 3 names instead of `-r requirements.txt`.
Third-party imports by ast over app/tray/window/controller/listener/settings/instance_lock:
`PIL`(pillow) tray.py:42, `pystray` tray.py:43, `customtkinter` window.py:38, `keyboard`
listener.py:35 + settings.py:26, `sounddevice` listener.py:36, `vosk` listener.py:37. Nothing else
(instance_lock.py/controller.py/app.py: stdlib + local only) → the 6-package set is exact.
Model path is relative (listener.py:44) and `start` inherits cwd, so `cd /d "%~dp0"` (Start.bat:3)
must stay, else pythonw's cwd breaks the model.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
1. Start.bat: keep lines 5-21 (find + winget fallback + model download) byte-identical; add right
   after `cd /d "%~dp0"`: `if "%VCV_DRY_RUN%"=="1" (echo <pip cmd with -r requirements.txt> &
   echo start "" pyw -3 app.py & exit /b 0)` (measured: the guard is valid with the var unset).
   Then pip `-r requirements.txt` + `if errorlevel 1 (echo the error & pause & exit /b 1)`; then
   `start "" pyw -3 app.py` (no `pause`). Docs: pyw = "windowed version that avoids creating a
   console window" (docs.python.org/3/using/windows.html); `start`'s first quoted token is the
   title (learn.microsoft.com/.../windows-commands/start); intWindowStyle table (the old
   cc364502 URL now 404s — measured; cite the WSH Run reference or ShowWindow's SW_ 0/1/7 values).
2. New Start-Console.bat: same 4 lines of checks + the same dry-run block, then
   `%PY% discord_clip_voice.py` + `pause`.
3. Enable-Startup.bat:3: `7` → `0` (name, path, `%~dp0`, `False` unchanged). Disable-Startup.bat
   untouched.
4. requirements.txt = the 6 names; requirements-dev.txt = `-r requirements.txt` + `pytest`.
5. tests/test_startup_bats.py (only this file; no new helper — see L15):
   - test_enable_startup_writes_hidden_vbs_and_disable_removes_it — APPDATA=tmp_path, test
     mkdirs `...\Programs\Startup` itself (real Windows always has it; measured that pre-fix then
     writes style 7, so the fail is the `, 0, False` assertion, not a missing file). Compare the
     repo path case-insensitively (`%~dp0` keeps the caller's casing).
   - test_start_bat_dry_run_names_tray_deps_and_pyw_app_REG  (REGRESSION, L3 token in the NAME)
   - test_start_console_bat_dry_run_names_console_wrapper
   - test_requirements_txt_covers_every_third_party_import (ast; PIL→pillow map; `pytest.fail` if
     requirements.txt is absent so the before-run is an assertion, not an error)
   Run: `py -3 -m pytest -q tests/test_startup_bats.py`; full `py -3 -m pytest -q`.
   Keep green: all 101 existing tests (no Python product code changes, so nothing else is at risk;
   risk is low enough to just run the full suite).
   SAFETY (measured, this is the load-bearing detail of the REG test): pre-fix, with the real `py`
   the REG test would pip-install AND start the real console listener (real Alt+C) AND, in the
   before-tree where the model folder is absent, `curl`-download the model into that tree. Fix: the
   test puts `py.bat`/`pyw.bat` shims first on PATH (they log their args, exit 0). A .bat invoked
   without `call` never returns to its caller (measured: OUTER-2 never printed), so pre-fix the BAT
   dies at `py -3 --version` with an EMPTY dry-run output → clean assertion failure, no pip, no
   download, no listener. Post-fix it is green only if the dry-run block sits BEFORE the launcher
   find, so `py` is never invoked — hence step 1's placement. Also pass stdin=DEVNULL (measured:
   `pause` returns at once) and the ABSOLUTE .bat path: this box has
   `NoDefaultCurrentDirectoryInExePath=1`, so a bare name in cwd is "not recognized".

ALTERNATIVES CONSIDERED
- Keep Start.bat as the console launcher and have the VBS run `pythonw` directly: rejected — the
  model download/first-install belongs where the user double-clicks, and scope 1 fixes Start.bat.
- Startup shortcut (.lnk) / HKCU Run key instead of the VBS: rejected — the user already has
  DiscordClipVoice.vbs and the item freezes that file name and path (and a Run key can't hide a
  window style).
- Have the test create its own copy of Start.bat in tmp instead of stubbing PATH: rejected — it is
  no longer the real file, and `%~dp0` would point at a folder without the model (download).

RISK / BLAST RADIUS
- The user's OLD console listener (PID 51088) does not hold `Local\VoiceCommands.Listener`
  (instance_lock.py:30), so the tray app the fixed Start.bat launches WILL acquire the lock and run
  beside it → double Alt+C. Accept-time coordination stays with the Architect (already in the
  ledger) — do not "fix" it here.
- pythonw has no console: app.py:40's `already running` print and any startup traceback vanish. A
  pip exit 0 with a broken install is now silent — keep the `errorlevel` pause, and treat the
  tray/controller error paths as the only user-visible channel.
- `pyw` must be on PATH (it is here, C:\Windows); the winget fallback branch sets only `PY`. If
  `start` cannot find pyw it sets errorlevel, so add `if errorlevel 1 pause` after it.
- Must NOT change: lines 5-21 of Start.bat, `cd /d "%~dp0"`, the lock name, the model folder
  (protected), recognition code, Disable-Startup behaviour, VBS file name/path.

QUESTION FOR ARCHITECT
May the `VCV_DRY_RUN` block go immediately after `cd /d "%~dp0"` (i.e. before the launcher find,
whose text stays identical)? It is the only placement that lets the regression test's `py`/`pyw`
shims keep the fail-before run harmless while still turning the fixed script green — see SAFETY.

## LESSONS PROPOSED
- [runner] This harness sets `NoDefaultCurrentDirectoryInExePath=1`: `cmd /c Some.bat` in the cwd
  fails with "not recognized"; use an absolute path or `.\Some.bat`. Any test that runs a .bat
  must not rely on the cwd search.
- A `.bat` invoked from another `.bat` WITHOUT `call` never returns: the caller's remaining lines
  are skipped (measured: OUTER-2 never printed). This is also the trick that keeps a fail-before
  run of a .bat from doing real work — a `.bat` shim on PATH kills the old script at the shim call.
- `pause` returns immediately with `stdin=subprocess.DEVNULL`; `subprocess.run([r"...\x.bat"])`
  works on Windows without `shell=True` (measured, exit 0, output captured).
```

## Item

ITEM: v0-06 startup — Start.bat installs every runtime dependency and launches the tray app with no console (`pyw -3 app.py`); Enable-Startup writes a hidden-window VBS; a console fallback stays available
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v0.6 + Decisions 2026-12-04 "Architecture" ("Startup via pythonw app.py", user "approved") + I5 ("Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`Start.bat` pip-installs only `vosk sounddevice keyboard` and runs the CONSOLE wrapper `discord_clip_voice.py`, then
`pause`. `app.py` (tray + window) needs `pystray pillow customtkinter` too, and the user wants no console window.
`Enable-Startup.bat` writes a VBS that runs Start.bat with window style 7 (minimized console).
`requirements-dev.txt` lacks `customtkinter` (window.py imports it).

SCOPE:
1. `Start.bat`: keep the Python-find, winget fallback and model download exactly as they are. The pip line installs
   `vosk sounddevice keyboard pystray pillow customtkinter`. Then it launches the tray app WITHOUT a console:
   `start "" pyw -3 app.py` (cite the Python docs for the `pyw` launcher), and exits without `pause`. If the pip install
   fails, it shows the error and pauses (so the user can read it) and does NOT launch.
   If the tray app is already running, `app.py`'s single-instance lock already makes the second start exit 0.
2. New `Start-Console.bat`: the old behaviour for debugging — same checks, runs `py -3 discord_clip_voice.py`,
   then `pause`.
3. `Enable-Startup.bat`: the VBS it writes runs `Start.bat` with window style 0 (hidden), `False` (no wait). Keep the
   file name `DiscordClipVoice.vbs` and the Startup folder path (the user already has that file).
   `Disable-Startup.bat` unchanged in behaviour.
4. `requirements.txt` (runtime: vosk sounddevice keyboard pystray pillow customtkinter) and `requirements-dev.txt`
   (`-r requirements.txt` + pytest). Start.bat may install from `requirements.txt` instead of the inline list.
5. A dry-run switch for tests ONLY: when the environment variable `VCV_DRY_RUN=1` is set, Start.bat / Start-Console.bat
   print the pip command and the launch command instead of running them (no pip, no app start, no pause).

TESTS (real `cmd.exe` runs of the real .bat files; NEVER the real Startup folder, NEVER a real app start):
- Enable-Startup.bat run with `APPDATA` pointing to a `tmp_path` folder (the bat reads `%APPDATA%`): the VBS appears
  at `<tmp>\Microsoft\Windows\Start Menu\Programs\Startup\DiscordClipVoice.vbs`, its text runs `Start.bat` with style
  0 and the absolute repo path; Disable-Startup.bat removes it. Feed `pause` an empty stdin so the test never hangs.
- Start.bat with `VCV_DRY_RUN=1`: output names all 6 packages (or requirements.txt holding them) and `pyw -3 app.py`;
  no `pause` wait; exit code 0. Start-Console.bat dry run names `discord_clip_voice.py`.
- requirements.txt lists exactly the 6 runtime packages; every third-party module imported by app.py, tray.py,
  window.py, controller.py, listener.py, settings.py, instance_lock.py is covered (parse imports with `ast`).
- REGRESSION: the Start.bat dry-run test (it names pystray/customtkinter and pyw app.py; the pre-fix Start.bat does
  neither).

OUT OF SCOPE: the real Startup folder (the Architect rewrites the user's VBS after accept, with the user's OK);
stopping the user's running console listener (PID 51088); any Python product code change; recognition changes;
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install (deps are installed) and
never run Start.bat without `VCV_DRY_RUN=1`.

RULES: real cmd.exe, no mocks of the .bat files; cite docs for `start`, `pyw`, VBS `WScript.Shell.Run` window styles;
never open the real mic, send real keys, or start the tray app with listening ON.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-06-startup/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
