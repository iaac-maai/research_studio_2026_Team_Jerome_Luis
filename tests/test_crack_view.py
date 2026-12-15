"""The crack to explore (D83): its numbers come from the measurement, never invented; mm only with a bank card."""
from types import SimpleNamespace

import numpy as np
from PIL import Image

from app.crack_view import mask_image, view_data, viewer_html


def _crack(widths, mm_per_px=0.1, unc=0.05):
    n = len(widths)
    ys = np.linspace(100, 900, n)
    prof = np.column_stack([np.full(n, 500.0), ys])
    edges = np.stack([prof - [2, 0], prof + [2, 0]], axis=1)
    return SimpleNamespace(found=True, profile_px=prof, profile_mm=np.asarray(widths, float), profile_edges_px=edges,
                           main_path_px=prof.copy(), px_across=4.0, mm_per_px=mm_per_px, width_uncertainty_mm=unc,
                           length_main_mm=80.0)


def _result(crack, measured=True, pixel=None):
    return SimpleNamespace(crack=crack, measured=measured, pixel_crack=pixel, card=None,
                           photo=Image.new("RGB", (1000, 1000)))


def test_widest_and_narrowest_come_from_the_profile():
    w = [0.05] + [0.4] * 20 + [0.25] + [0.4] * 20 + [0.9] + [0.4] * 20 + [0.05]  # thin tips at both ends
    d = view_data(_result(_crack(w)))
    assert d["unit"] == "mm" and d["widest"]["w"] == 0.9 and d["widest"]["u"] == 0.05
    assert d["narrowest"]["w"] == 0.25  # the tips, where every crack thins to nothing, are left out
    assert d["length"] == 80.0  # the measured length, as in the reason line
    assert 0 <= d["widest"]["x"] <= 1 and len(d["widest"]["e"]) == 2


def test_no_card_means_no_width_shown_and_never_pixels():
    """D116: pixels stay inside the app; without a scale no width number is shown, only relative colours."""
    px = _crack([3.0] * 30, mm_per_px=None)
    d = view_data(_result(None, measured=False, pixel=px))
    assert d["unit"] == "none" and d["mm_per_x"] is None and d["length"] is None
    assert d["scale"]["source"] is None
    html = viewer_html(b"", d)
    assert 'return "no scale"' in html and '" px"' not in html


def test_untrusted_card_width_is_not_shown():
    d = view_data(_result(_crack([0.2] * 30, mm_per_px=0.1), measured=False))
    assert d["unit"] == "none" and abs(d["widest"]["w"] - 2.0) < 1e-6  # relative only, for the colours


def test_a_door_in_photo_2_gives_estimated_mm_with_its_error():
    """D116: no card, a door's scale: ≈ mm, the widest point's error includes the scale's share."""
    px = _crack([3.0] * 30, mm_per_px=None)
    r = _result(None, measured=False, pixel=px)
    r.scale_estimate = {"source": "door", "name": "a door in photo 2", "mm_per_px": 0.2, "rel": 0.16,
                        "basis": "door assumed", "crack": {"uncertainty_mm": 0.3}}
    d = view_data(r)
    assert d["unit"] == "mm" and d["approx"] is True and abs(d["widest"]["w"] - 0.6) < 1e-6
    assert d["widest"]["u"] == 0.3 and d["scale"] == {"source": "door", "name": "a door in photo 2", "rel": 0.16,
                                                      "measured": False, "basis": "door assumed"}
    assert d["mm_per_x"] == 200.0


def test_nothing_to_draw():
    assert view_data(_result(None, measured=False)) is None


def test_page_cannot_be_ended_by_data():
    html = viewer_html(b"\xff\xd8", {"unit": "mm", "line": [], "note": "</script><b>"})
    assert "</script><b>" not in html


def test_mask_drops_the_text_band():
    im = Image.new("RGB", (100, 140))
    im.info["photo_height"] = 100
    assert mask_image(im).size == (100, 100)


def test_camera_angle_is_90_minus_the_tilt():
    from app.crack_view import camera_angle
    card = SimpleNamespace(tilt_deg=4.2, tilt_left_right_deg=-3.0, tilt_up_down_deg=2.5, status="straight")
    assert camera_angle(card) == {"to_wall": 85.8, "left_right": 3.0, "up_down": 2.5, "status": "straight"}


