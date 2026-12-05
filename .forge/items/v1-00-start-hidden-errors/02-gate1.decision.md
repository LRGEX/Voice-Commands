Gate 1 review of v1-00-start-hidden-errors is complete. I approved the plan with five conditions and removed scope item 3 (`.gitignore`).

- **Root cause confirmed.** In `Start.bat:35-49`, both failure branches run `pause` every time. `Start.bat` does not read any argument. The dry-run block at `Start.bat:6-10` always exits 0, so no test can reach a failure branch.
- **Scope item 3 is already done.** `.gitignore:7` lists `start-error.log` since commit bb2e61d. The Builder must not edit `.gitignore`. I removed item 3 from the scope.
- **Error in the plan.** The dry-run code at `Start.bat:6-10` is inside an `if ( … )` block. The plan puts `echo … %MSGBOX%` there, but `%MSGBOX%` contains `)`, which breaks the block. The plan itself forbids this but does not follow its own rule.
- **Message text.** The PowerShell string uses single quotes, so an apostrophe in the text breaks the command. A short file name with no folder is not enough for a user who sees only a dialog.

APPROVE — scope item 3 is removed (already done in bb2e61d). The 5 conditions below are binding on the Builder.
AMENDED SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure appends to `start-error.log` as today. Then it shows ONE PowerShell `[System.Windows.MessageBox]::Show` dialog and exits non-zero with no `pause`. Without `/hidden`, a failure does what it does today: echo, then `pause`.
2. `Enable-Startup.bat` writes the VBS so that it runs `Start.bat /hidden` with window style 0 and no wait. Keep the file name and the folder.
3. Removed. `.gitignore` already lists `start-error.log` (bb2e61d). The Builder does not edit `.gitignore`.
4. `VCV_DRY_RUN=1` still only prints the commands. With `/hidden`, the dry run also prints the dialog command and shows nothing.
5. `VCV_FORCE_FAIL=pip` is a test-only switch and works in the dry run only. It sends the run through the same failure routine.

Conditions:
- C1: Do not use `%MSGBOX%` inside a parenthesized block. Turn the dry-run section into labels and `goto`, for example `if not "%VCV_DRY_RUN%"=="1" goto :real`. Put the `echo` of the dialog command, the `VCV_FORCE_FAIL` check and the failure routine outside all `( … )` blocks.
- C2: The dialog text must contain no `'`, `&`, `|`, `<`, `>`, `%` or `)`. Write "did not", not "didn't". The text must say that `start-error.log` is in the Discord Clip Voice folder. A full `%~dp0` path is also allowed if the text has none of those characters.
- C3: Under "DOCS", cite the Microsoft Learn page for `System.Windows.MessageBox.Show(String, String, MessageBoxButton, MessageBoxImage)`. Also cite the WSH `Run` method page for the argument that `Enable-Startup.bat` passes.
- C4: In the Enable-Startup test, assert that `/hidden` comes after `Start.bat` inside the `Run` string. Do not only check that `/hidden` is somewhere in the file. Keep the existing assertions.
- C5: Only the copied `Start.bat` runs with `VCV_FORCE_FAIL`. The tests never run the repo's `Start.bat` with it. Keep the full suite green: `py -3 -m pytest -q`.

Recommendation: The Builder starts with C1, because the change to the dry-run block decides how the rest of `Start.bat` is laid out.
