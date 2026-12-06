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
