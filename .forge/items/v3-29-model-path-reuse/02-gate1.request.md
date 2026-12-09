# Gate 1 request — item v3-29-model-path-reuse (2026-12-09T01:54:26.069Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-29-model-path-reuse · Tier 1 (code)

SYMPTOM
Reproduced on HEAD `263da5f` (read-only, script in OS temp; fake `controller.Model`, first load blocked on an Event):
```
tA: <Thread(vcv-model, started daemon 18656)> started: True
thread for B is A's in-flight thread: True
controller.model.tag: A
controller._model_path: A
built: ['C:\\...\\DiscordClipVoice\\A']
```
MEASURED: `_request_model("B")` returns A's live thread, B is never loaded, the held model is A. New test file run on a `git archive` of HEAD: 3 REG tests fail **by assertion** (`assert 'A' == 'B'`, `assert 'A could not be opened' is None`), 2 pins pass.

ROOT CAUSE
`controller.py:1009-1010` — the alive check has no path comparison:
```python
thread = self._model_thread
if thread is not None and thread.is_alive():
    return thread
```
`controller.py:1032-1035` — the worker stores its result unconditionally, so a stale load becomes the current model:
```python
with self._model_lock:
    self._model = model
    self._model_error = None
    self._model_loaded = True
```
`controller.py:1045-1049` — `_load_model` joins, then returns `self._model` without checking `_model_path` either. MEASURED blast radius, only two request sites: `_start_locked` → `_load_model(config.model_path)` (`controller.py:425`, the run would get A's model while config says B) and `ensure_editor_ready` → `_start_model_load` → `_request_model` (`controller.py:959, 990-991`, editor shows A for settings B). No other callers (`grep`, window only reads state).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `_request_model` (`controller.py:999`): keep returning the running thread when `_model_path == model_path`; for a DIFFERENT path while it is alive, set `_model_path = model_path`, clear `_model`/`_model_error`/`_model_loaded` and return the SAME thread (never a second `vcv-model`).
- `_load_model_in_background` (`controller.py:1022`): `while True` around the load; under `_model_lock` compare `_model_path` with the path just loaded — if it changed, discard the result and load the new path (same thread); else store outcome and set `_model_thread = None` (closes the finished-but-alive window).
- `_load_model` (`controller.py:1037`): request+join in a loop; return only when `_model_path in (model_path, _ANY_MODEL)` with `_model` set; raise the unchanged `RuntimeError(f"{model_path}: {self._model_error}")` on that path's error; otherwise re-request (its request was superseded).
- `_start_model_load`, `use_model`, `_ANY_MODEL`, the `Model`/`resolve_model_path` seams unchanged; no new state beyond the existing fields.
- REGRESSION: `tests/test_model_path_reuse.py` (new, fake `Model`, no window/mic/Vosk). Names: `test_REG_a_load_for_another_path_is_never_reused`, `test_REG_a_failed_load_for_another_path_is_not_reported`, `test_REG_load_model_for_a_new_path_returns_that_path`; pins `test_the_same_path_in_flight_is_still_shared`, `test_an_injected_model_still_answers_every_path`. Run: `py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_settings_tab.py` (measured: pre-fix 3 failed/2 passed; post-fix 31 passed, 64 s). Must stay green: `tests/test_controller.py`, `tests/test_model_path.py`, `tests/test_app.py`, `tests/test_listener.py`, `tests/test_mic_auto_reconnect.py` (all measured green on a patched copy: 12 + 40 passed).

ALTERNATIVES CONSIDERED
- Second thread that waits for the running load, then loads B: rejected — two live `vcv-model` threads, so a later request could share the waiting thread and `tests/test_settings_tab.py:410`'s "no vcv-model thread" checks lose their meaning.
- Discard the stale result and start a fresh thread for B immediately: rejected — two concurrent `Model(...)` builds, exactly the 121 MB double load the ONE-thread rule prevents; the stale thread would still need the generation check.
- Return whatever it joined without re-asking (v1-01a fix kept): rejected — an older blocking start then gets the superseded path's model, the same defect in the other direction.

RISK / BLAST RADIUS
A superseded load is built and thrown away: one extra real load (~0.5 s, 121 MB) when a blocking `_load_model(A)` is superseded mid-join and re-requests A; its model object is dropped from the controller (the listener holds its own reference). Must NOT change: same-path request → one load; the Tk thread never joins; `_ANY_MODEL`/`use_model`; `_start_locked`'s `RuntimeError` fallback (Listener.run() loads on its own); error text shape. A `Model(...)` that dies from a non-`Exception` still leaves a dead registration, but `is_alive()` still starts a fresh load there (kept).

QUESTION FOR ARCHITECT
Tie-break: if a blocking `_load_model(A)` (a listener start) is superseded mid-join by the editor's `_request_model(B)`, the start re-requests A so A ends held (the applied run's config wins over that fire-and-forget request). Accept that, or must the last request always win (then the start has to fail/retry)?

## LESSONS PROPOSED
- `tests/test_model_path_reuse.py` proves controller model-path logic in ~1 s by monkeypatching `controller.Model` with a factory that holds the first call on a `threading.Event` (the session `model` fixture + real Vosk load costs ~60 s for the same coverage).
- `tests/test_commands_editor.py` + `tests/test_settings_tab.py` cost ~64 s together (real Vosk model + Tk windows): budget for the item's TEST-CMD before writing the packet.
- A fake `controller.Model` must return a distinct object per path and the test must tag it (`model.tag`) — `assert controller.model is <object>` alone cannot name which path was stored.

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-29-model-path-reuse/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
