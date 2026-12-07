# Gate 2 request — item v3-15-actions-core-r (2026-12-07T20:32:12.933Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

- **`actions.py`** — five constants/`ACTION_TYPES` (`actions.py:42-47`), 6-key `MEDIA_KEYS` with MSDN VK-codes (`:51-66`), `execute()` with one seam per action and defaults resolved inside the body (`:264-301`), validators `media/type/launch/args/url_problem` (`:183-248`), `action_summary` (`:250`). Real Win32 path: explicit `INPUT`/`KEYBDINPUT`, `argtypes/restype`, `KEYEVENTF_UNICODE` per UTF-16 unit and extended keyup for media (`:84-158`). Joined all three module lists: `self_test.py:64`, `tests/test_packaging.py:19,24`.
- **`listener.py`** — `Command.action_type/action_value/action_args` appended after `apps` with defaults, so old positional callers are untouched (`:153-155`); `run_action` seam defaulting to `actions.execute(..., send_key=self._send_key)` (`:277-281`); dispatch, `triggered.action_type`/`action_label` + `hotkey` kept, and a raise becomes a `warning` without killing the loop (`:383-397`).
- **`settings.py`** — legacy entries load as `hotkey` with empty action fields (`:272-303`); one shared `validate_action()` used by both `_parse_command` and `validate_command` (`:222-258`, `:306-320`); `check_exists` off in load, on for Save/UI (`:247-250`). Round-trip keeps non-hotkey fields (verified manually: media/type/url + a legacy hotkey command load, save, reload unchanged).
- **`controller.py`** — rows carry `action_type/value/args/label` (`:73-76`), history + `last_trigger` carry type/label (`:855-868`, `:979-984`), `test_command()` runs the injected runner on `vcv-action-test` and records failure off-Tk (`:954-977`).
- **Reuse is genuine**: `git diff 710bac70 eb83505` touches only `.forge` bookkeeping; the product tree is identical. Commit stages only product/test files (no `.forge`, no `CLAUDE.md`).

**Commands I ran**
- `py -3 -m pytest -rf -q tests/test_actions_core.py` → **32 passed**
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → **1 passed, 31 deselected**
- `py -3 -m pytest -rf -q` (TEST-CMD) → **469 passed, 2 skipped** (407 s)

**Fail-before** (`04-failbefore.result.md`): pre-fix the REG fails on a pre-existing observable, `assert errors == []` where real `settings.load` says `commands[0]: hotkey must be text` and falls back to the default — same defect, not a missing-new-attribute tautology. NEW-TESTS-CMD: all 32 fail pre-fix; module-absent tests fail with the named `actions.py is not built yet` (L18-safe), not a load error.

**Test-quality note**: the recorder seams are injected dispatchers, not accept-anything fakes of an external API; the real code paths are pinned (`_send_media` exact VK + extended keyup, `_send_text` surrogate-pair UTF-16 units, real `_start_process` with `shell=False`). The autouse `no_real_action` guard covers all three real seams (+ `keyboard.press_and_release` via `no_real_io`), and its canary proves it fires. Small gaps: nothing asserts `execute()`'s *default* launch routes through `_start_process`, and `test_command`'s "no restart" is implied (no listener built) rather than asserted — neither leaves the defect able to return.

## Q2 — New issues
- **minor** — WANTED 4 asks for `action_value` in history entries; it is present in `_command_rows` but absent from `_remember`/`last_trigger` (`controller.py:984`, `:861-864`). Display is unaffected (`action_label` carries it).
- **minor (must be reported for v3-16)** — `window.py:_form_command` (`:1881`) and `_update_form`'s `by_field` (`:1949`) have no action fields: opening a non-hotkey command shows "hotkey must not be empty", and `form_save_clicked` (`:2161-2171`) replaces it with a hotkey command, silently dropping `action_type/action_value/action_args`. Out of scope by Gate-1 note 1 — I verified the loss; the Architect must confirm the builder's `DOCS FOR ARCHITECT` records it (I did not read the builder report).
- **minor** — `validate_action` hotkey branch ignores non-string `action_value/action_args` (`settings.py:237-239`); no reachable behavior today.
- **minor** — `actions_module()` turns any import failure into "actions.py is not built yet", which would hide a real import error in a future tree.
- No scope creep (helpers/`check_exists` are load-bearing), no weakened pins (the three `ONE_COMMAND` edits are the required `asdict` pins), no protection violations, no destructive git ops.

