# Gate 1 request — item v3-15-actions-core-r (2026-12-07T19:57:25.007Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-15-actions-core-r (re-run of v3-15-actions-core) — five non-hotkey action types + controller.test_command · TIER 1 · KIND code · risk: high · NEW-CODE.
Record code `710bac70` exists on branch `escalated/v3-15-actions-core`; it is NOT on `dev` (HEAD `f903afc`; merge-base --is-ancestor 710bac70 dev → false).

SYMPTOM
Reproduced in an OS-temp `git archive 710bac70` tree (model dir copied in, repo untouched):
- `py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG` → `1 passed, 31 deselected, 1 warning in 1.42s`, EXIT=0.
- `py -3 -m pytest -rf -q tests/test_actions_core.py -t V315_REG` → `ERROR: usage: python -m pytest [options] ... python -m pytest: error: unrecognized arguments: -t`, EXIT=4 — byte-for-byte the escalation message.
Wider record-tree run: `tests/test_actions_core.py test_settings.py test_listener.py test_controller.py test_packaging.py test_self_test.py` → `101 passed, 1 skipped`, EXIT=0 (14 s).

ROOT CAUSE
MEASURED (product): pre-fix tree (`git archive f903afc` + the record's `tests/test_actions_core.py` copied in, model present) → the regression fails by ASSERTION on a pre-existing observable, not a load error: `assert errors == []` → `AssertionError: assert ['commands[0]... the default'] == [] / Left contains 4 more items, first extra item: 'commands[0]: hotkey must be text'` (`tests/test_actions_core.py:135`), EXIT=1. That matches `f903afc:listener.py:367 self._send_key(command.hotkey)` (the only action) and `settings.py:_parse_command` requiring a parseable hotkey for every entry, so a media/type/launch/url entry is dropped and the file falls back to the default command.
MEASURED (escalation): the escalated REGRESSION-CMD failure was a harness typo, not code — pytest 9 has no `-t` flag; the same tree with `-k` is green (above). Nothing to fix in the product code beyond reusing `710bac70`.

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- Reuse `710bac70` as-is on current `dev` (straight cherry-pick: its parent `30641c6` is an ancestor of `dev` HEAD, and the 11-file diff is source+tests only: `actions.py`, `controller.py`, `listener.py`, `self_test.py`, `settings.py`, `tests/conftest.py`, `tests/test_actions_core.py`, `tests/test_packaging.py`, `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, `tests/test_mic_picker.py`).
- Keep L63 lists joined (`self_test.py:64 "actions"`, `test_packaging.py:19 PRODUCT_MODULES`, `:24 LOCAL_MODULES`) and the `ONE_COMMAND` exact-JSON pins updated (already in the record commit).
- Add EXACTLY one test containing the token `V315_REG` (currently 1 selected / 31 deselected).
- REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG   (MEASURED green at 710bac70, MEASURED assertion-fail pre-fix)
- NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py   (32 tests, all green at 710bac70)
- Suites that must stay green: `tests/test_settings.py test_listener.py test_controller.py test_packaging.py test_self_test.py` (measured 69 passed/1 skipped within the run above); builder runs full `py -3 -m pytest -q` (469 at the record commit).

ALTERNATIVES CONSIDERED
1. Fresh re-implementation from item.md — rejected: 1053 lines already measured green against all six affected suites; a rewrite adds regression risk with zero product gain (item explicitly allows reuse).
2. Drop a command whose action fails at runtime — rejected by gate-1 note 1 (warning + spent cooldown keeps the loop alive and the trigger card honest).
3. Single-string `action_value` parsed with `shlex` instead of the `action_value` + `action_args` pair — rejected: the record's pair is unambiguous, validated on Save (`validate_action(..., check_exists=True)`), and load() keeps a moved exe (`check_exists=False`).

RISK / BLAST RADIUS
`Command` gains `action_type/action_value/action_args` → `asdict` JSON changes (pins updated in the same commit, L63). `window.py:_form_command` (`window.py:1870-1885`) still builds a Command without action fields → editing a non-hotkey command in today's UI resets it to `hotkey` and drops `action_value`; belongs to `v3-16-actions-ui` (DOCS FOR ARCHITECT). Must NOT change: hotkey behaviour and `"commands[i]: hotkey <reason>"` prefix (`test_settings.py:141`, parsed by `window.py:1954`), `"hotkey"` in `triggered`, listener loop survival on action errors, no real `SendInput`/`Popen`/`webbrowser.open` in tests (`no_real_action` autouse guard patches `actions._win32_send_input`, `_start_process`, `_open_default_browser`).

QUESTION FOR ARCHITECT
Confirm the builder's job is a pure cherry-pick of `710bac70` onto `dev` with no product change (only the corrected REGRESSION-CMD/NEW-TESTS-CMD), and that the `_form_command` action-field loss is recorded for `v3-16-actions-ui` rather than fixed here.

## LESSONS PROPOSED
- pytest 9 removed the old `-t` flag: `-t V315_REG` exits 4 with "unrecognized arguments" while `-k` is green on the same tree — a one-token typo in REGRESSION-CMD cost a full item re-run of otherwise 469-green code. (measured exit 4 vs exit 0 at 710bac70)
- `model_locator.model_path` only finds the gitignored 68 MB Vosk model via `git rev-parse --git-common-dir`, so a plain `git archive` copy in OS temp has none: copy `vosk-model-small-en-us-0.15/` into the temp tree (measured: tests pass in 1-2 s after the copy, fail with FileNotFoundError before).
- [runner] The runner escalates on a REGRESSION-CMD that fails at the builder commit even when the failure is a pytest usage error (`exit 4`, "unrecognized arguments"), so an invalid flag in a fully green item is indistinguishable from a code failure and buys a whole re-run; a cheap pre-check (dry-run the REGRESSION-CMD at queue/rerun time) would have caught it.
```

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
The runner writes .forge/items/v3-15-actions-core-r/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
