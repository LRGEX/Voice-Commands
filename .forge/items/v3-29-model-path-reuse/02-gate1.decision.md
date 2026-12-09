APPROVE — single-thread path-retarget loop in `controller.py` with `_model_thread = None` handoff under `_model_lock`

Notes for the builder:
1. **Tie-break (answering the investigator's question):** Accepted. A blocking `_load_model(A)` superseded mid-join should re-request `A` so the caller always receives `A`'s model (or `A`'s `RuntimeError`), never `B`'s.
2. **`_ANY_MODEL` guard in `_load_model_in_background`:** If `use_model(...)` sets `_model_path = _ANY_MODEL` while a load is in flight, the worker must discard its result/error, clear `_model_thread = None`, and return — never loop and pass `_ANY_MODEL` to `resolve_model_path`/`Model`.
3. **Error path parity:** Check `_model_path` under `_model_lock` in both the success and `except Exception` branches of `_load_model_in_background` so a stale failure for `A` never sets `_model_error` once `_model_path` has moved to `B` (or `_ANY_MODEL`), and clears `_model_thread = None` only when exiting the loop.
4. **Scope & rules:** Touch only `controller.py` and `tests/test_model_path_reuse.py`; never edit `CLAUDE.md` or `.forge/**` (put any doc updates under `DOCS FOR ARCHITECT`).
