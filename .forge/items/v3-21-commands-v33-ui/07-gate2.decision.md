APPROVE — all acceptance criteria met, fail-before and full 515-test suite pass, and all four auditor findings are minor and non-blocking.

Notes:
- Card ON/OFF switch (`widgets.Switch`, high-contrast tokens, `border_width=0`, `switch_height == 2 * corner_radius`), muted phrase + `"Off"` label, and non-blocking apply via `_start_apply(..., closes_form=False)` follow Gate 1 note 1 cleanly without blocking the Tk thread.
- Alias and silence re-fire badges render at card row 4 only when set, leaving existing `apps`/`warn` row pins and card tests green; `_editor_key` and `_form_command()` carry all four v3.3 fields cleanly (pinned by `V321_REG`).
- Test hygiene (L68) is satisfied: `tests/test_commands_v33_ui.py` uses one module-scoped `StatusWindow` on `shared_root` with `close_controller()` teardown (~5.7 s call time).
- Follow-up notes for ledger/lessons: guard `switch.get()` and `cget("state")` before reconfiguring in `_render_command_switches` (same pattern as `listening_switch` and `autostart_switch`); full suite wall time measured 627 s (above `maxSuiteSec: 560`), to be noted per I55 when updating the ledger.
