# Gate 2 request — item v0-01-listener-module-r (2026-12-04T20:56:41.131Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Builder

last line: DONE ca3e0b3

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 3155 ms)

## Item

ITEM: v0-01-listener-module-r (re-run of v0-01-listener-module) — v0-01 listener module — pytest scaffold + move the recognition loop AS-IS into listener.py (queue events, injectable key sender) + equivalence test on real Vosk
Architect: no PRE-FIX — escalation class "builder diff touches forbidden path: CLAUDE.md" does not prove the code wrong; add PRE-FIX: escalated/v0-01-listener-module by hand if the record code is the true pre-fix
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: ledger Roadmap v0.1 + Decisions 2026-12-04 "Architecture" (user "approved") + Design intake I5 (user "Locked")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The whole app is one script, `discord_clip_voice.py`: `main()` opens the mic, runs the Vosk loop and calls
`keyboard.press_and_release` directly. The UI (tray + window, later items) needs the loop as a module that runs in a
worker thread, reports what happens as events, and can be stopped. There are no tests at all yet.

SCOPE (this item only):
1. New `listener.py` holding the recognition loop MOVED AS-IS: same model path, same grammar
   `json.dumps([PHRASE, "[unk]"])`, `SetWords(True)`, 16000 Hz, int16 mono, blocksize 8000, same confidence rule
   (min of the per-word `conf` >= MIN_CONFIDENCE), same cooldown rule (`now - last_fire > COOLDOWN_SEC`). The
   recognition behaviour must not change by one decision. Settings stay the current constants (settings.json is v0.2).
2. Seams the UI needs, nothing more:
   - the key sender is injected (default = `keyboard.press_and_release`); tests NEVER send real keystrokes;
   - the audio source is injectable (default = the `sounddevice.RawInputStream` mic as today; tests feed WAV bytes);
   - events go to a `queue.Queue` as plain data: listening, triggered (phrase, confidence), ignored (phrase,
     confidence, reason: low-confidence | cooldown), stopped, error (message);
   - a stop mechanism (e.g. `threading.Event`) so a thread can end the loop cleanly; `run()` can be called on a
     `threading.Thread`.
3. `discord_clip_voice.py` keeps working from `Start.bat` exactly as today (console prints unchanged in meaning,
   Ctrl+C quits): it becomes a thin wrapper over `listener.py`. Do not touch `Start.bat` or the startup `.bat` files.
4. pytest scaffold: `tests/` folder, `requirements-dev.txt` (pytest), and `pytest.ini` or `pyproject.toml` only if
   needed. TEST-CMD runs from the repo root with `py -3` (Python 3.12, vosk/sounddevice/keyboard already installed).
5. Equivalence tests on the REAL Vosk model in `vosk-model-small-en-us-0.15/` (no fake recognizer):
   - fixture WAVs (16 kHz, mono, int16) generated ONCE with Windows TTS (System.Speech, voice "Microsoft Zira
     Desktop") and committed under `tests/fixtures/`, plus the small generator script used to make them:
     (a) "discord clip that" → exactly one triggered event, the injected sender called once with "alt+c";
     (b) an unrelated English sentence → no trigger;
     (c) the phrase twice inside the cooldown → one trigger + one ignored(cooldown);
     (d) MIN_CONFIDENCE raised above the measured confidence → ignored(low-confidence), sender not called.
   - measure and write in the result the confidence Vosk gives the TTS phrase; if TTS cannot reach 0.90, say so
     with the number — do NOT lower MIN_CONFIDENCE in product code (test (a) may set the threshold for the test run).
   - a stop test: the loop ends within 2 s after the stop event, and emits `stopped`.

OUT OF SCOPE: settings.json, multiple phrases, tray, window, pythonw, any change to the grammar, threshold or
cooldown values, any change to `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS (runner-enforced; the first run escalated on this): the builder must NOT edit `CLAUDE.md` or anything
under `.forge/`. Gate 1 note 8's third bullet ("update the 2 lines in the CLAUDE.md Files section") of the first run is
VOID. Put the proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT"; the Architect applies it after accept.
`.gitignore` (add `.pytest_cache/`) and `requirements-dev.txt` stay allowed.

RULES (ledger Standing rules, anti-hallucination):
- Tests import the REAL vosk; no catch-all mocks. A fake audio source is a plain bytes iterator.
- Cite the docs (URL or installed package path) for each NEW external API call (e.g. System.Speech for the
  fixture generator, any vosk method not already used in `discord_clip_voice.py`).
- Never run the real mic listener or send real keys during tests; a running user listener may be active on this PC.

RE-RUN (created by `run.ts rerun`): re-run of v0-01-listener-module, escalated — builder diff touches forbidden path: CLAUDE.md
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v0-01-listener-module/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v0-01-listener-module-r/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
