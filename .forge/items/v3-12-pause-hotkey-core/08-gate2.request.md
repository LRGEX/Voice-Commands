# Gate 2 request — item v3-12-pause-hotkey-core (2026-12-07T15:53:43.372Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

Q1 — Claim: the change delivers the v3-12 core completely within the approved scope · **PASS**

- Root cause (verified at code, not commit message): `settings.load` builds `Settings` from a fixed field set, so `pause_hotkey` was dropped. Fixed at `settings.py:315` (load), `settings.py:144-160` (`validate_pause_hotkey`), `settings.py:368` (`_as_dict`), field at `settings.py:65`. Fail-before (`04-failbefore.result.md`) shows the regression failing at exactly that defect: `settings.load` → `asdict(config).get("pause_hotkey") is None` (tests/test_pause_hotkey.py:154), pass after — this defect, not a tautology.
- All four controller apply sites wired outside `_toggle_lock`/`_run_lock`: `controller.py:291` (start_listener), `541` (ensure_settings_ready), `574` (ensure_editor_ready), `738` (apply_settings = the save path; `save_settings` in the item maps to it — it saves then applies, `controller.py:696`). `exit()` sets `_closed` and stops the hotkey first (`controller.py:415-417`); `_start_locked` re-appends the hotkey error after its reset (`controller.py:319-322`).
- Siblings sharing the logic: `editor_state()` (`controller.py:590-607`) and `snapshot()` (`controller.py:939-946`) both expose it; L63's three lists joined (`self_test.py:64`, `tests/test_packaging.py:21,24`). One sibling still drops the field: `window.py:2320 _start_apply` — out of scope, reported under Q2.
- Gate-1 notes all honored: joins outside the two locks; same-key no-op (`controller.py:437-441`); self-join guard in `GlobalHotkey.stop()`; PeekMessageW queue-init before `ready.set` (`global_hotkey.py` `_run`); conftest autouse guard; regression pins both directions before `exit()`.

**Test commands + results**
- `py -3 -m pytest -q tests/test_pause_hotkey.py -rf` → **36 passed**
- `py -3 -m pytest -q -rf` (full suite, TEST-CMD) → **420 passed, 2 skipped, 0 failed** (345 s)
- Fail-before per `04-failbefore.result.md`: before = 1 failed (the load assertion), after = 1 passed.
- NEW-TESTS-CMD covered only `tests/test_pause_hotkey.py` although `tests/test_packaging.py` was also copied; I ran it myself on a throwaway temp worktree at e87f525f: both tests fail pre-fix with `global_hotkey.py` missing (`assert ['global_hotkey.py'] == []`) — correct before-mode; worktree removed. All 36 new tests failed pre-fix, none vacuous; before-modes fit (missing module → named assertion via `require_hotkey_module()`, missing field/seam → AttributeError/TypeError = the feature absent).

**Test-quality note**: no accept-anything fakes — the controller factory re-parses with the REAL parser, `FakeBackend` models bool returns and WM_QUIT semantics, register args are pinned exactly (`HOTKEY_ID, mods|MOD_NOREPEAT, vk`), and the autouse conftest guard makes real `Win32Backend.register` raise and fails the test at teardown. Grep shows no test reaches `RegisterHotKey`.

