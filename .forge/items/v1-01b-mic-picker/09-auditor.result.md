## AUDIT — v1-01b mic picker (round 3, correcting diff bccff1b..e345c16)

**Q1 — the correction fixes the blocker, and the item as a whole holds: PASS.**

The blocker from audit 06 was `discord_clip_voice.py` indexing `event["phrase"]` on every `warning`, while the new microphone warning has no `phrase` (`listener.py:292-294` emits `{"type":"warning","message":…}` only). Root cause verified myself: `grep '\["phrase"\]'` over production code now shows only the `listening`/`triggered`/`ignored` branches (which always carry it); both `warning` consumers tolerate the absence — `controller.py:520-527` (already fixed in bccff1b) and `discord_clip_voice.py:67-74` (`event.get("phrase")`, prints `Warning: …` with no prefix, Gate note 7). No other reader of a warning exists (tray/window read the controller snapshot, not events). The underlying item logic is unchanged by this diff and matches the design/notes: resolver at `listener.py:132-146`, called at every start in the one stream site (`listener.py:288-297`); lazy host API `listener.py:69-77` (no import-time `Pa_GetDefaultHostApi`); settings rule `settings.py:99-113,210-213`; refresh order stop→re-init→read→restart-if-listening under `_toggle_lock` (`controller.py:423-453`); "(not connected)" / legacy labels map back to the saved value (`window.py:814-826,836-840`), first-match documented (`listener.py:135-138`), `null` still `device=None`.

**Commands + results (run myself, real devices/model):**
- `py -3 -m pytest -q tests/test_mic_picker.py` → **28 passed** (was 19)
- `py -3 -m pytest -q` → **152 passed** (54 s)
- Fail-before `08-failbefore.result.md`: the regression fails on the pre-fix tree at `assert errors == []` with the old "mic_device must be an integer…" error and passes after — it fails for **this** defect (name support), not a tautology. It only selected `-k MICNAME_REG`, so the correction's own test has no runner fail-before; I established that by mutation instead.
- Mutation checks on a read-only `git archive` copy of e345c16 in OS temp (junction to the model, removed after): deleting `reinitialize_audio()` → `test_refresh_terminates_and_reinitializes_portaudio_once` FAILED; moving it before `_stop_locked()` → `…stops_the_stream_before…` FAILED; `failed = not self._start_locked()` → `…refresh_while_paused…` FAILED; restoring `event["phrase"]` → `…console_wrapper…` FAILED; `_mic_choice` returning the raw label → `…not_connected…` FAILED. The round-2 majors are now genuinely pinned, and `sd._initialized == 1` is gone.

**Test-quality note:** the console test fakes `build_listener` with a `FakeListener`, so by itself it would not prove the real producer's event shape; that gap is closed by `test_a_missing_microphone_warns_and_the_run_uses_the_default` (real `Listener`, exact `{"type":"warning","message":…}`) plus the controller test. No accept-anything fake of an external API; the `Recorder` fake only records `device=` and its value is asserted to be the real MME index.

**Q2 — findings by severity:**
- No blockers or majors. No scope creep (diff touches only `settings/listener/controller/window/discord_clip_voice` + tests); no new deps; `CLAUDE.md`, `.forge/`, `.bat`, model untouched; no real mic/keys/APPDATA; recognition logic and `device=None` path unchanged; the docstring line about `check_input_settings` is now true.
- **minor** — `_mic_choice()` (`window.py:836-840`) falls back to returning the raw label when `_mic_values` has no entry; if Apply were reachable before the first picker render it would save `"Windows default"` as a device name. Unreachable today (the Commands tab reads `mic_names` before the button can be clicked), but a defensive guard would be cheap.
- **minor** — `_apply_closes_form` is never reset (harmless: every `_start_apply` sets it).
- **minor** — every Refresh restarts the listener and clears `last_trigger`/`warnings` via `_start_locked`; acceptable per Gate note 3, just noting it.

## LESSONS PROPOSED
- A new OPTIONAL key in a shared event schema must be traced through every consumer: the item fixed `controller` but missed `discord_clip_voice.py`, and only a grep of `["phrase"]` across production code found it.
- Pair a test that fakes the producer (`build_listener` → `FakeListener`) with a real-producer test of the same event shape, or the contract is only assumed.

VERDICT: ACCEPT
