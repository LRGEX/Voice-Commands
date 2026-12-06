ITEM: v3-02 Parallel tests — run the suite with pytest-xdist on several CPU cores, isolated per worker, same coverage
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-06 I26 ("ok" to the Architect's proposal: pytest-xdist as a separate item after v3-01) + I19 (the suite must not keep getting slower)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The suite runs serially: 305 pass + 2 skipped in ~197 s, run ~5x per item. v3-00 cut only 7 % (no proven-redundant
test exists). This PC has 32 logical CPUs. pytest-xdist 3.8.0 is INSTALLED by the Architect before this run (`py -3 -m
pip install --user pytest-xdist==3.8.0`; roles never install software).

WANTED:
1. MEASURE first (investigator): which tests share state that two workers would collide on — named mutex / quit event /
   AppId / Run-value names (test-only names, L46), `%APPDATA%`-like paths, the session Tk root (conftest session
   fixtures `conftest.py:251/294/304`), the real Vosk model load (memory per worker: measure RSS), temp git repos,
   ports, module-level globals. Measure the serial baseline (median of 3) and a prototype `-n 4 / 8 / auto` run.
2. Make the suite safe in parallel: per-worker unique test names (e.g. suffix `worker_id` from the xdist
   `worker_id` fixture / `PYTEST_XDIST_WORKER`), per-worker temp dirs (tmp_path is already per test), one Tk root per
   worker process (Tk is per process — confirm), and group tests that MUST NOT run at the same time on one worker
   (`--dist loadgroup` + `@pytest.mark.xdist_group(...)`, cite the xdist docs) — e.g. anything touching the real
   HKCU Run key read path or the single-instance lock.
3. Choose the default worker count from measurement (wall time vs RAM; each worker may load the ~40 MB model + Tk).
   Put it in ONE place: `pytest.ini`/`pyproject` `addopts` (e.g. `-n 6 --dist loadgroup`) so `py -3 -m pytest -q`
   (the runner's TEST-CMD) runs parallel by default; `-p no:xdist` / `-n 0` still runs serially.
4. `requirements-dev.txt`: add `pytest-xdist` (the release workflow installs from it).
5. Keep every test and its failure mode; no test removed or weakened; timing tests (v3-00 ratios/barriers) must stay
   green under parallel load — if one is load-sensitive, put it in its own xdist group or mark it serial, with the
   measurement.
6. Report: serial vs parallel wall time (median of 3 each), the chosen -n, peak RAM, and the 3x flake check.

SCOPE: `tests/**`, `pytest.ini` / `pyproject.toml` / `setup.cfg` (test config only), `requirements-dev.txt`.
NOT product code. NOT `.github/**` (the Architect checks release.yml still works).

TESTS / PROOF:
- Full suite 3x green in parallel and 1x green serial (`-n 0`), same pass/skip counts.
- A collision proof: show one shared name that WOULD collide across workers before the per-worker suffix (e.g. two
  workers creating the same test mutex → the second sees "already running"), and that it does not after.
- REGRESSION (TEST-ONLY): a test that asserts the per-worker names differ between two workers (e.g. run a tiny
  subprocess pytest with `-n 2` over a probe test that records its names) — fails before the change.
- Timing tests: 3x green in parallel.

OUT OF SCOPE: product code, `.github/**`, `CLAUDE.md`, `.forge/**`, `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md / BUILD.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; never open the real mic, send real keys, play real sound, show a visible
window, or touch the user's real app, settings, Run value or install (L42, L46); the user's installed
VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; a mutation prints that
it applied (L48) and is always reverted; run pytest with `-rf` and report any failing test BY NAME.
