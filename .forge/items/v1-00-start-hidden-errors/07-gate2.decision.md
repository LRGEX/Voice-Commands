The audit claim checks out against the code. I checked `Start.bat`, `Enable-Startup.bat` and `.gitignore`.

- **Hidden failure path:** Both failure branches go to `:fail` (`Start.bat:64-69`). With `/hidden`, `:fail` logs, shows one message and exits 1. The `pause` runs only in `:fail_visible`, which needs no `/hidden`.
- **Test-only switch:** `VCV_FORCE_FAIL` is read only inside the dry-run block (`Start.bat:19`), so a real run ignores it.
- **Startup script:** `Enable-Startup.bat:3` writes `Run """…Start.bat"" /hidden", 0, False`.
- **Log file:** `.gitignore:7` already lists `start-error.log`.
- **Tests:** All three test runs passed: the auditor's run (108 tests), the runner's rerun and the fail-before check. The fail-before check fails before the fix, on the missing `/hidden` contract.
- **Minor gaps:** No test covers the real dialog call at `Start.bat:68`, because the item rules forbid showing a real dialog. In hidden mode, an unclicked dialog keeps its process alive. This was a Gate 1 design choice.

APPROVE — v1-00 meets every scope point; the minor gaps are bounded and accepted.
Architect actions after accept:
1. Update `CLAUDE.md:20` for the new behaviour. A double-click failure pauses. A hidden (`/hidden`) failure logs to `start-error.log`, shows one message and exits 1. Also state that the Startup VBS runs `Start.bat /hidden`.
2. Get the user's OK, then re-run the real `Enable-Startup.bat` so the Startup VBS passes `/hidden` (ledger Next action 1).
3. Add the auditor's two lessons to the lessons inbox: pin a `.bat` dialog line with a console stand-in copy, and patch `.bat` files by bytes because CRLF→LF breaks text patches.

Recommendation: Accept v1-00, then do the `CLAUDE.md` fix and the `Enable-Startup.bat` re-run before you start v1-01a.
