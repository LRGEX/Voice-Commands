"""Non-hotkey actions (v3-15): actions.py, the Command fields, settings rules,
the Listener dispatch and the controller's test_command.

Everything is real: the real Vosk model and fixtures, the real settings.load and
the real action validation. Only the four side-effect seams (key sender, media,
text, process, browser) are injected, and tests/conftest.py's `no_real_action`
guard turns an un-injected real call into a failure -- no test fires a media
key, types on the desktop, starts a process or opens a browser tab.

`actions.py` is imported through `actions_module()`, never at module level: the
runner's fail-before run copies this file onto the pre-fix tree, where the new
module does not exist, and the regression test must fail on its FIRST
pre-existing asserts (settings.load's errors/phrases), never on a load error.
"""

import ctypes
import itertools
import json
import os
import queue
import threading
import wave
from pathlib import Path

import pytest

import app_helpers
import settings
from listener import Command, Listener

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000


def actions_module():
    """Import the new module, or fail as a plain assertion (no load-error text)."""
    import importlib

    try:
        return importlib.import_module("actions")
    except Exception:                      # noqa: BLE001 - absent module = not built
        raise pytest.fail.Exception("actions.py is not built yet") from None


def wav_chunks(name):
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def chained(*names):
    return itertools.chain.from_iterable(wav_chunks(name) for name in names)


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


class Actions:
    """The recording run_action seam: never fires anything, counts the calls."""

    def __init__(self, fail_first=False):
        self.calls = []
        self.fail_first = fail_first

    def __call__(self, command):
        self.calls.append((command.phrase, command.action_type))
        if self.fail_first and len(self.calls) == 1:
            raise OSError("the action blew up")


def run_listener(chunks, model, commands, run_action=None, send_key=None):
    events = queue.Queue()
    kwargs = {}
    if run_action is not None:
        kwargs["run_action"] = run_action
    Listener(events=events, stop_event=threading.Event(),
             send_key=send_key if send_key is not None else (lambda hotkey: None),
             audio_source=chunks, model=model, commands=commands,
             **kwargs).run()
    return drain(events)


def of_type(events, kind):
    return [event for event in events if event["type"] == kind]


def command_dict(phrase, **overrides):
    command = {"phrase": phrase, "min_confidence": 0.9, "cooldown_sec": 3}
    command.update(overrides)
    return command


def write_entries(tmp_path, commands):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
    return path


def load_entries(tmp_path, commands):
    return settings.load(write_entries(tmp_path, commands))


# ---- the regression ------------------------------------------------------

def test_V315_REG_non_hotkey_commands_load_and_dispatch(tmp_path, model):
    """REGRESSION: V315_REG - all four non-hotkey commands load and run."""
    exe = tmp_path / "tool.exe"
    exe.write_text("", encoding="utf-8")
    path = write_entries(tmp_path, [
        command_dict("discord clip that", action_type="media",
                     action_value="play_pause"),
        command_dict("play some music", action_type="type",
                     action_value="hello world"),
        command_dict("the weather is nice today", action_type="launch",
                     action_value=str(exe), action_args='--name "two words"'),
    ])
    url_path = tmp_path / "url.json"
    url_path.write_text(json.dumps({"commands": [
        command_dict("discord clip that", action_type="url",
                     action_value="https://example.com/page")]}),
        encoding="utf-8")

    config, errors = settings.load(path)
    url_config, url_errors = settings.load(url_path)

    # Pre-existing observables FIRST (L62): pre-fix, load() drops every entry
    # (each has no hotkey) and falls back to the default command.
    assert errors == []
    assert url_errors == []
    assert [command.phrase for command in config.commands] == [
        "discord clip that", "play some music", "the weather is nice today"]
    assert [(command.action_type, command.action_value)
            for command in config.commands] == [
        ("media", "play_pause"), ("type", "hello world"),
        ("launch", str(exe))]
    assert [(command.action_type, command.action_value)
            for command in url_config.commands] == [
        ("url", "https://example.com/page")]

    # Run 1: media then type, on the real fixtures.
    actions = Actions()
    events = run_listener(chained("phrase_then_b.wav"), model,
                          config.commands[:2], actions)
    triggered = of_type(events, "triggered")
    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
            for event in triggered] == [
        ("discord clip that", "media", "Play / Pause"),
        ("play some music", "type", 'Type "hello world"'),
    ]
    assert actions.calls == [("discord clip that", "media"),
                             ("play some music", "type")]

    # Run 2: launch.
    actions = Actions()
    events = run_listener(wav_chunks("other.wav"), model,
                          [config.commands[2]], actions)
    triggered = of_type(events, "triggered")
    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
            for event in triggered] == [
        ("the weather is nice today", "launch", "Launch tool.exe")]
    assert actions.calls == [("the weather is nice today", "launch")]

    # Run 3: url.
    actions = Actions()
    events = run_listener(wav_chunks("phrase.wav"), model,
                          url_config.commands, actions)
    triggered = of_type(events, "triggered")
    assert [(event["phrase"], event.get("action_type"), event.get("action_label"))
            for event in triggered] == [
        ("discord clip that", "url", "Open example.com")]
    assert actions.calls == [("discord clip that", "url")]
    assert [event["hotkey"] for event in triggered] == [""]


