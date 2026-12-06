# Gate 2 request — item v3-01-window-responsiveness-r (2026-12-06T06:22:52.452Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item?

- **Construction / white-flash blocker — PASS.** `window.py:385` withdraws the root immediately after it is obtained, before `title`/`geometry`/`iconbitmap`/`_build`; `window.py:391` pins the class flag on the concrete root; the trailing withdraw at `window.py:408` remains. The new REG test fails at 9f4fc2a with `('normal', 0, '1.0')` at the `iconbitmap` call and passes after (`04-failbefore.result.md`: before exit 1, after exit 0). My own read-only construction probe with a real controller gave `state=withdrawn, ismapped=0, viewable=0` after `StatusWindow.__init__`, for the created root.
- **Scroll — PASS.** `widgets.py:173-202` replaces CTk's Windows `-int(delta/6)` (20 px) with a 48 px, remainder-accumulating handler; all three tabs use `widgets.ScrollFrame` (`window.py:672,803,887`). `test_V3_01_SCROLL_REG...` (>= 40 px per notch, <= 25 notches), `test_every_tab_wheel_step...` and `test_a_small_wheel_delta...` pass. The prior round measured 20 px/notch on the record code.
- **Open — PASS.** `window.py:495-520` does alpha 0 → deiconify/lift → `update()` → alpha 1, all inside `try/finally`; a visible window only lifts, minimised takes the map branch. `test_show_is_transparent...`, `test_show_of_a_visible...`, `test_show_restores_a_minimised...`, `test_V3_01_SHOW_REG...` pass.
- **Pre-map theme background / titlebar — PASS.** `test_root_and_every_scroll_canvas...` reads the real Tk `bg` in dark and light; `test_the_titlebar...` and `test_a_system...` read DWM attribute 20; `test_a_theme_change_never...` records no Tk withdraw/deiconify. Independently verified that `iconbitmap` creates the wrapper handle before the first map, so the cached `hwnd` in the titlebar tests is not stale.
- **Switch contrast — PASS.** `ui_theme.py:46-47`; measured ratios light knob/off 3.76, off/card 3.76, knob/on 3.65; dark 4.83 / 3.41 / 3.65. `test_switches...` reads the real `button_color`/`fg_color`/`progress_color`.
- **Theme save without listener restart — PASS.** `controller.py:554-618`; `_restart_fields` is exactly `commands`, `mic_device`, `model_path`, matching `build_listener` (`controller.py:55-60`). `test_a_theme_change...` shows factory starts 1 → 1 and the file theme light.
- **Tab/click/drain/meter — PASS.** Existing tests stay green; `_draining` prevents the second 100 ms chain, pinned by `test_a_drain_inside_a_drain...`.

## Tests run

- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **18 passed** (23.50 s).
- `py -3 -m pytest -q -rf tests/test_window.py tests/test_ui_shell.py tests/test_commands_editor.py` → **48 passed** (63.09 s).
- `py -3 -m pytest -q -rf` → **305 passed, 2 skipped** (195.95 s). No `-rf` failures.
- Fail-before read from `04-failbefore.result.md`: `test_V3_01_CONSTRUCT_REG...` exit 1 before (`AssertionError: ('normal',0)`), exit 0 after. It fails for the actual blocker, not a side detail.

## Test-quality note

The construct REG uses the real CTk class flag and a fake `iconbitmap` that calls no Tk, so the recorded state is the proof; it is not a mock of the unit. The scroll test measures real canvas content movement, not time; the contrast test computes WCAG ratios from real widget colours; the theme test counts real listener-factory starts; the retry test drives a real stuck controller. Mapped windows are alpha 0 and off-screen; shared session roots end withdrawn at alpha 0. Gaps are listed below. The runner's re-run fail-before covers only the construct test; the other new tests are pins from the earlier rounds except `SHOW_REG`/geometry.

## Q2 findings

