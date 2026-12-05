# Gate 1 request — item v1-01b-mic-picker (2026-12-05T03:35:41.479Z)

Ledger: .forge/ledger.md — read it together with this request.
Gate rules live in CLAUDE.md at the repo root.

## Input 1

### Investigator packet

```
ITEM / TIER
v1-01b mic picker — Tier 1, KIND: code, risk: high (no defect; feature + one latent bug found)

SYMPTOM
Not a defect by itself: confirmed by reading the code —
`settings.py:48` `mic_device: int | None = MIC_DEVICE`, `listener.py:201-202`
`sd.RawInputStream(..., device=self.mic_device)`, and no writer of the field anywhere in the UI
(`grep mic_device window.py` → only `window.py:646` re-passes the loaded value). Device indexes are not
stable across replugs, so a saved index is not durable. The latent bug I did reproduce is in the
warning path (see ROOT CAUSE 2).

ROOT CAUSE
1. mic_device has no name form and no resolver: MEASURED `python /tmp/vcv01/devs.py` on this PC
   (sounddevice 0.5.6, PortAudio V19.7.0): `default.hostapi=0`, `default.device=[1, 4]` (both MME);
   MME input devices = `[0] 'Microsoft Sound Mapper - Input'`, `[1] 'Microphone (HyperX QuadCast S)'`,
   `[2] 'Microphone (HyperX Cloud III S '` (truncated to 31 chars); the same mic also appears at
   10 (DirectSound), 23 (WASAPI), 38 (WDM-KS). MEASURED `python /tmp/vcv01/check.py` with
   `sd.check_input_settings(device=i, samplerate=16000, channels=1, dtype="int16")` (no stream:
   sounddevice.py:691-694 → `Pa_IsFormatSupported`): MME 0/1/2 **OK** (0.0–0.8 ms),
   DirectSound 9/10/11 **OK**, WASAPI 23/24 `PortAudioError: Invalid sample rate [-9997]`,
   WDM-KS 31/32 `Sample format not supported [-9994]`, 38 `[-9997]`. So MME is the only host API whose
   every input accepts the listener's 16000/1/int16, and it is `sd.default.hostapi`, i.e. the family
   `device=None` already opens. MEASURED name lookup on MME: `'Microphone (HyperX Cloud III S '` → [2],
   while the full name `'Microphone (HyperX Cloud III S Wireless)'` → [] (MME truncation).
2. MEASURED (real dispatcher, `python /tmp/vcv01/warn2.py`): a warning event without a `phrase` key is
   swallowed — `controller.py:484` `self.warnings.append(f'{event["phrase"]}: ...')` raises KeyError,
   `controller.py:457` catches it into `errors`; result `warnings=[]`, `errors=["warning: 'phrase'"]`,
   tooltip `"Voice Commands — paused — warning: 'phrase'"`. The design's mic warning
   (`{"type": "warning", "message": ...}`) would therefore never reach the Status tab or tooltip as a
   warning. This is the shared code path of every phraseless warning.
3. HYPOTHESIS (only one mic of each model on this PC, so unprovable here): two identical mics share one
   31-char MME name → the resolver's exact-name search matches the first; use first-match order and keep
   it documented.
4. MEASURED cold cost: `python /tmp/vcv01/init.py` (fresh process) `import sounddevice` = **237 ms**
   (`Pa_Initialize` runs at import, sounddevice.py:2973), then the first `query_devices()` = **0.21 ms**
   (warm 0.2 ms), `query_hostapis()` 0.1 ms. So enumeration is cheap ON THE TK THREAD, but a lazy
   `import sounddevice` inside a Tk callback would cost 237 ms — the module must be imported at import
   time of `listener.py` (it already is, listener.py:33-35).

INVESTIGATOR AGREEMENT
"single investigator"

PLAN + TEST RADIUS
- settings.py:48,193-200 — `mic_device: int | str | None`; keep None | int ≥ 0 (not bool) | non-empty str,
  everything else → error + `MIC_DEVICE` (null). One function for the rule so `load` stays the only place.
  Blast radius: `tests/test_settings.py:229-237` uses `mic_device="0"`, which becomes VALID — that case
  must move to a truly bad value (`3.5` or `[]`) with the new message text.
- listener.py — add `resolve_input_device(mic_device) -> (index|None, warning|None)` and
  `input_device_names() -> list[str]` (both over `query_hostapis(sd.default.hostapi)["devices"]`, inputs
  only, one module constant for the host API; unsupported = `check_input_settings` is NOT used, see
  ALTERNATIVES). `_open_source` (listener.py:199) keeps its CURRENT signature and resolves there
  (`sd.query_devices(i)` raises `PortAudioError` for 999/-1 — MEASURED — so wrap it), puts
  `{"type": "warning", "message": "microphone '<name>' not found, using the Windows default"}` on the
  queue and passes `device=index or None`. It runs before the `listening` event (listener.py:137-138), so
  the order is warning → listening. Blast radius: `tests/test_settings.py:315`
  (`test_mic_stream_uses_instance_mic_device`, `mic_device=4`) — index 4 is MME **'Speakers (HyperX Cloud
  III S Wi'**, an OUTPUT-only device, so post-fix it resolves to `(None, warning)` and that test must use
  a real MME input index read from `query_devices()` (measured: 0, 1 or 2).
- controller.py:484 — `event.get("phrase")`, and omit the `"<phrase>: "` prefix when absent. This is the
  one shared-logic fix; `tooltip`/`_render_notice` already read `warnings`.
- window.py:281-394 (Commands tab) + 641-652 — "Microphone" section: `CTkOptionMenu` with
  `["Windows default", *input_device_names()]` plus `"<name> (not connected)"` when the saved name is
  absent from `values` (`CTkOptionMenu.set` neither validates membership nor runs the command —
  ctk_optionmenu.py:385-395, so a label not in `values` would make `index()` raise; `configure(values=…)`
  replaces the list without touching the selection, :267-269), a Refresh button, and Apply →
  `_start_apply(commands, state, mic_device=<choice>)` — add that one optional parameter so the picker and
  the form's Save share ONE apply path (stop+start under `_toggle_lock`; `apply_settings` already keeps a
  paused app paused, controller.py:386-422). Re-render the menu only when `(saved mic, names)` changed,
  else every `drain()` repaint resets a half-made choice. Disable while `state["errors"]` (broken file).
  Never `import sounddevice` on the Tk thread (237 ms).
- REGRESSION: `test_a_saved_microphone_name_resolves_to_its_index_at_start` in
  `tests/test_mic_picker.py` — module-level imports only pre-existing names (`settings`, `controller`,
  `listener`), body: write a settings.json holding the REAL MME name (read at test time), `settings.load`
  → `assert errors == []` and `config.mic_device == name` (fails pre-fix as a plain assertion, no load
  error), `controller.build_listener(...)` + `monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)`
  → `_open_source` → `assert isinstance(seen["device"], int)` and `== the MME index`. Other picker tests:
  `assert hasattr(window, "mic_menu")` first, so pre-fix they fail as an assertion, not an AttributeError.
  Run: `py -3 -m pytest -q tests/test_mic_picker.py tests/test_settings.py tests/test_listener.py`
- Must stay green: the whole suite (`py -3 -m pytest -q`, 124 today) — cross-cutting (settings schema +
  listener + controller + window). Note tests/app_helpers.py's factory (app_helpers.py:156-159) does NOT
  pass `mic_device`, so no test may rely on it; assert through `build_listener` instead.

ALTERNATIVES CONSIDERED
- Hand the saved NAME straight to `sd.RawInputStream(device="…")` (sounddevice accepts name substrings,
  sounddevice.py:472) and drop the resolver. REJECTED — MEASURED: `sd.query_devices("Microphone (HyperX
  QuadCast S)")` raises `ValueError: Multiple input/output devices found` (it matches MME 1, DirectSound
  10, WASAPI 23, WDM-KS 38; sounddevice.py:2852-2895), i.e. sounddevice would pick across host APIs and
  can land on WASAPI, which cannot open 16000 (measured above).
