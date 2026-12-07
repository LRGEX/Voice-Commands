# Gate 1 request — item v3-15-actions-core (2026-12-07T19:36:29.600Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command) — Tier 1, code, risk high.

SYMPTOM
MEASURED (probe in %TEMP%, real project imports; no repo write):
  ASDICT_KEYS ['phrase','hotkey','min_confidence','cooldown_sec','apps']
  PARSE_HOTKEY_EMPTY ValueError Can only normalize non-empty string names. Unexpected ''
  settings.load() of a JSON with 3 non-hotkey entries (media/type/url, hotkey ""):
  LOAD_ERRORS ["commands[0]: hotkey '' is not a keyboard shortcut", …(x3),
               "commands: no usable command left, using the default"]
  LOADED_PHRASES ['discord clip that']   LOADED_HAS_ACTION_ATTR [False]
  The only execution path is `self._send_key(command.hotkey)` (listener.py:367); `_send_key` is the
  sole writer (grep `_send_key`: listener.py:264, 367 only) → no media/type/launch/url is reachable.

ROOT CAUSE
MEASURED: the command model has no action dimension.
- listener.py:145-156 `Command` = (phrase, hotkey, min_confidence, cooldown_sec, apps) only; no action_type/action_value.
- settings.py:216-232 `_parse_command` hard-requires a parseable `hotkey` for EVERY entry, so a hotkey-less
  (media/type/launch/url) entry is dropped and all-actions files fall back to the default command (probe above).
- settings.py:236-259 `validate_command` has the same hard hotkey rule, and no per-type rule exists.
- controller.py:65-73 `_command_rows` and controller.py:930-937 `_remember` carry no action fields; there is no
  `test_command` entry point (grep `test_command`: none).
- tests/conftest.py:29-41 guards `keyboard.press_and_release`/`sd.RawInputStream` only; nothing guards
  Win32 `SendInput`, `subprocess.Popen` or `webbrowser.open`, because no product code calls them yet.
HYPOTHESIS (not measurable without firing input): media/volume VKs 0xB0-0xB3/0xAD-0xAF need
`KEYEVENTF_EXTENDEDKEY` + `MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)`; MEASURED scan codes exist
(0xB3→0x22, 0xB0→0x19, 0xB1→0x10, 0xAD→0x20, 0xAF→0x30, 0xAE→0x2E, last_error 0).

INVESTIGATOR AGREEMENT
single investigator

PLAN + TEST RADIUS
- `actions.py` (new, stdlib + `keyboard`): ACTION_* constants/ACTION_TYPES, MEDIA_KEYS (MSDN
  …/inputdev/virtual-key-codes), action_summary(). `execute(command, *, send_key=None, send_media=None,
  send_text=None, launch_proc=None, open_url=None)` must resolve every default INSIDE the body
  (`send_key or keyboard.press_and_release`) — a default in the signature binds at def time and conftest
  patching then has no effect. Module-level seams for the guard: `_win32_send_input(events)`,
  `_start_process(argv)` = `subprocess.Popen(argv, shell=False)`, `_open_default_browser(url)` =
  `webbrowser.open` (`webbrowser.get()` here = WindowsDefault → `os.startfile`, non-blocking — MEASURED).
  SendInput structs MUST put MOUSEINPUT in the union: MEASURED sizeof(KEYBDINPUT)=24, INPUT with a
  key-only union=32, with mi+ki=40 → a 32-byte INPUT makes SendInput return 0 silently
  (…/nf-winuser-sendinput, …/ns-winuser-keybdinput; KEYEVENTF_UNICODE=0x0004, KEYEVENTF_KEYUP=0x0002).
  `type` sends UTF-16 code units: `text.encode("utf-16-le")` in 2-byte steps (handles astral pairs).
  Launch schema: `action_value` = executable path, new `action_args: str = ""` split with
  `shlex.split(args, posix=False)` and tokens un-double-quoted. MEASURED: posix=True turns
  `--file C:\tmp\a.txt` into `['--file','C:tmpa.txt']` and a spaced path into `['C:Program','FilesMy',…]`.
- `listener.py`: append `action_type: str = "hotkey"`, `action_value: str = ""`, `action_args: str = ""`
  AFTER `apps` (tests build Command positionally with 4-5 args: test_listener.py:113, test_multi_command.py:66-67,
  test_app_filter.py:355/375). Append `run_action=None` to `Listener.__init__`, default
  `lambda cmd: actions.execute(cmd, send_key=self._send_key)`; `_accept` calls `self._run_action(command)`
  in try/except → `{"type":"warning","phrase":…,"message":…}`; triggered event gains
  `action_type`/`action_label`, keeps `hotkey`. Triggered-vs-warning and the cooldown write are one decision
  (see QUESTION).
