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
