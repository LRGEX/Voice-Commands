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
