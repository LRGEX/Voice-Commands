# Gate 2 request — item v2-05-mic-error-on-settings (2026-12-05T21:14:56.710Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Audit verdict

## Q1 — Does it fix the item?

**Claim: PASS**, verified at file:line, not from the commit message.

Root cause at pre-fix `fbabc99:window.py:1938-1946` — `_finish_apply` wrote the failure text only into `apply_message` (painted solely by `_render_editor`, `window.py:1166-1167`, and the form label, `:1560`), and `_render_microphone:2051-2053` early-returned on the unchanged `_mic_key` (a failed save never changes `editor_state()["mic_device"]`, `controller.py:553-555` returns before `self.settings = new_settings`). Both halves are removed in the fix: origin flag set at `window.py:1926`, failure branch at `:1944-1954` (`apply_message=""`, `mic_message=message`, `_mic_key=None`), and `_paint_editor:1096` → `_render_microphone` rebuilds from the *saved* device because the key is `None`.

Sibling/caller sweep (every `_start_apply`, `window.py:1904`): `:1702`/`:1724` (form Save / Delete confirm, `_apply_mic=False`, `closes_form=True`), `:2108` (`mic_apply_clicked` only, passes `_mic_choice()` → `None|str|int`, never the sentinel), `:2680` (theme, no mic arg), `:2717` (sound, no mic arg). The item's "confirm theme/sound do not use this path" holds: they keep `_apply_mic=False` and their own `THEME_NOT_SAVED`/`SOUND_NOT_SAVED` notices (`:2192`, `:2729`). All callers sit behind `apply_running`, so the flag cannot be overwritten mid-flight; `_start_apply` re-sets it on every apply, so no stale leak (verified `:1628-1636`, `:1673-1690`, `:1719-1725`, `:2657-2662`, `:2698-2700`).

Wanted 1-5: 1 ✔ (`:1953`), 2 ✔ (`:1954`), 3 ✔ (origin flag as Gate 1 note 1 mandated — `closes_form` would collide with theme/sound), 4 ✔ unchanged `ok` branch, 5 ✔ Gate 1 note 4 (Commands tab shows no mic error).

## Test runs (commands + counts)

- `py -3 -m pytest -q -rf tests/test_mic_picker.py tests/test_commands_editor.py tests/test_settings_tab.py` → **55 passed**, 74.85s
- `py -3 -m pytest -q -rf tests/test_ui_shell.py tests/test_window.py tests/test_activity.py tests/test_commands_cards.py tests/test_sound.py` → **74 passed, 1 failed**: `tests/test_activity.py::test_the_level_work_is_under_a_millisecond_per_chunk`
- `py -3 -m pytest -q -rf tests/test_activity.py` → **26 passed**; re-run with `test_commands_editor.py` → **42 passed**. The perf test (`tests/test_activity.py:162-181`, `max(timings) < 0.001`) is load-sensitive and `listener.input_level` is untouched by this diff (3 files, 111+/1−). Pre-existing flake, not attributable; the runner's full-suite rerun is the tiebreak.
- Fail-before (read from `04-failbefore.result.md`, not re-run): before exit 1 at `tests/test_mic_picker.py:868 assert '' == 'could not sa...'`, after exit 0. Valid — assertion, not a load error, and it fails for *this* defect.

Test-quality: real CTk/real settings/real `settings` module; the failure is injected where the product calls it (`controller.py:554 settings.save`, same module object — verified the product uses `settings.save`, not a re-import), so the code under test is not mocked. Expected text is the controller's own f-string, not a constant. Both halves of the fix are pinned: dropping `mic_message` fails assertion 1, dropping `_mic_key=None` fails `mic_menu.get() == MIC_DEFAULT`. The listening test was **not** in the runner's `-k MICERR_REG` fail-before; its first post-apply assertion is the identical `mic_message` one, which pre-fix code never sets — same failure reason (not measured by hand, repo read-only).

## Q2 — New findings

- **minor** `tests/test_mic_picker.py:836-878` only pins saved = `null`; the "revert to a saved device NAME / `(not connected)` label" branch is only covered by the pre-existing success-path tests. A name-saved variant would pin wanted 2 more tightly.
- **minor** `open_settings_tab` (`tests/test_mic_picker.py:115-118`) duplicates `tests/test_settings_tab.py:50-53`; the CTk API itself is already measured (`tests/test_ui_shell.py:6,89`), so no new external-API risk.
- **minor (intended by Gate 1 note 4, but a real behaviour change)** with a Commands form open, a failed *mic* pick no longer writes the error into `form_message_label` (`window.py:1560` previously showed it). Nothing pins that the form's message line stays empty in that combination.
- **observation** a failed theme/sound save still lands in `apply_message` (Commands tab) — the Gate 1 note 5 backlog line; the diff does not claim otherwise and does not touch it.
- No scope creep: 3 files, no deps, no edits to `CLAUDE.md`, `.forge/**`, `vosk-model-*`, listener/recognition/installer; no test weakened (only one assertion **added** at `tests/test_commands_editor.py:460`); working tree clean.

