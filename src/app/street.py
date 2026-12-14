"""Google Street View near the chosen building, to show the resident only (D179).

Once the resident has confirmed their building on the map, the server asks Google for the nearest outdoor street
panorama (Street View Static API, metadata first, which is free) and takes one picture from it, turned towards the
building. The phone shows it beside "Which side is the street?" and "What is around the building?", so the resident
recognises the place. Nothing is read out of the picture: no answer is filled from it and no level moves (Google's
terms do not allow extracting data from it; rules 5, 6 and 8). It needs GOOGLE_MAPS_API_KEY (never committed);
without it, or where Google has no panorama, there is no picture and nothing else changes. The picture is not kept
on disk and never reaches the expert's wall. Only the building's coordinates leave the server, as for the map."""

from __future__ import annotations

import base64
import json
import math
import os
import urllib.parse

META = "https://maps.googleapis.com/maps/api/streetview/metadata"
IMAGE = "https://maps.googleapis.com/maps/api/streetview"
RADIUS_M = 60  # how far from the building a panorama may be
SIZE = "640x400"
FOV, PITCH = 90, 12  # wide enough for a building across the street, looking slightly up
_cache: dict = {}


def bearing(lat0: float, lon0: float, lat1: float, lon1: float) -> float:
    """Degrees clockwise from north, from the first point to the second."""
    p0, p1, dl = math.radians(lat0), math.radians(lat1), math.radians(lon1 - lon0)
    y = math.sin(dl) * math.cos(p1)
    x = math.cos(p0) * math.sin(p1) - math.sin(p0) * math.cos(p1) * math.cos(dl)
    return (math.degrees(math.atan2(y, x)) + 360) % 360


def _get(url: str, timeout: float = 10) -> bytes:
    from app.aerial import _get as get
    return get(url, timeout)


def view(lat, lon, key: str | None = None, get=None) -> dict | None:
    """{"src": a JPEG data URL, "heading", "date", "credit"} turned towards (lat, lon), or None: no key, no panorama
    near, or Google does not answer. Never raises."""
    key = os.environ.get("GOOGLE_MAPS_API_KEY") if key is None else key
    if not key:
        return None
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon) and -85 < lat < 85 and -180 <= lon <= 180):
        return None
    memo = (round(lat, 5), round(lon, 5))
    if memo in _cache:
        return _cache[memo]
    get = get or _get
    try:
        meta = json.loads(get(META + "?" + urllib.parse.urlencode({"location": f"{lat:.6f},{lon:.6f}", "radius": RADIUS_M,
                                                                     "source": "outdoor", "key": key})))
        if meta.get("status") != "OK" or not meta.get("pano_id"):
            return None
        loc = meta.get("location") or {}
        heading = round(bearing(float(loc["lat"]), float(loc["lng"]), lat, lon), 1)
        jpg = get(IMAGE + "?" + urllib.parse.urlencode({"pano": meta["pano_id"], "size": SIZE, "heading": heading,
                                                        "fov": FOV, "pitch": PITCH, "source": "outdoor", "key": key}))
        if not jpg.startswith(b"\xff\xd8"):
            return None
    except Exception:  # noqa: BLE001  no picture: the questions as before
        return None
    date = meta.get("date") if isinstance(meta.get("date"), str) else None
    credit = str(meta.get("copyright") or "© Google")[:80]
    out = {"src": "data:image/jpeg;base64," + base64.b64encode(jpg).decode("ascii"), "heading": heading,
           "date": date[:7] if date else None, "credit": credit}
    if len(_cache) > 32:
        _cache.clear()
    _cache[memo] = out
    return out
