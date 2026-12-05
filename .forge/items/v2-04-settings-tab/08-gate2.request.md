# Gate 2 request — item v2-04-settings-tab (2026-12-05T17:52:33.314Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

- Microphone/General/About cards: `window.py:805` `_build_settings` (three `_settings_card` calls + `_setting_row`/`_about_row`), help text, meter via the shared `_build_meter` (`:698`), refresh icon reusing `refresh_microphones_clicked`, About = `version.VERSION` + `basename(resolve_model_path())` + controller path + injected opener (`_render_about :2732`, `open_settings_folder_clicked :2760`). Pick applies through the one path: `_on_mic_selected :2067` → `mic_apply_clicked :2087` → `_start_apply :1903`, with the approved no-ops (device in use, "(not connected)") at `:2082-2085`.
- Sound: `settings.py:40,59,117-121,237-246,285` (default false, old file false, non-bool → false + one error, never rewritten), `controller.py:663-672` plays only on `triggered`, on a named `vcv-sound` daemon thread (`:42,671,702`), never on the listener path; `sounds.py:35-65` (stdlib `wave`/`array`, blocking `SND_MEMORY` — Gate 1's approved resolution; I verified the CPython doc note and `SND_MEMORY==4, SND_ASYNC==1` in the installed 3.12 docs).
- Tray: the only menu builder `tray.py:121-143` is now status, `SEPARATOR`, Open window (default), Listening, Start with Windows (availability-gated), `SEPARATOR`, Exit; `pystray` draws `MFT_SEPARATOR` (`_win32.py:301-305`) and keeps interior separators (`_base.py:668-682`).
- Grep found no sibling menu, no second sound site, no leftover `mic_apply_button` anywhere.

**Tests I ran** (targeted per RL8; all green): 69 passed (`test_sound, test_settings, test_settings_tab, test_tray`); 64 passed (`test_mic_picker, test_ui_shell, test_window, test_packaging`); 42 passed (`test_activity, test_commands_editor`); 16 passed (`test_controller, test_app`); regression alone `-k V2_04_SOUND_REG` → 1 passed. I also ran the frozen `dist\VoiceCommands\VoiceCommands.exe --self-test` → `RESULT: ok`, `OK imports -- 13 modules` (so `sounds` is really packaged).

**Fail-before (04):** before exit 1 with the L18 seam guard, after exit 0. Valid for this defect: it fails on the feature's absence, and the after-assertions (one call, thread name `vcv-sound`, 2 s sleeper not delaying the next result) would catch a re-introduction on the listener/dispatch path.

**Test-quality:** the injected `RecordingPlayer` accepts any call, so the real `SoundPlayer.play_click`/winsound flags (`sounds.py:62-65`) are never exercised — a monkeypatched `sounds.winsound.PlaySound` could pin `SND_MEMORY|SND_NODEFAULT` + bytes with zero sound played. The About model expectation is derived from the same `resolve_model_path` the code uses (L52-style; a literal pin is stronger). No test pins that a commands/theme save preserves `sound_on_trigger`; no test for the `SOUND_SAVE_RUNNING` branch.

## Q2 — Does it introduce anything?

**minor 1 (confirmed experimentally):** a *failed* mic save on the Settings tab is silent and the menu keeps the unsaved device. Repro (scratch test in %TEMP%, monkeypatched `settings.save` → OSError): pick `Microsoft Sound Mapper - Input` → menu shows it, file still `mic_device: null`, `mic_message == ""`; `apply_message` holds the error but is only painted in the Commands tab (`window.py:1166`, `:1559`, cleared/set at `_finish_apply :1935-1947`), and `_render_microphone` early-returns on the unchanged cache key (`:2036`). Before the move the picker lived on the Commands tab where that message was visible. No data loss; evidence that would make it major: requiring the m4 rule ("never claims what the file doesn't hold") for the picker.

**minor 2:** the sound switch is not put back immediately when a save is already running: `_on_sound_switch` calls `_render_sound` (`:2676-2704`) but that returns early while `apply_running` (`:2709`), unlike the theme which re-applies the stored theme at once (`:2661`). It self-corrects at `_finish_apply`; the notice says "flip it again in a moment".

**minor 3 (docs):** `_render_settings` says "runs on every drain" (`:1104-1109`) but only runs from `_render` on work/`_dirty` (`:432-434`); `_render_microphone`'s docstring still speaks of "Apply" (`:2015-2020`).

Scope is clean: no `CLAUDE.md`/`.forge` edit, no new dependency (stdlib only), BUILD.md/`self_test.py`/`test_packaging.py` updated consistently with the frozen output, the `mic_apply_button` pin was moved to `add_button` not deleted, and I left the tree unchanged.

## LESSONS PROPOSED
- Moving a control to another tab must move its ERROR surface too: the mic pick applies on Settings, but a failed save shows only `apply_message` on Commands and leaves the menu on the unsaved device (`window.py:1166,1559,2036`; probe: file `null`, menu `Microsoft Sound Mapper - Input`).
- A switch whose save can be refused must revert the WIDGET even during an in-flight apply; the theme does (`window.py:2661`), the sound switch defers to `_finish_apply` (`:2709`).

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

Feature item (not a defect); I verified every design clause at file:line in the after-commit tree:

- **`sound_on_trigger`**: `settings.py:42,59` (default false), `:116-121` (one bool rule), `:237-246` (old file → false; invalid → false + `"sound_on_trigger must be true or false, using false"`), `:285` (round trip). Wired into the controller at `controller.py:311` (start) and `:565` (apply), read at `:666`.
- **Playback**, `sounds.py:28-64` + `controller.py:666-672,702-709`: only a `triggered` event starts a named daemon `vcv-sound` thread (`:671`); `ignored` never reaches it; the exception is caught and logged once (`:705-709`). The `SND_MEMORY|SND_ASYNC` deviation is *correct*: the local CPython doc (`…\Python312\Doc\html\library\winsound.html`, SND_MEMORY note) says that pair raises `RuntimeError` — I read it; Gate 1 approved the thread instead, and the blocking call is off both the recognition path and `vcv-dispatch`. WAV is `array`+`wave`, cached (`sounds.py:52-64`), numpy-free (L49).
- **Settings tab**: `window.py:805-1000` builds MICROPHONE (option menu + refresh icon + shared meter + exact help text, `SETTINGS_HELP:196`), GENERAL (autostart row unchanged, sound row, appearance segmented) and ABOUT (version, `basename(resolve_model_path()) + " · offline"`, real path, Open). Meter is one builder (`:699-717`) with its own `level:settings` key (`:2440-2470`) polled only in the `SETTINGS_TAB` drain branch (`:442-445`). About path ellipsized by `CTkFont.measure` (`:2553-2570`); Open goes through an injected opener defaulting to `os.startfile` (`:262-266`), folder per `os.startfile` doc (verified). CTk 6.0.0 really has no tooltip class (checked `dir(ctk)`).
- **No model / no real APPDATA / no Run key on tab open**: `controller.py:402-418` (`ensure_settings_ready`) + `window.py:1009-1020`; pinned by `test_opening_settings_…`.
- **Mic pick = apply**: `window.py:2067-2085` → one `mic_apply_clicked` path; no-op when unchanged (device in use, "(not connected)", legacy int).
- **Tray**: `tray.py:121-144` — status, rule, Open window (default), Listening, Start with Windows, rule, Exit. Citations verified in the installed source: `pystray/_base.py:607` (SEPARATOR), `:654-691` (`_visible_items` keeps interior separators), `_win32.py:301-305` (MFT_SEPARATOR).

**Tests I ran** (commands + counts):
- `py -3 -m pytest -q -rf tests/test_settings.py tests/test_sound.py` → **53 passed**
- `… tests/test_settings_tab.py tests/test_tray.py` → **16 passed**
- `… tests/test_mic_picker.py tests/test_ui_shell.py tests/test_packaging.py` → **44 passed**
- `… tests/test_mic_picker.py tests/test_settings_tab.py -rs` → **37 passed, 0 skipped** (the new mic/About tests really run on this PC)
- **TEST-CMD**: `py -3 -m pytest -q -rf` → **261 passed, 2 skipped** (the 2 skips are the `VCV_BUILD_TEST=1` installer/exe builds), 179 s
- frozen build I ran myself: `dist\VoiceCommands\VoiceCommands.exe --self-test --report %TEMP%\…` → `OK imports -- 13 modules` … `RESULT: ok`, exit 0 (exe built 20:26, commit 20:27, includes `sounds`).

**Test-quality note.** Fail-before (`04-failbefore.result.md`) is a per-test run scoped `-k V2_04_SOUND_REG`: before = guard fail (`"sound on trigger is not built yet"`), after = pass. That is the accepted L18 mode and the test would catch a re-introduction twice (no `use_sound_player`; and `player.calls == ["vcv-sound"]` fails if the play moves to the recognition/dispatch path). The other new tests' pre-fix modes were not recorded — `test_the_generated_click_is_a_valid_wav` would fail pre-fix as an import error, not an assertion. The injected player/opener are the item's own design (L27), and the 2 s sleeping-player test genuinely measures the isolation (gap < 0.5 s).

## Q2 — Does it introduce anything?
No **blocker** and no **major** finding.

**minor**
1. The real `SoundPlayer.play_click` flags are never asserted; the fake accepts any call, so `SND_MEMORY|SND_NODEFAULT` could regress silently. A monkeypatched `sounds.winsound.PlaySound` would pin it with no sound played.
2. `test_the_about_card…` derives the expected model text from `resolve_model_path(listener.MODEL_PATH)` — the same function/path style the code uses (L52-style tautology, mild); a literal `"vosk-model-small-en-us-0.15 · offline"` pin would be stronger.
3. A failed mic/sound apply surfaces only in the Commands tab's `apply_message` (`window.py:1165,1559`); on the Settings tab the control silently reverts (pre-existing v1 gap, now more visible).
4. Stale docstrings: `_render_microphone` "so Apply can never…" (`:2020`), `mic_apply_clicked` "The Microphone section's Apply" (`:2088`) — the button is gone.
5. `ABOUT_PATH_WIDTH = 240` is a fixed pixel cut while the design's `.kv` value column is `1fr`; the path is cut slightly narrower than the real column (cosmetic).
6. Broken `settings.json` ⇒ `_render_about` returns early (`:2528`), so the About model/path rows stay blank (version still shows).
7. Opening the Settings tab calls `settings.load`, which creates a default `settings.json` if missing (pre-existing `load` behaviour, never overwrites; worth knowing only on a first ever run).

Scope is clean: `BUILD.md` module count 12→13 matches the frozen output; `sounds` added to `self_test.py` and `test_packaging` lists; no `CLAUDE.md`/`.forge` edit; the `mic_apply_button` pin was moved (not deleted) and `grep` finds no leftover references. Tray/theme/autostart behaviour unchanged. The exe self-test left no repo changes (`git status` unchanged apart from the runner's own files).

## LESSONS PROPOSED
- A blocking stdlib call that must never reach the Tk or dispatch thread (`winsound` SND_MEMORY, `os.startfile`) gets a named daemon thread and a recording fake; pin the THREAD NAME, not only the call count (evidence: `controller.py:671`, `test_sound.py:player.calls == ["vcv-sound"]`).
- One widget built twice (the level meter) needs a distinct poll cache key per copy (`level` vs `level:settings`); a shared key leaves the second copy stuck at its first value (`window.py:2440-2470`).
- [runner] A fail-before scoped with `-k <REG test>` proves only that test's pre-fix mode; the rest of a new test file can still fail pre-fix as import errors, so run the whole new file when it uses a helper on a NEW module (`tray_module("sounds")`).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE eb4e7b6

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 183855 ms)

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
The runner writes .forge/items/v2-04-settings-tab/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
