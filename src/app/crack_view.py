"""The crack, to explore (D83): zoom in and out, drag the photo, click the narrowest or widest point and a loupe opens
with the width measured there; drag the loupe along the crack and the width follows. The numbers live in the picture.

The width at every point comes from the measurement's profile (D81). Only millimetres are shown (D116): measured with
a bank card, or estimated (≈, with its error) from a door in photo 2. Without either, no width number is shown, only
the colours relative to the crack; pixels stay inside the app. The narrowest point leaves out the crack's two ends,
where every crack thins to nothing; it is shown only, the level uses the widest point (src/triage/matrix.py).
D118: layers to switch on and off, colours by width (stretched over this crack's own widths, with a legend) or by
angle, and one crack at a time when it is clicked. D117: every segment of every branch has its own angle, read
against the room's vertical in photo 2 when the two photos are linked (from horizontal on a beam or slab).
D119: the sender can remove a false crack and draw a missed crack or spalling; the corrections go to the app.
Plain HTML and JavaScript, no library and nothing downloaded. Spec: spec/features/crack_view.md."""

import base64
import io
import json

import numpy as np
from PIL import Image

from measure.crack import WIDTH_UNCERTAINTY_PX

PHOTO_SIDE = 2000  # px, long side of the photo sent to the viewer (zoom needs more than the wall's 1400)
MAX_LINE = 400  # points of the main crack line (ordered), for the width profile
MAX_NET = 700  # points of the whole crack (all branches), for the width under the loupe
MAX_PATHS = 1500  # points of every branch of every crack together, for drawing them all (D88)
END_SHARE = 0.08  # the narrowest point is looked for away from the ends: this share of the length at each end
SEGMENT_SHARE = 0.035  # D117: a segment of a branch is this share of the photo's long side (at least MIN_SEGMENT_PX)
MIN_SEGMENT_PX = 20
HORIZONTAL_ELEMENTS = ("beam", "slab")  # D117: their angles are read from horizontal


def _pick(n: int, most: int) -> np.ndarray:
    return np.arange(n) if n <= most else np.linspace(0, n - 1, most).round().astype(int)


def _source(result):
    """(crack measurement, unit, factor from its width numbers to the unit, scale estimate or None).
    "mm" with a bank card that measured the width; "mm" estimated from a door in photo 2 (D116); otherwise "none":
    the numbers stay in the photo's pixels for the colours, and no width is shown (D116)."""
    c = result.crack
    if result.measured:
        return c, "mm", 1.0, None
    m, k = None, 1.0
    if c is not None and c.found and c.profile_px is not None and c.mm_per_px:
        m, k = c, 1.0 / c.mm_per_px  # a card, but the width is not trusted: its pixels
    else:
        pc = getattr(result, "pixel_crack", None)
        if pc is not None and pc.found and pc.profile_px is not None:
            m = pc  # no card: measured in the photo's pixels (core.pixel_line)
    if m is None:
        return None, None, 1.0, None
    est = getattr(result, "scale_estimate", None) or None
    if est and est.get("mm_per_px") and est.get("crack") and m is getattr(result, "pixel_crack", None):  # D126
        return m, "mm", k * float(est["mm_per_px"]), est
    return m, "none", k, None


def reference(result):
    """D117: how segment angles are read. (map photo-1 pixels to the reference photo, its 'down' unit vector, read
    from horizontal, where it comes from). Linked photos with the room's vertical found: photo 2; else the photo."""
    from_horizontal = False
    t = getattr(result, "triage", None) or {}
    el = t.get("element")
    if el is None and getattr(result, "element", None) is not None:
        try:
            from element.predict import matrix_element
            el = matrix_element(result.element)
        except Exception:  # noqa: BLE001
            el = None
    if el in HORIZONTAL_ELEMENTS or (getattr(result, "parts", None) or {}).get("on") == "slab":
        from_horizontal = True
    lm, down = getattr(result, "link_map", None), getattr(result, "link_down", None)
    if lm is not None and down is not None:
        from element.locate import Location
        loc = Location(True, "unknown", "")
        loc.link_map = lm
        k = float(getattr(result, "link_k", 1.0) or 1.0)
        return (lambda pts: loc.carry(np.asarray(pts, float) * k)), np.asarray(down, float), from_horizontal, \
            "photo 2: the room's vertical lines"
    return (lambda pts: np.asarray(pts, float)), np.array([0.0, 1.0]), from_horizontal, \
        "the photo itself (phone held upright): send photo 2 for the room's vertical"


def _angle(pts: np.ndarray, to_ref, down: np.ndarray, from_horizontal: bool) -> float | None:
    """0 to 90°: the line through pts against the reference's vertical (or horizontal)."""
    if pts is None or len(pts) < 2:
        return None
    q = to_ref(pts)
    if q is None or len(q) < 2:
        return None
    q = np.asarray(q, float)
    c = q - q.mean(axis=0)
    d = np.linalg.eigh(c.T @ c)[1][:, -1] if len(q) >= 3 else q[-1] - q[0]
    nd = np.linalg.norm(d)
    if nd < 1e-9:
        return None
    a = float(np.degrees(np.arccos(min(1.0, abs(float((d / nd) @ down))))))
    return 90.0 - a if from_horizontal else a


def segments(path: np.ndarray, seg_px: float, to_ref, down, from_horizontal) -> list[list[float]]:
    """D117: a branch cut into pieces of about seg_px along it, each [i0, i1, angle] (indices into path)."""
    if len(path) < 2:
        return []
    along = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(1, int(round(along[-1] / seg_px)))
    cuts = np.searchsorted(along, np.linspace(0, along[-1], n + 1))
    out = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        b = max(b, a + 1)
        ang = _angle(path[a:b + 1], to_ref, down, from_horizontal)
        if ang is not None:
            out.append([int(a), int(min(b, len(path) - 1)), round(ang, 1)])
    return out


def defects_data(result, W: int, H: int) -> list:
    """The spalls and other marks to outline. D265: with a bank card, a spall has its size in mm, across and down."""
    an, card = getattr(result, "anomaly", None) or None, getattr(result, "card", None)
    to_mm = None
    if card is not None and getattr(card, "corners_px", None) is not None:  # D276: a tilted card still sizes a patch, "≈"
        from measure.card import CARD_MM
        from measure.reference import from_rectangle
        to_mm = from_rectangle(card.corners_px, CARD_MM, "bank card", long_first=card.long_first).to_mm
    out = []
    for f in (an["defects"] if an else []):
        d = {"kind": f["kind"], "label": f["label"], "c": f["centre"], "o": f["outline"]}
        if to_mm is not None and f["kind"] == "spalling":
            o = np.asarray(f["outline"], float) * (W, H)
            x0, y0, x1, y1 = *o.min(axis=0), *o.max(axis=0)
            m = to_mm(np.array([[x0, (y0 + y1) / 2], [x1, (y0 + y1) / 2], [(x0 + x1) / 2, y0], [(x0 + x1) / 2, y1]]))
            d["about"] = getattr(card, "status", None) == "retake"
            d["mm"] = [int(round(float(np.linalg.norm(m[1] - m[0])))), int(round(float(np.linalg.norm(m[3] - m[2]))))]
        out.append(d)
    return out


def marks_only(result, size: tuple[int, int] | None = None) -> dict | None:
    """D265: no crack line to measure, but spalling or steel on the photo: they are still drawn and named. None when
    there is nothing to show."""
    photo = getattr(result, "photo", None)
    W, H = size or (photo.size if photo is not None else (None, None))
    if not W:
        return None
    defects = defects_data(result, W, H)
    if not defects:
        return None
    steel = getattr(result, "exposed_steel", None) or {}
    return {"unit": "none", "line": [], "net": [], "cracks": [], "defects": defects, "kin": None, "shape": None,
            "steel": bool(steel.get("seen")), "steelw": False, "spall": any(d["kind"] == "spalling" for d in defects),
            "causes": [x["kind"] for x in steel.get("causes") or []], "aspect": round(H / W, 5)}


def view_data(result, size: tuple[int, int] | None = None) -> dict | None:
    """The crack for the viewer, in the photo's own coordinates divided by its size (0 to 1). None: nothing to draw."""
    c, unit, k, est = _source(result)
    if c is None or c.profile_px is None or len(c.profile_px) < 3:
        return marks_only(result, size)
    photo = getattr(result, "photo", None)
    W, H = size or (photo.size if photo is not None else (None, None))
    if not W:
        return None
    n = lambda xy: [round(float(xy[0]) / W, 5), round(float(xy[1]) / H, 5)]  # noqa: E731
    prof = np.asarray(c.profile_px, float)
    wid = np.asarray(c.profile_mm, float) * k
    # D233: the width the level uses holds along the crack; a wider pixel is a pocket where paint or plaster fell
    # off its edge (outlined as spalling), so the viewer never shows a crack wider than the measured one
    w_max = float(c.width_max_mm) * k if getattr(c, "width_max_mm", None) else None
    if w_max is not None:
        wid = np.minimum(wid, w_max)
    edges = np.asarray(c.profile_edges_px, float) if c.profile_edges_px is not None else None
    from scipy.spatial import cKDTree
    more = getattr(c, "more_px", None)
    all_px, all_w = prof, wid
    if more is not None and len(more):  # D269: the colours run along the whole crack, also where a side is in shadow
        all_px = np.vstack([prof, np.asarray(more, float)])
        all_w = np.concatenate([wid, np.asarray(c.more_mm, float) * k])
    tree = cKDTree(all_px)
    near_px = max(6.0, 3 * float(c.px_across or 2))
    if unit == "mm" and est is None and c.mm_per_px:  # D269: at most 15 mm from a point where the width was read
        near_px = max(near_px, 15.0 / float(c.mm_per_px))
    # mm per photo pixel along the crack (lengths of branches); None without a scale
    len_k = (float(c.mm_per_px) if unit == "mm" and est is None and c.mm_per_px else
             float(est["mm_per_px"]) if est else None)

    path = np.asarray(c.main_path_px if c.main_path_px is not None else prof, float).reshape(-1, 2)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1)
    length_px = float(seg.sum()) if len(seg) else 0.0
    line = []
    for i in _pick(len(path), MAX_LINE):
        d, j = tree.query(path[i])
        line.append(n(path[i]) + [None if d > near_px else round(float(all_w[j]), 4)])

    def point(j: int) -> dict:
        out = {"x": n(prof[j])[0], "y": n(prof[j])[1], "w": round(float(wid[j]), 4)}
        if edges is not None:
            out["e"] = [n(edges[j][0]), n(edges[j][1])]
        return out

    net = []
    for j in _pick(len(prof), MAX_NET):
        p = point(j)
        net.append([p["x"], p["y"], p["w"]] + (sum(p["e"], []) if "e" in p else []))

    ref = reference(result)
    seg_px = max(MIN_SEGMENT_PX, SEGMENT_SHARE * max(W, H))
    parts = [p for p in (getattr(c, "cracks", None) or [c]) if p is not None]
    cracks = crack_paths(parts, tree, all_w, near_px, n, k if unit != "none" else None, len_k, seg_px, ref)

    wp = getattr(c, "widest_point_px", None)
    j_max = int(np.argmin(np.linalg.norm(prof - np.asarray(wp, float), axis=1))) if wp is not None else int(np.argmax(wid))
    keep = np.ones(len(prof), bool)
    for part in parts:  # away from both ends of every crack's main line (D88)
        pp = getattr(part, "main_path_px", None)
        if pp is None or len(pp) < 2:
            continue
        pp = np.asarray(pp, float).reshape(-1, 2)
        lp = float(np.linalg.norm(np.diff(pp, axis=0), axis=1).sum())
        away = max(END_SHARE * lp, 3 * float(c.px_across or 2))
        for end in (pp[0], pp[-1]):
            keep &= np.linalg.norm(prof - end, axis=1) > away
    keep &= wid > 0
    cand = np.flatnonzero(keep) if keep.any() else np.flatnonzero(wid > 0)
    j_min = int(cand[np.argmin(wid[cand])]) if len(cand) else int(np.argmin(wid))
    widest = point(j_max)
    if w_max is not None:
        widest["w"] = round(w_max, 4)
    if unit == "mm" and est is None and c.width_uncertainty_mm is not None:
        widest["u"] = round(float(c.width_uncertainty_mm), 3)
    elif est and est.get("crack"):
        widest["u"] = round(float(est["crack"]["uncertainty_mm"]), 3)

    card = getattr(result, "card", None)
    mm_per_px = (float(c.mm_per_px) if unit == "mm" and est is None and c.mm_per_px else
                 float(est["mm_per_px"]) if est else None)
    an = getattr(result, "anomaly", None) or None  # the autoencoder's layers (D89), shown only
    steel = getattr(result, "exposed_steel", None) or {}
    length = None
    if unit == "mm":
        length = round(float(c.length_main_mm) * k, 1) if c.length_main_mm is not None else \
            (round(length_px * len_k, 1) if len_k else None)
    sh = shape_data(c, path, unit)
    if sh is not None:  # D117: the main line's angle against the same reference as the segments
        a = _angle(path, *ref[:3])
        if a is not None:
            sh["angle"], sh["ref"], sh["from_horizontal"] = round(a, 1), ref[3], ref[2]
            sh["in_photo"] = ref[3].startswith("the photo")
    return {"unit": unit, "approx": est is not None, "line": line, "net": net, "cracks": cracks, "widest": widest,
            "narrowest": point(j_min), "median": round(float(np.median(wid)), 4), "length": length,
            "mm_per_x": None if mm_per_px is None else round(mm_per_px * W, 4),  # mm across the photo's width
            "scale": scale_data(unit, est, c),
            "camera": None if card is None else camera_angle(card),
            "shape": sh, "ref": {"source": ref[3], "from_horizontal": ref[2]},
            "defects": defects_data(result, W, H),
            "kin": kin_data(getattr(result, "kinematics", None), W, H, unit, mm_per_px if est else None),
            # D107: possible exposed steel: the traced lines may follow it, so no width is shown as the crack's
            "steel": bool(steel.get("seen")),
            # D264: their widths are off only when they may follow it, not when the measured cracks are away from it
            "steelw": bool(steel.get("seen")) and not getattr(result, "steel_apart", False),
            # D111: spalling on the close-up: the crack is traced and measured only outside it
            "spall": bool(getattr(result, "spalling_close", None)),
            "causes": [x["kind"] for x in steel.get("causes") or []],  # D115: roots, pipe, shown first
            # the error of every width: one pixel ([46] ch. 5.2), in the viewer's unit
            "unc": round(WIDTH_UNCERTAINTY_PX * mm_per_px, 4) if mm_per_px else 0,
            "growth": growth_data(getattr(result, "growth", None)),
            "surface_score": None,  # not shown: not calibrated for photos at the app's scale (D89)
            "heat": ("data:image/png;base64," + base64.b64encode(an["heat_png"]).decode()) if an and an.get("heat_png") else None,
            "area": area_png(result),  # the detected crack area, clean (replaces the old annotated picture)
            "aspect": round(H / W, 5)}


AREA_SIDE = 1400  # px, long side of the detected-area layer
AREA_RGB = (255, 77, 106)  # the area's red (the app's danger colour), see-through


