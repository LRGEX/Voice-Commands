"""The v3-05 "E . Solid key" mark, its header animation, the footer removal and
the About logo.

Real Pillow and real CustomTkinter on the pytest main thread. A window is only
ever mapped TRANSPARENT and off every monitor (the same `map_hidden` prelude as
test_window_responsiveness.py), so nothing reaches the user's screen (L27).
Reduced motion is INJECTED: the real SPI value is never asserted.
"""

import time
import tkinter
from pathlib import Path

import pytest
from PIL import Image

import app_helpers

REPO = Path(__file__).resolve().parent.parent
MARK_ON = (61, 220, 132, 255)
MARK_OFF = (138, 144, 153, 255)
MARK_ERROR = (239, 93, 93, 255)
FOOTER_TEXTS = ("Offline \u00b7 nothing leaves this PC", "Close hides to tray")


def unit_point(size, x, y):
    """A viewBox (120 units) point as a pixel in a `size` px mark."""
    return round(x * size / 120), round(y * size / 120)


def assert_body(pixel, colour, tolerance=3):
    """LANCZOS may shift a body pixel by 1-2 per channel; alpha stays opaque."""
    assert pixel[3] >= 245, pixel
    for index in range(3):
        assert abs(pixel[index] - colour[index]) <= tolerance, (pixel, colour)


@pytest.fixture(scope="session")
def shared_root(shared_root):
    """Alias of the ONE Tk root the whole session shares (tests/conftest.py)."""
    return shared_root


@pytest.fixture
def windows(shared_root):
    with app_helpers.windows_on(shared_root) as build:
        yield build


@pytest.fixture
def animating(monkeypatch, tmp_path, model, windows):
    """A real window with reduced motion OFF; returns (window, controller, module)."""
    window_module = app_helpers.tray_module("window")
    monkeypatch.setattr(window_module, "reduced_motion", lambda: False,
                        raising=False)
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    window = windows(controller)
    window.drain()
    try:
        yield window, controller, window_module
    finally:
        app_helpers.close_controller(controller)


def widget_texts(widget):
    """Every `text` option in the tree, so a removed label cannot hide."""
    texts = []
    stack = [widget]
    while stack:
        current = stack.pop()
        try:
            text = current.cget("text")
        except Exception:                  # noqa: BLE001 - not every widget has one
            text = ""
        if text:
            texts.append(str(text))
        stack.extend(current.winfo_children())
    return texts


def start_animation(window, window_module):
    """Put the window in the 'visible + listening' state the animation needs."""
    window._visible = True
    window._listening = True
    window._state = "listening"
    sync = getattr(window, "_sync_animation", None)
    if sync is not None:
        sync()
    return getattr(window, "_anim_job", None)


def animation_job_ids(window):
    """The IDs of the LIVE jobs whose script is the mark's anim_tick."""
    root = window.root
    ids = []
    for job in root.tk.splitlist(root.tk.call("after", "info")):
        info = root.tk.call("after", "info", job)
        script = info[0] if isinstance(info, (tuple, list)) else info
        if "anim_tick" in str(script):
            ids.append(job)
    return ids


def drain_animation(window, limit=40):
    """Tick until the job chain stops, returning the tick count (never hangs)."""
    steps = 0
    while window._anim_job is not None and steps < limit:
        window.anim_tick()
        steps += 1
    return steps


def bar_cut_height(frame, x_units, window_module):
    """The transparent cut-out height, in px, at one bar's viewBox column.

    The body is opaque, the cut-out stroke is alpha 0; the canvas margin and
    the rounded body corners are excluded by scanning only the body's vertical
    span. `frame` is a `_WindowImage` (its `_light_image` is the PIL frame).
    """
    image = frame._light_image
    pixel = image.width
    mark_px = window_module.MARK_SIZE * pixel / window_module.ORB_SIZE
    x = round(pixel / 2 + (x_units - 60) * mark_px / 120)
    top = round(pixel / 2 + (6 - 60) * mark_px / 120) + 1
    bottom = round(pixel / 2 + (114 - 60) * mark_px / 120) - 1
    rows = [y for y in range(top, bottom + 1)
            if image.getpixel((x, y))[3] < 8]
    return max(rows) - min(rows) + 1 if rows else 0


