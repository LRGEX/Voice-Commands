## AUDIT — v1-01b mic picker (adversarial, second auditor)

**Q1 — does it fix the item? PASS.**
Root cause verified myself: pre-fix `settings.py` accepted only `int`, so a saved name was rejected and `listener.py:287` fed an unstable index straight to `RawInputStream`. The name→index path now exists on every path that shares it: `resolve_input_device` (`listener.py:125-149`) is called at each start in the one stream-opening site (`listener.py:283-290`); `settings._mic_problem` (`settings.py:99-113`, applied at `settings.py:210-213`) accepts null / int ≥ 0 / non-empty str; `discord_clip_voice.py:31` and `controller.build_listener` (`controller.py:50-53`) both reach it through `Listener`, and `grep RawInputStream` shows exactly one production call site. Only MME is listed/resolved (`listener.py:69-72,115-149`); I re-measured the premise the design rests on with the real API (no stream): every MME input accepts 16000/1/int16 while WASAPI returns `-9997` and WDM-KS `-9994` — the comment's claim holds. Legacy int is only honoured when `max_input_channels > 0` (Gate note 5); `null` still yields `device=None` byte for byte; no recognition change.

**Tests I ran** (`py -3 -m pytest -q`, this PC's real devices):
- `tests/test_mic_picker.py tests/test_settings.py` → **57 passed**
- `tests/test_window.py tests/test_controller.py tests/test_tray.py` → **36 passed**
- `tests/test_listener.py tests/test_multi_command.py tests/test_app.py` → **18 passed**
- `tests/test_commands_editor.py tests/test_model_path.py` → **19 passed**
- Cold timing (fresh process): `import listener` 440 ms, first `input_device_names()` **0.1 ms** — so the Tk-thread read is genuinely cheap and the 262 ms is the pre-existing import, as claimed.
- I did not re-run fail-before; `04-failbefore.result.md` shows the regression failing at `assert errors == []` (old "must be an integer" error) and passing after — it fails for **this** defect, not a tautology.

**Test-quality note — the new feature's riskiest path is effectively untested.** In a temp worktree at `bccff1b` (removed) I mutated `controller.refresh_input_devices` (`controller.py:423-451`) and ran `tests/test_mic_picker.py` (19 tests):
1. deleting `reinitialize_audio()` (`:446`) → **19 passed**
2. moving `reinitialize_audio()` *before* `_stop_locked()` (the exact "never re-initialize under an open stream" rule, `:444-446`) → **19 passed**
3. `failed = not self._start_locked()` — always restart, so a Refresh while *paused* silently starts the listener → **19 passed**

So all three conditions Gate 1 note 3 singled out are unpinned, and `tests/test_mic_picker.py:485` (`assert sd._initialized == 1`) is presented as proof of the terminate/initialize pair but is vacuous — the counter is 1 whether or not the re-init runs. The Refresh test does pin good things (list adoption: a mutant that discards the list fails; one listener thread; <100 ms drains), but a regression here would ship a Refresh that re-reads a frozen list or, worse, silently resumes listening (Alt+C in-game) with a green suite. Two supporting contract checks that *would* be cheap: count `sd._terminate`/`_initialize` calls (they are already spied on by the balance assert), and assert a paused controller is still paused after a refresh. Also `tests/test_mic_picker.py:9-13` claims "`check` calls (`check_input_settings` …)" that the file never makes — a small false doc claim (the item explicitly allows `check_input_settings`, so the pin is available).

**Q2 — findings by severity**
- **major** — the three unpinned `refresh_input_devices` invariants above (demonstrated by mutants, not guessed).
- **minor** — `INPUT_HOST_API = sd.default.hostapi` (`listener.py:72`) runs at import and `_check`s `Pa_GetDefaultHostApi` (sounddevice.py:2238-2240): on a box with no host API, `import listener` now raises, so the app cannot even start. Not reachable here (MME=0), but it is a new import-time failure mode.
- **minor** — a mic Apply with the command form open goes through `_finish_apply` → `_close_form()` (`window.py:735-737`) and discards the draft; the editor's Save at least means "I'm done".
- **minor** — Refresh re-renders the picker from the saved setting (`window.py:789-820`), silently dropping an un-applied pick; `mic_message` never clears; `refreshing` sticks at True (buttons disabled) if the app exits mid-change; every Refresh stops/restarts the listener and clears `warnings` (`_start_locked` reloads the file, `controller.py:186-199`).
- **minor** — `tests/test_mic_picker.py:485` comment overstates what the assert proves (see above).
- No scope creep beyond `settings/listener/controller/window` + tests; no new deps; `CLAUDE.md`/`.forge/`/`.bat`/model untouched; no real mic, keys, dialogs or APPDATA writes (the `Recorder` fake only records `device=`, and the resolved value is asserted to be the real MME index, so it is not an accept-anything oracle).

## LESSONS PROPOSED
- A test that asserts a global counter is "1 again" after a balanced `_terminate()`/`_initialize()` proves nothing; count the calls (or assert the intermediate 0) — `tests/test_mic_picker.py:485` stayed green with `reinitialize_audio()` deleted.
- When a gate names an ORDER (stop → re-init → read → restart if listening), mutate each clause in a temp worktree before accepting: all three reorderings of `refresh_input_devices` passed the full new test file.

VERDICT: REJECT: major — `refresh_input_devices` re-init, stop-before-reinit and restart-only-if-listening are all unpinned (mutants pass 19/19), and `sd._initialized == 1` is a vacuous substitute for the pin.
