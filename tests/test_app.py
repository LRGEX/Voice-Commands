"""The app layer's regression: ten fast on/off cycles leave no second listener.

Two listeners alive at once means double hotkeys (two Discord clips), so a pause
must join the running listener before the next resume starts one. The modules
this item adds are imported through tests/app_helpers.py, so on a tree without
them the test fails as an assertion ("not built yet"), never as a load error.
"""

import app_helpers


def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
    """REGRESSION: ITEM04_REG - fast on/off never leaves two listener threads."""
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    try:
        for cycle in range(10):
            assert controller.toggle() is True
            live = app_helpers.listener_threads()
            assert len(live) == 1, f"cycle {cycle}: {len(live)} listener threads"
            assert controller.toggle() is False
            dead = app_helpers.wait_until(
                lambda: app_helpers.listener_threads() == [], timeout=2.0)
            assert dead, f"cycle {cycle}: the listener thread outlived the pause"
            assert controller.listening is False
    finally:
        controller.exit()

    assert app_helpers.listener_threads() == []
    assert app_helpers.dispatcher_threads() == []
