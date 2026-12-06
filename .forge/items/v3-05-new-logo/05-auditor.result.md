## Q1 — Does it fix the item completely?

**Claim vs code:**
- **Mark E / tray / .ico — PASS.** `icons.draw_mark` implements the binding geometry (viewBox 120, body 6..114 r28, stroke 14, 4x supersample, mask cut-out) at `icons.py:97-140`; `mark()` both states at `:142`; `write_ico` uses the ON bars `:148-151`. `tray.py:65-72` builds still ON=bars / paused=grey V / error=red V. `ui_theme.py:56-61` has the mark colours. Matches the design values.
- **Footer removed — PASS.** `_build_footer` gone from `_build` (`window.py:665-670`); body row keeps weight (`window.py:661`). Test shows `grid_size()==(1,3)` and body bottom == root height.
- **About "Developed by" + shipped LRGEX logo — PASS.** `window.py:1100-1155`; `_WindowImage` (subclass of `ctk.CTkImage`) carries light/dark; `_ensure_about_logo` lazy, missing file → no image, no crash. `build_exe.copy_assets` (`build_exe.py:85-102`) fails on a missing file and copies the folder; `self_test._check_assets` (`self_test.py:129-148`) checks both PNGs beside `app_dir()`. I verified in-process: `OK assets -- 2 logo(s) in C:\Users\...\DiscordClipVoice\assets`.
- **Header animation scheduling — PASS.** `_sync_animation` arms only `_visible and _listening and not _minimised` (`window.py:2464-2490`), 20 fps (`ANIM_MS=50`), pre-rendered/cached frames (`_loop_images`/`_morph_images`), `<Map>/<Unmap>` filtered to `event.widget is root` (`window.py:2432-2455`), one job id at a time. Reported cost ~48.6 ms one-off for 45 frames; cached swap 0.092 ms/frame (max 0.111 ms).
- **Reverse morph + easing — FAIL.** The design (and Gate 1 "the morph goes in both directions", item "and back on ON → OFF") requires the 0.45 s `cubic-bezier(.4,0,.2,1)` transition both ways. `_morph_images` (`window.py:2562-2581`) builds only forward V→bars frames, linearly (`amount = step / 9`); `_sync_animation` on pause calls `_cancel_animation()` then `_show_still()` (`window.py:2486-2488`, `:2611-2630`), so the header **snaps** from the animated bars to the grey V with no transition. The actual design file confirms a CSS `transition: d .45s cubic-bezier(.4,0,.2,1)` (both directions).

**Test commands/results (run by me):**
- `py -3 -m pytest -q -rf tests/test_logo_mark.py` → **14 passed** (8.9 s)
- `… tests/test_ui_shell.py tests/test_tray.py tests/test_window.py` → **40 passed** (41 s)
- `… tests/test_self_test.py` → **2 passed, 1 skipped**
- Full `py -3 -m pytest -q -rf` → **328 passed, 2 skipped** (254 s), no `-rf` failures.

**Test-quality note:** Fail-before is valid and not a tautology: the old logo paints an opaque pill, so the cut-out probe reads alpha 255 vs 0 at `test_logo_mark.py:107` — it fails for THIS defect and would catch a re-introduction. `NEW-TESTS-CMD` shows the other new tests failing before for missing new APIs/attributes (legit). No accept-anything fakes; real Pillow/Tk/build_exe.
- The pause test (`test_a_pause_during_the_morph_ends_on_the_still_v`, `tests/test_logo_mark.py:220-232`) asserts the still V **immediately**, so it encodes the snap and cannot catch the missing reverse morph the Gate 1 note requires.

## Q2 — Introduced issues
- **major:** missing ON→OFF reverse morph and missing `cubic-bezier(.4,0,.2,1)` easing on the morph (evidence above).
- **minor:** stale comments/docs — `window.py:408` still says "the breathe", `window.py:650` says the frame ends in "footer"; `ui_theme.ORB_OK/WARN/BAD` (`ui_theme.py:65-67`) are now dead.
- **minor:** per-frame cost assertion uses an absolute ms bound (`average < 0.25`, `tests/test_logo_mark.py:285`), against L55; it is only a smoke check and the value is reported, so low risk.
- **minor:** the self-test test asserts `_check_assets()` raises rather than exercising the full `FAIL`/exit-1 report path the item words as "reports FAIL" (the existing `run_self_test` catch makes it equivalent).
- No scope creep beyond documented files; no new deps; builder committed no images (only the Architect's two PNGs). Full build was not run by me (read-only role), so BUILD.md's frozen `OK assets` paste is unverified here; the copy-step and self-test unit tests cover it.

## LESSONS PROPOSED
- When an item quotes a CSS design with `transition`/`cubic-bezier`, treat "and back" as a two-way requirement and pin both directions with a frame-level assertion (builder's pause test only pinned the endpoint, so a snap passed). Evidence: `window.py:2562-2588` has forward-only frames.
- New tests that only assert the final state after a transition do not pin the transition; assert intermediate frames/ordering for animation items. Evidence: `tests/test_logo_mark.py:220-232`.

VERDICT: REJECT: missing ON→OFF reverse morph and cubic-bezier easing (pause snaps from bars to V), a binding design/Gate 1 requirement; pause test encodes the snap and cannot catch it.
