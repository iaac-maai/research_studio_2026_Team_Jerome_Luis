"""D231: the risk matrix as a picture, and the engineer's own points."""

import pytest

from app import matrix_edit, matrix_view
from triage import score


@pytest.mark.parametrize("pts, level, rule", [
    ((1, 0, 1, 0), "Category 1", False),
    ((2, 1, 1, 0), "Category 2", False),
    ((3, 3, 0, -1), "Category 2", False),  # 5 points: E 3 and M 3, but S is 0 (D237)
    ((3, 3, 1, 0), "Category 2", True),  # 7 points, but C is 0: at most Category 2 (D237)
    ((3, 0, 1, 0), "Category 2", False),  # 4 points: the band
    ((0, 3, 3, 3), "Category 1", True),  # E 0: at most Category 1
])
def test_the_engineers_points_give_a_level_by_the_written_rule(pts, level, rule):
    assert score.level_of(*pts) == level
    assert score.overridden(*pts) is rule


def test_his_points_are_kept_taken_back_and_described(tmp_path):
    f = tmp_path / "m.jsonl"
    row = matrix_edit.save("abc", 4, {"E": 3, "M": 1, "S": 1, "C": 0}, "Category 3", file=f)
    assert row["level"] == "Category 2" and matrix_edit.active(f)["abc"]["number"] == 4
    assert matrix_edit.changes(row, {"E": [3, 3], "M": [3, 3], "S": [1, 1], "C": [0, 1]}) == "Matrix: M 3→1, C 0–1→0"
    with pytest.raises(ValueError):
        matrix_edit.save("abc", 4, {"E": 5, "M": 1, "S": 1, "C": 0}, "Category 3", file=f)
    matrix_edit.undo("abc", 4, file=f)
    assert matrix_edit.active(f) == {}


def _case():
    r = score.assess("diagonal_shear", "column", 0.46, 0.92, True, width_uncertainty_mm=0.11,
                     answers={"changed": "yes", "earthquake": "yes"})
    return {"measured": True, "crack": {"width_max_mm": 0.46, "width_uncertainty_mm": 0.11},
            "triage": {"level": r.level, "reason": r.reason, "score": r.score, "element": "column",
                       "element_name": "column", "pattern": "diagonal_shear", "pattern_name": "diagonal (shear)",
                       "confidence": 0.92, "element_probability": 0.88}}


def test_the_picture_shows_what_proves_the_level():
    h = matrix_view.html(_case())
    for part in ("Category 3", "Diagonal (shear)", "brittle", "0.46 ± 0.11 mm", "concrete scale",
                 "bigger since the earthquake", "model 88%", "92%"):
        assert part in h, part
    assert 'class="stop"' in h and "Score</span>" in h  # the score decided, after every gate


def test_his_points_are_drawn_in_blue_with_the_apps_level_smaller():
    h = matrix_view.html(_case(), {"E": 3, "M": 1, "S": 1, "C": 0})
    assert "Category 2" in h and "the app decided Category 3" in h and 'class="eng"' in h and 'class="was"' in h


@pytest.mark.parametrize("t, gate", [
    ({"level": "Retake", "reason": "Photo not usable"}, "photo"),
    ({"level": "Category 3", "reason": "Exposed steel: an engineer must look."}, "steel"),
    ({"level": "Expert needed", "reason": "Model not confident enough (0.40): an engineer decides."}, "model"),
    ({"level": "Category 2", "score": {"E": [1, 1], "M": [1, 1], "S": [2, 2], "C": [0, 0], "total": [4, 4],
                                       "best": "Category 2", "worst": "Category 2"}}, "score"),
])
def test_the_gate_that_decided_is_lit(t, gate):
    assert matrix_view.gate_of(t) == gate
    assert "mx-gates" in matrix_view.html({"triage": t})
