## Q1 — Does it fix the item completely? **PASS**

**F4 (More options)** — pre-fix root cause confirmed independently: `git show df59e2c:window.py | grep -c "more_options\|takefocus\|FocusRings"` → **0**; the editor card gridded all advanced rows flat (old rows 11–31) and the summary/error logic did not exist. Now: phrase/action first, disclosure at `window.py:2621-2636`, hidden container `2638-2765`, right-aligned Cancel/Save `2767-2773`. Closed/open is the window's `more_open` (not reset in `_render_editor`: only `more_frame`/`more_options_button`/summary references are nulled, `window.py:2116-2121`), computed in `_open_form` (`3354-3361`) and reset in `_close_form`; `_hidden_fields_changed` (`2831-2849`) reads the form vars (not label text, per gate note 3), the summary text is exact, and a hidden-field error opens the section in `_update_form` (`3303-3310`). `_paint_more_options` uses `grid()/grid_remove()` (`2865-2884`). Collapsed-under-focus hands the keyboard to the disclosure (`2886-2923`), so no keystroke lands in a hidden field.

**F5 (ring + reachability)** — `widgets.FocusRings` (`widgets.py:564-693`) is one root `<FocusIn>/<FocusOut>` dispatcher, registers `takefocus=1` on the real inner widget (`focus_target`, `585-611`), paints 2 px ACCENT and restores the exact baseline; rebuilt tab segments re-register through `SelectedTextSegmented._create_button` (`widgets.py:424-430`). Registered at build and on every rebuild (`window.py:1011, 1901, 2173, 2812, 4181, 4904`), plus explicit carriers for option menus (`3731-3743`, `1390-1403`, `2468-2472`, `2543-2548`). Both recorders get `takefocus=1` and Space/Enter arming on the frame's own tag, same `start_recording` path, `break` only when idle (`3745-3784`; `1531-1536`, `2802-2809`).

**F23 (keys)** — root bindings `3786-3843` for Esc / Ctrl+n+N / Ctrl+1-3, handlers gated on `_visible and not _closed and not recording/pause_recording` (`3786-3790`), Enter→Save on all 10 entries (`2804-2809`, `3872-3885`), accelerators unbound while a recorder is armed (`3592`, `3927`) and restored on disarm (`3607-3608`, `3942`). Unbound in `close()` (`968-970`) **and** from `body.<Destroy>` via the tkinter base (`781-784`, `3820-3835`), plus `FocusRings.unbind()` — no shared-root leak.

Guards: only `window.py`, `widgets.py`, the new test file changed (`git diff --stat df59e2c 6f792db`); `icons.py`, `ui_theme` tokens, recorder VK logic, listener/controller/settings/global_hotkey untouched; no global hook added.

## Tests I ran
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py` → **12 passed** (37.7 s)
- `py -3 -m pytest -q` (full suite, L71 radius) → **636 passed, 2 skipped**, exit 0 (876.95 s)
- `py -3 -m pytest -q tests/test_window_switch_ring.py tests/test_v36_layout.py` → **10 passed**

Fail-before (12, read only): at `6ea147a` the REG test fails on the *actual* pre-fix behaviour (focus stays on `cooldown_entry._entry` after collapse; message `the collapsed section kept the keyboard focus in a hidden field`), passes at `6f792db`; NEW-TESTS run at `6ea147a` shows the other 11 passing (the r2 additions are guard/coverage tests for behaviour already in the base round). The main round's fail-before (06) shows all 9 original tests failing at `df59e2c` (first: "the More options disclosure is not built yet"). Not a tautology, not a mock of the thing under test.

**Test-quality note:** Level B (real `StatusWindow`, real Tk key/focus events, real `tk_focusNext` chain, injected model/listener seams); no level-C test, no E2E claim. The only fake is the OS hotkey-registration seam, which does not model the code under test. `test hygiene` section not applicable. I independently reproduced that a root `<Control-Key-3>`/`<Escape>` still fires while focus sits in a widget with a `<KeyPress>` binding (temp probe), so the accelerator premise is sound.

## Q2 — findings by severity
No blocker, no major.

- **minor (coverage):** only `phrase_entry` + `<Return>` is exercised for “Enter saves”; the other nine entries and `<KP_Enter>` are bound (`window.py:2804-2809`) but unpinned, so a regression on one entry would slip through.
- **minor (coverage):** Tab-order pin asserts relative order of a subset only; the hidden fields' position relative to More/Cancel/Save is not pinned, only membership.
- **minor:** `FocusRings._targets` never drops destroyed registrations (`widgets.py:606-625`); identity check keeps behaviour correct, entries are bounded by Tk path reuse — no leak of consequence.
- **minor:** carrier frames keep a permanent 2 px SURFACE border, so the three option menus are 4 px narrower inside the same grid cell (`window.py:3731-3743`); every layout pin (v3-33/v3-36) still passes, so this is a sub-pixel-class visual delta, not a pin violation.
- **minor:** `takefocus=1` is set regardless of state, so Tab can land on a disabled button (e.g. Add while the editor is open) where Enter/Space does nothing.

## LESSONS PROPOSED
- `grid_remove()` leaves Tk's focus on the hidden child (measured): a collapsing section must hand focus to its disclosure, else keystrokes go to an invisible field (v3-34 r2, `window.py:2912-2923`).
- CTkOptionMenu/CTkSegmentedButton reject `border_color`; a focus ring needs a carrier frame whose permanent 2 px border is baseline-coloured so focusing never shifts layout (`window.py:3731`, `widgets.py:564-611`).

VERDICT: ACCEPT
