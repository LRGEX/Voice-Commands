# DiscordClipVoice ledger (current state + backlog; forge items live in .forge/items/, one folder per item)

## Current position
- 2026-12-08: Running `v3-18-test-hygiene` (Tier 1, `TEST-ONLY: true`; suite 468 s > 390 s) per user request. `v3.2` installed locally on `dev` (`62dd771`), awaiting `v3.2.CP` verdict. Released `v2.2.0` (`main` = `f58ad4a`). Roles on DeepSeek; gates on `agy` (`gemini-4-neon-medium`).

## Standing rules
- Branch `dev` = work; `main` = releases only + GitHub default branch (2026-12-06); remote `origin` = https://github.com/LRGEX/Voice-Commands (private). `main` only with the user's explicit "release" (not automatically after every batch; if a long set of unreleased features/fixes accumulates, the Architect reminds the user once — I47).
- Gates (since 2026-12-07, I43): `gate.mode: agy`, `gate.model: gemini-4-neon-medium` (F132; Architect adds `GATE-EFFORT: high` per item for Tier 2 or `risk: high` items when needed; fallback `gate.mode: claude` = Opus one-shots). The Architect writes items, handles ASK_USER, escalations, spot checks.
- Roles (switched back to DeepSeek 2026-12-07 per I39/I40 stop rule): `openrouter-nitro/deepseek/deepseek-v4.1-flash-1017` (thinking HIGH/MEDIUM/MEDIUM). MiMo pilot (`xiaomi/mimo-v2.6-flash`, $12.00 Xiaomi credit) result over 4 items (`v3-06`, `v3-10`, `v3-11`, `v3-12`): 4/4 first-pass (0 audit REJECT rounds), `$0.501` spent (`$11.50` remaining, avg `$0.125`/item), BUT `v3-12` hit 3× `1750 s` auditor timeouts (3h26m wall) and `v3-10` hit 1× 60 min builder timeout (2h30m wall) → stop rule triggered, back to DeepSeek. Per-role thinking via runner F114 config `thinking`: investigator HIGH / builder MEDIUM / auditor MEDIUM (user I29, 2026-12-06). GLM 5.4 rejected: too slow.
- Measured 2026-12-04 (DeepSeek, medium task, no level suffix): 65 s wall, 56 s reasoning, 11.9k tokens, ~184 tok/s, $0.006. Intermittent stalls seen on the Morph host (2 calls hung >120 s, not reproduced).
- Recognition logic (grammar trick, confidence cutoff, cooldown) is frozen except as the locked roadmap changes it (v0.3 multi-command, user I4). v0.1 moves it AS-IS. New UI code goes in new files.
- Autostart: HKCU Run value `VoiceCommands` → `%LOCALAPPDATA%\Programs\VoiceCommands\VoiceCommands.exe` (since 2026-12-05 08:55). The Startup-folder VBS is gone. Roles never touch the real Run key or Startup folder (L42).
- Never run two listeners at once (double Alt+C clips). Tests NEVER send real keystrokes: the key sender is injected.
- Items must state: the builder never edits `CLAUDE.md` or `.forge/**` (runner-forbidden), even if a gate note allows it; docs go in the result as DOCS FOR ARCHITECT.
- The user's app runs as the INSTALLED VoiceCommands.exe (holds the mutex). Roles never start app.py or the exe in normal mode. An `agy` Architect NEVER launches `VoiceCommands.exe` after a local install: `agy` commands run on a hidden desktop (`WinSta0\exebox-...`), so the app starts invisibly and blocks the user's Start-menu launch via the single-instance mutex — tell the user to launch from the Start menu instead.
- Python: `py -3` = C:\Program Files\Python312 (3.12.10) with vosk, sounddevice, keyboard; pytest-xdist 3.8.0 --user 2026-12-06 (user I26/"approved"); pytest 9.2.0, pystray 0.19.5, pillow 12.3.0, customtkinter 6.0.0 installed --user 2026-12-04; PyInstaller 6.22.3 --user 2026-12-05 (run `py -3 -m PyInstaller`); Inno Setup 6.7.3 per-user 2026-12-05: `%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe` (roles never pip-install; the Architect installs). Windows TTS voice: Microsoft Zira Desktop (en-US).
- Anti-hallucination rules (DeepSeek non-hallucination rate only ~36-39%, reasoning level barely changes it):
  1. Tests import the REAL libraries (vosk, sounddevice, keyboard, the UI toolkit). No catch-all mocks; a fake of an external API is an allow-list that rejects unknown methods.
  2. Items touching the audio thread, the UI thread or their interaction get `risk: high` (adversarial auditor).
  3. Every item requires the builder to cite the library docs (URL or installed-package path) for each NEW external API call.
