"""Per-command enabled flag and phrase aliases (v3-19).

Real settings.py, real controller.py and the REAL Vosk model; the audio source
and key sender are injected, so no microphone is opened and no key is pressed
(tests/conftest.py enforces both). The commands always come from a scratch
settings.json through settings.load(), so the pre-fix tree fails these tests by
assertion, never by an unknown Command keyword.
"""

import itertools
import json
import queue
import wave
from pathlib import Path

import app_helpers
import settings
from listener import Listener

FIXTURES = Path(__file__).parent / "fixtures"
BLOCK = 16000  # bytes per chunk: what the mic callback delivers


def wav_chunks(name):
    """One fixture's WAV body in the mic's chunk size."""
    with wave.open(str(FIXTURES / name), "rb") as handle:
        data = handle.readframes(handle.getnframes())
    for start in range(0, len(data), BLOCK):
        yield data[start:start + BLOCK]


def chained(*names):
    return itertools.chain.from_iterable(wav_chunks(name) for name in names)


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def of_type(events, kind):
    return [event for event in events if event["type"] == kind]


def command_dict(phrase, hotkey, **overrides):
    command = {"phrase": phrase, "hotkey": hotkey,
               "min_confidence": 0.9, "cooldown_sec": 3}
    command.update(overrides)
    return command


def write_settings(path, commands):
    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
    return path


def run_from_settings(path, names, model):
    """Load the scratch file and drive a real Listener over `names`."""
    config, errors = settings.load(path)
    assert errors == []
    events = queue.Queue()
    sender = Sender()
    listener = Listener(events=events, send_key=sender,
                        audio_source=chained(*names), model=model,
                        commands=config.commands)
    listener.run()
    return sender, drain(events)


def test_v3_19_ITEM19_REG_disabled_command_never_fires_and_alias_fires(model,
                                                                      tmp_path):
    """REGRESSION: ITEM19_REG - a disabled command never fires; an enabled alias does."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c", enabled=False),
        command_dict("the weather is nice today", "ctrl+f1",
                     aliases=["play some music"]),
    ])

    # The disabled command's own speech does nothing at all...
    sender, events = run_from_settings(path, ("phrase.wav",), model)
    assert sender.calls == []
    assert [event for event in events
            if event["type"] in ("triggered", "ignored")] == []

    # ...while the enabled command's alias fires with that command's hotkey.
    sender, events = run_from_settings(path, ("phrase_b.wav",), model)
    assert sender.calls == ["ctrl+f1"]
    triggered = of_type(events, "triggered")
    assert [event["phrase"] for event in triggered] == ["the weather is nice today"]


def test_alias_shares_the_primary_phrase_cooldown(model, tmp_path):
    """Alias then primary back to back: one fire and one cooldown ignore."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("play some music", "ctrl+f1",
                     aliases=["discord clip that"]),
    ])

    sender, events = run_from_settings(path, ("phrase_then_b.wav",), model)

    triggered = of_type(events, "triggered")
    assert [event["phrase"] for event in triggered] == ["play some music"]
    ignored = of_type(events, "ignored")
    assert [event["reason"] for event in ignored] == ["cooldown"]
    assert sender.calls == ["ctrl+f1"]


def test_every_command_disabled_emits_the_new_error_and_stops(model, tmp_path):
    """No enabled command: the clear error event, then a clean stop."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c", enabled=False),
    ])

    sender, events = run_from_settings(path, ("phrase.wav",), model)

    assert kinds(events) == ["error", "stopped"]
    assert events[0]["message"] == \
        "no enabled command: enable at least one command to listen"
    assert sender.calls == []


def kinds(events):
    return [event["type"] for event in events]


def test_unknown_alias_warns_and_drops_while_the_primary_fires(model, tmp_path):
    """An alias with a word the model lacks is dropped; the command stays."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c",
                     aliases=["zorbulon clip that"]),
    ])

    sender, events = run_from_settings(path, ("phrase.wav",), model)

    warnings = of_type(events, "warning")
    assert [event["phrase"] for event in warnings] == ["zorbulon clip that"]
    assert [event["phrase"] for event in of_type(events, "triggered")] == \
        ["discord clip that"]
    assert sender.calls == ["alt+c"]


