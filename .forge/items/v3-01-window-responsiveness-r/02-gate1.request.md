# Gate 1 request — item v3-01-window-responsiveness-r (2026-12-06T05:40:54.353Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-01-window-responsiveness-r, TIER 2 (code). Read-only audit of the 5 open findings on the record code 9f4fc2a (record code is NOT in the working tree; measured from a `git archive` copy in OS temp). No pytest run: the record suite maps visible windows on this desktop (that is finding 1); the probes below are the evidence.

SYMPTOM
1. Construction: with the record flag on, `ctk.CTk()` → `state=normal, alpha=1.0`; real `StatusWindow` (own root, parked only for safety): at `_build` entry `(normal, ismapped=1, alpha=1.0, 600x825+288+288)`; `iconbitmap` runs 0.096 s into the ctor and the root stays MAPped until the trailing withdraw 0.581 s later → ~0.58 s opaque on-screen at startup.
2. Scroll: record 48.0 px/notch, 21 notches to bottom, 0.65 ms/notch; pre-fix dev 20.0 px/notch, 50 notches, 0.64 ms/notch (20 rows, content 1606 px). Cause is the step size, not per-step cost/child redraw.
3. `show()`: raised `deiconify`/`lift` → alpha left at 0.0 (only `update` is in the `try`); `show()` wall time 0.305 s.
4. Theme: `set_appearance_mode+update` 95–110 ms steady (first 252 ms); listener restart is already gone.
5. Switch contrast from real tokens: light 3.76 (knob/off), 3.76 (off/card), 3.51 (off/win), 3.65 (knob/on); dark 4.83 / 3.41 / 3.71 / 3.65 — all ≥3:1.

ROOT CAUSE
- Finding 1 (BLOCKER) MEASURED. `window.py:117` sets `ctk.CTk._deactivate_windows_window_header_manipulation = True`. CTk's ONLY constructor withdraw is inside `_windows_set_titlebar_color` (`ctk_tk.py:276` guard, `:286-290` `super().withdraw(); super().update()`), so the flag leaves the root `normal`/`alpha 1.0`. The first call that MAPS it is `root.iconbitmap(...)` at `window.py:395-398` (MEASURED ismapped 0→1 on that call, state normal), NOT `_build`'s `update_idletasks()` (`:573`), which only paints. `withdraw()` is only at `:400`. **A fix "before `_build`" is too late** — it must be right after `:377`.
- Finding 2 MEASURED: save `wm_geometry()` = `600x825+32000+32000`; restore with `CTk.geometry(saved)` → `750x1031` (×1.25 again); `wm_geometry(saved)` → `600x825`. Record sites: `test_window_responsiveness.py:148/180,249/271,288/326,345/371`, `test_window.py:487/504`.
- Finding 3 MEASURED: `show()` `window.py:505-511` wraps only `update()`; `deiconify`/`lift` raises leave alpha 0.0.
- Finding 4: `test_window.py:486/503-504` restores `saved_alpha` (1.0) and on-screen geometry after the mapped test → ends withdrawn but alpha 1.0 (test-only, letter of the mapping rule).
- HYPOTHESIS: withdrawing a root before DWM/iconbitmap still applies the titlebar/icon; verified only logically (probe kept ismapped 0 through `winfo_id`/`iconbitmap`); the builder must read `dark_mode` back.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `window.py:377` (record): `self.root.withdraw()` immediately after the root is created, before `title/geometry/iconbitmap`; keep `:400` (covers own and shared root).
- `window.py:501-513`: put `deiconify()`/`lift()` inside the `try`; `finally: attributes("-alpha", 1.0)`; keep the visible branch lift-only.
- Tests: replace `geometry(saved)` with `wm_geometry(saved)` (5 sites) + assert the size round-trips; end every mapped test withdrawn at alpha 0.
- REGRESSION `test_V3_01_CONSTRUCT_REG_root_is_withdrawn_before_iconbitmap` — `tests/test_window_responsiveness.py`: monkeypatch `CTk.iconbitmap` to RECORD `(wm_state, ismapped, alpha)` and not call Tk (so nothing can map); assert `state == "withdrawn"`, own-root and shared-root (shared root first `deiconify()`d), dark+light. Record code gives `('normal', 0, 1.0)` → assertion fails; fix gives `('withdrawn', 0, 1.0)`. **Do NOT use "ismapped==0 right after construction": MEASURED 0 on the record code too (trailing withdraw) — vacuous.**
- REGRESSION `test_V3_01_SHOW_REG_alpha_restored_when_deiconify_raises` — raising `deiconify` → alpha 1.0 (record: 0.0).
- TEST-ONLY `test_geometry_restore_round_trips` (finding 2; fail-before is vacuous because the changed test file is copied — evidence is the 600→750 measurement).
- Run: `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` then full `py -3 -m pytest -q -rf`. Must stay green: full inventory (record baseline 301 passed, 2 skipped), esp. `test_window.py`, `test_ui_shell.py`, `test_controller.py`, `test_settings_tab.py`, `test_commands_editor.py`, `test_activity.py`, `test_smooth_meter.py`, `test_tray.py`, `test_mic_picker.py`, `test_app.py`.

