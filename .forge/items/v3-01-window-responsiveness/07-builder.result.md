## Builder report — v3-01 correction (round 2)

**What changed**
- `window.py` — `show()` now takes the transparent→deiconify→paint→opaque path for **withdrawn *and* iconic** windows (a visible/zoomed window is only lifted, no blink); the CTk no-withdraw flag is pinned on `type(self.root)` as well as before root creation (the test harness replaces `ctk.CTk` with a factory, so the module-level pin alone never reached the real class); the root's `_windows_set_titlebar_color` is routed to `_set_titlebar_colour` so a live OS dark/light change in “system” mode still recolours the titlebar, and that method now reads CTk's capitalised `"Dark"/"Light"` argument.
- `widgets.py` — `ScrollFrame` accumulates sub-notch wheel deltas (per direction) and still steps 48 px per notch; all three tabs stay on it.
- `tests/test_window_responsiveness.py` — titlebar pin rewritten at the Tk layer (`tkinter.Wm.withdraw/deiconify`, which `super().withdraw()`/`self.deiconify()` do reach); new pins: iconic restore, visible-path lift-only, all three tabs, 120×1-delta accumulation, live system titlebar; token test now measures the real switches; one test only carries the `REGRESSION` label.
- `tests/test_window.py` — the close test saves/restores the shared root's alpha and geometry.
- Open speed is **not** claimed faster: the flash is gone by construction; the paint cost is unchanged (~0.46 s, investigator).

**Test radius**
- `py -3 -m pytest -q -rf` → **301 passed, 2 skipped** (3:16), no failing tests.
- `py -3 -m pytest -q -rf tests/test_window_responsiveness.py` → 14 passed.
- Pre-fix `8f1f20e` + current tests, `-k V3_01_SCROLL_REG` → fails: “one notch moved 20.0 px of content”.
- Broken HEAD `d59287c` + current tests → iconic, no-withdraw and small-delta pins fail (titlebar: `['withdraw','withdraw','withdraw']`; small delta 0 px); visible-path passes by design.
- `4041e7e` + new system-titlebar pin → fails (titlebar stayed 1 on “Light”).
- `py -3 build_exe.py` → 177 MB; `VoiceCommands.exe --self-test --report …` → **RESULT: ok** (exit 0).

**Per audit finding**
1. major iconic — FIXED: `"iconic"` uses the deiconify branch; new test fails at `d59287c`.
2. major vacuous titlebar test — FIXED: records `tkinter.Wm.*`; it also exposed the harness-clobbered flag, now fixed; fails at `d59287c`.
3. minor visible-path untested — FIXED: asserts exactly one `lift` and no alpha write.
4. minor shared root left at alpha 0 — FIXED: save/restore in `finally`.
5. minor system-mode titlebar — FIXED: root callback routed to the DWM write; pinned and shown to fail at `4041e7e`.
6. minor handler duplication / dropped <3 / Activity-only — dropped deltas FIXED (remainder accumulator, new pin); coverage FIXED (3 tabs with filler). Duplication stays: CTk offers no extension point, and a 48 px step needs 2.4 px/unit which Tk truncates to 2 (40 px) — noted, not “fixed”.
7. minor constants-vs-constants / docstring — FIXED: tokens measured from the real switches; docstring corrected; only one REGRESSION label.
8. unproven visible titlebar repaint — remains the v3.CP eye check; DWM attribute 20 read back 1/0 for dark/light and on live “system” changes.

Switch colours: `SWITCH_OFF` `("#7c8494", "#6b7280")`, `SWITCH_ON` = `ACCENT_2` `#3a86e8`, knob `#ffffff`; `ACCENT` untouched. Ratios from the widgets: light knob/off 3.76, off/card 3.76, off/win 3.51, knob/on 3.65; dark 4.83 / 3.41 / 3.71 / 3.65.

**DOCS FOR ARCHITECT** (CLAUDE.md wording)
- “Each tab is a `ctk.CTkScrollableFrame`” → “each tab is `widgets.ScrollFrame`, a CTkScrollableFrame whose Windows wheel step is 48 px/notch and accumulates sub-notch deltas”.
- “Opening from the tray” → add “`show()` paints at `-alpha 0` when the window is withdrawn **or minimised**, then makes it opaque; an already visible window is only lifted”.
- Theme note → add “a theme save never restarts the listener (only commands/mic/model changes do), and a live OS theme change in System mode recolours the titlebar without a withdraw”.

## LESSONS PROPOSED
- `ctk.CTk` is not always a class: the tests' Tcl-retry fixture replaces it with a factory, so a module-level `ctk.CTk._flag = True` lands on the function — pin class flags on `type(root)` too. (Evidence: 3 withdraws per `apply_theme` in pytest, 0 standalone.)
- CTk's root titlebar follows a live OS change through `_set_appearance_mode` (tracker callback, ctk_tk.py:333-337): a global no-withdraw flag must keep that call path, or System mode freezes the titlebar.
- [runner] A test that patches an *instance* method cannot see a library's `super().method()` call; patch the Tk `Wm`/`Tk` class method instead.

REGRESSION: test_V3_01_SCROLL_REG_one_wheel_notch_scrolls_three_os_lines
REGRESSION-CMD: py -3 -m pytest -q -rf tests/test_window_responsiveness.py -k V3_01_SCROLL_REG
DONE 384502a
