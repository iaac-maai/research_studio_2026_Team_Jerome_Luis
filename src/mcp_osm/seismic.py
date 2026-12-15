"""The earthquake at a place, from its location and a date (D215): the hazard from the GEM Global Seismic Hazard Map
[148], and the earthquakes, aftershocks and history from the USGS catalogue [149]. Context only (rule 8): it may raise
the risk in the next earthquake, never lower anything, and never the level. Thresholds are illustrative until
calibrated. Only numbers leave this module: no place names or titles from the catalogue.
Spec: spec/features/seismic_context.md."""

from __future__ import annotations

import json
import math
import os
import struct
import time
import urllib.parse
import urllib.request
from datetime import date as Date, datetime, timedelta, timezone
from pathlib import Path

GRID = Path(__file__).resolve().parents[2] / "data" / "raw" / "gem_gshm" / "v2023_1_pga_475_rock_3min.tif"
HAZARD_SOURCE = {"name": "GEM Global Seismic Hazard Map v2023.1", "licence": "CC BY-NC-SA 4.0",
                 "url": "https://doi.org/10.5281/zenodo.8409647",
                 "what": "PGA on rock, 10% chance of being exceeded in 50 years (475 years)"}
USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
EVENT_SOURCE = {"name": "USGS earthquake catalogue (ComCat)", "licence": "public domain (U.S. Government)",
                "url": "https://earthquake.usgs.gov/fdsnws/event/1/"}
USER_AGENT = "second-look-research-prototype/0.1"
TIMEOUT_S = 20
CACHE_TTL_S = 3600

# all illustrative until calibrated (spec/features/seismic_context.md)
BANDS = ((0.08, "low"), (0.24, "moderate"), (0.40, "high"), (math.inf, "very high"))  # PGA in g, upper ends
RAISING_BANDS = {"high", "very high"}
EVENT_MIN_MAG, EVENT_RADIUS_KM, EVENT_DAYS = 4.5, 300, 730
STRONG = ((7.0, 200.0), (6.0, 80.0), (5.0, 30.0))  # (from magnitude, within km): strong near the place
AFTER_MIN_MAG, AFTER_RADIUS_KM, AFTER_DAYS = 4.0, 100, 30
HISTORY_MIN_MAG, HISTORY_RADIUS_KM, HISTORY_FROM = 5.0, 100, "1900-01-01"

_cache: dict = {}


# ---------- hazard: the GEM grid ----------

def _read_tags(f) -> dict:
    """The TIFF tags of the first image: {tag: (type, count, value or offset)}. Little-endian classic TIFF only."""
    head = f.read(8)
    if head[:4] != b"II*\x00":
        raise ValueError("not a little-endian classic TIFF")
    f.seek(struct.unpack("<I", head[4:8])[0])
    n = struct.unpack("<H", f.read(2))[0]
    tags = {}
    for _ in range(n):
        tag, typ, cnt, val = struct.unpack("<HHII", f.read(12))
        tags[tag] = (typ, cnt, val)
    return tags


def _doubles(f, entry) -> tuple:
    _, cnt, off = entry
    f.seek(off)
    return struct.unpack(f"<{cnt}d", f.read(8 * cnt))


def _layout(path: Path) -> dict:
    """Width, height, where each row starts, and the grid's corner and cell size, from the GeoTIFF's own tags.
    Only the layout GEM ships: uncompressed 64-bit floats, one row per strip, a geographic grid."""
    with open(path, "rb") as f:
        t = _read_tags(f)
        width, height = t[256][2], t[257][2]
        if t[258][2] != 64 or t[259][2] != 1 or t[339][2] != 3 or t[277][2] != 1:
            raise ValueError("unexpected TIFF layout")
        typ, cnt, off = t[273]
        if cnt != height or typ != 4:
            raise ValueError("expected one strip per row")
        f.seek(off)
        rows = struct.unpack(f"<{cnt}I", f.read(4 * cnt))
        scale, tie = _doubles(f, t[33550]), _doubles(f, t[33922])
    return {"width": width, "height": height, "rows": rows, "lon0": tie[3], "lat0": tie[4],
            "dlon": scale[0], "dlat": scale[1]}


_grid: dict = {}