# ---- backward compatibility ---------------------------------------------

def test_a_legacy_hotkey_file_still_fires_through_send_key(tmp_path, model):
    """No action keys in the file: a hotkey command, exactly as before."""
    path = write_entries(tmp_path, [{
        "phrase": "discord clip that", "hotkey": "alt+c",
        "min_confidence": 0.9, "cooldown_sec": 3}])

    config, errors = settings.load(path)

    assert errors == []
    command = config.commands[0]
    assert (command.action_type, command.action_value, command.action_args) == \
        ("hotkey", "", "")
    sent = []
    events = run_listener(wav_chunks("phrase.wav"), model, [command],
                          send_key=sent.append)
    triggered = of_type(events, "triggered")
    assert [event.get("action_label") for event in triggered] == ["alt+c"]
    assert [event.get("action_type") for event in triggered] == ["hotkey"]
    assert sent == ["alt+c"]


# ---- validation ----------------------------------------------------------

def test_unknown_action_type_is_dropped_by_name(tmp_path):
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", hotkey="alt+c"),
        command_dict("play some music", action_type="macro",
                     action_value="whatever"),
    ])

    assert errors == ["commands[1]: action_type must be one of "
                      "hotkey, media, type, launch, url"]
    assert [command.phrase for command in config.commands] == ["discord clip that"]


@pytest.mark.parametrize("value", ["", "play", "PLAY_PAUSE", 5, None])
def test_an_invalid_media_key_is_dropped(tmp_path, value):
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", hotkey="alt+c"),
        command_dict("play some music", action_type="media", action_value=value),
    ])

    assert errors == ["commands[1]: action_value must be one of "
                      "play_pause, next_track, prev_track, mute, volume_up, "
                      "volume_down"]
    assert len(config.commands) == 1


@pytest.mark.parametrize("value, reason", [
    ("", "must not be empty"),
    ("a" * 501, "must be at most 500 characters"),
    ("bad\x00text", "must not contain a NUL character"),
    (5, "must be text"),
])
def test_invalid_type_text_is_dropped(tmp_path, value, reason):
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", hotkey="alt+c"),
        command_dict("play some music", action_type="type", action_value=value),
    ])

    assert errors == [f"commands[1]: action_value {reason}"]
    assert len(config.commands) == 1


def test_a_missing_launch_file_loads_but_a_save_rejects_it(tmp_path):
    missing = tmp_path / "gone.exe"
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", action_type="launch",
                     action_value=str(missing)),
    ])

    assert errors == []
    command = config.commands[0]
    assert command.action_value == str(missing)
    assert settings.validate_action("launch", "", str(missing),
                                    check_exists=False) == []
    assert settings.validate_command(command, check_exists=False) == []
    assert settings.validate_command(command) == [
        f"action_value: {str(missing)!r} is not an existing file"]
    assert settings.validate_action("launch", "", str(tmp_path),
                                    check_exists=True) == [
        f"action_value: {str(tmp_path)!r} is not an existing file"]


def test_unclosed_launch_arguments_are_rejected(tmp_path):
    exe = tmp_path / "tool.exe"
    exe.write_text("", encoding="utf-8")
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", hotkey="alt+c"),
        command_dict("play some music", action_type="launch",
                     action_value=str(exe), action_args='--name "unclosed'),
    ])

    assert errors == ["commands[1]: action_args is not a valid argument list "
                      "(No closing quotation)"]
    assert [command.phrase for command in config.commands] == ["discord clip that"]


@pytest.mark.parametrize("value, reason", [
    ("https://", "must be an http:// or https:// address with a host"),
    ("file:///c:/x", "must be an http:// or https:// address with a host"),
    ("javascript:alert(1)",
     "must be an http:// or https:// address with a host"),
    ("https://exa mple.com", "must not contain spaces or control characters"),
    ("", "must not be empty"),
])
def test_invalid_urls_are_rejected(tmp_path, value, reason):
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", hotkey="alt+c"),
        command_dict("play some music", action_type="url", action_value=value),
    ])

    assert errors == [f"commands[1]: action_value {reason}"]
    assert len(config.commands) == 1


