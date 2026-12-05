## What changed
- `discord_clip_voice.py` — `warning` uses `event.get("phrase")`; a phrase-less mic warning prints `Warning: <message>` instead of raising `KeyError`. Pinned by `test_the_console_wrapper_prints_a_phraseless_warning`.
- `listener.py` — the host API is now the lazy `input_host_api()` (no `sd.default.hostapi` `_check` at import, so a box with no audio can still start the app); event docstring says `phrase` may be absent.
- `window.py` — `_start_apply(closes_form=...)`: a mic Apply keeps an open command draft; a successful Apply clears the stale mic notice; a Refresh keeps the un-applied pick; `refreshing` cannot stick after `close()`.
- `tests/test_mic_picker.py` — 9 new tests (console consumer, re-init call counts, stop-before-reinit order, restart-only-if-listening, lazy import, cold device read, `check_input_settings`, refresh keeps pick/clears notice, draft survives); removed the vacuous `sd._initialized == 1` and the warm-call timing. `tests/test_settings.py` follows the renamed host-API accessor.

## Test radius
- `py -3 -m pytest -q` → **152 passed** (143 before, +9), 1 pre-existing warning.
- `py -3 -m pytest -q tests/test_mic_picker.py` → 28 passed.
- `py -3 -m pytest -q tests/test_mic_picker.py -k MICNAME_REG` → 1 passed, exit 0.
- Mutation check in an OS-temp copy: re-init deleted / moved before the stop / always-restart / console `event["phrase"]` / form-closing mic Apply / dropped refresh pick / uncleared notice / eager host-API read — **8/8 made the intended test fail**.

## Findings closed (correction round)
- **major** (06) refresh invariants unpinned → 3 tests: `(False, 0)` recorded at the re-init call, `sd._terminate`/`sd._initialize` counted 1/1, paused Refresh stays paused with no listener.
- **major** (05) console wrapper `KeyError: 'phrase'` → fixed + test through real `main()`.
- **minor** `INPUT_HOST_API` import failure → lazy `input_host_api()` + fresh-process import test.
- **minor** mic Apply discards an open draft → `_apply_closes_form=False` for the picker + test.
- **minor** Refresh drops an un-applied pick → previous label re-selected if still listed + test.
- **minor** `mic_message` never clears → cleared on a successful Apply + test.
- **minor** `refreshing` sticks on exit → reset in `close()`.
- **minor** Refresh clears warnings → not changed: re-init requires the stream closed; the restarted run re-emits its mic warning at start, and a paused app has no run whose warning could remain.
- **minor** `sd._initialized == 1` comment; warm timing; false `check_input_settings` doc claim → replaced by call counts, a cold subprocess read test, and an actual `check_input_settings` pin.
- **minor** listener `warning` docstring → now documents the optional phrase.

## LESSONS PROPOSED
- A new event shape must be checked against every consumer: `controller.py` learned the optional `phrase`, `discord_clip_voice.py` kept `event["phrase"]` and crashed — grep the event type in all production files, not just the item's.
- Pin a gate's stated order by recording the state at the guarded call (listening flag + live threads at re-init), and count the API calls: a balanced global counter (`_initialized == 1`) passes with the call deleted.

REGRESSION: test_a_saved_microphone_name_resolves_to_its_index_at_start_MICNAME_REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_mic_picker.py -k MICNAME_REG
DONE e345c16