def pga_at(lat: float, lon: float, path: Path | None = None) -> float | None:
    """The grid's PGA in g at the place; None outside the grid, at sea or where the map has no value."""
    path = Path(path or os.environ.get("SECOND_LOOK_GEM_GRID") or GRID)
    if not path.is_file():
        return None
    key = (str(path), path.stat().st_mtime)
    if _grid.get("key") != key:
        _grid.clear()
        _grid.update(key=key, g=_layout(path))
    g = _grid["g"]
    col = int(math.floor((lon - g["lon0"]) / g["dlon"]))
    row = int(math.floor((g["lat0"] - lat) / g["dlat"]))
    if not (0 <= col < g["width"] and 0 <= row < g["height"]):
        return None
    with open(path, "rb") as f:
        f.seek(g["rows"][row] + 8 * col)
        v = struct.unpack("<d", f.read(8))[0]
    if not math.isfinite(v) or v < 0 or v > 10:  # NaN at sea; GEM's no-data is the largest double
        return None
    return v


def band(pga: float | None) -> str | None:
    if pga is None:
        return None
    return next(words for top, words in BANDS if pga < top)


def hazard_at(lat: float, lon: float, path: Path | None = None) -> dict:
    """{"found", "pga_g", "band", "raises", "source"}; never raises."""
    try:
        pga = pga_at(lat, lon, path)
    except (OSError, ValueError, KeyError, struct.error):
        pga = None
    if pga is None:
        return {"found": False, "reason": "no_value_here_or_no_grid", "trust": "context_only", "source": HAZARD_SOURCE}
    b = band(pga)
    return {"found": True, "pga_g": round(pga, 3), "band": b, "raises": b in RAISING_BANDS,
            "trust": "context_only", "source": HAZARD_SOURCE}


# ---------- earthquakes: the USGS catalogue ----------

def distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance on a sphere of radius 6371 km."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = (math.sin((p2 - p1) / 2) ** 2
         + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(a)))


def strong_near(mag: float, km: float) -> bool:
    """Strong near the place: illustrative until calibrated (spec)."""
    return any(mag >= m and km <= r for m, r in STRONG)


def fetch_usgs(params: dict, timeout: float = TIMEOUT_S) -> dict:
    url = USGS_URL + "?" + urllib.parse.urlencode({"format": "geojson", "eventtype": "earthquake", **params})
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    from mcp_osm.osm import _tls
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        return json.loads(r.read().decode("utf-8"))


def _events(raw: dict, lat: float, lon: float) -> list[dict]:
    """Numbers only: magnitude, time, epicentre, depth, distance. Anything malformed is skipped."""
    out = []
    for f in (raw or {}).get("features") or []:
        try:
            p, c = f["properties"], f["geometry"]["coordinates"]
            mag, ms = float(p["mag"]), int(p["time"])
            elat, elon = float(c[1]), float(c[0])
            depth = float(c[2]) if len(c) > 2 and c[2] is not None else None
        except (KeyError, TypeError, ValueError, IndexError):
            continue
        if not (math.isfinite(mag) and -90 <= elat <= 90 and -180 <= elon <= 180):
            continue
        out.append({"mag": round(mag, 1), "time": datetime.fromtimestamp(ms / 1000, timezone.utc),
                    "lat": round(elat, 3), "lon": round(elon, 3),
                    "depth_km": None if depth is None or not math.isfinite(depth) else round(depth, 1),
                    "km": round(distance_km(lat, lon, elat, elon), 1)})
    return out


def _day(d) -> datetime:
    """The end of the given day in UTC: a photo's date counts as the whole day."""
    if isinstance(d, datetime):
        d = d.astimezone(timezone.utc) if d.tzinfo else d.replace(tzinfo=timezone.utc)
        return d
    if isinstance(d, Date):
        return datetime(d.year, d.month, d.day, 23, 59, 59, tzinfo=timezone.utc)
    s = str(d or "").strip()
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            v = datetime.strptime(s[:16] if fmt.endswith("%M") else s[:10], fmt)
        except ValueError:
            continue
        return v.replace(tzinfo=timezone.utc) if fmt.endswith("%M") else v.replace(hour=23, minute=59, second=59,
                                                                                    tzinfo=timezone.utc)
    raise ValueError("date must be YYYY-MM-DD")


def _public(e: dict, when: datetime) -> dict:
    return {"mag": e["mag"], "km": e["km"], "depth_km": e["depth_km"], "date": e["time"].strftime("%Y-%m-%d"),
            "days_before": (when - e["time"]).days, "strong_here": strong_near(e["mag"], e["km"])}


def event_before(events: list[dict], when: datetime) -> dict | None:
    """The earthquake to show: the largest strong one near the place (then the nearest), else the largest recorded."""
    before = [e for e in events if e["time"] <= when]
    if not before:
        return None
    strong = [e for e in before if strong_near(e["mag"], e["km"])]
    pick = min(strong or before, key=lambda e: (-e["mag"], e["km"]))
    return _public(pick, when)