@pytest.mark.parametrize("value", ["http://example.com", "HTTPS://example.com/x"])
def test_http_and_https_urls_are_accepted(tmp_path, value):
    config, errors = load_entries(tmp_path, [
        command_dict("discord clip that", action_type="url", action_value=value),
    ])

    assert errors == []
    assert config.commands[0].action_value == value


# ---- actions.execute -----------------------------------------------------

def test_execute_dispatches_each_action_to_its_seam(tmp_path):
    actions = actions_module()
    exe = tmp_path / "tool.exe"
    exe.write_text("", encoding="utf-8")
    recorded = {}

    def seam(name):
        def record(value):
            recorded[name] = value
        return record

    actions.execute(Command("discord clip that", "alt+c", 0.9, 3),
                    send_key=seam("key"))
    actions.execute(Command("play some music", "", 0.9, 3,
                            action_type="media", action_value="next_track"),
                    send_media=seam("media"))
    actions.execute(Command("the weather is nice today", "", 0.9, 3,
                            action_type="type", action_value="hello"),
                    send_text=seam("text"))
    actions.execute(Command("discord clip that now", "", 0.9, 3,
                            action_type="launch", action_value=str(exe),
                            action_args='--name "two words"'),
                    launch_proc=seam("launch"))
    actions.execute(Command("open the site", "", 0.9, 3,
                            action_type="url",
                            action_value="https://example.com/page"),
                    open_url=seam("url"))

    assert recorded == {
        "key": "alt+c",
        "media": 0xB0,
        "text": "hello",
        "launch": [str(exe), "--name", "two words"],
        "url": "https://example.com/page",
    }


def test_execute_rejects_bad_input_before_any_seam(tmp_path):
    actions = actions_module()
    recorded = []

    def seam(value):
        recorded.append(value)

    with pytest.raises(ValueError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="media",
                                action_value="play"), send_media=seam)
    with pytest.raises(ValueError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="type",
                                action_value="bad\x00text"), send_text=seam)
    with pytest.raises(ValueError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="type",
                                action_value=""), send_text=seam)
    with pytest.raises(FileNotFoundError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="launch",
                                action_value=str(tmp_path / "gone.exe")),
                        launch_proc=seam)
    with pytest.raises(ValueError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="url",
                                action_value="file:///c:/x"), open_url=seam)
    with pytest.raises(ValueError):
        actions.execute(Command("a b", "", 0.9, 3, action_type="bogus"),
                        send_key=seam)
    assert recorded == []


def test_the_input_struct_is_40_bytes_on_64_bit():
    """MOUSEINPUT in the union: a smaller cbSize makes SendInput send nothing."""
    actions = actions_module()
    if ctypes.sizeof(ctypes.c_void_p) == 8:
        assert ctypes.sizeof(actions.INPUT) == 40


def test_media_action_uses_the_exact_vk_and_an_extended_keyup(monkeypatch):
    actions = actions_module()
    monkeypatch.setattr(actions, "_map_virtual_key", lambda vk: 0x42)
    sent = []
    monkeypatch.setattr(actions, "_win32_send_input", sent.extend)

    for name, vk in actions.MEDIA_KEYS.items():
        sent.clear()
        actions.execute(Command("play some music", "", 0.9, 3,
                                action_type="media", action_value=name))
        assert [event.u.ki.wVk for event in sent] == [vk, vk], name
        assert [event.u.ki.wScan for event in sent] == [0x42, 0x42], name
        assert [event.u.ki.dwFlags for event in sent] == [0x0001, 0x0003], name
        assert [event.type for event in sent] == [1, 1], name


def test_type_action_sends_utf16_code_units(monkeypatch):
    actions = actions_module()
    sent = []
    monkeypatch.setattr(actions, "_win32_send_input", sent.extend)

    actions.execute(Command("play some music", "", 0.9, 3,
                            action_type="type", action_value="A\U0001F600"))

    # "A" then the surrogate pair, each down then up, layout-independent.
    assert [event.u.ki.wScan for event in sent] == [
        0x41, 0x41, 0xD83D, 0xD83D, 0xDE00, 0xDE00]
    assert [event.u.ki.dwFlags for event in sent] == [
        0x0004, 0x0006, 0x0004, 0x0006, 0x0004, 0x0006]
    assert [event.u.ki.wVk for event in sent] == [0] * 6


