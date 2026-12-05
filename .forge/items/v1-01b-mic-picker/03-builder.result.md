All green and committed. Final report:

## What changed
- **`settings.py`** — `mic_device: int | str | None`; one rule (`_mic_problem`): `null` | index ≥ 0 (not bool) | non-empty name; anything else → `mic_device must be a device name, a device index or null, using the default` + `None`. `load` stays the only validation place; files are never rewritten.
- **`listener.py`** — `INPUT_HOST_API = sd.default.hostapi` (MME: measured, the only host API whose every input accepts 16000/1/int16 — WASAPI `-9997`, WDM-KS `-9994`), `_input_devices()`, `input_device_names()` (deduped, first match wins — MME truncates at 31 chars), `resolve_input_device()` (`null`→`(None,None)`; int honoured on any host API only while `max_input_channels>0`, `PortAudioError`/`ValueError` wrapped; name → exact input index on MME, else warning `microphone '<name>' not found, using the Windows default`), `reinitialize_audio()` (`sd._terminate()`+`sd._initialize()`, sounddevice.py:2918/2946). `_open_source` resolves at **every** start, emits `{"type":"warning","message":…}` before `listening`, and passes `device=index`; recognition untouched.
- **`controller.py`** — warning `event.get("phrase")` (root cause 2: controller.py:484 swallowed phraseless warnings into `errors`; prefix kept only when a phrase exists) + `refresh_input_devices()`: one `_toggle_lock` section, stop (refused if the stop missed its budget → no re-init under an open stream), re-initialize, read, restart only if it was listening.
- **`window.py`** — Microphone section in the Commands tab: `CTkOptionMenu` ("Windows default" + MME input names), `Refresh`, `Apply`; display-only labels map back to the saved value (`<name> (not connected)` → the name, `device <n> (legacy index)` → the int); Apply reuses `_start_apply`/`apply_settings` (one listener, paused stays paused); menu rebuilt only when `(saved, names)` changes; Refresh on `vcv-devices`; list read on Tk only (0.2 ms query; the 262 ms sounddevice import is paid at listener import).
- **tests** — new `tests/test_mic_picker.py` (19); `test_settings.py` (`"0"`→`3.5`, new message; the mic-stream test used output-only index 4 → a real input index).

## Test radius (all after the fix)
- `py -3 -m pytest -q` → **143 passed** (124 before), 1 unrelated warning.
- `py -3 -m pytest -q tests/test_mic_picker.py` → 19 passed (6× in a row, stable).
- `… tests/test_settings.py tests/test_listener.py` → 44 passed; `… tests/test_mic_picker.py tests/test_commands_editor.py tests/test_window.py` → 50 passed (3×).
- `py -3 -m pytest -q tests/test_mic_picker.py -k MICNAME_REG` → 1 passed, exit 0. Fail-before was observed by hand before the fix: plain `AssertionError: assert ['mic_device … using the default'] == []`.

Gate note 3: the device list is fixed — PortAudio builds it inside `Pa_Initialize` (sounddevice.py:2918, called at :2973) and only `Pa_Terminate`+`Pa_Initialize` (:2946) refreshes it (measured 57 ms warm, 262 ms cold), so Refresh re-initializes through the one apply path, off Tk, never under a stream. Note 2/5/6/7 pinned by tests; note 1 followed (MME names everywhere).

## DOCS FOR ARCHITECT (CLAUDE.md wording)
- Settings line: "`mic_device` is `null` (Windows default), a device **name** (what the picker saves; `listener.resolve_input_device` turns it into an index at every listener start, first match on `listener.INPUT_HOST_API` = MME) or a legacy int index (honoured only while it is an input device)."
- Window line: "Commands tab also holds a Microphone section: `Windows default` + the MME input names, Apply (same apply path as Save; paused stays paused) and Refresh (`vcv-devices`: stop → `Pa_Terminate`/`Pa_Initialize` → re-read → restart if it was listening). `"<name> (not connected)"` and `"device <n> (legacy index)"` are display only."
- Warnings: "a `warning` event may omit `phrase` (the microphone warning); the message is kept unprefixed."

## LESSONS PROPOSED
- PortAudio's device list is read once at `Pa_Initialize` (sounddevice.py:2918); a hot-plugged mic needs `sd._terminate()`+`sd._initialize()` (:2946), 57 ms warm / 262 ms cold — never on Tk, never under an open stream.
- `CTkOptionMenu.set()` validates nothing and runs no command (ctk_optionmenu.py:385-395) while a dropdown pick runs it (:365-375): labels that are not real values must be mapped back by the caller.
- A window's first paint after a state change includes `_clear()`'s `gc.collect()` (measured 85–147 ms on a fresh root in the full suite), so "Tk never blocked" tests must drain once before timing.

REGRESSION: test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_picker.py -k MICNAME_REG
DONE bccff1b
