"""D266 to D269: the card from SAM's outline, the element the card lies on, joints, spalling on the element, the viewer
without a crack line."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from anomaly.spalling_sam import patches_on  # noqa: E402
from app import core, crack_view  # noqa: E402
from measure import card as card_mod  # noqa: E402
from quality.element_mask import element_of, joints_of, read, without_joints  # noqa: E402


def _rect(shape, x0, y0, x1, y1):
    m = np.zeros(shape, bool)
    m[y0:y1, x0:x1] = True
    return m


def test_print_along_the_side_of_a_dark_card_does_not_tilt_it():
    g = np.full((1200, 900), 170, np.uint8)
    g[500:662, 300:557] = 45  # 257 x 162 px: a card seen straight
    g[505:650:9, 541:549] = 230  # light print close to its right side
    d = card_mod.detect_card(np.repeat(g[..., None], 3, axis=2))
    assert d is not None and d.status == "straight"
    assert abs(d.corners_px[:, 0].max() - 556.5) < 2 and abs(d.corners_px[:, 0].min() - 299.5) < 2


def test_sam_outline_gives_the_card_where_a_side_has_no_edge():
    rgb = np.full((1200, 900, 3), 60, np.uint8)  # nothing to see: the outline search finds no card

    def segment(im):
        k = im.shape[0] / 1200 if im.shape[:2] != (1200, 900) else 1.0
        if im.shape[0] < im.shape[1] * 1.2:  # the second look, close up: nothing, the first answer stays
            return []
        return [("black card", _rect(im.shape[:2], int(300 * k), int(500 * k), int(557 * k), int(662 * k)), 0.9)]
    d = card_mod.detect_card_sam(rgb, segment)
    assert d is not None and d.tilt_deg < 10 and d.long_first
    assert card_mod.detect_card_sam(rgb, lambda im: [("black card", np.tri(*im.shape[:2], dtype=bool), 0.9)]) is None


def test_the_element_is_the_outline_that_holds_the_card():
    shape = (400, 300)
    shaft, base, far = _rect(shape, 80, 0, 200, 250), _rect(shape, 75, 253, 205, 400), _rect(shape, 250, 0, 290, 400)
    e = element_of([shaft, far, base], (140, 100))
    assert e[100, 140] and e[300, 140] and not e[100, 270]  # the base is joined, the column behind is not
    assert element_of([far], (140, 100)) is None  # not outlined: the whole photo is read
    r = read([("pillar", shaft, .9), ("pillar", base, .9), ("fence", _rect(shape, 0, 380, 300, 400), .9)], shape,
             (300, 400), (140 / 300, 100 / 400))
    assert r.outside()[100, 270] and not r.outside()[100, 140] and r.outside()[390, 140]


def test_a_line_in_the_joints_is_no_crack_but_a_crack_is_followed_into_them():
    shape = (400, 400)
    tiles = [_rect(shape, x, y, x + 94, y + 94) for y in (203, 303) for x in (3, 103, 203, 303)]
    joints = joints_of(tiles, shape)
    assert joints[250, 100] and not joints[250, 150]
    alone = _rect(shape, 198, 205, 202, 295)  # between two tiles
    through = _rect(shape, 40, 215, 44, 290)  # across a tile
    crack = _rect(shape, 98, 60, 102, 196)  # in the plaster above, ending at the joint under it
    goes_on = _rect(shape, 98, 205, 102, 295)
    out = without_joints(alone | through | crack | goes_on, joints)
    assert not out[250, 200] and out[250, 42] and out[100, 100] and out[250, 100]


def test_damage_on_the_element_is_outlined_the_wall_and_a_crack_are_not():
    shape = (400, 300)
    card = np.array([[120, 180], [180, 180], [180, 218], [120, 218]], float)  # 71 px: 0.7 px per mm
    wall = _rect(shape, 60, 0, 240, 300)
    wall[178:220, 118:182] = False  # SAM leaves the card out of the wall
    hole, crack = _rect(shape, 70, 20, 120, 90), _rect(shape, 200, 20, 205, 160)
    m = patches_on([("damaged plaster", wall, .9), ("missing plaster", hole, .8), ("missing plaster", crack, .8),
                    ("missing plaster", _rect(shape, 150, 20, 190, 60), .3)], shape, card, ~_rect(shape, 60, 0, 240, 400))
    assert m[50, 95] and not m[100, 160] and not m[90, 202] and not m[40, 170]


def test_a_photo_from_farther_away_is_read_larger():
    q = np.array([[0, 0], [400, 0], [400, 250], [0, 250]], float)
    near, far = core.closer_side(q * 2, (3000, 4000)), core.closer_side(q, (3000, 4000))
    assert near == core.WORK_SIZE and core.WORK_SIZE < far <= core.CLOSER_MAX * core.WORK_SIZE


def test_bars_behind_the_element_are_not_its_steel():
    el = _rect((100, 100), 0, 0, 50, 100)
    bar = lambda x: {"kind": "steel", "outline": [[x, .1], [x + .05, .1], [x + .05, .9], [x, .9]]}  # noqa: E731
    steel = {"seen": True, "score": .9, "prompt": "rebar", "defects": [bar(.8)]}
    r = SimpleNamespace(element=el)
    assert core.steel_on_element(steel, r, 100, 100)["seen"] is False
    assert core.steel_on_element({**steel, "defects": [bar(.2), bar(.8)]}, r, 100, 100)["seen"] is True
    assert core.steel_on_element(steel, None, 100, 100) is steel  # no outline: nothing is dropped


def test_spalling_is_shown_with_its_size_when_there_is_no_crack_line():
    card = card_mod.from_corners([[400, 400], [656, 400], [656, 561], [400, 561]], (1200, 900))
    f = {"kind": "spalling", "label": "x", "centre": [.2, .2], "outline": [[.1, .1], [.3, .1], [.3, .3], [.1, .3]]}
    r = SimpleNamespace(crack=None, measured=False, pixel_crack=None, scale_estimate=None, photo=Image.new("RGB", (900, 1200)),
                        card=card, anomaly={"defects": [f]}, exposed_steel=None)
    d = crack_view.view_data(r)
    w, h = d["defects"][0]["mm"]
    assert d["line"] == [] and d["spall"] and abs(w - 180 / 256 * 85.6) < 4 and abs(h - 240 / 256 * 85.6) < 4
    assert "defectChips(); return; }" in crack_view.PAGE
    r.anomaly = None
    assert crack_view.view_data(r) is None


def test_two_words_on_a_weak_outline_agree_and_the_hand_is_no_damage():  # D276
    shape = (400, 400)
    patch, other, arm = _rect(shape, 100, 100, 160, 160), _rect(shape, 250, 100, 310, 160), _rect(shape, 0, 250, 150, 330)
    m = patches_on([("broken plaster", patch, .48), ("missing plaster", patch, .44), ("broken plaster", other, .48),
                    ("damaged plaster", arm, .8), ("arm", arm, .9)], shape, None)
    assert m[130, 130] and not m[130, 280] and not m[290, 70]


def test_without_a_card_only_a_column_in_the_middle_is_the_element():  # D276
    shape = (400, 300)
    mid, side = _rect(shape, 80, 0, 220, 400), _rect(shape, 250, 0, 299, 400)
    r = read([("pillar", mid, .9), ("pillar", side, .9)], shape, (300, 400), None)
    assert r.outside()[200, 270] and not r.outside()[200, 150]
    assert read([("wall", mid, .9), ("pillar", side, .9)], shape, (300, 400), None) is None


def test_the_rim_of_a_patch_is_no_crack_and_a_longer_line_stays():  # D277
    patch, rim, crack = _rect((400, 400), 100, 100, 160, 160), _rect((400, 400), 161, 120, 163, 128), _rect((400, 400), 162, 140, 260, 142)
    left = core.without_rim(rim | crack, patch)
    assert not left[124, 162] and left[141, 200]


def test_a_small_patch_is_small_only_with_a_readable_card():  # D277
    card = SimpleNamespace(corners_px=np.array([[500, 500], [756.8, 500], [756.8, 661.9], [500, 661.9]]), long_first=True, status="straight")
    o = lambda s: [{"outline": [[.1, .1], [.1 + s, .1], [.1 + s, .1 + s], [.1, .1 + s]]}]  # noqa: E731  2000 px: 3 px a mm
    assert core.small_loss(o(.1), card, (2000, 2000)) and not core.small_loss(o(.4), card, (2000, 2000))
    assert not core.small_loss(o(.1), None, (2000, 2000)) and not core.small_loss([], card, (2000, 2000))
    card.status = "retake"
    assert not core.small_loss(o(.1), card, (2000, 2000))


def test_a_near_card_is_no_whole_building():  # D279
    from quality.scene import crack_photo_check
    p = {"close_up": .02, "object": .1, "structure": .88}
    assert crack_photo_check(p, card_found=True, card_share=.06).ok
    assert not crack_photo_check(p, card_found=True, card_share=.02).ok and not crack_photo_check(p, card_share=.06).ok


def test_a_clear_pipe_is_no_steel_but_a_doubt_keeps_the_steel():  # D279
    from element.steel import decide, without_pipes
    m = _rect((100, 100), 10, 0, 20, 100)
    assert not decide(without_pipes([("pipe", m, .91), ("exposed rebar", m, .36)]), .35)["seen"]
    assert decide(without_pipes([("pipe", m, .6), ("exposed rebar", m, .5)]), .35)["seen"]
    assert decide(without_pipes([("pipe", _rect((100, 100), 60, 0, 70, 100), .91), ("rebar", m, .4)]), .35)["seen"]
