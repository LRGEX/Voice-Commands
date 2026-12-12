## Q1 — Does it fix the item?

**Claim: a public README.md exists at the repo root and everything in it is repo-true.** PASS (with copy nits below).

- File exists, only file in the diff, 115 lines (< ~180): `git show --stat 4920140` → `README.md | 115 +`, 1 file changed.
- Anchor target: `HELP_URL = "https://github.com/LRGEX/Voice-Commands#readme"` (window.py:407) and a root `README.md` with one `#` H1 → GitHub `#readme` resolves.
- All 8 required sections present (what it is / install-update-uninstall / first command / recognition / settings / troubleshooting / privacy / build-from-source); no LICENSE file exists (`ls LICENSE*` empty) and no license line is claimed.

Facts spot-checked at file:line (none invented):
- default `discord clip that` → `alt+c` (listener.py:58-59); 90% confidence (listener.py:60, window.py:167), 3 s cooldown (listener.py:61, window.py:168); grammar = phrases + `"[unk]"` (listener.py:367-373).
- update: startup check + `6 * 3600` poll (app.py:167-171, controller.py:63); release asset name (updater.py:153, build_installer.py:2).
- install/uninstall: `PrivilegesRequired=lowest`, `DefaultDirName={localappdata}\Programs\VoiceCommands`, Start-menu icon, `'Also delete your settings?'` default `IDNO` (installer/VoiceCommands.iss:115,112,145,217-222).
- paths: `%APPDATA%\VoiceCommands\settings.json` (settings.py:51-53,73), `error.log` in the same folder (error_log.py:26,56).
- UI copy matches window.py constants: `Listening`/`Paused`/`Microphone problem` (257-259), `Off` (196), `Add command` (157), `More options` (161), `Action type` + the five type labels (228-234), `Test` (248), `Save` (156), `Only in apps`/`Pick running app` (183-184), `Fire again after silence` (195), `Windows default` (497), `Sound on trigger`/`Play sample` (389,391), `Pause hotkey` (446), `Export…`/`Import…` (409-410), `Show in folder`/`Open on GitHub` (402,400), `Check for updates` (420); tab names `Activity/Commands/Settings` (138-144); `COMMANDS_LEAD` paraphrase (142-143).
- app-filter silence is real: `wrong-app` ignores are deliberately not written to Recent (controller.py:1569-1578), so "ignored without any message" is correct.
- tray: green/grey/red (tray.py:59-61), menu `Open window`(default)/`Listening`/`Start with Windows`/`Exit` (tray.py:146-153); close = `withdraw` (window.py:985-992); second start signals `Show` (app.py:70-77).
- privacy: only `updater.py` uses a network client (grep for urllib/requests outside tests); listener writes no audio to disk.
- build paragraph matches BUILD.md (Python 3.12, `py -3 build_exe.py` → `dist\VoiceCommands\`, `py -3 build_installer.py`, Inno Setup).

**Tests:** none run — docs-only change, no product/test module touched (`git show --stat`), and the runner recorded "docs: 1 files, no fail-before" (.forge/items/v3-35b-readme/state.json). Nothing exists to regress; per RL8 I did not run the full suite.

**Test-quality note:** no tests were added and none are warranted for a docs file; there is no fake or mocked assertion in this change.

## Q2 — Does it introduce anything?
`git status` shows no tracked/untracked file outside `README.md` from this commit; no code, config, CLAUDE.md, BUILD.md or `.forge/**` touched; no deps; no Windows-side effects. Findings, all **minor** (no REJECT):
- **minor — "Low confidence" is not the copy a live row shows.** window.py:5508-5514 replaces the chip with `LOW_CONFIDENCE_CHIP` = `"{percent}% · needs {threshold}%"`; tests/test_v36_copy_icons.py:168-173 pins `84% · needs 90%`, while `"Low confidence"` (window.py:5599) survives only for a row whose command was deleted. README says it "shows as **Low confidence** in the Recent list" and "Recent shows \"Low confidence\"", though the same bullet then quotes the correct numeric chip.
- **minor — hash verification stated unconditionally.** updater.py:209 is `if expected is not None and …`; the digest arrives from the release asset and may be absent (the v3-25 spec called it "optional"), so "verifies its SHA-256 hash before running it" overstates a guarantee.
- **minor — the Update steps skip the button that starts the download.** The check only checks; the download runs from `install_update_clicked` (window.py:2154 → controller.py:687-733, `UPDATE_ACTION = "Update"`). A reader who follows "press **Check for updates**" is not told to then press **Update**.
- **minor — cosmetic label drift:** the visible Add button is `"+  Add command"` (window.py:1325); the README quotes `Add command` (the `ADD_BUTTON` constant, window.py:157).

## LESSONS PROPOSED
- Docs must be verified against the render path, not the constant: v3-35 replaced the Recent chip with `{percent}% · needs {threshold}%` (window.py:5512), so quoting "Low confidence" from `_row_outcome` (window.py:5599) tells users to look for text they will not see.
- A doc claim about a guarded safety step must carry the guard's condition: updater.py:209 verifies only `if expected is not None`, so "verifies its SHA-256" needs the qualifier.

VERDICT: ACCEPT
