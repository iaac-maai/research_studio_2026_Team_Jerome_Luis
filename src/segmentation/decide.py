"""Turn the U-Net's crack-probability map into a statement. Written rule, not learned. Spec: spec/features/segmentation.md."""

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

PIXEL_THRESHOLD = 0.5  # a pixel is crack above this probability (illustrative)
LOW_THRESHOLD = 0.25  # D91: a fainter pixel is crack too when it touches a group above PIXEL_THRESHOLD (hysteresis, as in
# edge detection): faint continuations of a crack are kept, faint spots on their own are not (illustrative)
CRACK_PIXELS = 150  # largest crack group at least this big -> crack found (at 416 px; illustrative until calibrated)
NO_CRACK_PIXELS = 50  # largest group below this -> no crack found; in between -> Expert needed (illustrative)

# A straight line across the photo is a corner or an edge, not a crack (D51; all illustrative until calibrated)
EDGE_BORDER = 0.03  # share of the long side: a group this close to a side of the photo reaches it
EDGE_MIN_LENGTH = 0.4  # share of the short side: shorter straight parts are never ignored
EDGE_BAND = 0.015  # share of the straight part's length: pixels this close to its line belong to it ...
EDGE_BAND_PX = 4  # ... and never less than this many pixels (the line has a width)
EDGE_SHARE = 0.5  # share of the group's pixels on its straight part: less, and the group is a crack with a straight bit
EDGE_REST_STRAIGHT = 0.85  # a leftover piece with this share on its own straight line is part of the corner
EDGE_WANDER_MAX = 0.0032  # centre line's stray / length: above it, a crack, not a corner (11 Nov: real corners 0.0005
                          # to 0.0025, synthetic cracks 0.0087 to 0.019; D260: 0.006 threw away a real, very straight
                          # crack, so the limit is now just above the corners; illustrative until calibrated)

# A crack is a line: a thick, round patch is not counted as one (D54; illustrative until calibrated)
BLOB_MAX_ELONGATION = 3.0  # length / width at or under this: a patch, not a line (a round patch is about 1)

CRACK, NO_CRACK, UNSURE = "Crack found", "No crack found", "Expert needed"
REASONS = {
    CRACK: "The model marks a continuous crack line in the photo.",
    NO_CRACK: "The model marks no crack line; this is not a safety check.",
    UNSURE: "The model marks only a short, uncertain line, so an expert should look.",
}
BLOB_REASON = ("The model marks only a dark patch, not a line: it could be a stain, an object or spalling, so an "
               "expert should look.")
BLOB_NOTE = "Dark patches that are not line-shaped were not counted as cracks."
EDGE_NOTE = ("A long straight line running across the photo was read as a corner or edge and ignored; a crack "
             "running exactly along an edge is not checked.")


@dataclass
class Decision:
    statement: str
    confidence: float  # mean probability of the largest group (0 when there is none)
    largest_group: int  # pixels
    mask: np.ndarray  # bool, the largest group and every group above NO_CRACK_PIXELS (ignored edges left out)
    edges_ignored: int = 0  # groups read as a corner or edge (D51)
    patches: int = 0  # groups too thick and round to be a crack (D54)
    patch_only: bool = False  # Expert needed because only a large patch is marked (it could be spalling)

    @property
    def reason(self) -> str:
        main = BLOB_REASON if self.patch_only else REASONS[self.statement]
        notes = [EDGE_NOTE] if self.edges_ignored else []
        if self.patches and not self.patch_only:
            notes.append(BLOB_NOTE)
        return " ".join([main] + notes)


def elongation(group: np.ndarray) -> float:
    """Length / width of one group of pixels (a crop holding only it). Width from the distance transform (95th
    percentile, so one wide spot does not make a long crack a patch); length = area / width. A line of 200 x 4 px gives
    about 50, a round patch about 1.3."""
    edt = ndimage.distance_transform_edt(np.pad(group, 1))[1:-1, 1:-1][group]
    width = max(1.0, 2 * float(np.percentile(edt, 95)))
    return float(group.sum()) / width / width


