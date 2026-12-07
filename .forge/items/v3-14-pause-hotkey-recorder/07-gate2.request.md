# Gate 2 request — item v3-14-pause-hotkey-recorder (2026-12-07T19:23:15.004Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

Q1 — does it fix the item completely? **PASS**

Cue path (root cause: the hotkey callback was plain `toggle()`, so no state cue existed):
- `controller.py:411-429` `_on_global_hotkey()` reads `was`/`_closed` under `_run_lock`, calls `toggle()`, and only when `sound_on_trigger and not _closed and now != was` starts a `threading.Thread(..., name=SOUND_THREAD, daemon=True)` targeting `_play_resume` (now True) / `_play_pause` (now False). `SOUND_THREAD = "vcv-sound"` (`controller.py:45`).
- The registration site is the only one: `controller.py:480` passes `self._on_global_hotkey` to the factory; `toggle()` (`controller.py:401`) remains the silent path used by the header switch (`window.py:3608`) and tray (`tray.py:154`), so no cue outside the hotkey.
- `_play_resume`/`_play_pause` (`controller.py:907-919`) use the existing injectable `self._sound` and swallow every exception. Startup registers without firing; `exit()` sets `_closed` before stopping the hotkey and the post-`toggle()` `_closed` check suppresses an exit cue.
- `sounds.py:44-45,59-96` factor `tone_wav(notes)` out of the old `click_wav()`; `RESUME_NOTES=(520,780)`, `PAUSE_NOTES=(780,520)`, each 75 ms → 150 ms total, same raised-cosine envelope. `SoundPlayer._play` (`sounds.py:108-121`) caches per name and keeps the blocking `SND_MEMORY|SND_NODEFAULT` call; `play_click()` uses the same builder, and `tests/test_sound.py:286` pins the exact sha256 of `click_wav()`, so byte identity is proven, not assumed.

UI path:
- `window.py:1186-1233` builds `pause_recorder_field` (SURFACE_2/BORDER/RADIUS_S) with the placeholder/keycaps body, keeps `pause_hotkey_entry`, Save, Clear and `pause_hotkey_message_label`, and adds `pause_type_instead_button`; `_paint_pause_hotkey_mode` (`window.py:2482`) swaps modes via `grid_remove()`/`grid()` without row renumbering.
- `start_pause_recording` (`window.py:2356`) disarms the Commands recorder first; `start_recording` (`window.py:2198`) disarms the pause recorder first — mutual exclusion is two-way.
- `_on_pause_recorder_key` (`window.py:2405`) reuses `widgets.hotkey_from_event`, keeps waiting on modifier-only presses, cancels on Escape/Tab/ISO_Left_Tab, refuses a `None`/invalid combo through `_refuse_pause_recording` (`settings.validate_pause_hotkey` message in `ui_theme.BAD`, nothing saved), and on success calls the existing `_save_pause_hotkey` path (validate → `_start_apply(..., closes_form=False)`, no listener restart).
- Clean disarm on `<FocusOut>` (`window.py:2399`), tab switch (`window.py:1379`), `hide()` (`window.py:714`), and `destroy()` (`window.py:728`).

Test commands / results (run by me):
- `py -3 -m pytest -q -rf tests/test_pause_hotkey_cue.py tests/test_pause_hotkey_recorder.py tests/test_sound.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py` → **43 passed**.
- `py -3 -m pytest -q -rf` (full TEST-CMD) → **437 passed, 2 skipped** in 377 s.

Fail-before (`04-failbefore.result.md`): before-run fails the REG at `player.calls == ["pause"]` (empty), i.e. for this defect, not a load error, and the after-run passes. NEW-TESTS-CMD copied every test-holding file (`test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_sound.py`); the recorder/WAV tests fail pre-fix on missing v3-14 API/widgets, the sha256 refactor pin passes both sides by design (documented as a guard, not a REG) — acceptable.

Test-quality note: the fakes do not accept anything — `hotkey_factory` first calls the real `global_hotkey.parse_pause_hotkey`, and the WAV tests read the real bytes through `wave`/`array` and measure rising/falling pitch by zero crossings. The REG drives the actual callback handed to the factory and asserts the `vcv-sound` thread name, plus a negative `sound_on_trigger=False` case.

Q2 — introductions: no findings. Diff is confined to `sounds.py`, `controller.py`, `window.py`, `tests/` (36/48/199/577 lines); no new dependencies, no changes to `global_hotkey.py`/`settings.py`/`listener.py`/`tray.py`, no deleted/weakened tests, no real audio/RegisterHotKey/visible-window use in tests (off-screen 1x1 root is the documented existing pattern). Minor observations only: `pause_recorder_field` is fixed at 110 px, so a long combo (e.g. `ctrl+alt+shift+p`) could clip its keycaps; and its display follows `pause_hotkey_var` rather than the saved value, so an unsaved typed value shows as keycaps in record mode. Neither affects behaviour or the item's acceptance.

## LESSONS PROPOSED
- Gate 1 wording for the pause recorder should be pinned to the shared `TYPE_INSTEAD`/`RECORD_INSTEAD` constants in the test (`cget("text") == window.RECORD_INSTEAD`), not the literal string, so a future wording change cannot silently split the two recorders.

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE a4c6fe6

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 406916 ms)

## Item

