# Runner project actions applied here (ids from E:/forge-runner/.forge/project-actions.md)
- A4 2026-12-06 (no change needed: the suite takes ~3-4 min, far below the ~15 min where watchdog.idleSec matters)
- A5 2026-12-06 (kept the default retries.correction = 2: 3rd audit REJECT escalates, as v3-01 showed)
- A4 2026-12-13 (applied: full-suite TEST-CMD for window.py items + suite 934 s > the 900 s idle watchdog stalled v3-34/v3-36/v3-37; `watchdog.idleSec: 1800`)
