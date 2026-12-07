"""The global pause/resume hotkey core (v3-12): parsing, the Win32 thread and
the controller's lifecycle.

Everything real runs through its seam: `parse_pause_hotkey` is the REAL parser,
`GlobalHotkey` is driven through an allow-list fake backend and the controllers
are built with an injected `hotkey_factory`, so the suite NEVER reaches the real
RegisterHotKey on the user's desktop (lessons F117/L42; the autouse guard in
tests/conftest.py fails any test that tries).

`global_hotkey` is imported behind a guard: the runner copies this file onto the
pre-fix commit, where that module does not exist yet, and a module-level import
there would turn the REGRESSION's assertion failure into an import failure.
"""

import dataclasses
import json
import queue
import threading

import pytest

import app_helpers
import listener
import settings

try:
    import global_hotkey
except Exception:                      # noqa: BLE001 - a tree without the module
    global_hotkey = None


def require_hotkey_module():
    """The new module, or a plain assertion (never an import failure)."""
    assert global_hotkey is not None, "global_hotkey.py is not built yet"
    return global_hotkey


class FakeHotkey:
    """The controller's hotkey_factory seam: records instead of registering."""

    def __init__(self, hotkey, on_trigger, start_ok=True):
        self.hotkey = hotkey
        self.on_trigger = on_trigger
        self.start_ok = start_ok
        self.start_calls = 0
        self.stop_calls = 0
        self.registered = False

    def start(self):
        self.start_calls += 1
        self.registered = self.start_ok
        if self.start_ok:
            return True, None
        return False, (f"could not register pause hotkey {self.hotkey!r} "
                       "(it may be in use by another program)")

    def stop(self):
        self.stop_calls += 1
        self.registered = False

    def fire(self):
        """Deliver the trigger exactly as GlobalHotkey's loop would."""
        self.on_trigger()


class FakeBackend:
    """The allow-list backend for GlobalHotkey: the same five methods,
    no OS call anywhere (a test never touches the real RegisterHotKey)."""

    def __init__(self, register_ok=True):
        self.register_ok = register_ok
        self.register_calls = []
        self.unregister_calls = []
        self.quit_calls = []
        self.prepared = 0
        self.messages = queue.Queue()

    def prepare(self):
        self.prepared += 1
        return 4242                        # the stand-in Win32 thread id

    def register(self, hotkey_id, modifiers, vk):
        self.register_calls.append((hotkey_id, modifiers, vk))
        return self.register_ok

    def unregister(self, hotkey_id):
        self.unregister_calls.append(hotkey_id)
        return True

    def post_quit(self, thread_id):
        self.quit_calls.append(thread_id)
        self.messages.put(None)            # what WM_QUIT means to the loop
        return True

    def next_message(self):
        item = self.messages.get()
        if item is None:
            return None
        return item, require_hotkey_module().HOTKEY_ID

    def fire(self):
        """Queue one WM_HOTKEY the way the OS would deliver it."""
        self.messages.put(require_hotkey_module().WM_HOTKEY)


def build_controller(path, model, start_ok=True):
    """(controller, made_hotkeys, listener_starts): the real AppController
    with BOTH seams injected -- no OS hotkey, no microphone, no real key."""
    controller_module = app_helpers.tray_module("controller")
    made = []
    starts = []

    def listener_factory(config, events, stop_event):
        starts.append(config)
        return listener.Listener(
            events=events, stop_event=stop_event,
            send_key=app_helpers.Sender(),
            audio_source=app_helpers.never_ending_audio(), model=model,
            commands=config.commands, mic_device=config.mic_device)

    def hotkey_factory(hotkey, on_trigger):
        # The REAL contract: the controller may only hand over a hotkey the
        # real GlobalHotkey would accept (it parses the same way in __init__).
        require_hotkey_module().parse_pause_hotkey(hotkey)
        item = FakeHotkey(hotkey, on_trigger, start_ok=start_ok)
        made.append(item)
        return item

    controller = controller_module.AppController(
        settings_path=path, listener_factory=listener_factory,
        hotkey_factory=hotkey_factory)
    controller.use_model(model)
    return controller, made, starts


