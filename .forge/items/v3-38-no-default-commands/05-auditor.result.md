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