def area_png(result, side: int = AREA_SIDE) -> str | None:
    """The crack model's detected area alone, as a soft see-through red layer the photo's shape (review 26 Nov 2026):
    no ruler, labels or gauge drawn on it. A data URI (PNG), or None without a decided area."""
    from PIL import ImageFilter
    d = getattr(result, "decision", None)
    m = None if d is None else getattr(d, "mask", None)
    photo = getattr(result, "photo", None)
    if m is None or photo is None or not np.asarray(m).any():
        return None
    k = side / max(photo.size)
    size = (max(1, round(photo.width * k)), max(1, round(photo.height * k)))
    a = Image.fromarray(np.asarray(m, bool).astype(np.uint8) * 255).resize(size, Image.BILINEAR)
    a = a.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: int(v * 0.62))  # soft edges, see-through
    rgba = Image.new("RGBA", size, AREA_RGB + (0,))
    rgba.putalpha(a)
    buf = io.BytesIO()
    rgba.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def scale_data(unit: str, est: dict | None, c) -> dict:
    """D116: where the millimetres come from, and how sure they are, for the viewer's scale chip."""
    if unit == "mm" and est is None:
        rel = None
        if getattr(c, "width_uncertainty_mm", None) and getattr(c, "width_max_mm", None):
            rel = round(float(c.width_uncertainty_mm) / max(float(c.width_max_mm), 1e-9), 3)
        return {"source": "card", "name": "bank card", "rel": rel, "measured": True}
    if est:
        return {"source": est.get("source"), "name": est.get("name"), "rel": est.get("rel"), "measured": False,
                "basis": est.get("basis")}
    return {"source": None, "name": None, "rel": None, "measured": False}


def growth_data(g: dict | None) -> dict | None:
    """D122: the measured growth per day between two dated photos with a card, for the illustration; None without."""
    if not g or g.get("grown") is not True or not g.get("days") or g["days"] < 1 or g.get("change_mm") is None:
        return None
    return {"per_day_mm": round(float(g["change_mm"]) / float(g["days"]), 4), "days": round(float(g["days"]), 1),
            "now_mm": g.get("width_now_mm")}


