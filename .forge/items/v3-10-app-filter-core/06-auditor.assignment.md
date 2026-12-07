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

ITEM: v3-10 Per-command foreground app filter (core: Win32 foreground exe + settings + listener + controller)
TIER: 1
KIND: code
NEW-CODE: true
USER-SPEC: user 2026-12-07 I46 (locked): per-command optional `apps` list of foreground executable names (e.g. `["Wow.exe"]`, empty = any app). When a phrase is recognised while the foreground window's exe is not in `command.apps` (case-insensitive), do not send the hotkey and do not consume cooldown; stay silent in Activity Recent. Recognition grammar, confidence cutoff, and cooldown logic are unchanged.
TEST-CMD: py -3 -m pytest -q

SYMPTOM:
Every voice command currently fires regardless of which Windows application is in the foreground. Users who only want a clip hotkey (e.g. "discord clip that" → Alt+C) to fire while gaming (e.g. `Wow.exe`) get accidental triggers when browsing or chatting outside the game.

WANTED:
1. New stdlib-only module `foreground_app.py`:
   - `foreground_exe() -> str | None`: uses `ctypes.windll.user32.GetForegroundWindow`, `GetWindowThreadProcessId`, `ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)`, `QueryFullProcessImageNameW`, and `CloseHandle` (always closed in `finally`) to return the foreground window's executable basename (e.g. `"Wow.exe"`), or `None` when there is no foreground window, PID is 0, or access fails (never raises). Cite MSDN URLs for every new Win32 API call.
   - `running_app_names() -> list[str]`: enumerates visible top-level windows via `EnumWindows` + `IsWindowVisible` (skipping zero-title windows and this process's own PID) and returns a sorted, case-insensitively deduplicated list of executable basenames (for `v3-11-app-filter-ui` to reuse). Never raises.
2. `listener.py`:
   - Add `apps: tuple[str, ...] = ()` to `Command` (default empty tuple so existing callers and tests stay unchanged and `Command` stays frozen/hashable).
   - Add injectable `foreground_app=None` parameter to `Listener.__init__` (defaults to `foreground_app.foreground_exe`).
   - In `Listener._accept`, AFTER exact phrase match and `conf < command.min_confidence`, and BEFORE the cooldown check and `send_key`: if `command.apps` is non-empty, call `self._foreground_app()`. If the returned name is `None` or its `.lower()` is not in `{a.lower() for a in command.apps}`, emit `{"type": "ignored", "phrase": command.phrase, "hotkey": command.hotkey, "confidence": conf, "reason": "wrong-app"}` and return WITHOUT calling `send_key` and WITHOUT updating `last_fire[command.phrase]`.
   - When `command.apps` is empty, do NOT call `self._foreground_app()` and preserve today's exact behaviour.
3. `settings.py`:
   - Support optional `"apps"` per command in `settings.json`: absent or `[]` loads as `()`.
   - Validation: `"apps"` must be a JSON list of non-empty strings; each entry must be a plain executable basename (stripped, no leading/trailing whitespace, no `/` or `\` or `:`, no empty/whitespace-only string, max 128 chars). Reject duplicates (case-insensitive) or invalid entries cleanly with clear error messages (same style as `_phrase_problem` / `_hotkey_problem`), and provide a reusable `validate_apps(apps)` helper for `v3-11-app-filter-ui`.
   - Backward compatibility: existing `settings.json` files without `"apps"` load with zero errors and `apps=()`. Saving writes `"apps": [...]` via `dataclasses.asdict` and round-trips cleanly.
4. `controller.py`:
   - Include `"apps": command.apps` in `_command_rows(commands)` so `snapshot()["commands"]` exposes it for the UI.
   - Ensure changing a command's `apps` triggers a listener restart on Save (verify existing `config.commands != running_config.commands` comparison already covers `Command.apps` since it is a dataclass field; pin it with a test).
   - Confirm `ignored` events (`reason == "wrong-app"`) do NOT appear in `snapshot()["history"]` (stay silent in Activity Recent) and do NOT fire sound-on-trigger.

SCOPE: `foreground_app.py`, `listener.py`, `settings.py`, `controller.py`, tests. No UI changes (`window.py`, `tray.py` untouched).

TESTS (real Vosk model + real `ctypes` Win32 calls; no fake catch-alls; no mic, no real keys, no visible window):
- `foreground_app.foreground_exe()` on live Windows returns `str | None` without raising; unit tests with injectable/mocked Win32 handle failure (`hwnd=0`, `OpenProcess` returning 0 / access denied, `CloseHandle` always called).
- `settings.py`: old `settings.json` without `apps` loads cleanly (`apps=()`), round-trip save/load with `apps=("Wow.exe", "Discord.exe")`, rejects non-list, non-string entry, path separator (`C:\Wow.exe`, `a/b.exe`), empty/whitespace entry, and case-insensitive duplicates.
- `listener.py` (real Vosk WAV fixture + injectable `foreground_app` + injectable `send_key`):
  - **REGRESSION**: command with `apps=("Wow.exe",)` spoken while `foreground_app` returns `"chrome.exe"` does NOT send hotkey, emits `ignored` with `reason="wrong-app"`, does NOT consume cooldown (speaking again immediately when `foreground_app` returns `"wow.exe"` — case-insensitive — fires the hotkey).
  - `foreground_app` returning `None` blocks a filtered command and does not consume cooldown.
  - Command with `apps=()` fires regardless of foreground app and does not call `foreground_app`.
- `controller.py`: `snapshot()["commands"][0]["apps"]` carries `apps`; `wrong-app` ignored event leaves `history` empty and plays no sound; changing only `apps` on save restarts the listener.

OUT OF SCOPE: UI (`window.py`, `tray.py`), pause hotkey (`v3-12`), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: tests import the REAL libraries; cite MSDN URLs for every new Win32 API call; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (ea2ac7a08e648008b08b2305d1b58681ffbd4990..252f2eb3595897bd162c7fe70145c7deba4bb41e)

```
diff --git a/controller.py b/controller.py
index 6a6b4c7..401d078 100644
--- a/controller.py
+++ b/controller.py
@@ -63,7 +63,8 @@ def _command_rows(commands):
     """The window's plain-data copy of the commands, one dict per command."""
     return tuple({"phrase": command.phrase, "hotkey": command.hotkey,
                   "min_confidence": command.min_confidence,
-                  "cooldown_sec": command.cooldown_sec}
+                  "cooldown_sec": command.cooldown_sec,
+                  "apps": tuple(command.apps)}
                  for command in commands)
 
 
@@ -723,9 +724,13 @@ class AppController:
         elif kind == "ignored":
             # The reason and the confidence come from the listener's event; the
             # window shows "-" when a run does not carry a confidence (v0-05).
-            self._remember(event["phrase"], event.get("hotkey"),
-                           event.get("confidence"),
-                           f'ignored: {event.get("reason")}')
+            # A wrong-app phrase (v3-10) stays silent in Activity Recent: it
+            # never fired and never will until the foreground app matches, so
+            # it is not a history row (cooldown/low-confidence rows are).
+            if event.get("reason") != "wrong-app":
+                self._remember(event["phrase"], event.get("hotkey"),
+                               event.get("confidence"),
+                               f'ignored: {event.get("reason")}')
         elif kind == "error":
             self.state = STATE_ERROR
             self.message = event["message"]
diff --git a/foreground_app.py b/foreground_app.py
new file mode 100644
index 0000000..17879c1
--- /dev/null
+++ b/foreground_app.py
@@ -0,0 +1,205 @@
+"""
+Which Windows application owns the screen right now (v3-10 app filter).
+
+`foreground_exe()` is the listener's per-command gate: the foreground window's
+executable basename ("Wow.exe"), or None when there is no foreground window, the
+window has no process, or the process cannot be opened. `running_app_names()`
+enumerates the visible top-level windows' executables for the commands editor
+(v3-11) to offer as choices. Both are stdlib only (`ctypes`, `os`) and NEVER
+raise: a filter that breaks must let the run continue, not kill recognition.
+
+Every Win32 call below is configured explicitly (argtypes + restype). ctypes
+defaults a function's restype to c_int (32-bit), which TRUNCATES the 64-bit
+HANDLE that `OpenProcess` returns on this 64-bit Python -- so the handle would
+never compare truthfully and CloseHandle would get a cut-down value.
+
+Win32 APIs used here (MSDN):
+  GetForegroundWindow          https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getforegroundwindow
+  GetWindowThreadProcessId     https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowthreadprocessid
+  OpenProcess                  https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess
+  QueryFullProcessImageNameW   https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-queryfullprocessimagenamew
+  CloseHandle                  https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-closehandle
+  EnumWindows                  https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-enumwindows
+  IsWindowVisible              https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-iswindowvisible
+  GetWindowTextLengthW         https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextlengthw
+  GetWindowTextW               https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getwindowtextw
+PROCESS_QUERY_LIMITED_INFORMATION (the OpenProcess access right) is documented
+with OpenProcess itself: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess
+The process id of THIS process comes from the stdlib: os.getpid()
+(https://docs.python.org/3/library/os.html#os.getpid), so no extra API call.
+"""
+
+import ctypes
+import os
+from ctypes import wintypes
+
+# Enough for any path QueryFullProcessImageNameW can return (32,768 chars).
+PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
+_MAX_CHARS = 32768
+
+_USER32 = ctypes.windll.user32
+_KERNEL32 = ctypes.windll.kernel32
+_ENUM_PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
+
+
+def _configure():
+    """Set argtypes/restype on every Win32 function this module calls.
+
+    Runs once at import, before any call: ctypes would otherwise pass our
+    arguments as c_int defaults and read every return as a 32-bit int
+    (https://docs.python.org/3/library/ctypes.html#loading-dynamic-link-libraries:
+    "It is possible, but ... restype ... defaults to c_int"), truncating a
+    64-bit HANDLE on this machine.
+    """
+    _USER32.GetForegroundWindow.argtypes = []
+    _USER32.GetForegroundWindow.restype = wintypes.HWND
+    _USER32.GetWindowThreadProcessId.argtypes = [wintypes.HWND,
+                                                 ctypes.POINTER(wintypes.DWORD)]
+    _USER32.GetWindowThreadProcessId.restype = wintypes.DWORD
+    _USER32.EnumWindows.argtypes = [_ENUM_PROC, wintypes.LPARAM]
+    _USER32.EnumWindows.restype = wintypes.BOOL
+    _USER32.IsWindowVisible.argtypes = [wintypes.HWND]
+    _USER32.IsWindowVisible.restype = wintypes.BOOL
+    _USER32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
+    _USER32.GetWindowTextLengthW.restype = ctypes.c_int
+    _USER32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR,
+                                       ctypes.c_int]
+    _USER32.GetWindowTextW.restype = ctypes.c_int
+    _KERNEL32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL,
+                                      wintypes.DWORD]
+    _KERNEL32.OpenProcess.restype = wintypes.HANDLE
+    _KERNEL32.QueryFullProcessImageNameW.argtypes = [
+        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR,
+        ctypes.POINTER(wintypes.DWORD)]
+    _KERNEL32.QueryFullProcessImageNameW.restype = wintypes.BOOL
+    _KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
+    _KERNEL32.CloseHandle.restype = wintypes.BOOL
+
+
+_configure()
+
+
+# ---- the raw calls: one thin seam each, so a test can fail one of them ------
+
+def _get_foreground_window():
+    """The foreground window's HWND (0 when there is none); never fails."""
+    return _USER32.GetForegroundWindow()
+
+
+def _window_pid(hwnd):
+    """The process id behind `hwnd`; 0 when Windows cannot say (never raises here)."""
+    pid = wintypes.DWORD(0)
+    _USER32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
+    return pid.value
+
+
+def _open_process(pid):
+    """An OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION) handle, or 0 (denied/gone)."""
+    return _KERNEL32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
+
+
+def _query_image_path(handle):
+    """The full image path behind `handle`, or None when the query fails."""
+    size = wintypes.DWORD(_MAX_CHARS)
+    buffer = ctypes.create_unicode_buffer(_MAX_CHARS)
+    ok = _KERNEL32.QueryFullProcessImageNameW(handle, 0, buffer,
+                                              ctypes.byref(size))
+    return buffer.value if ok else None
+
+
+def _close_handle(handle):
+    """CloseHandle: paired with EVERY handle _open_process returned."""
+    _KERNEL32.CloseHandle(handle)
+
+
+def _is_window_visible(hwnd):
+    return bool(_USER32.IsWindowVisible(hwnd))
+
+
+def _window_text(hwnd):
+    """The window's title text ("" when it has none)."""
+    length = _USER32.GetWindowTextLengthW(hwnd)
+    if length <= 0:
+        return ""
+    buffer = ctypes.create_unicode_buffer(length + 1)
+    _USER32.GetWindowTextW(hwnd, buffer, length + 1)
+    return buffer.value
+
+
+def _enum_windows(procedure):
+    """Call `procedure(hwnd)` for every top-level window until it returns False."""
+    @_ENUM_PROC
+    def visit(hwnd, _lparam):
+        try:
+            return bool(procedure(hwnd))
+        except Exception:                 # noqa: BLE001 - one window never aborts
+            return True
+    _USER32.EnumWindows(visit, 0)
+
+
+# ---- the two public probes -------------------------------------------------
+
+def _exe_of_pid(pid):
+    """The executable basename of `pid`, or None; the handle is ALWAYS closed."""
+    handle = _open_process(pid)
+    if not handle:
+        return None
+    try:
+        path = _query_image_path(handle)
+        if not path:
+            return None
+        # ntpath on Windows: "C:\\Games\\Wow.exe" -> "Wow.exe"
+        # (https://docs.python.org/3/library/os.path.html#os.path.basename).
+        return os.path.basename(path) or None
+    finally:
+        _close_handle(handle)
+
+
+def foreground_exe():
+    """The foreground window's executable basename ("Wow.exe"), or None.
+
+    None when there is no foreground window, the window's pid is 0, or the
+    process cannot be opened/queried. Never raises: the listener calls this on
+    the recognition path, where an exception would end the run.
+    """
+    try:
+        hwnd = _get_foreground_window()
+        if not hwnd:
+            return None
+        pid = _window_pid(hwnd)
+        if not pid:
+            return None
+        return _exe_of_pid(pid)
+    except Exception:                     # noqa: BLE001 - a filter never crashes
+        return None
+
+
+def running_app_names():
+    """The visible top-level windows' executables: sorted, case-insensitively
+    deduplicated, e.g. ["Discord.exe", "Wow.exe"].
+
+    Windows with no title and this process's own windows are skipped; a window
+    whose process cannot be opened contributes nothing. Never raises (returns []
+    instead) -- v3-11 builds its app picker from this on the UI thread.
+    """
+    try:
+        own_pid = os.getpid()
+        found = {}                        # lower -> as the image name spelled it
+
+        def collect(hwnd):
+            if not _is_window_visible(hwnd):
+                return True
+            if not _window_text(hwnd):
+                return True
+            pid = _window_pid(hwnd)
+            if not pid or pid == own_pid:
+                return True
+            exe = _exe_of_pid(pid)
+            if exe:
+                found.setdefault(exe.lower(), exe)
+            return True
+
+        _enum_windows(collect)
+        return sorted(found.values(), key=str.lower)
+    except Exception:                     # noqa: BLE001 - a helper never crashes
+        return []
diff --git a/listener.py b/listener.py
index 169a27c..6062f32 100644
--- a/listener.py
+++ b/listener.py
@@ -48,6 +48,7 @@ import sys
 import threading
 import time
 
