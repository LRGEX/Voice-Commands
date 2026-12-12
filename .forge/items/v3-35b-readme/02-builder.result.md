What changed
- `README.md` (new, 115 lines, repo root) — the page the in-app Help link (About › Help › "Open on GitHub", `window.py:401 HELP_URL`) and the GitHub Releases page land on. Sections as the item asks: what it is; install/update/uninstall; first command; how recognition works; Settings; troubleshooting; privacy; build from source. No code, tests, `CLAUDE.md`, `BUILD.md`, docs deletion or `.forge/**` change.
- Every fact is taken from the repo at this commit: `listener.py:58-61` (phrase "discord clip that", Alt+C, 90%, 3 s), `installer/VoiceCommands.iss:112-125,219` (per-user, `%LOCALAPPDATA%\Programs\VoiceCommands`, Start menu "Voice Commands", "Also delete your settings?" default No), `BUILD.md` (silent uninstall keeps settings, build/sefl-test/release), `settings.py:52-74` + `error_log.py:26,63` (`%APPDATA%\VoiceCommands\settings.json`, `error.log`), `updater.py:42-66` (GitHub latest release + SHA-256, startup/6 h from `controller.py:63`), `global_hotkey.py` (RegisterHotKey, no hook), `PRODUCT.md` (Vosk small English, grammar of your phrases, tray colours, no hook/injection).
- UI labels quoted exactly as `window.py` has them today: `Activity`/`Commands`/`Settings`, lead line, `Add command`, `More options`, `Test` (`:248` — the item's "Test voice / Run action" is v3-37's label, so the text says `Test` only), `Action type` + Hotkey/Media key/Type text/Launch app/Open URL, `Only in apps`, `Pick running app`, `Aliases`, `Fire again after silence`, `Save`, `Off`, `Listening`/`Paused`/`Microphone problem`, `Windows default`, `Start with Windows`, `Sound on trigger`, `Play sample`, `Appearance`, `Pause hotkey`, `Export…`/`Import…`, `Check for updates`, `Show in folder`, `Help`, `Open on GitHub`, tray `Open window`/`Exit`, `Low confidence` chip and its `{percent}% · needs {threshold}%` text. Card titles are uppercase literals, so cards are named in prose. No LICENSE file exists → no licence line; no screenshots, testimonials, counts or game-support claims.

Test radius
- KIND docs: no test file, no REGRESSION lines, nothing pins README.md (`grep -rn README tests/ *.py .github/` finds only `window.py` comments), so no suite was run and no behaviour can change.

Diff proof
- `git show --stat HEAD` → `README.md | 115 +++++…`, 1 file changed.
- `git diff --name-status -M HEAD~1 HEAD` → `A	README.md` only.
- Working tree otherwise holds only the runner's own `.forge/` paths (untouched by me).

## LESSONS PROPOSED
- A docs item that quotes UI copy must be grepped at the BUILD commit, not trusted from the item: "Test voice / Run action" is v3-37's label; `window.py:248` has `Test`.
- A docs-only item has no fail-before, so its proof is the diff: report `git show --stat HEAD` and `git diff --name-status -M HEAD~1 HEAD` (expect exactly `A	README.md`).

DONE 4920140
