"""Building facts from OpenStreetMap for one place: checked fields only, never free text.
Spec: spec/features/mcp_building_data.md. Outside data is untrusted (AGENTS.md rule 8): only validated numbers and
words from fixed lists leave this module; names, addresses and any other tag text are dropped.
"""

import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

OVERPASS_URL = os.environ.get("SECOND_LOOK_OVERPASS_URL", "https://overpass-api.de/api/interpreter")
OSM_API_URL = os.environ.get("SECOND_LOOK_OSM_API_URL", "https://api.openstreetmap.org/api/0.6/map.json")
FALLBACK_RADIUS_MAX = 60  # metres: the OSM API is for editing, so the fallback asks only for a small box
USER_AGENT = "SecondLook-studio-prototype/0.1 (IAAC research project; building context for crack triage)"
TIMEOUT_S = 25
NEAR_TIMEOUT_S = 8  # the resident waits on the globe: a slow Overpass gives way to the OSM API (fast for a small box)
MIN_SPACING_S = 1.0  # at most one request per second to the public server
CACHE_TTL_S = 3600
RADIUS_MIN, RADIUS_MAX, RADIUS_DEFAULT = 1, 200, 30  # metres

SOURCE = {"name": "OpenStreetMap contributors", "licence": "ODbL 1.0", "url": "https://www.openstreetmap.org/copyright"}
NOT_IN_OSM = ["added_floors", "changed", "open_ground_floor", "occupants"]  # the building case asks these; OSM never has them
FIELDS = ("storeys", "year_built", "building_type", "material", "height_m", "footprint_m2")

BUILDING_TYPES = {"apartments", "residential", "house", "detached", "terrace", "commercial", "retail", "industrial",
                  "office", "school", "hospital", "church", "garage", "warehouse"}
MATERIALS = {"concrete", "brick", "cement_block", "stone", "wood", "steel", "metal", "glass", "adobe"}

_cache: dict[tuple, tuple[float, dict]] = {}
_last_request = [0.0]


# ---------- tag checks: a value passes only in a form we know ----------

def parse_levels(raw) -> int | None:
    """building:levels: a whole number from 1 to 200; '5;6', 'five' and '500' are unknown."""
    if not isinstance(raw, str) or not re.fullmatch(r"\s*\d{1,3}(\.0)?\s*", raw):
        return None
    n = int(float(raw))
    return n if 1 <= n <= 200 else None


def parse_year(raw, this_year: int | None = None) -> tuple[int | None, bool]:
    """start_date -> (year, approximate). 'YYYY', 'YYYY-MM' and 'YYYY-MM-DD' are exact; '~YYYY' and 'YYYYs' are approximate."""
    this_year = this_year or datetime.now(timezone.utc).year
    if not isinstance(raw, str):
        return None, False
    s = raw.strip()
    m = re.fullmatch(r"(~)?(\d{4})(s)?|(\d{4})-\d{2}(-\d{2})?", s)
    if not m:
        return None, False
    year = int(m.group(2) or m.group(4))
    if not 1000 <= year <= this_year:
        return None, False
    return year, bool(m.group(1) or m.group(3))


def clean_type(raw) -> str | None:
    if not isinstance(raw, str) or raw.strip() == "" or raw.strip() == "yes":
        return None
    word = raw.strip().lower()
    return word if word in BUILDING_TYPES else "other"


def clean_material(raw) -> str | None:
    if not isinstance(raw, str) or ";" in raw or raw.strip() == "":
        return None
    word = raw.strip().lower()
    return word if word in MATERIALS else "other"


def parse_height(raw) -> float | None:
    """height: metres, '12', '12.5' or '12 m'; 1 to 1000 m."""
    if not isinstance(raw, str):
        return None
    m = re.fullmatch(r"\s*(\d{1,4}(?:\.\d{1,2})?)\s*(m)?\s*", raw)
    if not m:
        return None
    h = float(m.group(1))
    return h if 1 <= h <= 1000 else None


# ---------- geometry on a local flat projection (metres around the query point) ----------

def to_xy(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, float]:
    return ((lon - lon0) * math.cos(math.radians(lat0)) * 111_320.0, (lat - lat0) * 110_540.0)


