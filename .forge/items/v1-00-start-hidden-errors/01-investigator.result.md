All measurements done. Repo untouched (HEAD `d9c4e83`, `git status` = only the runner's `.forge` files).

```
ITEM / TIER     v1-00 Start.bat hidden-mode errors   ·   TIER 1   ·   KIND code

SYMPTOM         MEASURED. Repro in %TEMP%\vcv-repro (temp copy of the real Start.bat, the single pip line
                replaced by `cmd /c exit 1`, model dir pre-created; no network, no install, no GUI):
                A) hidden stdin = live console, nothing typed:
                   `Popen([Start.bat,"/hidden"], stdin=PIPE)` -> "STILL ALIVE after 10 s" (killed by the
                   repro). Output: "The package install failed… / Press any key to continue . . ."  => the
                   hidden login job blocks forever at `pause`, user sees nothing.
                B) real repo Start.bat, VCV_DRY_RUN=1 + /hidden + VCV_FORCE_FAIL=pip, stdin=DEVNULL:
                   rc=0, output = the two echo lines only, no message command, start-error.log not created
                   => /hidden and VCV_FORCE_FAIL are not implemented at all (grep: 0 hits in *.bat).

ROOT CAUSE      MEASURED, Start.bat:35-40 and :44-49 — the failure branches are `echo`, append to
                start-error.log, then `pause` UNCONDITIONALLY, with no argument parsing at all
                (Start.bat has no `%~1` anywhere); Start.bat:6-10 — the dry run always `exit /b 0` after two
                echos, so no test can reach the failure branch. The Startup VBS passes no flag
                (Enable-Startup.bat:3 `Run """%~dp0Start.bat""", 0, False`), so hidden and double-click runs
                are indistinguishable. With a hidden console `pause` has no visible prompt and no keystroke:
                the job never exits (repro A).
                MEASURED no-op in scope 3: `.gitignore:7` already lists `start-error.log`
                (`git check-ignore -v` -> `.gitignore:7:start-error.log`), added in bb2e61d (v0-06). Item
                scope 3 is already satisfied — nothing to add.

INVESTIGATOR    single investigator
AGREEMENT

PLAN + TEST     * Start.bat: at top, `if /i "%~1"=="/hidden" set "HIDDEN=1"` and one
RADIUS            `set "MSGBOX=powershell -NoProfile -NonInteractive -WindowStyle Hidden -Command "..."
                  `[System.Windows.MessageBox]::Show('<text>','Discord Clip Voice','OK','Warning')` — chosen
                  because powershell is in every Windows 10/11 (MEASURED 5.1.26100.9818 here, and
                  `Add-Type -AssemblyName PresentationFramework` resolves MessageBox/OK/Warning, rc=0).
                  It is one process, one box, no dependency, no deprecation. Rejected: `msg.exe` (present
                  at C:\Windows\System32\msg.exe here, but its doc page scopes it to server SKUs and it
                  needs a message session — HYPOTHESIS: unreliable/absent on Home) and `mshta`
                  (legacy/deprecated, policy- and SmartScreen-blockable).
                * Replace both `if errorlevel 1 ( … )` blocks with `if errorlevel 1 goto :fail_pip` /
                  `:fail_start` plus a shared `:fail` routine: echo, append the log line, then
                  `if defined HIDDEN` -> show the box (or, when `VCV_DRY_RUN=1`, only `echo` the command)
                  and `exit /b 1` with NO `pause`; otherwise `pause` + `exit /b 1` exactly as today.
                * Dry run (Start.bat:6-10): keep the two echos + `exit /b 0`, and before exiting print the
                  message command when HIDDEN (`echo rem on failure this would show: %MSGBOX%`);
                  `if /i "%VCV_FORCE_FAIL%"=="pip" goto :fail_pip` so the forced failure goes through the
                  same routine (log line written, box printed not shown, no pause when HIDDEN).
                  Use goto labels only, never `( … %MSGBOX% … )`: the expansion contains `)` and would
                  break a block (HYPOTHESIS, but free to avoid).
                * Enable-Startup.bat:3 -> `> "%S%" echo CreateObject("WScript.Shell").Run
                  """%~dp0Start.bat"" /hidden", 0, False`. MEASURED twice: the echoed line round-trips byte for
                  byte through cmd's redirect+echo (no `&` needed), and that exact VBS string, run with
                  cscript against a temp probe.bat, gives `ARGS=[/hidden]` with style 0 / no wait.
                * tests/test_startup_bats.py only (existing module -> no new imported helper, L15):
                  `run_bat(path, extra_env, args=())`; helper `copy_start_bat(tmp_path)` (copies the REPO
                  Start.bat so `%~dp0start-error.log` lands in tmp_path — the repo is never written, which
                  the existing dry-run tests assert; no log-path override needed).
                  REGRESSION: `test_start_bat_hidden_failure_exits_without_pause_REG` — `/hidden` +
                  VCV_DRY_RUN=1 + VCV_FORCE_FAIL=pip, stdin=DEVNULL, timeout 10 s: rc != 0, output names
                  `powershell` and `MessageBox`, "Press any key" absent, tmp start-error.log holds
                  "the package install failed". Plus `test_start_bat_hidden_dry_run_prints_message_command`,
                  `test_start_bat_visible_failure_still_pauses` (no /hidden -> "Press any key" present, rc 1)
                  and `test_enable_startup_runs_start_bat_hidden` (/hidden in VBS, `, 0, False` kept).
                  Run: `py -3 -m pytest -q tests/test_startup_bats.py`  (item TEST-CMD `py -3 -m pytest -q`).
                  All four fail by ASSERTION pre-fix (the copy is of the pre-fix Start.bat).
                * Must stay green: the existing 4 tests in tests/test_startup_bats.py — the enable test's
                  `", 0, False" / "Start.bat" / str(REPO)` assertions survive `/hidden`, and both dry-run
                  tests' `not (REPO/"start-error.log").exists()` survives because the new tests use copies.

ALTERNATIVES    * Keep `pause` and only add a message: rejected — the hidden cmd.exe still lives forever
CONSIDERED        and the startup item never completes; the item requires exit-without-pause.
                * Detect hidden mode instead of a flag (e.g. check the window style / a `VCV_HIDDEN` env in
                  the VBS): rejected — window-style introspection from cmd needs a helper binary, and an env
                  var must be set by the VBS anyway; an argument is the smallest surface and the item's spec.

RISK / BLAST    Only Start.bat + Enable-Startup.bat:3 + one test module. Must NOT change: the real-run order
RADIUS          (py probe -> model download -> pip -> `start "" pyw -3 app.py`), the noscreen start, the dry
                run's inertness (no py/pyw call, no repo log), Start-Console.bat (it keeps its unconditional
                `pause`; it is the manual debug wrapper, never the login path), and any Python product code.
                Behaviour change to watch: a hidden-mode failure now exits 1 immediately, so a retry needs a
                new login/launch — intended. The VBS arg forwarding was measured on a probe, not on the real
                Startup entry (the Architect re-runs Enable-Startup at accept); nothing else to verify.
                `start-error.log` already gitignored (bb2e61d) — confirmed, no action.