- Use WASAPI or DirectSound for full, untruncated names. REJECTED — WASAPI fails 16000 for both mics here
  (`-9997`), WDM-KS fails 2 of 4; MME is the only host API where every input passes and it matches
  `sd.default.device`.
- Filter the picker list by `check_input_settings`. REJECTED — all 3 MME inputs already pass (≤0.8 ms), so
  it changes nothing today, and it adds a raise path for a freshly hot-plugged device that would hide a
  device the user may still want.

RISK / BLAST RADIUS
`settings.load`'s mic rule (error text + the `str` case) touches every load: controller start, editor,
tests. The listener's `_open_source` now emits a warning per failing start — the tray title has
`TITLE_MAX = 120` (tray.py:48), so a long truncated MME name + the message will be CAPPED in the tooltip
(full text stays in the Status tab). Must NOT change: recognition (grammar/confidence/cooldown), the one
apply path's lock order, one listener at a time, `device=None` behaviour for `mic_device: null`
(byte-identical to today), and `settings.save`'s atomic `.tmp`+`os.replace` (one save at a time).
Applying while paused must stay paused (already true: controller.py:404-412).

QUESTION FOR ARCHITECT
The picker can only save what ONE host API reports, and MME truncates names at 31 chars (measured:
'Microphone (HyperX Cloud III S '), so the user sees a cut-off name in the menu and in settings.json —
accept that (my recommendation: MME, consistent with `device=None`), or do you want the label to show
the friendly full name from WASAPI while storing the MME name?

