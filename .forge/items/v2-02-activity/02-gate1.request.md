# Gate 1 request — item v2-02-activity (2026-12-05T14:20:40.456Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v2-02 Activity tab — the designed Activity tab (banners, Last trigger, live mic level, Recent + Clear). TIER 2, KIND code, risk high.

SYMPTOM
Not a defect; the frame still holds v1, confirmed by measurement (temp script, withdrawn CTk root, tmp settings, test-only Run key — repo untouched: `git status` unchanged, HEAD d8279a1):
- `activity_tab` has 6 direct children; all descendant label texts are `['●','paused','Commands','Recent']`; `has 'LAST TRIGGER'/'MICROPHONE'/'confidence' → False`. Those come from `window.py:460 _build_status` (status dot+line, plain command list, plain history labels, `notice_label`).
- `grep -n "level\|rms" listener.py controller.py` → no match; `window.py`: 0 × `keycap`, `chip`, `CTkProgressBar`, `LAST TRIGGER`, `level`.

ROOT CAUSE
Expected for a build item: v2-01 built only the frame; `_build_status` (window.py:460) still builds v1, and the data seams the design needs do not exist. MEASURED:
1. No producer: `Listener.run` (listener.py:243-283) never looks at the chunk's samples; `controller._handle` (controller.py:588) has no `level`; `snapshot()` (630) has no level, no mic-warning state; there is no `clear_history`.
2. A level event routed through the normal path would repaint the whole tree: `_dispatch` calls `_notify()` after EVERY event (controller.py:586), and `_render` (1081) repaints all cards — measured 47.6 ms per `_render()` with 20 history rows.
3. Rows are rebuilt, not reused: `_render_history` (1372) clears `recent_frame` and creates 20 CTkLabels per new event — measured 61.3 ms, 0/20 widgets kept (`CTkLabel` ids all new), i.e. the item's 100 ms Tk budget (L31) is nearly spent by one row event.
4. Stdlib is mandatory for RMS: numpy IS installed (2.5.2) but `build_exe.py:67` EXCLUDES it from the frozen build. Measured `array('h')`+`math` RMS on a real 16000-byte fixture chunk: 0.536 ms (budget 1 ms); silence 0.0, `phrase.wav` first chunk 0.1189.
5. Rate throttling must be by AUDIO frames, not wall clock: `phrase.wav` is 6×0.5 s chunks and decodes in 0.06 s (46× real time), so a wall-clock 10/s cap emits ≤1 event — the regression test would be vacuous.
6. Fixtures give deterministic speech/silence: per-chunk RMS 0.119, 0.088, 0.042, 0.000, 0.000, 0.000.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `listener.py`: in `run()` after `audio.get`, compute `rms` (array 'h' + math) on the SAME bytes, emit `{"type":"level","rms":0..1}` throttled by frames seen (≥1600 samples = 0.1 s audio; the real 8000-frame block → 2/s), then pass the unchanged chunk to `AcceptWaveform`. Flags off on unset? No: phrase-less event, no new required keys for existing consumers.
- `controller.py`: `self.level` plain attribute set in `_handle("level")`, and `_dispatch` (586) skips `_notify()` for `kind == "level"`; `clear_history()` (under `_run_lock` + notify); `self.mic_warning` + `dismiss_mic_warning()`, both reset in `_start_locked` (271, next to `self.warnings = []`); `snapshot()` adds `level`, `mic_warning`, `mic_warning_dismissed`.
- `window.py`: replace `_build_status` (460) with banners + 3 cards; keep `window.status_text` as a property fed from `_rendered["status"]` (contract used by 6+ assertions) and drop only the visible v1 widgets; `_render_level()` called from `drain` ONLY when `self._visible and self.current_tab == ACTIVITY_TAB` (keeps `tests/test_window.py:153` "idle drain reads no state" green — a plain attribute read, never `snapshot()`); age label repainted only when its text changes (≤1/s); Recent rows created once and updated in place by index.
- `widgets.py` (new): `keycaps(parent, hotkey)` using the design's `pretty` map (`design/ui-v2.html:361`; token list `Ctrl Alt Shift Win Space Enter Tab Esc`, single letters upper, `f\d`→`F\d`, `+` separators), `chip(...)`, tint helper.
- `ui_theme.py` (needs your OK, see QUESTION): 3 precomputed color-mix pairs (banner bg 12 %, chip bg 14 %, banner border 35 %).
- REGRESSION: `tests/test_activity.py::test_a_wav_run_reports_the_input_level` — pre-fix emits zero `level` events → boolean assertion fails (no load error). Run: `py -3 -m pytest -q -rf tests/test_activity.py -k level`. New file also carries the banner/last/recent/keycap/level-no-refresh cases per the item. Rewrite v1 assertions: `test_window.py:106,129,141,171,195,222,241,312` and `test_commands_editor.py:677` (`recent_frame` → new Recent card container; `_clear`/L22 must stay). Stay green: TEST-CMD full suite, notably `test_listener`, `test_controller`, `test_ui_shell`, `test_mic_picker`, `test_tray`.

