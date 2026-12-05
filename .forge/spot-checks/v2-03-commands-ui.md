# Spot check — v2-03-commands-ui (runner-picked, 2026-12-06, after v2-05 accept)

Order followed: symptom (item.md) → actual diff 53a75e3..a776237 (9 files, +1635/-188) → own probes + mutation → packets.

- Feature item (no root cause): the designed Commands tab. Checked the riskiest part, the hotkey recorder
  (`widgets.key_name` / `hotkey_from_event`, window.py `_bind_recorder`/`_unbind_recorder`).
- Own probes (real `widgets` + real `keyboard.parse_hotkey`): Ctrl+Shift+K → `ctrl+shift+k`; Space → `space`; F5 → `f5`;
  Alt+1 → `alt+1`; Shift+1 → `shift+!`, which `keyboard` parses to scan code 2 = the same physical key (it is even
  narrower than `shift+1`, which adds numpad 79). No defect.
- No global hook: the recorder binds `<KeyPress>` on the root only while recording and unbinds on every exit path
  (5 call sites in the diff); the test asserts no `keyboard` hooks after recording.
- Regression (own mutation, temp worktree at a776237, mutation printed "applied: 1"): `if state & MOD_ALT:` →
  `if False:` makes `test_the_recorder_captures_alt_c_from_real_tk_key_events_COMMANDS_RECORDER_REG` FAIL. It uses
  real Tk events (`root.event_generate("<KeyPress>", keysym=…, state=…)`).
- Scope: window.py, widgets.py, ui_theme.py, tests — inside the item; no listener/controller/settings change.
- Packets vs diff: the two correction defects (Space mis-mapped; stored cooldown > 60 s showed no error) are fixed in
  cf36ad9 and bb161b8/a776237 and pinned by tests, as the audit said.
- Leaks: none.
