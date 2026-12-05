ITEM / TIER
v2-02 Activity tab — the designed Activity tab (banners, Last trigger, live mic level, Recent + Clear). TIER 2, KIND code, risk high.

SYMPTOM
Not a defect; the frame still holds v1, confirmed by measurement (temp script, withdrawn CTk root, tmp settings, test-only Run key — repo untouched: `git status` unchanged, HEAD d8279a1):
- `activity_tab` has 6 direct children; all descendant label texts are `['●','paused','Commands','Recent']`; `has 'LAST TRIGGER'/'MICROPHONE'/'confidence' → False`. Those come from `window.py:460 _build_status` (status dot+line, plain command list, plain history labels, `notice_label`).
- `grep -n "level\|rms" listener.py controller.py` → no match; `window.py`: 0 × `keycap`, `chip`, `CTkProgressBar`, `LAST TRIGGER`, `level`.

ROOT CAUSE
Expected for a build item: v2-01 built only the frame; `_build_status` (window.py:460) still builds v1, and the data seams the design needs do not exist. MEASURED:
1. No producer: `Listener.run` (listener.py:243-283) never looks at the chunk's samples; `controller._handle` (controller.py:588) has no `level`; `snapshot()` (630) has no level, no mic-warning state; there is no `clear_history`.
2. A level event routed through the normal path would repaint the whole tree: `_dispatch` calls `_notify()` after EVERY event (controller.py:586), and `_render` (1081) repaints all cards — measured 47.6 ms per `_render()` with 20 history rows.
3. Rows are rebuilt, not reused: `_render_history` (1372) clears `recent_frame` and creates 20 CTkLabels per new event — measured 61.3 ms, 0/20 widgets kept (`CTkLabel` ids all new), i.e. the item's 100 ms Tk budget (L31) is nearly spent by one row event.
4. Stdlib is mandatory for RMS: numpy IS installed (2.5.2) but `build_exe.py:67` EXCLUDES it from the frozen build. Measured `array('h')`+`math` RMS on a real 16000-byte fixture chunk: 0.536 ms (budget 1 ms); silence 0.0, `phrase.wav` first chunk 0.1189.
5. Rate throttling must be by AUDIO frames, not wall clock: `phrase.wav` is 6×0.5 s chunks and decodes in 0.06 s (46× real time), so a wall-clock 10/s cap emits ≤1 event — the regression test would be vacuous.
6. Fixtures give deterministic speech/silence: per-chunk RMS 0.119, 0.088, 0.042, 0.000, 0.000, 0.000.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: in `run()` after `audio.get`, compute `rms` (array 'h' + math) on the SAME bytes, emit `{"type":"level","rms":0..1}` throttled by frames seen (≥1600 samples = 0.1 s audio; the real 8000-frame block → 2/s), then pass the unchanged chunk to `AcceptWaveform`. Flags off on unset? No: phrase-less event, no new required keys for existing consumers.
- `controller.py`: `self.level` plain attribute set in `_handle("level")`, and `_dispatch` (586) skips `_notify()` for `kind == "level"`; `clear_history()` (under `_run_lock` + notify); `self.mic_warning` + `dismiss_mic_warning()`, both reset in `_start_locked` (271, next to `self.warnings = []`); `snapshot()` adds `level`, `mic_warning`, `mic_warning_dismissed`.
- `window.py`: replace `_build_status` (460) with banners + 3 cards; keep `window.status_text` as a property fed from `_rendered["status"]` (contract used by 6+ assertions) and drop only the visible v1 widgets; `_render_level()` called from `drain` ONLY when `self._visible and self.current_tab == ACTIVITY_TAB` (keeps `tests/test_window.py:153` "idle drain reads no state" green — a plain attribute read, never `snapshot()`); age label repainted only when its text changes (≤1/s); Recent rows created once and updated in place by index.
- `widgets.py` (new): `keycaps(parent, hotkey)` using the design's `pretty` map (`design/ui-v2.html:361`; token list `Ctrl Alt Shift Win Space Enter Tab Esc`, single letters upper, `f\d`→`F\d`, `+` separators), `chip(...)`, tint helper.
- `ui_theme.py` (needs your OK, see QUESTION): 3 precomputed color-mix pairs (banner bg 12 %, chip bg 14 %, banner border 35 %).
- REGRESSION: `tests/test_activity.py::test_a_wav_run_reports_the_input_level` — pre-fix emits zero `level` events → boolean assertion fails (no load error). Run: `py -3 -m pytest -q -rf tests/test_activity.py -k level`. New file also carries the banner/last/recent/keycap/level-no-refresh cases per the item. Rewrite v1 assertions: `test_window.py:106,129,141,171,195,222,241,312` and `test_commands_editor.py:677` (`recent_frame` → new Recent card container; `_clear`/L22 must stay). Stay green: TEST-CMD full suite, notably `test_listener`, `test_controller`, `test_ui_shell`, `test_mic_picker`, `test_tray`.

ALTERNATIVES CONSIDERED
1. numpy RMS — rejected: excluded from the exe (`build_exe.py:67`), and stdlib measured 0.54 ms < 1 ms.
2. wall-clock throttle — rejected: 46× faster-than-real fixtures give ≤1 event (0.06 s/2.76 s), untestable.
3. reuse the whole-tree `_render` for levels — rejected: 47.6 ms measured per repaint at up to 10/s (L31).
4. keep destroy/recreate for rows — rejected: 61.3 ms and 0/20 reused per event (measured).

RISK / BLAST RADIUS
- Removing the v1 Activity widgets touches tests that read `status_label`, `dot_colour`, `recent_labels`, `notice_label`, `commands_frame`, `recent_frame`; keep `status_text` a property and move the `dot_colour` assertion (test_window.py:312) to `orb_colour`.
- Level must not alter recognition: same chunk bytes, grammar/thresholds/cooldown byte-identical; history entry strings (`"ignored: cooldown"`, pinned at test_window.py:205) and settings schema unchanged.
- L38: the new event type is optional-keyed; `discord_clip_voice.py:60` if/elif silently falls through (measured, no KeyError) — controller must not notify and the tray tooltip must not show it.
- Mic-warning dismissal must reset on each listener start, else the banner never comes back; banners must not double the autostart/settings messages the v1 notice showed (test_window.py:241 moves to the error + skipped-phrase banners).

QUESTION FOR ARCHITECT
`ui_theme.py` is not in SCOPE, but the design's banner/chip backgrounds are `color-mix` tints that no current token holds: may I add three precomputed tint pairs there (like `ORB_*`), or must `widgets.py` compute them from `SURFACE`/`OK`/`WARN`/`BAD`?

## LESSONS PROPOSED
- `build_exe.py:67` EXCLUDES numpy from the frozen app (it is installed in dev), so any listener-side DSP must be stdlib; `array('h')`+`math` RMS of one 8000-sample chunk measures 0.54 ms.
- The WAV fixtures decode ~46× faster than real time (0.06 s for 2.76 s), so an event-rate cap must count audio frames, not wall clock, or fixture tests see ≤1 event.
- `tests/test_window.py:153` pins that an idle drain calls no `controller.snapshot()`; a per-frame poll must be a plain attribute read gated on `_visible` + Activity tab.
- `tests/fixtures/phrase.wav` is 6 chunks of 0.5 s: RMS 0.119/0.088/0.042 then 0.000×3 — speech-vs-silence can be asserted from the fixture alone.
