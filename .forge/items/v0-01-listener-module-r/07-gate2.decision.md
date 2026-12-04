I checked the gate request, the ledger, `listener.py`, `discord_clip_voice.py` and the old-vs-new diff in the audit assignment.

- **Same recognition logic.** The grammar, `SetWords(True)`, the mic arguments, the confidence rule and the cooldown rule match the old code. The old combined check is now two checks, `<` and `<=`, which give the same results in the same order (`listener.py:108-117`).
- **Seams match the scope.** The key sender and audio source can be swapped in for tests. Events are plain dicts on a `queue.Queue`, `threading.Event` stops the loop, and `stopped` is always the last event (`listener.py:122-123`).
- **Wrapper.** `discord_clip_voice.py` is now thin. Its console messages mean the same as before, and Ctrl+C stops it. The `.bat` files are unchanged.
- **Tests.** The runner re-ran `py -3 -m pytest -q`: it passed (exit 0). The tests use the real Vosk model and never send real keys. Before the change the new test failed with `ModuleNotFoundError`; after it, the test passes. Vosk gives the voice-generated test phrase a confidence of 1.0, so `MIN_CONFIDENCE` stays at 0.90.
- **Forbidden files untouched.** The commit does not change `CLAUDE.md`, `.forge/` or the model folder.
- **Small issues, not blockers.** One test counts all running threads and could fail at random. An error in the loop now ends the listener with an `error` event instead of a crash; the listener still stops either way.

APPROVE — loop moved unchanged, scope met, suite passes on the runner rerun; no re-scope.
Note 1: The Architect must now apply the builder's "DOCS FOR ARCHITECT" wording to the `CLAUDE.md` "## Files" section (`03-builder.result.md:16-18`).
Note 2: Add a backlog line for the test that counts threads. Make it count only the threads that test starts.
Note 3: Add the auditor's lesson to the ledger: a low-confidence test needs a threshold above 1.0.

Recommendation: Approve, update `CLAUDE.md` with the builder's wording, then start v0-02-settings.
