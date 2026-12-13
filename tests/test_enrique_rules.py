"""D164 to D168: Enrique's points as written rules (spec/features/enrique_rules.md)."""
import itertools

import pytest

from app import builder
from app.verdict import card_html, element_line
from triage.consequence import consequences
from triage.crack_types import COLUMN_FLAT, DRAWINGS, gallery_html, info
from triage.matrix import ELEMENTS, LEVELS, PATTERNS, ROLE, assess, triage, width_band
from triage.two_risks import FROM_LEVEL, RISKS, risks

MAIN = [e for e in ELEMENTS if ROLE[e] == "main"]
SECONDARY = [e for e in ELEMENTS if ROLE[e] == "secondary"]


# ---- D164: the element first ----
def test_roles():
    assert set(MAIN) == {"column", "beam", "slab", "load_bearing_wall"}
    assert set(SECONDARY) == {"infill_wall", "partition_wall"}


@pytest.mark.parametrize("pattern,element,width,loc", list(itertools.product(
    PATTERNS, MAIN, [0.0, 0.1, 0.5, 2, 5], ["middle", "end_zone", "unknown"])))
def test_a_main_element_is_never_category_1(pattern, element, width, loc):
    level = triage(pattern, element, width, 0.95, True, location=loc)
    assert level != "Category 1"


def test_a_partition_goes_one_step_down_never_below_1():
    assert triage("flexural", "partition_wall", 0.5, 0.9, True, location="middle") == "Category 1"  # base Category 2
    assert triage("flexural", "partition_wall", 2.0, 0.9, True, location="middle") == "Category 2"  # base Category 3
    assert triage("surface_map", "partition_wall", 0.1, 0.9, True) == "Category 1"  # base 1 stays 1
    r = assess("flexural", "partition_wall", 0.5, 0.9, True, location="middle")
    assert "carries only itself" in r.reason


def test_the_signs_still_count_in_full_after_the_step_down():
    assert triage("flexural", "partition_wall", 0.5, 0.9, True, location="middle", escalators=("damp",)) == "Category 2"
    assert triage("flexural", "partition_wall", 0.1, 0.9, True, escalators=("offset",)) == "Category 3"


def test_category_1_for_a_partition_is_still_earned():
    assert triage("flexural", "partition_wall", 0.5, 0.79, True, location="middle") == "Expert needed"
    assert triage("flexural", "partition_wall", 0.5, 0.9, False, location="middle") == "Retake"
    assert triage("flexural", "partition_wall", float("nan"), 0.9, True) == "Expert needed"


def test_the_models_wall_stays_main():
    from element.predict import TO_MATRIX
    assert ROLE[TO_MATRIX["wall"]] == "main"


def test_the_card_shows_the_element_first():
    assert element_line("column", "main") == "On a column: it carries the building"
    assert element_line("infill wall", "secondary") == "On an infill wall: it carries only itself"
    html = card_html("Crack found", "Category 2", "r", element_name="beam", role="main")
    assert html.index("verdict-element") < html.index("verdict-head")


# ---- D165: two risks ----
@pytest.mark.parametrize("level", list(LEVELS))
def test_the_risk_now_follows_the_level(level):
    assert risks(level)["now"] == FROM_LEVEL[level]


@pytest.mark.parametrize("level", ["Retake", "Expert needed", None, "nonsense"])
def test_not_known_without_a_category(level):
    r = risks(level, "diagonal_shear", "column", {"built": "family"})
    assert r["now"] == r["quake"] == "Not known"


BUILDINGS = [None, {}, {"base": "open"}, {"built": "family"}, {"frame": "brick"}, {"added_said": "yes"},
             {"past": ["quake"]}, {"base": "shop", "built": "mason", "past": ["quake"]}]


@pytest.mark.parametrize("level,pattern,element,b", list(itertools.product(
    LEVELS, PATTERNS + [None], list(ELEMENTS) + [None], BUILDINGS)))
def test_the_quake_risk_never_drops_below_now(level, pattern, element, b):
    r = risks(level, pattern, element, b)
    assert RISKS.index(r["quake"]) >= RISKS.index(r["now"])
    assert "safe" not in (r["why_now"] + r["why_quake"]).lower()


def test_each_sign_only_raises_the_quake_risk():
    base = risks("Category 1", "flexural", "beam")["quake"]
    assert base == "Low"
    assert risks("Category 1", "diagonal_shear", "beam")["quake"] == "Medium"  # brittle
    assert risks("Category 1", "flexural", "column")["quake"] == "Medium"
    assert risks("Category 1", "flexural", "beam", {"base": "open"})["quake"] == "Medium"
    assert risks("Category 1", "flexural", "partition_wall")["quake"] == "Medium"  # can fall out of its frame
    assert risks("Category 2", "diagonal_shear", "column", {"built": "family"})["quake"] == "High"