def polygon_area_m2(xy: list[tuple[float, float]]) -> float:
    s = 0.0
    for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def point_in_polygon(px: float, py: float, xy: list[tuple[float, float]]) -> bool:
    inside = False
    for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]):
        if (y1 > py) != (y2 > py) and px < (x2 - x1) * (py - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def distance_to_polygon_m(px: float, py: float, xy: list[tuple[float, float]]) -> float:
    best = math.inf
    for (x1, y1), (x2, y2) in zip(xy, xy[1:] + xy[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)))
    return best


def outline_xy(element: dict, lat: float, lon: float) -> list[tuple[float, float]] | None:
    """The way's outline in metres around (lat, lon); None when the answer has no usable geometry."""
    try:
        pts = [to_xy(lat, lon, float(g["lat"]), float(g["lon"])) for g in element["geometry"]]
    except (KeyError, TypeError, ValueError):
        return None
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    return pts if len(pts) >= 3 else None


def select_building(elements: list[dict], lat: float, lon: float) -> tuple[dict, str, float] | None:
    """The outline that contains the point; otherwise the nearest. -> (element, 'contains' | 'nearest', metres)."""
    nearest = None
    for el in elements:
        if not isinstance(el, dict) or el.get("type") not in ("way", "relation"):
            continue
        xy = outline_xy(el, lat, lon)
        if xy is None:
            continue
        if point_in_polygon(0.0, 0.0, xy):
            return el, "contains", 0.0
        d = distance_to_polygon_m(0.0, 0.0, xy)
        if nearest is None or d < nearest[2]:
            nearest = (el, "nearest", d)
    return nearest


# ---------- the answer ----------

def summarise(element: dict, lat: float, lon: float, match: str, distance_m: float, queried: str,
              this_year: int | None = None) -> dict:
    """Checked fields only. The element's tags are read here and nowhere else; no tag text is copied into the answer."""
    tags = element.get("tags") if isinstance(element.get("tags"), dict) else {}
    year, approximate = parse_year(tags.get("start_date"), this_year)
    xy = outline_xy(element, lat, lon)
    facts = {"storeys": parse_levels(tags.get("building:levels")),
             "year_built": year,
             "building_type": clean_type(tags.get("building")),
             "material": clean_material(tags.get("building:material")),
             "height_m": parse_height(tags.get("height")),
             "footprint_m2": round(polygon_area_m2(xy), 1) if xy else None}
    osm_id = element.get("id")
    return {"found": True,
            "osm": {"type": "relation" if element.get("type") == "relation" else "way",
                    "id": osm_id if isinstance(osm_id, int) else None},
            "match": match, "distance_m": round(distance_m, 1),
            "facts": {**facts, "year_approximate": approximate if year is not None else False},
            "unknown": [k for k in FIELDS if facts[k] is None],
            "not_in_osm": NOT_IN_OSM, "trust": "context_only", "source": SOURCE, "queried": queried}


def not_found(reason: str, queried: str, extra: dict | None = None) -> dict:
    return {"found": False, "reason": reason, "trust": "context_only", "source": SOURCE, "queried": queried, **(extra or {})}


def build_query(lat: float, lon: float, radius_m: int) -> str:
    return f'[out:json][timeout:{TIMEOUT_S}];way(around:{int(radius_m)},{lat:.6f},{lon:.6f})["building"];out tags geom;'


def build_near_query(lat: float, lon: float, radius_m: int) -> str:
    """D174: the buildings and their mapped parts (building:part, often where the floors are tagged)."""
    a = f"around:{int(radius_m)},{lat:.6f},{lon:.6f}"
    return f'[out:json][timeout:{NEAR_TIMEOUT_S}];(way({a})["building"];way({a})["building:part"];);out tags geom;'


def floors_of(tags: dict) -> tuple[int | None, int | None]:
    """D174: the floors above ground (building:levels plus the floors in the roof, roof:levels) and under it."""
    levels = parse_levels(tags.get("building:levels"))
    roof = parse_levels(tags.get("roof:levels")) or 0
    return (levels + roof if levels else None), parse_levels(tags.get("building:levels:underground"))


