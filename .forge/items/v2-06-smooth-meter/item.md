ITEM: v2-06 Smooth live level meter — 0.1 s mic blocks for the level, rejoined into the SAME 0.5 s blocks for Vosk; a fast-rise / slow-fall bar in the window
TIER: 2
KIND: code
risk: high
hard: true
USER-SPEC: user 2026-12-05 "I want it to be smooth, triggers perfectly. So the user knows when he's talking how his voice is working" + "Approved on all" (the Architect's proposal: 0.1 s mic blocks, rejoined to 0.5 s for the recognizer, smoothed bar). Recognition must not change (Standing rule: frozen).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
The level meter updates ~2/s. Cause: the mic stream is opened with `blocksize=MIC_BLOCKSIZE` (8000 frames = 0.5 s,
`listener.py:69`, `:356`), and the loop emits at most one `level` event per chunk (`listener.py:292-299`, capped by
`LEVEL_FRAMES = 1600`). The window draws the latest level on its 100 ms drain (`window.py:113`, `_render_meter ~2451`),
so the bar jumps twice a second and lags speech.

DESIGN (binding):
1. Listener (`listener.py`): open the real mic stream with a 1600-frame block (0.1 s). Emit ONE `level` event per
   1600-frame block, computed on that block's bytes (`input_level`), as the block is read. Accumulate blocks and pass
   them to `rec.AcceptWaveform` ONLY as 8000-frame chunks, byte-identical to what the 8000-frame stream gave: the
   recognizer's input (bytes AND chunk boundaries) must be the same as before. Recognition, grammar, confidence, cooldown,
   the exact-text match and the fire path stay byte-for-byte unchanged.
   - The `audio_source` (WAV fixtures / iterable) path must go through the SAME rejoin logic, so tests prove it.
   - Stop/END_OF_AUDIO: a partial buffer (< 8000 frames) at the end of an iterable source must be passed to the
     recognizer exactly as today (state today's behaviour for a source whose last chunk is short, and keep it).
   - Level events stay capped at 10/s (one per 0.1 s of audio) and never block the audio thread (`events.put` is
     non-blocking on an unbounded queue — confirm).
   - The callback stays tiny (`audio.put(bytes(indata))`); no work in the PortAudio callback.
2. Window (`window.py`): smooth the drawn level. Fast rise (the bar jumps up to a new higher level at once), slow fall
   (decay toward a lower level over ~300 ms, e.g. exponential per tick), on BOTH meters (Activity and Settings). The
   smoothing runs only while a meter is visible and listening; when not listening the bar shows "off" at once, as
   today. No extra timer chain while the window is hidden or the meter tab is not shown; the idle drain stays free.
   If a faster tick than the 100 ms drain is needed for smooth motion, it must run only while a meter is visible —
   measure and report Tk main-thread time per tick (the user already finds the window not very responsive).
3. Remove nothing the controller/window contract depends on (`controller.level`, the `level` event shape).

SCOPE: `listener.py` (stream blocksize + rejoin + level per block), `window.py` (meter smoothing), tests.
The recognizer's chunk size (8000 frames) is NOT changed.

TESTS (real Vosk model, real WAV fixtures via the audio_source path; real CustomTkinter on the main thread, root
withdrawn; no real mic, keys, sound, window; all lessons):
- EQUIVALENCE (the key proof): for every fixture WAV, record the exact sequence of byte chunks passed to
  `AcceptWaveform` (wrap the REAL KaldiRecognizer, forward every call) when the source yields 1600-frame blocks, and
  compare with the sequence produced by the pre-change 8000-frame reading of the same WAV: identical bytes and
  identical boundaries. Also identical recognizer results (text, words, conf) and identical fire/ignore events.
- REGRESSION: a 2 s fixture yields ~20 level events (one per 0.1 s), not ~4. Must fail before the change.
- Level events never exceed one per 1600 frames; each level equals `input_level` of its own block.
- Short final block / END_OF_AUDIO: same recognizer input as before (pin it).
- The stream is opened with blocksize 1600 (inspect the RawInputStream kwargs via an allow-list fake of `sd` that
  rejects unknown attributes — the ONLY fake; never open the real mic) and the recognizer still gets 8000-frame chunks.
- Window: rise is immediate; fall decays monotonically to the new level within ~300-400 ms of ticks; not listening →
  "off" at once; no meter ticks while hidden or on the Commands tab (count after() jobs); per-tick main-thread time
  measured and reported.
- All existing listener, activity and settings-tab tests pass unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: recognition settings, the grammar, the 8000-frame recognizer chunk, window responsiveness in general
(backlog), the installer's real install (the Architect does it), `vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries (vosk, sounddevice, customtkinter); the one `sd` fake is an allow-list; cite
docs or installed source lines for every NEW external API call (sounddevice RawInputStream blocksize semantics: cite
the installed sounddevice.py); only the main thread touches Tk (L22); never open the real mic, send real keys, play
real sound, show a window, or touch the user's real app, settings, Run value or install (L42, L46); the user's
installed VoiceCommands.exe is running and holds the mutex — never start app.py or the exe in normal mode; run pytest
with `-rf` and report any failing test BY NAME.
