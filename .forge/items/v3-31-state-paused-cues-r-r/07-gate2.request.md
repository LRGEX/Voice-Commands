# Gate 2 request — item v3-31-state-paused-cues-r-r (2026-12-12T03:53:53.793Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Audit — item v3-31-state-paused-cues-r-r (HEAD `2068108`, base `a964049`)

### Q1 — does it fix the item completely? **PASS** (all 8 findings, at file:line)

- **F1** (root cause: only `_render()` syncs the tab label; a lazy load never notified): fixed on both paths — `start()` loads the file before the first drain and marks dirty (`window.py:772-790`, `_dirty` at :786), and the tab-change path syncs immediately + marks dirty (`window.py:1712-1724`, called from both branches of `_on_tab_changed` at :1701/:1708). `_render` still owns the repaint (`window.py:3902-3913`). Grep over `ensure_settings_ready` / `ensure_editor_ready` callers: `start()` and `_on_tab_changed` are the only Tk-thread loaders — no sibling path left unfixed.
- **F2**: same fix; `_render` → `_render_mic_card` (`window.py:4678-4684`) → `_mic_label` (`:4144-4158`) reads the loaded settings; the mic name painted from the first dirty render.
- **F3**: paused copy `LAST_PAUSED` (`window.py:4565-4578` + `:4597-4603`), button built with `command=self._on_switch` (`window.py:1061-1076`) — the identical path the header switch uses (`window.py:988-995`, `_on_switch` `:4967-4976` → `controller.toggle()`), visibility/guard synced on every `_render_status` (`_render_last_start`, `:4079-4091`): shown only `last_trigger is None and not listening`, disabled exactly on `STATE_ERROR`.
- **F21**: `_last_empty_text` (`window.py:4597-4627`) — 3 ENABLED phrases (`enabled` filter, tested with a disabled decoy), `“a”, “b” or “c”…` for >3, `“… or …”.` otherwise, old `LAST_EMPTY` only when nothing is enabled.
- **F9**: meter builds with the track colour (`window.py:1147-1166`) and `_render_meter` keys the colour on `_listening` (`window.py:4736-4755`), with `(None, _listening)` joining the cache key so a pause/start always repaints; listening behaviour unchanged (level-not-None branch untouched).
- **F10**: help label kept (`window.py:1324-1332`), `_render_mic_help` (`:1817-1830`) called from `_render_settings`, which `_render` runs on every dirty render.
- **F35**: `flash_index=self.editing_index` only from `form_save_clicked` (`window.py:3239-3240`; Add passes `None`), threaded through `_start_apply` (`:3748-3760`) and applied only on success (`:3820`), restore via `after(1500)` (`_flash_card`/`_end_flash` `:3824-3865`) with a WARN-outline guard and a destroyed-card check. `_finish_apply` clears `_editor_key` so the next drain rebuilds/keeps consistently — the flashed card survives (keyed `_render_editor`, `window.py:1980-1988`).
- **F36**: paused subtitle `"Paused · <n> command(s) · <mic>"` (`window.py:4124-4140`), same `_mic_label` source as the listening branch; matches `design/ui-v3-refine.html:244`.

### Tests I ran (read-only; temp worktree removed, `git worktree list` clean)

- `py -3 -m pytest -q tests/test_v36_state_cues.py` → **9 passed** (18.4 s).
- `py -3 -m pytest -q` (full TEST-CMD) → **613 passed, 2 skipped**, 0 failed (806 s).
- Fail-before (from `04-failbefore.result.md`): `-k F1_REG` before exit 1 `Commands (0)` vs `Commands (2)` → after exit 0. I re-ran the whole new file on my own worktree at `a964049` (`--tb=line`): **9 failed**, and each fails on the defect's own pre-existing observable, not on a new attribute — L115 F1_REG `Commands (0)`; L137 lazy-load `Commands (0)`; L156 F2 `'Windows default' == 'HyperX QuadCast S'`; L175 F3 old `LAST_EMPTY` vs paused copy; L213 F21 old invite text; L234 F9 `progress_color` OK (`'#35c97a'`); L261 F10 old help; L296 F35 `border_width 0 == 1`; L321 F36 old subtitle. No fixture/load error, no vacuous pass.

