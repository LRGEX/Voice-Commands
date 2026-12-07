APPROVE — read `controller.action_test_error` directly (`controller.py` stays untouched and out of scope); follow the notes below.

Notes for the builder:

1. **Answer to Question (`controller.action_test_error`)**: Read `controller.action_test_error` directly rather than modifying `controller.py`. Follow the existing `sound_test_error` read-and-clear pattern ([window.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/window.py#L3706-L3712), [controller.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/controller.py#L177-L180)):
   - Do **not** put `controller.action_test_error` into `_render_editor`'s rebuild `key` (that would destroy/rebuild every card on a Test failure and leave the error stuck on the controller).
   - Instead, adopt and clear `self.controller.action_test_error` into a window attribute (e.g. `self.action_test_message`) and update `editor_notice_label` in place before the `if key == self._editor_key: return` early exit.
   - Clear `self.action_test_message = ""` when clicking a card's Test button (before calling `self.controller.test_command(command)`), and on form open/save/delete so stale test errors do not linger.
   - Pin both the success path (injected `action_runner` called without restarting the listener) and the failure path (raising `action_runner` populates `editor_notice_label` non-blockingly and clears on the next Test click).

2. **`browse_executable` seam and `conftest.py` guard (F117/L42)**:
   - Add `browse_executable=None` to `StatusWindow.__init__`, add an explicit `import tkinter.filedialog`, and resolve `(self._browse_executable or tkinter.filedialog.askopenfilename)` inside the Browse click handler so both injected seams and monkeypatches intercept.
   - If `browse_executable()` returns `""` or `None` (cancelled dialog), leave `action_value_var` untouched (do not wipe an existing path).
   - Add an autouse `no_real_filedialog` guard in [tests/conftest.py](file:///C:/Users/n1a1b1/Documents/DiscordClipVoice/tests/conftest.py) blocking `tkinter.filedialog.askopenfilename` so no test can ever pop an OS file dialog.
   - Cite stdlib `tkinter/filedialog.py` (`askopenfilename`) per standing rule 3.

3. **Editor state, panel swap, widget cleanup, and live validation**:
   - On `add_command_clicked()`: initialize `action_type_var` to `"Hotkey"`, `media_key_var` to `"Play / Pause"` (valid default), `action_value_var` to `""`, and `action_args_var` to `""`.
   - On `edit_command_clicked(index)`: populate `action_type_var` from `command.action_type`; for `media`, set `media_key_var` via `actions.MEDIA_LABELS` (and `action_value_var`/`action_args_var` to `""`); for `type`/`launch`/`url`, set `action_value_var` to `command.action_value` and `action_args_var` to `command.action_args` (and `media_key_var` to `"Play / Pause"`).
   - Call `_paint_action_panel()` at the end of `_build_editor_card()` so a background model-load repaint preserves the currently selected non-hotkey panel; switching away from `hotkey` must call `_stop_recording()` and unbind `<KeyPress>`.
   - Reset all new editor widget references (`action_type_menu`, `hotkey_panel`, `action_panels`, `media_key_menu`, `action_text_entry`, `action_path_entry`, `action_browse_button`, `action_args_entry`, `action_url_entry`, `action_problem_label`) in `_render_editor`'s cleanup block before rebuilding `editor_list`, and include the new input controls in `_set_form_fields_enabled`.
   - In `_update_form`: add `"action_type"`, `"action_value"`, `"action_args"` to `by_field`. Keep `hotkey` errors on `hotkey_problem_label` (and hide/clear `action_problem_label` in `hotkey` mode); for non-hotkey modes, show `action_type`/`action_value`/`action_args` problems on `action_problem_label`. If an edited existing command already has an invalid stored `action_value` or `action_args` (e.g. a moved `launch` executable), display the problem immediately without waiting for `touched`, mirroring `cooldown_extra`.

4. **Cards and Activity cache keys**:
   - Keep `entry["keys"]` present on every card (for `editor_helpers.CARD_KEYS` compatibility) and keep hotkey cards byte-for-byte unchanged; place `entry["test_button"]` in the card's `actions` row alongside Edit/Delete (and `None` while inline delete confirm is active).
   - In `_render_last`: include `action_type` and `action_label` in `_rendered["last"]`, and key `_set_keycaps` on `(action_type, hotkey, action_label)` (not `hotkey` alone, since consecutive non-hotkey triggers both have `hotkey=""` and would otherwise skip repainting `keys_holder`).
   - In `_render_recent`: include `action_type` and `action_label` in `_rendered["recent"]`; in `_row_outcome`, keep hotkey `"Pressed " + keys` byte-identical and return `entry.get("action_label") or entry.get("hotkey") or ""` for non-hotkey fired entries.
