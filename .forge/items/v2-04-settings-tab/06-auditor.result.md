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