ITEM: v3-14 Pause hotkey click-to-record in Settings + rising/falling pause/resume audio cue
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I50 + I51 (locked): (1) Settings → General Pause hotkey row uses click-to-record (reusing `widgets.hotkey_from_event`, window-only Tk `<KeyPress>`, no global hook) with a "Type it instead" fallback and Clear; (2) when `sound_on_trigger` is enabled, toggling listening via the global pause/resume hotkey plays a distinct 150 ms rising cue on resume and falling cue on pause on `vcv-sound` so the user knows the state in-game without alt-tabbing.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
1. In Settings → General, the Pause hotkey row (`v3-13`) only offers a plain text entry (`pause_hotkey_entry`) instead of the click-to-record experience the Commands tab has (`v2-03`).
2. When the user presses the global pause/resume hotkey in-game, there is no audio confirmation of whether listening just turned ON (resumed) or OFF (paused).

WANTED:
1. Pause/resume audio cues (`sounds.py` + `controller.py`):
   - `sounds.py`: generalize `click_wav()` via a shared `tone_wav(notes)` helper using the same 150 ms raised-cosine envelope (stdlib `array` + `wave`, no numpy). Add `RESUME_NOTES = ((520.0, 0.075), (780.0, 0.075))` (rising) and `PAUSE_NOTES = ((780.0, 0.075), (520.0, 0.075))` (falling), `resume_wav()`, `pause_wav()`, and `SoundPlayer.play_resume()` / `SoundPlayer.play_pause()` (same blocking `SND_MEMORY | SND_NODEFAULT` pattern, lazily cached WAVs). Keep `CUE_NOTES`, `click_wav()`, and `play_click()` byte-identical.
   - `controller.py`: when the global pause hotkey fires (`_on_global_hotkey` / hotkey trigger callback) AND `sound_on_trigger` is True, play `play_pause()` when toggling from listening → paused and `play_resume()` when toggling from paused → listening (on a `vcv-sound` daemon thread, using the existing injectable `sound_player`, never blocking `vcv-hotkey` or the listener, and swallowing any sound error). Do NOT play pause/resume cues during initial startup or `exit()`.
2. Pause hotkey click-to-record UI (`window.py`):
   - Upgrade the Settings → General Pause hotkey row to default to a clickable recorder box (`self.pause_recorder_field`, same visual style as the Commands tab's `recorder_field`: `SURFACE_2`, `BORDER`, `RADIUS_S`, showing keycaps for the saved hotkey or `"Click to record"` when empty, `"Press keys…"` while armed), plus a `"Type it instead"` / `"Record instead"` toggle button (`self.pause_type_instead_button`) that swaps to the existing `self.pause_hotkey_entry` + `self.pause_hotkey_save_button`, and keep `self.pause_hotkey_clear_button` and `self.pause_hotkey_message_label`.
   - Clicking `pause_recorder_field` arms window-only Tk `<KeyPress>` capture (reusing `widgets.hotkey_from_event`; disarming the Commands recorder first if it was armed so two recorders are never armed at once; Escape cancels recording; Tab/focus-out or switching tabs cancels cleanly).
   - When a key combo is captured in record mode: validate via `settings.validate_pause_hotkey(combo)`. If invalid (e.g. bare `"p"`), show the validation error in `ui_theme.BAD` on `self.pause_hotkey_message_label` and disarm without saving. If valid, immediately save through the existing `_save_pause_hotkey(combo)` path (which validates, applies via `_start_apply(..., closes_form=False)`, and updates the global hotkey without restarting the listener).
   - Keep `"Type it instead"` mode working identically to `v3-13` (edit `pause_hotkey_var`, click Save, Clear still works in both modes).

SCOPE: `sounds.py`, `controller.py`, `window.py`, tests. No changes to `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`.

TESTS (real CustomTkinter + real `sounds.py` WAV generation + real `settings.validate_pause_hotkey`; injected `sound_player` and `hotkey_factory` — NEVER play real audio or call real `RegisterHotKey`):
- **REGRESSION**:
  - `sounds.resume_wav()` and `sounds.pause_wav()` produce valid 150 ms WAVs distinct from each other and from `click_wav()`, and firing the global pause hotkey on `AppController` with `sound_on_trigger=True` calls `sound_player.play_pause()` on listening → paused and `sound_player.play_resume()` on paused → listening (and calls neither when `sound_on_trigger=False`).
  - Clicking `pause_recorder_field` in Settings → General arms recording and pressing a valid combo (e.g. `Ctrl+Alt+P` or `F9`) saves `pause_hotkey` to `settings.json` without restarting the listener; pressing an invalid bare key (e.g. `p`) shows `ui_theme.BAD` error and leaves `settings.json` unchanged; `Escape` cancels recording.
- `"Type it instead"` switches to `pause_hotkey_entry` + Save and `"Record instead"` switches back; Clear works in both modes.
- Arming the pause recorder disarms the Commands recorder (and vice versa); switching tabs cancels pause recording cleanly.
- Existing `tests/test_pause_hotkey_ui.py`, `tests/test_settings_tab.py`, `tests/test_sound.py`, and `tests/test_commands_recorder.py` stay green.

OUT OF SCOPE: non-hotkey actions (`v3-15`/`v3-16`), `global_hotkey.py`, `settings.py`, `listener.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; NEVER play real audio or call real `RegisterHotKey` in tests; never open the mic, send keys, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-14-pause-hotkey-recorder/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