+import foreground_app as foreground_app_module
 import keyboard
 import sounddevice as sd
 from vosk import Model, KaldiRecognizer, SetLogLevel
@@ -133,12 +134,17 @@ def input_host_api():
 
 @dataclasses.dataclass(frozen=True)
 class Command:
-    """One trigger phrase and the hotkey it presses."""
+    """One trigger phrase, the hotkey it presses and the apps it fires in.
+
+    `apps`: the foreground executables (basenames like "Wow.exe") this command
+    may fire in, compared case-insensitively; () = any application (v3-10).
+    """
 
     phrase: str
     hotkey: str
     min_confidence: float
     cooldown_sec: float
+    apps: tuple[str, ...] = ()
 
 
 def unknown_words(model, phrase):
@@ -226,7 +232,7 @@ class Listener:
       {"type": "listening", "commands": [{"phrase": str, "hotkey": str}, ...]}
       {"type": "triggered", "phrase": str, "hotkey": str, "confidence": float}
       {"type": "ignored", "phrase": str, "hotkey": str, "confidence": float,
-       "reason": "low-confidence" | "cooldown"}
+       "reason": "low-confidence" | "cooldown" | "wrong-app"}
       {"type": "warning", "phrase": str | absent, "message": str}   (a
        phrase with a word this model does not know: left out of the grammar;
        the microphone warning has no phrase at all)