ALTERNATIVES CONSIDERED
1. numpy RMS — rejected: excluded from the exe (`build_exe.py:67`), and stdlib measured 0.54 ms < 1 ms.
2. wall-clock throttle — rejected: 46× faster-than-real fixtures give ≤1 event (0.06 s/2.76 s), untestable.
3. reuse the whole-tree `_render` for levels — rejected: 47.6 ms measured per repaint at up to 10/s (L31).
4. keep destroy/recreate for rows — rejected: 61.3 ms and 0/20 reused per event (measured).

RISK / BLAST RADIUS
- Removing the v1 Activity widgets touches tests that read `status_label`, `dot_colour`, `recent_labels`, `notice_label`, `commands_frame`, `recent_frame`; keep `status_text` a property and move the `dot_colour` assertion (test_window.py:312) to `orb_colour`.
- Level must not alter recognition: same chunk bytes, grammar/thresholds/cooldown byte-identical; history entry strings (`"ignored: cooldown"`, pinned at test_window.py:205) and settings schema unchanged.
- L38: the new event type is optional-keyed; `discord_clip_voice.py:60` if/elif silently falls through (measured, no KeyError) — controller must not notify and the tray tooltip must not show it.
- Mic-warning dismissal must reset on each listener start, else the banner never comes back; banners must not double the autostart/settings messages the v1 notice showed (test_window.py:241 moves to the error + skipped-phrase banners).

QUESTION FOR ARCHITECT
`ui_theme.py` is not in SCOPE, but the design's banner/chip backgrounds are `color-mix` tints that no current token holds: may I add three precomputed tint pairs there (like `ORB_*`), or must `widgets.py` compute them from `SURFACE`/`OK`/`WARN`/`BAD`?

## LESSONS PROPOSED
- `build_exe.py:67` EXCLUDES numpy from the frozen app (it is installed in dev), so any listener-side DSP must be stdlib; `array('h')`+`math` RMS of one 8000-sample chunk measures 0.54 ms.
- The WAV fixtures decode ~46× faster than real time (0.06 s for 2.76 s), so an event-rate cap must count audio frames, not wall clock, or fixture tests see ≤1 event.
- `tests/test_window.py:153` pins that an idle drain calls no `controller.snapshot()`; a per-frame poll must be a plain attribute read gated on `_visible` + Activity tab.
- `tests/fixtures/phrase.wav` is 6 chunks of 0.5 s: RMS 0.119/0.088/0.042 then 0.000×3 — speech-vs-silence can be asserted from the fixture alone.

## Item

ITEM: v2-02 Activity tab — the designed Activity tab: banners (listener error with "Try again", missing microphone, skipped phrase), a "Last trigger" card with keycaps and a big confidence %, a live microphone level meter, and Recent rows with coloured chips and Clear
TIER: 2
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-activity` (user: "everything approved", ledger I13) + Roadmap v2.2 + I14 (full auto)
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
v2-01 built the shell; the Activity frame still holds the v1 content (window.py `_build_status` ~460,
`_render_history` ~1372, `_render_notice` ~1391): a status line, a plain command list and plain history labels. The
approved design (design/ui-v2.html, the `#p-activity` section, `.banner`, `.last`, `.meter`, `.rows`/`.row`/`.chip`,
`.kbd` CSS and the `renderBanners`/`renderLast`/`renderRecent` JS) defines the new tab.

