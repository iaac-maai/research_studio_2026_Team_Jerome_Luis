"""D219: the crack assessment matrix v1.1 (Score = E + M + S + C) decides the category. Spec:
spec/features/score_matrix.md. The worked examples are the PDF's own (Second_Look_Assessment_Matrix_v1.1)."""
import re

import pytest

from app import builder, questions
from triage import score
from triage.score import assess, category

B = lambda **k: {"building": k}  # noqa: E731


def run(pattern, element, width, answers=None, **kw):
    return assess(pattern, element, width, 0.95, True, answers=answers or {}, **kw)


@pytest.mark.parametrize("name, args, answers, kw, want, total", [
    ("beam, vertical 0.5 mm, before 1980", ("flexural", "beam", 0.5), B(age="old"), {}, "Category 2", 5),
    ("infill, stepped diagonal 3 mm", ("diagonal_shear", "infill_wall", 3.0), {}, {"wall_from_model": False},
     "Category 2", 4),
    # D248: C 0 (nothing known about the building) does not hold 7 points back: Category 3, as the matrix says
    ("column, diagonal 0.3 mm", ("diagonal_shear", "column", 0.3), {}, {}, "Category 3", 7),
    ("load-bearing brick, diagonal 3 mm", ("diagonal_shear", "load_bearing_wall", 3.0), B(frame="brick"), {},
     "Category 3", 7),
    ("column, diagonal 0.3 mm, before 1980", ("diagonal_shear", "column", 0.3), B(age="old"), {}, "Category 3", 8),
    ("column, horizontal at top, 0.5 mm, 1975, 6 floors", ("column_horizontal", "column", 0.5),
     B(age="old", floors=6), {}, "Category 3", 8),  # D284: more than 5 floors is C = 3 at once
    ("same crack, family-built, ground floor opened, 3 floors", ("column_horizontal", "column", 0.5),
     B(built="family", past=["openfloor"], floors=3), {}, "Category 3", 6),  # D285: two questions at +1 weigh +1
])
def test_the_worked_examples_of_the_matrix(name, args, answers, kw, want, total):
    r = run(*args, answers=answers, **kw)
    assert r.level == want, (name, r.reason)
    assert r.score["total"] == [total, total], (name, r.reason)
    assert re.match(r"E \d \+ M \d \+ S \d \+ C -?\d = \d+: Category", r.reason)


def test_old_partition_crack_unchanged_is_category_1():
    r = run("flexural", "partition_wall", 1.5, {"earthquake": "yes", "changed": "no"}, wall_from_model=False)
    assert r.score["C"] == [-1, -1] and r.level == "Category 1"  # 1 + 1 + 1 - 1 = 2


def test_a_wall_of_unknown_type_is_scored_best_and_worst():
    r = run("diagonal_shear", "load_bearing_wall", 2.0)  # the model says "wall"; what carries it is not known
    assert r.score["best"] == "Category 2" and r.score["worst"] == "Category 3"
    assert r.level == "Not sure yet" and r.engineer_review and "worst case Category 3" in r.reason  # still a doubt
    assert run("diagonal_shear", "load_bearing_wall", 2.0, B(frame="infill")).level == "Category 2"
    assert run("diagonal_shear", "load_bearing_wall", 2.0, B(frame="brick")).level == "Category 3"  # D248: C 0 is no bar
    assert run("diagonal_shear", "load_bearing_wall", 2.0, B(frame="brick", age="old")).level == "Category 3"


def test_the_categories_and_the_overrides():
    assert [category(s) for s in (-1, 0, 3, 4, 5, 6, 9)] == ["Category 1"] * 3 + ["Category 2"] * 2 + ["Category 3"] * 2
    # E = 3 and S >= 1: at least 2, whatever the sum (3 + 1 + 1 = 5 would be 2 anyway; flexural 0.4 mm on a column)
    assert run("flexural", "column", 0.4).level == "Category 2"
    # E = 3 and M = 3: at least 3, even hair-thin, unless a part is 0 (here S, D237)
    assert run("diagonal_shear", "column", 0.05).level == "Category 2"
    assert run("diagonal_shear", "column", 0.3, B(age="old")).level == "Category 3"


