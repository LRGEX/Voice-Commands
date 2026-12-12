"""v3-11: the per-command app filter in the Commands tab (badge, field, picker).

Everything real: real CustomTkinter widgets on the pytest main thread (one
withdrawn root for this module), real settings files under tmp_path, the real
AppController, the real Vosk model and the real `settings.validate_apps`
rules. Only the seam this item adds is injected -- the running-app list -- so
no test walks the live desktop. No window is shown, no key is sent and no
microphone opens (tests/conftest.py enforces that).

The new attributes are reached through `pytest.fail(...)` guards, so the
fail-before tree fails each test as a plain assertion, never as a missing
name (L18); the REGRESSION test touches only pre-fix code until its
settings.json assertion, which is the one that fails there.
"""

import inspect
import json

import pytest

import app_helpers
import editor_helpers
import listener
import settings

PHRASE = "discord clip that"
ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3, "apps": []}]
APPS_HELP = "Empty = any app (e.g. Wow.exe)"


def written(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def apps_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(apps_root):
    """Build real windows on the shared root and tear their rows down afterwards."""
    with app_helpers.windows_on(apps_root) as build:
        yield build


def require_apps_form(window):
    """The OPEN editor card with the app-filter field, or a plain assertion (L18)."""
    editor_helpers.require_form(window)
    for name in ("apps_var", "apps_entry", "pick_app_button",
                 "apps_problem_label", "app_picker_frame",
                 "app_picker_notice_label"):
        if getattr(window, name, None) is None:
            pytest.fail("the app-filter form is not built yet", pytrace=False)
    return window


def build_with_picker(windows, controller, running_apps):
    """A window with the injectable running-app seam, or a plain assertion (L18)."""
    window_module = app_helpers.tray_module("window")
    parameters = inspect.signature(
        window_module.StatusWindow.__init__).parameters
    if "list_running_apps" not in parameters:
        pytest.fail("the running-app picker seam is not built yet", pytrace=False)
    return windows(controller, list_running_apps=running_apps)


def badge_texts(widget):
    """Every "Only in ..." label anywhere below a card (a stray badge shows here)."""
    import customtkinter as ctk

    texts = []
    for child in widget.winfo_children():
        if isinstance(child, ctk.CTkLabel):
            text = child.cget("text")
            if isinstance(text, str) and text.startswith("Only in"):
                texts.append(text)
        texts.extend(badge_texts(child))
    return texts


def start_recording_factory(controller_module, path, model, starts):
    """A real AppController whose factory records every listener start (config)."""

    def factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(),
            model=model, commands=config.commands)

    controller = controller_module.AppController(settings_path=path,
                                                 listener_factory=factory)
    controller.use_model(model)
    return controller


# ---- REGRESSION: one Edit+Save must not wipe the stored filter -------------

def test_edit_and_save_keeps_apps_APPFILTER_UI_REG(tmp_path, model, windows):
    """REGRESSION: APPFILTER_UI_REG - Edit+Save keeps the command's apps filter.

    Pre-fix `_form_command()` builds settings.Command without `apps`, so one
    Edit+Save silently rewrites the stored filter back to [].
    """
    path = app_helpers.write_settings(tmp_path / "settings.json", [
        {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
         "cooldown_sec": 3, "apps": ["Wow.exe"]}])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.edit_command_clicked(0)
        assert window.form_open, "Edit opened no form"
        assert editor_helpers.save_form(window, controller) == ""
        on_disk = written(path)["commands"][0]
        # the fail-before: pre-fix Save wrote apps: [] here
        assert on_disk["apps"] == ["Wow.exe"], on_disk
        # pre-fix never reaches this line; the form really carried the filter
        if getattr(window, "apps_var", None) is None:
            pytest.fail("the app-filter form is not built yet", pytrace=False)
        assert window.apps_var.get() == "Wow.exe"
    finally:
        app_helpers.close_controller(controller)


# ---- the card badge --------------------------------------------------------

