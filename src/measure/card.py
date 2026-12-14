"""Bank card as the reference: find it in the photo and check whether the photo was taken straight.

Spec: spec/features/measurement.md, decision D42.
1. Find four-sided shapes (OpenCV contours on edges and on brightness and colour), on a small copy of the photo.
2. Keep the shapes that a card (ISO/IEC 7810 ID-1, 85.60 x 53.98 mm) could make, seen at most MAX_TILT_DEG off
   straight: the camera pose is solved (planar PnP) and the card's corners must be reprojected within
   MAX_REPROJECTION of the card size. The largest such shape is taken.
3. Place each side precisely on the full photo: the strongest edge across the side, sampled over its middle 70 %
   (the card's corners are rounded), one line fitted per side; the corners are the crossings of the lines.
4. Tilt = angle between the card's normal and the camera axis, from the pose.
Assumptions: the photo is not cropped (the camera centre is the image centre) and the focal length is about
FOCAL_PRIOR x the long side (phone main camera, about 26 mm equivalent). Zoom or a crop makes the tilt less exact.
All thresholds are illustrative until tested on the pilot photos.
"""

import math
from dataclasses import dataclass

import cv2
import numpy as np
from scipy import ndimage

from measure.reference import PRESETS

CARD_MM = PRESETS["card"][1]  # (85.60, 53.98)
DETECT_LONG_SIDE = 1000  # px; the search for the card runs on a copy this size
MIN_AREA_FRAC, MAX_AREA_FRAC = 0.002, 0.8
MAX_TILT_DEG = 35.0  # beyond this, a shape is not accepted as a card
MAX_REPROJECTION = 0.02  # corner error / card diagonal, for a shape to count as a card
TILT_OK_DEG = 10.0  # illustrative
TILT_RETAKE_DEG = 20.0  # illustrative
FOCAL_PRIOR = 0.75  # x long side of the photo; assumption
# Fallback search from straight edge pieces (illustrative): low Canny limits for a light card on a light wall,
# the longest LINE_MAX lines, each side at least LINE_MIN_SIDE on edges (a finger may hide part), mean LINE_MIN_MEAN
LINE_CANNY = ((8, 24), (15, 45), (30, 90))
LINE_MAX = 30
MIN_EDGE_SCORE, EDGE_SCORE_SLACK = 0.6, 0.25  # illustrative
MIN_SIDE_CONTRAST = 8.0  # grey levels: a card must stand out from the wall on all four sides (D56; illustrative)
REFINE_PX = (2.0, 3.0, 4.5)  # on the small copy: how far from a candidate's side its edge is looked for (D266)
OUTER_EDGE = 0.5  # the outermost edge at least this share of the strongest one is the card's, not print on it (D266)
MAX_TRIED = 16  # candidates placed on the full photo
AGREE = 0.012  # corners closer than this share of the card's diagonal: the same outline found again (D266)
BORDER_FRAC = 0.005  # share of the long side: a candidate closer to the photo's edge is rejected
LINE_MIN_SIDE, LINE_MIN_MEAN = 0.45, 0.7


@dataclass(frozen=True)
class CardDetection:
    corners_px: np.ndarray  # (4, 2), in order around the card
    long_first: bool  # side corner 0 -> 1 is the long side
    tilt_deg: float
    tilt_left_right_deg: float  # turn about the vertical axis
    tilt_up_down_deg: float  # turn about the horizontal axis
    reprojection: float
    status: str  # straight, tilted or retake
    message: str

    def to_dict(self) -> dict:
        return {"corners_px": [[round(float(x), 2), round(float(y), 2)] for x, y in self.corners_px],
                "tilt_deg": round(self.tilt_deg, 1), "tilt_left_right_deg": round(self.tilt_left_right_deg, 1),
                "tilt_up_down_deg": round(self.tilt_up_down_deg, 1), "status": self.status,
                "message": self.message, "fit_error": round(self.reprojection, 4)}


