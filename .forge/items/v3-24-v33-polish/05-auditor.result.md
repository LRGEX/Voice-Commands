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