def test_the_command_card_shows_the_app_filter_label(tmp_path, model, windows):
    """A command with apps shows a muted "Only in: A, B" line on its card."""
    tokens = app_helpers.tray_module("ui_theme")
    path = app_helpers.write_settings(tmp_path / "settings.json", [
        {"phrase": PHRASE, "hotkey": "alt+c", "min_confidence": 0.9,
         "cooldown_sec": 3, "apps": ["Wow.exe", "Discord.exe"]}])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        row = window.editor_rows[0]
        badge = row.get("apps")
        assert badge is not None, "the card shows no app-filter label"
        assert badge.cget("text") == "Only in: Wow.exe, Discord.exe"
        assert badge.cget("text_color") == tokens.MUTED
        info = badge.grid_info()
        assert int(info["row"]) == 2
        # the badge is this card's last row: bottom pad kept, top pad 0
        # (CTk scales pady at grid time, scaling_base_class.py:65)
        assert info["pady"] == (badge._apply_widget_scaling(0),
                                badge._apply_widget_scaling(10))
        assert int(row["phrase"].grid_info()["row"]) == 0
    finally:
        app_helpers.close_controller(controller)


def test_a_command_without_apps_has_no_app_filter_label(tmp_path, model, windows):
    """apps=(): today's clean card, not one "Only in" widget anywhere."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        row = window.editor_rows[0]
        assert row.get("apps") is None
        assert badge_texts(row["card"]) == []
        assert row["warn"] is None
    finally:
        app_helpers.close_controller(controller)


def test_the_app_filter_label_and_the_skip_line_share_the_card(tmp_path, model,
                                                               windows):
    """Skipped + apps: the badge sits at row 2, the warn line shifts to row 3."""
    path = app_helpers.write_settings(tmp_path / "settings.json", [
        {"phrase": "zzqx clip that", "hotkey": "alt+c",
         "min_confidence": 0.9, "cooldown_sec": 3, "apps": ["Wow.exe"]}])
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        row = window.editor_rows[0]
        assert row["warn"] is not None, "the skip line is missing"
        badge = row.get("apps")
        assert badge is not None, "the card shows no app-filter label"
        assert int(badge.grid_info()["row"]) == 2
        # a row below it (the warn line) leaves only the small pad on the badge
        assert badge.grid_info()["pady"] == (badge._apply_widget_scaling(0),
                                             badge._apply_widget_scaling(2))
        assert int(row["warn"].grid_info()["row"]) == 3
        assert row["warn"].grid_info()["pady"] == (
            row["warn"]._apply_widget_scaling(0),
            row["warn"]._apply_widget_scaling(10))
        assert "Skipped" in row["warn"].cget("text")
        assert badge_texts(row["card"]) == ["Only in: Wow.exe"]
    finally:
        app_helpers.close_controller(controller)


# ---- live validation + save + restart --------------------------------------

def test_apps_live_validation_blocks_bad_input_and_saves_the_good(tmp_path, model,
                                                                 windows):
    """A bad list disables Save with the rule's message; a good one saves + restarts."""
    controller_module = app_helpers.tray_module("controller")
    tokens = app_helpers.tray_module("ui_theme")
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    starts = []
    controller = start_recording_factory(controller_module, path, model, starts)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(starts) == 1
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.edit_command_clicked(0)
        require_apps_form(window)

        # a path is not a plain executable name
        window.apps_var.set("C:\\Wow.exe")
        assert "must be a plain executable name" in \
            window.apps_problem_label.cget("text")
        assert window.apps_problem_label.cget("text_color") == tokens.BAD_TEXT
        assert window.form_save_button.cget("state") == "disabled"

        # case-insensitive duplicates are one app
        window.apps_var.set("Wow.exe, wow.exe")
        assert "duplicate app" in window.apps_problem_label.cget("text")
        assert window.apps_problem_label.cget("text_color") == tokens.BAD_TEXT
        assert window.form_save_button.cget("state") == "disabled"

        # a good list: the help line, Save enabled
        window.apps_var.set("Wow.exe")
        assert window.apps_problem_label.cget("text") == APPS_HELP
        assert window.apps_problem_label.cget("text_color") == tokens.FAINT
        assert window.form_save_button.cget("state") == "normal"

        assert editor_helpers.save_form(window, controller) == ""
        assert written(path)["commands"][0]["apps"] == ["Wow.exe"]
        loaded, errors = settings.load(path)
        assert errors == [], errors              # the file is valid after the save
        assert loaded.commands[0].apps == ("Wow.exe",)
        # an apps-only change restarts the listener, exactly one run at a time
        assert len(starts) == 2, "the apps change did not restart the listener"
        assert starts[1].commands[0].apps == ("Wow.exe",)
        assert len(app_helpers.listener_threads()) == 1
    finally:
        app_helpers.close_controller(controller)


