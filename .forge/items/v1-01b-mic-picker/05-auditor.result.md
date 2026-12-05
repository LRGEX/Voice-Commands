## AUDIT — v1-01b mic picker

### Q1 — Does it fix the item completely? **PASS (core), one consumer missed**
- **`mic_device` type + validation** — PASS. `settings.py:48` (`int | str | None`); `_mic_problem` (`settings.py:99-112`) accepts null / int ≥ 0 (bool rejected) / non-empty str, everything else → error + default at `settings.py:210-213`. `save`/`load` round-trip tested.
- **One resolver, called at every start** — PASS. `listener.resolve_input_device` (`listener.py:125-149`): null → `(None, None)`, int honoured only when `max_input_channels > 0` (any host API), name matched exactly on the chosen host API with the documented first-match rule. Called in `_open_source` (`listener.py:279-290`) on every `run()`; a warning is a `warning` event and `device=None`.
- **Host API** — PASS. `INPUT_HOST_API = sd.default.hostapi` (`listener.py:71`); I measured hostapi 0 = **MME**, 39 devices / 12 inputs, first `query_devices()` 0.16 ms in a fresh process. MME names are 31-char truncated (`'Microphone (HyperX Cloud III S '`), as the gate accepted.
- **Picker/Apply/Refresh** — PASS. `window.py:418-437` (menu + Refresh + Apply), labels mapped back to settings in `_render_microphone` (`window.py:782-821`), `mic_apply_clicked` (`window.py:835`) reuses `_start_apply → controller.apply_settings` (same pause/restart path). Refresh goes through `controller.refresh_input_devices` (`controller.py:423-451`): under `_toggle_lock`, stop → `reinitialize_audio` → read → restart only if it was listening; the worker is `DEVICES_THREAD`, result via queue. Cited sounddevice lines (`:2918/_initialize`, `:2946/_terminate`, `:462`) are correct in the installed 0.5.6.
- **Recognition unchanged**, `null` still `device=None` byte for byte.

### Tests I ran
- `py -3 -m pytest -q tests/test_mic_picker.py` → **19 passed** (4.85 s).
- `py -3 -m pytest -q` → **143 passed** (49.3 s), 1 pre-existing warning.
- Fail-before file: before exit 1 at `assert errors == []` ("mic_device must be an integer…"), after exit 0. That is the **right** defect (pre-fix name rejection), and the same test also pins the resolver (`seen_device(config) == index`), so it would catch re-introduction.

### Test-quality note
The `Recorder` stub accepts any kwargs, but the assertion on the recorded `device` would catch a name/str being passed — acceptable. Minors: the "<100 ms" test times a **second, warm** `input_device_names()` call (the first enumeration already ran inside `show_commands_tab`), not the cold main-thread call; and the safety guard "never re-init under a stream whose stop missed its budget" (`controller.py:432-436`) has no test of its own (L40).

### Q2 — Does it introduce anything?
**major (REJECT)**
- `discord_clip_voice.py:66-67` still does `event["phrase"]` for every `warning`. The new mic warning (`listener.py:286`) has **no** `"phrase"`, so the console wrapper (`Start-Console.bat`) raises `KeyError: 'phrase'` and exits with a traceback instead of running on the Windows default mic. Reproduced with the real listener event: `{'type':'warning','message':"microphone 'Microphone (gone)' not found…"}` → `CONSOLE CRASH KeyError: 'phrase'`. Only `controller.py:512-518` was updated; this sibling consumer was missed. Needs the same `event.get("phrase")` handling (and its "Skipped …" wording) plus a test — currently the suite never feeds a phrase-less warning through `discord_clip_voice.main`'s loop.

**minor**
- `listener.py:171` event docstring still documents `warning` as always `{"phrase": str, "message": str}`; the mic warning contradicts it.
- `controller.refresh_input_devices` clears `self.warnings` via the restart (`_start_locked`), so a Refresh hides an existing mic warning without a new one being emitted.
- The warm-call timing noted above.

## LESSONS PROPOSED
- A new event shape must be checked against **every** consumer, not just the one the item names: v1-01b's phrase-less mic warning crashed `discord_clip_voice.py:66-67` (`KeyError 'phrase'`) while only `controller.py` was updated — grep the event type across production files.
- A "Tk thread never blocked" pin must time the first (cold) call at the real call site; timing a second call after the window already enumerated proves less than the note claims (v1-01b accepted a warm 0.2 ms measurement).

VERDICT: REJECT: major — the phrase-less microphone warning crashes the console wrapper (`discord_clip_voice.py:66-67`, `KeyError: 'phrase'`) instead of falling back to the default mic; `controller.py` was fixed but this consumer was missed.
