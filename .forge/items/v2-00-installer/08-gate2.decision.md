Preamble: two independent audits ACCEPT. The runner rerun passes (`py -3 -m pytest -q`, exit 0). The slow build/install/uninstall test passes, and both audits show the real state unchanged. All findings are minor. The probes settled the behaviour that the tests leave unexercised: the Run-value deletion and the silent uninstall keeping settings. The fail-before is real and not vacuous. The repo CLAUDE.md has no gate-rules section, so I used the item's binding DESIGN, TESTS and RULES as the gate criteria.

APPROVE — all six DESIGN points and the TESTS are met; carry the minors listed below into later work.

Notes for the Architect (follow-ups, not blockers):
- Add the test gaps to the backlog, or fold them into v2-04:
  - Pre-create the TEST Run value plus a canary sibling value. Assert that uninstall deletes only the TEST value.
  - Create the TEST settings folder before the silent uninstall. Assert that the folder survives.
  - Add a slow test that runs the setup over a running installed test instance.
- Give the `app.main()` calls in `tests/test_app.py` a test-unique `quit_event_name`. Today those test instances use the production event name. A future test that signals it could quit the user's real app (L42).
- `--quit` returns 0 when the event is closed, not when the process has exited. Watch for a file-in-use error during the real upgrade after v2.4. Inno's retry dialog covers this case.
- The manual install runs a pre-2.0 exe, and that exe has no quit event. For the real upgrade, Exit the app by hand first, as the Update procedure in CLAUDE.md already says.
- `quit_request.close` says "idempotent", but it is not. Fix the docstring or the code when this file is next changed.

Recommendation: merge v2-00-installer and continue with v2-01-ui-shell; add the test-gap and event-name follow-ups to the backlog.
