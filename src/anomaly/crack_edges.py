"""A crack with a broken edge is a crack (D288): SAM 3.1 also outlines as spalling the place where a crack's lips broke
off, and the crack was then cut out there. A patch is the broken edge of a crack when the crack model's own line goes in
on one side and comes out on the other, the patch is small (millimetres from the bank card), and it does not lie on the element's edge (there it is a corner that
broke away). The crack is drawn through it; its width is not read inside it, where the lips are gone. The patch still
counts as broken-off material in the rules, so no level can fall by this. Illustrative until calibrated; checked by eye
on the team's field photos. Spec: spec/features/anomaly_ae.md."""

from __future__ import annotations

import numpy as np
from scipy import ndimage

KIND, LABEL = "crack_edge", "Broken edge of the crack (SAM 3.1, unverified)"
MAX_MM = 200.0  # the longest side, from the bank card: a larger patch is a fall of plaster or concrete, whatever crosses it
GROW = 0.01  # of the long side: the patch's own rim
ENTRY_MIN = 0.05  # of the long side: a shorter line outside the patch is a bit of its rim, not the crack going on
APART = 1.0  # in patch lengths: how far apart the crack goes in and comes out (one end to the other)
EDGE = 0.012  # of the long side: this close to what is not the element, the patch is on its edge
THROUGH = 0.51  # the probability written on the joined line: just over the model's own threshold, never "sure"
EIGHT = np.ones((3, 3), bool)


def _px(share: float, m: np.ndarray) -> int:
    return max(1, round(share * max(m.shape)))


def area(f: dict, shape: tuple[int, int]) -> np.ndarray:
    import cv2
    m = np.zeros(shape, np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(f["outline"], float) * (shape[1], shape[0])).astype(np.int32)], 1)
    return m > 0


def entries(patch: np.ndarray, lines: np.ndarray) -> list[tuple[int, int]]:
    """Where a line outside the patch, long enough to be a crack, meets it: (row, column)."""
    grown = ndimage.binary_dilation(patch, iterations=_px(GROW, patch))
    ring = ndimage.binary_dilation(grown, iterations=3) & ~grown
    out, _ = ndimage.label(lines & ~grown, structure=EIGHT)
    found = []
    for j in np.unique(out[ring]):
        if j == 0:
            continue
        ys, xs = np.nonzero(out == j)
        if np.hypot(np.ptp(xs), np.ptp(ys)) < ENTRY_MIN * max(patch.shape):
            continue
        spots, n = ndimage.label((out == j) & ring, structure=EIGHT)
        for i in range(1, n + 1):
            y, x = np.nonzero(spots == i)
            k = np.argmin(np.hypot(y - y.mean(), x - x.mean()))
            found.append((int(y[k]), int(x[k])))
    return found


def ends(patch: np.ndarray, lines: np.ndarray) -> tuple | None:
    """The two places farthest apart where the crack goes in and out; None when it does not go through."""
    import cv2
    ys, xs = np.nonzero(patch)
    if not len(ys):
        return None
    long_side = max(1.0, *cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))[1])
    e = entries(patch, lines)
    best = max(((np.hypot(a[0] - b[0], a[1] - b[1]), a, b) for a in e for b in e), default=(0.0, None, None))
    return (best[1], best[2]) if best[0] >= APART * long_side else None


def split(spall: list | None, lines: np.ndarray, outside: np.ndarray | None, to_mm=None) -> tuple[list, list]:
    """(the spalls, the broken edges of a crack). outside: what is not the element; None: nothing is known of its
    edge, so every patch stays a spall; to_mm: working pixels to millimetres (the bank card); None: the size is not
    known, the same."""
    import cv2
    if not spall or outside is None or to_mm is None or not lines.any():
        return list(spall or []), []
    near = ndimage.binary_dilation(outside, iterations=_px(EDGE, outside)) if outside.any() else outside
    stay, broken = [], []
    for f in spall:
        p = area(f, lines.shape)
        o = to_mm(np.asarray(f["outline"], float) * (lines.shape[1], lines.shape[0])).astype(np.float32)
        through = max(cv2.minAreaRect(o)[1]) <= MAX_MM and not (p & near).any() and ends(p, lines) is not None
        (broken if through else stay).append({**f, "kind": KIND, "label": LABEL} if through else f)
    return stay, broken


def joined(broken: list, lines: np.ndarray, prob: np.ndarray, grey: np.ndarray) -> np.ndarray:
    """The line through each broken edge where the model's own line stops inside it: the way with the most crack and
    the least light, from where the crack goes in to where it comes out."""
    from skimage.graph import route_through_array
    out = np.zeros(lines.shape, bool)
    for f in broken:
        p = area(f, lines.shape)
        a, b = ends(p, lines) or (None, None)
        if a is None:
            continue
        room = ndimage.binary_dilation(p, iterations=_px(GROW, p) + 4)
        labels, _ = ndimage.label(lines & room, structure=EIGHT)
        if labels[a] and labels[a] == labels[b]:
            continue  # already one line
        g = grey[room]
        dark = np.clip((grey - g.min()) / max(1.0, float(np.ptp(g))), 0, 1)
        cost = np.where(room, 0.05 + (1 - np.clip(prob, 0, 1)) * (~lines) + 0.5 * dark, 1e6)
        path, _ = route_through_array(cost, a, b, fully_connected=True, geometric=True)
        r, c = np.array(path).T
        out[r, c] = True
    return (ndimage.binary_dilation(out, iterations=1) if out.any() else out) & ~lines
