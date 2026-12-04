# DiscordClipVoice ledger (current state + backlog; forge items live in .forge/items/, one folder per item)

## Current position
- 2026-12-04: forge scaffold + runner config on `dev` (pushed to LRGEX/Voice-Commands, private). No items yet; no tests yet. The listener works (user-tested).

## Standing rules
- Branch `dev`; remote `origin` = https://github.com/LRGEX/Voice-Commands (private). `main` only with the user's OK.
- Gates: `gate.mode: claude` = Opus one-shots (`claude -p`, Claude Code default model). The Architect writes items, handles ASK_USER, escalations, spot checks.
- Roles: `openrouter-nitro/deepseek/deepseek-v4.1-flash-1017` (user's manual pi provider, routed to `morph/fp8`): all roles at pi's `defaultThinkingLevel: high` (~/.pi/agent/settings.json). User wants investigator high / builder medium / auditor high (2026-12-04), but the `:<level>` model suffix HANGS pi with this provider (measured: `…-1017:medium` and `:high` >90 s no output; plain id 3 s; `--thinking medium` 1 s) and Forge passes no `--thinking` flag, so per-role levels are blocked until Forge supports them. GLM 5.4 rejected: too slow (Z.ai ~72-87 tok/s, ~33 s to first token; a medium test task ran >8 min).
- Measured 2026-12-04 (DeepSeek, medium task, no level suffix): 65 s wall, 56 s reasoning, 11.9k tokens, ~184 tok/s, $0.006. Intermittent stalls seen on the Morph host (2 calls hung >120 s, not reproduced).
- Recognition logic in `discord_clip_voice.py` (grammar, MIN_CONFIDENCE, cooldown) is frozen unless the user asks. New UI code goes in new files.
- Never run two listeners at once (double Alt+C clips).
- Anti-hallucination rules (DeepSeek non-hallucination rate only ~36-39%, reasoning level barely changes it):
  1. Tests import the REAL libraries (vosk, sounddevice, keyboard, the UI toolkit). No catch-all mocks; a fake of an external API is an allow-list that rejects unknown methods.
  2. Items touching the audio thread, the UI thread or their interaction get `risk: high` (adversarial auditor).
  3. Every item requires the builder to cite the library docs (URL or installed-package path) for each NEW external API call.

## Design intake
- (what the user asked for + approvals — newest last, one line each)

## Decisions
- (date · choice · why · alternative rejected)

## Roadmap
### v0
| Step | Type | Items | Depends | Status | Note |
|---|

## Backlog
- (item ideas + rough scope, one line each)

## Next action
- (live steps only, as a numbered HANDOFF; finished steps move to .forge/ledger-archive.md)

## Metrics
- (per accepted item: date · suite pass/fail · gate costs)