@@ -240,6 +246,10 @@ class Listener:
     today's single default command.
     audio_source: iterable of bytes chunks (the tests), or None for the real
     microphone. send_key: called with the hotkey string.
+    foreground_app: the probe that names the foreground executable for a
+    command's `apps` gate; None means foreground_app.foreground_exe (the real
+    Win32 call). It is only ever called for a command WITH apps, and only on
+    the recognition path.
     mic_device / model_path: the real microphone (None = Windows default, a
     device name, or a legacy index -- resolved at every start) and the model
     directory (settings.py supplies them per run; the defaults are today's values).
@@ -247,10 +257,15 @@ class Listener:
 
     def __init__(self, events=None, stop_event=None, send_key=None,
                  audio_source=None, model=None, commands=None,
-                 mic_device=MIC_DEVICE, model_path=MODEL_PATH):
+                 mic_device=MIC_DEVICE, model_path=MODEL_PATH,
+                 foreground_app=None):
         self.events = events if events is not None else queue.Queue()
         self.stop_event = stop_event if stop_event is not None else threading.Event()
         self._send_key = send_key if send_key is not None else keyboard.press_and_release
+        # Resolved HERE, not as a default argument: the parameter name would
+        # shadow the module of the same name inside __init__ (v3-10).
+        self._foreground_app = (foreground_app if foreground_app is not None
+                                else foreground_app_module.foreground_exe)
         self.audio_source = audio_source
         self.model = model
         self.commands = list(default_commands() if commands is None else commands)
@@ -336,6 +351,15 @@ class Listener:
         if conf < command.min_confidence:
             self._ignore(command, conf, "low-confidence")
             return
+        # Per-command app filter (v3-10): only a command WITH apps probes the
+        # foreground, and a miss sends nothing and spends no cooldown -- the
+        # next recognition can still fire (the cooldown write is below).
+        if command.apps:
+            current = self._foreground_app()
+            allowed = {app.lower() for app in command.apps}
+            if current is None or current.lower() not in allowed:
+                self._ignore(command, conf, "wrong-app")
+                return
         now = time.time()
         if now - last_fire[command.phrase] <= command.cooldown_sec:
             self._ignore(command, conf, "cooldown")
