```
ITEM / TIER
v3-35b-readme — TEIR 0, KIND docs (new root README.md, nothing else).

SYMPTOM            measured, reproduced:
  $ ls | grep -i readme        -> empty
  $ git log --all --diff-filter=A --oneline -- "README*"  -> empty (0 lines, HEAD 6e0d30b)
  $ ls | grep -i licen         -> empty (no LICENSE file -> no license line)
  The Help link exists and resolves to nothing: window.py:401 HELP_URL = "...Voice-Commands#readme"; window.py:6007 opens it.

ROOT CAUSE         MEASURED: the repo has never had a README; nothing pins one either
  - `grep -rn README tests/ *.py .github/` -> only window.py comments (397, 540, 1751, 6000)
    and an unrelated temp-repo fixture (tests/test_model_path.py:39-40). So a docs-only change
    needs no code/test edits and cannot turn any suite red.
  - Docs item, so no fail-before assertion is possible (KIND: docs, see REGRESSION).

  Facts the builder needs (all MEASURED here, so the packet is self-sufficient):
  * Defaults: listener.py:58-61 PHRASE "discord clip that", HOTKEY "alt+c", MIN_CONFIDENCE 0.90,
    COOLDOWN_SEC 3; first-run command at listener.py:216. version.py VERSION = "2.4.1" (do not pin a number in prose).
  * Paths: settings+log in %APPDATA%\VoiceCommands (settings.json, error_log.py:26,40); install per-user
    {localappdata}\Programs\VoiceCommands (installer/VoiceCommands.iss:112), Start-menu group
    "Voice Commands" (:113,145), Apps & features name "Voice Commands" (:125), no admin (:9).
    Artifact "VoiceCommandsSetup-<version>.exe" (build_installer.py:72, .iss:97); uninstall asks
    "Also delete your settings?" default No, silent keeps them (BUILD.md "Uninstall").
  * Update: Settings > Updates, "Check for updates" (window.py:420), startup + every 6 h
    (controller.py:63), setup from GitHub Releases with SHA-256 check (updater.py:42).
  * Privacy nuance (fixes item #7): the app's own only outbound request is that GitHub release check
    (network imports exist only in updater.py; actions.py/window.py use webbrowser + urllib.parse for
    user-clicked links). Say: nothing leaves the PC except the update check; no audio is stored
    (no audio write in listener.py).
  * Pause hotkey = Win32 RegisterHotKey, no keyboard hook (global_hotkey.py:2-15).
  * Exact UI labels (window.py): tabs Activity/Commands/Settings (:141,142,147); "Your commands" (:143),
    lead "Only these phrases are recognised. Any other speech, in any language, is ignored." (:145-146);
    "Add command" (:157), "More options" (:161), "Test" (:248, used :2422, runs the action once :3246),
    action labels Hotkey / Media key / Type text / Launch app / Open URL (:229-233), "Action type" (:240),
    "Only in apps" (:183), "Pick running app" (:184), "Aliases (optional)" (:189),
    "Fire again after silence" (:195), "Silence delay (s)" (:196),
    phrase help "Two or more English words. …" (:170-171); header "Listening"/"Paused"/
    "Microphone problem" (:257-259), Listening switch (:264); Settings rows "Start with Windows" (:523),
    "Sound on trigger" (:389), "Appearance" (:392), "Pause hotkey" (:446), "Export…"/"Import…" (:527-528),
    "Check for updates" (:420), "Show in folder"; About "Help" / "How it works and FAQ" / "Open on GitHub"
    (:398-401). Card titles are drawn UPPERCASE literals ("MICROPHONE" :1224, "RECENT" :1239,
    "LAST TRIGGER" :1171, "GENERAL" :1515, "BACKUP" :1660, "UPDATES" :1696, "ABOUT" :1735) — quote
    controls exactly, card names as prose. Recent chip "Low confidence" (:5599), "{percent}% · needs
    {threshold}%" (:484), "Cooldown" (:5597); tray menu "Open window"/"Listening"/
    "Start with Windows"/"Exit" (tray.py:146-153).
  * MEASURED item/code contradiction #1: EXPECTED #3 says "Test voice / Run action"; at this commit the
    button is "Test" (:248) and "Test voice"+"Run action" arrive in v3-37 (ledger v3.6 roadmap row).
  * MEASURED item/code contradiction #2: EXPECTED #6 advice is correct and works since v3-30 —
    a second start signals show_request and the running window opens (app.py:73-81).
  * App filter is SILENT on mismatch: listener.py:530 emits ignored(reason="wrong-app"),
    controller.py:1572-1575 keeps it out of Recent — the README must not promise a message.

INVESTIGATOR AGREEMENT   single investigator

PLAN + TEST RADIUS
1. Create `README.md` at the repo root only (the anchor #readme only resolves for a root README).
2. Sections 1-8 as the item lists, ≤180 lines, short sentences, plain PC-gamer English; numbers/
   names exactly as measured above (VoiceCommandsSetup-<version>.exe, %APPDATA%\VoiceCommands\…,
   per-user install, Start menu "Voice Commands", Windows 10/11 from PRODUCT.md).
3. Section 3: add one command via "Add command" (phrase = two or more English words, :170), pick the
   action type, open "More options", press "Test" to run the action once, then the card ON/OFF switch
   and the header "Listening" switch; mention the tray icon (green listening / grey paused / red error,
   PRODUCT.md/logos) without promising icons beyond the app.
4. Section 4/5: recognition = Vosk small English model offline, grammar = your phrases + [unk],
   per-command confidence (default 90%) and cooldown (3 s), aliases, "Only in apps", silence re-fire;
   Settings = mic, "Start with Windows", "Sound on trigger", "Appearance", "Pause hotkey"
   (RegisterHotKey, no keyboard hook), Backup Export…/Import…, Updates.
5. Troubleshooting: meter off while paused (MIC_HELP_PAUSED, :487), "Low confidence" row + lower the
   per-command threshold, app filter mismatch is silent (check the "Only in …" badge), window hidden ->
   click the tray icon or start it again from the Start menu (works: app.py:73-81), errors in
   %APPDATA%\VoiceCommands\error.log. Build section: one paragraph -> BUILD.md (`py -3 build_exe.py`,
   `py -3 build_installer.py`). NO license line (no LICENSE file).
REGRESSION: NO test file (KIND: docs; only .md paths are allowed). Verification = the END of the
   builder's result quotes `git diff --name-status -M` showing exactly `A	README.md` and nothing else.
   No suite needs to run; no test reads README.md (measured above). Optional self-check the builder may
   paste: `git status --porcelain` lists only `?? README.md` (plus the runner's own .forge paths).

ALTERNATIVES CONSIDERED
- Put the guide into the GitHub Release notes / a wiki instead: rejected — the in-app Help link
  hard-codes `#readme` (window.py:401) and release notes are per-version, so neither is the page a
  new user lands on.