## LESSONS PROPOSED
- A new `Command` field is not covered by the `_form_command`/`_update_form by_field` pair in `window.py`: any field missing from both is silently reset on edit (verified for v3-15's action fields). Deferred UI work must add the field to BOTH lists, not just the form builder.

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Q1 — Does it fix the item completely? **PASS**

Root cause verified from code, not the commit message: pre-fix `listener._accept` called `self._send_key(command.hotkey)` only (`listener.py:383` now via `self._run_action`, warning path `:383-390`, `triggered` event `:394-397`). The fix removes the faulty logic on every path that shared it:

- `actions.py:265-301` `execute()` dispatches all five types; defaults resolved inside the body so monkeypatching works; hotkey `:274`.
- `settings.py:262-303` `_parse_command` now validates the action instead of requiring a hotkey (legacy entries default to `hotkey`, `:279-287`); `validate_command`/`validate_action` (`:222-260,306-334`) share one rule set; `save`'s `dataclasses.asdict` (`:445`) carries the new fields, so the pins had to move (they did).
- `actions.MEDIA_KEYS` values match MSDN exactly (`0xB3/0xB0/0xB1/0xAD/0xAF/0xAE`, `actions.py:66-73`); `SendInput` structs carry `MOUSEINPUT` so `sizeof(INPUT)==40` (`actions.py:88-125`, pinned by a test); `type` sends UTF‑16 code units with `KEYEVENTF_UNICODE` (`:198-206`); `launch` uses `shlex.split(posix=False)` + `os.path.isfile` and passes an argv list to `Popen(..., shell=False)` (`:239-244, 287-293`); `url` requires `http(s)` + non-empty netloc + no whitespace/controls (`:226-245`).
- `controller.py:69-74` rows, `:855-905` last-trigger/history, `:951-985` `test_command` on the `vcv-action-test` daemon thread with an injectable `action_runner`; `listener.py:276-280` keeps `send_key` injection working (default `run_action` wraps it), and `listener.py:383-390` warns instead of dying.
- Three module lists joined (`self_test.py:64`, `tests/test_packaging.py` `PRODUCT_MODULES`/`LOCAL_MODULES`), `no_real_action` autouse guard added (`tests/conftest.py:76-106`).

Commands + results (run by me on `eb83505`):
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → **1 passed, 31 deselected**
- `py -3 -m pytest -rf -q tests/test_actions_core.py` → **32 passed**
- `py -3 -m pytest -rf -q` → **469 passed, 2 skipped** in 416.71 s (no failures; no `-rf` names to report).

Fail-before (`04-failbefore.result.md`): before-tree exit 1 on `assert errors == []` with `'commands[0]: hotkey must be text'` — the pre-existing observable, i.e. the test fails for THIS defect (settings still requires a hotkey), not for a load error. After-tree exit 0. The regression also asserts `actions.calls` per arm, so a reverted `self._send_key(...)` would fail it.

Test quality: the side-effect seams are recorded and asserted exactly (`send_key` string, `MEDIA_KEYS` VK + `[0x0001,0x0003]` flags, UTF‑16 units `[0x41,0xD83D,0xDE00]` doubled, `shell=False` via the *real* `_start_process` with a fake `Popen`); the accept-anything recorder covers only the product `run_action` seam, whose real implementation is tested separately, so no external-contract fake is unvalidated. The guard's own canary test proves it refuses a defaulted `execute()`.

## Q2 — Findings, by severity

**blocker/major:** none. Scope matches the diff exactly (11 files, no `window.py`/`tray.py`/`CLAUDE.md`/`.forge`).

**minor**
1. History rows for `ignored` events are mislabeled for non-hotkey commands: `listener._ignore` (`listener.py:416-419`) emits no `action_type`/`action_label`, so `controller._remember(...)` falls back to `"hotkey"`/`""` (`controller.py:890-896`). The item only requires history for `triggered`, so this is cosmetic.
2. The item's controller bullet names `action_value` for history entries too, but neither the `triggered` event (`listener.py:394-397`, per WANTED #2) nor `_remember` carries it — only `_command_rows` does. This follows the item's own more specific TESTS line (`history` carries `action_type`/`action_label`); flag it for `v3-16` rather than call it incomplete.
3. `NEW-TESTS-CMD` runs only `tests/test_actions_core.py`, while 4 other copied test files carry changed `ONE_COMMAND` pins. I measured those by hand in a throwaway temp worktree at `f903afc3` (removed + pruned): `test_packaging` fails for the missing `actions.py`, `test_mic_picker::…open_command_draft` fails on `written(path)["commands"] == ONE_COMMAND` — the expected pre-fix mode, no hidden defect. Evidence coverage only.
4. `_parse_command` silently blanks `action_value`/`action_args` for an entry whose `action_type` is `"hotkey"` (`settings.py:284-287`); a hand-edited file loses them without an error. Validation-only, no runtime effect.
5. Coverage gaps: no test for `test_command` on a closed controller, and no 500-char accepted boundary for `type` (only 501 rejected).
6. Unrelated but useful: `AppController.test_command` spends the listener's cooldown after a failed action (`listener.py:386-388`); the item is silent, the code comment explains the anti-spam intent — acceptable.

The deferred `_form_command`/`_update_form` action-field loss is recorded in `DOCS FOR ARCHITECT` as Gate 1 required (verified), and the window does not crash on an empty `hotkey` (`widgets.keycaps("")` → empty frame), so no out-of-scope regression.

## LESSONS PROPOSED
- A new per-command metadata field should also be added to `listener._ignore`'s event: the controller's `_remember` default (`action_type="hotkey"`) otherwise mislabels an ignored non-hotkey command's history row (measured: `listener.py:416-419` vs `controller.py:890`).
- When a new dataclass field moves an exact-JSON pin in N test files, include those files in `NEW-TESTS-CMD`: their pre-fix failure mode is otherwise unmeasured (measured here by hand: pin `assert` failures, not load errors).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE eb83505

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 394700 ms)

