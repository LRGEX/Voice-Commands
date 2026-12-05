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