- `settings.py`: `_parse_command` reads `action_type` (default "hotkey"), `action_value`/`action_args`
  (default ""), skips `_hotkey_problem` for non-hotkey types, then applies `validate_action(...)`;
  `validate_action(action_type, hotkey, value, args="", *, check_exists=False)` returns one field-sized
  reason; `validate_command(..., check_exists=True)` calls it (Save/UI), `load` uses check_exists=False
  (a moved exe must not delete the user's command — it warns at fire time via the Listener warning path).
  Media keys must be in MEDIA_KEYS; `type` non-empty/≤500/no "\x00"; `url` scheme in ("http","https") +
  non-empty netloc + no whitespace/control (MEASURED: urlparse accepts "https://" with netloc "" and
  "file:///c:/x"/"javascript:alert(1)" with netloc "" → the netloc+scheme+bad-char checks are load-bearing).
- `controller.py`: `_command_rows` + `_remember`/`last_trigger` gain action_type/action_value/action_args/
  action_label; `AppController.__init__(..., action_runner=None)`; `test_command(command)` clears
  `action_test_error`, starts daemon `vcv-action-test` running `self._action_runner(command)`, sets the
  error text and `_notify()` on failure, returns at once (precedent: `test_sound`/`sound_test_error`, controller.py:908-920).
- `self_test.py:63-66` + `tests/test_packaging.py:19-27` (PRODUCT_MODULES "actions.py", LOCAL_MODULES "actions")
  + `tests/conftest.py` autouse `no_real_action` guard patching the THREE `actions` seam names only
  (never `subprocess.Popen` globally: `subprocess.run` in test_installer/model_locator calls Popen).
  The guard MUST be `try: import actions / except ImportError: yield; return` like conftest.py:66-71 —
  `tests/conftest.py` is copied into the fail-before tree (its path contains "test") where actions.py does not exist.
- L63 blast radius, MEASURED by grep: 4 exact-JSON pins compare `written(path)["commands"] == ONE_COMMAND`
  and break once asdict emits the 3 new keys — test_commands_cards.py:148, test_commands_editor.py:319 and
  :461, test_mic_picker.py:754. (test_multi_command.py:172 pins the "listening" event list, unaffected.)
REGRESSION: `test_v315_REG_non_hotkey_commands_load_and_dispatch` in NEW `tests/test_actions_core.py`,
run `py -3 -m pytest -rf -q tests/test_actions_core.py`. First asserts must be PRE-EXISTING observables
(L62): after writing media/type/url/launch entries, `assert errors == []` and
`assert [c.phrase for c in config.commands] == [4 phrases]` — pre-fix this fails as an assertion
(measured errors text above), never on a missing attribute; `import actions` goes through a
`find_spec` helper used only after those asserts. Then two real-Vosk Listener runs (fixtures
phrase.wav "discord clip that", phrase_b.wav "play some music", other.wav "the weather is nice today";
second run only for the launch command) with a recording `run_action` seam, asserting the per-command
action_type/action_label and one call each — no SendInput/Popen/browser.
Suites that must stay green: test_settings, test_listener, test_multi_command, test_app_filter,
test_controller, test_activity, test_commands_cards, test_commands_editor, test_mic_picker,
test_packaging, test_self_test, test_app/test_quit (controller construction).

ALTERNATIVES CONSIDERED
- One `action_value` string for launch (shlex.split(posix=False) with quote stripping) instead of an
  `action_args` field: rejected — v3-16 gives launch a Browse button, so an unquoted path with spaces is the
  normal case and splitting it is ambiguous (MEASURED mangles above). Two fields are unambiguous.
- `keyboard.write()`/`keyboard.send()` for `type`/`media`: rejected — layout/scan-code dependent and it goes
  through a low-level hook the app deliberately avoids (v3-12); KEYEVENTF_UNICODE is layout-independent.
- A controller-level `run_action` only (no actions.py): rejected — settings validation needs MEDIA_KEYS/
  ACTION_TYPES, and `execute` is called by both the dispatcher and test_command.

RISK / BLAST RADIUS
Every save now writes 3 extra keys per command (L63: the 4 pins above; old files stay loadable, unknown keys
ignored). A non-hotkey entry no longer needs a valid hotkey — a HOTKEY entry still must (test_settings.py:137-143
pins `hotkey "" → dropped`; that stays true only while action_type defaults to "hotkey"). Must NOT change:
exact-phrase matching, confidence/cooldown order, wrong-app gate order (app filter before cooldown write),
`listening`/`ignored`/`triggered`/`stopped` event shapes minus the added keys, `snapshot()` only adding keys
(window's card rendering reads `editor_state()` Command objects, not the rows). Intermediate UI state (v3-16):
a media command shows blank keycaps and cannot be edited through the form — measured `window.py:1881-1885`
`_form_command` rebuilds `Command(...)` without action fields, i.e. editing any row resets that row to
`hotkey`/""; other rows pass through untouched (`window.py:2168-2173`, `_start_apply` at :2581 keeps the list).
That is a v3-16 deliverable, not a v3-15 fix.

QUESTION FOR ARCHITECT
When `run_action` raises, may I emit the `warning` AND still spend the command's cooldown (so a broken launch
command warns once per cooldown instead of on every utterance), and emit NO `triggered` event (no Last-trigger
card, no sound cue)? The alternative is "no cooldown spent" = a warning on every recognition of that phrase.

## LESSONS PROPOSED
- SendInput's `INPUT` union must include MOUSEINPUT: measured sizeof(KEYBDINPUT)=24, key-only union=32,
  mi+ki=40 — a 32-byte INPUT makes `SendInput` return 0 (cbSize mismatch) and silently send nothing.
- `shlex.split(..., posix=True)` mangles Windows paths (`C:\tmp\a.txt` → `C:tmpa.txt`); `posix=False` keeps
  backslashes but also keeps the surrounding quotes, which must be stripped per token.
- An injectable seam in a function SIGNATURE (`send_key=keyboard.press_and_release`) binds at def time and
  defeats a conftest `monkeypatch`: resolve defaults inside the body (`send_key or …`) — the existing
  `no_real_io` guard only works because listener.py:264 resolves inside `__init__`.
- `urllib.parse.urlparse` accepts `https://` (netloc ""), `file:///c:/x` and `javascript:alert(1)`, so an
  http/https URL rule needs the explicit scheme + non-empty-netloc + no-whitespace checks.
```

## Item

ITEM: v3-15 Non-hotkey actions core (actions.py + Command/settings/listener/controller + test_command)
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

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v3-15-actions-core/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
