APPROVE — clean fix and Pause hotkey row; genuine fail-before, auditor ACCEPT, and full suite green (426 passed, 2 skipped in 364 s).

Notes:
- **Docs follow-up (Architect)**: update `CLAUDE.md` line 17's Settings → General card list to include the new Pause hotkey row (and optionally note the `_render_settings` docstring in `window.py` if touched later).
- **Test hygiene**: full suite ran in 364 s, still under the 390 s `testHygiene.maxSuiteSec` threshold.
- **Next**: v3.1 items (`v3-10` through `v3-13`) are all complete; ready for the local installer build, silent install, and `--self-test` verification before `v3.1.CP`.
