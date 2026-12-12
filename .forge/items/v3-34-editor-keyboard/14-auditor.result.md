## Q1 — Does the change fix the item completely? **PASS**

**Round-2 root cause (the collapse bug) — verified from code, not the commit message.** `more_open` is written in exactly four places: `window.py:2917` (`_toggle_more_options`), `3307` (a hidden-field error *opens*), `3364` (`_open_form`), `3373` (`_close_form`). Only `_toggle_more_options` can hide the section while its widgets are still alive, so the new guard covers every path that shares the faulty logic: `_focus_is_inside_more` (`window.py:2886-2901`) + `_focus_more_options_button` (`2903-2913`) run before `_paint_more_options` (`2924`), i.e. focus moves onto a *visible* widget and the hidden field's ring is restored by the ordinary `<FocusOut>` path. `close()`/`_close_form` destroy the card, so Tk itself takes the focus off the destroyed widget there.

**Fail-before (12-failbefore.result.md, read, not re-run):** at `6ea147a` the REG test fails on the real pre-fix behaviour — `focus_get()` is still `…!ctkentry.!entry` after the collapse, message “the collapsed section kept the keyboard focus in a hidden field”; at `6f792db` it passes. Not a tautology, not a mock of the code under test. NEW-TESTS run at `6ea147a`: 11 passed / 1 failed — the three added tests are guard pins for behaviour built in round 1 (the tab-rail, pause-recorder-Esc and idle-Ctrl-chord routes), which is what Gate 1 asked for.

**Test commands I ran** (module first, so the new shared-root borrow/restore is exercised across modules):
- `py -3 -m pytest -q tests/test_v36_editor_keyboard.py tests/test_suite_hygiene.py tests/test_window_switch_ring.py tests/test_v36_layout.py tests/test_commands_editor.py` → **39 passed**, 129.84 s (12 in the new module).
- Temp worktree at `6f792db`: module + my own probe → module **12 passed**; the probe measured what the module leaves on the session root: no `<Escape>`/`<Control-n>`/`<Control-…digits>`/`<FocusOut>` binding, no children, no `after` job, root withdrawn (only CTk's own `<FocusIn>` handler remains — grep confirms CTk installs it, so it is not a leak). Worktree removed, `prune` done.
- I did not re-run the full suite (RL8); the prior full-suite evidence (636 passed / 2 skipped) plus my 39-test cross-module session is what I judged.

**Test quality:** level B (real `StatusWindow`, real Tk key/focus events, real `tk_focusNext`), no E2E claim, no level-C. The only fakes are the hotkey-registration and listener/model seams; `FakeHotkey` validates the one contract it models (it records the hotkey and reports start/stop), it is not an accept-anything stub. Scope is clean: `git diff --stat df59e2c..6f792db` = `window.py`, `widgets.py`, the new test only; `icons.py`, `ui_theme.py`, `listener.py`, `controller.py`, `settings.py`, `global_hotkey.py`, `CLAUDE.md`, `.forge/**` untouched; no global hook added (only `root.bind`).

## Q2 — findings by severity

No blocker, no major.

- **minor (new, round 2): the shared-root restore does not restore `overrideredirect`.** `tests/test_v36_editor_keyboard.py:87` saves `shared_root.overrideredirect()`, which returns **`None`** on this Tk, and `:95` calls `overrideredirect(saved[1])` — `overrideredirect(None)` is a *query*, not a setter, so the root stays `overrideredirect(True)` for the rest of the session (measured: my probe printed `overrideredirect() == True`, a fresh `CTk()` prints `None`; isolated check: saved `None` → set True → “restore” `None` → still True). The fixture's own docstring claims it gives every changed attribute back. No test currently depends on the flag (my cross-module run after this module passed; the three recorder modules use their own roots), so the impact is latent, not behavioural. Fix: `overrideredirect(bool(saved[1]))`.
- **minor (new, round 2): an instance monkeypatch survives the whole module.** `tests/test_v36_editor_keyboard.py:717` and `:863` set `window._read_modifiers = lambda: ()` and never restore it; with the module-scoped window the patch is live for every later test (`:877` etc.). Outcomes happen to be identical (a test host holds no modifiers), but a later test can now depend on the seam silently.
- **minor (carried from round 1): the ring move is inferred, not pinned.** The collapse block asserts the focus *destination* (`:433-441`) but never that the disclosure now carries the 2 px ACCENT ring — the commit message claims “the ring moves with it”; only the hidden field's restored baseline is asserted.
- **minor: `test_V336_more_options_survives_a_tab_switch` overstates what it covers.** A tab switch does not rebuild the card: `_render_editor` returns early when `_editor_key` is unchanged (`window.py:2108-2112`), so the test adds the tab-rail/`_update_form` route (real and useful) but not “the route that repaints the editor”, which is the rebuild the other test already pins.
- **minor (carried):** only `phrase_entry` is exercised for Enter-to-Save although ten entries and `<KP_Enter>` are bound (`window.py:3878-3882`), and Ctrl+1/2/3 are never pressed while focus sits in an entry (Tk's bindtag order makes it work; unpinned).

Observation, not about this diff: `git worktree list` also shows a leftover `…/Temp/v336probe-wt` at `6f792db` that is not mine (another role's temp worktree); I left it alone.

## LESSONS PROPOSED
- `Tk` `overrideredirect()` returns `None` when unset and `overrideredirect(None)` is a QUERY, so “save and restore” must cast: `overrideredirect(bool(saved))`; a plain `overrideredirect(saved)` leaves a mapped-root test module's flag on the shared root for the session (v3-34 r2, `tests/test_v36_editor_keyboard.py:87/95`, measured).
- A module-scoped test window turns every instance monkeypatch into module-wide state: restore seams (`_read_modifiers`) in a `try/finally` or the window fixture, or the next test grades the patch (v3-34 r2, `tests/test_v36_editor_keyboard.py:717/863`).

VERDICT: ACCEPT