- **No blocker, no major.**
- **minor — construction REG only pins `iconbitmap`.** The withdraw is at `window.py:385`; the test records state only at the fake `iconbitmap`, never at `_build`'s `update_idletasks` (`window.py:581`). A future move of the withdraw to after `_build` would still pass the test while restoring the flash. Instrument `update_idletasks` or assert unmapped at that point.
- **minor — pre-map theme test applies the theme manually.** `test_root_and_every_scroll_canvas...` calls `window.apply_theme(mode)`; `StatusWindow.__init__` still builds under `settings.DEFAULT_THEME` and `_render_theme` returns while `controller.theme is None`. The tray-open path loads the saved theme while hidden, but a saved-light `--show`/`--paused` startup is not covered. A saved-light `--show` probe would settle it.
- **minor — reverting a failed restart.** Probe: after a failed restart (pending=True), applying the *previously started* settings returns `(True, None)` with `_restart_pending=True` and no listener. The approved same-settings retry works; clarify whether reverting should resume. Arguably correct while paused.
- **minor — doc line drift:** test docstring cites `window.py:585` (actual 581) and `ctk_tk.py:96`; no behaviour impact.

## LESSONS PROPOSED

- A constructor-mapping regression must pin the first mapping call (`iconbitmap` / `update_idletasks`), not post-construction state: the trailing withdraw masks the flash.
- A UI-only apply guard needs a test for reverting to the previously started settings, not only the same-settings retry.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item?

**1. Blocker (root maps opaque during `_build`) — PASS.** `window.py:385` withdraws the root immediately after it is obtained (created *and* passed-in path), before `title`/`geometry`/`iconbitmap` (`:387-407`) and before `_build()`; the trailing withdraw (`:408`) is kept. The installed flag keeps CTk from doing its own constructor withdraw (`ctk_tk.py:276-290`, only `_windows_set_titlebar_color` did it). Evidence: `04-failbefore.result.md` — record code `9f4fc2a` reads `('normal', 0, '1.0')` at the first mapping call, fix reads `('withdrawn', 0, …)`; test now green. Pinned for own + shared root, dark + light (`test_V3_01_CONSTRUCT_REG…`, test asserts `wm_state()=="withdrawn"` after construction too).

**2. Geometry restore (raw px) — PASS.** All restore sites use `wm_geometry` (`tests/test_window.py:504`, `test_window_responsiveness.py:209,262,352,406,450,527,552`); only the round-trip test calls `CTk.geometry()` to *demonstrate* the ×1.25 re-scaling (`:555`).

**3. `show()` try/finally — PASS.** `window.py:495-521`: alpha 0 → deiconify → lift → `update()` all inside `try`, `finally` writes alpha 1; visible branch is `lift()` only. `test_V3_01_SHOW_REG…` (raising `deiconify`) and `test_show_of_a_visible_window_only_lifts_it` pass.

**4. Mapping rule in tests — PASS.** `map_hidden` (`:128-138`) asserts `wm_state()=="withdrawn"`, alpha 0.0 and `+32000+32000` *before* `deiconify()`, then `winfo_x() >= screenwidth`; every mapped test ends `hide()`/`close()` + alpha 0 or destroys its root.

**5. Scroll — PASS.** `widgets.ScrollFrame` (`widgets.py:176-204`) keeps CTk's canvas, replaces `-int(delta/6)`=20 px (`ctk_scrollable_frame.py:256-278`) with a 48 px notch and accumulates sub-notch deltas; all three tabs use it (`window.py:672,803,887`; no `CTkScrollableFrame` left in product code). `V3_01_SCROLL_REG` measures ≥40 px/notch and ≤25 notches on the 20-row list (20 px/50 notches before), plus a per-tab and a 120×delta(−1) test.

**6. Switch contrast — PASS.** `SWITCH_OFF=("#7c8494","#6b7280")`, `SWITCH_ON=ACCENT_2` (`ui_theme.py:46-47`), knob stays white. Recomputed from the hexes: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83/3.41/3.71/3.65 — pre-fix light was 1.22. Test reads real `button_color`/`fg_color`/`progress_color` **and** the real backdrop.