def assert_widget_shows_mark(window):
    """The header label really carries the frame the window thinks it shows.

    Auditing the cached `_mark_image` alone is not enough: deleting the
    `mark_label.configure(image=...)` call leaves the header blank while every
    cache assertion still passes. Read the WIDGET option back.
    """
    assert window.mark_label.cget("image") is window._mark_image


# ---- the mark itself ------------------------------------------------------

def test_V3_06_TRAY_REG_the_tray_listening_image_is_the_v_mark(tmp_path):
    """REGRESSION: V3_06_TRAY_REG -- every STATIC mark is the V (user I41/I42).

    Pre-fix `tray.IMAGES["listening"]` and `icons.write_ico` draw the ON bars
    (`mark(..., on=True)`), so the arm probes fail by assertion on the
    PRE-EXISTING `tray.IMAGES` / `icons.write_ico` code path: both arms read
    body (alpha 255), not a cut-out. Colour carries the state; the bars stay
    only in the header animation.
    """
    icons = app_helpers.tray_module("icons")
    tray = app_helpers.tray_module("tray")

    listening = tray.IMAGES["listening"]
    paused = tray.IMAGES["paused"]
    error = tray.IMAGES["error"]
    assert listening.size == paused.size == error.size == (64, 64)
    assert listening.mode == "RGBA"

    # All three states draw the SAME V: both arms and the dot are cut out of
    # the square, the outer-bar slot (36, 60) and the centre (60, 60) stay
    # body, and the body colour is the state's (green / grey / red).
    for image, colour in ((listening, MARK_ON), (paused, MARK_OFF),
                          (error, MARK_ERROR)):
        for x in (46, 74):                       # BOTH V arms, y=59
            assert image.getpixel(unit_point(64, x, 59))[3] < 8, (colour, x)
        assert image.getpixel(unit_point(64, 60, 88))[3] == 0, colour   # the dot
        # Where a bars mark cuts: the body must cover it (alpha is the
        # discriminator there -- LANCZOS rings the RGB off the arm edge,
        # measured +8 at (36, 60), so the colour pin sits at (31, 60)).
        assert image.getpixel(unit_point(64, 36, 60))[3] >= 245, colour  # left bar
        assert_body(image.getpixel(unit_point(64, 31, 60)), colour)     # left bar
        assert_body(image.getpixel(unit_point(64, 60, 60)), colour)     # centre

    # The .ico (exe / Start-menu / window icon): the V, green body.
    path = icons.write_ico(tmp_path / "voice-commands.ico")
    with Image.open(path) as handle:
        assert handle.ico.sizes() == {(size, size) for size in icons.ICO_SIZES}
        large = handle.ico.getimage((256, 256))
        for x in (46, 74):
            assert large.getpixel(unit_point(256, x, 59))[3] < 8, (256, x)
        assert large.getpixel(unit_point(256, 60, 88))[3] == 0          # the dot
        assert_body(large.getpixel(unit_point(256, 36, 60)), MARK_ON)  # left bar
        assert_body(large.getpixel(unit_point(256, 60, 60)), MARK_ON)   # centre
        assert_body(large.getpixel(unit_point(256, 16, 60)), MARK_ON)   # body
        # 24 px: LANCZOS ringing (measured) relaxes the arm cut to < 32, and
        # 24 px is narrower than the dot, so only arms + one far body pixel.
        small = handle.ico.getimage((24, 24))
        for x in (46, 74):
            assert small.getpixel(unit_point(24, x, 59))[3] < 32, (24, x)
        assert_body(small.getpixel(unit_point(24, 16, 60)), MARK_ON)


