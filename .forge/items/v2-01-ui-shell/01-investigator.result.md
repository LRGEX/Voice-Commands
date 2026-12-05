ITEM / TIER
v2-01 UI shell — Tier 2, KIND code, risk high. No defect to find; the packet is the measured ground rules the Builder would otherwise burn runs on.

SYMPTOM
Not a defect ("not reproduced: nothing to reproduce"). Current state, measured at HEAD cc6752e:
`grep -n set_appearance_mode window.py` → `166: ctk.set_appearance_mode("dark")`; `271: self.tabs = ctk.CTkTabview(self.root, command=self._on_tab_changed)` (271-274: tabs "Status"/"Commands"); `tray.py:63 def icon_image(colour)` = plain ellipse; `tray.py:70 IMAGES = {state: icon_image(colour) …}`.

ROOT CAUSE (the gap: no tokens/theme/logo/header; plus 7 measured traps)
All MEASURED in installed customtkinter 6.0.0 / pillow 12.3.0 with a withdrawn probe root in %TEMP%:
1. Window icon: `CTk.__init__` schedules `after(200, _windows_set_titlebar_icon)` (ctk_tk.py:74) which sets CustomTkinter's own .ico unless `_iconbitmap_method_called` (ctk_tk.py:62, 240-247). Probe: after `iconphoto(...)` the flag stays **False** (so the 200 ms job overwrites it); after `iconbitmap(path)` it is **True**. ⇒ set the window icon with `root.iconbitmap(<generated .ico>)`, never iconphoto.
2. PIL drops the 256 px ICO entry when the source image is smaller than 256: a 64 px source saved with `sizes=[16…256]` reads back **5** sizes; a 256 px source reads back **6** (dir entries 6, 5 010 B, 46.5 ms). ⇒ draw the .ico from `logo(256, …)`.
3. Theme: `set_appearance_mode` on a WITHDRAWN root keeps it withdrawn (`state()=="withdrawn"`, `winfo_viewable()==0`) and tuple colours repaint live (label fg `#eeeeee`→`#111111`→back). But `CTk._set_appearance_mode` → `_windows_set_titlebar_color` (ctk_tk.py:333-338) withdraws + restores the saved state (ctk_tk.py:319-327): HYPOTHESIS (source only, never shown on screen) that a VISIBLE window flickers on a live theme change. `get_appearance_mode()` returns only "Light"/"Dark" — "system" is not representable (customtkinter/__init__.py:60-65), so the setting must be stored separately.
4. A CTk root ALWAYS has a pending timer: `after info` shows `('…update','timer')`, the AppearanceModeTracker 30 ms loop (appearance_mode_tracker.py:11, 35, 92). ⇒ the item's "no after job pending" is unachievable; assert the breathe job's own id (probe: `after_cancel(id)` removes it from `after info`).
5. Existing window tests never pump Tk — they call `window.drain()` directly (tests/test_window.py:321 etc.; `wait_until` only sleeps). An `after`-driven breathe therefore never ticks in tests: the tick must be a plain method the test calls, re-arming at ≥100 ms.
6. `CTkSegmentedButton`: `set(v)` does NOT run `command` (probe: `calls==[]`; source :378-400 only with `from_button_callback`); a test "click" is `set(v, from_button_callback=True)`. `get()` is `""` before the first `set`. `configure(values=[…])` keeps `_current_value` stale (probe: `get()=="Commands (2)"` after the label became "(3)") ⇒ re-`set` the selected value after changing the count label.
7. `CTkSwitch.toggle()` on a disabled switch does nothing (probe: value unchanged, command not called).

