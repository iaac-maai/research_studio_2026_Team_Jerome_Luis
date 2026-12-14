"""The building seen from above (D172): an aerial photo of the place, under the map's outlines, on the phone only.

Fetched by the server, so the resident's phone talks to no one but the app; only the coordinates leave it, as they
already do for OpenStreetMap. With GOOGLE_MAPS_API_KEY set (never committed) it is Google's satellite view (Maps
Static API); without it, Esri World Imagery, free with its credit line. The photo is not kept and never reaches the
expert's wall (rule 9)."""

from __future__ import annotations

import base64
import io
import math
import os
import urllib.parse
import urllib.request

HALF_M = 80  # metres from the place to each edge of the photo
ZOOM = 19
ESRI = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
ESRI_CREDIT = "Aerial photo: Esri, Maxar, Earthstar Geographics and the GIS user community"
GOOGLE = "https://maps.googleapis.com/maps/api/staticmap"
GOOGLE_CREDIT = "Aerial photo: Google, imagery providers"
UA = {"User-Agent": "building-outline-prototype/0.1"}
_cache: dict = {}


def metres_per_pixel(lat: float, zoom: int = ZOOM) -> float:
    """Web Mercator at 256-pixel tiles."""
    return 156543.03392 * math.cos(math.radians(lat)) / 2 ** zoom


def _get(url: str, timeout: float = 10) -> bytes:
    from mcp_osm.osm import _tls
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout, context=_tls()) as r:  # noqa: S310
        return r.read()


def _tile_xy(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    n = 2 ** zoom
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    return (lon + 180) / 360 * n, y


def _esri(lat: float, lon: float, get) -> tuple:
    from PIL import Image
    mpp = metres_per_pixel(lat)
    half = math.ceil(HALF_M / mpp)  # pixels
    fx, fy = _tile_xy(lat, lon, ZOOM)
    px, py = fx * 256, fy * 256
    x0, y0, x1, y1 = int((px - half) // 256), int((py - half) // 256), int((px + half) // 256), int((py + half) // 256)
    canvas = Image.new("RGB", ((x1 - x0 + 1) * 256, (y1 - y0 + 1) * 256))
    for tx in range(x0, x1 + 1):
        for ty in range(y0, y1 + 1):
            tile = Image.open(io.BytesIO(get(ESRI.format(z=ZOOM, x=tx, y=ty)))).convert("RGB")
            canvas.paste(tile, ((tx - x0) * 256, (ty - y0) * 256))
    cx, cy = px - x0 * 256, py - y0 * 256
    return canvas.crop((round(cx - half), round(cy - half), round(cx + half), round(cy + half))), half * mpp, ESRI_CREDIT


def _google(lat: float, lon: float, key: str, get) -> tuple:
    from PIL import Image
    side = 640  # the largest free size; scale 2 doubles the pixels, not the area
    url = GOOGLE + "?" + urllib.parse.urlencode({"center": f"{lat:.6f},{lon:.6f}", "zoom": ZOOM, "size": f"{side}x{side}",
                                                 "scale": 2, "maptype": "satellite", "key": key})
    img = Image.open(io.BytesIO(get(url))).convert("RGB")
    return img, side / 2 * metres_per_pixel(lat), GOOGLE_CREDIT


def image(lat, lon, get=None, key: str | None = None) -> dict | None:
    """{"src": a JPEG data URL, "half_m": metres from the centre to each edge, "credit"}, or None when it fails."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(lat) and math.isfinite(lon) and -85 < lat < 85 and -180 <= lon <= 180):
        return None
    key = os.environ.get("GOOGLE_MAPS_API_KEY") if key is None else key
    memo = (round(lat, 5), round(lon, 5), bool(key))
    if memo in _cache:
        return _cache[memo]
    try:
        img, half_m, credit = _google(lat, lon, key, get or _get) if key else _esri(lat, lon, get or _get)
        img.thumbnail((720, 720))
        buf = io.BytesIO()
        img.save(buf, "JPEG", quality=72)
    except Exception:  # noqa: BLE001  no photo: the outlines alone, as before
        return None
    out = {"src": "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii"), "half_m": round(half_m, 2),
           "credit": credit}
    if len(_cache) > 64:
        _cache.clear()
    _cache[memo] = out
    return out
