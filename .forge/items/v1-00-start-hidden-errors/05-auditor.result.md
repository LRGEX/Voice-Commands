## AUDIT — v1-00 Start.bat hidden-mode errors (2dbde83 vs d9c4e83)

### Q1 — claim: PASS (fixes the item on its only path)
Root cause verified at `d9c4e83:Start.bat:35-40,44-49`: both failure branches `pause`ed unconditionally and the dry run `exit /b 0` at every input, so a login run with window style 0 left a hidden `cmd.exe` at an invisible `pause` and never reported anything. Post-fix: `/hidden` parsed at `Start.bat:6-7`; both failure branches funnel into `:fail` (`Start.bat:54-73`), which at `:64-69` logs, skips `pause`, runs the one dialog and `exit /b 1`; `pause` is reachable only from `:fail_visible` (`Start.bat:71-72`), i.e. no `/hidden`. `VCV_FORCE_FAIL` is read only inside the dry-run block (`Start.bat:19`), so a real run is unaffected. `Enable-Startup.bat:3` now writes `Run """…\Start.bat"" /hidden", 0, False`. `.gitignore` already had `start-error.log` (unchanged in the diff, per Gate 1). Grep for siblings: only `Start.bat` is launched hidden — `Start-Console.bat` and `Disable-Startup.bat` are manual double-click scripts, nothing else consumes the VBS.

Conditions: C1 ✔ (`%MSGBOX%` only set/used at top level, `:15/:19/:65-68`; no parenthesised block). C2 ✔ (text has none of `' & | < > % )`; says "did not"; names `start-error.log` + the folder). C3 — doc citations live in the builder's report (not in my evidence); I did verify the cited overload exists (below). C4 ✔ (`tests/test_startup_bats.py:92-93` asserts `Start.bat"" /hidden"` on the `.Run` line plus index order, old assertions kept). C5 ✔ only `copy_start_bat` copies run with `VCV_FORCE_FAIL`.

### Test runs (mine)
- `py -3 -m pytest -q tests/test_startup_bats.py` → **7 passed**
- `py -3 -m pytest -q` → **108 passed** (23.3 s)
- `… -k "hidden_failure_exits_without_pause_REG or hidden_dry_run_prints_message_command or visible_failure_still_pauses"` → **3 passed, 4 deselected**
- `04-failbefore.result.md`: before exit 1 (`assert 0 != 0`, dry run ignored the arg), after exit 0 — fails on the missing `/hidden` failure contract, not on a side detail. Re-introduction of `pause` in hidden mode is caught by the `"Press any key" not in output` assertion; removal of the `/hidden` branch is caught by the returncode assertion.

Independent no-GUI probes (temp only; no dialog, no real run, no process started):
- The exact PowerShell payload from `Start.bat:12` parses with **0 errors**; `[System.Windows.MessageBox]::GetMethod('Show',[string],[string],MessageBoxButton,MessageBoxImage)` resolves to `System.Windows.MessageBoxResult Show(String, String, MessageBoxButton, MessageBoxImage)`; `'OK'`/`'Warning'` convert — the command is valid, not just plausible.
- `Enable-Startup.bat` into a temp `APPDATA` → `Run """C:\Users\n1a1b1\Documents\DiscordClipVoice\Start.bat"" /hidden", 0, False`, rc 0.
- The same `Run(...)` shape through `cscript`: the probe `.bat` received `/hidden` (style 0, no GUI).
- A byte-copy of `Start.bat` with `goto :fail_pip` inserted and only the dialog swapped for a console stand-in: **non-dry-run** hidden failure → rc 1, no `pause`, `start-error.log` written beside the script, repo log absent.

### Test-quality note
No accept-anything fake: every test drives the real `.bat` through `cmd.exe`, and the `py`/`pyw` shims are confined to tests that never reach them. Fail-before mode is honest. Disclosure: my first probe copy missed its textual insertion (`Path.read_text()` normalises CRLF→LF) and ran one temp copy past the dry-run guard; it reached the model-check branch in `%TEMP%`, left only the copy, wrote no repo file, started no process (verified: no new `python*`/`pyw` at 04:08) and showed no GUI. Temp dirs removed.

### Q2 findings (no blocker, no major)
| sev | finding |
|---|---|
| minor | `Start.bat:68` (the real dialog invocation) is covered by nothing: deleting it while keeping the dry-run echo at `:66` passes the whole suite. Fixable without a GUI by a temp copy with a console stand-in (my probe above) — but the item's rules forbid showing the real dialog, so this is a known, bounded gap. |
| minor | Non-hidden **success** dry run is never asserted to omit the message line; only the failure branch is negative-pinned (`tests/test_startup_bats.py:167`). |
| minor | In hidden mode nothing bounds the modal dialog: if the user never clicks, `powershell` (and the hidden `cmd` behind it) stays alive — the visible-not-silent intent is met, but it is not a hard timeout. Gate 1 mandates `MessageBox`, so: accepted design, worth a note. |
| note | The text says "the Discord Clip Voice folder" while the folder is `DiscordClipVoice`; C2 dictated the wording, so not a finding. |
| note (architect action) | `CLAUDE.md:20` still reads "A pip failure pauses and writes `start-error.log`" — stale now; the builder was forbidden to touch it, so it needs a doc pass after accept. |

No new deps, no renames, no unrelated edits (`Enable-Startup.bat`, `Start.bat`, `tests/test_startup_bats.py` only), no protected path touched, no git/file-policy violation, no repo pollution.

## LESSONS PROPOSED
- In a `.bat` failure-path test, the *last* line (the dialog/message invocation) is unreachable without a GUI: pin it with a temp copy whose command text is swapped for a console stand-in; assert rc, log and the token printed.
- Patch `.bat` files by bytes (`split(b"\r\n")`): `Path.read_text()` normalises CRLF→LF, so a `":real\r\n"` insertion silently misses and the probe escapes past the dry-run guard into the real branch.

VERDICT: ACCEPT
