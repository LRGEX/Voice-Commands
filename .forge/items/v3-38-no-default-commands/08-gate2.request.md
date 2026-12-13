# Gate 2 request — item v3-38-no-default-commands (2026-12-13T00:08:01.726Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

## Q1 — Does it fix the item?

| Claim | Result | Evidence |
|---|---|---|
| Fresh install writes `commands: []` | PASS | `settings.py:62` (`default_factory=list`), `settings.py:471-476` (no fallback); `default_commands` import removed from settings.py (grep: only `listener.py:218/351` + the new test's docstring) |
| Empty list valid for save/export/import | PASS | `settings.py:543-546` (`must be a list of commands` = the only remaining rule); export route uses the same `_settings_problem` |
| All-unusable file keeps its own errors, no silent default | PASS | `settings.py:459-475`; test `test_V38_all_broken_entries_report_errors_without_default` |
| 0 commands = normal paused state, no listener/model/mic, no STATE_ERROR stick | PASS | `controller.py:302-313` (`no_commands`), `:480-495` (`_start_locked` reset + early `return False` before `_load_model`), `:300`/`:330` status text |
| Toggle/global hotkey at 0 = safe no-op, intent unchanged, no sound | PASS | `controller.py:629-635`; `_on_global_hotkey` (`:651-657`) sees `now == was` → no cue |
| Intent tracking, fresh-install auto-start only once | PASS | `:198` init, `:420-422` start, `:580` stop, `:1301-1313` auto-start gate (`_want_listening` + `any(enabled)`), `had_commands` captured before overwrite `:1285-1288` |
| `>=1 -> 0` apply: stop only, no RESTART_MESSAGE, no re-armed reconnect | PASS | `:1293-1304`, re-arm guarded by `new_settings.commands` at `:1349-1352` (gate note 2 honoured) |
| Delete-last allowed, Undo restores, restarts only if it was on | PASS | `DELETE_LAST_REASON` gone from window.py (grep: only the new test's docstring); `window.py:4270`, `:4298-4302`; test `test_V38_last_command_can_be_deleted_and_undo_restarts` (both directions) |
| Window/Activity/tray 0-command UI | PASS | `window.py:1028-1032` (show), `:2393-2417` (empty card), `:4268-4269` (header), `:5418-5425` (switch + hint), `:5436-5449` (last-start hidden, link shown), `:5976` (Activity copy), `tray.py:148-150`; all three `not state["commands"]` proxies replaced by `state["version"] is None` (`:6458, :6495, :6584`) |
| `--self-test` OK with 0 commands | PASS | `self_test.py:84-90` unchanged; `KaldiRecognizer(model, 16000, '["[unk]"]')` succeeds with the REAL model; test asserts exit 0 + `OK grammar` + `RESULT: ok` |
| README point 8 only | PASS | diff = 2 hunks: intro "starts with no commands", phrase moved into step 4 as an EXAMPLE |

**Tests I ran (all green, the whole suite file-by-file):** `tests/test_v38_no_default_commands.py` 13 passed; settings/commands_*/controller/tray/aliases/import_export/multi_command/suite_hygiene 129 passed; window/activity/app/autostart/v36_undo/mic_auto_reconnect 91; window_*_/mic_picker/logo_mark/silence_refire 102; actions_core/app_filter*/commands_recorder/commands_v33_ui/model_path_reuse/quit/self_update*/settings_tab/sound/ui_shell/v241/v33/v34/v36_* 207; actions_ui/hotkey_recorder_keys/installer/listener/lock/model_path/packaging/pause_hotkey*/self_test/smooth_meter/v37_voice_test 132 passed, 2 skipped. **Total 674 passed, 2 skipped.**

**Test quality:** fail-before (`04-failbefore.result.md`) is a real pre-fix failure on the real `settings.load` path; NEW-TESTS-CMD at `883961f` shows all 13 new tests failing for this defect (missing-name via `require()/window_constant()` is the L18-sanctioned mode for a new file), and the README pin fails on the pre-fix doc (RL9). No accept-anything fake; `FakeHotkey` only replaces `RegisterHotKey` (the conftest guard still runs and is untouched). Levels: level A for settings, level B for controller/UI with the REAL `AppController`/`StatusWindow` on `shared_root`; no level-C file. New file needs no `MAPPED_ROOT_MODULES` entry (it does not construct a Tk root; `test_suite_hygiene.py` passes).

## Q2 — Findings

**blocker/major:** none.

**minor**
1. Fresh install / `--paused` first paint: `window.show()` gates the Commands switch on `snapshot()["no_commands"]`, which is False while `controller.settings is None` (`controller.py:306-312`), and `window.start()` only loads when the file already exists (`window.py:924-926`). On a `--paused` fresh launch (nobody calls `start_listener`), the window can open on Activity with the switch enabled, header "Paused" and a "Start listening" button until a load happens; the header/switch self-correct on the next drain, but the initial tab stays Activity (the "Add your first command" link is still there). The new test hides this by calling `ensure_settings_ready()` before `show()`. No error state, no listener, no mic.
2. `Listener(commands=None)` still falls back to the shipped default (`listener.py:351`), and `test_multi_command.py` now pins it. Latent only — the app never builds a Listener with `None` any more.
3. `_start_locked`'s 0-command early return (`controller.py:480-495`) skips the `warnings/last_trigger/level/mic_warning` reset the normal path does; harmless (no run starts) but inconsistent.
4. `FakeHotkey` is copy-pasted in three test modules (`test_v38…:96`, `test_hotkey_recorder_keys.py:38`, `test_pause_hotkey.py:39`) instead of one shared helper.

Nothing outside scope was touched: `icons.py`, `actions.py`, `updater.py`, `installer/`, `ui_theme.py`, `CLAUDE.md`, `.forge/**` are absent from the diff (`git diff --stat` = README, controller, listener, settings, tray, window + tests). No new dependency, no destructive git/file operation, no protection violation. Guaranteed-decoding/one-listener/no-Tk-wait rules untouched; `test_multi_command.py`, `test_mic_auto_reconnect.py` v3-19 case and `test_commands_cards.py`/`test_commands_editor.py` edits all stay within "tests pinning the shipped default / non-empty rule / DELETE_LAST_REASON".

## LESSONS PROPOSED
- A "0 items" UI state reached from a config object must not be gated on that object being LOADED: `no_commands` is False while `settings is None`, so `--paused` first paint skips the Commands tab (`window.py:1028`, `controller.py:306`). Test the not-yet-loaded controller, not just the loaded one.
- Replacing a `not state["commands"]` "not loaded" proxy with `state["version"] is None` is only safe where a broken file is filtered earlier (`window.py:6455`); grep every such proxy in the same change.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 21b00c3

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 1259160 ms)

## Item

ITEM: v3-38-no-default-commands — a fresh install starts with 0 commands and guides the user to add one; 0 commands is a normal state, not an error; the last command may be deleted
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user 2026-12-12, ledger I67 ("it should be shipped with no default commands"; answers: guide to add, allow deleting the last command; "Approve" after the restart)
SYMPTOM (Architect, measured at 3b353b2):
1. A fresh install writes the shipped default command "discord clip that" -> Alt+C: `settings.Settings.commands`
   default_factory = `listener.default_commands()` (settings.py:63, listener.py:218-220).
2. A settings file with an empty command list loads as the DEFAULT with an error "commands: no usable command left, using
   the default" (settings.py:470-472), and validation rejects an empty list: "commands: must be a non-empty list of
   commands" (settings.py:545) — so 0 commands can never be saved, imported or exported.
3. The window forbids deleting the last command (`DELETE_LAST_REASON = "Keep at least one command"`, window.py:153).
4. The listener treats 0 enabled commands as a permanent error "no enabled command: enable at least one …"
   (listener.py ~389): with 0 commands the app would show an error state.
EXPECTED:
1. Fresh install (no settings.json): the app writes settings with `commands: []`. `default_commands()` is no longer the
   Settings default for NEW files. EXISTING settings.json files load exactly as today and keep their commands; a file
   whose list is EMPTY loads as 0 commands with NO error (an empty list is valid). A file whose commands are all
   unusable (validation errors) still reports those errors; whether it then holds 0 commands or the old default is the
   investigator's call, stated in the packet (prefer 0 commands + the error, no silent default).
2. `commands: []` is valid for save, export and import (settings.py validation); every other rule unchanged.
3. 0 commands is a NORMAL state: the controller does not start a listener (never the "no enabled command" error, never
   opens the mic), state = paused-like "no commands"; header title "No commands yet", subtitle "Add a command to start";
   the master Listening switch is disabled with the hint "Add a command first"; tray icon grey (paused) with tooltip
   "No commands yet"; the global pause hotkey does nothing harmful (stays off / no listener).
4. Window: with 0 commands the window opens on the COMMANDS tab (first open and every show while 0), showing an empty
   state card "No commands yet" + one line "Say a short phrase, and the app presses the key you choose." + a primary
   "Add command" button (same path as the header "Add command"). Activity's empty state says "No commands yet." with a
   link "Add your first command" to that tab. A Test voice / Run action needs a command, so nothing to change there.
5. Deleting the LAST command is allowed (remove DELETE_LAST_REASON and its guard): after the save, 0 commands -> the
   listener stops, the state of point 3 shows, and v3-36's 8 s Undo restores it (Undo then restarts Listening only if it
   was on before the delete).
