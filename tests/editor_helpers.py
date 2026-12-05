"""Test-only helpers for the Commands tab (v1-01a).

A test file is copied onto the pre-fix tree as it is, so nothing here may import
a module or a name this item adds at module level: a tree without the editor must
fail as an assertion ("the commands editor is not built yet"), never as a load
error (L18). `app_helpers` and `pytest` both pre-date the item.

The helpers drive the REAL widgets: `StringVar.set` / `DoubleVar.set` are the
same writes a keystroke and a slider drag make (CTkEntry traces its variable,
ctk_entry.py:75-76; CTkSlider writes its variable, ctk_slider.py:340), so the
live validation really runs.
"""

import ast
import inspect

import pytest

import app_helpers

# Every attribute a test of the editor may touch; a pre-fix window has none.
EDITOR_API = (
    "show_commands_tab", "check_model", "editor_rows", "form_open",
    "apply_running", "apply_message", "editing_index", "pending_delete",
    "add_command_clicked", "edit_command_clicked", "delete_command_clicked",
    "confirm_delete_clicked", "cancel_delete_clicked",
    "form_save_clicked", "form_cancel_clicked",
    "phrase_var", "hotkey_var", "confidence_var", "cooldown_var",
    "add_button", "delete_reason_label", "editor_notice_label",
    "editor_list", "form_frame",
)

# These only exist while the editor card is open (the form is built with it).
FORM_API = (
    "phrase_problem_label", "hotkey_problem_label",
    "confidence_problem_label", "cooldown_problem_label",
    "form_save_button", "form_cancel_button", "form_title",
)

# The v2-03 recorder state: present once the window is built.
EDITOR_V2_API = ("start_recording", "recording", "hotkey_mode",
                 "step_cooldown", "type_instead_clicked",
                 "record_instead_clicked", "clear_hotkey_clicked")

# The v2-03 editor card widgets: they exist only while the card is open.
FORM_V2_API = (
    "recorder_field", "recorder_body", "recorder_placeholder",
    "recorder_hint_label", "recorder_clear_button", "type_instead_button",
    "hotkey_entry", "confidence_slider", "confidence_value_label",
    "confidence_pct_var", "confidence_notice_label", "cooldown_minus_button",
    "cooldown_plus_button",
)

# The v2-03 card entries: every row dict carries these keys.
CARD_KEYS = ("card", "phrase", "keys", "confidence", "cooldown", "warn",
             "confirm")


def require_editor(window):
    """The window with a working Commands editor, or a plain assertion."""
    for name in EDITOR_API:
        if not hasattr(window, name):
            pytest.fail("the commands editor is not built yet", pytrace=False)
    return window


def require_form(window):
    """The open editor card with every field line, or a plain assertion."""
    require_recorder(window)
    for name in FORM_API + FORM_V2_API:
        if not hasattr(window, name):
            pytest.fail("the command form is not built yet", pytrace=False)
    return window


def require_cards(window):
    """The v2-03 command cards (quoted phrase, keycaps, meta), or an assertion."""
    require_editor(window)
    if not window.editor_rows:
        pytest.fail("the command cards are not built yet", pytrace=False)
    for key in CARD_KEYS:
        if key not in window.editor_rows[0]:
            pytest.fail("the command cards are not built yet", pytrace=False)
    return window


def require_recorder(window):
    """The window with the v2-03 editor card, or a plain assertion (L18)."""
    require_editor(window)
    for name in EDITOR_V2_API:
        if not hasattr(window, name):
            pytest.fail("the commands recorder is not built yet", pytrace=False)
    return window


def open_commands(window):
    """Select the Commands tab, as the user's click does."""
    require_editor(window)
    window.show_commands_tab()
    return window


def fill_form(window, phrase, hotkey, confidence, cooldown):
    """Put all four values into the open form, one live-validating write each."""
    window.phrase_var.set(phrase)
    window.hotkey_var.set(hotkey)
    window.confidence_var.set(confidence)
    window.cooldown_var.set(cooldown)
    return window


def add_command(window, phrase, hotkey, confidence=0.9, cooldown="3"):
    """Click Add command and fill the form; returns the window."""
    window.add_command_clicked()
    assert window.form_open, "the Add command button opened no form"
    return fill_form(window, phrase, hotkey, confidence, cooldown)


def edit_command(window, index, phrase, hotkey, confidence, cooldown):
    """Click a row's Edit and put new values into the form."""
    window.edit_command_clicked(index)
    assert window.form_open, "the Edit button opened no form"
    return fill_form(window, phrase, hotkey, confidence, cooldown)


def save_form(window, controller, timeout=30.0):
    """Click Save, then drain the main thread until the apply reported back."""
    assert window.form_save_button.cget("state") == "normal", (
        "Save is disabled: " + " | ".join(
            label.cget("text") for label in (
                window.phrase_problem_label, window.hotkey_problem_label,
                window.confidence_problem_label,
                window.cooldown_problem_label)))
    window.form_save_clicked()
    assert window.apply_running is True, "Save started no apply"
    wait_for_apply(window, controller, timeout=timeout)
    return window.apply_message or ""


def wait_for_apply(window, controller, timeout=30.0):
    """Drain until APPLY_THREAD's result arrived and the main thread painted it."""
    def finished():
        window.drain()
        return window.apply_running is False

    assert app_helpers.wait_until(finished, timeout=timeout, step=0.02), (
        f"the apply never finished; requests {list(window.requests.queue)}, "
        f"controller errors {controller.errors}, listening {controller.listening}")
    return window


def wait_for_model(controller, timeout=20.0):
    """Wait until the model load finished, then one main-thread re-check."""
    return app_helpers.wait_until(
        lambda: controller.model is not None or controller.model_error is not None,
        timeout=timeout)


def row_texts(window):
    """One string per card: the quoted phrase, its keycaps and its meta line."""
    widgets = app_helpers.tray_module("widgets")
    texts = []
    for row in window.editor_rows:
        texts.append(" ".join([
            row["phrase"].cget("text"),
            " + ".join(widgets.keycap_texts(row["keys"])),
            row["confidence"].cget("text"),
            row["cooldown"].cget("text")]))
    return texts


def states(window):
    """Every row's (edit, delete) button state; None while a card asks Delete."""
    return [((row["edit"].cget("state") if "edit" in row else None),
             (row["delete"].cget("state") if "delete" in row else None))
            for row in window.editor_rows]


def unguarded_root_calls():
    """window.py's functions that touch self.root without the thread guard (L22).

    A method that calls `self.root.anything` must first call
    `_assert_main_thread()`; the runtime guard cannot cover a call that never
    happens off the main thread, so the call sites are checked statically too.
    """
    window_module = app_helpers.tray_module("window")
    source = inspect.getsource(window_module)
    tree = ast.parse(source)
    missing = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        touches_root = False
        guarded = False
        for child in ast.walk(node):
            if (isinstance(child, ast.Attribute) and child.attr == "root"
                    and isinstance(child.value, ast.Name)
                    and child.value.id == "self"):
                touches_root = True
            if (isinstance(child, ast.Call)
                    and isinstance(child.func, ast.Attribute)
                    and child.func.attr == "_assert_main_thread"):
                guarded = True
        if touches_root and not guarded:
            missing.append(node.name)
    return missing