def straight_part(ys: np.ndarray, xs: np.ndarray) -> tuple[np.ndarray, float] | None:
    """The pixels on the main straight line through these pixels (True per pixel) and that line's length in pixels.
    First the direction and place with the most pixels in one narrow band (a Hough transform, 1 degree steps), then
    fit a line to those pixels, keep the pixels near it, fit again: a bend or a branch does not pull it off. None: no line."""
    pts = np.column_stack([xs, ys]).astype(float)
    pts -= pts.mean(axis=0)
    if len(pts) < 3:
        return None
    width = 2 * EDGE_BAND_PX  # one bin of the search
    best, inside = -1, None
    for a in np.deg2rad(np.arange(180)):
        d = pts[:, 1] * np.cos(a) - pts[:, 0] * np.sin(a)  # distance across a line at angle a
        bins = np.floor(d / width).astype(int) - int(np.floor(d.min() / width))
        counts = np.append(np.bincount(bins), 0)
        k = int(counts.argmax())
        below = counts[k - 1] if k else 0
        pair = counts[k] + max(below, counts[k + 1])  # the fullest bin and its fuller neighbour: a line on a
        if pair > best:                                # border between two bins is not split
            best = pair
            border = k + 1 if counts[k + 1] >= below else k  # the border between the two bins, in bins
            inside = np.abs(d - (border + np.floor(d.min() / width)) * width) <= width
    for _ in range(10):  # until the line stops moving
        if inside.sum() < 3:
            return None
        centre = pts[inside].mean(axis=0)
        direction = np.linalg.svd(pts[inside] - centre, full_matrices=False)[2]  # rows: along the line, across it
        along, across = (pts - centre) @ direction[0], (pts - centre) @ direction[1]
        new = np.abs(across) <= max(EDGE_BAND_PX, EDGE_BAND * float(np.ptp(along[inside])))
        if np.array_equal(new, inside):
            break
        inside = new
    if inside.sum() < 3:
        return None
    return inside, float(np.ptp(along[inside]))


def reaches_side(ys: np.ndarray, xs: np.ndarray, shape: tuple[int, int]) -> bool:
    h, w = shape
    m = EDGE_BORDER * max(h, w)
    return bool(ys.min() <= m or ys.max() >= h - 1 - m or xs.min() <= m or xs.max() >= w - 1 - m)


def centre_wander(ys: np.ndarray, xs: np.ndarray, inside: np.ndarray, bin_px: float = 8.0) -> float:
    """How far the group's centre line strays from the straight part's line, as a share of that line's length (D51,
    11 Nov). The painted crack area is about twice as wide as the crack, so a gently wandering crack still fits a
    straight band; its centre line does not. Per step along the line, the median offset across of all the group's
    pixels there within 4 bands of the line (a branch going off sideways does not count); returns their
    root-mean-square (a corner: about 0)."""
    pts = np.column_stack([xs, ys]).astype(float)
    c = pts[inside].mean(axis=0)
    d = np.linalg.svd(pts[inside] - c, full_matrices=False)[2]
    along, across = (pts - c) @ d[0], (pts - c) @ d[1]
    lo, hi = along[inside].min(), along[inside].max()
    near = 4 * max(EDGE_BAND_PX, EDGE_BAND * (hi - lo))  # close to the line: a branch going off sideways is not wander
    keep = (along >= lo) & (along <= hi) & (np.abs(across) <= near)
    bins = np.floor((along[keep] - lo) / bin_px).astype(int)
    order = np.argsort(bins)
    b, a = bins[order], across[keep][order]
    starts = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
    medians = np.array([np.median(s) for s in np.split(a, starts[1:])])
    if len(medians) < 3:
        return 0.0
    k = np.arange(len(medians))
    resid = medians - np.polyval(np.polyfit(k, medians, 1), k)  # straight-line trend removed
    return float(np.sqrt(np.mean(resid ** 2)) / max(hi - lo, 1.0))


def edge_pixels(ys: np.ndarray, xs: np.ndarray, shape: tuple[int, int]) -> np.ndarray | None:
    """Of one group of crack pixels: True for those that are a corner or an edge (D51); None when it holds none.
    An edge is a long straight line, most of the group, reaching a side of the photo. What is left of the group is
    split into pieces: a straight piece (the short corner where two walls meet) goes with the edge; a piece that
    wanders (a crack leaving the corner) stays a crack."""
    fit = straight_part(ys, xs)
    if fit is None:
        return None
    inside, length = fit
    if (inside.mean() < EDGE_SHARE or length < EDGE_MIN_LENGTH * min(shape)
            or not reaches_side(ys[inside], xs[inside], shape)):
        return None
    if centre_wander(ys, xs, inside) > EDGE_WANDER_MAX:  # its centre line wanders: a crack, however straight its area
        return None
    out = inside.copy()
    rest = np.zeros(shape, bool)
    rest[ys[~inside], xs[~inside]] = True
    pieces, n = ndimage.label(rest, structure=np.ones((3, 3)))
    piece_of = pieces[ys, xs]
    for k in range(1, n + 1):
        sel = piece_of == k
        f = straight_part(ys[sel], xs[sel])
        if f is None or f[0].mean() >= EDGE_REST_STRAIGHT:  # too small to fit, or straight: part of the corner
            out |= sel
    return out