- GitHub CI (user 2026-12-06): NO workflow on push. Tests run locally per item. ONE workflow `.github/workflows/release.yml` runs only on a `v*` tag the user asks for: tag == version.py, full tests, build exe + setup, exe self-test, GitHub Release with the setup attached. No `ci` block in runner.config.json (nothing to watch per push).
- Research (pi one-shots, saved; also 2026-12-06-openrouter-spend.md): `.forge/research/2026-12-04-deepseek-v4.1-flash.md`, `.forge/research/2026-12-04-glm-5.4.md` (model choice for the roles; GLM 5.4 rejected as too slow).
- Runner synced to forge-runner 640cea61 (2026-12-07, "runner update": F138 agy effort slug rewrite live — `GATE-EFFORT` rewrites level-suffixed agy slugs instead of passing conflicting `--effort`; no `defaults/` diff, no new project actions; A4, A5 applied). Earlier sync b05867ea (2026-12-07), 9b19dc10 (2026-12-06). Roles come from the runner's defaults (no `.forge/roles/` copies here), so role changes apply automatically. Config: F114 `thinking` (above); F115 `testHygiene.maxSuiteSec: 390` (I44, raised from 320 after 326 s on v3-05; `forge status` prints "test hygiene due" above 390 s → write a `SYMPTOM: test hygiene …` + `TEST-ONLY: true` item, tier 1/2). Automatic: F116 NEW-TESTS-CMD (fail-before evidence for a builder's other new tests), F117 role safety (no GUI probes, canary guard tests, save/restore outside-repo state). Actions A4, A5 applied (.forge/actions-applied.md).
- DeepSeek cost experiment (I29) RESULT 2026-12-06: 3/3 items approved first time (v3-03 after its re-run); cost vs similar past items: v3-02b $0.056 vs $0.181, v3-03(-r) $0.232 vs $0.29-0.40, v3-04 $0.072 vs $0.04-0.05 → rule "cost down + approvals same" → KEEP auditor medium. (Plan was: the next 3 items run with investigator high / builder medium / auditor medium. After each: `py -3 .forge/drafts/usage_per_item.py "%USERPROFILE%/.pi/agent/sessions/--C--Users-n1a1b1-Documents-DiscordClipVoice--"` → record $ per item, first-pass approval (no audit REJECT), correction rounds in Metrics. Baseline: $0.21 per item average, 12/23 items first-pass; compare with similar-size past items. Rule: cost down + approvals same → keep; approvals down → auditor back to high; unclear → 2 more items.
- pi (role model) cost policy (I29 + I38; Opus is out of scope here): thinking investigator HIGH / builder MEDIUM / auditor MEDIUM — measured $0.22 → $0.12 per item, approvals unchanged (3/3 first pass). Do NOT cut further: builder low / investigator medium save ~$0.01-0.02 per item but risk fix rounds; DeepSeek v4.1 flash is already among the cheapest models. The one lever that matters: AVOID fix rounds and escalations (v3-01 alone $0.79 ≈ 7 normal items) — write exact measurable acceptance rules (state every edge: v3-03/v3-04 knob gaps), keep items small, fit any measure plan inside the 1750 s role limit (v3-02). Set `risk: high` (2nd auditor) only for audio-thread / concurrency / real-system-state items, not every UI item; `hard: true` rarely. Measure pi cost per item with `.forge/drafts/usage_per_item.py` until Forge records role usage itself (forge inbox 2026-12-06 "role-usage").
- Research: .forge/research/2026-12-06-openrouter-spend.md (OpenRouter key-management API, per-key usage, usage.cost; basis of the forge inbox role-usage amendments).
- Architect item rules (2026-12-07, from v3-01/v3-03/v3-04/v3-05): (1) A re-run whose open findings are missing TESTS on correct code gets NO PRE-FIX (fail-before against the base); check `forge rerun` did not copy the parent's PRE-FIX. (2) Split big UI items: an animation or other stateful UI behaviour is its own item (v3-05 took 3 runs ~$0.55 DeepSeek + ~$2.2 gates; v3-01 2 runs). (3) State every visible edge in UI acceptance rules (the knob gap needed v3-03 AND v3-04). (4) A rendered image/state needs a widget-level read-back pin (`cget("image")`), not only the cached object.
- Spot checks so far: v0-03b, v0-05, v1-02, v2-03, v2-06, v3-01-r, v3-03-r, v3-05-r-r, v3-13-pause-hotkey-ui — no leaks (`.forge/spot-checks/`). Next one: the runner names it.

## Design intake
- I1 2026-12-04 user: "make it have a UI and such" — verdict: accept; UI around the working listener, recognition unchanged.
- I2 2026-12-04 user wants it "small, beautiful, doesn't take time" — verdict: accept; CustomTkinter + pystray (RAM-light, pure Python).
- I3 2026-12-04 user: "add the window in v0" — verdict: accept; v0 = tray + status window (status, recent clips); settings editing stays v1.
- I4 2026-12-04 user: "add other phrases and hotkeys … make it a general app" — verdict: accept; settings = list of commands, grammar = all phrases + [unk], vocabulary check; non-hotkey actions → backlog.
- I5 2026-12-04 user: "Locked" — the v0/v1 roadmap above is the locked spec; later changes need the user's OK.
- I6 2026-12-05 user, checkpoint v0.CP: "all works" (steps 1-5); the optional logout/login autostart test was NOT done.
- I7 2026-12-05 user: "go v1". Architect split v1.1 into v1.1a (editor) + v1.1b (mic picker) for builder-run length (v0-04/05 ran ~90 min); added v1.0 fix + v1.CP. No spec change.
- I8 2026-12-05 user: "also do the exe you have approval" — v1.2 approved (was optional).
- I9 2026-12-05 user: "everything moves to the exe no start bat" — verdict: accept; split v1-02 (exe build + self-test + model path) and v1-03 ("Start with Windows" in the app via HKCU Run key, remove all .bat files, migrate the old VBS).
- I10 2026-12-05 user: model bundled (self-sufficient exe; Architect recommended bundle over download) + "same as any exe app" → "approved": per-user install %LOCALAPPDATA%\Programs\VoiceCommands, Start-menu shortcut, Run-key autostart, settings stay in %APPDATA%\VoiceCommands. The Architect performs install + migration after v1-03.
- I11 2026-12-05 user: "going to sleep, finish everything unless a blocker arrives, per rules" + "do everything necessary, I want to wake up to a working exe if no blockers".
- I12 2026-12-05 user (v1.CP partial): "Perfect. I like it for now" — v1 accepted by the user (Exit + restart from the exe works; editor/mic/reboot not separately reported). Installer requested: "first stage is the installer", then "the UI modification … build me a perfect UI … better than what we have".
- I13 2026-12-05 user: "everything approved the logo and everything" — design/ui-v2.html is the LOCKED UI spec for v2 (tokens, layout, Activity / Commands / Settings tabs, keycaps, hotkey recorder, level meter, sound on trigger, theme, tray menu with Start with Windows, logo).
- I14 2026-12-05 user: "Approve anything necessary for this job to finish until the checkpoint of V2 install and then install and everything. So everything is working. I'm going out." + "only stop … per rules on blockers". Full auto through v2.4, then the Architect builds the setup, installs it over the manual install, verifies; v2.CP stays the user's test.
- I15 2026-12-05 user: "uninstall voiceattack you have approval" + "approved the cleanup" — done by the Architect: VoiceAttack 2.2.0.0 (winget), orphan Run value VoiceAttack2, Speech Platform Runtime x64 + TELE en-US (msiexec). Run key 11 values after.
- I16 2026-12-05 user, checkpoint v2.CP: "amazing. I tested it, it's working as intended. Most of the things that I tested" — v2 accepted by the user; not every point reported (reboot/autostart at login unconfirmed).

- I17 2026-12-05 user: reboot OK, commands trigger, "the new UI is perfect, although its responsiveness is somewhat lacking" → backlog. Level meter: "I want it to be smooth … so the user knows when he's talking" → "Approved on all": v2-06 = 0.1 s mic blocks for the level, rejoined into the SAME 8000-frame chunks for Vosk (recognizer input byte-identical) + fast-rise/slow-fall bar. Release to main approved + exe on GitHub Releases; CI only on release tags (no per-push run).
- I18 2026-12-05 user: "sound on trigger … didn't sound anything". Architect measured: click call OK (175 ms) but inaudible; SystemAsterisk + a 400 ms tone heard on the HyperX headset; the click right after the tone NOT heard → the 30 ms cue itself. Approved as a new item v2-07 (~150 ms cue + a Test button), run fully.
- I19 2026-12-06 user: "an ever growing set of tests is not the way to go" + "prune run should be a full run with gates … so it gets opus judgment" + likes a toggle setting. Verdict: accept. Project item v2-09-test-hygiene (renamed v3-00-test-hygiene, I22) = TIER 1 (Opus gates), after the release (first item of the next plan): measure durations, fold duplicates (parametrize), remove only with mutation proof, keep every REG test; metric = suite wall time + test lines. Forge inbox: 2 bullets (test-growth + amendment: `testHygiene.every` toggle, never tier 0).
- I21 2026-12-06 user, checkpoint v2.1.CP: "all works and realease" — in-game test passed (clips, cue, meter, Test button); release approved: main created from dev, tag v2.1.0 → release.yml.
- I22 2026-12-06 user, after the Architect's feature list (v3.0 quality · v3.1 app filter + pause hotkey · v3.2 more actions · v3.3 per-command switch + import/export): "v3.0 for now" — v3.0 = test hygiene + window responsiveness. v3.1-v3.3 are proposals only (not approved).
- I23 2026-12-06 user on responsiveness: "switching is kinda fine, clicking is fine, scrolling is slow, opening window from tray has visual white glitches and slow kinda" → v3-01 scope = scroll + open from tray.
- I24 2026-12-06 user: "loads white and changes to dark" + light theme: "the button itself is white so it merges with the background" → folded into v3-01 (switch contrast >= 3:1 both themes).
- I25 2026-12-06 user: "switching themes is slow also" → folded into v3-01 (measure; a theme save must not restart the listener).
- I26 2026-12-06 user "ok" to the Architect's proposal: pytest-xdist (parallel tests) = a separate item AFTER v3-01 (v3-02-parallel-tests; new dev dependency, the Architect installs it; mutex/registry/test-name isolation per worker). v3-00 gave only -7 % wall time and removed no test (no proven-redundant test found).
- I27 2026-12-06 user "approved": install pytest-xdist 3.8.0 (done) + install the v3-01 build for the user's feel check (done 14:22).
- I28 2026-12-06 user on the installed v3-01 build (screenshot): light-theme toggle knob still white (CTk knob is larger than the track; v3-01's rule missed knob vs card — Architect item gap); mouse-wheel scroll OK; fast scrollbar drag duplicates elements; Dark<->Light not instant; opening from tray FIXED (no white flash). "approved" → v3-03-window-polish (tier 2, risk: high) after v3-02.
- USER PAUSE 2026-12-06: "pause after v3-02" → HANDOFF step: after v3-02 is accepted (records written), STOP. Release condition: the user's explicit "continue". v3-03 waits (item committed, not started).
- I29 2026-12-06 user: DeepSeek cost "accumulated to a lot"; "approving is what matters" (judge by approvals). Architect measured (pi session logs, provider-reported cost): $5.14 total for 145 role runs / 5,050 calls — auditor 44 %, builder 40 %, investigator 17 %; reasoning = 72 % of output tokens but ~36 % of cost; input+cache 49 %. Correction rounds double an item's cost (first-pass $0.04-0.30, 1-2 rounds $0.30-0.45, v3-01 escalation $0.79). The earlier "80 %" was the TIME share of one 2026-12-04 test call (56/65 s), not cost. "Approved": thinking investigator high / builder medium / auditor medium + a 3-item measurement (see Standing rules "DeepSeek cost experiment").
- I30 2026-12-06 user "A approved": v3-02 (pytest-xdist) DROPPED (xdist ~11 %, adds load flakes; pytest-xdist stays installed, unused); instead v3-02b-slow-tests (test hygiene, TEST-ONLY, tier 1, small measure budget). Pause still holds until "continue".
- I31 2026-12-06 user "ok accepted and we should set the max": v3-02b accepted as is (small gain); `testHygiene.maxSuiteSec` 240 → 320 (measured 264 s + 20 %; this PC measured the same suite at 197 s on 2026-12-06 morning and 274 s in the afternoon — load varies).
- I32 2026-12-06 user "approved": a short "## Test hygiene" section in CLAUDE.md (4 lines, "without bloating it") — added.
- I33 2026-12-06 user "A approved": v3-03 escalated (fail-before after-run failed at the builder commit e567dfe with old-code behaviour; the same command passes there in a fresh worktree and in the main checkout — CORRECTED: the after-run failed a load-sensitive timing ratio 2.22 > 1.6, not stale code; runner inbox corrected) → `forge rerun` → v3-03-window-polish-r (reuse e567dfe; no PRE-FIX: the record code is not the pre-fix).
- I34 2026-12-06 user on the v3-03-r build (screenshot): scrollbar drag better, theme switch better, tray open good; "only problem the toggle is still white in light theme" (knob = track height, touches the card at the ends; Architect item gap again). "approved" → v3-04-switch-knob (track-coloured ring around the knob, follows state). Then release v3.0 as 2.2.0 on the user's "release".
- I35 2026-12-06 user: new logo + listening animation (design/Listening mode animation-html.zip) → "ok E and the animation in the window mode only": mark E "Solid key" (rounded square, V → 3 bouncing bars + halo) replaces the header orb; tray icon STILL (grey V / green bars). → v3-05-new-logo.
- I36 2026-12-06 user (screenshot): remove the footer ("Offline · nothing leaves this PC" / "Close hides to tray") — folded into v3-05.
- I37 2026-12-06 user: About = "Developed by" + the LRGEX logo (assets/lrgex-logo-{dark,light}-theme.png, one per theme), "small but readable", the image used AS IS, no "LRGEX" text, always shipped with the exe (build fails / self-test FAIL without it) — "also fold it into 05".
- I38 2026-12-06 user: "record these in the right place so future architects of this project know" → the pi cost policy in Standing rules.
- I39 2026-12-06 user "approved": MiMo pilot. After v3-05(-r) is accepted (the re-run stays on DeepSeek): set runner.config.json models.{investigator,builder,auditor} = "xiaomi/mimo-v2.6-flash" (thinking unchanged: high/medium/medium); ledger Standing rules: pilot 2-3 items, compare first-pass, rounds, $/item (pi session logs; check pi records Xiaomi cost), wall time vs DeepSeek $0.12/item; a role over the 1750 s limit or approvals down → back to DeepSeek (one line). Probe 2026-12-06: medium/high ~8 s; tool test 22 s (DeepSeek 12 s), MiMo answered completely (DeepSeek omitted the LIMIT value). User has $12 unused Xiaomi credit.
- I40 2026-12-06 user: "will keep using until 12$ finishes, or if it is better than deepseek I recharge and keep using" → MiMo stays the role model until the $12 Xiaomi credit is used; Architect reports the running MiMo spend + remaining credit after each item; decide MiMo vs DeepSeek at the end (or earlier on clear data); stop rules (approvals down, role timeouts) still switch back to DeepSeek at once.
- I41 2026-12-07 user on the v3-05 build: "all good except the logo default is the V one not the bars; bars is only when animation". Architect understanding (user to confirm the colours): every STATIC mark is the V — tray (green V listening / grey V paused / red error), exe + Start menu + window icon (green V?), header when paused; the bars exist ONLY in the header animation while listening. Planned: v3-06-logo-v (tier 1, small, first MiMo item). User: "don't start anything, I have a forge item that must run" → PAUSE.
- I42 2026-12-07 user: "colors confirmed as you said" — tray green V listening / grey V paused / red V error; exe, Start-menu, window icon = green V. Item v3-06-logo-v written (not started: pause holds).
- I43 2026-12-07 user: "i want gate mode to be agy" + "gates as neon" — verdict: accept; `gate.mode: agy`, `gate.model: gemini-4-neon-medium` in `.forge/runner.config.json` (use `GATE-EFFORT: high` per item for high-risk items).
- I44 2026-12-07 user: "approved" — raise `testHygiene.maxSuiteSec` 320 → 390 (326 s + 20 %; two hygiene items already gave -7 % / -5 %).
- I45 2026-12-07 user, checkpoint `v3.CP`: "works and logo is changed and as wanted" + "release" — v3.0 accepted; release `2.2.0` approved (`main` ff to `dev`, tag `v2.2.0` → `release.yml`).
- I46 2026-12-07 user: "next is 3.1 lets plan it" + "approved" — **v3.1 locked**: per-command foreground app filter (`apps` exe list, empty = any app, silent on mismatch, no cooldown consumed) + global Win32 `RegisterHotKey` pause/resume hotkey (blank = off, anti-cheat safe, no global keyboard hook). Split into 4 items (`v3-10-app-filter-core`, `v3-11-app-filter-ui`, `v3-12-pause-hotkey-core`, `v3-13-pause-hotkey-ui`) + `v3.1.CP`.
- I47 2026-12-07 user: "relase is not on every batch of items its only on my say" + "add a reminder from tje archtic you if i forgot to release on a very long set of features or fixes" — recorded in Standing rules.
- I48 2026-12-07 user: "run them all on full auto i will come back to a batch finished and stop only for blockers per rules" + "auto install approved" — full auto for v3.1 (`v3-10` → `v3-13`) + silent local install & self-test (never launch exe from agy due to exebox hidden desktop); stop at `v3.1.CP` (no auto-release).
- I49 2026-12-07 user, checkpoint `v3.1.CP`: "everthing works" — v3.1 (per-command app filter + global pause/resume hotkey) accepted by the user.
- I50 2026-12-07 user: "fold it pause hotke record into 3.2" — Pause hotkey click-to-record (Settings → General, reusing `widgets.hotkey_from_event` with "Type it instead" fallback) folded into the `v3.2` proposal (not yet planned/locked).
- I51 2026-12-07 user: "plan 3.2" + "approved 3 of 3.2  3.3 later plan discuss after 3.2" — **v3.2 locked**: (1) Pause hotkey click-to-record + rising/falling pause/resume audio cue (when `sound_on_trigger` is on); (2) 4 new action types alongside `hotkey`: `media` (6 Win32 media VKs), `type` (Win32 Unicode `SendInput`), `launch` (`subprocess.Popen(..., shell=False)`, path + optional args, Browse button, path-exists check on Save), `url` (`http://`/`https://` in default browser); (3) Command "Test" button on each command card. Split into `v3-14-pause-hotkey-recorder`, `v3-15-actions-core`, `v3-16-actions-ui`, `v3.2.CP`. `v3.3` deferred until after `v3.2`.
- I52 2026-12-07 user: "approved on full auto" + "with auto install" + "pause after 1 item finishes i wanna update my treminals" + "keep deepseek" — DeepSeek confirmed as role model (`high`/`medium`/`medium`; MiMo pilot closed at `$0.501`/`$12.00` credit); **USER PAUSE** active after `v3-14-pause-hotkey-recorder`, resuming `v3.2` full auto + auto-install on `"continue"`.
- I53 2026-12-07 user: reported hotkey recording fragile (Ctrl, F12/F-keys) + "approvedf" — added `v3-17-hotkey-recorder-fix` (Tier 1) to `v3.2` full auto (after `v3-16-actions-ui`, before silent install & `v3.2.CP`): Win32 `event.keycode` (VK) first for Arabic/English layout-independent recording (`a-z`, `0-9`, `f1-f24`, `pause`, `scroll lock`, OEM punctuation via `MapVirtualKeyW`), `Ctrl`/`Alt`/`Shift`/`Win` via `event.state` + injectable `GetKeyState`, live held-modifier display, `"break"` on `<KeyPress>`/`<KeyRelease>`, `<FocusOut>` guard against `Alt`/`F10`.
- I20 2026-12-05 user: v2-07 approved as a NEW item (not folded), Test button included, "run fully".

## Decisions
- 2026-12-04 · UI = CustomTkinter (window) + pystray (tray), run by pythonw · ~15-25 MB extra RAM (estimate), pure Python, fast to build · rejected PySide6 (~150 MB install, 60-100 MB RAM), pywebview + Flet (WebView2/Flutter runtime ~80-150 MB RAM: too heavy beside WoW). User: "approved".
- 2026-12-04 · Architecture (user "approved"): app.py (entry) · tray.py · window.py · settings.py (settings.json) · listener.py (current loop moved AS-IS into a worker thread, events on a queue). Tk on the main thread; listener + tray in own threads; queue only, no cross-thread calls. Single-instance lock. Startup via pythonw app.py.

## Roadmap
### v0 — general voice-commands app: tray + status window, no console (minimal useful version)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v0.1 | item | v0-01-listener-module > v0-01-listener-module-r | | | pytest scaffold; loop moved AS-IS to listener.py (queue events, injectable key sender); equivalence test on REAL vosk with a Windows-TTS wav of the phrase + a non-phrase wav. Tier 1. |
| v0.2 | item | v0-02-settings | v0.1 | | settings.py + settings.json = a LIST of commands {phrase, hotkey, min_confidence, cooldown_sec}; today's command = entry 1; invalid file → defaults + error event. Tier 1. |
| v0.3 | item | v0-03-multi-command | v0.2 | | grammar = all phrases + "[unk]"; phrase → its hotkey; per-command confidence + cooldown; vocabulary check against the model (warn on unknown words). Tier 1. |
| v0.3b | item | v0-03b-model-in-worktree | v0.3 | | Test infra (Architect, not a spec change): the `model` fixture finds the Vosk model through the main repo, so fail-before is real (L13). Tier 0. |
| v0.4 | item | v0-04-tray-app | v0.3b | | app.py + tray.py: listener thread, on/off, status (icon colour + tooltip), exit; single-instance lock. Tier 2, risk: high (threads). |
| v0.5 | item | v0-05-window-status | v0.4 | | window.py (CustomTkinter): status, command list (read-only), recent triggers; opened from the tray. Tier 2, risk: high (Tk main thread + queue). |
| v0.6 | item | v0-06-startup | v0.5 | | Start.bat / Enable-Startup run `pythonw app.py`; deps customtkinter pystray pillow. Tier 1. |
| v0.CP | checkpoint | | v0.6 | done | USER tests in WoW: one listener, no console, window + tray work, clip works, RAM ~200 MB. |

### v1 — edit commands in the window
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v1.0 | item | v1-00-start-hidden-errors | v0.CP | | Start.bat in hidden (autostart) mode never waits at an invisible `pause`; errors → start-error.log + one visible message; gitignore start-error.log. Tier 1. |
| v1.1a | item | v1-01a-commands-editor | v1.0 | | Commands tab: add / edit / delete (phrase, hotkey, confidence, cooldown), live validation incl. vocabulary; Save = atomic settings.save + listener restart. Tier 2, risk: high. |
| v1.1b | item | v1-01b-mic-picker | v1.1a | | microphone picker (sounddevice input devices) saved as mic_device; Apply restarts the listener. Tier 1, risk: high. |
| v1.2 | item | v1-02-exe | v1.1b | | PyInstaller one-folder build (user I8): model bundled, model path from the app folder, `--self-test`. Tier 1. |
| v1.3 | item | v1-03-exe-startup | v1.2 | | Start with Windows in the app (HKCU Run key); remove all .bat files; migrate the old VBS (user I9). Tier 1, risk: high. |
| v1.CP | checkpoint | | v1.3 | done | USER: the installed exe — Start menu, Start with Windows, add a second command in the window and use it in game, switch the mic. |

### v2 — installer + UI v2 (design/ui-v2.html, user-approved I13)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v2.0 | item | v2-00-installer | v1.CP | | Inno Setup per-user installer: %LOCALAPPDATA%\Programs\VoiceCommands, Start-menu shortcut, Apps & features uninstall entry (uninstall closes the app, removes the Run value, asks to keep settings). Build script makes the setup .exe. Tier 1, risk: high. |
| v2.0b | item | v2-00b-test-hygiene | v2.0 | | Architect: flaky tooltip test (L19 race) + tests pass test-only quit-event names (v2-00 audit). Tier 0. |
| v2.1 | item | v2-01-ui-shell | v2.0b | | design tokens from ui-v2.html, header (status orb + master switch), segmented tabs Activity/Commands/Settings, footer, Dark/Light/System theme, the logo as .ico for exe + tray. Tier 2, risk: high. |
| v2.2 | item | v2-02-activity | v2.1 | | last-trigger card, recent rows with chips, banners (error + Try again, missing mic, skipped phrase), live mic level meter (listener emits throttled level events). Tier 2, risk: high. |
| v2.3 | item | v2-03-commands-ui | v2.2 | | command cards with keycaps, inline editor, hotkey recorder, delete confirm, last command undeletable. Tier 2, risk: high. |
| v2.4 | item | v2-04-settings-tab | v2.3 | | mic select + refresh + test meter, Start with Windows, sound on trigger, theme, About + Open settings folder; tray menu as designed. Tier 1, risk: high. |
| v2.4b | item | v2-04b-setup-dir | v2.4 | | Architect: build_installer.py main() defaults the setup into dist\VoiceCommands (the app folder) instead of dist\. Tier 0. |
| v2.CP | checkpoint | | v2.4b | done | USER: install with the setup .exe, use every tab, uninstall from Apps & features. |

### v2.1 — fixes + smooth meter + first GitHub release (user I17, I18)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v2.5 | item | v2-05-mic-error-on-settings | v2.CP | | a failed mic save shows on the Settings tab and the picker reverts. Tier 1, risk: high. |
| v2.6 | item | v2-06-smooth-meter | v2.5 | | 0.1 s mic blocks for the level, rejoined to 8000-frame chunks for Vosk (byte-identical), smoothed bar. Tier 2, risk: high, hard. |
| v2.7 | item | v2-07-audible-sound | v2.6 | | ~150 ms audible cue + Test button. Tier 1. |
| v2.8 | release | (Architect) | v2.7 | | version 2.1.0, release.yml, install here (user OK, not while gaming), user in-game test, merge dev → main, tag v2.1.0 → GitHub Release. |
| v2.1.CP | checkpoint | | v2.8 | done | USER: hear the new cue, see the smooth meter, clips still trigger in game. |

### v3.0 — quality: leaner tests, a responsive window (user I19, I22)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v3.0 | item | v3-00-test-hygiene | v2.1.CP | | durations, fold duplicates (parametrize), remove only with mutation proof, keep REG tests, machine-independent timing budgets (level 1 ms, mic Refresh 100 ms, Tk 100/200 ms), then the Architect removes the release.yml `--deselect`. Tier 1 (Opus gates, I19). |
| v3.1 | item | v3-01-window-responsiveness | v3.0 | | measure open / tab switch / control clicks / drain with listening on; fix the slowest. Tier 2, risk: high (Tk thread). |
| v3.2 | item | v3-02b-slow-tests | v3.1 | | test hygiene: the ~10 slowest tests faster, same proofs (v3-02 parallel tests DROPPED, I30). Tier 1, TEST-ONLY. |
| v3.3 | item | v3-03-window-polish | v3.2 | | toggle knob visible vs track AND card (v3-01 gap), no stale copies on fast scrollbar drag, theme switch <= 150 ms or one clean change. Tier 2, risk: high (user I28). |
| v3.4 | item | v3-04-switch-knob | v3.3 | | track-coloured ring around the knob (border_color follows state), user I34. Tier 1. |
| v3.5 | item | v3-05-new-logo | v3.4 | | logo E everywhere (tray still), header animation (window only, visible + listening), no footer, About "Developed by" + LRGEX logo shipped in assets/ (I35-I37). Tier 2, risk: high. |
| v3.6 | item | v3-06-logo-v | v3.5 | | static logo = V everywhere (tray green/grey/red, exe/Start-menu/window green); bars only in header animation (I41/I42). Tier 1. |
| v3.CP | checkpoint | | v3.6 | done | USER: static V logo everywhere, window responsive; release 2.2.0 approved (I45). |

### v3.1 — app filter + pause hotkey (user I46)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v3.10 | item | v3-10-app-filter-core | v3.CP | | Foreground exe helper (`ctypes`, injectable) + per-command `apps` in `settings.py` + `listener.py` gate (silent on mismatch, no cooldown used) + `controller.py` snapshot/diff. Tier 1. |
| v3.11 | item | v3-11-app-filter-ui | v3.10 | | Commands tab: app filter badge on cards + editor `apps` field with running-app picker. Tier 2, `GATE-EFFORT: high`. |
| v3.12 | item | v3-12-pause-hotkey-core | v3.11 | | Global pause/resume hotkey via Win32 `RegisterHotKey` (no hook, blank = off) in `settings.py` + `controller.py` / `app.py`. Tier 1, `risk: high`, `GATE-EFFORT: high`. |
| v3.13 | item | v3-13-pause-hotkey-ui | v3.12 | | Settings → General row to record or clear the pause hotkey (reuses existing hotkey recorder). Tier 1. |
| v3.1.CP | checkpoint | | v3.13 | done | USER: app filter + pause/resume hotkey verified ("everthing works", I49); release only on the user's "release". |

### v3.2 — pause hotkey recorder + audio cue + non-hotkey actions + command Test (user I50, I51)
| Step | Type | Items | Depends | Status | Note |
|---|---|---|---|---|---|
| v3.14 | item | v3-14-pause-hotkey-recorder | v3.1.CP | | Settings → General Pause hotkey click-to-record (`widgets.hotkey_from_event`, "Type it instead" fallback) + rising/falling pause/resume audio cue in `sounds.py`/`controller.py`. Tier 1. |
| v3.15 | item | v3-15-actions-core > v3-15-actions-core-r | v3.14 | | New `actions.py` + `Command`/`settings.py`/`listener.py`/`controller.py` for `hotkey`, `media`, `type`, `launch` (`shell=False`), `url` (`http/https`) + `controller.test_command()`. Tier 1, `risk: high`, `GATE-EFFORT: high`. |
| v3.16 | item | v3-16-actions-ui | v3.15 | | Commands tab Action Type selector in inline editor (swaps input per type + Browse for `launch`), card/Activity display, and Command "Test" button on cards. Tier 2, `GATE-EFFORT: high`. |
| v3.17 | item | v3-17-hotkey-recorder-fix | v3.16 | | Layout-independent Win32 `event.keycode` (VK) hotkey recording (`a-z`, `0-9`, `f1-f24`, `pause`, `scroll lock`, OEM), `GetKeyState` modifiers incl. `Win`, live held-modifier display, `Alt`/`F10` focus-theft guard (I53). Tier 1. |
| v3.18 | item | v3-18-test-hygiene | v3.17 | | Test hygiene (`TEST-ONLY: true`, Tier 1): cut suite wall time (468 s > 390 s across 483 tests) via shared fixtures/parametrize/faster waits, same proofs. |
| v3.2.CP | checkpoint | | v3.18 | | USER: test pause hotkey recorder + audio cue, all 5 action types, Test button, and fixed hotkey recorder (Arabic/Ctrl/F-keys); release only on the user's "release". |

## Backlog
- v3-04 overrides CTkSwitch's private `_draw` to inset the knob (CTk's border_width insets only the track): re-check on any customtkinter upgrade.
- Window responsiveness "somewhat lacking" (user I17, 2026-12-05): measure Tk main-thread time per drain/repaint/tab switch first. Ask the user what feels slow (open, tab switch, clicks).
- controller._request_model reuses an in-flight load for a DIFFERENT model path (model_path not editable yet; v1-01a note).
- `listener.reinitialize_audio` uses sounddevice PRIVATE `_terminate`/`_initialize` (no public API); re-check on a sounddevice upgrade.
- Actions other than hotkeys (start a program, type text, media keys) — user idea I4, after v1.
- Uninstall VoiceAttack + Microsoft Speech Platform runtime/en-US recognizer (CLAUDE.md pending tasks 1-2; not forge items, done by hand with the user).

## Next action
1. Running `v3-18-test-hygiene` (Tier 1, `TEST-ONLY: true`, DeepSeek + `agy` Neon medium).
2. `v3.2.CP` user check: test installed `v3.2` app (Pause hotkey recorder + audio cue, 5 Action Types + Test button, fixed Arabic/Ctrl/F-key recorder).
3. Release reminder (`I47`): 8 accepted items (all of `v3.1` + `v3.2`) are ahead of `v2.2.0`; say `"release"` whenever you want `v2.3.0` published.
4. Next roadmap: discuss/plan `v3.3` proposals (1. per-command enable/disable, 2. import/export, 3. headset auto-reconnect, 4. phrase aliases, 5. per-command "Fire again after silence" + delay). Leave `v3-02-parallel-tests` state untouched until `forge` adds an official drop state.

## Metrics
- 2026-12-04 · v0-01-listener-module-r · 6/6 pass · ~7.5 min wall · gates Opus G1 $0.43 (18 s) + G2 $0.54 (24 s) · escalated first run lost ~1 investigator+builder run (CLAUDE.md).
- 2026-12-04 · v0-02-settings · 44/44 pass · ~10 min wall · gates Opus G1 $0.43 (26 s) + G2 $0.53 (17 s) · first-pass accept.
- 2026-12-04 · v0-03-multi-command · 53/53 pass · ~9 min wall · gates Opus G1 $0.57 (20 s) + G2 $0.54 (19 s) · first-pass accept; fail-before vacuous (L13).
- 2026-12-04 · v0-03b-model-in-worktree · 56/56 pass · ~9 min wall · tier 0 (no gates) · first-pass accept.
- 2026-12-04 · v0-04-tray-app · 83/83 pass · ~88 min wall · gates Opus G1 $0.56 + G2 $0.48 · 2 correction rounds (untested guards; stale tray after self-ended run).
- 2026-12-05 · v0-05-window-status · 101/101 pass · ~87 min wall · gates Opus G1 $0.49 + G2 $0.64 · 1 correction round (thread REG too weak; switch desync on refused start).
- 2026-12-05 · v0-06-startup · 105/105 pass · ~20 min wall · first-pass accept · auditor probe popped 2 GUI dialogs (L27).
- 2026-12-05 · v1-00-start-hidden-errors · 108/108 pass · ~20 min wall · first-pass accept · builder probe ran a real Start.bat in a temp copy (disclosed, cleaned; L29).
- 2026-12-05 · v1-01a-commands-editor · 124/124 pass · ~2 h 18 min wall · gates Opus G1 $0.62 + G2 $0.50 · 1 correction round (Tk blocked 0.35-0.57 s on a double model load). Known edge: an in-flight load for a DIFFERENT model path is reused (model_path is not editable yet).
- 2026-12-05 · v1-01b-mic-picker · 152/152 pass · ~47 min wall · gates Opus G1 $0.52 + G2 $0.53 · 1 correction round (phrase-less warning crashed the console wrapper; refresh order unpinned).
- 2026-12-05 · v1-02-exe · 158 pass + 1 slow skipped · ~24 min wall · first-pass accept · Architect build + frozen self-test OK.
- 2026-12-05 · v1-03-exe-startup · 176 pass + 1 slow skipped · ~62 min wall · gates Opus G1 $0.59 + G2 $0.51 · 2 correction rounds (migration call unpinned; a guard test deleted the REAL Run key under mutation — restored, L42).
- 2026-12-05 · v2-00-installer · 180 pass + 2 slow skipped (1 flaky) · ~39 min wall · first-pass accept · real state checked unchanged (Run, Uninstall, Start menu).
- 2026-12-05 · v2-00b-test-hygiene · 181 pass + 2 slow skipped · ~58 min wall · tier 0 · flake proof 30/30 + suite 3/3 (builder) + 2/2 (Architect).
- 2026-12-05 · v2-01-ui-shell · 193 pass + 2 slow skipped · ~57 min wall · 1 correction round (tokens not applied to the shell chrome; no start segment).
- 2026-12-05 · v2-02-activity · 219 pass + 2 slow skipped · ~81 min wall · 1 correction round (mic card named the missing device, not the default in use).
- 2026-12-05 · v2-03-commands-ui · 237 pass + 2 slow skipped · ~78 min wall · 1 correction round (Space mis-mapped; stored cooldown > 60 showed no error).
- 2026-12-05 · v2-04-settings-tab · 261 pass + 2 slow skipped · ~50 min wall · first-pass accept.
- 2026-12-05 · v2-04b-setup-dir · 262 pass + 2 slow skipped · tier 0 · Architect-found (setup landed in the app folder).
- 2026-12-05 · v2-05-mic-error-on-settings · 264 pass + 2 slow skipped · ~28 min wall · gates Opus G1 $0.73 + G2 $0.65 · first-pass accept.
- 2026-12-06 · v2-06-smooth-meter · 283 pass + 2 slow skipped (263 s) · ~1 h 54 min wall · gates Opus G1 $0.57 + G2 $0.60 · hard (2 investigators) · 1 correction round (CTk mainloop-prelude race in a test).
- 2026-12-06 · v2-07-audible-sound · 287 pass + 2 slow skipped (277 s) · ~29 min wall · gates Opus G1 $0.50 + G2 $0.47 · first-pass accept.
- 2026-12-06 · v3-00-test-hygiene · 287 pass + 2 slow skipped · suite median 223.6 → 208.0 s (-7 %; 182 s at the tests step) · ~2 h 36 min wall · gates Opus G1 $0.67 + G2 $0.56 · first-pass accept · no test removed (no proven-redundant test; a 10→3 stress cut failed its mutation proof), 8 fixtures folded, budgets → ratios/barriers.
- 2026-12-06 · v3-01-window-responsiveness(-r) · 305 pass + 2 slow skipped (197 s) · ~3 h 08 min wall (escalated after 3 REJECT rounds ~2 h 19 min + re-run ~48 min) · gates Opus G1 $0.78 (orig) + re-run G1 $0.49 + G2 $0.50 · scroll 20→48 px/notch, theme titlebar 561→187 ms + no listener restart, switch contrast ≥3:1, open flash removed (paint time unchanged).
- 2026-12-06 · v3-02-parallel-tests · ESCALATED (investigator timeout 3x1750 s, no result) · ~1 h 27 min lost · no gates run · Architect item error (measure plan too large for the role limit).
- 2026-12-06 · v3-02b-slow-tests · 305 pass + 2 slow skipped · suite 274 → 261 s (runner total 264 s) · ~28 min wall · gates Opus G1 $0.50 + G2 $0.48 · first-pass accept · DeepSeek $0.056 (3 runs, 76 calls) — COST EXPERIMENT item 1/3 (auditor medium): first pass, 0 rounds; similar past item v3-00 (test hygiene, auditor high) $0.181.
- 2026-12-06 · v3-03-window-polish · ESCALATED at fail-before (runner after-run anomaly, code OK on re-check) · ~27 min wall · gate G1 only · re-run v3-03-window-polish-r.
- 2026-12-06 · v3-03-window-polish(-r) · 310 pass + 2 slow skipped (runner 261 s) · ~1 h 45 min wall incl. the escalation · gates Opus $0.76 (orig G1) + G1 $0.60 + G2 $0.58 · re-run first audit round · DeepSeek $0.232 both runs (6 runs) — COST EXPERIMENT item 2/3: first pass after re-run; similar UI items with auditor high v2-01..v2-04 $0.29-0.40.
- 2026-12-06 · v3-04-switch-knob · 315 pass + 2 slow skipped (runner 223 s) · ~16 min wall · gates Opus G1 $0.54 + G2 $0.48 · first-pass accept · DeepSeek $0.072 — COST EXPERIMENT item 3/3.
- 2026-12-07 · v3-05-new-logo · ESCALATED (3 audit REJECT rounds, converging) · ~1 h 45 min wall · re-run v3-05-new-logo-r.
- 2026-12-07 · v3-05-new-logo-r · ESCALATED "test cannot fail" (PRE-FIX = record code while the open finding was a missing test — Architect item error; also `forge rerun` copied the parent's PRE-FIX, runner inbox) · re-run 2 v3-05-new-logo-r-r against dev.
- 2026-12-07 · v3-05-new-logo(-r)(-r-r) · 336 pass + 2 slow skipped (runner 326 s) · ~3 h wall over 3 runs · gates $2.20 (list) · DeepSeek $0.548 (22 runs) · accepted in re-run 2, round 2 · Architect item errors: too big; wrong PRE-FIX on re-run 1.
- 2026-12-07 · v3-06-logo-v · 336 pass + 2 slow skipped (runner 279 s) · 50 min wall · gates agy `gemini-4-neon-medium` G1 42 s (37.7k tok) + G2 19 s (26.4k tok) · MiMo $0.047 (3 runs, 62 calls; first-pass, 0 rounds; running MiMo spend $0.047 / $12.00 credit).
- 2026-12-07 · v3-10-app-filter-core · 376 pass + 2 slow skipped (runner 257 s) · 2 h 30 min wall (1 builder continue at 60 min) · gates agy `gemini-4-neon-medium` G1 41 s (30.2k tok) + G2 34 s (45.6k tok) · MiMo $0.172 (4 runs, 184 calls; first-pass, 0 audit rounds; running MiMo spend $0.219 / $12.00 credit).
- 2026-12-07 · v3-11-app-filter-ui · 384 pass + 2 slow skipped (runner 245 s) · 1 h 05 min wall (+12 min inv before F132 workaround) · gates agy `gemini-4-neon-high` G1 150 s (107.4k tok) + G2 113 s (86.7k tok) · MiMo $0.082 (3 runs, 96 calls; first-pass, 0 audit rounds; running MiMo spend $0.301 / $12.00 credit).
- 2026-12-07 · v3-12-pause-hotkey-core · 420 pass + 2 slow skipped (runner 334 s) · 3 h 26 min wall (3× 1750 s auditor timeouts → I39/I40 stop rule back to DeepSeek) · gates agy `gemini-4-neon-medium` G1 63 s (50.4k tok) + G2 22 s (37.0k tok) · MiMo $0.200 (7 runs, 156 calls; first-pass, 0 audit rounds; final MiMo pilot spend $0.501 / $12.00 credit, $11.50 remaining).
- 2026-12-07 · v3-13-pause-hotkey-ui · 426 pass + 2 slow skipped (runner 364 s) · 35 min wall · gates agy `gemini-4-neon-medium` G1 43 s (46.0k tok) + G2 31 s (31.1k tok) · DeepSeek $0.051 (3 runs, 80 calls; first-pass, 0 audit rounds) · spot-checked clean.
- 2026-12-07 · v3-14-pause-hotkey-recorder · 437 pass + 2 slow skipped (runner 407 s; test hygiene due > 390 s) · 34 min wall · gates agy `gemini-4-neon-medium` G1 48 s (51.9k tok) + G2 39 s (44.8k tok) · DeepSeek $0.066 (3 runs, 81 calls; first-pass, 0 audit rounds).
- 2026-12-07 · v3-15-actions-core · ESCALATED at fail-before (`REGRESSION-CMD` builder typo `-t` instead of `-k`; all 469 tests passed at `710bac70`; F138 `agy` `gemini-4-neon-high` G1 worked on first try in 141 s) · 19 min wall · re-run `v3-15-actions-core-r`.
- 2026-12-07 · v3-15-actions-core-r · 469 pass + 2 slow skipped (runner 395 s) · 38 min wall · gates agy `gemini-4-neon-high` G1 34 s (42.2k tok) + G2 44 s (61.9k tok) · DeepSeek $0.098 both runs (5 runs, 106 calls; first-pass on re-run, 0 audit rounds).
- 2026-12-07 · v3-16-actions-ui · 477 pass + 2 slow skipped (runner 354 s) · 41 min wall · gates agy `gemini-4-neon-high` G1 151 s (114.0k tok) + G2 137 s (125.7k tok) · DeepSeek ~$0.116 (first-pass, 0 audit rounds).
- 2026-12-07 · v3-17-hotkey-recorder-fix · 483 pass + 2 slow skipped (runner 468 s; test hygiene due > 390 s) · 40 min wall · gates agy `gemini-4-neon-medium` G1 50 s (56.7k tok) + G2 18 s (31.7k tok) · DeepSeek $0.062 (3 runs, 78 calls; first-pass, 0 audit rounds).
