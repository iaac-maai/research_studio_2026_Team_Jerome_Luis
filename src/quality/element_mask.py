"""What the crack model may read on a photo with a bank card (D267): the element the card lies on, without the fence in
front of it and without the joints between tiles or bricks. SAM 3.1 outlines them; written rules decide.

- The element: the column or pillar outline that holds the card, with the parts of the same element that touch it (a
  plastered shaft on a tiled base is often outlined in two). No such outline: the whole photo is read, as before.
- Its outline: a line that runs along the element's own side, against the background, is that side.
- A fence or a net in front of the element: its wires read as cracks. Left out.
- Joints: a line that runs in the gap between two tiles is a joint. A line that leaves the gap for a good part of its
  length is a crack, and stays whole. Where a crack reaches the joints and goes on in them the same way, it is followed.
Nothing here adds a crack or lowers a level by itself. Words and thresholds illustrative until calibrated; checked by
eye on 27 field photos (14 Dec 2026). Spec: spec/features/not_wall.md."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage

ELEMENT = ("concrete column", "pillar")
WALL = ("wall", "plastered wall")  # used when no column or pillar holds the card
FRONT = ("fence", "net")
HAND = ("hand", "arm")  # D276: the hand that holds the card, its creases read as cracks
HAND_SCORE, HAND_MAX = 0.6, 0.4  # SAM's score, and the largest share of the photo
TILES = ("tile", "brick")
SIDE = 1024  # px, the photo's long side for SAM
MIN_SCORE = 0.45
MIN_ELEMENT = 0.10  # share of the photo: smaller columns stand in the background
MIN_OVERLAP = 0.5  # share of the narrower part's width that lies above or below the other: the same element
GROW = 0.008  # of the long side: the element's own edge is kept
LEDGE = 0.03  # of the long side: half the widest gap closed between two parts of the element
MESH = 0.025  # of the long side: half the widest mesh of a net closed
MIN_TILES = 4
MAX_TILE = 0.15  # share of the photo: larger is a wall read as one tile
JOINT_GAP = 0.016  # of the long side: the widest joint closed between two tiles
JOINT_IN = 0.005  # of the long side: how far into a tile its joint's shadow may reach
JOINT_SHARE = 0.65  # a line with this share of its length in the joints is a joint
EDGE_BAND = 0.006  # of the long side: this close to the element's outline a line may be the outline itself
FOLLOW_REACH = 0.04  # of the long side: a joint line starting this close to a crack's line may go on from it ...
FOLLOW_ANGLE = 35.0  # ... when it runs within this angle of the crack (degrees)
FOLLOW_MIN = 0.06  # of the long side: a shorter crack leads nowhere
EIGHT = np.ones((3, 3), bool)


@dataclass
class Readable:
    """Masks at one size (working pixels). element None: not outlined, nothing is left out for it."""
    element: np.ndarray | None
    front: np.ndarray
    joints: np.ndarray  # joints between tiles, and the element's own outline
    tiles: list  # each tile or brick

    def outside(self) -> np.ndarray:
        return self.front if self.element is None else self.front | ~self.element


def _hull(m: np.ndarray) -> np.ndarray:
    import cv2
    ys, xs = np.nonzero(m)
    out = np.zeros(m.shape, np.uint8)
    cv2.fillConvexPoly(out, cv2.convexHull(np.column_stack([xs, ys]).astype(np.int32)), 1)
    return out > 0


def element_of(parts: list[np.ndarray], card_xy: tuple[float, float]) -> np.ndarray | None:
    """The outline holding the card, with the parts right above or below that touch it."""
    x, y = int(card_xy[0]), int(card_xy[1])
    parts = [ndimage.binary_fill_holes(p) for p in parts]
    out = None
    for p in parts:
        if p[min(y, p.shape[0] - 1), min(x, p.shape[1] - 1)]:
            out = p if out is None else out | p
    if out is None:
        return None
    reach = max(2, round(0.02 * max(out.shape)))
    added = True
    while added:
        added = False
        for p in parts:
            if not (p & ~out).any() or not (ndimage.binary_dilation(out, iterations=reach) & p).any():
                continue
            a, b = np.flatnonzero(out.any(axis=0)), np.flatnonzero(p.any(axis=0))
            both = min(a[-1], b[-1]) - max(a[0], b[0])
            if both >= MIN_OVERLAP * min(np.ptp(a), np.ptp(b)):
                out, added = out | p, True
    return out


def joints_of(tiles: list[np.ndarray], shape: tuple[int, int]) -> np.ndarray:
    """The gaps between the tiles, and a thin band inside each tile's edge."""
    if len(tiles) < MIN_TILES:
        return np.zeros(shape, bool)
    side = max(shape)
    gap, inner = max(1, round(JOINT_GAP * side / 2)), max(1, round(JOINT_IN * side))
    union, deep = np.zeros(shape, bool), np.zeros(shape, bool)
    for t in tiles:
        t = ndimage.binary_fill_holes(t)
        union |= t
        deep |= ndimage.binary_erosion(t, iterations=inner)
    closed = ndimage.binary_closing(np.pad(union, 2 * gap), structure=EIGHT, iterations=gap)[2 * gap:-2 * gap,
                                                                                            2 * gap:-2 * gap]
    return (closed | ndimage.binary_dilation(union, iterations=inner)) & ~deep


