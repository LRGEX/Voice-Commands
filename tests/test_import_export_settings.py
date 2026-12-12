"""Export / Import the whole settings file (v3-22, I56).

Real files under tmp_path and the real controller; the UI tests share ONE
StatusWindow on the session `shared_root` (L68) and inject both file-dialog
seams, so no test opens an OS dialog (tests/conftest.py also guards
`tkinter.filedialog.askopenfilename`/`asksaveasfilename`:
https://docs.python.org/3/library/dialog.html#tkinter.filedialog.asksaveasfilename)
and no test touches the real %APPDATA% file.

A tree before this item fails the REGRESSION test as a plain assertion (the
controller has no import_settings yet), never as a load error.
"""

import copy
import json
import threading

import pytest

import app_helpers
import listener
import settings

# Every v3.3 command field the round-trip must preserve.
FULL_COMMANDS = [
    {"phrase": "discord clip that", "hotkey": "alt+c",
     "min_confidence": 0.9, "cooldown_sec": 3,
     "enabled": True, "aliases": ["clip that"], "apps": ["Discord.exe"],
     "action_type": "hotkey", "action_value": "", "action_args": "",
     "refire_on_silence": True, "silence_delay_sec": 1.5},
    {"phrase": "play my music", "hotkey": "",
     "min_confidence": 0.7, "cooldown_sec": 1,
     "enabled": False, "aliases": [], "apps": [],
     "action_type": "media", "action_value": "play_pause", "action_args": "",
     "refire_on_silence": False, "silence_delay_sec": 0.5},
]


def full_settings(**overrides):
    data = {"version": 3, "mic_device": None, "model_path": listener.MODEL_PATH,
            "theme": "dark", "sound_on_trigger": True, "pause_hotkey": "",
            "commands": copy.deepcopy(FULL_COMMANDS)}
    data.update(overrides)
    return data


def write_full(path, **overrides):
    path.write_text(json.dumps(full_settings(**overrides)), encoding="utf-8")
    return path


def make_loaded_controller(path, model):
    """A real controller whose settings.json is already loaded (no listener)."""
    controller = app_helpers.make_controller(path, model)
    controller.ensure_settings_ready()
    return controller


def wait_for_transfer(window, timeout=30.0):
    def finished():
        window.drain()
        return window.settings_transfer_running is False

    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
        f"the settings transfer never finished; requests "
        f"{list(window.requests.queue)}")
    return window


# ---- settings.py helpers --------------------------------------------------

def test_settings_export_and_import_round_trip_every_field(tmp_path):
    path = write_full(tmp_path / "settings.json", theme="light",
                      sound_on_trigger=False, mic_device="Microphone (USB)",
                      pause_hotkey="ctrl+alt+p")
    config, errors = settings.load(path)
    assert errors == []
    exported = tmp_path / "backup.json"

    settings.export_settings(config, exported)

    imported, errors = settings.import_settings(exported)
    assert errors == []
    assert imported.version == config.version
    assert imported.mic_device == config.mic_device
    assert imported.model_path == config.model_path
    assert imported.theme == config.theme
    assert imported.sound_on_trigger == config.sound_on_trigger
    assert imported.pause_hotkey == config.pause_hotkey
    assert imported.commands == config.commands


def test_settings_export_refuses_invalid_settings_without_writing(tmp_path):
    path = write_full(tmp_path / "settings.json")
    config, errors = settings.load(path)
    assert errors == []
    exported = tmp_path / "backup.json"

    with pytest.raises(ValueError):
        settings.export_settings(dict(commands=[]), exported)
    assert not exported.exists()

    # v3-38 (I67): an EMPTY command list is a valid settings file for export.
    settings.export_settings(
        settings.Settings(commands=[], version=1, mic_device=None,
                          model_path=listener.MODEL_PATH, theme="dark",
                          sound_on_trigger=False, pause_hotkey=""),
        exported)
    assert json.loads(exported.read_text(encoding="utf-8"))["commands"] == []
    exported.unlink()

    with pytest.raises(ValueError):
        settings.export_settings(
            settings.Settings(commands=list(config.commands), theme="neon",
                              mic_device=None, model_path=listener.MODEL_PATH,
                              sound_on_trigger=False, pause_hotkey=""),
            exported)
    assert not exported.exists()


