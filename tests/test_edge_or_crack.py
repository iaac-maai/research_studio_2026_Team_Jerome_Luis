"""D259: the edge of fallen plaster against a crack in a rough or patchy wall; the faces of a rough crack; D260: a very
straight crack is not a corner."""

import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from measure.crack import EDGE_LINE_SHARE, measure  # noqa: E402

MM = 0.2  # mm per pixel


def _line(h=700, w=500, seed=0):
    """A vertical crack line that wanders: its x at every row, its mask (8 px wide) and a darker groove's photo."""
    rng = np.random.default_rng(seed)
    x = w / 2 + ndimage.gaussian_filter1d(rng.normal(0, 40, h), 25)
    xx = np.arange(w)[None, :]
    return x, np.abs(xx - x[:, None]) <= 6, np.abs(xx - x[:, None]) <= 4


def _measure(grey, mask):
    return measure(grey, mask, lambda p: np.asarray(p, float) * MM)


def test_a_crack_in_a_rough_patchy_wall_is_measured():
    rng = np.random.default_rng(1)
    _, mask, groove = _line()
    patches = ndimage.gaussian_filter(rng.normal(0, 1, mask.shape), 18)
    grey = 150 + 45 * patches / patches.std() * 0.6 + ndimage.gaussian_filter(rng.normal(0, 30, mask.shape), 1)
    grey[groove] = 20
    r = _measure(np.clip(grey, 0, 255), mask)
    assert r.step_share > EDGE_LINE_SHARE  # the old rule called this the edge of a patch
    assert not r.edge_line and r.width_max_mm is not None and 1.2 < r.width_max_mm < 2.6  # drawn 9 px: 1.8 mm


def test_the_edge_of_fallen_plaster_is_still_an_edge():
    x, mask, groove = _line(seed=2)
    xx = np.arange(mask.shape[1])[None, :]
    grey = np.where(xx < x[:, None], 190.0, 110.0)  # white paint on one side, bare plaster on the other
    grey[groove] = 30  # with its shadow
    r = _measure(grey, mask)
    assert r.edge_line and r.width_max_mm is None


def test_the_faces_of_a_rough_crack_are_read_along_its_whole_line():
    _, mask, groove = _line(seed=3)
    rng = np.random.default_rng(3)
    for y in range(20, 680, 22):  # short bumps on the outline, which look like side branches
        c = int(np.flatnonzero(mask[y]).mean())
        s = rng.choice((-1, 1))
        mask[y:y + 3, min(c, c + s * 16):max(c, c + s * 16)] = True
    grey = np.full(mask.shape, 170.0)
    grey[groove] = 20
    r = _measure(grey, mask)
    assert r.face_edges_px is not None and len(r.face_edges_px) > 0.6 * len(r.main_path_px)
    across = np.linalg.norm(r.face_edges_px[:, 1] - r.face_edges_px[:, 0], axis=1)
    assert 7 < np.median(across) < 12


def test_a_very_straight_crack_is_not_a_corner():
    from segmentation.decide import CRACK, EDGE_WANDER_MAX, decide
    assert 0.0025 < EDGE_WANDER_MAX < 0.004  # between the straightest real corner and the straightest real crack seen
    y = np.arange(832)
    prob = np.zeros((832, 624))
    x = 310 + 4.8 * np.sin(y / 60)  # strays about 0.004 of its length
    for d in range(-3, 4):
        prob[y, np.round(x + d).astype(int)] = 0.9
    assert decide(prob, scale=2).statement == CRACK
    straight = np.zeros((832, 624))
    straight[:, 307:314] = 0.9
    assert decide(straight, scale=2).edges_ignored == 1
