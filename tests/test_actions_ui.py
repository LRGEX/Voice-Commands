"""v3-16: the Commands tab's Action type selector, cards and Activity display.

Everything real: real CustomTkinter widgets on the pytest main thread (one
withdrawn root for this module), real settings files under tmp_path, the real
AppController, the real Vosk model and the real `settings.validate_command`
rules. Only the two seams this item adds are injected -- `action_runner` and
`browse_executable` -- so no test opens an OS file dialog, fires a real action,
sends a key, plays audio or opens the microphone (tests/conftest.py enforces
that). No window is shown (L27).

The new attributes are reached through `pytest.fail(...)` guards, so the
fail-before tree fails each test as a plain assertion, never as a missing name
(L18); the REGRESSION test touches only pre-fix code until its
`_form_command()` assertion, which is the one that fails there.
"""

import json

import pytest

import app_helpers
import editor_helpers
import listener

PHRASE = "discord clip that"
MEDIA_COMMANDS = [{"phrase": PHRASE, "hotkey": "", "min_confidence": 0.9,
                   "cooldown_sec": 3, "apps": [],
                   "action_type": "media", "action_value": "play_pause",
                   "action_args": ""}]
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
                "cooldown_sec": 3, "apps": [],
                "action_type": "hotkey", "action_value": "",
                "action_args": ""}]


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def actions_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(actions_root):
    with app_helpers.windows_on(actions_root) as build:
        yield build


def require_actions_ui(window):
    """The OPEN editor card with the action selector and its panels (L18)."""
    editor_helpers.require_form(window)
    for name in ("action_type_menu", "action_type_var", "hotkey_panel",
                 "action_panels", "media_key_menu", "media_key_var",
                 "action_text_entry", "action_path_entry",
                 "action_browse_button", "action_args_entry",
                 "action_url_entry", "action_value_var", "action_args_var",
                 "action_problem_label"):
        if getattr(window, name, None) is None:
            pytest.fail("the action type editor is not built yet", pytrace=False)
    return window


def make_actions_controller(path, model, runner=None):
    """A real AppController with the injected action runner (no real action)."""
    controller_module = app_helpers.tray_module("controller")

    def factory(config, events, stop_event):
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(),
            model=model, commands=config.commands)

    controller = controller_module.AppController(
        settings_path=path, listener_factory=factory, action_runner=runner)
    controller.use_model(model)
    return controller


def switch(window, label):
    """Pick an Action type, the variable write a real menu pick makes."""
    window.action_type_var.set(label)
    return window


def shown_panels(window):
    """The action panels currently gridded (the hidden ones are removed)."""
    names = (["hotkey"] if window.hotkey_panel.grid_info() != {} else [])
    for value, panel in window.action_panels.items():
        if panel.grid_info() != {}:
            names.append(value)
    return names


# ---- REGRESSION: Edit + Save must keep a non-hotkey action ----------------

def test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action(
        tmp_path, model, windows):
    """REGRESSION: V3_16_ACTION_REG - Edit+Save keeps action_type/action_value.

    Pre-fix `_form_command()` builds settings.Command without the three action
    fields, so it is a hotkey command with an empty value and Save stays
    disabled by the empty-hotkey rule (measured by the investigator).
    """
    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
    controller = make_actions_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.edit_command_clicked(0)
        assert window.form_open, "Edit opened no form"
        command = window._form_command()
        assert command.action_type == "media"
        assert command.action_value == "play_pause"
        assert editor_helpers.save_form(window, controller) == ""
        on_disk = written(path)["commands"][0]
        assert on_disk["action_type"] == "media"
        assert on_disk["action_value"] == "play_pause"
        assert on_disk["hotkey"] == ""
    finally:
        app_helpers.close_controller(controller)


# ---- the selector swaps the input panels ---------------------------------

