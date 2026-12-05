# Gate 2 request — item v0-06-startup (2026-12-05T00:49:31.578Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

Root cause, verified at the pre-fix tree (96a22e0): `Start.bat:24` pip-installed only `vosk sounddevice keyboard`, `Start.bat:27-28` ran the console wrapper plus `pause`; `Enable-Startup.bat:4` wrote `..., 7, False`; `requirements-dev.txt` had no `customtkinter`. All four paths fixed at HEAD (bb2e61d):

- **Deps installed on both runtime paths:** `Start.bat:34` and `Start-Console.bat:30` both install the 6-package list (grep for siblings: no third script pip-installs). `requirements.txt:1-6` = exactly those 6; `requirements-dev.txt:1` is `-r requirements.txt` + `pytest` (relative include is per pip's own file, "Requirements File Format").
- **No console:** `Start.bat:43` `start "" "%PYW%" -3 app.py`, `PYW` set at `:22-23` per Gate-1 note 2; measured by hand that a quoted bare name resolves and that `start "" "pyw" -3 …` really launches `pyw.exe` (marker file written by a scratch script, not the app). `pyw.exe` is the windowless launcher (`docs.python.org/3/using/windows.html`). No `pause` after a successful launch.
- **pip failure does not launch:** `Start.bat:35-40` (and `Start-Console.bat:31-36`) print, append to `start-error.log`, `pause`, `exit /b 1` — before the launch line.
- **Start-Console.bat:** same checks, `py -3 discord_clip_voice.py` + `pause` (`:39-40`) — the old behaviour verbatim.
- **Enable-Startup.bat:3** now `..., 0, False`; real run with `APPDATA` in temp produced exactly `CreateObject("WScript.Shell").Run """C:\...\DiscordClipVoice\Start.bat""", 0, False`; `Disable-Startup.bat` deletes it (test asserts) and is otherwise untouched.
- **Dry run:** `Start.bat:5-10`, `Start-Console.bat:5-11`, placed right after `cd /d "%~dp0"` (Gate-1 note 1); the Python-find/model block is byte-identical. My own runs printed exactly `py -3 -m pip install … pystray pillow customtkinter` / `start "" pyw -3 app.py` and `… / py -3 discord_clip_voice.py`, exit 0, no repo writes, no shim/`py` invocation. The echo lines contain no `& | > <`, so note 4 needs no escaping.

Commands: `py -3 -m pytest -q tests/test_startup_bats.py` → **4 passed**; `py -3 -m pytest -q` → **105 passed** (22 s). Fail-before (04-failbefore.result.md): before exit 1, `AssertionError: dry run does not name vosk: ''`, after exit 0 — fails for *this* defect (the switch/deps/pyw are absent), and a re-introduction of any of the three breaks it.

**Test quality:** real `cmd.exe` runs by absolute path, `stdin=DEVNULL`, 60 s timeout, `py`/`pyw` shims first on PATH that only log, asserts the shim log is untouched and `start-error.log` absent, `APPDATA` redirected to `tmp_path`, ast-based import→requirements cross-check with a `PIL→pillow` mapping. No fake of the .bat files. Not a tautology.

## Q2 — Does it introduce anything?

**blocker / major:** none.

**minor**
1. `Start.bat:44` `if errorlevel 1` after `start`: `start` does **not** reset ERRORLEVEL on success (measured here: after a failing `start` (9059), a following successful `start` left 9059). The branch therefore means "launcher not found" and can be tripped by a stale non-zero from an earlier line (e.g. a failed `curl`/`tar` in the model block). Cosmetic only — it pauses and exits 1 without having started anything.
2. `Start.bat:23` PYW fallback assumes `pyw.exe` next to `py.exe` in `%LOCALAPPDATA%\Programs\Python\Launcher`; that folder does not exist on this PC (`where py`/`pyw` → `C:\Windows`). It mirrors the *pre-existing* (unchanged) `PY` fallback, so no regression, but the fallback branch stays broken here.
3. Windowless launch loses observability: if `app.py` dies at import/Tk, `start` still returns 0, so the user sees no error and no log (only "launcher not found" is caught). `start-error.log` covers pip only.
4. Test gap: "no `pause` wait" is not actually pinned — `pause` with `stdin=DEVNULL` returns instantly and exit stays 0, so a future stray `pause` in the dry-run path would pass.
5. L8-style gap: no suite-wide conftest guard against the real `%APPDATA%`/Startup folder; the override is per-test, so a future startup test that forgets it writes the user's real login script.
6. The idle pre-fix run is inert only because a `.bat` invoked from a `.bat` without `call` does not return (shim takes over before the model download); documented in the docstring, but a future `call` there would make the fail-before worktree `curl` the 40 MB model.

**Notes vs. spec:** `Enable-Startup.bat:5` and `Start-Console.bat:40` keep `pause` (intended); Gate-1 note 3's hidden-`pause` limit must be reported to the user. `CLAUDE.md:14,20,21` still describe the old behaviour (forbidden path — DOCS FOR ARCHITECT).
Out of scope, correctly untouched: recognition code, model folder, lock, `Disable-Startup.bat`, `.forge/**`.

## LESSONS PROPOSED
- `start` does not reset ERRORLEVEL on success (measured: 9059 survived a successful `start "" "pyw" …`); `if errorlevel 1` right after `start` means "command not found" and inherits stale values, so set/clear ERRORLEVEL explicitly before it.
- Under `pythonw` (`start "" "pyw" -3 …`) `sys.stdout`/`sys.stderr` are `None` and `print()` is a silent no-op, not an error — so `app.py:37,68` is safe windowless, but nothing a windowless run prints is ever visible.

```
VERDICT: ACCEPT
```

## Input 2

### Builder

last line: DONE bb2e61d

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 25105 ms)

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
The runner writes .forge/items/v0-06-startup/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