def hotkey_threads():
    module = require_hotkey_module()
    return [thread for thread in threading.enumerate()
            if thread.name == module.HOTKEY_THREAD and thread.is_alive()]


# ---- REGRESSION: the stored hotkey loads, registers, toggles, unregisters --

def test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG(tmp_path, model):
    """REGRESSION: ITEM12_REG - pause_hotkey loads, registers, toggles both
    ways and is unregistered by exit().

    Pre-fix `settings.load` drops the unknown `pause_hotkey` key (settings.py
    builds Settings from a fixed key set), so the first assertion fails there.
    """
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      pause_hotkey="ctrl+alt+p")
    config, errors = settings.load(path)
    assert dataclasses.asdict(config).get("pause_hotkey") == "ctrl+alt+p"

    controller, made, starts = build_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(made) == 1, "the pause hotkey was not registered"
        assert made[0].hotkey == "ctrl+alt+p"
        assert made[0].registered is True
        assert made[0].start_calls == 1
        assert len(starts) == 1
        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"

        # Both directions through the REAL trigger callback, before exit():
        # ON -> OFF, then OFF -> ON (the resume must NOT tear down the
        # registration: the trigger runs on the very thread that owns it).
        made[0].fire()
        assert app_helpers.wait_until(lambda: not controller.listening)
        made[0].fire()
        assert app_helpers.wait_until(lambda: controller.listening)
        assert made[0].stop_calls == 0, "the resume replaced the hotkey"
        assert made[0].registered is True

        app_helpers.close_controller(controller)
        assert made[0].registered is False, "exit() did not unregister"
        assert made[0].stop_calls == 1
        assert controller.snapshot()["pause_hotkey"] == ""
    finally:
        app_helpers.close_controller(controller)


# ---- parse_pause_hotkey -----------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("ctrl+alt+p", (0x0003, 0x50)),          # MOD_CONTROL|MOD_ALT, 'P'
    ("F9", (0x0000, 0x78)),                  # function keys work bare
    ("ctrl+shift+f12", (0x0006, 0x7B)),
    ("alt+space", (0x0001, 0x20)),
    ("pause", (0x0000, 0x13)),               # allowed bare, like F1-F24
    ("scroll lock", (0x0000, 0x91)),         # allowed bare too
    ("win+up", (0x0008, 0x26)),
    ("ctrl+page up", (0x0002, 0x21)),
    ("CTRL+ALT+P", (0x0003, 0x50)),          # case-insensitive
])
def test_parse_pause_hotkey_accepts_the_documented_combos(text, expected):
    module = require_hotkey_module()
    assert module.parse_pause_hotkey(text) == expected


@pytest.mark.parametrize("text", [
    "",                                      # off is "", not a hotkey here
    "   ",                                   # whitespace-only
    "p",                                     # bare letter breaks typing
    "space",                                 # bare space breaks typing
    "ctrl+alt",                              # modifier-only, no main key
    "ctrl+bogus",                            # unknown token
    "ctrl+ctrl+p",                           # duplicate modifier
    "ctrl+p+q",                              # two main keys
    "ctrl+",                                 # an empty part
    "7",                                     # bare digit breaks typing too
    5,                                       # not text
])
def test_parse_pause_hotkey_rejects_the_unusable_combos(text):
    module = require_hotkey_module()
    with pytest.raises(ValueError):
        module.parse_pause_hotkey(text)


def test_a_bare_letter_message_names_the_modifier_rule():
    module = require_hotkey_module()
    with pytest.raises(ValueError, match="needs a modifier"):
        module.parse_pause_hotkey("p")


def test_global_hotkey_parses_its_hotkey_before_any_thread():
    module = require_hotkey_module()
    with pytest.raises(ValueError):
        module.GlobalHotkey("ctrl+bogus", lambda: None, backend=FakeBackend())


# ---- GlobalHotkey lifecycle on the allow-list fake backend ------------------

