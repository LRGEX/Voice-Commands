Done.

**What changed**
- `Start.bat` — reads optional `/hidden` (`set "HIDDEN=1"`), defines one `MSGBOX` (PowerShell `[System.Windows.MessageBox]::Show(...,'OK','Warning')`), both failure branches now `goto :fail_pip` / `:fail_start` into one `:fail`: echo + log line, then hidden mode prints the dialog command and `exit /b 1` with **no `pause`** (real hidden runs show the box), visible mode keeps today's `pause`. Dry run keeps its two echos, prints the dialog command when hidden, and `VCV_FORCE_FAIL=pip` routes through the same routine. Labels/gotos only — no `%MSGBOX%` in a `( )` block (C1). Dialog text: no `' & | < > % )`, says "did not", names `start-error.log` in the Discord Clip Voice folder (C2).
- `Enable-Startup.bat` — VBS line now `Run """…\Start.bat"" /hidden", 0, False` (C2/scope 2), same file name/folder.
- `tests/test_startup_bats.py` — `run_bat(..., args, timeout)` + `copy_start_bat`; 3 new tests + `/hidden`-after-`Start.bat` assertions inside the existing Run-line test (C4); only the *copied* bat ever runs with `VCV_FORCE_FAIL` (C5).
- `.gitignore` untouched (scope 3 removed; `start-error.log` already at `.gitignore:7`, bb2e61d).

**Test radius**
- `py -3 -m pytest -q tests/test_startup_bats.py -k "hidden or visible_failure or enable_startup"` pre-fix: 4 failed **by assertion** (rc 0, no MessageBox, no pause branch) — right reason, no load error.
- `py -3 -m pytest -q tests/test_startup_bats.py` post-fix: 7 passed.
- `py -3 -m pytest -q` (TEST-CMD) post-fix: **108 passed**, 28.5 s. No pre-existing reds.
- Real `.bat` probes (dry run / argv, no GUI): hidden dry run rc 0 + dialog line; hidden forced fail rc 1, log line `[Sat 12/05/2026  4:05:23.91] the package install failed`, no pause; visible forced fail rc 1 with `Press any key to continue . . .`; VBS round-trips to `Run """C:\…\Start.bat"" /hidden", 0, False`. PowerShell dialog command syntax-parsed (`parse errors: 0`, 12 `Show` overloads, `OK`/`Warning` resolve) and **never executed**.

**DOCS FOR ARCHITECT**
- C3 citations: Microsoft Learn, `System.Windows.MessageBox.Show(String, String, MessageBoxButton, MessageBoxImage)` — https://learn.microsoft.com/dotnet/api/system.windows.messagebox.show ; WSH `WshShell.Run` (arg 2 = window style, 0 = hidden; arg 3 = wait) — https://learn.microsoft.com/previous-versions/windows/scripting/windows-script-host/ .
- Proposed `CLAUDE.md` wording (I did not edit it): replace "A pip failure pauses and writes `start-error.log`." with "A failure writes `start-error.log`; the login run (`Start.bat /hidden`, started by the VBS) also shows one PowerShell message box and exits non-zero without `pause`, while a double-click run still echoes and pauses."

**Incident, disclosed:** one probe ran `Start.bat` **without** `VCV_DRY_RUN=1` (I forgot the env var). It ran in a temp copy, not the repo: downloaded the model to temp, pip-installed into a temp `APPDATA`, and its `start "" pyw -3 app.py` had no `app.py` in that dir. No dialog can be confirmed/denied, no process of mine survives (`pythonw` running is the user's own from 03:51), repo untouched, temp dirs removed.

## LESSONS PROPOSED
- Verify probes are env-scoped before running a `.bat` that can reach `start` (L27): my temp-copy probe forgot `VCV_DRY_RUN=1` because the previous tool call had set it inline, not exported. [v1-00 builder]
- MSYS/git-bash rewrites a `/hidden` argv into a Windows path, so `cmd //c Start.bat /hidden` silently tests the no-arg path: probe `.bat` flags through Python `subprocess` argv, as the tests do. [v1-00 builder]
- Validate a PowerShell dialog command by `[Parser]::ParseFile` + reflection on the overload/enums instead of calling `Show`, so no dialog is ever shown during verification. [v1-00 builder]

REGRESSION: start_bat_hidden_failure_exits_without_pause_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_startup_bats.py -k hidden_failure_exits_without_pause_REG
DONE 2dbde83
