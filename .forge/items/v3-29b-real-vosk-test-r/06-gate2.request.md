# Gate 2 request — item v3-29b-real-vosk-test-r (2026-12-09T03:24:28.741Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely?

**Claim (verified at file:line, not from the message):** every test in `tests/test_model_path_reuse.py` now drives the **real** Vosk model. `RealModelLoad.__call__` (tests/test_model_path_reuse.py:49-57) records the path, may hold on the test's Event, then calls the *captured pre-monkeypatch* factory — `RealModelLoad(controller_module.Model)` = `vosk.Model` (listener.py:55) — at line 54, and keeps the built object in `loaded` (56). The controller under test really loads via `Model(resolve_model_path(model_path))` (controller.py:1039) and stores it at controller.py:1064; no fake object remains (no `types`/`SimpleNamespace` in the file). A/B are two path strings for the one folder (24-26), explicitly allowed by EXPECTED 1, and the recorded path distinguishes them. All 5 pre-existing test names are kept (only the `_ANY_MODEL` test gained the real `model` fixture, Gate 1 note 1); `V329REG` stays on exactly one test (line 84); no shared wrapper was moved out of the file.

**PASS** — every "stored model belongs to path X" pin is an identity check against `load.loaded[i]`, the object the real load for that call returned (lines 96-98, 119, 143-144, 155), so the stale-model class fails, and `load.calls`/`len(loaded)` pin that B was really loaded.

**Fail-before (substituted — no `NN-failbefore.result.md` exists for this TEST-ONLY re-run, and the item says "No PRE-FIX"):** I replayed *this* test file against the **true product pre-fix** commit `ab59987~1` (parent of the retarget fix `ab59987`) in a throwaway temp worktree, since the file did not exist there:
- → **3 failed, 2 passed**; the regression fails at the defect itself: `assert load.calls == [PATH_A, PATH_B]` → `['…en-us-0.15']` (B was never loaded). The two passers are the same-path-shared and `_ANY_MODEL` tests, which do not exercise the retarget. Worktree removed, pruned.
- Second, independent mutation on a temp worktree at `be71426`: disabled the **error-branch** retarget (controller.py:1042 `if … != model_path` → `if False`) → **exactly 1 failed** (`test_a_failed_load_for_another_path_is_not_reported`), 4 passed — that test pins its own branch, no coupling.

**Commands / results (mine):**
- `py -3 -m pytest -q tests/test_model_path_reuse.py` → **5 passed**, 6 runs: 4.16 / 4.19 / 4.24 / 4.47 / 4.56 / 4.66 s (EXPECTED 4: ≤10 s ✔; slowest call 1.13 s = the two real loads).
- `py -3 -m pytest -q tests/test_commands_editor.py tests/test_model_path.py tests/test_suite_hygiene.py` → **24 passed** in 61.0 s.
- `py -3 -m pytest -q tests/test_activity.py` → **26 passed** 20.5 s (the builder's full-suite failure is the documented same-run ratio; earlier audits v2-05/06 recorded it as a pre-existing load flake, and it is not in this diff's path).

**Test-quality:** not an accept-anything fake — it performs real loads and the real failure form (`vosk.Model` really raises for the nonexistent folder at line 108), and the modelled contract is the measured one. Minor: A and B name the same folder, so the tests distinguish loads by the *recorded path string* only (allowed by EXPECTED 1; content equivalence of folder A vs B is not itself pinned, but `calls` + identity make a wrong-path load fail).

## Q2 — Findings

- **blocker/major: none.** Only `tests/test_model_path_reuse.py` changed (`git diff f4a4abb..be71426 --stat`); no product file, `app_helpers`, `CLAUDE.md` or `.forge/**` (the `M .forge/lessons-inbox.md` predates this item). No new deps (os/threading only), no sleeps (Event waits + the existing `wait_until`), no deleted/weakened test, worktree clean of leftovers.
- **minor** — `load.started[PATH_A]` is indexed before the worker has created the key (lines 91, 107, 128, 146, 170): a microsecond race → `KeyError` instead of a hang; same pattern as the reverted fake file, 6/6 green here. `load.started_event(path)` or `wait_until(lambda: PATH_A in load.started)` would remove it.
- **minor** — module-level `BASE = str(model_locator.model_path(MODEL_PATH))` (line 24) shells out to `git rev-parse` at collection and raises `FileNotFoundError` rather than skipping when the model folder is absent; inherent to requiring the real model, informational.
- **report (Architect decision)** — binding lessons.md **L69 contradicts this item** ("fake `controller.Model` ~1 s vs ~60 s for a real Vosk load"); measured real load is ~0.5 s and the file is 4.2-4.7 s. The builder rightly did not touch Architect-owned lessons, but L69 as written invites a revert.
- **report** — suite budget: `maxSuiteSec` 560 is stale (full suite 699 s now, 860 s at v3-28, i.e. before this diff); this change adds ~4 s, not the cause.

## LESSONS PROPOSED
- [runner] A TEST-ONLY re-run whose pre-fix commit already contains the fix has a vacuous fail-before; reuse the recorded product pre-fix commit and replay the new test file there (here `ab59987~1` → 3 failed, REG failing at the defect's own assertion).
- Real Vosk `vosk-model-small-en-us-0.15` loads in ~0.5 s here: a recording wrapper over the real model costs 4.2-4.7 s for 5 controller-model tests, so L69's ~60 s premise (and its "use a pure fake") is obsolete.
- Pin "the stored model" by identity against the wrapper's per-call result, not a tag: the tagged fake version passed while a fabricated stand-in was stored (builder: 5 passed pre-fix vs 4 failed now).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE be71426

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q tests/test_model_path_reuse.py` — PASS (exit 0, 6297 ms)

## Item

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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-29b-real-vosk-test-r/06-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 06)
