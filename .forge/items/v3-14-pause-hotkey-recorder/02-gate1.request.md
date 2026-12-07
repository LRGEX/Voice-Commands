# Gate 1 request — item v3-14-pause-hotkey-recorder (2026-12-07T18:55:23.877Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-14 pause hotkey click-to-record (Settings → General) + rising/falling pause/resume cue — TIER 1, CODE, single investigator

SYMPTOM                       (both reproduced, real code, no mocks of the libraries)
1) Repro: OS-temp script builds a real StatusWindow on a withdrawn CTk root + real AppController, opens Settings, sends a window KeyPress:
   pause_recorder_field False · pause_type_instead_button False · pause_hotkey_entry grid_info=True value='ctrl+alt+p'
   root <KeyPress> binding '' -> after generating F9: '' ; pause_hotkey_var still 'ctrl+alt+p'   (exit 0)
2) Repro: real AppController, injected FakeHotkey + FakeSound(play_click/play_pause/play_resume), settings pause_hotkey=ctrl+alt+p:
   sound_on_trigger=True  after PAUSE  -> listening=False sound.calls=[]
   sound_on_trigger=True  after RESUME -> listening=True  sound.calls=[]
   sound_on_trigger=False same, sound.calls=[]
   sounds has resume_wav False · pause_wav False · SoundPlayer.play_resume False
Baseline: `py -3 -m pytest -q -rf tests/test_sound.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py` = 32 passed, 40.5 s.

ROOT CAUSE
A) UI: the row is entry-only. window.py:1166-1197 builds pause_hotkey_entry (col 1) + Save (col 2) + Clear (col 3) + message label (row 11); there is no pause recorder widget and no <KeyPress> bind on any Settings path — the only recorder is the Commands one (window.py:2156 start_recording, :2190 _bind_recorder, :2215 _on_recorder_key, :2249 _refresh_recorder_ui; field built at :1662-1675). MEASURED by the script above + grep.
B) Audio: sounds.py:41 CUE_NOTES, :55 click_wav, :85 play_click are the whole module (no tone_wav, no pause/resume notes). controller.py:460 hands the hotkey a callback that is plain `self.toggle` (controller.py:401-410: stop_listener/start_listener, no sound), and the only `SOUND_THREAD` spawns are the fired-command click (controller.py:835) and the Settings Test button (controller.py:895). MEASURED: 0 player calls in both toggle directions with sound_on_trigger=True.
MEASURED supporting facts: click_wav() = 4844 bytes, 2400 frames @16000 Hz = 150.0 ms, sha256 361fa8f2bab04f348d91f9d6e774f12350049d54d04749c8aa1034a3d6bf7ca0; the proposed tone_wav formula gives 2400 frames / peak 16383 for all three, zero-crossings first/second half click 98/148, resume 78/116, pause 116/78 (rising vs falling is measurable that way). settings.validate_pause_hotkey: 'p' -> "key 'p' needs a modifier (ctrl, alt, shift or win)"; 'f9'/'ctrl+alt+p'/'ctrl+enter'/'ctrl+alt+shift+p' -> None; 'ctrl+-', 'ctrl+,' -> "unknown token" (the pause parser has no punctuation VKs — an expected refusal, not a bug).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
1 sounds.py: `tone_wav(notes)` (the existing `_fade` + array/wave loop moved verbatim), `click_wav()` = `tone_wav(CUE_NOTES)`, add RESUME_NOTES/PAUSE_NOTES/`resume_wav()`/`pause_wav()`; SoundPlayer keeps `play_click()` unchanged and adds `play_resume()`/`play_pause()` via one lazy `self._wavs` cache + the same blocking `SND_MEMORY|SND_NODEFAULT` call. Pin click_wav byte-identity with the sha256 above.
2 controller.py: new `_on_global_hotkey()` (was = self.listening -> self.toggle(); if sound_on_trigger and not _closed and self.listening != was: spawn `vcv-sound` daemon running `play_resume()`/`play_pause()` in try/except Exception: pass) and pass it instead of `self.toggle` at controller.py:460. Do NOT put the cue in `toggle()`: window.py:3410 (header switch) and tray.py:154 call it too.
3 window.py: build `self.pause_recorder_field` in the pause_row at column 1 (SURFACE_2/BORDER/RADIUS_S, keycaps or "Click to record", "Press keys…" armed) + `self.pause_type_instead_button`; swap with `grid_remove()`/`grid()` (L64), keep entry/Save/Clear/message label and the typed path `_on_pause_hotkey_save`/`_save_pause_hotkey` (window.py:3541/:3551) untouched; add `pause_recording` + `_bind_pause_recorder`/`_stop_pause_recording`/`_on_pause_recorder_key` (Escape cancels; `widgets.hotkey_from_event`; `settings.validate_pause_hotkey`; invalid -> ui_theme.BAD on pause_hotkey_message_label, disarm, no save; valid -> disarm then `_save_pause_hotkey(combo)`) and `_refresh_pause_recorder()` called from `_render_pause_hotkey` (window.py:3587). Mutual disarm: `start_recording` (:2156) and stacking site `_on_tab_changed` (:1336, the existing `_stop_recording()` at :1340), `hide()` (:698), `close()` (:706).
4 REGRESSION tests (real CTk/sounds/settings, injected sound_player + hotkey_factory, never real audio/RegisterHotKey; real Tk KeyPress needs its own mapped 1x1 off-screen root like tests/test_commands_recorder.py:59-80; pre-fix failure must be a boolean/message assertion via `getattr`/`hasattr`, never direct attribute access):
   - tests/test_sound.py: resume_wav/pause_wav exist, parse as mono 16-bit 16 kHz 2400 frames, differ from each other and from click_wav (bytes) and rise/fall (half zero-crossings 78<116 / 116>78); click_wav sha256 unchanged.
   - tests/test_pause_hotkey.py: FakeHotkey.fire() with sound_on_trigger=True -> player calls "pause" then "resume"; with False -> no call; listener starts unaffected.
   - tests/test_pause_hotkey_recorder.py (NEW): arm via the field's `<Button-1>` binding, real KeyPress -> settings.json pause_hotkey updated, listener start count unchanged; bare 'p' -> BAD message + file bytes unchanged; Escape cancels; Type it instead / Record instead swap entry vs field and Clear works in both; arming pause disarms the commands recorder and vice versa; tab switch cancels.
   Run: `py -3 -m pytest -q -rf tests/test_sound.py tests/test_pause_hotkey.py tests/test_pause_hotkey_recorder.py tests/test_pause_hotkey_ui.py tests/test_settings_tab.py tests/test_commands_recorder.py`
   Must stay green: those six (32 baseline tests in the four existing ones) + `tests/test_controller.py`, `tests/test_packaging.py` (no new module is added, so the three module lists stay as they are).