def _direction(lines: np.ndarray, sigma: float) -> np.ndarray:
    """The way the lines run at every pixel, in degrees (0 to 180), from the pixels around it."""
    f = lines.astype(float)
    ys, xs = np.mgrid[:f.shape[0], :f.shape[1]].astype(float)

    def g(a):
        return ndimage.gaussian_filter(a, sigma, truncate=2.0)
    m = np.maximum(g(f), 1e-9)
    mx, my = g(f * xs) / m, g(f * ys) / m
    xx, yy, xy = g(f * xs * xs) / m - mx ** 2, g(f * ys * ys) / m - my ** 2, g(f * xs * ys) / m - mx * my
    return np.degrees(0.5 * np.arctan2(2 * xy, xx - yy)) % 180


def without_joints(lines: np.ndarray, joints: np.ndarray) -> np.ndarray:
    """The crack lines without those that run in the joints (or along the element's outline); a crack that goes on in
    the joints the same way is followed."""
    if not joints.any() or not (lines & joints).any():
        return lines
    side = max(lines.shape)
    labels, n = ndimage.label(lines, structure=EIGHT)
    total = ndimage.sum_labels(lines, labels, index=np.arange(n + 1))
    inside = ndimage.sum_labels(lines & joints, labels, index=np.arange(n + 1))
    drop = inside >= JOINT_SHARE * np.maximum(total, 1)
    drop[0] = False
    kept, left = lines & ~drop[labels], drop[labels]
    if not kept.any() or not left.any():
        return kept
    angle = _direction(lines, max(2.0, 0.008 * side))
    reach = max(2, round(FOLLOW_REACH * side))
    klab, kn = ndimage.label(kept, structure=EIGHT)
    for i, box in enumerate(ndimage.find_objects(klab), start=1):
        piece = klab[box] == i
        if max(piece.shape) < FOLLOW_MIN * side:
            continue
        ys, xs = np.nonzero(piece)
        way = np.degrees(0.5 * np.arctan2(2 * np.cov(xs, ys)[0, 1], np.var(xs) - np.var(ys))) % 180
        off = np.abs(angle - way)
        same = left & (np.minimum(off, 180 - off) <= FOLLOW_ANGLE)
        slab, _ = ndimage.label(same, structure=EIGHT)
        got = klab == i
        while True:  # one piece after the other, each starting near the end of what was followed
            near = np.unique(slab[ndimage.binary_dilation(got, structure=EIGHT, iterations=reach) & same])
            new = np.isin(slab, near[near > 0]) & ~got
            if not new.any():
                break
            got |= new
        kept |= got
    return kept


