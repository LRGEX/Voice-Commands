ITEM: v3-29-model-path-reuse — a model request for a DIFFERENT path must not reuse an in-flight load of another path
TIER: 1
KIND: code
USER-SPEC: user "aproved" 2026-12-09 (backlog bug from v1-01a; first item on `opencode-go/deepseek-v4.1-flash`, provider trial)
SYMPTOM: `controller.AppController._request_model(model_path)` (`controller.py:999-1020`) returns the running `vcv-model`
  thread whenever one is alive (`controller.py:1009-1010`), WITHOUT checking that it loads the SAME `model_path`. A request
  for path B while path A is loading gets A's thread; when it ends, `_model_path` is A, so the caller that waited for B
  gets model A (or A's error). Known edge recorded at v1-01a (ledger Metrics, 2026-12-05).
REPRO: with a fake `Model` whose load for path A blocks on an Event, call `_request_model(A)`, then `_request_model(B)`
  while A is still loading; release A; observe the model held for B is A's (or `_model_path == A`).
EXPECTED:
1. A request for the SAME path while it loads still returns the running thread (one load, never two — keep this).
2. A request for a DIFFERENT path while another load runs ends with the model for the NEW path loaded and held. The
   stale load's result must never be stored as the current model (e.g. a generation counter, or chain: wait/then load).
3. The Tk thread never waits on a load (CLAUDE.md: the editor only checks state); the ONE-`Model`-at-a-time rule stays.
4. `_ANY_MODEL` behaviour and `_load_model` error reporting are unchanged.
SCOPE: controller.py, tests/test_model_path_reuse.py (new). Do NOT touch listener.py, settings.py, window.py, app.py,
  CLAUDE.md, or .forge/**. Tests use a fake `Model` (no real Vosk load needed for the REGRESSION test), no window, no mic.
TEST-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_settings_tab.py