def test_the_card_never_says_safe():
    html = card_html("Crack found", "Category 1", "r", risks=risks("Category 1", "flexural", "partition_wall"),
                     pattern="flexural")
    assert "safe" not in html.lower() and "Low, not zero" in html


# ---- D166: widths by material ----
def test_masonry_is_looser_than_concrete():
    assert width_band(0.8, "concrete") == "0.3_to_1" and width_band(0.8, "masonry") == "under_0.3"
    assert width_band(4, "masonry") == "0.3_to_1" and width_band(4, "concrete") == "over_3"
    c = triage("flexural", "infill_wall", 2.0, 0.9, True, location="middle")
    m = triage("flexural", "infill_wall", 2.0, 0.9, True, location="middle", material="masonry")
    assert LEVELS.index(m) < LEVELS.index(c)
    assert "masonry" in assess("flexural", "infill_wall", 0.8, 0.9, True, material="masonry").reason


def test_masonry_only_on_walls_and_only_when_sure():
    assert triage("flexural", "column", 0.2, 0.9, True, material="masonry") == "Expert needed"
    assert triage("flexural", "infill_wall", 0.2, 0.9, True, material="masonry",
                  material_confidence=0.6) == "Expert needed"
    assert triage("flexural", "infill_wall", 0.2, 0.9, True, material="stone") == "Expert needed"


def test_the_app_never_passes_masonry_itself():
    import inspect
    from app import core
    assert "material=" not in inspect.getsource(core.level_for)  # concrete, the strict side, until an expert says


# ---- D167: crack types ----
def test_every_pattern_has_a_type_a_drawing_and_a_mode():
    for p in PATTERNS:
        t = info(p)
        assert t["mode"] in ("ductile", "brittle", "unclear") and t["svg"].startswith("<svg") and t["means"]
    assert info("diagonal_shear")["mode"] == "brittle" and info("joint")["mode"] == "brittle"
    with pytest.raises(ValueError):
        info("nope")


def test_brittle_on_a_main_element_is_category_3():
    for e in MAIN:
        assert triage("diagonal_shear", e, 0.1, 0.9, True, location="middle") == "Category 3"
    assert triage("joint", "beam", 0.1, 0.9, True) == "Category 3"
    assert triage("diagonal_shear", "partition_wall", 0.1, 0.9, True, location="middle") == "Category 1"


def test_the_flat_crack_across_a_column_names_three_readings():
    assert info("column_horizontal")["mode"] == "unclear"
    assert [k for k, *_ in COLUMN_FLAT] == ["cold", "bend", "crush"] and all(k in DRAWINGS for k, *_ in COLUMN_FLAT)
    html = gallery_html("column_horizontal")
    assert all(n in html for _, n, _, _ in COLUMN_FLAT) and html.index("this case") < html.index("Surface map")
    assert triage("column_horizontal", "column", 0.1, 0.9, True) == "Category 3"  # matrix 2, the column's +1


# ---- D168: consequence ----
def test_a_school_raises_one_step():
    assert consequences({"use": "school"}) == ("gathering",)
    plain = triage("flexural", "beam", 0.5, 0.9, True, location="middle")
    raised = triage("flexural", "beam", 0.5, 0.9, True, location="middle", consequences=("gathering", "tall"))
    assert (plain, raised) == ("Category 2", "Category 3")
    assert "gather" in assess("flexural", "beam", 0.5, 0.9, True, consequences=("gathering",)).reason


def test_unknown_raises_nothing():
    assert consequences(None) == consequences({}) == consequences({"use": None, "people": None}) == ()
    assert consequences({"use": "house", "people": "few", "floors": 2}) == ()
    assert consequences({"people": "many"}) == ("many_people",)
    assert consequences({"floors": 4, "under": 1}) == ("tall",)
    assert consequences({"floor_use": {"0": "work"}}) == ("floor_use",)
    assert consequences({"floors": True}) == ()


def test_consequence_never_touches_retake_or_expert_needed():
    assert triage("flexural", "beam", 0.5, 0.5, True, consequences=("gathering",)) == "Expert needed"
    assert triage("flexural", "beam", 0.5, 0.9, False, consequences=("gathering",)) == "Retake"
    assert triage("diagonal_shear", "column", 5, 0.9, True, consequences=("gathering",)) == "Category 3"
    with pytest.raises(ValueError):
        assess("flexural", "beam", 0.5, 0.9, True, consequences=("website_says_low",))


def test_the_drawing_reaches_the_rules_without_the_place():
    b = {"use": "clinic", "people": "crowd", "floors": 3, "lat": 41.4, "lon": 2.1, "outline": [[0, 0]],
         "past": ["quake", 5], "floor_use": {"0": "shop"}}
    a = builder.answers(b)
    assert a["building"]["use"] == "clinic" and a["building"]["past"] == ["quake"]
    assert "lat" not in a["building"] and "outline" not in a["building"]
    assert consequences(a["building"]) == ("gathering", "many_people")
