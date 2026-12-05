# Runner test rerun (08) — 2026-12-05T22:10:23.385Z

Item: v2-06-smooth-meter

## Command 1: py -3 -m pytest -q
status: FAIL
exit: 1
duration_ms: 228120
retry: after exit 1

### output (last 40 lines of the final attempt)
        monkeypatch.setattr(app.TrayIcon, "run", run_with_a_worker)
    
>       code = app.main(start_listening=False, lock_name=unique_lock_name,
                        quit_event_name=unique_quit_event_name)

tests\test_app.py:157: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
app.py:127: in main
    window.root.mainloop()
..\..\AppData\Roaming\Python\Python312\site-packages\customtkinter\windows\ctk_tk.py:162: in mainloop
    self._windows_set_titlebar_color(self._get_appearance_mode())
..\..\AppData\Roaming\Python\Python312\site-packages\customtkinter\windows\ctk_tk.py:325: in _windows_set_titlebar_color
    self.state(self._state_before_windows_set_titlebar_color)  # other states
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

self = <customtkinter.windows.ctk_tk.CTk object .>, newstate = None

    def wm_state(self, newstate=None):
        """Query or set the state of this widget as one of normal, icon,
        iconic (see wm_iconwindow), withdrawn, or zoomed (Windows only)."""
>       return self.tk.call('wm', 'state', self._w, newstate)
               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       _tkinter.TclError: can't invoke "wm" command: application has been destroyed

C:\Program Files\Python312\Lib\tkinter\__init__.py:2296: TclError
---------------------------- Captured stdout call -----------------------------
can't invoke "winfo" command: application has been destroyed
============================== warnings summary ===============================
..\..\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14
  C:\Users\n1a1b1\AppData\Roaming\Python\Python312\site-packages\anyio\pytest_plugin.py:14: PytestRemovedIn10Warning: _pytest.python.CallSpec2 has been renamed to CallSpec.
  The CallSpec2 alias will be removed in pytest 10.
  Update imports to use CallSpec instead.
  See https://docs.pytest.org/en/stable/deprecations.html#callspec2-renamed
    from _pytest.python import CallSpec2

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_app.py::test_the_app_bridge_queues_every_tray_click_ITEM05_REG
1 failed, 282 passed, 2 skipped, 1 warning in 225.82s (0:03:45)
