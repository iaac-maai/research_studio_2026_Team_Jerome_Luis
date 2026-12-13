"""D136: a thin, measured, single wall crack that is not diagonal is Category 2, never 1; any doubt stays with an expert."""

import math

import pytest

from triage.matrix import ESCALATORS, assess
from triage.pattern_rules import suggest


def level(angle=20, width=0.4, unc=0.1, conf=0.85, element="load_bearing_wall", pattern="none", **kw):
    return assess(pattern, element, width, conf, True, width_uncertainty_mm=unc, wall_angle_deg=angle, **kw).level


def test_the_thin_wall_crack_is_category_2():
    assert level() == "Category 2" and level(angle=0, width=0.05, unc=0.0) == "Category 2"  # never Category 1


@pytest.mark.parametrize("kw", [{"angle": 35}, {"angle": 70}, {"angle": None}, {"angle": math.nan}, {"width": 0.95},
                                {"width": math.nan}, {"width": 0.0}, {"conf": 0.79}, {"conf": math.nan}, {"element": "column"},
                                {"element": "beam"}, {"element": "unknown"}, {"pattern": "unknown"}])
def test_any_doubt_stays_with_an_engineer(kw):
    assert level(**kw) == "Expert needed"


def test_signs_and_steel_still_raise():
    assert all(level(escalators=(e,)) == "Category 3" for e in ESCALATORS)
    assert level(exposed_steel=True) == "Category 3"


def test_only_rule_9_gives_the_direction():
    shape = {"angle_to_vertical_deg": 20, "straightness": 0.9, "n_loops": 0, "coherence": 0.9, "branch_ratio": 1.0}
    assert suggest(shape, "infill_wall").wall_angle_deg == 20
    assert suggest({**shape, "angle_to_vertical_deg": 45}, "infill_wall").wall_angle_deg is None
    assert suggest({**shape, "n_loops": 3}, "infill_wall").wall_angle_deg is None
    assert suggest({**shape, "straightness": 0.3}, "infill_wall").wall_angle_deg is None
    assert suggest(shape, "infill_wall", exposed_steel=True).wall_angle_deg is None
