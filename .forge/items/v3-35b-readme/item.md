ITEM: v3-35b-readme — a public README.md for the GitHub repo, the target of the in-app Help link (About › Help › "Open on GitHub", https://github.com/LRGEX/Voice-Commands#readme)
TIER: 0
KIND: docs
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, Impeccable F27 help); README gap measured by the v3-35 investigator
SYMPTOM: The repo has never had a README (`git log --all --diff-filter=A -- "README*"` is empty, measured in v3-35). Since
  v3-35 the app's About › Help row links to the repo's #readme, and the public GitHub Releases page is where new users
  arrive. Both show no explanation of what the app does, how to install it or how to fix a missed command.
EXPECTED: one new file `README.md` at the repo root, plain English, short sentences, for PC gamers (users = both the
  developer and the public, PRODUCT.md). Facts ONLY from the repo (CLAUDE.md "Files", BUILD.md, PRODUCT.md, the app's own
  UI copy in window.py); invent nothing (no screenshots, testimonials, download counts, game support claims). Sections:
  1. What it is (offline voice trigger: a spoken phrase fires a hotkey / media key / typed text / app launch / URL; the
     default "discord clip that" -> Alt+C, Discord's clip shortcut).
  2. Install / update / uninstall (the VoiceCommandsSetup-<version>.exe from GitHub Releases; per-user install, Start
     menu "Voice Commands"; in-app Settings › Updates; Apps & features to uninstall; settings kept in
     %APPDATA%\VoiceCommands\settings.json).
  3. Your first command (Commands tab › Add command, phrase of two or more English words, choose the action, More
     options, Test voice / Run action, the ON/OFF switch, Listening switch, tray).
  4. How recognition works (Vosk small English model, fully offline; the recognizer knows ONLY your phrases, so other
     speech in any language cannot trigger; per-command confidence threshold and cooldown; aliases; only-in-apps filter;
     repeat after silence).
  5. Settings (microphone, start with Windows, sound on trigger, appearance, global pause hotkey via Windows
     RegisterHotKey — no keyboard hook, backup export/import, updates).
  6. Troubleshooting (mic not moving; "Low confidence" in Recent and how to adjust; command ignored because of the app
     filter; the window does not open -> start it again from the Start menu; errors in %APPDATA%\VoiceCommands\error.log).
  7. Privacy (nothing leaves the PC except the GitHub update check; no audio stored).
  8. Building from source: one short paragraph pointing to BUILD.md. License line only if a LICENSE file exists.
  Keep it under ~180 lines. Use the app's exact UI labels as they are in window.py at this commit.
SCOPE: README.md (new) only. Do NOT touch any code, tests, CLAUDE.md, BUILD.md, or .forge/**.
