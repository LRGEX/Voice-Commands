## Q1 — Does it fix the item?

| # | Claim | Verdict | Evidence (post-fix tree, HEAD 59d883d) |
|---|---|---|---|
| F11 | Empty Settings notices take 0 px | PASS | `window.py:1289-1315` (`_form_message_label` + `grid_remove`; `_notice` = text + `_update_visible`), applied at `1236/1240, 1388, 1412, 1440, 1466, 1522, 1557, 2105, 3987, 4042, 5098, 5172, 5285` |
| F12 | Same in the editor | PASS | all 6 rows via `_form_message_label`/`_notice`/explicit hide (`2444-2452, 2565-2571, 2724, 2928, 2964-2976, 3098`) |
| F13 | Scrollbar only while needed | PASS | `widgets.py:462-500`: canvas `yscrollcommand` → `_sync_scrollbar`, `grid_remove()` at (0,1), `grid()` otherwise. Both directions proven naturally in the standalone test; my probe shows the real Commands/Activity/Settings frames are wired to it |
| F14 | Version once, in About | PASS | only `window.py:1605`; `update_version_label` gone; `UPDATE_LATEST` `392`, `_update_latest_text` `1910-1913`, stamp `1938` |
| F15 | One unbroken border, every state | PASS | `1472-1495`: inner body frame gone, children inset `padx=10, pady=2`, field 32 high. I also probed the **set** state: keycaps frame is inset `padx 12 / pady 2` |
| F16 | Link-style "Type it instead" | PASS | `_link_button` `1317-1330` (ACCENT_TEXT, `width=1`+`anchor="w"`, CTk's `hand2`), used at `1512` and `2454` |
| F17 | One right-aligned control column | **FAIL** | see Q2 major |
| F31 | "Your commands" | PASS | `142`, `1214`; count label removed; tab still `Commands (1)` |
| F32 | Clear hidden on an empty list | PASS | `4847-4851` |
| F33 | Middle ellipsis + "Show in folder" | PASS | `_ellipsize_middle_px` `5317-5361` (keeps name, measured, `startswith("C:")`), `372` |
| F38 | Sentence case, no gap in the exe | PASS | `autostart.py:36`; `window.py:487` reads it; `_notice` hides it when empty |
| F40 | Editor actions right, Save rightmost | PASS | `2679-2691` (`sticky="e"`, Cancel col 0, Save col 1) |

**Commands run:** `py -3 -m pytest -q tests/test_v36_layout.py` → **5 passed** (8.4 s); `py -3 -m pytest -q` (TEST-CMD) → **624 passed, 2 skipped** (13 m 47 s). Fail-before file read, not re-run: the REG test fails pre-fix on the F11 assertion (`mic_notice_label still reserves its row`), i.e. for this defect, and it is not a mock/tautology.

**Test quality:** level B as documented, no fakes, no E2E claim needed; the two new helpers are reached behind `hasattr` and fail pre-fix as named assertions (L18-safe). `test_V336_a_notice_still_appears_in_place` passing pre-fix is the declared control, correct in that role.
- **major, test blind spot:** the F17 block (`tests/test_v36_layout.py:135-146`) reads back the `minsize` the builder just wrote and asserts `"e" in sticky` — true for `"ew"`. It therefore cannot see that the layout does not do what it claims (below). Only `grid_bbox`/`winfo_x` on the live rows can.
- minor: the REG test's pre-fix failure stops at its first block, so the F15/F16/F31/F32/F40 assertions are never reached pre-fix; their pre-fix failure is implied by the diff, not measured.
- minor: the runner's NEW-TESTS-CMD ran only `tests/test_v36_layout.py` while 6 test files were copied, so the 5 changed pins (`Only in the installed app`, idle update copy, `Play sample`, path ellipsis) were never exercised at 3a13a9d.

## Q2 — Findings

**major — F17/EXPECTED 6 is only partly delivered; the pause row's main control is still off the common column.**
`_setting_row` (`window.py:1691-1700`) gives every row `col0 weight=1`, `col1 minsize=170`. But `pause_hotkey_clear_button` is gridded at **column 3** (`1510-1511`) and is **never hidden** — `_paint_pause_hotkey_mode` (`3735-3751`) toggles only field/entry/save. Measured on the real window (withdrawn root, `grid_bbox`/`winfo_x`, physical px, scale 1.25): autostart/sound `col1 = 0..170`, appearance `0..182`, pause `col1 = 0..170` **plus `col3 = 170..230`** — so in a laid-out card the switch/theme right edge is the row's right edge while the pause field's right edge is **60 px (48 design px) in**, i.e. the same per-row right-edge disagreement F17 reports (the pre-fix file sat at the same offset). The Appearance column also measures **182 px, not the 170** of `SETTING_CONTROL_WIDTH` (`376`): the theme selector is 167 px and its scaled `padx=(12,0)` is 15 px, so `167+15=182 > 170` — the builder's constant comment ("wide enough … measures 167 px") forgot the padding. Both are 2-line fixes (reserve the trailing width in every row, or drop the padx from the constant); the test must assert positions, not the config. Evidence that would settle the intent question: a rendered 618×872 General card beside mockup scene 7 — but the measurement itself is unambiguous and contradicts the code's own comment "an extra button goes to column 2, never into the main column's place".

**minor:**
- `_render_settings_notice` (`window.py:5467-5476`) sets the Backup notice with `configure(text=…)+_update_visible` instead of `_notice`, contradicting EXPECTED 1's "every Settings notice uses it" (same effect, duplicated logic).
- `autostart.py:20` docstring still quotes the old user string `("available in VoiceCommands.exe")` — stale after the copy change at `:36`.
- F15 is pinned only in the empty state; the recording/set states are unasserted (verified by hand, they are inset — a pin would be cheaper than the hand check).
- Nothing out of scope: diff is exactly 9 files, no `icons.py`/`ui_theme.py`/`controller.py`/`settings.py`/`listener.py` change, no new deps, no token or recognition change, no destructive ops.

## LESSONS PROPOSED
- A layout regression must assert geometry, not configuration: `grid_columnconfigure(minsize)` + `"e" in sticky` passed while the real rows were 60 px out of line (v3-33 `grid_bbox` evidence).
- A "one column of N px" constant must include the row's own `padx`: 167 px control + 15 px scaled padx = a 182 px column behind a `minsize=170` (v3-33 Appearance row).
- [runner] `NEW-TESTS-CMD` should run every copied test file, not only the new one: 5 changed pins here were never exercised at the pre-fix commit.

VERDICT: REJECT: major — F17/EXPECTED 6 incomplete (pause field 48 design px left of the common right column behind an always-gridded Clear; Appearance column measures 182 px vs 170) and the REG test's F17 assertions read only the configured minsize/sticky, so they cannot catch either.
