"""v3.6 refine: Undo a saved delete, duplicate a command (v3-36, F30, F39).

F30 the inline confirm ("Delete? Delete / Keep") dropped the command, its
    aliases, its app filter and its thresholds for good: no Undo anywhere
    (`grep -in undo window.py` was empty before this item).
F39 there was no way to make a variant of a command: every field had to be
    typed again from scratch (`_build_command_card`'s entry dict had no
    "duplicate" key, and `ui_icons.NAMES` had no copy glyph).

The item's rules, all pinned below:
1. the toast appears only AFTER the delete's own apply SAVED the file; it says
   `Deleted "<phrase>"` + Undo for `UNDO_MS` (8 s); Undo re-inserts the SAME
   Command at the SAME list position through the SAME apply path; the toast
   goes on its own, on a new delete and on a tab change; a FAILED save arms
   nothing (no stale Undo for a later, unrelated apply to pop up).
2. Duplicate opens the NEW-command editor prefilled with every field EXCEPT
   the phrase and the aliases (both empty), so the form's own validation forces
   a unique phrase; Cancel writes nothing, Save appends at the end.
3. neither runs while the recorder is armed or an editor is open; a broken
   settings file disables Duplicate like it disables Edit/Delete.

Level B: the REAL StatusWindow on the ONE session root tests/conftest.py
shares (`shared_root`, v3-18: a new module never creates a Tcl interpreter), a
REAL AppController with the injected Vosk model and the injected listener seams
of tests/app_helpers.py, so no microphone, no real key, no network. The
"phrase is focused" rule is only measurable on a MAPPED toplevel (measured:
`focus_get()` is None on a withdrawn root), so the module maps that shared root
as a 1x1 `overrideredirect` window far off-screen for the ONE assertion that
needs it and puts it back (tests/test_v36_editor_keyboard.py:60-78 does the
same). It never CALLS a root constructor, so it needs no `MAPPED_ROOT_MODULES`
entry (tests/test_suite_hygiene.py).

Everything this item ADDS is reached through `getattr` / `require(...)` here or
`app_helpers.tray_module`, which turns a missing module or attribute into a
PLAIN assertion failure, so the pre-fix tree fails as an assertion, never as a
load error (L18).
"""

import dataclasses
import json
from contextlib import contextmanager

import pytest

import app_helpers
import editor_helpers
import settings as settings_module
import ui_theme

FIRST = "discord clip that"          # the suite's ONE_COMMAND phrase
SECOND = "the weather is nice today"
THIRD = "listen now"
COPY_PHRASE = "clip the kitchen"     # known words: the form's Save accepts it
COMMANDS = [
    {"phrase": FIRST, "hotkey": "alt+c", "min_confidence": 0.9,
     "cooldown_sec": 3, "apps": ["Wow.exe"], "aliases": ["clip that"],
     "action_type": "hotkey", "action_value": "", "action_args": "",
     "enabled": True, "refire_on_silence": True, "silence_delay_sec": 3.0},
    {"phrase": SECOND, "hotkey": "ctrl+f1", "min_confidence": 0.8,
     "cooldown_sec": 5, "apps": ["Discord.exe"], "aliases": [],
     "action_type": "hotkey", "action_value": "", "action_args": "",
     "enabled": True, "refire_on_silence": False, "silence_delay_sec": 2.0},
    {"phrase": THIRD, "hotkey": "ctrl+f2", "min_confidence": 0.9,
     "cooldown_sec": 3},
]


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


def require(window, name):
    """A window attribute this item adds, or a plain assertion (L18)."""
    value = getattr(window, name, None)
    if value is None:
        pytest.fail(f"the window's {name} is not built yet", pytrace=False)
    return value


def constant(module, name):
    """A module constant this item adds, or a plain assertion (L18)."""
    value = getattr(module, name, None)
    if value is None:
        pytest.fail(f"{module.__name__}.{name} is not built yet",
                    pytrace=False)
    return value


