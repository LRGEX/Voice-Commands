No gate-rules section exists in the repo-root `CLAUDE.md`. I judged the plan against the item, the ledger standing rules and lessons L1–L5.

APPROVE — signature deviation accepted: `commands: list[Command] = field(default_factory=default_commands)` after `version`, or `@dataclass(kw_only=True)`. Either form is fine. This is not a re-scope.

Notes for the builder:
- **APPDATA guard.** The autouse `no_appdata` fixture must make `settings.default_path` raise, so the test fails. It must not redirect silently. That turns it into the guard test the item asks for. Also pin that `main(settings_path=None)` stays covered by the guard.
- **Phrase rule.** After the strip check, reject runs of more than one space. Vosk returns single-spaced text, so a phrase like `"a  b"` can never match.
- **Number rules.** Reject `bool` for `min_confidence` and `cooldown_sec`, because `True` is an `int` in Python. NaN fails the range check already; keep it that way.
- **Top-level shape.** A JSON top level that is not an object, or a `commands` value that is not a list, counts as a broken file. The result is defaults plus one error, and the file stays unchanged.
- **Wrong-type `mic_device` or `model_path`.** Use the default for that field and add one error line. Do not raise, and do not rewrite the file.
- **Atomic-save test.** Make the real temp write fail, for example by patching `json.dump` in `settings` to raise. Then assert the old bytes are on disk and no `*.tmp` file is left.
- **`build_listener` test.** Build a real `Listener` and assert its attributes. Construction must not load the model or open the mic (`Model` is loaded in `run()`).
- **Lessons.** The 4 proposed lessons are fine for the Architect to file. The builder must not edit `.forge/**` or `CLAUDE.md`; put docs under "DOCS FOR ARCHITECT".

Recommendation: let the builder start now and follow the notes above.
