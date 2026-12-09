"""The ONE `vcv-model` load is per PATH: a request for another path retargets it.

The controller keeps one model load at a time (`_model_thread`), and a request
for a DIFFERENT path used to get the running load of the first path: the caller
waited for B and then held A (v1-01a edge, v3-29). These tests run the REAL Vosk
model behind `RealModelLoad`: it records the path every load was asked for, may
hold a load on the test's Event (no sleeps, no fixed waits), and keeps the model
object it really built. A and B are two path strings for the ONE model folder
(the absolute path, and the same path with a trailing separator), so a test can
tell them apart by the recorded path and prove the stored model is the object
the load for THAT path returned -- never a fake tag.
"""

import os
import threading

import app_helpers
import model_locator
from listener import MODEL_PATH


BASE = str(model_locator.model_path(MODEL_PATH))
PATH_A = BASE
PATH_B = BASE + os.sep


class RealModelLoad:
    """A `controller.Model` that really loads the model, recording and holding.

    `__call__` records the path, sets `started[path]` and -- for a `blocking`
    path -- waits on the test's Event before it builds the REAL model with the
    captured factory. The built object is appended to `loaded`, so a test can
    assert a stored model IS the load for its path (a stale model fails).
    """

    def __init__(self, real_model):
        self._real_model = real_model
        self.calls = []
        self.loaded = []
        self.blocking = set()
        self.started = {}
        self.released = {}
        self._lock = threading.Lock()

    def __call__(self, path):
        with self._lock:
            self.calls.append(path)
        self._event(self.started, path).set()
        if path in self.blocking:
            self._event(self.released, path).wait(10.0)
        model = self._real_model(path)      # the real load for THIS path
        with self._lock:
            self.loaded.append(model)
        return model

    def _event(self, table, path):
        with self._lock:
            return table.setdefault(path, threading.Event())

    def release(self, path):
        self._event(self.released, path).set()

    def release_all(self):
        for path in list(self.released):
            self.released[path].set()


def make_controller(controller_module, tmp_path, monkeypatch):
    """A real controller whose `Model` is the recording real-model wrapper."""
    load = RealModelLoad(controller_module.Model)
    monkeypatch.setattr(controller_module, "Model", load)
    controller = controller_module.AppController(
        settings_path=tmp_path / "settings.json")
    return controller, load


def wait_for_model_outcome(controller):
    """True once a load is over: a model is held or an error is reported."""
    return app_helpers.wait_until(
        lambda: controller.model is not None or controller.model_error is not None,
        timeout=10.0)


def test_a_load_for_another_path_is_never_reused_V329REG(tmp_path, monkeypatch):
    """A request for B while A loads must end with B held, never A (the REGRESSION)."""
    controller_module = app_helpers.tray_module("controller")
    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
    load.blocking.add(PATH_A)
    try:
        first = controller._request_model(PATH_A)
        assert load.started[PATH_A].wait(5.0), "A's load never began"
        second = controller._request_model(PATH_B)
        assert second is first, "a second vcv-model thread was started"
        load.release(PATH_A)
        assert wait_for_model_outcome(controller), "no load outcome"
        assert load.calls == [PATH_A, PATH_B]       # B was really loaded
        assert len(load.loaded) == 2
        assert controller.model is load.loaded[1]   # the real load for B
        assert controller.model is not load.loaded[0]   # never A's superseded model
        assert controller._model_path == PATH_B
    finally:
        load.release_all()
        app_helpers.close_controller(controller)


def test_a_failed_load_for_another_path_is_not_reported(tmp_path, monkeypatch):
    """A's failure while B is requested must never become the current error."""
    controller_module = app_helpers.tray_module("controller")
    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
    missing = str(tmp_path / "no-model-here")   # the real Model raises for this
    load.blocking.add(missing)
    try:
        controller._request_model(missing)
        assert load.started[missing].wait(5.0), "A's load never began"
        controller._request_model(PATH_B)
        load.release(missing)                   # A fails after B was requested
        assert wait_for_model_outcome(controller), "no load outcome"
        assert load.calls == [missing, PATH_B]
        assert len(load.loaded) == 1
        assert controller.model_error is None
        assert controller.model is load.loaded[0]   # the real load for B
        assert controller._model_path == PATH_B
    finally:
        load.release_all()
        app_helpers.close_controller(controller)


def test_load_model_for_a_new_path_returns_that_path(tmp_path, monkeypatch):
    """A blocking `_load_model(B)` must return B's model, not A's in-flight one."""
    controller_module = app_helpers.tray_module("controller")
    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
    load.blocking.add(PATH_A)
    returned = {}

    def load_b():
        returned["model"] = controller._load_model(PATH_B)

    try:
        controller._request_model(PATH_A)
        assert load.started[PATH_A].wait(5.0), "A's load never began"
        waiter = threading.Thread(target=load_b, name="vcv-test-load", daemon=True)
        waiter.start()
        load.release(PATH_A)                    # A's result is superseded by B
        waiter.join(10.0)
        assert not waiter.is_alive(), "the B request never returned"
        assert load.calls == [PATH_A, PATH_B]
        assert len(load.loaded) == 2
        assert returned["model"] is load.loaded[1]      # the real load for B
        assert returned["model"] is not load.loaded[0]  # never A's superseded model
        assert controller._model_path == PATH_B
    finally:
        load.release_all()
        app_helpers.close_controller(controller)


def test_the_same_path_in_flight_is_still_shared(tmp_path, monkeypatch):
    """Two requests for the SAME path share the one running load (never two)."""
    controller_module = app_helpers.tray_module("controller")
    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
    load.blocking.add(PATH_A)
    try:
        first = controller._request_model(PATH_A)
        second = controller._request_model(PATH_A)
        assert second is first
        assert load.started[PATH_A].wait(5.0), "the load never began"
        assert load.calls == [PATH_A]
        load.release(PATH_A)
        first.join(10.0)
        assert len(load.loaded) == 1
        assert controller.model is load.loaded[0]   # the real load for the path
        assert controller._model_path == PATH_A
    finally:
        load.release_all()
        app_helpers.close_controller(controller)


def test_an_injected_model_still_answers_every_path(tmp_path, monkeypatch, model):
    """`use_model` keeps answering every path with no load (`_ANY_MODEL`)."""
    controller_module = app_helpers.tray_module("controller")
    controller, load = make_controller(controller_module, tmp_path, monkeypatch)
    try:
        controller.use_model(model)             # the REAL session model
        assert controller._request_model(PATH_A) is None
        assert controller._load_model(PATH_B) is model
        assert load.calls == []
        assert load.loaded == []
    finally:
        load.release_all()
        app_helpers.close_controller(controller)
