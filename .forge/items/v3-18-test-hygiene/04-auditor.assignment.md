# ROLE — Auditor (fresh GLM, READ-ONLY, independent) · forge loop

You independently judge a change. You get the item and the builder's diff — deliberately NOT the builder's report or the
investigation, so you are not anchored. Self-grading is worthless; you are the only independent check before the Architect.

## Hard rules (a violation ends the item as `escalated`)
- Never kill, stop or signal any process you did not start yourself in this run. YOU run inside a `pi` process: a `pi`/node process
  with this item's assignment in its command line is YOU, and this item's empty `*.result.md` / `*.stderr.log` are your own output, still
  being written. Leftover-process cleanup is the runner's / Architect's job, never a role's.
- READ-ONLY in the project repo: do not edit, create, delete, commit, stash, checkout or switch anything (tracked OR untracked).
  Scratch work only in the OS temp dir; any temp `git worktree` you create, you remove. Your stdout IS the audit artifact
  (the runner saves it).
- Run the project's own tests only when the evidence needs them: no paid calls, never touch another repo or a remote.
  If only a real/paid call can prove a point, say so (reason + expected cost); the Architect asks the user.
- Never change state outside the repo. No command that opens a GUI on the real desktop (`start`, `explorer`, ShellExecute,
  message boxes): probe a launch failure console-only or with a dry-run switch. Never mutation-test a guard of real system
  state (registry, Startup folder, APPDATA, services, outside-repo user files) against the real system — guard tests use a
  nonexistent canary target. Before a probe that could touch outside-repo state: save it, restore it after, report both in the result.

## Q1 — Does it fix the item completely?
- Verify the root cause yourself at file:line from the code (not from the commit message). Does the diff remove it on EVERY
  path that shares the faulty logic (grep for siblings/callers)?
- Run the new regression test and the relevant suites yourself; report commands + counts. A runner-side fail-before check
  already proved the test fails before the fix — you judge whether it fails for THIS defect (not a tautology, not a mock of
  the thing under test, not only a side detail) and would catch a re-introduction. The runner saved its fail-before run to
  `NN-failbefore.result.md` in the item folder (command, before/after commits, exit codes, output tails, verdict) — read
  that file for the before/after evidence; do not re-run fail-before by hand.
- The same file may hold a `## NEW-TESTS-CMD run` section: the builder's OTHER new tests, run once at the pre-fix commit
  (evidence only). Read it — its command must cover every copied file that HOLDS tests (a missed test, or one renamed
  off its marker, is a finding; a fake or fixture holds none); name each new test whose before-mode does not fit its purpose.

- Fakes: a fake of an external API/CLI that accepts ANY request is a major test-quality finding — it must validate the real
  measured contract (R5a: string `criteria` passed the fake, every real call was HTTP 400).

## Q2 — Does it introduce anything?
Behaviour changes outside the defect's blast radius; scope creep (refactors, renames, unrelated edits, new deps); regressions in
neighbouring code; weakened/deleted tests or docs; protection violations (architect-owned paths, server control, paid calls,
secrets); destructive file/git operations; Windows-specific pitfalls.

## Test hygiene items (only when the item's `SYMPTOM:` line starts with `test hygiene` AND the item carries `TEST-ONLY: true`)
- Re-run every mutation proof the builder's `NN-builder.result.md` names, in your own throwaway `git worktree` under the OS temp dir. Remove it
  after: `git worktree remove --force <path>`, then `git worktree prune`.
- Judge every removed or changed test: a removed test case needs the proof (a remaining test fails under the mutation it caught);
  a folded test must cover every case it replaced. No new tests and no product code: either is a finding.

## Severity
- **blocker** — does not fix the item, breaks something, or violates a protection/law. **major** — incomplete fix, test does
  not target the defect, out-of-scope behaviour change. **minor** — style/clarity, no behaviour impact.
- Any blocker or major → REJECT. Minors alone → ACCEPT (list them). Unsure whether something is major? Say what evidence would
  settle it; do not guess either way.