def camera_matrix(shape) -> np.ndarray:
    h, w = shape[:2]
    f = FOCAL_PRIOR * max(h, w)
    return np.array([[f, 0, (w - 1) / 2], [0, f, (h - 1) / 2], [0, 0, 1.0]])


def order_corners(q) -> np.ndarray:
    """Clockwise on screen, starting with the corner nearest the top left."""
    q = np.asarray(q, dtype=float).reshape(4, 2)
    c = q.mean(axis=0)
    q = q[np.argsort(np.arctan2(q[:, 1] - c[1], q[:, 0] - c[0]))]
    return np.roll(q, -int(np.argmin(q.sum(axis=1))), axis=0)


def card_pose(corners_px, shape):
    """Camera pose for a card with these corners: (reprojection error / diagonal, tilt, left-right, up-down,
    long_first). Both ways of laying the card on the corners are tried; the better fit wins."""
    K = camera_matrix(shape)
    q = np.asarray(corners_px, dtype=np.float64).reshape(4, 2)
    diag = float(np.linalg.norm(q[2] - q[0]) + np.linalg.norm(q[3] - q[1])) / 2
    L, S = max(CARD_MM), min(CARD_MM)
    best = None
    for long_first in (True, False):
        w, h = (L, S) if long_first else (S, L)
        obj = np.array([(0, 0, 0), (w, 0, 0), (w, h, 0), (0, h, 0)], dtype=np.float64)
        ok, rvec, tvec = cv2.solvePnP(obj, q, K, None, flags=cv2.SOLVEPNP_IPPE)
        if not ok:
            continue
        proj = cv2.projectPoints(obj, rvec, tvec, K, None)[0].reshape(4, 2)
        err = float(np.linalg.norm(proj - q, axis=1).max()) / max(diag, 1e-9)
        n = cv2.Rodrigues(rvec)[0][:, 2]
        n = n if n[2] > 0 else -n
        tilt = math.degrees(math.acos(min(1.0, abs(float(n[2])))))
        lr = math.degrees(math.atan2(float(n[0]), float(n[2])))
        ud = math.degrees(math.atan2(float(n[1]), float(n[2])))
        if best is None or err < best[0]:
            best = (err, tilt, lr, ud, long_first)
    return best


