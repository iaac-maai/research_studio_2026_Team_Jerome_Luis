"""D158: Enrique's questions, for the resident (drawings) and for the expert (his reading, two risks)."""
import csv
import io

from app import builder, building_view
from app.engineer_reading import NOT_SURE, OPTIONS, case_id, clean, disagrees, latest, save, to_csv

NEW_ONE = ("kind", "built", "front", "deep", "people", "core", "made")  # D219: shaking deleted
BASE = {"outline": [[-5, -5], [5, -5], [5, 5], [-5, 5]]}


def test_only_known_options_and_missing_is_cannot_tell():
    got = clean({"use_now": "Low", "next_quake": "safe", "element": "Column"})
    assert got["use_now"] == "Low" and got["element"] == "Column"
    assert got["next_quake"] == NOT_SURE and got["mode"] == NOT_SURE  # never low by default (rule 2)
    assert all(NOT_SURE in opts for opts in OPTIONS.values())


def test_no_option_says_safe():
    for opts in OPTIONS.values():
        assert not any("safe" in o.lower() for o in opts)


def test_readings_save_newest_wins_and_export(tmp_path):
    f = tmp_path / "r.jsonl"
    save("abc", 3, "Category 2", {"use_now": "Low"}, file=f)
    save("abc", 3, "Category 2", {"use_now": "High", "next_quake": "High"}, "shear in a column", file=f)
    save("def", 4, "Expert needed", {}, file=f)
    rows = latest(f)
    assert rows["abc"]["use_now"] == "High" and rows["abc"]["note"] == "shear in a column" and len(rows) == 2
    table = list(csv.DictReader(io.StringIO(to_csv(rows))))
    assert {r["app_level"] for r in table} == {"Category 2", "Expert needed"} and "next_quake" in table[0]


def test_the_same_photo_keeps_its_id():
    assert case_id(b"photo") == case_id(b"photo") != case_id(b"other")


def test_look_again_flags_follow_his_rule_of_thumb():
    assert disagrees(clean({"main": "Yes, a main element", "use_now": "Low", "next_quake": "High"}))
    assert disagrees(clean({"mode": "Shear (brittle)", "use_now": "High", "next_quake": "Medium"}))
    assert not disagrees(clean({"main": "Yes, a main element", "mode": "Shear (brittle)", "use_now": "High",
                                "next_quake": "High"}))


def test_new_answers_reach_the_wall_checked_and_never_the_rules():
    sent = {**BASE, "kind": "frame", "built": "family", "front": "mid", "deep": "big", "people": "many", "core": "box",
            "made": "brick", "others": ["next", "floors", "<script>"], "past": ["quake"]}
    out = building_view.for_engineers(sent, False)
    for k in NEW_ONE:
        assert out[k] == sent[k]
    assert out["others"] == ["next", "floors"]
    assert building_view.for_engineers({**BASE, "kind": "<b>x</b>", "people": 5}, False)["kind"] is None
    assert not set(builder.answers(sent)) & {*NEW_ONE, "others"}  # no rule reads them (rule 5)


def test_open_answers_are_read_on_the_worse_side():
    told = {**BASE, "kind": "house", "made": "concrete", "built": "firm", "people": "few", "front": "tiny",
            "floors": 1, "others": [], "past": []}
    assert building_view.worse_side(building_view.for_engineers(told, False)) == []
    worse = building_view.worse_side(building_view.for_engineers({**BASE, "made": "plaster", "floors": 3,
                                                                  "past": ["quake"]}, False))
    text = " ".join(worse)
    for part in ("posts and beams", "concrete", "without an expert", "more than 20", "large", "concrete box",
                 "may be more"):  # D219: the shaking is no longer asked
        assert part in text, part
    assert "many floors" not in text  # the floors were told


def test_the_code_lookup_needs_a_shared_place():
    assert building_view.code_note(building_view.for_engineers(BASE, False)) == ""
    shared = building_view.for_engineers({**BASE, "lat": 41.4, "lon": 2.2}, True)
    assert "IAEE" in building_view.code_note(shared)


def test_the_drawing_asks_every_new_question():
    js = builder.source()
    for words in ("Who built it?", "How many people sleep or work here?",
                  "Are the other walls and columns OK?"):  # D184, D186, D189, D294: deleted or reworded
        assert words in js, words
    assert "How strong was the earthquake" not in js and "const SHAKES = " not in js  # D219: from the place and date
    for name in ("KINDS", "PACES", "PEOPLE", "BUILDERS", "CORES", "MADE", "OTHERS"):
        assert f"const {name} = " in js, name
