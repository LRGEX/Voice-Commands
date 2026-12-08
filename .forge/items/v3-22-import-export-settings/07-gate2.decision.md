APPROVE — all acceptance criteria, Gate 1 requirements, fail-before proof, audit, and full test suite pass.

Notes:
- Diff stays strictly within the Gate 1 amended scope (`settings.py`, `controller.py`, `window.py`, `tests/conftest.py`, `tests/test_import_export_settings.py`).
- Full test suite passed (`py -3 -m pytest -q`, exit 0, 660.1 s); note for the Architect ledger: suite time crossed `testHygiene.maxSuiteSec` (560 s) but remains within the ~12 min threshold per I55.
- Accepted the auditor's minor note on symmetric cancel/export-error UI test coverage (trivial paths, no behavior risk).