def _quads(rgb_small) -> list[np.ndarray]:
    grey = cv2.cvtColor(rgb_small, cv2.COLOR_RGB2GRAY)
    sat = cv2.cvtColor(rgb_small, cv2.COLOR_RGB2HSV)[..., 1]
    maps = []
    for ch in (grey, sat, rgb_small.max(axis=2)):  # the brightest colour: a black card on dark blue paint (D266)
        b = cv2.GaussianBlur(ch, (5, 5), 0)
        for lo, hi in ((20, 60), (40, 120), (80, 200)):
            maps.append(cv2.dilate(cv2.Canny(b, lo, hi), np.ones((3, 3), np.uint8)))
        _, t = cv2.threshold(b, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        maps += [t, 255 - t]
    area_img = grey.shape[0] * grey.shape[1]
    quads = []
    for m in maps:
        for c in cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
            if not MIN_AREA_FRAC * area_img <= cv2.contourArea(c) <= MAX_AREA_FRAC * area_img:
                continue
            hull = cv2.convexHull(c)
            peri = cv2.arcLength(hull, True)
            for eps in (0.015, 0.03, 0.05):
                a = cv2.approxPolyDP(hull, eps * peri, True)
                if len(a) == 4 and cv2.isContourConvex(a):
                    if cv2.contourArea(a) >= 0.85 * cv2.contourArea(hull):
                        quads.append(order_corners(a))
                    break
    return quads


def _intersect(l1, l2):
    """Crossing of two lines given as (unit normal angle theta, distance rho): x cos t + y sin t = rho."""
    (t1, r1), (t2, r2) = l1, l2
    A = np.array([[math.cos(t1), math.sin(t1)], [math.cos(t2), math.sin(t2)]])
    if abs(np.linalg.det(A)) < 1e-6:
        return None
    return np.linalg.solve(A, np.array([r1, r2]))


def _side_support(edges: np.ndarray, a: np.ndarray, b: np.ndarray, n: int = 60) -> float:
    """Share of points along the side a-b (middle 90 %) that lie on an edge pixel."""
    t = np.linspace(0.05, 0.95, n)[:, None]
    p = np.round(a + t * (b - a)).astype(int)
    h, w = edges.shape
    ok = (p[:, 0] >= 0) & (p[:, 0] < w) & (p[:, 1] >= 0) & (p[:, 1] < h)
    if not ok.all():
        return 0.0
    return float((edges[p[:, 1], p[:, 0]] > 0).mean())


def _line_quads(rgb_small) -> list[tuple[float, np.ndarray]]:
    """Fallback when no closed outline is found (low contrast, a finger over an edge, gaps): straight edge pieces
    are joined into lines, and four lines in two near-parallel pairs make a candidate. Returns (support, corners);
    each side must lie mostly on edges (a finger may hide part of one side)."""
    grey = cv2.GaussianBlur(cv2.cvtColor(rgb_small, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    h, w = grey.shape
    diag = math.hypot(h, w)
    edges = np.zeros_like(grey)
    for lo, hi in LINE_CANNY:
        edges |= cv2.Canny(grey, lo, hi)
    segs = cv2.HoughLinesP(edges, 1, np.pi / 360, threshold=30, minLineLength=int(0.035 * diag),
                           maxLineGap=int(0.012 * diag))
    if segs is None:
        return []
    lines = []  # [theta, rho, total length]
    for x1, y1, x2, y2 in segs.reshape(-1, 4).astype(float):
        length = math.hypot(x2 - x1, y2 - y1)
        theta = math.atan2(x2 - x1, -(y2 - y1)) % math.pi  # normal direction
        rho = x1 * math.cos(theta) + y1 * math.sin(theta)
        for ln in lines:  # join collinear pieces
            dt = abs(ln[0] - theta)
            if min(dt, math.pi - dt) < math.radians(3):
                r = rho if dt < math.pi / 2 else -rho
                if abs(ln[1] - r) < 0.008 * diag:
                    ln[2] += length
                    break
        else:
            lines.append([theta, rho, length])
    lines = sorted(lines, key=lambda ln: -ln[2])[:LINE_MAX]
    pairs = []
    for i in range(len(lines)):
        for j in range(i + 1, len(lines)):
            dt = abs(lines[i][0] - lines[j][0])
            if min(dt, math.pi - dt) < math.radians(15):
                r2 = lines[j][1] if dt < math.pi / 2 else -lines[j][1]
                if abs(lines[i][1] - r2) > 0.04 * diag:
                    pairs.append((lines[i], lines[j]))
    near = cv2.dilate(edges, np.ones((5, 5), np.uint8))
    out = []
    for i in range(len(pairs)):
        for j in range(i + 1, len(pairs)):
            (a1, a2), (b1, b2) = pairs[i], pairs[j]
            dt = abs(a1[0] - b1[0]) % math.pi
            if min(dt, math.pi - dt) < math.radians(45):
                continue
            corners = [_intersect(a1[:2], b1[:2]), _intersect(b1[:2], a2[:2]), _intersect(a2[:2], b2[:2]),
                       _intersect(b2[:2], a1[:2])]
            if any(c is None for c in corners):
                continue
            q = order_corners(np.array(corners, dtype=np.float32).reshape(4, 1, 2))
            area = cv2.contourArea(q.astype(np.float32))
            if not MIN_AREA_FRAC * h * w <= area <= MAX_AREA_FRAC * h * w:
                continue
            if not cv2.isContourConvex(q.astype(np.float32).reshape(4, 1, 2)):
                continue
            support = [_side_support(near, q[k], q[(k + 1) % 4]) for k in range(4)]
            if min(support) < LINE_MIN_SIDE or sum(support) / 4 < LINE_MIN_MEAN:
                continue
            out.append((sum(support) / 4, q))
    return out


def refine_corners(grey: np.ndarray, quad: np.ndarray, search_px: float, outer: int = 0) -> np.ndarray:
    """Sub-pixel corners: the strongest edge across each side, a line per side, corners where lines cross.
    outer (D266): +1 for a card lighter than the wall, -1 for a darker one: the outermost clear edge of that direction
    is taken, so light print along a side of a dark card is not read as its edge."""
    pad = int(search_px) + 8  # only the part around the card is read
    q0 = np.maximum(np.floor(np.min(quad, axis=0)).astype(int) - pad, 0)
    q1 = np.ceil(np.max(quad, axis=0)).astype(int) + pad + 1
    whole, quad = quad, quad - q0
    g = ndimage.gaussian_filter(grey[q0[1]:q1[1], q0[0]:q1[0]].astype(float), 1.0)
    lines = []
    offs = np.arange(-search_px, search_px + 1e-9, 0.5)
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0]])
        base = a + np.linspace(0.15, 0.85, 60)[:, None] * (b - a)
        P = base[:, None, :] + offs[None, :, None] * n
        prof = ndimage.map_coordinates(g, [P[..., 1], P[..., 0]], order=1, mode="nearest")
        grad = np.gradient(prof, axis=1)
        if outer:  # n points into the card when the corners run clockwise on screen (order_corners)
            grad = np.maximum(grad * outer, 0.0)
            k = np.argmax(grad >= OUTER_EDGE * grad.max(axis=1, keepdims=True), axis=1)
            for _ in range(len(offs)):  # climb from where the edge starts to its steepest point
                up = np.minimum(k + 1, len(offs) - 1)
                go = grad[np.arange(len(k)), up] > grad[np.arange(len(k)), k]
                if not go.any():
                    break
                k = np.where(go, up, k)
            k = np.clip(k, 1, len(offs) - 2)
        else:
            grad = np.abs(grad)
            k = np.clip(np.argmax(grad, axis=1), 1, len(offs) - 2)
        r = np.arange(len(k))
        y0, y1, y2 = grad[r, k - 1], grad[r, k], grad[r, k + 1]
        den = y0 - 2 * y1 + y2
        sub = np.where(np.abs(den) > 1e-9, 0.5 * (y0 - y2) / np.where(np.abs(den) > 1e-9, den, 1.0), 0.0)
        pts = base + ((offs[k] + np.clip(sub, -0.5, 0.5) * 0.5)[:, None]) * n
        strong = y1 >= 0.3 * np.median(y1)  # drop samples with no clear edge (a finger, a shadow)
        vx, vy, x0, y0_ = cv2.fitLine(pts[strong].astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x0, y0_]), np.array([vx, vy])))
    out = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-9:
            return whole
        s = np.linalg.solve(A, p2 - p1)
        out.append(p1 + s[0] * d1)
    out = np.array(out)
    return out + q0 if np.linalg.norm(out - quad, axis=1).max() <= 2 * search_px + 2 else whole