6. Adding the first command from the empty state: on Save, Listening becomes AVAILABLE; it turns ON only if the user
   had it on before (fresh install: turn it on automatically after the first Save, because the user has never paused it —
   state this rule in the packet and pin it).
7. Self-test (`--self-test`): a settings file with 0 commands reports OK (grammar line "0 phrase(s) + [unk]" or
   "no commands yet"), not FAIL.
8. README.md: "discord clip that" is no longer described as a shipped default; it becomes an EXAMPLE in "Your first
   command" ("for example: say 'discord clip that' -> Alt+C, Discord's clip shortcut"); the intro says the app starts
   with no commands. No other README change.
GUARDS: recognition logic frozen for 1+ commands (grammar, exact match, confidence, cooldown, aliases, app filter, silence
  re-fire, voice test); never two listeners; the Tk thread never waits; no change to icons.py's mark/tray drawing or the
  V -> bars animation (user I66) — the grey tray icon is the existing paused icon; v3-31..v3-37 behaviour unchanged for
  1+ commands; tests use the REAL Vosk model and test settings paths only (conftest guards), never the user's
  %APPDATA% file; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: settings.py, listener.py (only the default/0-command entry points; recognition untouched), controller.py,
  window.py, tray.py (tooltip/state for 0 commands), self_test.py, README.md (point 8), tests/test_v38_no_default_commands.py
  (new). Existing tests only where they pin the shipped default command, the non-empty rule or DELETE_LAST_REASON — and
  existing tests that RELY on the default command must create their command explicitly. Do NOT touch icons.py, actions.py,
  updater.py, installer/, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-38-no-default-commands/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