ALTERNATIVES CONSIDERED
- Cue inside `toggle()` (one line): rejected — the header switch (window.py:3410) and the tray Pause item (tray.py:154) share it, so a GUI click would beep too; the spec is the global hotkey only.
- Reuse the Commands recorder's flag/handler (`self.recording`, `_on_recorder_key`) for the pause row: rejected — that handler writes `hotkey_var` and repaints the command card (`_refresh_recorder_ui`), so it would corrupt the open editor form; a separate flag + handler plus explicit mutual disarm is smaller and testable.
- Cue inside `start_listener`/`stop_listener`: rejected — it would fire on startup, exit(), the tray and every settings apply (the item forbids startup/exit cues).

RISK / BLAST RADIUS
Must NOT change: click_wav/play_click bytes and threading (sha256 pin), the typed path `_on_pause_hotkey_save`/`_on_pause_hotkey_clear`/`_save_pause_hotkey` (5 v3-13 tests depend on the var + message label), `_pause_hotkey_entry_focused` semantics, the Commands recorder, and global_hotkey.py/settings.py/listener.py/tray.py. Watch: a second root `<KeyPress>` binding on the Settings tab eats keys globally if any disarm site is missed (:1336 :698 :706); a `<FocusOut>` cancel must be idempotent (the toggle button steals focus before its command runs); `_render_pause_hotkey` returns early while `apply_running`, so the field may show the old keycaps until the apply lands (same as the entry today); the cue must never delay `vcv-hotkey`/the listener and must stay silent when sound_on_trigger is False; the field width must fit the row (~110-150 px) so the Clear button does not clip.

QUESTION FOR ARCHITECT
The toggle button's wording: exactly the item's `"Type it instead"` / `"Record instead"`, or the existing shared constants `TYPE_INSTEAD`/`RECORD_INSTEAD` (window.py:173-174 = "Type it instead" / "Record it instead") so both rows read identically — which one should the test pin?

## LESSONS PROPOSED
- A pause/resume cue belongs on a hotkey-only callback, not on `controller.toggle()`: window.py:3410 (header switch) and tray.py:154 share `toggle()`, so cueing inside it silently adds audio to both (measured by grep; item wording says "global pause hotkey" only).
- `click_wav()` needs a byte pin to survive any `tone_wav()` refactor: 4844 bytes / 2400 frames @16 kHz / sha256 361fa8f2…ca0 (measured 2026-12-07 on this tree).
- A test that must see a REAL Tk KeyPress needs a mapped off-screen 1x1 root (a withdrawn root never takes focus) — see tests/test_commands_recorder.py:59-80; the pause-recorder test needs the same gate exception.
```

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
The runner writes .forge/items/v3-14-pause-hotkey-recorder/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
