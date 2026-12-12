# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).
- Test level: a level-C test (full program run) where a level-A direct call gives the same proof is a finding (builder.md
  "Test levels", issue #107); so is a level-C file without an `E2E because` line.

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


## Item

ITEM: v3-37-voice-test-r-r (re-run of v3-37-voice-test-r) — v3-37-voice-test-r (re-run of v3-37-voice-test) — v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test-r by hand if the record code is the true pre-fix
Architect: no PRE-FIX — escalation class "builder did not finish after 3 continues" does not prove the code wrong; add PRE-FIX: escalated/v3-37-voice-test by hand if the record code is the true pre-fix
TIER: 2
ARCHITECT NOTE: v3-37 and v3-37-r escalated on watchdog stalls, not on the code: the builder's silent full-suite run (TEST-CMD, ~15-19 min) outlived the 900 s idle watchdog. Fixed: watchdog.idleSec 1800 (A4). Record code: escalated/v3-37-voice-test-r (5ee2d3b = the whole feature + README point 5; earlier escalated/v3-37-voice-test 4 commits). Reuse 5ee2d3b, run the full suite ONCE, fix what fails, finish any missing EXPECTED point; judge it fresh. No PRE-FIX.
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (direction "Voice test"; mockup design/ui-v3-refine.html scene 5 "Test voice"); README fixes recorded in the ledger HANDOFF (v3-35b review)
SYMPTOM (Impeccable critique 2026-12-12, F8 P2): the card's "Test" (window.py, controller.test_command, v3-15) runs the
  ACTION at once while Voice Commands has focus, so a game-scoped hotkey goes nowhere, and success gives no feedback.
  Gamers' real failure is RECOGNITION (low confidence), which the app gives no way to test. README.md (v3-35b) still says
  "Press **Test**" (~line 46) and claims the update "verifies its SHA-256 hash" without the condition (~lines 25-26, ~108;
  updater.py:209 verifies only `if expected is not None`).
EXPECTED (match the mockup):
1. Each command card's actions: "Test voice" (mic icon, ACCENT_TEXT) and "Run action" (play icon), both drawn icons with
   labels in the v3-35 style, keyboard-focusable with the v3-34 focus ring.
2. Test voice, while Listening is ON: an inline panel under that card says 'Say "<phrase>" now' with a pulsing record dot
   and "Listening for 5 s. Nothing is pressed during a test." For 5 s the RUNNING listener (never a second listener, never
   a second mic stream) reports that command's phrase (or one of its aliases) with its confidence and does NOT perform
   its action, play the trigger sound, consume cooldown, or add a Recent row for it. Other commands behave exactly as
   always during the test. Results: a gauge 0-100 % with a marker at the command's threshold and a verdict:
   - >= threshold: 'Heard "<phrase>" at 95%. It would fire.' (OK_TEXT)
   - < threshold: 'Heard "<phrase>" at 84%, below 90%. It would NOT fire.' (BAD_TEXT) + a link "Lower the threshold"
     that opens that command's editor with More options open.
   - nothing heard in 5 s: 'Nothing heard. Check the microphone or speak closer.' (MUTED)
   The panel closes on a new test, tab change, Esc, or editor open. Only one test at a time.
3. Test voice while Listening is OFF (or the mic is in error/reconnecting): the button stays enabled and the panel says
   "Turn on Listening to test your voice." with the "Start listening" action (same path as the header switch). It never
   opens the mic by itself.
4. Run action: the old test_command path, unchanged in effect, after a visible 3 s countdown in the button text
   ("Pressing in 3…", 2…, 1…) so the user can switch to the game; then "Sent Alt+C" (or the action summary) for ~2 s; a
   failure shows the v3-35 card-local message. Esc or a tab change cancels a running countdown (nothing is sent).
5. README.md: replace "Press **Test** to run the action once." with the Test voice / Run action behaviour; change both
   SHA-256 claims to say the setup is verified against its SHA-256 hash when the release lists one. No other README change.
GUARDS: recognition logic FROZEN (grammar = phrases + [unk], exact-match rule, per-command confidence/cooldown
  semantics, vocabulary check, silence re-fire) — the test only intercepts the ACTION of one command for 5 s; never two
  listeners; Tk thread never waits; no change to icons.py's mark/tray drawing or the V -> bars animation (user I66);
  v3-31..v3-36 behaviour unchanged; a new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74); tests use the
  REAL Vosk model with WAV fixtures (L69), never the real mic or real keys.
SCOPE: listener.py (a per-command test hold that reports instead of acting), controller.py (test session state, 5 s
  timeout, snapshot fields), window.py, the v3-35 icon module (mic + play icons), README.md (point 5 only),
  tests/test_v37_voice_test.py (new). Existing tests only where they pin the old "Test" button. Do NOT touch icons.py,
  settings.py (format), actions.py, global_hotkey.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T18-41-03-813Z_01a26b8f-0145-7094-8970-1e5816c8347c.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

RE-RUN (created by `run.ts rerun`): re-run of v3-37-voice-test-r, escalated — builder did not finish after 3 continues (last attempt: stall — session log 2026-12-12T21-02-09-592Z_01a26c10-2eb8-7051-90ba-a0a3acf426c4.jsonl…)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-37-voice-test-r/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

## Builder diff (ba9fe497e9bba2038421aa4076913c317a7e4252..36a996cbd6befbd3ba12b4cfa0cb41cb72ee9f0d)