**Test-quality note**: no fakes (real `StatusWindow` on `shared_root`, real `AppController`, injected Vosk model + listener seams), level B throughout, no level-C file. `NEW-TESTS-CMD` (`tests/test_v36_state_cues.py`) covers every new test; the three edited files add no new tests. Nit: the F9 case pokes `window._listening` directly (:229) instead of driving a start — the decisive assertion (initial track colour) needs no poke, so this is cosmetic; and the F3 test never pins the two extra guards (button hidden when a `last_trigger` exists, disabled on `STATE_ERROR`) though the code implements both.

### Q2 — findings by severity

**blocker/major: none.**

- **minor** — `HEADER_PAUSED_HINT` (`window.py:236`) is now unreferenced by product code (only `tests/test_ui_shell.py:61` lists it). Dead constant left behind.
- **minor** — `_render_mic_help(snapshot["listening"])` (`window.py:1817`) keys on the controller flag, while the meter and empty card key on `self._listening` (`state == STATE_LISTENING`). In the transient error event (`controller.py:1552-1554` sets `state=STATE_ERROR` before `_stop_locked` clears `listening`, `:490`) the help can say "Speak to test." while the meter has already drawn off. `_render_settings` runs after `_render_status`, so `self._listening` is already correct at that point.
- **minor** — side effect moved into the startup path: `start()` → `ensure_settings_ready()` → `_apply_hotkey` (`controller.py:887`, `:771-812`), whose `hotkey.start()` has a bounded `START_TIMEOUT = 2.0 s` wait (`global_hotkey.py:47`, `:241`) on the Tk thread, and a saved pause hotkey is now armed from launch instead of at the first Settings/Commands open. Same call was already reachable from the Tk thread pre-fix (Settings/Commands tab), so this is a relocation, not a new wait mechanism — worth one line in the item, not a rejection.
- **minor** — stale docstring: `tests/test_commands_editor.py:729` still says "Only the first Commands selection loads settings.json (and the model)" and was left untouched; the pinned behaviour (a *build* reads nothing) is still true.

Scope check: diff touches only `window.py` + 3 test files (+ new file) — `git diff --stat a964049..2068108` = 5 files, 535 insertions. No `icons.py`/mark-animation/listener/settings/actions/updater/installer/`.forge` edits; `tests/test_app.py` edit is the Gate-1-named `settings_path` line. The one non-item commit ("refactor: one snapshot per `_render_settings` pass") is a 2-line no-semantics change inside the touched function.

## LESSONS PROPOSED
- An item that asks for "true from the first paint" should name the accessor's side effects: `ensure_settings_ready()` also applies the hotkey, so loading at `start()` registers a global hotkey before the first paint (window.py:784-786 → controller.py:887 → global_hotkey.py:241).
- A `<n> commands · <mic>` header that now depends on the loaded settings makes every test that builds a bare window fake an unloaded state; say so in the item (tests/test_ui_shell.py:130 had to call `ensure_settings_ready()`).

VERDICT: ACCEPT

## Input 2

### Builder

last line: DONE 2068108

## Input 3

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 766000 ms)

## Item

