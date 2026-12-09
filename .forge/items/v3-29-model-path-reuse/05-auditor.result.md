## Q1 — Does it fix the item completely?

**Claim:** `_request_model` used to hand any caller the alive `vcv-model` thread regardless of path (pre-fix `controller.py:1008-1010`), so a caller for B waited for A's load and then held A. **PASS** — the diff closes it on both consumers of that logic (`_start_model_load` window poll path, `_load_model` blocking start path), and only those two call it (`grep`: `controller.py:997`, `controller.py:1081`; no sibling copies).

- Retarget instead of reuse: `controller.py:1009-1017` — differing path rewrites `_model_path/_model/_model_error/_model_loaded` under `_model_lock` and still returns the same thread (one load, never two).
- Stale result discarded on **both** worker branches: success `controller.py:1057-1063`, `except` `controller.py:1042-1050`; path re-read under the lock, so A's model/error can never land once `_model_path` moved to B.
- Requirement 3 (Tk never waits): `_request_model` still never joins; pinned by the pre-existing `tests/test_commands_editor.py:535-575` (in TEST-CMD, passes).
- Requirement 4: `_ANY_MODEL` short-circuits in `_load_model` (`controller.py:1085`) and injects the adopted model; error text `f"{model_path}: {self._model_error}"` is unchanged (`controller.py:1090`; probe raised exactly `Z/nope: boom`).
- `_model_thread` is cleared only on loop exit, guarded by `is current_thread()` (`controller.py:1044-1069`), so registration is never dropped between loads.

**Test commands + results**
- `py -3 -m pytest -q tests/test_model_path_reuse.py tests/test_commands_editor.py tests/test_settings_tab.py` → **31 passed**, 1 warning, 70.84 s.
- Extra neighbour check: `py -3 -m pytest -q tests/test_model_path.py tests/test_window_responsiveness.py` → **25 passed**, 33.47 s.
- Read `04-failbefore.result.md`: REG fails `assert controller.model.tag == b` with `A` held pre-fix (exit 1) and passes at the fix (exit 0) — fails for **this** defect, not a side detail. NEW-TESTS run: 3 failed / 2 passed before, where the 2 passers are the deliberate same-path and `_ANY_MODEL` guards. No fake of an external API here: the fake replaces the module-level Vosk `Model` seam the item authorized, and `resolve_model_path` still runs for real (absolute tmp paths).
- Manual probe (OS-temp script, repo untouched): `use_model(injected)` during an in-flight `A` load → `_model is injected`, `model_error None`, `_model_path is _ANY_MODEL`, `_model_thread None`; a `B` failure superseded by a `C` request → `model_error None`, `C` held, calls `[A, C]`. Gate 1 note 2's discard branch behaves as required.

**Test-quality note:** the regression test drives the real `_request_model`/worker with a real thread and lock; the fake records calls and blocks per path, so it cannot pass by mocking the subject. Test 4 (same-path share) and test 5 (`_ANY_MODEL`) pass pre-fix by design and guard requirements 1 and 4.

## Q2 — Findings

- **minor** — Gate 1 note 2's in-flight `_ANY_MODEL` discard (`controller.py:1044-1048`, `1058-1061`) has no committed test; `test_an_injected_model_still_answers_every_path` only covers `use_model` with **no** load in flight. It is material (a loop would pass `_ANY_MODEL` to `resolve_model_path` and overwrite the injected model), so it can regress silently (L40). I verified it by probe; recommend a six-line test with a blocking fake + `use_model`.
- **minor** — `_load_model`'s new `while True` has no back-off: called from the `vcv-model` thread itself it would spin at 100 % CPU (`controller.py:1081-1090`, `_request_model` returns the current alive thread, no join, path matches, `_model` None). Unreachable today — `_load_model` is only reached from `_start_locked` (`controller.py:425`), and every `_start_locked` call site holds `_toggle_lock` (`366`, `1172/1180/1185`, `1322`, `1474`). Same reason a two-waiter A/B livelock (each re-requesting its own path) is unreachable; worth a comment if that invariant ever changes.
- No scope creep: `git diff --stat 263da5f..caa23f66` = `controller.py` + `tests/test_model_path_reuse.py` only (232 insertions, 20 deletions); no new deps, no edits to listener/settings/window/app/CLAUDE.md/.forge, no test or doc weakened. Locking discipline unchanged (worker takes only `_model_lock`; no new lock order).

## LESSONS PROPOSED
- A retarget-style fix must re-check the shared key under the lock in **both** the success and the error branch: a stale failure written after the key moved is the same bug as a stale model (v3-29 `controller.py:1042-1063`).
- Unreachable-in-production loops are still worth a comment: `_load_model`'s no-sleep retry is safe only because `_toggle_lock` serializes `_start_locked` (v3-29).

VERDICT: ACCEPT