DESIGN (binding; the HTML is the reference; colours/sizes from `ui_theme.py`, L47):
1. Banners (top of the tab, only when needed), from controller state: the listener error ("Listening stopped.
   <message>" + a "Try again" link → `controller.start_listener()`); a phrase-less microphone warning (the v1-01b mic
   fallback) with a dismiss ✕; one banner per skipped phrase (unknown words). Warn = `warn` tint, error = `bad` tint.
2. "Last trigger" card: label row "LAST TRIGGER" + age ("just now" / "N s ago" / "N min ago", refreshed ≤ 1/s while
   shown); the phrase (16 px semibold), keycaps for the hotkey, "pressed at HH:MM:SS", and the confidence as a big
   "93%" in `ok` with "confidence" under it. Empty state: "Say one of your commands. It shows here."
3. Keycaps: one reusable helper (`keycaps(parent, "alt+c")`) that draws each key as a small rounded label
   (surface-2 fill, border, 11.5 px semibold; Ctrl/Alt/Shift/Win/Space/Enter/F1… pretty names, single letters
   uppercased) with "+" between. v2-03 reuses it.
4. Microphone card: "MICROPHONE" + the device name in use; a level bar (CTkProgressBar, `ok`, `warn` above 85 %) and
   the level in dB ("-23 dB"), "off" when not listening.
   - The listener measures the input level of each audio chunk it already reads (RMS of the int16 samples, no second
     stream, no extra mic access) and emits `{"type": "level", "rms": float 0..1}` at most 10 times per second.
     Recognition must not change: the same chunk still goes to `AcceptWaveform` unchanged, and level work must cost
     < 1 ms per chunk (measure). Cite the docs for any numpy/array call (or use the stdlib `array`/`audioop`
     replacement — `audioop` is removed in Python 3.13, so do not use it).
   - The controller keeps only the LATEST level (no history, no notify storm: level updates must not re-render the
     whole window; the window polls the latest level in its drain loop only while the Activity tab is visible).
5. Recent card: "RECENT" + a "Clear" link (clears the controller history); up to 20 rows: time (HH:MM:SS, faint),
   phrase (ellipsized), confidence %, and a chip: "Pressed Alt+C" (`ok`), "Cooldown" (`warn`), "Low confidence"
   (`bad`); ignored rows show the phrase muted. Empty state "No activity yet".
6. Rendering performance: rebuild only the changed card; Recent rows are reused (no destroy/create of 20 rows on
   every event); the Tk thread never blocks > 100 ms (L31). Only the main thread touches Tk (L22).

SCOPE: `listener.py` (level event only), `controller.py` (latest level, clear history, mic-warning dismiss state),
`window.py` (Activity tab), a small `widgets.py` if useful (keycaps, chip), tests.

TESTS (real CustomTkinter on the main thread, root withdrawn; real Listener on WAV fixtures with an injected sender;
tmp settings; test-only lock/quit names L46; all lessons):
- level: feeding phrase.wav emits level events, ≤ 10/s (count over the fixture's duration), values in 0..1, silence
  → near 0, speech → clearly higher; the recognition results of every existing listener test are unchanged;
- the controller keeps only the latest level; level events do NOT call subscribers' full refresh (count renders);
- banners: error → banner with Try again (click restarts the listener); mic warning → banner, dismiss hides it;
  unknown-word command → one banner naming the word; none when all is fine;
- last trigger: a fired WAV → phrase, keycaps texts ["Alt", "C"], "93%"-style text, age text; empty state before;
- recent: fired / cooldown / low-confidence rows show the right chip text and colour token; Clear empties it;
  21 events → 20 rows; rows are reused (same widget ids after a new event);
- keycaps helper: "ctrl+shift+f1" → ["Ctrl", "Shift", "F1"];
- REGRESSION: the level-event test (pre-fix emits no level events).

OUT OF SCOPE: the Commands tab (v2-03), Settings tab (v2-04), sound on trigger, hotkey recorder, tray changes,
recognition changes (the grammar, thresholds and cooldown logic stay byte-identical), the installer,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW
external API call; never open the real mic, send real keys, show a window (L27), or touch the user's real app,
settings, Run value or install (L42, L46); mutations print that they applied (L48); run pytest with `-rf` and report
any failing test BY NAME, even an intermittent one.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-02-activity/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