def tilt_hint(corners_px) -> str:
    """Which way to straighten the phone, from the card's look: the side that looks larger was closer to the camera.
    Corners in order top-left, top-right, bottom-right, bottom-left (order_corners)."""
    q = np.asarray(corners_px, dtype=float).reshape(4, 2)
    top, bottom = np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])
    left, right = np.linalg.norm(q[3] - q[0]), np.linalg.norm(q[2] - q[1])
    ud, lr = max(top, bottom) / max(min(top, bottom), 1e-9), max(left, right) / max(min(left, right), 1e-9)
    if max(ud, lr) < 1.02:
        return ""
    if ud >= lr:
        near, fix = ("lower", "top") if bottom > top else ("upper", "bottom")
    else:
        near, fix = ("left", "right") if left > right else ("right", "left")
    return (f" The {near} edge of the phone was closer to the wall (the card looks larger there): bring the {fix} "
            "of the phone toward the wall.")


def _status(tilt, hint: str = ""):
    if tilt <= TILT_OK_DEG:
        return "straight", f"Photo taken straight enough (tilt {tilt:.0f} degrees)."
    if tilt <= TILT_RETAKE_DEG:
        return "tilted", (f"Photo tilted by {tilt:.0f} degrees: corrected using the card, but hold the phone "
                          "parallel to the wall next time." + hint)
    return "retake", f"Photo tilted by {tilt:.0f} degrees: retake it with the phone parallel to the wall." + hint