def test_settings_import_refuses_missing_and_invalid_files(tmp_path):
    missing = tmp_path / "nope.json"
    imported, errors = settings.import_settings(missing)
    assert imported is None
    assert errors
    assert not missing.exists()          # load()'s default creation never runs

    corrupt = tmp_path / "corrupt.json"
    corrupt.write_text("{not json", encoding="utf-8")
    imported, errors = settings.import_settings(corrupt)
    assert imported is None and errors

    listed = tmp_path / "list.json"
    listed.write_text("[1, 2, 3]", encoding="utf-8")
    imported, errors = settings.import_settings(listed)
    assert imported is None and errors

    bad_command = tmp_path / "bad.json"
    data = full_settings()
    data["commands"][1]["silence_delay_sec"] = 99
    bad_command.write_text(json.dumps(data), encoding="utf-8")
    imported, errors = settings.import_settings(bad_command)
    assert imported is None and errors


# ---- the controller (REGRESSION) ------------------------------------------

def test_V322_REG_import_refuses_and_roundtrip(tmp_path, model):
    """V322_REG: bad imports change nothing; a good export/import keeps v3.3."""
    path = write_full(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    try:
        assert callable(getattr(controller, "import_settings", None))
        assert callable(getattr(controller, "export_settings", None))
        assert callable(getattr(settings, "import_settings", None))
        assert callable(getattr(settings, "export_settings", None))
        controller.ensure_settings_ready()
        assert controller.settings_errors == []
        before = path.read_bytes()

        missing = tmp_path / "missing.json"
        ok, message = controller.import_settings(missing)
        assert ok is False and message
        assert not missing.exists()      # no defaults file created
        assert path.read_bytes() == before

        corrupt = tmp_path / "corrupt.json"
        corrupt.write_text("{not json", encoding="utf-8")
        ok, message = controller.import_settings(corrupt)
        assert ok is False and message
        assert path.read_bytes() == before

        listed = tmp_path / "list.json"
        listed.write_text("[]", encoding="utf-8")
        ok, message = controller.import_settings(listed)
        assert ok is False and message
        assert path.read_bytes() == before

        exported = tmp_path / "exported.json"
        ok, message = controller.export_settings(exported)
        assert ok is True and message == ""
        assert exported.is_file()

        imported, errors = settings.import_settings(exported)
        assert errors == []
        first, second = imported.commands
        assert first.enabled is True
        assert first.aliases == ("clip that",)
        assert first.apps == ("Discord.exe",)
        assert first.action_type == "hotkey"
        assert first.action_value == "" and first.action_args == ""
        assert first.refire_on_silence is True
        assert first.silence_delay_sec == 1.5
        assert second.enabled is False
        assert second.action_type == "media"
        assert second.action_value == "play_pause"
        assert second.refire_on_silence is False
        assert second.silence_delay_sec == 0.5
        assert imported.mic_device is None
        assert imported.model_path == listener.MODEL_PATH
        assert imported.theme == "dark"
        assert imported.sound_on_trigger is True
        assert imported.pause_hotkey == ""
        assert imported.version == 3

        ok, message = controller.import_settings(exported)
        assert ok is True and message == ""
        assert controller.listening is False
        assert controller.editor_state()["commands"] == tuple(imported.commands)
    finally:
        app_helpers.close_controller(controller)


def test_controller_export_refuses_a_file_that_loaded_with_errors(tmp_path, model):
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")
    controller = make_loaded_controller(path, model)
    exported = tmp_path / "backup.json"
    try:
        assert controller.settings_errors
        ok, message = controller.export_settings(exported)
        assert ok is False and message
        assert not exported.exists()
    finally:
        app_helpers.close_controller(controller)


def test_a_failed_import_leaves_a_running_listener_untouched(tmp_path, model):
    path = write_full(tmp_path / "settings.json")
    controller = app_helpers.make_controller(path, model)
    try:
        assert controller.start_listener() is True
        commands = controller.editor_state()["commands"]
        before = path.read_bytes()
        corrupt = tmp_path / "corrupt.json"
        corrupt.write_text("{not json", encoding="utf-8")

        ok, message = controller.import_settings(corrupt)

        assert ok is False and message
        assert controller.listening is True
        assert controller.editor_state()["commands"] == commands
        assert path.read_bytes() == before
    finally:
        app_helpers.close_controller(controller)


def test_import_while_paused_stays_paused_and_saves(tmp_path, model):
    path = write_full(tmp_path / "settings.json")
    imported_path = write_full(
        tmp_path / "other.json",
        commands=[FULL_COMMANDS[1]], sound_on_trigger=False, theme="light")
    controller = make_loaded_controller(path, model)
    try:
        assert controller.listening is False

        ok, message = controller.import_settings(imported_path)

        assert ok is True and message == ""
        assert controller.listening is False
        saved, errors = settings.load(path)
        assert errors == []
        assert list(saved.commands) == list(controller.editor_state()["commands"])
        assert saved.sound_on_trigger is False
        assert saved.pause_hotkey == ""
        assert saved.theme == "light"
    finally:
        app_helpers.close_controller(controller)


def test_import_while_listening_restarts_with_the_imported_commands(tmp_path, model):
    path = write_full(tmp_path / "settings.json")
    imported_path = write_full(
        tmp_path / "other.json", commands=[FULL_COMMANDS[0]])
    controller = app_helpers.make_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert len(controller.editor_state()["commands"]) == 2

        ok, message = controller.import_settings(imported_path)

        assert ok is True and message == ""
        assert controller.listening is True
        assert controller.command_count == 1
        assert len(controller.editor_state()["commands"]) == 1
    finally:
        app_helpers.close_controller(controller)


# ---- the Settings tab's About card (ONE shared window, L68) ---------------

class Seams:
    """The two file-dialog seams and the paths they return (no OS dialog)."""

    def __init__(self):
        self.export_path = ""
        self.import_path = ""
        self.calls = []

    def export(self, **kwargs):
        self.calls.append(("export", kwargs))
        return self.export_path

    def import_(self, **kwargs):
        self.calls.append(("import", kwargs))
        return self.import_path


def open_settings_tab(window):
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    return window


@pytest.fixture(scope="module")
def ui(tmp_path_factory, model, shared_root):
    folder = tmp_path_factory.mktemp("import_export_ui")
    path = write_full(folder / "settings.json")
    controller = app_helpers.make_controller(path, model)
    seams = Seams()
    window = app_helpers.make_window(
        controller, root=shared_root,
        browse_export_path=seams.export, browse_import_path=seams.import_)
    try:
        open_settings_tab(window)
        window.drain()
        yield window, controller, seams, folder
    finally:
        app_helpers.discard_window(window, shared_root)
        app_helpers.close_controller(controller)


def test_ui_export_runs_off_the_tk_thread_and_shows_the_outcome(
        ui, tmp_path, monkeypatch):
    window, controller, seams, _folder = ui
    seams.export_path = str(tmp_path / "backup.json")
    release = threading.Event()
    threads = []
    original = controller.export_settings

    def blocking(path):
        threads.append(threading.current_thread().name)
        release.wait(10)
        return original(path)

    monkeypatch.setattr(controller, "export_settings", blocking)

    app_helpers.returns_while_blocked(release, window.export_settings_clicked,
                                      "About's Export")
    assert window.settings_transfer_running is True
    assert str(window.export_settings_button.cget("state")) == "disabled"
    assert str(window.import_settings_button.cget("state")) == "disabled"

    release.set()
    wait_for_transfer(window)

    assert threads and threads[0] != threading.main_thread().name
    assert (tmp_path / "backup.json").is_file()
    assert str(window.export_settings_button.cget("state")) == "normal"
    assert str(window.import_settings_button.cget("state")) == "normal"
    notice = window.settings_notice_label.cget("text")
    assert "backup.json" in notice
    assert seams.calls[-1][0] == "export"
    assert seams.calls[-1][1]["defaultextension"] == ".json"


def test_ui_a_cancelled_export_is_a_clean_no_op(ui, tmp_path, monkeypatch):
    window, controller, seams, _folder = ui
    target = tmp_path / "never.json"
    seams.export_path = ""
    calls = []
    before_notice = window.settings_notice_label.cget("text")
    original = controller.export_settings

    def recording(path):
        calls.append(path)
        return original(path)

    monkeypatch.setattr(controller, "export_settings", recording)
    window.export_settings_clicked()

    assert calls == []
    assert not target.exists()
    assert window.settings_notice_label.cget("text") == before_notice
    assert window.settings_transfer_running is False


def test_ui_an_invalid_import_explains_itself_and_changes_nothing(ui, tmp_path):
    window, controller, seams, folder = ui
    active = folder / "settings.json"
    before = active.read_bytes()
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    seams.import_path = str(bad)

    window.import_settings_clicked()
    wait_for_transfer(window)

    notice = window.settings_notice_label.cget("text")
    assert notice
    assert active.read_bytes() == before
    assert window.settings_transfer_running is False
    assert str(window.import_settings_button.cget("state")) == "normal"


def test_ui_a_valid_import_is_applied_and_announced(ui, tmp_path):
    window, controller, seams, folder = ui
    imported_path = write_full(
        tmp_path / "imported.json", theme="dark", sound_on_trigger=False,
        commands=[FULL_COMMANDS[1]])
    seams.import_path = str(imported_path)

    window.import_settings_clicked()
    wait_for_transfer(window)

    assert window.settings_notice_label.cget("text") == "Settings imported"
    assert window.sound_switch.get() == 0
    assert len(controller.editor_state()["commands"]) == 1
    saved = json.loads((folder / "settings.json").read_text(encoding="utf-8"))
    assert len(saved["commands"]) == 1
    assert saved["sound_on_trigger"] is False
