I checked the gate request against the code. All the line references I checked are correct:
- `controller.py:484` reads `event["phrase"]` directly.
- The mic rule in `settings.py:195-200` accepts only an int or null.
- `window.py:641` holds `_start_apply(commands, state)`.
- `tests/test_settings.py:232` and `:324` match the blast radius the investigator gives.

`CLAUDE.md` at the repo root holds no gate rules, so this decision rests on the item, the ledger and the measurements. The plan meets the design. The investigator measured the MME choice and found and fixed the bug where a warning without a phrase is lost. One gap is left: Refresh may not find a newly plugged mic. Notes 3 and 4 below cover it.

APPROVE — MME host API with its truncated names; conditions below.

Notes for the builder:
1. **Architect's answer on names:** use MME names everywhere: the menu label, `settings.json` and the resolver. Do not use WASAPI names as labels. A 31-character name is only a cosmetic issue. Two lookup tables could give a different device than the one the user picked.
2. **"(not connected)" label:** this label is display only. Apply with this label selected must keep the saved name exactly as it is. Never save the label text. Add a test for this.
3. **Refresh and hot-plug:** PortAudio usually reads the device list once, at `Pa_Initialize`. Cite the installed sounddevice source that shows whether `query_devices()` sees a device plugged in after start.
   - If the list is fixed, Refresh must re-initialize PortAudio (`sd._terminate()` + `sd._initialize()`; cite the source lines).
   - Never re-initialize while a stream is open. Run it through the controller's one apply path, under `_toggle_lock`: stop the listener, re-initialize, read the list, then restart only if it was listening.
   - Run this off the Tk thread, because the measured cold init is 237 ms. Send the new list back through the queue or the snapshot.
   - Test it with the real sounddevice, and never open a stream. Assert one listener thread at the end and a Tk-thread block under 100 ms.
4. If note 3 cannot be done safely, stop. Report it under "DOCS FOR ARCHITECT". Do not ship a Refresh button that re-reads a list that cannot change.
5. **Legacy int:** resolve it with `sd.query_devices(i)`, wrapped against `PortAudioError` and `ValueError`. Use it only if `max_input_channels > 0`, on any host API, as the design says. Without a matching name in the list, the menu shows `"device <n> (legacy index)"`. Apply keeps the int until the user picks a name.
6. **Same name twice:** take the first match in list order. Document it in the resolver docstring.
7. `mic_device: null` must keep `device=None`, byte for byte, and the recognition logic must not change. Warning text with no phrase has no `"<phrase>: "` prefix.

Recommendation: run the builder with these notes. If note 4 applies, send the hot-plug Refresh back to the Architect.