Blast radius (grep/file:line): `window.py:166` fixed dark; `:271-274` CTkTabview; `:478-497` and `:776-795` read `self.tabs.get()==COMMANDS_TAB` (the segment text now carries "(n)"); `:742-747` `_start_apply` builds `settings.Settings(...)` with 4 kwargs ⇒ a `theme` field would be RESET on every command Save; `:939-...` `_render_status`; `tray.py:53-70` read by `self_test.py:116-118` and `tests/test_tray.py:15`; `settings.py:200-215` load / `:242-247` `_as_dict`; `tests/test_packaging.py:19-24` — `LOCAL_MODULES` must gain `icons`/`ui_theme` or `imported == set(RUNTIME_PACKAGES)` FAILS; `self_test.py:60-64` `_check_imports` names; `tests/test_tray.py:27-40` samples the CENTRE pixel — with the logo the centre is the dark pill in all three states (probe: `(21,23,28)`), so `len(set(centres))==3` fails; the 13 `window.status_text == controller.status_text` asserts (L19) must keep a label to read.

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- `ui_theme.py`: tokens as `(light, dark)` tuples; orb tints precomputed — measured: ok/warn/bad at 16 % over win = `#1a332b/#d7f0e5`, `#383021/#f5ecdb`, `#382226/#f5dee0`; family "Segoe UI Variable Text" IS installed, keep the "Segoe UI" fallback.
- `icons.py`: `logo(size, colour)` = rounded square (radius `size*4/14`) + centre pill `#15171c` (probe: corner `(0,0,0,0)`, centre `(21,23,28,255)`, `(size//2, size//8)` = badge colour, sizes 16-256); `write_ico(path)` from a 256 px image. `tray.py`: `IMAGES = {state: icons.logo(64, token)}` + keep `ICON_SIZE`/`COLOURS`/`icon_image` names or update `self_test.py:116` and `tests/test_tray.py:15`.
- `window.py`: header frame (orb 42 px CTkFrame + 14 px core, title/subtitle, master `listening_switch` moved there — keep `_on_switch` → TOGGLE_THREAD), `body` frame + 3 frames swapped by `CTkSegmentedButton` with a separate `self.current_tab` used by `check_model`/`_on_tab_changed` (never `self.tabs.get()`), footer; keep `show_commands_tab()` body unchanged (20 test call sites + 13 `mic_menu` uses rely on it), keep `status_label` + `notice_label`/`recent_frame` inside the Activity frame, keep `DOT_COLOURS` names remapped to the tokens; `root.iconbitmap(icons.write_ico(tempfile…))`; `theme` applied BEFORE `CTk()` and persisted through `_start_apply` (add `theme=state["theme"]`).
- `settings.py`: `theme: str = "dark"` as the LAST field; load: missing key → "dark" with no error, invalid → default + one error, file never rewritten; `_as_dict` writes it. `editor_state()` gains `"theme"`.
- `build_exe.py`: generate the 256 px ico into the work folder, `--icon <that path>`.

REGRESSION: `test_ui_shell.py::test_the_header_shows_the_state_and_the_switch_follows_it` — file `tests/test_ui_shell.py`, command `py -3 -m pytest -q tests/test_ui_shell.py -k header`. Fail-before: import `icons`/`ui_theme` only via `app_helpers.tray_module(...)` and guard window attributes with `pytest.fail("… not built yet", pytrace=False)` (L18 — never `import ui_theme` at module level, no load-error words); theme asserts as `getattr(config, "theme", None) == "dark"` booleans (a `Settings(theme=…)` call would TypeError pre-fix, not assert).
Must stay green: full suite (`py -3 -m pytest -q`), i.e. test_window, test_commands_editor, test_mic_picker, test_tray, test_settings, test_packaging, test_self_test, test_installer.

ALTERNATIVES CONSIDERED
- `iconphoto` + `ImageTk.PhotoImage` instead of a generated .ico: rejected, measured — it does not set `_iconbitmap_method_called`, so CTk's 200 ms job replaces it.
- Committing `assets/logo.ico` and bundling it with `--add-data`: rejected; PyInstaller 6 puts it in `_internal/` (L40), so window.py would need a `sys._MEIPASS` branch; generating it at runtime (46.5 ms, 5 KB) removes that.

RISK / BLAST RADIUS
The three frames move every widget; keep the attribute names (`listening_switch`, `status_label`, `notice_label`, `recent_frame`, `command_labels`, `editor_*`, `mic_menu`, `autostart_switch`) or ~40 asserts break. Theme through `_start_apply` stops+starts the listener (controller.py:500-504) — a ~0.1-2 s listening gap for a colour change. Must NOT change: `status_text` vs controller agreement (L19), the tray's five menu items/tooltip cap (L16), recognition, `settings.save` atomicity, one shared Model. Window size 480×660 / min 440×560 breaks no test (no geometry assert).

QUESTION FOR ARCHITECT
The design disables the master switch on error, but today that switch IS the retry path (`toggle()` → `start_listener`, controller.py:340-350) and v2-02's "Try again" banner does not exist yet — only the tray's Listening can recover during v2-01. Disable it now as designed, or keep it enabled until v2-02?

## LESSONS PROPOSED
- CTk 6.0.0: `iconphoto` is silently replaced by the after(200) titlebar-icon job; only `iconbitmap` sets `_iconbitmap_method_called` (ctk_tk.py:74, 236-247). Measured.
- A CTk root never has zero pending `after` jobs (AppearanceModeTracker's 30 ms loop, appearance_mode_tracker.py:11/35/92); pin animation jobs by their id, never by "after info is empty".
- PIL's ICO writer drops any `sizes` entry larger than the source image (64 px source → 5 sizes; 256 px source → 6). Measured.
- `CTkSegmentedButton.set()` does not run `command` and `configure(values=…)` leaves `_current_value` stale; "click" = `set(v, from_button_callback=True)`, and re-`set` after re-labelling. Measured.