## LESSONS PROPOSED
- An apply/commit path shared by several origins needs an explicit origin flag, not an existing one: `closes_form=False` cannot distinguish a mic pick from a theme/sound switch (`window.py:2680,2717`). (v2-05)
- [runner] Fail-before `-k` selects tests by name: when a diff adds a second test, that test is never before-measured — derive each new test's pre-fix failure mode from code instead (v2-05's listening test).

VERDICT: ACCEPT

## Input 2

### Audit verdict

## Audit — v2-05 (mic save error on Settings tab)

**Q1 — claim: a refused pick reports in the Settings tab's Microphone card and the menu reverts to the saved device → PASS**

- Origin flag: `window.py:1923-1926` sets `_apply_mic = mic_device is not _KEEP_MIC`; only `mic_apply_clicked` (`window.py:2108`) passes a choice, while the theme (`:2680`) and sound (`:2717`) applies — the other `closes_form=False` callers — pass none, so their failure path is untouched (their text still goes to `apply_message`; gate-deferred gap).
- Failure routing: `window.py:1944-1954` reads+clears the flag, clears `apply_message`, sets `mic_message = message or ""` and `_mic_key = None`.
- Repaint reaches the card: `_paint_editor` (`window.py:1089-1097`) → `_render_microphone` → `_set_mic_notice(self.mic_message)` (`:2038`, label built at `:857-862` in the Settings tab) and, with the key cleared, a real rebuild from `state["mic_device"]` (`:2048-2051`, menu `set(selected)`), so the menu shows the saved device, never the pick.
- Message source is the real controller: `controller.py:554-555` returns `"could not save the settings: …"` and returns **before** `self.settings = new_settings` (`:563`) and before any stop/start, so `editor_state()` (`controller.py:463-476`) still reports the saved mic and the listener is untouched (pinned by the second test). The success branch (`window.py:1956-1959`) and the Commands-form path are unchanged (the new `apply_message == ""` check in `tests/test_commands_editor.py:460` guards it).
- Sibling paths checked: `grep` shows no other `_start_apply` caller passes `mic_device`; no other code writes `mic_message` on a failure.

**Tests run (this session)**
- `py -3 -m pytest -q -rf tests/test_mic_picker.py tests/test_commands_editor.py` → **48 passed** (84 s), incl. `test_MICERR_REG_…` and `test_a_failed_mic_save_while_listening_does_not_restart_the_run`.
- `py -3 -m pytest -q -rf tests/test_settings_tab.py tests/test_window.py tests/test_ui_shell.py` → **39 passed** (47 s).
- Full suite not run by me (RL8: read-only role); coverage argument: `grep -rn "apply_message|_finish_apply|mic_message|mic_menu|_apply_mic|_mic_key" tests/` hits only `test_mic_picker.py`, `test_commands_editor.py`, `test_settings_tab.py` (+ `editor_helpers.py`) — all three files ran. Existing success-path coverage: `test_apply_while_listening_restarts_one_listener_with_that_microphone` (`tests/test_mic_picker.py:420`) and the notice-cleared assertion at `:716`.

