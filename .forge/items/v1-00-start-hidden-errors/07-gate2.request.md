# Gate 2 request — item v1-00-start-hidden-errors (2026-12-05T01:10:43.307Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE 2dbde83

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 24440 ms)

## Item

ITEM: v1-00 Start.bat hidden-mode errors — at login (hidden window) a failure never waits at an invisible `pause`; it logs and shows one visible message; start-error.log is gitignored
TIER: 1
KIND: code
USER-SPEC: ledger Roadmap v1.0 + Next action (user: "go v1", 2026-12-05) + v0-06 review note
TEST-CMD: py -3 -m pytest -q

SYMPTOM (measured by the Architect reading Start.bat after v0-06):
The Startup VBS runs `Start.bat` with window style 0 (hidden). When the pip install or the `start` of the tray app
fails, `Start.bat` writes `start-error.log` and then runs `pause` — in a hidden console nobody can see or close. The
user gets no tray icon and no message; a `cmd.exe` stays alive forever. `start-error.log` is also not gitignored.

SCOPE:
1. `Start.bat` takes an optional first argument `/hidden`. With `/hidden`, a failure: appends to `start-error.log`
   (as today), shows ONE visible message to the user (e.g. `mshta`/`msg`/PowerShell `MessageBox` — the investigator
   picks the simplest built-in Windows option and cites its docs), and exits non-zero WITHOUT `pause`.
   Without `/hidden` (double-click), behaviour is as today: echo + `pause`.
2. `Enable-Startup.bat` writes the VBS so it runs `Start.bat /hidden` (style 0, no wait). Keep the file name and folder.
3. `.gitignore` gains `start-error.log`.
4. `VCV_DRY_RUN=1` keeps printing the commands only; with `/hidden` the dry run also prints the message command it
   WOULD show, and shows nothing.
5. A test-only failure switch: `VCV_FORCE_FAIL=pip` (dry run only) makes the dry run take the failure branch, so the
   tests reach it without a real pip failure and without any GUI.

TESTS (real cmd.exe runs of the real .bat files with `VCV_DRY_RUN=1`; `APPDATA` pointed at `tmp_path`; stdin empty):
- `/hidden` + `VCV_FORCE_FAIL=pip`: exits non-zero within 10 s (no `pause` wait), output names the message command,
  `start-error.log` line written (use a tmp copy of the repo's bat or a log-path override — never leave a log in the
  repo);
- no `/hidden` + `VCV_FORCE_FAIL=pip`: reaches `pause` (empty stdin ends it) — behaviour as today;
- Enable-Startup writes a VBS whose command runs `Start.bat /hidden` with style 0;
- REGRESSION: the `/hidden` failure test (pre-fix Start.bat has no `/hidden` branch and pauses).

OUT OF SCOPE: Python product code, the real Startup folder (the Architect re-runs Enable-Startup after accept),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`. Put proposed CLAUDE.md wording in the
result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES (L27, L28): NEVER show a real dialog or any GUI on the user's desktop — the message command is only PRINTED in
dry runs; never run Start.bat without `VCV_DRY_RUN=1`; never start the tray app (the user's own one is running and
holds the lock); cite docs for every new Windows command used.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-00-start-hidden-errors/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
