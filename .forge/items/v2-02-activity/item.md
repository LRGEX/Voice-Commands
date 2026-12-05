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