def aftershocks(events: list[dict], when: datetime) -> dict:
    before = [e for e in events if when - timedelta(days=AFTER_DAYS) <= e["time"] <= when]
    after = [e for e in events if when < e["time"] <= when + timedelta(days=AFTER_DAYS)]
    every = before + after
    biggest = max(every, key=lambda e: (e["mag"], -e["km"]), default=None)
    latest = max(every, key=lambda e: e["time"], default=None)
    return {"before_photo": len(before), "after_photo": len(after), "active": bool(every),
            "largest": None if biggest is None else _public(biggest, when),
            "latest": None if latest is None else {"mag": latest["mag"], "km": latest["km"],
                                                   "date": latest["time"].strftime("%Y-%m-%d")},
            "min_mag": AFTER_MIN_MAG, "radius_km": AFTER_RADIUS_KM, "days_before": AFTER_DAYS}


def history(events: list[dict]) -> dict:
    biggest = max(events, key=lambda e: (e["mag"], -e["km"]), default=None)
    latest = max(events, key=lambda e: e["time"], default=None)  # Luis, 14 Dec 2026: the last one, for the resident
    return {"count": len(events), "since": HISTORY_FROM[:4], "min_mag": HISTORY_MIN_MAG, "radius_km": HISTORY_RADIUS_KM,
            "largest": None if biggest is None else {"mag": biggest["mag"], "km": biggest["km"],
                                                     "date": biggest["time"].strftime("%Y-%m-%d")},
            "latest": None if latest is None else {"mag": latest["mag"], "km": latest["km"],
                                                   "date": latest["time"].strftime("%Y-%m-%d")},
            "lower_bound": True}


def _check(lat, lon) -> str | None:
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return "lat and lon must be numbers"
    if not (math.isfinite(lat) and math.isfinite(lon) and -90 <= lat <= 90 and -180 <= lon <= 180):
        return "lat must be -90 to 90 and lon -180 to 180"
    return None


def earthquakes_near(lat: float, lon: float, when, fetch=None, now: datetime | None = None) -> dict:
    """The earthquake before the date, the aftershocks around it, and the history since 1900; never raises."""
    now = now or datetime.now(timezone.utc)
    queried = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    bad = _check(lat, lon)
    if bad:
        return {"found": False, "reason": "bad_input", "message": bad, "queried": queried}
    try:
        w = min(_day(when), now)
    except ValueError as e:
        return {"found": False, "reason": "bad_input", "message": str(e), "queried": queried}
    lat, lon = float(lat), float(lon)
    key = ("quakes", round(lat, 2), round(lon, 2), w.strftime("%Y-%m-%d"))
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < CACHE_TTL_S:
        return hit[1]
    fetch = fetch or fetch_usgs
    at = {"latitude": f"{lat:.4f}", "longitude": f"{lon:.4f}"}
    iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%S")  # noqa: E731
    out = {"found": True, "trust": "context_only", "source": EVENT_SOURCE, "queried": queried,
           "date": w.strftime("%Y-%m-%d")}
    parts = {
        "event": ({**at, "maxradiuskm": EVENT_RADIUS_KM, "minmagnitude": EVENT_MIN_MAG,
                   "starttime": iso(w - timedelta(days=EVENT_DAYS)), "endtime": iso(w), "orderby": "magnitude",
                   "limit": 200}, lambda ev: event_before(ev, w)),
        "aftershocks": ({**at, "maxradiuskm": AFTER_RADIUS_KM, "minmagnitude": AFTER_MIN_MAG,
                         "starttime": iso(w - timedelta(days=AFTER_DAYS)),
                         "endtime": iso(min(now, w + timedelta(days=AFTER_DAYS))), "orderby": "time",
                         "limit": 500}, lambda ev: aftershocks(ev, w)),
        "history": ({**at, "maxradiuskm": HISTORY_RADIUS_KM, "minmagnitude": HISTORY_MIN_MAG,
                     "starttime": HISTORY_FROM, "endtime": iso(w), "orderby": "magnitude", "limit": 500}, history),
    }
    failed = 0
    for name, (params, read) in parts.items():
        try:
            out[name] = read(_events(fetch(params), lat, lon))
        except Exception:  # noqa: BLE001  the catalogue is context: the app goes on without it
            out[name], failed = {"found": False, "reason": "unavailable"}, failed + 1
    if failed == len(parts):
        return {"found": False, "reason": "unavailable", "queried": queried, "source": EVENT_SOURCE}
    if not failed:
        _cache[key] = (time.monotonic(), out)
    return out


# ---------- both, for a case ----------

