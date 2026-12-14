"""D285: what is missing in a case is said in one line; words only, never a level."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.missing import line, missing  # noqa: E402

FULL = {"statement": "Crack found", "measured": True, "card": {"tilt_deg": 1}, "answers": {"side": "inside"}, "tap": {"knocks": 2},
        "triage": {"element": "column", "pattern": "flexural", "position_name": "in the middle of the element"},
        "seismic": {"hazard": {"found": True}}}


def names(*a, **k):
    return [w for w, _ in missing(*a, **k)]


def test_nothing_missing_says_nothing():
    assert missing(FULL, True, {"floors": 3}) == [] and line([]) == ""


def test_an_empty_case_lists_everything_and_does_not_fail():
    n = names({"statement": "Crack found"}, False, None)
    assert n[0] == "Photo of the whole element" and len(n) == 9
    assert "Crack width" in n and "Earthquake hazard" in n and "Knock sound" in n


def test_no_crack_has_no_missing_width_or_type():
    n = names({**FULL, "statement": "No crack", "measured": False, "triage": {"element": "wall", "position_name": "near a support"}}, True, {"floors": 1})
    assert n == []


def test_an_estimated_width_is_said():
    assert names({**FULL, "measured": False, "scale_estimate": {"crack": {"width_max_mm": 1.0}}}, True, {"f": 1}) == ["Width only estimated"]


def test_the_line_counts_and_names_no_level():
    h = line(missing({"statement": "Crack found"}, False, None))
    assert "9 missing or not clear" in h and "Category" not in h and "safe" not in h.lower()