def saved(path):
    """The settings.json on disk, as its raw dict."""
    return json.loads(path.read_text(encoding="utf-8"))


def phrases(path):
    return [entry["phrase"] for entry in saved(path)["commands"]]


def toast_shown(window):
    return window.undo_toast.winfo_manager() == "grid"


@contextmanager
def mapped(root):
    """Map the shared root off-screen for a real Tk focus assertion.

    Restores everything it changed (geometry through `wm_geometry`, L56), so
    the withdrawn root the other modules expect comes back.
    """
    saved_state = (root.wm_geometry(), root.overrideredirect(),
                   root.attributes("-alpha"))
    root.overrideredirect(True)
    root.geometry("1x1+32000+32000")
    root.deiconify()
    root.update()
    root.focus_force()
    root.update()
    try:
        yield root
    finally:
        try:
            root.withdraw()
        finally:
            root.overrideredirect(saved_state[1])
            root.wm_geometry(saved_state[0])
            root.attributes("-alpha", saved_state[2])


def test_V336_UNDO_REG_delete_undo_and_duplicate(tmp_path, model, windows):
    """REGRESSION: V336_UNDO_REG - a saved delete is undoable, a card duplicates.

    Pre-fix: a confirmed delete writes settings.json and keeps NOTHING (no
    toast, no retained Command: the phrase is unrecoverable), the card's entry
    dict has no "duplicate" key and `ui_icons` has no copy icon.
    """
    window_module = app_helpers.tray_module("window")
    icons = app_helpers.tray_module("ui_icons")
    widgets = app_helpers.tray_module("widgets")
    assert constant(window_module, "UNDO_MS") == 8000
    assert constant(window_module, "UNDO_BUTTON") == "Undo"
    assert constant(window_module, "DUPLICATE_BUTTON") == "Duplicate"
    template = constant(window_module, "UNDO_DELETED")
    assert template.format(phrase="clip it") == "Deleted \u201cclip it\u201d"
    # F39: the icon is DRAWN (no glyph: L75), the mockup's copy sheet.
    assert "copy" in getattr(icons, "NAMES", ())
    icon = icons.line_icon("copy", 16, ui_theme.MUTED[1])
    assert icon.size == (16, 16)
    assert icon.getchannel("A").getextrema()[1] > 0

    path = app_helpers.write_settings(tmp_path / "settings.json", COMMANDS)
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert [row["command"].phrase for row in window.editor_rows] == \
            [FIRST, SECOND, THIRD]
        original = json.loads(json.dumps(
            [dataclasses.asdict(row["command"]) for row in window.editor_rows]))
        toast = require(window, "undo_toast")
        label = require(window, "undo_label")
        button = require(window, "undo_button")
        assert toast.winfo_manager() == "", "the empty toast reserves a row"
        assert button.cget("text") == "Undo"

        # ---- F39: every card carries a drawn Duplicate, in the design order
        for row in window.editor_rows:
            duplicate = row.get("duplicate")
            assert duplicate is not None, "the card has no Duplicate action"
            assert duplicate.cget("text") == "Duplicate"
            assert duplicate.cget("image") is not None, "Duplicate has no icon"
            assert duplicate.cget("compound") == "left"
            assert duplicate.cget("state") == "normal"
        # v3-37 (F8): "Test voice" + "Run action" now lead the row, so the three
        # admin actions follow them in the same left-to-right design order.
        columns = [int(window.editor_rows[0][name].grid_info()["column"])
                   for name in ("edit", "duplicate", "delete")]
        assert columns == [2, 3, 4], columns
        leading = [int(window.editor_rows[0][name].grid_info()["column"])
                   for name in ("voice_test_button", "test_button")]
        assert leading == [0, 1], leading

        # ---- F30: the confirm's own apply SAVES first, then the toast shows
        window.delete_command_clicked(1)
        assert window.pending_delete == 1
        window.confirm_delete_clicked()
        assert window.apply_running is True, "the delete started no apply"
        assert toast.winfo_manager() == "", (
            "the toast showed before the file was saved")
        editor_helpers.wait_for_apply(window, controller)
        assert window.apply_message == ""
        assert phrases(path) == [FIRST, THIRD]
        assert toast.winfo_manager() == "grid", "the saved delete showed no Undo"
        assert label.cget("text") == f"Deleted \u201c{SECOND}\u201d"
        assert widgets.focus_target(button).cget("takefocus") == 1, (
            "the Undo button is not Tab-reachable (v3-34 ring)")

        # ---- Undo puts the SAME Command back at the SAME position
        button.invoke()
        assert window.apply_running is True, "Undo started no apply"
        assert toast.winfo_manager() == "", (
            "the toast survived the undo it performed")
        editor_helpers.wait_for_apply(window, controller)
        assert saved(path)["commands"] == original
        assert phrases(path) == [FIRST, SECOND, THIRD]
        assert getattr(window, "_undo", "missing") is None
        assert app_helpers.listener_threads() == []

        # ---- the 8 s window really closes by itself (timer shortened)
        monkeypatch = pytest.MonkeyPatch()
        try:
            monkeypatch.setattr(window_module, "UNDO_MS", 60, raising=False)
            window.delete_command_clicked(2)
            window.confirm_delete_clicked()
            editor_helpers.wait_for_apply(window, controller)
            assert phrases(path) == [FIRST, SECOND]
            assert toast.winfo_manager() == "grid"

            def expired():
                window.root.update()
                window.drain()
                return toast.winfo_manager() == ""

            assert app_helpers.wait_until(expired, timeout=5.0), (
                "the toast never expired")
            assert label.cget("text") == ""
            before = saved(path)
            window.undo_clicked()
            assert window.apply_running is False, "an expired Undo wrote again"
            assert saved(path) == before
        finally:
            monkeypatch.undo()

        # ---- a FAILED save arms nothing, so no stale Undo pops up later
        real_save = settings_module.save
        broken = {"on": True}

        def maybe_failing(*args, **kwargs):
            if broken["on"]:
                raise OSError("the disk is full")
            return real_save(*args, **kwargs)

        monkeypatch = pytest.MonkeyPatch()
        try:
            monkeypatch.setattr(settings_module, "save", maybe_failing)
            window.delete_command_clicked(1)
            window.confirm_delete_clicked()
            editor_helpers.wait_for_apply(window, controller)
            assert window.apply_message != "", "a failed save reported nothing"
            assert toast.winfo_manager() == "", (
                "a failed delete armed a toast for a command still in the file")
            assert getattr(window, "_undo", "missing") is None
            assert phrases(path) == [FIRST, SECOND]
            broken["on"] = False
        finally:
            monkeypatch.undo()

        # ---- a tab change ends it too
        window.delete_command_clicked(1)
        window.confirm_delete_clicked()
        editor_helpers.wait_for_apply(window, controller)
        assert phrases(path) == [FIRST]
        assert toast.winfo_manager() == "grid"
        window.show_commands_tab()
        assert toast.winfo_manager() == "", "a tab change kept the Undo"
        assert getattr(window, "_undo", "missing") is None
        before = saved(path)
        window.undo_clicked()
        assert window.apply_running is False
        assert saved(path) == before

        # ---- F39: Duplicate prefills every field but the phrase and aliases
        source = window.controller.editor_state()["commands"][0]
        with mapped(window.root):
            window.editor_rows[0]["duplicate"].invoke()
            assert window.form_open is True, "Duplicate opened no editor"
            assert window.root.focus_get() is widgets.focus_target(
                window.phrase_entry), "the empty phrase does not take the focus"
        assert window.editing_index is None, "the copy would REPLACE the source"
        assert window.form_title.cget("text") == "New command"
        assert window.phrase_var.get() == ""
        assert window.aliases_var.get() == ""
        assert window.hotkey_var.get() == source.hotkey
        assert window.confidence_var.get() == pytest.approx(
            min(1.0, max(0.5, source.min_confidence)))
        assert window.cooldown_var.get() == f"{source.cooldown_sec:g}"
        assert window.apps_var.get() == ", ".join(source.apps)
        assert window.refire_on_silence_var.get() == source.refire_on_silence
        assert window.silence_delay_var.get() == \
            f"{source.silence_delay_sec:g}"
        assert window.action_type_var.get() == "Hotkey"
        assert window.action_value_var.get() == source.action_value
        assert window.action_args_var.get() == source.action_args
        # the form's OWN validation still forces a unique phrase
        assert window.form_save_button.cget("state") == "disabled"
        window.phrase_var.set(source.phrase)
        assert window.form_save_button.cget("state") == "disabled", (
            "the same phrase was accepted twice")
        window.phrase_var.set(COPY_PHRASE)
        assert window.form_save_button.cget("state") == "normal"
        # Cancel writes nothing at all
        before = saved(path)
        window.form_cancel_button.invoke()
        assert window.form_open is False
        assert saved(path) == before

        # ---- Save appends the copy at the END (never replaces the source)
        window.duplicate_command_clicked(0)
        window.phrase_var.set(COPY_PHRASE)
        editor_helpers.save_form(window, controller)
        assert window.apply_message == ""
        assert phrases(path) == [FIRST, COPY_PHRASE]
        copy_row = window.editor_rows[-1]["command"]
        assert copy_row.min_confidence == source.min_confidence
        assert copy_row.apps == source.apps
        assert copy_row.aliases == ()

        # ---- rule 3: an open editor keeps both actions out
        window.add_command_clicked()
        assert window.form_open is True
        window.duplicate_command_clicked(0)
        assert window.form_title.cget("text") == "New command"
        assert window.phrase_var.get() == "", "Duplicate refilled an open form"
        # the defensive guard the Architect kept: an undo armed by hand while
        # the editor is open must not write over the draft.
        window._undo = (0, window.controller.editor_state()["commands"][0])
        window._paint_undo_toast()
        before = saved(path)
        window.undo_clicked()
        assert window.apply_running is False
        assert saved(path) == before
        assert window._undo is not None, "the guard consumed the pending undo"
        window.form_cancel_clicked()
        window._disarm_undo()
        assert toast.winfo_manager() == ""
    finally:
        app_helpers.close_controller(controller)


