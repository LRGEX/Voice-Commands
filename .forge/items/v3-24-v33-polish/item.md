TIER: 1
KIND: code
USER-SPEC: user 2026-12-08 I57 (locked)
SYMPTOM: Two user-reported issues during `v3.3.CP` live testing:
1. "Fire again after silence" set to `5.0 s` fires much earlier than 5 seconds of real silence because `SILENCE_RMS_THRESHOLD = 0.02` (`-34 dBFS`) is a hard-coded cutoff too high for typical desk/condenser microphones (soft/normal speech dips below `-34 dB` and starts counting as silence while the user is still speaking).
2. In the Settings tab, the **Export…** and **Import…** buttons sit inside the **ABOUT** card below the "Developed by" logo instead of having their own dedicated **BACKUP** card alongside the other settings cards.
REPRO:
1. Feed `Listener` quiet-room background (`rms ~ 0.002`) followed by a trigger phrase and soft conversational speech (`rms ~ 0.012`, well above the room's noise floor but below `0.02`): with the current fixed `SILENCE_RMS_THRESHOLD = 0.02`, the silence counter advances during the soft speech and fires the auto-refire prematurely instead of waiting for real silence.
2. Open the Settings tab in `window.StatusWindow`: `export_settings_button` and `import_settings_button` are children of the **ABOUT** card rather than a dedicated **BACKUP** card between **GENERAL** and **ABOUT**.
SCOPE: listener.py, window.py, tests/test_v33_polish.py (new), existing tests only if a card-parent or fixed-threshold assumption needs updating. Do NOT touch settings.py, controller.py, actions.py, tray.py, app.py, CLAUDE.md, or .forge/**.
ACCEPTANCE:
1. Adaptive noise-floor silence detection in `listener.py` (standard voice-app approach, zero new deps):
   - When `silence_threshold` is NOT explicitly passed (`silence_threshold=None`, the production default), `Listener.run()` uses an adaptive noise-floor tracker on the 0.1 s `rms` blocks:
     - Tracks a rolling ambient `noise_floor` estimate (asymmetric EMA: adapts quickly downward when `rms < noise_floor`, adapts very slowly upward when `rms > noise_floor` so sustained speech does not drag the floor up quickly, initialized conservatively low e.g. from the first quiet block / low initial seed).
     - Computes the active silence threshold as `min(MAX_SILENCE_RMS, max(MIN_SILENCE_RMS, noise_floor * SILENCE_SPEECH_MARGIN))` (e.g. `MIN_SILENCE_RMS = 0.004`, `MAX_SILENCE_RMS = 0.05`, `SILENCE_SPEECH_MARGIN = 2.5` ≈ `+8 dB` above ambient room noise).
     - Consequently:
       - On a quiet microphone (`noise_floor ~ 0.002`), soft speech (`rms ~ 0.012`) is ABOVE threshold (`~0.005`) and resets `quiet_blocks = 0` — silence only counts once the user actually stops speaking!
       - On a noisier microphone (`noise_floor ~ 0.012`), ambient room noise (`rms ~ 0.012`) is BELOW threshold (`~0.030`), so silence still counts and auto-refire still fires after `silence_delay_sec`!
   - Backward compatibility: when a caller explicitly passes a numeric `silence_threshold` (e.g. existing `tests/test_silence_refire.py` passing `silence_threshold=0.02`), `Listener` continues to use that exact fixed threshold so all existing deterministic tests remain valid. Keep `SILENCE_RMS_THRESHOLD` exported in `listener.py` if any test imports it.
2. Dedicated **BACKUP** card in Settings (`window.py`):
   - Move `export_settings_button`, `import_settings_button`, and `settings_notice_label` out of the **ABOUT** card into a new dedicated **BACKUP** card (`self._settings_card(scroller, 2, "BACKUP", ...)`), shifting **ABOUT** to row 3 (so Settings card order is: **MICROPHONE** → **GENERAL** → **BACKUP** → **ABOUT**).
   - Keep **Export…** and **Import…** side-by-side in a clean row with standard Settings button styling (`fg_color=ui_theme.SURFACE_2`, `hover_color=ui_theme.SURFACE_3`, `text_color=ui_theme.TEXT`, matching `sound_test_button` / `pause_hotkey_save_button`) plus a brief subtitle (e.g. `"Save or restore your commands and settings as JSON"`), with `settings_notice_label` directly below them inside the **BACKUP** card.
   - Keep `export_settings_button`, `import_settings_button`, `settings_notice_label`, `export_settings_clicked`, `import_settings_clicked`, and the injectable `browse_export_path`/`browse_import_path` seams working identically.
   - **ABOUT** card returns to its clean 4-row layout (Version, Model, Settings file + Open folder, Developed by + LRGEX logo).
3. Test hygiene (L68 — MANDATORY):
   - In `tests/test_v33_polish.py`:
     - Test adaptive noise-floor on BOTH a quiet mic (soft speech `rms ~ 0.012` does NOT trigger premature refire; real silence afterward DOES fire after `silence_delay_sec`) AND a noisy mic (ambient `rms ~ 0.012` DOES count as silence and fires after `silence_delay_sec` while louder speech `rms ~ 0.06` resets it).
     - Test that `export_settings_button` and `import_settings_button` live in the **BACKUP** card (separate from **ABOUT**, ordered between **GENERAL** and **ABOUT**) using ONE module-scoped `StatusWindow` on `shared_root` with `close_controller()`.
   - Never open real microphones, real OS dialogs, or send real keystrokes.
   - Cite installed-package paths or docs for any NEW external API call.
   - Never edit `CLAUDE.md` or `.forge/**`; put any doc notes under `DOCS FOR ARCHITECT`.
REGRESSION: `tests/test_v33_polish.py` includes a `V324_REG` test that feeds quiet ambient audio (`rms ~ 0.002`), triggers a `refire_on_silence=True` command, then feeds continuous soft speech (`rms ~ 0.012`) longer than `silence_delay_sec` and asserts NO premature auto-refire occurs (fails pre-fix because fixed `SILENCE_RMS_THRESHOLD = 0.02` treats `0.012` as silence and fires immediately), followed by real silence (`rms ~ 0.002`) where auto-refire DOES fire once; AND asserts `export_settings_button` / `import_settings_button` are in the **BACKUP** card, not **ABOUT**.
REGRESSION-CMD: `py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG`