**Test-quality note** — Good. Real CTk on the main thread with a withdrawn root, real controller, real settings file under `tmp_path`; the only fake is `settings.save` raising `OSError`, and the asserted text is produced by the *real* handler (`controller.py:555`), not by the fake. The pick uses the real `_dropdown_callback` documented against customtkinter 6.0.0 (`ctk_optionmenu.py:365-395`), so the pre-fix menu really holds the unsaved name; the revert is asserted on `mic_menu.get()`, not on an internal. The tab switch uses the real click path (`ctk_segmented_button.py:181` → `set(v, from_button_callback=True)`, signature at `:378`). Fail-before (runner's `04-failbefore.result.md`): assertion `'' == 'could not save…'` — a measured value failure for THIS defect; removing either the `mic_message` assignment or the `_mic_key = None` reset re-fails it.

**Q2 — findings**
- minor: a picker-origin apply whose save *succeeds* but whose restart fails returns `RESTART_MESSAGE` (`controller.py:576`) and now lands in the mic notice instead of the Commands tab; the menu then correctly shows the newly saved device. Consistent with gate note 3, worth one line in the change notes.
- minor: the `_render_microphone` docstring wording change (`window.py:2035-2036`) is comment-only and was requested by gate note 9.
- No scope creep (3 files, 17 lines of product code), no protected path touched, no new deps, no test weakened, no Windows-specific risk (no mic/keys/APPDATA/window shown).

## LESSONS PROPOSED
- A widget rebuilt only when its *saved* key changes will keep showing an UNSAVED value after a failed save (key unchanged by the failure): clear the key on the failure so the rebuild reads the file/baseline (evidence: window.py:1954 + the pre-fix `mic_message == ''`/menu=unsaved repro).
- `closes_form=False` is shared by theme, sound and mic applies — never use it as an origin discriminator; detect the mic origin from the argument that only the picker passes (evidence: window.py:1926, callers 2108/2680/2717).

VERDICT: ACCEPT

## Input 3

### Builder

last line: DONE 2f55dda

## Input 4

### Runner test rerun

The runner re-ran every TEST-CMD at the builder commit (runner-owned measurement; exit 0 = pass):

- Command `py -3 -m pytest -q` — PASS (exit 0, 210675 ms)

## Item

ITEM: v2-05 A failed microphone save shows its error on the Settings tab and the picker reverts to the saved device
TIER: 1
KIND: code
risk: high
USER-SPEC: design/ui-v2.html `#p-settings` (user I13: locked UI spec) + ledger HANDOFF step 3 (user 2026-12-05: "the minor backlog item")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (defect, found by the v2-04 auditor, `.forge/items/v2-04-settings-tab/06-auditor.result.md` minor 1):
A microphone pick on the Settings tab saves through the ONE apply path (`window.py` `_on_mic_selected` ->
`mic_apply_clicked` -> `_start_apply(..., closes_form=False)`). When that save FAILS (e.g. `settings.save` raises
OSError), `_finish_apply` (~1935) puts the error only in `apply_message`, which is painted only on the Commands tab
(`_render_editor` ~1165, form label ~1559). On the Settings tab:
- `mic_message` stays "" -> the user sees no error;
- `_render_microphone` (~2015) early-returns on the unchanged `_mic_key` (the saved mic did not change), so the
  option menu keeps showing the UNSAVED device: the screen claims a device the file does not hold.
Repro from the auditor: monkeypatch `settings.save` -> OSError, pick "Microsoft Sound Mapper - Input" -> menu shows it,
file still `mic_device: null`, `mic_message == ""`.
The same gap applies to any other save started from the Settings tab through `_start_apply` (check: the sound switch and
theme already have their own messages `SOUND_NOT_SAVED` / `THEME_NOT_SAVED` — confirm they do not use this path).

WANTED (binding):
1. A failed save started by the microphone picker shows its error in the Settings tab's microphone notice
   (`mic_notice_label`, via `mic_message`), with the same text the controller returned.
2. After the failure the picker shows the SAVED device again (force a rebuild, e.g. reset `_mic_key`), never the
   unsaved pick.
3. A failed save from the Commands form keeps its current behaviour (error on the Commands tab; the form stays open).
   Decide by the origin of the apply (the `closes_form` flag or a new explicit origin flag — say which and why).
4. A successful mic save keeps its current behaviour (notice cleared, menu shows the new device).
5. Whether the Commands tab should ALSO show a mic-save error: keep the current behaviour unless the investigator
   finds it misleading there; say what you chose.

SCOPE: `window.py` (apply finish / mic render only), tests (extend `tests/test_mic_picker.py` or the Settings-tab tests).

TESTS (real CustomTkinter on the main thread, root withdrawn; real settings under tmp_path; failure injected by
monkeypatching the save to raise OSError; no real mic, keys, sound, Explorer or window; all lessons):
- REGRESSION: failed mic pick -> `mic_message` holds the error text, `mic_notice_label` shows it, `mic_menu.get()` ==
  the label of the SAVED device, settings file unchanged. Must fail before the fix.
- failed Commands-form save -> error still on the Commands tab, form still open, `mic_message` unchanged.
- successful mic pick -> notice cleared, menu shows the new device, file holds it (existing tests may cover it: name them).
- the listener state after a failed mic save is unchanged (paused stays paused, listening stays listening) — state what
  `apply_settings` does on a save failure and pin it.

OUT OF SCOPE: recognition, the listener block size / level meter (open user question), the installer, every other tab,
`vosk-model-small-en-us-0.15/` (protected).

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never install software.

RULES: tests import the REAL libraries; cite docs or installed source lines for every NEW external API call; only the
main thread touches Tk (L22); never open the real mic, send real keys, play real sound, open Explorer, show a window,
or touch the user's real app, settings, Run value or install (L42, L46); the user's installed VoiceCommands.exe is
running and holds the mutex — never start app.py or the exe in normal mode; run pytest with `-rf` and report any
failing test BY NAME.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v2-05-mic-error-on-settings/08-gate2.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 08)