def test_the_mark_reads_the_same_at_24_and_256_px():
    """The V cut-outs survive LANCZOS: stroke centres and modal body pixels.

    v3-06: every static mark is the V in its colour (the bars live only in
    the header animation), so the green and the grey mark read the same shape.
    """
    icons = app_helpers.tray_module("icons")
    for size in (24, 256):
        green = icons.mark(size, icons.ON_COLOUR)
        grey = icons.mark(size, icons.OFF_COLOUR)
        assert green.getpixel((0, 0))[3] == 0                 # transparent corner
        assert_body(green.getpixel(unit_point(size, 16, 60)), MARK_ON)
        assert grey.getpixel((0, 0))[3] == 0
        assert_body(grey.getpixel(unit_point(size, 16, 60)), MARK_OFF)
        # both V arms are cut out, not only the dot: a dot-only OFF mark fails.
        for x in (46, 74):
            assert green.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
            assert grey.getpixel(unit_point(size, x, 59))[3] < 8, (size, x)
        if size == 256:
            # 24 px is narrower than the dot; 256 keeps the exact cut-out.
            assert green.getpixel(unit_point(size, 60, 88))[3] == 0
            assert grey.getpixel(unit_point(size, 60, 88))[3] == 0


# ---- the header animation -------------------------------------------------

def test_frames_are_scheduled_only_while_visible_and_listening(animating):
    window, _controller, window_module = animating
    assert window._anim_job is None                 # hidden and paused
    assert window.mark_state == "off"

    job = start_animation(window, window_module)
    assert job is not None
    assert window.mark_state == "on"
    assert_widget_shows_mark(window)

    # Each tick replaces its job: never two chains (L59).
    previous = window._anim_job
    window.anim_tick()
    assert window._anim_job is not None and window._anim_job != previous
    with pytest.raises(tkinter.TclError):
        window.root.tk.call("after", "info", previous)

    # A tab switch (child <Map>/<Unmap> events) must not add a second job.
    job = window._anim_job
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    window.root.update_idletasks()
    window._sync_animation()
    assert window._anim_job == job

    # Hidden: no timer at all.
    armed = window._anim_job
    window._visible = False
    window._sync_animation()
    assert window._anim_job is None
    jobs = window.root.tk.splitlist(window.root.tk.call("after", "info"))
    assert armed not in jobs

    # A pause PLAYS the bars -> V morph (cubic-bezier), then the still V.
    start_animation(window, window_module)
    window._listening = False
    window._state = "paused"
    window._sync_animation()
    assert window._anim_job is not None
    assert window._anim_mode == "reverse"
    steps = drain_animation(window)
    assert steps <= window_module.ANIM_MORPH_FRAMES
    assert window._anim_job is None
    assert window.mark_state == "off"
    assert window._mark_image is window._still_image("off")

    # An error is a still red V, also without a timer.
    window._listening = False
    window._state = "error"
    window._sync_animation()
    assert window._anim_job is None
    assert window.mark_state == "error"
    assert window._mark_image is window._still_image("error")
    assert_widget_shows_mark(window)


def test_a_pause_during_the_morph_reverses_to_the_still_v(animating):
    window, _controller, window_module = animating
    start_animation(window, window_module)
    assert window._anim_frames is window._morph_images()   # morph in progress
    window.anim_tick()
    window._listening = False
    window._state = "paused"
    window._sync_animation()
    assert window._anim_job is not None
    assert window._anim_mode == "reverse"
    assert drain_animation(window) <= window_module.ANIM_MORPH_FRAMES
    assert window._anim_job is None
    assert window._mark_image is window._still_image("off")


def test_V3_05_ONE_JOB_REG_a_pause_never_leaves_a_second_animation_timer(
        animating):
    """REGRESSION: V3_05_ONE_JOB_REG -- at most one animation `after` job.

    A pause starts the bars -> V morph while the forward chain is still
    pending. Pre-fix `_start_reverse_morph` overwrote `_anim_job` without
    cancelling it, so TWO anim_tick jobs were live and a later hide() left the
    forward one armed. The job IDs are counted in Tk itself (a pre-existing
    observable), not only via `_anim_job` (L59).
    """
    window, _controller, window_module = animating
    start_animation(window, window_module)
    tick = getattr(window, "anim_tick", None)
    if tick is not None:
        tick()                                # a forward job is now pending
    assert len(animation_job_ids(window)) == 1

    # A DIRECT second arm must cancel the first (before this fix it left 2).
    window._start_animation()
    assert len(animation_job_ids(window)) == 1
    assert window._anim_job is not None

    tick = getattr(window, "anim_tick", None)
    if tick is not None:
        tick()                                # settle into the bounce loop
    assert getattr(window, "_anim_job", None) is not None

    window._listening = False
    window._state = "paused"
    window._sync_animation()

    assert getattr(window, "_anim_job", None) is not None
    assert len(animation_job_ids(window)) == 1      # PRE-FIX: 2

    # Hide: every animation timer must be gone, not only the reversed id.
    window._visible = False
    window._sync_animation()
    assert getattr(window, "_anim_job", None) is None
    assert animation_job_ids(window) == []


