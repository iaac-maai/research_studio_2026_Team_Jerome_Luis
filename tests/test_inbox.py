"""Simulated residents: the test inbox and the simulator (spec/features/class_demo.md, D59). No model file needed."""

import threading

import numpy as np
import pytest
from PIL import Image

from app import inbox, simulate
from app.core import Wall
from measure.synthetic import CRACK_MM, make_demo
from test_app_measure import DEMO_MODEL
from test_element_predict import FakeElementModel


def _case(folder, name, crack, element=None, meta=None):
    simulate._write(folder / name, crack, element, meta or {"card_placed": True, "kind": "test"})


def _crack():
    grey, _ = make_demo(1.0)
    return Image.fromarray(np.repeat(grey.astype(np.uint8)[..., None], 3, axis=2))


def test_a_case_goes_through_the_pipeline_onto_the_wall_marked_test(tmp_path):
    box = tmp_path / "inbox"
    box.mkdir()
    _case(box, "a", _crack(), _crack().convert("L").convert("RGB"))
    wall = Wall()
    info = inbox.process_case(inbox.ready_cases(box)[0], wall, DEMO_MODEL, "cpu", threading.Lock(),
                              FakeElementModel("beam"), None)
    e = wall.get(info["number"])
    assert e.stats["test"] is True and e.stats["measured"] and e.stats["element"]["answer"] == "beam"
    assert e.stats["triage"]["level"]
    assert not list(box.glob("a")) and list((box / "done").iterdir())  # moved to done/


def test_half_written_cases_are_left_alone(tmp_path):
    (tmp_path / "x.part").mkdir()
    (tmp_path / "x.part" / "case.json").write_text("{}")
    (tmp_path / "y").mkdir()  # no case.json yet
    assert inbox.ready_cases(tmp_path) == []


def test_a_broken_case_never_stops_the_inbox(tmp_path):
    (tmp_path / "bad").mkdir()
    (tmp_path / "bad" / "case.json").write_text("{}")  # no crack.jpg
    info = inbox.process_case(tmp_path / "bad", Wall(), DEMO_MODEL, "cpu", threading.Lock(), None, None)
    assert "error" in info and (tmp_path / "done").exists()


def test_real_uploads_are_not_marked_test():
    from app.core import analyse
    import io
    buf = io.BytesIO()
    _crack().save(buf, "JPEG")
    assert analyse(buf.getvalue(), True, False, Wall(), DEMO_MODEL).test is False


def test_the_crack_shape_can_be_chosen_and_the_default_is_unchanged():
    a, ta = make_demo(1.0)
    assert ta["length_mm"] == pytest.approx(np.linalg.norm(np.diff(CRACK_MM, axis=0), axis=1).sum())
    _, tb = make_demo(1.0, crack_mm=simulate.SHAPES["horizontal"])
    assert tb["length_mm"] != ta["length_mm"]


def test_the_simulated_cracks_stay_clear_of_the_card_and_inside_the_photo():
    for name, line in simulate.SHAPES.items():
        p = np.asarray(line, float)
        assert (p[:, 0] > 2).all() and (p[:, 0] < 198).all() and (p[:, 1] > 2).all() and (p[:, 1] < 148).all(), name
        on_card = (p[:, 0] >= 15) & (p[:, 0] <= 101) & (p[:, 1] >= 60) & (p[:, 1] <= 114)
        assert not on_card.any(), name


def test_ten_cases_with_a_card_and_an_element_photo():
    assert len(simulate.CASES) == 10 and {c[2] for c in simulate.CASES} == {"column", "beam", "wall"}
    assert all(isinstance(c[3], int) for c in simulate.CASES)  # a real PHI-Net photo for photo 2
    assert all(c[1] >= 0.6 for c in simulate.CASES)  # thinner is under 3 px at the synthetic scale


def test_sam_reaches_the_simulated_residents_too(tmp_path):
    """D70: the test inbox hands SAM 3.1 to each case like the phone page, so the wall shows 'Lies on' for them."""
    box = tmp_path / "inbox"
    box.mkdir()
    _case(box, "a", _crack(), _crack().convert("L").convert("RGB"))
    wall = Wall()
    calls = []
    info = inbox.process_case(inbox.ready_cases(box)[0], wall, DEMO_MODEL, "cpu", threading.Lock(),
                              FakeElementModel("beam"), None, parts_model=lambda rgb: calls.append(1) or [])
    assert calls and wall.get(info["number"]).stats["parts"] is not None


def test_demo_places_are_one_country_each_all_over_the_world(monkeypatch):  # D254, D271
    import json
    places = json.loads(simulate.PLACES.read_text(encoding="utf-8"))["places"]
    assert len(places) >= 110 and len({(p["lat"], p["lon"]) for p in places}) == len(places)
    field = json.loads(simulate.FIELD_PLACES.read_text(encoding="utf-8"))["places"]
    everywhere = [p["country"] for p in places + field]
    assert len(set(everywhere)) == len(everywhere) >= 150  # one case per country, the field photos and the others together
    assert len({p["continent"] for p in places}) == 6 and len({p["continent"] for p in field[:27]}) == 6
    monkeypatch.setattr(simulate, "_buildings", dict)  # no building file: only a dot and a name
    meta = simulate.placed({"card_placed": True, "kind": "k"}, 1, places)
    assert meta["card_placed"] and meta["simulated"] and set(meta["demo"]) == {"place"}
    assert simulate.placed({}, len(places) + 1, places)["demo"] == meta["demo"]


