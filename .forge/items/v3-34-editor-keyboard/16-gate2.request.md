# Gate 2 request — item v3-34-editor-keyboard (2026-12-12T11:52:54.993Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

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

## Input 2

### Audit verdict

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

## Input 3

### Builder

last line: DONE 6f792db

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 878181 ms)

## Item

ITEM: v3-34-editor-keyboard — the command editor shows phrase + action first with the rest under "More options", every control has a visible keyboard focus ring, and the window has Esc/Enter/Ctrl+N/Ctrl+1-3 (Impeccable F4, F5, F23)
TIER: 2
KIND: code
risk: high
GATE-EFFORT: high
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine; F4 "More options" confirmed with "Everything"; mockup design/ui-v3-refine.html scene 4 "Add command editor")
SYMPTOM (Impeccable critique 2026-12-12):
F4 (P1) The inline editor (window.py ~2226-2563) shows ~14 controls at once: phrase, action type, hotkey recorder + Clear
   + "Type it instead", confidence slider, cooldown stepper, only-in apps + "Pick running app", aliases, silence re-fire
   checkbox + delay, Cancel, Save. A first command needs only a phrase and an action.
F5 (P1) No visible focus ring on any CTk control (header switch, tab rail, card buttons/switches, editor fields); the
   hotkey recorders (editor and Settings › Pause hotkey) are CTkFrames bound only to <Button-1>, so Tab cannot reach or
   arm them.
F23 (P2) The window has no keyboard accelerators: no Esc to cancel the editor, no Enter to save, no Ctrl+N to add, no
   Ctrl+1/2/3 to switch tabs.
EXPECTED (match the mockup):
1. Editor order: Phrase (with its help/validation line) -> Action (type selector + its input: recorder / media / text /
   app + Browse / URL, with "Type it instead" for hotkeys) -> a "More options" disclosure button (chevron, ACCENT_TEXT)
   with a one-line summary of the hidden values when closed ("· fires at 90%+ · 3 s cooldown · any app") -> the hidden
   section: confidence, cooldown, only-in apps + "Pick running app", aliases, repeat-after-silence + delay ->
   right-aligned Cancel / Save.
2. "More options" starts OPEN when any hidden field differs from its default or has a validation error; otherwise
   CLOSED. Opening/closing never loses typed values, validation or the Save enabled state; a field error inside the
   hidden section opens it. Show/hide with grid()/grid_remove() (L64 pattern).
3. Focus: every focusable control (header switch, tab rail segments, card buttons and switches, editor fields and
   buttons, Settings controls) shows a visible 2 px ACCENT focus indicator on keyboard focus and removes it on focus out.
   The editor recorder and the Settings pause recorder get takefocus=1; Space or Enter on a focused recorder arms it
   exactly like a click (same code path, same Alt/F10 focus guard). Tab order follows the visual order.
4. Window keys (bound on the root, active only while the window is visible): Esc cancels an open editor (and disarms a
   recorder first if one is armed); Enter in an editor text entry = Save when Save is enabled (never while a recorder is
   armed — the key belongs to the recording); Ctrl+N opens a new command editor on the Commands tab; Ctrl+1/2/3 switch to
   Activity/Commands/Settings. None of these fire while a hotkey recorder is armed (it must record Ctrl+N etc. as a
   hotkey).
5. No global keyboard hook (CLAUDE.md, anti-cheat): only Tk bindings on the window. The global pause hotkey
   (RegisterHotKey) is unchanged.
GUARDS: no change to icons.py, the header mark frames or the V -> bars animation (user I66); v3-31..v3-33 behaviour,
  tokens and layout unchanged; the hotkey recorder's VK/modifier logic (v3-17) unchanged except the added keyboard
  arming; recognition logic frozen; the Tk thread never waits.
SCOPE: window.py, widgets.py, tests/test_v36_editor_keyboard.py (new). Existing tests only where they pin the old editor
  order or visibility. Do NOT touch icons.py, listener.py, controller.py, settings.py, global_hotkey.py, ui_theme.py token
  values, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-34-editor-keyboard/16-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 16)