```
diff --git a/README.md b/README.md
index 1cb6c35..88d20dc 100644
--- a/README.md
+++ b/README.md
@@ -22,8 +22,8 @@ keyboard hook and no injection into games.
 ## Update
 
 Open **Settings** and press **Check for updates** in the Updates card. The app also checks once at
-startup and then every 6 hours. It downloads the new setup from GitHub Releases and verifies its
-SHA-256 hash before running it.
+startup and then every 6 hours. It downloads the new setup from GitHub Releases and, when the
+release lists one, verifies its SHA-256 hash before running it.
 
 ## Uninstall
 
@@ -43,7 +43,10 @@ Settings and the error log live in `%APPDATA%\VoiceCommands\`.
    often.
 5. Choose the **Action type** — Hotkey, Media key, Type text, Launch app or Open URL — and fill in
    the value below it.
-6. Press **Test** to run the action once.
+6. Press **Test voice** on the card to say the phrase and see its confidence against the
+   command's own threshold: nothing is pressed, and a result below the threshold offers **Lower
+   the threshold**. **Run action** runs the action once, after a 3 s countdown so you can switch
+   to the game first. Both are on every command card.
 7. Press **Save**.
 8. The new card has its own switch. Turn it off to keep the command without using it; the card
    then shows **Off**.
@@ -105,8 +108,9 @@ the **Help** row whose **Open on GitHub** link opens this page.
 ## Privacy
 
 Nothing leaves your PC except the update check: the app asks GitHub Releases for the latest
-version and, when an update is installed, downloads the setup and verifies its SHA-256 hash. No
-audio is recorded to disk. Commands and settings stay in `%APPDATA%\VoiceCommands\settings.json`.
+version and, when an update is installed, downloads the setup and, when the release lists one,
+verifies its SHA-256 hash. No audio is recorded to disk. Commands and settings stay in
+`%APPDATA%\VoiceCommands\settings.json`.
 
 ## Building from source
 
diff --git a/controller.py b/controller.py
index 5ea41d1..2ac77e4 100644
--- a/controller.py
+++ b/controller.py
@@ -244,6 +244,15 @@ class AppController:
         self._action_runner = action_runner
         self.action_test_error = None
         self.action_test_phrase = None   # the card the sentence belongs to
+        # v3-35: the phrase of the action the last Test SENT (success), read and
+        # cleared by the card that shows "Sent ..." for a moment (v3-37).
+        self.action_test_sent = None
+        # v3-37 (F8): the ONE card's voice test, or None. Plain data (a dict),
+        # written under _run_lock like every other state field and copied by
+        # snapshot(): the listener's hold only REPORTS a confidence, so the Tk
+        # thread never waits on the run.
+        self._voice_test = None
+        self._voice_test_token = 0
         # The global pause/resume hotkey (v3-12): its OWN lock, never taken
         # while holding _toggle_lock or _run_lock -- stopping the registration
         # joins the `vcv-hotkey` thread, which reaches this controller through
@@ -481,9 +490,36 @@ class AppController:
             self.reconnecting = False
             self._recoverable_error = False
             self._allow_reconnect = True
+            # v3-37 (F8): a test asked for while Listening was off waits in
+            # `no-listening`; the USER's own click started this run, so only
+            # now is the hold armed on the live listener -- the app never opens
+            # the microphone by itself.
+            self._arm_pending_voice_test_locked(config)
         thread.start()
         return True
 
+    def _arm_pending_voice_test_locked(self, config):
+        """Arm a `no-listening` voice test on THIS run (holds _run_lock).
+
+        A command that is gone or switched off in the settings the run starts
+        with cannot be tested (its phrase is not in the grammar), so the session
+        goes instead of reporting a misleading "Nothing heard".
+        """
+        session = self._voice_test
+        if session is None or session["phase"] != "no-listening":
+            return
+        command = next((candidate for candidate in config.commands
+                        if candidate.phrase == session["phrase"]), None)
+        if command is None or not command.enabled:
+            self._voice_test = None
+            return
+        self._voice_test_token += 1
+        session["token"] = self._voice_test_token
+        session["threshold"] = command.min_confidence
+        session["aliases"] = tuple(command.aliases)
+        session["phase"] = "listening"
+        self._arm_voice_test_locked(session)
+
     def _make_listener(self, config, model):
         """A Listener for one run: the injected factory, or the real one."""
         if self._factory is not None:
@@ -521,6 +557,8 @@ class AppController:
             self.listening = False
             self.command_count = 0
             self.level = None
+            # v3-37 (F8): the run this test reported through is going away.
+            self._clear_voice_test_locked()
             if self.state != STATE_ERROR:
                 self.state = STATE_PAUSED
                 self.message = None
@@ -1149,6 +1187,9 @@ class AppController:
             # that dies DURING it (settings.save, or the stop/start below) must
             # keep its auto-reconnect, unlike one that was already paused.
             was_listening = self.listening
+            # v3-37: a saved change ends a running voice test (its command may
+            # be gone or re-thresholded), exactly like a tab change or a stop.
+            self._clear_voice_test_locked()
             # A poll already waiting for the microphone was cancelled above too;
             # the user did NOT pause, so the apply must re-arm it (v3-23 audit).
             was_reconnecting = self.reconnecting
@@ -1391,6 +1432,9 @@ class AppController:
             self.listening = False
             self.command_count = 0
             self.level = None
+            # v3-37 (F8): a run that ended on its own can never report the
+            # confidence of a test armed on it.
+            self._clear_voice_test_locked()
             if self.state == STATE_LISTENING:
                 self.state = STATE_PAUSED
                 self.message = ENDED_MESSAGE
@@ -1587,6 +1631,18 @@ class AppController:
             # poll. The run-end may be recorded already (_note_end) or still
             # ahead of us, so BOTH sites arm -- _arm is idempotent.
             with self._run_lock:
+                # v3-37 (F8): a test can no longer hear anything on this run, so
+                # the panel goes back to "Turn on Listening ..." instead of
+                # hanging on "Say ... now" forever.
+                if (self._voice_test is not None
+                        and self._voice_test["phase"] == "listening"):
+                    self._voice_test["phase"] = "no-listening"
+                    # The run may still be attached (a synthetic or in-flight
+                    # error, before its "stopped"): drop the hold too, so no
+                    # stale 5 s hold can report on a run that went to error.
+                    end = getattr(self._listener, "end_voice_test", None)
+                    if end is not None:
+                        end()
                 self._recoverable_error = bool(event.get("recoverable"))
                 if (self._recoverable_error and self._allow_reconnect
                         and not self._closed and not self.listening
@@ -1601,6 +1657,25 @@ class AppController:
                 self.warnings.append(event["message"])
             else:
                 self.warnings.append(f'{phrase}: {event["message"]}')
+        elif kind in ("voice-test", "voice-test-timeout"):
+            # v3-37 (F8): the ONE card's own result. The token keeps a queued
+            # result of a cancelled or older test out of a newer session.
+            with self._run_lock:
+                session = self._voice_test
+                # The phase too, not only the token: a late timeout/result for
+                # a session that already FINISHED (heard/timeout) or that never
+                # listens (no-listening/disabled) must not rewrite the verdict
+                # the user is reading.
+                if (session is None
+                        or event.get("token") != session["token"]
+                        or session.get("phase") != "listening"):
+                    return
+                if kind == "voice-test":
+                    session["phase"] = "heard"
+                    session["spoken"] = event.get("spoken")
+                    session["confidence"] = event.get("confidence")
+                else:
+                    session["phase"] = "timeout"
         # "stopped" changes nothing here: a paused run is already recorded by
         # stop_listener / _note_end, which notify the subscribers themselves
         # (this event arrives before that change is made). "ignored" only adds a
@@ -1675,6 +1750,73 @@ class AppController:
             self.action_test_error = action_test_message(command, exc)
             self.action_test_phrase = command.phrase
             self._notify()
+            return
+        # v3-37 (F8): a SUCCESSFUL Test is confirmed on its card ("Sent Alt+C");
+        # a failure keeps the v3-35 message and never shows a Sent line.
+        self.action_test_sent = command.phrase
+        self._notify()
+
+    # ---- a card's voice test (v3-37, F8) ----------------------------------
+    def begin_voice_test(self, command):
+        """Hold ONE command's phrase for 5 s of the RUNNING listener (F8).
+
+        The listener REPORTS that command's own confidence instead of acting on
+        it (no key, no trigger sound, no cooldown, no history row); every other
+        command behaves exactly as always. Nothing here opens the microphone: a
+        test asked for while Listening is off (or in error) waits in
+        `no-listening` and the user's own Start listening click arms it in
+        `_start_locked`. A switched-OFF command is reported as `disabled` -- its
+        phrase is not in the running grammar, so "Nothing heard" would accuse
+        the microphone.
+        """
+        with self._run_lock:
+            self._clear_voice_test_locked()
+            self._voice_test_token += 1
+            session = {"token": self._voice_test_token,
+                       "phrase": command.phrase,
+                       "aliases": tuple(command.aliases),
+                       "threshold": command.min_confidence,
+                       "phase": "listening", "spoken": None,
+                       "confidence": None}
+            self._voice_test = session
+            if not command.enabled:
+                session["phase"] = "disabled"
+            elif not self.listening or self.state != STATE_LISTENING:
+                session["phase"] = "no-listening"
+            else:
+                self._arm_voice_test_locked(session)
+            copy = dict(session)
+        self._notify()
+        return copy
+
+    def end_voice_test(self):
+        """The panel closed (a new test, a tab change, Esc, an editor, close)."""
+        with self._run_lock:
+            self._clear_voice_test_locked()
+        self._notify()
+
+    def _arm_voice_test_locked(self, session):
+        """Arm the LIVE run's own hold (caller holds _run_lock).
+
+        The seam is resolved with getattr: an injected test listener (or a run
+        already gone) has no hold, which is the `no-listening` panel, never an
+        exception on the Tk thread.
+        """
+        listener = self._listener
+        arm = getattr(listener, "begin_voice_test", None)
+        if arm is None:
+            session["phase"] = "no-listening"
+            return
+        arm((session["phrase"],) + tuple(session["aliases"]),
+            token=session["token"])
+
+    def _clear_voice_test_locked(self):
+        """Drop the session and any hold on the live run (holds _run_lock)."""
+        self._voice_test = None
+        listener = self._listener
+        end = getattr(listener, "end_voice_test", None)
+        if end is not None:
+            end()
 
     def _remember(self, phrase, hotkey, confidence, outcome, action_type="hotkey",
                   action_label="", auto_refire=False):
@@ -1731,6 +1873,10 @@ class AppController:
                     # saved value for the v3-13 settings UI.
                     "pause_hotkey": (self._hotkey.hotkey
                                      if self._hotkey is not None else ""),
+                    # v3-37 (F8): the ONE card's voice test (a COPY: the window
+                    # reads plain data and never the live session dict).
+                    "voice_test": (dict(self._voice_test)
+                                   if self._voice_test is not None else None),
                     "update": self._update_copy()}
 
     def _notify(self):
diff --git a/listener.py b/listener.py
index aba5678..1143440 100644
--- a/listener.py
+++ b/listener.py
@@ -84,6 +84,10 @@ FULL_SCALE = 32768                     # int16 samples: -32768..32767
 # state machine uses: a WAV fixture decodes ~46x faster than real time, so a
 # wall clock would make it untestable, L49).
 LEVEL_SEC = LEVEL_FRAMES / 16000       # 0.1 s per LEVEL_BYTES block
+# v3-37 (F8): a card's "Test voice" window. It is measured in the same level
+# blocks (5 s = 50 x 0.1 s), never on a wall clock: a WAV fixture decodes far
+# faster than real time, so only the audio clock makes the timeout testable.
+VOICE_TEST_BLOCKS = 50
 DEFAULT_SILENCE_DELAY_SEC = 2.0
 MIN_SILENCE_DELAY_SEC = 0.5
 MAX_SILENCE_DELAY_SEC = 10.0
@@ -301,6 +305,12 @@ class Listener:
        retry; a missing model, no enabled command and no known phrase stay
        plain)
       {"type": "stopped"}                (always the last event of a run)
+      {"type": "voice-test", "token": int, "phrase": str, "spoken": str,
+       "confidence": float}   (v3-37: a card's voice test HEARD its
+       phrase/alias; nothing was pressed, no cooldown spent, no history row:
+       the hold only REPORTS, it never acts)
+      {"type": "voice-test-timeout", "token": int}   (its 5 s of audio ended
+       with nothing heard)
 
     commands: the voice commands (settings.Command is this class). None means
     today's single default command.
@@ -345,6 +355,27 @@ class Listener:
         # The real stream's finished_callback event (set by _open_source); None
         # for an injected iterable source or a test that overrides _open_source.
         self._stream_finished = None
+        # v3-37 (F8): the ONE card's voice test, or None. A plain attribute
+        # (no lock): the controller writes it from another thread and the run
+        # reads it in _accept, so the Tk thread never waits for anything.
+        self._voice_test = None
+
+    # ---- a card's voice test (v3-37) -------------------------------------
+    def begin_voice_test(self, phrases, token=None):
+        """Hold ONE command's phrases for VOICE_TEST_BLOCKS level blocks.
+
+        While the hold lasts, `_accept` REPORTS a match (its confidence) instead
+        of running the action, playing the sound, spending the cooldown or
+        writing history, and the hold is cleared at once so normal recognition
+        resumes. Every other command, and every run with no hold, behaves
+        exactly as before (`_voice_test is None`).
+        """
+        self._voice_test = {"phrases": tuple(phrases), "token": token,
+                            "blocks_left": VOICE_TEST_BLOCKS}
+
+    def end_voice_test(self):
+        """Drop the hold (a cancelled test, a tab change, a run ending)."""
+        self._voice_test = None
 
     def run(self):
         """Run the loop until the stop event is set, the source ends, or an error."""
@@ -384,6 +415,10 @@ class Listener:
                                               for command, _ in active]})
                 level_tail = b""
                 chunk_tail = b""
+                # v3-37: the level blocks read in the current iteration. The
+                # hold is decremented AFTER _accept (gate 1 note 2), so a phrase
+                # spoken in the window's last chunk is still seen.
+                hold_blocks = 0
                 # v3-20: ONE pending automatic re-fire, run-local, so a stop or
                 # the end of the audio discards it for free. It is armed only by
                 # a command with refire_on_silence, and it is single-shot.
@@ -419,9 +454,11 @@ class Listener:
                     # to AcceptWaveform below: no second stream, no extra mic
                     # access, and recognition is untouched.
                     level_tail += chunk
+                    hold_blocks = 0
                     while len(level_tail) >= LEVEL_BYTES:
                         block = level_tail[:LEVEL_BYTES]
                         level_tail = level_tail[LEVEL_BYTES:]
+                        hold_blocks += 1
                         rms = input_level(block)
                         self.events.put({"type": "level", "rms": rms})
                         # v3-24: the fixed cutoff is only for an explicit
@@ -475,6 +512,15 @@ class Listener:
                         piece = chunk_tail[:RECOGNIZER_BYTES]
                         chunk_tail = chunk_tail[RECOGNIZER_BYTES:]
                         self._accept(rec, piece, by_phrase, last_fire, refire)
+                    # v3-37: the hold's own clock, on the audio's blocks (never
+                    # a wall clock), and AFTER this iteration's _accept calls.
+                    hold = self._voice_test
+                    if hold is not None and hold_blocks:
+                        hold["blocks_left"] -= hold_blocks
+                        if hold["blocks_left"] <= 0:
+                            self._voice_test = None
+                            self.events.put({"type": "voice-test-timeout",
+                                             "token": hold["token"]})
         except sd.PortAudioError as exc:
             # The microphone failed (open or mid-run). It is RECOVERABLE only
             # when the user did not ask to stop: the controller may retry it.
@@ -517,6 +563,18 @@ class Listener:
         if command is None or not words:
             return
         conf = min(w["conf"] for w in words)
+        # v3-37 (F8): a running card's voice test REPORTS this command's own
+        # confidence and nothing else -- no action, no trigger sound, no
+        # cooldown, no history row. The hold clears on the match, so speech
+        # after it is recognised (and acted on) exactly as always.
+        hold = self._voice_test
+        if hold is not None and result.get("text") in hold["phrases"]:
+            self._voice_test = None
+            self.events.put({"type": "voice-test", "token": hold["token"],
+                             "phrase": command.phrase,
+                             "spoken": result.get("text"),
+                             "confidence": conf})
+            return
         if conf < command.min_confidence:
             self._ignore(command, conf, "low-confidence")
             return
diff --git a/tests/test_actions_ui.py b/tests/test_actions_ui.py
index d0b27fd..a6a65e9 100644
--- a/tests/test_actions_ui.py
+++ b/tests/test_actions_ui.py
@@ -280,11 +280,30 @@ def test_browse_uses_the_injected_seam_and_never_opens_a_dialog(
         app_helpers.close_controller(controller)
 
 
-# ---- the cards and their Test button -------------------------------------
+# ---- the cards and their two actions -------------------------------------
+
+def run_action(window, index=0):
+    """Click a card's Run action and let its countdown finish (no real wait).
+
+    v3-37 (F8): the old Test is "Run action" now and it counts down first. The
+    per-second step is an instance attribute exactly so a test never sleeps 3 s
+    (and the shared root pumps Tk, which is what runs an `after` job).
+    """
+    window.run_action_step_ms = 1
+    window.editor_rows[index]["test_button"].invoke()
+
+    def finished():
+        window.root.update()
+        return window._run_countdown is None
+
+    assert app_helpers.wait_until(finished, timeout=5.0), \
+        "the Run action countdown never finished"
+    return window
+
 
 def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
         tmp_path, model, windows):
-    """A media card shows "Play / Pause" instead of empty keycaps, plus Test."""
+    """A media card shows "Play / Pause" instead of empty keycaps, plus Run."""
     path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
     calls = []
 
@@ -303,9 +322,10 @@ def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
         assert card["keys"].grid_info() == {}
         assert card["action"].cget("text") == "Play / Pause"
         assert card["test_button"] is not None
-        assert card["test_button"].cget("text") == "Test"
+        assert card["test_button"].cget("text") == "Run action"
+        assert card["voice_test_button"].cget("text") == "Test voice"
 
-        card["test_button"].invoke()
+        run_action(window)
         assert app_helpers.wait_until(lambda: calls == [("media", "play_pause")],
                                       timeout=5.0), calls
         # a Test runs one action: it never restarts the listener
@@ -331,7 +351,7 @@ def test_a_failed_test_names_itself_and_clears_on_the_next_test(
         editor_helpers.open_commands(window)
         editor_helpers.require_cards(window)
         card = window.editor_rows[0]
-        card["test_button"].invoke()
+        run_action(window)
 
         def painted_failure():
             window.drain()
@@ -347,7 +367,7 @@ def test_a_failed_test_names_itself_and_clears_on_the_next_test(
         assert window.editor_notice_label.cget("text") == ""
 
         controller._action_runner = lambda command: None
-        window.editor_rows[0]["test_button"].invoke()
+        run_action(window)
         assert window.editor_rows[0]["test_error"].cget("text") == ""
         assert failures == [True]
     finally:
diff --git a/tests/test_v36_copy_icons.py b/tests/test_v36_copy_icons.py
index 7477850..9340cca 100644
--- a/tests/test_v36_copy_icons.py
+++ b/tests/test_v36_copy_icons.py
@@ -82,6 +82,25 @@ def settings_file(tmp_path, commands=None):
         tmp_path / "settings.json", commands or [ONE_COMMAND, SECOND_COMMAND])
 
 
+def run_action(window, index=0):
+    """Click a card's Run action and let its countdown finish (v3-37, F8).
+
+    The old Test is "Run action" now: it counts down 3 s before sending. The
+    step is an instance attribute so a test never sleeps, and the shared root
+    is pumped because that is what runs an `after` job.
+    """
+    window.run_action_step_ms = 1
+    window.editor_rows[index]["test_button"].invoke()
+
+    def finished():
+        window.root.update()
+        return window._run_countdown is None
+
+    assert app_helpers.wait_until(finished, timeout=5.0), \
+        "the Run action countdown never finished"
+    return window
+
+
 def test_V335_REG_copy_icons_help_and_local_test_error(tmp_path, model, windows):
     """REGRESSION: V335_REG - drawn icons with labels, plain copy, help, F26."""
     window_module = app_helpers.tray_module("window")
@@ -111,8 +130,10 @@ def test_V335_REG_copy_icons_help_and_local_test_error(tmp_path, model, windows)
         first, second = window.editor_rows[:2]
         assert first["edit"].cget("text") == "Edit"
         assert first["delete"].cget("text") == "Delete"
-        assert first["test_button"].cget("text") == "Test"
-        for name in ("edit", "delete", "test_button"):
+        assert first["test_button"].cget("text") == "Run action"
+        assert first["voice_test_button"].cget("text") == "Test voice"
+        assert first["voice_test_button"].cget("text_color") == ui_theme.ACCENT_TEXT
+        for name in ("edit", "delete", "test_button", "voice_test_button"):
             assert first[name].cget("image") is not None, name
         assert first["confidence"].cget("text") == "fires at 90%+"
         assert first["cooldown"].cget("text") == "3 s cooldown"
@@ -231,7 +252,7 @@ def test_a_failed_test_shows_under_its_own_card_only(tmp_path, model, windows):
         editor_helpers.open_commands(window)
         editor_helpers.require_cards(window)
         first, second = window.editor_rows[:2]
-        first["test_button"].invoke()
+        run_action(window)
 
         def painted():
             window.drain()
@@ -252,7 +273,7 @@ def test_a_failed_test_shows_under_its_own_card_only(tmp_path, model, windows):
             encoding="utf-8")
         assert failures == [PHRASE]
         # the next Test clears it again
-        window.editor_rows[0]["test_button"].invoke()
+        run_action(window)
         assert window.editor_rows[0]["test_error"].cget("text") == ""
         assert window.editor_rows[0]["test_error"].winfo_manager() == ""
     finally:
diff --git a/tests/test_v36_undo_duplicate.py b/tests/test_v36_undo_duplicate.py
index 57cc44b..cac0edd 100644
--- a/tests/test_v36_undo_duplicate.py
+++ b/tests/test_v36_undo_duplicate.py
@@ -172,9 +172,14 @@ def test_V336_UNDO_REG_delete_undo_and_duplicate(tmp_path, model, windows):
             assert duplicate.cget("image") is not None, "Duplicate has no icon"
             assert duplicate.cget("compound") == "left"
             assert duplicate.cget("state") == "normal"
+        # v3-37 (F8): "Test voice" + "Run action" now lead the row, so the three
+        # admin actions follow them in the same left-to-right design order.
         columns = [int(window.editor_rows[0][name].grid_info()["column"])
                    for name in ("edit", "duplicate", "delete")]
-        assert columns == [1, 2, 3], columns
+        assert columns == [2, 3, 4], columns
+        leading = [int(window.editor_rows[0][name].grid_info()["column"])
+                   for name in ("voice_test_button", "test_button")]
+        assert leading == [0, 1], leading
 
         # ---- F30: the confirm's own apply SAVES first, then the toast shows
         window.delete_command_clicked(1)
diff --git a/tests/test_v37_voice_test.py b/tests/test_v37_voice_test.py
new file mode 100644
index 0000000..2a3869f
--- /dev/null
+++ b/tests/test_v37_voice_test.py
@@ -0,0 +1,668 @@
+"""v3.7 "Test voice" (v3-37, Impeccable F8): say a command's phrase and see the
+confidence against that command's threshold, with nothing pressed; the old key
+test becomes "Run action" with a 3 s countdown.
+
+Level A first: the defect lives in `listener._accept`, where a recognition is
+either ACTED on or `_ignore`d -- nothing can report one command's confidence
+without pressing its key and spending its cooldown. The regression test drives
+the REAL `Listener` through the REAL Vosk model with the WAV fixtures (L69),
+never the microphone and never a real key, and proves the hold REPORTS while
+another command still fires normally.
+
+The UI tests are level B on the session root (`shared_root`, L68) with a REAL
+AppController whose Listener is a recording fake (the mic is never opened), so
+the panel, the countdown and the cancellation paths are measured on real
+widgets.
+
+Everything this item ADDS is reached through `getattr` / a `require_...`
+helper that turns a missing seam into a PLAIN assertion (L18), so a pre-fix run
+fails as an assertion and never as a load error.
+"""
+
+import queue
+import wave
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import editor_helpers
+import settings
+import ui_theme
+import widgets
+from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Listener
+
+Command = settings.Command
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000  # bytes per chunk: what the mic callback delivers
+OTHER = "the weather is nice today"
+OTHER_HOTKEY = "ctrl+f1"
+
+
+def wav_chunks(name):
+    """One fixture's WAV body in the mic's chunk size."""
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
+
+
+def chained(*names):
+    """One audio stream: the fixtures played back to back."""
+    for name in names:
+        yield from wav_chunks(name)
+
+
+class Sender:
+    """Stand-in for keyboard.press_and_release: records instead of pressing."""
+
+    def __init__(self):
+        self.calls = []
+
+    def __call__(self, hotkey):
+        self.calls.append(hotkey)
+
+
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+def of_type(events, kind):
+    return [event for event in events if event["type"] == kind]
+
+
+def commands(a_min_confidence=MIN_CONFIDENCE):
+    """Command A (today's trigger) and command B: two phrases, two hotkeys."""
+    return [Command(PHRASE, HOTKEY, a_min_confidence, COOLDOWN_SEC),
+            Command(OTHER, OTHER_HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)]
+
+
+def run_held(chunks, model, command_list, hold_phrases, token=7):
+    """Run the real Listener with ONE voice-test hold armed before the audio."""
+    events = queue.Queue()
+    sender = Sender()
+    listen = Listener(events=events, send_key=sender, audio_source=chunks,
+                      model=model, commands=command_list)
+    begin = getattr(listen, "begin_voice_test", None)
+    assert begin is not None, "the listener's voice-test hold is not built yet"
+    begin(tuple(hold_phrases), token=token)
+    listen.run()
+    return sender, drain(events), listen
+
+
+# ---- the regression: a report, never an action ----------------------------
+
+def test_V337_VOICE_TEST_REG_reports_confidence_without_acting(model):
+    """The listener's hold reports one command and presses nothing (round 1).
+
+    Pre-fix the phrase is ACTED on: `alt+c` is pressed, a `triggered` event is
+    queued and the cooldown is spent -- there is no report at all.
+    """
+    sender, events, listen = run_held(chained("phrase.wav", "other.wav"), model,
+                                      commands(), (PHRASE,))
+
+    heard = of_type(events, "voice-test")
+    assert len(heard) == 1, events
+    assert heard[0].get("token") == 7
+    assert heard[0].get("phrase") == PHRASE
+    assert heard[0].get("spoken") == PHRASE
+    assert heard[0].get("confidence") == 1.0
+    # the tested command never acts, and writes no row of any kind for it
+    assert [(event["phrase"], event.get("hotkey"))
+            for event in of_type(events, "triggered")] == [(OTHER, OTHER_HOTKEY)]
+    assert of_type(events, "ignored") == []
+    assert sender.calls == [OTHER_HOTKEY]
+    # the hold is finished once it heard, so nothing is left armed
+    assert getattr(listen, "_voice_test", None) is None
+
+
+def test_the_hold_spends_no_cooldown_the_next_utterance_fires(model):
+    """Heard once, cleared at once: the SAME phrase 2 s later fires normally."""
+    sender, events, _ = run_held(wav_chunks("phrase_twice.wav"), model,
+                                 commands(), (PHRASE,))
+
+    assert len(of_type(events, "voice-test")) == 1, events
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [PHRASE]
+    assert sender.calls == [HOTKEY]
+
+
+def test_a_below_threshold_result_is_still_reported(model):
+    """A threshold above the measured 1.0 must not become low-confidence noise."""
+    sender, events, _ = run_held(wav_chunks("phrase.wav"), model,
+                                 commands(a_min_confidence=1.01), (PHRASE,))
+
+    heard = of_type(events, "voice-test")
+    assert len(heard) == 1, events
+    assert heard[0].get("confidence") == 1.0
+    assert of_type(events, "ignored") == []
+    assert of_type(events, "triggered") == []
+    assert sender.calls == []
+
+
+def test_an_alias_that_was_heard_reports_the_spoken_text(model):
+    """The hold covers the command's aliases and says which one was spoken."""
+    alias_command = [Command("play some music", OTHER_HOTKEY, MIN_CONFIDENCE,
+                             COOLDOWN_SEC, aliases=(PHRASE,))]
+    sender, events, _ = run_held(wav_chunks("phrase.wav"), model, alias_command,
+                                 ("play some music", PHRASE))
+
+    heard = of_type(events, "voice-test")
+    assert [(event.get("phrase"), event.get("spoken")) for event in heard] == [
+        ("play some music", PHRASE)]
+    assert of_type(events, "triggered") == []
+    assert sender.calls == []
+
+
+def test_nothing_heard_in_five_seconds_of_audio_times_out(model):
+    """5 s = 50 level blocks of the audio, never a wall clock."""
+    sender, events, _ = run_held(chained("other.wav", "other.wav"), model,
+                                 commands(), (PHRASE,))
+
+    assert of_type(events, "voice-test") == []
+    assert [event.get("token") for event in of_type(events, "voice-test-timeout")] \
+        == [7]
+    # the OTHER command behaves exactly as always during the test
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [OTHER]
+    assert sender.calls == [OTHER_HOTKEY]
+
+
+# ---- level B: the card's two actions on real widgets ----------------------
+
+ALIAS = "clip that now"
+COMMANDS = [
+    {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
+     "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
+     "action_value": "", "action_args": "", "enabled": True,
+     "aliases": [ALIAS], "refire_on_silence": False, "silence_delay_sec": 2.0},
+    {"phrase": OTHER, "hotkey": OTHER_HOTKEY, "min_confidence": 0.9,
+     "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
+     "action_value": "", "action_args": ""},
+]
+
+
+@pytest.fixture
+def voice_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
+
+
+@pytest.fixture
+def windows(voice_root):
+    with app_helpers.windows_on(voice_root) as build:
+        yield build
+
+
+def require_voice_test(window):
+    """This item's card panel and its window seams, or a PLAIN assertion (L18)."""
+    for name in ("voice_test_clicked", "_paint_voice_tests",
+                 "_on_window_escape", "_run_countdown_tick"):
+        if getattr(window, name, None) is None:
+            pytest.fail("the card's voice test is not built yet", pytrace=False)
+    for entry in window.editor_rows:
+        for key in ("voice_test_button", "voice_test", "vt_head", "vt_body",
+                    "vt_dot", "vt_gauge", "vt_bar", "vt_marker", "vt_verdict",
+                    "vt_link"):
+            if entry.get(key) is None:
+                pytest.fail("the card's voice test panel is not built yet",
+                            pytrace=False)
+    return window
+
+
+def _idle_audio(stop_event):
+    """No audio at all: the listener emits "listening" and never ages a hold.
+
+    `app_helpers.never_ending_audio()` feeds 0.5 s of audio every 50 ms, so the
+    hold's 50-block (5 s of AUDIO) clock would expire in ~0.5 s of WALL clock
+    under a UI assertion. This source never yields a block, so a UI test owns
+    the hold's whole life; `stop_event.set()` still ends its feeder thread.
+    """
+    stop_event.wait()
+    if False:
+        yield b""
+
+
+def make_voice_controller(tmp_path, model, runner=None, commands=None):
+    """A real AppController with injected listener seams and action runner.
+
+    The mic is never opened (_idle_audio), no real key is pressed
+    (app_helpers.Sender) and no real action runs: `runner` records instead.
+    """
+    controller_module = app_helpers.tray_module("controller")
+    path = app_helpers.write_settings(tmp_path / "voice.json",
+                                      commands or COMMANDS)
+
+    def factory(config, events, stop_event):
+        return Listener(events=events, stop_event=stop_event,
+                        send_key=app_helpers.Sender(),
+                        audio_source=_idle_audio(stop_event),
+                        model=model, commands=config.commands)
+
+    controller = controller_module.AppController(
+        settings_path=path, listener_factory=factory, action_runner=runner)
+    controller.use_model(model)
+    return controller
+
+
+def opened_windows(tmp_path, model, windows, runner=None, commands=None):
+    """(controller, window) with the Commands tab open and its cards built."""
+    controller = make_voice_controller(tmp_path, model, runner=runner,
+                                       commands=commands)
+    window = windows(controller)
+    editor_helpers.open_commands(window)
+    editor_helpers.require_cards(window)
+    return controller, require_voice_test(window)
+
+
+def result_event(controller, confidence, spoken=PHRASE):
+    """The listener's own `voice-test` event for the session in flight."""
+    session = controller.snapshot()["voice_test"]
+    assert session is not None, "the controller holds no voice-test session"
+    controller.events.put({"type": "voice-test", "token": session["token"],
+                           "phrase": session["phrase"], "spoken": spoken,
+                           "confidence": confidence})
+    return session
+
+
+def pump(window, predicate, timeout=5.0):
+    """Wait for `predicate` with Tk pumped (an `after` job needs it)."""
+    def check():
+        window.root.update()
+        window.drain()
+        return predicate()
+
+    assert app_helpers.wait_until(check, timeout=timeout), predicate()
+
+
+# ---- REGRESSION: Test voice reports through the RUNNING listener ----------
+
+def test_V337_VTUI_REG_test_voice_reports_the_confidence_and_presses_nothing(
+        tmp_path, model, windows):
+    """REGRESSION: V337_VTUI_REG - one card's test reports; nothing is pressed.
+
+    Pre-fix (round 1 committed only the listener's hold) a card has ONE action,
+    "Test": clicking it runs the action at once -- there is no panel, no session
+    and no way to learn a confidence. The head line, the held phrase and the
+    verdict below are all absent, and the action runner is called instead.
+    """
+    calls = []
+    controller, window = opened_windows(
+        tmp_path, model, windows,
+        runner=lambda command: calls.append(command.phrase))
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        assert card["voice_test_button"].cget("text") == "Test voice"
+        assert card["test_button"].cget("text") == "Run action"
+
+        card["voice_test_button"].invoke()
+        session = controller.snapshot()["voice_test"]
+        assert session is not None, "Test voice started no session"
+        assert session["phase"] == "listening"
+        assert session["phrase"] == PHRASE
+        # the RUNNING listener holds this command's phrase and its alias
+        hold = getattr(controller._listener, "_voice_test", None)
+        assert hold is not None, "the running listener holds nothing"
+        assert set(hold["phrases"]) == {PHRASE, ALIAS}
+        assert hold["token"] == session["token"]
+        # the panel says what to do, with the pulsing record dot
+        panel = card["voice_test"]
+        assert panel.winfo_manager() == "grid"
+        assert card["vt_head"].cget("text") == 'Say \u201c%s\u201d now' % PHRASE
+        assert card["vt_body"].cget("text") == (
+            "Listening for 5 s. Nothing is pressed during a test.")
+        assert card["vt_dot"].winfo_manager() == "grid"
+        # nothing was pressed and no verdict is claimed yet
+        assert calls == []
+        assert card["vt_verdict"].winfo_manager() == ""
+        assert card["vt_link"].winfo_manager() == ""
+
+        # the listener's own report: 95 % against a 90 % threshold
+        result_event(controller, 0.95)
+        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
+        assert card["vt_verdict"].cget("text") == (
+            "Heard \u201c%s\u201d at 95%%. It would fire." % PHRASE)
+        assert card["vt_verdict"].cget("text_color") == ui_theme.OK_TEXT
+        assert float(card["vt_bar"].place_info()["relwidth"]) == pytest.approx(0.95)
+        assert float(card["vt_marker"].place_info()["relx"]) == pytest.approx(0.9)
+        assert card["vt_dot"].winfo_manager() == ""      # the pulse stopped
+        assert calls == []                               # STILL nothing pressed
+        assert controller.snapshot()["history"] == ()
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_below_threshold_verdict_offers_lowering_the_threshold(
+        tmp_path, model, windows):
+    """84 % under a 90 % threshold: BAD TEXT and a link to that command's editor."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        result_event(controller, 0.84)
+        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
+
+        assert card["vt_verdict"].cget("text") == (
+            "Heard \u201c%s\u201d at 84%%, below 90%%. It would NOT fire." % PHRASE)
+        assert card["vt_verdict"].cget("text_color") == ui_theme.BAD_TEXT
+        assert card["vt_bar"].cget("fg_color") == ui_theme.BAD
+        assert float(card["vt_bar"].place_info()["relwidth"]) == pytest.approx(0.84)
+        # the marker stays ON the threshold, clamped inside the track
+        assert float(card["vt_marker"].place_info()["relx"]) == pytest.approx(0.9)
+        assert card["vt_link"].winfo_manager() == "grid"
+        assert card["vt_link"].cget("text") == "Lower the threshold"
+
+        card["vt_link"].invoke()
+        assert window.form_open is True, "the link opened no editor"
+        assert window.editing_index == 0
+        assert window.more_open is True, "the threshold slider stayed hidden"
+        assert controller.snapshot()["voice_test"] is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_nothing_heard_says_so_in_a_muted_line(tmp_path, model, windows):
+    """A 5 s timeout is a MUTED sentence, never a fake confidence."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        session = controller.snapshot()["voice_test"]
+        controller.events.put({"type": "voice-test-timeout",
+                               "token": session["token"]})
+        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
+
+        assert card["vt_verdict"].cget("text") == (
+            "Nothing heard. Check the microphone or speak closer.")
+        assert card["vt_verdict"].cget("text_color") == ui_theme.MUTED
+        assert card["vt_link"].winfo_manager() == ""
+        assert float(card["vt_bar"].place_info()["relwidth"]) == 0.0
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_while_listening_is_off_the_panel_offers_start_listening(
+        tmp_path, model, windows):
+    """Paused: the panel explains it and the mic is NOT opened by the test."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.snapshot()["listening"] is False
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+
+        session = controller.snapshot()["voice_test"]
+        assert session is not None and session["phase"] == "no-listening"
+        assert card["vt_head"].cget("text") == "Turn on Listening to test your voice."
+        assert card["vt_head"].cget("text_color") == ui_theme.MUTED
+        assert card["vt_link"].cget("text") == "Start listening"
+        assert card["vt_link"].winfo_manager() == "grid"
+        assert card["vt_gauge"].winfo_manager() == ""
+        assert card["vt_dot"].winfo_manager() == ""
+        assert controller._listener is None, "the test opened the microphone"
+        assert len(app_helpers.listener_threads()) == 0
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_start_listening_arms_the_pending_test_on_the_new_run(
+        tmp_path, model, windows):
+    """The USER's click starts the run; only then is the hold armed (F9 path)."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        card["vt_link"].invoke()
+        pump(window, lambda: controller.snapshot()["voice_test"] is not None
+             and controller.snapshot()["voice_test"]["phase"] == "listening",
+             timeout=10.0)
+        session = controller.snapshot()["voice_test"]
+        assert session["phase"] == "listening"
+        assert controller.snapshot()["listening"] is True
+        hold = getattr(controller._listener, "_voice_test", None)
+        assert hold is not None and hold["token"] == session["token"]
+        assert card["vt_head"].cget("text") == 'Say \u201c%s\u201d now' % PHRASE
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_microphone_error_turns_the_panel_back_to_turn_on_listening(
+        tmp_path, model, windows):
+    """A recoverable mic error mid-test closes the panel's promise (EXPECTED 3).
+
+    The run can no longer hear the phrase, so the panel offers Listening again
+    and the run's hold is dropped -- a stale hold would keep reporting on the
+    next session's token.
+    """
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        hold = getattr(controller._listener, "_voice_test", None)
+        assert hold is not None, "the running listener holds nothing"
+        assert card["vt_dot"].winfo_manager() == "grid"
+        assert window._pulse_job is not None
+
+        controller.events.put({"type": "error", "recoverable": True,
+                               "message": "microphone unplugged"})
+        pump(window, lambda: card["vt_head"].cget("text")
+             == "Turn on Listening to test your voice.")
+
+        session = controller.snapshot()["voice_test"]
+        assert session is not None and session["phase"] == "no-listening"
+        assert card["vt_link"].cget("text") == "Start listening"
+        assert card["vt_link"].winfo_manager() == "grid"
+        assert card["vt_gauge"].winfo_manager() == ""
+        assert card["vt_dot"].winfo_manager() == ""
+        assert window._pulse_job is None
+        assert getattr(controller._listener, "_voice_test", None) is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_late_result_never_rewrites_a_finished_test(tmp_path, model, windows):
+    """A stale timeout/result after "heard" leaves the shown verdict alone."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        result_event(controller, 0.84)
+        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
+        session = controller.snapshot()["voice_test"]
+        assert session["phase"] == "heard"
+        verdict = card["vt_verdict"].cget("text")
+
+        # a same-token timeout and a same-token result, both LATE
+        controller.events.put({"type": "voice-test-timeout",
+                               "token": session["token"]})
+        controller.events.put({"type": "voice-test", "token": session["token"],
+                               "phrase": session["phrase"], "spoken": PHRASE,
+                               "confidence": 0.99})
+        controller.events.put({"type": "warning", "message": "vt sentinel"})
+        assert app_helpers.wait_until(
+            lambda: "vt sentinel" in controller.warnings, timeout=5.0)
+        pump(window, lambda: True)
+
+        assert controller.snapshot()["voice_test"]["phase"] == "heard"
+        assert card["vt_verdict"].cget("text") == verdict
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_esc_closes_the_voice_test_panel(tmp_path, model, windows):
+    """Esc ends the session and hides the panel (countdown handled above)."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        assert card["voice_test"].winfo_manager() == "grid"
+        window._visible = True
+        assert window._on_window_escape() == "break"
+        assert controller.snapshot()["voice_test"] is None
+        assert card["voice_test"].winfo_manager() == ""
+        assert window._pulse_job is None
+        assert getattr(controller._listener, "_voice_test", None) is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_both_card_actions_are_tab_reachable_with_the_focus_ring(
+        tmp_path, model, windows):
+    """Test voice and Run action follow the v3-34 focus ring."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        card = window.editor_rows[0]
+        for name in ("voice_test_button", "test_button"):
+            target = widgets.focus_target(card[name])
+            assert target.cget("takefocus") == 1, f"{name} is not Tab-reachable"
+            assert str(target) in window.focus_rings._targets, (
+                f"{name} has no focus ring")
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_switched_off_command_asks_to_be_turned_on(tmp_path, model, windows):
+    """A disabled phrase is not in the grammar: say so, never "nothing heard"."""
+    disabled = [dict(COMMANDS[0], enabled=False)]
+    controller, window = opened_windows(tmp_path, model, windows,
+                                        commands=disabled)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        session = controller.snapshot()["voice_test"]
+        assert session is not None and session["phase"] == "disabled"
+        assert card["vt_head"].cget("text") == "Turn this command on to test it."
+        assert card["vt_head"].cget("text_color") == ui_theme.MUTED
+        assert card["vt_link"].winfo_manager() == ""
+        assert card["vt_gauge"].winfo_manager() == ""
+        assert getattr(controller._listener, "_voice_test", None) is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+# ---- Run action: the 3 s countdown ----------------------------------------
+
+def tick_countdown(window):
+    """Advance the countdown by one second WITHOUT a real 1 s wait."""
+    job = window._run_countdown_job
+    assert job is not None, "the countdown armed no `after` job"
+    window.root.after_cancel(job)
+    window._run_countdown_tick()
+
+
+def test_run_action_counts_down_three_seconds_then_sends_once(
+        tmp_path, model, windows):
+    """Send Alt+C (pressing 3, 2, 1) -- one action, never on the click."""
+    calls = []
+    controller, window = opened_windows(
+        tmp_path, model, windows,
+        runner=lambda command: calls.append(command.phrase))
+    try:
+        card = window.editor_rows[0]
+        card["test_button"].invoke()
+        assert card["test_button"].cget("text") == "Pressing in 3\u2026"
+        assert calls == []
+        tick_countdown(window)
+        assert card["test_button"].cget("text") == "Pressing in 2\u2026"
+        assert calls == []
+        tick_countdown(window)
+        assert card["test_button"].cget("text") == "Pressing in 1\u2026"
+        assert calls == []
+        tick_countdown(window)
+        assert app_helpers.wait_until(lambda: calls == [PHRASE], timeout=5.0), calls
+        pump(window, lambda: card["test_button"].cget("text") == "Sent Alt+C")
+        assert window._run_countdown is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_esc_cancels_a_running_countdown_with_nothing_sent(tmp_path, model,
+                                                           windows):
+    """Esc during the countdown sends nothing and restores the button."""
+    calls = []
+    controller, window = opened_windows(
+        tmp_path, model, windows,
+        runner=lambda command: calls.append(command.phrase))
+    try:
+        card = window.editor_rows[0]
+        card["test_button"].invoke()
+        assert card["test_button"].cget("text") == "Pressing in 3\u2026"
+        window._visible = True                 # a real window is on screen
+        assert window._on_window_escape() == "break"
+        assert window._run_countdown is None
+        assert card["test_button"].cget("text") == "Run action"
+        window.root.update()
+        assert calls == []
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_successful_run_action_shows_sent_alt_c(tmp_path, model, windows):
+    """A success confirms itself on the card; Esc/tab restore the label."""
+    controller, window = opened_windows(tmp_path, model, windows,
+                                        runner=lambda command: None)
+    try:
+        card = window.editor_rows[0]
+        card["test_button"].invoke()
+        tick_countdown(window)
+        tick_countdown(window)
+        tick_countdown(window)
+        pump(window, lambda: card["test_button"].cget("text") == "Sent Alt+C")
+        assert card["test_button"].cget("text_color") == ui_theme.OK_TEXT
+        # the card-local error line stays empty on a success
+        assert card["test_error"].cget("text") == ""
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_a_tab_change_or_an_editor_closes_the_panel(tmp_path, model, windows):
+    """The panel closes on a tab change and on an editor (its session ends)."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        assert card["voice_test"].winfo_manager() == "grid"
+        window.tabs.set("Activity")
+        window._on_tab_changed("Activity")
+        assert controller.snapshot()["voice_test"] is None
+        assert card["voice_test"].winfo_manager() == ""
+
+        window.show_commands_tab()
+        editor_helpers.require_cards(window)
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        assert card["voice_test"].winfo_manager() == "grid"
+        window.edit_command_clicked(1)
+        assert window.form_open is True
+        assert controller.snapshot()["voice_test"] is None
+    finally:
+        app_helpers.close_controller(controller)
+
+
+def test_the_record_dot_pulses_with_one_job_only(tmp_path, model, windows):
+    """At most ONE live pulse job while listening; none once the test ends."""
+    controller, window = opened_windows(tmp_path, model, windows)
+    try:
+        assert controller.start_listener() is True
+        card = window.editor_rows[0]
+        card["voice_test_button"].invoke()
+        job = window._pulse_job
+        assert job is not None, "the record dot does not pulse"
+        window._paint_voice_tests()
+        window._paint_voice_tests()
+        assert window._pulse_job == job, "a repaint armed a second pulse job"
+        result_event(controller, 0.95)
+        pump(window, lambda: card["vt_head"].cget("text") == "Test finished")
+        assert window._pulse_job is None, "the pulse outlived the test"
+    finally:
+        app_helpers.close_controller(controller)
diff --git a/ui_icons.py b/ui_icons.py
index e7b9833..7af6d23 100644
--- a/ui_icons.py
+++ b/ui_icons.py
@@ -35,7 +35,7 @@ STROKE = 1.8                     # the design's stroke-width
 SUPERSAMPLE = 4                  # 4x mask, LANCZOS downscale: clean round caps
 
 NAMES = ("pencil", "trash", "copy", "refresh", "chevron_right",
-         "chevron_down", "check", "close")
+         "chevron_down", "check", "close", "mic", "play")
 
 
 def _arc(cx, cy, radius, start_deg, end_deg, steps=32):
@@ -79,6 +79,14 @@ SHAPES = {
     "check": ([(5, 13), (9, 17), (19, 7)],),
     # "M6 6l12 12M18 6L6 18" -- a banner's dismiss.
     "close": ([(6, 6), (18, 18)], [(18, 6), (6, 18)]),
+    # v3-37 (F8): a card's Test voice -- the mockup's microphone
+    # (design/ui-v3-refine.html:302): the capsule "rect x9 y3 w6 h11 rx3", its
+    # yoke "M5 11a7 7 0 0 0 14 0" and the stem "M12 18v3".
+    "mic": (_arc(12, 6, 3, 180, 360) + [(15, 11)]
+            + _arc(12, 11, 3, 0, 180) + [(9, 6)],
+            _arc(12, 11, 7, 180, 0), [(12, 18), (12, 21)]),
+    # "M7 5l12 7-12 7z" -- the mockup's play triangle, closed.
+    "play": ([(7, 5), (19, 12), (7, 19), (7, 5)],),
 }
 
 _cache = {}
diff --git a/window.py b/window.py
index 8d3bf00..a7b06d7 100644
--- a/window.py
+++ b/window.py
@@ -245,7 +245,31 @@ MEDIA_FIELD_LABEL = "Media key"
 TEXT_FIELD_LABEL = "Text to type"
 PATH_FIELD_LABEL = "Executable"
 URL_FIELD_LABEL = "URL"
-TEST_BUTTON = "Test"
+# v3-37 (F8): the card's TWO actions. "Test voice" REPORTS the confidence of
+# this command's own phrase against its threshold and presses nothing; the old
+# Test is "Run action" with a visible countdown, so the user can switch to the
+# game first (a game-scoped hotkey goes to the foreground window).
+VOICE_TEST_BUTTON = "Test voice"
+RUN_ACTION_BUTTON = "Run action"
+VOICE_TEST_SAY = "Say \u201c{phrase}\u201d now"
+VOICE_TEST_FINISHED = "Test finished"
+VOICE_TEST_LISTENING = "Listening for 5 s. Nothing is pressed during a test."
+VOICE_TEST_HEARD_FIRE = "Heard \u201c{spoken}\u201d at {percent}%. It would fire."
+VOICE_TEST_HEARD_BELOW = ("Heard \u201c{spoken}\u201d at {percent}%, below "
+                          "{threshold}%. It would NOT fire.")
+VOICE_TEST_NOTHING = "Nothing heard. Check the microphone or speak closer."
+VOICE_TEST_TURN_ON = "Turn on Listening to test your voice."
+VOICE_TEST_DISABLED = "Turn this command on to test it."
+VOICE_TEST_LOWER = "Lower the threshold"
+VOICE_TEST_SCALE_LOW = "0%"
+VOICE_TEST_SCALE_NEEDS = "needs {percent}%"
+VOICE_TEST_SCALE_HIGH = "100%"
+VOICE_TEST_PULSE_MS = 500          # the record dot's pulse: ONE `after` job
+RUN_ACTION_STEPS = 3              # "Pressing in 3\u2026" then 2, 1, send
+RUN_ACTION_STEP_MS = 1000         # one countdown second
+RUN_ACTION_SENT_MS = 2000         # how long "Sent Alt+C" stays on the button
+RUN_ACTION_PRESSING = "Pressing in {step}\u2026"
+RUN_ACTION_SENT = "Sent {summary}"
 EDIT_BUTTON = "Edit"
 DELETE_BUTTON = "Delete"
 # v3-36 (F30/F39): the delete toast and the card's Duplicate action.
@@ -628,6 +652,16 @@ class StatusWindow:
         self.action_problem_label = None
         self.action_test_message = ""
         self.action_test_phrase = None  # the card the message belongs to (F26)
+        # v3-37 (F8): the Run action countdown / "Sent ..." line and the voice
+        # test's pulse dot. Widget state only, driven by `after` jobs that are
+        # cancelled when the card, the tab or the window goes away.
+        self._run_countdown = None      # {"index": int, "step": int} or None
+        self._run_countdown_job = None
+        self._run_sent = None           # {"index": int, "text": str} or None
+        self._run_sent_job = None
+        self.run_action_step_ms = RUN_ACTION_STEP_MS
+        self._pulse_job = None
+        self._pulse_phase_on = False
         self.hotkey_mode = "record"     # "record" (keycaps) or "type" (entry)
         self.touched = {}               # field -> the user changed it
         self._stored_confidence = None  # the edited command's stored value
@@ -1015,6 +1049,11 @@ class StatusWindow:
         self.refreshing = False          # a refresh in flight will never report back
         self._unbind_recorder()          # a stale root KeyPress binding is fatal
         self._unbind_window_keys()       # v3-34: so are stale accelerators
+        # v3-37 (F8): a countdown may never send after the window is gone, and
+        # the controller's voice-test session ends with its panel.
+        self._cancel_run_countdown(repaint=False)
+        self.controller.end_voice_test()
+        self._pulse_job = None
         self.focus_rings.unbind()
         self.pause_recording = False
         self._unbind_pause_recorder()
@@ -1937,6 +1976,10 @@ class StatusWindow:
         self._stop_recording()           # leaving or re-entering disarms it too
         self._stop_pause_recording()
         self._disarm_undo()             # v3-36: a tab change ends the Undo
+        # v3-37 (F8): and a running voice test or a Run action countdown.
+        self._cancel_run_countdown()
+        if self._voice_test_open():
+            self._close_voice_test()
         self.current_tab = name
         self._show_frame(name)
         if name == SETTINGS_TAB:
@@ -2230,6 +2273,7 @@ class StatusWindow:
         """
         self._assert_main_thread()
         self._adopt_action_test_error()
+        self._adopt_action_test_sent()
         if state["errors"] and self.form_open:
             self._close_form()                 # never edit over a broken file
         model = self.controller.model
@@ -2242,8 +2286,13 @@ class StatusWindow:
                self.hotkey_mode, model is None, self.controller.model_error)
         if key == self._editor_key:
             self._render_command_switches(state)
+            self._paint_voice_tests()
             return
         self._editor_key = key
+        # v3-37 (F8): the widgets the test's panel and the countdown wrote go
+        # with the rebuild, so both end FIRST (nothing is sent by a rebuild).
+        self._cancel_run_countdown(repaint=False)
+        self._close_voice_test()
         self.recording = False                 # the widgets that showed it go
         self._unbind_recorder()
         self.editor_rows = []                  # drop the old widgets FIRST
@@ -2302,6 +2351,7 @@ class StatusWindow:
         self._notice(self.delete_reason_label,
                      DELETE_LAST_REASON if last_one and not broken else "")
         self._paint_editor_notice()
+        self._paint_voice_tests()
         if self.form_open:
             self._update_form()
         # v3-34 (F5): the rebuilt cards' buttons and switches take focus too.
@@ -2407,6 +2457,11 @@ class StatusWindow:
                  "confidence": confidence_label,
                  "cooldown": cooldown_label,
                  "action": action_badge, "test_button": None,
+                 "voice_test_button": None, "voice_test": None,
+                 "vt_dot": None, "vt_head": None, "vt_body": None,
+                 "vt_gauge": None, "vt_bar": None, "vt_marker": None,
+                 "vt_needs": None, "vt_scale": None, "vt_verdict": None,
+                 "vt_link": None,
                  "test_error": None,
                  "switch": None, "status": None,
                  "duplicate": None,
@@ -2419,7 +2474,11 @@ class StatusWindow:
         actions_row = ctk.CTkFrame(card, fg_color="transparent")
         actions_row.grid(row=5, column=0, columnspan=2, sticky="ew",
                          padx=(14, 8), pady=(0, 10))
-        actions_row.grid_columnconfigure(0, weight=1)
+        # v3-37 (F8): the mockup's .acts row starts with the two voice actions
+        # (design/ui-v3-refine.html:302-303); the stretched column holds "Run
+        # action" at its left edge, so the left cluster stays left and Edit /
+        # Duplicate / Delete keep the card's right edge.
+        actions_row.grid_columnconfigure(1, weight=1)
         # v3-21: the per-command ON/OFF switch, same styling as the master
         # Listening switch; the status label makes a disabled card unmistakable.
         toggle_row = ctk.CTkFrame(card, fg_color="transparent")
@@ -2443,7 +2502,7 @@ class StatusWindow:
         entry["status"] = status
         if self.pending_delete == index and not broken and not last_one:
             confirm_row = ctk.CTkFrame(actions_row, fg_color="transparent")
-            confirm_row.grid(row=0, column=0, columnspan=4, sticky="w")
+            confirm_row.grid(row=0, column=0, columnspan=5, sticky="w")
             entry["confirm"] = ctk.CTkLabel(confirm_row, text="Delete?",
                                             font=ui_theme.font(11),
                                             text_color=ui_theme.MUTED)
@@ -2462,14 +2521,22 @@ class StatusWindow:
                 font=ui_theme.font(11), command=self.cancel_delete_clicked)
             entry["confirm_keep"].grid(row=0, column=2, padx=2)
         else:
+            entry["voice_test_button"] = ctk.CTkButton(
+                actions_row, text=VOICE_TEST_BUTTON, width=100, height=30,
+                image=self._icon_image("mic", ui_theme.ACCENT_TEXT),
+                compound="left", corner_radius=ui_theme.RADIUS_S,
+                fg_color="transparent", hover_color=ui_theme.SURFACE_2,
+                text_color=ui_theme.ACCENT_TEXT, font=ui_theme.font(11),
+                command=lambda i=index: self.voice_test_clicked(i))
+            entry["voice_test_button"].grid(row=0, column=0, sticky="w", padx=2)
             entry["test_button"] = ctk.CTkButton(
-                actions_row, text=TEST_BUTTON, width=54, height=30,
-                image=self._icon_image("check", ui_theme.MUTED),
+                actions_row, text=RUN_ACTION_BUTTON, width=112, height=30,
+                image=self._icon_image("play", ui_theme.MUTED),
                 compound="left", corner_radius=ui_theme.RADIUS_S,
                 fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                 text_color=ui_theme.MUTED, font=ui_theme.font(11),
                 command=lambda i=index: self.test_command_clicked(i))
-            entry["test_button"].grid(row=0, column=0, sticky="w", padx=2)
+            entry["test_button"].grid(row=0, column=1, sticky="w", padx=2)
             entry["edit"] = ctk.CTkButton(
                 actions_row, text=EDIT_BUTTON, width=58, height=30,
                 image=self._icon_image("pencil", ui_theme.MUTED),
@@ -2477,7 +2544,7 @@ class StatusWindow:
                 fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                 text_color=ui_theme.MUTED, font=ui_theme.font(11),
                 command=lambda i=index: self.edit_command_clicked(i))
-            entry["edit"].grid(row=0, column=1, sticky="e", padx=2)
+            entry["edit"].grid(row=0, column=2, sticky="e", padx=2)
             # v3-36 (F39): a variant of this command without retyping it.
             entry["duplicate"] = ctk.CTkButton(
                 actions_row, text=DUPLICATE_BUTTON, width=86, height=30,
@@ -2486,7 +2553,7 @@ class StatusWindow:
                 fg_color="transparent", hover_color=ui_theme.SURFACE_2,
                 text_color=ui_theme.MUTED, font=ui_theme.font(11),
                 command=lambda i=index: self.duplicate_command_clicked(i))
-            entry["duplicate"].grid(row=0, column=2, sticky="e", padx=2)
+            entry["duplicate"].grid(row=0, column=3, sticky="e", padx=2)
             entry["delete"] = ctk.CTkButton(
                 actions_row, text=DELETE_BUTTON, width=70, height=30,
                 image=self._icon_image("trash", ui_theme.MUTED),
@@ -2497,7 +2564,7 @@ class StatusWindow:
                 text_color=ui_theme.MUTED,
                 font=ui_theme.font(11),
                 command=lambda i=index: self.delete_command_clicked(i))
-            entry["delete"].grid(row=0, column=3, sticky="e", padx=2)
+            entry["delete"].grid(row=0, column=4, sticky="e", padx=2)
             for sequence, active in (("<Enter>", True), ("<Leave>", False)):
                 entry["delete"].bind(
                     sequence,
@@ -2506,6 +2573,11 @@ class StatusWindow:
                     add="+")
             entry["test_button"].configure(
                 state="disabled" if broken else "normal")
+            # v3-37 (F8): Test voice stays usable while Listening is off and on
+            # a switched-OFF card (the panel explains both; the button never
+            # opens the microphone itself) -- only a broken file disables it.
+            entry["voice_test_button"].configure(
+                state="disabled" if broken else "normal")
             state = "disabled" if broken or last_one else "normal"
             entry["edit"].configure(state="disabled" if broken else "normal")
             entry["duplicate"].configure(
@@ -2513,13 +2585,77 @@ class StatusWindow:
             entry["delete"].configure(state=state)
             if last_one:
                 entry["delete_reason"] = DELETE_LAST_REASON
+        # v3-37 (F8): the inline voice-test panel (design scene 5 `#vtSlot1`):
+        # "Say ... now", the 5 s line, a 0-100 % gauge with the command's own
+        # threshold as a marker, and the verdict. Hidden until THIS card's test
+        # runs; painted in place from snapshot()["voice_test"], never rebuilt.
+        panel = ctk.CTkFrame(card, fg_color=ui_theme.SURFACE_2,
+                             corner_radius=ui_theme.RADIUS_S)
+        panel.grid(row=6, column=0, columnspan=2, sticky="ew",
+                   padx=(14, 8), pady=(0, 10))
+        vt_head_row = ctk.CTkFrame(panel, fg_color="transparent")
+        vt_head_row.grid(row=0, column=0, sticky="w", padx=12, pady=(10, 0))
+        vt_dot = ctk.CTkFrame(vt_head_row, width=8, height=8, corner_radius=4,
+                              fg_color=ui_theme.BAD)
+        vt_dot.grid(row=0, column=0, padx=(0, 8))
+        vt_dot.grid_propagate(False)
+        vt_head = ctk.CTkLabel(vt_head_row, text="", anchor="w",
+                               justify="left", wraplength=340,
+                               font=ui_theme.font(ui_theme.FONT_SUB, "bold"),
+                               text_color=ui_theme.TEXT)
+        vt_head.grid(row=0, column=1, sticky="w")
+        vt_body = ctk.CTkLabel(panel, text="", anchor="w", justify="left",
+                               wraplength=340,
+                               font=ui_theme.font(ui_theme.FONT_LABEL),
+                               text_color=ui_theme.MUTED)
+        vt_body.grid(row=1, column=0, sticky="w", padx=12, pady=(6, 0))
+        # The gauge: a track, the filled bar and the threshold marker. `place`
+        # keeps the fractions (no pixel math, no rebuild on a new value).
+        vt_gauge = ctk.CTkFrame(panel, fg_color=ui_theme.SURFACE_3, height=10,
+                                corner_radius=5)
+        vt_gauge.grid(row=2, column=0, sticky="ew", padx=12, pady=(12, 6))
+        vt_bar = ctk.CTkFrame(vt_gauge, fg_color=ui_theme.OK, height=10,
+                              corner_radius=5)
+        vt_bar.place(x=0, y=0, relwidth=0.0, relheight=1)
+        vt_marker = ctk.CTkFrame(vt_gauge, fg_color=ui_theme.TEXT, width=2,
+                                 height=10)
+        vt_marker.place(relx=0.9, x=-1, y=0)
+        vt_scale = ctk.CTkFrame(panel, fg_color="transparent")
+        vt_scale.grid(row=3, column=0, sticky="ew", padx=12)
+        vt_scale.grid_columnconfigure(1, weight=1)
+        ctk.CTkLabel(vt_scale, text=VOICE_TEST_SCALE_LOW, anchor="w",
+                     font=ui_theme.font(11), text_color=ui_theme.MUTED).grid(
+            row=0, column=0, sticky="w")
+        vt_needs = ctk.CTkLabel(vt_scale, text="", anchor="center",
+                                font=ui_theme.font(11),
+                                text_color=ui_theme.MUTED)
+        vt_needs.grid(row=0, column=1)
+        ctk.CTkLabel(vt_scale, text=VOICE_TEST_SCALE_HIGH, anchor="e",
+                     font=ui_theme.font(11), text_color=ui_theme.MUTED).grid(
+            row=0, column=2, sticky="e")
+        vt_verdict = ctk.CTkLabel(panel, text="", anchor="w", justify="left",
+                                  wraplength=340,
+                                  font=ui_theme.font(ui_theme.FONT_LABEL),
+                                  text_color=ui_theme.MUTED)
+        vt_verdict.grid(row=4, column=0, sticky="w", padx=12, pady=(8, 0))
+        vt_link = self._link_button(
+            panel, VOICE_TEST_LOWER,
+            lambda i=index: self._voice_test_link_clicked(i))
+        vt_link.grid(row=5, column=0, sticky="w", padx=12, pady=(4, 10))
+        entry.update({"voice_test": panel, "vt_dot": vt_dot,
+                      "vt_head": vt_head, "vt_body": vt_body,
+                      "vt_gauge": vt_gauge, "vt_bar": vt_bar,
+                      "vt_marker": vt_marker, "vt_needs": vt_needs,
+                      "vt_scale": vt_scale, "vt_verdict": vt_verdict,
+                      "vt_link": vt_link})
+        panel.grid_remove()
         # v3-35 (F26): an action Test's failure is explained under ITS card,
         # never on the tab notice below every card (design scene 7 `#vtSlot1`).
         entry["test_error"] = ctk.CTkLabel(
             card, text="", anchor="w", justify="left", wraplength=300,
             font=ui_theme.font(ui_theme.FONT_LABEL),
             text_color=ui_theme.BAD_TEXT)