def test_e_m_or_s_at_zero_keeps_it_out_of_category_3_but_not_c():
    """D237, D248: if E, M or S is 0 the matrix gives at most Category 2; C at 0 (nothing known about the building) or
    below never does: not knowing must not lower a level (rule 2). Red flags
    and bare steel come before the matrix and stay Category 3; a doubt stays Not sure yet (rule 2)."""
    from triage.score import zero_parts
    assert zero_parts(3, 3, 1, 0) == [] and zero_parts(3, 0, 3, 2) == ["M"] and zero_parts(2, 1, 1, -1) == []
    assert zero_parts(3, 3, 1, 1) == []
    m0 = run("surface_map", "column", 3.5, B(age="old", floors=8))  # 3 + 0 + 3 + 2 = 8
    assert m0.level == "Category 2" and "not Category 3 because M is 0" in m0.reason
    s0 = run("diagonal_shear", "column", 0.05, B(age="old"))  # 3 + 3 + 0 + 1 = 7
    assert s0.level == "Category 2" and "because S is 0" in s0.reason
    c0 = run("diagonal_shear", "column", 0.3)  # 3 + 3 + 1 + 0 = 7
    assert c0.level == "Category 3" and c0.engineer_review and "because" not in c0.reason
    for pattern, kw in (("diagonal_shear", {}), ("flexural", {}), ("diagonal_shear", {"spalling": True})):
        assert run(pattern, "column", 5.0, **kw).level == "Category 3"  # 5 mm on a column, nothing else known
    assert run("diagonal_shear", "column", 0.3, B(age="old")).level == "Category 3"  # every part counts
    assert run("diagonal_shear", "column", 0.3, red_flags=("xcol",)).level == "Category 3"  # a red flag first
    assert run("diagonal_shear", "column", 0.3, exposed_steel=True).level == "Category 3"  # bare steel first
    unclear = run(None, "column", 1.5)  # the type unknown: a doubt, never a sure Category 2
    assert unclear.level == "Not sure yet" and unclear.engineer_review


def test_the_questions_are_weighed_not_added():  # D285 (Luis, 15 Dec 2026)
    many = B(age="old", built="family", upper="tower", past=["added", "heavier", "opened"], floors=4, flats=40)
    assert run("flexural", "beam", 0.5, many).score["C_context"] == [1, 1]  # five questions at +1: +1, not +5
    two = B(age="old", others=["floors"])  # one +1, one +2: a tie, the higher
    assert run("flexural", "beam", 0.5, two).score["C_context"] == [2, 2]
    assert score.weigh([1, 2, 2]) == 2 and score.weigh([1, 1, 2]) == 1 and score.weigh([3, 3, 3, 1, 1, 1, 1]) == 3
    assert score.weigh([]) == 0 and score.weigh([-1]) == -1 and score.weigh([1, -1]) == 1


def test_the_cracks_floor_weighs():  # D285: ground or first +1, top -1, between 0
    assert score.floor_weight(B(level=0, floors=4))[0].lo == 1
    assert score.floor_weight(B(level=1, floors=4))[0].lo == 1
    assert score.floor_weight(B(level=2, floors=4))[0].lo == 0
    assert score.floor_weight(B(level=3, floors=4))[0].lo == -1
    assert score.floor_weight(B(level=-1, floors=4))[0].lo == 1  # under the ground
    assert score.floor_weight(B(level=1, floors=2))[0].lo == 1  # first floor and top: the cautious reading
    assert score.floor_weight({"floor": "top"})[0].lo == -1
    r = score.floor_weight({"floor": "dont_know"})[0]
    assert (r.lo, r.hi) == (0, 1) and score.floor_weight({})[0].hi == 0
    top = run("flexural", "beam", 0.5, B(level=3, floors=4))
    assert top.score["C_context"] == [-1, -1]


