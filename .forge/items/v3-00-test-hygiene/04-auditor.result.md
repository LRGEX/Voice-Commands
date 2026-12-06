## Audit — v3-00 test hygiene (`cac11c0..00ad5d5`, test-only)

**Q1 — does it fix the item?** PASS **for the approved scope**; the item's own WANTED 2/3/6 are NOT delivered (see Q2-A).
Claim verified at file:line: every rewritten budget now measures the intent directly.

| rewritten assert | evidence it fails for the right reason (mutation in a temp `git worktree` of 00ad5d5, reverted) |
|---|---|
| `test_window.py:331` switch click | "mutation applied": `_on_switch` → `self._toggle()` inline (window.py:2667) → **FAILED** `test_the_switch_click_returns_at_once_and_follows_the_state` (12.2 s = the 10 s watchdog) |
| `test_window.py:602` autostart click | `_on_autostart_switch` → `self._write_autostart(wanted)` inline → **FAILED** `test_the_autostart_switch_follows_the_registry_both_ways` |
| `test_mic_picker.py:488` Refresh | `refresh_microphones_clicked` → `self._refresh_worker()` inline (window.py:2139) → **FAILED** `test_refresh_rereads_the_device_list_off_the_tk_thread` |
| `test_settings_tab.py:286` sound Test | `controller.test_sound` → `_play_click(report=True)` inline → **FAILED** `test_the_sound_test_button_never_blocks_the_tk_thread` |
| `test_commands_editor.py:529` model load | `ensure_editor_ready` → `self._start_model_load(...).join()` → **FAILED** `test_the_commands_tab_never_waits_for_a_model_load_in_flight` |
| `test_sound.py:164` blocked player | fired cue played inline on the dispatcher (`controller.py:675`) → **FAILED** `test_a_blocked_player_does_not_delay_the_next_recognition` |
| `test_activity.py:147` level work | `time.sleep(0.004)` at the top of `listener.input_level` → **FAILED** (ratio assert, 4 ms level vs 8 ms recognizer) |

Barrier helper (`app_helpers.returns_while_blocked:186`) is sound: the worker holds a test-owned Event, the watchdog only turns a hang into an assertion, and every rewritten test has a positive control that releases the worker and still asserts the outcome.

**Tests run** (all green unless stated): 4 rewritten barrier/ratio tests `4 passed 5.48s`; `test_sound+listener+smooth_meter+cards+ui_shell 55 passed 46.92s`; `editor+settings_tab 26 passed 51.86s`; full suite on HEAD `287 passed, 2 skipped, 191.21s`. Pre-fix (`cac11c0` worktree): `3 failed, 284 passed, 2 skipped, 180.98s` — those 3 (`test_installer` report, 2× `test_self_test`) fail identically in an after-worktree because a worktree has no model folder: worktree artifacts, not the diff. `git diff -- . ':!tests'` empty; my worktrees removed.

**Level test REGRESSION + flake, 31 CPU hogs running (`while True: pass` ×31, load 100, all stopped afterwards):** OLD `test_the_level_work_is_under_a_millisecond_per_chunk` **failed 1/3 runs** ("level work took 4.57 ms"); NEW `test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk` **20/20 passed**, median 0.853–0.884 ms vs recognizer 11.48–12.45 ms, share 6.9–7.5 %, worst tick 0.86–9.47 ms. Group of the 10 non-level rewritten tests: **10/10 runs all-green** under the same hog (`exit request` 0.52–0.62 s, `stop wait` 0.20–0.25 s, cold device read 0.1 ms). Not done: the full suite 3× and 20× per rewritten test (role time limit); one full run + 20×/10× hog reps is what I measured.

**Test-quality notes (minor):** the ratio uses a *fresh* `KaldiRecognizer` per iteration, so the denominator may include a first-chunk cost → the 10 % budget is slightly looser than steady-state production (it still caught a 4 ms regression). Worst-tick bound 50 ms saw a 9.47 ms preemption spike under the hog — 5× margin, fine here, could spike on a 2-core CI. `wait_until` default 2 s→5 s lengthens failure paths only. Stale docstring: `test_commands_editor.py:530` still says "(design cap: 100 ms)". Test lines 9,119→9,238 (+119, docstring notes).

**Q2 findings**
- **Scope/decision finding (not charged to this diff):** Gate 1 note 8 forbids removing or folding tests, which contradicts the item's WANTED 2/3/6. Result: count 289→289, no `REG` test touched (grep 0), and **no wall-time cut was reproduced**: affected 10 files 131.85 s → 129.98 s (−1.4 %); full suite 180.98 s → 191.21 s (single runs, ±run noise, so ≈0 %). Gate 1's "honest ~10-15 %" premise is not supported by my measurements — the Architect should know the item delivers machine-independence, not speed. No test was removed, so rule 3 proofs are moot.
- **minor:** `returns_while_blocked`'s `threading.Timer` can race a call that returns exactly as the watchdog fires (false failure at 10 s); never seen in 30+ runs.
- Nothing else: no product code, no `.github`, no `CLAUDE.md`/`.forge`, no secrets, no real mic/keys/sound/window, no real app, settings or Run value touched (autostart tests use the test key only).

## DOCS FOR ARCHITECT
- `release.yml` deselect can be removed: new id is `tests/test_activity.py::test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk`.
- CLAUDE.md: `tests/app_helpers.py` now owns `ONE_COMMAND`, `write_settings`, `windows_on` and `returns_while_blocked`; the level budget is a ratio to a recognizer chunk (share < 10 %, worst tick < 50 ms), not 1 ms.

## LESSONS PROPOSED
- A prune item needs its wall-time baseline measured **before** Gate 1 approves a "~10-15 % cut": here the approved rationale was refuted (181 s → 191 s) and the gate itself forbade the removal the item asked for.

VERDICT: ACCEPT
