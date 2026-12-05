"""Tests for settings.py: the voice-command file, its validation and its saving.

Everything runs on real files under tmp_path and the real
keyboard.parse_hotkey. tests/conftest.py already forbids the real keyboard and
mic and the real APPDATA settings path: any code that resolves
%APPDATA%\\VoiceCommands instead of using the path it was given FAILS, so no test
can read or write the real file.
"""

import json
import os
import queue
import threading

import pytest

import discord_clip_voice
import listener
import settings


def app_relative(name):
    """A relative model_path as the Listener resolves it: against the app folder."""
    return os.path.join(os.path.dirname(os.path.abspath(listener.__file__)), name)


def command_dict(**overrides):
    command = {"phrase": "discord clip that", "hotkey": "alt+c",
               "min_confidence": 0.9, "cooldown_sec": 3}
    command.update(overrides)
    return command


def settings_dict(commands=None, **overrides):
    data = {"version": 1, "mic_device": None, "model_path": listener.MODEL_PATH,
            "commands": [command_dict()] if commands is None else commands}
    data.update(overrides)
    return data


def write_settings(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")
    return path.read_text(encoding="utf-8")


def load_broken(tmp_path, commands, **overrides):
    """Write a file with a bad entry, load it, and prove the file is untouched."""
    path = tmp_path / "settings.json"
    before = write_settings(path, settings_dict(commands=commands, **overrides))
    config, errors = settings.load(path)
    assert path.read_text(encoding="utf-8") == before
    return config, errors


def test_settings_ITEM02_REG_defaults_written_when_missing(tmp_path):
    """REGRESSION: ITEM02_REG - no file -> listener.py's values, and the file is created."""
    path = tmp_path / "VoiceCommands" / "settings.json"
    assert not path.exists()

    config, errors = settings.load(path)

    assert errors == []
    assert config.version == 1
    assert len(config.commands) == 1
    command = config.commands[0]
    assert command.phrase == listener.PHRASE
    assert command.hotkey == listener.HOTKEY
    assert command.min_confidence == listener.MIN_CONFIDENCE
    assert command.cooldown_sec == listener.COOLDOWN_SEC
    assert config.mic_device == listener.MIC_DEVICE
    assert config.model_path == listener.MODEL_PATH
    assert path.exists()
    written = json.loads(path.read_text(encoding="utf-8"))
    assert [entry["phrase"] for entry in written["commands"]] == [listener.PHRASE]
    assert written["commands"][0]["hotkey"] == listener.HOTKEY
    assert written["model_path"] == listener.MODEL_PATH


def test_round_trip_save_then_load(tmp_path):
    """A saved Settings loads back equal, including the second command."""
    path = tmp_path / "settings.json"
    original = settings.Settings(
        commands=[settings.Command(phrase="discord clip that", hotkey="alt+c",
                                   min_confidence=0.9, cooldown_sec=3),
                  settings.Command(phrase="clip it now", hotkey="ctrl+shift+k",
                                   min_confidence=0.75, cooldown_sec=1.5)],
        version=2, mic_device=3, model_path="some-model")

    settings.save(original, path)
    loaded, errors = settings.load(path)

    assert errors == []
    assert loaded == original
    assert loaded.version == 2
    assert loaded.mic_device == 3
    assert loaded.model_path == "some-model"


def test_unknown_keys_ignored_and_version_kept(tmp_path):
    """Forward compatibility: unknown keys everywhere are ignored, version survives."""
    path = tmp_path / "settings.json"
    data = settings_dict(version=7, something_new={"a": 1})
    data["commands"][0]["volume"] = 11
    write_settings(path, data)

    config, errors = settings.load(path)

    assert errors == []
    assert config.version == 7
    assert config.commands[0].phrase == "discord clip that"
    assert config.commands == settings.default_commands()


@pytest.mark.parametrize("phrase, reason", [
    ("discord  clip that", "must use single spaces"),
    (" discord clip that", "must not start or end with a space"),
    ("discord clip that ", "must not start or end with a space"),
    ("discord", "must be at least two words"),
    ("discord clip 2", "may only use lowercase letters, spaces and apostrophes"),
    ("discord clip THAT", "may only use lowercase letters, spaces and apostrophes"),
    (5, "must be text"),
])
def test_bad_phrase_dropped(tmp_path, phrase, reason):
    """One broken phrase rule each: the entry is dropped, the reason names it."""
    config, errors = load_broken(tmp_path, [command_dict(), command_dict(phrase=phrase)])

    assert errors == [f"commands[1]: phrase {reason}"]
    assert [command.phrase for command in config.commands] == ["discord clip that"]


@pytest.mark.parametrize("hotkey, reason", [
    ("alt+nope", "'alt+nope' is not a keyboard shortcut"),
    ("", "'' is not a keyboard shortcut"),
    ("alt+", "'alt+' is not a keyboard shortcut"),
    (5, "must be text"),
])
def test_bad_hotkey_dropped(tmp_path, hotkey, reason):
    """The REAL keyboard.parse_hotkey rejects it; the entry is dropped."""
    config, errors = load_broken(tmp_path, [command_dict(), command_dict(hotkey=hotkey)])

    assert errors == [f"commands[1]: hotkey {reason}"]
    assert [command.hotkey for command in config.commands] == ["alt+c"]


@pytest.mark.parametrize("value", [1.5, -0.1, True, "0.9", None])
def test_bad_confidence_dropped(tmp_path, value):
    """min_confidence must be a real number in [0, 1]; True is not a number here."""
    config, errors = load_broken(tmp_path, [command_dict(),
                                            command_dict(min_confidence=value)])

    assert errors == ["commands[1]: min_confidence must be a number between 0 and 1"]
    assert len(config.commands) == 1


@pytest.mark.parametrize("value", [-1, True, "3", None])
def test_bad_cooldown_dropped(tmp_path, value):
    """cooldown_sec must be a real number >= 0."""
    config, errors = load_broken(tmp_path, [command_dict(),
                                            command_dict(cooldown_sec=value)])

    assert errors == ["commands[1]: cooldown_sec must be a number 0 or more"]
    assert len(config.commands) == 1


def test_duplicate_phrase_dropped(tmp_path):
    """The later duplicate goes, and the error names the first index."""
    config, errors = load_broken(tmp_path, [command_dict(),
                                            command_dict(hotkey="ctrl+j")])

    assert errors == ["commands[1]: duplicate phrase 'discord clip that' (first at index 0)"]
    assert [command.hotkey for command in config.commands] == ["alt+c"]


def test_empty_command_list_falls_back_to_default(tmp_path):
    """An empty list is never a valid result: defaults plus one error."""
    config, errors = load_broken(tmp_path, [])

    assert errors == ["commands: no usable command left, using the default"]
    assert config.commands == settings.default_commands()


def test_all_commands_dropped_falls_back_to_default(tmp_path):
    """Two broken entries: one line each, then the fallback line."""
    config, errors = load_broken(tmp_path, [command_dict(phrase="one"),
                                            command_dict(min_confidence=9)])

    assert errors == [
        "commands[0]: phrase must be at least two words",
        "commands[1]: min_confidence must be a number between 0 and 1",
        "commands: no usable command left, using the default",
    ]
    assert config.commands == settings.default_commands()


def test_broken_json_defaults_and_file_unchanged(tmp_path):
    """A file that is not JSON: defaults, exactly one error naming the path."""
    path = tmp_path / "settings.json"
    path.write_text("{not json", encoding="utf-8")

    config, errors = settings.load(path)

    assert config == settings.Settings()
    assert len(errors) == 1
    assert str(path) in errors[0]
    assert path.read_text(encoding="utf-8") == "{not json"


@pytest.mark.parametrize("body, message", [
    ("[1, 2, 3]", "the file must contain a JSON object"),
    ('{"version": 1, "commands": "discord clip that"}', "'commands' must be a JSON list"),
    ('{"version": 1}', "'commands' must be a JSON list"),
])
def test_broken_shape_is_one_error(tmp_path, body, message):
    """A wrong top-level shape is a broken file: defaults, one error, file intact."""
    path = tmp_path / "settings.json"
    path.write_text(body, encoding="utf-8")

    config, errors = settings.load(path)

    assert config == settings.Settings()
    assert len(errors) == 1
    assert message in errors[0]
    assert path.read_text(encoding="utf-8") == body


def test_non_object_entry_is_dropped(tmp_path):
    """A command that is not a JSON object is dropped like any invalid entry."""
    config, errors = load_broken(tmp_path, [7])

    assert errors == ["commands[0]: must be a JSON object",
                      "commands: no usable command left, using the default"]
    assert config.commands == settings.default_commands()


def test_wrong_type_mic_device_and_model_path_use_defaults(tmp_path):
    """A bad device/path falls back field by field, adds one error, rewrites nothing."""
    config, errors = load_broken(tmp_path, None,
                                 mic_device=3.5, model_path=42)

    assert errors == ["mic_device must be a device name, a device index or null, "
                      "using the default",
                      "model_path must be a non-empty string, using the default"]
    assert config.mic_device is listener.MIC_DEVICE
    assert config.model_path == listener.MODEL_PATH
    assert config.commands == settings.default_commands()


def test_atomic_save_failure_keeps_old_file(tmp_path, monkeypatch):
    """A failure while writing the temp file leaves the old bytes and no *.tmp."""
    path = tmp_path / "settings.json"
    settings.save(settings.Settings(), path)
    before = path.read_bytes()

    def boom(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(settings.json, "dump", boom)
    with pytest.raises(RuntimeError, match="disk full"):
        settings.save(settings.Settings(version=9), path)

    assert path.read_bytes() == before
    assert list(tmp_path.glob("*.tmp")) == []


def test_guard_real_appdata_path_is_forbidden():
    """The guard itself: a path-less load must fail, never reach the real file."""
    with pytest.raises(AssertionError, match="real APPDATA"):
        settings.load()


def test_wrapper_main_without_a_path_is_guarded(unique_lock_name):
    """main() with no path still goes through default_path, so the guard covers it.

    The mutex name is test-unique: the real lock would refuse to start while the
    user's own listener runs, and this test must reach settings.load.
    """
    with pytest.raises(AssertionError, match="real APPDATA"):
        discord_clip_voice.main(lock_name=unique_lock_name)


def test_build_listener_passes_every_command(tmp_path):
    """The wrapper hands ALL commands to the real Listener; no model, no mic."""
    config = settings.Settings(
        commands=[settings.Command(phrase="clip that now", hotkey="ctrl+shift+k",
                                   min_confidence=0.8, cooldown_sec=1.5),
                  settings.Command(phrase="play some music", hotkey="ctrl+f1",
                                   min_confidence=0.9, cooldown_sec=3)],
        mic_device=2, model_path="another-model")

    built = discord_clip_voice.build_listener(config)

    assert isinstance(built, listener.Listener)
    assert built.commands == config.commands
    assert [command.hotkey for command in built.commands] == ["ctrl+shift+k", "ctrl+f1"]
    assert built.mic_device == 2
    assert built.model_path == app_relative("another-model")


def test_run_uses_instance_model_path_not_the_global(monkeypatch):
    """run() hands the instance's model path to Model(); the module global is unused."""
    seen = {}

    class Stop(Exception):
        pass

    def fake_model(path):
        seen["path"] = path
        raise Stop("stopped before recognition")

    monkeypatch.setattr(listener, "Model", fake_model)
    events = queue.Queue()
    listen = listener.Listener(events=events, send_key=lambda hotkey: None,
                               audio_source=iter([]), model_path="elsewhere")

    listen.run()

    assert seen["path"] == app_relative("elsewhere")
    assert [event["type"] for event in drain_events(events)] == ["error", "stopped"]


def test_mic_stream_uses_instance_mic_device(monkeypatch):
    """_open_source passes the instance's legacy device index (a real INPUT).

    The old value here was 4, an OUTPUT-only MME device: a legacy index is only
    honoured while it is an INPUT, so that value now falls back to the Windows
    default with a warning (see tests/test_mic_picker.py).
    """
    seen = {}

    class Recorder:
        def __init__(self, **kwargs):
            seen.update(kwargs)

    inputs = [index
              for index in listener.sd.query_hostapis(
                  listener.input_host_api())["devices"]
              if listener.sd.query_devices(index)["max_input_channels"] > 0]
    if not inputs:
        pytest.skip("this PC has no input device")
    monkeypatch.setattr(listener.sd, "RawInputStream", Recorder)
    listen = listener.Listener(mic_device=inputs[0])

    listen._open_source(queue.Queue(), threading.Event())

    assert seen["device"] == inputs[0]


def drain_events(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


# ---- sound on trigger (v2-04) -------------------------------------------

def test_sound_on_trigger_is_false_by_default_and_round_trips(tmp_path):
    """A new file says false; save/load carries an explicit true back."""
    path = tmp_path / "settings.json"

    config, errors = settings.load(path)
    assert errors == []
    assert config.sound_on_trigger is False
    assert json.loads(path.read_text(encoding="utf-8"))["sound_on_trigger"] is False

    settings.save(settings.Settings(sound_on_trigger=True), path)
    loaded, errors = settings.load(path)

    assert errors == []
    assert loaded.sound_on_trigger is True
    assert json.loads(path.read_text(encoding="utf-8"))["sound_on_trigger"] is True


def test_an_old_file_without_the_sound_key_loads_it_off(tmp_path):
    """v2-03's file has no key: it loads as false, and nothing is rewritten."""
    path = tmp_path / "settings.json"
    before = write_settings(path, settings_dict())

    config, errors = settings.load(path)

    assert errors == []
    assert config.sound_on_trigger is False
    assert path.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("value", [1, 0, "true", None, [], {}])
def test_an_invalid_sound_on_trigger_is_off_with_one_error(tmp_path, value):
    """Only a JSON boolean is accepted: anything else -> false + ONE error."""
    path = tmp_path / "settings.json"
    before = write_settings(path, settings_dict(sound_on_trigger=value))

    config, errors = settings.load(path)

    assert errors == ["sound_on_trigger must be true or false, using false"]
    assert config.sound_on_trigger is False
    assert path.read_text(encoding="utf-8") == before      # never rewritten