def test_dont_know_gives_u_only_when_the_category_changes():
    same = run("flexural", "beam", 0.5, B(dunno=["built"]))  # 2 + 1 + 1 + (0 or 1) = 4 or 5: both Category 2
    assert same.score["C_context"] == [0, 1] and same.level == "Category 2"
    differs = run("flexural", "beam", 1.5, B(dunno=["built"]))  # 2 + 1 + 2 + (0 or 1) = 5 or 6
    assert differs.score["best"] == "Category 2" and differs.score["worst"] == "Category 3"
    assert differs.level == "Not sure yet" and differs.engineer_review


def test_hazard_counts_for_the_next_earthquake_only():
    seismic = {"hazard": {"found": True, "raises": True, "band": "high", "pga_g": 0.4}}
    r = run("flexural", "slab", 0.2, {}, seismic=seismic)  # 2 + 0 + 0 = 2, +1 hazard = 3
    assert r.score["C_context"] == [1, 1] and r.level == "Category 1"
    r = run("flexural", "beam", 1.5, B(age="old"), seismic=seismic)  # 2 + 1 + 2 + 2 = 7
    assert r.level == "Category 3" and r.now == "Category 2"  # risk now: red only if E = 3


def test_red_flags_first_including_the_state_now_and_a_sagging_ceiling():
    assert run("flexural", "beam", 0.1, red_flags=("lean",)).level == "Category 3"
    a = builder.answers({"state": ["half", "drips"]})
    assert a["red_flags"] == ["ground"]  # one side went down: D6
    assert builder.answers({"state": ["pieces"]})["red_flags"] == ["loose"]  # D7
    assert "red_flags" not in builder.answers({"state": ["drips", "shakes"]})


def test_gates_stay_before_the_score():
    assert assess("flexural", "beam", 0.5, 0.95, False).level == "Retake"
    assert assess("flexural", "beam", 0.5, 0.5, True).level == "Not sure yet"  # low model confidence (rule 2)
    assert assess("flexural", None, 0.5, 0.95, True).level == "Not sure yet"
    # D220: no card: S = 1 as the matrix says, the category is given and marked "estimated"
    col = assess("column_horizontal", "column", None, 0.95, True)  # 3 + 1 + 1 = 5
    assert col.level == "Category 2" and col.estimated and col.score["S_estimated"]
    assert "S 1 (estimated)" in col.reason and "Category 2, estimated" in col.reason and "no bank card" in col.reason
    no_width = assess("surface_map", "slab", None, 0.95, True)  # 2 + 0 + 1 = 3 would be Category 1
    assert no_width.level == "Not sure yet" and no_width.estimated  # rule 3: Category 1 is earned
    est = assess("surface_map", "slab", 0.05, 0.95, True, width_estimated=True)
    assert est.level == "Not sure yet" and "estimated" in est.reason
    assert not assess("flexural", "beam", 0.5, 0.95, True).estimated


def test_offset_and_sounds_are_asked_after_the_photo_and_counted():
    assert {"offset", "sounds"} <= set(questions.BY_KEY)
    assert run("flexural", "beam", 0.5, {"offset": "clear"}).score["S"] == [3, 3]
    assert run("flexural", "beam", 0.5, {"sounds": "yes", "sticking": "yes"}).score["C_change"] == [2, 2]


def test_the_two_deleted_questions_and_dont_know_by_name():
    js = builder.source()
    assert "Are some posts short?" not in js and "How strong was the earthquake" not in js
    assert "S.dunno" in js and "dunno" in js.split("function exportS")[1].split("}")[0]
    facts = builder.building_facts({"age": "unknown", "dunno": ["flats", "nonsense"]})
    assert facts["dunno"] == ["age", "flats"]