def test_shape_row_carries_the_measured_shape_and_says_when_it_is_in_the_photo():
    c = _crack([0.4] * 30)
    c.angle_to_vertical_deg, c.straightness, c.coherence, c.n_loops, c.branch_ratio = 28.04, 0.861, 0.523, 0, 1.0
    d = view_data(_result(c))
    # D117: the angle is read on the traced line itself (vertical here), against the photo without photo 2
    assert d["shape"] == {"angle": 0.0, "lean": d["shape"]["lean"], "in_photo": True, "straightness": 0.86,
                          "coherence": 0.52, "loops": 0, "branches": 1.0, "ref": d["ref"]["source"],
                          "from_horizontal": False}
    px = _crack([3.0] * 30, mm_per_px=None)
    px.angle_to_vertical_deg, px.n_loops = 10.0, 3
    assert view_data(_result(None, measured=False, pixel=px))["shape"]["in_photo"] is True  # no card: the photo's angle
    assert view_data(_result(_crack([0.4] * 30)))["shape"] is None  # no angle measured: no row
    assert "Closed cells" in viewer_html(b"", d)  # the chip explains what a cell is


def _branchy(angle_deg: float):
    """A straight crack at angle_deg from vertical (in the photo) with one side branch."""
    t = np.radians(angle_deg)
    n = 60
    s = np.linspace(-300, 300, n)
    prof = np.column_stack([500 + s * np.sin(t), 500 + s * np.cos(t)])
    c = _crack([0.4] * n)
    c.profile_px, c.main_path_px = prof, prof.copy()
    c.profile_edges_px = np.stack([prof - [2, 0], prof + [2, 0]], axis=1)
    side = np.column_stack([np.linspace(500, 800, 20), np.full(20, 500.0)])  # horizontal branch from the middle
    c.branch_paths_px = [prof.copy(), side]
    return c


def test_every_segment_has_its_own_angle_and_branches_are_numbered_from_the_centre():
    """D117: segments with their angles, branches each with its angle and number, counted from the centre."""
    d = view_data(_result(_branchy(30.0)))
    br = d["cracks"][0]["branches"]
    assert len(br) == 2 and sorted(b["n"] for b in br) == [1, 2]
    main, side = br
    assert abs(main["angle"] - 30.0) < 1.0 and abs(side["angle"] - 90.0) < 1.0
    assert len(main["segs"]) >= 5 and all(abs(sg[2] - 30.0) < 2.0 for sg in main["segs"])
    assert main["length"] is not None and side["length"] is not None  # mm with the card


def test_on_a_beam_the_angle_is_read_from_horizontal():
    r = _result(_branchy(0.0))
    r.triage = {"element": "beam"}
    d = view_data(r)
    assert d["ref"]["from_horizontal"] is True and abs(d["cracks"][0]["branches"][0]["angle"] - 90.0) < 1.0


def test_against_photo_2_the_angle_follows_the_room_vertical():
    """D117: a crack vertical in photo 1 but with the phone turned 40°: photo 2's room vertical gives the angle."""
    import cv2
    from app.crack_view import reference
    r = _result(_branchy(0.0))
    th = np.radians(40.0)
    rot = np.array([[np.cos(th), -np.sin(th), 0], [np.sin(th), np.cos(th), 0], [0, 0, 1]])
    r.link_map, r.link_down, r.link_k = (rot, 1.0, 1.0), np.array([0.0, 1.0]), 1.0
    to_ref, down, horizontal, source = reference(r)
    assert source.startswith("photo 2")
    d = view_data(r)
    assert abs(d["cracks"][0]["branches"][0]["angle"] - 40.0) < 1.0


def test_controls_sit_outside_the_photo():
    """D132: chips above, tools right, legend and width graph below; only the crack and its marks on the photo."""
    from app.crack_view import PAGE
    body = PAGE[PAGE.index('<div id="v"'):PAGE.index("<script")]
    mid = body[body.index('<div id="mid">'):body.index('<div class="hud" id="tr">')]
    for el in ('id="tl"', 'id="alert"', 'id="zin"', 'id="tlay"', 'id="legend"', 'id="spark"', 'id="scalev"'):
        assert el in body and el not in mid
    assert 'id="stage"' in mid


def test_the_width_chart_holds_every_crack():
    """D134: a part per crack and branch, a button per crack, the loupe runs along; hidden and removed ones left out."""
    from app.crack_view import PAGE
    lanes = PAGE[PAGE.index("function lanes()"):PAGE.index("function spark()")]
    spark = PAGE[PAGE.index("function spark()"):PAGE.index("function scalebar()")]
    assert "CR.forEach" in lanes and "live(ci)" in lanes and "cr.paths" in lanes
    assert 'class="lane' in spark and "openLens(q.p[0], q.p[1], null)" in spark and "C.line" not in spark


