ITEM: v3-06 Static logo = the V everywhere; the bars appear only in the header animation
TIER: 1
KIND: code
USER-SPEC: user 2026-12-07 I41 + I42: "the logo default is the V one not the bars; bars is only when animation" + "colors confirmed": tray = green V listening / grey V paused / red V error; exe, Start-menu and window icon = green V; header = V when paused, the V → bars animation only while listening and visible (v3-05 behaviour, unchanged).
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported on the installed v3-05 build):
Static icons draw the BARS for the "on" state: `icons.write_ico` draws `mark(max(sizes), colour, on=True)` (icons.py:150)
→ the exe / Start-menu / window icon shows bars; `tray.py:66` draws `icons_module.mark(ICON_SIZE, colour, on=on)` → the
tray shows green BARS while listening. The user's logo is the V; the bars belong only to the header animation.

WANTED:
1. Every STATIC mark draws the V strokes (`OFF_STROKES`): the .ico (all sizes, green = the listening/OK colour), the
   window icon, and the tray in every state — colour carries the state (green listening, grey paused, red error; keep
   today's colours). `ON_STROKES` stays only for the header animation frames (window.py ~2578-2623).
2. Remove the `on` parameter from static use if nothing else needs it (state what you removed); no other change.

SCOPE: `icons.py`, `tray.py`, tests. The header animation, window.py and the build are unchanged.

TESTS (real Pillow; no window, no tray run):
- tray images listening / paused / error: pixel probes inside BOTH V arms and the V point = transparent cut-out; probes
  where the outer bars would be cut (e.g. the left bar centre, outside the V arms) = body colour; body colour per state.
- the .ico at 24 and 256 px: the same V probes; green body.
- REGRESSION: the tray image while listening is the V (fails before: bars).
- the header animation tests stay green unchanged (the bars still appear while listening).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it).

OUT OF SCOPE: the header animation, About, window layout, recognition, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles
never install software.

RULES: tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the
user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; prefer
deterministic pixel probes (L59, L62: probe EVERY stroke); run pytest with `-rf` and report any failing test BY NAME.