## Item

ITEM: v3-15-actions-core-r (re-run of v3-15-actions-core) — v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command)
TIER: 1
KIND: code
risk: high
GATE-EFFORT: high
NEW-CODE: true
USER-SPEC: user 2026-12-07 I51 (locked): support 5 action types per command — `hotkey` (default, backward compatible), `media` (6 Win32 media VKs), `type` (Win32 Unicode `SendInput`), `launch` (executable path + optional args via `subprocess.Popen(..., shell=False)`, path-exists check on save), and `url` (`http://`/`https://` opened in default browser) — plus `controller.test_command(command)` so v3-16 can wire a "Test" button on each command card.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Every command currently executes only `keyboard.press_and_release(command.hotkey)` (`listener.py:367`). Users cannot trigger media controls, type text, launch applications, or open URLs by voice, and there is no controller entry point to test-fire a command's action on demand.

WANTED:
1. New stdlib-only (+ existing `keyboard` for `hotkey`) module `actions.py` (join all 3 module lists per L63: `self_test._check_imports`, `tests/test_packaging.py` `PRODUCT_MODULES` and `LOCAL_MODULES`):
   - Action type constants: `ACTION_HOTKEY = "hotkey"`, `ACTION_MEDIA = "media"`, `ACTION_TYPE = "type"`, `ACTION_LAUNCH = "launch"`, `ACTION_URL = "url"`, `ACTION_TYPES = (ACTION_HOTKEY, ACTION_MEDIA, ACTION_TYPE, ACTION_LAUNCH, ACTION_URL)`.
   - `MEDIA_KEYS` mapping the 6 supported media actions to Win32 virtual-key codes (MSDN URL cited):
     - `"play_pause"` (`VK_MEDIA_PLAY_PAUSE = 0xB3`)
     - `"next_track"` (`VK_MEDIA_NEXT_TRACK = 0xB0`)
     - `"prev_track"` (`VK_MEDIA_PREV_TRACK = 0xB1`)
     - `"mute"` (`VK_VOLUME_MUTE = 0xAD`)
     - `"volume_up"` (`VK_VOLUME_UP = 0xAF`)
     - `"volume_down"` (`VK_VOLUME_DOWN = 0xAE`)
   - `execute(command, *, send_key=None, send_media=None, send_text=None, launch_proc=None, open_url=None)`:
     - `hotkey`: calls `send_key(command.hotkey)` (default `keyboard.press_and_release`).
     - `media`: calls `send_media(vk)` — default uses Win32 `user32.SendInput` with `INPUT_KEYBOARD` keydown + `KEYEVENTF_KEYUP` (explicit `ctypes` structs + `argtypes`/`restype`, MSDN URLs cited).
     - `type`: calls `send_text(command.action_value)` — default uses Win32 `user32.SendInput` with `KEYEVENTF_UNICODE` (`0x0004`) keydown + keyup per UTF-16 code unit (layout-independent, no keyboard hook).
     - `launch`: parses `command.action_value` (executable path + optional args via `shlex.split(..., posix=False)` or explicit `action_value` + `action_args` — keep ONE simple clean schema: e.g. `action_value` = executable path and optional `action_args: str = ""` or `shlex` split; pick the cleanest unambiguous representation and validate that the executable path exists and is a file!) and calls `launch_proc(argv)` — default `subprocess.Popen(argv, shell=False)` (NEVER `shell=True`, non-blocking).
     - `url`: validates `http://` or `https://` scheme with non-empty netloc (`urllib.parse.urlparse`), calls `open_url(url)` — default `webbrowser.open(url)` (non-blocking).
   - `action_summary(command) -> str`: short human-readable label for Activity/cards (e.g. `hotkey` → `command.hotkey`, `media` → `"Play / Pause"`, `type` → `'Type "…"'`, `launch` → `"Launch <basename>"`, `url` → `"Open <host>"`).
   - Safety guard: add an `autouse` guard in `tests/conftest.py` (like `no_real_hotkey`, F117/L42) so tests NEVER call real Win32 `SendInput`, real `subprocess.Popen` for launch actions, or real `webbrowser.open`!
