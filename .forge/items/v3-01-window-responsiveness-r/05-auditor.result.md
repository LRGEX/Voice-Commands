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