def from_corners(corners_px, shape) -> CardDetection | None:
    """Pose and tilt for card corners given by hand (or after detection)."""
    q = order_corners(corners_px)
    pose = card_pose(q, shape)
    if pose is None:
        return None
    err, tilt, lr, ud, long_first = pose
    status, msg = _status(tilt, tilt_hint(q))
    return CardDetection(q, long_first, tilt, lr, ud, err, status, msg)


def _edge_map(rgb_small) -> np.ndarray:
    grey = cv2.GaussianBlur(cv2.cvtColor(rgb_small, cv2.COLOR_RGB2GRAY), (5, 5), 0)
    edges = np.zeros_like(grey)
    for lo, hi in LINE_CANNY:
        edges |= cv2.Canny(grey, lo, hi)
    return cv2.dilate(edges, np.ones((5, 5), np.uint8))  # a side may lie 2 px off its edge


def _touches_border(q, shape) -> bool:
    """A card must lie wholly inside the photo; a shape running to the edge is a shadow or a wall joined to it."""
    h, w = shape[:2]
    m = BORDER_FRAC * max(h, w)
    return bool((q[:, 0] < m).any() or (q[:, 1] < m).any() or (q[:, 0] > w - 1 - m).any()
                or (q[:, 1] > h - 1 - m).any())


def _inside(inner, outer) -> bool:
    poly = np.asarray(outer, np.float32).reshape(-1, 1, 2)
    tol = 0.01 * float(np.sqrt(abs(cv2.contourArea(poly))))  # a corner may sit just over the outer edge
    return all(cv2.pointPolygonTest(poly, (float(x), float(y)), True) >= -tol for x, y in np.asarray(inner))


def _side_contrast(grey_small, q, d: float = 4.0, signed: bool = False) -> float:
    """A card is one object: along all four sides the inside differs from the outside the same way (lighter or
    darker), just outside and 3 times farther out. Returns the weakest side's contrast in grey levels when all four
    agree, else 0 (signed: below 0 for a card darker than the wall). A shape over print or over a crack has the same surface on both sides of at least one side."""
    c = q.mean(axis=0)
    diffs = []
    for k in range(4):
        a, b = q[k], q[(k + 1) % 4]
        p = a + np.linspace(0.1, 0.9, 40)[:, None] * (b - a)
        u = (b - a) / max(np.linalg.norm(b - a), 1e-9)
        n = np.array([-u[1], u[0]])
        n = n if np.dot(c - (a + b) / 2, n) > 0 else -n
        inside = ndimage.map_coordinates(grey_small, [(p + n * d)[:, 1], (p + n * d)[:, 0]], order=1, mode="nearest")
        near, far = (ndimage.map_coordinates(grey_small, [(p - n * k)[:, 1], (p - n * k)[:, 0]], order=1,
                                             mode="nearest") for k in (d, 3 * d))
        a1, a2 = float(np.median(inside - near)), float(np.median(inside - far))
        # just outside and a little farther out must both be wall (D67): a drawn line round a card shape is dark
        # just outside, and beyond it the same wall as inside, so it is not a card
        diffs.append(min(a1, a2, key=abs) if a1 * a2 > 0 else 0.0)
    if min(diffs) > 0:
        return min(diffs)
    return (max(diffs) if signed else -max(diffs)) if max(diffs) < 0 else 0.0


