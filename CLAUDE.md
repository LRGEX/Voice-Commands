# Discord Clip Voice Trigger — handoff

## What this is
An offline voice trigger: saying **"discord clip that"** presses **Alt+C**, Discord's clip shortcut (saves the last ~30 s of gameplay). It replaced VoiceAttack, which kept false-triggering on Arabic speech.

- Engine: **Vosk** with `vosk-model-small-en-us-0.15` (in this folder), offline, ~40 MB.
- Accuracy trick: the recognizer grammar is only `["discord clip that", "[unk]"]`, so any other speech (including Arabic) becomes `[unk]` and is ignored. There's also a confidence cutoff of 0.90 and a 3 s cooldown.
- Status: tested by the user and it works "flawlessly". Don't change the recognition logic unless he asks. He approved one change: multiple phrases → hotkeys (roadmap v0.3).

## Files
- `listener.py`: the listener (recognition loop). Settings at the top: PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC, MODEL_PATH, MIC_DEVICE. Runs on a worker thread, reports events on a `queue.Queue`, stops via a `threading.Event`.
  Grammar = every active command phrase + `[unk]`; a result fires only when its text EQUALS a phrase exactly; confidence and cooldown are per command; events carry the hotkey. At start a vocabulary check (`Model.vosk_model_find_word`, -1 = unknown) leaves out any phrase with an unknown word and emits a `warning`. `Command` lives here; settings.py re-exports it.
- `mic_device` in settings: `null` (Windows default), a device NAME (what the picker saves; `listener.resolve_input_device` turns it into an MME index at every listener start, missing → default + warning), or a legacy int index.
- `settings.py`: the voice commands (phrase → hotkey, confidence, cooldown) plus mic and model, stored in `%APPDATA%\VoiceCommands\settings.json`. `listener.py`'s top constants are only the defaults. A broken file is never overwritten; errors print at startup.
- `discord_clip_voice.py`: thin console wrapper (debug only): runs `listener.py` on a thread and prints its events. Run `py -3 discord_clip_voice.py`.
- `app.py`: the tray app entry (`py -3 app.py [--paused] [--show]`); its main thread runs Tk's `mainloop()`. `controller.py` owns the listener thread and state; `tray.py` is the pystray icon (green listening / grey paused / red error, tooltip with the last trigger; menu: status, Listening, Open window (default, left click), Exit; callbacks only queue requests).
- `window.py`: CustomTkinter window (main thread only): header (status orb, title/subtitle, master Listening switch), three tabs (Activity / Commands / Settings) swapped by a CTkSegmentedButton, footer. Design tokens: `ui_theme.py` (from design/ui-v2.html). Logo: `icons.py` (tray, window, exe .ico). Theme dark/light/system saved in settings.json. Activity tab (v2-02): banners (error + Try again, mic fallback, skipped phrase), Last trigger card with keycaps, live mic level meter (listener `level` events, stdlib RMS, ≤ 10/s; ~2/s with the real mic's 0.5 s blocks), Recent rows with chips + Clear. Commands tab (v2-03): cards with keycaps, inline editor (add at top, edit in place), hotkey RECORDER (window-only Tk key events, no global hook; "Type it instead" fallback), confidence slider, cooldown stepper, inline delete confirm, last command undeletable. (Settings restyled in v2-04.) Status: status dot, Listening switch, last 20 triggers, warnings/errors. Commands: add / edit / delete with live validation (settings rules + vocabulary); Save writes settings.json atomically and restarts the listener. A Microphone section: "Windows default" + the MME input names, Apply (same path as Save; paused stays paused), Refresh (re-reads devices). Close = hide to tray.
- `self_test.py`: `app.py --self-test [--settings PATH] [--report PATH]` (also `VoiceCommands.exe --self-test …`) loads every part once with no window, no mic, no key, no settings write, before the single-instance lock; `--report` is the evidence (a windowed exe has no stdout); any FAIL exits 1.
- `build_exe.py` + `BUILD.md`: one-folder windowed PyInstaller build → `dist\VoiceCommands\VoiceCommands.exe` with the model copied beside it (177 MB, ~30 s). `listener.resolve_model_path()` resolves a relative model path against the exe's folder (frozen) or the source folder — never the cwd. Slow check: `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`.
- The ONE Vosk `Model` loads on a `vcv-model` thread registered in `controller._request_model`; a listener start joins it, the editor only checks its state, so the Tk thread never waits. `controller.py` keeps a 50-entry history and `snapshot()`; the window only reads snapshots.
- `instance_lock.py`: Windows named mutex. `app.py` AND `discord_clip_voice.py` take it, so a second start prints "already running" and exits 0. 
- `model_locator.py`: test support only. Finds the Vosk model from any checkout; a git worktree has no model, so it falls back to the main checkout via `git rev-parse --git-common-dir`. Product code never imports it.
- `tests/`: pytest on the real Vosk model (suite-wide guards in `tests/conftest.py`) with Windows-TTS fixtures (`tests/fixtures/make_fixtures.ps1`). Run `py -3 -m pytest -q`. Tests never send real keys or open the mic.
- `version.py`: `VERSION` (one place; installer + self-test header). `quit_request.py`: `VoiceCommands.exe --quit` asks the running app to exit through its normal Exit path (named event `Local\VoiceCommands.Quit`).
- `installer\VoiceCommands.iss` + `build_installer.py`: `py -3 build_installer.py` → `dist\VoiceCommandsSetup-<version>.exe` (~62 MB, ~45 s; ISCC at `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe`). Per-user install to `%LOCALAPPDATA%\Programs\VoiceCommands`, Start-menu shortcut, Apps & features entry; setup and uninstall run `--quit` first; uninstall removes only the Run value `VoiceCommands` and asks about settings (default keep; silent keeps).
- `autostart.py`: "Start with Windows" = the HKCU Run value `VoiceCommands` → the RUNNING exe's quoted path (switch in the tray menu and the window's Commands tab; disabled from source). At start the frozen app moves an old `DiscordClipVoice.vbs` that mentions `Start.bat` out of the Startup folder into that Run value. All .bat files were removed in v1-03.
- INSTALLED APP (2026-12-05, by the Architect): `%LOCALAPPDATA%\Programs\VoiceCommands\VoiceCommands.exe` (copy of `dist\VoiceCommands`, model beside it), Start-menu shortcut "Voice Commands", Run value enabled. Update = build, Exit the app, `robocopy dist\VoiceCommands <install> /MIR`, start the exe.
- Never run two listeners at once. The single-instance mutex blocks a second app instance.

## How the user wants you to work
- Do the work yourself; don't hand him steps.
- Before each action, say very briefly what you're about to do and ask permission.
- Keep replies short. Push back if something's a bad idea.

## Pending tasks
- None open. Done 2026-12-05: VoiceAttack 2.2.0.0 uninstalled (winget) and its orphan Run value `VoiceAttack2` removed; Microsoft Server Speech Platform Runtime (x64) + TELE en-US language uninstalled (msiexec, user-approved); resource check; windowless app (VoiceCommands.exe).
