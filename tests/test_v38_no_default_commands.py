"""v3-38 (I67): a fresh install starts with 0 commands, and 0 is a NORMAL state.

Before this item five places shared one assumption, "a command always exists":
`Settings.commands` defaulted to `listener.default_commands()` (so a new file
was written with "discord clip that"), load() turned an EMPTY list into the
shipped default plus an error, `_settings_problem` refused an empty list, the
window forbade deleting the last command (`DELETE_LAST_REASON`) and the
controller built a listener (and loaded the model) for any config at all.

The rules pinned here, one test each: a missing file loads 0 commands with no
error; `commands: []` is valid for save/export/import; all-broken entries keep
their own errors and leave 0 commands (no silent default); a 0-command
controller starts no listener and loads no model and `toggle()` is a safe
no-op; the window opens on Commands with the empty-state card and the header
says "No commands yet"; the Activity card offers "Add your first command"; the
tray stays on the grey paused icon with the Listening item disabled; the LAST
command can be deleted and the 8 s Undo restarts listening only if it was on;
the first command auto-starts a fresh install but never after a user pause;
`--self-test` reports OK with a 0-command file; the README no longer ships a
default command.

Level B for the UI/controller cases (the REAL AppController and the REAL
StatusWindow on the session `shared_root`, L68/L71), level A for the settings
rules. No microphone, no real key, no network, no real %APPDATA% file
(tests/conftest.py guards all of it) and the Vosk model is injected.
"""

import json
import os
import site
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

import pytest

import app_helpers
import editor_helpers
import settings

REPO = Path(__file__).resolve().parent.parent
COMMAND = {"phrase": "discord clip that", "hotkey": "alt+c",
           "min_confidence": 0.9, "cooldown_sec": 3}


def write_commands(path, commands):
    path.write_text(json.dumps({"version": 1, "commands": commands}),
                    encoding="utf-8")
    return path


def write_empty(path):
    return write_commands(path, [])


def saved_commands(path):
    return json.loads(path.read_text(encoding="utf-8"))["commands"]


def require(obj, name):
    """An attribute this item adds, or a plain assertion (L18/L75)."""
    value = getattr(obj, name, None)
    if value is None:
        pytest.fail(f"{name!r} is not built yet", pytrace=False)
    return value


def window_constant(module, name):
    value = getattr(module, name, None)
    if value is None:
        pytest.fail(f"window.{name} is not built yet", pytrace=False)
    return value


def widget_texts(widget):
    """Every text this widget tree carries (the empty-state card's copy)."""
    texts = []
    stack = [widget]
    while stack:
        current = stack.pop()
        stack.extend(current.winfo_children())
        try:
            texts.append(str(current.cget("text")))
        except Exception:                  # noqa: BLE001 - a frame has no text
            continue
    return texts


@contextmanager
def mapped(root):
    """Map the shared root off-screen for `show()`, then restore it (L56)."""
    saved = (root.wm_geometry(), root.overrideredirect(),
             root.attributes("-alpha"))
    root.overrideredirect(True)
    root.geometry("1x1+32000+32000")
    try:
        yield root
    finally:
        try:
            root.withdraw()
        finally:
            root.overrideredirect(saved[1])
            root.wm_geometry(saved[0])
            root.attributes("-alpha", saved[2])


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger):
        self.hotkey = hotkey
        self.on_trigger = on_trigger

    def start(self):
        return True, None

    def stop(self):
        pass


def no_real_hotkey(controller):
    """Register the pause hotkey through the injected seam, never the OS."""
    controller._hotkey_factory = FakeHotkey
    return controller


# ---- the settings file (level A) -----------------------------------------

def test_V38_REG_missing_file_loads_zero_commands(tmp_path):
    """REGRESSION: V38_REG - a fresh install has NO default command.

    Pre-fix the file is created with the shipped "discord clip that" command.
    """
    path = tmp_path / "VoiceCommands" / "settings.json"
    assert not path.exists()

    config, errors = settings.load(path)

    assert errors == []
    assert config.commands == []
    assert saved_commands(path) == []