ITEM: v3-31-state-paused-cues-r-r (re-run of v3-31-state-paused-cues-r) — v3-31-state-paused-cues-r (re-run of v3-31-state-paused-cues) — v3-31-state-paused-cues — the window shows the true state from its first paint, and a paused app says it is paused (Impeccable F1, F2, F3, F9, F10, F21, F35, F36)
TIER: 1
ARCHITECT NOTE: v3-31 and v3-31-r escalated on Architect item errors (TEST-CMD narrower than the packet's window test radius, Gate 1 rejected twice each). Measured 2026-12-12: 41 of 49 test files touch the window, so for window.py items the honest radius is the FULL suite: TEST-CMD is the whole suite. Gate 1 round-1 design note stays binding: a deferred-only repaint does NOT satisfy first-paint F1/F2/F36 on a paused start.
KIND: code
USER-SPEC: user "approved" 2026-12-12, ledger I66 (v3.6 refine, all critique findings; mockup design/ui-v3-refine.html scene 1 "Paused start" + scene 2)
SYMPTOM (Impeccable critique 2026-12-12, F1 verified by the Architect at file:line):
F1 (P1) A paused start shows the tab "Commands (0)" above 2 command cards. `controller.ensure_editor_ready()` /
   `ensure_settings_ready()` load settings.json lazily and never notify; `_on_tab_changed` (window.py:1646) calls
   `_paint_editor()` (window.py ~1700), which never calls `_sync_commands_tab()`; only `_render()` (window.py:3782) does,
   and `drain()` renders only on `work or self._dirty`.
F2 (P1) Same cause: Activity › Microphone shows "Windows default" while Settings shows the saved device (HyperX).
F3 (P1) While NOT listening, Activity › Last trigger still says "Say one of your commands. It shows here." (LAST_EMPTY).
F9 (P2) Activity and Settings meters draw a green dot at 0 when off (`bar.set(0)` with progress_color OK).
F10 (P2) Settings › Microphone help says "Speak to test. The bar should move" while paused (the bar cannot move).
F21 (P2) The listening empty state does not name the phrases to say.
F35 (P3) Saving an edited command closes the form silently.
F36 (P3) The paused subtitle drops the "N commands · mic" context the listening subtitle has.
EXPECTED (match the mockup's copy and states):
1. From the FIRST paint of every tab (paused or listening start), the Commands tab label count and the Activity mic name
   equal the loaded settings (F1, F2). A lazy settings load must leave the window consistent (e.g. mark dirty / repaint
   the tab label and mic name), never wait on the Tk thread.
2. Not listening: Last trigger empty text = "Paused. Your commands do nothing until you turn on Listening." plus a
   primary "Start listening" button that does exactly what the header switch does (same path, same guards) (F3).
   Listening with no trigger yet: 'Say "<p1>" or "<p2>". The result shows here.' naming up to 3 ENABLED phrases, then
   "…" (F21). An existing last trigger is shown as today.
3. A meter that is off shows no coloured fill (track colour only); while listening it behaves exactly as today (F9).
4. Settings › Microphone help when not listening: "Turn on Listening to test the microphone."; when listening keep the
   current help text (F10).
5. After Save of an EDITED command, that command's card border shows ACCENT for ~1.5 s (`after()`), then returns (F35).
6. Paused subtitle: "Paused · <n> commands · <mic name>" in the same shape as the listening subtitle (F36).
GUARDS: no change to icons.py, the header mark frames or the V -> bars morph/bounce code (user I66); recognition logic
  frozen; the Tk thread never waits; existing behaviour outside these points unchanged.
SCOPE: window.py, controller.py (only a notify/dirty hook for the lazy load, if needed), tests/test_v36_state_cues.py (new), tests/test_app.py (the 1-line `settings_path` fixture edit the v3-31 Gate 1 named).
  Existing tests only where an assertion pins the old copy. Do NOT touch listener.py, settings.py, icons.py, actions.py,
  updater.py, installer/, CLAUDE.md, or .forge/**.
TEST-CMD: py -3 -m pytest -q

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues, escalated — gate1 rejected twice (last: TEST-CMD in item.md still misses 7 files from the packet's test radius (`tests/test_window.py`, `tests/test_window_responsiveness.py`, `tests/test_mic_picker.py`, `tests/test_app_filter_ui.py`, `tests/test_app.py`, `tests/test_lock.py`, `tests/test_quit.py`), and `SCOPE` does not yet include the 1-line `settings_path` fixture edit in `tests/test_app.py`.) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

RE-RUN (created by `run.ts rerun`): re-run of v3-31-state-paused-cues-r, escalated — gate1 rejected twice (last: TEST-CMD in item.md misses 4 window test files from the packet's test radius (`tests/test_actions_ui.py`, `tests/test_pause_hotkey_ui.py`, `tests/test_window_polish.py`, `tests/test_window_switch_ring.py`).) [decision 04]
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-31-state-paused-cues-r/04-gate1.decision.md
The builder may reuse the record code; the auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-31-state-paused-cues-r-r/07-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 07)
