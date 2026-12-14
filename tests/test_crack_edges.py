"""D288: a crack that goes through a broken patch stays a crack; a piece broken off the element's edge stays spalling."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from anomaly import crack_edges as ce  # noqa: E402

N = 400


def _patch(x0, y0, x1, y1):
    return {"kind": "spalling", "label": "x", "share": 0.0,
            "outline": [[x0 / N, y0 / N], [x1 / N, y0 / N], [x1 / N, y1 / N], [x0 / N, y1 / N]]}


def _lines(*spans, row=200):
    m = np.zeros((N, N), bool)
    for a, b in spans:
        m[row - 1:row + 2, a:b] = True
    return m


INSIDE = np.zeros((N, N), bool)
INSIDE[:, 360:] = True  # what is not the element


def mm(p):
    return np.asarray(p, float)  # one pixel is one millimetre


def test_a_crack_through_a_patch_is_a_crack():
    stay, broken = ce.split([_patch(160, 185, 220, 215)], _lines((60, 170), (212, 330)), INSIDE, mm)
    assert not stay and broken[0]["kind"] == ce.KIND


def test_a_crack_that_only_reaches_the_patch_does_not_go_through():
    stay, broken = ce.split([_patch(160, 185, 220, 215)], _lines((60, 170)), INSIDE, mm)
    assert not broken and stay[0]["kind"] == "spalling"


def test_a_piece_off_the_elements_edge_a_large_fall_or_an_unknown_edge_or_size_stays_spalling():
    lines = _lines((60, 170), (212, 330))
    beside = INSIDE.copy()
    beside[217:, :] = True
    p = [_patch(160, 185, 220, 215)]
    assert not ce.split(p, lines, beside, mm)[1]
    assert not ce.split(p, lines, INSIDE, lambda q: 5 * mm(q))[1]  # 300 mm long
    assert not ce.split(p, lines, None, mm)[1] and not ce.split(p, lines, INSIDE, None)[1]


def test_the_line_is_joined_inside_the_patch_only_and_never_sure():
    lines = _lines((60, 170), (212, 330))
    f = _patch(160, 185, 220, 215)
    through = ce.joined([f], lines, np.zeros((N, N)), np.full((N, N), 120.0))
    from scipy import ndimage
    assert ndimage.label(lines | through, np.ones((3, 3)))[1] == 1
    ys, xs = np.nonzero(through)
    assert xs.min() >= 145 and xs.max() <= 235 and ys.min() >= 170 and ys.max() <= 230
    from segmentation.decide import PIXEL_THRESHOLD
    assert PIXEL_THRESHOLD < ce.THROUGH < 0.6


def test_the_broken_edge_still_counts_as_broken_off_material():
    """No level may fall because a patch is now called the crack's edge: it stays in the list the rules count."""
    src = (Path(__file__).resolve().parents[1] / "src/app/core.py").read_text(encoding="utf-8")
    assert "spall = (spall or []) + broken" in src and "edges &= ~lips_full" in src
