## What changed

`tests/**` only (TEST-ONLY, no product code):

- **`tests/test_commands_editor.py`**, **`tests/test_window.py`**, **`tests/test_window_responsiveness.py`**, **`tests/test_controller.py`** — the four stuck-listener refused-stop tests now `monkeypatch` `controller.JOIN_TIMEOUT` to `0.25 s`. The wedged run is blocked on a test-held `Event`, so the budget is not what these tests prove; the real constant is restored explicitly before `release_stuck()` / `controller.exit()` / the final thread-count asserts.
- **`tests/test_window_responsiveness.py`** (`test_V3_01_CONSTRUCT_REG…`) — `2` builds instead of the 2×2 cross product: `(dark, own_root=True)` + `(light, own_root=False)`. Both themes and both root paths are still asserted.

Commit: `b6e286a`.

## Measurements (serial, `py -3 -m pytest -q -p no:cacheprovider`)

Full suite: **273.91 s before → 260.96 s after** (same conditions; investigator's 273.91 baseline). `305 passed, 2 skipped`.

Per changed test (call time, full run after):
| test | before | after |
|---|---|---|
| `test_a_save_whose_stop_is_refused…` | 7.10 | 3.83 |
| `test_the_switch_follows_a_refused_start` | 3.52 | 2.18 |
| `test_a_retry_after_a_failed_restart…` | 2.31 | 0.55 |
| `test_a_run_that_misses_the_join_budget…` | 2.89 | 0.77 |
| `test_V3_01_CONSTRUCT_REG…` | 3.67 | 2.07 |

`test_ten_fast_saves…` keeps its 10 cycles (unchanged, as instructed).

## Test radius

- Targeted 5 tests: **5 passed**.
- Full suite: **305 passed, 2 skipped** (261 s).

## Mutation proofs (throwaway worktree, removed + pruned)

- **Mutation A** — `_stop_locked` returns `True` for a still-alive thread (removed the re-register/`return False` block), `mutation applied`: all four refused-stop tests **FAILED** (`stop_listener() is False`, `apply_settings(...) is False`, `save_form(...) == RESTART_MESSAGE`). Reverted.
- **Mutation B** — removed the constructor's first `self.root.withdraw()` in `window.py`, `mutation applied`: CONSTRUCT **FAILED** on both paths (printed `('dark', True, ('normal', 0, '1.0'))`, then with order swapped `('light', False, ('normal', 1, '0.0'))`). Reverted.

No docs made false; no CLAUDE.md changes proposed.

REGRESSION: none (test-only fix)
DONE b6e286a
