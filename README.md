# Voice Commands

Voice Commands is an offline voice trigger for Windows 10 and 11. You say a short phrase and the
app fires the action you chose: a hotkey, a media key, typed text, a launched app or a URL.

The app starts with no commands: you add the ones you want, each with its own phrase and action.

Your voice never leaves the PC. The speech model (Vosk's small English model) is bundled with the
app, and the recognizer is given only your own phrases, so other speech in any language cannot
trigger a command. The app runs in the tray, starts with Windows if you turn that on, and uses no
keyboard hook and no injection into games.

## Install

1. Open the [Releases page](https://github.com/LRGEX/Voice-Commands/releases).
2. Download `VoiceCommandsSetup-<version>.exe`, for example `VoiceCommandsSetup-2.4.1.exe`.
3. Run it. The install is per-user and needs no administrator rights; the app goes to
   `%LOCALAPPDATA%\Programs\VoiceCommands`.
4. Setup adds a **Voice Commands** shortcut to the Start menu and starts the app when it finishes.

## Update

Open **Settings** and press **Check for updates** in the Updates card. The app also checks once at
startup and then every 6 hours. It downloads the new setup from GitHub Releases and, when the
release lists one, verifies its SHA-256 hash before running it.

## Uninstall

Open Windows **Settings › Apps**, find **Voice Commands** and choose Uninstall. Setup asks
**"Also delete your settings?"**; the default answer is **No**, so your commands and settings
stay unless you choose otherwise.

Settings and the error log live in `%APPDATA%\VoiceCommands\`.

## Your first command

1. Click the tray icon to open the window.
2. Open the **Commands** tab. Its lead line says it: only these phrases are recognised, and any
   other speech, in any language, is ignored.
3. Press **Add command**.
4. Type a phrase of two or more English words. Longer, unusual phrases trigger by mistake less
   often. For example: say **"discord clip that"** to press **Alt+C**, Discord's clip shortcut.
   Say it during a game and the clip is saved without leaving the game.
5. Choose the **Action type** — Hotkey, Media key, Type text, Launch app or Open URL — and fill in
   the value below it.
6. Press **Test voice** on the card to say the phrase and see its confidence against the
   command's own threshold: nothing is pressed, and a result below the threshold offers **Lower
   the threshold**. **Run action** runs the action once, after a 3 s countdown so you can switch
   to the game first. Both are on every command card.
7. Press **Save**.
8. The new card has its own switch. Turn it off to keep the command without using it; the card
   then shows **Off**.
9. The header switch says **Listening**. Turn it off to pause all recognition; the header then
   says **Paused**, or **Microphone problem** when the microphone cannot be opened.

The tray icon follows the same state: green while listening, grey while paused, red on an error.
Right-click it for **Open window**, **Listening**, **Start with Windows** and **Exit**. Closing the
window hides it to the tray; it does not stop the app.

## How recognition works

The app listens to the microphone and runs the bundled Vosk small English model, fully offline.
The recognizer is handed a grammar made of your own phrases (plus a token for unknown words), so
anything else you say is not even a candidate.

- **Confidence.** Every command has its own threshold, 90% by default. A hit below it does not
  fire and shows as **Low confidence** in the Recent list of the Activity tab.
- **Cooldown.** A command does not fire twice within its cooldown, 3 seconds by default.
- **Aliases.** Give a command extra phrases and any of them fires it.
- **Only in apps.** Restrict a command to chosen executables; it fires only while one of them is
  the foreground app. Press **Pick running app** to choose one.
- **Fire again after silence.** Fire a command again after a set silence, for repeating actions.

The confidence, cooldown, app list, aliases and silence re-fire all live in **More options** of
the command editor.

## Settings

Everything is in the **Settings** tab:

- **Microphone.** Pick an input device or leave **Windows default**. The meter moves while you
  speak.
- **Start with Windows.** Start the app in the tray after you sign in.
- **Sound on trigger.** A short chime when a command fires; **Play sample** plays it once.
- **Appearance.** Dark, Light or System.
- **Pause hotkey.** A global hotkey that toggles listening without opening the window. It uses
  Windows `RegisterHotKey` and no keyboard hook.
- **Export…** and **Import…** in the Backup card, for a copy of your settings.
- **Check for updates** in the Updates card.

The About card shows the version, the speech model, the settings file (**Show in folder**), and
the **Help** row whose **Open on GitHub** link opens this page.

## Troubleshooting

- **The level meter does not move.** Check the microphone in **Settings**, and make sure the
  header says **Listening** — while paused, the meter cannot move.
- **A command does not fire and Recent shows "Low confidence".** The row shows the score and the
  command's own threshold, for example `72% · needs 90%`. Lower the confidence in **More options**
  if you are being missed; raise it if you trigger by mistake.
- **A command is ignored in one app only.** Check its **Only in apps** list. When the foreground
  app is not in the list, the command is ignored without any message.
- **The window does not open.** Start Voice Commands again from the Start menu; a second start
  asks the running copy to show its window. Or click the tray icon and choose **Open window**.
- **Something broke.** The app writes errors to `%APPDATA%\VoiceCommands\error.log`; **Show in
  folder** in the About card opens that folder.

## Privacy

Nothing leaves your PC except the update check: the app asks GitHub Releases for the latest
version and, when an update is installed, downloads the setup and, when the release lists one,
verifies its SHA-256 hash. No audio is recorded to disk. Commands and settings stay in
`%APPDATA%\VoiceCommands\settings.json`.

## Building from source

You need Python 3.12 and the packages in `requirements.txt`. `py -3 build_exe.py` builds the app
into `dist\VoiceCommands\`, and `py -3 build_installer.py` builds the setup with Inno Setup.
`BUILD.md` has the requirements, the build output, the frozen self-test and the release steps.