def context(lat, lon, when, fetch=None, path: Path | None = None, now: datetime | None = None) -> dict:
    """The hazard, the earthquake and its aftershocks at a place and date. {"found": False} without a place."""
    if _check(lat, lon):
        return {"found": False, "reason": "no_place"}
    return {"found": True, "hazard": hazard_at(float(lat), float(lon), path),
            "quakes": earthquakes_near(lat, lon, when, fetch, now)}


def last_quake(ctx: dict | None) -> dict | None:
    """Luis, 14 Dec 2026: the last earthquake near the place before the photo, for the resident's card: the latest of the
    aftershocks window (M4+, 100 km, 30 days) and the history (M5+, 100 km, since 1900). {"mag", "km", "date"}, or
    {"none": True, ...} when the catalogue answered and had none, or None when it was not asked or did not answer."""
    q = (ctx or {}).get("quakes") or {}
    if not (ctx or {}).get("found") or not q.get("found"):
        return None
    cands = [x for x in ((q.get("aftershocks") or {}).get("latest"), (q.get("history") or {}).get("latest")) if x]
    if cands:
        return max(cands, key=lambda e: e["date"])
    h = q.get("history") or {}
    if h.get("count") == 0:
        return {"none": True, "min_mag": h.get("min_mag"), "radius_km": h.get("radius_km"), "since": h.get("since")}
    return None


def strong_event(ctx: dict | None) -> dict | None:
    """The strong earthquake near the place before the photo, if any (counts as 'an earthquake already hit it')."""
    e = ((((ctx or {}).get("quakes") or {}).get("event")) or {})
    return e if e.get("strong_here") else None


def high_hazard(ctx: dict | None) -> dict | None:
    h = (ctx or {}).get("hazard") or {}
    return h if h.get("found") and h.get("raises") else None


def words(ctx: dict | None) -> list[str]:
    """The block for the expert, one line each; [] without a place."""
    if not ctx or not ctx.get("found"):
        return []
    out = []
    h = ctx.get("hazard") or {}
    low = f' A {h["band"]} hazard is no guarantee: an earthquake can still happen here (Enrique, D297).' if h.get("band") in ("low", "moderate") else ''
    out.append(f'Hazard: {h["band"]}, PGA {h["pga_g"]:.2f} g on rock with a 10% chance in 50 years (GEM 2023) [148].{low}'
               if h.get("found") else "Hazard: not known here (no value in the GEM map, or the grid is not installed).")
    q = ctx.get("quakes") or {}
    if not q.get("found"):
        out.append("Earthquakes: not known (the USGS catalogue did not answer).")
        return out
    e = q.get("event")
    if isinstance(e, dict) and e.get("mag") is not None:
        out.append(f'Earthquake: M{e["mag"]:.1f}, {e["km"]:.0f} km away'
                   + (f', {e["depth_km"]:.0f} km deep' if e.get("depth_km") is not None else "")
                   + f', {e["date"]}, {e["days_before"]} days before the photo; '
                   + ("strong at this place (illustrative rule)." if e.get("strong_here")
                      else "recorded, not strong at this place (illustrative rule).") + " [149]")
    elif isinstance(e, dict) and e.get("found") is False:
        out.append("Earthquake: not known (the USGS catalogue did not answer).")
    else:
        out.append(f"Earthquake: none of M{EVENT_MIN_MAG} or more within {EVENT_RADIUS_KM} km in the "
                   f"{EVENT_DAYS} days before the photo. [149]")
    a = q.get("aftershocks") or {}
    if a.get("found") is False:
        out.append("Aftershocks: not known.")
    elif a.get("active"):
        big = a.get("largest") or {}
        out.append(f'Aftershocks: active. M{AFTER_MIN_MAG} or more within {AFTER_RADIUS_KM} km: {a["before_photo"]} in '
                   f'the {AFTER_DAYS} days before the photo, {a["after_photo"]} in the {AFTER_DAYS} days after it; the largest M{big.get("mag", 0):.1f} '
                   f'at {big.get("km", 0):.0f} km; the latest on {(a.get("latest") or {}).get("date")}.')
    else:
        out.append(f"Aftershocks: none of M{AFTER_MIN_MAG} or more within {AFTER_RADIUS_KM} km since "
                   f"{AFTER_DAYS} days before the photo.")
    hi = q.get("history") or {}
    if hi.get("found") is not False:
        big = hi.get("largest")
        n = hi.get("count", 0)
        out.append(f'Since {hi.get("since")}: at least {n} earthquake{"" if n == 1 else "s"} of M{HISTORY_MIN_MAG} or '
                   f'more within {HISTORY_RADIUS_KM} km'
                   + (f', the largest M{big["mag"]:.1f} on {big["date"]}.' if big else "."))
    return out
