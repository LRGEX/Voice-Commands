# Gate 1 request — item v3-37-voice-test (2026-12-12T16:49:22.555Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

**ITEM / TIER**
`v3-37-voice-test` · Tier 2 · KIND code · risk high · gate-effort high (feature item, not a regression: the current behaviour *is* the defect).

**SYMPTOM**
not reproduced as a failure — it is current product behaviour, measured by reading + running the tests that pin it:
- `py -3 -m pytest -q tests/test_actions_core.py -k "test_command"` → `2 passed … in 0.64s`; `tests/test_actions_ui.py:308` invokes the card's Test and asserts the runner was called at once (`calls == [("media","play_pause")]`) — no countdown, no focus switch.
- `controller._run_test_action` records only FAILURES (`controller.py:1669-1677`); the same test asserts `action_test_error is None` after a success → no success feedback exists.
- No per-command confidence can be obtained on demand: the only path that reports a confidence for one command is a real recognition (`ignored  low-confidence` → an Activity Recent row `LOW_CONFIDENCE_CHIP`, window.py:489).
- README claims confirmed: `README.md:46` "Press **Test** to run the action once."; `README.md:25-26` and `:108` "verifies its SHA-256 hash" unconditionally, while `updater.py:209` is `if expected is not None and digest.hexdigest().lower() != expected:`.

**ROOT CAUSE**
The card's single action button is wired to the *action* path, and that path is the only one the listener exposes — **MEASURED**:
- `window.py:248` `TEST_BUTTON = "Test"`; `:2465-2472` the button (`icon="check"`) → `window.py:3300-3309 test_command_clicked` → `controller.test_command` → `window-own thread vcv-action-test` → `actions.execute` **immediately** (`controller.py:1651-1668`).
- `listener.py:508-537 _accept` is the ONLY recognition consumer: exact match (`:516`), `conf = min(w["conf"])` (`:519`), cutoff (`:520-522`), apps (`:526-531`), cooldown (`:532-535`), action (`:536-537`). A hit is either acted on or `_ignore`d; nothing can *report* a confidence for one chosen command without acting. `_ignore` is also what writes the Recent row (`controller.py:1565-1579`), i.e. any existing-event-based test would still add history and spend cooldown.
- HYPOTHESIS (not measurable without a real key send): a game-scoped hotkey goes nowhere because `actions.execute` sends to the foreground window, which is our own window while the user clicks Test.
- The 5 s window needs the audio **block** clock, not a wall clock (`listener.py:81-83 LEVEL_SEC = 0.1 s`, precedent v3-20 at `:446-459`): a WAV fixture decodes ~46× faster than real time, so a wall-clock deadline is untestable (L49).

**INVESTIGATOR AGREEMENT**
single investigator