def _edge_score(edges, q) -> float:
    """How well the four sides lie on edges: half the weakest side, half the mean (a finger may hide part of one)."""
    s = [_side_support(edges, q[k], q[(k + 1) % 4]) for k in range(4)]
    return 0.5 * min(s) + 0.5 * sum(s) / 4


def detect_card(rgb: np.ndarray) -> CardDetection | None:
    """Find the bank card in an RGB photo; None if no card-shaped rectangle is found. Of all card-shaped candidates
    the one whose sides lie best on edges wins (not the largest: 4 Nov, a shadow joined to the photo's edge)."""
    h, w = rgb.shape[:2]
    f = min(1.0, DETECT_LONG_SIDE / max(h, w))
    small = cv2.resize(rgb, (round(w * f), round(h * f)), interpolation=cv2.INTER_AREA) if f < 1 else rgb
    small = np.ascontiguousarray(small, dtype=np.uint8)
    edges = _edge_map(small)
    grey_small = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), (5, 5), 0).astype(float)
    value_small = cv2.GaussianBlur(small.max(axis=2), (5, 5), 0).astype(float)

    def contrast(q):  # D266: in grey or in the brightest colour (a black card on dark blue paint)
        return max((_side_contrast(g, q, signed=True) for g in (grey_small, value_small)), key=abs)

    def candidates(quads):
        out = []
        for q in quads:
            if _touches_border(q, small.shape):
                continue
            full = q / f
            pose = card_pose(full, rgb.shape)
            if pose and pose[0] <= MAX_REPROJECTION and pose[1] <= MAX_TILT_DEG:
                area = cv2.contourArea(q.astype(np.float32)) / (small.shape[0] * small.shape[1])
                out.append((_edge_score(edges, q), area, full, contrast(q)))
        return out

    # both searches every time: closed outlines, and straight edge pieces (a light card on a light wall, a finger
    # over an edge); a closed outline of some print or stain must not stop the second search (4 Nov)
    accepted = candidates(_quads(small)) + candidates(q for _, q in _line_quads(small))
    if not accepted:
        return None
    # inside differs from outside on all four sides, always (D56): lines that only outline a card shape (texture, a
    # crack, a frame) are never a card; before 11 Nov the shapes without it were used when none had it. Checked first
    # (D67): such an outline around the card must not hide the card below as "print on it"
    accepted = [a for a in accepted if abs(a[3]) >= MIN_SIDE_CONTRAST]
    # a shape lying wholly inside another card-shaped one is print on the card (a letter, a logo box), not the card
    outer = [a for a in accepted if not any(b is not a and b[1] > 1.5 * a[1] and _inside(a[2], b[2]) for b in accepted)]
    if not outer:
        return None
    best = max(a[0] for a in outer)  # of the shapes that lie well on edges, the largest
    good = [a for a in outer if a[0] >= max(MIN_EDGE_SCORE, best - EDGE_SCORE_SLACK)]
    return _best_outline(rgb, sorted(good, key=lambda a: -a[0])[:MAX_TRIED] or [max(outer, key=lambda a: a[0])], f)