ALTERNATIVES CONSIDERED
- `-alpha 0` before build only: still MAPS a toplevel (transparent) and leaves DWM paint work; `withdraw()` is the native hidden state — rejected as weaker.
- Drop the flag and let CTk withdraw+deiconify: restores the measured 561→321 ms titlebar cost and the switch flash — rejected.
- Delay the build until after map: still maps an unpainted window; larger change — rejected.

RISK / BLAST RADIUS
- Every `StatusWindow` root is withdrawn during `_build` (production + tests); layout (`update_idletasks`) is unaffected. Must NOT change: the flag, scroll step (48 px/remainder), switch tokens, theme no-restart guard, drain/meter, design.
- Existing own-root tests stop putting a window on the desktop; `test_ui_shell.py:308`, `test_window.py:505`, all `own_root=True` builds.
- Titlebar: the DWM write now happens on a withdrawn hwnd; the existing `DwmGetWindowAttribute` dark/light read-back test must still pass.
- `show()` visible branch unchanged (no blink); minimised restore unchanged.

QUESTION FOR ARCHITECT
The prescribed pin "`winfo_ismapped()==0` right after construction" is vacuous on the record code (MEASURED 0, because the trailing `withdraw()` runs). Do you accept the iconbitmap-time `state == "withdrawn"` regression (which never maps anything) as the blocker proof, and the corrected fix point (right after `:377`, not "before `_build`", since `iconbitmap` maps first)?

## LESSONS PROPOSED
- `root.iconbitmap` is the first call that maps a `normal` CTk root (`winfo_ismapped` 0→1, state stays normal); hide the root right after creation, not "before `_build`".
- `_deactivate_windows_window_header_manipulation = True` also skips CTk's only constructor withdraw (`ctk_tk.py:276-290`), leaving `state=normal, alpha=1.0` until the first HWND materialisation.
- Restoring `wm_geometry()` through `CTk.geometry()` double-scales (600x825 → 750x1031); use `wm_geometry(saved)`.
- A "never mapped" pin taken AFTER construction is vacuous (the trailing withdraw makes ismapped 0 on the buggy code); observe the `iconbitmap` call or `_build` entry.

## Item

ITEM: v3-01-window-responsiveness-r (re-run of v3-01-window-responsiveness) — v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
PRE-FIX: escalated/v3-01-window-responsiveness
TIER: 2
KIND: code
risk: high
USER-SPEC: (folds: ledger I24 light-theme switch contrast, I25 slow theme switch) user 2026-12-06 I17 ("the new UI is perfect, although its responsiveness is somewhat lacking") + I22 ("v3.0 for now") + the user's report: "switching is kinda fine, clicking is fine, scrolling is slow, opening window from tray has visual white glitches and slow kinda". The design (design/ui-v2.html, I13) stays as it is: same look, same layout.
TEST-CMD: py -3 -m pytest -q

SYMPTOM (user-reported, on the installed 2.1.0):
1. Scrolling is slow. Each tab is a `ctk.CTkScrollableFrame` (`window.py:611` Activity, `:742` Commands, `:826`
   Settings); the Activity Recent list (up to 20 rows with chips) and the Commands cards are the long ones.