def test_the_selector_swaps_the_input_panel_and_disarms_the_recorder(
        tmp_path, model, windows):
    """Each type shows exactly its panel; leaving hotkey disarms the recorder."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = make_actions_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        require_actions_ui(window)

        assert shown_panels(window) == ["hotkey"]
        assert window.action_type_menu.cget("values") == [
            "Hotkey", "Media key", "Type text", "Launch app", "Open URL"]
        assert window.media_key_menu.cget("values") == [
            "Play / Pause", "Next track", "Previous track", "Mute",
            "Volume up", "Volume down"]
        assert window.media_key_var.get() == "Play / Pause"

        window.start_recording()
        assert window.recording is True
        assert window.root.bind("<KeyPress>") not in ("", None)

        for label, value in (("Media key", "media"), ("Type text", "type"),
                             ("Launch app", "launch"), ("Open URL", "url")):
            switch(window, label)
            assert shown_panels(window) == [value], (label, shown_panels(window))
            # the recorder was disarmed the moment hotkey was left
            assert window.recording is False
            assert window.root.bind("<KeyPress>") in ("", None)

        switch(window, "Hotkey")
        assert shown_panels(window) == ["hotkey"]
        assert window.recorder_field.grid_info() != {}
        assert window.hotkey_entry.grid_info() == {}
    finally:
        app_helpers.close_controller(controller)


def test_saving_each_non_hotkey_type_persists_to_settings_json(
        tmp_path, model, windows):
    """media, type, launch (tmp exe + args) and url Save cleanly to the file."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = make_actions_controller(path, model)
    executable = tmp_path / "tool.exe"
    executable.write_bytes(b"")
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        cases = (
            ("Media key", "media", "Mute", "", "play some music"),
            ("Type text", "type", "hello world", "", "clip the kitchen"),
            ("Launch app", "launch", str(executable), "a b",
             "the weather is nice today"),
            ("Open URL", "url", "https://example.com/page", "",
             "open the browser"),
        )
        for label, value, action_value, args, phrase in cases:
            window.add_command_clicked()
            require_actions_ui(window)
            switch(window, label)
            if value == "media":
                window.media_key_var.set(action_value)
            else:
                window.action_value_var.set(action_value)
            if value == "launch":
                window.action_args_var.set(args)
            window.phrase_var.set(phrase)
            window.hotkey_var.set("")
            assert editor_helpers.save_form(window, controller) == "", label

        saved = written(path)["commands"][-4:]
        assert [(entry["action_type"], entry["action_value"],
                 entry["action_args"], entry["hotkey"])
                for entry in saved] == [
            ("media", "mute", "", ""),
            ("type", "hello world", "", ""),
            ("launch", str(executable), "a b", ""),
            ("url", "https://example.com/page", "", ""),
        ]
    finally:
        app_helpers.close_controller(controller)


# ---- live validation and the Browse seam ---------------------------------

def test_invalid_actions_explain_themselves_and_disable_save(
        tmp_path, model, windows):
    """Empty text, a javascript: URL and a missing path each block Save."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = make_actions_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        require_actions_ui(window)
        window.phrase_var.set("clip the kitchen")

        switch(window, "Type text")
        assert "must not be empty" in window.action_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"

        switch(window, "Open URL")
        window.action_value_var.set("javascript:alert(1)")
        assert "http" in window.action_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"

        switch(window, "Launch app")
        window.action_value_var.set(str(tmp_path / "missing.exe"))
        assert "not an existing file" in \
            window.action_problem_label.cget("text")
        assert window.form_save_button.cget("state") == "disabled"
    finally:
        app_helpers.close_controller(controller)


def test_browse_uses_the_injected_seam_and_never_opens_a_dialog(
        tmp_path, model, windows):
    """The Browse button writes the seam's path; a cancelled dialog keeps it."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = make_actions_controller(path, model)
    chosen = tmp_path / "chosen.exe"
    chosen.write_bytes(b"")
    calls = []

    def browse_executable():
        calls.append(True)
        return str(chosen)

    window = windows(controller, browse_executable=browse_executable)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        require_actions_ui(window)
        switch(window, "Launch app")
        window.action_browse_button.invoke()

        assert calls == [True]
        assert window.action_value_var.get() == str(chosen)
        assert window.action_problem_label.cget("text") == "What this command runs"

        window._browse_executable = lambda: ""       # a cancelled dialog
        window.action_browse_button.invoke()
        assert window.action_value_var.get() == str(chosen)
    finally:
        app_helpers.close_controller(controller)


