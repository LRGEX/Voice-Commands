Done. Summary:

## What changed

**`listener.py`** — `input_level(chunk)`: RMS of the **same int16 bytes** that go to `AcceptWaveform`, stdlib `array('h')` + `math` (numpy is excluded from the frozen build, `build_exe.py:67`; measured 0.54 ms per 8000-frame chunk). `run()` emits `{"type":"level","rms":0..1}` capped by **audio frames** (1600 = 0.1 s ⇒ ≤10/s), because the WAV fixtures decode ~46× faster than real time. Grammar/threshold/cooldown untouched.

**`controller.py`** — keeps only the latest `level` (plain attribute, **no notify** for level events), cleared on stop/pause/error/start; `clear_history()`, `dismiss_mic_warning()`; `last_trigger` gains `hotkey`+`time`; phrase-less warning kept as `mic_warning` (+`mic_warning_dismissed`); `snapshot()` exposes `last_trigger`, `level`, the mic-warning pair.

**`window.py`** — the Activity tab is the design's four blocks: banners (error + "Try again" on a worker, dismissible mic fallback, one per skipped phrase), Last-trigger card (phrase, keycaps, pressed-at, big %, ≤1/s age), Microphone card (`CTkProgressBar` ok / warn >85 %, dB, "off"), Recent card (time / ellipsized phrase / % / chip + Clear). Cards rebuild only on their own key change; rows are created once and **updated in place**; level + age polled from `drain` only while `_visible and current_tab == ACTIVITY_TAB` (plain attribute, never `snapshot()`).

**`widgets.py` (new)** — `keycaps()` (design `.kbd`/`.plus`, design `pretty()`), `chip()` (design `.chip`). **`ui_theme.py`** — ADDED only the precomputed color-mix tints (banner bg 12 %, border 35 %, chip 14 % for ok/warn/bad, both modes); no existing token changed.

**Tests** — new `tests/test_activity.py` (24 tests incl. the regression); v1 assertions rewritten, none deleted: `test_window.py` 106→Commands-tab rows, 129→"Commands (0)" + no load, 141→Recent rows not rebuilt, 171→`100%` + "Pressed Alt+C"/ok chip, 195→"Cooldown"/warn + muted phrase, 222→20 row cells, 241→banners, 312→`orb_colour == ORB_BAD`; `test_commands_editor.py` 138/422→`editor_helpers.row_texts` (677 untouched, `recent_frame`/`_clear` kept); `test_packaging.py` product-module list + `widgets`. Gate note 1 of the design (11.5 px) becomes 12 px: Tk font sizes are integers.

## Test radius
- `py -3 -m pytest -q -rf` → **217 passed, 2 skipped** (slow PyInstaller build).
- `py -3 -m pytest -q -rf tests/test_activity.py -k V2_02_LEVEL_REG` → 1 passed, 23 deselected, exit 0.

## DOCS FOR ARCHITECT (CLAUDE.md wording)
`window.py`: "the v1 notice line is gone; `autostart_message` (the v1-03 Startup-folder migration line) now has **no visible home** — the model keeps it in `snapshot()` for the Settings tab, which v2-04 must display it in."

## LESSONS PROPOSED
- `build_exe.py:67` EXCLUDES numpy from the frozen app (installed in dev), so listener-side DSP must be stdlib; `array('h')`+`math` RMS of one 8000-sample chunk measures 0.54 ms.
- The WAV fixtures decode ~46× faster than real time (0.06 s for 2.76 s), so an event-rate cap must count audio frames, not wall clock, or fixture tests see ≤1 event.
- `tests/test_window.py:153` pins that an idle drain calls no `controller.snapshot()`; a per-frame poll must be a plain attribute read gated on `_visible` + Activity tab.
- `tests/fixtures/phrase.wav` is 6 chunks of 0.5 s: RMS 0.119/0.088/0.042 then 0.000×3 — speech-vs-silence can be asserted from the fixture alone.
- Rebuilding a v2 tab? grep `tests/` for **every** attribute you remove (`command_labels`, `notice_label`, `dot_colour`): Gate 1 named 9 lines, the real impact was 12 (`test_commands_editor.py:138,422`, `test_packaging.py`'s module list).
- A test that appends to `controller.history` directly is invisible to `drain()` (no notify) — queue `window.request("refresh")` after the mutation.
- Tk font sizes are integers: the design's 11.5 px keycap/chip type becomes 12 px (or a negative pixel size), never 11.5.

REGRESSION: test_V2_02_LEVEL_REG_reports_the_input_level
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_activity.py -k V2_02_LEVEL_REG
DONE b9b9763
