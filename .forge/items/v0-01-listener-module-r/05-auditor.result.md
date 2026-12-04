## Audit — v0-01-listener-module-r

**Q1 — Does it fix the item completely? PASS.**
- Loop moved AS-IS, decision-for-decision equivalent to the 3e78a61 original:
  - Grammar: `listener.py:87` `KaldiRecognizer(model, 16000, json.dumps([self.phrase, "[unk]"]))` + `:88` `SetWords(True)` — identical.
  - Confidence rule: `:108` `conf = min(w["conf"] …)`, `:109` `if conf < self.min_confidence: ignore` ⇒ fires on `conf >= min` — same as original `conf >= MIN_CONFIDENCE`.
  - Cooldown: `:113` `if now - last_fire <= self.cooldown_sec: ignore`, else `:116` send + `:117` `last_fire = now` ⇒ fires on `now - last_fire > COOLDOWN_SEC` — same.
  - Key send: `:116` `self._send_key(self.hotkey)`, default `keyboard.press_and_release` (`:72`).
  - Mic: `:131` `RawInputStream(samplerate=16000, blocksize=8000, dtype="int16", channels=1, device=MIC_DEVICE, callback=…)` — identical args, callback still puts `bytes(indata)`.
- Single read path (Gate-1 note 4): loop reads only `audio.get(timeout=READ_TIMEOUT)` (`:97`); both the mic callback (`:133`) and `_IterableSource._feed` (`:150`) put into that same queue.
- No sibling/leftover duplicate logic: grep for `AcceptWaveform|KaldiRecognizer|press_and_release|last_fire` finds them only in `listener.py`.
- Seams present: injectable sender/source (plain bytes iterable), `queue.Queue` of plain dicts with the 5 event types, `threading.Event` stop; `stopped` always last (`finally :120-121`). Wrapper is thin (`discord_clip_voice.py`), Ctrl+C → set stop + join(2); `Start.bat` runs `py -3 discord_clip_voice.py` unchanged and import resolves.
- Fail-before (`04-failbefore.result.md`): before = `ModuleNotFoundError: listener` (exit 4), after = 1 passed — correct fail mode for a NEW-CODE item, not a tautology/side-detail.

**Test commands + results**
- `py -3 -m pytest -q` → **6 passed**, 1 unrelated warning, EXIT 0.
- `py -3 -m pytest -q tests/test_listener.py -k ITEM01_REG` → **1 passed, 5 deselected**.
- Independent Vosk measurement on the committed fixtures: `phrase.wav` → `"discord clip that"`, per-word confs `[1.0, 1.0, 1.0]` ⇒ **min confidence = 1.0** (≥ 0.90, so product MIN_CONFIDENCE is fine; test (d) honestly uses 1.01). `other.wav` → `"that [unk]"` (no fire). `phrase_twice.wav` → two `"discord clip that"` results.

**Test-quality note.** Real Vosk model (session fixture), plain-bytes audio iterable + recording sender; autouse `conftest.no_real_io` turns `keyboard.press_and_release` and `sd.RawInputStream` into hard failures. Regression test pins the full event sequence, exactly one triggered, phrase, `confidence >= 0.90`, and `sender.calls == ["alt+c"]` — no accept-anything fake.

**Q2 — anything introduced? No blocker/major.**
- Verified no `CLAUDE.md` change and no `.forge/` change in `3e78a61..ca3e0b3` (and working tree has no modified tracked files); protected `vosk-model-…` untouched; only new dep is `pytest` in `requirements-dev.txt`; `.gitignore` adds `.pytest_cache/` only.
- **minor**: `test_wrapper_module_import_starts_nothing` asserts global `threading.active_count()`; a leftover daemon feeder thread from the preceding stop test could momentarily inflate it (flake risk, no behaviour impact — passed here).
- **minor**: `run()` catches any `Exception` and ends the loop with an `error` event (`:119`), whereas the original crashed with a traceback on a key-send failure. Same effective outcome (app stops); within the required error-event scope.

## LESSONS PROPOSED
- Windows TTS "Microsoft Zira Desktop" yields confidence 1.0 (min per-word) for "discord clip that" via the real small-en-us model; a low-confidence test must set the threshold above 1.0 (this suite uses 1.01), since 0.95 passes and proves nothing.

VERDICT: ACCEPT
