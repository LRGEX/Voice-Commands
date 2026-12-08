# Gate 1 request — item v3-24-v33-polish (2026-12-08T14:44:27.194Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-24-v33-polish / Tier 1 (code)

SYMPTOM (both reproduced, no repo writes; `git status --porcelain` before/after = only runner-owned `.forge/*` untracked, HEAD `c400d6f`)
1. Adaptive flaw MEASURED. Scratch script (OS temp, cwd repo, `py -3`) fed the REAL `listener.Listener` over `tests/fixtures/phrase.wav` + 0.2 s quiet + 3.0 s of 440 Hz sine at `rms = 0.0120` + 2.0 s digital silence, `Command(refire_on_silence=True, silence_delay_sec=1.0)`:
   `fires: 2 [('discord clip that', None), ('discord clip that', True)]`
   `auto_refire after 35 level blocks; soft speech starts at block 31 and ends at 60` → the re-fire fired *inside* the soft-speech stretch (block 35 of 31–60), 0.4 s (4 blocks) after the speech began.
2. Settings card placement: MEASURED by source (the widget parent is the ctor's first argument, deterministic): `window.py:1373` `about = self._settings_card(scroller, 2, "ABOUT", columns=3)`, `window.py:1392/1400` `ctk.CTkButton(about, text=EXPORT_SETTINGS…)` / `(about, text=IMPORT_SETTINGS…)`, gridded at rows 5/6/7 of that card (`:1398`, `:1406`, `:1411`). No dedicated BACKUP card exists; `settings_titles` (window.py:1478) has exactly 3 entries.

ROOT CAUSE
- Speaker 1 MEASURED: the silence test uses one compile-time constant. `listener.py:91` `SILENCE_RMS_THRESHOLD = 0.02`; `listener.py:307` `silence_threshold=SILENCE_RMS_THRESHOLD` (a *numeric* default at def time, so production always ran 0.02); `listener.py:405` `if rms < self._silence_threshold:` → any block under 0.02 (`-34 dBFS`) counts quiet, including soft speech at 0.012. Reproduced above: the arm→count→refire path `listener.py:368-419` advanced during speech.
- Speaker 2 MEASURED: the Export/Import buttons and `settings_notice_label` are built as children of the ABOUT card and share its 3-column grid (`window.py:1373-1411`); nothing in `_build_settings` (window.py:1183-1412) creates a BACKUP card between GENERAL (`:1238`) and ABOUT (`:1373`).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: add `MIN_SILENCE_RMS=0.004`, `MAX_SILENCE_RMS=0.05`, `SILENCE_SPEECH_MARGIN=2.5` beside `:91` (keep `SILENCE_RMS_THRESHOLD` exported), change `Listener.__init__` default to `silence_threshold=None` (`:307`) and keep the attribute raw; compute `effective = self._silence_threshold if not None else min(MAX, max(MIN, noise_floor*MARGIN))` at `:405`, from a run-local floor in `run()` (init from the first level block) with asymmetric EMA (fast down, very slow up).
- Tuning constraint (HYPOTHESIS-but-arithmetic, must hold): during 30 soft blocks at 0.012 with floor starting ≈0.002, the threshold must stay < 0.012, i.e. the upward per-block gain must be < ~0.011 (floor < 0.0048). ~0.005/block (≈20 s time constant) is safe; do NOT seed the floor from a *speech* first block (a first block of 0.05 pins the floor high → soft speech would still read as silence).
- `window.py`: new `backup = self._settings_card(scroller, 3→2, "BACKUP")` before ABOUT (ABOUT row 3), reparent `export_settings_button`, `import_settings_button` (styled `fg_color=SURFACE_2, hover_color=SURFACE_3, text_color=TEXT`, side-by-side, width 84, height 28) and `settings_notice_label`; ABOUT keeps its 4 rows (`:1377-1390`).
- Test `test_the_three_cards_carry_the_design_titles_and_subtitles` (`tests/test_settings_tab.py:102-103`) asserts exactly `["MICROPHONE","GENERAL","ABOUT"]` and MUST become `[…,"BACKUP","ABOUT"]` (also docstring `:1,:94`); no other existing test pins card parents or the fixed threshold.
- REGRESSION: `tests/test_v33_polish.py::…V324_REG` (KIND: code) — quiet mic 0.002 + phrase + 0.012 speech > delay ⇒ no `auto_refire`, then 0.002 ⇒ exactly one `auto_refire`; plus `export/import_settings_button.master is` the BACKUP card, not ABOUT, order MICROPHONE→GENERAL→BACKUP→ABOUT. Run: `py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG`
- Must stay green: `tests/test_silence_refire.py` (NOTE: contrary to the item, it passes **no** `silence_threshold` — `grep` finds the name only in `listener.py`; it uses digital silence rms 0.0 and a 0.17-rms tone, so adaptive stays correct), `tests/test_import_export_settings.py`, `tests/test_settings_tab.py`, `tests/test_logo_mark.py` (About rows), `tests/test_listener.py`.

ALTERNATIVES CONSIDERED
1. Keep the fixed threshold and just lower it (e.g. 0.006): rejected — the same constant then misses real silence on a noisier mic (ambient 0.012 never counts), so the user's second reported case breaks.
2. Expose the threshold in settings.json / the UI: rejected — new Settings field + window plumbing + migration for a value the user cannot measure; the item's acceptance is zero-config adaptive, and settings.py is out of scope.

RISK / BLAST RADIUS
Affects only the `refire_on_silence` state machine; recognition, level events and the meter are untouched. Must NOT change: the explicit numeric `silence_threshold` path (deterministic tests), single-shot arm/cancel semantics (`_accept` :504-514), `stop_event` winning mid-chunk (`:410-412`), no re-fire when no command is armed, and the Export/Import seams (`export_settings_clicked`, `browse_export_path`/`browse_import_path`, `settings_transfer_running` disable/enable at `:4798-4826`, `settings_notice_label` rendering). Import success must still repaint editor/settings (`:4850-4856`).

QUESTION FOR ARCHITECT
none

## LESSONS PROPOSED
- The item's claim that `tests/test_silence_refire.py` passes `silence_threshold=0.02` is false (grep: the name occurs only in `listener.py`); that suite is fixture-based (digital silence 0.0 / 0.17-rms tone) and survives an adaptive default untouched. Verify "which tests pass this seam" by grep before writing acceptance text.
- An "adaptive floor" that seeds from the FIRST level block is unsafe: a stream that opens with speech pins the floor at speech level and soft speech then reads as silence again — seed from a low quantile/min of an initial window or rely on fast-down only.

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-24-v33-polish/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
