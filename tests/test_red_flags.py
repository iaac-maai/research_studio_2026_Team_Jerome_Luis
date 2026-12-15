"""D216: Enrique's red flags D1 to D8 (one question with pictures), short columns and earlier damage
(spec/features/red_flags.md)."""

import math
import re
from pathlib import Path

import pytest

from app import builder
from triage import red_flags as rf
from triage.advice import advice
from triage.matrix import assess
from triage.two_risks import building_signs, risks

APP = Path(__file__).resolve().parents[1] / "src" / "app"


def test_eight_flags_in_enriques_order():
    assert [v[0] for v in rf.FLAGS.values()] == [f"D{i}" for i in range(1, 9)] + ["D1/D6", "D2/D5"]  # two pictures, two flags each


@pytest.mark.parametrize("flag", list(rf.FLAGS))
def test_any_flag_is_category_3_even_on_an_unusable_photo(flag):
    for image_ok in (True, False):
        r = assess("none", "unknown", math.nan, math.nan, image_ok, red_flags=(flag,))
        assert r.level == "Category 3" and r.engineer_review and rf.FLAGS[flag][0] in r.reason
    assert "leave" in rf.reason((flag,)) or flag == "loose"


def test_flags_beat_a_category_1_reading():
    calm = assess("surface_map", "wall", 0.1, 0.99, True)
    assert calm.level != "Category 3"
    assert assess("surface_map", "wall", 0.1, 0.99, True, red_flags=("lean",)).level == "Category 3"


def test_no_flag_changes_nothing():
    assert assess("surface_map", "wall", 0.1, 0.99, True, red_flags=()) == assess("surface_map", "wall", 0.1, 0.99, True)


def test_reason_is_one_sentence_and_says_what_to_do():
    r = rf.reason(("loose", "lean"))
    assert r.count(".") == 1 and r.endswith("(D216).")
    assert "leans (D1)" in r and "loose (D7)" in r and "leave the building" in r
    assert "red" in rf.reason(("loose",))
    assert "emergency number" in rf.reason(("danger",))
    with pytest.raises(ValueError):
        rf.reason(())


def test_flags_of_keeps_known_keys_only():
    assert rf.flags_of({"red_flags": ["danger", "x", "lean"]}) == ("lean", "danger")
    assert rf.flags_of({"red_flags": "lean"}) == () and rf.flags_of(None) == ()


def test_advice_starts_with_the_flag():
    out = advice("Category 3", answers={"red_flags": ["stairs"]})
    assert out[0].startswith("Leave the building, not by these stairs now")
    out = advice("Category 3", answers={"red_flags": ["loose"]})
    assert out[0].startswith("Keep everyone away") and any(o.startswith("Leave the room") for o in out)


def test_drawing_answers_carry_the_flags_and_never_an_empty_list():
    assert builder.answers({"alarm": ["xcol", "nonsense"]})["red_flags"] == ["xcol"]
    assert "red_flags" not in builder.answers({"alarm": []})
    assert "red_flags" not in builder.answers({"alarm": None})


def test_earlier_damage_raises_the_earthquake_risk_once():
    assert building_signs({"short": "band"}) == []  # D219: short columns are no longer asked
    assert building_signs({"past": ["damaged"]}) == ["it was damaged before"]
    r = risks("Category 1", None, "wall", {"past": ["damaged", "quake"]})
    assert r["now"] == "Low" and r["quake"] == "Medium"  # building signs count once together


def test_short_is_no_longer_kept_with_the_building_facts():
    assert "short" not in builder.building_facts({"short": "band"})  # D219


def test_the_pictures_and_the_question_are_in_the_drawing():
    art, flow = (APP / "builder_art.js").read_text(), (APP / "builder.js").read_text()
    block = art[art.index("const ALARMS = {"):art.index("};", art.index("const ALARMS = {"))]
    asked = re.findall(r"^  (\w+): \[", block, re.M)
    from app.builder import STATE_FLAGS
    states = art[art.index("const STATES = {"):art.index("};", art.index("const STATES = {"))]
    in_states = {STATE_FLAGS[k] for k in re.findall(r"^  (\w+): \[", states, re.M) if k in STATE_FLAGS}
    covers = {"sinks": {"lean", "ground"}, "falls": {"collapse", "stairs"}}
    shown = set(asked) | {k for a in asked for k in covers.get(a, ())} | in_states
    assert len(asked) <= 6 and shown == set(rf.FLAGS)  # every red flag asked, at most six pictures a question
    assert "const SHORTS = {" not in art and "  damaged: [" in art  # D219: the short-columns question is deleted
    assert "['Structure', [['frame'], ['alarm'], ['others']]]" in flow and "['short'," not in flow and "alarm() {" in flow
