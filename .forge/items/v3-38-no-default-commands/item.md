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
