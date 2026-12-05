Gate 1 review of v1-02-exe. I checked the plan's line references against the code. All cited lines are correct:

- `listener.py:203` and `listener.py:210`
- `controller.py:359`
- `app.py:42`
- `window.py:724`

The listener uses `sd.RawInputStream`, which does not need numpy. So excluding numpy from the build is safe.

APPROVE — ship the trimmed build (179 MB). If the slow frozen self-test fails with the exclusion list, remove the list and report the size.

Notes for the builder (the scope does not change):
- Write `BUILD.md` (scope item 5). The plan section leaves it out. Include the build steps, output path, measured size and build time, and how to run the self-test.
- Add all the resolver tests from the item, not only the regression test:
  - relative path from source → repo folder
  - frozen (monkeypatch `sys.frozen` and a fake `sys.executable` in tmp_path) → that folder
  - absolute path → unchanged
- In the self-test import check, import each product module explicitly: `listener`, `settings`, `controller`, `tray`, `window`, `instance_lock`, `keyboard`. A lazy import that PyInstaller misses then fails the self-test, not the user's app. Do not install keyboard hooks and do not send keys.
- The self-test must not write settings when no `--settings` path is given. Load only; never create `%APPDATA%\VoiceCommands`.
- Keep `settings.json` `model_path` relative on disk. Resolve only in `Listener.__init__` and `controller._load_model_in_background`, as planned.
- Copy the model into the tmp dist with `copytree`. Never move or change the source model. Delete every tmp build and dist folder in a `finally` block.
- Run the slow test once: `VCV_BUILD_TEST=1 py -3 -m pytest -q -m slow`. Paste the output, dist size and build time into the result.
- Cite the PyInstaller docs URL for each option in `build_exe.py`, as the plan lists.
- Put the CLAUDE.md wording (files list: `build_exe.py`, `self_test.py`, `BUILD.md`, `--self-test`) under DOCS FOR ARCHITECT. Do not edit `CLAUDE.md` or `.forge/**`.

Recommendation: Run the builder now with these notes, and check the slow-test output and `BUILD.md` at gate 2.