**Q2 findings**
- **blocker/major: none.**
- minor (reported prominently): `window.py:2320 _start_apply` rebuilds `settings.Settings(...)` without `pause_hotkey`, so once a hotkey is in the file, any Settings-tab apply rewrites it to `""` and unregisters. `window.py` is forbidden scope; builder documented it (DOCS FOR ARCHITECT #1 + proposed lesson). Only reachable by hand-editing the JSON — no supported v3-12 path writes `pause_hotkey` (no UI until v3-13), which is why this stays minor; evidence that would make it major: any in-scope writer of `pause_hotkey` (none exists).
- minor: `GlobalHotkey.start()`'s 2 s timeout returns `(False, ...)` while the thread may register afterwards; the controller discards the instance on failure, leaving an unstoppable registered hotkey until process exit (needs >2 s in two fast syscalls).
- minor: `_apply_hotkey` joins `old.stop()` while holding `_hotkey_lock` (`controller.py:446-451`), unlike `_stop_hotkey` which joins outside; a trigger racing a settings apply stalls both sides up to the join budgets (~2 s each, bounded — no permanent deadlock).
- minor: on a *successful* `start_listener` with a refused registration, no `_notify()` fires (`controller.py:291-296` notifies only when not started), so tray subscribers hear it only on the next unrelated notify; the apply path does notify (`controller.py:739`).
- observation: three stale `vcv-audit-*` temp worktrees (v3-01-era commits) are still registered in `git worktree list` — not created by me, left untouched.

## LESSONS PROPOSED
- A new `Settings` field must be threaded through `window.py`'s hand-built `settings.Settings(...)` (`_start_apply`, window.py:2320) or every window apply silently resets it to the default (pause_hotkey; v3-13 carries `pause_hotkey=state["pause_hotkey"]`).
- [runner] Auditor temp worktrees outlive their item: `git worktree list` still shows `vcv-audit-before/after/wt` from the v3-01 hygiene run — wrap-up should verify removal of known temp worktrees.

VERDICT: ACCEPT

## Input 2

### Audit verdict

All checks complete. Here is my audit report:

---

**Q1 — Does it fix the item completely? · PASS**

- Root cause verified at code level: pre-fix `settings.py` `load()` built `Settings` from a fixed key set, dropping `pause_hotkey` (fail-before output shows `Settings(...)` without the field), and no global-hotkey module existed. Fix: `settings.py:315-316` (`data.get("pause_hotkey", DEFAULT_PAUSE_HOTKEY)`), `settings.py:332-335` (invalid → one error + fallback `""`), `settings.py:368` (`_as_dict`), new `global_hotkey.py` (parse 117-160, `GlobalHotkey` 216-317, `MOD_*` 34-40).
- Siblings/callers: `settings.py:304` is the only file-data → `Settings` construction; `settings.py:266/277/280/284` use dataclass defaults (`pause_hotkey=""`). Grep shows `pause_hotkey` only in `settings.py`/`controller.py` — no other reader was missed. L63 three lists joined: `self_test.py:64`, `tests/test_packaging.py` `PRODUCT_MODULES`/`LOCAL_MODULES`.
- Controller integration per Gate 1 notes: `_apply_hotkey` invoked only outside `_toggle_lock`/`_run_lock` (`controller.py:291, 541, 574, 738`); no-op guard at `controller.py:443-449` prevents a resume-trigger from tearing down its own thread; self-join guard `global_hotkey.py:262`; `PeekMessageW` before `ready.set()` (`global_hotkey.py:286-294`, queue exists before `stop()` can post); `exit()` sets `_closed` → `_stop_hotkey()` → `stop_listener()` (`controller.py:416-419`); hotkey error re-appended after `_start_locked`'s `self.errors` reset (`controller.py:319-321`); `pause_hotkey` absent from `_restart_fields` (`controller.py:670-679`) → swap-without-restart; `snapshot()` `controller.py:947-948`, `editor_state()` `controller.py:600/605`; `exit()` join outside `_hotkey_lock` (`controller.py:486-495`). MSDN URLs for all 6 Win32 APIs in the module docstring (8 links); explicit `argtypes`/`restype` for every call (`global_hotkey.py:56-81`).
- Fail-before (read `04-failbefore.result.md`, not re-run): `ITEM12_REG` fails pre-fix with `assert None == 'ctrl+alt+p'` — `settings.load` dropping the key, i.e. THIS defect, not a tautology; a re-introduction of key-dropping fails it.

**Test commands + results**
1. `py -3 -m pytest -q -rf` → **420 passed, 2 skipped, exit 0** (334 s) — no failing test by name.
2. `py -3 -m pytest -q -rf tests/test_pause_hotkey.py` → **36 passed**.
3. `py -3 -m pytest -q -rf tests/test_packaging.py tests/test_settings.py tests/test_controller.py` → **60 passed**.

**Test-quality note**
- NEW-TESTS-CMD (`tests/test_pause_hotkey.py -rf` at e87f525): all 36 fail pre-fix; none vacuous-pass. Before-modes fit purpose: module tests fail via the named assertion "global_hotkey.py is not built yet" (L18-safe), controller tests via the new `hotkey_factory` arity, settings tests via the missing attribute — all feature-not-built modes that post-fix assert real behavior.
- Fakes are seam-only: every `GlobalHotkey` test passes `backend=FakeBackend()`; controller tests inject `hotkey_factory` which re-validates through the REAL `parse_pause_hotkey`; register args pinned exactly including `MOD_NOREPEAT` — no accept-anything fake of the measured contract. Autouse conftest guard (`tests/conftest.py:50-73`) fails any test reaching real `RegisterHotKey`. No test opens the mic, sends keys, or shows a window.

**Q2 findings (all minor)**
1. **minor** — NEW-TESTS-CMD covered only `tests/test_pause_hotkey.py`, but `tests/test_packaging.py` was also a copied file holding tests; its before-mode (missing `global_hotkey.py` → module-exists/import failures) is predictable and right-reason, so evidence is thin, not wrong.
2. **minor** — `start_listener` calls `_notify()` only when the start failed (`controller.py:292-296`); a registration failure after a successful start lands in `snapshot()["errors"]` but is not pushed to subscribers, where the spec says "notify subscribers". The hotkey-change path `apply_settings` does notify (`controller.py:738-740`), and the tray re-renders on the next listener event.
3. **minor** — `_apply_hotkey` joins the old thread (`old.stop()`, ≤2 s) while still holding `_hotkey_lock` (`controller.py:452-457`), unlike `_stop_hotkey` which joins outside the lock; a concurrent `exit()`/swap can block up to the bounded join+start budget (~4 s). All joins are timeout-bounded → no permanent deadlock; Gate 1 only required being outside `_toggle`/`_run` locks, which is obeyed.
4. **minor** — `snapshot()` reads `self._hotkey` twice (`controller.py:947-948`: condition, then `.hotkey`); a swap nulling it between the two reads would raise `AttributeError`. Theoretical (nanosecond window), no test covers it.

No blockers/majors: no out-of-scope files touched (commits contain only the 7 in-scope files; `window.py`/`tray.py`/`app.py` untouched), no new deps, no weakened tests, no protection violations (no `CLAUDE.md`/`.forge` edits by the builder, no paid calls, no real `RegisterHotKey`, no real-system probes), no destructive git operations.

**LESSONS PROPOSED**
- [runner] The runner could verify that a builder's NEW-TESTS-CMD names EVERY copied test file that holds tests (v3-12 copied `tests/test_packaging.py` but the command ran only `tests/test_pause_hotkey.py`).
- When a snapshot-style read dereferences a field a concurrent swap can set to `None`, copy the reference to a local once before the condition (`hotkey = self._hotkey; ... hotkey.hotkey`), not `self._hotkey` twice (controller.py:947).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 782dbf1

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 333558 ms)

