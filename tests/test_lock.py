"""The single-instance lock: a real Windows named mutex, one per test name.

The app's real name (Local\\VoiceCommands.Listener) is never taken here -- the
user's own listener may be running -- so every test builds a unique name. The
lock is a kernel object, so the second acquire is a real "another instance is
running", not a Python flag.
"""

import pytest

import app_helpers
import discord_clip_voice
import instance_lock


def test_second_acquire_reports_already_running_then_reacquire(unique_lock_name, capsys):
    """First acquire wins, the second reports False, release frees it again."""
    first = instance_lock.InstanceLock(unique_lock_name)
    second = instance_lock.InstanceLock(unique_lock_name)

    assert first.acquire() is True
    assert first.held is True
    assert second.acquire() is False
    assert second.held is False

    first.release()
    assert first.held is False
    assert second.acquire() is True
    second.release()

    assert capsys.readouterr().out == ""


def test_release_is_idempotent(unique_lock_name):
    """Releasing twice is fine; the handle is closed once."""
    lock = instance_lock.InstanceLock(unique_lock_name)
    assert lock.acquire() is True
    lock.release()
    lock.release()
    assert lock.held is False


def test_empty_name_is_rejected():
    """CreateMutexW(None, False, "") succeeds as an unnamed mutex: reject it first."""
    with pytest.raises(ValueError):
        instance_lock.InstanceLock("")


def test_wrapper_exits_0_without_a_listener_when_the_lock_is_held(
        tmp_path, unique_lock_name, capsys):
    """A second start prints "already running" and never touches the settings."""
    holder = instance_lock.InstanceLock(unique_lock_name)
    assert holder.acquire() is True
    path = tmp_path / "VoiceCommands" / "settings.json"
    try:
        code = discord_clip_voice.main(settings_path=path, lock_name=unique_lock_name)
    finally:
        holder.release()

    assert code == 0
    assert "already running" in capsys.readouterr().out
    assert not path.exists(), "the lock must come before settings.load"


def test_tray_main_exits_0_without_a_listener_when_the_lock_is_held(
        tmp_path, unique_lock_name, unique_quit_event_name, capsys):
    """app.main (the tray) takes the same lock first, so no icon, no listener."""
    app = app_helpers.tray_module("app")
    holder = instance_lock.InstanceLock(unique_lock_name)
    assert holder.acquire() is True
    path = tmp_path / "VoiceCommands" / "settings.json"
    try:
        code = app.main(start_listening=True, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name)
    finally:
        holder.release()

    assert code == 0
    assert "already running" in capsys.readouterr().out
    assert not path.exists()


def test_tray_main_releases_the_lock_when_setup_fails(
        unique_lock_name, unique_quit_event_name, monkeypatch):
    """A failure after acquire() still releases the lock (app.main's finally)."""
    app = app_helpers.tray_module("app")

    def boom(*args, **kwargs):
        raise RuntimeError("tray setup failed")

    monkeypatch.setattr(app, "TrayIcon", boom)

    with pytest.raises(RuntimeError, match="tray setup failed"):
        app.main(start_listening=False, lock_name=unique_lock_name,
                 quit_event_name=unique_quit_event_name)

    probe = instance_lock.InstanceLock(unique_lock_name)
    assert probe.acquire() is True, "the lock outlived a failed startup"
    probe.release()