def test_one_field_visit_can_be_sent_alone(tmp_path, monkeypatch):  # D258
    for visit, n in (("team", 1), ("visit2", 11)):
        (tmp_path / visit).mkdir()
        for part in ("crack", "element"):
            Image.new("RGB", (40, 40)).save(tmp_path / visit / f"pair_{n}_{part}.jpg")
    assert len(list(simulate.field_cases(tmp_path))) == 2
    (_, element, meta), = simulate.field_cases(tmp_path, "visit2")
    assert element is not None and "pair 11" in meta["kind"]


def test_the_team_field_photos_have_their_own_demo_places():  # D261
    import json
    cities = json.loads(simulate.FIELD_PLACES.read_text(encoding="utf-8"))["places"]
    assert {"Spain", "Lebanon"} <= {c["country"] for c in cities} and cities[0]["city"] == "Barcelona"
    kind = "FIELD: team photo pair 11 with a bank card (local only, D87)"
    meta = simulate.placed({"kind": kind}, 5, [{"city": "X"}])
    assert meta["demo"]["place"]["city"] == "Barcelona" and meta["simulated"]  # still a TEST case
    assert len({simulate.field_place(kind.replace("11", str(n)))["city"] for n in range(1, 38)}) == 37


def test_a_demo_case_stands_in_a_real_building_with_the_whole_survey():  # D262
    from app import builder, fill_buildings, osm_tiles
    square = [[10.0, 10.0], [22.0, 10.0], [22.0, 22.0], [10.0, 22.0]]
    small = {"outline": [[0, 0], [2, 0], [2, 2], [0, 2]], "footprint_m2": 4.0, "storeys": 2, "distance_m": 0.0}
    house = {"outline": square, "footprint_m2": 144.0, "storeys": 3, "distance_m": 14.0}
    street = {"kinds": ["street"], "area": False, "points": [[-40.0, 5.0], [60.0, 5.0]]}
    place = {"city": "X", "country": "Y", "continent": "Europe", "lat": 41.0, "lon": 2.0}
    c = fill_buildings.fill(place, near=lambda la, lo: {"buildings": [small, house]},
                            around=lambda la, lo: {"found": True, "features": [street]}, land=lambda *a: {})
    b = c["building"]
    assert abs((c["place"]["lat"] - 41.0) * 111_320 - 16) < 0.5  # in the middle of the house, not at the centre
    assert b["outline"][0] == [-6.0, -6.0] and b["floors"] == 3 and len(b["around"]) == 1
    assert "frame" in b["dunno"] and b["frame"] is None  # a made-up answer never lowers a wall
    facts = builder.answers(b)
    assert facts["building"]["floors"] == 3 and "red_flags" not in facts and c["knock"] in ("solid", "hollow")
    assert fill_buildings.fill(place, near=lambda la, lo: {"buildings": [small]}) is None  # nothing rather than a box
    # the tile reader: one square building, kind 3
    assert osm_tiles._shape([9, 4, 4, 26, 18, 0, 0, 18, 17, 0, 15]) == [[(2, 2), (11, 2), (11, 11), (2, 11)]]


def test_the_team_can_say_the_element_when_no_photo_shows_it(tmp_path):  # D280
    box = tmp_path / "inbox"
    box.mkdir()
    _case(box, "a", _crack(), None, {"card_placed": True, "kind": "test", "element_said": {"element": "beam", "runs": "up"}})
    _case(box, "b", _crack(), None, {"card_placed": True, "kind": "test"})
    _case(box, "c", _crack(), None, {"card_placed": True, "kind": "test", "element_said": {"element": "roof"}})
    wall = Wall()
    a, b, c = (wall.get(inbox.process_case(p, wall, DEMO_MODEL, "cpu", threading.Lock(), FakeElementModel("beam"),
                                           None)["number"]).stats for p in inbox.ready_cases(box))
    assert a["element"]["said"] and a["element"]["source"] == "told by the team" and a["triage"]["element"] == "beam"
    angle = a["crack"]["shape"]["angle_to_vertical_deg"]
    assert a["location"]["crack_to_axis_deg"] == pytest.approx(angle) and a["location"]["position"] == "unknown"
    assert b["element"] is None and b["triage"] is None and c["triage"] is None  # nothing said, nothing decided
    from app.case_panel import tiles
    assert "told by the team" in tiles(a) and "100%" not in tiles(a).split("Crack type")[0]


def test_every_simulated_case_has_a_place_by_default(tmp_path, monkeypatch):  # D299
    import json
    monkeypatch.setattr(simulate, "INBOX", tmp_path / "inbox")
    monkeypatch.setattr(simulate, "_buildings", dict)
    monkeypatch.setattr(simulate, "card_cases", lambda n: [(Image.new("RGB", (40, 40)), None, {"card_placed": True, "kind": "k"})] * n)
    simulate.main(["--synthetic", "--no-field", "--n", "2", "--delay", "0"])
    metas = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((tmp_path / "inbox").glob("*/case.json"))]
    assert len(metas) == 2 and all(m["demo"]["place"]["city"] and m["simulated"] for m in metas)
    monkeypatch.setattr(simulate, "INBOX", tmp_path / "bare")
    simulate.main(["--synthetic", "--no-field", "--no-places", "--n", "1", "--delay", "0"])
    meta, = [json.loads(p.read_text(encoding="utf-8")) for p in (tmp_path / "bare").glob("*/case.json")]
    assert "demo" not in meta
