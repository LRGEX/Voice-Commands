# Spot check v3-34-editor-keyboard (risk: high) — 2026-12-12, Architect

- Symptom (F4/F5/F23) read before the packet; diff df59e2c..6f792db: window.py, widgets.py, new test file (+1472/-44).
- Key guard verified at the code: every accelerator handler checks `not self.recording and not self.pause_recording`; `_bind_recorder` unbinds the root accelerators while a recorder is armed and rebinds on disarm, so Ctrl+N / Esc / Enter stay recordable as hotkeys. Recorder Space/Enter arming reuses `start_recording` / `start_pause_recording` (same path as a click).
- Scope: no change to icons.py, global_hotkey.py, listener.py, controller.py (empty diff stat); no global hook (Tk bindings only).
- Audit round 1 REJECT was real (the new test file built its own CTk root outside MAPPED_ROOT_MODULES; v3-18 suite guard).
- Leaks: none. Runner note: 4 builder stalls (900 s idle each) on opencode-go = ~60 min of the 286 min wall.
