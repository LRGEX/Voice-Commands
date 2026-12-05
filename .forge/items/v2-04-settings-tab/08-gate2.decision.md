I approve this item. Both auditors accepted it, and the runner's rerun of `py -3 -m pytest -q` exited 0. Neither audit found a blocker or a major problem.

I checked the most important minor finding myself at `window.py:2036` and `window.py:2081`. It is real, and a second path causes it too:
- If saving the mic choice fails, the dropdown keeps showing the device you picked. The error message appears only on the Commands tab.
- The same happens if you pick a device while a save is still running, or while `settings.json` is broken. The pick is ignored and nothing tells you.
- No data is lost, and the saved file stays correct. These cases are rare, because the save must fail or the pick must fall in a short window.

You asked me to stop only for blockers (I14), so this goes to the backlog as a follow-up.

APPROVE — both audits ACCEPT, the full test suite passes, and the frozen exe self-test reports `RESULT: ok`. The minor findings go to the backlog.
Follow-up (backlog, a small item after the v2.4 install):
1. A mic pick on the Settings tab that is refused or fails must show its message on the Settings tab. The dropdown must go back to the saved device. Cover the failed-save case and the refused pick, at `window.py:2036` and `window.py:2081`.
2. The sound switch must go back to the saved value at once, as the theme control does at `window.py:2661`.
3. A test must monkeypatch `sounds.winsound.PlaySound` and check that the real `play_click` passes `SND_MEMORY|SND_NODEFAULT` with WAV bytes.
4. The About test must expect the literal text "vosk-model-small-en-us-0.15 · offline".
5. A test must check that a commands or theme save keeps `sound_on_trigger`.
6. Fix the out-of-date docstrings at `window.py:1104`, `window.py:2020` and `window.py:2088`.

Recommendation: Merge v2-04, then build the setup and install it as the ledger's next action says.
