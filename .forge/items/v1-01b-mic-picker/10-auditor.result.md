## Q1 — Does it fix the item completely? · **PASS**

Root cause verified at file:line, not from messages:
- `settings.py:99-110` — one `_mic_problem` rule: `None` / `int >= 0` (not `bool`) / non-empty `str`; `load` wires it at `settings.py:208-213` and falls back to `MIC_DEVICE` without rewriting the file. A saved name now survives load/save (`_as_dict`, `settings.py:245`).
- `listener.py:132-155` — `resolve_input_device`: `None → (None, None)`; int via `sd.query_devices(i)` wrapped in `(sd.PortAudioError, ValueError)`, only if `max_input_channels > 0` on any host API; str → first exact MME name (dedup + first-match documented, `listener.py:119-130`). `_open_source` (`listener.py:287-297`) resolves on **every** start and turns a miss into a phraseless `warning` while opening `device=None`, so `mic_device: null` is byte-for-byte the old call and recognition is untouched (diff to `run()` is doc-only).
- `discord_clip_voice.py:69-74` — the correction: `event.get("phrase")`; the `Skipped "<phrase>": ` prefix is added only when a phrase exists, matching `controller.py:514-519`. No other consumer reads `event["phrase"]` for warnings (grep: only `controller.py`, `discord_clip_voice.py`).
- `window.py:789-849` — picker lists `Windows default` + MME names, preselects, maps display-only labels back (`(not connected)` → saved name, `device <n> (legacy index)` → int); `mic_apply_clicked` (`:842`) goes through `_start_apply` → `controller.apply_settings` (same path as the form's Save; paused stays paused, one listener). `controller.py:423-450` Refresh = one `_toggle_lock` section: stop → `reinitialize_audio()` → `input_device_names()` → restart only if it was listening, called off Tk (`window.py:851-874`). Gate notes 1–7 all present (MME names; not-connected apply test; real `_terminate/_initialize` with source cites at `listener.py:159-167`; legacy-int wrapping; first-match docstring; null unchanged; phraseless warning without prefix).

Fail-before (08): `-k MICNAME_REG` — before `dc073b7` exit 1 (`mic_device must be an integer device index or null`), after `e345c16` exit 0. I additionally verified the correction's own regression by hand on a `git archive bccff1b` copy in temp: `test_the_console_wrapper_prints_a_phraseless_warning` fails there with `KeyError('phrase')` (right defect), and `test_importing_listener_does_not_query_the_host_api` fails with the import-time `sd.default.hostapi` RuntimeError — both genuine, not tautologies.

Tests I ran:
- `py -3 -m pytest -q tests/test_mic_picker.py` → **28 passed** (9.08 s)
- `py -3 -m pytest -q` → **152 passed** (53.43 s)
Repo left clean (`git status` only the runner's `.forge` unknowns); no stream/mic/key touched (conftest's `no_real_io` stayed empty).

**Test-quality note:** no mock of the thing under test. Device enumeration/`check_input_settings` are the real library (`check_input_settings` = `Pa_IsFormatSupported`, sounddevice.py:693, opens no stream), and every input is pinned at 16000/1/int16. The `Recorder` fakes only capture the `device=` kwarg; the real openability is pinned separately by `check_input_settings`, so they are capture stubs, not accept-anything oracles. Replacing the old `sd._initialized == 1` assert with call counts is correct — I confirmed `_terminate`/`_initialize` are balanced (sounddevice.py:2938/2954), so the counter cannot distinguish "ran" from "skipped". L18 guards ("not built yet", `pytest.fail`, no import of added names) hold on the pre-fix tree.

## Q2 — Findings by severity

**Blocker/major:** none.

**Minor**
1. `controller.py:444-445`: the stop-failed early return skips `_notify()`; `apply_settings` notifies on the same path (`controller.py:397-421`). Tray can show "listening" until the stale run's `stopped`/`_note_end` notifies. Unlikely (2 s join miss).
2. `controller.py:446-448`: if `reinitialize_audio()`/`input_device_names()` raises, the listener stays stopped and `_notify()` never runs (the window catches it into `MIC_UNREADABLE`, the tray does not). A `try/finally: self._notify()` would close it. Only on a PortAudio failure; recoverable by toggling Listening.
3. `window.py:682` (`form_save_clicked`) does not check `self.refreshing`, so a form Save can overlap a Refresh. `_toggle_lock` keeps the controller consistent, but the two notices/`mic_message` can interleave.
4. `window.py:822-826`: a legacy int always renders `device <n> (legacy index)`, even if a name matches; Gate note 5 only mandates that label "without a matching name". Display-only, Apply keeps the int — report, not a defect.
5. The console test asserts the phraseless message appears but not the exact `Warning: <message>` line; a regression to `Skipped "None": …` would pass. Gate note 7's "no `<phrase>: ` prefix" is pinned exactly only in the controller test.

## LESSONS PROPOSED
- `warning` events may have **no** `"phrase"` (the mic fallback); every consumer must use `event.get("phrase")` and prefix conditionally. Evidence: the v1-01b reject was exactly `discord_clip_voice.py`.
- [runner] A correction's fail-before must select the regression test of the **rejected finding**, not only the item's original `REG_` test: 08 ran `-k MICNAME_REG` on the console-KeyError correction, so that test (and the mid-item `input_host_api` test, absent at `dc073b7`) was never runner-proven; I had to prove it by hand.

VERDICT: ACCEPT
