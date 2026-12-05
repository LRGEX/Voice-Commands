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
- `discord_clip_voice.py`: thin console wrapper — runs `listener.py` on a thread and prints its events. This is what Start.bat launches.
- `app.py`: the tray app entry (`py -3 app.py [--paused] [--show]`); its main thread runs Tk's `mainloop()`. `controller.py` owns the listener thread and state; `tray.py` is the pystray icon (green listening / grey paused / red error, tooltip with the last trigger; menu: status, Listening, Open window (default, left click), Exit; callbacks only queue requests).
- `window.py`: CustomTkinter window (main thread only), two tabs. Status: status dot, Listening switch, last 20 triggers, warnings/errors. Commands: add / edit / delete with live validation (settings rules + vocabulary); Save writes settings.json atomically and restarts the listener. A Microphone section: "Windows default" + the MME input names, Apply (same path as Save; paused stays paused), Refresh (re-reads devices). Close = hide to tray.
- `self_test.py`: `app.py --self-test [--settings PATH] [--report PATH]` (also `VoiceCommands.exe --self-test …`) loads every part once with no window, no mic, no key, no settings write, before the single-instance lock; `--report` is the evidence (a windowed exe has no stdout); any FAIL exits 1.
- `build_exe.py` + `BUILD.md`: one-folder windowed PyInstaller build → `dist\VoiceCommands\VoiceCommands.exe` with the model copied beside it (177 MB, ~30 s). `listener.resolve_model_path()` resolves a relative model path against the exe's folder (frozen) or the source folder — never the cwd. Slow check: `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`.
- The ONE Vosk `Model` loads on a `vcv-model` thread registered in `controller._request_model`; a listener start joins it, the editor only checks its state, so the Tk thread never waits. `controller.py` keeps a 50-entry history and `snapshot()`; the window only reads snapshots.
- `instance_lock.py`: Windows named mutex. `app.py` AND `discord_clip_voice.py` take it, so a second start prints "already running" and exits 0. A console listener started before 2026-12-04 23:00 does not hold it: restart it before using the tray app.
- `model_locator.py`: test support only. Finds the Vosk model from any checkout; a git worktree has no model, so it falls back to the main checkout via `git rev-parse --git-common-dir`. Product code never imports it.
- `tests/`: pytest on the real Vosk model (suite-wide guards in `tests/conftest.py`) with Windows-TTS fixtures (`tests/fixtures/make_fixtures.ps1`). Run `py -3 -m pytest -q`. Tests never send real keys or open the mic.
- `Start.bat`: finds Python (`py -3`, installs 3.12 via winget if missing), downloads the model if missing, pip-installs the 6 runtime packages (`requirements.txt`), then starts the tray app with no console (`pyw -3 app.py`). A failure writes `start-error.log`; the login run (`Start.bat /hidden`, started by the VBS) also shows one message box and exits without `pause`, while a double-click run still echoes and pauses. `VCV_DRY_RUN=1` prints the commands only (tests).
- `Start-Console.bat`: the old console listener (`discord_clip_voice.py`) for debugging.
- `Enable-Startup.bat` / `Disable-Startup.bat`: add or remove `DiscordClipVoice.vbs` in the user's Startup folder (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup`). That file runs `Start.bat /hidden` with a hidden window (style 0) at login. Rewritten 2026-12-05 after v1-00.
- Never run two listeners at once (e.g. autostart plus a manual Start.bat). Each presses Alt+C, giving double clips.

## How the user wants you to work
- Do the work yourself; don't hand him steps.
- Before each action, say very briefly what you're about to do and ask permission.
- Keep replies short. Push back if something's a bad idea.

## Pending tasks
1. **Uninstall VoiceAttack** (installed at `C:\Program Files\VoiceAttack`, website version not Steam). Try `winget uninstall VoiceAttack` or its uninstaller (`unins000.exe` in that folder, `/SILENT`). Needs admin, so the user approves the UAC prompt.
2. **Uninstall the speech engines that only VoiceAttack used** (the Vosk trigger doesn't need them): "Microsoft Speech Platform - Runtime (Version 11)" (64-bit) and the "Microsoft Speech Platform - Server Runtime Languages (en-US)" / en-US TELE recognizer. Find exact names with `Get-Package *Speech*` or `winget list speech`, then uninstall. Confirm with the user before removing anything not clearly from that pair.
3. **Check resource use** of the running listener (it's a `python`/`py` process): `Get-Process python* | Select Name,Id,CPU,WS`. Expected roughly 150–300 MB RAM and a few % of one core. Report whether it's light enough to leave running while gaming (he plays WoW with Discord open).
4. Optional, only if he wants it: package it as a tray app or windowless (`pythonw`) so no console window stays open.
