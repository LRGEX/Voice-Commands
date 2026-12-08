APPROVE — both adaptive silence detection and the Settings BACKUP card meet all acceptance criteria, pass the full suite, and pass audit with zero blocking findings.

Notes:
- Adaptive noise-floor tracker (`listener.py`) satisfies quiet-mic soft-speech preservation, noisy-mic silence detection, explicit fixed-threshold backward compatibility, and the `NOISE_FLOOR_MIN_RMS = 0.0016` digital-gap guard is a sound detail within scope.
- Settings **BACKUP** card (`window.py`) sits cleanly at row 2 between **GENERAL** and **ABOUT** with all existing seams intact and **ABOUT** restored to 4 rows.
- Audit confirmed both arms of `V324_REG` fail pre-fix (card order via fail-before, silence arm via independent pre-fix worktree check), L68 shared-window hygiene is respected, and the runner full-suite rerun passed (`py -3 -m pytest -q`, exit 0).
