I reviewed the plan against the item, the ledger and the current `discord_clip_voice.py`. The `CLAUDE.md` at the repo root contains no gate rules. I could not read the forge-runner skill (`E:/forge-runner/skill`) because permission was denied. So I judged the plan against the item scope and the ledger's standing rules.

The plan does what the item asks. The timed read is the only change to how the loop behaves, and it is needed. The investigator measured the confidence and the `that [unk]` result, and these numbers back up the test design. One gap is real: the stop test as planned does not test the timed read. Note 2 below fixes it.

APPROVE — plan accepted with the binding notes below; no re-scope.

Notes (binding on the builder):
1. **Pre-fix failure question.** Accept `ModuleNotFoundError: listener` as the named pre-fix failure. Do not add the ImportError guard that turns it into an AssertionError (the request calls it the "L18 guard"). The module is new, so an import failure is the honest pre-fix state.
2. **The stop test must run the timed read.** An infinite silence iterator never blocks, so it does not prove the timed `get` works. Use one read path for the mic and for the test sources: the loop calls `get(timeout=…)` on a queue, and each source puts chunks into that queue. In the stop test, use a source that sends no chunks. Then assert that the loop ends within 2 s and that `stopped` is the last event. A source with no more chunks must end the loop through the same `stopped` path.
3. **Model seam.** The session-scoped model fixture needs a `model` constructor parameter: `None` means `Model(MODEL_PATH)`, loaded inside `run()`. Keep `MODEL_PATH` relative, as today.
4. **Trailing silence.** Each fixture WAV must end with enough silence for Vosk to detect the end of speech. Only then does `AcceptWaveform` return True and give a `Result()`. Do not use `FinalResult()`.
5. **Error path.** After an `error` event, end the loop and emit `stopped`. Do not continue listening. Today the script also stops on an exception. The wrapper exits after `stopped`.
6. **Order of the ignore checks.** Check confidence first, then cooldown. Keep the cooldown rule strict (`>`). The wrapper prints the same "Heard it but ignored" line for both reasons.
7. **Guard against real keys and the real mic.** Add an autouse fixture in `tests/conftest.py`. It replaces `keyboard.press_and_release` and `sounddevice.RawInputStream` with functions that raise AssertionError. Then a test that forgets to inject a fake fails and cannot press Alt+C or open the mic. Use the real libraries everywhere else.
8. **Allowed extras.** These are allowed as housekeeping, not as a re-scope:
   - add `.pytest_cache/` to `.gitignore`;
   - create `requirements-dev.txt`;
   - update the 2 lines in the `CLAUDE.md` "Files" section.

   Do not touch any `.bat` file or the model folder.
9. **Doc citations.** Cite the docs for each new external API call: the System.Speech URL and the installed path of `vosk/__init__.py`.
10. **Lessons.** Accept the 3 proposed lessons. Reword lesson 2: the stop test pins the timed read only if it follows note 2.

Recommendation: Run the builder with notes 2 and 7 as hard requirements. Have the auditor check both.
