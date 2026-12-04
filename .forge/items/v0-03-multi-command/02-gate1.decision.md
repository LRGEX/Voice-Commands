I checked the plan against the item scope, the ledger and the code. Here is what I found:
- The plan matches scope items 1–5 and the TESTS list. It does not change scope.
- `listener.py:92`, `:111` and `:114-131` match the single-phrase points in the packet.
- `settings.py:28` already imports `listener`. Moving `Command` into `listener.py` therefore adds no import cycle. `settings.Command` keeps working, so this is not a re-scope.
- `tests/conftest.py:18-26` already guards real keys and the mic. Only the `no_real_appdata` guard must move.
- `CLAUDE.md` at the repo root has no gate-rules section. I applied the item rules and the ledger standing rules.
- I could not read `vosk/__init__.py:62` (permission not granted). The investigator measured `vosk_model_find_word`. The builder must still cite that path.

APPROVE — the plan matches the item scope; the "listening" event gets an additive "commands" key.

Notes:
- Answer to the investigator's question: yes. Put the post-filter list in the "listening" event as `"commands": [{"phrase","hotkey"}, …]`. Do not print the configured list before the vocabulary check.
- Keep the exact-text match, the 0.90 default and the stop/timeout behaviour. Keep the `settings.json` validation rules (1.01 stays invalid).
- In the result, list every changed test line with its old and new text. No assertion may be weakened.
- Order of events when no command is left: warning(s), then error, then stopped. Assert that full order in the "all unknown" test, without "listening".
- Measure the new fixtures (`phrase_b.wav`, `phrase_then_b.wav`) after you generate them. Write the decoded text and confidence in the result.
- Put the proposed CLAUDE.md wording and the two lessons under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder on this plan now.