def test_no_safe_word_in_any_reason():
    for r in (run("surface_map", "slab", 0.1), run("diagonal_shear", "column", 2.0)):
        assert not re.search(r"\bsafe\b|clearance|permit", r.reason, re.I)


def test_version_and_risk_words():
    r = run("surface_map", "slab", 0.1)
    assert score.VERSION == "v1.1" and r.risks()["now"] == "Low" and r.risks()["quake"] == "Low"



def test_a_diagonal_crack_on_any_wall_stays_m3():
    """D224: the infill row (diagonal M 2) was tried on the checking set and gave Category 2 to three broken infill
    walls the team rated Category 3, so a diagonal crack on a wall stays M 3 until an expert's levels say otherwise."""
    for frame in (None, "infill", "brick"):
        r = assess("diagonal_shear", "load_bearing_wall", None, 0.95, True,
                   answers={"building": {"frame": frame}} if frame else None)
        assert r.score["M"] == [3, 3]

def test_spalling_on_a_column_is_never_cosmetic():
    """D225: a column with spalling and an unclear or map-like crack is M at least 1: with S 2 that is Category 3,
    also when nothing is known about the building (C 0, D248)."""
    for pattern in (None, "surface_map"):
        r = assess(pattern, "column", None, 0.95, True, spalling=True)
        assert r.score["M"][0] >= 1 and r.level == "Category 3"
        r = assess(pattern, "column", None, 0.95, True, spalling=True, answers=B(age="old"))
        assert r.score["M"][0] >= 1 and r.level == "Category 3"
    assert assess("surface_map", "column", None, 0.95, True).score["M"] == [0, 0]  # no spalling: unchanged


def test_missing_paint_or_plaster_without_a_crack_is_small_only_on_a_wall():
    """D235: no crack, only the edges of missing paint or plaster, on a wall: Category 2. D260: on a column, beam or
    ceiling it may be the concrete cover: broken pieces seen give Category 3, else an expert decides; never Category 2.
    Steel and red flags still come first."""
    a = {"changed": "yes"}
    for wall in ("load_bearing_wall", "infill_wall"):
        assert score.assess(None, wall, None, 0.9, True, spalling=True, answers=a,
                            finish_loss_only=True).level == "Category 2"
    for main in ("column", "beam", "slab"):
        assert score.assess(None, main, None, 0.9, True, spalling=True, finish_loss_only=True).level == "Category 3"
        assert score.assess(None, main, None, 0.9, True, finish_loss_only=True).level == "Not sure yet"
    assert score.assess(None, None, None, 0.9, True, spalling=True, finish_loss_only=True).level == "Not sure yet"
    assert score.assess(None, "column", None, 0.9, True, exposed_steel=True, finish_loss_only=True).level == "Category 3"
    assert score.assess(None, "column", None, 0.9, True, red_flags=("lean",), finish_loss_only=True).level == "Category 3"


def test_a_small_patch_of_lost_coat_is_category_2_never_1_and_never_hides_a_danger():  # D277
    def at(element="column", **k):
        return assess(None, element, None, .9, True, spalling=True, small_loss=True, **k).level
    assert at() == "Category 2" and at("load_bearing_wall") == "Category 2"
    assert at(exposed_steel=True) == "Category 3" and at(red_flags=("collapse",)) == "Category 3"
    assert at(None) == "Not sure yet"


def test_the_context_ends_at_plus_3():  # D278
    a = {"building": {"others": ["x"], "age": "old", "use": "school"}, "earthquake": "yes", "changed": "yes", "sticking": "yes",
         "sounds": "yes"}
    r = assess("flexural", "beam", .2, .9, True, answers=a)
    assert r.score["C"] == [3, 3]
    from app import matrix_edit, matrix_view
    assert list(matrix_edit.SCALE["C"]) == [-1, 0, 1, 2, 3] == sorted(matrix_view.SCALE["C"])


# ---- D284: Enrique's remarks on the fifty cases (15 Dec 2026) ------------------------------------------------------