- Split into README.md + docs/FAQ.md: rejected — the budget is ~180 lines and one file keeps the
  Help link honest; a second doc adds a link to maintain for no reader benefit.
- Use the item's "Test voice / Run action" wording: rejected — that label does not exist until
  v3-37 (measured above); it would be false at this commit.

RISK / BLAST RADIUS
Docs-only: no code, test, CLAUDE.md, BUILD.md or .forge/** file changes, so no behaviour can change and
no suite can redden. What must NOT change: UI labels or behaviour in window.py (the README copies them,
never the reverse), the version number, and any invented claim (no screenshots, testimonials, download
counts, game-support or anti-cheat guarantees beyond "no keyboard hook, no injection" from PRODUCT.md).
Keep ≤180 lines and keep every path/number exactly as measured.

QUESTION FOR ARCHITECT
v3-37 (Test voice + Run action) ships AFTER this README, so a literal "Test (voice test)" sentence goes
stale within a week — is neutral wording ("the Test button runs the action once; a spoken Test arrives
in the next update" is NOT wanted) acceptable, i.e. describe the button as "Test" only, with v3-37 free
to update that line in its own item?

## LESSONS PROPOSED
- A docs item that names UI copy must be checked against window.py AT ITS COMMIT: v3-35b's EXPECTED
  cites "Test voice / Run action", which is v3-37's label; window.py:248 TEST_BUTTON = "Test" today.
- Card titles in window.py are drawn UPPERCASE literals (`_card_label(parent, "RECENT")`, :1171-1735);
  the row/control labels below them are the exact mixed-case strings a README may quote.
```