def test_a_broken_settings_file_disables_duplicate(tmp_path, model, windows):
    """F39 + rule 3: broken cards disable Duplicate exactly like Edit/Delete."""
    folder = tmp_path / "broken"
    folder.mkdir()
    path = folder / "settings.json"
    # v3-38 (I67): the first command is valid (one card survives); the second
    # collides, so the file keeps an error and every card stays disabled.
    path.write_text(json.dumps({"commands": [
        {"phrase": FIRST, "hotkey": "alt+c",
         "min_confidence": 0.9, "cooldown_sec": 3},
        {"phrase": FIRST, "hotkey": "ctrl+f1",
         "min_confidence": 0.9, "cooldown_sec": 3},     # a phrase collision
    ]}), encoding="utf-8")
    controller = app_helpers.make_controller(path, model)
    window = windows(controller)
    try:
        editor_helpers.open_commands(window)
        editor_helpers.require_cards(window)
        assert window.controller.editor_state()["errors"]
        row = window.editor_rows[0]
        assert row["duplicate"].cget("state") == "disabled"
        assert row["edit"].cget("state") == "disabled"
        before = path.read_text(encoding="utf-8")
        row["duplicate"].invoke()
        assert window.form_open is False, "a broken file opened the editor"
        assert path.read_text(encoding="utf-8") == before
    finally:
        app_helpers.close_controller(controller)