def find(photo: Image.Image, size: tuple[int, int], card_xy: tuple[float, float] | None) -> Readable | None:
    """photo: the full photo; size: (width, height) of the answer; card_xy: the card's centre in shares of the photo,
    None without a card (D276: the column or pillar in the middle of the photo, else the photo is read as before).
    None when SAM 3.1 is not on this laptop or fails: the photo is read as before."""
    try:
        from element.parts import sam_segmenter, shared_predictor
        p = shared_predictor()
        if p is None:
            return None
        im = photo.convert("RGB")
        k = min(1.0, SIDE / max(im.size))
        small = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.BILINEAR) if k < 1 else im
        out = sam_segmenter(p, [*ELEMENT, *WALL, *FRONT, *TILES, *HAND])(np.asarray(small))
    except Exception:  # noqa: BLE001  never stops the answer
        return None
    return read(out, (small.height, small.width), size, card_xy)


def read(sam_out: list, shape: tuple[int, int], size: tuple[int, int],
         card_xy: tuple[float, float] | None) -> Readable | None:
    """The written rules on SAM's (word, mask, score) answers of one shape, returned at `size` (width, height)."""
    good = [(w, m, s) for w, m, s in sam_out if s >= MIN_SCORE and m.shape == shape and m.any()]
    tiles = [m for w, m, _ in good if w in TILES and m.mean() <= MAX_TILE]
    cx, cy = card_xy or (0.5, 0.5)
    element, at = None, (cx * shape[1], cy * shape[0])
    for words in (ELEMENT, WALL) if card_xy else (ELEMENT,):
        parts = [m for w, m, _ in good if w in words and m.mean() >= MIN_ELEMENT]
        if words is WALL:
            if len(tiles) >= MIN_TILES:  # the tiled base of the wall, also when the card lies on it
                parts.append(ndimage.binary_closing(np.logical_or.reduce(tiles), iterations=max(1, round(JOINT_GAP * max(shape)))))
            parts = [_hull(p) for p in parts]  # a wall's outline leaves out its broken corner: it is the wall's too
        element = element_of(parts, at)
        if element is not None:
            break
    if element is None and card_xy is None:  # D276: no card and no column: nothing says what may be left out
        return None
    front = np.zeros(shape, bool)
    for w, m, _ in good:
        if w in FRONT and m.mean() <= 0.6:
            front |= m
    if front.any():  # what is seen through the meshes is not read either
        g = max(2, round(MESH * max(shape)))
        front = ndimage.binary_fill_holes(ndimage.binary_closing(np.pad(front, g), structure=EIGHT,
                                                                 iterations=g)[g:-g, g:-g] | front)
    for w, m, s in good:
        if w in HAND and s >= HAND_SCORE and m.mean() <= HAND_MAX:
            front |= ndimage.binary_dilation(m, iterations=max(1, round(GROW * max(shape))))
    joints = joints_of(tiles, shape)
    if element is not None:
        for t in tiles:  # a tiled base belongs to the element it carries
            if (ndimage.binary_dilation(t, iterations=max(2, round(0.02 * max(shape)))) & element).sum() > 0.3 * t.sum():
                element |= t
        g = max(1, round(LEDGE * max(shape)))  # the ledge between the wall and its tiled base
        element = ndimage.binary_fill_holes(ndimage.binary_closing(
            np.pad(element, g, mode="edge"), structure=EIGHT, iterations=g)[g:-g, g:-g] | element)
        band = max(1, round(EDGE_BAND * max(shape)))
        whole = np.pad(element, band, mode="edge")  # where the element runs out of the photo there is no outline
        joints |= (ndimage.binary_dilation(whole, iterations=band)
                   & ~ndimage.binary_erosion(whole, iterations=band, border_value=1))[band:-band, band:-band]
        element = ndimage.binary_dilation(element, iterations=max(1, round(GROW * max(shape))))

    def fit(m):
        return np.asarray(Image.fromarray(m.astype(np.uint8) * 255).resize(size, Image.NEAREST)) > 0
    return Readable(None if element is None else fit(element), fit(front), fit(joints),
                    [fit(t) for t in tiles] if len(tiles) >= MIN_TILES else [])
