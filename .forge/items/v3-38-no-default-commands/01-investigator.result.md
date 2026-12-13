```
ITEM / TIER
v3-38-no-default-commands — Tier 2, KIND code, risk high.

SYMPTOM — all four confirmed, reproduced at 883961f (scratch script in %TEMP%, repo untouched)
- `py -3` (temp script, settings.load on a missing path): the fresh file is written with
  `"commands": [{"phrase": "discord clip that", ...}]`; `cfg.commands = ['discord clip that']`.
- same script, file `{"commands": []}`: `commands = ['discord clip that']`,
  `errors = ['commands: no usable command left, using the default']`.
- `settings._settings_problem(Settings(commands=[]))` -> `['commands: must be a non-empty list of commands']`;
  `export_settings(...)` raises it.
- all-unusable file -> `['commands[0]: phrase must be at least two words', 'commands: no usable command left, using the default']`, commands = default.
- `listener.Listener(commands=[]).run()` -> `[{'type':'error','message':'no enabled command: enable at least one command to listen'}, {'type':'stopped'}]`.
- real `AppController(settings_path=<empty-list file>, listener_factory=recorder)`: `start_listener() -> True`, and the factory was built with `['discord clip that']` (the fallback), i.e. today a 0-command run is only masked by the settings fallback.
- real `StatusWindow` on an empty-list file: `current_tab = Activity`, header `Paused / Paused · 1 command · Windows default`, `listening_switch state = normal`, `delete_reason_label = ''`, `add_button state = disabled`; a single-command file: `delete_command_clicked(0)` leaves `pending_delete = None`, `delete_reason_label = 'Keep at least one command'`; `confirm_delete_clicked()` with `pending_delete=0` leaves 1 command.
- README.md:6: "The default command is **"discord clip that"** and it presses **Alt+C** …".

ROOT CAUSE — five independent shapers of "a command always exists"
1. settings.py:63 `commands: list[Command] = field(default_factory=default_commands)` + load()'s missing-file
   branch (settings.py:430-436) saves `Settings()`, so the shipped command is written into every new file. MEASURED.
2. settings.py:470-473 `if not commands: errors.append("commands: no usable command left, using the
   default"); commands = default_commands()` — an EMPTY list and an ALL-BROKEN list are the same code
   path, so "0 commands" is impossible and an empty list also gains an error. MEASURED.
3. settings.py:543-545 `if not isinstance(commands, (list, tuple)) or not commands: return ["commands:
   must be a non-empty list of commands"]` — blocks export/import of 0 commands. MEASURED.
4. window.py:153 `DELETE_LAST_REASON`, painted at :2352, disabled per card at :2587, plus
   `delete_command_clicked` guard `len(state["commands"]) <= 1` (:4204) and `confirm_delete_clicked`'s
   `if not commands: return  # the list may never become empty` (:4235). MEASURED (above).
5. controller.py `_start_locked` (:434-500) unconditionally loads the model (:462), builds a listener
   (:468) and sets `listening = True` / `state = STATE_LISTENING` (:477-478) for ANY config; only after
   that does listener.py:387-391 report the "no enabled command" error. With 0 commands the app would
   therefore land in STATE_ERROR and open the microphone. MEASURED for the listener half; the
   controller half is MEASURED via the factory recorder (a listener is always built).
Also: README.md:6 states the shipped default. HYPOTHESIS-only note: `window.py:6372/6409/6498` use
`not state["commands"]` as the "settings not loaded" proxy (theme/sound/pause-hotkey saves) — with 0
commands that refuses a legitimate save; not reproduced, code read.

INVESTIGATOR AGREEMENT   "single investigator"

PLAN + TEST RADIUS
1. settings.py: `commands: list[Command] = field(default_factory=list)`; delete the :470-473 fallback
   (an empty list -> 0 commands, NO error; an all-broken list -> the per-entry errors, 0 commands, no
   silent default); `_settings_problem` accepts an empty list (`isinstance(..., (list, tuple))` only);
   module docstring; drop `default_commands` from the listener import.
2. controller.py: `no_commands` property (`self.settings is not None and not self.settings.commands`) +
   `"no_commands"` in snapshot(); `status_text` -> `"No commands yet"` for it (tray tooltip becomes
   "Voice Commands — No commands yet", grey paused image already falls out of `IMAGES.get(..., paused)`);
   `_start_locked`: `if not config.commands:` record settings/errors/commands/sound, no model, no
   listener, no state change, return False; `self._user_paused` set in `toggle()`'s stop branch;
   `apply_settings` auto-starts when `had_commands is False and not _user_paused and
   any(c.enabled for c in new_settings.commands)` (fresh install: on; after a user pause: stays off).
3. listener.py: `if not self.commands:` before the model load in `run()` (events `stopped`) — defence
   only; recognition untouched.
4. window.py: copy constants ("No commands yet" / "Add a command to start" / "Add a command first" /
   "Say a short phrase, and the app presses the key you choose." / "Add your first command"); empty-
   state card in `_render_editor` when `not state["commands"] and not state["errors"]` with one primary
   "Add command" -> `add_command_clicked`; `_render_status` disables the master switch on
   `snapshot["no_commands"]` and swaps `listening_label`; `_render_header` title/subtitle;
   `_render_last_start` disabled; remove DELETE_LAST_REASON and the two delete guards; Activity
   last-card empty copy + link -> `show_commands_tab`; `show()` -> `show_commands_tab()` when
   `snapshot()["no_commands"]` (no settings load on the Tk thread, L71); the three "not loaded" proxies
   (:6372/6409/6498) -> `state["version"] is None`.
5. self_test.py, tray.py: NO change (measured: `KaldiRecognizer(m, 16000, json.dumps(["[unk]"]))` is
   fine, so a 0-command file yields "0 phrase(s) + [unk]" once load() stops erroring). Hard warning for
   the builder: `json.dumps([])` = `"[]"` SEGFAULTS vosk (measured, exit 139) — never build an empty
   grammar list. README.md:6 -> "starts with no commands"; the example moves into "Your first command"
   (README.md:36-41).
REGRESSION: `tests/test_v38_no_default_commands.py` (new), level B (real controller + real window on
`shared_root` via `app_helpers.windows_on`, real model fixture, no real mic/key):
`test_V38_REG_missing_file_loads_zero_commands`, `..._empty_list_is_valid_for_save_export_import`,
`..._broken_entries_report_errors_without_default`, `..._controller_starts_no_listener_and_no_model`,
`..._window_opens_on_commands_tab_with_empty_state` (tab + title/subtitle + switch disabled + label +
card copy + Add path), `..._last_command_can_be_deleted_and_undo_restarts` (on -> restarts, paused ->
stays off), `..._first_command_autostarts_unless_the_user_paused`, `..._self_test_reports_ok_without_
commands` (CLI in a subprocess: `--self-test --settings <0-command file>` exit 0 + grammar OK),
`..._readme_has_no_shipped_default`. Run: `py -3 -m pytest -q tests/test_v38_no_default_commands.py`.
Fail-before safety (L18/L75/RL10): new constants/seams reached with `getattr(...) + require()`, tests
assert BOOLEANS, no new module imported at module level, the grammar case only via the CLI subprocess.
File has no own Tk root -> MAPPED_ROOT_MODULES unchanged (L74 conditional).
Existing tests that must change only where they pin this: tests/test_settings.py:111/178-192/231-245,
tests/test_command_aliases.py:187/203/213/220, tests/test_commands_cards.py:139-157,
tests/test_commands_editor.py:196-211; tests/test_multi_command.py:213 stays true (listener default
vs settings re-export — use `listener.default_commands()` if the re-export is dropped).
Suites that must stay green: the FULL suite (`py -3 -m pytest -q`, the item's TEST-CMD, ~20 min).

ALTERNATIVES CONSIDERED
- New `STATE_NO_COMMANDS` constant instead of a `no_commands` flag on STATE_PAUSED: rejected — every
  pin of `state == STATE_PAUSED` (controller/tray/window, and `_stop_locked`'s state restore) would
  need review, and the tray colour mapping is already grey for paused; the flag keeps one state machine.
- Skip the controller guard and let `listener.run()`'s "no enabled command" become a benign paused
  state: rejected — it still loads the 121 MB model and would need STATE_ERROR repurposed, breaking the
  v3-19 disabled-all error path and tests/test_command_aliases.py:334.

RISK / BLAST RADIUS
Touches settings defaults (every Settings() consumer: self_test, load's broken-file branches, the
window's `_start_apply`) and the header/switch/delete render paths — full suite required. Must NOT
change: recognition for 1+ commands (grammar, confidence, cooldown, aliases, apps filter, silence
re-fire, voice test), one-listener-at-a-time, no new thread / no Tk wait, icons.py marks + animation
(the grey tray icon is the existing paused image), the v3-36 Undo mechanics, the disabled-all
(`>=1` command, all off) error state, and test settings paths / the real %APPDATA% file.

QUESTION FOR ARCHITECT
Does "no commands" cover only a 0-length list, or should ">=1 command, all switched off" also become the
new empty/no-listener state (today it is the v3-19 "no enabled command" error, pinned by
tests/test_command_aliases.py:334 and tests/test_mic_auto_reconnect.py)? The plan assumes 0-length only.

## LESSONS PROPOSED
- `KaldiRecognizer(model, 16000, "[]")` SEGFAULTS the process (exit 139, measured at v3-38); only
  `json.dumps(["[unk]"])` is safe. Any grammar built from a command list needs the `[unk]` token.
- settings.load() is the ONE place that decided "a command always exists" (default_factory + the
  `not commands` fallback); `Settings()`'s default leaks into `--self-test`, the fresh-install file and
  every broken-file branch, so a default list cannot be removed in one place only.
- window.py uses `not state["commands"]` as a proxy for "settings not loaded" (theme/sound/pause save
  guards); a valid 0-command state silently breaks those guards.
```
