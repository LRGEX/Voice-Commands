## Q1 — Does it fix the item?

**Claim vs evidence: FAIL (code largely PASS, one required test is not what it says).**

- Tk on the main thread: `app.py:65-66` creates the root and runs `mainloop()` there; `shutdown()` (`app.py:47-52`) does controller.exit → window.close → tray.stop → lock.release on that thread. PASS.
- Off-thread entry points are Tk-free: `window.request`/`on_state_changed` only `queue.put` (`window.py:97-103`); guard in `drain/show/hide/close/start/_on_switch` (`window.py:115,137,143,148,327`). PASS.
- Tray: "Open window" `default=True`, queue-only callbacks (`tray.py:120,135-147`). PASS.
- Controller: `deque(maxlen=50)`, kept `commands`, `_remember`/`snapshot` under `_run_lock` (`controller.py:69,155,283-303`). PASS. `listener.py`/`settings.py` untouched; no forbidden paths; scope matches Gate 1.
- Window content (dot/text, switch, commands, newest-20 recent with fired accent/ignored muted, hidden notice), close → withdraw, exit → quit+destroy: all implemented and exercised.

**Test commands (this machine):**
- `py -3 -m pytest -q tests/test_window.py tests/test_tray.py tests/test_app.py` → **25 passed**.
- `py -3 -m pytest -q tests/test_window.py -k ITEM05_REG` ×8 → **8/8 passed**.
- `py -3 -m pytest -q` → **1 failed, 98 passed**; `tests/test_controller.py::test_unknown_word_warning_reaches_the_tooltip` is the known pre-existing race (warning event precedes the `listening` event; isolated 20/20 on the before tree, 40/40 on the after tree; full suite 1 fail in 4 of my after-runs). Not caused by this diff.
- Fail-before (04) fails as “window.py is not built yet” — i.e. it proves the file is new, **not** that the test catches off-main Tk. Mutation check therefore matters (below).

## Test-quality note — the thread-rule REG does not test its claimed path (major)

`window.py:101` only inherits the claim; `controller.py:116-127` notifies **only on a refused start**, so the worker's `controller.start_listener()` (`tests/test_window.py:373`) never calls a subscriber. The `tk_violations` assertion (`:384`) runs before the dispatcher's first notify, and L20's swallowed side effect (`_notify` stores subscriber exceptions in `controller.errors`, `controller.py:295-299`) is never asserted.

Measured on a temp copy (project untouched): making `on_state_changed` do `self.status_label.configure(text="x")` (a Tk call from the dispatcher/notify thread) still gives **`1 passed`** for the shipped REG test. Two other tests fail only incidentally (the 1 s cross-thread block perturbs the tooltip). Adding `controller._notify()` in the worker plus `assert controller.errors == []` after `settle()` makes the REG test **fail** on that mutation and still **pass** on the shipped code — a one-line test fix.

## Q2 — Findings

**major**
- As above: the required “controller notify FROM A WORKER THREAD” is never exercised and the guard's side effect is unasserted (L20); a Tk call in the notify path passes the named REG test.

**minor**
- State agreement for “toggle from the window” omits `tray.icon.title` (`tests/test_window.py:320-333`; the EOF/error/tray-toggle cases do assert it). A probe showed the tray *does* agree, so coverage only.
- `tests/test_window.py:410` `assert listener_threads() != [] or controller.listening` is tautological after `assert controller.listening is True`.
- `snapshot()` claims a consistent copy, but `_handle` mutates `state/message/warnings` without `_run_lock` (`controller.py:254-281`), so an `error:` frame can pair state with a stale message; history/commands are locked as Gate 1 required.
- `window.py` docstring says “Every Tk-touching method starts with `_assert_main_thread()`”; render helpers/properties don't (safe: only reached from `drain` on the main thread). This overstatement is what the REG gap rides on.
- `requirements-dev.txt` lacks `customtkinter`, imported by `window.py` (out of Gate 1 scope; builder flagged it — a fresh checkout cannot run the tray).

## LESSONS PROPOSED
- A subscriber callback whose exceptions `_notify` swallows must be invoked from the thread it protects and its side effect asserted (`controller.errors == []`); my mutation passed the dedicated REG test while a Tk call from the notify thread was swallowed.
- A test that claims “a real notify from the worker” must call a path that notifies: `start_listener()` only notifies on refusal (`controller.py:116-127`).
- `[runner]` For a NEW module, fail-before's “not built yet” proves novelty, not detection; a guard/threading regression needs a mutation run (shipped test vs. mutated design), not the fail-before verdict.

VERDICT: REJECT: major — the thread-rule REG never exercises a controller notify from the worker (start_listener notifies only on refusal), asserts tk_violations before the dispatcher can notify, and never asserts L20's controller.errors side effect; a Tk call in on_state_changed passes the named REG test.