def test_launch_starts_the_argv_without_a_shell(no_real_action, monkeypatch):
    actions = actions_module()
    recorded = {}

    def fake_popen(argv, **kwargs):
        recorded["argv"] = argv
        recorded["kwargs"] = kwargs
        return None

    monkeypatch.setattr(actions.subprocess, "Popen", fake_popen)
    # The REAL _start_process (the guard holds the original callable): the
    # product function must pass shell=False, never shell=True.
    no_real_action["originals"]["_start_process"](
        ["C:\\tool.exe", "--flag", "two words"])

    assert recorded["argv"] == ["C:\\tool.exe", "--flag", "two words"]
    assert recorded["kwargs"]["shell"] is False


def test_the_no_real_action_guard_refuses_an_uninjected_call(no_real_action):
    """Canary: a defaulted execute() reaches the guard, it never really opens."""
    actions = actions_module()
    with pytest.raises(AssertionError):
        actions.execute(Command("open the site", "", 0.9, 3,
                                action_type="url",
                                action_value="https://example.com"))
    no_real_action["touched"].clear()      # the guard DID catch it (proven above)


# ---- listener resilience -------------------------------------------------

def test_a_failing_action_warns_and_the_listener_keeps_firing(model):
    actions = Actions(fail_first=True)
    command = Command("discord clip that", "", 0.9, 0, action_type="url",
                      action_value="https://example.com")

    events = run_listener(wav_chunks("phrase_twice.wav"), model, [command],
                          actions)

    warnings = of_type(events, "warning")
    assert len(warnings) == 1
    assert warnings[0]["phrase"] == "discord clip that"
    assert "the action blew up" in warnings[0]["message"]
    assert [event["phrase"] for event in of_type(events, "triggered")] == [
        "discord clip that"]
    assert len(actions.calls) == 2        # the loop survived for the repeat


# ---- the controller ------------------------------------------------------

def test_snapshot_and_history_carry_the_action(tmp_path, model):
    path = write_entries(tmp_path, [
        command_dict("discord clip that", action_type="media",
                     action_value="play_pause")])
    controller = app_helpers.make_controller(path, model)
    try:
        controller.start_listener()
        assert app_helpers.wait_until(lambda: controller.commands)
        row = controller.snapshot()["commands"][0]
        assert (row["action_type"], row["action_value"], row["action_label"]) == \
            ("media", "play_pause", "Play / Pause")

        controller.events.put({"type": "triggered", "phrase": "discord clip that",
                               "hotkey": "", "confidence": 1.0,
                               "action_type": "media",
                               "action_label": "Play / Pause"})
        assert app_helpers.wait_until(lambda: controller.history)
        entry = controller.snapshot()["history"][-1]
        assert (entry["action_type"], entry["action_label"]) == \
            ("media", "Play / Pause")
        assert controller.snapshot()["last_trigger"]["action_type"] == "media"

        # An event from an older listener (no action keys) still lands cleanly.
        controller.events.put({"type": "triggered", "phrase": "play some music",
                               "hotkey": "alt+c", "confidence": 0.9})
        assert app_helpers.wait_until(lambda: len(controller.history) == 2)
        entry = controller.snapshot()["history"][-1]
        assert (entry["action_type"], entry["action_label"]) == ("hotkey", "")
    finally:
        app_helpers.close_controller(controller)


def test_test_command_runs_off_thread_without_a_trigger(tmp_path):
    controller_module = app_helpers.tray_module("controller")
    seen = {}

    def runner(command):
        seen["thread"] = threading.current_thread().name
        seen["command"] = command

    controller = controller_module.AppController(
        settings_path=tmp_path / "settings.json", action_runner=runner)
    try:
        command = Command("discord clip that", "", 0.9, 3,
                          action_type="media", action_value="mute")
        controller.test_command(command)

        assert app_helpers.wait_until(lambda: "command" in seen)
        assert seen["thread"] == "vcv-action-test"
        assert seen["command"] is command
        assert list(controller.history) == []
        assert controller.last_trigger is None
        assert controller.action_test_error is None
    finally:
        app_helpers.close_controller(controller)


def test_test_command_reports_a_failure(tmp_path):
    controller_module = app_helpers.tray_module("controller")

    def runner(command):
        raise OSError("no browser here")

    controller = controller_module.AppController(
        settings_path=tmp_path / "settings.json", action_runner=runner)
    try:
        controller.test_command(Command("open the site", "", 0.9, 3,
                                        action_type="url",
                                        action_value="https://example.com"))
        assert app_helpers.wait_until(lambda: controller.action_test_error)
        # v3-35 (F26): a plain sentence for the card, never the raw error text.
        assert controller.action_test_error == \
            controller_module.ACTION_TEST_REFUSED_ACTION
        assert controller.action_test_phrase == "open the site"
        assert "no browser here" not in controller.action_test_error
    finally:
        app_helpers.close_controller(controller)
