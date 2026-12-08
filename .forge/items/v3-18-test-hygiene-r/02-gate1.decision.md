APPROVE — plan matches I54 and addresses all 3 minor auditor findings cleanly within `TEST-ONLY: true` scope.

Notes for the builder:
1. **Strict `TEST-ONLY: true` hygiene**: Verify `git diff --name-status dev` has only `A`/`M` entries under `tests/**` (no product files, no deletions/renames/copies, no edits to `CLAUDE.md` or `.forge/`). Keep `REGRESSION: none (test-only fix)` and close the result with `DONE <sha>`.
2. **Preserve recorder isolation & exit-subject coverage**: Keep the 3 mapped recorders (`test_commands_recorder.py`, `test_hotkey_recorder_keys.py`, `test_pause_hotkey_recorder.py`) on their own module-scoped 1×1 roots, and keep `tests/test_pause_hotkey.py:177` calling `controller.exit()` directly.
3. **Clean up temporary worktrees**: If you create a throwaway worktree for the paired A/B timing on `tests/test_window.py`, remove it (`git worktree remove`) before finishing so no stale detached worktree is left behind.