**PLAN + TEST RADIUS**
- `listener.py`: `Listener.__init__` gets `self._voice_test = None` (plain attribute, GIL-atomic write, never a lock → Tk never waits). `begin_voice_test(phrases)` (phrase + aliases as a tuple/set, plus `blocks_left = VOICE_TEST_BLOCKS = 50`, `heard = False`), `end_voice_test()`. In `_accept` insert **between :519 and :520** (before the cutoff, apps and cooldown): if a hold matches `result.get("text")` → put `{"type": "voice-test", "phrase": <spoken text>, "confidence": conf}` once (`heard = True`) and `return` — no `_run_action`, no `last_fire`, no `triggered`, no `ignored`. Decrement `blocks_left` in the level-block loop (`:421-430`); at 0 clear the hold and put `{"type": "voice-test-timeout"}` only if `not heard`. Every other command and every no-hold run is byte-identical (`_voice_test is None`).
- `controller.py`: session state under `_run_lock` — `begin_voice_test(command)` (ends any session first, snapshots `min_confidence`, arms the live `self._listener` via `getattr(listener, "begin_voice_test", None)`), `end_voice_test()`; `_handle` for the two new event kinds (ignore when no session); clear the session on `_stop_locked`/`_start_locked`/`apply_settings`; add `"voice_test"` to `snapshot()` (`:1701-1735`): `{phase: "listening"|"heard"|"timeout"|"no-listening", phrase, spoken, confidence, threshold}`. Step 3: if `listening` is False or `state == STATE_ERROR`/`reconnecting`, `begin_voice_test` stores the session as `no-listening` and the *successful* `_start_locked` arms it — the mic is only ever opened by the user's click (spec gap, see RISK).
- `ui_icons.py` (the v3-35 module, not `icons.py`): add `"mic"` and `"play"` to `NAMES` (`:37-38`) + `SHAPES` (`:55-79`), drawn with the existing `_stroke`/`_arc` (mic = capsule + yoke + stem, play = triangle) — same 24-unit grid (`design/ui-v3-refine.html:302-303`).
- `window.py`: constants `VOICE_TEST_BUTTON = "Test voice"`, `RUN_ACTION_BUTTON = "Run action"`, `VOICE_TEST_*` copy exactly as the item quotes it, `RUN_ACTION_STEPS = 3`, `RUN_ACTION_SENT_MS = 2000`. Card gains `entry["voice_test_button"]` (ACCENT_TEXT icon+label) and `entry["voice_test"]` (panel frame, `background=SURFACE_2`, `grid_remove`d; children: pulsing dot, head, body, gauge track+bar+threshold marker, verdict label, `_link_button` "Lower the threshold"/"Start listening"). Keep the `entry["test_button"]` key for the run button (now "Run action"). Paint from `snapshot()["voice_test"]` **in both `_render_editor` paths** (the rebuild *and* the early return at `:2252-2254`, like `_render_command_switches`) — a click never changes the structural key. `test_command_clicked` becomes the 3-tick countdown (`Pressing in 3…`/2…/1…) then `controller.test_command`; the new `controller.action_test_sent` (phrase) paints `"Sent Alt+C"` (via `widgets.hotkey_label`) or `"Sent " + actions.action_summary` for ~2 s. Cancel countdown/panel on `_on_tab_changed` (`:1939`, next to `_disarm_undo`), `_on_window_escape` (`:4193`, which must now act without `form_open`), editor open (`edit_command_clicked`/`_open_form`), a rebuild, and `close()`; the panel closes the controller session (`end_voice_test`). "Lower the threshold" = `edit_command_clicked(index)` then `self.more_open = True; self._paint_more_options()`. The pulse re-arms OUTSIDE the guarded pass and only while `phase == "listening"` (L70); `focus_rings.register_tree(self.editor_list)` at `:2308` already covers the new buttons (v3-34 ring).
- `README.md` (point 5 only): line 46 → Test voice / Run action copy; lines 25-26 and 108 → "…and, when the release lists one, verifies its SHA-256 hash".
- **REGRESSION**: `tests/test_v37_voice_test.py::test_V337_VOICE_TEST_REG_reports_confidence_without_acting` — run `py -3 -m pytest -q tests/test_v37_voice_test.py` from repo root, **level A** (direct `Listener` call, REAL model + `tests/fixtures/phrase.wav`+`other.wav`): after `begin_voice_test`, asst 1 `voice-test` event with `confidence == 1.0` (measured), sender never called for that command, no `triggered`/`ignored` row, `history == []`, `last_trigger is None`, the cooldown unspent (`phrase_twice.wav` → still no fire for it), and the OTHER command still fires `ctrl+f1` in the same run; plus `min_confidence=1.01` → the below-threshold report still arrives. Supporting level-B tests in the same file: panel copy/gauge/marker/verdict colours, "Lower the threshold" → editor + `more_open`, the no-listening panel, close on tab/Esc/editor, countdown text + cancel, `Sent Alt+C`. Fail-before: every new seam is reached with a `require()`/`constant()` helper (`tests/test_v36_undo_duplicate.py:74-86`) so the pre-fix run fails through `pytest.fail("… not built yet")`, never AttributeError/TypeError (L18/L75).
- Must stay green: the FULL suite (`TEST-CMD: py -3 -m pytest -q`, window.py radius) — in particular `test_listener.py`, `test_multi_command.py`, `test_command_aliases.py`, `test_silence_refire.py`, `test_app_filter.py`, `test_controller.py`, `test_activity.py`, `test_actions_core.py`, `test_logo_mark.py`, `test_packaging.py` (ui_icons already listed, `:19-30`), `test_suite_hygiene.py`. Updated pins (old "Test"): `tests/test_actions_ui.py:306,308,334,350` and `tests/test_v36_copy_icons.py:114,234,255`. The new file aliases `shared_root` (`tests/conftest.py:446`, no own CTk root) so `MAPPED_ROOT_MODULES` (`tests/test_suite_hygiene.py:18-22`) needs no entry — if the builder maps its own root instead, it MUST join that set (L74).

