"""The ONE `vcv-model` load is per PATH: a request for another path retargets it.

The controller keeps one model load at a time (`_model_thread`), and a request
for a DIFFERENT path used to get the running load of the first path: the caller
waited for B and then held A (v1-01a edge, v3-29). These tests use a fake
`controller.Model` factory (a distinct object per path, tagged with it) so a
load can be held open by the test and no real Vosk model is built here.
"""

import threading
import types

import app_helpers


class FakeModelFactory:
    """A fake `controller.Model`: one tagged object per path, block/fail per path.

    `blocking` paths wait on the test's Event, so a load can be kept in flight.
    `failure` paths raise that message instead of returning a model. Every call
    is recorded, so a test can count how many loads (and which paths) ran.
    """

    def __init__(self):
        self.calls = []
        self.started = {}
        self.released = {}
        self.blocking = set()
        self.failure = {}
        self._lock = threading.Lock()

    def _event(self, table, path):
        with self._lock:
            return table.setdefault(path, threading.Event())

    def __call__(self, path):
        with self._lock:
            self.calls.append(path)
        self._event(self.started, path).set()
        if path in self.blocking:
            self._event(self.released, path).wait(10.0)
        message = self.failure.get(path)
        if message is not None:
            raise RuntimeError(message)
        return types.SimpleNamespace(tag=path)

    def release(self, path):
        self._event(self.released, path).set()

    def release_all(self):
        for path in list(self.released):
            self.released[path].set()


def make_controller(controller_module, tmp_path, monkeypatch):
    """A real controller whose `Model` is the fake; the caller closes it."""
    fake = FakeModelFactory()
    monkeypatch.setattr(controller_module, "Model", fake)
    controller = controller_module.AppController(
        settings_path=tmp_path / "settings.json")
    return controller, fake


def wait_for_model_outcome(controller):
    """True once a load is over: a model is held or an error is reported."""
    return app_helpers.wait_until(
        lambda: controller.model is not None or controller.model_error is not None,
        timeout=10.0)


def test_a_load_for_another_path_is_never_reused_V329REG(tmp_path, monkeypatch):
    """A request for B while A loads must end with B held, never A (the REGRESSION)."""
    controller_module = app_helpers.tray_module("controller")
    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
    a, b = str(tmp_path / "A"), str(tmp_path / "B")
    fake.blocking.add(a)
    try:
        first = controller._request_model(a)
        assert fake.started[a].wait(5.0), "A's load never began"
        second = controller._request_model(b)
        assert second is first, "a second vcv-model thread was started"
        fake.release(a)
        assert wait_for_model_outcome(controller), "no load outcome"
        assert controller.model.tag == b
        assert controller._model_path == b
        assert fake.calls == [a, b]            # B was really loaded
    finally:
        fake.release_all()
        app_helpers.close_controller(controller)


def test_a_failed_load_for_another_path_is_not_reported_V329REG(tmp_path, monkeypatch):
    """A's failure while B is requested must never become the current error."""
    controller_module = app_helpers.tray_module("controller")
    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
    a, b = str(tmp_path / "A"), str(tmp_path / "B")
    fake.blocking.add(a)
    fake.failure[a] = "A could not be opened"
    try:
        controller._request_model(a)
        assert fake.started[a].wait(5.0), "A's load never began"
        controller._request_model(b)
        fake.release(a)
        assert wait_for_model_outcome(controller), "no load outcome"
        assert controller.model_error is None
        assert controller.model.tag == b
        assert controller._model_path == b
    finally:
        fake.release_all()
        app_helpers.close_controller(controller)


def test_load_model_for_a_new_path_returns_that_path_V329REG(tmp_path, monkeypatch):
    """A blocking `_load_model(B)` must return B's model, not A's in-flight one."""
    controller_module = app_helpers.tray_module("controller")
    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
    a, b = str(tmp_path / "A"), str(tmp_path / "B")
    fake.blocking.add(a)
    returned = {}

    def load():
        returned["model"] = controller._load_model(b)

    try:
        controller._request_model(a)
        assert fake.started[a].wait(5.0), "A's load never began"
        waiter = threading.Thread(target=load, name="vcv-test-load", daemon=True)
        waiter.start()
        fake.release(a)                        # A's result is superseded by B
        waiter.join(10.0)
        assert not waiter.is_alive(), "the B request never returned"
        assert returned["model"].tag == b
        assert controller._model_path == b
    finally:
        fake.release_all()
        app_helpers.close_controller(controller)


def test_the_same_path_in_flight_is_still_shared(tmp_path, monkeypatch):
    """Two requests for the SAME path share the one running load (never two)."""
    controller_module = app_helpers.tray_module("controller")
    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
    a = str(tmp_path / "A")
    fake.blocking.add(a)
    try:
        first = controller._request_model(a)
        second = controller._request_model(a)
        assert second is first
        assert fake.calls == [a]
        fake.release(a)
        first.join(10.0)
        assert controller.model.tag == a
        assert controller._model_path == a
    finally:
        fake.release_all()
        app_helpers.close_controller(controller)


def test_an_injected_model_still_answers_every_path(tmp_path, monkeypatch):
    """`use_model` keeps answering every path with no load (`_ANY_MODEL`)."""
    controller_module = app_helpers.tray_module("controller")
    controller, fake = make_controller(controller_module, tmp_path, monkeypatch)
    injected = types.SimpleNamespace(tag="injected")
    try:
        controller.use_model(injected)
        assert controller._request_model(str(tmp_path / "A")) is None
        assert controller._load_model(str(tmp_path / "B")) is injected
        assert fake.calls == []
    finally:
        fake.release_all()
        app_helpers.close_controller(controller)
