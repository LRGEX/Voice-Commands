## Q1 — Does it fix the item? **PASS**

- Root cause (v1 content in Activity) is gone: `_build_status` is rebuilt as the design's `#p-activity` (`window.py:496-600`: banners → Last trigger → Microphone → Recent, in a scroller); `_render_commands`/`_render_history`/`_render_notice`/`_place` no longer exist (grep: no callers). `_render` now paints `_render_banners/_render_last/_render_mic_card/_render_recent` (`window.py:1193-1201`).
- Level: `listener.py:79-94` computes RMS with `array('h')` + `math.sqrt` (stdlib only; docs cited in the docstring) and emits `{"type":"level","rms"}` from the SAME chunk that then goes to `AcceptWaveform` unchanged (`listener.py:291-301`). Frame budget `LEVEL_FRAMES=1600` (`:75`) caps at ≤10/s of audio — I verified the worst cases by hand/script (800-frame chunks → 10.0/s, 8000-frame → 2.0/s); a 8000-frame chunk costs 0.53–0.61 ms (measured over 500 runs).
- Controller: latest level only (`controller.py:102,636-638`), no notify for level (`:596-601`), cleared on start/stop/end/error (`:282,332,578,635`); `clear_history` (`:657`) and `dismiss_mic_warning` (`:663`); snapshot carries the new keys (`:682-687`). Recognition grammar/thresholds/cooldown untouched (diff has no such lines).
- Window: banners from state incl. retry + dismiss (`window.py:1476-1546`), Last-trigger card with keycaps/16 px phrase/22 px % / age ≤1 s (`:1549-1621`), meter polled only when visible+Activity and only a cached `set()`/label (`:339-345,1623-1646`), 20 reused Recent rows with chips/Clear (`:1653-1735`), one `keycaps()`/`chip()` helper (`widgets.py:45,79`), tints recomputable from the base tokens (`ui_theme.py:50-73`, test recomputes all 9).

## Tests (ran myself)

- `py -3 -m pytest -q -rf` → **219 passed, 2 skipped** (1 warning, 104 s; the skips are the pre-existing build-only tests), **no failures**.
- `py -3 -m pytest -q -rf tests/test_activity.py` → **26 passed** (14 s).
- `py -3 -m pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_packaging.py` → **34 passed**.
- Fail-before `08-failbefore.result.md`: before `d8279a1` exit 1 on `assert levels, ...` (plain assertion, not a load error); after `df560ce` exit 0. It targets THIS defect (no level event pre-fix) and a re-removal of the emission would fail it.

**Test-quality note:** strong — the cap test fails under per-chunk emission, the visibility test fails if the poll is unconditional, the level test fails if `_notify` runs for level, row-reuse tests pin widget ids across a new event, and the tint test independently recomputes every `color-mix`. Two gaps (minor): the retry and dismiss tests call `window.try_again_clicked()`/`dismiss_mic_warning_clicked()` instead of the actual buttons (`CTkButton.invoke()` exists), so the `command=` wiring is not pinned; and the mic-card test feeds a fabricated warning rather than the `resolve_input_device` fallback for the saved name.

## Q2 — Findings

- **minor** — The migration line (`autostart_message`, v1-03 N3) is no longer displayed by any tab: `_render_notice` was deleted and grep finds no window reference (`controller.py:126` still holds it, tests only read the snapshot). One-time informational text; the binding design has no slot — suggest the v2-04 Settings tab.
- **minor** — The old "no commands loaded yet — turn Listening on" placeholder vanished with the Activity list; the rewritten test (`tests/test_window.py:130-146`) now pins `Commands (0)` + empty rows, so a never-started app shows no explanation.
- **minor** — `status_text` is now a cache written by `_render_status` (`window.py:281-284,1335`) instead of reading a widget. It still catches a missed render (empty until `_render` runs) and the real header text is pinned in `test_ui_shell`, but the property no longer measures a widget (L47).
- **minor** — The meter shows `"off"` while listening but before the first level event (level `None` ⇒ `window.py:1628-1636`), where the design shows `–`; transient (<0.5 s with the 8000-frame callback).
- **minor** — Keycap font is 12 pt bold vs the design's 11.5 semibold (and `widgets.py` documents the 5 px vs 7 px padding); row time font 11 vs 11.5. Cosmetic, documented.
- No blockers/majors: no scope creep beyond the amended scope (`ui_theme` add-only tints, `widgets.py`), no new deps (`array`/`math`), no weakened/deleted tests (all rewritten v1 assertions kept, with new equivalents), `CLAUDE.md`/`.forge`/vosk model untouched, tests use test-only lock/quit names and never open the mic or send keys; `discord_clip_voice.py` ignores the unknown `level` kind safely (L38).

## LESSONS PROPOSED
- A `color-mix()` tint must name what it is composited over: a banner's border mixes over the banner's own tint, a chip's over the card surface (ui_theme.py:57-63); recompute each constant from the base tokens in a test.
- A high-rate telemetry event (the mic level) must be the one kind the controller does not `_notify`, and the window must poll it only on its visible tab (controller.py:596-601, window.py:339-345) — otherwise 10 repaints/s.

VERDICT: ACCEPT
