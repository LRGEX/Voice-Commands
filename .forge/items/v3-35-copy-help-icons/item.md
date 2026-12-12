ITEM: v3-35-copy-help-icons — plain, consistent copy; drawn icons with text labels; card-local test errors; a help link; a low-confidence row that leads to the fix (Impeccable F18, F22, F24, F25, F26, F27, F28, F29, F34)
TIER: 1
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; mockup design/ui-v3-refine.html scenes 2, 3, 7)
SYMPTOM (Impeccable critique 2026-12-12):
F18 (P2) Command card actions mix a glyph "✎" and an emoji "🗑" (Segoe emoji fallback, other weight) with a text "Test";
   all muted, no labels or tooltips (window.py ~2120-2142).
F22 (P2) A Recent "Low confidence" row shows "84%" but not the command's threshold, and offers no way to fix it.
F24 (P2) Card meta jargon and spacing: "90% min", "Auto-refire: 3s silence" vs "3 s cooldown".
F25 (P2) Notice constants start in lower case (THEME_NOT_SAVED, SETTINGS_EXPORTED, MIC_REFRESHED, PAUSE_*, SOUND_* …).
F26 (P2) An action Test failure shows raw "action: <exception>" in the tab notice below all cards, far from the card.
F27 (P2) No help or "how it works" anywhere.
F28 (P2) The header master switch has no label; "Listening" appears only as the title when on.
F29 (P3) Sound subtitle says "A short click", but the cue is a two-note chime.
F34 (P3) The mic refresh "↻" is icon-only with no tooltip.
EXPECTED (match the mockup copy):
1. Card actions: drawn line icons (one stroke weight, rendered like icons.py renders the mark: PIL -> CTkImage, light
   and dark variants) WITH text labels: "Edit", "Delete" (and the existing Test, which v3-37 turns into "Test voice";
   keep its current behaviour here). Delete hover uses BAD_TEXT. No emoji or unicode glyphs as icons anywhere in the
   window (refresh, chevrons, card actions) (F18, F34: the refresh button gets an icon + a tooltip "Refresh the
   microphone list").
2. A small reusable tooltip (hover ~500 ms delay, Toplevel overrideredirect, theme colours, hides on leave/click/window
   hide) used for icon-only controls (F34) — must never steal focus.
3. Recent low-confidence row: chip text "84% · needs 90%" (that command's threshold); clicking the row opens that
   command's editor on the Commands tab (F22). Rows for deleted commands show the chip without the link.
4. Card meta: "fires at 90%+" and "3 s cooldown"; badges "Only in Wow.exe", "Repeats after 3 s silence"; one spacing
   style ("3 s") everywhere (F24).
5. Every user-facing message constant starts with a capital letter (sentence case) (F25).
6. An action Test failure shows a plain message ("Could not start <target>: file not found" style) in a label under THAT
   card; the raw exception goes to error_log (v3-30) (F26).
7. Commands tab lead line under the header: "Only these phrases are recognised. Any other speech, in any language, is
   ignored." About gains a row "Help — How it works and FAQ" with a link "Open on GitHub" to the repo README
   (https://github.com/LRGEX/Voice-Commands#readme), opened with the default browser (F27).
8. Header switch carries the visible label "Listening" (left of the track) in both states (F28).
9. Sound subtitle: "A short chime when a command fires" (F29).
GUARDS: no change to icons.py's existing mark/tray drawing or the V -> bars animation (user I66) — new action icons go in
  a NEW function or module; v3-31..v3-34 behaviour unchanged (incl. keyboard focus rings on the new buttons); recognition
  logic frozen. A new test file with its own mapped root joins MAPPED_ROOT_MODULES (L74).
SCOPE: window.py, widgets.py, a new small icon module (e.g. ui_icons.py) if needed, controller.py (only to carry the
  per-command test error to the window, if needed), self_test.py + tests/test_packaging.py (registration only, L63),
  tests/test_v36_copy_icons.py (new). Existing tests only where they pin old copy. Do NOT touch icons.py, listener.py,
  settings.py, ui_theme.py token values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q
