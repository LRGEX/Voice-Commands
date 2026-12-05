ITEM: v2-04 Settings tab — the designed Settings tab: Microphone card (device select + refresh + test level meter), General card (Start with Windows, Sound on trigger, Appearance Dark/Light/System), About card (version, speech model, settings file + Open), and the tray menu in the designed order
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings`, `.set`, `.seg`, `.kv` and the tray menu mock `renderTray` (user: "everything approved", ledger I13) + Roadmap v2.4 + I14
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The Settings frame (window.py `_build_settings` ~743) holds the v1-01b microphone section, the Start with Windows
switch and the v2-01 theme control, laid out plainly. The design adds a test meter, "Sound on trigger", an About card,
and orders the tray menu: status line, separator, Open window (default, bold), Listening ✓, Start with Windows ✓,
separator, Exit (tray.py `_menu` ~121 has a different order and no separators).

DESIGN (binding; the HTML is the reference; tokens from `ui_theme.py`):
1. Microphone card ("MICROPHONE"): a device `CTkOptionMenu` (the existing MME list + "Windows default", the saved-but-
   missing "(not connected)" entry, Apply on change through the existing ONE apply path, L18/L32) + a refresh icon
   button (the existing Refresh path); below it the SAME level meter as the Activity tab (v2-02 latest-level read,
   polled only while this tab is visible) and the help "Speak to test. The bar should move; the app listens only for
   your phrases."
2. General card ("GENERAL"), rows with a title + subtitle and a switch/segmented control on the right:
   - "Start with Windows" / "Runs in the tray after you sign in" — the existing autostart switch (disabled from source
     with its reason, v1-03).
   - "Sound on trigger" / "A short click when a command fires" — NEW setting `sound_on_trigger: bool` in settings.json
     (default false; invalid → default + error, the settings.py pattern; old files load as false). When on, a FIRED
     command plays a short click ASYNCHRONOUSLY — the listener thread must never wait for sound (use `winsound.PlaySound`
     with `SND_ASYNC | SND_MEMORY` and an in-memory WAV of ~30 ms generated once with the stdlib `wave`/`array`, or an
     equally non-blocking stdlib call; cite the docs; numpy is excluded from the build, L49). Playing happens in the
     controller's event handling for `triggered`, never in the listener's recognition path; ignored events play nothing.
   - "Appearance" — the existing Dark/Light/System segmented control.
3. About card ("ABOUT"): Version (`version.VERSION`), Speech model ("vosk-model-small-en-us-0.15 · offline"), Settings
   file (the real path, ellipsized, full path on hover if CTk allows) + an "Open" link that opens the settings FOLDER
   in Explorer via an INJECTED opener (default `os.startfile(folder)`; cite the docs). Tests never open Explorer (L27).
4. Tray menu (tray.py): status line (disabled), separator, "Open window" (default), "Listening" ✓, "Start with Windows"
   ✓ (enabled only when available), separator, "Exit" — `pystray.Menu.SEPARATOR` (cite the source). Keep every existing
   tray behaviour and test (state which lines changed).

SCOPE: `window.py` (Settings frame), `tray.py` (menu order/separators), `settings.py` (sound_on_trigger),
`controller.py` (play on triggered), a small `sounds.py` if useful, tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; real Listener on WAV
fixtures with an injected sender; an INJECTED sound player that records calls — no real sound in tests; test-only
lock/quit names; all lessons):
- settings: `sound_on_trigger` default false, round trip, invalid value → false + one error, old file → false;
- sound: switch on → a fired WAV calls the player exactly once; cooldown/low-confidence → no call; switch off → no
  call; the player is called off the listener thread's recognition path and never blocks it (a player that sleeps
  2 s does not delay the next recognition result — measure); the generated click is a valid WAV (parse with `wave`);
- Settings tab: the 3 cards with the designed titles/subtitles; version text == `version.VERSION`; the settings path
  shown == the controller's settings path; Open calls the injected opener with the FOLDER;
- level meter in Settings moves only while the Settings tab is visible (poll count);
- mic select/refresh/apply keep their v1-01b behaviour (existing tests pass, moved not weakened);
- tray: the menu items in the designed order with 2 separators; Open window is the default; checks follow the
  controller;
- REGRESSION: the sound-on-fired test (pre-fix has no sound setting).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: Activity and Commands tabs, the level-meter block size (open question to the user), recognition
changes, the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries except the injected sound player and Explorer opener (both are the user's
desktop: L27); cite docs or installed source lines for every NEW external API call; only the main thread touches Tk
(L22); never open the real mic, send real keys, play real sound, open Explorer, show a window, or touch the user's real
app, settings, Run value or install (L42, L46); mutations print that they applied; run pytest with `-rf` and report
any failing test BY NAME.
