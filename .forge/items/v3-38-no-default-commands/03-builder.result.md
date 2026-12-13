## What changed

- **`settings.py`** — `Settings.commands` now defaults to `[]` (a fresh file is written with `commands: []`); `load()` no longer turns an empty/all-broken list into the shipped default (per-entry errors are kept, 0 commands remains); `_settings_problem` accepts an empty list, so save/export/import of 0 commands works. The `default_commands` re-export was dropped.
- **`controller.py`** — new `no_commands` property (healthy file, empty list) + `snapshot()["no_commands"]`; `status_text` = "No commands yet"; `_start_locked` returns before any model load/listener for 0 commands and clears a stuck error; `toggle()` is a safe no-op at 0 commands; `_want_listening` records intent so `apply_settings` stops cleanly on >=1 → 0 (no reconnect re-arm) and auto-starts the first command only on a fresh install, never after a pause.
- **`listener.py`** — `run()` reports `stopped` (not the "no enabled command" error) for 0 commands, before the model load.
- **`window.py`** — Commands empty-state card ("No commands yet" + "Say a short phrase…" + primary Add command), header title/subtitle, disabled switch with "Add a command first", Activity "No commands yet." + "Add your first command", `show()` selects Commands, last command deletable (Undo intact), theme/sound/pause saves keyed on `state["version"]` instead of an empty list.
- **`tray.py`** — Listening menu item disabled at 0 commands (grey paused icon unchanged).
- **`README.md`** — starts with no commands; "discord clip that" → Alt+C is now an example in "Your first command".
- **Tests** — new `tests/test_v38_no_default_commands.py` (13 cases); existing tests that pinned the shipped default / non-empty rule / last-one guard updated, and tests that relied on the default command now create it explicitly.

## Test radius

- `py -3 -m pytest -q tests/test_v38_no_default_commands.py` → **13 passed**
- Regression only: `py -3 -m pytest -q tests/test_v38_no_default_commands.py -k V38_REG` → **1 passed**
- settings/aliases/cards/editor/import-export/multi/tray → **116 passed**
- controller/tray/cards/editor → **44 passed** (after explicit fixtures)
- window/activity/ui_shell/polish/responsiveness/loop → **80 passed**
- app/self_test/settings_tab/ui_shell/hygiene → **27 passed, 1 skipped**
- pause-hotkey/cue/UI + v3.6 suites → **81 passed**
- actions/app-filter/autostart/recorder/v3.3 UI/listener/logo/mic/model/silence/sound → **231 passed**
- recorder/installer/lock/packaging/quit/self-update/smooth/v2.41/v3.3/v3.4/v3.7/window extras → **144 passed, 1 skipped**
- No typecheck exists in this project. No pre-existing reds encountered.

## LESSONS PROPOSED

- Removing a shipped default exposes every test that silently relied on it: any test building an `AppController` from a non-existent settings path must write its command first (11 modules here), so a defaults change should start by grepping `make_controller(<missing path>)`.
- `show()` cannot know `no_commands` before the window's own `start()` load (L71 forbids loading settings on the Tk thread), so the first `--paused` show on a never-created file still opens Activity: the Commands-tab rule is guaranteed only after a load (app.py's startup `start_listener()` covers the normal path).

REGRESSION: V38_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_v38_no_default_commands.py -k V38_REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_v38_no_default_commands.py
DONE 21b00c3