diff --git a/self_test.py b/self_test.py
index fd1c7f1..44ce221 100644
--- a/self_test.py
+++ b/self_test.py
@@ -61,6 +61,7 @@ def _check_imports():
     import importlib
 
     names = ("listener", "settings", "controller", "tray", "window",
+             "foreground_app",
              "instance_lock", "autostart", "keyboard", "quit_request",
              "version", "icons", "ui_theme", "sounds")
     for name in names:
diff --git a/settings.py b/settings.py
index 8639752..9f02846 100644
--- a/settings.py
+++ b/settings.py
@@ -143,6 +143,49 @@ def _duplicate_problem(phrase, phrases):
     return None
 
 
+# The per-command foreground filter (v3-10): a plain executable basename such
+# as "Wow.exe". Reusable by the commands editor (v3-11): it takes the JSON list
+# AND Command.apps' tuple, so load() and validate_command() can never disagree.
+APPS_MAX_CHARS = 128
+
+
+def validate_apps(apps):
+    """Every problem with one command's `apps`; [] means it is usable.
+
+    Each entry must be a plain executable basename: text, non-empty, no leading
+    or trailing space, no path separator (/, \\ or :), at most APPS_MAX_CHARS
+    characters, and no case-insensitive duplicate ("Wow.exe" and "wow.exe" are
+    the same application). A non-list/tuple (a JSON string, number, bool or
+    null) is one problem: the JSON form must be a list.
+    """
+    if not isinstance(apps, (list, tuple)):
+        return ["must be a list of executable names"]
+    problems = []
+    seen = set()
+    for index, entry in enumerate(apps):
+        if not isinstance(entry, str):
+            problems.append(f"entry {index} must be text")
+        elif not entry.strip():
+            problems.append(f"entry {index} must not be empty")
+        elif entry != entry.strip():
+            problems.append(f"{entry!r} must not start or end with a space")
+        elif any(char in entry for char in "/\\:"):
+            problems.append(f"{entry!r} must be a plain executable name, not a path")
+        elif len(entry) > APPS_MAX_CHARS:
+            problems.append(f"{entry!r} must be at most {APPS_MAX_CHARS} characters")
+        elif entry.lower() in seen:
+            problems.append(f"duplicate app {entry!r}")
+        else:
+            seen.add(entry.lower())     # only a valid, first spelling counts
+    return problems
+
+
+def _apps_problem(apps):
+    """validate_apps as one field-sized reason, like _phrase_problem."""
+    problems = validate_apps(apps)
+    return None if not problems else "; ".join(problems)
+
+
 def _parse_command(index, entry):
     """(Command, None) or (None, 'commands[i]: <reason>') for one entry."""
     if not isinstance(entry, dict):
@@ -154,9 +197,15 @@ def _parse_command(index, entry):
         reason = problem(entry.get(name))
         if reason is not None:
             return None, f"commands[{index}]: {name} {reason}"
+    # "apps" is optional: an old file without the key (or with []) is ().
+    apps = entry.get("apps", [])
+    reason = _apps_problem(apps)
+    if reason is not None:
+        return None, f"commands[{index}]: apps {reason}"
     return Command(phrase=entry["phrase"], hotkey=entry["hotkey"],
                    min_confidence=entry["min_confidence"],
-                   cooldown_sec=entry["cooldown_sec"]), None
+                   cooldown_sec=entry["cooldown_sec"],
+                   apps=tuple(apps)), None
 
 
 def validate_command(command, others=()):
