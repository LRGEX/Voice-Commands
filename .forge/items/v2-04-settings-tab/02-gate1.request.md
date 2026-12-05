# Gate 1 request — item v2-04-settings-tab (2026-12-05T17:12:38.379Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v2-04 Settings tab (Microphone / General / About cards + designed tray menu) — Tier 1, KIND code, risk high.

SYMPTOM
Needed, not a defect — measured from source + a green baseline (read-only; `git status --porcelain` unchanged apart from the runner's own files):
- `sed -n 743,828p window.py` → `_build_settings` still builds the v1-01b plain frame: 3 sections ("Microphone", "App", "Appearance"), no About card, no sound row, no meter; its own docstring says "Moved here from the v1 editor (v2-01 item 3)".
- `grep -rn "About\|VERSION\|version\." window.py` → no match; `grep -rn "winsound\|sound_on\|PlaySound" --include=*.py .` → no match.
- `sed -n 121,131p tray.py` → status, Listening, Start with Windows, Open window, Exit (no separators, wrong order vs design/ui-v2.html:506-512).
- `py -3 -m pytest -q tests/test_tray.py tests/test_settings.py` → `47 passed, 1 warning in 3.34s` (the current order/layout is pinned as-is; nothing fails today).

ROOT CAUSE
The Settings tab and the tray menu were never rebuilt for v2: v2-01 only reparented the v1 widgets (window.py:743-757) and tray.py kept the v0-04 order (tray.py:121-131). The gaps that block the design, all MEASURED by source read:
1. No sound path at all: `Settings` (settings.py:47-64) has no field, `_handle` "triggered" (controller.py:612-620) only records history, no sounds module. And the item's suggested call is impossible: winsound docs say "This module does not support playing from a memory image asynchronously, so a combination of this flag and SND_ASYNC will raise RuntimeError" (`C:\Program Files\Python312\Doc\html\library\winsound.html`, SND_MEMORY note; `winsound.SND_MEMORY == 4`, `SND_ASYNC == 1` measured). The blocking `SND_MEMORY` call must therefore run on a worker thread.
2. One meter only: `_render_level` (window.py:2207-2229) writes `self.level_bar`/`self.level_db_label` under the single cache key `"level"`, and `drain()` (window.py:387) polls only `ACTIVITY_TAB` — a Settings copy needs a second poll site and a per-tab cache key, or the copy stays at 0 when the level is unchanged.
3. Settings data is never loaded for the Settings tab: `_on_tab_changed` (window.py:835-846) returns unless `COMMANDS_TAB`, so `ensure_editor_ready` (controller.py:390-404, the only source of `theme`/`editor_state`) and `input_device_names()` never run for Settings; the About card and the picker would be empty.
4. About has no data source: production builds `AppController()` with `settings_path=None` (app.py:106), so there is no path to show; window.py imports neither `os` nor `version`; and CTk 6.0.0 has NO tooltip class (grep `ToolTip` in customtkinter → nothing), so "full path on hover" is impossible — the value must ellipsize by real pixel width (`ui_theme.font` returns a `CTkFont`, which subclasses `tkinter.font.Font` → `.measure`, ctk_font.py:12).
Separators are usable: MEASURED on a real `pystray.Menu` (no icon, no shell): iteration yields `paused, - - - -, Open window(default), Listening, Start with Windows, - - - -, Exit`; interior separators survive and compare by identity with `pystray.Menu.SEPARATOR` (_base.py:607, `_visible_items` :657-691); Windows renders MFT_SEPARATOR (_win32.py:301-305). Head/tail and consecutive separators are dropped.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- settings.py: `sound_on_trigger: bool = DEFAULT_SOUND` + `_sound_problem` (bool only; invalid → False + ONE error), `load` via `data.get("sound_on_trigger", False)` (:218-230), `_as_dict` (:261); a defaulted field keeps old files, the round-trip and the equality tests green.
- sounds.py (new, stdlib): `click_wav()` (wave+array; measured 1004 bytes / 480 frames @16 kHz, built in 0.36 ms), `SoundPlayer.play_click()` = blocking `winsound.PlaySound(wav, SND_MEMORY | SND_NODEFAULT)`. controller.py: `use_sound_player()` seam (tests inject; the default player is real), a `sound_on_trigger` bool set in `_start_locked`/`apply_settings`, and in "triggered" `Thread(target=self._sound.play_click, name="vcv-sound", daemon=True).start()` — never on vcv-listen/vcv-dispatch. self_test.py:43 add "sounds" to `_check_imports`; tests/test_packaging.py:22-30 add sounds.py/sounds (otherwise `import sounds` counts as third-party and that test fails).
- window.py `_build_settings` → the design's 3 cards (reuse `_card`/`_card_label` :647-660): MICROPHONE (option menu + ↻ icon button + a second meter pair via one shared `_build_meter` also used by the Activity card), GENERAL (Start with Windows, Sound on trigger, Appearance — title+subtitle rows with the control right), ABOUT (Version / Speech model / Settings file + Open). Keep `mic_menu`, `mic_refresh_button`, `mic_notice_label`; new: `settings_level_bar/_db_label`, `sound_switch`, `about_version_label/_model_label/_path_label`, `open_settings_button`, `settings_file`; `_on_tab_changed` loads settings (a new settings-only `controller.ensure_settings_ready()`, no 121 MB model) + the device list for SETTINGS_TAB; `_render_level` takes a (bar, label) pair and a `level:<tab>` key; drain polls ACTIVITY|SETTINGS.
- window.py behaviour: sound switch saves through the one serialised apply (`_start_apply` :1703, `dict(state, sound_on_trigger=wanted)`, revert + message on failure like the theme :2400-2430); `editor_state` carries the field; Open calls an injected opener (default `os.startfile(folder)` — https://docs.python.org/3/library/os.html#os.startfile); About path from a new `AppController.settings_file` (`settings_path or settings.default_path()`), version from `version.VERSION`, model from `basename(model_path) + " · offline"` (cannot lie); ellipsis by `.measure` against the real column width.
- tray.py `_menu`: status(disabled), `pystray.Menu.SEPARATOR`, "Open window"(default), Listening, Start with Windows, SEPARATOR, Exit; nothing else changes.
REGRESSION: `test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once` — tests/test_sound.py — `py -3 -m pytest -q tests/test_sound.py -rf` (the player is injected through a guarded `use_sound_player`, so pre-fix it fails as an assertion, not a load error). Must stay green: test_settings, test_tray, test_mic_picker, test_ui_shell, test_window, test_activity, test_packaging, test_self_test. Known edits: tests/test_tray.py:52-66 and :102-115 (menu order / index of "Listening"), tests/test_ui_shell.py:338 (ACCENT_2 pin moves to `window.add_button`).

ALTERNATIVES CONSIDERED
- Write the click to a temp WAV + `SND_ASYNC` (no thread): rejected — disk I/O, a stray file in %TEMP% per trigger and a cleanup path for a 30 ms sound.
- One long-lived sound thread with a queue: rejected — more state to stop/join on Exit than a per-click daemon thread, and the thread name is what the tests pin.
- A second, separate meter implementation in Settings: rejected — one `_build_meter` helper keeps the Activity meter's attributes and the level cap untouched instead of duplicating them.

RISK / BLAST RADIUS
settings.json gains one key (old files load false; a bad value → false + one error; a broken file is still never rewritten). The tray menu index test, test_packaging's module lists and self_test's import list must move with it. Opening Settings now reads settings.json + the device list on first open — it must not load the model, not read the real APPDATA in tests and not touch the Run key. The two meters need separate level keys, the Activity meter and the ≤10/s cap must not change, the apply path stays the one `_toggle_lock` section, Tk stays on the main thread, no global keyboard hook, no numpy, the model folder untouched.

QUESTION FOR ARCHITECT
The design's mic row is select + icon-only (no Apply), but 5 v1-01b tests drive `window.mic_apply_clicked()` and `MIC_COLUMNS`/test_ui_shell pin the `mic_apply_button` widget. Plan: a dropdown pick applies immediately through the kept `mic_apply_clicked()`, the button goes, and those two pins move. Accept — or keep a visible Apply button beside the meter?

## LESSONS PROPOSED
- `winsound.PlaySound(data, SND_ASYNC | SND_MEMORY)` is impossible: CPython's docs say that combination raises RuntimeError (memory-image playback is synchronous only). A click must be a blocking `SND_MEMORY` call on a worker thread (or a temp file + SND_ASYNC). (v2-04)
- pystray separators are testable without an icon: `pystray.Menu.SEPARATOR` is one shared `MenuItem('- - - -', None)` (_base.py:607) and `list(menu)` keeps interior separators, but drops head/tail ones and collapses consecutive ones (_visible_items :657-691). (v2-04)
- CTk 6.0.0 has no tooltip widget at all; a "full path on hover" is impossible, so a long path is ellipsized with `CTkFont.measure` (CTkFont subclasses tkinter.font.Font). (v2-04)
```

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-04-settings-tab/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