## LESSONS PROPOSED
- MME truncates device names to 31 chars (measured: `'Microphone (HyperX Cloud III S '` for
  "… Wireless"), and the FULL name matches no MME device — so a saved mic name must come from the same
  host API the resolver searches.
- `sd.query_devices("<name>")` raises `ValueError: Multiple input/output devices found` when the mic is on
  >1 host API (4 here: MME/DirectSound/WASAPI/WDM-KS), so a name can never be passed to `RawInputStream`;
  only an index can (sounddevice.py:2852-2895).
- On this PC only MME (and DirectSound) accept 16000/1/int16 for every input; WASAPI raises
  `Invalid sample rate [-9997]`, WDM-KS `Sample format not supported [-9994]` — `check_input_settings`
  is the cheap probe (`Pa_IsFormatSupported`, sounddevice.py:691-694, opens no stream).
- `controller._handle` requires `event["phrase"]` for a warning; a phraseless warning lands in `errors` as
  `"warning: 'phrase'"` and never reaches `warnings` (measured through the real dispatcher). New warning
  kinds must go through `event.get("phrase")`.
- `import sounddevice` costs 237 ms (Pa_Initialize at import, sounddevice.py:2973) while `query_devices()`
  is 0.2 ms — never import it lazily inside a Tk callback.