@@ -164,13 +213,14 @@ def validate_command(command, others=()):
 
     `others` are the commands that stay (the editor's other rows): a phrase may
     only be used once. Built from the same rules load() applies, so the editor
-    and the file can never disagree; load() itself is unchanged.
+    and the file can never disagree (v3-10 added `apps` to BOTH).
     """
     problems = []
     checks = (("phrase", _phrase_problem, command.phrase),
               ("hotkey", _hotkey_problem, command.hotkey),
               ("min_confidence", _confidence_problem, command.min_confidence),
-              ("cooldown_sec", _cooldown_problem, command.cooldown_sec))
+              ("cooldown_sec", _cooldown_problem, command.cooldown_sec),
+              ("apps", _apps_problem, command.apps))
     for name, problem, value in checks:
         reason = problem(value)
         if reason is not None:
diff --git a/tests/test_app_filter.py b/tests/test_app_filter.py
new file mode 100644
index 0000000..628b2af
--- /dev/null
+++ b/tests/test_app_filter.py
@@ -0,0 +1,476 @@
+"""v3-10: the per-command foreground app filter (probe, settings rule, gate).
+
+Everything real: the REAL Win32 calls in foreground_app (this machine's own
+process is opened and queried; no window is ever shown and nothing outside the
+repo is touched), the REAL settings.load/save on tmp_path files, the REAL
+AppController and the REAL Vosk model with the WAV fixtures. Only the seams the
+product already has are injected: the foreground probe, the key sender and the
+sound player (a test never presses a key or plays a sound).
+
+The new module is imported through app_helpers.tray_module, so a tree without
+foreground_app.py fails these tests as plain assertions, never as load errors.
+"""
+
+import dataclasses
+import json
+import os
+import queue
+import time
+
+import pytest
+
+import app_helpers
+import listener
+import settings
+from listener import COOLDOWN_SEC, HOTKEY, MIN_CONFIDENCE, PHRASE, Command
+
+FIXTURES_BLOCK = 16000          # bytes per chunk: what the mic callback delivers
+
+
+def foreground_module():
+    """foreground_app.py, or a plain assertion when the item has not built it."""
+    return app_helpers.tray_module("foreground_app")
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
+def run_listener(chunks, model, **kwargs):
+    """One real run with an injected sender: (sender, events)."""
+    events = queue.Queue()
+    sender = app_helpers.Sender()
+    listen = listener.Listener(events=events, send_key=sender,
+                               audio_source=chunks, model=model, **kwargs)
+    listen.run()
+    return sender, drain(events)
+
+
+class RecordingPlayer:
+    """The injected player: records instead of playing (L27: never real sound)."""
+
+    def __init__(self):
+        self.calls = []
+
+    def play_click(self):
+        self.calls.append("click")
+
+
+# ---- foreground_app: the real Win32 round trip -----------------------------
+
+def test_foreground_exe_live_is_a_basename_or_none():
+    """Real GetForegroundWindow path: never raises; a name is a bare basename."""
+    name = foreground_module().foreground_exe()
+
+    assert name is None or (isinstance(name, str) and name
+                            and os.path.basename(name) == name
+                            and "/" not in name and "\\" not in name
+                            and ":" not in name)
+
+
+def test_the_real_process_query_names_this_process():
+    """OpenProcess + QueryFullProcessImageNameW + CloseHandle on our own pid."""
+    foreground = foreground_module()
+
+    name = foreground._exe_of_pid(os.getpid())
+
+    assert name is not None and name.endswith(".exe")
+    assert os.path.basename(name) == name
+    assert foreground._exe_of_pid(0) is None          # pid 0 is never opened
+    assert foreground._exe_of_pid(4000000000) is None  # no such process
+
+
+def test_no_foreground_window_is_none_and_opens_no_process(monkeypatch):
+    foreground = foreground_module()
+    opened = []
+    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0)
+    monkeypatch.setattr(foreground, "_open_process", lambda pid: opened.append(pid))
+
+    assert foreground.foreground_exe() is None
+    assert opened == []
+
+
+def test_a_window_without_a_process_is_none_and_opens_no_process(monkeypatch):
+    foreground = foreground_module()
+    opened = []
+    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
+    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 0)
+    monkeypatch.setattr(foreground, "_open_process", lambda pid: opened.append(pid))
+
+    assert foreground.foreground_exe() is None
+    assert opened == []
+
+
+def test_a_process_that_will_not_open_is_none_and_closes_nothing(monkeypatch):
+    """OpenProcess returning 0 (access denied / gone): None, no CloseHandle."""
+    foreground = foreground_module()
+    closed = []
+    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
+    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 4242)
+    monkeypatch.setattr(foreground, "_open_process", lambda pid: 0)
+    monkeypatch.setattr(foreground, "_close_handle",
+                        lambda handle: closed.append(handle))
+
+    assert foreground.foreground_exe() is None
+    assert closed == []
+
+
+def _query_raises(handle):
+    raise RuntimeError("access denied")
+
+
+@pytest.mark.parametrize("query, expected", [
+    (lambda handle: "C:\\Games\\Wow.exe", "Wow.exe"),
+    (lambda handle: None, None),
+    (_query_raises, None),
+])
+def test_the_open_handle_is_always_closed(monkeypatch, query, expected):
+    """The handle CloseHandle pairs with: closed on success, failure and raise."""
+    foreground = foreground_module()
+    closed = []
+    monkeypatch.setattr(foreground, "_get_foreground_window", lambda: 0x1234)
+    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: 4242)
+    monkeypatch.setattr(foreground, "_open_process", lambda pid: 424242)
+    monkeypatch.setattr(foreground, "_query_image_path", query)
+    monkeypatch.setattr(foreground, "_close_handle",
+                        lambda handle: closed.append(handle))
+
+    assert foreground.foreground_exe() == expected
+    assert closed == [424242]
+
+
+def test_a_broken_probe_never_raises(monkeypatch):
+    foreground = foreground_module()
+
+    def boom():
+        raise OSError("no window station")
+
+    monkeypatch.setattr(foreground, "_get_foreground_window", boom)
+
+    assert foreground.foreground_exe() is None
+
+
+def test_every_win32_signature_is_configured():
+    """ctypes reads every untyped return as c_int: a 64-bit HANDLE would truncate."""
+    import ctypes
+    from ctypes import wintypes
+
+    foreground_module()                       # importing runs _configure()
+    user32 = ctypes.windll.user32
+    kernel32 = ctypes.windll.kernel32
+
+    assert user32.GetForegroundWindow.restype is wintypes.HWND
+    assert user32.GetWindowThreadProcessId.argtypes is not None
+    assert user32.GetWindowThreadProcessId.restype is wintypes.DWORD
+    assert user32.EnumWindows.argtypes is not None
+    assert user32.EnumWindows.restype is wintypes.BOOL
+    assert user32.IsWindowVisible.argtypes is not None
+    assert user32.GetWindowTextLengthW.argtypes is not None
+    assert user32.GetWindowTextW.argtypes is not None
+    assert kernel32.OpenProcess.argtypes is not None
+    assert kernel32.OpenProcess.restype is wintypes.HANDLE
+    assert kernel32.QueryFullProcessImageNameW.argtypes is not None
+    assert kernel32.CloseHandle.argtypes is not None
+    assert kernel32.CloseHandle.restype is wintypes.BOOL
+
+
+# ---- running_app_names -----------------------------------------------------
+
+def test_running_app_names_live_is_sorted_deduplicated_text():
+    """Real EnumWindows walk: a sorted, case-insensitively unique list, no raise."""
+    names = foreground_module().running_app_names()
+
+    assert isinstance(names, list)
+    assert all(isinstance(name, str) and name for name in names)
+    assert names == sorted(names, key=str.lower)
+    lowered = [name.lower() for name in names]
+    assert len(set(lowered)) == len(lowered)
+    assert all(os.path.basename(name) == name for name in names)
+
+
+def test_running_app_names_skips_hidden_empty_and_own_windows(monkeypatch):
+    """One window of each kind: only a visible, titled, foreign, opened one counts."""
+    foreground = foreground_module()
+    own_pid = os.getpid()
+    visible = {1: True, 2: False, 3: True, 4: True, 5: True, 6: True,
+               7: True, 8: True, 9: True}
+    titles = {1: "Game", 2: "hidden window", 3: "", 4: "my own window",
+              5: "the game again", 6: "Discord", 7: "no process",
+              8: "denied process", 9: "second game"}
+    pids = {1: 100, 2: 200, 3: 300, 4: own_pid, 5: 600, 6: 400, 7: 0,
+            8: 500, 9: 100}
+    exe_by_pid = {100: "Wow.exe", 400: "Discord.exe", 600: "WOW.EXE",
+                  500: None}
+    opened = []
+
+    def exe_of_pid(pid):
+        opened.append(pid)
+        return exe_by_pid.get(pid)
+
+    monkeypatch.setattr(foreground, "_enum_windows",
+                        lambda procedure: [procedure(hwnd) for hwnd in titles])
+    monkeypatch.setattr(foreground, "_is_window_visible",
+                        lambda hwnd: visible[hwnd])
+    monkeypatch.setattr(foreground, "_window_text", lambda hwnd: titles[hwnd])
+    monkeypatch.setattr(foreground, "_window_pid", lambda hwnd: pids[hwnd])
+    monkeypatch.setattr(foreground, "_exe_of_pid", exe_of_pid)
+
+    names = foreground.running_app_names()
+
+    # sorted case-insensitively; "WOW.EXE" is the same app as "Wow.exe"
+    assert names == ["Discord.exe", "Wow.exe"]
+    # hidden / empty-title / own-pid / pid-0 windows never even open a process
+    assert opened == [100, 600, 400, 500, 100]
+
+
+def test_running_app_names_never_raises(monkeypatch):
+    foreground = foreground_module()
+
+    def boom(procedure):
+        raise RuntimeError("window station gone")
+
+    monkeypatch.setattr(foreground, "_enum_windows", boom)
+
+    assert foreground.running_app_names() == []
+
+
+# ---- settings: the "apps" rule --------------------------------------------
+
+def test_an_old_file_without_apps_loads_cleanly(tmp_path):
+    """A pre-v3-10 settings.json: no key, no error, apps=()."""
+    path = app_helpers.write_settings(tmp_path / "old.json")   # no "apps"
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.commands[0].apps == ()
+
+
+def test_an_explicit_empty_apps_list_is_the_same_as_absent(tmp_path):
+    path = tmp_path / "empty.json"
+    path.write_text(json.dumps({"commands": [
+        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
+         "cooldown_sec": 3, "apps": []}]}), encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert errors == []
+    assert config.commands[0].apps == ()
+
+
+def test_apps_round_trip_through_save_and_load(tmp_path):
+    path = tmp_path / "settings.json"
+    original = settings.Settings(commands=[
+        settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
+                         cooldown_sec=3, apps=("Wow.exe", "Discord.exe"))])
+
+    settings.save(original, path)
+    on_disk = json.loads(path.read_text(encoding="utf-8"))
+    loaded, errors = settings.load(path)
+
+    assert on_disk["commands"][0]["apps"] == ["Wow.exe", "Discord.exe"]
+    assert errors == []
+    assert loaded == original
+    assert loaded.commands[0].apps == ("Wow.exe", "Discord.exe")
+
+
+LONG_APP = "x" * 129
+
+
+@pytest.mark.parametrize("apps, reason", [
+    ("Wow.exe", "must be a list of executable names"),
+    (7, "must be a list of executable names"),
+    (True, "must be a list of executable names"),
+    (None, "must be a list of executable names"),
+    ({"Wow.exe": 1}, "must be a list of executable names"),
+    ([5], "entry 0 must be text"),
+    ([""], "entry 0 must not be empty"),
+    (["   "], "entry 0 must not be empty"),
+    ([" Wow.exe"], "' Wow.exe' must not start or end with a space"),
+    (["Wow.exe "], "'Wow.exe ' must not start or end with a space"),
+    ([r"C:\Wow.exe"], r"'C:\\Wow.exe' must be a plain executable name, not a path"),
+    (["a/b.exe"], "'a/b.exe' must be a plain executable name, not a path"),
+    (["Wow:exe"], "'Wow:exe' must be a plain executable name, not a path"),
+    ([LONG_APP], f"'{LONG_APP}' must be at most 128 characters"),
+    (["Wow.exe", "wow.exe"], "duplicate app 'wow.exe'"),
+    (["Discord.exe", "DISCORD.EXE"], "duplicate app 'DISCORD.EXE'"),
+])
+def test_a_bad_apps_list_drops_the_command(tmp_path, apps, reason):
+    """One broken apps rule each: the entry is dropped, the reason names it."""
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({"commands": [
+        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
+         "cooldown_sec": 3},
+        {"phrase": "the weather is nice today", "hotkey": "ctrl+f1",
+         "min_confidence": 0.9, "cooldown_sec": 3, "apps": apps}]}),
+        encoding="utf-8")
+
+    config, errors = settings.load(path)
+
+    assert errors == [f"commands[1]: apps {reason}"]
+    assert [command.phrase for command in config.commands] == [PHRASE]
+
+
+def test_validate_apps_takes_the_list_and_the_tuple():
+    """The reusable helper (v3-11's picker): same rule for both container types."""
+    assert settings.validate_apps(("Wow.exe", "Discord.exe")) == []
+    assert settings.validate_apps([]) == []
+    assert settings.validate_apps(["Wow.exe"]) == []
+    assert settings.validate_apps("Wow.exe") == [
+        "must be a list of executable names"]
+    assert settings.validate_apps([5]) == ["entry 0 must be text"]
+
+
+def test_validate_command_checks_apps_for_the_editor():
+    """The editor's Save path validates apps exactly like load() does."""
+    bad = settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
+                           cooldown_sec=3, apps=("a/b.exe",))
+    good = settings.Command(phrase=PHRASE, hotkey=HOTKEY, min_confidence=0.9,
+                            cooldown_sec=3, apps=("Wow.exe",))
+
+    assert settings.validate_command(bad) == [
+        "apps: 'a/b.exe' must be a plain executable name, not a path"]
+    assert settings.validate_command(good) == []
+
+
+# ---- listener: the gate itself --------------------------------------------
+
+def test_foreground_none_blocks_the_command_and_keeps_the_cooldown(model):
+    """No foreground name = no fire, and the missed fire spends no cooldown."""
+    seen = []
+    probe = iter([None, "wow.exe"])
+
+    def foreground():
+        name = next(probe)
+        seen.append(name)
+        return name
+
+    sender, events = run_listener(
+        app_helpers.wav_chunks("phrase_twice.wav"), model,
+        commands=[Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC,
+                          apps=("Wow.exe",))],
+        foreground_app=foreground)
+
+    ignored = [event for event in events if event["type"] == "ignored"]
+    triggered = [event for event in events if event["type"] == "triggered"]
+    assert seen == [None, "wow.exe"]
+    assert [event["reason"] for event in ignored] == ["wrong-app"]
+    assert len(triggered) == 1
+    # The second utterance fired at once: the blocked first one spent no cooldown.
+    assert sender.calls == ["alt+c"]
+
+
+def test_a_command_without_apps_never_probes_the_foreground(model):
+    """apps=(): today's exact behaviour, and not one Win32 call."""
+    def foreground():
+        raise AssertionError("the probe must not run for a command with apps=()")
+
+    sender, events = run_listener(
+        app_helpers.wav_chunks("phrase.wav"), model,
+        commands=[Command(PHRASE, HOTKEY, MIN_CONFIDENCE, COOLDOWN_SEC)],
+        foreground_app=foreground)
+
+    triggered = [event for event in events if event["type"] == "triggered"]
+    assert len(triggered) == 1
+    assert sender.calls == ["alt+c"]
+
+
+# ---- controller: snapshot, Activity Recent, restart ------------------------
+
+def test_snapshot_commands_carry_the_apps_filter(tmp_path, model):
+    path = app_helpers.write_settings(tmp_path / "settings.json", [
+        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
+         "cooldown_sec": 3, "apps": ["Wow.exe"]}])
+    controller = app_helpers.make_controller(path, model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        rows = controller.snapshot()["commands"]
+        assert [row["phrase"] for row in rows] == [PHRASE]
+        assert rows[0]["apps"] == ("Wow.exe",)
+    finally:
+        controller.exit()
+
+
+def test_a_wrong_app_event_stays_silent_in_recent_and_plays_no_click(
+        tmp_path, model):
+    """Activity Recent never shows a wrong-app phrase; sound fires only on a trigger."""
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    controller = app_helpers.make_controller(path, model)
+    seam = getattr(controller, "use_sound_player", None)
+    if seam is None:
+        pytest.fail("sound on trigger is not built yet", pytrace=False)
+    player = RecordingPlayer()
+    seam(player)
+    controller.sound_on_trigger = True
+    try:
+        controller.events.put({"type": "ignored", "phrase": PHRASE,
+                               "hotkey": HOTKEY, "confidence": 1.0,
+                               "reason": "wrong-app"})
+        # A second, ordinary ignored event: its row is the positive control that
+        # the queue really drained past the wrong-app one (L40).
+        controller.events.put({"type": "ignored", "phrase": PHRASE,
+                               "hotkey": HOTKEY, "confidence": 1.0,
+                               "reason": "cooldown"})
+        assert app_helpers.wait_until(
+            lambda: len(controller.snapshot()["history"]) == 1)
+        outcomes = [entry["outcome"]
+                    for entry in controller.snapshot()["history"]]
+        assert outcomes == ["ignored: cooldown"]
+        time.sleep(0.2)                        # room for a click that must not come
+        assert player.calls == []
+
+        controller.events.put({"type": "triggered", "phrase": PHRASE,
+                               "hotkey": HOTKEY, "confidence": 1.0})
+        assert app_helpers.wait_until(lambda: bool(player.calls))
+        time.sleep(0.2)                        # room for a second, wrong, click
+        assert player.calls == ["click"]       # positive control: exactly one
+        assert [entry["outcome"]
+                for entry in controller.snapshot()["history"]] == [
+            "ignored: cooldown", "fired"]
+    finally:
+        controller.exit()
+
+
+def test_changing_only_apps_restarts_the_listener(tmp_path, model):
+    """Command.apps is part of the restart diff; the same settings restart nothing."""
+    controller_module = app_helpers.tray_module("controller")
+    path = app_helpers.write_settings(tmp_path / "settings.json")
+    starts = []
+
+    def factory(config, events, stop_event):
+        starts.append(config)
+        return listener.Listener(
+            events=events, stop_event=stop_event, send_key=app_helpers.Sender(),
+            audio_source=app_helpers.never_ending_audio(), model=model,
+            commands=config.commands)
+
+    controller = controller_module.AppController(settings_path=path,
+                                                 listener_factory=factory)
+    if hasattr(controller, "use_model"):
+        controller.use_model(model)
+    try:
+        assert controller.start_listener() is True
+        assert app_helpers.wait_until(lambda: controller.listening)
+        assert len(starts) == 1
+
+        same, errors = settings.load(path)
+        assert errors == []
+        ok, message = controller.apply_settings(same)
+        assert ok, message
+        assert len(starts) == 1, "the very same settings restarted the listener"
+
+        changed = dataclasses.replace(
+            same, commands=[dataclasses.replace(same.commands[0],
+                                                apps=("Wow.exe",))])
+        ok, message = controller.apply_settings(changed)
+        assert ok, message
+        assert len(starts) == 2, "an apps-only change did not restart the listener"
+        assert starts[1].commands[0].apps == ("Wow.exe",)
+    finally:
+        controller.exit()
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index 49705df..f113c97 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -19,10 +19,11 @@ import editor_helpers
 PHRASE = "discord clip that"
 ADDED_PHRASE = "play some music"          # fixture phrase_b.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": "the weather is nice today",
                                "hotkey": "ctrl+f1",
-                               "min_confidence": 0.9, "cooldown_sec": 3}]
+                               "min_confidence": 0.9, "cooldown_sec": 3,
+                               "apps": []}]
 HISTORY_WAIT = 20.0
 GAP_BLOCKS = 10
 
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index 4508f09..f6ac211 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -26,9 +26,10 @@ import editor_helpers
 PHRASE = "discord clip that"
 EDITOR_PHRASE = "the weather is nice today"   # fixture other.wav decodes to it
 ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
 TWO_COMMANDS = ONE_COMMAND + [{"phrase": EDITOR_PHRASE, "hotkey": "ctrl+f1",
-                               "min_confidence": 0.9, "cooldown_sec": 3}]
+                               "min_confidence": 0.9, "cooldown_sec": 3,
+                               "apps": []}]
 HISTORY_WAIT = 20.0   # a 5 s fixture decodes faster than real time, then a restart
 GAP_BLOCKS = 10       # 1 s of silence: the utterance boundary between two fixtures
 
