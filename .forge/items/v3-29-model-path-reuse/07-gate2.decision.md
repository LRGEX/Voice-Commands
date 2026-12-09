APPROVE — clean single-thread path-retarget fix in `controller.py` meeting all four requirements and Gate 1 notes

Notes:
- All item requirements and Gate 1 notes (retarget under `_model_lock`, stale result/error discard in both worker branches, `_ANY_MODEL` in-flight discard, `_load_model` retry on supersession, single `vcv-model` thread, Tk never joins) are implemented and verified.
- Scope is strictly `controller.py` and `tests/test_model_path_reuse.py`; fail-before confirmed real; runner `TEST-CMD` rerun passed (`31 passed`).
- Auditor's two minor findings (no committed test for in-flight `use_model` discard, verified by probe; `_load_model` retry loop safety relying on `_toggle_lock` serialization) are non-blocking and accepted as-is.