```

## Item

ITEM: v1-01b mic picker — choose the microphone in the window; saved by device NAME (stable) and resolved to an index at each listener start; Apply restarts the listener
TIER: 1
KIND: code
risk: high
USER-SPEC: ledger Roadmap v1.1b + Design intake I7 ("go v1") + Decisions 2026-12-04 "Architecture" (user "approved")
TEST-CMD: py -3 -m pytest -q

SYMPTOM (needed, not a defect):
`settings.mic_device` is an `int | None` index (settings.py:48) passed straight to `sd.RawInputStream(device=…)`
(listener.py:202). Nothing in the UI sets it. A Windows device INDEX changes when a headset is plugged in or after a
reboot, so a saved index can silently point at a different microphone.

DESIGN (binding; lessons L18, L19, L22–L24, L31–L35):
1. `mic_device` accepts: `null` (Windows default mic, today), an `int` (legacy index, still honoured), or a `str`
   (the device NAME as `sounddevice` reports it). The picker saves the NAME. `settings.load` validation: int >= 0 or a
   non-empty str or null; anything else → error + default (null), as the other rules do.
2. One public resolver, e.g. `listener.resolve_input_device(mic_device) -> (index | None, warning | None)`:
   null → (None, None); int → that index if it is an input device, else (None, warning); str → the index of the input
   device with that exact name on the chosen host API, else (None, "microphone '<name>' not found, using the Windows
   default"). The listener calls it at EACH start; a warning becomes a `warning` event (Status tab + tooltip) and the
   listener runs on the default mic instead of failing.
3. Host API: `sounddevice.query_devices()` lists one physical mic several times (MME, DirectSound, WASAPI, WDM-KS).
   The investigator MEASURES on this PC which host API lists each mic once and accepts 16000 Hz / 1 ch / int16 with
   `sounddevice.check_input_settings(...)` (it opens NO stream; cite the docs/installed source). Use that host API
   (expected: MME, `sd.default.hostapi`) for both the picker list and the resolver.
4. Picker UI in the Commands tab (or a small "Microphone" section under it): a `CTkOptionMenu` with "Windows default"
   + every input device name from the chosen host API; the current setting is preselected (a saved name that is
   missing shows as "<name> (not connected)"). A "Refresh" button re-reads the device list. Apply = save
   (`settings.save`, serialised, L32) + the same listener restart path as the editor's Save (one code path; never two
   listeners, L18). Applying while paused stays paused.
5. Device enumeration runs off the Tk thread if it takes > 100 ms (measure the first call in a fresh process, L31);
   the Tk thread never waits on it.

SCOPE: `settings.py` (mic_device type + validation), `listener.py` (resolver + call at start; no recognition change),
`controller.py` (apply path reuse, device list off the Tk thread if needed), `window.py` (picker), tests.

TESTS (real `sounddevice` for enumeration and `check_input_settings` only — NEVER open an input stream; real CTk on
the main thread with the root withdrawn; real settings files under tmp_path; L1–L35):
- resolver: null / valid int / int that is an OUTPUT-only device / name present / name missing → exact results; use
  names and indexes read from the REAL `query_devices()` of this PC (skip with a clear reason only if the PC has no
  input device);
- load: legacy int, str name, bad values (-1, "", 3.5, []) → validation as specified; save → load round trip of a name;
- picker: lists "Windows default" + the host API's input names, no duplicates; preselects the saved name; a missing
  saved name shows "(not connected)";
- apply while listening → settings.json holds the name, ONE listener thread afterwards, and the new Listener got the
  resolved index (assert on the constructed Listener / factory call, no stream opened); apply while paused → paused;
- a saved name that is missing → the listener start emits the warning event and uses the default (no crash);
- Tk thread never blocked > 100 ms by enumeration (time the main-thread call, cold, L31);
- REGRESSION: the "saved name resolves to its index at start" test (pre-fix has no name support).

OUT OF SCOPE: audio level meter, testing the mic by recording, model path editing, hotkey recording, .exe,
recognition changes, `vosk-model-small-en-us-0.15/` (protected), the .bat files.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`, even if a gate note allows it. Put
proposed CLAUDE.md wording in the result under "DOCS FOR ARCHITECT". Roles never pip-install.

RULES: tests import the REAL libraries, no catch-all mocks; cite docs or installed source lines for every NEW external
API call (`sounddevice.query_devices`, `query_hostapis`, `check_input_settings`, `CTkOptionMenu`); NEVER open an input
stream or the real mic, never send real keys, never show OS dialogs (L27), never touch the real APPDATA settings;
the user's tray app runs and holds the lock — never start app.py.

---
Decision: reply with the decision line as exactly one of:
APPROVE (optionally followed by — <short note>)
REJECT: <reason>
ASK_USER: <question>
The runner writes .forge/items/v1-01b-mic-picker/02-gate1.decision.md from this reply.
A preamble may come before the decision line and notes may follow it, but output the decision line EXACTLY ONCE — a second, different decision line makes the decision unparseable. If you APPROVE a plan that changes the item's scope from item.md (re-scope), the notes MUST state the amended scope in full, starting with AMENDED SCOPE:
(the decision file number must match this request: 02)
