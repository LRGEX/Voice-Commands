APPROVE — clean first-pass implementation and audit for `v3-14-pause-hotkey-recorder` (`a4c6fe6`).

- Scope and spec match `item.md` (I50/I51): `sounds.py` (`tone_wav`, rising/falling 150 ms cues, byte-identical `click_wav()` pinned by sha256), `controller.py` (`_on_global_hotkey` cueing on `vcv-sound` only when `sound_on_trigger` is True and state changed, silent on GUI/tray toggles, startup, and `exit()`), and `window.py` (click-to-record default with "Type it instead" fallback, mutual exclusion with Commands recorder, `widgets.hotkey_from_event` + `settings.validate_pause_hotkey`, clean disarm on Escape/Tab/FocusOut/tab switch/hide/destroy).
- Fail-before is genuine (REG fails on `player.calls == []` pre-fix, passes at `a4c6fe6`); auditor and runner full-suite runs both pass (437 passed, 2 skipped; exit 0).
- Note for post-accept tracking: runner suite wall time was 406.9 s (above `testHygiene.maxSuiteSec: 390`), so `forge status` may flag `test hygiene due` next.