diff --git a/tests/test_listener.py b/tests/test_listener.py
index 27c94d5..358b27c 100644
--- a/tests/test_listener.py
+++ b/tests/test_listener.py
@@ -9,13 +9,16 @@ audio source (a plain bytes iterator) and key sender, and tests/conftest.py turn
 the real ones into a hard failure.
 """
 
+import dataclasses
 import importlib
+import json
 import queue
 import threading
 import time
 import wave
 from pathlib import Path
 
+import settings
 from listener import COOLDOWN_SEC, HOTKEY, PHRASE, Command, Listener
 
 FIXTURES = Path(__file__).parent / "fixtures"
@@ -117,6 +120,49 @@ def test_low_confidence_ignored(model):
     assert sender.calls == []
 
 
+def test_ITEM10_REG_wrong_app_blocks_fire_and_keeps_cooldown(model, tmp_path):
+    """REGRESSION: ITEM10_REG - outside command.apps: no key, no cooldown spent.
+
+    The command is built by the REAL settings.load from a settings.json that
+    carries "apps": ["Wow.exe"] (the pre-fix loader drops that unknown key), so
+    a pre-fix run fails on the asdict assert below -- an assertion, never a
+    TypeError from the new foreground_app= seam.
+    """
+    path = tmp_path / "settings.json"
+    path.write_text(json.dumps({"commands": [
+        {"phrase": PHRASE, "hotkey": HOTKEY, "min_confidence": 0.9,
+         "cooldown_sec": 3, "apps": ["Wow.exe"]}]}), encoding="utf-8")
+    config, errors = settings.load(path)
+
+    assert errors == []
+    command = config.commands[0]
+    assert dataclasses.asdict(command).get("apps") == ("Wow.exe",)
+
+    seen = []
+    probe = iter(["chrome.exe", "wow.exe"])   # browsing, then the game (any case)
+
+    def foreground():
+        name = next(probe)
+        seen.append(name)
+        return name
+
+    sender, events = run_listener(wav_chunks("phrase_twice.wav"), model,
+                                  commands=[command], foreground_app=foreground)
+
+    ignored = [event for event in events if event["type"] == "ignored"]
+    triggered = [event for event in events if event["type"] == "triggered"]
+    assert seen == ["chrome.exe", "wow.exe"]
+    assert [event["reason"] for event in ignored] == ["wrong-app"]
+    assert ignored[0]["phrase"] == PHRASE
+    assert ignored[0]["hotkey"] == HOTKEY
+    assert ignored[0]["confidence"] >= 0.9
+    assert len(triggered) == 1
+    assert triggered[0]["phrase"] == PHRASE
+    # The second utterance fired immediately: the blocked first one spent no
+    # cooldown, and "wow.exe" matched "Wow.exe" case-insensitively.
+    assert sender.calls == ["alt+c"]
+
+
 def test_stop_ends_loop_and_emits_stopped(model):
     """A source that never delivers a chunk: only the timed read plus the stop event can end it.
 
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index 72f05b9..b32ada4 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -42,7 +42,7 @@ REPO_ROOT = Path(__file__).resolve().parents[1]
 
 MIC_DEFAULT = "Windows default"
 ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