def crack_paths(parts, tree, wid, near_px: float, n, k: float | None, len_k: float | None = None,
                seg_px: float = 40.0, ref=None) -> list[dict]:
    """Every independent crack (D88) with every branch as a line of [x, y, width or None], its length and its widest
    point, in the viewer's unit. Points are thinned evenly so all cracks together stay under MAX_PATHS.
    D117: each branch also has its segments [i0, i1, angle] (indices into its thinned line), its length, widest
    width and angle, and a number counted from the crack's centre outwards."""
    if ref is None:
        ref = (lambda pts: np.asarray(pts, float), np.array([0.0, 1.0]), False, "the photo")
    lines = []
    for ci, part in enumerate(parts):
        for b in (getattr(part, "branch_paths_px", None) or [getattr(part, "main_path_px", None)]):
            if b is not None and len(b) >= 2:
                lines.append((ci, np.asarray(b, float).reshape(-1, 2)))
    total = sum(len(b) for _, b in lines) or 1
    out = [{"paths": [], "branches": [], "length": None, "max": None} for _ in parts]
    for ci, b in lines:
        idx = _pick(len(b), max(2, int(round(MAX_PATHS * len(b) / total))))
        d, j = tree.query(b[idx])
        own = getattr(parts[ci], "width_max_mm", None)  # D292: never above this crack's own widest
        cap = float(own) * k if own is not None and k is not None else float("inf")
        pts = [n(b[i]) + [None if dd > near_px else round(min(float(wid[jj]), cap), 4)] for i, dd, jj in zip(idx, d, j)]
        out[ci]["paths"].append(pts)
        thin = b[idx]
        L = float(np.linalg.norm(np.diff(b, axis=0), axis=1).sum())
        ws = [p[2] for p in pts if p[2] is not None]
        out[ci]["branches"].append({"segs": segments(thin, seg_px, *ref[:3]),
                                    "length": None if len_k is None else round(L * len_k, 1),
                                    "max": None if (k is None or not ws) else round(max(ws), 4),
                                    "angle": None if (a := _angle(b, *ref[:3])) is None else round(a, 1),
                                    "mid": n(b[len(b) // 2]), "_pts": b})
    for ci, part in enumerate(parts):
        br = out[ci]["branches"]
        if br:  # D117: numbered from the crack's centre outwards
            centre = np.vstack([x["_pts"] for x in br]).mean(axis=0)
            order = sorted(range(len(br)), key=lambda i: float(np.min(np.linalg.norm(br[i]["_pts"] - centre, axis=1))))
            for rank, i in enumerate(order, 1):
                br[i]["n"] = rank
        for x in br:
            x.pop("_pts", None)
        if getattr(part, "length_main_mm", None) is not None and k is not None:
            out[ci]["length"] = round(float(part.length_main_mm) * k, 1)
        if getattr(part, "width_max_mm", None) is not None and k is not None:
            out[ci]["max"] = round(float(part.width_max_mm) * k, 4)
    return [c for c in out if c["paths"]]


MAX_STATIONS = 60  # arrows of all cracks together (more hide the crack)


def kin_data(kins, W: int, H: int, unit: str = "mm", mm_per_px: float | None = None) -> list | None:
    """Opening and sliding per crack (D99) for the viewer: its summary, and its stations as
    [x, y, opening dx, opening dy, sliding dx, sliding dy] (photo shares; the arrows in photo pixels), in crack order.
    D116: no pixels are shown; amounts in pixels become ≈ mm with a door's scale, else they are left out."""
    if not kins:
        return None
    total = sum(len(k.stations) for k in kins if k is not None) or 1
    out = []
    for k in kins:
        if k is None:
            out.append(None)
            continue
        st = k.stations
        keep = _pick(len(st), max(1, int(round(MAX_STATIONS * len(st) / total)))) if st else []
        rows = []
        for i in keep:
            x = st[i]
            nn, t, d = np.asarray(x.normal), np.asarray(x.tangent), np.asarray(x.vector_px, float)
            op, sl = float(d @ nn), (None if x.sliding is None else float(d @ t))
            rows.append([round(x.point_px[0] / W, 5), round(x.point_px[1] / H, 5), round(op * nn[0], 2), round(op * nn[1], 2),
                         None if sl is None else round(sl * t[0], 2), None if sl is None else round(sl * t[1], 2)])
        summary = k.to_dict()
        summary.pop("method", None)  # D123: no names in the app
        if summary.get("unit") == "px":
            for f in ("opening_median", "opening_max", "sliding_median", "sliding_max"):
                v = summary.get(f)
                summary[f] = None if v is None or not mm_per_px else round(v * mm_per_px, 3)
            summary["unit"] = "mm" if mm_per_px else "none"
            summary["approx"] = bool(mm_per_px)
        out.append({**summary, "st": rows})
    return out if any(o is not None for o in out) else None


def shape_data(c, path: np.ndarray, unit: str) -> dict | None:
    """The crack's shape as the type rules read it (src/triage/pattern_rules.py), for the viewer's second row.
    The angle is to the photo's up-down direction (the phone held upright) unless view_data reads it against photo 2
    (D117). `lean` only tilts the little icon: +1 the top leans right, -1 left, from the main line's two ends."""
    a = getattr(c, "angle_to_vertical_deg", None)
    if a is None:
        return None
    top, bottom = (path[0], path[-1]) if path[0][1] <= path[-1][1] else (path[-1], path[0])
    r = lambda v, k=2: None if v is None else round(float(v), k)  # noqa: E731
    return {"angle": r(a, 1), "lean": 1 if top[0] >= bottom[0] else -1, "in_photo": unit != "mm",
            "straightness": r(getattr(c, "straightness", None)), "coherence": r(getattr(c, "coherence", None)),
            "loops": int(getattr(c, "n_loops", 0) or 0), "branches": r(getattr(c, "branch_ratio", None), 1)}


def camera_angle(card) -> dict:
    """The camera's angle to the wall, from the card's pose (measure/card.py): 90° is straight on. The card gives the
    tilt between the camera's axis and the wall's normal; the angle to the wall is 90° minus it."""
    return {"to_wall": round(90.0 - float(card.tilt_deg), 1), "left_right": round(abs(float(card.tilt_left_right_deg)), 1),
            "up_down": round(abs(float(card.tilt_up_down_deg)), 1), "status": card.status}


def photo_jpeg(img: Image.Image, side: int = PHOTO_SIDE) -> bytes:
    im = img.convert("RGB")
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=86)
    return buf.getvalue()


def mask_image(overlay: Image.Image) -> Image.Image:
    """The model's answer picture without its text band (the photo with the crack in red)."""
    h = overlay.info.get("photo_height")
    return overlay.crop((0, 0, overlay.width, h)) if h else overlay


PAGE = r"""<!doctype html><html><head><meta charset="utf-8"><style>
:root { --fg:#eef1f5; --muted:#8b95a3; --acc:#22d3ee; --glass:rgba(12,14,18,.86); --line:rgba(255,255,255,.12); --red:#ef4444; }
* { box-sizing:border-box; }
html,body { margin:0; height:100%; background:#050607; font:13px/1.35 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; color:var(--fg); -webkit-font-smoothing:antialiased; }
.mono { font-variant-numeric: tabular-nums; }
#v { position:relative; height:100%; border-radius:18px; overflow:hidden; background:#050607; border:1px solid var(--line);
     user-select:none; -webkit-user-select:none; touch-action:none; outline:none; }
#v:focus-visible { border-color:var(--acc); }
#stage { position:absolute; inset:0; cursor:grab; overflow:hidden; }
#stage.drag { cursor:grabbing; } #stage.draw { cursor:crosshair; }
#layer { position:absolute; left:0; top:0; transform-origin:0 0; will-change:transform; }
#layer img { position:absolute; left:0; top:0; width:100%; height:100%; display:block; pointer-events:none; }
#mask, #heat { opacity:0; transition:opacity .2s; }
.df, .bn { position:absolute; transform:translate(-50%,-50%); pointer-events:none; white-space:nowrap; padding:3px 8px; border-radius:999px;
      background:var(--glass); border:1px dashed currentColor; font-size:11.5px; font-weight:600; }
.df.add { transform:translate(0,-50%); }  /* D229: beside the drawn spall, not on it */
.bn { border-style:solid; padding:1px 6px; font-size:11px; color:#fff; border-color:rgba(255,255,255,.5); }
#dtags.off, #btags.off { display:none; }
#lines { position:absolute; left:0; top:0; width:100%; height:100%; overflow:visible; pointer-events:none; transition:opacity .2s; }
.mk { position:absolute; transform:translate(-50%,-50%); pointer-events:auto; cursor:pointer; }
.mk .ring { width:30px; height:30px; border-radius:50%; border:2px solid currentColor; box-shadow:0 0 0 3px rgba(0,0,0,.35), 0 0 18px currentColor;
            animation:pulse 2.2s ease-in-out infinite; }
.mk .tag { position:absolute; left:22px; top:-12px; white-space:nowrap; padding:3px 8px; border-radius:999px; background:var(--glass);
           border:1px solid currentColor; font-weight:600; font-size:12px; }
.mk .tag b { color:#fff; font-weight:700; }
.mk.max .tag { top:-36px; } .mk.min .tag { top:14px; }
.mk.left .tag { left:auto; right:22px; }
#marks.lensopen .mk { opacity:.25; } #marks.lensopen .tag { display:none; }
@keyframes pulse { 50% { box-shadow:0 0 0 3px rgba(0,0,0,.35), 0 0 4px currentColor; } }
#hov { position:absolute; width:10px; height:10px; margin:-5px 0 0 -5px; border-radius:50%; background:#fff; box-shadow:0 0 0 2px var(--acc), 0 0 14px var(--acc); display:none; pointer-events:none; }
#lens { position:absolute; display:none; pointer-events:auto; cursor:move; }
#lens .glass { position:absolute; border-radius:50%; overflow:hidden; border:2px solid var(--acc); background-color:#000; background-repeat:no-repeat;
               box-shadow:0 0 0 1px rgba(0,0,0,.6), 0 20px 50px rgba(0,0,0,.6), 0 0 30px rgba(34,211,238,.35); }
#lens svg { position:absolute; left:0; top:0; overflow:visible; pointer-events:none; }
#lens .read { position:absolute; left:50%; transform:translateX(-50%); white-space:nowrap; text-align:center; padding:6px 12px; border-radius:12px;
              background:var(--glass); border:1px solid var(--line); pointer-events:none; }
#lens .read .big { font-size:20px; font-weight:700; letter-spacing:-.01em; }
#lens .read .small { font-size:11px; color:var(--muted); }
#lens .x { position:absolute; width:26px; height:26px; border-radius:50%; border:1px solid var(--line); background:var(--glass); color:var(--fg);
           display:flex; align-items:center; justify-content:center; cursor:pointer; font-size:13px; }
.hud { position:absolute; display:flex; gap:6px; flex-wrap:wrap; pointer-events:none; }
.hud > * { pointer-events:auto; }
.chip { display:inline-flex; align-items:baseline; gap:6px; padding:6px 11px; border-radius:999px; background:var(--glass); border:1px solid var(--line);
        white-space:nowrap; color:var(--fg); }
.chip .k { font:600 10px/1 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
.chip .val { font-weight:700; font-size:14px; font-variant-numeric:tabular-nums; }
button.chip { cursor:pointer; font:inherit; transition:border-color .15s, background .15s, transform .1s; }
button.chip:hover { border-color:currentColor; }
button.chip:active { transform:scale(.96); }
button.chip.on { border-color:var(--acc); color:var(--acc); }
button.chip:disabled { opacity:.4; cursor:default; }
.hud .row { flex-basis:100%; height:0; }
.chip.sm { padding:4px 9px; } .chip.sm .val { font-size:12.5px; }
.btn { width:34px; height:34px; border-radius:50%; padding:0; justify-content:center; align-items:center; font-size:16px; font-weight:600; }
#alert { position:absolute; left:12px; right:12px; top:12px; display:none; gap:8px; align-items:center; flex-wrap:wrap; padding:9px 14px; border-radius:14px;
         background:rgba(127,29,29,.92); border:1px solid #f87171; font-weight:700; font-size:14px; pointer-events:auto; }
#alert .sub { font-weight:500; font-size:12px; color:#fecaca; }
#alert.cause { background:rgba(67,20,7,.9); border-color:#fb923c; }
#tl { left:12px; top:12px; right:56px; }
#tr { right:12px; top:12px; flex-direction:column; align-items:flex-end; }
#panel { position:absolute; right:56px; top:12px; width:270px; max-height:calc(100% - 110px); overflow:auto; display:none; padding:12px 14px; border-radius:16px;
         background:var(--glass); border:1px solid var(--line); pointer-events:auto; }
#panel h4 { margin:10px 0 6px; font:600 10px/1 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); }
#panel h4:first-child { margin-top:0; }
#panel label { display:flex; align-items:center; gap:10px; padding:7px 0; cursor:pointer; border-bottom:1px solid rgba(255,255,255,.06); }
#panel label:last-of-type { border-bottom:none; }
#panel label .t { flex:1; min-width:0; font-size:13.5px; font-weight:600; line-height:1.25; }
#panel label .t small { display:block; font-weight:400; font-size:11.5px; color:var(--muted); margin-top:2px; }
#panel input[type=checkbox] { -webkit-appearance:none; appearance:none; flex:0 0 36px; width:36px; height:21px; margin:0; border-radius:999px;
  background:rgba(255,255,255,.16); position:relative; cursor:pointer; transition:background .2s; order:2; }
#panel input[type=checkbox]::after { content:""; position:absolute; left:3px; top:3px; width:15px; height:15px; border-radius:50%; background:#fff;
  box-shadow:0 1px 3px rgba(0,0,0,.4); transition:transform .2s; }
#panel input[type=checkbox]:checked { background:var(--acc); }
#panel input[type=checkbox]:checked::after { transform:translateX(15px); }
#panel input[type=checkbox]:focus-visible { outline:2px solid var(--acc); outline-offset:2px; }
#panel .info { display:flex; gap:9px; align-items:flex-start; margin:8px 0 2px; padding:9px 11px; border-radius:12px;
  background:rgba(34,211,238,.08); border:1px solid rgba(34,211,238,.22); font-size:12px; line-height:1.4; color:var(--fg); }
#panel .info svg { flex:0 0 16px; margin-top:1px; color:var(--acc); }
#panel .info b { display:block; font-size:12.5px; margin-bottom:1px; }
#panel .dot { width:10px; height:10px; border-radius:50%; display:inline-block; }
#panel .seg { display:flex; gap:4px; } #panel .seg button { flex:1; }
#panel .note { color:var(--muted); font-size:11px; margin:4px 0 0; }
#legend { position:absolute; left:12px; bottom:86px; padding:7px 11px; border-radius:12px; background:var(--glass); border:1px solid var(--line); pointer-events:auto; width:220px; max-width:calc(100% - 24px); cursor:help; }
#legend .bar { height:10px; border-radius:5px; margin:6px 0 4px; }
#legend .ticks { display:flex; justify-content:space-between; font-size:11px; font-variant-numeric:tabular-nums; }
#legend .cap { font:600 10px/1.2 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
#legend .sub { display:none; font-size:10.5px; color:var(--muted); margin-top:3px; } #legend:hover .sub { display:block; }
#editbar { position:absolute; left:50%; bottom:86px; transform:translateX(-50%); display:none; gap:6px; flex-wrap:wrap; justify-content:center; pointer-events:auto; max-width:calc(100% - 24px); }
#bot { left:12px; right:12px; bottom:12px; align-items:flex-end; justify-content:space-between; flex-wrap:nowrap; }
#spark { flex:1 1 auto; min-width:0; min-height:64px; touch-action:none; padding:8px 12px 6px; border-radius:14px; background:var(--glass); border:1px solid var(--line);
         cursor:crosshair; position:relative; }
#spark svg { width:100%; height:38px; display:block; overflow:visible; }
#spark .lanes { position:relative; height:20px; margin-top:4px; }
#spark .lane { position:absolute; top:0; height:20px; min-width:18px; padding:0; border:0; border-radius:6px; background:transparent; font:700 11px/20px -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; cursor:pointer; }
#spark .lane:hover, #spark .lane.on { background:rgba(255,255,255,.1); }
#spall { border:1px solid var(--line); border-radius:999px; background:transparent; color:var(--fg); font:600 10px/1 inherit; padding:3px 8px; cursor:pointer; }
#spark .cap { display:flex; justify-content:space-between; gap:10px; white-space:nowrap; overflow:hidden; font:600 10px/1.2 -apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif; letter-spacing:.08em; text-transform:uppercase; color:var(--muted); }
#spark .cap > :first-child { min-width:0; overflow:hidden; text-overflow:ellipsis; }
#scale { display:flex; flex-direction:column; align-items:flex-end; gap:6px; flex:0 0 auto; }
#bar { height:6px; border:2px solid #fff; border-top:none; box-shadow:0 1px 3px rgba(0,0,0,.8); }
#hint { position:absolute; left:50%; top:50%; transform:translate(-50%,-50%); padding:10px 16px; border-radius:999px; background:var(--glass);
        border:1px solid var(--line); pointer-events:none; transition:opacity .6s; color:var(--muted); white-space:nowrap; }
.max { color:#ff4d6a; } .min { color:var(--acc); }
@media (prefers-reduced-motion: reduce) { * { animation:none !important; transition:none !important; } }
@media (max-width:560px) { #spark svg { height:30px; } .chip { padding:5px 9px; } .chip .val { font-size:12.5px; } .opt { display:none; } .btn { width:30px; height:30px; }
  #panel { left:12px; right:50px; width:auto; } #legend { bottom:78px; min-width:0; } }
/* D132: every control outside the photo, so nothing hides it: chips on top, tools on the right, legend and width below */
#v { display:grid; grid-template-columns:minmax(0,1fr) auto; grid-template-rows:auto minmax(0,1fr) auto; }
#top { grid-column:1 / 3; grid-row:1; display:flex; flex-direction:column; gap:8px; padding:12px 12px 8px; border-bottom:1px solid var(--line); }
#mid { grid-column:1; grid-row:2; position:relative; min-height:0; overflow:hidden; }
#tr { grid-column:2; grid-row:2; position:static; padding:12px 10px; border-left:1px solid var(--line); }
#foot { grid-column:1 / 3; grid-row:3; display:flex; flex-wrap:wrap; gap:8px; align-items:flex-end; padding:8px 12px 12px; border-top:1px solid var(--line); }
#alert, #tl, #legend, #editbar, #bot { position:static !important; transform:none !important; max-width:none; }
#tl { top:auto !important; }
#legend { flex:0 0 auto; }
#editbar { flex-basis:100%; justify-content:flex-start; }
#bot { flex:1 1 360px; min-width:0; }
#panel { right:12px; top:12px; max-height:calc(100% - 24px); }
@media (max-width:560px) { #panel { left:12px; right:12px; } #tr { padding:8px 6px; } }
/* D285: the width graph is a slider: taller, its handle always there; on the phone too */
#spark { cursor:ew-resize; } #spark .track { position:relative; margin-top:8px; } #spark svg { height:64px; }
#spark .cap { text-transform:none; letter-spacing:0; font-size:14px; line-height:1.3; color:var(--fg); align-items:center; }
#spark .cap .ic { width:18px; height:18px; vertical-align:-4px; margin-right:7px; color:var(--acc); display:inline-block; }
#spark .cap small { font-size:12px; font-weight:400; color:var(--muted); } #spv { font-size:17px; font-weight:700; font-variant-numeric:tabular-nums; }
#knob { position:absolute; top:-5px; bottom:-5px; width:3px; margin-left:-1.5px; border-radius:2px; background:#fff; box-shadow:0 0 0 1.5px rgba(0,0,0,.55); pointer-events:none; }
#knob i { position:absolute; left:50%; top:50%; width:30px; height:30px; margin:-15px 0 0 -15px; border-radius:50%; background:#fff; color:#0b0d10; display:flex; align-items:center; justify-content:center; box-shadow:0 0 0 3px var(--acc), 0 2px 10px rgba(0,0,0,.6); }
#knob i svg { width:20px; height:20px; } #spark:hover #knob i { transform:scale(1.12); }
#knob.hello i { animation:nudge .9s ease-in-out 2 .8s; } @keyframes nudge { 25% { transform:translateX(-9px); } 75% { transform:translateX(9px); } }
#spark .lanes { height:auto; margin-top:10px; display:flex; gap:7px; overflow-x:auto; scrollbar-width:thin; padding:1px; }
#spark .lane { position:static; flex:0 0 auto; display:inline-flex; align-items:center; gap:5px; height:36px; min-width:50px; padding:0 11px 0 8px; border:1.5px solid var(--muted); border-bottom:4px solid var(--k, var(--muted)); border-radius:9px; background:rgba(139,149,163,.12); color:var(--fg); font-size:16px; line-height:1; white-space:nowrap; }
#spark .lane svg { width:20px; height:20px; color:var(--acc); } #spark .lane:hover { border-color:var(--acc); background:rgba(34,211,238,.14); } #spark .lane:active { transform:scale(.96); }
#spark .under { display:flex; flex-wrap:wrap; align-items:center; gap:8px 14px; margin-top:10px; } #spark .lanes { margin:0; min-width:0; flex:0 1 auto; } #spark .marksat { display:flex; gap:7px; margin-left:auto; }
#spark .at { border-bottom-width:1.5px; gap:7px; font-weight:500; font-size:15px; } #spark .at b { font-weight:700; } #spark .at i { width:18px; height:18px; border-radius:50%; border:3.5px solid; box-sizing:border-box; } #spark .at.max, #spark .at.min { color:var(--fg); }
#spark .at.max i, .mk.max .ring { border-color:#fde047 !important; } #spark .at.min i, .mk.min .ring { border-color:#a78bfa !important; } .light #spark .at.max i { border-color:#d9a400 !important; } .light #spark .at.min i { border-color:#7c3aed !important; }
.mk .ring { border-width:3px; box-shadow:0 0 0 2px rgba(0,0,0,.65), inset 0 0 0 1.5px rgba(0,0,0,.5) !important; animation:none; } .mk:hover .ring { transform:scale(1.15); }
#spark .lane.on { border-color:var(--acc); background:var(--acc); color:var(--on, #04161a); } #spark .lane.on svg { color:var(--on, #04161a); } #spark .lane:focus-visible { outline:2px solid var(--acc); outline-offset:1px; }
.btn svg { width:18px; height:18px; } .btn span { display:none; } #tedit { display:contents; }
/* D285: the expert's page: information is plain text; a tool is an icon with a word, in a bar beside the photo */
.eng { --bar:#14171c; --btn:#191d23; --hov:#272e37; --on:#04161a; --edge:rgba(255,255,255,.28); --tint:rgba(34,211,238,.16); --shade:rgba(0,0,0,.5); color:var(--fg); }
.eng.light { --fg:#111213; --muted:#59636e; --acc:#0a7f8e; --glass:rgba(255,255,255,.95); --line:rgba(17,18,19,.14); --bar:#fff; --btn:#fff; --hov:#e8eef0; --on:#fff; --edge:rgba(17,18,19,.3); --tint:rgba(10,127,142,.12); --shade:rgba(17,18,19,.16); }
.eng { font-size:15px; grid-template-columns:auto minmax(0,1fr) auto !important; grid-template-rows:auto auto minmax(0,1fr) auto !important; }
.eng #top, .eng #foot { grid-column:1 / 4; } .eng #editbar { grid-column:1 / 4; grid-row:2; } .eng #mid { grid-column:2; grid-row:3; } .eng #foot { grid-row:4; }
.eng #top { padding:14px 18px 12px; } .eng #tl { gap:8px 26px; align-items:center; }
.eng div.chip { border:0; background:none; padding:0 4px; } .eng #scale { position:absolute; right:18px; bottom:14px; flex-direction:row; gap:20px; } .eng #top { position:relative; } .eng #tl { padding-right:230px; }
.eng #spark .under { flex-wrap:nowrap; } .eng #spark .lane { min-width:46px; padding:0 8px 0 6px; } .eng #spark .lanes { gap:5px; } .eng #spark .marksat { flex:none; }
.eng span.chip { flex-direction:column; align-items:flex-start; gap:3px; padding:0; border:0 !important; background:none; border-radius:0; cursor:default; }
.eng .chip .k, .eng span.chip .k { font:500 13px/1.2 inherit; font-family:inherit; letter-spacing:0; text-transform:none; color:var(--muted) !important; } .eng .chip .val { font-size:17px; line-height:1.2; }
.eng button.chip { border-radius:10px; align-items:center; font-size:15px; font-weight:600; padding:8px 13px; gap:8px; border-color:var(--edge); background:var(--btn); color:var(--fg); }
.eng button.chip .val { font-size:15px; } .eng button.chip svg { width:20px; height:20px; flex:none; color:var(--acc); } .eng button.chip:hover { border-color:var(--acc); background:var(--hov); }
.eng button.chip.on { border-color:var(--acc); color:var(--fg); background:var(--tint); } .eng button.chip:focus-visible, .eng .tool:focus-visible { outline:2px solid var(--acc); outline-offset:2px; }
.eng #tedit, .eng #tr { display:flex; flex-direction:column; flex-wrap:nowrap; gap:4px; align-self:start; max-height:calc(100% - 24px); overflow:auto; scrollbar-width:none; margin:12px; padding:6px; border:1px solid var(--edge) !important;
  border-radius:14px; background:var(--bar); box-shadow:0 10px 30px var(--shade); grid-row:3; }
.eng #tedit { grid-column:1; margin-right:0; } .eng #tr { grid-column:3; margin-left:0; align-items:stretch; }
.tool, .eng #tr .btn { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:4px; width:74px; height:auto; min-height:54px; padding:6px 2px; border:1px solid transparent; border-radius:10px;
  background:transparent; color:var(--fg); font:600 12.5px/1.15 -apple-system,BlinkMacSystemFont,"SF Pro Display","Segoe UI","Noto Sans",Helvetica,Arial,sans-serif; cursor:pointer; transition:background .15s; }
.tool svg, .eng #tr .btn svg { width:24px; height:24px; color:var(--fg); } .eng #tr .btn span { display:block; }
.tool:hover, .eng #tr .btn:hover { background:var(--hov); border-color:transparent; } .tool:disabled { opacity:.35; cursor:default; background:none; }
.tool.on, .eng #tr .btn.on { background:var(--acc) !important; color:var(--on); } .tool.on svg, .eng #tr .btn.on svg { color:var(--on); }
#tedit hr, #tr hr { width:80%; height:1px; border:0; margin:2px auto; background:var(--line); flex:none; } #tr hr { display:none; }
.eng #editbar { display:flex; flex-wrap:nowrap; align-items:center; gap:10px; min-height:56px; padding:8px 12px 8px 18px; border-bottom:1px solid var(--line); background:var(--bar); max-width:none; }
#editbar .say { flex:1 1 auto; min-width:0; display:flex; align-items:center; gap:10px; font-size:16px; line-height:1.25; font-weight:500; } #editbar .say svg { width:24px; height:24px; flex:none; color:var(--acc); }
.eng #editbar.act { background:var(--tint); }
.eng #e-done { font-size:16px; padding:10px 16px; } .eng #e-done.go { background:var(--acc); border-color:var(--acc); color:var(--on); } .eng #e-done.go svg { color:var(--on); } .eng #e-done.go:hover { background:#67e4f5; }
.eng #stage.take { cursor:pointer; } .eng #stage.point { cursor:pointer; } .eng #mid.draw { box-shadow:inset 0 0 0 3px var(--acc); border-radius:6px; }
#drawhere { position:absolute; left:50%; top:18px; transform:translateX(-50%); display:none; align-items:center; gap:10px; padding:11px 18px; border-radius:12px; background:var(--acc); color:var(--on); font-size:17px; font-weight:700; white-space:nowrap; pointer-events:none; box-shadow:0 8px 26px var(--shade); }
#drawhere svg { width:24px; height:24px; }
#panel { scrollbar-width:thin; scrollbar-color:var(--muted) transparent; } .bylen #dtags, .bylen #marks, .bylen .under [data-at] { display:none !important; } .eng .bn { font-size:14px; font-weight:600; padding:3px 9px; color:var(--fg); background:var(--glass); border-color:var(--edge); }
.eng .df { color:var(--fg) !important; border:0; border-left:4px solid #ff5c7a; border-radius:6px; background:var(--glass); font-size:14px; padding:4px 9px; } .eng .mk, .eng .mk.max, .eng .mk.min { color:var(--acc); } .eng .mk .tag { font-size:15px; padding:6px 11px; border-radius:10px; display:flex; gap:7px; align-items:center; color:var(--fg); border-color:var(--acc); } .eng .mk .tag svg { width:17px; height:17px; color:var(--acc); }
.eng .mk .ring { width:36px; height:36px; animation:none; } .eng .mk .tag { left:28px; } .eng .mk.left .tag { left:auto; right:28px; } .eng .max, .eng .min { color:var(--fg); }
.eng .mk .tag b { color:var(--fg); } .eng #bar { border-color:var(--fg); box-shadow:none; } .eng #dtags { transition:opacity .2s; } .eng #dtags.dim { opacity:.15; }
.eng #panel { width:320px; background:var(--bar); } .eng #panel h4 { font-size:14px; letter-spacing:0; text-transform:none; } .eng #panel label .t { font-size:16px; } .eng #panel label .t small, .eng #panel .info, .eng #panel .info b { font-size:14px; } .eng #panel .facts { display:flex; flex-wrap:wrap; gap:10px 22px; } .eng #panel .facts .row { display:none; }
.eng #lens .read .big { font-size:24px; } .eng #lens .read .small { font-size:14px; } .eng #lens .x { width:34px; height:34px; font-size:16px; }
.eng #alert { font-size:17px; } .eng #alert .sub { font-size:15px; } .eng #hint { font-size:16px; color:var(--fg); }
.eng #legend .cap, .eng #legend .ticks, .eng #legend .sub { font-size:13px; text-transform:none; letter-spacing:0; }
.eng #foot { padding:10px 14px 14px; } .eng #spark { padding:12px 16px 12px; border-color:var(--edge); } .eng #spark:hover { border-color:var(--acc); }
.eng #spark .cap { font-size:16px; } .eng #spark .cap .ic { width:22px; height:22px; vertical-align:-5px; } .eng #spark .cap small { font-size:14px; } .eng #spv { font-size:20px; } .eng #scale .chip { align-items:flex-end; }
@media (max-width:560px) { #v:not(.eng) #bot { flex-wrap:wrap; } #v:not(.eng) #spark { flex:1 1 100%; } #v:not(.eng) #scale { flex:1 1 100%; flex-direction:row; justify-content:space-between; align-items:center; } #v:not(.eng) #spark .cap small { display:none; } }
/* D285: the photo as it was taken: nothing drawn on it, the page stays as it is */
.plain #lines, .plain #mask, .plain #heat, .plain #dtags, .plain #btags, .plain #marks, .plain #hov, .plain #lens, .plain #hint { display:none !important; }
@media (max-height:760px) { .tool, .eng #tr .btn { min-height:44px; padding:3px 2px; } .tool svg, .eng #tr .btn svg { width:20px; height:20px; } }
</style></head><body>
<div id="v" tabindex="0" aria-label="The crack photo: drag to move, scroll or pinch to zoom, click a crack to see only it">
  <div id="top"><div id="alert"></div><div class="hud" id="tl"></div></div>
  <div id="mid">
  <div id="stage">
    <div id="layer"><img id="photo" alt="Crack photo"><img id="mask" alt=""><img id="heat" alt=""><svg id="lines"></svg></div>
    <div id="dtags"></div><div id="btags" class="off"></div><div id="marks"></div><div id="hov"></div>
    <div id="lens"><div class="glass"></div><svg></svg><div class="read"></div><div class="x" title="Close (Esc)">✕</div></div>
  </div>
  <div id="panel"></div>
<div id="hint">Scroll or pinch to zoom · drag to move · click a crack</div><div id="drawhere"></div>
  </div>
  <div id="tedit" role="toolbar" aria-label="Correct the app"></div>
  <div class="hud" id="tr">
    <button class="chip btn" id="zin" title="Zoom in (+)" data-i="zin"><span>Zoom in</span></button>
    <button class="chip btn" id="zout" title="Zoom out (−)" data-i="zout"><span>Zoom out</span></button>
    <button class="chip btn" id="fit" title="The whole photo (0)" data-i="fit"><span>Fit photo</span></button>
    <button class="chip btn" id="tlay" title="Layers: what is drawn on the photo (L)" data-i="layers"><span>Layers</span></button>
    <button class="chip btn" id="solo" title="Only the photo, everything else hidden (F)" data-i="solo"><span>Photo only</span></button>
  </div>
  <div id="editbar"></div>
  <div id="foot"><div id="legend"></div>
  <div class="hud" id="bot"><div id="spark"></div><div id="scale"><div class="chip mono" id="zoomv">1.0×</div><div class="chip" id="scalev"><span><div id="bar"></div></span><span class="val mono" id="scalet"></span></div></div></div>
  </div>
</div>
<script>
(function () {
const D = __DATA__, PHOTO = "__PHOTO__", MASK = "__MASK__";
const $ = function (id) { return document.getElementById(id); };
const v = $("v"), stage = $("stage"), layer = $("layer"), photo = $("photo"), mask = $("mask"), lines = $("lines");
const lens = $("lens"), glass = lens.querySelector(".glass"), lsvg = lens.querySelector("svg"), read = lens.querySelector(".read");
const C = D || {}, U = C.unit || "none", APPROX = !!C.approx, HAS = !!(D && D.line && D.line.length);
// D285: one set of line icons, for everything that can be clicked
const IC = {look: "M5 3l14 8-6 1.6L10 19z", take: "M4 15l9-10 7 6-8 9H8zM9 10l7 6M12 20h8", crack: "M4 20l1-4L16 5l3 3L8 19zM14 7l3 3", spall: "M4 8l5-4 7 2 4 6-3 7-8 1-5-5z", undo: "M9 6L4 11l5 5M4 11h10a5 5 0 0 1 0 10h-3",
  back: "M4 12a8 8 0 1 0 3-6M4 4v4h4", save: "M5 12l5 5L20 7", zin: "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14M16 16l5 5M8 11h6M11 8v6", zout: "M11 4a7 7 0 1 0 0 14a7 7 0 0 0 0-14M16 16l5 5M8 11h6",
  fit: "M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5", layers: "M12 3l9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5", solo: "M3 5h18v14H3zM3 16l5-5 4 4 3-3 6 5", exit: "M6 6l12 12M18 6L6 18",
  one: "M13 3l-4 6 5 3-5 4 3 5", cracks: "M7 3L4 9l4 3-4 4 2 5M18 3l-3 6 4 3-4 4 2 5", slide: "M8 8l-4 4 4 4M16 8l4 4-4 4M4 12h16", all: "M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13"};
const ico = function (k, c) { return '<svg class="' + (c || "") + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + IC[k] + '"/></svg>'; };
document.querySelectorAll("[data-i]").forEach(function (b) { b.insertAdjacentHTML("afterbegin", ico(b.dataset.i)); });
let W = 1, H = 1, s = 1, s0 = 1, tx = 0, ty = 0, lensAt = null, lensZ = 4;
const R = function () { return Math.min(110, Math.max(70, Math.min(stage.clientWidth, stage.clientHeight) * 0.22)); };
// D116: only millimetres are shown; without a scale no width number at all (pixels stay inside the app)
function num(w) { return w < 1 ? w.toFixed(2) : w.toFixed(1); }
function fmt(w) { if (w == null) return "–"; if (U !== "mm") return "no scale"; return (APPROX ? "≈ " : "") + num(w) + " mm"; }
function lenFmt(l) { if (l == null || U !== "mm") return "–"; return (APPROX ? "≈ " : "") + (l >= 1000 ? (l / 1000).toFixed(2) + " m" : Math.round(l) + " mm"); }
function rgb(a) { return "rgb(" + a.map(Math.round).join(",") + ")"; }
function grad(stops, t) { t = Math.max(0, Math.min(1, t)) * (stops.length - 1); const i = Math.min(stops.length - 2, Math.floor(t)), f = t - i, a = stops[i], b = stops[i + 1];
  return rgb([0, 1, 2].map(function (k) { return a[k] + (b[k] - a[k]) * f; })); }
// width colours: violet (thin) to pink, orange and yellow (wide); never green, which reads as "safe"
const WSTOPS = [[124,58,237],[236,72,153],[251,146,60],[253,224,71]];
// D117: angle colours, 0° cyan, 45° amber, 90° red
const ASTOPS = [[34,211,238],[251,191,36],[239,68,68]];
function acol(a) { return grad(ASTOPS, a / 90); }
const PAL = ["#f472b6", "#38bdf8", "#fbbf24", "#a78bfa", "#fb923c", "#e879f9", "#60a5fa", "#f87171"];
const CR = C.cracks || [], MULTI = CR.length > 1;
const DF = C.defects || [], DCOL = {steel: "#ef4444", spalling: "#ff5c7a", rust: "#f97316", dark: "#94a3b8", other: "#e2e8f0", water: "#38bdf8", roots: "#a3e635", pipe: "#cbd5e1", crack_edge: "#fbbf24"},  // D288
  DSHORT = {steel: "Steel?", spalling: "Spalling?", rust: "Rust?", dark: "Dark patch", other: "Unusual", water: "Water?", roots: "Roots?", pipe: "Pipe?", crack_edge: "Broken crack edge"};
const KIN_MIN_PX = 14;  // D298
const KIN = C.kin || [], HASKIN = KIN.some(function (k) { return k && k.st && k.st.length; });
const REF = C.ref || {}, FROMH = !!REF.from_horizontal, AREF = FROMH ? "from horizontal" : "from vertical";
// D118: layers, all switchable; less on at first
const L = {lines: HAS, mode: "width", nums: false, kin: false, def: DF.length > 0, heat: false, mask: false, grow: 0};
const hidden = new Set(), removed = new Set(), removedDf = new Set(), added = []; let sel = -1, edit = false, tool = null, drawing = null, sent = true, saved = false, hot = -1, knobX = null;

photo.onload = function () { W = photo.naturalWidth; H = photo.naturalHeight; layer.style.width = W + "px"; layer.style.height = H + "px";
  lines.setAttribute("viewBox", "0 0 " + W + " " + H); redraw(); fit(false); };
const AREA = C.area || null;  // the detected area alone, see-through; the old annotated picture only as a fallback
photo.src = PHOTO; if (AREA) mask.src = AREA; else if (MASK) mask.src = MASK;
if (C.heat) $("heat").src = C.heat;
const TW = C.words || {}, tw = function (x) { return TW[x] || x; };  // the resident's language (Luis, 15 Dec 2026)
const ENG = C.engineer !== false;  // the expert's wall: corrections and the unusual-surface layer
if (ENG) { v.classList.add("eng"); $("top").appendChild($("scale")); } else { $("solo").style.display = "none"; $("editbar").style.display = "none"; }
if (!ENG) $("tedit").style.display = "none";  // D133: also without a crack line, the expert draws the missed one
((C.corrected || {}).removed || []).forEach(function (i) { removed.add(i); });  // what was corrected before
((C.corrected || {}).added || []).forEach(function (a) { added.push(a); });
((C.corrected || {}).removed_spalling || []).forEach(function (i) { removedDf.add(i); });  // D229: spalls the expert took away
const order = [];  // D229: what the expert did, newest last, for Undo
if (!HAS) $("spark").style.visibility = "hidden";

// ---- which cracks count, and their widths, for the colours and the numbers ----
function live(ci) { return !hidden.has(ci) && !removed.has(ci) && (sel < 0 || sel === ci); }
function widthsOf(list) { const w = []; list.forEach(function (ci) { CR[ci].paths.forEach(function (P) { P.forEach(function (q) { if (q[2] != null) w.push(q[2]); }); }); }); return w.sort(function (a, b) { return a - b; }); }
let WS = [];
function shown() { const a = []; CR.forEach(function (_, ci) { if (live(ci)) a.push(ci); }); return a; }
// D118: the colour curve stretched over this crack's own widths: each colour covers about the same share of its points
function rank(w) { const n = WS.length; if (n < 2) return 0.5; let lo = 0, hi = n - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (WS[m] < w) lo = m + 1; else hi = m; } return lo / (n - 1); }
function wcol(w) { return grad(WSTOPS, rank(w)); }
function q(p) { if (!WS.length) return null; return WS[Math.min(WS.length - 1, Math.round(p * (WS.length - 1)))]; }

// the photo can be moved at every zoom, but never leaves the frame: smaller than the frame, it moves anywhere inside
// it; larger, its edges stop at the frame's
function clampPan() { const sw = stage.clientWidth, sh = stage.clientHeight, w = W * s, h = H * s;
  tx = w <= sw ? Math.min(sw - w, Math.max(0, tx)) : Math.min(0, Math.max(sw - w, tx));
  ty = h <= sh ? Math.min(sh - h, Math.max(0, ty)) : Math.min(0, Math.max(sh - h, ty)); }
function apply() { clampPan(); layer.style.transform = "translate(" + tx + "px," + ty + "px) scale(" + s + ")";
  $("zoomv").textContent = (s / s0).toFixed(s / s0 < 10 ? 1 : 0) + "×"; place(); placeTags(); scalebar(); if (lensAt) drawLens(); }
function fit(anim) { const sw = stage.clientWidth, sh = stage.clientHeight; s0 = Math.min(sw / W, sh / H);
  go(s0, (sw - W * s0) / 2, (sh - H * s0) / 2, anim); }
let raf = null;
function go(ns, ntx, nty, anim) { cancelAnimationFrame(raf);
  if (!anim || matchMedia("(prefers-reduced-motion: reduce)").matches) { s = ns; tx = ntx; ty = nty; apply(); return; }
  const sw = stage.clientWidth / 2, sh = stage.clientHeight / 2, s1 = s, t0 = performance.now();
  const ca = [(sw - tx) / (W * s), (sh - ty) / (H * s)], cb = [(sw - ntx) / (W * ns), (sh - nty) / (H * ns)];
  (function step(t) { const k = Math.min(1, (t - t0) / 420), e = 1 - Math.pow(1 - k, 3);
    s = s1 * Math.pow(ns / s1, e); const cx = ca[0] + (cb[0] - ca[0]) * e, cy = ca[1] + (cb[1] - ca[1]) * e;
    tx = sw - cx * W * s; ty = sh - cy * H * s; apply(); if (k < 1) raf = requestAnimationFrame(step); })(t0); }
function clampS(x) { return Math.max(s0, Math.min(s0 * 60, x)); }  // D196: at the smallest, the whole photo, no further
function zoomAt(f, cx, cy, anim) { const ns = clampS(s * f), k = ns / s; go(ns, cx - (cx - tx) * k, cy - (cy - ty) * k, anim); }
function scr(x, y) { return [tx + x * W * s, ty + y * H * s]; }
function img(X, Y) { return [(X - tx) / (W * s), (Y - ty) / (H * s)]; }
function flyTo(p, z) { const ns = clampS(Math.max(s, s0 * (z || 6))), sw = stage.clientWidth, sh = stage.clientHeight;
  go(ns, sw / 2 - p.x * W * ns, sh / 2.2 - p.y * H * ns, true); }

// D289: a crack's length, from the card; without a scale the photo's own units, for the colours only
function pxlen(P) { let t = 0; for (let i = 1; i < P.length; i++) t += Math.hypot((P[i][0] - P[i - 1][0]) * W, (P[i][1] - P[i - 1][1]) * H); return t; }
function clen(ci) { const c = CR[ci]; return c.length != null ? c.length : c.paths.reduce(function (t, P) { return Math.max(t, pxlen(P)); }, 0); }
function lspan() { const a = []; CR.forEach(function (_, ci) { if (!hidden.has(ci) && !removed.has(ci)) a.push(clen(ci)); }); return a.length ? [Math.min.apply(null, a), Math.max.apply(null, a)] : [0, 1]; }
function lcol(ci) { const m = lspan(); return grad(WSTOPS, m[1] > m[0] ? (clen(ci) - m[0]) / (m[1] - m[0]) : 1); }
function ltext(ci) { const n = U === "mm" ? CR[ci].length : null; return n == null ? "no scale" : (APPROX ? "≈ " : "") + Math.round(n) + " mm"; }
function redraw() { v.classList.toggle("bylen", L.mode === "length" && L.lines && HAS);  // the lengths alone: no width circles, no spalling labels
  WS = widthsOf(shown()); drawLines(); legend(); hud(); spark(); alertBar(); panel(); editbar(); apply(); }

function ln(x1, y1, x2, y2, c, w, o, dash) { return '<line x1="' + x1.toFixed(1) + '" y1="' + y1.toFixed(1) + '" x2="' + x2.toFixed(1) + '" y2="' + y2.toFixed(1) +
  '" stroke="' + c + '" stroke-width="' + w + '" vector-effect="non-scaling-stroke" stroke-linecap="round" opacity="' + o + '"' + (dash ? ' stroke-dasharray="' + dash + '"' : "") + "/>"; }
function grow(w) { if (!L.grow || !C.growth || w == null) return 1; const now = C.growth.now_mm || w; return Math.min(4, (now + C.growth.per_day_mm * L.grow) / Math.max(now, 1e-6)); }
function drawLines() { let out = "";
  if (HAS && L.lines) CR.forEach(function (cr, ci) {
    const off = hidden.has(ci), gone = removed.has(ci), focus = sel < 0 || sel === ci;
    if (off) return;
    if (ci === hot) cr.paths.forEach(function (P) { out += '<polyline points="' + P.map(function (p) { return (p[0] * W).toFixed(1) + "," + (p[1] * H).toFixed(1); }).join(" ") +
      '" fill="none" stroke="#fff" stroke-width="12" opacity=".55" vector-effect="non-scaling-stroke" stroke-linecap="round" stroke-linejoin="round"/>'; });
    cr.paths.forEach(function (P, bi) {
      const segs = (cr.branches && cr.branches[bi] && cr.branches[bi].segs) || [];
      for (let i = 1; i < P.length; i++) { const a = P[i - 1], b = P[i], w = (a[2] != null ? a[2] : b[2]);
        let c, o = .95, sw = 3.2;
        if (gone) { c = "#9ca3af"; o = .5; }
        else if (!focus) { c = "#cbd5e1"; o = .28; sw = 2; }
        else if (L.mode === "length") c = lcol(ci);
        else if (L.mode === "angle") { let ang = null; for (let k = 0; k < segs.length; k++) if (i - 1 >= segs[k][0] && i - 1 < segs[k][1]) { ang = segs[k][2]; break; }
          c = ang == null ? "#ffffff" : acol(ang); }
        else { c = w == null ? "#ffffff" : wcol(w); if (w == null) o = .35; }
        if (focus && !gone) sw *= grow(w);
        out += ln(a[0] * W, a[1] * H, b[0] * W, b[1] * H, c, sw, o, gone ? "4 5" : null); } }); });
  if (L.def) DF.forEach(function (d, i) { const pts = d.o.map(function (p) { return (p[0] * W).toFixed(1) + "," + (p[1] * H).toFixed(1); }).join(" ");
    const gone = removedDf.has(i), c = gone ? "#9ca3af" : DCOL[d.kind];  // D229: taken away by the expert
    out += '<polygon points="' + pts + '" fill="' + c + '" fill-opacity="' + (gone ? ".04" : d.kind === "crack_edge" ? "0" : ".12") + '" stroke="' + c +
      '" stroke-width="2" stroke-dasharray="' + (gone || d.kind === "crack_edge" ? "2 6" : "6 4") + '" opacity="' + (gone ? .6 : 1) + '" vector-effect="non-scaling-stroke"/>'; });
  added.concat(drawing ? [drawing] : []).forEach(function (a) { const pts = a.pts.map(function (p) { return (p[0] * W).toFixed(1) + "," + (p[1] * H).toFixed(1); }).join(" ");
    out += a.kind === "spalling" ? '<polygon points="' + pts + '" fill="#ff5c7a" fill-opacity=".18" stroke="#ff5c7a" stroke-width="2.5" stroke-dasharray="6 4" vector-effect="non-scaling-stroke"/>'
      : '<polyline points="' + pts + '" fill="none" stroke="#22d3ee" stroke-width="6" vector-effect="non-scaling-stroke" stroke-linecap="round"/>'; });
  if (L.kin) out += kinArrows();
  lines.innerHTML = '<g style="filter:drop-shadow(0 0 2px rgba(0,0,0,.9))">' + out + "</g>"; }
function kinArrows() {  // at each point: a double arrow across the crack (opening, cyan), one along it (sliding, amber)
  // D298: at least 14 screen pixels long at the whole photo, thick, on a dark edge, so they can be read on any photo
  const px = 1 / Math.max(s0, 1e-6);
  let g = ""; const l2 = function (x1, y1, x2, y2, c) { return ln(x1, y1, x2, y2, "#0b1014", 7, 0.85) + ln(x1, y1, x2, y2, c, 3.5, 1); };
  const head = function (x, y, ux, uy, h, c) { return l2(x, y, x - ux * h + uy * h * 0.6, y - uy * h - ux * h * 0.6, c) + l2(x, y, x - ux * h - uy * h * 0.6, y - uy * h + ux * h * 0.6, c); };
  KIN.forEach(function (k, ci) { if (!k || !k.st || (sel >= 0 && sel !== ci) || removed.has(ci) || hidden.has(ci)) return; k.st.forEach(function (p) {
    const x = p[0] * W, y = p[1] * H, ox = p[2], oy = p[3], m = Math.hypot(ox, oy) || 1, ux = ox / m, uy = oy / m, Ln = Math.max(KIN_MIN_PX * px, 2.2 * m), h = Math.max(6 * px, Ln * 0.38);
    g += l2(x - ux * Ln, y - uy * Ln, x + ux * Ln, y + uy * Ln, "#22d3ee") + head(x + ux * Ln, y + uy * Ln, ux, uy, h, "#22d3ee") + head(x - ux * Ln, y - uy * Ln, -ux, -uy, h, "#22d3ee");
    if (p[4] != null) { const sm = Math.hypot(p[4], p[5]), S = Ln * Math.min(2, sm / m); if (S > 3 * px) { const vx = p[4] / sm, vy = p[5] / sm;
      g += l2(x - vx * S, y - vy * S, x + vx * S, y + vy * S, "#fbbf24") + head(x + vx * S, y + vy * S, vx, vy, Math.min(h, S * 0.6), "#fbbf24"); } } }); });
  return g; }

// the widest and narrowest point: of the whole photo, or of the crack chosen
function extreme(ci) { let mx = null, mn = null; const len = []; CR[ci].paths.forEach(function (P) { P.forEach(function (p) { if (p[2] == null) return;
  if (!mx || p[2] > mx.w) mx = {x: p[0], y: p[1], w: p[2]}; }); }); return mx; }
function marksNow() { if (sel >= 0) { const m = extreme(sel); return m ? [["max", tw("Widest"), m]] : []; }
  const t = totals(); return [["max", tw("Widest"), t.widest], ["min", tw("Narrowest"), t.narrowest]]; }
// D262: what the rings and the numbers say once the expert took cracks away: only the cracks that are left
function totals() { if (!removed.size) return {widest: C.widest, narrowest: C.narrowest, length: C.length, left: CR.length};
  let mx = null, mn = null, len = null, left = 0;
  CR.forEach(function (cr, ci) { if (removed.has(ci)) return; left++;
    const m = extreme(ci); if (m && (!mx || m.w > mx.w)) mx = m; if (cr.length != null && (len == null || cr.length > len)) len = cr.length;
    cr.paths.forEach(function (P) { const e = Math.ceil(0.08 * P.length); P.slice(e, P.length - e).forEach(function (p) {  // away from the ends, as before
      if (p[2] > 0 && (!mn || p[2] < mn.w)) mn = {x: p[0], y: p[1], w: p[2]}; }); }); });
  // a ring stays where it is while the crack it sits on is still there
  const stays = function (p) { return p && !removed.has(crackOf(p)); };
  return {widest: stays(C.widest) && left ? C.widest : mx, narrowest: stays(C.narrowest) && left ? C.narrowest : mn, length: len, left: left}; }
function crackOf(q) { let best = -1, bd = 1e9; CR.forEach(function (cr, ci) { cr.paths.forEach(function (P) { P.forEach(function (p) {
  const d = Math.hypot((p[0] - q.x) * W, (p[1] - q.y) * H); if (d < bd) { bd = d; best = ci; } }); }); }); return best; }
function place() { const m = $("marks"); m.innerHTML = ""; if (!HAS || C.steelw || U !== "mm" || !L.lines || edit) return;
  marksNow().forEach(function (d) { const p = d[2]; if (!p) return; const el = document.createElement("div"); el.className = "mk " + d[0];
    el.innerHTML = '<div class="ring"></div>'; el.title = d[1] + " " + fmt(p.w);  // D286: its name and number stand in the heatmap's legend
    el.addEventListener("pointerdown", function (e) { e.stopPropagation(); });
    el.addEventListener("click", function (e) { e.stopPropagation(); flyTo(p, 8); openLens(p.x, p.y, d[0] === "max" ? "widest" : "narrowest", p); });
    const qq = scr(p.x, p.y); el.style.left = qq[0] + "px"; el.style.top = qq[1] + "px";
    m.appendChild(el); });
  m.classList.toggle("lensopen", !!lensAt); }
// D286: the two circles' legend, in the heatmap's box; press one to fly to its point
function marksLegend() { if (!HAS || C.steelw || U !== "mm") return ""; return '<div class="marksat">' + marksNow().filter(function (d) { return d[2]; }).map(function (d) {
    return '<button class="lane at ' + d[0] + '" data-at="' + d[0] + '" title="Go to the ' + d[1].toLowerCase() + ' point"><i></i>' + d[1] + " <b>" + fmt(d[2].w) + "</b></button>"; }).join("") + "</div>"; }
function placeTags() { const box = $("dtags"); box.classList.toggle("off", !L.def); box.classList.toggle("dim", !!lensAt || sel >= 0);
  const mine = added.filter(function (a) { return a.kind === "spalling" && a.pts && a.pts.length >= 3; });
  if (box.childElementCount !== DF.length + mine.length) { box.innerHTML = ""; DF.forEach(function (d) { const el = document.createElement("div"); el.className = "df";
    el.style.color = DCOL[d.kind] || "#fff"; el.textContent = (DSHORT[d.kind] || d.kind) + (d.mm ? (d.about ? " ≈ " : " ") + d.mm[0] + " × " + d.mm[1] + " mm" : ""); el.title = d.label + " (an expert decides)"; box.appendChild(el); });
    mine.forEach(function () { const el = document.createElement("div"); el.className = "df add"; el.style.color = DCOL.spalling;
      el.textContent = "Spalling (added)"; el.title = "Drawn by the expert"; box.appendChild(el); }); }
  Array.prototype.forEach.call(box.children, function (el, i) {
    if (i < DF.length) { const p = scr(DF[i].c[0], DF[i].c[1]); el.style.left = p[0] + "px"; el.style.top = p[1] + "px"; el.style.display = removedDf.has(i) ? "none" : ""; return; }
    // D229: beside the drawn area's right edge, so a small spall stays readable and is not covered by its own label
    const P = mine[i - DF.length].pts; let r = P[0]; P.forEach(function (q) { if (q[0] > r[0]) r = q; });
    let cy = 0; P.forEach(function (q) { cy += q[1]; }); const p = scr(r[0], cy / P.length);
    el.style.left = (p[0] + 10) + "px"; el.style.top = p[1] + "px"; });
  // two labels never lie on each other: the lower one goes just under the upper one
  const done = []; Array.prototype.filter.call(box.children, function (el) { return el.style.display !== "none"; }).map(function (el) { const r = el.getBoundingClientRect();
    return {el: el, x: r.left, r: r.right, y: r.top, h: r.height}; }).sort(function (a, b) { return a.y - b.y; }).forEach(function (t) { let y = t.y;
    done.forEach(function (o) { if (t.x < o.r + 2 && t.r > o.x - 2 && y < o.y + o.h + 3 && y + t.h > o.y - 3) y = o.y + o.h + 3; });
    if (y !== t.y) t.el.style.top = (parseFloat(t.el.style.top) + y - t.y) + "px"; t.y = y; done.push(t); });
  // D117: the branches' numbers, counted from the crack's centre
  const bt = $("btags"), on = L.nums && L.lines; bt.classList.toggle("off", !on); bt.innerHTML = "";
  if (on) CR.forEach(function (cr, ci) { if (!live(ci)) return; (cr.branches || []).forEach(function (b) { if (!b.mid) return; const el = document.createElement("div"); el.className = "bn";
    el.textContent = (MULTI ? (ci + 1) + "." : "") + b.n + (b.angle != null ? " · " + Math.round(b.angle) + "°" : ""); const p = scr(b.mid[0], b.mid[1]);
    el.style.left = p[0] + "px"; el.style.top = p[1] + "px"; bt.appendChild(el); }); });
  // D289: coloured by length: each crack's length at its middle
  if (L.mode === "length" && L.lines && HAS && U === "mm" && !on) { bt.classList.remove("off"); CR.forEach(function (cr, ci) { if (!live(ci) || cr.length == null) return;
    const P = cr.paths.reduce(function (a, b) { return pxlen(b) > pxlen(a) ? b : a; }), m = P[P.length >> 1], el = document.createElement("div"); el.className = "bn";
    el.textContent = (MULTI ? (ci + 1) + " · " : "") + ltext(ci); const p = scr(m[0], m[1]); el.style.left = p[0] + "px"; el.style.top = p[1] + "px"; bt.appendChild(el); }); } }

function nearest(x, y, px) { if (!HAS) return null; let best = null, bd = 1e18;
  C.net.forEach(function (n) { const dx = (n[0] - x) * W * s, dy = (n[1] - y) * H * s, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = n; } });
  return Math.sqrt(bd) <= px ? best : null; }
// D229: the detected spall (or other defect) under a tap, -1 when none
function dfAt(x, y) { for (let i = DF.length - 1; i >= 0; i--) { const o = DF[i].o; let inside = false;
    for (let a = 0, b = o.length - 1; a < o.length; b = a++) { const xa = o[a][0], ya = o[a][1], xb = o[b][0], yb = o[b][1];
      if ((ya > y) !== (yb > y) && x < (xb - xa) * (y - ya) / (yb - ya) + xa) inside = !inside; }
    if (inside) return i; } return -1; }
function crackAt(x, y, px) { let best = -1, bd = px * px; CR.forEach(function (cr, ci) { if (hidden.has(ci)) return; cr.paths.forEach(function (P) { P.forEach(function (p) {
  const dx = (p[0] - x) * W * s, dy = (p[1] - y) * H * s, d = dx * dx + dy * dy; if (d < bd) { bd = d; best = ci; } }); }); }); return best; }

function openLens(x, y, kind, at) { lensAt = {x: x, y: y, kind: kind || null, at: at || null}; $("marks").classList.add("lensopen"); $("dtags").classList.add("dim"); lens.style.display = "block"; $("hint").style.opacity = 0; drawLens(); }
function closeLens() { lensAt = null; $("marks").classList.remove("lensopen"); $("dtags").classList.remove("dim"); lens.style.display = "none"; }
function drawLens() { const r = R(), p = scr(lensAt.x, lensAt.y), touch = matchMedia("(pointer: coarse)").matches;
  const cx = p[0], cy = touch ? p[1] - r - 30 : p[1];   // on a phone the loupe sits above the finger
  lens.style.left = (cx - r) + "px"; lens.style.top = (cy - r) + "px"; lens.style.width = 2 * r + "px"; lens.style.height = 2 * r + "px";
  const k = s * lensZ;
  glass.style.width = glass.style.height = 2 * r + "px";
  const lay = L.mask && AREA ? ["url(" + AREA + ")", "url(" + PHOTO + ")"] : [L.mask && MASK ? "url(" + MASK + ")" : "url(" + PHOTO + ")"];
  const sz = (W * k) + "px " + (H * k) + "px", ps = (r - lensAt.x * W * k) + "px " + (r - lensAt.y * H * k) + "px";
  glass.style.backgroundImage = lay.join(",");
  glass.style.backgroundSize = lay.map(function () { return sz; }).join(",");
  glass.style.backgroundPosition = lay.map(function () { return ps; }).join(",");
  let n = lensAt.at || (lensAt.kind ? C[lensAt.kind] : null);
  if (!n) { const qq = nearest(lensAt.x, lensAt.y, 22); if (qq) n = {x: qq[0], y: qq[1], w: qq[2], e: qq.length > 3 ? [[qq[3], qq[4]], [qq[5], qq[6]]] : null}; }
  const Lp = function (u, w) { return [r + (u - lensAt.x) * W * k, r + (w - lensAt.y) * H * k]; };
  let g = '<circle cx="' + r + '" cy="' + r + '" r="' + (r - 1) + '" fill="none" stroke="rgba(255,255,255,.15)"/>' +
          '<path d="M' + (r - 9) + " " + r + "h6M" + (r + 3) + " " + r + "h6M" + r + " " + (r - 9) + "v6M" + r + " " + (r + 3) + 'v6" stroke="rgba(255,255,255,.7)" stroke-width="1"/>';
  if (n && n.e) { const a = Lp(n.e[0][0], n.e[0][1]), b = Lp(n.e[1][0], n.e[1][1]); let dx = b[0] - a[0], dy = b[1] - a[1]; const dl = Math.hypot(dx, dy) || 1; dx /= dl; dy /= dl;
    const ex = function (pp, sg) { return [pp[0] - dx * sg * 14, pp[1] - dy * sg * 14]; }, a2 = ex(a, 1), b2 = ex(b, -1), t = 8;
    g += '<g stroke="#fff" stroke-width="2" stroke-linecap="round" style="filter:drop-shadow(0 0 2px #000)">' +
      '<line x1="' + a2[0] + '" y1="' + a2[1] + '" x2="' + a[0] + '" y2="' + a[1] + '"/><line x1="' + b2[0] + '" y1="' + b2[1] + '" x2="' + b[0] + '" y2="' + b[1] + '"/>' +
      '<line x1="' + (a[0] - dy * t) + '" y1="' + (a[1] + dx * t) + '" x2="' + (a[0] + dy * t) + '" y2="' + (a[1] - dx * t) + '"/>' +
      '<line x1="' + (b[0] - dy * t) + '" y1="' + (b[1] + dx * t) + '" x2="' + (b[0] + dy * t) + '" y2="' + (b[1] - dx * t) + '"/></g>';
    g += '<line x1="' + a[0] + '" y1="' + a[1] + '" x2="' + b[0] + '" y2="' + b[1] + '" stroke="' + wcol(n.w) + '" stroke-width="3"/>'; }
  lsvg.setAttribute("width", 2 * r); lsvg.setAttribute("height", 2 * r); lsvg.innerHTML = g;
  const name = lensAt.kind === "widest" ? (removed.size ? "Widest point of the cracks left" : "Widest point · used by the level") : lensAt.kind === "narrowest" ? "Narrowest point · shown only" : (n ? "Width here" : "No crack under the loupe");
  const low = cy + r + 80 > stage.clientHeight;  // D285: near the photo's end the reading goes above the loupe, never cut
  read.style.top = low ? "auto" : (2 * r + 10) + "px"; read.style.bottom = low ? (2 * r + 10) + "px" : "auto";
  const u = lensAt.kind === "widest" && !lensAt.at && C.widest.u ? ' <span class="small">± ' + num(C.widest.u) + "</span>" : "";
  read.innerHTML = '<div class="big ' + (lensAt.kind === "widest" ? "max" : lensAt.kind === "narrowest" ? "min" : "") + '">' + (n ? fmt(n.w) + u : "–") +
    '</div><div class="small">' + name + " · loupe " + (s / s0 * lensZ).toFixed(0) + "×" + (U !== "mm" ? " · add a bank card for mm" : "") + "</div>";
  const x = lens.querySelector(".x"); x.style.left = (2 * r - 18) + "px"; x.style.top = "-4px"; }

// ---- D112, D115: exposed steel first, then what may come before the crack ----
function alertBar() { const a = $("alert"), CN = {water: "water or damp", roots: "roots", pipe: "a pipe"};
  const causes = (C.causes || []).map(function (k) { return CN[k] || k; });
  if (C.steel) { a.className = ""; a.innerHTML = '⚠ Exposed steel seen: critical <span class="sub">An expert must look, whatever the crack looks like.' +
    (causes.length ? " Also possible: " + causes.join(", ") + "." : "") + "</span>"; }
  else if (causes.length) { a.className = "cause"; a.innerHTML = "Possible " + causes.join(", ").replace(/\ba pipe/, "pipe") + ' near the crack <span class="sub">It may come before the crack' + (ENG ? "." : ": tell the expert.") + "</span>"; }
  else { a.style.display = "none"; $("tl").style.top = "12px"; return; }
  a.style.display = "flex"; $("tl").style.top = (a.offsetHeight + 20) + "px"; }

function chip(k, val, cls, tip, id) { return (id ? '<button class="chip ' + (cls || "") + '" id="' + id + '"' : '<span class="chip ' + (cls || "") + '"') +
  (tip ? ' title="' + tip + '"' : "") + '><span class="k">' + tw(k) + '</span><span class="val">' + tw(val) + (id ? "</span></button>" : "</span></span>"); }
function scaleChip() { const sc = C.scale || {};
  if (U !== "mm") return chip("Scale", "none · add a bank card", "", "No bank card and no door in photo 2: the width is not shown. The colours still show where the crack is wider or thinner.");
  if (sc.measured) return chip("Scale", "bank card" + (sc.rel != null ? " · ± " + Math.round(sc.rel * 100) + " %" : ""), "opt", "Measured with the bank card next to the crack. ± is the widest width's error (one pixel and the card).");
  return chip("Scale", "≈ " + (sc.name || "estimate") + (sc.rel != null ? " · ± " + Math.round(sc.rel * 100) + " %" : ""), "", (sc.basis || "An estimate") + ". A bank card next to the crack measures it."); }
function hud() { const tl = $("tl"); if (!HAS) { tl.innerHTML = chip("Crack", "no line to measure") + defectChips(); return; }
  if (C.steelw) { tl.innerHTML = chip("Widths", "not used: the lines may follow the steel", "", "The traced lines may follow the steel and the broken concrete, so their widths are not used and not shown.") + defectChips(); return; }
  let h = "";
  if (sel >= 0) { const cr = CR[sel], m = extreme(sel), br = (cr.branches || []).slice().sort(function (a, b) { return a.n - b.n; });
    const main = br.slice().sort(function (a, b) { return (b.length || 0) - (a.length || 0); })[0];
    h += chip("Crack", (sel + 1) + " of " + CR.length, "", "", "csel") + chip("Widest", fmt(m ? m.w : cr.max), "max") + chip("Length", lenFmt(cr.length)) +
      (ENG && main && main.angle != null ? chip("Angle", Math.round(main.angle) + "° " + AREF, "", "Of the longest branch, read against " + (REF.source || "the photo") + ".") : "") +
      (ENG ? chip("Branches", String(br.length)) : "") + '<button class="chip sm" id="call"><span class="k">' + tw("Show all") + '</span><span class="val">✕</span></button>';
    if (ENG && L.nums && br.length > 1) h += '<span class="row"></span>' + br.map(function (b) { return '<span class="chip sm" title="Branch ' + b.n + ', counted from the crack\'s centre"><span class="k">' + b.n +
      '</span><span class="val">' + (b.angle != null ? Math.round(b.angle) + "°" : "–") + (U === "mm" && b.length != null ? " · " + lenFmt(b.length) : "") + (U === "mm" && b.max != null ? " · " + fmt(b.max) : "") + "</span></span>"; }).join("");
  } else {
    // D111 (Jerome): spalling on the close-up: the crack is not traced or measured inside it
    if (C.spall && !(ENG && DF.some(function (d) { return d.kind === "spalling"; }))) h += '<span class="chip" style="border-color:#ff5c7a" title="SAM 3.1 sees spalling: a piece of plaster or concrete has broken away. The crack is not traced or measured inside it. An expert should look."><span class="k" style="color:#ff5c7a">Spalling</span><span class="val">crack measured outside it</span></span>';
    const t = totals();  // D262
    h += (!t.left ? chip("Crack", "taken away by the expert") : U === "mm" ? (t.widest && !ENG ? chip("Widest", fmt(t.widest.w), "max", "Click: fly to the widest point", "cmax") : "") + (t.length != null ? chip("Length", lenFmt(t.length)) : "") : "") + scaleChip() +
      (MULTI ? chip("Cracks", String(CR.length - removed.size), "", "Click a crack to see only it: its colours, its widths and its branches.") : "") + defectChips();
    // the shape (angle, straightness, cells, branches) is the expert's, in its own box below (D285); the resident sees width and length (Luis, 15 Dec 2026)
  }
  if (L.kin) h += kinRow();
  if (L.grow && C.growth) h += '<span class="row"></span>' + chip("In " + L.grow + " days", "≈ " + num((C.growth.now_mm || 0) + C.growth.per_day_mm * L.grow) + " mm", "max",
    "If it kept growing at the rate measured between the two photos (" + num(C.growth.per_day_mm * 30) + " mm a month). An illustration, not a forecast.");
  tl.innerHTML = h; if (ENG) ["cmax", "csel"].forEach(function (id) { if ($(id)) $(id).insertAdjacentHTML("afterbegin", ico("zin")); });
  if ($("cmax")) $("cmax").onclick = function () { const w = totals().widest; flyTo(w, 8); openLens(w.x, w.y, "widest", w === C.widest ? null : w); };
  if ($("call")) $("call").onclick = function () { sel = -1; closeLens(); redraw(); };
  if ($("csel")) $("csel").onclick = function () { const m = extreme(sel); if (m) flyTo(m, 4); }; }
function shapeRow(sh) {
  const sm = function (k, val, tip) { return '<span class="chip sm" title="' + tip + '"><span class="k">' + k + '</span><span class="val">' + val + "</span></span>"; };
  const f = function (x, d) { return x === null || x === undefined ? "–" : x.toFixed(d); };
  return '<span class="row"></span>' + sm("Angle", Math.round(sh.angle) + "° " + AREF, "Angle of the main crack, read against " + (sh.ref || "the photo") + ". 0° " + (FROMH ? "horizontal" : "vertical") + ", 90° " + (FROMH ? "vertical" : "horizontal") + ". Colour by angle in the layers for every segment.") +
    sm("Straight", f(sh.straightness, 2), "Straightness: distance between the two ends divided by the length of the main crack. 1 = a straight line.") +
    sm("Cells", String(sh.loops), "Closed cells: areas fully enclosed by crack lines, like the cells of a net. From 2 the rules read a network of surface cracks (map cracking).") +
    sm("Branches", f(sh.branches, 1) + "×", "Length of all branches divided by the main crack's length. 1.0× = no side branches."); }
function kinRow() {  // how the crack moved (D99): the opening, sliding and the reading
  const k = KIN.filter(function (x, ci) { return x && !removed.has(ci) && (sel < 0 || ci === sel); })[0]; if (!k) return "";
  const f = function (x) { if (x == null || k.unit !== "mm") return null; return (k.approx ? "≈ " : "") + num(x) + " mm"; };
  const tip = "Read from the crack's two faces: they were one surface, so the bumps of one face match the hollows of the other. " +
    "Moving one face back onto the other gives how the crack moved: across it (opening, cyan) and along it (sliding, amber). One photo: the movement since the crack formed. Shown only; an expert reads it.";
  const sm = function (k2, val, c) { return val == null ? "" : '<span class="chip sm" title="' + tip + '"><span class="k"' + (c ? ' style="color:' + c + '"' : "") + ">" + k2 + '</span><span class="val">' + val + "</span></span>"; };
  return '<span class="row"></span>' + sm("Opening", f(k.opening_median), "#22d3ee") + sm("Sliding", k.sliding_median == null ? (k.unit === "mm" ? "not readable" : null) : f(k.sliding_median), "#fbbf24") + sm("Movement", k.reading, null); }
function defectChips() { const n = {}; DF.forEach(function (d) { n[d.kind] = (n[d.kind] || 0) + 1; });
  let h = ""; Object.keys(n).forEach(function (k) { if (k === "steel") return;
    h += '<span class="chip opt" style="border-style:dashed;border-color:' + (DCOL[k] || "#fff") + '" title="Shown only, separate from the cracks; an expert decides."><span class="k" style="color:' + (DCOL[k] || "#fff") + '">' + (DSHORT[k] || k) + '</span><span class="val">' + n[k] + "</span></span>"; });
  return h; }

// ---- D118: the legend, always relative to the crack shown ----
function legend() { const el = $("legend");
  if (!HAS || !L.lines || C.steelw || (edit && ENG) || (L.mode === "width" && U === "mm") || (L.mode === "length" && ENG && U === "mm")) { el.style.display = "none"; return; } el.style.display = "block";
  if (L.mode === "angle") { let st = ""; for (let i = 0; i <= 6; i++) st += acol(i * 15) + (i < 6 ? "," : "");
    el.innerHTML = '<div class="cap">Angle of each segment, ' + AREF + '</div><div class="bar" style="background:linear-gradient(90deg,' + st + ')"></div>' +
      '<div class="ticks"><span>0°</span><span>45°</span><span>90°</span></div><div class="sub">Read against ' + (REF.source || "the photo") + ".</div>"; return; }
  if (L.mode === "length") { let st = ""; for (let i = 0; i <= 4; i++) st += grad(WSTOPS, i / 4) + (i < 4 ? "," : "");
    const m = lspan(), t = U === "mm" ? [Math.round(m[0]) + " mm", Math.round(m[1]) + " mm"] : ["shorter", "longer"];
    el.innerHTML = '<div class="cap">Length of each crack</div><div class="bar" style="background:linear-gradient(90deg,' + st + ')"></div><div class="ticks"><span>' + t[0] + "</span><span>" + t[1] + "</span></div>"; return; }
  let st = ""; for (let i = 0; i <= 4; i++) st += grad(WSTOPS, i / 4) + (i < 4 ? "," : "");
  const t = U === "mm" ? [0, .5, 1].map(function (p) { return fmt(q(p)); }) : ["thinner", "", "wider"];
  el.innerHTML = '<div class="cap">' + tw("Width") + (sel >= 0 ? " of crack " + (sel + 1) : MULTI ? " of the cracks shown" : "") + '</div><div class="bar" style="background:linear-gradient(90deg,' + st + ')"></div>' +
    '<div class="ticks"><span>' + t[0] + "</span><span>" + t[1] + "</span><span>" + t[2] + '</span></div><div class="sub">Colours stretched over this crack\'s own widths: each colour covers about the same share of it' + (U === "mm" ? "" : "; no scale, so no mm") + ".</div>"; }

// ---- D118: the layers panel ----
function panel() { const p = $("panel"); if (p.style.display !== "block") return;
  // a switch with its name and, under it, what it shows
  const box = function (id, on, label, sub) { return '<label><span class="t">' + label + (sub ? "<small>" + sub + "</small>" : "") +
    '</span><input type="checkbox" role="switch" id="' + id + '"' + (on ? " checked" : "") + "></label>"; };
  const clock = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>';
  const mb = function (m, t) { return '<button class="chip sm' + (L.mode === m ? " on" : "") + '" data-mode="' + m + '"><span class="val">' + t + "</span></button>"; };
  let h = "<h4>Colour the crack by</h4><div class=\"seg\">" + mb("width", "Width") + mb("angle", "Angle") + mb("length", "Length") + "</div>";
  if (HAS) { h += "<h4>Cracks</h4>" + box("l-lines", L.lines, "Crack lines", "The traced cracks, in the colours above");
    if (MULTI) CR.forEach(function (cr, i) { if (removed.has(i)) return; h += box("l-c" + i, !hidden.has(i), '<span class="dot" style="background:' + PAL[i % PAL.length] + '"></span> Crack ' + (i + 1) + (L.mode === "length" ? (U === "mm" && cr.length != null ? " · " + ltext(i) : "") : U === "mm" && cr.max != null ? " · " + fmt(cr.max) : "")); });
    h += box("l-nums", L.nums, "Branch numbers", "Each branch numbered from the centre, with its angle"); }
  if (ENG && !MULTI && C.shape) h += '<h4>The crack\'s shape</h4><div class="facts">' + shapeRow(C.shape) + "</div>";
  h += "<h4>More</h4>";
  if (HASKIN) h += box("l-kin", L.kin, "Movement", "How the two sides moved: apart (blue), along (amber)");
  if (DF.length) h += box("l-def", L.def, "Other damage", "Possible steel, spalling or stains, dashed");
  if (C.heat && ENG) h += box("l-heat", L.heat, "Unusual surface", "Where the wall looks unlike sound concrete");
  if (AREA || MASK) h += box("l-mask", L.mask, "Detected crack area", "Everything the AI marked as crack, in soft red");
  if (C.growth) h += "<h4>If it keeps growing</h4><div class=\"seg\">" + [0, 5, 10, 20].map(function (d) { return '<button class="chip sm' + (L.grow === d ? " on" : "") + '" data-grow="' + d + '"><span class="val">' + (d ? d + " d" : "now") + "</span></button>"; }).join("") +
    '</div><div class="info">' + clock + '<span><b>An illustration, not a forecast</b>At the rate measured between your two photos.</span></div>';
  else h += '<div class="info">' + clock + '<span><b>See if it grows</b>Photograph the same crack again with the card in a day or more, and enter this result\'s number.</span></div>';
  p.innerHTML = h;
  p.querySelectorAll("[data-mode]").forEach(function (b) { b.onclick = function () { L.mode = b.dataset.mode; redraw(); }; });
  p.querySelectorAll("[data-grow]").forEach(function (b) { b.onclick = function () { L.grow = +b.dataset.grow; redraw(); }; });
  const on = function (id, f) { const el = $(id); if (el) el.onchange = function () { f(el.checked); redraw(); }; };
  on("l-lines", function (x) { L.lines = x; }); on("l-nums", function (x) { L.nums = x; }); on("l-kin", function (x) { L.kin = x; }); on("l-def", function (x) { L.def = x; });
  on("l-heat", function (x) { L.heat = x; $("heat").style.opacity = x ? .85 : 0; }); on("l-mask", function (x) { L.mask = x; mask.style.opacity = x ? 1 : 0; });
  CR.forEach(function (_, i) { on("l-c" + i, function (x) { if (x) hidden.delete(i); else { hidden.add(i); if (sel === i) sel = -1; } }); }); }

// ---- D119: corrections by the sender ----
// D227: on the expert's wall every edit goes out as a draft, so "Confirm" can save it and learn without "Done"
function draft() { if (!ENG) return; try { window.parent.postMessage({type: "sl-corrections", draft: true, removed: Array.from(removed), removed_spalling: Array.from(removedDf), added: added}, "*"); } catch (err) {} }
function takeAll() { CR.forEach(function (_, i) { if (!removed.has(i)) { removed.add(i); order.push(["c", i]); } }); sel = -1; sent = false; saved = false; draft(); redraw(); }
function backAll() { removed.clear(); removedDf.clear(); order.length = 0; added.forEach(function () { order.push(["a"]); }); sent = false; saved = false; draft(); redraw(); }
function undo() { const u = order.pop(); if (!u) return;  // D229: the last step, whatever it was
  if (u[0] === "a") added.pop(); else if (u[0] === "c") { if (removed.has(u[1])) removed.delete(u[1]); else removed.add(u[1]); }
  else if (removedDf.has(u[1])) removedDf.delete(u[1]); else removedDf.add(u[1]); sent = false; saved = false; draft(); redraw(); }
// D285: the tools, one chosen at a time, as in a drawing program; "look" is the one to start with
const TOOLS = [["look", "Look", "V"], ["take", "Remove", "E"], ["crack", "Draw crack", "B"], ["spalling", "Draw spalling", "S"]], TICON = {look: "look", take: "take", crack: "crack", spalling: "spall"};
const SAY = {look: HAS ? "Click a crack to read its width. Drag to move the photo." : "No crack line here. Missed one? Choose Draw crack.", take: "Click a wrong crack or spalling to remove it. Click again to bring it back.",
  crack: "Press on the photo and draw along the missed crack.", spalling: "Press on the photo and draw around the broken area."};
const toolNow = function () { return !edit ? "look" : tool || "take"; };
let sayT = null;
function pickTool(k) { edit = k !== "look"; tool = k === "crack" || k === "spalling" ? k : null; hot = -1; closeLens(); redraw();
  const d = $("drawhere"), words = {take: "Click what is wrong", crack: "Draw on the photo, here", spalling: "Draw on the photo, here"}[k]; clearTimeout(sayT);
  d.innerHTML = words ? ico(TICON[k]) + words : ""; d.style.display = words ? "flex" : "none"; $("hint").style.opacity = 0; if (words) sayT = setTimeout(function () { d.style.display = "none"; }, 4000); }
function editbar() { if (!ENG) return; const now = toolNow(), e = $("editbar"), t = $("tedit");
  t.innerHTML = TOOLS.map(function (x) { const id = {look: "t-look", take: "t-take", crack: "e-crack", spalling: "e-spall"}[x[0]];
    return '<button class="tool' + (now === x[0] ? " on" : "") + '" id="' + id + '" data-tool="' + x[0] + '" aria-pressed="' + (now === x[0]) + '" title="' + x[1] + " (" + x[2] + ')">' + ico(TICON[x[0]]) + "<span>" + x[1] + "</span></button>"; }).join("") +
    '<hr><button class="tool" id="e-undo" title="Undo the last step (Ctrl+Z)"' + (order.length ? "" : " disabled") + ">" + ico("undo") + "<span>Undo</span></button>";
  t.querySelectorAll("[data-tool]").forEach(function (b) { b.onclick = function () { pickTool(b.dataset.tool); }; });
  $("e-undo").onclick = undo;
  const left = CR.length - removed.size, back = removed.size + removedDf.size, n = order.length;
  const b = function (id, i, w) { return '<button class="chip" id="' + id + '">' + ico(i) + '<span class="val">' + w + "</span></button>"; };
  e.className = now === "look" ? "" : "act";
  e.innerHTML = '<div class="say">' + ico(TICON[now]) + "<span>" + SAY[now] + "</span></div>" +
    (now === "take" && left > 1 ? b("e-all", "all", "Remove all " + left) : "") + (now === "take" && back ? b("e-back", "back", "Bring back") : "") +
    '<button class="chip' + (sent ? "" : " go") + '" id="e-done"' + (sent ? " disabled" : "") + ' title="Keeps your corrections; the crack model learns from them">' + ico("save") + "<span>" +
    (saved ? "Saved" : "Save &amp; learn" + (!sent && n ? " (" + n + ")" : "")) + "</span></button>";
  stage.classList.toggle("draw", !!tool); $("mid").classList.toggle("draw", !!tool); stage.classList.remove("point");
  if ($("e-all")) $("e-all").onclick = takeAll; if ($("e-back")) $("e-back").onclick = backAll;
  $("e-done").onclick = function () {  // D133: Done saves, and the app learns from it
    if (!sent) { try { window.parent.postMessage({type: "sl-corrections", removed: Array.from(removed), removed_spalling: Array.from(removedDf), added: added}, "*"); } catch (err) {} sent = true; saved = true; }
    pickTool("look"); }; }

// D134: every crack in the chart, side by side, each with its own number and colour; one scale for all, so they compare
function lanes() { const out = [], ANG = L.mode === "angle", LEN = L.mode === "length" && CR.length > 0, plen = pxlen;
  CR.forEach(function (cr, ci) { if (!live(ci)) return;
    cr.paths.map(function (P, bi) { const br = (cr.branches || [])[bi] || {}; return {ci: ci, P: P, segs: br.segs || [], len: plen(P)}; })
      .filter(function (l) { return l.P.length >= 2 && l.len > 0; }).sort(function (a, b) { return b.len - a.len; }).forEach(function (l) { out.push(l); }); });
  if (!CR.length && C.line.length >= 2) out.push({ci: 0, P: C.line, segs: [], len: plen(C.line)});
  const tot = out.reduce(function (t, l) { return t + l.len; }, 0) || 1, GAP = 14, SUB = 3;   // a short crack still gets room to be pointed at
  out.forEach(function (l) { l.share = Math.max(l.len / tot, 0.03); });
  const sh = out.reduce(function (t, l) { return t + l.share; }, 0) || 1;
  let room = 1000; out.forEach(function (l, i) { if (i) room -= out[i - 1].ci === l.ci ? SUB : GAP; }); room = Math.max(room, 400);
  let x = 0; out.forEach(function (l, i) { if (i) x += out[i - 1].ci === l.ci ? SUB : GAP; l.x0 = x; l.w = room * l.share / sh; x += l.w; });
  const end = x || 1; out.forEach(function (l) { l.x0 *= 1000 / end; l.w *= 1000 / end;
    const cum = [0]; for (let i = 1; i < l.P.length; i++) cum.push(cum[i - 1] + Math.hypot((l.P[i][0] - l.P[i - 1][0]) * W, (l.P[i][1] - l.P[i - 1][1]) * H));
    l.X = function (i) { return l.x0 + l.w * cum[i] / (l.len || 1); };
    l.v = l.P.map(function (q, i) { if (LEN) return clen(l.ci); if (!ANG) return q[2]; for (let k = 0; k < l.segs.length; k++) if (i >= l.segs[k][0] && i <= l.segs[k][1]) return l.segs[k][2]; return null; }); });
  return out; }
function spark() { const el = $("spark"), ANG = L.mode === "angle", LEN = L.mode === "length" && CR.length > 0;
  if (!ENG) { el.style.display = "none"; return; }  // the width along the cracks is the expert's (Luis, 14 Dec 2026)
  const LN = !HAS || C.steelw ? [] : lanes();
  if (!LN.length) { el.style.visibility = "hidden"; return; } el.style.visibility = "visible";
  let wm = ANG ? 90 : 1e-6; if (!ANG) LN.forEach(function (l) { l.v.forEach(function (w) { if (w != null && w > wm) wm = w; }); });
  const Y = function (w) { return 38 - 34 * (w / wm); }, UN = !ANG && !LEN && U === "mm" ? (C.unc || 0) : 0;
  let bars = "", base = "";  // D285: filled with the colour the crack has on the photo at that point
  LN.forEach(function (l) { l.v.forEach(function (w, i) { if (!i || w == null || l.v[i - 1] == null) return; const x0 = l.X(i - 1).toFixed(1), x1 = l.X(i).toFixed(1), c = ANG ? acol(w) : LEN ? lcol(l.ci) : wcol(w);
      bars += '<path d="M' + x0 + " 40L" + x0 + " " + Y(l.v[i - 1]).toFixed(1) + "L" + x1 + " " + Y(w).toFixed(1) + "L" + x1 + ' 40Z" fill="' + c + '" stroke="' + c + '" stroke-width="1" vector-effect="non-scaling-stroke"/>'; });
    base += '<line x1="' + l.x0.toFixed(1) + '" x2="' + (l.x0 + l.w).toFixed(1) + '" y1="40" y2="40" stroke="' + (MULTI ? PAL[l.ci % PAL.length] : "#8b95a3") + '" stroke-width="2.5" vector-effect="non-scaling-stroke"/>'; });
  const guides = ANG ? [0, 45, 90].map(function (a) { return '<line x1="0" x2="1000" y1="' + Y(a) + '" y2="' + Y(a) + '" stroke="#8b95a3" stroke-width="1" vector-effect="non-scaling-stroke" stroke-dasharray="3 4" opacity=".5"/>'; }).join("") : "";
  const whom = sel >= 0 ? "crack " + (sel + 1) : MULTI ? "every crack" : "the crack";
  const what = ico("slide", "ic") + (ANG ? "Slide along " + (whom === "every crack" ? "the cracks" : whom) + " to read the angle <small>" + AREF + "</small>"
    : LEN ? "The length of " + whom + (U !== "mm" ? " <small>no scale, no mm</small>" : "")
    : "Slide along " + (whom === "every crack" ? "the cracks" : whom) + " to read the width" + (U !== "mm" ? " <small>no scale, no mm</small>" : UN ? ' <small title="The error of every width, one pixel either way (' + fmt(UN) +
    '). Dust and worn crack edges make it larger: wipe the crack before the photo.">± ' + num(UN) + " mm</small>" : ""));
  // D285: under the graph, a button for all the cracks and one for each: press a number to see only that crack
  const nums = []; CR.forEach(function (_, ci) { if (!hidden.has(ci) && !removed.has(ci)) nums.push(ci); });
  const tabs = !MULTI ? "" : '<button class="lane' + (sel < 0 ? " on" : "") + '" id="spall" aria-pressed="' + (sel < 0) + '" title="Show every crack">' + ico("cracks") + "All cracks</button>" +
    nums.map(function (ci) { return '<button class="lane' + (sel === ci ? " on" : "") + '" data-ci="' + ci + '" aria-pressed="' + (sel === ci) + '" title="' + (sel === ci ? "Show every crack" : "Only crack " + (ci + 1)) + '" style="--k:' + PAL[ci % PAL.length] + '">' + ico("one") + (ci + 1) + "</button>"; }).join("");
  el.innerHTML = '<div class="cap"><span>' + what + '</span><span><span id="spv"></span>' + '</span></div><div class="track"><svg viewBox="0 0 1000 40" preserveAspectRatio="none">' + bars + guides + base +
    '</svg><div id="knob"' + (knobX === null ? ' class="hello"' : "") + "><i>" + ico("slide") + "</i></div></div>" + '<div class="under">' + (tabs ? '<div class="lanes">' + tabs + "</div>" : "") + marksLegend() + "</div>";
  const svg = el.querySelector(".track svg");
  const pick = function (e) { const b = svg.getBoundingClientRect(), x = 1000 * Math.max(0, Math.min(1, (e.clientX - b.left) / b.width));
    let l = LN[0], bd = 1e9; LN.forEach(function (q) { const d = x < q.x0 ? q.x0 - x : x > q.x0 + q.w ? x - q.x0 - q.w : 0; if (d < bd) { bd = d; l = q; } });
    let i = 0, best = 1e9; const some = l.v.some(function (w) { return w != null; }); l.P.forEach(function (_, k) { if (some && l.v[k] == null) return; const d = Math.abs(l.X(k) - x); if (d < best) { best = d; i = k; } }); return {l: l, i: i, p: l.P[i]}; };
  const show = function (q) { const sp = scr(q.p[0], q.p[1]), h = $("hov"), w = q.l.v[q.i];
    h.style.display = "block"; h.style.left = sp[0] + "px"; h.style.top = sp[1] + "px"; put(q); };
  const put = function (q) { const w = q.l.v[q.i]; $("knob").style.left = "clamp(15px, " + (q.l.X(q.i) / 10).toFixed(2) + "%, calc(100% - 15px))";
    $("spv").textContent = [MULTI ? "crack " + (q.l.ci + 1) : "", ANG ? (w == null ? "–" : Math.round(w) + "° " + AREF) : LEN ? ltext(q.l.ci) : U === "mm" ? fmt(w) : ""].filter(Boolean).join(" · "); };
  // the handle waits at the widest point, or where it was left
  let at = null, top = -1; LN.forEach(function (l) { l.v.forEach(function (w, i) { if (w != null && w > top) { top = w; at = {l: l, i: i, p: l.P[i]}; } }); });
  if (knobX !== null) { let bd = 1e9; LN.forEach(function (l) { l.P.forEach(function (_, i) { if (l.v[i] == null) return; const d = Math.abs(l.X(i) - knobX); if (d < bd) { bd = d; at = {l: l, i: i, p: l.P[i]}; } }); }); }
  if (at) put(at);
  let down = null;   // pressed and moved: the loupe runs along the cracks; a plain click flies to the point
  svg.onpointerdown = function (e) { down = e.clientX; try { svg.setPointerCapture(e.pointerId); } catch (err) {} };
  svg.onpointermove = function (e) { const q = pick(e); show(q); $("knob").classList.remove("hello"); knobX = q.l.X(q.i); if (down !== null && (down === true || Math.abs(e.clientX - down) > 4)) { down = true; openLens(q.p[0], q.p[1], null); } };
  svg.onpointerup = function (e) { const q = pick(e), drag = down === true; down = null; if (!drag) flyTo({x: q.p[0], y: q.p[1]}, 8); openLens(q.p[0], q.p[1], null); };
  svg.onpointercancel = function () { down = null; };
  svg.onpointerleave = function () { $("hov").style.display = "none"; };
  el.querySelectorAll("[data-at]").forEach(function (b) { b.onclick = function () { const d = marksNow().filter(function (x) { return x[0] === b.dataset.at; })[0]; if (!d || !d[2]) return;
    const w = d[0] === "max" ? "widest" : "narrowest"; let bd = 1e9; LN.forEach(function (l) { l.P.forEach(function (p, i) { const t = Math.hypot(p[0] - d[2].x, p[1] - d[2].y); if (l.v[i] != null && t < bd) { bd = t; at = {l: l, i: i, p: p}; } }); });
    put(at); knobX = at.l.X(at.i); $("knob").classList.remove("hello"); flyTo(d[2], 8); openLens(d[2].x, d[2].y, w, d[2] === C[w] ? null : d[2]); }; });
  el.querySelectorAll(".lane[data-ci]").forEach(function (b) { b.onclick = function () { const ci = +b.dataset.ci; sel = sel === ci ? -1 : ci; knobX = null; closeLens(); redraw(); }; });
  if ($("spall")) $("spall").onclick = function () { sel = -1; closeLens(); redraw(); }; }

function scalebar() { const px = W * s;   // screen px across the photo
  if (!C.mm_per_x) { $("scalev").style.display = "none"; return; } $("scalev").style.display = "";
  const per = px / C.mm_per_x;  // screen px per mm
  const nice = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000];
  let Ln = nice[0]; for (let i = 0; i < nice.length; i++) { if (nice[i] * per <= 130) Ln = nice[i]; }
  $("bar").style.width = Math.max(8, Ln * per) + "px"; $("scalet").textContent = "≈ " + (Ln >= 1000 ? Ln / 1000 + " m" : Ln + " mm"); }

// pointer: drag to move, pinch to zoom; a click picks a crack and opens the loupe; in edit mode, drawing
const ptr = new Map(); let moved = 0, pinch = null, lensDrag = false;
stage.addEventListener("pointerdown", function (e) { v.focus({preventScroll: true}); stage.setPointerCapture(e.pointerId); ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0;
  if (tool && ptr.size === 1) { $("drawhere").style.display = "none"; const b = stage.getBoundingClientRect(); drawing = {kind: tool, pts: [img(e.clientX - b.left, e.clientY - b.top)]}; return; }
  lensDrag = lens.contains(e.target) && !e.target.classList.contains("x");
  if (ptr.size === 2) { drawing = null; const a = Array.from(ptr.values()); pinch = {d: Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]), s: s}; }
  if (!lensDrag) stage.classList.add("drag"); $("hint").style.opacity = 0; $("drawhere").style.display = "none"; });
// D285: what can be clicked lights up under the mouse
stage.addEventListener("pointermove", function (e) { if (!ENG || ptr.size || tool || !HAS || e.pointerType === "touch" || lens.contains(e.target)) return; const b = stage.getBoundingClientRect(), p = img(e.clientX - b.left, e.clientY - b.top), ci = crackAt(p[0], p[1], 18);
  stage.classList.toggle("point", ci >= 0 || (edit && dfAt(p[0], p[1]) >= 0)); if (ci !== hot) { hot = ci; drawLines(); } });
stage.addEventListener("pointermove", function (e) { if (!ptr.has(e.pointerId)) return; const last = ptr.get(e.pointerId), dx = e.clientX - last[0], dy = e.clientY - last[1];
  ptr.set(e.pointerId, [e.clientX, e.clientY]); moved += Math.abs(dx) + Math.abs(dy);
  if (drawing) { const b = stage.getBoundingClientRect(); drawing.pts.push(img(e.clientX - b.left, e.clientY - b.top)); drawLines(); return; }
  if (ptr.size === 2 && pinch) { const a = Array.from(ptr.values()), d = Math.hypot(a[0][0] - a[1][0], a[0][1] - a[1][1]), b = stage.getBoundingClientRect();
    zoomAt(pinch.s * d / pinch.d / s, (a[0][0] + a[1][0]) / 2 - b.left, (a[0][1] + a[1][1]) / 2 - b.top, false); return; }
  if (lensDrag && lensAt) { lensAt.x += dx / (W * s); lensAt.y += dy / (H * s); lensAt.kind = null; lensAt.at = null; drawLens(); return; }
  tx += dx; ty += dy; apply(); });
function up(e) { if (!ptr.has(e.pointerId)) return; ptr.delete(e.pointerId); if (ptr.size < 2) pinch = null; stage.classList.remove("drag");
  if (drawing) { if (drawing.pts.length >= 3) { drawing.pts = drawing.pts.filter(function (_, i) { return i % 2 === 0 || i === drawing.pts.length - 1; })
      .map(function (p) { return [Math.round(p[0] * 1e5) / 1e5, Math.round(p[1] * 1e5) / 1e5]; }); added.push(drawing); order.push(["a"]); sent = false; saved = false; draft(); }
    drawing = null; redraw(); return; }
  if (moved < 6 && ptr.size === 0 && e.type === "pointerup" && !v.classList.contains("plain")) {
    if (e.target.classList && e.target.classList.contains("x")) { closeLens(); return; }
    if (lensDrag) return;
    const b = stage.getBoundingClientRect(), qq = img(e.clientX - b.left, e.clientY - b.top);
    if (qq[0] < 0 || qq[1] < 0 || qq[0] > 1 || qq[1] > 1) { closeLens(); return; }
    const ci = HAS ? crackAt(qq[0], qq[1], 18) : -1;
    if (edit && !tool) {  // D229: a tap takes a crack (or a spalling) away; a second tap brings it back
      if (ci >= 0) { if (removed.has(ci)) removed.delete(ci); else removed.add(ci); order.push(["c", ci]); }
      else { const di = dfAt(qq[0], qq[1]); if (di < 0) return; if (removedDf.has(di)) removedDf.delete(di); else removedDf.add(di); order.push(["d", di]); }
      sel = -1; sent = false; saved = false; hot = -1; draft(); redraw(); return; }
    if (ci < 0) { if (sel >= 0) { sel = -1; closeLens(); redraw(); return; } }
    else if (ci !== sel && (MULTI || edit)) { sel = ci; redraw(); }
    const n = nearest(qq[0], qq[1], 26); if (U === "mm" || n) openLens(n ? n[0] : qq[0], n ? n[1] : qq[1], null); }
  lensDrag = false; }
stage.addEventListener("pointerup", up); stage.addEventListener("pointercancel", up);
stage.addEventListener("dblclick", function (e) { const b = stage.getBoundingClientRect(); zoomAt(2.5, e.clientX - b.left, e.clientY - b.top, true); });
v.addEventListener("wheel", function (e) { if ($("panel").contains(e.target)) return; e.preventDefault(); const b = stage.getBoundingClientRect();
  if (lensAt && lens.contains(e.target)) { lensZ = Math.max(2, Math.min(12, lensZ * Math.exp(-e.deltaY * 0.002))); drawLens(); return; }
  zoomAt(Math.exp(-e.deltaY * 0.0018), e.clientX - b.left, e.clientY - b.top, false); }, {passive: false});
v.addEventListener("keydown", function (e) { if (ENG) { const t = TOOLS.filter(function (x) { return x[2].toLowerCase() === e.key.toLowerCase(); })[0];
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { undo(); e.preventDefault(); return; } if (e.ctrlKey || e.metaKey) return;
    if (t) { solo(false); pickTool(t[0]); return; } if (e.key.toLowerCase() === "f") { $("solo").click(); return; } if (e.key.toLowerCase() === "l") { $("tlay").click(); return; }
    if (e.key === "Escape" && v.classList.contains("plain")) { solo(false); return; } if (e.key === "Escape" && edit) { pickTool("look"); return; } }
  const st = 70, k = e.key, c = [stage.clientWidth / 2, stage.clientHeight / 2];
  if (k === "ArrowLeft") { tx += st; apply(); } else if (k === "ArrowRight") { tx -= st; apply(); } else if (k === "ArrowUp") { ty += st; apply(); }
  else if (k === "ArrowDown") { ty -= st; apply(); } else if (k === "+" || k === "=") zoomAt(1.5, c[0], c[1], true); else if (k === "-") zoomAt(1 / 1.5, c[0], c[1], true);
  else if (k === "0") fit(true); else if (k === "Escape") { closeLens(); if (sel >= 0) { sel = -1; redraw(); } } else return; e.preventDefault(); });
$("zin").onclick = function () { zoomAt(1.6, stage.clientWidth / 2, stage.clientHeight / 2, true); };
$("zout").onclick = function () { zoomAt(1 / 1.6, stage.clientWidth / 2, stage.clientHeight / 2, true); };
$("fit").onclick = function () { closeLens(); fit(true); };
$("tlay").onclick = function () { const p = $("panel"), open = p.style.display !== "block"; p.style.display = open ? "block" : "none"; this.classList.toggle("on", open); panel(); };
// D285: "Photo only" takes every mark off the photo and puts it back; choosing a tool, a crack or the slider puts it back too
function solo(on) { if (on) { if (edit) pickTool("look"); closeLens(); } v.classList.toggle("plain", on); const b = $("solo"); b.classList.toggle("on", on); b.setAttribute("aria-pressed", on);
  b.innerHTML = ico("solo") + "<span>" + (on ? "Show marks" : "Photo only") + "</span>"; b.title = on ? "Show the cracks and the labels again (F)" : "The original photo, nothing drawn on it (F)"; }
$("solo").onclick = function () { solo(!v.classList.contains("plain")); };
if (ENG) { solo(false); ["spark", "tedit", "tlay", "tl"].forEach(function (id) { $(id).addEventListener("pointerdown", function () { if (v.classList.contains("plain")) solo(false); }, true); }); try { const h = window.parent.document.documentElement, look = function () { v.classList.toggle("light", h.dataset.slMode !== "dark"); }; look(); new MutationObserver(look).observe(h, {attributes: true, attributeFilter: ["data-sl-mode"]}); } catch (err) {} }
["zin", "zout", "fit", "tlay", "solo", "tedit"].forEach(function (id) { $(id).addEventListener("pointerdown", function (e) { e.stopPropagation(); }); });
["tl", "spark", "panel", "alert", "editbar"].forEach(function (id) { $(id).addEventListener("pointerdown", function (e) { e.stopPropagation(); }); });
window.addEventListener("resize", function () { fit(false); alertBar(); });
if (window.ResizeObserver) new ResizeObserver(function () { if (W <= 1) return; const z = s / s0; const sw = stage.clientWidth, sh = stage.clientHeight; s0 = Math.min(sw / W, sh / H); if (Math.abs(z - 1) < 0.02) fit(false); else apply(); }).observe(stage);  // D132: the bars around the photo change its room
setTimeout(function () { $("hint").style.opacity = 0; }, 4500);
})();
</script></body></html>"""


def viewer_html(photo: bytes, data: dict | None, mask: bytes | None = None, engineer: bool = True,
                corrected: dict | None = None, words: dict | None = None) -> str:
    """The viewer for one crack: the photo (JPEG), the crack's numbers (view_data) and, optionally, the model's red mask.
    engineer=False is the resident's phone (review 26 Nov 2026): no corrections and no unusual-surface layer; those
    are the expert's, on the wall. Only numbers go into the script; '</' is escaped so no text in the data can end
    it early."""
    b64 = lambda b: "data:image/jpeg;base64," + base64.b64encode(b).decode()  # noqa: E731
    if data is not None or corrected or not engineer:
        data = {**(data or {}), "engineer": engineer, "corrected": corrected}
    if words:
        data = {**(data or {}), "words": words}  # the resident's language for the chips and labels
    return (PAGE.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))
            .replace("__PHOTO__", b64(photo)).replace("__MASK__", b64(mask) if mask else ""))