2. Opening the window from the tray (`window.py:457` `show()` → `root.deiconify()`) shows white areas for a moment
   (unpainted Tk/canvas backgrounds before CTk draws) and feels slow.
Tab switching and clicks are fine — do not regress them.

WANTED:
1. MEASURE first (investigator), on this PC, real CustomTkinter:
   - scroll: the Tk main-thread time per scroll step (`<MouseWheel>` event → idle) on each tab with realistic content
     (20 Recent rows; 6 command cards), and what CTk does per step (cite the installed
     customtkinter/windows/widgets/ctk_scrollable_frame.py lines: scroll increment, `_mouse_wheel_all`, canvas
     redraws). Say why it is slow: per-step cost, too small a scroll increment, or redraw of every child.
   - open: time from `show()` to the first fully painted frame, and which widgets are white first (root bg, canvas bg,
     titlebar). Cite the CTk/Tk lines (ctk_tk.py deiconify / titlebar code).
   Report numbers, not guesses.
2. FIX scrolling so it feels smooth: e.g. a larger, OS-like scroll step, cheaper rows (fewer nested CTk frames/canvases
   per row if a lighter widget gives the same look), no full re-layout per step. Same look.
3. FIX opening: no white flash (e.g. root/canvas backgrounds set to the theme colour before first map; show the window
   fully transparent, paint with `update_idletasks()`, then make it opaque; keep the built window and only deiconify),
   and faster to fully painted. Dark, light and system themes all without a flash.
4. Keep: tab switching and click behaviour, the 100 ms drain, the meter (v2-06), every existing test.

SCOPE: `window.py`, `widgets.py`, `ui_theme.py` if needed, tests.

TESTS (real CustomTkinter on the main thread; all lessons):
- A window may be MAPPED in tests only when it is fully transparent (`-alpha 0`) AND placed off-screen, so nothing ever
  appears on the user's desktop; it is always destroyed afterwards. State how you check both before mapping.
- scroll: main-thread time per scroll step on the Recent list with 20 rows, before vs after (REGRESSION: the
  per-step cost or the step count to scroll the list must fail before the fix — choose the measurable the investigator
  proves is the cause; make it machine-independent, v3-00 style: compare against a baseline measured in the same run
  or count work (redraws/configure calls), not a fixed ms bound).
- open: the root and every scroll canvas have the theme background BEFORE the first map (dark + light) — read the
  real Tk `bg` values; the window is never opaque before its first idle paint (record the `-alpha` sequence).
- tab switch / clicks / meter / drain: existing tests stay green unchanged (name any you had to change and why).

AFTER-BUILD (builder): `py -3 build_exe.py` and the exe `--self-test` → RESULT ok (paste it). The Architect installs
only with the user's OK; the user judges the feel at checkpoint v3.CP.