def test_V38_empty_list_is_valid_for_save_export_import(tmp_path):
    """`commands: []` is a valid file: save, export and import all accept it."""
    config = settings.Settings(commands=[])
    path = tmp_path / "settings.json"

    settings.save(config, path)
    loaded, errors = settings.load(path)
    assert (errors, loaded.commands) == ([], [])

    exported = tmp_path / "backup.json"
    settings.export_settings(config, exported)
    assert saved_commands(exported) == []

    imported, errors = settings.import_settings(exported)
    assert errors == []
    assert imported.commands == []


def test_V38_all_broken_entries_report_errors_without_default(tmp_path):
    """Every entry broken: its own error, 0 commands, never the shipped default."""
    path = write_commands(tmp_path / "settings.json",
                          [{"phrase": "one", "hotkey": "alt+c",
                            "min_confidence": 0.9, "cooldown_sec": 3}])

    config, errors = settings.load(path)

    assert errors == ["commands[0]: phrase must be at least two words"]
    assert config.commands == []


# ---- the controller -------------------------------------------------------

def test_V38_controller_starts_no_listener_and_loads_no_model(tmp_path):
    """0 commands: no listener built, no model load, no error, paused-like."""
    controller_module = app_helpers.tray_module("controller")
    path = write_empty(tmp_path / "settings.json")
    built = []

    def factory(config, events, stop_event):
        built.append(config)
        raise AssertionError("a listener was built for 0 commands")

    controller = controller_module.AppController(settings_path=path,
                                                listener_factory=factory)
    try:
        assert controller.start_listener() is False
        assert built == []
        assert controller.listening is False
        assert controller.state == "paused"
        assert controller.model is None, "a model was loaded for 0 commands"
        assert controller.errors == []
        no_commands = require(controller, "no_commands")
        assert no_commands is True
        assert required_snapshot(controller)["no_commands"] is True
        assert "No commands yet" in controller.status_text
        assert "No commands yet" in controller.tooltip
        assert app_helpers.listener_threads() == []
    finally:
        app_helpers.close_controller(controller)


def required_snapshot(controller):
    snapshot = controller.snapshot()
    if "no_commands" not in snapshot:
        pytest.fail("snapshot() has no 'no_commands' yet", pytrace=False)
    return snapshot


def test_V38_toggle_at_zero_commands_is_a_safe_noop(tmp_path, model):
    """The pause hotkey / a stray toggle at 0 commands starts nothing."""
    controller = app_helpers.make_controller(write_empty(
        tmp_path / "settings.json"), model)
    played = []
    controller.use_sound_player(played.append)
    try:
        assert controller.start_listener() is False
        assert controller._want_listening is True

        assert controller.toggle() is False
        controller._on_global_hotkey()

        assert controller.listening is False
        assert controller._want_listening is True, "the intent flipped"
        assert played == []
        assert app_helpers.listener_threads() == []

        controller.stop_listener()
        assert controller._want_listening is False
        assert controller.toggle() is False
        assert controller._want_listening is False
    finally:
        app_helpers.close_controller(controller)


def test_V38_first_command_autostarts_unless_the_user_paused(tmp_path, model):
    """The first Save turns Listening on for a fresh install, never after a pause."""
    command = settings.Command(**COMMAND)
    fresh_path = write_empty(tmp_path / "fresh.json")
    fresh = app_helpers.make_controller(fresh_path, model)
    try:
        assert fresh.start_listener() is False     # app.py's startup, 0 commands
        ok, message = fresh.apply_settings(
            settings.Settings(commands=[command]))
        assert (ok, message) == (True, None)
        assert fresh.listening is True
        assert app_helpers.wait_until(lambda: fresh.state == "listening")
    finally:
        app_helpers.close_controller(fresh)

    paused_path = write_empty(tmp_path / "paused.json")
    paused = app_helpers.make_controller(paused_path, model)
    try:
        assert paused.start_listener() is False
        paused.stop_listener()                     # the user paused meanwhile
        ok, message = paused.apply_settings(
            settings.Settings(commands=[command]))
        assert (ok, message) == (True, None)
        assert paused.listening is False
        assert app_helpers.listener_threads() == []
    finally:
        app_helpers.close_controller(paused)


