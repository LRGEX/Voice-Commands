ITEM: v3-29b-real-vosk-test-r (re-run of v3-29b-real-vosk-test) — v3-29b-real-vosk-test — the v3-29 model-path tests use the REAL Vosk model (hold the timing only), not a pure fake
TIER: 1
KIND: code
TEST-ONLY: true
ARCHITECT NOTE: v3-29b escalated on an Architect item error (a tests-only change was filed as Tier 0, so fail-before could
  not fail). Re-run as Tier 1 + TEST-ONLY (R20): the builder ends with `REGRESSION: none (test-only fix)`. The record
  commit `dfd108c` on `escalated/v3-29b-real-vosk-test` may be reused; judge it fresh. No PRE-FIX (the product code is right).
USER-SPEC: user "ok run v3-29b" 2026-12-09 (tests touching the model use the real Vosk model; only timing may be controlled)
TEST-CMD: py -3 -m pytest -q tests/test_model_path_reuse.py

SYMPTOM (Architect item error in v3-29, measured 2026-12-09):
1. `tests/test_model_path_reuse.py` replaces `controller.Model` with a pure fake (tagged objects, no Vosk). The v3-29 item
   asked for it on a wrong cost assumption: one real `vosk.Model('vosk-model-small-en-us-0.15')` load measures 0.54 s here.
2. The project pattern is a wrapper over the REAL model: `SlowModel` (`tests/test_commands_editor.py:495`, holds the load on
   an Event) and `FlakyModel` (`:627`, fails once). The v3-29 tests must follow it.

EXPECTED:
1. Every test in `tests/test_model_path_reuse.py` loads the REAL Vosk model through a wrapper that records the path it was
   called with and may hold the call on a `threading.Event` (no sleeps, no fixed-ms waits). Tell path A from path B by the
   recorded path, or by two path strings for the same model folder (e.g. relative and absolute via
   `listener.resolve_model_path` / `model_locator`), never by a fake object.
2. The same behaviours stay proven as today (same-path reuse = one load; different path retargets and the stored model is
   for the NEW path; stale error discarded; `_ANY_MODEL` adoption; `_load_model` returns the caller's path). Keep the
   `V329REG` regression test and its token on that ONE test.
3. Each assertion that a stored model belongs to a path checks it against the real load for that path (e.g. the wrapper's
   returned object for that call), so a stale model would still fail the test.
4. File time stays <= ~10 s (measure and report it).

SCOPE (tests only; no product code): tests/test_model_path_reuse.py. A shared wrapper may move into
`tests/app_helpers.py` only if `test_commands_editor.py` keeps working unchanged. Do NOT touch controller.py or any
product file, CLAUDE.md, or .forge/**.

RE-RUN (created by `run.ts rerun`): re-run of v3-29b-real-vosk-test, escalated — test cannot fail (REGRESSION-CMD passed at the pre-fix commit 3e972854)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): (none recorded)
The builder may reuse the record code; the auditors judge it fresh.