def test_the_engineer_removes_by_tapping_and_drawn_spalling_is_dashed_with_its_label(monkeypatch, tmp_path):
    """D229: a tap takes a crack or a detected spalling away, "Remove all cracks", drawn spalling dashed and labelled
    beside it; the removed spalls travel with the corrections."""
    import io

    from PIL import Image

    from app import crack_view
    from app.result_blocks import save_entry_corrections
    from app.core import Wall
    buf = io.BytesIO()
    Image.new("RGB", (40, 30)).save(buf, "JPEG")
    h = crack_view.viewer_html(buf.getvalue(), None, None, engineer=True)
    for words in ("Remove all ", "Bring back", "Click a wrong crack or spalling to remove it", "Spalling (added)",
                  "removed_spalling", "function dfAt"):
        assert words in h
    monkeypatch.setattr("app.result_blocks.CORRECTIONS_DIR", tmp_path)  # never into data/
    wall = Wall()
    n = wall.add("Crack found", Image.new("RGB", (40, 30)), {"statement": "Crack found"})
    e = save_entry_corrections(wall.get(n), {"removed": [0, 2], "removed_spalling": [1], "added": []}, wall)
    assert e["removed"] == [0, 2] and e["removed_spalling"] == [1]


def test_only_test_cases_and_the_team_demo_photos_may_train():
    """D229: the team's own demo photos may train the models; a resident's photo never (rule 9)."""
    from types import SimpleNamespace

    from app.result_blocks import may_train
    assert may_train(SimpleNamespace(stats={"test": True}, demo=None))
    assert may_train(SimpleNamespace(stats={}, demo={"city": "Naples"}))
    assert not may_train(SimpleNamespace(stats={}, demo=None))


def test_a_case_without_a_crack_keeps_its_clean_photo(monkeypatch):
    """D253: no crack found, the wall still has the clean photo, so a spalling can be drawn on it."""
    import io

    from PIL import Image

    from app import core
    monkeypatch.setattr(core, "run_measured", lambda photo, *a: core.MeasuredResult(
        "No crack found", "none", None, Image.new("RGB", (40, 30), (255, 0, 0))))
    buf = io.BytesIO()
    Image.new("RGB", (40, 30), (0, 200, 0)).save(buf, "PNG")
    wall = core.Wall()
    r = core.analyse(buf.getvalue(), True, True, wall, None)
    e = wall.get(r.wall_number)
    assert e.marks is None and e.zoom is not None
    red, green, _ = Image.open(io.BytesIO(e.zoom)).convert("RGB").getpixel((20, 15))
    assert green > 150 > red  # the photo itself, not the picture with the app's marks


def test_the_tools_are_icons_with_words_and_one_line_says_what_to_do():  # D285
    from app.crack_view import PAGE
    for words in ('"Look", "V"', '"Remove", "E"', '"Draw crack", "B"', '"Draw spalling", "S"', "Photo only", "Save &amp; learn", 'id="e-undo"',
                  "draw along the missed crack", "draw around the broken area"):
        assert words in PAGE
    assert PAGE.count('data-i="') == 5  # every view tool has its icon
    spark = PAGE[PAGE.index("function spark()"):PAGE.index("function scalebar()")]
    assert 'id="knob"' in spark and "wcol(w)" in spark  # a handle to slide, in the colours of the photo's crack


def test_layers_colour_by_width_angle_or_length():
    """D289: "Length" in place of "Crack"; the cracks have their own buttons under the graph."""
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "src/app/crack_view.py").read_text(encoding="utf-8")
    assert 'mb("width", "Width") + mb("angle", "Angle") + mb("length", "Length")' in src
    assert 'mb("crack"' not in src and 'L.mode === "crack"' not in src


def test_d298_the_movement_arrows_have_a_size_on_screen():
    """D298: on a large photo the arrows were a pixel or two; now at least 14 screen pixels, thick, on a dark edge."""
    from app.crack_view import PAGE
    js = PAGE[PAGE.index("function kinArrows()"):PAGE.index("// the widest and narrowest point")]
    assert "const px = 1 / Math.max(s0, 1e-6)" in js and "KIN_MIN_PX * px" in js
    assert '"#0b1014", 7' in js and "c, 3.5, 1" in js
    assert "const KIN_MIN_PX = 14;" in PAGE


def test_the_width_along_the_cracks_is_only_on_the_experts_wall():  # Luis, 14 Dec 2026
    from app import crack_view
    body = crack_view.PAGE.split("function spark()")[1].split("\n", 2)[1]
    assert 'if (!ENG) { el.style.display = "none"; return; }' in body  # the resident's viewer has engineer=False
