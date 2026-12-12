"""The land under the chosen building, read from open data for the resident to confirm (D240): question 2, "Is the
building on a slope or a hill? What is the ground like?", comes pre-filled.

- How the land lies: from an elevation model, the Terrarium terrain tiles of Mapzen on AWS Open Data [158] (a blend of
  SRTM, GMTED, ETOPO1 and national models; about 30 m on the ground in most of the world). The height at the building
  and on a ring of eight points at RING_NEAR_M and RING_FAR_M gives flat, on a slope, cut into a hill, on the edge of a
  drop, or in a hollow.
- What the ground is: from OpenStreetMap (osm.around_features): a wetland, a landfill or open water close by means soft
  ground ("Soft: wet, or filled with rubble"); a mapped cliff or embankment close by backs up "the edge of a drop".

A 30 m model cannot see a 3 m cut behind a house: this is a suggestion, ticked as "from the map", and the resident keeps
or changes it. Context only (rule 8): it never lowers a level. Every threshold here is illustrative until calibrated.
"""

from __future__ import annotations

import io
import math
import time
import urllib.request

TILE_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"  # [158]
ZOOM = 15                # about 4.8 m a pixel at the equator; the data under it is about 30 m
RING_NEAR_M = 20         # assumption: the building's own plot
RING_FAR_M = 45          # assumption: the street and the plots next to it
FLAT_GRADE = 0.05        # illustrative until calibrated: under 5 % across 90 m reads as flat
STEP_M = 4.0             # illustrative: 4 m up or down within RING_NEAR_M is a cut or a drop
HOLLOW_M = 1.5           # illustrative: the ring this much higher on average, and higher on 6 of 8 sides, is a hollow
SOFT_M = {"wet": 60, "fill": 60, "river": 15}  # illustrative: how close a wetland, a landfill or water makes it soft
CLIFF_M = 25             # illustrative: a mapped cliff or embankment this close
TIMEOUT_S = 12
_tiles: dict = {}


def _fetch_tile(z: int, x: int, y: int):
    import ssl
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    from PIL import Image
    req = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": "SecondLook-studio-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_S, context=ctx) as r:  # noqa: S310 (a fixed https endpoint)
        return Image.open(io.BytesIO(r.read())).convert("RGB")


def _pixel(lat: float, lon: float, z: int = ZOOM) -> tuple[float, float]:
    n = 2 ** z * 256
    x = (lon + 180) / 360 * n
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n
    return x, y


def heights(lat: float, lon: float, offsets, fetch=None) -> list[float]:
    """Heights in metres at points east and north of a place (metres), read bilinearly from the tiles."""
    fetch = fetch or _fetch_tile
    out = []
    for dx, dy in offsets:
        la = lat + dy / 110540
        lo = lon + dx / (111320 * math.cos(math.radians(lat)))
        px, py = _pixel(la, lo)
        x0, y0 = math.floor(px - .5), math.floor(py - .5)
        fx, fy = px - .5 - x0, py - .5 - y0
        v = 0.0
        for ox, oy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            gx, gy = x0 + ox, y0 + oy
            key = (ZOOM, gx // 256, gy // 256)
            if key not in _tiles:
                _tiles[key] = fetch(*key)
            r, g, b = _tiles[key].getpixel((gx % 256, gy % 256))[:3]
            v += w * (r * 256 + g + b / 256 - 32768)
        out.append(v)
    return out


def lie(e0: float, near: list[float], far: list[float]) -> tuple[str, float]:
    """How the land lies from the height at the building and on two rings of eight (east, then anticlockwise):
    (answer, grade). The written rules, in order: a hollow, the edge of a drop, cut into a hill, a slope, flat."""
    grade = max(abs(far[i] - far[i + 4]) for i in range(4)) / (2 * RING_FAR_M)
    up = max(h - e0 for h in near)
    down = min(h - e0 for h in near)
    if sum(far) / len(far) - e0 > HOLLOW_M and sum(h > e0 + .5 for h in far) >= 6:
        return "low", grade
    if down <= -STEP_M and up < STEP_M / 2:
        return "top", grade
    if up >= STEP_M and down > -STEP_M / 2:
        return "cut", grade
    return ("slope" if grade >= FLAT_GRADE else "flat"), grade


def _near(features, kind: str, limit: float) -> bool:
    for f in features or []:
        if not isinstance(f, dict) or kind not in (f.get("kinds") or []):
            continue
        for p in f.get("points") or []:
            if isinstance(p, (list, tuple)) and len(p) == 2 and math.hypot(p[0], p[1]) <= limit:
                return True
    return False


def land(lat: float, lon: float, features=None, fetch=None) -> dict:
    """{"ground", "soil", "grade", "from"} for question 2, or {} when nothing can be read. Never raises."""
    out: dict = {}
    try:
        lat, lon = float(lat), float(lon)
        if not (math.isfinite(lat) and math.isfinite(lon) and abs(lat) < 85):
            return {}
    except (TypeError, ValueError):
        return {}
    ring = lambda r: [(r * math.cos(k * math.pi / 4), r * math.sin(k * math.pi / 4)) for k in range(8)]  # noqa: E731
    try:
        t0 = time.monotonic()
        h = heights(lat, lon, [(0, 0)] + ring(RING_NEAR_M) + ring(RING_FAR_M), fetch=fetch)
        ground, grade = lie(h[0], h[1:9], h[9:17])
        out.update(ground=ground, grade=round(grade, 3), elevation_m=round(h[0], 1), took_s=round(time.monotonic() - t0, 2))
        out["from"] = ["elevation"]
    except Exception:  # noqa: BLE001  no tiles: only what the map says
        pass
    feats = features or []
    if any(_near(feats, k, m) for k, m in SOFT_M.items()):
        out["soil"] = "fill"
        out.setdefault("from", []).append("osm")
    if _near(feats, "cliff", CLIFF_M) and out.get("ground") in (None, "slope", "top"):
        out["ground"] = "top"
        out.setdefault("from", []).append("osm")
    return out
