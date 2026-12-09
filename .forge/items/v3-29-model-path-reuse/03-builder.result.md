Final state verified: regression test passes post-fix, tree clean except runner-owned `.forge` files that were already dirty before this run.

## What changed

- **`controller.py`** (fix)
  - `_request_model` (line ~1009): a live load is still returned, but when `_model_path != model_path` it now retargets the SAME `vcv-model` thread (sets `_model_path`, clears `_model`/`_model_error`/`_model_loaded`). No second thread, no join on the Tk thread.
  - `_load_model_in_background` (line ~1030): `while True` around the load; after every load it re-checks `_model_path` under `_model_lock` in BOTH the success and `except` branches, discards a superseded result and loads the new path on the same thread. If `use_model` made the path `_ANY_MODEL`, it discards the outcome and returns (never passes `_ANY_MODEL` to `resolve_model_path`). `_model_thread = None` only on loop exit.
  - `_load_model` (line ~1075): request+join in a loop, returns only for its own path (`_ANY_MODEL` included) and raises only for its own path's finished error; a superseded caller re-requests its path (Gate 1 tie-break).
- **`tests/test_model_path_reuse.py`** (new): fake `controller.Model` factory (tagged object per path, per-path blocking Event/failure), no window/mic/Vosk. 3 defect tests + 2 pins.

## Test radius (commands + counts)

- `py -3 -m pytest -q tests/test_model_path_reuse.py` — pre-fix: **3 failed, 2 passed** (all by assertion: A returned/held for B, "A could not be opened" reported, `_load_model(B)` returned A). Post-fix: **5 passed** (0.4 s).
- `py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG` — **1 passed, 4 deselected**.
- `py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_settings_tab.py` — **31 passed** (67 s).
- `py -3 -m pytest -q tests/test_controller.py tests/test_model_path.py tests/test_app.py tests/test_listener.py tests/test_mic_auto_reconnect.py` — **52 passed** (21 s).
- `py -3 -m pytest -q` (whole suite) — **596 passed, 2 skipped** (709 s). No pre-existing reds.

No typecheck configured in this project (README/CLAUDE.md list pytest only).

## Notes

- First commit `ab59987`'s body lost backticked identifiers (bash ran the backticks as command substitution). No amend per the law; the code, test and this report carry the full facts.
- Only pre-existing runner dirt remains under `.forge/**` (untouched by me).

## LESSONS PROPOSED

- `[runner]` A `git commit -m "…"` body with backticks runs command substitution and silently strips identifiers (`ab59987` lost `_request_model`, `_model_path`); write the message to a file and use `git commit -F`.
- `[runner]` `pytest -k` matches any title substring: a token shared by several tests makes a "one test" REGRESSION-CMD select them all (`-k V329REG` selected 3); label only the regression test.

REGRESSION: test_a_load_for_another_path_is_never_reused_V329REG
REGRESSION-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py -k V329REG
NEW-TESTS-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py
DONE caa23f6
