"""The Activity tab (v2-02): banners, Last trigger, live level and Recent.

Real CustomTkinter on the pytest main thread with the root WITHDRAWN: no test
here maps the window (L27). The microphone level is exercised through the REAL
Listener on the WAV fixtures with an injected key sender, and through the
controller's own event queue; no microphone is opened and no key is pressed
(tests/conftest.py turns both into a hard failure).

The modules this item ADDS (`widgets`) and the window attributes it adds are
reached through `app_helpers.tray_module` / plain attribute reads, never a
module-level import, so the regression test below still runs on the pre-fix tree
(the runner copies this file there): pre-fix the listener emits no "level" event
at all, which fails as an assertion -- never as a load error (L18).
"""

import json
import queue
import re
import threading
import time

import customtkinter as ctk
import pytest

import app_helpers
from listener import Command, HOTKEY, Listener, PHRASE

ONE_COMMAND = [{"phrase": PHRASE, "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
BAD_COMMAND = [{"phrase": "zorbnic clip that", "hotkey": "alt+c",
                "min_confidence": 0.9, "cooldown_sec": 3}]
MIC_WARNING = "microphone 'Headset' not found, using the Windows default"
PHRASE_WAV_SECONDS = 44160 / 16000


write_settings = app_helpers.write_settings


class Sender:
    """Stand-in for keyboard.press_and_release: records instead of pressing."""

    def __init__(self):
        self.calls = []

    def __call__(self, hotkey):
        self.calls.append(hotkey)


def wav_chunks(name):
    return app_helpers.wav_chunks(name)


def drain(events):
    items = []
    while True:
        try:
            items.append(events.get_nowait())
        except queue.Empty:
            return items


def level_events(model, chunks):
    """Every "level" event one run of `chunks` reported, in order."""
    events = queue.Queue()
    Listener(events=events, send_key=Sender(), audio_source=chunks,
             model=model).run()
    return [event["rms"] for event in drain(events) if event["type"] == "level"]


# ---- fixtures (the same shape as tests/test_window.py) --------------------

@pytest.fixture(scope="session")
def shared_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


def one_command_settings(tmp_path, name="settings.json"):
    """v3-38 (I67): a settings file starts empty, so create its command here."""
    return write_settings(tmp_path / name, ONE_COMMAND)


@pytest.fixture
def controller(tmp_path, model):
    made = app_helpers.make_controller(one_command_settings(tmp_path), model)
    yield made
    app_helpers.close_controller(made)


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


def drained(window, predicate, timeout=10.0):
    """Drain on the main thread until `predicate()` holds."""
    def check():
        window.drain()
        return predicate()

    return app_helpers.wait_until(check, timeout=timeout, step=0.02)


# ---- the regression: the listener reports the input level -----------------

def test_V2_02_LEVEL_REG_reports_the_input_level(model):
    """REGRESSION: V2_02_LEVEL_REG -- a WAV run reports its input level.

    The listener measures each chunk it ALREADY reads and emits
    {"type": "level", "rms": 0..1} at most 10 times per second of audio (the cap
    counts frames, because a fixture decodes ~46x faster than real time). Pre-fix
    it looks at no sample at all, so there is no level event: an assertion, never
    a load error.
    """
    levels = level_events(model, wav_chunks("phrase.wav"))

    assert levels, "the listener reported no input level"
    assert len(levels) <= 10 * PHRASE_WAV_SECONDS, levels
    assert all(0.0 <= level <= 1.0 for level in levels), levels
    # phrase.wav is speech for four chunks and silence for the rest: the level
    # must separate them, and a silent chunk is near zero.
    assert max(levels) > 0.05, levels
    assert min(levels) < 0.01, levels


def test_the_level_events_leave_the_recognition_result_alone(model):
    """Filtering the level events out gives exactly the pre-v2 event sequence."""
    events = queue.Queue()
    sender = Sender()
    Listener(events=events, send_key=sender, audio_source=wav_chunks("phrase.wav"),
             model=model).run()

    kinds = [event["type"] for event in drain(events) if event["type"] != "level"]
    assert kinds == ["listening", "triggered", "stopped"]
    assert sender.calls == ["alt+c"]


def test_the_rate_cap_counts_audio_frames_not_chunks(model):
    """0.05 s chunks would report 20 levels a second; the frame cap holds 10."""
    audio = b"".join(wav_chunks("phrase.wav"))
    small = [audio[start:start + 1600]
             for start in range(0, len(audio), 1600)]   # 800 frames each
    assert len(small) > 10 * PHRASE_WAV_SECONDS     # per chunk would break the cap

    levels = level_events(model, iter(small))

    assert levels, "the split run reported no input level"
    assert len(levels) <= 10 * PHRASE_WAV_SECONDS, (
        f"{len(levels)} levels from {len(small)} chunks exceeds 10/s")
    assert len(levels) < len(small), "one level per chunk: the cap did nothing"


def test_the_level_work_costs_a_small_fraction_of_the_recognizer_chunk(model):
    """The level RMS stays cheap FOR THIS MACHINE: a ratio, not a wall clock.

    The old absolute bound was 1 ms for the stdlib RMS of one real 8000-frame
    chunk. It failed at 1.154 ms under 31 CPU hogs on this PC and at 1.06 ms on
    the release CI, without the work getting worse. The machine-independent
    intent is the SHARE of a recognizer chunk, measured in the SAME run: here
    the level median is 0.566 ms against 8.05 ms in `KaldiRecognizer.
    AcceptWaveform` (7.0 %) idle, and 0.866 ms against 12.32 ms (7.0 %) under
    31 CPU hogs. A slower machine moves both numbers together.

    Both a median ratio and a loose absolute sanity bound (50 ms) are asserted:
    the ratio is the budget, the absolute bound catches a runaway that also
    slows the recognizer enough to hide inside the ratio.
    """
    listener = app_helpers.tray_module("listener")
    chunk = next(iter(wav_chunks("phrase.wav")))
    assert len(chunk) == 16000              # 8000 int16 samples, the mic block
    grammar = json.dumps([PHRASE, "[unk]"])

    def median(values):
        ordered = sorted(values)
        return ordered[len(ordered) // 2]

    level_times = []
    recognizer_times = []
    for _ in range(10):
        started = time.perf_counter()
        level = listener.input_level(chunk)
        level_times.append(time.perf_counter() - started)

        recognizer = listener.KaldiRecognizer(model, 16000, grammar)
        started = time.perf_counter()
        recognizer.AcceptWaveform(chunk)
        recognizer_times.append(time.perf_counter() - started)

    level_median = median(level_times)
    recognizer_median = median(recognizer_times)
    share = level_median / recognizer_median
    print(f"\nlevel work: median {level_median * 1000:.3f} ms, "
          f"recognizer chunk median {recognizer_median * 1000:.2f} ms, "
          f"share {share:.1%}, worst level {max(level_times) * 1000:.2f} ms")

    assert 0.0 < level < 1.0
    assert share < 0.10, (
        f"level work is {share:.1%} of a recognizer chunk "
        f"({level_median * 1000:.3f} ms vs {recognizer_median * 1000:.2f} ms)")
    assert max(level_times) < 0.050, (
        f"worst level tick {max(level_times) * 1000:.2f} ms")


# ---- the controller keeps the latest level, and never notifies ------------

class _QuietRun:
    """A listener that reports nothing: the test drives the event queue itself."""

    def __init__(self, stop_event):
        self.stop_event = stop_event

    def run(self):
        self.stop_event.wait(5.0)


def make_quiet_controller(settings_path, model):
    """A real controller whose run emits no event until the test puts one."""
    controller_module = app_helpers.tray_module("controller")

    def factory(config, events, stop_event):
        return _QuietRun(stop_event)

    controller = controller_module.AppController(settings_path=settings_path,
                                                 listener_factory=factory)
    controller.use_model(model)
    return controller


def test_the_controller_keeps_only_the_latest_level_and_never_notifies(tmp_path,
                                                                      model):
    """levels are data, not state changes: one value kept, zero subscriber calls."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        seen = []
        controller.subscribe(lambda: seen.append(1))

        for level in (0.1, 0.2, 0.3):
            controller.events.put({"type": "level", "rms": level})
        assert app_helpers.wait_until(lambda: controller.level == 0.3)
        time.sleep(0.3)                      # the dispatcher's next poll is idle
        assert controller.level == 0.3, "a level event kept more than the latest"
        assert seen == [], "a level event notified the subscribers"
        assert controller.snapshot()["level"] == 0.3
        assert controller.snapshot()["history"] == ()

        # A stop clears it: the meter reads "off" while paused.
        assert controller.stop_listener() is True
        assert controller.level is None
    finally:
        app_helpers.close_controller(controller)


def test_an_error_event_clears_the_level(tmp_path, model):
    """A dead stream must not leave the meter showing the last level it had."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        controller.events.put({"type": "level", "rms": 0.4})
        assert app_helpers.wait_until(lambda: controller.level == 0.4)

        controller.events.put({"type": "error", "message": "audio device lost"})

        assert app_helpers.wait_until(lambda: controller.state == "error")
        assert controller.level is None
    finally:
        app_helpers.close_controller(controller)


def test_clear_history_empties_only_the_history(tmp_path, model):
    """The Recent card's Clear: the rows go, the rest of the state stays."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        controller.events.put({"type": "triggered", "phrase": PHRASE,
                               "hotkey": "alt+c", "confidence": 1.0})
        assert app_helpers.wait_until(lambda: len(controller.snapshot()["history"]) == 1)

        controller.clear_history()

        assert controller.snapshot()["history"] == ()
        assert controller.last_trigger["phrase"] == PHRASE
        assert controller.state == "listening"
    finally:
        app_helpers.close_controller(controller)


# ---- the window's level meter --------------------------------------------

def test_a_level_event_repaints_nothing(tmp_path, model, windows):
    """A level must not run _render (measured 47.6 ms) nor queue a request."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        drained(window, lambda: window.status_text == controller.status_text)
        renders = []
        real = window._render

        def counting():
            renders.append(1)
            real()

        window._render = counting
        controller.events.put({"type": "level", "rms": 0.5})
        assert app_helpers.wait_until(lambda: controller.level == 0.5)
        assert window.requests.empty(), "a level event queued a full refresh"

        window.drain()

        assert renders == [], "a level event repainted the whole window"
    finally:
        app_helpers.close_controller(controller)


def test_the_meter_shows_db_and_turns_warn_above_the_threshold(tmp_path, model,
                                                               windows):
    """-6 dB at half scale, warn above 85 %, "off" while not listening."""
    window_module = app_helpers.tray_module("window")
    ui_theme = app_helpers.tray_module("ui_theme")
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    window = windows(controller)
    try:
        window.drain()
        assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
        assert window.level_bar.get() == 0

        window._listening = True                 # what _render_status sets
        controller.level = 0.5
        window._render_level()
        assert abs(window.level_bar.get() - 0.5) < 1e-6
        assert window.level_db_label.cget("text") == "-6 dB"
        assert window.level_bar.cget("progress_color") == ui_theme.OK

        controller.level = 0.9
        window._render_level()
        assert window.level_db_label.cget("text") == "-1 dB"
        assert window.level_bar.cget("progress_color") == ui_theme.WARN

        window._listening = False                # paused: the meter is off
        window._render_level()
        assert window.level_db_label.cget("text") == window_module.LEVEL_OFF
        assert window.level_bar.get() == 0
    finally:
        app_helpers.close_controller(controller)


def test_only_a_visible_activity_tab_polls_the_level(tmp_path, model, windows):
    """drain polls the latest level only while the window shows the Activity tab."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    window = windows(controller)
    try:
        window.drain()
        window._listening = True                 # the state the last render showed
        controller.level = 0.4

        # Hidden (never mapped, L27): an idle drain must not touch the meter.
        window.drain()
        assert window.level_bar.get() == 0

        # On screen on the Activity tab -- simulated, the window is not mapped.
        window._visible = True
        window.drain()
        assert abs(window.level_bar.get() - 0.4) < 1e-6

        # Another tab: no polling again.
        window.current_tab = app_helpers.tray_module("window").COMMANDS_TAB
        controller.level = 0.6
        window.drain()
        assert abs(window.level_bar.get() - 0.4) < 1e-6
    finally:
        app_helpers.close_controller(controller)


# ---- banners --------------------------------------------------------------

def test_the_error_banner_offers_try_again_and_it_restarts(tmp_path, model, windows):
    """An error shows "Listening stopped." + Try again, and a click retries."""
    path = write_settings(tmp_path / "bad.json", BAD_COMMAND)
    controller = app_helpers.make_controller(path, model,
                                             chunks=app_helpers.never_ending_audio)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.state == "error", timeout=5)
        assert drained(window, lambda: bool(window.banner_texts))

        error = window.banners[0]
        assert error["kind"] == "bad"
        assert error["retry"] is not None, "the error banner has no Try again"
        assert error["label"].cget("text").startswith("Listening stopped.")

        write_settings(path, ONE_COMMAND)        # the user fixes settings.json
        window.try_again_clicked()

        assert app_helpers.wait_until(lambda: controller.listening, timeout=10)
        assert drained(window, lambda: window.banner_texts == [])
    finally:
        app_helpers.close_controller(controller)


def test_the_microphone_warning_banner_dismisses_and_returns_on_a_restart(
        tmp_path, model, windows):
    """The v1-01b mic fallback becomes a dismissible warn banner."""
    controller = make_quiet_controller(one_command_settings(tmp_path),
                                       model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.status_text == controller.status_text)
        assert window.banner_texts == []

        controller.events.put({"type": "warning", "message": MIC_WARNING})
        assert drained(window, lambda: window.banner_texts == [MIC_WARNING])
        assert window.banners[0]["kind"] == "warn"
        assert window.banners[0]["dismiss"] is not None
        # The tray keeps its one-line warning too (L38: the tooltip is unchanged).
        assert MIC_WARNING in controller.tooltip

        window.dismiss_mic_warning_clicked()
        assert drained(window, lambda: window.banner_texts == [])
        assert controller.snapshot()["mic_warning_dismissed"] is True

        # The next start resets everything, so nothing stays silently dismissed.
        assert controller.stop_listener() is True
        assert controller.start_listener() is True
        snapshot = controller.snapshot()
        assert snapshot["mic_warning"] is None
        assert snapshot["mic_warning_dismissed"] is False
    finally:
        app_helpers.close_controller(controller)


def test_one_banner_per_skipped_phrase_names_the_unknown_word(tmp_path, model,
                                                              windows):
    """An unlearnable phrase gets its own warn banner, phrase and word named."""
    path = write_settings(tmp_path / "unknown.json", BAD_COMMAND)
    controller = app_helpers.make_controller(path, model,
                                             chunks=app_helpers.never_ending_audio)
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert drained(window, lambda: bool(window.banner_texts))

        warn = [banner for banner in window.banners if banner["kind"] == "warn"]
        assert len(warn) == 1, window.banner_texts
        text = warn[0]["label"].cget("text")
        assert "zorbnic" in text and "zorbnic clip that" in text
        assert "no command left" in controller.message
    finally:
        app_helpers.close_controller(controller)


def test_the_microphone_card_names_the_device_actually_in_use(tmp_path, model,
                                                              windows):
    """Saved "Microphone (X)" shows as "X"; after the fallback, the default.

    design:497 micName = micMissing ? "Windows default" : the stripped name, and
    design:374's subtitle = micMissing ? "Windows default mic" : the same name.
    Naming the saved (missing) device would be a lie.
    """
    import json

    path = tmp_path / "mic.json"
    path.write_text(json.dumps({"commands": ONE_COMMAND,
                                "mic_device": "Microphone (Gone Mic)"}),
                    encoding="utf-8")
    controller = make_quiet_controller(path, model)
    window = windows(controller)
    try:
        assert controller.start_listener() is True     # loads the saved mic
        assert app_helpers.wait_until(lambda: controller.listening)
        assert drained(window, lambda: window.status_text == controller.status_text)

        # Positive control: with no fallback the SAVED device is named, without
        # the "Microphone (" wrapper (design:374/497).
        assert window.mic_name_label.cget("text") == "Gone Mic"
        assert window.header_subtitle.cget("text") == (
            "1 command \u00b7 Gone Mic")

        controller.events.put({"type": "warning", "message": MIC_WARNING})

        assert drained(window, lambda: window.mic_name_label.cget("text")
                       == "Windows default")
        assert window.header_subtitle.cget("text") == (
            "1 command \u00b7 Windows default mic")
    finally:
        app_helpers.close_controller(controller)


# ---- the Last-trigger card ----------------------------------------------

def test_the_last_trigger_card_is_empty_before_any_trigger(controller, windows):
    """Before a trigger: the design's invitation, no detail row, no age."""
    window = windows(controller)
    window.drain()

    assert window.last_empty_label.grid_info() != {}
    # The design's own words (ui-v3-refine.html #emptyPaused, F3), not the module
    # constant that drew it: a paused app says it is paused.
    assert window.last_empty_label.cget("text") == (
        "Paused. Your commands do nothing until you turn on Listening.")
    assert window.last_detail.grid_info() == {}
    assert window.last_age_label.cget("text") == ""


def test_a_fired_wav_fills_the_last_trigger_card(tmp_path, model, windows):
    """phrase, the keycaps, "pressed at HH:MM:SS", the big % and the age."""
    widgets = app_helpers.tray_module("widgets")
    ui_theme = app_helpers.tray_module("ui_theme")
    path = write_settings(tmp_path / "one.json", ONE_COMMAND)
    controller = app_helpers.make_controller(
        path, model, chunks=lambda: wav_chunks("phrase.wav"))
    window = windows(controller)
    try:
        assert controller.start_listener() is True
        assert app_helpers.wait_until(
            lambda: len(controller.snapshot()["history"]) >= 1, timeout=10)
        window.drain()

        assert window.last_empty_label.grid_info() == {}
        assert window.last_detail.grid_info() != {}
        assert window.last_phrase_label.cget("text") == PHRASE
        assert window.last_pct_label.cget("text") == "100%"
        # v3-32 (F7): the confidence figure is TEXT, so it uses the ok TEXT token
        assert window.last_pct_label.cget("text_color") == ui_theme.OK_TEXT
        assert re.match(r"pressed at \d\d:\d\d:\d\d",
                        window.last_time_label.cget("text"))
        assert window.keys_frame is not None
        assert widgets.keycap_texts(window.keys_frame) == ["Alt", "C"]
        assert window.last_age_label.cget("text") == "just now"
        # The design's type sizes (ui-v2.html:98-99: 22px big %, 11px caption).
        assert window.last_phrase_label.cget("font").cget("size") == 16
        assert window.last_pct_label.cget("font").cget("size") == 22
        assert window.last_conf_caption.cget("text") == "confidence"
        assert window.last_conf_caption.cget("font").cget("size") == ui_theme.FONT_LABEL
    finally:
        app_helpers.close_controller(controller)


@pytest.mark.parametrize("seconds, text", [(2, "just now"), (9, "9 s ago"),
                                           (95, "1 min ago"), (600, "10 min ago")])
def test_the_age_hint_wording(seconds, text):
    """The design's tickAgo wording, including the 60 s roll-over."""
    window_module = app_helpers.tray_module("window")
    assert window_module.StatusWindow._age_text(seconds) == text


# ---- the Recent card -----------------------------------------------------

def test_the_recent_chips_name_the_outcome_and_its_colour(tmp_path, model,
                                                          windows):
    """fired -> ok "Pressed Alt+C", cooldown -> warn, low confidence -> bad."""
    ui_theme = app_helpers.tray_module("ui_theme")
    # v3-35 (F22): the low-confidence chip names the command's own threshold, so
    # the controller must hold the settings (the real app loaded them to run).
    path = write_settings(tmp_path / "chips.json", ONE_COMMAND)
    controller = app_helpers.make_controller(path, model)
    controller.ensure_settings_ready()
    window = windows(controller)
    try:
        moment = time.time()
        with controller._run_lock:
            # Oldest first, as the controller appends them.
            controller.history.extend([
                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
                 "confidence": 0.4, "outcome": "ignored: low-confidence"},
                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
                 "confidence": 1.0, "outcome": "ignored: cooldown"},
                {"time": moment, "phrase": PHRASE, "hotkey": "alt+c",
                 "confidence": 1.0, "outcome": "fired"},
            ])
        window.drain()

        rows = window.recent_rows
        assert len(rows) == 3, rows
        assert [row["chip"].canvas.itemcget("chip_text", "text")
                for row in rows] == [
            "Pressed Alt+C", "Cooldown", "40% \u00b7 needs 90%"]
        assert [row["confidence"].cget("text") for row in rows] == [
            "100%", "100%", "40%"]
        # v3-03: the chip is ONE Tk canvas (`widgets.Chip`) instead of a
        # CTkLabel, so the SAME two tokens are asserted on its drawn item fills.
        mode = 0 if ctk.get_appearance_mode() == "Light" else 1
        for row, token in zip(rows, ("ok", "warn", "bad")):
            canvas = row["chip"].canvas
            assert canvas.itemcget("inner_parts", "fill") == \
                ui_theme.CHIP_BG[token][mode]
            assert canvas.itemcget("chip_text", "fill") == \
                ui_theme.TEXT_TOKENS[token][mode]
        # An ignored row's phrase is muted, a fired one is normal text (the plain
        # Tk label reports its RESOLVED colour, v3-03).
        assert rows[0]["phrase"].cget("fg") == ui_theme.TEXT[mode]
        assert rows[1]["phrase"].cget("fg") == ui_theme.MUTED[mode]
        assert rows[2]["phrase"].cget("fg") == ui_theme.MUTED[mode]
    finally:
        app_helpers.close_controller(controller)


def test_clear_empties_the_recent_card(controller, windows):
    """The Clear link empties the controller's history and the rows go away."""
    window = windows(controller)
    with controller._run_lock:
        controller.history.append({"time": time.time(), "phrase": PHRASE,
                                   "hotkey": "alt+c", "confidence": 1.0,
                                   "outcome": "fired"})
    window.drain()
    assert len(window.recent_rows) == 1
    assert window.recent_rows[0]["frame"].grid_info() != {}
    assert window.recent_empty.grid_info() == {}

    window.clear_recent_clicked()
    window.drain()

    assert controller.snapshot()["history"] == ()
    assert window.recent_rows[0]["frame"].grid_info() == {}
    assert window.recent_empty.grid_info() != {}
    # The design's own words (ui-v2.html:408), not the module constant.
    assert window.recent_empty.cget("text") == "No activity yet"


def test_twenty_one_events_show_twenty_rows_newest_first_and_reuse_them(controller,
                                                                       windows):
    """20 of 21 rows, newest first; a later event keeps every existing widget."""
    window = windows(controller)
    with controller._run_lock:
        for index in range(21):
            controller.history.append({"time": 0.0, "phrase": f"phrase {index}",
                                       "hotkey": "alt+c", "confidence": 1.0,
                                       "outcome": "fired"})
    window.drain()

    rows = window.recent_rows
    assert len(rows) == 20, len(rows)
    assert rows[0]["phrase"].cget("text") == "phrase 20"
    assert rows[-1]["phrase"].cget("text") == "phrase 1"
    first = [id(row["frame"]) for row in rows]

    with controller._run_lock:
        controller.history.append({"time": 0.0, "phrase": "phrase 21",
                                   "hotkey": "alt+c", "confidence": 1.0,
                                   "outcome": "fired"})
    window.request("refresh")
    window.drain()

    assert len(window.recent_rows) == 20
    assert [id(row["frame"]) for row in window.recent_rows] == first
    assert window.recent_rows[0]["phrase"].cget("text") == "phrase 21"


def test_a_long_phrase_is_ellipsized(controller, windows):
    """The design's ellipsis: a phrase wider than the row is cut with "...".
    """
    window_module = app_helpers.tray_module("window")
    window = windows(controller)
    long_phrase = "the weather is nice today and tomorrow as well"
    with controller._run_lock:
        controller.history.append({"time": 0.0, "phrase": long_phrase,
                                   "hotkey": "alt+c", "confidence": 1.0,
                                   "outcome": "fired"})
    window.drain()

    shown = window.recent_rows[0]["phrase"].cget("text")
    assert len(shown) == window_module.RECENT_PHRASE_MAX
    assert shown.endswith("\u2026")
    assert shown == long_phrase[:window_module.RECENT_PHRASE_MAX - 1] + "\u2026"


# ---- the shared widgets and the tints ------------------------------------

def test_the_keycaps_helper_draws_the_design_labels(controller, windows):
    """ctrl+shift+f1 -> Ctrl, Shift, F1, separated by "+"."""
    widgets = app_helpers.tray_module("widgets")
    window = windows(controller)

    frame = widgets.keycaps(window.activity_tab, "ctrl+shift+f1")

    assert widgets.keycap_texts(frame) == ["Ctrl", "Shift", "F1"]
    assert [child.cget("text") for child in frame.winfo_children()] == [
        "Ctrl", "+", "Shift", "+", "F1"]
    assert widgets.pretty_key("space") == "Space"
    assert widgets.pretty_key("m") == "M"
    assert widgets.pretty_key("esc") == "Esc"


def test_the_theme_tints_are_the_design_color_mix_values():
    """Every precomputed tint equals its design color-mix() recomputed."""
    ui_theme = app_helpers.tray_module("ui_theme")

    def mix(base, token, share):
        def channels(one_base, one_token):
            values = []
            for index in (1, 3, 5):
                values.append(round(share * int(one_token[index:index + 2], 16)
                                    + (1 - share) * int(one_base[index:index + 2], 16)))
            return "".join(f"{value:02x}" for value in values)

        return tuple("#" + channels(base[mode], token[mode])
                     for mode in (0, 1))

    for token in ("ok", "warn", "bad"):
        source = ui_theme.TOKENS[token]
        banner = mix(ui_theme.SURFACE, source, 0.12)
        assert ui_theme.BANNER_BG[token] == banner
        assert ui_theme.BANNER_BORDER[token] == mix(banner, source, 0.35)
        assert ui_theme.CHIP_BG[token] == mix(ui_theme.SURFACE, source, 0.14)