QUESTION FOR    Scope 3 (.gitignore) is already done in bb2e61d — confirm the Builder must NOT touch
ARCHITECT       .gitignore, and drop scope 3 from the item (an optional `git check-ignore` pin would be
                vacuous: it passes pre-fix)? Also confirm the box text may say just "see start-error.log"
                without a full path.

## LESSONS PROPOSED
- cmd `pause` with stdin DEVNULL returns immediately ("Press any key to continue . . ." is printed), so
  `subprocess.run(..., stdin=DEVNULL)` cannot prove a `pause` hang: hold stdin open (`Popen(..., stdin=PIPE)`
  and `wait(timeout=)`) — measured here, COMMUNICATE() closes the pipe and hides the bug. [v1-00 investigator]
- Echo a VBS line without `&` (`Run """…\X.bat"" /hidden", 0, False`): `> file echo A & B` splits at `&`,
  and this exact form round-trips through cmd and forwards the arg (probed with cscript). [v1-00 investigator]
- PowerShell `Add-Type -AssemblyName PresentationFramework` + `[System.Windows.MessageBox]::Show` is the only
  built-in one-dialog option present on every Win10/11 without a deprecation flag (msg.exe is server-scoped,
  mshta is legacy). [v1-00 investigator]
```
Environment notes: nothing written outside `%TEMP%`; no test suite run (read-only role, RL8), no GUI shown, no
`Start.bat` run without `VCV_DRY_RUN=1`, no process I did not start was touched.