def _centre(xy: list) -> tuple[float, float]:
    return sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy)


def _tls():
    """Certificates from certifi when installed: the python.org build on macOS ships without system certificates,
    so every HTTPS request failed there (live check, 11 Nov 2026)."""
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def fetch_overpass(query: str, url: str | None = None, timeout: float = TIMEOUT_S) -> dict:
    """POST one query to the Overpass API, at most one request per second."""
    wait = MIN_SPACING_S - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    _last_request[0] = time.monotonic()
    req = urllib.request.Request(url or OVERPASS_URL, data=urllib.parse.urlencode({"data": query}).encode("utf-8"),
                                 headers={"User-Agent": USER_AGENT}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        return json.loads(r.read().decode("utf-8"))


def fetch_osm_api(lat: float, lon: float, radius_m: int, url: str | None = None, timeout: float = TIMEOUT_S) -> dict:
    """Fallback when Overpass fails (11 Nov 2026: all public Overpass servers at capacity): the official OSM API's
    map call for a small box around the point, at most one request per second."""
    r = min(int(radius_m), FALLBACK_RADIUS_MAX)
    dlat = r / 111_320.0
    dlon = r / (111_320.0 * max(0.01, math.cos(math.radians(lat))))
    bbox = f"{lon - dlon:.6f},{lat - dlat:.6f},{lon + dlon:.6f},{lat + dlat:.6f}"
    wait = MIN_SPACING_S - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    _last_request[0] = time.monotonic()
    req = urllib.request.Request(f"{url or OSM_API_URL}?bbox={bbox}", headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as resp:  # noqa: S310 (a fixed https endpoint)
        return json.loads(resp.read().decode("utf-8"))


def from_osm_api(data: dict) -> list[dict]:
    """The OSM API's answer in Overpass's shape: buildings with their outline as lat/lon points. A building mapped as
    a multipolygon relation gets the outline of its largest outer way. Tags are passed on unread (summarise checks
    them)."""
    elements = data.get("elements", []) if isinstance(data, dict) else []
    nodes = {e["id"]: e for e in elements if isinstance(e, dict) and e.get("type") == "node" and "lat" in e}
    ways = {e["id"]: e for e in elements if isinstance(e, dict) and e.get("type") == "way"}

    def geometry(way: dict) -> list[dict]:
        return [{"lat": nodes[n]["lat"], "lon": nodes[n]["lon"]} for n in way.get("nodes", []) if n in nodes]

    out = []
    for w in ways.values():
        if "building" in (w.get("tags") or {}):
            out.append({"type": "way", "id": w["id"], "tags": w["tags"], "geometry": geometry(w)})
    for rel in (e for e in elements if isinstance(e, dict) and e.get("type") == "relation"):
        if "building" not in (rel.get("tags") or {}):
            continue
        outers = [geometry(ways[m["ref"]]) for m in rel.get("members", [])
                  if m.get("type") == "way" and m.get("role") == "outer" and m.get("ref") in ways]
        outers = [g for g in outers if len(g) >= 3]
        if outers:
            out.append({"type": "relation", "id": rel["id"], "tags": rel["tags"], "geometry": max(outers, key=len)})
    return out


def check_input(lat, lon, radius_m) -> str | None:
    """None when the input is fine, else a message that names the field."""
    for name, value, lo, hi in (("lat", lat, -90, 90), ("lon", lon, -180, 180), ("radius_m", radius_m, RADIUS_MIN, RADIUS_MAX)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not lo <= value <= hi:
            return f"{name} must be a number from {lo} to {hi}"
    return None


def building_at(lat: float, lon: float, radius_m: int = RADIUS_DEFAULT, fetch=None, now=None,
                fetch_fallback=None) -> dict:
    """The facts of the building at a place, or why there are none. Never raises. Overpass first; when it fails,
    the official OSM API (fetch_fallback(lat, lon, radius_m); by default only when fetch is the real one)."""
    queried = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bad = check_input(lat, lon, radius_m)
    if bad:
        return not_found("bad_input", queried, {"message": bad})
    key = (round(lat, 5), round(lon, 5), int(radius_m))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL_S:
        return hit[1]
    fallback = fetch_fallback if fetch_fallback is not None else (fetch_osm_api if fetch is None else None)
    try:
        data = (fetch or fetch_overpass)(build_query(lat, lon, int(radius_m)))
        if not isinstance(data, dict):
            raise ValueError("the answer is not a JSON object")
        elements = data.get("elements", [])
        if not isinstance(elements, list):
            raise ValueError("elements is not a list")
        chosen, via = select_building(elements, lat, lon), "overpass"
    except Exception:  # network, timeout, bad JSON, a server error page: try the fallback, else unavailable
        if fallback is None:
            return not_found("unavailable", queried)
        try:
            chosen, via = select_building(from_osm_api(fallback(lat, lon, int(radius_m))), lat, lon), "osm_api"
        except Exception:  # noqa: BLE001  both routes failed
            return not_found("unavailable", queried)
    result = (not_found("no_building_within_radius", queried, {"via": via}) if chosen is None
              else {**summarise(chosen[0], lat, lon, chosen[1], chosen[2], queried), "via": via})
    _cache[key] = (time.monotonic(), result)
    return result


# ---------- for the building drawing (spec/features/building_builder.md): outlines and a typed address, numbers only ----------

NOMINATIM_URL = os.environ.get("SECOND_LOOK_NOMINATIM_URL", "https://nominatim.openstreetmap.org/search")
NOMINATIM_REVERSE_URL = os.environ.get("SECOND_LOOK_NOMINATIM_REVERSE_URL", "https://nominatim.openstreetmap.org/reverse")
NEAR_MAX = 60  # at most this many outlines leave the server
POINTS_MAX = 80  # and this many points each


def _wait() -> None:
    wait = MIN_SPACING_S - (time.monotonic() - _last_request[0])
    if wait > 0:
        time.sleep(wait)
    _last_request[0] = time.monotonic()


def _thin(xy: list) -> list:
    step = max(1, math.ceil(len(xy) / POINTS_MAX))
    return xy[::step]


def buildings_near(lat: float, lon: float, radius_m: int = 50, fetch=None, fetch_fallback=None, now=None) -> dict:
    """The outlines around a place, in metres east and north of it, each with its storeys when mapped. Numbers only.
    Never raises. "contains" marks the outline the point is in; they are sorted nearest first."""
    queried = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bad = check_input(lat, lon, radius_m)
    if bad:
        return not_found("bad_input", queried, {"message": bad})
    key = ("near", round(lat, 5), round(lon, 5), int(radius_m))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL_S:
        return hit[1]
    fallback = fetch_fallback if fetch_fallback is not None else (fetch_osm_api if fetch is None else None)
    try:
        q = build_near_query(lat, lon, int(radius_m))
        data = fetch(q) if fetch else fetch_overpass(q, timeout=NEAR_TIMEOUT_S)
        elements, via = data["elements"], "overpass"
        if not isinstance(elements, list):
            raise ValueError("elements is not a list")
    except Exception:  # noqa: BLE001  any failure: the fallback, else unavailable
        if fallback is None:
            return not_found("unavailable", queried)
        try:
            elements, via = from_osm_api(fallback(lat, lon, int(radius_m))), "osm_api"
        except Exception:  # noqa: BLE001
            return not_found("unavailable", queried)
    parts = []  # D174: (centre, floors above, under) of each mapped building part
    for el in elements:
        tags = el.get("tags") if isinstance(el, dict) and isinstance(el.get("tags"), dict) else {}
        if "building:part" in tags and "building" not in tags:
            xy = outline_xy(el, lat, lon)
            if xy is not None:
                parts.append((_centre(xy), *floors_of(tags)))
    out = []
    for el in elements:
        if not isinstance(el, dict) or el.get("type") not in ("way", "relation"):
            continue
        xy = outline_xy(el, lat, lon)
        if xy is None or any(not math.isfinite(v) or abs(v) > 2000 for pt in xy for v in pt):
            continue
        tags = el.get("tags") if isinstance(el.get("tags"), dict) else {}
        if "building" not in tags:
            continue
        inside = point_in_polygon(0.0, 0.0, xy)
        storeys, under = floors_of(tags)
        mine = [p for p in parts if point_in_polygon(p[0][0], p[0][1], xy)]
        if storeys is None and any(p[1] for p in mine):  # the tallest of its parts
            storeys = max(p[1] for p in mine if p[1])
        if under is None and any(p[2] for p in mine):
            under = max(p[2] for p in mine if p[2])
        out.append({"outline": [[round(x, 2), round(y, 2)] for x, y in _thin(xy)], "contains": inside,
                    "distance_m": 0.0 if inside else round(distance_to_polygon_m(0.0, 0.0, xy), 1),
                    "storeys": storeys, "underground": under,
                    "height_m": parse_height(tags.get("height")),  # D172: the floors from the height, when no storeys
                    "year_built": parse_year(tags.get("start_date"))[0],
                    "footprint_m2": round(polygon_area_m2(xy), 1)})
    out.sort(key=lambda b: b["distance_m"])
    result = ({"found": True, "buildings": out[:NEAR_MAX], "trust": "context_only", "source": SOURCE, "queried": queried,
               "via": via} if out else not_found("no_building_within_radius", queried, {"via": via}))
    _cache[key] = (time.monotonic(), result)
    return result


def fetch_nominatim(text: str, timeout: float = 12) -> list:
    """One search of a typed address on OpenStreetMap's own search service; the text is not kept."""
    _wait()
    url = NOMINATIM_URL + "?" + urllib.parse.urlencode({"q": text, "format": "json", "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "building-outline-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        return json.loads(r.read().decode("utf-8"))


PHOTON_URL = os.environ.get("SECOND_LOOK_PHOTON_URL", "https://photon.komoot.io/api/")


def fetch_photon(text: str, timeout: float = 10) -> list:
    """The same search on Photon (komoot, OpenStreetMap data), when OpenStreetMap's own is down; as Nominatim's list."""
    url = PHOTON_URL + "?" + urllib.parse.urlencode({"q": text, "limit": 1})
    req = urllib.request.Request(url, headers={"User-Agent": "building-outline-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        feats = json.loads(r.read().decode("utf-8")).get("features") or []
    return [{"lat": f["geometry"]["coordinates"][1], "lon": f["geometry"]["coordinates"][0]} for f in feats[:1]]


def fetch_address(text: str) -> list:
    """Luis, 14 Dec 2026: OpenStreetMap's search can hang for a while: once more with a short wait, then Photon."""
    for f in (lambda t: fetch_nominatim(t, timeout=8), lambda t: fetch_nominatim(t, timeout=8), fetch_photon):
        try:
            return f(text)
        except Exception:  # noqa: BLE001  the next one
            continue
    raise OSError("no address search answered")


def find_place(text: str, fetch=None, now=None) -> dict:
    """A typed address -> its latitude and longitude, nothing else. Never raises; the text is neither kept nor returned."""
    queried = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not isinstance(text, str) or not 3 <= len(text.strip()) <= 200:
        return not_found("bad_input", queried, {"message": "text must have 3 to 200 characters"})
    try:
        hits = (fetch or fetch_address)(text.strip())
        lat, lon = float(hits[0]["lat"]), float(hits[0]["lon"])
    except IndexError:
        return not_found("no_such_place", queried)
    except Exception:  # noqa: BLE001
        return not_found("unavailable", queried)
    if check_input(lat, lon, 1):
        return not_found("no_such_place", queried)
    return {"found": True, "lat": round(lat, 6), "lon": round(lon, 6), "trust": "context_only", "source": SOURCE,
            "queried": queried}


def fetch_country(lat: float, lon: float, timeout: float = 12) -> dict:
    """One reverse search at country level (zoom 3) on OpenStreetMap's own search service."""
    _wait()
    url = NOMINATIM_REVERSE_URL + "?" + urllib.parse.urlencode({"lat": f"{lat:.4f}", "lon": f"{lon:.4f}", "zoom": 3,
                                                                "format": "json", "accept-language": "en"})
    req = urllib.request.Request(url, headers={"User-Agent": "building-outline-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        return json.loads(r.read().decode("utf-8"))


def country_at(lat: float, lon: float, fetch=None, now=None) -> dict:
    """D172: the country of a place, as its ISO 3166-1 alpha-2 code only (for the average household size). Never raises."""
    queried = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bad = check_input(lat, lon, 1)
    if bad:
        return not_found("bad_input", queried, {"message": bad})
    key = ("country", round(lat, 2), round(lon, 2))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL_S:
        return hit[1]
    try:
        code = str(((fetch or fetch_country)(lat, lon).get("address") or {}).get("country_code") or "").upper()
    except Exception:  # noqa: BLE001
        return not_found("unavailable", queried)
    if not (len(code) == 2 and code.isalpha() and code.isascii()):
        return not_found("no_country", queried)
    result = {"found": True, "country_code": code, "trust": "context_only", "source": SOURCE, "queried": queried}
    _cache[key] = (time.monotonic(), result)
    return result


# ---------- D181: what is around the chosen building, for the drawing's "Around" questions, numbers and kinds only ----------

AROUND_RADIUS_M = 120
AROUND_TIMEOUT_S = 20  # the public Overpass server took 25 to 60 s on 3 Dec 2026: after this, the OSM API's small box
AROUND_MAX, AROUND_POINTS = 120, 60  # at most this many features leave the server, this many points each
BIG_ROADS = {"motorway", "trunk", "primary", "secondary", "motorway_link", "trunk_link", "primary_link", "secondary_link"}
NOT_A_STREET = {"proposed", "construction", "abandoned", "platform", "raceway", "bus_stop", "corridor", "elevator"}
RAILS = {"rail", "subway", "light_rail", "tram", "narrow_gauge", "monorail"}
WATERWAYS = {"river", "stream", "canal"}


def kinds_of(tags: dict) -> list[str]:
    """The drawing's answers a mapped feature stands for (builder_art.js NEARS keys, plus "street" for any way people
    walk or drive on, which gives the street side). Informal lanes are often footways or paths: they count as streets."""
    out = []
    hw = tags.get("highway")
    if hw and hw not in NOT_A_STREET and tags.get("area") != "yes" and tags.get("tunnel") not in ("yes", "building_passage"):
        out.append("street")
        if hw in BIG_ROADS:
            out.append("road")
    if tags.get("waterway") in WATERWAYS or tags.get("natural") in ("water", "coastline", "bay") or tags.get("water"):
        out.append("river")
    if tags.get("railway") in RAILS and tags.get("tunnel") != "yes":
        out.append("rail")
    landuse = tags.get("landuse")
    if landuse == "construction":
        out.append("site")
    if landuse == "industrial" or tags.get("man_made") == "works":
        out.append("factory")
    if landuse in ("farmland", "meadow", "grass", "orchard") or tags.get("natural") == "grassland":
        out.append("field")
    if tags.get("natural") in ("tree", "tree_row", "wood") or landuse == "forest":
        out.append("trees")
    if tags.get("natural") == "wetland":  # D240: soft ground for question 2 (terrain.py)
        out.append("wet")
    if landuse == "landfill" or tags.get("man_made") == "spoil_heap":
        out.append("fill")
    if tags.get("natural") in ("cliff", "earth_bank") or tags.get("man_made") == "embankment":
        out.append("cliff")
    return out


def build_around_query(lat: float, lon: float, radius_m: int) -> str:
    a = f"around:{int(radius_m)},{lat:.6f},{lon:.6f}"
    return (f'[out:json][timeout:{AROUND_TIMEOUT_S}];('
            f'way({a})["highway"];way({a})["waterway"];way({a})["natural"~"^(water|coastline|bay|tree_row|wood|grassland|wetland|cliff|earth_bank)$"];way({a})["man_made"~"^(embankment|spoil_heap)$"];'
            f'relation({a})["natural"="water"];way({a})["railway"];way({a})["landuse"~"^(construction|industrial|farmland|'
            f'meadow|grass|orchard|forest|landfill)$"];way({a})["man_made"="works"];node({a})["natural"="tree"];);out tags geom;')


def _lines(el: dict, lat: float, lon: float) -> list:
    """Each piece of a feature as a list of points in metres around (lat, lon); a tree is one point."""
    def pts(geom):
        try:
            return [to_xy(lat, lon, float(g["lat"]), float(g["lon"])) for g in geom]
        except (KeyError, TypeError, ValueError):
            return []
    if el.get("type") == "node":
        try:
            return [[to_xy(lat, lon, float(el["lat"]), float(el["lon"]))]]
        except (KeyError, TypeError, ValueError):
            return []
    if el.get("type") == "relation":
        return [p for m in el.get("members") or [] if isinstance(m, dict) for p in [pts(m.get("geometry") or [])] if p]
    p = pts(el.get("geometry") or [])
    return [p] if p else []


def around_features(lat: float, lon: float, radius_m: int = AROUND_RADIUS_M, fetch=None, fetch_fallback=None,
                    now=None) -> dict:
    """The streets, water, railways, land uses and trees around a place, in metres east and north of it, each with
    the drawing's kinds and whether it is an area. No names, no tags, no free text. Never raises."""
    queried = (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")
    bad = check_input(lat, lon, radius_m)
    if bad:
        return not_found("bad_input", queried, {"message": bad})
    key = ("around", round(lat, 5), round(lon, 5), int(radius_m))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL_S:
        return hit[1]
    try:
        q = build_around_query(lat, lon, int(radius_m))
        elements = (fetch(q) if fetch else fetch_overpass(q, timeout=AROUND_TIMEOUT_S))["elements"]
        if not isinstance(elements, list):
            raise ValueError("elements is not a list")
    except Exception:  # noqa: BLE001  the OSM API's box (60 m), unless a test gave its own fetch
        try:
            if fetch is not None and fetch_fallback is None:
                raise ValueError("no fallback")
            elements = around_from_osm_api((fetch_fallback or fetch_osm_api)(lat, lon, int(radius_m)))
        except Exception:  # noqa: BLE001
            return not_found("unavailable", queried)
    out = []
    for el in elements:
        if not isinstance(el, dict):
            continue
        tags = el.get("tags") if isinstance(el.get("tags"), dict) else {}
        kinds = kinds_of(tags)
        if not kinds:
            continue
        for line in _lines(el, lat, lon):
            if any(not math.isfinite(v) or abs(v) > 5000 for pt in line for v in pt):
                continue
            closed = len(line) > 3 and line[0] == line[-1] and "street" not in kinds
            out.append({"kinds": kinds, "area": closed,
                        "points": [[round(x, 2), round(y, 2)] for x, y in (line[:-1] if closed else line)][::max(1, math.ceil(len(line) / AROUND_POINTS))]})
    result = {"found": True, "features": out[:AROUND_MAX], "trust": "context_only", "source": SOURCE, "queried": queried}
    _cache[key] = (time.monotonic(), result)
    return result


def around_from_osm_api(data: dict) -> list[dict]:
    """The OSM API's answer in Overpass's shape for the around query: the tagged ways, trees and water relations that
    kinds_of knows, with their points as lat/lon."""
    elements = data.get("elements", []) if isinstance(data, dict) else []
    nodes = {e["id"]: e for e in elements if isinstance(e, dict) and e.get("type") == "node" and "lat" in e}
    ways = {e["id"]: e for e in elements if isinstance(e, dict) and e.get("type") == "way"}

    def geometry(way: dict) -> list[dict]:
        return [{"lat": nodes[n]["lat"], "lon": nodes[n]["lon"]} for n in way.get("nodes", []) if n in nodes]
    out = [{"type": "node", "lat": n["lat"], "lon": n["lon"], "tags": n["tags"]} for n in nodes.values()
           if isinstance(n.get("tags"), dict) and kinds_of(n["tags"])]
    out += [{"type": "way", "tags": w["tags"], "geometry": geometry(w)} for w in ways.values()
            if isinstance(w.get("tags"), dict) and kinds_of(w["tags"])]
    for rel in (e for e in elements if isinstance(e, dict) and e.get("type") == "relation"):
        if isinstance(rel.get("tags"), dict) and kinds_of(rel["tags"]):
            out.append({"type": "relation", "tags": rel["tags"], "members": [
                {"geometry": geometry(ways[m["ref"]])} for m in rel.get("members", [])
                if m.get("type") == "way" and m.get("ref") in ways]})
    return out