-        entry["test_error"].grid(row=6, column=0, columnspan=2, sticky="w",
+        entry["test_error"].grid(row=7, column=0, columnspan=2, sticky="w",
                                  padx=(14, 6), pady=(0, 10))
         entry["test_error"].grid_remove()
         self.editor_rows.append(entry)
@@ -3298,16 +3434,339 @@ class StatusWindow:
             self.action_value_var.set(os.fspath(path))
 
     def test_command_clicked(self, index):
-        """A card's Test button: run the action once, never restart the run."""
+        """A card's Run action: a visible 3 s countdown, then the action once.
+
+        The countdown gives the user time to switch to the game (a game-scoped
+        hotkey goes to whatever window is in front). Esc, a tab change, an
+        editor, a rebuild or close() cancels it and NOTHING is sent. Only one
+        countdown runs at a time; the action itself is the old Test path
+        (`controller.test_command`: its own thread, never Tk).
+        """
         self._assert_main_thread()
         state = self.controller.editor_state()
         if not 0 <= index < len(state["commands"]):
             return
+        self._close_voice_test()
+        self._cancel_run_countdown()
         self.action_test_message = ""
         self.action_test_phrase = None
         self._paint_card_test_error()
+        self._run_countdown = {"index": index, "step": RUN_ACTION_STEPS}
+        self._paint_run_buttons()
+        self._run_countdown_job = self.root.after(self.run_action_step_ms,
+                                                  self._run_countdown_tick)
+
+    def _run_countdown_tick(self):
+        """On `after`: one countdown second, then SEND (v3-37, F8).
+
+        The re-arm sits OUTSIDE the guarded pass (L70): a raise is logged and
+        the countdown still ends, never leaves the button frozen at "3…".
+        """
+        self._assert_main_thread()
+        self._run_countdown_job = None
+        try:
+            pending = self._run_countdown
+            if pending is None:
+                return
+            pending["step"] -= 1
+            if pending["step"] > 0:
+                self._paint_run_buttons()
+            else:
+                self._run_countdown = None
+                self._send_run_action(pending["index"])
+        except Exception:                  # noqa: BLE001 - never a dead button
+            error_log.log_exception("run action countdown")
+        if self._run_countdown is not None and not self._closed:
+            self._run_countdown_job = self.root.after(
+                self.run_action_step_ms, self._run_countdown_tick)
+
+    def _send_run_action(self, index):
+        """The countdown finished: the old Test path, once."""
+        self._assert_main_thread()
+        self._paint_run_buttons()
+        state = self.controller.editor_state()
+        if not 0 <= index < len(state["commands"]):
+            return
         self.controller.test_command(state["commands"][index])
 
+    def _cancel_run_countdown(self, repaint=True):
+        """Drop a running countdown or a "Sent ..." line; nothing is sent."""
+        self._assert_main_thread()
+        had = self._run_countdown is not None or self._run_sent is not None
+        self._run_countdown = None
+        self._run_sent = None
+        for name in ("_run_countdown_job", "_run_sent_job"):
+            job = getattr(self, name)
+            if job is None:
+                continue
+            try:
+                self.root.after_cancel(job)
+            except Exception:              # noqa: BLE001 - the job already ran
+                pass
+            setattr(self, name, None)
+        if had and repaint:
+            self._paint_run_buttons()
+        return had
+
+    def _paint_run_buttons(self):
+        """Every card's Run action: its label, the countdown or "Sent ..."."""
+        self._assert_main_thread()
+        pending = self._run_countdown
+        sent = self._run_sent
+        for entry in self.editor_rows:
+            button = entry.get("test_button")
+            if button is None or not button.winfo_exists():
+                continue
+            index = entry["index"]
+            if pending is not None and pending["index"] == index:
+                text = RUN_ACTION_PRESSING.format(step=pending["step"])
+                colour = ui_theme.ACCENT_TEXT
+            elif sent is not None and sent["index"] == index:
+                text, colour = sent["text"], ui_theme.OK_TEXT
+            else:
+                text, colour = RUN_ACTION_BUTTON, ui_theme.MUTED
+            if button.cget("text") != text:
+                button.configure(text=text)
+            if button.cget("text_color") != colour:
+                button.configure(text_color=colour)
+
+    def _adopt_action_test_sent(self):
+        """A successful Test shows "Sent Alt+C" on its card for ~2 s (F8).
+
+        Read and cleared like `action_test_error`: never part of the rebuild
+        key, so a Sent line does not destroy every card.
+        """
+        self._assert_main_thread()
+        phrase = getattr(self.controller, "action_test_sent", None)
+        if phrase is None:
+            return
+        self.controller.action_test_sent = None
+        for index, command in enumerate(self.controller.editor_state()["commands"]):
+            if command.phrase != phrase:
+                continue
+            if command.action_type == actions.ACTION_HOTKEY:
+                summary = "+".join(widgets.hotkey_label(command.hotkey))
+            else:
+                summary = actions.action_summary(command)
+            self._show_run_sent(index, summary)
+            return
+
+    def _show_run_sent(self, index, summary):
+        """Paint "Sent ..." on one card, then restore the button (v3-37)."""
+        self._assert_main_thread()
+        self._cancel_run_countdown(repaint=False)
+        self._run_sent = {"index": index,
+                          "text": RUN_ACTION_SENT.format(summary=summary)}
+        self._paint_run_buttons()
+        self._run_sent_job = self.root.after(RUN_ACTION_SENT_MS,
+                                             self._end_run_sent)
+
+    def _end_run_sent(self):
+        """The "Sent ..." line goes back to "Run action" (v3-37)."""
+        self._assert_main_thread()
+        self._run_sent_job = None
+        self._run_sent = None
+        self._paint_run_buttons()
+
+    # ---- a card's voice test (v3-37, F8) ----------------------------------
+    def voice_test_clicked(self, index):
+        """A card's Test voice: hold this command's phrase for 5 s (F8).
+
+        The RUNNING listener reports that command's own confidence -- never a
+        second listener, never a second mic stream -- and presses nothing. Only
+        one test runs at a time: a new one ends the old one first.
+        """
+        self._assert_main_thread()
+        state = self.controller.editor_state()
+        if not 0 <= index < len(state["commands"]):
+            return
+        self._cancel_run_countdown()
+        self.action_test_message = ""
+        self.action_test_phrase = None
+        self._paint_card_test_error()
+        self._cancel_voice_pulse()
+        self.controller.begin_voice_test(state["commands"][index])
+        self._paint_voice_tests()
+
+    def _voice_test_link_clicked(self, index):
+        """The panel's link: "Lower the threshold" opens THAT editor, or start."""
+        self._assert_main_thread()
+        session = self.controller.snapshot().get("voice_test")
+        if session is None:
+            return
+        if session.get("phase") == "no-listening":
+            # The pending session stays: the USER's own click starts the run and
+            # `_start_locked` arms the hold on it (the app never opens the mic).
+            self._on_switch()          # the header switch's own path (F9)
+            return
+        self._close_voice_test()
+        self.edit_command_clicked(index)
+        if self.form_open:
+            self.more_open = True
+            self._paint_more_options()
+
+    def _close_voice_test(self):
+        """Close the inline panel and end the controller's session (idempotent).
+
+        A rebuild calls this on every structural change, so it notifies the
+        controller ONLY when a session really is open: an idle repaint must queue
+        nothing (a stray notify makes the next drain run a full _render, which
+        is exactly the level-event cost v3-02 removed).
+        """
+        self._assert_main_thread()
+        self._cancel_voice_pulse()
+        if self.controller.snapshot().get("voice_test") is not None:
+            self.controller.end_voice_test()
+        self._paint_voice_tests()
+
+    def _voice_test_open(self):
+        """Is the controller holding a voice-test session right now?"""
+        return self.controller.snapshot().get("voice_test") is not None
+
+    def _paint_voice_tests(self):
+        """Paint every card's inline voice-test panel from the ONE session.
+
+        Called on BOTH _render_editor paths (the rebuild and the early return,
+        like _render_command_switches): a click changes no structural key, so a
+        rebuild-only paint would show the panel only after an unrelated edit.
+        """
+        self._assert_main_thread()
+        session = self.controller.snapshot().get("voice_test")
+        phrase = session["phrase"] if session else None
+        for entry in self.editor_rows:
+            panel = entry.get("voice_test")
+            if panel is None or not panel.winfo_exists():
+                continue
+            if phrase is None or entry["command"].phrase != phrase:
+                if panel.winfo_manager() == "grid":
+                    panel.grid_remove()
+                continue
+            self._paint_voice_test_panel(entry, session)
+        if session is not None and session.get("phase") == "listening":
+            self._arm_voice_pulse()
+        else:
+            self._cancel_voice_pulse()
+
+    def _paint_voice_test_panel(self, entry, session):
+        """One card's panel: the say line, the gauge, its marker and the verdict."""
+        self._assert_main_thread()
+        panel = entry["voice_test"]
+        if panel.winfo_manager() != "grid":
+            panel.grid()
+        phase = session.get("phase")
+        phrase = session.get("phrase") or ""
+        threshold = float(session.get("threshold") or 0.0)
+        confidence = session.get("confidence")
+        spoken = session.get("spoken") or phrase
+        percent = round((confidence or 0.0) * 100)
+        needs = round(threshold * 100)
+        head = VOICE_TEST_SAY.format(phrase=phrase)
+        head_colour = ui_theme.TEXT
+        body = VOICE_TEST_LISTENING
+        verdict = ""
+        verdict_colour = ui_theme.MUTED
+        link = ""
+        value = 0.0
+        fill = ui_theme.OK
+        dot = phase == "listening"
+        gauge = phase in ("listening", "heard", "timeout")
+        if phase == "heard":
+            head, body = VOICE_TEST_FINISHED, ""
+            if confidence is not None and confidence >= threshold:
+                verdict = VOICE_TEST_HEARD_FIRE.format(spoken=spoken,
+                                                       percent=percent)
+                verdict_colour = ui_theme.OK_TEXT
+            else:
+                verdict = VOICE_TEST_HEARD_BELOW.format(
+                    spoken=spoken, percent=percent, threshold=needs)
+                verdict_colour = ui_theme.BAD_TEXT
+                fill = ui_theme.BAD
+                link = VOICE_TEST_LOWER
+            value = float(confidence or 0.0)
+        elif phase == "timeout":
+            head, body = VOICE_TEST_FINISHED, ""
+            verdict = VOICE_TEST_NOTHING
+        elif phase == "no-listening":
+            head, head_colour, body = VOICE_TEST_TURN_ON, ui_theme.MUTED, ""
+            gauge = False
+            link = START_LISTENING
+        elif phase == "disabled":
+            head, head_colour, body = VOICE_TEST_DISABLED, ui_theme.MUTED, ""
+            gauge = False
+        self._set_label(entry["vt_head"], head, head_colour)
+        self._set_label(entry["vt_body"], body, ui_theme.MUTED)
+        self._set_label(entry["vt_verdict"], verdict, verdict_colour)
+        self._set_label(entry["vt_needs"],
+                        VOICE_TEST_SCALE_NEEDS.format(percent=needs))
+        self._set_label(entry["vt_link"], link, ui_theme.ACCENT_TEXT)
+        self._update_visible(entry["vt_dot"], dot)
+        for name in ("vt_gauge", "vt_scale"):
+            self._update_visible(entry[name], gauge)
+        marker = max(0.0, min(1.0, threshold))
+        bar = max(0.0, min(1.0, value))
+        entry["vt_marker"].place_configure(relx=marker)
+        entry["vt_bar"].place_configure(relwidth=bar)
+        if entry["vt_bar"].cget("fg_color") != fill:
+            entry["vt_bar"].configure(fg_color=fill)
+        if not dot:
+            entry["vt_dot"].configure(fg_color=ui_theme.BAD)
+
+    def _set_label(self, label, text, colour=None):
+        """One panel label: its text, its colour (when given) and its row."""
+        self._assert_main_thread()
+        if label is None or not label.winfo_exists():
+            return
+        if label.cget("text") != text:
+            label.configure(text=text)
+        if colour is not None and label.cget("text_color") != colour:
+            label.configure(text_color=colour)
+        self._update_visible(label, bool(text))
+
+    def _arm_voice_pulse(self):
+        """Keep ONE pulse `after` job while a test is listening (L70)."""
+        self._assert_main_thread()
+        if self._pulse_job is not None or self._closed:
+            return
+        self._pulse_job = self.root.after(VOICE_TEST_PULSE_MS, self._pulse_tick)
+
+    def _cancel_voice_pulse(self):
+        """Drop the pulse job and leave every record dot at its resting colour."""
+        self._assert_main_thread()
+        if self._pulse_job is not None:
+            try:
+                self.root.after_cancel(self._pulse_job)
+            except Exception:                  # noqa: BLE001 - the job already ran
+                pass
+            self._pulse_job = None
+        self._pulse_phase_on = False
+        for entry in self.editor_rows:
+            dot = entry.get("vt_dot")
+            if dot is not None and dot.winfo_exists():
+                dot.configure(fg_color=ui_theme.BAD)
+
+    def _pulse_tick(self):
+        """On `after`: flip the record dot; the re-arm sits OUTSIDE (L70)."""
+        self._assert_main_thread()
+        self._pulse_job = None
+        listening = False
+        try:
+            self._pulse_phase_on = not self._pulse_phase_on
+            session = self.controller.snapshot().get("voice_test")
+            listening = (session is not None
+                         and session.get("phase") == "listening")
+            if listening:
+                colour = (ui_theme.BAD if self._pulse_phase_on
+                          else ui_theme.BAD_TEXT)
+                for entry in self.editor_rows:
+                    dot = entry.get("vt_dot")
+                    if dot is not None and dot.winfo_exists():
+                        dot.configure(fg_color=colour)
+        except Exception:                  # noqa: BLE001 - never a dead chain
+            listening = False
+            error_log.log_exception("voice test pulse")
+        if listening and not self._closed:
+            self._pulse_job = self.root.after(VOICE_TEST_PULSE_MS, self._pulse_tick)
+
     def _adopt_action_test_error(self):
         """Move the controller's Test failure under its card (v3-35, F26).
 
@@ -3574,6 +4033,11 @@ class StatusWindow:
         self.form_open = True
         self.apply_message = ""
         self.action_test_message = ""
+        # v3-37 (F8): the editor takes the card's place, so the test's panel and
+        # a running countdown close with it (nothing is sent).
+        self._cancel_run_countdown()
+        if self._voice_test_open():
+            self._close_voice_test()
         self.recording = False
         self._unbind_recorder()
         # v3-34 (F4): a first command shows phrase + action only; a stored
@@ -4191,9 +4655,19 @@ class StatusWindow:
         return None
 
     def _on_window_escape(self, event=None):
-        """Esc cancels the open editor (an armed recorder eats it itself)."""
+        """Esc cancels a countdown or a voice test, then the open editor."""
         self._assert_main_thread()
-        if not self._window_key_allowed() or not self.form_open:
+        if not self._window_key_allowed():
+            return None
+        # v3-37 (F8): both act without an open form (a countdown sends nothing
+        # now; a voice test holds no key at all).
+        cancelled = self._cancel_run_countdown()
+        if self._voice_test_open():
+            self._close_voice_test()
+            cancelled = True
+        if cancelled:
+            return "break"
+        if not self.form_open:
             return None
         self.form_cancel_clicked()
         return "break"
```

## Gate 1 decision (Architect)

APPROVE — reuse `5ee2d3b`, add the mic-error voice-test pin, and verify once with the full suite.

Notes for builder and auditor:

1. **Answer to Question for Architect — require the mic-error test:**
   - Yes, add `test_a_microphone_error_turns_the_panel_back_to_turn_on_listening` in `tests/test_v37_voice_test.py` rather than accepting `5ee2d3b` with EXPECTED 3 / parent Gate 1 note 3 unpinned on a `risk: high` Tier 2 item.
   - Check `controller._handle`'s `"error"` branch when transitioning an active `"listening"` voice-test session to `"no-listening"`: also clear the active listener's hold (`end_voice_test()`) if a listener reference is still attached, so no stale hold can linger on a synthetic/in-flight error.
   - In the new test, start a voice test while Listening is ON, enqueue a recoverable `"error"` event, pump the window, and assert `snapshot()["voice_test"]["phase"] == "no-listening"`, panel heading is `VOICE_TEST_TURN_ON`, action link is `"Start listening"`, the gauge is hidden, the pulse job is cancelled, and no listener hold remains.

2. **Cherry-pick hygiene & strict `SCOPE` check:**
   - Cherry-pick ONLY `5ee2d3b` onto the branch (`3f294f3` is already on `dev`; never touch `.forge/**`).
   - Confirm `git diff --name-only dev` stays strictly inside `item.md` `SCOPE`: `listener.py`, `controller.py`, `window.py`, `ui_icons.py`, `README.md` (point 5 only), `tests/test_v37_voice_test.py`, and existing tests only where they pin the old `"Test"` button. Do NOT touch `tests/app_helpers.py`, `icons.py`, `settings.py`, `actions.py`, `global_hotkey.py`, `ui_theme.py`, `CLAUDE.md`, or `.forge/**` (put any doc updates in `DOCS FOR ARCHITECT`).

3. **Inherited binding notes (judged fresh by both auditors):**
   - All binding notes from `.forge/items/v3-37-voice-test/02-gate1.decision.md` and `.forge/items/v3-37-voice-test-r/02-gate1.decision.md` still apply: disabled-command panel, unused `TEST_BUTTON` deleted, `phase != "listening"` guard on both `"voice-test"` and `"voice-test-timeout"`, listener hold clear-on-match / expire-after-`_accept` / monotonic token / real-Vosk cooldown-unspent proof, single pulse timer, clamped gauge, 3 s `Run action` countdown + Esc/tab cancel, `shared_root` alias (no new mapped root), and README point 5 only.

4. **Test execution:**
   - Run `py -3 -m pytest -q tests/test_v37_voice_test.py` first to verify the new test quickly, then run the full suite `py -3 -m pytest -q` ONCE after the final edit and report the clean result (including `tests/test_logo_mark.py`, `tests/test_suite_hygiene.py`, `tests/test_actions_ui.py`, `tests/test_v36_copy_icons.py`, `tests/test_v36_undo_duplicate.py`, and all listener/refire/cooldown tests).

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)
- L68 Prevent UI test-time bloat (I55): new UI tests use `shared_root` + `close_controller()`, test pure logic without Tk
  where possible, and reuse a module-scoped `StatusWindow` (resetting state) instead of building a fresh `StatusWindow()` per test (~0.87 s each). (v3-18)
- L69 Model tests use the REAL Vosk model (~0.5 s/load) behind a recording wrapper; control only timing (`SlowModel` style).
  Pin a stored model by identity to the wrapper's per-call result (a tagged fake missed a stored stand-in, v3-29b-r). Paths:
  `model_locator.model_path`; a 2nd path for one model = absolute + `os.sep`. (v3-29, v3-29b-r)
- L70 A periodic Tk `after` chain dies silently on one raise (windowed build: stderr is None): keep the re-arm OUTSIDE
  the guarded pass, log via `error_log`, pin the chain by counting live `after info` jobs AND pin the log call. A watcher
  for a repeated user action loops (pin 2 pokes); conftest guards EVERY event name incl. `.Show`; canaries never signal. (v3-30)
- L71 window.py test radius = the FULL suite (41/49 test files build the window via helpers/fixtures; grep by name misses
  them). A start()-time settings load must be existence-guarded (`settings.load` CREATES the file; conftest forbids the
  default path) and runs `ensure_settings_ready()` side effects (hotkey). A meter's "off" keys on `_listening`. (v3-31)
- L72 CTk 6.0.0: a CTkButton's text is a real `_text_label`; pin fg AND hover colours; CTkFont has only normal|bold. A
  segmented button's `configure(values=…)` rebuilds every segment and `get()` keeps a stale value: hook its select/
  unselect methods for state cues. Measure a text token on EVERY surface it is drawn on (WIN/SURFACE/SURFACE_2). (v3-32)
- L73 Layout pins read LIVE geometry (`grid_bbox`, `winfo_x()+winfo_width()`), never configured `minsize`/`sticky`. A
  control column = widest control + the row's scaled padx; extra buttons go UNDER the control. Drive ScrollFrame's bar via
  `canvas.tk.call(canvas.cget("yscrollcommand"), a, b)`. "Every notice" = grep every *_notice/*message label writer. (v3-33)
- L74 A new test file with its own mapped root joins `tests/test_suite_hygiene.py::MAPPED_ROOT_MODULES` in the same change.
  Tk focus: CTk outer frames report takefocus 0; `grid_remove()` keeps focus on the hidden child (hand it to the disclosure);
  CTkOptionMenu/SegmentedButton refuse border_color (use a carrier frame). An armed recorder owns every key. (v3-34)
- L75 Segoe UI has no icon glyphs (✎ 🗑 fall back to the colour emoji font): draw icons (PIL -> CTkImage). CTkButton.bind()
  fires once per part (canvas, _text_label, _image_label): hover/tooltips need a pointer-inside check. A new seam reached
  via a NEW constructor kwarg dies fail-before as TypeError, not an assertion: reach it with getattr + require(). (v3-35)
- L76 Commands tab has TWO surfaces: notice labels repainted in place from state vs `editor_list` rebuilt on render — put
  transient UI (Undo) on the right one. "Field is focused" is measurable only on a MAPPED toplevel. Pin a copied field
  with a value that differs from the default (e.g. a disabled command for Duplicate), or a dropped field passes. (v3-36)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  Fakes live under `test/fakes/`, so fail-before COPIES a changed fake (segment `test`, `isCopiedTestPath` in failbefore.ts): its new mode runs in the before-tree too (F132/01, 2026-12-08).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs its narrow radius once and the runner's TEST-CMD rerun is the proof (F167: the full suite runs at batch end).
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).
- RL11 [F168/05,06,09,10,11 · F168-r/01,05 · F169b-r/05,06,07,09,10] A parser or classifier that decides PASS must be COMPLETE: use an
  ALLOW-list of measured shapes/options (never a deny-list of filters), treat any unrecognised line or option as fail/fallback, prove completeness by the tool's own marker on the stream that carries it; resolve a git rev before trusting an empty `git diff` (a bad rev = an EMPTY diff).
- RL12 [F168-test-env/01,03,04 · F169a-r/06,08 · F169b-r/07] Fixtures never depend on the caller's env (runner runs carry FORGE_RUNNER_ACTIVE=1); git helpers check exit codes; runRunner/fixture-commit cases set an explicit timeout.