FOLDED REQUIREMENTS (binding, same weight as the sections above; numbering continues them):
FOLD into v3-01 (user I24, 2026-12-06): "like it loads white and changes to dark when [opening], also light theme has the toggles colored, the button itself is white so it merges with the background"
Add to SYMPTOM:
3. Light theme: the CTkSwitch knob (white / design #c9ced8 off-knob on --surface-3) merges with the light card
   background, so a switch's state and position are hard to see. (The design CSS lines 66-70 have the same weakness in
   light mode: knob #c9ced8 on a light surface-3.)
Add to WANTED:
5. Switches readable in BOTH themes: measured WCAG non-text contrast >= 3:1 between the knob and its track, and
   between the OFF track and the card behind it, in dark AND light, on and off (compute from the real CTk widget
   colours read back from the widgets, L47). Keep the design's look otherwise (accent track when on); the smallest
   token change that reaches 3:1 (e.g. a darker light-theme off-track, or a knob border/shade). State the colours chosen.
Add to TESTS:
- switches: read the real `button_color`/`fg_color`/`progress_color` of every CTkSwitch in both themes and assert the
  contrast ratios >= 3:1 (REGRESSION: fails before the fix in light theme).
Add to SCOPE: `ui_theme.py` light tokens for the switch.

FOLD 2 into v3-01 (user I25, 2026-12-06): "switching themes is slow also"
Add to SYMPTOM:
4. Switching the theme (Settings → Appearance Dark/Light/System) is slow. CTk's `set_appearance_mode` redraws every
   widget; the app may also rebuild or re-key its own views (`_render_theme`) and saves settings + restarts the
   listener through the ONE apply path (window.py ~2680 `_start_apply(..., theme=...)`) — a listener restart for a
   theme change may be part of the delay.
Add to WANTED:
6. Measure the theme switch: total time, split into CTk redraw, app re-render, and the save/apply path (does a theme
   change restart the listener? if yes, it must not: a theme is a UI-only setting — save it without a listener
   restart, keeping the atomic save and the "never claims what the file does not hold" rule). Then make it faster.
Add to TESTS:
- a theme change saves settings.json and does NOT restart the listener (count listener starts; REGRESSION if the
  pre-fix restarts it); the switch is applied to every widget (existing theme tests stay green).

OUT OF SCOPE: recognition, listener, controller logic, the installer, the design itself (colours, layout, texts),
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call (Tk
`wm attributes -alpha`: cite the Tk docs or tkinter source); only the main thread touches Tk (L22); never open the real
mic, send real keys, play real sound, show a VISIBLE window, or touch the user's real app, settings, Run value or
install (L42, L46); the user's installed VoiceCommands.exe is running and holds the mutex — never start app.py or the
exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-01-window-responsiveness, escalated — 3 audit REJECTs (last: major — the CTk titlebar flag skips CTk's constructor withdraw, so StatusWindow maps an opaque on-screen window during _build (window.py:573) before its trailing withdraw() (window.py:400), flashing at startup and in every own-root test.)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: .forge/items/v3-01-window-responsiveness/05-auditor.result.md, .forge/items/v3-01-window-responsiveness/06-auditor.result.md, .forge/items/v3-01-window-responsiveness/09-auditor.result.md, .forge/items/v3-01-window-responsiveness/10-auditor.result.md, .forge/items/v3-01-window-responsiveness/13-auditor.result.md, .forge/items/v3-01-window-responsiveness/14-auditor.result.md
Gate 1 decision (newest): .forge/items/v3-01-window-responsiveness/02-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

ARCHITECT NOTES FOR THE RE-RUN (2026-12-06):
The record code on `escalated/v3-01-window-responsiveness` (d59287c..9f4fc2a) fixed every round-1/round-2 major
(minimised-window restore, vacuous titlebar test, leaked `vcv-dispatch` thread). The builder MAY reuse it; the auditors
judge it fresh. Carry ALL Gate 1 notes of the original item (02-gate1.decision.md, notes 1-7 + amended scope).
Open findings of the last round (13/14-auditor.result.md) — fix each, with a test:
1. BLOCKER: `window.py:117` sets CTk's `_deactivate_windows_window_header_manipulation`, which also skips CTk's
   constructor withdraw; `_build()`'s `update_idletasks()` (`window.py:573`) then MAPS an opaque on-screen window
   before the trailing `withdraw()` (`window.py:400`): a startup flash, and every `own_root=True` test shows a window on
   the user's desktop. Fix: withdraw (and/or `-alpha 0`) the root BEFORE `_build()`; pin `root.winfo_ismapped() == 0`
   right after construction, for own-root and shared-root paths. REGRESSION: this pin fails on the record code.
2. minor: tests save `root.wm_geometry()` (raw px) and restore with `root.geometry(saved)`, which CTk re-scales ×1.25
   (`scaling_base_class.py:144-156`). Restore with the unscaled value (or `wm_geometry`) and assert the size round-trips.
3. minor: `show()`'s `try` wraps only `update()`; a raise in `deiconify()`/`lift()` leaves alpha 0. Put the whole
   sequence in the try and reset alpha 1 in `finally`; test it with a raising `deiconify`.
4. minor: `tests/test_window.py:483+` maps at alpha 0 but ends opaque off-screen: end every mapped test root withdrawn
   at alpha 0 (the item's mapping rule, letter and intent).
5. Report as a list: each finding above → the fix line(s) → the test name → its pre-fix failure mode.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-01-window-responsiveness-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
