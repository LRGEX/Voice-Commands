## Q1 — Does it fix the item completely?

Claim: fresh install → `commands: []`; empty list valid on every path; 0 commands is a normal paused state; last command deletable with Undo restart → **PASS**.

- Default removed: `settings.py:63` (`default_factory=list`), missing file still creates the file via `load()` (`settings.py:427-437`). Fail-before run confirms pre-fix `settings.load` returned the shipped `discord clip that` (04-failbefore, before exit 1 → after exit 0).
- Empty list valid: `settings.py:471` (load no longer falls back) and `settings.py:543-545` (validation only rejects non-lists). Export/import route goes through `_settings_problem` → `save`, so `[]` exports and re-imports.
- Listener: `listener.py:382-386` returns `stopped` (never the "no enabled command" error) for a 0-length list; `>=1 all disabled` still takes the v3-19 error path (`listener.py:390-396`), matching Gate 1 note 1.
- Controller: `no_commands` excludes broken files (`controller.py:303-313`); `_start_locked` resets to paused without loading the model (`controller.py:476-491`); `toggle()` is a no-op at 0 commands and does not flip intent (`controller.py:624-633`); 0→1 auto-start is gated on `_want_listening` (`controller.py:1305-1313`); `1→0` stops only and never re-arms the poll (`controller.py:1293-1303`, final guard at `:1349-1351`). Delete-last-while-listening returns `ok=True`, Undo restarts only if intent was on.
- Window: opens Commands before the paint pass (`window.py:1027-1030`), empty-state card + Add (`:2393-2430`), header/switch copy (`:5474-5483`, `:5418-5424`), Activity link (`:5976-5978`, `_render_last_start`), last-command delete guard removed (`:4267-4300`), `version is None` proxies for theme/sound/pause (`:6458-6584`). Tray Listening item disabled (`tray.py:148`). README matches point 8 (`README.md:6,42`).

**Test commands / results (run here, read-only):**
- `py -3 -m pytest -q tests/test_v38_no_default_commands.py` → **13 passed** (11.97 s)
- `… tests/test_settings.py test_listener.py test_tray.py test_self_test.py` → **64 passed, 1 skipped**
- `… test_suite_hygiene.py test_packaging.py` → **3 passed**
- Controller/window/editor/tray/activity/aliases/import-export/v36 group → **142 passed** (248 s)
- All remaining files except `test_installer.py` (PyInstaller build) → **449 passed** (720 s)
- Fail-before (04): before exit 1 on `V38_REG` with the exact pre-fix default present; after exit 0 — genuine fail for THIS defect.

**Test-quality note:** new tests are level A for settings, B for controller/window/tray and fail pre-fix with named `pytest.fail`/assertions, not load errors. Fakes used (`FakeHotkey`, listener factory) validate the controller's own seam. Weakening avoided; `test_mic_auto_reconnect` now uses a switched-off command, preserving the v3-19 rule. Only the subprocess self-test is level C and it is genuinely the CLI path.

## Q2 — Anything introduced?

No blocker/major.
- **minor (coverage gap):** Gate 1 note 7(f) explicitly asks for a *`--paused` / never-started* 0-command controller pin; `test_V38_first_command_autostarts_unless_the_user_paused` only covers started-then-paused (`tests/test_v38_no_default_commands.py:245-273`). Behaviour is correct (`_want_listening` stays False), but the named case is unpinned.
- **minor (coverage gap):** item 4 says Commands on *every* show while 0; only one `show()` is pinned (`:276-318`), and switching to Activity then re-showing is untested.
- **minor (test level):** `test_V38_self_test_reports_ok_without_commands` (`:451`) is a full-CLI level-C test; no `E2E because` line. Note the project uses no such line anywhere, so this is process-only.
- **minor (race, not covered by the test):** `window.start()` loads settings only if the file already exists (`window.py:912-926`); on a truly fresh install the file is created by the worker `start_listener` (`app.py:158`). If the first `show()` ran before that, `no_commands` is False and the first open can land on Activity, not Commands. `test_V38_window…` masks it by calling `ensure_settings_ready()` first (`:284`). Evidence that would settle it: a test with an absent settings path + a delayed `start_listener`, asserting `current_tab == COMMANDS_TAB` on the first show.
- **minor (scope creep):** `tests/test_v36_undo_duplicate.py` fixture gains redundant `min_confidence`/`cooldown_sec` fields; behaviour unchanged.
- Observed but correct: `CLAUDE.md:17` still says "last command undeletable" — the item forbids touching `CLAUDE.md`, so no finding, but the Architect should refresh that line.
- No protection violations: `icons.py`, `actions.py`, `ui_theme.py`, `.forge/**` untouched; no real APPDATA/mic/key access in tests; working tree clean apart from runner bookkeeping.

## LESSONS PROPOSED
- Are there level-C subprocess/CLI tests in a project with no `E2E because` convention? State that exception explicitly in the packet rather than leaving the auditor to adjudicate it per item.

VERDICT: ACCEPT