def grown(prob: np.ndarray, low: float | None = None) -> np.ndarray:
    """Crack pixels: above PIXEL_THRESHOLD, plus fainter pixels (above `low`) joined to them (D91)."""
    strong = prob > PIXEL_THRESHOLD
    low = LOW_THRESHOLD if low is None else low
    if low >= PIXEL_THRESHOLD:
        return strong
    labels, n = ndimage.label(prob > low, structure=np.ones((3, 3)))
    if n == 0:
        return strong
    seeded = np.zeros(n + 1, bool)
    seeded[np.unique(labels[strong])] = True
    seeded[0] = False
    return seeded[labels]


def decide(prob: np.ndarray, scale: float = 1.0, low: float | None = None) -> Decision:
    """scale = long side of the map / 416: a crack line's pixel count grows with its length in pixels.
    low: the hysteresis threshold (D91); PIXEL_THRESHOLD or more turns it off."""
    crack_pixels, no_crack_pixels = CRACK_PIXELS * scale, NO_CRACK_PIXELS * scale
    crack = grown(prob, low)
    labels, n = ndimage.label(crack, structure=np.ones((3, 3)))
    if n == 0:
        return Decision(NO_CRACK, 0.0, 0, np.zeros(prob.shape, bool))
    sizes = ndimage.sum_labels(np.ones(prob.shape), labels, index=np.arange(1, n + 1))
    edges = 0
    for i in np.flatnonzero(sizes >= no_crack_pixels):  # only groups that could count are checked
        ys, xs = np.nonzero(labels == i + 1)
        edge = edge_pixels(ys, xs, prob.shape)
        if edge is not None:
            crack[ys[edge], xs[edge]] = False  # ignored: not counted, not drawn, not measured
            edges += 1
    if edges:  # what is left is judged as before
        labels, n = ndimage.label(crack, structure=np.ones((3, 3)))
        if n == 0:
            return Decision(NO_CRACK, 0.0, 0, np.zeros(prob.shape, bool), edges)
        sizes = ndimage.sum_labels(np.ones(prob.shape), labels, index=np.arange(1, n + 1))
    boxes = ndimage.find_objects(labels)
    patches, big_patch = [], None
    for i in np.flatnonzero(sizes >= no_crack_pixels):
        if elongation(labels[boxes[i]] == i + 1) <= BLOB_MAX_ELONGATION:
            patches.append(i)
            if sizes[i] >= crack_pixels and (big_patch is None or sizes[i] > sizes[big_patch]):
                big_patch = i
    if patches:
        patch_sizes = sizes.copy()
        sizes[patches] = 0  # not counted as a crack
        if sizes.max() < no_crack_pixels and big_patch is not None:  # only a large patch: never "No crack found"
            m = labels == big_patch + 1
            return Decision(UNSURE, float(prob[m].mean()), int(patch_sizes[big_patch]), m, edges, len(patches), True)
        if sizes.max() == 0:
            return Decision(NO_CRACK, 0.0, 0, np.zeros(prob.shape, bool), edges, len(patches))
    largest = int(sizes.max())
    keep = np.isin(labels, 1 + np.flatnonzero(sizes >= min(largest, no_crack_pixels)))
    main = labels == 1 + int(sizes.argmax())
    sure = main & (prob > PIXEL_THRESHOLD)  # the confidence of the confident part, so faint growth does not lower it
    confidence = float(prob[sure if sure.any() else main].mean())
    if largest >= crack_pixels:
        statement = CRACK
    elif largest < no_crack_pixels:
        statement = NO_CRACK
    else:
        statement = UNSURE
    return Decision(statement, confidence, largest, keep, edges, len(patches))


def pixel_scores(pred: np.ndarray, truth: np.ndarray) -> dict:
    """Counts for the crack class; add them up over photos, then call rates()."""
    pred, truth = pred.astype(bool), truth.astype(bool)
    return dict(tp=int((pred & truth).sum()), fp=int((pred & ~truth).sum()), fn=int((~pred & truth).sum()))


def rates(c: dict) -> dict:
    tp, fp, fn = c["tp"], c["fp"], c["fn"]
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return dict(precision=p, recall=r, f1=2 * p * r / (p + r) if p + r else 0.0,
                iou=tp / (tp + fp + fn) if tp + fp + fn else 0.0)