-                "min_confidence": 0.9, "cooldown_sec": 3}]
+                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
 MIC_COLUMNS = ("mic_menu", "mic_refresh_button", "mic_notice_label")
 
 
diff --git a/tests/test_packaging.py b/tests/test_packaging.py
index 5d7984b..2c22b43 100644
--- a/tests/test_packaging.py
+++ b/tests/test_packaging.py
@@ -18,12 +18,13 @@ RUNTIME_PACKAGES = ["vosk", "sounddevice", "keyboard", "pystray", "pillow",
 IMPORT_TO_PACKAGE = {"PIL": "pillow"}
 PRODUCT_MODULES = ["app.py", "self_test.py", "tray.py", "window.py", "widgets.py",
                    "controller.py", "listener.py", "settings.py",
+                   "foreground_app.py",
                    "instance_lock.py", "autostart.py", "quit_request.py",
                    "version.py", "icons.py", "ui_theme.py", "sounds.py"]
-LOCAL_MODULES = {"app", "autostart", "controller", "icons", "instance_lock",
-                 "listener", "model_locator", "quit_request", "self_test",
-                 "settings", "sounds", "tray", "ui_theme", "version",
-                 "widgets", "window"}
+LOCAL_MODULES = {"app", "autostart", "controller", "foreground_app", "icons",
+                 "instance_lock", "listener", "model_locator", "quit_request",
+                 "self_test", "settings", "sounds", "tray", "ui_theme",
+                 "version", "widgets", "window"}
 
 
 def test_every_product_module_exists():
```

## Gate 1 decision (Architect)

APPROVE — solid, measured plan covering all four modules, 64-bit ctypes handle safety, and fail-before-safe tests.

Notes for the builder:
- **Architect answer (`validate_command`)**: Yes, wire `apps` into `settings.validate_command` in v3-10 so `validate_command` and `load()` stay consistent. Keep JSON `"apps"` strictly requiring a `list` in `_parse_command` (rejecting strings/dicts/ints/bools), while allowing `list | tuple` in `validate_apps` / `validate_command` since `Command.apps` is a `tuple[str, ...]`.
- **Win32 API citations & `running_app_names()`**: Cite MSDN URLs for every Win32 API used, including `GetWindowTextLengthW` (or `GetWindowTextW`) used to skip zero-title windows in `running_app_names()`, and set explicit `argtypes`/`restype` on every Win32 function called. Add unit tests for `running_app_names()` (skip invisible, zero-title, and own-PID windows; case-insensitive dedup + sort; never raises on live Windows).
- **Saved-JSON pins**: Update `ONE_COMMAND` in `tests/test_commands_cards.py`, `tests/test_commands_editor.py`, and `tests/test_mic_picker.py` to include `"apps": []`; do not alter `tests/test_window.py` (`["fired", "ignored: cooldown"]`).
- **Reminder**: Do not edit `CLAUDE.md` or anything under `.forge/`; include any doc updates under `DOCS FOR ARCHITECT` in your result. Flag the `window.py` `_form_command` `apps`-preservation note for `v3-11-app-filter-ui` there as well.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

Fail-before evidence: the runner saved its own fail-before run (command, before/after commits, per-side exit code + timed-out flag, copied test files, output tails, verdict) to `05-failbefore.result.md` in this item folder — read that file to judge whether the test fails for THIS defect; do not re-run fail-before by hand.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L19 Any state change made outside the dispatcher (the listener's own `finally`, `stop_listener`) must call the
  subscribers' notify itself: the run's `stopped` event is dispatched BEFORE that change. Pin `tray.icon.title ==
  controller.tooltip` after every terminal state (EOF, error, toggle). Wait for the event that sets a value before
  asserting it. (v0-04 auditors)
  Fold EVERY asserted field into the one `wait_until` predicate; a guard test carries a positive control
  (the unique name still works) beside the refusal. (v2-00b)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L49 numpy is EXCLUDED from the frozen build: listener DSP is stdlib (`array('h')` + `math`, 0.54 ms/chunk). WAV
  fixtures decode ~46x faster than real time: rate caps count audio FRAMES, not wall clock. Since v2-06 the mic
  block is 1600 frames (`MIC_BLOCK_FRAMES`, the level unit, 10/s); 5 are rejoined into the recognizer's 8000-frame chunk. Tk font sizes are integers. (v2-02)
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