def test_V3_05_REVERSE_REG_a_pause_morphs_the_bars_back_to_the_v(animating):
    """Pause must morph the bars back to the V, never snap.

    The first assertions use only the PRE-EXISTING animation API (`_anim_job`,
    `mark_state`), so a fail-before run reaches the pause assertion instead of
    dying on the new `_anim_mode` attribute.
    """
    window, _controller, window_module = animating
    start_animation(window, window_module)
    for _ in range(12):                       # settle into the bounce loop
        tick = getattr(window, "anim_tick", None)
        if tick is None:
            break
        tick()
    assert getattr(window, "_anim_job", None) is not None
    assert window.mark_state == "on"
    assert window._anim_mode == "loop"
    assert window._anim_frames is window._loop_images()

    window._listening = False
    window._state = "paused"
    window._sync_animation()

    assert getattr(window, "_anim_job", None) is not None
    assert window._anim_mode == "reverse"
    assert window._anim_frames is window._unmorph_images()
    steps = drain_animation(window)
    assert 0 < steps <= window_module.ANIM_MORPH_FRAMES
    assert window._anim_job is None
    assert window.mark_state == "off"
    assert window._mark_image is window._still_image("off")


def test_V3_05_BOUNCE_REG_the_bounce_loop_alternates_the_bars(animating):
    """Pin the bounce LOOP: every frame of one 36-frame cycle changes the bars.

    The old pin (`_anim_mode == "loop"`) was deleted; without this test a
    mutation that drops the loop transition passes the whole suite. The tick
    must show every frame of the cached cycle, and each bar's cut-out must
    reach below 0.75 of its full height and vary by at least 1.7x
    (design scaleY .35 <-> 1, phases 9/3/-3 frames).
    """
    window, _controller, window_module = animating
    start_animation(window, window_module)
    for _ in range(window_module.ANIM_MORPH_FRAMES):
        window.anim_tick()

    assert window._anim_mode == "loop"
    loop = window._loop_images()
    assert window._anim_frames is loop
    assert len(loop) == window_module.ANIM_LOOP_FRAMES
    # The design's phases (m1 +0.45 s, m2 +0.15 s, m3 -0.15 s) at 20 fps.
    assert window_module.BAR_OFFSETS == (9, 3, -3)
    # The halo is drawn: in the first quarter it paints OUTSIDE the body (the
    # same frame without a halo has no pixel there). Scan the margin above it.
    halo_frame = loop[window_module.ANIM_LOOP_FRAMES // 4]._light_image
    side_px = halo_frame.width
    mark_px = window_module.MARK_SIZE * side_px / window_module.ORB_SIZE
    body_top = side_px / 2 - 0.45 * mark_px
    ring = [halo_frame.getpixel((x, y))[3]
            for y in range(max(0, int(body_top) - 6), max(1, int(body_top)))
            for x in range(side_px)]
    assert max(ring) > 20, (side_px, body_top, max(ring))

    # Read every frame of ONE full cycle as the tick actually shows it.
    shown = []
    for _ in range(window_module.ANIM_LOOP_FRAMES):
        window.anim_tick()
        shown.append(window._mark_image)
    assert {id(frame) for frame in shown} == {id(frame) for frame in loop}
    assert_widget_shows_mark(window)

    icons = window_module.icons
    pixel = loop[0]._light_image.width
    mark_px = window_module.MARK_SIZE * pixel / window_module.ORB_SIZE
    for column, stroke in zip((36, 60, 84), icons.ON_STROKES):
        (_, y1), (_, y2) = stroke
        full = ((abs(y2 - y1) + icons.STROKE_WIDTH) * mark_px
                / icons.UNITS)
        heights = [bar_cut_height(frame, column, window_module)
                   for frame in loop]
        print(f"\nbar x={column}: min {min(heights):.0f} px, "
              f"max {max(heights):.0f} px, full {full:.1f} px")
        assert min(heights) <= 0.75 * full, (column, heights, full)
        assert max(heights) / min(heights) >= 1.7, (column, heights)


def test_at_most_one_job_across_pause_resume_hide_show_and_theme(animating):
    """One animation job at any time; zero after hide, in every order."""
    window, _controller, window_module = animating
    saved_theme = window.current_theme

    def at_most_one():
        assert len(animation_job_ids(window)) <= 1

    try:
        start_animation(window, window_module)
        at_most_one()

        window._listening = False          # pause while a forward job is pending
        window._state = "paused"
        window._sync_animation()
        at_most_one()
        assert window._anim_mode == "reverse"

        window._listening = True           # resume before the reverse finishes
        window._state = "listening"
        window._sync_animation()
        at_most_one()
        assert window._anim_mode in ("forward", "loop")

        window.apply_theme("dark" if saved_theme != "dark" else "light")
        window._sync_animation()           # a theme change in the middle
        at_most_one()

        window._visible = False            # hide: no timer at all
        window._sync_animation()
        assert window._anim_job is None
        assert animation_job_ids(window) == []

        window._visible = True             # show again
        window._sync_animation()
        at_most_one()

        window._listening = False          # pause, then hide mid-reverse
        window._state = "paused"
        window._sync_animation()
        at_most_one()
        window._visible = False
        window._sync_animation()
        assert window._anim_job is None
        assert animation_job_ids(window) == []
    finally:
        window.apply_theme(saved_theme)


def test_the_morph_uses_the_design_cubic_bezier():
    """cubic-bezier(.4,0,.2,1): endpoints exact, slow start, eased finish."""
    window_module = app_helpers.tray_module("window")
    assert window_module.MORPH_BEZIER == (0.4, 0.0, 0.2, 1.0)
    ease = window_module.morph_ease
    assert ease(0.0) == pytest.approx(0.0, abs=1e-6)
    assert ease(1.0) == pytest.approx(1.0, abs=1e-6)
    assert ease(0.25) < 0.25          # ease-in start
    assert ease(0.5) > 0.5            # then ahead of linear
    previous = 0.0
    for step in range(1, 11):
        value = ease(step / 10)
        assert value >= previous
        previous = value


def test_reduced_motion_shows_the_end_shape_and_schedules_nothing(
        animating, monkeypatch):
    window, _controller, window_module = animating
    monkeypatch.setattr(window_module, "reduced_motion", lambda: True)
    window._visible = True
    window._listening = True
    window._state = "listening"
    window._sync_animation()
    assert window._anim_job is None
    assert window.mark_state == "on"
    assert window._mark_image is window._still_image("on")


def test_a_minimised_window_has_no_timer(animating):
    window, _controller, window_module = animating
    root = window.root
    start_animation(window, window_module)
    assert window._anim_job is not None

    saved_geometry = root.wm_geometry()
    try:
        root.geometry("480x660+32000+32000")
        root.attributes("-alpha", 0.0)
        assert root.wm_state() == "withdrawn"
        root.deiconify()
        root.update()
        assert root.winfo_x() >= root.winfo_screenwidth()

        root.iconify()
        root.update()
        assert root.wm_state() == "iconic"
        assert window._minimised is True
        assert window._anim_job is None

        root.deiconify()
        root.update()
        assert root.wm_state() == "normal"
        assert window._minimised is False
        assert window._anim_job is not None
    finally:
        root.wm_geometry(saved_geometry)
        root.attributes("-alpha", 0.0)


def test_the_header_mark_follows_the_three_states(animating):
    window, _controller, window_module = animating
    # paused
    window._state = "paused"
    window._listening = False
    window._sync_animation()
    assert window.mark_colour == MARK_OFF
    # listening while hidden: the still ON bars
    window._listening = True
    window._state = "listening"
    window._sync_animation()
    assert window.mark_state == "on"
    assert window.mark_colour == MARK_ON
    # error
    window._state = "error"
    window._listening = False
    window._sync_animation()
    assert window.mark_colour == MARK_ERROR


def test_animation_ticks_reuse_the_prerendered_frames(animating, monkeypatch):
    """Deterministic: after warm-up a tick swaps a cached frame, never draws.

    Gate 1 replaced the old absolute-ms bound (CLAUDE.md test hygiene) with a
    count: every frame shown by the morph, the loop and the reverse morph is
    one of the pre-rendered cache objects, and Pillow's `draw_mark` is never
    called again. The measured cost is printed as evidence, not asserted.
    """
    window, _controller, window_module = animating
    icons = window_module.icons
    started = time.perf_counter()
    morph = window._morph_images()
    unmorph = window._unmorph_images()
    loop = window._loop_images()
    stills = {kind: window._still_image(kind) for kind in ("on", "off", "error")}
    one_off = time.perf_counter() - started

    calls = []
    real_draw = icons.draw_mark

    def counted(*args, **kwargs):
        calls.append(1)
        return real_draw(*args, **kwargs)

    monkeypatch.setattr(icons, "draw_mark", counted)

    def tick():
        started = time.perf_counter()
        window.anim_tick()
        return time.perf_counter() - started

    start_animation(window, window_module)
    samples = []
    shown = set()
    for _ in range(window_module.ANIM_MORPH_FRAMES
                   + window_module.ANIM_LOOP_FRAMES):
        samples.append(tick())
        shown.add(id(window._mark_image))
    assert shown <= {id(frame) for frame in morph + loop}
    assert window._anim_frames is loop

    # Pause: the reverse morph ends on the cached still V (no new draw).
    window._listening = False
    window._state = "paused"
    window._sync_animation()
    assert window._anim_mode == "reverse"
    reverse_shown = set()
    for _ in range(window_module.ANIM_MORPH_FRAMES):
        samples.append(tick())
        reverse_shown.add(id(window._mark_image))
    assert reverse_shown <= {id(frame) for frame in unmorph + [stills["off"]]}
    assert window._mark_image is stills["off"]
    assert calls == [], "an animation tick re-drew a mark frame"

    average = sum(samples) / len(samples)
    print(f"\nmark frames: {one_off * 1000:.1f} ms one-off for "
          f"{len(morph) + len(unmorph) + len(loop)} pre-rendered PIL frames; "
          f"cached swap {average * 1000:.3f} ms/frame "
          f"(max {max(samples) * 1000:.3f} ms, {len(samples)} ticks)")
    assert window_module.ANIM_MS >= 34, "no faster than 30 fps"


def test_child_map_events_never_touch_the_animation(animating):
    """A tab swap's child <Map>/<Unmap> must not re-arm or cancel the job."""
    import types

    window, _controller, window_module = animating
    start_animation(window, window_module)
    job = window._anim_job
    assert job is not None
    child = window.root.winfo_children()[0]
    window._on_root_unmap(types.SimpleNamespace(widget=child))
    window._on_root_map(types.SimpleNamespace(widget=child))
    assert window._anim_job == job
    window.root.after_cancel(job)
    window._anim_job = None


# ---- the removed footer ---------------------------------------------------

def test_no_footer_and_the_body_fills_the_height(animating):
    window, _controller, window_module = animating
    window.root.update_idletasks()
    texts = widget_texts(window.root)
    for footer in FOOTER_TEXTS:
        assert footer not in texts
    # rows: header, tabs, body -- the footer's two rows are gone.
    assert window.root.grid_size() == (1, 3)
    body_bottom = window.body.winfo_y() + window.body.winfo_height()
    assert body_bottom == window.root.winfo_height()


# ---- the About card's "Developed by" + LRGEX logo -------------------------

def test_about_shows_developed_by_and_the_real_logo(animating):
    window, _controller, window_module = animating
    window.tabs.set(window.tabs.cget("values")[2], from_button_callback=True)
    window.root.update_idletasks()

    assert window.about_developer_label.cget("text") == "Developed by"
    image = window.about_developer_image
    assert image is not None
    light = image.cget("light_image")
    dark = image.cget("dark_image")
    assert light.size == dark.size == (77, 16)
    # Pixel probe of a letter: navy in the light theme, grey in the dark one.
    navy = light.getpixel((18, 0))
    grey = dark.getpixel((18, 0))
    assert navy[3] == 255 and navy[0] < 40 and navy[2] < 70      # (4, 0, 31)
    assert grey[3] == 255 and abs(grey[0] - grey[1]) < 4 and grey[0] > 150
    # The label must actually RENDER the image: dropping `configure(image=...)`
    # leaves the About card logo-less while the cached image assertions pass.
    assert window.about_logo_label.cget("image") is image
    texts = widget_texts(window.root)
    assert not [text for text in texts if "LRGEX" in text.upper()]


def test_a_vanished_logo_does_not_break_the_about_card(tmp_path, model,
                                                       shared_root, monkeypatch):
    window_module = app_helpers.tray_module("window")
    monkeypatch.setattr(window_module, "app_dir", lambda: str(tmp_path))
    controller = app_helpers.make_controller(tmp_path / "settings.json", model)
    try:
        with app_helpers.windows_on(shared_root) as build:
            window = build(controller)
            assert window.about_developer_label is not None
            assert window.about_logo_label is None
            assert window.about_developer_image is None
    finally:
        app_helpers.close_controller(controller)


# ---- shipping the two PNGs ------------------------------------------------

def test_a_build_without_assets_fails(tmp_path):
    build_exe = app_helpers.tray_module("build_exe")
    empty = tmp_path / "assets"
    empty.mkdir()
    with pytest.raises(SystemExit):
        build_exe.copy_assets(str(tmp_path / "dist"), assets=str(empty))


def test_copy_assets_copies_the_folder_unchanged(tmp_path):
    build_exe = app_helpers.tray_module("build_exe")
    source = tmp_path / "assets"
    source.mkdir()
    for name in build_exe.ASSET_NAMES:
        (source / name).write_bytes((REPO / "assets" / name).read_bytes())
    target = build_exe.copy_assets(str(tmp_path / "dist"), assets=str(source))
    assert Path(target) == tmp_path / "dist" / "assets"
    for name in build_exe.ASSET_NAMES:
        assert (Path(target) / name).read_bytes() == (source / name).read_bytes()


def test_self_test_reports_assets_and_fails_without_them(tmp_path, monkeypatch):
    self_test = app_helpers.tray_module("self_test")
    import listener

    detail = self_test._check_assets()          # the real repo assets
    assert "2 logo(s)" in detail

    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
    with pytest.raises(RuntimeError):
        self_test._check_assets()


def _write_logo(folder, name, size):
    folder.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, (10, 20, 30, 255)).save(folder / name)


def test_self_test_rejects_a_wrong_size_logo(tmp_path, monkeypatch):
    """A loadable PNG of the wrong size is a FAIL, not just "it opened"."""
    self_test = app_helpers.tray_module("self_test")
    import listener

    for name in self_test.ASSET_NAMES:
        _write_logo(tmp_path / "assets", name, (10, 10))
    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
    with pytest.raises(RuntimeError, match="expected 1039x215"):
        self_test._check_assets()


def test_self_test_rejects_a_garbled_logo(tmp_path, monkeypatch):
    """A damaged PNG raises, so the report's FAIL + exit 1 path runs."""
    self_test = app_helpers.tray_module("self_test")
    import listener

    folder = tmp_path / "assets"
    for name in self_test.ASSET_NAMES:
        _write_logo(folder, name, self_test.ASSET_SIZE)
    (folder / self_test.ASSET_NAMES[0]).write_bytes(b"not a png")
    monkeypatch.setattr(listener, "app_dir", lambda: str(tmp_path))
    with pytest.raises(OSError):
        self_test._check_assets()