# ---- the window -----------------------------------------------------------

def test_V38_window_opens_on_commands_tab_with_empty_state(tmp_path, model,
                                                           windows):
    """show(): the Commands tab, the 0-command header and the empty-state card."""
    window_module = app_helpers.tray_module("window")
    title = window_constant(window_module, "NO_COMMANDS_TITLE")
    subtitle = window_constant(window_module, "NO_COMMANDS_SUBTITLE")
    hint = window_constant(window_module, "NO_COMMANDS_SWITCH_HINT")
    line = window_constant(window_module, "EMPTY_STATE_LINE")
    path = write_empty(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        controller.ensure_settings_ready()   # window.start()'s own load
        with mapped(window.root):
            window.show()
        window._render()                   # drain()'s own repaint pass

        assert window.current_tab == window_module.COMMANDS_TAB
        assert window.header_title.cget("text") == title
        assert window.header_subtitle.cget("text") == subtitle
        assert window.listening_switch.get() == 0
        assert window.listening_switch.cget("state") == "disabled"
        assert window.listening_label.cget("text") == hint

        card = require(window, "empty_state_frame")
        assert card is not None, "no empty-state card on the Commands tab"
        texts = widget_texts(card)
        assert title in texts
        assert line in texts
        button = require(window, "empty_state_button")
        assert button.cget("text") == window_module.ADD_BUTTON
        assert button.cget("state") == "normal"

        # the card is replaced by the New command form, and Cancel brings it back
        button.invoke()
        assert window.form_open is True
        assert window.empty_state_frame is None
        window.form_cancel_clicked()
        assert window.form_open is False
        assert require(window, "empty_state_frame") is not None
    finally:
        app_helpers.close_controller(controller)


def test_V38_activity_offers_add_your_first_command(tmp_path, model, windows):
    """The Activity empty card: "No commands yet." + the link, no Start button."""
    window_module = app_helpers.tray_module("window")
    copy = window_constant(window_module, "ACTIVITY_NO_COMMANDS")
    link_text = window_constant(window_module, "ACTIVITY_ADD_FIRST")
    path = write_empty(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        controller.ensure_settings_ready()   # window.start()'s own load
        window._render()
        assert window.last_empty_label.cget("text") == copy
        assert window.last_start_button.winfo_manager() == ""
        link = require(window, "last_add_link")
        assert link.cget("text") == link_text
        assert link.winfo_manager() == "grid"

        link.invoke()
        assert window.current_tab == window_module.COMMANDS_TAB
    finally:
        app_helpers.close_controller(controller)


def test_V38_settings_saves_work_with_zero_commands(tmp_path, model, windows):
    """Theme, sound and pause hotkey save at 0 commands (not "still loading")."""
    path = write_empty(tmp_path / "settings.json")
    controller = no_real_hotkey(app_helpers.make_controller(path, model))
    window = windows(controller)
    try:
        controller.ensure_settings_ready()   # window.start()'s own load
        window._on_theme_selected("Light")
        editor_helpers.wait_for_apply(window, controller)
        assert window.apply_message == ""
        assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"

        window.sound_switch.select()
        window._on_sound_switch()
        editor_helpers.wait_for_apply(window, controller)
        assert window.apply_message == ""
        assert json.loads(path.read_text(
            encoding="utf-8"))["sound_on_trigger"] is True

        window._save_pause_hotkey("alt+f9")
        editor_helpers.wait_for_apply(window, controller)
        assert window.apply_message == ""
        assert json.loads(path.read_text(
            encoding="utf-8"))["pause_hotkey"] == "alt+f9"
        assert saved_commands(path) == []
        assert controller.listening is False
    finally:
        app_helpers.close_controller(controller)


def test_V38_last_command_can_be_deleted_and_undo_restarts(tmp_path, model,
                                                           windows):
    """Deleting the LAST command is allowed; Undo restarts only if it was on."""
    path = write_commands(tmp_path / "settings.json", [COMMAND])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert window.editor_rows[0]["delete"].cget("state") == "normal"
        assert window.delete_reason_label.cget("text") == ""

        window.delete_command_clicked(0)
        window.confirm_delete_clicked()
        editor_helpers.wait_for_apply(window, controller)

        assert window.apply_message == ""
        assert saved_commands(path) == []
        assert controller.listening is False
        assert require(controller, "no_commands") is True
        assert app_helpers.listener_threads() == []
        assert window.undo_toast.winfo_manager() == "grid"

        window.undo_button.invoke()
        editor_helpers.wait_for_apply(window, controller)
        assert [entry["phrase"] for entry in saved_commands(path)] == \
            [COMMAND["phrase"]]
        assert controller.listening is True, "Undo did not restart the run"
        assert app_helpers.wait_until(lambda: controller.state == "listening")

        # A delete while the user had PAUSED: Undo must stay paused.
        assert controller.stop_listener() is True
        assert controller.listening is False
        window.delete_command_clicked(0)
        window.confirm_delete_clicked()
        editor_helpers.wait_for_apply(window, controller)
        assert saved_commands(path) == []
        assert controller.listening is False
        assert app_helpers.listener_threads() == []

        window.undo_button.invoke()
        editor_helpers.wait_for_apply(window, controller)
        assert saved_commands(path) != []
        assert controller.listening is False, "a paused delete restarted it"
        assert app_helpers.listener_threads() == []
    finally:
        app_helpers.close_controller(controller)


# ---- the tray -------------------------------------------------------------

def test_V38_tray_stays_grey_with_the_listening_item_disabled(tmp_path, model):
    """0 commands: the grey paused icon, its tooltip and no way to start."""
    tray_module = app_helpers.tray_module("tray")
    path = write_empty(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    tray = app_helpers.make_tray(controller)
    try:
        assert controller.start_listener() is False
        tray.refresh()
        assert tray._image is tray_module.IMAGES[tray_module.STATE_PAUSED]
        assert "No commands yet" in tray._title
        assert "No commands yet" in controller.tooltip

        items = list(tray.icon.menu)
        assert items[0].text == "No commands yet"
        listening = [item for item in items if item.text == "Listening"][0]
        assert listening.enabled is False
        assert listening.checked is False
    finally:
        tray.stop()
        app_helpers.close_controller(controller)


# ---- --self-test and the README ------------------------------------------

def test_V38_self_test_reports_ok_without_commands(tmp_path):
    """`--self-test` on a 0-command file: exit 0, grammar OK, RESULT ok."""
    appdata = tmp_path / "appdata"
    appdata.mkdir()
    path = write_empty(tmp_path / "settings.json")
    report = tmp_path / "report.txt"
    env = dict(os.environ, APPDATA=str(appdata))
    env["PYTHONPATH"] = site.getusersitepackages()

    completed = subprocess.run(
        [sys.executable, str(REPO / "app.py"), "--self-test",
         "--settings", str(path), "--report", str(report)],
        cwd=str(tmp_path), capture_output=True, text=True, timeout=600, env=env)

    assert completed.returncode == 0, completed.stdout + completed.stderr
    text = report.read_text(encoding="utf-8")
    assert [line for line in text.splitlines() if line.startswith("FAIL")] == []
    assert "OK grammar" in text
    assert "RESULT: ok" in text
    assert saved_commands(path) == []


def test_V38_readme_documents_no_shipped_default_command():
    """The README intro says the app starts empty and the phrase is an EXAMPLE."""
    readme = (REPO / "README.md").read_text(encoding="utf-8")

    assert "The default command is" not in readme
    assert "The app starts with no commands" in readme
    assert 'say **"discord clip that"**' in readme
