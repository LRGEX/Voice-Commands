# ADVERSARIAL MODE (second auditor)
Assume the change is hiding a defect. Hunt for what the builder's report does not say:
missing test coverage, scope creep beyond the defect's blast radius, behavior changes outside it,
and anything a standard audit would wave through. Same verdict contract as always.

# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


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

## Builder diff (f903afc378c63b44fdbc4c541cb466c79a08859d..eb835056ee5b5f675d46c6c1525d8fb586352584)

```
diff --git a/actions.py b/actions.py
new file mode 100644
index 0000000..bc59aa5
--- /dev/null
+++ b/actions.py
@@ -0,0 +1,301 @@
+"""
+The action a voice command runs when its phrase is recognised (v3-15).
+
+A command's `action_type` picks one of five actions:
+  hotkey  a keyboard shortcut, pressed with `keyboard.press_and_release`
+  media   one of the six Windows media keys, sent with Win32 `SendInput`
+  type    text, typed with Win32 `SendInput` as UTF-16 code units
+  launch  an executable (plus arguments), started with `subprocess.Popen`
+  url     an http(s) address, opened in the default browser
+
+Everything here is stdlib except the existing `keyboard` package. The real
+input/browser calls sit behind module-level seams (`_win32_send_input`,
+`_start_process`, `_open_default_browser`), and `execute()` takes every seam as
+a keyword argument: tests replace them (tests/conftest.py makes a real call a
+hard failure), and every default is resolved INSIDE the function body so a
+monkeypatch always intercepts.
+
+Win32 API used (all through ctypes, loaded with `use_last_error=True`):
+  user32.SendInput         https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-sendinput
+  user32.MapVirtualKeyW    https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-mapvirtualkeyw
+  INPUT / KEYBDINPUT /    https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-input
+  MOUSEINPUT / HARDWAREINPUT
+                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-keybdinput
+                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-mouseinput
+                           https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-hardwareinput
+  virtual-key codes        https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
+The INPUT union MUST carry MOUSEINPUT (the largest member): sizeof(INPUT) is 40
+bytes on 64-bit Windows, and a smaller cbSize makes SendInput return 0 without
+sending anything (measured: KEYBDINPUT alone = 24, key-only union = 32).
+"""
+
+import ctypes
+import os
+import shlex
+import subprocess
+import urllib.parse
+import webbrowser
+
+import keyboard
+
+# ---- the five action types ----------------------------------------------
+ACTION_HOTKEY = "hotkey"
+ACTION_MEDIA = "media"
+ACTION_TYPE = "type"
+ACTION_LAUNCH = "launch"
+ACTION_URL = "url"
+ACTION_TYPES = (ACTION_HOTKEY, ACTION_MEDIA, ACTION_TYPE, ACTION_LAUNCH,
+                ACTION_URL)
+
+# Virtual-key codes, https://learn.microsoft.com/en-us/windows/win32/inputdev/virtual-key-codes
+MEDIA_KEYS = {
+    "play_pause": 0xB3,       # VK_MEDIA_PLAY_PAUSE
+    "next_track": 0xB0,       # VK_MEDIA_NEXT_TRACK
+    "prev_track": 0xB1,       # VK_MEDIA_PREV_TRACK
+    "mute": 0xAD,             # VK_VOLUME_MUTE
+    "volume_up": 0xAF,        # VK_VOLUME_UP
+    "volume_down": 0xAE,      # VK_VOLUME_DOWN
+}
+MEDIA_LABELS = {
+    "play_pause": "Play / Pause",
+    "next_track": "Next track",
+    "prev_track": "Previous track",
+    "mute": "Mute",
+    "volume_up": "Volume up",
+    "volume_down": "Volume down",
+}
+TYPE_MAX_CHARS = 500
+
+# ---- Win32 SendInput ----------------------------------------------------
+INPUT_KEYBOARD = 1
+KEYEVENTF_EXTENDEDKEY = 0x0001
+KEYEVENTF_KEYUP = 0x0002
+KEYEVENTF_UNICODE = 0x0004
+MAPVK_VK_TO_VSC = 0
+# ULONG_PTR: pointer-sized, https://learn.microsoft.com/en-us/windows/win32/winprog/windows-data-types
+ULONG_PTR = (ctypes.c_ulonglong if ctypes.sizeof(ctypes.c_void_p) == 8
+             else ctypes.c_ulong)
+
+
+class MOUSEINPUT(ctypes.Structure):
+    _fields_ = (("dx", ctypes.c_long), ("dy", ctypes.c_long),
+                ("mouseData", ctypes.c_ulong), ("dwFlags", ctypes.c_ulong),
+                ("time", ctypes.c_ulong), ("dwExtraInfo", ULONG_PTR))
+
+
+class KEYBDINPUT(ctypes.Structure):
+    _fields_ = (("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
+                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
+                ("dwExtraInfo", ULONG_PTR))
+
+
+class HARDWAREINPUT(ctypes.Structure):
+    _fields_ = (("uMsg", ctypes.c_ulong), ("wParamL", ctypes.c_ushort),
+                ("wParamH", ctypes.c_ushort))
+
+
+class _INPUTUNION(ctypes.Union):
+    # MOUSEINPUT must be present: it is the union's largest member and sets
+    # sizeof(INPUT) == 40 on 64-bit Windows (SendInput rejects anything else).
+    _fields_ = (("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT))
+
+
+class INPUT(ctypes.Structure):
+    _fields_ = (("type", ctypes.c_ulong), ("u", _INPUTUNION))
+
+
+def _user32():
+    """user32 with explicit argtypes/restype (never a default-sized call)."""
+    user32 = ctypes.WinDLL("user32", use_last_error=True)
+    user32.SendInput.argtypes = (ctypes.c_uint, ctypes.POINTER(INPUT),
+                                 ctypes.c_int)
+    user32.SendInput.restype = ctypes.c_uint
+    user32.MapVirtualKeyW.argtypes = (ctypes.c_uint, ctypes.c_uint)
+    user32.MapVirtualKeyW.restype = ctypes.c_uint
+    return user32
+
+
+def _map_virtual_key(vk):
+    """The scan code of `vk` (MAPVK_VK_TO_VSC), for the extended-key flag."""
+    return _user32().MapVirtualKeyW(vk, MAPVK_VK_TO_VSC)
+
+
+def _win32_send_input(events):
+    """Send INPUT events; a partial send is an error, never silent."""
+    array = (INPUT * len(events))(*events)
+    sent = _user32().SendInput(len(events), array, ctypes.sizeof(INPUT))
+    if sent != len(events):
+        raise OSError(ctypes.get_last_error(),
+                      f"SendInput sent {sent} of {len(events)} events")
+
+
+def _key_event(vk, scan, flags):
+    event = INPUT()
+    event.type = INPUT_KEYBOARD
+    event.u.ki = KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0,
+                            dwExtraInfo=0)
+    return event
+
+
+def _send_media(vk):
+    """One media key: extended-key down + extended-key up."""
+    scan = _map_virtual_key(vk)
+    _win32_send_input([
+        _key_event(vk, scan, KEYEVENTF_EXTENDEDKEY),
+        _key_event(vk, scan, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP)])
+
+
+def _send_text(text):
+    """Type `text` as UTF-16 code units (layout-independent, no keyboard hook)."""
+    data = text.encode("utf-16-le")
+    events = []
+    for index in range(0, len(data), 2):
+        unit = int.from_bytes(data[index:index + 2], "little")
+        events.append(_key_event(0, unit, KEYEVENTF_UNICODE))
+        events.append(_key_event(0, unit, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))
+    _win32_send_input(events)
+
+
+# ---- process / browser defaults -----------------------------------------
+def _start_process(argv):
+    """Start `argv` without a shell (non-blocking, no quoting, no injection)."""
+    return subprocess.Popen(argv, shell=False)
+
+
+def _open_default_browser(url):
+    """Open `url` with the default browser (non-blocking)."""
+    return webbrowser.open(url)
+
+
+# ---- action rules (shared with settings.py) ------------------------------
+def parse_args(text):
+    """The argument tokens of a launch action; [] for "".
+
+    shlex.split(posix=False) keeps Windows backslashes intact but keeps the
+    surrounding double quotes, so they are stripped per token. An unclosed
+    quote is the caller's ValueError (settings.py reports it on Save).
+    """
+    tokens = shlex.split(text, posix=False)
+    return [token[1:-1] if len(token) >= 2 and token[0] == token[-1] == '"'
+            else token for token in tokens]
+
+
+def media_problem(value):
+    """None when `value` is one of MEDIA_KEYS, else the reason."""
+    if isinstance(value, str) and value in MEDIA_KEYS:
+        return None
+    return "must be one of " + ", ".join(MEDIA_KEYS)
+
+
+def type_problem(value):
+    """None when `value` is usable typed text, else the reason."""
+    if not isinstance(value, str):
+        return "must be text"
+    if not value:
+        return "must not be empty"
+    if "\x00" in value:
+        return "must not contain a NUL character"
+    if len(value) > TYPE_MAX_CHARS:
+        return f"must be at most {TYPE_MAX_CHARS} characters"
+    return None
+
+
+def launch_problem(value, *, check_exists=False):
+    """None when `value` is a usable executable path, else the reason.
+
+    `check_exists` is the Save/UI rule: the path must name a file RIGHT NOW.
+    load() leaves it off, so a moved exe does not delete the user's command
+    (the listener warns at fire time instead).
+    """
+    if not isinstance(value, str):
+        return "must be text"
+    if not value:
+        return "must not be empty"
+    if check_exists and not os.path.isfile(value):
+        return f"{value!r} is not an existing file"
+    return None
+
+
+def args_problem(value):
+    """None when `value` parses as launch arguments, else the reason."""
+    if not isinstance(value, str):
+        return "must be text"
+    try:
+        parse_args(value)
+    except ValueError as exc:
+        return f"is not a valid argument list ({exc})"
+    return None
+
+
+def url_problem(value):
+    """None when `value` is an http(s) URL with a host, else the reason.
+
+    urllib.parse.urlparse alone accepts "https://" (no host), "file:///c:/x"
+    and "javascript:alert(1)", so the scheme, the non-empty netloc and the
+    bad-character check are all load-bearing.
+    """
+    if not isinstance(value, str):
+        return "must be text"
+    if not value:
+        return "must not be empty"
+    if any(char.isspace() or ord(char) < 0x20 or ord(char) == 0x7F
+           for char in value):
+        return "must not contain spaces or control characters"
+    parsed = urllib.parse.urlparse(value)
+    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
+        return "must be an http:// or https:// address with a host"
+    return None
+
+
+def action_summary(command):
+    """A short human-readable label for the Activity tab and the command cards."""
+    action_type = command.action_type
+    if action_type == ACTION_MEDIA:
+        return MEDIA_LABELS.get(command.action_value, command.action_value)
+    if action_type == ACTION_TYPE:
+        return f'Type "{command.action_value}"'
+    if action_type == ACTION_LAUNCH:
+        return f"Launch {os.path.basename(command.action_value)}"
+    if action_type == ACTION_URL:
+        return f"Open {urllib.parse.urlparse(command.action_value).netloc}"
+    return command.hotkey
+
+
+def execute(command, *, send_key=None, send_media=None, send_text=None,
+            launch_proc=None, open_url=None):
+    """Run one command's action; inject any seam (defaults resolved HERE).
+
+    Raises ValueError / FileNotFoundError for an action that cannot run, so the
+    listener can warn instead of dying; never passes bad input to Popen or the
+    browser.
+    """
+    action_type = command.action_type
+    if action_type == ACTION_HOTKEY:
+        (send_key or keyboard.press_and_release)(command.hotkey)
+        return
+    if action_type == ACTION_MEDIA:
+        reason = media_problem(command.action_value)
+        if reason is not None:
+            raise ValueError(f"media action_value {reason}")
+        (send_media or _send_media)(MEDIA_KEYS[command.action_value])
+        return
+    if action_type == ACTION_TYPE:
+        reason = type_problem(command.action_value)
+        if reason is not None:
+            raise ValueError(f"type action_value {reason}")
+        (send_text or _send_text)(command.action_value)
+        return
+    if action_type == ACTION_LAUNCH:
+        reason = launch_problem(command.action_value, check_exists=True)
+        if reason is not None:
+            raise FileNotFoundError(f"launch action_value {reason}")
+        argv = [command.action_value, *parse_args(command.action_args)]
+        (launch_proc or _start_process)(argv)
+        return
+    if action_type == ACTION_URL:
+        reason = url_problem(command.action_value)
+        if reason is not None:
+            raise ValueError(f"url action_value {reason}")
+        (open_url or _open_default_browser)(command.action_value)
+        return
+    raise ValueError(f"unknown action_type {action_type!r}")
diff --git a/controller.py b/controller.py
index 02a2e39..4f949b8 100644
--- a/controller.py
+++ b/controller.py
@@ -30,6 +30,7 @@ import queue
 import threading
 import time
 
+import actions
 import autostart
 import global_hotkey
 import settings
@@ -43,6 +44,7 @@ LISTENER_THREAD = "vcv-listener"
 DISPATCH_THREAD = "vcv-dispatch"
 MODEL_THREAD = "vcv-model"
 SOUND_THREAD = "vcv-sound"     # the click: blocking SND_MEMORY, never the listener
+ACTION_TEST_THREAD = "vcv-action-test"   # the Test button's one action, never Tk
 HISTORY_SIZE = 50     # the window shows the newest 20 of these
 
 STATE_LISTENING = "listening"
@@ -67,7 +69,11 @@ def _command_rows(commands):
     return tuple({"phrase": command.phrase, "hotkey": command.hotkey,
                   "min_confidence": command.min_confidence,
                   "cooldown_sec": command.cooldown_sec,
-                  "apps": tuple(command.apps)}
+                  "apps": tuple(command.apps),
+                  "action_type": command.action_type,
+                  "action_value": command.action_value,
+                  "action_args": command.action_args,
+                  "action_label": actions.action_summary(command)}
                  for command in commands)
 
 
@@ -90,11 +96,14 @@ class AppController:
     autostart_key_path / autostart_value_name: the Run key to read and write.
     The real one by default; the tests pass their own key, so a test never
     touches the real HKCU Run key.
+    action_runner: (command) -> None for the commands' Test button (v3-15);
+    None runs actions.execute(command) with the real seams, so the tests inject
+    a recorder and never fire a real action (tests/conftest.py guards the rest).
     """
 
     def __init__(self, settings_path=None, listener_factory=None, model=None,
                  autostart_key_path=None, autostart_value_name=None,
-                 hotkey_factory=None):
+                 hotkey_factory=None, action_runner=None):
         self.settings_path = settings_path
         self._factory = listener_factory
         self.events = queue.Queue()
@@ -165,6 +174,10 @@ class AppController:
         # that play failed on, read and cleared by the window's render. A plain
         # attribute under no lock: the window shows the latest one and moves on.
         self.sound_test_error = None
+        # The commands' Test button (v3-15): its runner, and the last failure
+        # text its vcv-action-test thread wrote (read and cleared by the cards).
+        self._action_runner = action_runner
+        self.action_test_error = None
         # The global pause/resume hotkey (v3-12): its OWN lock, never taken
         # while holding _toggle_lock or _run_lock -- stopping the registration
         # joins the `vcv-hotkey` thread, which reaches this controller through
@@ -839,14 +852,20 @@ class AppController:
             self.state = STATE_LISTENING
             self.message = None
         elif kind == "triggered":
+            action_type = event.get("action_type", actions.ACTION_HOTKEY)
+            action_label = event.get("action_label", "")
             # The Activity tab's Last-trigger card needs when and which hotkey;
             # the tooltip keeps reading phrase + confidence only (L38).
             self.last_trigger = {"phrase": event["phrase"],
                                  "hotkey": event.get("hotkey"),
                                  "confidence": event["confidence"],
-                                 "time": time.time()}
+                                 "time": time.time(),
+                                 "action_type": action_type,
+                                 "action_label": action_label}
             self._remember(event["phrase"], event.get("hotkey"),
-                           event["confidence"], "fired")
+                           event["confidence"], "fired",
+                           action_type=action_type,
+                           action_label=action_label)
             if self.sound_on_trigger:
                 # A FIRED command only (an ignored one never reaches here) and
                 # its own daemon thread: `play_click()` is a blocking
@@ -868,7 +887,10 @@ class AppController:
             if event.get("reason") != "wrong-app":
                 self._remember(event["phrase"], event.get("hotkey"),
                                event.get("confidence"),
-                               f'ignored: {event.get("reason")}')
+                               f'ignored: {event.get("reason")}',
+                               action_type=event.get("action_type",
+                                                     actions.ACTION_HOTKEY),
+                               action_label=event.get("action_label", ""))
         elif kind == "error":
             self.state = STATE_ERROR
             self.message = event["message"]
@@ -929,10 +951,37 @@ class AppController:
         threading.Thread(target=self._play_click, name=SOUND_THREAD,
                          kwargs={"report": True}, daemon=True).start()
 
-    def _remember(self, phrase, hotkey, confidence, outcome):
+    def test_command(self, command):
+        """Run one command's action once (the cards' Test button, v3-15).
+
+        On its own `vcv-action-test` daemon thread, so a slow launch or browser
+        never blocks Tk and no run is restarted; a failure goes to
+        `action_test_error` (the card explains it) and notifies the window. It
+        never touches `history` or `last_trigger`: a Test is not a trigger.
+        """
+        if self._closed:
+            return
+        self.action_test_error = None
+        runner = self._action_runner
+        if runner is None:
+            runner = lambda command: actions.execute(command)
+        threading.Thread(target=self._run_test_action, args=(runner, command),
+                         name=ACTION_TEST_THREAD, daemon=True).start()
+
+    def _run_test_action(self, runner, command):
+        """On `vcv-action-test`: the action, its failure kept off the UI path."""
+        try:
+            runner(command)
+        except Exception as exc:              # noqa: BLE001 - never on Tk's thread
+            self.action_test_error = f"action: {exc}"
+            self._notify()
+
+    def _remember(self, phrase, hotkey, confidence, outcome, action_type="hotkey",
+                  action_label=""):
         """One bounded history row, under the lock snapshot() reads with."""
         entry = {"time": time.time(), "phrase": phrase, "hotkey": hotkey,
-                 "confidence": confidence, "outcome": outcome}
+                 "confidence": confidence, "outcome": outcome,
+                 "action_type": action_type, "action_label": action_label}
         with self._run_lock:
             self.history.append(entry)
 
diff --git a/listener.py b/listener.py
index 6062f32..6064dd4 100644
--- a/listener.py
+++ b/listener.py
@@ -48,6 +48,7 @@ import sys
 import threading
 import time
 
+import actions
 import foreground_app as foreground_app_module
 import keyboard
 import sounddevice as sd
@@ -134,10 +135,14 @@ def input_host_api():
 
 @dataclasses.dataclass(frozen=True)
 class Command:
-    """One trigger phrase, the hotkey it presses and the apps it fires in.
+    """One trigger phrase, the action it runs and the apps it fires in.
 
     `apps`: the foreground executables (basenames like "Wow.exe") this command
     may fire in, compared case-insensitively; () = any application (v3-10).
+    `action_type` / `action_value` / `action_args` (v3-15): the five action
+    types of actions.py. The defaults keep every old Command a hotkey command,
+    so a hotkey command still carries its short-cut in `hotkey` (and an empty
+    action_value); a non-hotkey command may leave `hotkey` empty.
     """
 
     phrase: str
@@ -145,6 +150,9 @@ class Command:
     min_confidence: float
     cooldown_sec: float
     apps: tuple[str, ...] = ()
+    action_type: str = actions.ACTION_HOTKEY
+    action_value: str = ""
+    action_args: str = ""
 
 
 def unknown_words(model, phrase):
@@ -230,7 +238,9 @@ class Listener:
 
     events: queue.Queue of plain dicts:
       {"type": "listening", "commands": [{"phrase": str, "hotkey": str}, ...]}
-      {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float}
+      {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float,
+       "action_type": str, "action_label": str}   (action_label: the card's
+       short label, e.g. "Play / Pause"; the action's own error is a warning)
       {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
        "reason": "low-confidence" | "cooldown" | "wrong-app"}
       {"type": "warning", "phrase": str | absent, "message": str}   (a
@@ -246,6 +256,9 @@ class Listener:
     today's single default command.
     audio_source: iterable of bytes chunks (the tests), or None for the real
     microphone. send_key: called with the hotkey string.
+    run_action: called with the command to run its action (v3-15); None runs
+    actions.execute(command, send_key=self._send_key), so every old test that
+    injects send_key keeps working.
     foreground_app: the probe that names the foreground executable for a
     command's `apps` gate; None means foreground_app.foreground_exe (the real
     Win32 call). It is only ever called for a command WITH apps, and only on
@@ -258,10 +271,13 @@ class Listener:
     def __init__(self, events=None, stop_event=None, send_key=None,
                  audio_source=None, model=None, commands=None,
                  mic_device=MIC_DEVICE, model_path=MODEL_PATH,
-                 foreground_app=None):
+                 foreground_app=None, run_action=None):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
+        self._run_action = (run_action if run_action is not None
+                            else lambda command: actions.execute(
+                                command, send_key=self._send_key))
         # Resolved HERE, not as a default argument: the parameter name would
         # shadow the module of the same name inside __init__ (v3-10).
         self._foreground_app = (foreground_app if foreground_app is not None
@@ -364,10 +380,21 @@ class Listener:
         if now - last_fire[command.phrase] <= command.cooldown_sec:
             self._ignore(command, conf, "cooldown")
             return
-        self._send_key(command.hotkey)
+        try:
+            self._run_action(command)
+        except Exception as exc:                      # noqa: BLE001 - a bad action is data
+            # A broken action (a deleted exe, a refused browser call) warns
+            # instead of killing the loop; the cooldown is spent so it warns at
+            # most once per window instead of on every recognition.
+            last_fire[command.phrase] = now
+            self.events.put({"type": "warning", "phrase": command.phrase,
+                             "message": str(exc)})
+            return
         last_fire[command.phrase] = now
         self.events.put({"type": "triggered", "phrase": command.phrase,
-                         "hotkey": command.hotkey, "confidence": conf})
+                         "hotkey": command.hotkey, "confidence": conf,
+                         "action_type": command.action_type,
+                         "action_label": actions.action_summary(command)})
 
     def _known_commands(self, model):
         """The commands whose every word this model knows; one warning each other.
diff --git a/self_test.py b/self_test.py
index 324c148..98548e3 100644
--- a/self_test.py
+++ b/self_test.py
@@ -61,7 +61,7 @@ def _check_imports():
     import importlib
 
     names = ("listener", "settings", "controller", "tray", "window",
-             "foreground_app", "global_hotkey",
+             "foreground_app", "global_hotkey", "actions",
              "instance_lock", "autostart", "keyboard", "quit_request",
              "version", "icons", "ui_theme", "sounds")
     for name in names:
diff --git a/settings.py b/settings.py
index 44812d4..d5ef225 100644
--- a/settings.py
+++ b/settings.py
@@ -25,6 +25,7 @@ import re
 
 import keyboard
 
+import actions
 import global_hotkey
 
 # Command (one phrase -> one hotkey) and the default command live in
@@ -211,39 +212,114 @@ def _apps_problem(apps):
     return None if not problems else "; ".join(problems)
 
 
+def _action_type_problem(value):
+    """The one action-type rule: one of actions.ACTION_TYPES."""
+    if isinstance(value, str) and value in actions.ACTION_TYPES:
+        return None
+    return "must be one of " + ", ".join(actions.ACTION_TYPES)
+
+
+def validate_action(action_type, hotkey, action_value, action_args="", *,
+                    check_exists=False):
+    """Every problem with one command's action fields; [] means it is usable.
+
+    The ONE rule load(), validate_command() (Save) and the v3-16 editor share,
+    per action type: a hotkey command keeps the keyboard short-cut rule; media
+    needs one of actions.MEDIA_KEYS; type needs non-empty text (at most
+    actions.TYPE_MAX_CHARS, no NUL); launch needs a path (and, with
+    `check_exists` on Save, an existing FILE -- load() leaves it off so a moved
+    exe does not delete the user's command); url needs http(s) with a host.
+    Problems are field-prefixed ("action_value: ..."), the v3-11 shape.
+    """
+    reason = _action_type_problem(action_type)
+    if reason is not None:
+        return [f"action_type: {reason}"]
+    if action_type == actions.ACTION_HOTKEY:
+        reason = _hotkey_problem(hotkey)
+        return [] if reason is None else [f"hotkey: {reason}"]
+    problems = []
+    if not isinstance(hotkey, str):
+        problems.append("hotkey: must be text")
+    if action_type == actions.ACTION_MEDIA:
+        reason = actions.media_problem(action_value)
+    elif action_type == actions.ACTION_TYPE:
+        reason = actions.type_problem(action_value)
+    elif action_type == actions.ACTION_LAUNCH:
+        reason = actions.launch_problem(action_value, check_exists=check_exists)
+    else:
+        reason = actions.url_problem(action_value)
+    if reason is not None:
+        problems.append(f"action_value: {reason}")
+    if not isinstance(action_args, str):
+        problems.append("action_args: must be text")
+    elif action_type == actions.ACTION_LAUNCH:
+        reason = actions.args_problem(action_args)
+        if reason is not None:
+            problems.append(f"action_args: {reason}")
+    return problems
+
+
 def _parse_command(index, entry):
     """(Command, None) or (None, 'commands[i]: <reason>') for one entry."""
     if not isinstance(entry, dict):
         return None, f"commands[{index}]: must be a JSON object"
-    checks = (("phrase", _phrase_problem), ("hotkey", _hotkey_problem),
-              ("min_confidence", _confidence_problem),
+    checks = (("phrase", _phrase_problem), ("min_confidence", _confidence_problem),
               ("cooldown_sec", _cooldown_problem))
     for name, problem in checks:
         reason = problem(entry.get(name))
         if reason is not None:
             return None, f"commands[{index}]: {name} {reason}"
+    # "action_type" is optional: an old file without it is a hotkey command
+    # (v3-15), so the short-cut rule below still applies to it unchanged.
+    action_type = entry.get("action_type", actions.ACTION_HOTKEY)
+    if action_type == actions.ACTION_HOTKEY:
+        reason = _hotkey_problem(entry.get("hotkey"))
+        if reason is not None:
+            return None, f"commands[{index}]: hotkey {reason}"
+        action_value = ""
+        action_args = ""
+        hotkey = entry["hotkey"]
+    else:
+        reason = _action_type_problem(action_type)
+        if reason is not None:
+            return None, f"commands[{index}]: action_type {reason}"
+        action_value = entry.get("action_value", "")
+        action_args = entry.get("action_args", "")
+        hotkey = entry.get("hotkey", "")
+        problems = validate_action(action_type, hotkey, action_value,
+                                   action_args)
+        if problems:
+            field, reason = problems[0].split(": ", 1)
+            return None, f"commands[{index}]: {field} {reason}"
     # "apps" is optional: an old file without the key (or with []) is ().
     apps = entry.get("apps", [])
     reason = _apps_problem(apps)
     if reason is not None:
         return None, f"commands[{index}]: apps {reason}"
-    return Command(phrase=entry["phrase"], hotkey=entry["hotkey"],
+    return Command(phrase=entry["phrase"], hotkey=hotkey,
                    min_confidence=entry["min_confidence"],
                    cooldown_sec=entry["cooldown_sec"],
-                   apps=tuple(apps)), None
+                   apps=tuple(apps), action_type=action_type,
+                   action_value=action_value, action_args=action_args), None
 
 
-def validate_command(command, others=()):
+def validate_command(command, others=(), *, check_exists=True):
     """Every problem with one command, field-prefixed; [] means it is usable.
 
     `others` are the commands that stay (the editor's other rows): a phrase may
     only be used once. Built from the same rules load() applies, so the editor
-    and the file can never disagree (v3-10 added `apps` to BOTH).
+    and the file can never disagree (v3-10 added `apps` to BOTH; v3-15 added
+    the action fields). `check_exists` is on for a Save (a launch path must be
+    a file now) and off for load() (a moved exe keeps its command).
     """
     problems = []
-    checks = (("phrase", _phrase_problem, command.phrase),
-              ("hotkey", _hotkey_problem, command.hotkey),
-              ("min_confidence", _confidence_problem, command.min_confidence),
+    reason = _phrase_problem(command.phrase)
+    if reason is not None:
+        problems.append(f"phrase: {reason}")
+    problems.extend(validate_action(command.action_type, command.hotkey,
+                                    command.action_value, command.action_args,
+                                    check_exists=check_exists))
+    checks = (("min_confidence", _confidence_problem, command.min_confidence),
               ("cooldown_sec", _cooldown_problem, command.cooldown_sec),
               ("apps", _apps_problem, command.apps))
     for name, problem, value in checks:
diff --git a/tests/conftest.py b/tests/conftest.py
index 7847081..cb1e724 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -73,6 +73,37 @@ def no_real_hotkey(monkeypatch):
     assert touched == [], f"real RegisterHotKey used: {touched}"
 
 
+@pytest.fixture(autouse=True)
+def no_real_action(monkeypatch):
+    """A test may never fire a real media key, typed text, process or browser.
+
+    Every action test injects its own seams (or patches one of the module
+    seams itself); this is the safety net for the one that forgets: the real
+    `actions._win32_send_input`, `_start_process` and `_open_default_browser`
+    refuse and the teardown fails the test loudly. The import is guarded so a
+    tree without actions.py (the fail-before run, where this conftest is copied
+    but the new module is not) still loads. `touched` and the original callables
+    are yielded for the guard's own canary test; a normal test never uses them.
+    """
+    guard = {"touched": [], "originals": {}}
+    try:
+        import actions
+    except ImportError:                    # nothing to guard yet
+        yield guard
+        return
+
+    def forbidden(*args, **kwargs):
+        guard["touched"].append((args, kwargs))
+        raise AssertionError(
+            "tests must inject an action seam (no real key/media/launch/browser)")
+
+    for name in ("_win32_send_input", "_start_process", "_open_default_browser"):
+        guard["originals"][name] = getattr(actions, name)
+        monkeypatch.setattr(actions, name, forbidden)
+    yield guard
+    assert guard["touched"] == [], f"real action used: {guard['touched']}"
+
+
 TCL_INIT_ATTEMPTS = 5
 TCL_INIT_MARKER = "Can't find a usable"     # init.tcl / tk.tcl, see retry_tcl_init
 
diff --git a/tests/test_actions_core.py b/tests/test_actions_core.py
new file mode 100644
index 0000000..7a8fecd
--- /dev/null
+++ b/tests/test_actions_core.py
@@ -0,0 +1,539 @@
+"""Non-hotkey actions (v3-15): actions.py, the Command fields, settings rules,
+the Listener dispatch and the controller's test_command.
+
+Everything is real: the real Vosk model and fixtures, the real settings.load and
+the real action validation. Only the four side-effect seams (key sender, media,
+text, process, browser) are injected, and tests/conftest.py's `no_real_action`
+guard turns an un-injected real call into a failure -- no test fires a media
+key, types on the desktop, starts a process or opens a browser tab.
+
+`actions.py` is imported through `actions_module()`, never at module level: the
+runner's fail-before run copies this file onto the pre-fix tree, where the new
+module does not exist, and the regression test must fail on its FIRST
+pre-existing asserts (settings.load's errors/phrases), never on a load error.
+"""
+
+import ctypes
+import itertools
+import json
+import os
+import queue
+import threading
+import wave
+from pathlib import Path
+
+import pytest
+
+import app_helpers
+import settings
+from listener import Command, Listener
+
+FIXTURES = Path(__file__).parent / "fixtures"
+BLOCK = 16000
+
+
+def actions_module():
+    """Import the new module, or fail as a plain assertion (no load-error text)."""
+    import importlib
+
+    try:
+        return importlib.import_module("actions")
+    except Exception:                      # noqa: BLE001 - absent module = not built
+        raise pytest.fail.Exception("actions.py is not built yet") from None
+
+
+def wav_chunks(name):
+    with wave.open(str(FIXTURES / name), "rb") as handle:
+        data = handle.readframes(handle.getnframes())
+    for start in range(0, len(data), BLOCK):
+        yield data[start:start + BLOCK]
+
+
+def chained(*names):
+    return itertools.chain.from_iterable(wav_chunks(name) for name in names)
+
+
+def drain(events):
+    items = []
+    while True:
+        try:
+            items.append(events.get_nowait())
+        except queue.Empty:
+            return items
+
+
+class Actions:
+    """The recording run_action seam: never fires anything, counts the calls."""
+
+    def __init__(self, fail_first=False):
+        self.calls = []
+        self.fail_first = fail_first
+
+    def __call__(self, command):
+        self.calls.append((command.phrase, command.action_type))
+        if self.fail_first and len(self.calls) == 1:
+            raise OSError("the action blew up")
+
+
+def run_listener(chunks, model, commands, run_action=None, send_key=None):
+    events = queue.Queue()
+    kwargs = {}
+    if run_action is not None:
+        kwargs["run_action"] = run_action
+    Listener(events=events, stop_event=threading.Event(),
+             send_key=send_key if send_key is not None else (lambda hotkey: None),
+             audio_source=chunks, model=model, commands=commands,
+             **kwargs).run()
+    return drain(events)
+
+
+def of_type(events, kind):
+    return [event for event in events if event["type"] == kind]
+
+
+def command_dict(phrase, **overrides):
+    command = {"phrase": phrase, "min_confidence": 0.9, "cooldown_sec": 3}
+    command.update(overrides)
+    return command
+
+
+def write_entries(tmp_path, commands):
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
+    return path
+
+
+def load_entries(tmp_path, commands):
+    return settings.load(write_entries(tmp_path, commands))
+
+
+# ---- the regression ------------------------------------------------------
+
+def test_V315_REG_non_hotkey_commands_load_and_dispatch(tmp_path, model):
+    """REGRESSION: V315_REG - all four non-hotkey commands load and run."""
+    exe = tmp_path / "tool.exe"
+    exe.write_text("", encoding="utf-8")
+    path = write_entries(tmp_path, [
+        command_dict("discord clip that", action_type="media",
+                     action_value="play_pause"),
+        command_dict("play some music", action_type="type",
+                     action_value="hello world"),
+        command_dict("the weather is nice today", action_type="launch",
+                     action_value=str(exe), action_args='--name "two words"'),
+    ])
+    url_path = tmp_path / "url.json"
+    url_path.write_text(json.dumps({"commands": [
+        command_dict("discord clip that", action_type="url",
+                     action_value="https://example.com/page")]}),
+        encoding="utf-8")
+
+    config, errors = settings.load(path)
+    url_config, url_errors = settings.load(url_path)
+
+    # Pre-existing observables FIRST (L62): pre-fix, load() drops every entry
+    # (each has no hotkey) and falls back to the default command.
+    assert errors == []
+    assert url_errors == []
+    assert [command.phrase for command in config.commands] == [
+        "discord clip that", "play some music", "the weather is nice today"]
+    assert [(command.action_type, command.action_value)
+            for command in config.commands] == [
+        ("media", "play_pause"), ("type", "hello world"),
+        ("launch", str(exe))]
+    assert [(command.action_type, command.action_value)
+            for command in url_config.commands] == [
+        ("url", "https://example.com/page")]
+
+    # Run 1: media then type, on the real fixtures.
+    actions = Actions()
+    events = run_listener(chained("phrase_then_b.wav"), model,
+                          config.commands[:2], actions)
+    triggered = of_type(events, "triggered")
+    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
+            for event in triggered] == [
+        ("discord clip that", "media", "Play / Pause"),
+        ("play some music", "type", 'Type "hello world"'),
+    ]
+    assert actions.calls == [("discord clip that", "media"),
+                             ("play some music", "type")]
+
+    # Run 2: launch.
+    actions = Actions()
+    events = run_listener(wav_chunks("other.wav"), model,
+                          [config.commands[2]], actions)
+    triggered = of_type(events, "triggered")
+    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
+            for event in triggered] == [
+        ("the weather is nice today", "launch", "Launch tool.exe")]
+    assert actions.calls == [("the weather is nice today", "launch")]
+
+    # Run 3: url.
+    actions = Actions()
+    events = run_listener(wav_chunks("phrase.wav"), model,
+                          url_config.commands, actions)
+    triggered = of_type(events, "triggered")
+    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
+            for event in triggered] == [
+        ("discord clip that", "url", "Open example.com")]
+    assert actions.calls == [("discord clip that", "url")]
+    assert [event["hotkey"] for event in triggered] == [""]
+
+
+# ---- backward compatibility ---------------------------------------------
+
+def test_a_legacy_hotkey_file_still_fires_through_send_key(tmp_path, model):
+    """No action keys in the file: a hotkey command, exactly as before."""
+    path = write_entries(tmp_path, [{
+        "phrase": "discord clip that", "hotkey": "alt+c",
+        "min_confidence": 0.9, "cooldown_sec": 3}])
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    command = config.commands[0]
+    assert (command.action_type, command.action_value, command.action_args) == \
+        ("hotkey", "", "")
+    sent = []
+    events = run_listener(wav_chunks("phrase.wav"), model, [command],
+                          send_key=sent.append)
+    triggered = of_type(events, "triggered")
+    assert [event.get("action_label") for event in triggered] == ["alt+c"]
+    assert [event.get("action_type") for event in triggered] == ["hotkey"]
+    assert sent == ["alt+c"]
+
+
+# ---- validation ----------------------------------------------------------
+
+def test_unknown_action_type_is_dropped_by_name(tmp_path):
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", hotkey="alt+c"),
+        command_dict("play some music", action_type="macro",
+                     action_value="whatever"),
+    ])
+
+    assert errors == ["commands[1]: action_type must be one of "
+                      "hotkey, media, type, launch, url"]
+    assert [command.phrase for command in config.commands] == ["discord clip that"]
+
+
+@pytest.mark.parametrize("value", ["", "play", "PLAY_PAUSE", 5, None])
+def test_an_invalid_media_key_is_dropped(tmp_path, value):
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", hotkey="alt+c"),
+        command_dict("play some music", action_type="media", action_value=value),
+    ])
+
+    assert errors == ["commands[1]: action_value must be one of "
+                      "play_pause, next_track, prev_track, mute, volume_up, "
+                      "volume_down"]
+    assert len(config.commands) == 1
+
+
+@pytest.mark.parametrize("value, reason", [
+    ("", "must not be empty"),
+    ("a" * 501, "must be at most 500 characters"),
+    ("bad\x00text", "must not contain a NUL character"),
+    (5, "must be text"),
+])
+def test_invalid_type_text_is_dropped(tmp_path, value, reason):
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", hotkey="alt+c"),
+        command_dict("play some music", action_type="type", action_value=value),
+    ])
+
+    assert errors == [f"commands[1]: action_value {reason}"]
+    assert len(config.commands) == 1
+
+
+def test_a_missing_launch_file_loads_but_a_save_rejects_it(tmp_path):
+    missing = tmp_path / "gone.exe"
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", action_type="launch",
+                     action_value=str(missing)),
+    ])
+
+    assert errors == []
+    command = config.commands[0]
+    assert command.action_value == str(missing)
+    assert settings.validate_action("launch", "", str(missing),
+                                    check_exists=False) == []
+    assert settings.validate_command(command, check_exists=False) == []
+    assert settings.validate_command(command) == [
+        f"action_value: {str(missing)!r} is not an existing file"]
+    assert settings.validate_action("launch", "", str(tmp_path),
+                                    check_exists=True) == [
+        f"action_value: {str(tmp_path)!r} is not an existing file"]
+
+
+def test_unclosed_launch_arguments_are_rejected(tmp_path):
+    exe = tmp_path / "tool.exe"
+    exe.write_text("", encoding="utf-8")
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", hotkey="alt+c"),
+        command_dict("play some music", action_type="launch",
+                     action_value=str(exe), action_args='--name "unclosed'),
+    ])
+
+    assert errors == ["commands[1]: action_args is not a valid argument list "
+                      "(No closing quotation)"]
+    assert [command.phrase for command in config.commands] == ["discord clip that"]
+
+
+@pytest.mark.parametrize("value, reason", [
+    ("https://", "must be an http:// or https:// address with a host"),
+    ("file:///c:/x", "must be an http:// or https:// address with a host"),
+    ("javascript:alert(1)",
+     "must be an http:// or https:// address with a host"),
+    ("https://exa mple.com", "must not contain spaces or control characters"),
+    ("", "must not be empty"),
+])
+def test_invalid_urls_are_rejected(tmp_path, value, reason):
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", hotkey="alt+c"),
+        command_dict("play some music", action_type="url", action_value=value),
+    ])
+
+    assert errors == [f"commands[1]: action_value {reason}"]
+    assert len(config.commands) == 1
+
+
+@pytest.mark.parametrize("value", ["http://example.com", "HTTPS://example.com/x"])
+def test_http_and_https_urls_are_accepted(tmp_path, value):
+    config, errors = load_entries(tmp_path, [
+        command_dict("discord clip that", action_type="url", action_value=value),
+    ])
+
+    assert errors == []
+    assert config.commands[0].action_value == value
+
+
+# ---- actions.execute -----------------------------------------------------
+
+def test_execute_dispatches_each_action_to_its_seam(tmp_path):
+    actions = actions_module()
+    exe = tmp_path / "tool.exe"
+    exe.write_text("", encoding="utf-8")
+    recorded = {}
+
+    def seam(name):
+        def record(value):
+            recorded[name] = value
+        return record
+
+    actions.execute(Command("discord clip that", "alt+c", 0.9, 3),
+                    send_key=seam("key"))
+    actions.execute(Command("play some music", "", 0.9, 3,
+                            action_type="media", action_value="next_track"),
+                    send_media=seam("media"))
+    actions.execute(Command("the weather is nice today", "", 0.9, 3,
+                            action_type="type", action_value="hello"),
+                    send_text=seam("text"))
+    actions.execute(Command("discord clip that now", "", 0.9, 3,
+                            action_type="launch", action_value=str(exe),
+                            action_args='--name "two words"'),
+                    launch_proc=seam("launch"))
+    actions.execute(Command("open the site", "", 0.9, 3,
+                            action_type="url",
+                            action_value="https://example.com/page"),
+                    open_url=seam("url"))
+
+    assert recorded == {
+        "key": "alt+c",
+        "media": 0xB0,
+        "text": "hello",
+        "launch": [str(exe), "--name", "two words"],
+        "url": "https://example.com/page",
+    }
+
+
+def test_execute_rejects_bad_input_before_any_seam(tmp_path):
+    actions = actions_module()
+    recorded = []
+
+    def seam(value):
+        recorded.append(value)
+
+    with pytest.raises(ValueError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="media",
+                                action_value="play"), send_media=seam)
+    with pytest.raises(ValueError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="type",
+                                action_value="bad\x00text"), send_text=seam)
+    with pytest.raises(ValueError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="type",
+                                action_value=""), send_text=seam)
+    with pytest.raises(FileNotFoundError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="launch",
+                                action_value=str(tmp_path / "gone.exe")),
+                        launch_proc=seam)
+    with pytest.raises(ValueError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="url",
+                                action_value="file:///c:/x"), open_url=seam)
+    with pytest.raises(ValueError):
+        actions.execute(Command("a b", "", 0.9, 3, action_type="bogus"),
+                        send_key=seam)
+    assert recorded == []
+
+
+def test_the_input_struct_is_40_bytes_on_64_bit():
+    """MOUSEINPUT in the union: a smaller cbSize makes SendInput send nothing."""
+    actions = actions_module()
+    if ctypes.sizeof(ctypes.c_void_p) == 8:
+        assert ctypes.sizeof(actions.INPUT) == 40
+
+
+def test_media_action_uses_the_exact_vk_and_an_extended_keyup(monkeypatch):
+    actions = actions_module()
+    monkeypatch.setattr(actions, "_map_virtual_key", lambda vk: 0x42)
+    sent = []
+    monkeypatch.setattr(actions, "_win32_send_input", sent.extend)
+
+    for name, vk in actions.MEDIA_KEYS.items():
+        sent.clear()
+        actions.execute(Command("play some music", "", 0.9, 3,
+                                action_type="media", action_value=name))
+        assert [event.u.ki.wVk for event in sent] == [vk, vk], name
+        assert [event.u.ki.wScan for event in sent] == [0x42, 0x42], name
+        assert [event.u.ki.dwFlags for event in sent] == [0x0001, 0x0003], name
+        assert [event.type for event in sent] == [1, 1], name
+
+
+def test_type_action_sends_utf16_code_units(monkeypatch):
+    actions = actions_module()
+    sent = []
+    monkeypatch.setattr(actions, "_win32_send_input", sent.extend)
+
+    actions.execute(Command("play some music", "", 0.9, 3,
+                            action_type="type", action_value="A\U0001F600"))
+
+    # "A" then the surrogate pair, each down then up, layout-independent.
+    assert [event.u.ki.wScan for event in sent] == [
+        0x41, 0x41, 0xD83D, 0xD83D, 0xDE00, 0xDE00]
+    assert [event.u.ki.dwFlags for event in sent] == [
+        0x0004, 0x0006, 0x0004, 0x0006, 0x0004, 0x0006]
+    assert [event.u.ki.wVk for event in sent] == [0] * 6
+
+
+def test_launch_starts_the_argv_without_a_shell(no_real_action, monkeypatch):
+    actions = actions_module()
+    recorded = {}
+
+    def fake_popen(argv, **kwargs):
+        recorded["argv"] = argv
+        recorded["kwargs"] = kwargs
+        return None
+
+    monkeypatch.setattr(actions.subprocess, "Popen", fake_popen)
+    # The REAL _start_process (the guard holds the original callable): the
+    # product function must pass shell=False, never shell=True.
+    no_real_action["originals"]["_start_process"](
+        ["C:\\tool.exe", "--flag", "two words"])
+
+    assert recorded["argv"] == ["C:\\tool.exe", "--flag", "two words"]
+    assert recorded["kwargs"]["shell"] is False
+
+
+def test_the_no_real_action_guard_refuses_an_uninjected_call(no_real_action):
+    """Canary: a defaulted execute() reaches the guard, it never really opens."""
+    actions = actions_module()
+    with pytest.raises(AssertionError):
+        actions.execute(Command("open the site", "", 0.9, 3,
+                                action_type="url",
+                                action_value="https://example.com"))
+    no_real_action["touched"].clear()      # the guard DID catch it (proven above)
+
+
+# ---- listener resilience -------------------------------------------------
+
+def test_a_failing_action_warns_and_the_listener_keeps_firing(model):
+    actions = Actions(fail_first=True)
+    command = Command("discord clip that", "", 0.9, 0, action_type="url",
+                      action_value="https://example.com")
+
+    events = run_listener(wav_chunks("phrase_twice.wav"), model, [command],
+                          actions)
+
+    warnings = of_type(events, "warning")
+    assert len(warnings) == 1
+    assert warnings[0]["phrase"] == "discord clip that"
+    assert "the action blew up" in warnings[0]["message"]
+    assert [event["phrase"] for event in of_type(events, "triggered")] == [
+        "discord clip that"]
+    assert len(actions.calls) == 2        # the loop survived for the repeat
+
+
+# ---- the controller ------------------------------------------------------
+
+def test_snapshot_and_history_carry_the_action(tmp_path, model):
+    path = write_entries(tmp_path, [
+        command_dict("discord clip that", action_type="media",
+                     action_value="play_pause")])
+    controller = app_helpers.make_controller(path, model)
+    try:
+        controller.start_listener()
+        assert app_helpers.wait_until(lambda: controller.commands)
+        row = controller.snapshot()["commands"][0]
+        assert (row["action_type"], row["action_value"], row["action_label"]) == \
+            ("media", "play_pause", "Play / Pause")
+
+        controller.events.put({"type": "triggered", "phrase": "discord clip that",
+                               "hotkey": "", "confidence": 1.0,
+                               "action_type": "media",
+                               "action_label": "Play / Pause"})
+        assert app_helpers.wait_until(lambda: controller.history)
+        entry = controller.snapshot()["history"][-1]
+        assert (entry["action_type"], entry["action_label"]) == \
+            ("media", "Play / Pause")
+        assert controller.snapshot()["last_trigger"]["action_type"] == "media"
+
+        # An event from an older listener (no action keys) still lands cleanly.
+        controller.events.put({"type": "triggered", "phrase": "play some music",
+                               "hotkey": "alt+c", "confidence": 0.9})
+        assert app_helpers.wait_until(lambda: len(controller.history) == 2)
+        entry = controller.snapshot()["history"][-1]
+        assert (entry["action_type"], entry["action_label"]) == ("hotkey", "")
+    finally:
+        controller.exit()
+
+
+def test_test_command_runs_off_thread_without_a_trigger(tmp_path):
+    controller_module = app_helpers.tray_module("controller")
+    seen = {}
+
+    def runner(command):
+        seen["thread"] = threading.current_thread().name
+        seen["command"] = command
+
+    controller = controller_module.AppController(
+        settings_path=tmp_path / "settings.json", action_runner=runner)
+    try:
+        command = Command("discord clip that", "", 0.9, 3,
+                          action_type="media", action_value="mute")
+        controller.test_command(command)
+
+        assert app_helpers.wait_until(lambda: "command" in seen)
+        assert seen["thread"] == "vcv-action-test"
+        assert seen["command"] is command
+        assert list(controller.history) == []
+        assert controller.last_trigger is None
+        assert controller.action_test_error is None
+    finally:
+        controller.exit()
+
+
+def test_test_command_reports_a_failure(tmp_path):
+    controller_module = app_helpers.tray_module("controller")
+
+    def runner(command):
+        raise OSError("no browser here")
+
+    controller = controller_module.AppController(
+        settings_path=tmp_path / "settings.json", action_runner=runner)
+    try:
+        controller.test_command(Command("open the site", "", 0.9, 3,
+                                        action_type="url",
+                                        action_value="https://example.com"))
+        assert app_helpers.wait_until(lambda: controller.action_test_error)
+        assert "no browser here" in controller.action_test_error
+    finally:
+        controller.exit()
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index f113c97..d570c1c 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -19,7 +19,8 @@ import editor_helpers
 PHRASE = "discord clip that"
 ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
+                "action_type": "hotkey", "action_value": "", "action_args": ""}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                                "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index f6ac211..a399204 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -26,7 +26,8 @@ import editor_helpers
 PHRASE = "discord clip that"
 EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
+                "action_type": "hotkey", "action_value": "", "action_args": ""}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
                                "min_confidence": 0.9, "cooldown_sec": 3,
                                "apps": []}]
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index b32ada4..ee92a29 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -42,7 +42,8 @@ REPO_ROOT = Path(__file__).resolve().parents[1]
 
 MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": [],
+                "action_type": "hotkey", "action_value": "", "action_args": ""}]
 MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")
 
 
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index b3ec11b..cb8b6a5 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -16,12 +16,12 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
                     "customtkinter"]
 # import name -> distribution name, only where they differ
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
-PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "widgets.py",
+PRODUCT_MODULES = ["app.py", "actions.py", "self_test.py", "tray.py", "window.py", "widgets.py",
                    "controller.py", "listener.py", "settings.py",
                    "foreground_app.py", "global_hotkey.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
                    "version.py", "icons.py", "ui_theme.py", "sounds.py"]
-LOCAL_MODULES = {"app", "autostart", "controller", "foreground_app", "global_hotkey",
+LOCAL_MODULES = {"app", "actions", "autostart", "controller", "foreground_app", "global_hotkey",
                  "icons", "instance_lock", "listener", "model_locator",
                  "quit_request", "self_test", "settings", "sounds", "tray",
                  "ui_theme", "version", "widgets", "window"}
```