def _best_outline(rgb, good, f) -> CardDetection | None:
    """D266: every good candidate is placed on the full photo with a few search distances; the outline most of them
    end on is the card. One slip onto print or a shadow (a straight photo read as tilted by 65 degrees) is outvoted."""
    full = cv2.GaussianBlur(np.ascontiguousarray(rgb, dtype=np.uint8), (3, 3), 0)
    grey, value = cv2.cvtColor(full, cv2.COLOR_RGB2GRAY), full.max(axis=2)
    dets, seen = [], set()
    for _, area, q, con in good:
        key = tuple(np.round(q).astype(int).ravel())
        if key in seen:
            continue
        seen.add(key)
        for px in REFINE_PX:
            for img in (grey, value):
                d = from_corners(refine_corners(img, q, max(3.0, px / f), 1 if con > 0 else -1), rgb.shape)
                if d is not None and d.reprojection <= MAX_REPROJECTION and d.tilt_deg <= MAX_TILT_DEG:
                    dets.append((d, area))
    if not dets:
        return from_corners(max(good, key=lambda a: (a[1], a[0]))[2], rgb.shape)
    Q = np.array([d.corners_px for d, _ in dets])
    diag = np.linalg.norm(Q[:, 2] - Q[:, 0], axis=1)
    away = np.linalg.norm(Q[:, None] - Q[None], axis=3).max(axis=2) / np.minimum(diag[:, None], diag[None])
    votes = (away <= AGREE).sum(axis=1)
    top = np.flatnonzero(votes == votes.max())
    k = min(top, key=lambda i: (-dets[i][1], dets[i][0].reprojection))
    mid = from_corners(np.median(Q[away[k] <= AGREE], axis=0), rgb.shape)  # the middle of the outlines that agree
    return mid if mid is not None and mid.reprojection <= MAX_REPROJECTION else dets[k][0]


FAR_MAX_REPROJECTION = 0.05  # a card of a few dozen pixels fits less exactly; its look is checked too (D67)


def find_card_near(rgb: np.ndarray, box: tuple[float, float, float, float]) -> np.ndarray | None:
    """The card's exact corners in a small window around `box` (x0, y0, x1, y1, full photo pixels), where the far
    element photo's other edges do not crowd the search (D67). The same two searches as detect_card; the candidate
    closest to the box in place and size wins. None: no card-shaped outline there."""
    rgb = np.ascontiguousarray(rgb[..., :3], dtype=np.uint8)
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    wx0, wy0 = int(max(0, x0 - bw)), int(max(0, y0 - bh))
    wx1, wy1 = int(min(w, x1 + bw)), int(min(h, y1 + bh))
    part = rgb[wy0:wy1, wx0:wx1]
    f = min(1.0, DETECT_LONG_SIDE / max(part.shape[:2]))
    small = cv2.resize(part, (round(part.shape[1] * f), round(part.shape[0] * f)), interpolation=cv2.INTER_AREA) \
        if f < 1 else np.ascontiguousarray(part)
    if min(small.shape[:2]) < 20:
        return None
    edges = _edge_map(small)
    grey = cv2.GaussianBlur(cv2.cvtColor(small, cv2.COLOR_RGB2GRAY), (5, 5), 0).astype(float)
    centre = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    size = math.hypot(bw, bh)
    best = None
    for q in list(_quads(small)) + [q for _, q in _line_quads(small)]:
        full = q / f + (wx0, wy0)
        diag = float(np.linalg.norm(full[2] - full[0]) + np.linalg.norm(full[3] - full[1])) / 2
        off = float(np.linalg.norm(full.mean(axis=0) - centre))
        if not 0.7 * size <= diag <= 1.4 * size or off > 0.3 * size:
            continue
        short = min(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[1]))
        if _side_contrast(grey, q, float(np.clip(0.05 * short, 1.5, 4.0))) < MIN_SIDE_CONTRAST:
            continue  # stay outside print near the card's edge (a stripe), then the card must stand out (D56)
        if _edge_score(edges, q) < MIN_EDGE_SCORE:
            continue
        pose = card_pose(full, rgb.shape)
        if not pose or pose[0] > FAR_MAX_REPROJECTION or pose[1] > MAX_TILT_DEG:
            continue
        score = off / size + abs(diag - size) / size
        if best is None or score < best[0]:
            best = (score, full)
    if best is None:
        return None
    grey_full = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    side = float(np.linalg.norm(best[1][1] - best[1][0]))
    return order_corners(refine_corners(grey_full, best[1], max(2.0, 0.05 * side)))


