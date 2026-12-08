# Gate 2 request — item v3-24-v33-polish (2026-12-08T15:17:49.593Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — v3-24-v33-polish (commit `8286af0`)

### Q1 — Does it fix the item?
**PASS (both arms).**

1. **Adaptive silence floor** — `listener.py:433-452`. Root cause was the compile-time cutoff used in the only consumer of the silence test (`listener.py:455`); `grep` confirms `_silence_threshold` is referenced nowhere else and no production caller passes a numeric threshold (`silence_threshold=None` default at `listener.py:328`, `self._silence_threshold` set at `:344`), so `app.py`/`controller.py` now take the adaptive path. Floor seed capped at `NOISE_FLOOR_SEED_CAP = MAX/MARGIN = 0.02` (`:104, :437-439`), fast down `0.5`/block with a digital-silence floor (`:440-443`), slow up `0.005`/block capped at `0.00004` RMS/block (`:109-111, :445-447` ≈ 25 s for a 0.002→0.012 rise — matches the Gate-1 note), threshold `min(0.05, max(0.004, floor*2.5))` (`:448-451`). Quiet mic 0.002 → 0.005 ⇒ 0.012 resets `quiet_blocks`; noisy mic 0.012 → 0.030 ⇒ ambient counts as silence. `SILENCE_RMS_THRESHOLD` kept exported (`:92`) and an explicit numeric threshold bypasses the tracker entirely (`:433-434`).
2. **BACKUP card** — `window.py:1373-1406`: new `_settings_card(scroller, 2, "BACKUP")` between GENERAL (`:1239`) and ABOUT (`:1406`, shifted to row 3), Export/Import side-by-side inside `backup_row` with `SURFACE_2`/`SURFACE_3`/`TEXT` styling, subtitle `SETTINGS_BACKUP_HELP`, `settings_notice_label` directly below; old ABOUT children removed (`:1425` region now ends at the developer row 4). Seams (`export_settings_clicked`, `import_settings_clicked`, browse paths) untouched.
3. **Test hygiene (L68)** — the UI test uses one module-scoped `StatusWindow` on `shared_root` with `app_helpers.discard_window` + `close_controller` in `finally`; membership is checked by `.master` ancestry (`card_containing`), as the Gate-1 note asked. No mic, no dialog, no keystroke.

### Commands + results (run by me)
- `py -3 -m pytest -q tests/test_v33_polish.py -k V324_REG` → **1 passed**.
- `py -3 -m pytest -q tests/test_v33_polish.py tests/test_silence_refire.py` → **16 passed** (fixed-threshold back-compat intact).
- `py -3 -m pytest -q tests/test_settings_tab.py tests/test_import_export_settings.py tests/test_suite_hygiene.py` → **23 passed**.
- `py -3 -m pytest -q tests/test_window.py tests/test_window_polish.py tests/test_listener.py tests/test_multi_command.py` → **41 passed**.

### Fail-before judgment
`04-failbefore.result.md` shows the REG failing only on the **card-order** arm (test aborted at the first assertion) and passing after. Because the file is multi-arm, I verified the **silence** arm independently in a throwaway worktree at `c400d6f` with only the pre-fix `listener.py` (scratch test in the temp worktree, removed; `git worktree remove --force` + prune done): it fails `assert 40 >= 64` — the auto-refire fires at block 40 while soft speech is still playing, i.e. for THIS defect, not a tautology. Worktree list otherwise untouched (the `vcv-audit-*` temp worktrees are not mine and were left alone).

### Test-quality note
- The REG would catch a re-introduction of the fixed 0.02 cutoff (block-count assertion, not just "a fire happened").
- Named for before-mode: **`test_silence_floor_still_counts_a_noisy_room_as_silence`** and **`test_an_explicit_fixed_threshold_keeps_its_exact_behaviour`** both PASS in the pre-fix tree (I ran them there). That is correct for the second (back-compat pin) but means the noisy-room test is a companion guard, not regression proof — no objection; the quiet-room arm carries the proof.
- No fakes of an external API/CLI; audio is generated/fixture bytes through the real `Listener`.

### Q2 — Introduced anything?
- No scope creep: diff touches exactly `listener.py`, `window.py`, `tests/test_v33_polish.py`, `tests/test_settings_tab.py`; no deps, no doc edits, `.forge/**`/`CLAUDE.md` untouched.
- `test_settings_tab.py` change is the required 3→4 card title/docstring update; no test weakened or removed.
- Behaviour outside blast radius: the tracker is computed per block even when no refire is armed (a handful of arithmetic ops per 0.1 s block, no I/O) — **minor**, no impact.
- **minor**: `silence_threshold` is recomputed locally on every block but consumed only inside `if refire["command"] is not None`; harmless, slightly wasteful/misleading placement.
- **minor / accepted tradeoff**: a stream that opens at speech level and never sees quieter-than-speech audio keeps a floor ≥ speech, so very soft speech could still count as silence until a genuine quiet block arrives. It follows directly from the approved asymmetric-EMA note (and the seed cap) and does not affect the reported repro (quiet room pre-roll present).
- Windows-specific: none (no OS calls added).

## LESSONS PROPOSED
- [runner] The fail-before run measures a TEST, not each arm: a multi-arm REG aborts at its first failing assertion, so later arms' pre-fix modes go unproven (here the silence arm was only verified by hand in a scratch worktree). Ask builders for one defect arm per test, or have fail-before report the arms it reached.
- A "companion" test whose pre-fix mode already passes (noisy-mic silence) belongs in a docstring/comments as coverage, not cited as fail-before evidence.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 8286af0

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 787898 ms)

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
The runner writes .forge/items/v3-24-v33-polish/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