def test_global_hotkey_registers_with_norepeat_and_stops_cleanly():
    module = require_hotkey_module()
    backend = FakeBackend()
    fired = []
    hotkey = module.GlobalHotkey("ctrl+alt+p", lambda: fired.append(1),
                                 backend=backend)

    ok, error = hotkey.start()
    assert (ok, error) == (True, None)
    assert backend.prepared == 1, "the message queue was never created"
    assert backend.register_calls == [
        (module.HOTKEY_ID,
         module.MOD_CONTROL | module.MOD_ALT | module.MOD_NOREPEAT,
         0x50)]

    backend.fire()
    assert app_helpers.wait_until(lambda: fired == [1])

    hotkey.stop()
    assert backend.quit_calls == [4242]
    assert backend.unregister_calls == [module.HOTKEY_ID]
    hotkey.stop()                           # idempotent: nothing twice
    assert backend.quit_calls == [4242]
    assert backend.unregister_calls == [module.HOTKEY_ID]
    assert hotkey_threads() == []


def test_a_trigger_that_raises_does_not_kill_the_hotkey_loop():
    module = require_hotkey_module()
    backend = FakeBackend()
    calls = []

    def boom():
        calls.append(len(calls) + 1)
        raise RuntimeError("trigger failed")

    hotkey = module.GlobalHotkey("f9", boom, backend=backend)
    ok, error = hotkey.start()
    assert (ok, error) == (True, None)
    try:
        backend.fire()
        backend.fire()
        assert app_helpers.wait_until(lambda: len(calls) == 2)
        assert "trigger failed" in hotkey.trigger_error
    finally:
        hotkey.stop()
    assert backend.unregister_calls == [module.HOTKEY_ID]
    assert hotkey_threads() == []


def test_a_refused_registration_reports_a_clean_error():
    module = require_hotkey_module()
    backend = FakeBackend(register_ok=False)
    hotkey = module.GlobalHotkey("ctrl+alt+p", lambda: None, backend=backend)

    ok, error = hotkey.start()              # never raises, never hangs

    assert ok is False
    assert "could not register pause hotkey" in error
    assert backend.register_calls[0][0] == module.HOTKEY_ID
    hotkey.stop()
    assert hotkey_threads() == []


# ---- the controller's hotkey lifecycle -------------------------------------

def test_changing_only_pause_hotkey_swaps_the_registration(tmp_path, model):
    """A pause_hotkey-only apply swaps the hotkey and restarts NOTHING."""
    path = app_helpers.write_settings(tmp_path / "settings.json")
    controller, made, starts = build_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(starts) == 1
        assert made == [], "off by default: nothing to register"

        same, errors = settings.load(path)
        assert errors == []
        changed = dataclasses.replace(same, pause_hotkey="ctrl+alt+p")
        ok, message = controller.apply_settings(changed)
        assert (ok, message) == (True, None)
        assert len(starts) == 1, "a pause_hotkey-only change restarted the run"
        assert len(made) == 1
        assert made[0].hotkey == "ctrl+alt+p"
        assert made[0].registered is True
        assert json.loads(path.read_text(encoding="utf-8"))[
            "pause_hotkey"] == "ctrl+alt+p"
        assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"

        replaced = dataclasses.replace(same, pause_hotkey="f9")
        ok, message = controller.apply_settings(replaced)
        assert (ok, message) == (True, None)
        assert len(starts) == 1, "a hotkey swap restarted the run"
        assert len(made) == 2
        assert made[0].registered is False, "the old hotkey stayed registered"
        assert made[0].stop_calls == 1
        assert made[1].hotkey == "f9"
        assert made[1].registered is True
        assert controller.snapshot()["pause_hotkey"] == "f9"
    finally:
        app_helpers.close_controller(controller)
    assert made[1].registered is False, "exit() left the hotkey registered"
    assert made[1].stop_calls == 1


