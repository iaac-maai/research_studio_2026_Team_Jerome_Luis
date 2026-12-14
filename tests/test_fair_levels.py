"""D222: the checking set, its fair levels and the score (spec/features/fair_levels.md)."""

import json

from PIL import Image

from experiments import fair_levels as fl


def test_ids_and_halves_are_fixed():
    a = fl.case_id("survey", "data/raw/x.jpg|1,2,3,4")
    assert a == fl.case_id("survey", "data/raw/x.jpg|1,2,3,4") and a.startswith("H-") and len(a) == 10
    assert fl.case_id("field", "pair_3") == "F-pair_3"
    assert fl.half(a) == fl.half(a) and fl.half(a) in ("fix", "check")
    halves = [fl.half(f"H-{i:08x}") for i in range(200)]
    assert 70 < halves.count("fix") < 130  # about half and half


def test_the_set_is_collected_from_field_pairs_and_survey_crops(tmp_path):
    field, raw = tmp_path / "field", tmp_path / "data" / "raw"
    field.mkdir(); raw.mkdir(parents=True)
    for name in ("pair_2_crack", "pair_2_element", "pair_10_crack"):
        Image.new("RGB", (40, 30)).save(field / f"{name}.jpg")
    Image.new("RGB", (80, 60)).save(raw / "a.jpg")
    b = {"cases": [{"field": "pair_2"}, {"photo": "data/raw/a.jpg", "crop": [0, 0, 20, 20], "question": "q1"}]}
    t = {"cases": [{"photo": "data/raw/a.jpg", "crop": [0, 0, 20, 20]}, {"photo": "data/raw/missing.jpg", "crop": [0, 0, 1, 1]}]}
    (tmp_path / "b.json").write_text(json.dumps(b)); (tmp_path / "t.json").write_text(json.dumps(t))
    cases = fl.collect(field, tmp_path / "b.json", tmp_path / "t.json", tmp_path)
    assert [c["id"] for c in cases[:2]] == ["F-pair_2", "F-pair_10"]  # in pair order, 2 before 10
    assert cases[0]["card"] and cases[0]["element"] and cases[1]["element"] is None
    survey = [c for c in cases if c["source"] == "haiti2010"]
    assert len(survey) == 1 and survey[0]["question"] == "q1" and not survey[0]["card"]  # one crop, once


def test_the_page_is_blind_and_local(tmp_path):
    raw = tmp_path / "a.jpg"
    Image.new("RGB", (300, 200), "grey").save(raw)
    case = {"id": "H-00000001", "card": False, "crack": str(raw), "element": str(raw), "crop": [0, 0, 100, 100]}
    path = fl.page([case], tmp_path / "out")
    html = path.read_text(encoding="utf-8")
    assert "H-00000001" in html and "the app's answer is hidden" in html and "not an expert" in html
    assert "level" not in json.loads((tmp_path / "out" / "cases.json").read_text())[0]  # no app output stored
    with Image.open(tmp_path / "out" / "img" / "H-00000001_1.jpg") as im:
        assert im.size == (100, 100)  # the close-up is the crop


def test_two_people_merge_agree_and_disagree():
    j = {"name": "J", "answers": {"a": {"level": "Category 2", "seen": ["crack"], "element": "column"},
                                  "b": {"level": "Category 1"}, "c": {"level": "nonsense"}}}
    l = {"name": "L", "answers": {"a": {"level": "Category 2", "seen": ["damp"]}, "b": {"level": "Category 3"}}}
    m = fl.merge([j, l])
    assert m["a"]["agree"] and m["a"]["level"] == "Category 2" and m["a"]["seen"] == ["crack", "damp"]
    assert not m["b"]["agree"] and m["b"]["level"] is None
    assert "c" not in m


def test_the_score_counts_over_under_and_missed_category_3():
    fair = {k: {"agree": True, "level": v} for k, v in
            {"a": "Category 1", "b": "Category 2", "c": "Category 3", "d": "Category 3", "e": "Expert needed"}.items()}
    fair["x"] = {"agree": False, "level": None}
    app = {"a": "Category 3", "b": "Category 2", "c": "Category 2", "d": None, "e": "Expert needed", "x": "Category 1"}
    s = fl.score(app, fair)
    assert s["cases"] == 5 and s["rated"] == 4 and s["same"] == 2  # b and e; x left out (no agreement)
    assert s["over"] == 1 and s["under"] == 1 and s["missed_high"] == 1  # c: fair 3, app 2
    assert s["none"] == 1 and s["confusion"]["Category 3"]["Expert needed"] == 1  # no level: sent to a person
    assert fl.score(app, fair, ids=["b"])["same_share"] == 1.0
