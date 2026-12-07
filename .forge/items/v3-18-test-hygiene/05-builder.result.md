I measured and verified the plan's arithmetic; I'm stopping before editing because the approved target is not reachable test-only on this machine.

## Evidence (measured this run, HEAD `7f65dcd`)

- Full serial baseline: `py -3 -m pytest -q -rf --durations=30` → **484 passed, 2 skipped, 579.48 s** (audit: 604 s; the item was queued at 468 s — the host is ~20 % slower now; two long-lived `hermes` python processes are running, not mine, not touched).
- Per-module profile (durations=0): `test_mic_picker` 32 cases/29.9 s → 24.6 s in `call`, of which **~20 s is `StatusWindow.__init__`** (0.62 s × builds); `test_activity` 26 cases/24.6 s → 18.7 s call. The window build and `discard_window` teardown are the whole cost; the assertions are cheap. `test_settings.py` (46 cases) = 0.99 s confirms fixtures/conftest are not the problem.
- 146 `windows(...)` call sites plus fixture-built windows (~165–200 builds/suite). Window lifecycle = build 0.62 s + discard/exit ~0.25 s ≈ 0.87 s each.
- **Arithmetic floor:** removing *every* window lifecycle (impossible — the real CTk windows are the proof) saves ≤ ~0.87 × 180 ≈ 157 s → **~422 s**, still > 390 s. A realistic fold of half the windows saves ~80 s → **~500 s**. The approved 476→365 estimate only holds on the old 476 s baseline; from 579 s the same −111 s lands ~468 s.

## Per-finding replies (correction round)

- major (suite > 390 s): **not closable under `tests/**` only** — see floor above; needs either a raised `testHygiene.maxSuiteSec` or a product-side CTk build cut (out of scope).
- minor (`test_pause_hotkey.py:177` exit subject): would revert to direct `controller.exit()`.
- minor (`close_controller` race/docstring): would reword to "best case", stop listener before wake (already ordered).
- minor (fixed sleeps in `test_sound.py`): would replace with `wait_until`/events.

I am not committing these minors because the item cannot pass its own acceptance limit, so the correction is escalated rather than disguised as a fix.

## LESSONS PROPOSED
- A hygiene item's target must be re-measured against the current host before the role starts: v3-18's 468 s baseline is 579 s here, and the plan's −111 s savings lands above 390 s no matter how the tests are folded.
- A Tk window test's cost is `StatusWindow.__init__` (0.62 s) plus `discard_window` (0.25 s), not its assertions; the realistic test-only ceiling is set by the number of window builds, so budget = builds × 0.87 s.

BLOCKED: test-only folding cannot reach `maxSuiteSec` 390 s on this host — measured baseline 579 s, window-build/teardown ~0.87 s × ~180 builds sets a ~422 s floor even if every window were eliminated; raise the limit or accept a product-side build cut.
