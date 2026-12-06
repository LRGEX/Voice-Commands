# Agent entry point for the Architect session (agy, Codex, Claude Code)

Runner roles (investigator, builder, auditor, gate): ignore this file. Follow your assignment only.

For the Architect session: this project's instructions are in `CLAUDE.md`. Read it fully before any work; it binds you.

- The forge loop and its commands ("runner work", "runner init", "runner update", "runner ci setup", "status", "roadmap",
  "wrap up") are in the forge-runner skill: `skill/SKILL.md` inside the Forge clone named in the next bullet.
  On one of these commands, read that file and follow it.
- Forge clone on this machine (the folder that holds `run.ts`, `docs/manual.md` and `skill/`): `E:/forge-runner`.
  The path is machine-specific. If this path does not exist here, correct it (ask the user once for the clone's folder);
  never edit this file while a runner item runs.
- The current state and the next action are in `.forge/ledger.md` ("Current position", "Standing rules", "Next action").
- Before another agent takes over, run "wrap up": every decision and project rule must be in the ledger, `CLAUDE.md`,
  an issue or a commit, never only in your own chat or memory.