## Item

ITEM: v3-12 Global pause/resume hotkey core (Win32 RegisterHotKey + settings + controller)
TIER: 1
KIND: code
risk: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): one global pause/resume keyboard hotkey (blank = off) that toggles Listening ON/OFF from anywhere (including in-game), implemented via Win32 `RegisterHotKey` (official OS API, NO global `WH_KEYBOARD_LL` keyboard hook, anti-cheat safe).
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Users cannot pause or resume voice listening while in-game without alt-tabbing to the tray or window.

WANTED:
1. New stdlib-only module `global_hotkey.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - `parse_pause_hotkey(text) -> tuple[int, int]`: parses a hotkey string (e.g. `"ctrl+alt+p"`, `"f9"`, `"ctrl+shift+f12"`) into `(modifiers, vk)` for Win32 `RegisterHotKey`:
     - Modifiers: `ctrl` (`MOD_CONTROL=0x0002`), `alt` (`MOD_ALT=0x0001`), `shift` (`MOD_SHIFT=0x0004`), `win` (`MOD_WIN=0x0008`), always OR'd with `MOD_NOREPEAT=0x4000` when registering.
     - Keys: `a`-`z` (`0x41`-`0x5A`), `0`-`9` (`0x30`-`0x39`), `f1`-`f24` (`0x70`-`0x87`), `space` (`0x20`), `tab` (`0x09`), `enter` (`0x0D`), `esc` (`0x1B`), `backspace` (`0x08`), `delete` (`0x2E`), `insert` (`0x2D`), `home` (`0x24`), `end` (`0x23`), `page up` (`0x21`), `page down` (`0x22`), `up`/`down`/`left`/`right` (`0x26`/`0x28`/`0x25`/`0x27`), `pause` (`0x13`), `scroll lock` (`0x91`).
     - Rejects (`ValueError` with a clear message): empty/whitespace-only, unknown token, duplicate modifiers, more than one main key, modifier-only (no main key), or a non-function key with no modifier (e.g. bare `"p"` or `"space"` would break normal typing; F1–F24 and `pause`/`scroll lock` are allowed bare).
   - `GlobalHotkey(hotkey, on_trigger, backend=None)`:
     - Runs a dedicated daemon thread (`vcv-hotkey`) that registers the hotkey on that thread via `user32.RegisterHotKey(None, HOTKEY_ID, mods | MOD_NOREPEAT, vk)`, runs a `GetMessageW` loop waiting for `WM_HOTKEY` (calling `on_trigger()` — catching and swallowing/reporting any exception so the loop never dies), and unregisters via `user32.UnregisterHotKey(None, HOTKEY_ID)` in `finally`.
     - Explicit `argtypes` / `restype` on every `ctypes` Win32 call; cite MSDN URLs for every new Win32 API (`RegisterHotKey`, `UnregisterHotKey`, `GetMessageW`, `PostThreadMessageW`, `PeekMessageW`).
     - `start()` waits (bounded timeout, e.g. 2 s) for the thread's registration result and returns `(ok: bool, error: str | None)` — when `RegisterHotKey` returns 0 (e.g. hotkey already in use by another app), returns `(False, "could not register pause hotkey ...")` cleanly without crashing.
     - `stop()` posts `WM_QUIT` (`PostThreadMessageW`) to the thread and joins it (idempotent; safe to call twice or when never started).
     - Injectable `backend` (allow-list fake in tests) so tests NEVER call real `RegisterHotKey` on the user's desktop (F117/L42).
2. `settings.py`:
   - Add `DEFAULT_PAUSE_HOTKEY = ""` and `pause_hotkey: str = DEFAULT_PAUSE_HOTKEY` to `Settings`.
   - Add reusable `validate_pause_hotkey(value) -> str | None` (`""` is valid = off; non-empty validates via `global_hotkey.parse_pause_hotkey`).
   - Load: absent `pause_hotkey` loads as `""` (backward compatible); invalid `pause_hotkey` appends an error and falls back to `""`.
   - Save: `_as_dict(settings)` includes `"pause_hotkey": settings.pause_hotkey` (update any exact saved-JSON test pins if needed).
3. `controller.py`:
   - `AppController.__init__` accepts optional `hotkey_factory=None` (defaults to `global_hotkey.GlobalHotkey`; tests may inject a fake factory or no-op so existing controller/window tests never register real OS hotkeys!).
   - Manage the active `GlobalHotkey` instance:
     - Start/update it when settings are loaded/applied (on `start_listener`, `ensure_editor_ready`, or `save_settings`).
     - Trigger callback calls `self.toggle()` (thread-safe via existing `_toggle_lock`).
     - Changing ONLY `pause_hotkey` in `save_settings` updates the registered hotkey WITHOUT restarting the Vosk listener (same skip-restart rule as `theme` / `sound_on_trigger`).
     - If registration fails, record a clear warning/error in `self.errors` / `snapshot()["errors"]` and notify subscribers (never raise or break listening).
     - `exit()` stops and unregisters the global hotkey cleanly (before or alongside stopping the listener).
   - Expose `"pause_hotkey"` in `snapshot()` and `editor_state()` (ready for `v3-13-pause-hotkey-ui`).

SCOPE: `global_hotkey.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real `settings.py`, real `controller.py`, real `global_hotkey.parse_pause_hotkey`; injected `backend` / `hotkey_factory` — NEVER call real `RegisterHotKey` on the user's desktop!):
- **REGRESSION**: `settings.load` + `AppController` with `pause_hotkey="ctrl+alt+p"` registers the hotkey via the injected factory, firing the trigger toggles listening OFF then ON, and `exit()` unregisters it (fails pre-fix: `settings.load` drops `pause_hotkey`).
- `parse_pause_hotkey`: valid combos (`ctrl+alt+p`, `F9`, `ctrl+shift+f12`, `alt+space`, `pause`), rejects bare letter (`p`), bare `space`, modifier-only (`ctrl+alt`), unknown key (`ctrl+bogus`), duplicate modifier (`ctrl+ctrl+p`), empty/whitespace.
- `GlobalHotkey` lifecycle with allow-list fake backend: `start()` registers with `MOD_NOREPEAT`, `WM_HOTKEY` invokes `on_trigger` (and an exception in `on_trigger` does not kill the loop), `stop()` posts `WM_QUIT` and calls `UnregisterHotKey`, idempotent double `stop()`, failed `RegisterHotKey` returns `(False, error)` cleanly.
- `controller.py`: changing only `pause_hotkey` via `save_settings` swaps the hotkey without restarting the listener; clearing `pause_hotkey` to `""` unregisters without error; registration failure surfaces in `snapshot()["errors"]` without crashing; existing controller/window tests stay green and never call real `RegisterHotKey`.

OUT OF SCOPE: Settings UI (`v3-13`), `window.py`, `tray.py`, recognition logic, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER call real `RegisterHotKey` in tests (use injected backend/factory, F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-12-pause-hotkey-core/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