## Gate 1 decision (Architect)

APPROVE — clean re-run plan; pre-fix assertion failure and `-k` fix on `710bac70` are both measured, scope matches `item.md`.

Builder notes:
1. Answer to Investigator question: YES — cherry-pick `710bac70` cleanly onto `dev` with no product changes (assuming all checks stay green), and record the `window.py:_form_command` / `_update_form` (`by_field`) action-field loss in `DOCS FOR ARCHITECT` for `v3-16-actions-ui` rather than touching `window.py` here.
2. Emit the exact corrected commands in the result:
   - `REGRESSION: V315_REG`
   - `REGRESSION-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py -k V315_REG`
   - `NEW-TESTS-CMD: py -3 -m pytest -rf -q tests/test_actions_core.py`
   Verify `-k V315_REG` selects exactly 1 test (`1 passed, 31 deselected`) and run the full suite `py -3 -m pytest -rf -q` after the cherry-pick.
3. Because the parent run escalated before audit, auditors will review the cherry-picked `710bac70` fresh against `item.md` and the prior Gate 1 notes (`.forge/items/v3-15-actions-core/02-gate1.decision.md`). Keep `window.py`, `tray.py`, `CLAUDE.md`, and `.forge/**` untouched.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `04-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L55 A timing budget is a same-run RATIO or a worker-held Event barrier + positive control, never an absolute ms bound
  (1 ms failed at 1.15 ms under CPU load while the ratio stayed 7 %). Cut a stress loop only with a mutation it still
  catches (10→3 saves lost the catch). (v3-00)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).