def test_more_than_five_floors_is_c_three_at_once_and_touching_is_said():
    r = run("flexural", "beam", 0.5, B(floors=6, touching="yes"))
    assert r.score["C_context"] == [3, 3] and "touching the next building" in r.reason
    assert run("flexural", "beam", 0.5, B(floors=5)).score["C_context"] == [0, 0]
    assert run("flexural", "beam", 0.5, B(floors_map=7)).score["C_context"] == [3, 3]  # the map may only raise


def test_a_balcony_is_e_one_and_the_answer_says_keep_off_it():
    beam = run("flexural", "beam", 1.5, {}, spalling=True)  # 2 + 1 + 2 = 5
    balc = run("flexural", "beam", 1.5, {}, spalling=True, balcony=True)  # 1 + 1 + 2 = 4
    assert beam.score["E"] == [2, 2] and balc.score["E"] == [1, 1] and balc.score["balcony"]
    assert balc.level == "Category 2" and score.BALCONY_ADVICE in balc.reason
    hard = run("diagonal_shear", "beam", 4.0, {}, spalling=True, balcony=True)  # 1 + 3 + 3 = 7: still Category 3
    assert hard.level == "Category 3"
    assert run("diagonal_shear", "column", 0.5, {}, balcony=True).score["E"] == [3, 3]  # a column stays a column
    assert run("flexural", "beam", 1.5, {}, exposed_steel=True, balcony=True).level == "Category 3"  # gates first


def test_a_measured_hairline_along_a_wall_joint_is_the_finish():
    a = B(frame="concrete")
    a["near_joint"] = "yes"
    r = run("flexural", "load_bearing_wall", 0.1, a)
    assert r.score["E"] == [0, 0] and r.level == "Category 1"
    assert run("diagonal_shear", "load_bearing_wall", 0.1, a).score["E"] != [0, 0]  # diagonal: not the finish
    assert run("flexural", "load_bearing_wall", None, a).level != "Category 1"  # no width: never earned
    assert run("flexural", "column", 0.1, a).score["E"] == [3, 3]  # only walls


def test_a_column_beside_a_window_may_be_short():
    r = run("column_horizontal", "column", 0.5, {"near_opening": "yes"})
    assert r.score["M"] == [1, 3] and r.level in ("Not sure yet", "Category 3")


def test_many_cracked_elements_count_two():  # D285: weighed in the context, a question before the photos
    assert run("flexural", "beam", 0.5, B(others=["next"])).score["C_context"] == [1, 1]
    assert run("flexural", "beam", 0.5, B(others=["floors"])).score["C_context"] == [2, 2]


def test_rust_with_spalling_is_slow_damage_for_the_risk_now():
    r = run("along_bar", "beam", 2.0, B(age="old"), spalling=True, rust_stain=True)
    assert r.now in ("Category 2", None) and r.now != "Category 3"


def test_built_before_the_countrys_seismic_code():
    assert score.code_year("HT")[0] == 2012 and score.code_year("ES")[0] == 1974 and score.code_year("XX")[0] == 1980
    late = dict(score.vulnerable_signs(B(age="fresh", country="HT")))
    assert late["built before its seismic code (2012) or not known"] == "maybe"
    mapped = dict(score.vulnerable_signs(B(year_map=1985, country="HT")))
    assert mapped["built before its seismic code (2012) or not known"] == "yes"
    assert dict(score.vulnerable_signs(B(age="fresh")))["built before 1980 or not known"] == "no"


def test_the_unsure_level_is_called_not_sure_yet():
    assert score.U == "Not sure yet"


def test_the_drawing_gives_the_score_its_neighbours_and_its_country():
    f = builder.building_facts({"touch": [1], "hh": {"code": "ht"}, "floors": 6})
    assert f["touching"] == "yes" and f["country"] == "HT"
    assert builder.building_facts({"touch": []})["touching"] == "no"
