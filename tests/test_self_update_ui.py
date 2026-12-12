"""The UPDATES card and the Activity update banner (v3-26, I59).

Real CustomTkinter on ONE module-scoped `StatusWindow` built on `shared_root`
(L68), the real AppController with the updater's seams injected (L67): the
checker, downloader, launcher and install check never reach GitHub or start the
user's setup. The downloader writes only under a tmp folder.

`CTkProgressBar.set()`/`get()` are installed CustomTkinter 6.0.0
(%APPDATA%\\Python\\Python312\\site-packages\\customtkinter\\windows\\widgets\\
ctk_progressbar.py:232-262); the bar is hidden with `grid_remove()` and shown
again with `grid()` (L64).
"""

import threading
import time

import pytest

import app_helpers
import version

ONE_COMMAND = [{"phrase": "discord clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
CARD_TITLES = ["MICROPHONE", "GENERAL", "BACKUP", "UPDATES", "ABOUT"]


def updater_module():
    return app_helpers.tray_module("updater")


def open_settings_tab(window):
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    return window


def wait_update(window, predicate, timeout=5.0):
    """Wait for the controller's update state, then paint it once."""
    found = app_helpers.wait_until(
        lambda: predicate(window.controller.snapshot()["update"]), timeout)
    window.drain()
    return found


@pytest.fixture(scope="module")
def updates(shared_root, model, tmp_path_factory):
    """ONE window for the module: injected updater seams, no real network."""
    update = updater_module()
    state = {
        "installed": True,
        "mode": "available",
        "latest": "v9.9.9",
        "halfway": threading.Event(),
        "release": threading.Event(),
        "launched": threading.Event(),
        "exited": threading.Event(),
        "calls": [],
    }
    folder = tmp_path_factory.mktemp("vcv-update-ui")

    def checker(current):
        latest = state["latest"]
        return update.UpdateInfo(
            current_version=current, latest_version=latest,
            update_available=state["mode"] != "up_to_date",
            download_url="https://example.invalid/setup.exe",
            sha256=None,
            release_url="https://github.com/x/y/releases/" + latest)

    def downloader(url, expected_sha256=None, on_progress=None,
                   cancel_event=None):
        assert url.startswith("https://")
        on_progress(1, 2)
        state["halfway"].set()
        assert state["release"].wait(5.0), "the test never released the download"
        path = folder / "vcv-update-test-setup.exe"
        path.write_bytes(b"setup")
        return str(path)

    def launcher(setup_path, teardown=None, exit_fn=None):
        assert exit_fn is None or callable(exit_fn)
        state["calls"].append(("launch", setup_path))
        state["launched"].set()
        if teardown is not None:
            teardown()

    path = app_helpers.write_settings(folder / "settings.json",
                                      commands=ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    controller._update_checker = checker
    controller._update_downloader = downloader
    controller._update_launcher = launcher
    controller._is_installed = lambda: state["installed"]
    window = app_helpers.make_window(controller, root=shared_root,
                                     on_exit=state["exited"].set)
    open_settings_tab(window)
    try:
        yield window, controller, state, folder
    finally:
        app_helpers.discard_window(window, shared_root)
        app_helpers.close_controller(controller)


# ---- the Settings card ----------------------------------------------------

def test_the_updates_card_sits_between_backup_and_about(updates):
    window, _controller, state, _folder = updates
    state["mode"] = "up_to_date"
    state["installed"] = True
    assert [label.cget("text") for label in window.settings_titles] == \
        CARD_TITLES
    for name in ("update_status_label", "update_progress_bar",
                 "check_updates_button", "install_update_button"):
        assert getattr(window, name) is not None, name
    # v3-33 (F14): the version is drawn ONCE, in About; the Updates card names
    # the state (and, once a check finished, when).
    assert not hasattr(window, "update_version_label"), (
        "the Updates card still draws its own version")
    window.drain()
    assert window.update_status_label.cget("text").startswith(
        app_helpers.tray_module("window").UPDATE_LATEST)
    assert version.VERSION not in window.update_status_label.cget("text")


def test_check_for_updates_reports_up_to_date(updates):
    window, _controller, state, _folder = updates
    state["mode"] = "up_to_date"
    state["installed"] = True
    window.check_updates_clicked()
    assert wait_update(window, lambda u: u["status"] == "up_to_date")
    # a finished check stamps its own time on the one line
    assert window.update_status_label.cget("text").startswith(
        app_helpers.tray_module("window").UPDATE_LATEST)
    assert "checked " in window.update_status_label.cget("text")
    assert window.install_update_button.winfo_manager() != "grid"
    assert window.banner_texts == []


def test_a_source_copy_shows_the_note_and_no_update_button(updates):
    window, _controller, state, _folder = updates
    state["mode"] = "available"
    state["installed"] = False
    window.check_updates_clicked()
    assert wait_update(window, lambda u: u["status"] == "available")
    assert window.update_status_label.cget("text") == \
        "Update available: v9.9.9"
    assert window.update_note_label.winfo_manager() == "grid"
    assert "source" in window.update_note_label.cget("text")
    assert window.install_update_button.winfo_manager() != "grid"
    assert "Update available: v9.9.9" in window.banner_texts
    state["installed"] = True


def test_dismiss_hides_the_banner_and_a_manual_check_clears_it(updates):
    window, _controller, state, _folder = updates
    state["mode"] = "available"
    state["installed"] = True
    window.check_updates_clicked()
    assert wait_update(window, lambda u: u["status"] == "available")
    assert "Update available: v9.9.9" in window.banner_texts

    window.dismiss_update_clicked()
    assert window.banner_texts == []

    # A manual check clears the dismissal, so the banner comes back.
    window.check_updates_clicked()
    assert wait_update(window, lambda u: u["status"] == "available")
    assert "Update available: v9.9.9" in window.banner_texts


def test_V326_REG_the_updates_card_and_banner_drive_a_clean_install(updates):
    """REGRESSION: V326_REG -- Settings and Activity show the available update,
    the download progress renders, and Update tears the app down cleanly.

    Both pre-fix observables already exist and fail on the old tree:
    `window.settings_titles` has no UPDATES card and `window.banner_texts` is
    empty while the controller reports "available".
    """
    window, controller, state, folder = updates
    state["mode"] = "available"
    state["installed"] = True
    state["latest"] = "v9.9.9"
    state["halfway"].clear()
    state["release"].clear()
    state["launched"].clear()
    state["calls"].clear()
    state["exited"].clear()

    # The card order is the pre-fix-failing observable (no handler yet in a
    # before-tree, so drive the controller's OWN check there).
    assert [label.cget("text") for label in window.settings_titles] == \
        CARD_TITLES
    if hasattr(window, "check_updates_clicked"):
        window.check_updates_clicked()
    else:                                   # pragma: no cover - pre-fix tree
        controller.check_for_update(silent=False)
    assert wait_update(window, lambda u: u["status"] == "available")
    assert window.update_status_label.cget("text") == \
        "Update available: v9.9.9"
    assert "Update available: v9.9.9" in window.banner_texts
    assert window.install_update_button.winfo_manager() == "grid"
    assert window.install_update_button.cget("text") == "Update to v9.9.9"

    # Dismiss hides the Activity banner for this latest version.
    window.dismiss_update_clicked()
    assert window.banner_texts == []
    window.check_updates_clicked()
    assert wait_update(window, lambda u: u["status"] == "available")
    assert "Update available: v9.9.9" in window.banner_texts

    # Update starts the injected downloader; 50 % must render live.
    window.install_update_clicked()
    assert state["halfway"].wait(5.0), "the downloader never started"
    window.drain()
    assert window.update_status_label.cget("text") == \
        "Downloading v9.9.9\u2026 50%"
    assert window.update_progress_bar.winfo_manager() == "grid"
    assert abs(window.update_progress_bar.get() - 0.5) < 1e-6

    state["release"].set()
    assert app_helpers.wait_until(
        lambda: controller.snapshot()["update"]["status"] == "installing")
    window.drain()
    assert window.update_status_label.cget("text") == "Installing update\u2026"

    # The launcher calls the injected teardown; draining runs the app's exit.
    assert state["launched"].wait(5.0), "the fake launcher never ran"
    for _ in range(500):
        window.drain()          # also consumes the queued exit request
        if state["exited"].is_set():
            break
        time.sleep(0.01)
    assert state["exited"].is_set(), "the window's exit path never ran"
    assert app_helpers.wait_until(lambda: controller._closed)
    assert state["calls"][0][0] == "launch"
    assert state["calls"][0][1].startswith(str(folder))
    assert window.tk_violations == []