# ---- the running-app picker ------------------------------------------------

def test_the_running_app_picker_appends_and_deduplicates(tmp_path, model, windows):
    """Pick appends to the field; a second pick never duplicates (case-insensitive)."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = build_with_picker(
        windows, controller, lambda: ["Discord.exe", "Wow.exe"])
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        require_apps_form(window)
        assert window.apps_var.get() == ""

        window.pick_app_clicked()
        assert window.app_picker_frame.grid_info() != {}
        assert [button.cget("text") for button in window.app_picker_buttons] == [
            "Discord.exe", "Wow.exe"]
        assert window.app_picker_notice_label.cget("text") == ""

        next(button for button in window.app_picker_buttons
             if button.cget("text") == "Wow.exe").invoke()
        assert window.apps_var.get() == "Wow.exe"
        assert window.app_picker_frame.grid_info() == {}    # closes on a pick

        # picking the same app again changes nothing
        window.pick_app_clicked()
        next(button for button in window.app_picker_buttons
             if button.cget("text") == "Wow.exe").invoke()
        assert window.apps_var.get() == "Wow.exe"

        # a case-insensitive duplicate of what is already in the field skips
        window.apps_var.set("discord.exe")
        window.pick_app_clicked()
        next(button for button in window.app_picker_buttons
             if button.cget("text") == "Discord.exe").invoke()
        assert window.apps_var.get() == "discord.exe"

        # a second, different app joins the list, comma-separated
        window.pick_app_clicked()
        next(button for button in window.app_picker_buttons
             if button.cget("text") == "Wow.exe").invoke()
        assert window.apps_var.get() == "discord.exe, Wow.exe"
        assert window.app_picker_notice_label.cget("text") == ""
    finally:
        app_helpers.close_controller(controller)


def test_an_empty_running_app_list_shows_a_notice_and_never_raises(tmp_path, model,
                                                                  windows):
    """No running apps (or a broken probe): a muted notice, never a crash."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = build_with_picker(windows, controller, lambda: [])
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        window.add_command_clicked()
        require_apps_form(window)

        window.pick_app_clicked()                  # must not raise
        assert window.app_picker_frame.grid_info() == {}
        assert window.app_picker_buttons == []
        assert window.app_picker_notice_label.cget("text") == \
            "No running apps found"

        # a seam that raises is treated the same way as an empty list
        def broken_probe():
            raise OSError("window station gone")

        window._list_running_apps = broken_probe
        window.pick_app_clicked()
        assert window.app_picker_frame.grid_info() == {}
        assert window.app_picker_notice_label.cget("text") == \
            "No running apps found"

        # reopening the form clears the notice
        window.form_cancel_clicked()
        window.add_command_clicked()
        require_apps_form(window)
        assert window.app_picker_notice_label.cget("text") == ""
        assert window.app_picker_frame.grid_info() == {}
    finally:
        app_helpers.close_controller(controller)


# ---- the recorder arms: the field cannot take a key ------------------------

def test_the_apps_field_disables_while_the_recorder_is_armed(tmp_path, model,
                                                             windows):
    """While the hotkey recorder is armed, the apps entry and picker are disabled."""
    path = app_helpers.write_settings(tmp_path / "settings.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        window.add_command_clicked()
        require_apps_form(window)
        assert window.apps_entry.cget("state") == "normal"
        assert window.pick_app_button.cget("state") == "normal"

        window.start_recording()
        assert window.recording is True
        assert window.apps_entry.cget("state") == "disabled"
        assert window.pick_app_button.cget("state") == "disabled"

        window._stop_recording()
        assert window.apps_entry.cget("state") == "normal"
        assert window.pick_app_button.cget("state") == "normal"
    finally:
        app_helpers.close_controller(controller)