# ---- the cards and their two actions -------------------------------------

def run_action(window, index=0):
    """Click a card's Run action and let its countdown finish (no real wait).

    v3-37 (F8): the old Test is "Run action" now and it counts down first. The
    per-second step is an instance attribute exactly so a test never sleeps 3 s
    (and the shared root pumps Tk, which is what runs an `after` job).
    """
    window.run_action_step_ms = 1
    window.editor_rows[index]["test_button"].invoke()

    def finished():
        window.root.update()
        return window._run_countdown is None

    assert app_helpers.wait_until(finished, timeout=5.0), \
        "the Run action countdown never finished"
    return window


def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
        tmp_path, model, windows):
    """A media card shows "Play / Pause" instead of empty keycaps, plus Run."""
    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
    calls = []

    def runner(command):
        calls.append((command.action_type, command.action_value))

    controller = make_actions_controller(path, model, runner=runner)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        run = controller._listener
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)

        card = window.editor_rows[0]
        assert card["keys"].grid_info() == {}
        assert card["action"].cget("text") == "Play / Pause"
        assert card["test_button"] is not None
        assert card["test_button"].cget("text") == "Run action"
        assert card["voice_test_button"].cget("text") == "Test voice"

        run_action(window)
        assert app_helpers.wait_until(lambda: calls == [("media", "play_pause")],
                                      timeout=5.0), calls
        # a Test runs one action: it never restarts the listener
        assert controller._listener is run
        assert len(app_helpers.listener_threads()) == 1
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_test_names_itself_and_clears_on_the_next_test(
        tmp_path, model, windows):
    """A raising runner shows a plain sentence under THAT card, non-blockingly."""
    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
    failures = []

    def failing(command):
        failures.append(True)
        raise RuntimeError("the media key was refused")

    controller = make_actions_controller(path, model, runner=failing)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        card = window.editor_rows[0]
        run_action(window)

        def painted_failure():
            window.drain()
            label = window.editor_rows[0].get("test_error")
            return label is not None and label.cget("text") != ""

        assert app_helpers.wait_until(painted_failure, timeout=5.0), \
            window.editor_notice_label.cget("text")
        shown = window.editor_rows[0]["test_error"].cget("text")
        assert shown == app_helpers.tray_module("controller").ACTION_TEST_FAILED, shown
        # the raw exception belongs to error_log, never to the window (F26)
        assert "the media key was refused" not in shown
        assert window.editor_notice_label.cget("text") == ""

        controller._action_runner = lambda command: None
        run_action(window)
        assert window.editor_rows[0]["test_error"].cget("text") == ""
        assert failures == [True]
    finally:
        app_helpers.close_controller(controller)


# ---- the Activity tab shows a non-hotkey action cleanly ------------------

def test_the_activity_tab_renders_a_non_hotkey_action_label(
        tmp_path, model, windows):
    """Last Trigger and Recent show the action label, never empty keycaps."""
    path = app_helpers.write_settings(tmp_path / "settings.json", MEDIA_COMMANDS)
    controller = make_actions_controller(path, model)
    window = windows(controller)
    try:
        moment = 1_700_000_000.0
        entry = {"phrase": PHRASE, "hotkey": "", "confidence": 1.0,
                 "time": moment, "outcome": "fired", "action_type": "media",
                 "action_label": "Play / Pause"}
        with controller._run_lock:
            controller.last_trigger = dict(entry)
            controller.history.append(entry)
        window.drain()

        assert window.last_detail.grid_info() != {}
        assert window.keys_frame is not None
        assert window.keys_frame.cget("text") == "Play / Pause"
        assert window.recent_rows[0]["chip"].canvas.itemcget(
            "chip_text", "text") == "Play / Pause"
    finally:
        app_helpers.close_controller(controller)
