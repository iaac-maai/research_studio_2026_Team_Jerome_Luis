"""D273: the open case in pictures: short, with its reason, the matrix in one place, never a level of its own."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app import case_panel  # noqa: E402

D = {"measured": True, "reason": "A crack line. Widest 1.50 mm.", "crack": {"width_max_mm": 1.5}, "confidence": .95,
     "triage": {"level": "Category 3", "element": "column", "element_name": "column", "element_probability": .9,
                "pattern": "diagonal_shear", "confidence": .9, "reason": "Score 8 (D219).",
                "score": {"E": [3, 3], "M": [3, 3], "S": [2, 2], "C": [0, 0], "total": [8, 8], "materials": ["concrete"]}}}


def test_four_tiles_and_the_reason_is_kept():
    t = case_panel.tiles(D)
    assert t.count("cc-tile\"") == 4 and "Column" in t and "Shear" in t and "1.50 mm" in t and "90%" in t
    s = case_panel.signs(D)
    assert "Score 8" in s and "(D219)" not in s  # rule: every output carries a reason, without our log's numbers
    words = (t + s + case_panel.head(1, "Category 3", "Category 3", False, D)).lower()
    assert "clearance" not in words and "safe" not in words and "permit" not in words


def test_a_case_read_with_little_shows_question_marks():
    t = case_panel.tiles({"measured": False, "reason": "x", "triage": {}})
    assert t.count("cc-q") == 3 and "No card" in t and "Not clear" in t


def test_the_sum_gives_the_written_rules_level():
    from triage import score
    assert "Category 3" in case_panel.total(D, None) and ">8<" in case_panel.total(D, None)
    mine = {"E": 1, "M": 1, "S": 1, "C": 0}
    assert score.level_of(1, 1, 1, 0) in case_panel.total(D, mine) and ">3<" in case_panel.total(D, mine)
    assert "app: 3" in case_panel.part("E", D, 1) and "app:" not in case_panel.part("E", D, 3)
    assert "No score" in case_panel.total({"triage": {}}, None)


def test_the_app_stays_beside_the_experts_level_and_the_bar_stays_on_top():
    assert "The app said" in case_panel.head(4, "Category 2", "Category 3", True, D)
    css = case_panel.css()
    assert "position: sticky" in css and "var(--sl-head)" in css and "__SANS__" not in css


def test_the_element_has_its_own_pictures_and_sound():  # D275
    h = case_panel.element({"parts": {"found": {"wall": 1, "door": 2}}}, b"a", b"b")
    assert h.count("<figure>") == 2 and "Wall" in h and "Door" in h and "Column" not in h
    assert "The whole element" in case_panel.element({}, b"a", None, False) and "No photo" in case_panel.element({}, None, None)
    assert "Hollow" in case_panel.sound({"guess": "hollow"}) and "guess" in case_panel.sound(None)
    assert [t[1] for t in case_panel.TABS] == ["Risk matrix", "Element", "Heatmaps", "Building"]


def test_the_app_s_old_width_is_shown_only_when_the_expert_s_change_moved_it():
    assert "app read" not in case_panel.tiles({**D, "edited": {"left": 2, "was": 1.5}})
    assert "app read 3.20 mm" in case_panel.tiles({**D, "edited": {"left": 2, "was": 3.2}})