**7. Theme switch — PASS.** Guard compares against what the *run* started with (`controller.py:321,554-560`), only `(commands, mic_device, model_path)` restart (matches `build_listener` → `Listener.__init__`, `listener.py:248-258`; `sound_on_trigger` is read live), stale-run stop and atomic save untouched. Test counts real factory starts: 1 before and after the Light pick, file holds `"theme":"light"`. No withdraw/deiconify on a theme change (class flag + own DWM write, `window.py:2934-2960`), pinned via `tkinter.Wm` call records.

**8. Titlebar risk (Gate note 3) — PASS, measured.** `test_the_titlebar_keeps_the_theme_after_the_first_map` reads DWM attr 20 back on the real wrapper HWND *before and after* the first map, dark and light: it survives, so `show()` needs no re-apply. The `"system"` tracker path is pinned separately.

## Tests I ran
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → **18 passed**
- `py -3 -m pytest -q -rf` (item TEST-CMD) → **305 passed, 2 skipped** (196 s)
- targeted `-k "V3_01_CONSTRUCT_REG or V3_01_SCROLL_REG or V3_01_SHOW_REG or theme_change_saves or switches_keep_3"` → **5 passed**; `tests/test_window.py -k "close_button or switch_follows_a_refused"` → **2 passed**
- I did **not** run `build_exe.py` / the exe `--self-test` (read-only role; it writes `dist/`) — that evidence is the builder's, for the Architect.

**Test quality:** real CTk widgets/canvas/DWM, not mocks of the thing under test. The only substitutes forward to the real method (`attributes`, raising `deiconify`) or deliberately call no Tk (`fake_iconbitmap`) so the *root's own* state is the proof; the theme test counts real listener-factory starts. Not tautological; the CONSTRUCT pin fails on the record code for exactly this defect. Nit: `seen[-1]` is read without asserting a new `iconbitmap` call per build (mitigated by the post-construction `wm_state()=="withdrawn"` assert). The runner's fail-before covers only CONSTRUCT_REG (the open blocker); the other pre-fix reds follow from the pre-fix source (`20 px`, no alpha in old `show()`, unconditional restart, absent switch tokens) — not re-run by me.

## Q2 — Findings
- **minor** — `controller.py:611-615`: after a failed restart whose run later ended, `_restart_pending` survives `_note_end`; a later *command* apply then starts a listener while the app shows paused (theme/sound applies do not, `restart` is False). It reads as the intended "retry", but it is a behaviour the pre-fix code did not have. Evidence to settle: a test "failed restart → run ends → theme apply → still paused" (theme is covered by the guard) and a command apply (would start).
- **minor** — `window.py:117` sets the flag process-globally: any other CTk root created in the same process (only the recorder's 1×1 test toplevel) loses CTk's titlebar update. Production has one root.
- **minor** — `SWITCH_ON=ACCENT_2` moves the ON track off the design's `--accent` (#4c9eff; white knob 2.75:1). The fold's 3:1 rule makes `ACCENT` impossible; the test pins `ACCENT` unchanged and the ON token separately.
- No scope creep: only `window.py`, `widgets.py`, `ui_theme.py`, `controller.py` (restart guard) and tests changed; no deps, no protected paths, no `.forge`/`CLAUDE.md` edits, no weakened tests (`test_ui_shell.py`'s one assertion is re-aimed, `ACCENT` still pinned; `test_window.py` gains mapping constraints).

## LESSONS PROPOSED
- A settings apply that skips a restart must compare against the config the running listener *started with* and clear "restart pending" on any explicit pause, or a late apply can start a run the UI shows as paused (controller.py:321,342,611).
- Pin a CTk class-flag regression at the *first mapping call* (iconbitmap), not after construction: the flag also kills CTk's constructor withdraw, so the state at that call is the only non-vacuous proof.

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE a22738c

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 198772 ms)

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
The runner writes .forge/items/v3-01-window-responsiveness-r/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