def test_clearing_pause_hotkey_unregisters_without_error(tmp_path, model):
    """"" (off) stops the registration, adds no error and restarts nothing."""
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert len(made) == 1
        assert made[0].registered is True

        same, errors = settings.load(path)
        assert errors == []
        ok, message = controller.apply_settings(
            dataclasses.replace(same, pause_hotkey=""))
        assert (ok, message) == (True, None)
        assert len(starts) == 1, "clearing the hotkey restarted the run"
        assert len(made) == 1, "off must not build a new hotkey"
        assert made[0].registered is False
        assert made[0].stop_calls == 1
        assert controller.snapshot()["pause_hotkey"] == ""
        assert not [line for line in controller.snapshot()["errors"]
                    if "pause hotkey" in line]
        assert json.loads(path.read_text(encoding="utf-8"))[
            "pause_hotkey"] == ""
    finally:
        app_helpers.close_controller(controller)


def test_a_refused_registration_is_reported_not_raised(tmp_path, model):
    """The OS refusing the hotkey is an error line; listening keeps working."""
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      pause_hotkey="ctrl+alt+p")
    controller, made, starts = build_controller(path, model, start_ok=False)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert controller.listening is True, "listening must survive it"
        assert controller.snapshot()["pause_hotkey"] == ""
        assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
        errors = controller.snapshot()["errors"]
        assert sum("could not register pause hotkey" in line
                   for line in errors) == 1, errors

        # _start_locked resets self.errors on EVERY start: the active hotkey
        # error must come back exactly once, not vanish and not duplicate.
        assert controller.stop_listener() is True
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        errors = controller.snapshot()["errors"]
        assert sum("could not register pause hotkey" in line
                   for line in errors) == 1, errors
        assert len(made) == 2, "a refused registration is retried on a start"
        assert made[1].registered is False
    finally:
        app_helpers.close_controller(controller)


def test_ensure_settings_ready_registers_the_hotkey_without_a_listener(tmp_path):
    """The gate's settings-load site: the hotkey registers with no listener."""
    path = app_helpers.write_settings(tmp_path / "settings.json",
                                      pause_hotkey="f9")
    controller_module = app_helpers.tray_module("controller")
    made = []

    def hotkey_factory(hotkey, on_trigger):
        require_hotkey_module().parse_pause_hotkey(hotkey)
        item = FakeHotkey(hotkey, on_trigger)
        made.append(item)
        return item

    controller = controller_module.AppController(
        settings_path=path, hotkey_factory=hotkey_factory)
    try:
        assert controller.editor_state()["pause_hotkey"] == ""
        assert controller.snapshot()["pause_hotkey"] == ""
        controller.ensure_settings_ready()
        assert len(made) == 1
        assert made[0].hotkey == "f9"
        assert made[0].registered is True
        assert controller.editor_state()["pause_hotkey"] == "f9"
        assert controller.snapshot()["pause_hotkey"] == "f9"
        controller.ensure_settings_ready()   # loaded once: no second hotkey
        assert len(made) == 1
    finally:
        app_helpers.close_controller(controller)
    assert made[0].registered is False, "exit() left the hotkey registered"


# ---- settings.load / save ---------------------------------------------------

def test_an_old_file_without_pause_hotkey_loads_it_off(tmp_path):
    """A file from before v3-12 has no key: it loads as "" (off), unchanged."""
    path = tmp_path / "settings.json"
    app_helpers.write_settings(path)
    before = path.read_text(encoding="utf-8")

    config, errors = settings.load(path)

    assert errors == []
    assert config.pause_hotkey == ""
    assert path.read_text(encoding="utf-8") == before


@pytest.mark.parametrize("value", [5, None, "ctrl+bogus", "p", "   "])
def test_an_invalid_pause_hotkey_is_off_with_one_error(tmp_path, value):
    """Anything the real parser refuses falls back to "" with ONE error."""
    path = tmp_path / "settings.json"
    app_helpers.write_settings(path, pause_hotkey=value)
    before = path.read_text(encoding="utf-8")

    config, errors = settings.load(path)

    assert config.pause_hotkey == ""
    assert len(errors) == 1, errors
    assert errors[0].startswith("pause_hotkey ")
    assert path.read_text(encoding="utf-8") == before   # never rewritten