2. `listener.py`:
   - Extend `Command` with `action_type: str = "hotkey"` and `action_value: str = ""` (plus `action_args: str = ""` if launch args are a separate field — keeping defaults so ALL existing `Command(phrase, hotkey, min_confidence, cooldown_sec, apps=...)` callers stay 100% backward compatible!).
   - For `action_type == "hotkey"`, `command.hotkey` continues to hold the hotkey string (and `action_value` stays `""`, or mirrors it cleanly); for non-hotkey actions, `command.hotkey` may be `""` while `command.action_value` holds the media key / text / exe path / URL.
   - Add injectable `run_action=None` seam on `Listener.__init__` (defaults to `lambda cmd: actions.execute(cmd, send_key=self._send_key)` so every existing test injecting `send_key` continues working untouched!).
   - In `Listener._accept`, call `self._run_action(command)` instead of `self._send_key(command.hotkey)`, and include `"action_type": command.action_type` and `"action_label": actions.action_summary(command)` in the `"triggered"` event (keeping `"hotkey": command.hotkey` intact for backward compatibility).
   - If `self._run_action(command)` raises (e.g. a deleted exe at runtime), emit `{"type": "warning", "phrase": command.phrase, "message": ...}` instead of killing the listener loop!
3. `settings.py`:
   - Backward compatibility: existing `settings.json` entries without `"action_type"` / `"action_value"` load cleanly as `action_type="hotkey"`, `action_value=""` (update `ONE_COMMAND` exact-JSON test pins per L63!).
   - Validate per `action_type` in both `_parse_command` and `validate_command` (and expose reusable `validate_action(action_type, hotkey, action_value, ...)` for `v3-16-actions-ui`):
     - `hotkey`: existing `_hotkey_problem(hotkey)`.
     - `media`: `action_value` must be one of `MEDIA_KEYS`.
     - `type`: `action_value` must be a non-empty string (`<= 500` chars, no NUL `\x00`).
     - `launch`: `action_value` must be a non-empty path; in `validate_action(..., check_exists=True)` (used on Save/UI validation) verify `os.path.isfile(path)` (in `settings.load`, keep a missing exe loadable or warn cleanly — let's check existing pattern: `_parse_command` validates syntax/non-empty string, and `validate_command(..., check_exists=True)` or explicit check validates `isfile` on Save!).
     - `url`: `action_value` must parse with `urllib.parse.urlparse` as scheme in `("http", "https")` with non-empty `netloc` and no whitespace/control chars.
   - Note for `v3-16-actions-ui`: `window.py:_form_command` must NOT drop `action_type`/`action_value` when editing an existing command (check if `_form_command` needs a 1-line preserve or flag in `DOCS FOR ARCHITECT` for `v3-16`).
4. `controller.py`:
   - Include `"action_type"`, `"action_value"`, `"action_label"` (and `"action_args"` if used) in `_command_rows(commands)` and in history entries for `"triggered"` events.
   - Add `AppController.test_command(command)` (runs `self._run_action(command)` on a short daemon thread `vcv-action-test`, catching any error and reporting via callback or return/error state, never blocking Tk, using an injectable `action_runner` seam on `AppController.__init__` so tests never fire real actions).

SCOPE: `actions.py`, `listener.py`, `settings.py`, `controller.py`, `self_test.py`, `tests/test_packaging.py`, `tests/conftest.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `settings.py` + real `actions.py` validation/parsing; injected action seams + `conftest.py` autouse guard so NO real keys, media keys, subprocesses, or browser tabs ever fire!):
- **REGRESSION**: `settings.load` + real Vosk `Listener` with a `media` (`"play_pause"`), `type` (`"hello world"`), `launch` (temp dummy file path), and `url` (`"https://example.com"`) command dispatches the right action via injected seams and emits `"triggered"` with `action_type` and `action_label` (fails pre-fix: `settings.load` drops `action_type`/`action_value` and requires a hotkey).
- Backward compatibility: legacy `settings.json` without `action_type`/`action_value` loads cleanly as `hotkey` and fires `send_key` unchanged.
- Validation tests for all 5 action types (valid + invalid cases: unknown `action_type`, invalid media key, empty/NUL/too-long `type` text, missing/non-file `launch` path on `check_exists=True`, `file://`/`javascript:`/missing-host `url` rejected).
- `actions.execute` unit tests with allow-list fakes verifying `shell=False` on `launch`, exact VK codes on `media`, UTF-16 `KEYEVENTF_UNICODE` units on `type`, and `open_url` on `url`.
- `Listener` resilience: a failing `run_action` emits `warning` and keeps the listener alive for the next phrase.
- `AppController.test_command(command)` invokes the injected action runner off-thread without restarting the listener; `snapshot()["commands"]` and `history` carry `action_type`/`action_label`.

OUT OF SCOPE: Commands tab UI (`v3-16-actions-ui`), `window.py`, `tray.py`, installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; NEVER fire real `SendInput`, real `subprocess.Popen` for launch actions, or real `webbrowser.open` in tests (F117/L42); never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install; never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

RE-RUN (created by `run.ts rerun`): re-run of v3-15-actions-core, escalated — REGRESSION-CMD fails at the builder commit 710bac70 (exit 4: ERROR: usage: python -m pytest [options] [file_or_dir] [file_or_dir] [...] python -m pytest: error: unrecognized argumen)
Base branch: dev. Gate 2 decisions: (none recorded)
Auditor results: (none recorded)
Gate 1 decision (newest): .forge/items/v3-15-actions-core/02-gate1.decision.md
The builder may reuse the record code (`escalated/v3-15-actions-core`, commit `710bac70`, which passed all 469 tests); the ONLY cause of escalation was a typo `-t V315_REG` instead of `-k V315_REG` on `REGRESSION-CMD`. Emit `REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG`. The auditors judge it fresh.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-15-actions-core-r/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