SAM_WORDS = ("black card", "credit card", "bank card")  # D266: what SAM 3.1 is asked for when the outline search fails
SAM_MIN_SCORE = 0.5
SAM_FIT = 0.035  # corner error / card diagonal: SAM's outline is a pixel or two looser than the edge search


def quad_of(mask: np.ndarray) -> np.ndarray | None:
    """The four corners of a card's mask: a line along the middle of each side (the card's corners are round)."""
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return None
    c = max(cs, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    if cv2.contourArea(hull) < 100 or cv2.contourArea(c) < 0.9 * cv2.contourArea(hull):
        return None
    box = order_corners(cv2.boxPoints(cv2.minAreaRect(hull)))
    if cv2.contourArea(hull) < 0.85 * cv2.contourArea(box.astype(np.float32)):
        return None
    pts, lines = c.reshape(-1, 2).astype(float), []
    for i in range(4):
        a, b = box[i], box[(i + 1) % 4]
        size = np.linalg.norm(b - a)
        u = (b - a) / max(size, 1e-9)
        along, across = (pts - a) @ u, np.abs((pts - a) @ np.array([-u[1], u[0]]))
        near = pts[(along > 0.15 * size) & (along < 0.85 * size) & (across < 0.15 * size)]
        if len(near) < 5:
            return None
        vx, vy, x0, y0 = cv2.fitLine(near.astype(np.float32), cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x0, y0], float), np.array([vx, vy], float)))
    out = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        A = np.array([d1, -d2]).T
        if abs(np.linalg.det(A)) < 1e-6:
            return None
        out.append(p1 + np.linalg.solve(A, p2 - p1)[0] * d1)
    return np.array(out)


def _sam_card(segment, rgb: np.ndarray) -> np.ndarray | None:
    best = None
    for word, m, s in segment(rgb):
        if word in SAM_WORDS and s >= SAM_MIN_SCORE and (best is None or s > best[0]) and m.mean() < 0.8:
            q = quad_of(m)
            if q is not None:
                best = (s, q)
    return None if best is None else best[1]


def detect_card_sam(rgb: np.ndarray, segment=None) -> CardDetection | None:
    """D266: the card from SAM 3.1's outline, where a side of the card has no clear edge (black on dark paint). Looked
    for twice: on the whole photo, then close up around it. Accepted only when the outline fits a card's shape."""
    if segment is None:
        try:
            from element.parts import sam_segmenter, shared_predictor
            p = shared_predictor()
            if p is None:
                return None
            segment = sam_segmenter(p, list(SAM_WORDS))
        except Exception:  # noqa: BLE001  never stops the answer
            return None
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = 0, 0, w, h
    found = None
    for _ in range(2):
        part = np.ascontiguousarray(rgb[y0:y1, x0:x1], dtype=np.uint8)
        f = min(1.0, 1024 / max(part.shape[:2]))
        small = cv2.resize(part, (round(part.shape[1] * f), round(part.shape[0] * f)), interpolation=cv2.INTER_AREA)
        q = _sam_card(segment, small)
        if q is None:
            break
        found = (q + 0.5) / f + (x0, y0)
        c, half = found.mean(axis=0), 0.9 * float(np.linalg.norm(found[2] - found[0]))
        x0, y0 = int(max(0, c[0] - half)), int(max(0, c[1] - half))
        x1, y1 = int(min(w, c[0] + half)), int(min(h, c[1] + half))
    if found is None:
        return None
    det = from_corners(found, rgb.shape)
    return det if det is not None and det.reprojection <= SAM_FIT and det.tilt_deg <= MAX_TILT_DEG else None


def find_card(rgb: np.ndarray) -> CardDetection | None:
    """The card by its edges; where that finds none, or one too tilted to measure, by SAM's outline (D266)."""
    det = detect_card(rgb)
    if det is not None and det.status != "retake":
        return det
    other = detect_card_sam(rgb)
    if other is None:
        return det
    return other if det is None or other.tilt_deg < det.tilt_deg else det
