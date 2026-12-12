# Spot check v3-37-voice-test-r-r (risk: high, listener thread) — 2026-12-13, Architect

- Diff 9bee1b5..cfdce55: listener.py +58, controller.py +146, window.py +500, README.md (point 5); no change to icons.py, settings.py.
- Recognition frozen: grammar, exact-text match, vocabulary check untouched. The hold sits in `_accept` AFTER the exact-phrase match (listener.py:560-564) and BEFORE the confidence cutoff (:578) and app filter, so a below-threshold result is reported; it returns before action, sound, cooldown and history; it clears on the match; other commands untouched.
- Timeout on the audio clock (VOICE_TEST_BLOCKS = 50 x 0.1 s level blocks), decremented after _accept (gate 1 note) — testable with WAV fixtures, no wall clock. One plain attribute, no lock, no Tk wait. Never a second listener or stream.
- Audit round fix: a mic error ends the hold (36a996c).
- Leaks: none. History: v3-37 and v3-37-r escalated on the silent full-suite run vs the 900 s idle watchdog (Architect config), fixed with watchdog.idleSec 1800 (A4); this run had 0 stalls.
