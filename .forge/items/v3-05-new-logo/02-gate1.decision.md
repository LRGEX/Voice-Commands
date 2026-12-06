APPROVE — draw the mark at about 34 px inside the same 42 px header cell. The header height stays the same.

Notes for the builder (binding):
- Answer to the Investigator's question: draw the mark at about 34 px in the 42 px cell. The header height does not change. The halo scales from 0.85 to 1.25 of the mark size. The cell edge can clip the halo only where its alpha is near 0. State the final mark size and halo size in the result.
- `<Map>`/`<Unmap>` on the root also fire for child widgets, because the root is in every child's bindtags. Tab swaps and `grid_remove` cause these events. Only act when `event.widget is root`, or make `_sync_animation()` idempotent. Add a test: a tab switch while listening does not add a second animation job.
- Keep one animation job at most. Each arm cancels the earlier job id before it schedules a new one. Pin this with the job-id count (L59).
- DPI scaling: CTkImage resizes the PIL source to the scaled size. Make the pre-rendered frames at `42 × widget scaling`, so that a scaling above 1.0 does not blur them. Draw the frames once, lazily, at the first animation start, not in the window build. Report the one-off cost and the cost per frame.
- The morph goes in both directions. A pause during the bounce ends on the still V in no more than 9 frames. The error state shows a still red V (`#ef5d5d`) and has no timer.
- Read reduced motion once per arm, not once per tick. Test it with an injected value; the real SPI value is not used in the test.
- The exe/window .ico uses the ON mark (green bars). The tray uses ON = green bars, paused = grey V, error = red V, all still. The tooltip does not change.
- The self-test FAIL test injects a temporary app dir without `assets/`. It never moves or deletes the real `assets/` folder.
- Scope is unchanged from item.md.

Recommendation: Run the builder on this plan with the notes above.
