APPROVE — complete implementation of v3-38 with clean fail-before, both auditors accepting, and the full 674-test suite green at `21b00c3`.

Notes:
- All 8 expected behaviours, all guards (`icons.py`, `actions.py`, `updater.py`, `installer/`, `ui_theme.py`, `CLAUDE.md`, `.forge/**` untouched; recognition logic frozen for 1+ commands), and Gate 1 binding notes 1–6 are satisfied in full (`settings.py`, `listener.py`, `controller.py`, `window.py`, `tray.py`, `README.md`, `tests/test_v38_no_default_commands.py`).
- Runner-owned full-suite rerun (`py -3 -m pytest -q`) passed at `21b00c3` (exit 0, 1259 s); fail-before proved `test_V38_REG_missing_file_loads_zero_commands` and all 13 new tests failed on the pre-fix base (`883961f`) and passed after.
- Minor non-blocking items noted by both auditors (no re-run warranted):
  - On a `--paused` fresh launch where `settings.json` has never been created, `window.start()` deliberately skips `ensure_settings_ready()` so the Tk thread does not create the file, meaning `no_commands` stays `False` until a load happens (`app.py` is outside item scope; normal fresh installs run `start_listener()` on `vcv-start` immediately).
  - Gate 1 note 7(f)'s never-started (`--paused`) branch and repeat-`show()` after switching to Activity are unpinned in `tests/test_v38_no_default_commands.py`, though both behaviours are directly verified by inspection (`_want_listening = False` on `__init__`; `window.show()` checks `no_commands` unconditionally on every call).
- Architect doc follow-up: update `CLAUDE.md:17` where it still says `last command undeletable` (and mention the 0-command fresh-install empty state / deletable last command).