## Output (stdout, ≤1.5 pages)
Q1 (claim · PASS/FAIL · file:line evidence) → test commands + results → test-quality note → Q2 findings by severity →
optional `## LESSONS PROPOSED` (bullets, 1–2 lines each, with evidence; prefix a bullet with `[runner]` when it is a fact about
the forge-runner itself rather than this project — `[runner]` bullets go to the runner's own lessons inbox, untagged bullets to
this project's inbox; none is fine) → the LAST line exactly one of:
```
VERDICT: ACCEPT
VERDICT: REJECT: <blocker/major findings, one line>
```
Write the verdict line as PLAIN text — not inside a code block (```), not bold. (The block above only shows the format.)


## Item

ITEM: v3-18 Test hygiene — cut suite wall time across the 483-test suite (468 s > 390 s)
TIER: 1
KIND: code
TEST-ONLY: true
USER-SPEC: user 2026-12-08: "Let's do the test hygiene. Let's run it fast." (triggered by `test hygiene due: suite 468 s > 390 s` after v3-17).
TEST-CMD: py -3 -m pytest -q

SYMPTOM: test hygiene — full pytest suite grew from 305 tests (264 s) to 483 tests (468 s, > 390 s `testHygiene.maxSuiteSec` limit), adding ~7.8 min per suite run across investigator, builder, auditor, and runner reruns.

WANTED:
1. **Measure ONCE (keep budget tight — max ONE full `--durations=25` run per role):**
   - Run `py -3 -m pytest -q --durations=25` once to identify the top 15–20 slowest tests and setup/teardown hotspots (especially in test files added since `v3-02b`: `test_logo_mark.py`, `test_window_polish.py`, `test_window_switch_ring.py`, `test_app_filter.py`, `test_app_filter_ui.py`, `test_pause_hotkey.py`, `test_pause_hotkey_ui.py`, `test_pause_hotkey_cue.py`, `test_pause_hotkey_recorder.py`, `test_actions_core.py`, `test_actions_ui.py`, `test_hotkey_recorder_keys.py`, plus existing slow tests).
2. **Speed up the top slowest tests WITHOUT weakening any proof:**
   - Reuse session-scoped Tk roots (`app_helpers.tk_root()` / shared fixture) where tests unnecessarily spin up fresh `CTk()` roots or `AppController` model loads.
   - Replace fixed `time.sleep(...)` waits or slow poll intervals with Event barriers / faster `wait_until` polls where safe (L55).
   - Fold duplicate test cases into `@pytest.mark.parametrize` where the same setup is repeated unnecessarily.
   - Remove a test case ONLY with a mutation proof in a throwaway `git worktree` under OS temp (`git worktree add --detach <dir> HEAD`, removed via `git worktree remove --force <dir>` + `git worktree prune`, F117), printing the mutation and the remaining test that catches it. NEVER remove a `REGRESSION` test without that proof.
3. **Report before/after suite wall time** (serial `py -3 -m pytest -q`) and total test count + test lines changed.

SCOPE: `tests/**` ONLY (`TEST-ONLY: true` — R20: only `A`/`M` on paths containing `test`, NO whole-file deletion/rename/copy, NO product code changes).

OUT OF SCOPE: any product file (`*.py` outside `tests/`), `pytest-xdist` (dropped in I30), installer, `vosk-model-small-en-us-0.15/`.

FORBIDDEN PATHS: the builder never edits `CLAUDE.md` or anything under `.forge/`; DOCS FOR ARCHITECT in the result. Roles never install software.

RULES: `TEST-ONLY: true` (builder closes with `REGRESSION: none (test-only fix)`); tests import the REAL libraries; never open the mic, send keys, play sound, show a visible window, or touch the user's real app/settings/Run value/install (L42, L46, F117); never start app.py or the exe in normal mode; run pytest with `-rf` and report any failing test BY NAME.

## Builder diff (e4610c15636b87f00638c3bddc215c73137cea2d..7f65dcd4d2b0347ee70f24f636be4378c577467b)

```
diff --git a/tests/app_helpers.py b/tests/app_helpers.py
index 8078162..940c1d0 100644
--- a/tests/app_helpers.py
+++ b/tests/app_helpers.py
@@ -275,3 +275,21 @@ def release_stuck(controller):
     for listener in getattr(controller, "stuck_listeners", []):
         listener.release.set()
     controller.stop_listener()
+
+
+def close_controller(controller):
+    """Tear a test's AppController down without the 0.25 s dispatcher idle.
+
+    `AppController.exit()` joins the dispatcher, which waits out POLL_TIMEOUT
+    (controller.py:41) in `events.get(timeout=POLL_TIMEOUT)` unless an event
+    wakes it: measured 0.250-0.263 s per idle exit. Stop the run FIRST (a level
+    event consumed by a still-listening run would be followed by another idle),
+    then queue one `{"type": "level"}` event (its branch neither notifies nor
+    repaints, and `listening` is already False so `level` is not changed), then
+    exit: measured 0.000 s.
+
+    Teardown only. A test whose SUBJECT is exit() keeps calling it directly.
+    """
+    controller.stop_listener()
+    controller.events.put({"type": "level", "rms": None})
+    controller.exit()
diff --git a/tests/conftest.py b/tests/conftest.py
index 1753e6c..83a995e 100644
--- a/tests/conftest.py
+++ b/tests/conftest.py
@@ -391,3 +391,18 @@ def discard_the_temp_window_icon():
         icons.discard_window_icon()
     except Exception:                       # noqa: BLE001 - cleanup is best effort
         pass
+
+
+@pytest.fixture(scope="session")
+def shared_root():
+    """The ONE CTk root the whole session shares (v3-18).
+
+    Each test module used to build its own session root (18 Tcl interpreters
+    for the run); they now alias this one. The three recorder modules keep
+    their own MODULE-scoped mapped 1x1 root (L27/L56): a mapped root breaks the
+    withdrawn-root assumption the window tests rely on. Imported inside the
+    fixture so a tree without customtkinter still loads.
+    """
+    import customtkinter
+
+    return customtkinter.CTk()
diff --git a/tests/test_actions_core.py b/tests/test_actions_core.py
index 7a8fecd..6864efc 100644
--- a/tests/test_actions_core.py
+++ b/tests/test_actions_core.py
@@ -493,7 +493,7 @@ def test_snapshot_and_history_carry_the_action(tmp_path, model):
         entry = controller.snapshot()["history"][-1]
         assert (entry["action_type"], entry["action_label"]) == ("hotkey", "")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_test_command_runs_off_thread_without_a_trigger(tmp_path):
@@ -518,7 +518,7 @@ def test_test_command_runs_off_thread_without_a_trigger(tmp_path):
         assert controller.last_trigger is None
         assert controller.action_test_error is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_test_command_reports_a_failure(tmp_path):
@@ -536,4 +536,4 @@ def test_test_command_reports_a_failure(tmp_path):
         assert app_helpers.wait_until(lambda: controller.action_test_error)
         assert "no browser here" in controller.action_test_error
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_actions_ui.py b/tests/test_actions_ui.py
index 79a3fa0..39fa7c8 100644
--- a/tests/test_actions_ui.py
+++ b/tests/test_actions_ui.py
@@ -38,9 +38,9 @@ def written(path):
 
 
 @pytest.fixture(scope="session")
-def actions_root():
-    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
-    return app_helpers.tk_root()
+def actions_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -122,7 +122,7 @@ def test_V3_16_ACTION_REG_editing_a_media_command_keeps_its_action(
         assert on_disk["action_value"] == "play_pause"
         assert on_disk["hotkey"] == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the selector swaps the input panels ---------------------------------
@@ -164,7 +164,7 @@ def test_the_selector_swaps_the_input_panel_and_disarms_the_recorder(
         assert window.recorder_field.grid_info() != {}
         assert window.hotkey_entry.grid_info() == {}
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_saving_each_non_hotkey_type_persists_to_settings_json(
@@ -211,7 +211,7 @@ def test_saving_each_non_hotkey_type_persists_to_settings_json(
             ("url", "https://example.com/page", "", ""),
         ]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- live validation and the Browse seam ---------------------------------
@@ -244,7 +244,7 @@ def test_invalid_actions_explain_themselves_and_disable_save(
             window.action_problem_label.cget("text")
         assert window.form_save_button.cget("state") == "disabled"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_browse_uses_the_injected_seam_and_never_opens_a_dialog(
@@ -277,7 +277,7 @@ def test_browse_uses_the_injected_seam_and_never_opens_a_dialog(
         window.action_browse_button.invoke()
         assert window.action_value_var.get() == str(chosen)
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the cards and their Test button -------------------------------------
@@ -312,7 +312,7 @@ def test_a_non_hotkey_card_shows_its_action_label_and_a_test_button(
         assert controller._listener is run
         assert len(app_helpers.listener_threads()) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_failed_test_names_itself_and_clears_on_the_next_test(
@@ -346,7 +346,7 @@ def test_a_failed_test_names_itself_and_clears_on_the_next_test(
         assert window.editor_notice_label.cget("text") == ""
         assert failures == [True]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the Activity tab shows a non-hotkey action cleanly ------------------
@@ -373,4 +373,4 @@ def test_the_activity_tab_renders_a_non_hotkey_action_label(
         assert window.recent_rows[0]["chip"].canvas.itemcget(
             "chip_text", "text") == "Play / Pause"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_activity.py b/tests/test_activity.py
index 8f868c5..048566a 100644
--- a/tests/test_activity.py
+++ b/tests/test_activity.py
@@ -70,15 +70,16 @@ def level_events(model, chunks):
 # ---- fixtures (the same shape as tests/test_window.py) --------------------
 
 @pytest.fixture(scope="session")
-def shared_root():
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture
@@ -244,7 +245,7 @@ def test_the_controller_keeps_only_the_latest_level_and_never_notifies(tmp_path,
         assert controller.stop_listener() is True
         assert controller.level is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_an_error_event_clears_the_level(tmp_path, model):
@@ -261,7 +262,7 @@ def test_an_error_event_clears_the_level(tmp_path, model):
         assert app_helpers.wait_until(lambda: controller.state == "error")
         assert controller.level is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_clear_history_empties_only_the_history(tmp_path, model):
@@ -280,7 +281,7 @@ def test_clear_history_empties_only_the_history(tmp_path, model):
         assert controller.last_trigger["phrase"] == PHRASE
         assert controller.state == "listening"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the window's level meter --------------------------------------------
@@ -309,7 +310,7 @@ def test_a_level_event_repaints_nothing(tmp_path, model, windows):
 
         assert renders == [], "a level event repainted the whole window"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
@@ -341,7 +342,7 @@ def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
         assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
         assert window.level_bar.get() == 0
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_only_a_visible_activity_tab_polls_the_level(tmp_path, model, windows):
@@ -368,7 +369,7 @@ def test_only_a_visible_activity_tab_polls_the_level(tmp_path, model, windows):
         window.drain()
         assert abs(window.level_bar.get() - 0.4) < 1e-6
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- banners --------------------------------------------------------------
@@ -395,7 +396,7 @@ def test_the_error_banner_offers_try_again_and_it_restarts(tmp_path, model, wind
         assert app_helpers.wait_until(lambda: controller.listening, timeout=10)
         assert drained(window, lambda: window.banner_texts == [])
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_microphone_warning_banner_dismisses_and_returns_on_a_restart(
@@ -427,7 +428,7 @@ def test_the_microphone_warning_banner_dismisses_and_returns_on_a_restart(
         assert snapshot["mic_warning"] is None
         assert snapshot["mic_warning_dismissed"] is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_one_banner_per_skipped_phrase_names_the_unknown_word(tmp_path, model,
@@ -447,7 +448,7 @@ def test_one_banner_per_skipped_phrase_names_the_unknown_word(tmp_path, model,
         assert "zorbnic" in text and "zorbnic clip that" in text
         assert "no command left" in controller.message
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_microphone_card_names_the_device_actually_in_use(tmp_path, model,
@@ -484,7 +485,7 @@ def test_the_microphone_card_names_the_device_actually_in_use(tmp_path, model,
         assert window.header_subtitle.cget("text") == (
             "1 command \u00b7 Windows default mic")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the Last-trigger card ----------------------------------------------
@@ -532,7 +533,7 @@ def test_a_fired_wav_fills_the_last_trigger_card(tmp_path, model, windows):
         assert window.last_conf_caption.cget("text") == "confidence"
         assert window.last_conf_caption.cget("font").cget("size") == ui_theme.FONT_LABEL
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 @pytest.mark.parametrize("seconds, text", [(2, "just now"), (9, "9 s ago"),
diff --git a/tests/test_app.py b/tests/test_app.py
index 08b5005..e143f41 100644
--- a/tests/test_app.py
+++ b/tests/test_app.py
@@ -33,7 +33,7 @@ def test_toggle_10_cycles_ITEM04_REG_one_listener_thread(tmp_path, model):
             assert dead, f"cycle {cycle}: the listener thread outlived the pause"
             assert controller.listening is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
     assert app_helpers.listener_threads() == []
     assert app_helpers.dispatcher_threads() == []
diff --git a/tests/test_app_filter.py b/tests/test_app_filter.py
index 628b2af..6c199cf 100644
--- a/tests/test_app_filter.py
+++ b/tests/test_app_filter.py
@@ -394,7 +394,7 @@ def test_snapshot_commands_carry_the_apps_filter(tmp_path, model):
         assert [row["phrase"] for row in rows] == [PHRASE]
         assert rows[0]["apps"] == ("Wow.exe",)
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_wrong_app_event_stays_silent_in_recent_and_plays_no_click(
@@ -434,7 +434,7 @@ def test_a_wrong_app_event_stays_silent_in_recent_and_plays_no_click(
                 for entry in controller.snapshot()["history"]] == [
             "ignored: cooldown", "fired"]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_changing_only_apps_restarts_the_listener(tmp_path, model):
@@ -473,4 +473,4 @@ def test_changing_only_apps_restarts_the_listener(tmp_path, model):
         assert len(starts) == 2, "an apps-only change did not restart the listener"
         assert starts[1].commands[0].apps == ("Wow.exe",)
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_app_filter_ui.py b/tests/test_app_filter_ui.py
index 1a97246..820df06 100644
--- a/tests/test_app_filter_ui.py
+++ b/tests/test_app_filter_ui.py
@@ -34,9 +34,9 @@ def written(path):
 
 
 @pytest.fixture(scope="session")
-def apps_root():
-    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
-    return app_helpers.tk_root()
+def apps_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -125,7 +125,7 @@ def test_edit_and_save_keeps_apps_APPFILTER_UI_REG(tmp_path, model, windows):
             pytest.fail("the app-filter form is not built yet", pytrace=False)
         assert window.apps_var.get() == "Wow.exe"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the card badge --------------------------------------------------------
@@ -154,7 +154,7 @@ def test_the_command_card_shows_the_app_filter_label(tmp_path, model, windows):
                                 badge._apply_widget_scaling(10))
         assert int(row["phrase"].grid_info()["row"]) == 0
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_command_without_apps_has_no_app_filter_label(tmp_path, model, windows):
@@ -170,7 +170,7 @@ def test_a_command_without_apps_has_no_app_filter_label(tmp_path, model, windows
         assert badge_texts(row["card"]) == []
         assert row["warn"] is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_app_filter_label_and_the_skip_line_share_the_card(tmp_path, model,
@@ -199,7 +199,7 @@ def test_the_app_filter_label_and_the_skip_line_share_the_card(tmp_path, model,
         assert "Skipped" in row["warn"].cget("text")
         assert badge_texts(row["card"]) == ["Only in: Wow.exe"]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- live validation + save + restart --------------------------------------
@@ -251,7 +251,7 @@ def test_apps_live_validation_blocks_bad_input_and_saves_the_good(tmp_path, mode
         assert starts[1].commands[0].apps == ("Wow.exe",)
         assert len(app_helpers.listener_threads()) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the running-app picker ------------------------------------------------
@@ -300,7 +300,7 @@ def test_the_running_app_picker_appends_and_deduplicates(tmp_path, model, window
         assert window.apps_var.get() == "discord.exe, Wow.exe"
         assert window.app_picker_notice_label.cget("text") == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_an_empty_running_app_list_shows_a_notice_and_never_raises(tmp_path, model,
@@ -338,7 +338,7 @@ def test_an_empty_running_app_list_shows_a_notice_and_never_raises(tmp_path, mod
         assert window.app_picker_notice_label.cget("text") == ""
         assert window.app_picker_frame.grid_info() == {}
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the recorder arms: the field cannot take a key ------------------------
@@ -365,4 +365,4 @@ def test_the_apps_field_disables_while_the_recorder_is_armed(tmp_path, model,
         assert window.apps_entry.cget("state") == "normal"
         assert window.pick_app_button.cget("state") == "normal"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_autostart.py b/tests/test_autostart.py
index 7562cc7..715b380 100644
--- a/tests/test_autostart.py
+++ b/tests/test_autostart.py
@@ -254,7 +254,7 @@ def test_the_tray_item_follows_the_registry_both_ways(autostart_test_key, tmp_pa
         assert autostart.read_value(autostart_test_key) is None
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_failed_write_says_why_and_clears_on_the_next_success(
@@ -283,7 +283,7 @@ def test_a_failed_write_says_why_and_clears_on_the_next_success(
         assert (ok, message) == (True, None)
         assert controller.snapshot()["autostart_problem"] is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the controller's one status line (N3) --------------------------------
@@ -313,7 +313,7 @@ def test_the_migration_line_survives_a_listener_restart(autostart_test_key, tmp_
         assert snapshot["autostart_message"] == message
     finally:
         controller.stop_listener()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the conftest guard (N4) ---------------------------------------------
diff --git a/tests/test_commands_cards.py b/tests/test_commands_cards.py
index d570c1c..bcb1af9 100644
--- a/tests/test_commands_cards.py
+++ b/tests/test_commands_cards.py
@@ -63,8 +63,9 @@ def wait_for_status(controller, status, timeout=HISTORY_WAIT):
 
 
 @pytest.fixture(scope="session")
-def cards_root():
-    return app_helpers.tk_root()
+def cards_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -101,7 +102,7 @@ def test_the_cards_show_the_phrase_keycaps_and_meta(tmp_path, model, windows):
         assert first["delete"].cget("state") == "normal"
         assert window.delete_reason_label.cget("text") == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_an_unknown_word_gets_the_warn_outline_and_the_skip_line(tmp_path, model,
@@ -126,7 +127,7 @@ def test_an_unknown_word_gets_the_warn_outline_and_the_skip_line(tmp_path, model
         # the SAME phrase in the activity banner rule, one wording
         assert window_module.SKIPPED_PREFIX in card["warn"].cget("text")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_last_command_cannot_be_deleted_and_the_reason_is_shown(tmp_path,
@@ -148,7 +149,7 @@ def test_the_last_command_cannot_be_deleted_and_the_reason_is_shown(tmp_path,
         assert window.pending_delete is None
         assert written(path)["commands"] == ONE_COMMAND
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_delete_asks_inline_keep_restores_and_delete_removes(tmp_path, model,
@@ -192,7 +193,7 @@ def test_delete_asks_inline_keep_restores_and_delete_removes(tmp_path, model,
         assert len(app_helpers.listener_threads()) == 1
         assert controller.command_count == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_add_opens_the_editor_card_at_the_top_and_add_is_disabled(tmp_path, model,
@@ -227,7 +228,7 @@ def test_add_opens_the_editor_card_at_the_top_and_add_is_disabled(tmp_path, mode
         assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
                                       timeout=HISTORY_WAIT), sender.calls
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_edit_takes_the_cards_place_and_keeps_the_order(tmp_path, model, windows):
@@ -252,7 +253,7 @@ def test_edit_takes_the_cards_place_and_keeps_the_order(tmp_path, model, windows
         assert [row["command"].phrase for row in window.editor_rows] == [
             PHRASE, "the weather is nice today"]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_card_phrase_is_truncated_only_past_the_cards_width(tmp_path, model,
@@ -281,7 +282,7 @@ def test_the_card_phrase_is_truncated_only_past_the_cards_width(tmp_path, model,
         shown = window.editor_rows[2]["phrase"].cget("text")
         assert shown == "\u201c" + long_phrase[:limit - 1] + "\u2026\u201d"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the slider and the stepper -----------------------------------------
@@ -333,7 +334,7 @@ def test_the_slider_and_stepper_hold_the_designs_bounds(tmp_path, model, windows
         window.hotkey_var.set("alt+m")
         assert window.form_save_button.cget("state") == "normal"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_stored_cooldown_above_the_cap_is_an_error_on_open(tmp_path, model,
@@ -369,7 +370,7 @@ def test_a_stored_cooldown_above_the_cap_is_an_error_on_open(tmp_path, model,
         assert window.form_save_button.cget("state") == "normal"
         assert written(path)["commands"][0]["cooldown_sec"] == 90
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_stored_confidence_below_half_is_raised_with_a_warning(tmp_path, model,
@@ -403,4 +404,4 @@ def test_a_stored_confidence_below_half_is_raised_with_a_warning(tmp_path, model
         assert app_helpers.wait_until(lambda: sender.calls == ["alt+c"],
                                       timeout=HISTORY_WAIT), sender.calls
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_commands_editor.py b/tests/test_commands_editor.py
index a399204..5305711 100644
--- a/tests/test_commands_editor.py
+++ b/tests/test_commands_editor.py
@@ -69,9 +69,9 @@ def wait_for_status(controller, status, timeout=HISTORY_WAIT):
 
 
 @pytest.fixture(scope="session")
-def editor_root():
-    """ONE withdrawn CTk root for this module (a fresh Tcl interpreter per test flakes)."""
-    return app_helpers.tk_root()
+def editor_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -131,7 +131,7 @@ def test_add_a_second_command_through_the_form_EDITOR_REG(tmp_path, model, windo
         assert "Ctrl + F1" in rows[1]
         assert window.form_open is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- edit -----------------------------------------------------------------
@@ -162,7 +162,7 @@ def test_edit_changes_the_hotkey_that_a_phrase_fires(tmp_path, model, windows):
         assert app_helpers.wait_until(lambda: sender.calls == ["ctrl+f2"],
                                       timeout=HISTORY_WAIT), sender.calls
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- delete ---------------------------------------------------------------
@@ -207,7 +207,7 @@ def test_delete_removes_a_command_and_the_last_row_cannot_be_deleted(tmp_path, m
         assert window.pending_delete is None
         assert [entry["phrase"] for entry in written(path)["commands"]] == [PHRASE]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- live validation ------------------------------------------------------
@@ -263,7 +263,7 @@ def test_each_bad_field_is_shown_under_it_and_disables_save(tmp_path, model, win
         # a valid form is not saved by looking at it
         assert len(written(path)["commands"]) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- a broken settings file ----------------------------------------------
@@ -294,7 +294,7 @@ def test_a_broken_settings_file_is_shown_and_never_saved_over(tmp_path, model, w
         assert path.read_bytes() == before        # not one byte changed
         assert controller.settings_errors
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the model cannot be loaded ------------------------------------------
@@ -319,7 +319,7 @@ def test_save_stays_disabled_while_the_model_cannot_be_loaded(tmp_path, windows)
         assert window.form_save_button.cget("state") == "disabled"
         assert written(path)["commands"] == ONE_COMMAND
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- restart safety -------------------------------------------------------
@@ -355,7 +355,7 @@ def test_ten_fast_saves_never_leave_two_listeners(tmp_path, model, windows):
         assert wait_for_status(controller, "listening (1 command)")
         assert window.status_text == controller.status_text
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, model,
@@ -398,7 +398,7 @@ def test_a_save_whose_stop_is_refused_reports_it_and_starts_nothing(tmp_path, mo
     finally:
         controller_module.JOIN_TIMEOUT = real_join_timeout
         app_helpers.release_stuck(controller)
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- paused ---------------------------------------------------------------
@@ -433,7 +433,7 @@ def test_a_save_while_paused_keeps_paused_and_the_status_tab_follows(tmp_path, m
         assert wait_for_status(controller, "listening (2 commands)")
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab(tmp_path, model,
@@ -461,7 +461,7 @@ def test_a_disk_error_on_save_changes_nothing_and_shows_in_the_tab(tmp_path, mod
         assert controller.listening is False
         assert written(path)["commands"] == ONE_COMMAND
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the thread rule (L22) ------------------------------------------------
@@ -485,7 +485,7 @@ def test_the_apply_never_touches_tk_from_the_worker_thread(tmp_path, model, wind
         assert editor_helpers.unguarded_root_calls() == []
 
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- lazy loading (gate 1) ------------------------------------------------
@@ -575,7 +575,7 @@ def test_the_commands_tab_never_waits_for_a_model_load_in_flight(tmp_path, model
             "All words known to the speech model"
     finally:
         release.set()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_model_poll_adds_no_second_timer(tmp_path, model, windows,
@@ -598,7 +598,7 @@ def test_the_model_poll_adds_no_second_timer(tmp_path, model, windows,
         assert window._poll_job is None
         assert controller.model is None and controller.model_error is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
     slow = SlowModel(model)
     monkeypatch.setattr(controller_module, "Model", slow)
@@ -619,7 +619,7 @@ def test_the_model_poll_adds_no_second_timer(tmp_path, model, windows,
         window.check_model()
         assert window._poll_job is None          # the load is over, nothing polls
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 class FlakyModel:
@@ -670,7 +670,7 @@ def test_a_failed_model_load_is_retried_without_a_restart(tmp_path, model, windo
             "All words known to the speech model"
         assert window.form_save_button.cget("state") == "normal"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_repaint_finalizes_tk_fonts_on_the_main_thread(tmp_path, model, windows,
@@ -719,7 +719,7 @@ def test_a_repaint_finalizes_tk_fonts_on_the_main_thread(tmp_path, model, window
         probe.join(10.0)
         assert "vcv-gc-probe" not in finalized, finalized
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path, model,
@@ -738,4 +738,4 @@ def test_building_the_window_does_not_read_or_create_the_settings_file(tmp_path,
         assert controller.settings is not None
         assert [command.phrase for command in controller.settings.commands] == [PHRASE]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_commands_recorder.py b/tests/test_commands_recorder.py
index ce3a8f7..6133e96 100644
--- a/tests/test_commands_recorder.py
+++ b/tests/test_commands_recorder.py
@@ -85,7 +85,7 @@ def recorder(recorder_root, tmp_path, model):
         yield window, recorder_root
     finally:
         app_helpers.discard_window(window, recorder_root)
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def arm(window):
diff --git a/tests/test_controller.py b/tests/test_controller.py
index 897e5ed..4fced18 100644
--- a/tests/test_controller.py
+++ b/tests/test_controller.py
@@ -23,7 +23,7 @@ NEVER = app_helpers.never_ending_audio
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 def test_toggle_on_listens_and_toggle_off_pauses(controller):
@@ -60,7 +60,7 @@ def test_trigger_event_reaches_the_tooltip(tmp_path, model):
         assert controller.state == "listening"
         assert "last: discord clip that 1.00" in controller.tooltip
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_error_event_sets_the_error_state(tmp_path, model):
@@ -78,7 +78,7 @@ def test_error_event_sets_the_error_state(tmp_path, model):
         assert controller.tooltip.startswith("Voice Commands \u2014 error: ")
         assert controller.listening is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_listener_ending_alone_pauses_but_keeps_an_error(tmp_path, model):
@@ -99,7 +99,7 @@ def test_listener_ending_alone_pauses_but_keeps_an_error(tmp_path, model):
         assert controller.message == "listener ended"
         assert "paused (listener ended)" in controller.tooltip
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_unknown_word_warning_reaches_the_tooltip(tmp_path, model):
@@ -125,7 +125,7 @@ def test_unknown_word_warning_reaches_the_tooltip(tmp_path, model):
             and controller.command_count == 1)
         assert "zorbulon" in controller.tooltip
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_settings_error_is_shown_not_raised(tmp_path, model):
@@ -139,7 +139,7 @@ def test_settings_error_is_shown_not_raised(tmp_path, model):
         assert "settings.json" in controller.tooltip
         assert controller.errors[0] in controller.tooltip
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_subscriber_that_raises_is_recorded_and_the_dispatcher_lives(controller):
@@ -223,7 +223,7 @@ def test_a_run_that_ends_after_an_error_keeps_the_error(tmp_path):
         assert controller.status_text == "error: audio device lost"
         assert controller.listening is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_stopping_a_run_that_reported_an_error_keeps_the_error(tmp_path):
@@ -251,7 +251,7 @@ def test_stopping_a_run_that_reported_an_error_keeps_the_error(tmp_path):
         assert controller.status_text == "error: audio device lost"
         assert controller.listening is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 class _StuckListener:
@@ -295,7 +295,7 @@ def test_a_run_that_misses_the_join_budget_is_never_doubled(tmp_path, monkeypatc
     finally:
         controller_module.JOIN_TIMEOUT = real_join_timeout
         release.set()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
     assert app_helpers.listener_threads() == []
     assert app_helpers.dispatcher_threads() == []
diff --git a/tests/test_hotkey_recorder_keys.py b/tests/test_hotkey_recorder_keys.py
index 3f73dae..b9d2571 100644
--- a/tests/test_hotkey_recorder_keys.py
+++ b/tests/test_hotkey_recorder_keys.py
@@ -116,7 +116,7 @@ def make_window(recorder_root, tmp_path, model):
             window._stop_pause_recording()
             window._stop_recording()
             app_helpers.discard_window(window, recorder_root)
-            controller.exit()
+            app_helpers.close_controller(controller)
 
 
 def body_texts(body):
diff --git a/tests/test_logo_mark.py b/tests/test_logo_mark.py
index c1ead25..f764944 100644
--- a/tests/test_logo_mark.py
+++ b/tests/test_logo_mark.py
@@ -36,8 +36,9 @@ def assert_body(pixel, colour, tolerance=3):
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -58,7 +59,7 @@ def animating(monkeypatch, tmp_path, model, windows):
     try:
         yield window, controller, window_module
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def widget_texts(widget):
@@ -673,7 +674,7 @@ def test_a_vanished_logo_does_not_break_the_about_card(tmp_path, model,
             assert window.about_logo_label is None
             assert window.about_developer_image is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- shipping the two PNGs ------------------------------------------------
diff --git a/tests/test_mic_picker.py b/tests/test_mic_picker.py
index ee92a29..1a9c9b5 100644
--- a/tests/test_mic_picker.py
+++ b/tests/test_mic_picker.py
@@ -287,9 +287,9 @@ def test_a_saved_name_round_trips_through_the_file(tmp_path):
 # ---- the picker in the window --------------------------------------------
 
 @pytest.fixture(scope="session")
-def mic_root():
-    """ONE withdrawn CTk root for this module (a fresh interpreter per test flakes)."""
-    return app_helpers.tk_root()
+def mic_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -320,7 +320,7 @@ def test_the_picker_lists_the_default_and_every_input_name_once(tmp_path, model,
         assert len(values) == len(set(values))
         assert window.mic_menu.get() == MIC_DEFAULT      # the saved null
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_picker_preselects_the_saved_name(tmp_path, model, windows):
@@ -339,7 +339,7 @@ def test_the_picker_preselects_the_saved_name(tmp_path, model, windows):
         assert window.mic_menu.get() == name
         assert name in window.mic_menu.cget("values")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, model,
@@ -377,7 +377,7 @@ def test_a_missing_saved_name_shows_not_connected_and_apply_keeps_it(tmp_path, m
         assert written(path)["mic_device"] == saved
         assert window.mic_message == ""                      # a clean apply
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_legacy_index_is_shown_as_a_label_and_apply_keeps_it(tmp_path, model,
@@ -403,7 +403,7 @@ def test_a_legacy_index_is_shown_as_a_label_and_apply_keeps_it(tmp_path, model,
 
         assert written(path)["mic_device"] == 4
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_apply_while_listening_restarts_one_listener_with_that_microphone(tmp_path,
@@ -437,7 +437,7 @@ def test_apply_while_listening_restarts_one_listener_with_that_microphone(tmp_pa
         assert config.mic_device == name
         assert seen_device(config) == index                 # resolved at start
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_missing_microphone_warns_and_the_run_uses_the_default(monkeypatch):
@@ -483,7 +483,7 @@ def test_a_phraseless_warning_reaches_the_status_tab_and_the_tooltip(tmp_path,
         assert controller.snapshot()["warnings"][1] == (
             "discord clip that: ignoring this command")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, windows,
@@ -543,7 +543,7 @@ def test_refresh_rereads_the_device_list_off_the_tk_thread(tmp_path, model, wind
         assert controller.listening is True
         assert len(app_helpers.listener_threads()) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the host API and PortAudio's fixed device list -----------------------
@@ -639,7 +639,7 @@ def test_refresh_stops_the_stream_before_it_reinitializes_portaudio(
         assert controller.listening is True
         assert len(app_helpers.listener_threads()) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_refresh_terminates_and_reinitializes_portaudio_once(
@@ -675,7 +675,7 @@ def test_refresh_terminates_and_reinitializes_portaudio_once(
         assert counts == {"terminate": 1, "initialize": 1}
         assert window.mic_message == "microphones refreshed"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_refresh_while_paused_never_starts_the_listener(tmp_path, model, windows):
@@ -696,7 +696,7 @@ def test_refresh_while_paused_never_starts_the_listener(tmp_path, model, windows
         assert app_helpers.listener_threads() == []
         assert window.mic_names == input_device_names()
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
@@ -727,7 +727,7 @@ def test_refresh_keeps_an_unapplied_pick_and_a_mic_apply_clears_the_notice(
         assert written(path)["mic_device"] == name
         assert window.mic_message == ""        # the old notice is stale
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows):
@@ -754,7 +754,7 @@ def test_a_microphone_apply_keeps_an_open_command_draft(tmp_path, model, windows
         assert window.hotkey_var.get() == "ctrl+shift+k"
         assert written(path)["commands"] == ONE_COMMAND
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the console wrapper, the other consumer of a warning ----------------
@@ -816,7 +816,7 @@ def test_a_pick_of_the_device_in_use_starts_no_apply(tmp_path, model, windows):
         assert path.read_text(encoding="utf-8") == before
         assert window.apply_message == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_pick_while_paused_saves_the_file_and_keeps_it_paused(tmp_path, model,
@@ -842,7 +842,7 @@ def test_a_pick_while_paused_saves_the_file_and_keeps_it_paused(tmp_path, model,
         assert controller.snapshot()["state"] == "paused"
         assert app_helpers.listener_threads() == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab(
@@ -886,7 +886,7 @@ def test_MICERR_REG_failed_mic_save_shows_its_error_on_the_settings_tab(
         assert controller.snapshot()["state"] == "paused"
         assert app_helpers.listener_threads() == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_failed_mic_save_while_listening_does_not_restart_the_run(
@@ -930,4 +930,4 @@ def test_a_failed_mic_save_while_listening_does_not_restart_the_run(
         assert len(threads) == 1
         assert threads[0] is running               # never restarted
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_pause_hotkey.py b/tests/test_pause_hotkey.py
index 59bfc17..25f389e 100644
--- a/tests/test_pause_hotkey.py
+++ b/tests/test_pause_hotkey.py
@@ -174,12 +174,12 @@ def test_pause_hotkey_loads_registers_and_toggles_ITEM12_REG(tmp_path, model):
         assert made[0].stop_calls == 0, "the resume replaced the hotkey"
         assert made[0].registered is True
 
-        controller.exit()
+        app_helpers.close_controller(controller)
         assert made[0].registered is False, "exit() did not unregister"
         assert made[0].stop_calls == 1
         assert controller.snapshot()["pause_hotkey"] == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- parse_pause_hotkey -----------------------------------------------------
@@ -333,7 +333,7 @@ def test_changing_only_pause_hotkey_swaps_the_registration(tmp_path, model):
         assert made[1].registered is True
         assert controller.snapshot()["pause_hotkey"] == "f9"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
     assert made[1].registered is False, "exit() left the hotkey registered"
     assert made[1].stop_calls == 1
 
@@ -364,7 +364,7 @@ def test_clearing_pause_hotkey_unregisters_without_error(tmp_path, model):
         assert json.loads(path.read_text(encoding="utf-8"))[
             "pause_hotkey"] == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_refused_registration_is_reported_not_raised(tmp_path, model):
@@ -393,7 +393,7 @@ def test_a_refused_registration_is_reported_not_raised(tmp_path, model):
         assert len(made) == 2, "a refused registration is retried on a start"
         assert made[1].registered is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_ensure_settings_ready_registers_the_hotkey_without_a_listener(tmp_path):
@@ -423,7 +423,7 @@ def test_ensure_settings_ready_registers_the_hotkey_without_a_listener(tmp_path)
         controller.ensure_settings_ready()   # loaded once: no second hotkey
         assert len(made) == 1
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
     assert made[0].registered is False, "exit() left the hotkey registered"
 
 
diff --git a/tests/test_pause_hotkey_cue.py b/tests/test_pause_hotkey_cue.py
index 2c6e265..de4d7be 100644
--- a/tests/test_pause_hotkey_cue.py
+++ b/tests/test_pause_hotkey_cue.py
@@ -149,7 +149,7 @@ def test_V3_14_PAUSE_CUE_REG_the_hotkey_plays_a_falling_then_rising_cue(
                 f"resume played {player.calls!r}")
         assert player.threads == ["vcv-sound", "vcv-sound"]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_switch_off_plays_no_pause_or_resume_cue(tmp_path, model):
@@ -168,7 +168,7 @@ def test_the_switch_off_plays_no_pause_or_resume_cue(tmp_path, model):
         assert app_helpers.wait_until(lambda: controller.listening)
         assert player.calls == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_rising_and_falling_wavs_are_distinct_150_ms_cues():
diff --git a/tests/test_pause_hotkey_recorder.py b/tests/test_pause_hotkey_recorder.py
index c25ebd7..cb90d89 100644
--- a/tests/test_pause_hotkey_recorder.py
+++ b/tests/test_pause_hotkey_recorder.py
@@ -187,7 +187,7 @@ def make_window(recorder_root, tmp_path, model):
             window._stop_pause_recording()      # never leave a root binding
             window._stop_recording()
             app_helpers.discard_window(window, recorder_root)
-            controller.exit()
+            app_helpers.close_controller(controller)
 
 
 # ---- the row's two modes -------------------------------------------------
diff --git a/tests/test_pause_hotkey_ui.py b/tests/test_pause_hotkey_ui.py
index aa32975..8e598be 100644
--- a/tests/test_pause_hotkey_ui.py
+++ b/tests/test_pause_hotkey_ui.py
@@ -106,9 +106,9 @@ def require_row(window):
 
 
 @pytest.fixture(scope="session")
-def settings_root():
-    """ONE withdrawn CTk root for this module."""
-    return app_helpers.tk_root()
+def settings_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -140,7 +140,7 @@ def test_a_window_apply_preserves_the_saved_pause_hotkey_ITEM13_REG(
         assert controller.snapshot()["pause_hotkey"] == "ctrl+alt+p"
         assert made[0].registered is True
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the row ------------------------------------------------------------
@@ -161,7 +161,7 @@ def test_the_row_shows_the_saved_hotkey_and_its_wording(tmp_path, model, windows
         assert window.pause_hotkey_clear_button.cget("text") == "Clear"
         assert window.pause_hotkey_message_label.cget("text") == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener(
@@ -189,7 +189,7 @@ def test_saving_a_valid_hotkey_persists_it_without_restarting_the_listener(
         assert made[0].registered is True
         assert len(starts) == 1, "a pause-hotkey-only save restarted the listener"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_clear_persists_and_unregisters(tmp_path, model, windows):
@@ -212,7 +212,7 @@ def test_clear_persists_and_unregisters(tmp_path, model, windows):
         assert made[0].stop_calls >= 1
         assert window.pause_hotkey_var.get() == ""
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_invalid_input_shows_the_parser_error_and_saves_nothing(
@@ -238,7 +238,7 @@ def test_invalid_input_shows_the_parser_error_and_saves_nothing(
             assert path.read_bytes() == before
             assert controller.editor_state()["pause_hotkey"] == "ctrl+alt+p"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_refused_registration_is_surfaced_on_the_row(tmp_path, model, windows):
@@ -256,4 +256,4 @@ def test_a_refused_registration_is_surfaced_on_the_row(tmp_path, model, windows)
         assert "could not register pause hotkey" in text
         assert window.pause_hotkey_message_label.cget("text_color") == ui_theme.BAD
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
diff --git a/tests/test_settings_tab.py b/tests/test_settings_tab.py
index 4ad0400..4a455d7 100644
--- a/tests/test_settings_tab.py
+++ b/tests/test_settings_tab.py
@@ -76,9 +76,9 @@ def open_settings_tab(window):
 
 
 @pytest.fixture(scope="session")
-def settings_root():
-    """ONE withdrawn CTk root for this module (a fresh interpreter per test flakes)."""
-    return app_helpers.tk_root()
+def settings_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -116,7 +116,7 @@ def test_the_three_cards_carry_the_design_titles_and_subtitles(tmp_path, model,
                              "pause_hotkey": "Toggle listening from anywhere "
                                              "(empty = off)"}
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
@@ -149,7 +149,7 @@ def test_the_about_card_shows_the_version_and_the_real_model(tmp_path, model,
         window.open_settings_folder_clicked()
         assert opened == [os.path.dirname(str(path))]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_path_ellipsis_is_measured_in_pixels(tmp_path, model, windows):
@@ -172,7 +172,7 @@ def test_the_path_ellipsis_is_measured_in_pixels(tmp_path, model, windows):
         assert font.measure(shown) <= window_module.ABOUT_PATH_WIDTH
         assert long_text.startswith(shown[:-1])
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- General: sound on trigger ------------------------------------------
@@ -203,7 +203,7 @@ def test_the_sound_switch_follows_the_file_and_saves_through_the_one_apply(
         assert written(path)["sound_on_trigger"] is True
         assert controller.sound_on_trigger is True
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_sound_pick_over_a_broken_file_is_put_back_and_explained(
@@ -227,7 +227,7 @@ def test_a_sound_pick_over_a_broken_file_is_put_back_and_explained(
             window_module.SOUND_BROKEN_SETTINGS)
         assert path.read_text(encoding="utf-8") == "{not json"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the Test button (v2-07) --------------------------------------------
@@ -261,7 +261,7 @@ def test_the_sound_test_button_plays_the_cue_once_off_the_tk_thread(
         assert player.threads == ["vcv-sound"]
         assert threading.main_thread().name not in player.threads
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_failed_sound_test_explains_itself_in_the_sound_notice(
@@ -286,7 +286,7 @@ def test_a_failed_sound_test_explains_itself_in_the_sound_notice(
         assert window.sound_notice_label.cget("text") == "sound: no sound device"
         assert controller.sound_test_error is None       # shown, then cleared
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
@@ -320,7 +320,7 @@ def test_the_sound_test_button_never_blocks_the_tk_thread(tmp_path, model,
         assert player.finished.wait(5.0), "the released cue never finished"
     finally:
         release.set()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the meter -----------------------------------------------------------
@@ -367,7 +367,7 @@ def test_the_settings_meter_polls_only_while_its_tab_is_visible(tmp_path, model,
         assert len(calls) == 1
         assert abs(window.level_bar.get() - 0.6) < 1e-6
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- opening the tab costs no model load and no registry read -----------
@@ -411,5 +411,5 @@ def test_opening_settings_loads_the_file_without_the_model_or_the_run_key(
         assert touched == []
         assert appdata_reads == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
         window.close()
diff --git a/tests/test_smooth_meter.py b/tests/test_smooth_meter.py
index 04b4af7..9420a42 100644
--- a/tests/test_smooth_meter.py
+++ b/tests/test_smooth_meter.py
@@ -277,8 +277,9 @@ def make_quiet_controller(settings_path, model):
 
 
 @pytest.fixture(scope="session")
-def meter_root():
-    return app_helpers.tk_root()
+def meter_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -289,7 +290,7 @@ def meter(tmp_path, model, meter_root):
         yield window, controller
     finally:
         app_helpers.discard_window(window, meter_root)
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 @pytest.mark.parametrize("render_name,bar_name", (
diff --git a/tests/test_sound.py b/tests/test_sound.py
index cbb2282..7c0bd6f 100644
--- a/tests/test_sound.py
+++ b/tests/test_sound.py
@@ -103,7 +103,7 @@ def test_V2_04_SOUND_REG_a_fired_wav_calls_the_player_once(tmp_path, model):
             "the fired command played no click")
         time.sleep(0.2)                        # room for a second, wrong, click
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
     assert player.calls == ["vcv-sound"]
     assert controller.sound_on_trigger is True
@@ -121,7 +121,7 @@ def test_the_switch_off_plays_nothing(tmp_path, model):
         time.sleep(0.3)
         assert player.calls == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_cooldown_repeat_plays_nothing_extra(tmp_path, model):
@@ -139,7 +139,7 @@ def test_a_cooldown_repeat_plays_nothing_extra(tmp_path, model):
         time.sleep(0.3)
         assert player.calls == ["vcv-sound"]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_an_ignored_event_plays_nothing(tmp_path, model):
@@ -158,7 +158,7 @@ def test_an_ignored_event_plays_nothing(tmp_path, model):
         assert controller.history[0]["outcome"].startswith("ignored")
         assert player.calls == []
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_blocked_player_does_not_delay_the_next_recognition(tmp_path, model):
@@ -191,7 +191,7 @@ def test_a_blocked_player_does_not_delay_the_next_recognition(tmp_path, model):
         assert player.calls == ["vcv-sound"]
     finally:
         release.set()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_player_error_is_logged_once_and_never_breaks_the_dispatch(
@@ -218,7 +218,7 @@ def test_a_player_error_is_logged_once_and_never_breaks_the_dispatch(
                         if line.startswith("sound: ")]
         assert len(sound_errors) == 1, controller.errors
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the WAV itself ------------------------------------------------------
diff --git a/tests/test_suite_hygiene.py b/tests/test_suite_hygiene.py
new file mode 100644
index 0000000..ffda4bf
--- /dev/null
+++ b/tests/test_suite_hygiene.py
@@ -0,0 +1,46 @@
+"""Static guard on the suite's ONE shared Tk root (v3-18 test hygiene).
+
+Each test module used to build its own session-scoped CTk root: 18 Tcl
+interpreters per run and the measured intermittent `Can't find a usable
+init.tcl` flake. The session now shares the single root from
+tests/conftest.py; a new module that calls `app_helpers.tk_root()` (or
+`customtkinter.CTk()`) would silently grow the interpreter count again.
+
+The three recorder modules keep their own MODULE-scoped MAPPED 1x1 root
+(L27/L56: a mapped root breaks the withdrawn-root assumption), so they are
+the documented exception.
+"""
+
+import ast
+from pathlib import Path
+
+TESTS = Path(__file__).parent
+MAPPED_ROOT_MODULES = {
+    "test_commands_recorder.py",
+    "test_hotkey_recorder_keys.py",
+    "test_pause_hotkey_recorder.py",
+}
+
+
+def _creates_a_tk_root(path):
+    """Does this test module CALL a Tk root constructor anywhere?"""
+    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
+    for node in ast.walk(tree):
+        if not isinstance(node, ast.Call):
+            continue
+        func = node.func
+        name = func.attr if isinstance(func, ast.Attribute) else getattr(
+            func, "id", "")
+        if name in ("tk_root", "Tk", "CTk"):
+            return True
+    return False
+
+
+def test_V3_18_SUITE_REG_no_test_module_builds_its_own_session_root():
+    """REGRESSION: V3_18_SUITE_REG - only conftest.py and the mapped recorders."""
+    offenders = sorted(
+        path.name for path in TESTS.glob("test_*.py")
+        if path.name not in MAPPED_ROOT_MODULES and _creates_a_tk_root(path))
+    assert offenders == [], (
+        "these test modules build their own Tk root instead of using the "
+        f"session shared_root fixture: {offenders}")
diff --git a/tests/test_tray.py b/tests/test_tray.py
index ffeabdc..ba10d85 100644
--- a/tests/test_tray.py
+++ b/tests/test_tray.py
@@ -19,7 +19,7 @@ IMAGES = tray_module.IMAGES
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture
@@ -173,7 +173,7 @@ def test_tray_follows_a_listener_that_ends_on_its_own(tmp_path, model):
     finally:
         if tray is not None:
             tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_stop_without_run_is_safe(controller):
diff --git a/tests/test_ui_shell.py b/tests/test_ui_shell.py
index c706d5e..7f2bb9c 100644
--- a/tests/test_ui_shell.py
+++ b/tests/test_ui_shell.py
@@ -91,9 +91,9 @@ def select_tab(window, index):
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    """ONE CTk root for this module: never mapped, destroyed with the session."""
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -162,7 +162,7 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
                        and window.header_title.cget("text") == "Listening")
         assert window.status_text == controller.status_text
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
     # an error state: the bad title/subtitle, the red V, the switch DISABLED
     bad_path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
@@ -210,7 +210,7 @@ def test_the_header_shows_the_state_and_the_switch_follows_it(tmp_path, model,
         finally:
             tray.stop()
     finally:
-        error_controller.exit()
+        app_helpers.close_controller(error_controller)
 
 
 # ---- the segmented tabs ---------------------------------------------------
@@ -266,7 +266,7 @@ def test_the_segmented_tabs_swap_the_panels_and_count_the_commands(tmp_path, mod
         assert window.current_tab == window_module.COMMANDS_TAB
         assert window.commands_tab.grid_info() != {}
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the design tokens on the real widget tree ----------------------------
@@ -290,7 +290,7 @@ def test_the_segmented_control_starts_on_the_activity_segment(tmp_path, model,
         assert window.tabs.get() == window_module.ACTIVITY_TAB
         assert window.activity_tab.grid_info() != {}
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
@@ -328,7 +328,7 @@ def test_the_shell_paints_the_design_tokens(tmp_path, model, windows):
         assert window.theme_selector.cget("corner_radius") == tokens.RADIUS_S
         assert window.add_button.cget("hover_color") == tokens.ACCENT_2
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the theme ------------------------------------------------------------
@@ -361,7 +361,7 @@ def test_the_theme_is_dark_by_default_and_light_is_applied_and_saved(tmp_path, m
         assert editor_helpers.save_form(window, controller) == ""
         assert json.loads(path.read_text(encoding="utf-8"))["theme"] == "light"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_saved_light_theme_is_applied_when_the_settings_load(tmp_path, model,
@@ -383,7 +383,7 @@ def test_a_saved_light_theme_is_applied_when_the_settings_load(tmp_path, model,
         assert window.theme_selector.get() == "Light"
         assert customtkinter.get_appearance_mode() == "Light"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_old_settings_load_as_dark_and_an_invalid_theme_as_dark_plus_one_error(
@@ -441,7 +441,7 @@ def test_a_theme_pick_that_cannot_be_saved_is_put_back_and_reported(tmp_path, mo
         assert path.read_text(encoding="utf-8") == "{ this is not json"
         assert window.apply_running is False
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the logo -------------------------------------------------------------
diff --git a/tests/test_window.py b/tests/test_window.py
index c06321b..19cff13 100644
--- a/tests/test_window.py
+++ b/tests/test_window.py
@@ -50,13 +50,13 @@ write_settings = app_helpers.write_settings
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    """ONE CTk root for the session: a fresh Tcl interpreter per test flaked."""
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
@@ -116,7 +116,7 @@ def test_window_lists_every_command_from_settings(tmp_path, model, windows):
         assert "90% min" in rows[0] and "3 s cooldown" in rows[0]
         assert all(row.strip() for row in rows)
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_window_says_so_before_any_command_is_loaded(controller, windows):
@@ -158,7 +158,7 @@ def test_an_unchanged_recent_list_is_not_rebuilt(tmp_path, model, windows):
 
         assert [id(row["frame"]) for row in window.recent_rows] == first
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_an_idle_drain_reads_no_state(controller, windows):
@@ -206,7 +206,7 @@ def test_a_trigger_shows_the_newest_recent_row_as_fired(tmp_path, model, windows
         assert chip.itemcget("chip_text", "fill") == ui_theme.OK[mode]
         assert row["phrase"].cget("fg") == ui_theme.TEXT[mode]
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_cooldown_repeat_shows_as_an_ignored_row(tmp_path, model, windows):
@@ -237,7 +237,7 @@ def test_a_cooldown_repeat_shows_as_an_ignored_row(tmp_path, model, windows):
         assert (rows[1]["chip"].canvas.itemcget("chip_text", "text")
                 == "Pressed Alt+C")
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_only_the_last_twenty_history_entries_are_shown(controller, windows):
@@ -269,7 +269,7 @@ def test_the_banners_are_hidden_until_there_is_something_to_say(tmp_path, model,
         window.drain()
         assert window.banner_texts == []
     finally:
-        empty.exit()
+        app_helpers.close_controller(empty)
 
     unknown = write_settings(tmp_path / "unknown.json", [
         {"phrase": "zorbnic clip that", "hotkey": "alt+c",
@@ -287,7 +287,7 @@ def test_the_banners_are_hidden_until_there_is_something_to_say(tmp_path, model,
         assert any("no command left" in text for text in texts), texts
         assert any(text.startswith("Listening stopped.") for text in texts), texts
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- state agreement and the thread rule (L19) ----------------------------
@@ -310,7 +310,7 @@ def test_status_agrees_after_a_listener_ends_on_its_own(tmp_path, model, windows
         assert "paused (listener ended)" in window.status_text
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_status_agrees_after_an_error(tmp_path, model, windows):
@@ -334,7 +334,7 @@ def test_status_agrees_after_an_error(tmp_path, model, windows):
         assert window.mark_colour == (239, 93, 93, 255)
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_switch_click_returns_at_once_and_follows_the_state(controller, windows,
@@ -388,7 +388,7 @@ def test_the_switch_click_returns_at_once_and_follows_the_state(controller, wind
         assert tray.icon.title == controller.tooltip[:tray_module.TITLE_MAX]
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_switch_follows_a_refused_start(tmp_path, model, windows, monkeypatch):
@@ -434,7 +434,7 @@ def test_the_switch_follows_a_refused_start(tmp_path, model, windows, monkeypatc
     finally:
         controller_module.JOIN_TIMEOUT = real_join_timeout
         app_helpers.release_stuck(controller)
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_worker_thread_requests_only_queue(tmp_path, model, windows):
@@ -483,7 +483,7 @@ def test_worker_thread_requests_only_queue(tmp_path, model, windows):
         assert window.listening_switch.get() == 1
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- close hides, exit ends everything ------------------------------------
@@ -517,7 +517,7 @@ def test_the_close_button_hides_the_window_and_keeps_listening(controller, windo
         window.root.wm_geometry(saved_geometry)
         window.root.attributes("-alpha", 0.0)
         window.root.withdraw()
-    controller.exit()
+    app_helpers.close_controller(controller)
 
 
 def test_the_exit_request_ends_every_thread_and_destroys_the_root(controller, windows):
@@ -574,7 +574,7 @@ def test_the_switch_reason_names_another_copy(autostart_test_key, tmp_path, mode
         assert "points at another copy" in text
         assert other in text
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_failed_write_shows_why_next_to_the_switch(autostart_test_key, tmp_path,
@@ -608,7 +608,7 @@ def test_a_failed_write_shows_why_next_to_the_switch(autostart_test_key, tmp_pat
         assert "access denied" in window.autostart_reason_label.cget("text")
         assert window.autostart_switch.get() == 0, "the switch follows the registry"
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the App section: Start with Windows ----------------------------------
@@ -689,7 +689,7 @@ def test_the_autostart_switch_follows_the_registry_both_ways(
         assert app_helpers.wait_until(off, timeout=5), "the switch never followed"
         assert controller.snapshot()["autostart_message"] is None
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_a_tray_side_toggle_shows_in_the_window_switch(
@@ -730,7 +730,7 @@ def test_a_tray_side_toggle_shows_in_the_window_switch(
                                     key_path=autostart_test_key) is True
     finally:
         tray.stop()
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_the_autostart_switch_is_disabled_from_source(controller, windows):
diff --git a/tests/test_window_polish.py b/tests/test_window_polish.py
index 1be063f..e357c20 100644
--- a/tests/test_window_polish.py
+++ b/tests/test_window_polish.py
@@ -32,15 +32,16 @@ write_settings = app_helpers.write_settings
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture
diff --git a/tests/test_window_responsiveness.py b/tests/test_window_responsiveness.py
index 3cea277..7c38ecc 100644
--- a/tests/test_window_responsiveness.py
+++ b/tests/test_window_responsiveness.py
@@ -50,15 +50,16 @@ write_settings = app_helpers.write_settings
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture
@@ -315,7 +316,7 @@ def test_every_tab_wheel_step_is_os_like(tmp_path, model, windows):
         assert measured == 3
     finally:
         window.close()
-        controller.exit()
+        app_helpers.close_controller(controller)
         ctk.set_appearance_mode("dark")
 
 
@@ -835,7 +836,7 @@ def test_a_theme_change_saves_the_file_and_starts_no_listener(tmp_path, model,
         # window shows RESTART_MESSAGE: the apply's own result must be clean too.
         assert window.apply_message == "", window.apply_message
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
         ctk.set_appearance_mode("dark")
 
 
@@ -879,7 +880,7 @@ def test_a_retry_after_a_failed_restart_still_starts_the_run(tmp_path, model,
     finally:
         controller_module.JOIN_TIMEOUT = real_join_timeout
         app_helpers.release_stuck(controller)
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 # ---- the 100 ms drain neither re-enters nor re-arms twice -------------------
diff --git a/tests/test_window_switch_ring.py b/tests/test_window_switch_ring.py
index b8ee404..909ffa9 100644
--- a/tests/test_window_switch_ring.py
+++ b/tests/test_window_switch_ring.py
@@ -33,15 +33,16 @@ write_settings = app_helpers.write_settings
 
 
 @pytest.fixture(scope="session")
-def shared_root():
-    return app_helpers.tk_root()
+def shared_root(shared_root):
+    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
+    return shared_root
 
 
 @pytest.fixture
 def controller(tmp_path, model):
     made = app_helpers.make_controller(tmp_path / "settings.json", model)
     yield made
-    made.exit()
+    app_helpers.close_controller(made)
 
 
 @pytest.fixture
@@ -275,7 +276,7 @@ def test_the_ring_survives_a_refused_sound_toggle_that_reverts(tmp_path, model,
         assert_ring(window.sound_switch, "light" if ctk.get_appearance_mode()
                     == "Light" else "dark", False)
     finally:
-        controller.exit()
+        app_helpers.close_controller(controller)
 
 
 def test_hover_keeps_the_ring_and_the_knob_colour(controller, windows):
```

## Gate 1 decision (Architect)

APPROVE — proceed with the test-only speedup plan (shared session root + fast teardown helper + shared-window reuse/folding) with the guardrails below.

Notes for the builder:
1. **Answer to Question for Architect**: Yes — proceed with cutting suite wall time below 390 s rather than punting to a limit raise. Prefer **class- or module-scoped shared window fixtures** (keeping each `def test_*` as its own test case) wherever read-only or cleanly resettable window tests share the same setup. Where stateful reuse or parametrized folding onto one window is cleaner (e.g. `test_actions_ui`'s per-type save test), folding same-setup assertions onto one window is acceptable provided:
   - Every assertion is preserved verbatim (no assertion dropped or weakened).
   - **No `REGRESSION` test (`*_REG_*`) is deleted, renamed, or merged away**: every `REGRESSION` test keeps its own test function name (it may use a shared fixture if read-only, or its own window if stateful).
   - No test is deleted without the F117 throwaway-worktree mutation proof.
   - Every fold/shared-window change is listed in the result alongside before/after serial wall time (`py -3 -m pytest -q`), collected test count, and test lines changed.
2. **`TEST-ONLY: true` regression rule**: Keep `REGRESSION: none (test-only fix)` in the builder result per `item.md` (do not emit a fail-before `REGRESSION` line). If you add a static hygiene check in `tests/test_suite_hygiene.py`, guard only the session-root rule (only `tests/conftest.py` and the 3 mapped-recorder modules create a Tk root) — do **not** ban direct `.exit()` calls across `tests/**`.
3. **`app_helpers.close_controller(controller)` scope and race**:
   - Use `close_controller(controller)` only in test teardown/`finally` cleanup, **not** in tests whose subject under test is `AppController.exit()` itself (those must keep calling `controller.exit()` directly so production exit behavior stays covered).
   - Avoid the wake race on a listening controller: if `{"type": "level"}` is queued before `stop_listener()` finishes, `_dispatch` can consume it before `_done.set()` runs and still idle out `POLL_TIMEOUT`. Stop the listener first (or set `_done` / wake right before joining) inside `close_controller` only for teardown, and verify with a quick probe on both idle and listening controllers.
4. **Mapped-recorder isolation**: Keep `test_commands_recorder.py`, `test_hotkey_recorder_keys.py`, and `test_pause_hotkey_recorder.py` on their own module-scoped mapped 1x1 roots — never move them onto the withdrawn session `shared_root` (L27/L56).
5. **Scope and runtime budget**: Only `A`/`M` under `tests/**` (no product files, no whole-file deletion/rename/copy). Run targeted per-file pytest checks while editing and keep full-suite serial runs to the minimum needed so the role stays well inside the 1750 s limit.

How to use these notes as the auditor: the Gate 1 notes above (including a dated AMENDMENT) define the APPROVED scope. Audit the work against the item AND these notes together; a note that contradicts the item is a finding to REPORT, not a reason to REJECT work that obeys the notes.

## Lessons (binding — .forge/lessons.md)

# DiscordClipVoice lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
- L42 NEVER mutation-test a guard that protects the REAL system against the real system: a v1-03 auditor removed the
  `DeleteKey` name check and its test DELETED the user's whole HKCU Run key (11 autostart values; restored by hand).
  `winreg.DeleteKey(<KEY_READ handle>, child)` deletes anyway. Guard tests use a nonexistent canary under the guarded
  name; a role saves the real state before ANY real-system probe. (v1-03 auditor)
- L46 `--quit` success = the app's quit-event handle closed after the mutex was released; close every `OpenEventW`
  probe handle. Tests must pass TEST-ONLY lock, quit-event, AppId and Run-value names to anything that could reach the
  user's real app. A delete requirement needs its own positive test; "state unchanged" proves only non-interference.
  (v2-00 auditors)
- L56 CTk class flags change more than their target: `_deactivate_windows_window_header_manipulation` also skips CTk's
  constructor withdraw, and `iconbitmap()` is the first call that MAPS a `normal` root: withdraw right after creation and
  pin the state AT that first mapping call (a post-construction pin is vacuous). Set class flags on `type(root)` (the
  test fixture swaps `ctk.CTk` for a factory). Restore geometry with `wm_geometry(saved)` (CTk re-scales ×1.25). (v3-01)
- L57 A test that builds its own AppController calls `exit()` in a `finally` (vcv-dispatch outlives the window). An
  instance patch never sees a library's `super().method()`. A skip-restart guard compares against the config the RUNNING
  run started with and clears "pending" on a user pause. Branch on EVERY wm state (normal/iconic/withdrawn/zoomed). (v3-01)
- L59 Prefer a deterministic count (appearance observers, Tk windows) to a same-run timing ratio when the work is countable:
  a theme ratio spiked to 2.22 under load and escalated v3-03. CTkSwitch's default border_width=3 paints a ring in the
  parent bg (knob overhangs onto the card) — use 0. A Tk canvas moves embedded windows only on the next idle pass. (v3-03)
- L60 CTkSwitch: the knob is always switch_height tall; `border_width` insets only the track — an inset knob needs a `_draw`
  override (private API). aa-circle radii are ints and scale-truncated; test the VISIBLE glyph via `canvas.bbox`. Test 125 %
  as `1.25 / window_dpi_scaling_dict[root]`. (v3-04)
- L61 Animation items: pin BOTH directions of a transition with intermediate frames; count live Tk `after` jobs whose script
  names the tick (not `_anim_job is None`) across forward/reverse/hide; cancel before arming at EVERY scheduling site
  (grep them). Pre-render frames at size × DPI scaling and swap cached CTkImages (0.09 ms/frame). (v3-05)
- L62 A rendered image needs a widget read-back pin (`label.cget("image")`); probe EVERY stroke of a mark. Strict pixel
  probes belong at 256 px (LANCZOS downscale rings RGB near alpha edges at 24/64 px: keep body pins ≥4 px from strokes).
  A REG whose pre-fix failure is a missing NEW attribute proves nothing: assert a pre-existing observable. Restore a removed pin in place. (v3-05, v3-06)
- L63 A new product module must join THREE lists in the same change: `self_test._check_imports`, `tests/test_packaging.py`
  `PRODUCT_MODULES` and `LOCAL_MODULES`. A new `Command` field is emitted by `asdict` and breaks `ONE_COMMAND` exact-JSON pins. (v3-10)
- L64 CTk scales `pady`/`padx` at `grid()` time: pin `grid_info()["pady"]` via `widget._apply_widget_scaling(n)` (DPI-safe).
  Use `grid_remove()` / `grid()` to hide/show inline panels without row renumbering. (v3-11)
- L65 Thread every new `Settings` field through `window.py` `_start_apply` `settings.Settings(...)` or window applies reset it.
  `AppController._start_locked` resets `self.errors`, so re-append runtime errors (e.g. hotkey failures) after it. (v3-12)
- L66 Cache `(hotkey, mode, armed)` in drain-rendered recorders so keycaps don't churn ~10x/s; tear down armed recorders
  before `discard_window` on a shared root so `<KeyPress>` bindings don't leak across tests. (v3-14)
- L67 Resolve injectable seams in function bodies (not def signatures) so conftest monkeypatch works; Win32 `SendInput`
  `INPUT` union needs `MOUSEINPUT` (`sizeof == 40` on 64-bit). New `Command` fields must join BOTH `_form_command` and `_update_form` `by_field`. (v3-15)

## Lessons (binding — runner — the forge-runner repo's .forge/lessons.md)

# forge-runner lessons (curated by the Architect only · read by every role · ≤40 lines · retired → lessons-archive.md)
Area facts live in `docs/manual.md` (versions + hard-won facts). Seeded 2026-10-22 from Anvil's lessons (runner/process ones; source ids kept).

- L6 [Anvil P1-02/04-gate2] Put any `LESSONS PROPOSED` section BEFORE the contract last line (`DONE <sha>` / `VERDICT: …`), or the parse fails.
- L12 [Anvil P1-06/02 · P2-01/01] `cmd | tail` / `| head` hides the exit code ($? = last stage): redirect or `set -o pipefail`.
- L15 [Anvil P1-06/04-auditor-adv] A tracked config overrides new defaults: changing a default means checking/editing the tracked config too.
- L16 [Anvil P1-10/07,08,09] Bun env-less `spawn`/`spawnSync` give children the BOOT-TIME env: runtime `process.env` changes never arrive. Pass `env` explicitly at every spawn site.
- L18 [Anvil P1-08/03, P1-10/04] Fail-before-safe tests import only PRE-EXISTING modules; test a new file behind an existence check that throws a named error.
  The fail-before worktree COPIES your changed test files, so a test-only defect vanishes there: assert on uncopied state (P2-14/04).
  Fail-before is per TEST, not per file: check each new test's pre-fix failure MODE (R3a/06: a fixture in the same diff made one pass vacuously).
  L18-safe without guards: call the NEW arity (bun skips typechecks), drive the CLI via `runRunner`, make new fake modes fall back to a benign default (R2/04, R4/01, R6/04).
  A changed fake (fake-pi.ts — no `test` in its path) is NOT copied to the before-tree: an E2E pin on its new output fails there for the wrong reason; a unit test carries the fail-before (R19/03).
  A load error NO pattern names still counts as a valid fail: a new/renamed Rust crate (fail-before copies only `test` paths, no Cargo.toml)
  fails the whole workspace with `failed to load manifest` = vacuous `fail-before ok` (lrgex v0-03, v0-04b). Read the before output; measure the assertion fail by hand (read-only roles: on a `git archive` copy in OS temp).
  Dependency manifests are not copied either: a test needing a NEW dev-dependency cannot compile in the before tree (lrgex v0-07a2, v0-07a3) — prefer a std route.
- L40 [Anvil P3-04 gate2] Test a flag or filter with a case where the two sets DIFFER (a positive-only test is vacuous). A defensive guard with no assertion of its own can regress silently: pin it.
  Changing a predicate that buckets N items: diff old vs new over the FULL real input set, expect exactly the intended moves (Anvil P3-15/04).
- L44 [Anvil P3-08/04] Stage explicit paths only; never `git add -A` (it commits the runner's `.forge` bookkeeping).
- RL1 [R5/01,04 · R6/05,06,07 · R3b/03,04 · Anvil L26 · R31 g2] A fake validates only the contract it models: accept-anything fakes hid R5a's HTTP 400,
  a fresh-session fake hid R6's `pi -c` bug. Re-check real docs per NEW mode; fakes model real error forms; a FAILED call grades unknown, never empty data, and keeps one bounded line of the tool's own error (R33/01).
- RL2 [R5a/05-09 · R4/04 · R6/05] Pin the WHOLE thing: the full payload to its terminator (a prefix survives the cut it guards), the exact error
  message/exit code for a refusal (`exit != 0` passed pre-fix), the worst case of any property a comment claims. Two-layer budgets: fit by arithmetic at the composer.
  A guard placed BEFORE a step is pinned by asserting the later step's artifacts are ABSENT — a message-only pin survives a guard that fires too late (R8/05).
- RL3 [R3c/01,03 · R5b/01,03] Every new runner-written path under a project's `.forge/` needs an `isRunnerOwned` entry + a test, and terminal flows
  write their own bookkeeping BEFORE their commit (a `finally` after accept/report dirtied the tree and blocked the next item).
  Post-accept bookkeeping goes to a PROJECT-level runner-owned path: the item-folder exemption covers the current id only (git.ts:36-58, R31/01).
- RL4 [R3c/01,03] Turning a `: never` (throw-based) function async breaks every call site that lacks `await`, with no TS error: add awaited helpers instead.
- RL5 [R10/02,03] Removal/cut items: the regression first makes the OLD path SUCCEED through a fake (exit 0 + output written + calls seen), then
  asserts nothing written / exit != 0 / zero calls — without the fake the pre-fix run fails anyway and the test cannot fail.
- RL6 [R11/03,04] A change that widens an input set (more lesson ids, files, questions) can break a consumer by SIZE: re-measure every downstream
  budget (argv ~8191 through a .cmd shim / 32767, decider request ~64k) and run the full suite — logic review cannot see it.
- RL7 [R12/09,10 · R12 gate2] When code later addresses "the newest X" (newest pi session, newest NN file), audit EVERY call that can create an X
  in between, not just the one that failed: R12's glm decider spawn persisted a session that the R6 `pi -c` re-ask would have continued.
- RL8 [R15 2026-10-26, investigator timed out twice] A read-only role NEVER runs the full suite (`bun test` 11-14 min vs a 29-min limit):
  run only the test files you touch; the builder runs the full suite once and the runner's TEST-CMD rerun is the proof.
- RL9 [R15/04,06 auditors] A copy-paste example in a doc (fenced JSON/config) is a deliverable: pin it by parsing it out of the REAL doc
  file (R15's README regex had single backslashes = invalid JSON, crashed at config load). Fail-before copies only `test` paths, so the pin sees the pre-fix doc.
- RL10 [R22/03,04 builder+auditor] Fail-before scans a failing before-run's PLAIN lines for load-error words (only bun's excerpt blocks are skipped since R22):
  pre-fix-failing assertions assert BOOLEANS, and the load-error words (failbefore.ts LOAD_ERROR_RE + project patterns) stay out of test titles and received values;
  an assertion on a whole assignment echoes these lessons too (R29: a toContain on the builder assignment).