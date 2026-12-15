"""Priority inside a level (D153, spec/features/priority.md): written rules, the most urgent first; never a level."""

from triage.priority import TIERS, priority, tiers


def case(level="Category 3", width=None, element=None, steel=False, answers=None, grown=None, could_be_column=False):
    d = {"triage": {"level": level, "element": element}, "answers": answers or {},
         "element": {"answer": element, "matrix_element": element, "could_be_column": could_be_column}}
    if width is not None:
        d.update(measured=True, crack={"width_max_mm": width, "width_uncertainty_mm": 0.1})
    if steel:
        d["exposed_steel"] = {"seen": True}
    if grown is not None:
        d["growth"] = {"grown": grown}
    return d


def test_category_3_goes_from_immediate_to_standard():
    assert priority("Category 3", case(steel=True), 0)[0] == "immediate"
    assert priority("Category 3", case(answers={"sagging": "yes"}), 0)[0] == "immediate"
    assert priority("Category 3", case(width=3.2, element="column"), 0)[0] == "immediate"
    assert priority("Category 3", case(width=1.2, element="column"), 0)[0] == "high"
    spalled = {**case(width=0.5, element="infill_wall"), "spalling_on_element_photo": True}
    assert priority("Category 3", spalled, 0) == ("high", "spalling")
    assert priority("Category 3", case(), 8)[0] == "immediate"  # overdue
    assert priority("Category 3", case(width=0.5, element="beam"), 0)[0] == "high"
    assert priority("Category 3", case(width=0.5, element="infill_wall"), 4)[0] == "high"  # waiting
    assert priority("Category 3", case(width=0.5, element="infill_wall"), 1) == ("standard", "no extra sign")


def test_category_2_watches_the_ones_that_may_tip_into_category_3():
    assert priority("Category 2", case("Category 2", width=0.28), 0)[0] == "watch"  # near the 0.3 mm edge
    assert priority("Category 2", case("Category 2", width=0.1), 0) == ("routine", "recheck in a month")
    assert priority("Category 2", case("Category 2", width=0.1, answers={"water": "yes"}), 0)[0] == "watch"
    assert priority("Category 2", case("Category 2", width=0.1, grown=True), 0)[0] == "watch"
    assert priority("Category 2", case("Category 2", width=0.1), 31) == ("watch", "recheck overdue")


def test_expert_needed_and_category_1():
    assert priority("Not sure yet", case("Not sure yet", could_be_column=True), 0)[0] == "first"
    assert priority("Not sure yet", case("Not sure yet", width=1.5), 0)[0] == "first"
    assert priority("Not sure yet", case("Not sure yet"), 0)[0] == "standard"
    assert priority("Category 1", case("Category 1"), 0)[0] == "routine"
    assert priority("Category 1", case("Category 1"), 200)[0] == "due"


def test_every_tier_is_known_and_ordered_most_urgent_first():
    for level, ts in TIERS.items():
        keys = [k for k, *_ in ts]
        assert len(keys) == len(set(keys)) >= 2 and tiers(level) == ts
        for d, days in ((case(level, steel=True), 0), (case(level), 0), (case(level), 400)):
            assert priority(level, d, days)[0] in keys
    assert "safe" not in str(TIERS).lower()
