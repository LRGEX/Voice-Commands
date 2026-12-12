"""The Commands tab's v3.3 controls (v3-21): ON/OFF, aliases, silence re-fire.

ONE module-scoped StatusWindow on the session's shared root (L68): the window
and its controller are built once and every test reloads the settings file and
resets the controller state instead. No listener is started, no microphone is
opened and no OS dialog is ever shown (tests/conftest.py guards all three).

The regression reaches the defect through the PRE-EXISTING editor path only
(edit_command_clicked + form_save_clicked), so the fail-before run fails on the
saved file, never on a missing widget or module (L18).
"""

import json

import pytest

import app_helpers
import editor_helpers
import settings as settings_module

PHRASE = "discord clip that"
COMMAND = {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
           "cooldown_sec": 3, "apps": [], "action_type": "hotkey",
           "action_value": "", "action_args": "", "enabled": True,
           "aliases": [], "refire_on_silence": False,
           "silence_delay_sec": 2.0}
V33_COMMAND = dict(COMMAND, enabled=False, aliases=["clip that"],
                   refire_on_silence=True, silence_delay_sec=3.0)


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def command_window(shared_root, model, tmp_path_factory):
    """ONE real StatusWindow on the shared root, with its own settings file."""
    folder = tmp_path_factory.mktemp("v321")
    path = folder / "settings.json"
    path.write_text(json.dumps({"commands": [COMMAND]}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = app_helpers.make_window(controller, root=shared_root)
    try:
        yield window, controller, path
    finally:
        app_helpers.close_controller(controller)
        app_helpers.discard_window(window, shared_root)


@pytest.fixture
def window(command_window):
    """The module window with every piece of per-test state reset."""
    window, controller, path = command_window
    if window.form_open:
        window.form_cancel_clicked()
    window.pending_delete = None
    window.apply_message = ""
    window.action_test_message = ""
    window.touched = {}
    controller.clear_history()
    controller.last_trigger = None
    return window, controller, path


def load_commands(controller, window, path, commands):
    """Write the file, load it through the real controller apply path, repaint."""
    path.write_text(json.dumps({"commands": commands}), encoding="utf-8")
    config, errors = settings_module.load(str(path))
    assert errors == []
    ok, message = controller.apply_settings(config)
    assert ok, message
    window._editor_key = None
    window.drain()


def row_for(window, index):
    return next(row for row in window.editor_rows if row["index"] == index)


# ---- the regression: edit+save must keep the v3.3 fields ------------------

def test_V321_REG_edit_save_keeps_v33_fields(window):
    """REGRESSION: V321_REG - saving an untouched edit keeps all four fields."""
    window, controller, path = window
    load_commands(controller, window, path, [V33_COMMAND])
    editor_helpers.open_commands(window)
    window.edit_command_clicked(0)
    assert window.form_open
    assert editor_helpers.save_form(window, controller) == ""

    on_disk = written(path)["commands"][0]
    assert on_disk["enabled"] is False
    assert on_disk["aliases"] == ["clip that"]
    assert on_disk["refire_on_silence"] is True
    assert on_disk["silence_delay_sec"] == 3.0

    # Editing a disabled command never re-enables it; a NEW one defaults to on.
    window.add_command_clicked()
    editor_helpers.fill_form(window, "save the clip", "ctrl+f2", 0.9, "3")
    assert editor_helpers.save_form(window, controller) == ""
    assert written(path)["commands"][-1]["enabled"] is True


# ---- the card: switch, muted look and badges -----------------------------

def test_the_card_switch_turns_a_command_off_and_on_again(window):
    window, controller, path = window
    load_commands(controller, window, path, [COMMAND])
    editor_helpers.open_commands(window)
    tokens = app_helpers.tray_module("ui_theme")
    card = row_for(window, 0)
    assert card["switch"].get() == 1
    assert not card["status"].grid_info()

    card["switch"].toggle()                     # the user's click
    assert window.apply_running is True, "the switch started no apply"
    editor_helpers.wait_for_apply(window, controller)

    assert written(path)["commands"][0]["enabled"] is False
    card = row_for(window, 0)
    assert card["switch"].get() == 0
    assert card["status"].grid_info()
    assert card["status"].cget("text") == "Off"
    assert card["phrase"].cget("text_color") == tokens.MUTED

    card["switch"].toggle()
    editor_helpers.wait_for_apply(window, controller)
    assert written(path)["commands"][0]["enabled"] is True
    card = row_for(window, 0)
    assert card["switch"].get() == 1
    assert not card["status"].grid_info()
    assert card["phrase"].cget("text_color") == tokens.TEXT


def test_cards_show_alias_and_refire_badges_only_when_set(window):
    window, controller, path = window
    load_commands(controller, window, path, [
        dict(V33_COMMAND, enabled=True, silence_delay_sec=1.5)])
    editor_helpers.open_commands(window)
    card = row_for(window, 0)
    assert card["aliases"].cget("text") == 'Also: "clip that"'
    assert card["refire"].cget("text") == "Repeats after 1.5 s silence"

    load_commands(controller, window, path, [COMMAND])
    card = row_for(window, 0)
    assert card["aliases"] is None
    assert card["refire"] is None


# ---- the editor: aliases and silence re-fire -----------------------------

def test_the_editor_round_trips_aliases_and_refire(window):
    window, controller, path = window
    load_commands(controller, window, path, [V33_COMMAND])
    editor_helpers.open_commands(window)
    window.edit_command_clicked(0)
    assert window.aliases_var.get() == "clip that"
    assert window.refire_on_silence_var.get() is True
    assert window.silence_delay_var.get() == "3"
    assert window.silence_delay_row.grid_info()

    window.aliases_var.set(PHRASE)              # duplicates the command phrase
    assert "duplicates the command phrase" in \
        window.aliases_problem_label.cget("text")
    assert window.form_save_button.cget("state") == "disabled"

    window.aliases_var.set("zzqx foobar")       # unknown to the model
    assert "zzqx" in window.aliases_problem_label.cget("text")
    assert window.form_save_button.cget("state") == "disabled"

    window.aliases_var.set("clip that")         # known words, no duplicate
    assert window.form_save_button.cget("state") == "normal"

    window.silence_delay_var.set("0")           # below the allowed minimum
    assert window.silence_delay_problem_label.cget("text") != ""
    assert window.form_save_button.cget("state") == "disabled"

    window.silence_delay_var.set("3")
    assert window.form_save_button.cget("state") == "normal"

    # Unchecked: the delay row hides and unusable text must not block Save;
    # the stored valid 3.0 is preserved.
    window.refire_on_silence_var.set(False)
    assert not window.silence_delay_row.grid_info()
    window.silence_delay_var.set("not a number")
    assert window.form_save_button.cget("state") == "normal"
    assert editor_helpers.save_form(window, controller) == ""
    on_disk = written(path)["commands"][0]
    assert on_disk["aliases"] == ["clip that"]
    assert on_disk["refire_on_silence"] is False
    assert on_disk["silence_delay_sec"] == 3.0


# ---- Activity: an automatic re-fire trigger renders cleanly --------------

def test_activity_renders_an_auto_refire_trigger(window):
    window, controller, path = window
    load_commands(controller, window, path, [COMMAND])
    controller.events.put({"type": "triggered", "phrase": PHRASE,
                           "hotkey": "alt+c", "confidence": 0.9,
                           "auto_refire": True})
    assert app_helpers.wait_until(lambda: len(controller.history) == 1)
    window.current_tab = app_helpers.tray_module("window").ACTIVITY_TAB
    window._dirty = True
    window.drain()
    entry = controller.snapshot()["history"][0]
    assert entry["auto_refire"] is True
    assert window.recent_rows[0]["phrase"].cget("text") == PHRASE
    assert window.recent_rows[0]["chip"]._text == "Pressed Alt+C"
