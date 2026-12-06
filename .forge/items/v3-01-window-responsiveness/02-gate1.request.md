# Gate 1 request — item v3-01-window-responsiveness (2026-12-06T03:45:48.252Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

ITEM / TIER
v3-01 Window responsiveness — TIER 2, KIND code, risk high (scroll + tray open + switch contrast + theme switch)

SYMPTOM (all runs: real CustomTkinter 6.0.0, main thread, window mapped only at `-alpha 0` and geometry `+20000+20000`, 20 Recent rows / 6 command cards)
- **Scroll**: one wheel notch (delta −120) moves **20.0 px** (yview Δ 0.012453 × 1606 px content) → **50 notches** to the bottom of the Recent list; per notch the Tk thread pays **3.64 ms** (handler 0.16 ms + idle repaint 3.20 ms for the 20 px strip). Prototype 48 px/notch: **21 notches**, 10.11 ms/notch; 60 px: 17 notches, 10.28 ms/notch — total work to traverse the list is the same (182 / 212 / 175 ms), i.e. cost is **per pixel (~0.16 ms/px), not per notch**.
- **Open**: `show()` returns in **20.8 ms** (median), the first fully painted frame needs `show()+update()` = **464 ms** median (5×: 464/459/471/455/471; 662 ms on the Activity tab; 954 ms on the first ever map). Measured: **791 `<Map>` events** per deiconify (bind on all 706 widgets) — every hide→show re-maps and repaints the whole tree. The window is therefore visible and unpainted for ~0.45 s.
- **White**: *not* a widget background. All **696 raw `-background` values read before the first map are theme colours** (dark: #15171c/#1c1f26/#242832 + the intentional orb/chip tints; no #ffffff / #f0f0f0 / named grey). `GetClassLongPtr(GCLP_HBRBACKGROUND)` = 0 (no class brush); the client DC of the never-painted layered window reads #000000, so the composited colour could not be sampled → the white is the **unpainted window surface** during those 464 ms (colour = user report + HYPOTHESIS).
- **Theme switch**: pick via the Settings control = **1518 ms**; `set_appearance_mode` alone **356–363 ms** + 165 ms repaint, and CTk **withdraws + re-deiconifies the root** once per switch (measured `deiconify` call). The save path **restarts the listener**: `apply_settings` with *identical* settings → factory call **+1**, 307 ms with an instant fake (real mic stop is documented up to 2 s).
- **Light switch**: real widget colours `button_color` #ffffff, `fg_color` #e6e9ee, `progress_color` #4c9eff, card #ffffff → knob/off **1.22**, knob/on **2.75**, off/card **1.14** (need ≥3). Dark: knob/off 13.03, knob/on **2.75**, off/card **1.38** (both ON and off fail 3:1 there too).

ROOT CAUSE
- **Scroll** (MEASURED): `customtkinter/windows/widgets/ctk_scrollable_frame.py:256-262` sets `yscrollincrement=1` on Windows and `:264-278` `_mouse_wheel_all` scrolls `-int(event.delta / 6)` = 20 units = **20 px per notch** (`:272`) — 42 % of a Windows 3-line notch. The step, not the per-step cost, is the slowness.
- **Open** (MEASURED): `window.py:457-462` `show()` = `deiconify()` + `lift()` and returns; the map/paint of 791 Tk windows (~0.6 ms each) happens in the next event pass, at alpha 1.
- **Theme** (MEASURED): `window.py:2693` `_on_theme_selected` → `_start_apply` (`:1918`) → `controller.py:574-578` always `_stop_locked()`+`_start_locked()` for a UI-only setting; plus `ctk_tk.py:265/284/288/319`: `_set_appearance_mode` → `_windows_set_titlebar_color` withdraws and re-deiconifies the root (561 ms; **187 ms** with `CTk._deactivate_windows_window_header_manipulation = True`).
- **Switch** (MEASURED): `window.py:558/880/899` `button_color="#ffffff"` on `fg_color=ui_theme.SURFACE_3` (`ui_theme.py:34` light #e6e9ee) and `progress_color=ACCENT` #4c9eff.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `widgets.py`: `ScrollFrame(ctk.CTkScrollableFrame)` overriding `_mouse_wheel_all` (`ctk_scrollable_frame.py:264-278`) to `-int(event.delta / 120 * 48)` units, keeping `_check_if_valid_scroll`; `window.py:611/742/826` use it (50 → 21 notches).
- `window.py:show()`: `-alpha 0` → `deiconify` → `lift` → `root.update()` (paints; CTk does the same at `ctk_tk.py:96`) → `-alpha 1`; remember the first paint. Flash impossible by construction; paint cost unchanged (MEASURED 427 vs 428 ms).
- `controller.py:apply_settings`: save + notify as today, but stop/start **only when `commands`/`mic_device`/`model_path` differ** from the loaded settings (−307 ms…2 s on every theme/sound save).
- `window.py:apply_theme()`: set `CTk._deactivate_windows_window_header_manipulation = True` and recolour the titlebar with the same `DwmSetWindowAttribute` call CTk uses (`ctk_tk.py:300-320`) so no withdraw/deiconify (561 → 187 ms).
- `ui_theme.py`: `SWITCH_OFF = ("#7c8494", "#6b7280")`, `SWITCH_ON = ACCENT_2`; `window.py` switches use them. Ratios: light knob/off 3.76, off/card 3.76 (win 3.51); dark knob/off 4.83, off/card 3.41 (win 3.71); knob/on 3.65 both (off vs on 1.03 light / 1.32 dark — state is read by knob position + hue).
- REGRESSION `tests/test_window_responsiveness.py`, run `py -3 -m pytest -q -rf tests/test_window_responsiveness.py`: (1) one notch moves ≥ 40 px of content (pre-fix exactly 20); (2) `-alpha` sequence recorded through a wrapped `root.attributes` — 0.0 before deiconify, 1.0 only after a paint (pre-fix: no call at all), plus root + every scroll canvas `bg` == `ui_theme.WIN`/theme colour before the first map, dark **and** light (pin — this already passes today, say so); (3) theme pick saves and the listener factory count is unchanged (pre-fix +1); (4) every `CTkSwitch` in both themes: knob/off, knob/on, off/card ≥ 3 (pre-fix light 1.22).
- Must stay green: `test_ui_shell` (theme), `test_settings_tab`, `test_activity`, `test_commands_editor` (save → restart), `test_mic_picker` (mic pick → restart, no-op pick → nothing), `test_window` — note `tests/test_window.py:483` calls `window.show()` and maps the shared root **visibly** today; it must be parked off-screen + alpha 0 (one line) or the new mapping rule is broken by an existing test.

ALTERNATIVES CONSIDERED
1. Keep the window mapped while "hidden" (`-alpha 0` + geometry parked at `+20000+20000`): MEASURED hide 5.8 ms / show **7.1 ms** instead of 464 ms — but the hidden window stays in Alt+Tab/taskbar and the park must be outside every monitor; rejected as the default, kept as an option for the Architect.
2. Cheaper Recent rows: 14 Tk windows per row (280 of the tab's 329; synthetic bench: CTk label 3.3–4.4 ms vs plain Tk label 1.2–1.6 ms per map) would cut ~0.6 ms × 140 ≈ 85 ms of the open plus the per-pixel scroll cost — a real lever, but a bigger rewrite against "same look", not needed for the reported symptom.

RISK / BLAST RADIUS
`apply_settings` is the ONE apply path (commands / mic / theme / sound): the conditional restart must still restart on a command or mic change (both pinned by existing tests), keep the atomic save, the `_notify()`, the stale-run guard and `RESTART_MESSAGE`. `show()` gains a `root.update()` re-entry inside `drain()` (re-entrant `after` callbacks can run, `drain` cannot — it re-arms last). The CTk titlebar flag is a **class** attribute (process-wide): set it once, keep the titlebar colour correct for both modes. Switch tokens touch only the 3 CTkSwitches — `ACCENT` must NOT change (buttons/text stay #4c9eff). Must not change: tab switching, clicks, the 100 ms drain, the meter (v2-06), the settings file format, recognition/listener.

QUESTION FOR ARCHITECT
May v3-01 edit `controller.py::apply_settings` (a 6-line guard)? FOLD 2 demands the theme save not restart the listener, and the "ONE apply path" is exactly why the guard belongs there, not in `window.py` — and which open strategy: alpha-0 paint (flash-free, ~0.46 s until the window appears) or the keep-mapped park (7 ms, but the window stays in Alt+Tab and must be parked off every monitor)?

## LESSONS PROPOSED
- CTk 6.0.0 scroll: `_set_scroll_increments` pins `yscrollincrement=1` and `_mouse_wheel_all` uses `-int(delta/6)` → 20 px per notch; a 1606 px list needs 50 notches. Scroll cost is per pixel (~0.16 ms/px), so a bigger step costs nothing extra in total.
- Re-mapping a deiconified CTk window costs ~0.6 ms per Tk window (791 `<Map>` events, 464 ms median) and CTk labels 3.3–4.4 ms vs 1.2–1.6 ms for plain Tk labels in a synthetic bench: never rebuild the window, count widget *windows*.
- `ctk.set_appearance_mode` withdraws + re-deiconifies the ROOT (`ctk_tk.py:284/319`): a theme switch = 561 ms with it, 187 ms with `CTk._deactivate_windows_window_header_manipulation = True`.
- `controller.apply_settings` restarts the listener for ANY save, including a theme-only one (factory +1, 307 ms with an instant fake).
- Measuring scroll: a direct `canvas.yview("scroll", n, "units")` from Python was a NO-OP in every probe on an unmapped/re-mapped canvas; the wheel `event_generate("<MouseWheel>", delta=-120, when="now")` path works — measure through the event, not the canvas call.
- `tests/test_window.py:483` calls `window.show()` → the shared root is mapped visibly for that test (the pre-existing L27 exception the new mapping rule must fix).

## Item

ITEM: v3-01 Window responsiveness — smooth scrolling in the tabs; opening from the tray without white flashes and faster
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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-01-window-responsiveness/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