**ALTERNATIVES CONSIDERED**
- Derive the verdict from the existing `triggered`/`ignored` events + a controller-side filter: rejected — the action and the cooldown are already executed inside `listener._accept` (`:532-537`) before any event leaves the run, and the Recent row is written by the dispatcher from the same event, so nothing outside the listener can suppress them.
- A window-owned `after(5000)` deadline with a plain listener flag: rejected — the "nothing heard" path would need a real 5 s wait in tests, and a destroyed/hidden window would leave the hold armed (block clock is the v3-20 precedent, `listener.py:81`).
- A second recognizer/listener for the test: forbidden (one mic stream, one listener).

**RISK / BLAST RADIUS**
`listener._accept` is the frozen recognition path — the new branch must be a strict no-op when `_voice_test is None` (all existing listener/alias/refire/app-filter/cooldown tests are the pin). Match the hold by **phrase text, never object identity**: `editor_state()["commands"]` and the running listener's commands are different instances after a settings reload. Do NOT change: grammar (`phrases + [unk]`), exact-match rule, per-command confidence/cooldown, vocabulary check, silence re-fire, `icons.py`/mark+morph, `ui_theme` token values, `settings.py` format, `actions.py`, `global_hotkey.py`, `tray.py`, `widgets.py` (not in scope — the gauge lives in window.py). Two behaviour notes to accept: (a) a phrase spoken in the last 0.5 s recognizer chunk of the window is reported after the hold expired → it then fires normally (correct, but the panel may say "Nothing heard"); (b) a timing-dependent pulse must keep one live `after` job only. Known spec gaps I resolved: mic-error/reconnecting = `listening` False → the "Turn on Listening …" panel; a successful "Start listening" arms the pending session (the click, not the app, opens the mic). Known gap I did NOT resolve: a switched-OFF command is absent from the running grammar (`listener._known_commands`), so its voice test can only ever end in "Nothing heard. Check the microphone…", which is misleading.

**QUESTION FOR ARCHITECT**
What should "Test voice" do on a card whose switch is OFF (its phrase is not in the running listener's grammar, so a real test can only report "Nothing heard") — disable the button with a reason line ("Turn this command on to test it"), or keep it and show the misleading microphone message?

## LESSONS PROPOSED
- [project] Every WAV fixture decodes at confidence **1.0** on a 2-command grammar (measured: phrase.wav/other.wav/phrase_twice.wav all 1.0), so a below-threshold case needs `min_confidence > 1.0` (pattern `tests/test_multi_command.py:141` uses 1.01); a 0.95 threshold can never be under-cut.
- [project] A per-card transient panel must be painted on BOTH `_render_editor` paths (the rebuild and the early return at `window.py:2252-2254`, like `_render_command_switches`): a click changes no structural key, so a rebuild-only paint shows the panel only after an unrelated edit (L76).
- [project] README line numbers in item text go stale within one item (v3-35b recorded "88 lines", the file is 115 now): cite grep-able copy (`Press **Test**`, `verifies its SHA-256 hash`), never a line number.

## Item

ITEM: v3-37-voice-test — "Test voice" lets the user say a command's phrase and see the confidence against that command's threshold, with nothing pressed; the old key test becomes "Run action" with a 3 s countdown (Impeccable F8)
TIER: 2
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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-37-voice-test/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
