Gate 1 review is done. The plan matches the item and the investigator measured each trap. I did not run any code.

- **Switch question:** disable the master switch on error, as the item says. The tray's Listening still recovers. The user only gets the installed app after v2-04, so they never see the gap before v2-02's "Try again".
- **Scope:** the plan stays in scope, so no amended scope is needed.
- **Notes:** I added five conditions for the Builder. They cover tests and file hygiene.

APPROVE — disable the master switch on error as designed; the plan matches the item scope.
Notes for the Builder:
1. Switch on error: disable it as item.md says. The tray Listening item stays the retry path until v2-02 adds "Try again". No user sees the build between v2-01 and v2-02, because the install happens after v2-04. Pin it with a test: in the error state the switch is disabled, and a later recovery from the tray enables it again and it follows the state (L19, L23).
2. Theme persistence: `_start_apply` passes `theme=state["theme"]`. Add a test: set the theme to Light, save an edited command, reload settings.json, and assert `"theme": "light"` is still there. The listener restart on a theme Save is accepted.
3. Tray test change: replace the centre-pixel sample in `tests/test_tray.py` with the badge point `(size//2, size//8)`. Keep the assert that the 3 states give 3 different colours. List every changed test line and the reason in the result.
4. Window .ico: write it once per process to a unique temp path. Delete it on Exit if you can, and ignore a failed delete. Never write it beside the exe or into the repo.
5. Breathe: the tick is a plain method that re-arms only while the window is visible and listening, at an interval of 100 ms or more. Tests assert that the job id is cancelled; they do not assert that `after info` is empty (measured trap 4).

Recommendation: start the Builder on this plan.