def test_unknown_primary_keeps_the_command_alive_through_a_known_alias(model,
                                                                      tmp_path):
    """A known alias alone keeps the command active; the event names the phrase."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("zorbulon clip that", "alt+c",
                     aliases=["discord clip that"]),
    ])

    sender, events = run_from_settings(path, ("phrase.wav",), model)

    assert [event["phrase"] for event in of_type(events, "warning")] == \
        ["zorbulon clip that"]
    assert [event["phrase"] for event in of_type(events, "triggered")] == \
        ["zorbulon clip that"]
    assert sender.calls == ["alt+c"]


# ---- settings validation --------------------------------------------------

def load_commands(tmp_path, commands):
    path = write_settings(tmp_path / "settings.json", commands)
    return settings.load(path)


def test_non_bool_enabled_is_rejected(tmp_path):
    for value in (0, 1, "true", None):
        config, errors = load_commands(
            tmp_path, [command_dict("discord clip that", "alt+c",
                                    enabled=value)])
        assert errors[0] == "commands[0]: enabled must be true or false", value
        assert len(errors) == 2, (value, errors)
        assert config.commands == settings.default_commands()


def test_invalid_alias_syntax_is_rejected(tmp_path):
    cases = {
        "one": "must be at least two words",
        "Discord Clip That": "may only use lowercase letters",
        "discord  clip that": "must use single spaces",
    }
    for alias, reason in cases.items():
        config, errors = load_commands(
            tmp_path, [command_dict("discord clip that", "alt+c",
                                    aliases=[alias])])
        assert len(errors) == 2, (alias, errors)
        assert errors[0].startswith("commands[0]: aliases alias 0 ")
        assert reason in errors[0], (alias, errors[0])
        assert config.commands == settings.default_commands()


def test_alias_must_not_duplicate_its_own_phrase_or_another_alias(tmp_path):
    config, errors = load_commands(tmp_path, [
        command_dict("discord clip that", "alt+c",
                     aliases=["discord clip that"]),
    ])
    assert errors[0] == \
        "commands[0]: aliases alias 'discord clip that' duplicates the command phrase"
    assert config.commands == settings.default_commands()

    config, errors = load_commands(tmp_path, [
        command_dict("discord clip that", "alt+c",
                     aliases=["play some music", "play some music"]),
    ])
    assert errors[0] == "commands[0]: aliases duplicate alias 'play some music'"
    assert config.commands == settings.default_commands()


def test_alias_must_not_collide_with_another_command(tmp_path):
    config, errors = load_commands(tmp_path, [
        command_dict("discord clip that", "alt+c"),
        command_dict("play some music", "ctrl+f1",
                     aliases=["discord clip that"]),
    ])
    assert errors == [
        "commands[1]: duplicate phrase 'discord clip that' (first at index 0)"]
    assert [command.phrase for command in config.commands] == \
        ["discord clip that"]

    # ...and the other direction: a phrase colliding with an earlier alias.
    config, errors = load_commands(tmp_path, [
        command_dict("discord clip that", "alt+c",
                     aliases=["play some music"]),
        command_dict("play some music", "ctrl+f1"),
    ])
    assert errors == [
        "commands[1]: duplicate phrase 'play some music' (first at index 0)"]


def test_legacy_json_without_the_new_keys_loads_enabled_and_alias_free(tmp_path):
    """An old file without "enabled"/"aliases" keeps working unchanged."""
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c"),
    ])

    config, errors = settings.load(path)

    assert errors == []
    assert config.commands[0].enabled is True
    assert config.commands[0].aliases == ()


def test_save_writes_both_keys_and_round_trips(tmp_path):
    config, errors = load_commands(tmp_path, [
        command_dict("discord clip that", "alt+c",
                     aliases=["play some music"]),
        command_dict("the weather is nice today", "ctrl+f1", enabled=False),
    ])
    assert errors == []
    path = tmp_path / "saved.json"

    settings.save(config, path)

    written = json.loads(path.read_text(encoding="utf-8"))
    assert written["commands"][0]["enabled"] is True
    assert written["commands"][0]["aliases"] == ["play some music"]
    assert written["commands"][1]["enabled"] is False
    assert written["commands"][1]["aliases"] == []
    reloaded, errors = settings.load(path)
    assert errors == []
    assert reloaded.commands == config.commands


# ---- controller -----------------------------------------------------------

def test_validate_command_covers_enabled_and_aliases():
    good = settings.Command("discord clip that", "alt+c", 0.9, 3,
                            aliases=("play some music",))
    assert settings.validate_command(good) == []

    bad_enabled = settings.Command("discord clip that", "alt+c", 0.9, 3,
                                   enabled=1)
    assert "enabled: must be true or false" in settings.validate_command(bad_enabled)

    bad_alias = settings.Command("discord clip that", "alt+c", 0.9, 3,
                                 aliases=("one",))
    assert "aliases: alias 0 must be at least two words" in \
        settings.validate_command(bad_alias)

    other = settings.Command("play some music", "ctrl+f1", 0.9, 3,
                             aliases=("the weather is nice today",))
    collision = settings.Command("discord clip that", "alt+c", 0.9, 3,
                                 aliases=("the weather is nice today",))
    assert "aliases: duplicate phrase 'the weather is nice today'" in \
        settings.validate_command(collision, others=(other,))


def test_command_rows_carry_enabled_and_aliases(tmp_path, model):
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c",
                     aliases=["play some music"]),
        command_dict("the weather is nice today", "ctrl+f1", enabled=False),
    ])
    controller = app_helpers.make_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")
        rows = controller.snapshot()["commands"]
        assert [(row["enabled"], row["aliases"]) for row in rows] == [
            (True, ("play some music",)),
            (False, ()),
        ]
    finally:
        app_helpers.close_controller(controller)


def test_set_command_enabled_persists_and_restarts(tmp_path, model):
    path = write_settings(tmp_path / "settings.json", [
        command_dict("discord clip that", "alt+c"),
    ])
    controller = app_helpers.make_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "listening")

        ok, message = controller.set_command_enabled(0, False)

        assert (ok, message) == (True, None)
        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert "no enabled command" in controller.message
        written = json.loads(path.read_text(encoding="utf-8"))
        assert written["commands"][0]["enabled"] is False

        # Disabling the last command is allowed; bad arguments are refused.
        assert controller.set_command_enabled(1, False) == \
            (False, "there is no command 1")
        assert controller.set_command_enabled(0, 1) == \
            (False, "enabled must be true or false")
        assert controller.set_command_enabled(True, False) == \
            (False, "invalid command index")
    finally:
        app_helpers.close_controller(controller)
