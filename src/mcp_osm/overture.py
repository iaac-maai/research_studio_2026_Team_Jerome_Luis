"""Overture Maps buildings: a second source of outlines beside OpenStreetMap (Luis, 14 Dec 2026).

Overture's building layer joins OpenStreetMap with machine-drawn footprints (Microsoft ML Buildings, Google Open
Buildings) and heights where known: where OpenStreetMap has no building, as often in informal neighbourhoods, Overture
may have one. Licence ODbL 1.0 (as OpenStreetMap), from the Overture Maps Foundation.

It is read from Overture's GeoParquet on AWS (anonymous), only the row group around the place, and kept on disk in
data/overture/ (ignored by git), so the next visit is instant. Context only, as all map data (rule 8): an outline to
choose, a height to draw and to suggest; the resident confirms. Never raises: no answer is an empty list.
"""
from __future__ import annotations

import json
import math
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "data" / "overture"
STAC = "https://stac.overturemaps.org/"
COLUMNS = ["geometry", "bbox", "height", "num_floors", "sources"]
SOURCE = {"name": "Overture Maps Foundation (OpenStreetMap, Microsoft ML Buildings, Google Open Buildings)",
          "licence": "ODbL 1.0", "url": "https://docs.overturemaps.org/attribution/"}

_lock = threading.Lock()
_files: dict = {}  # s3 path -> ParquetFile (its footer read once a process: about 5 s)
_groups: dict = {}  # (path, group) -> list of buildings in lon/lat
_busy: set = set()


def _tls():
    import ssl
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:  # pragma: no cover
        return ssl.create_default_context()


def _get(url: str, timeout: float = 30) -> dict:
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "building-outline-prototype/0.1"})
    with urllib.request.urlopen(req, timeout=timeout, context=_tls()) as r:  # noqa: S310 (a fixed https endpoint)
        return json.loads(r.read().decode("utf-8"))


def index(fetch=_get) -> list:
    """[(bbox, s3 path)] of the latest release's building files, made once (about 30 s) and kept on disk."""
    with _lock:
        for f in sorted(ROOT.glob("index_*.json"), reverse=True):
            try:
                return json.loads(f.read_text())
            except (OSError, ValueError):
                continue
    rel = fetch(STAC + "catalog.json")["latest"]
    col = fetch(f"{STAC}{rel}/buildings/building/collection.json")
    items = [l["href"] for l in col["links"] if l.get("rel") == "item"]
    from concurrent.futures import ThreadPoolExecutor

    def one(u):
        d = fetch(u)
        return [d["bbox"], d["assets"]["aws"]["alternate"]["s3"]["href"].removeprefix("s3://")]
    with ThreadPoolExecutor(16) as ex:
        out = list(ex.map(one, items))
    ROOT.mkdir(parents=True, exist_ok=True)
    (ROOT / f"index_{rel}.json").write_text(json.dumps(out))
    return out


def _poly(geom) -> list | None:
    """The outer ring of a (multi)polygon as [[lon, lat], ...], the largest part."""
    from shapely import wkb
    g = wkb.loads(geom)
    if g.geom_type == "MultiPolygon":
        g = max(g.geoms, key=lambda p: p.area)
    if g.geom_type != "Polygon":
        return None
    return [[round(x, 7), round(y, 7)] for x, y in list(g.exterior.coords)[:-1]]


def _group(path: str, g: int) -> list:
    """One row group's buildings, from disk if kept, else from AWS (then kept)."""
    key = (path, g)
    if key in _groups:
        return _groups[key]
    cache = ROOT / "groups" / (path.rsplit("/", 1)[-1].split("-")[1] + f"_{path.split('/')[2]}_{g}.json")
    if cache.exists():
        try:
            _groups[key] = json.loads(cache.read_text())
            return _groups[key]
        except (OSError, ValueError):
            pass
    import pyarrow.parquet as pq
    from pyarrow import fs
    if path not in _files:
        _files[path] = pq.ParquetFile(path, filesystem=fs.S3FileSystem(anonymous=True, region="us-west-2"), pre_buffer=True)
    rows = _files[path].read_row_group(g, columns=COLUMNS).to_pylist()
    out = []
    for r in rows:
        ring = _poly(r["geometry"]) if r.get("geometry") else None
        if not ring or len(ring) < 3:
            continue
        out.append({"ring": ring, "height_m": round(r["height"], 1) if r.get("height") else None,
                    "storeys": r.get("num_floors"),
                    "from": sorted({s.get("dataset") for s in (r.get("sources") or []) if s and s.get("dataset")})})
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out))
    _groups[key] = out
    return out


def _groups_at(lat: float, lon: float, d: float) -> list:
    """(path, group) pairs whose bounds meet the box around the place."""
    out = []
    for bbox, path in index():
        if not (bbox[0] <= lon + d and bbox[2] >= lon - d and bbox[1] <= lat + d and bbox[3] >= lat - d):
            continue
        cache_dir = ROOT / "groups"
        stem = path.rsplit("/", 1)[-1].split("-")[1] + f"_{path.split('/')[2]}_"
        meta = cache_dir / (stem + "bounds.json")
        if meta.exists():
            bounds = json.loads(meta.read_text())
        else:
            import pyarrow.parquet as pq
            from pyarrow import fs
            if path not in _files:
                _files[path] = pq.ParquetFile(path, filesystem=fs.S3FileSystem(anonymous=True, region="us-west-2"), pre_buffer=True)
            md = _files[path].metadata
            names = [md.schema.column(i).path for i in range(md.num_columns)]
            ix = {n: names.index(n) for n in ("bbox.xmin", "bbox.xmax", "bbox.ymin", "bbox.ymax")}
            bounds = []
            for g in range(md.num_row_groups):
                rg = md.row_group(g)
                st = {n: rg.column(i).statistics for n, i in ix.items()}
                bounds.append([st["bbox.xmin"].min, st["bbox.ymin"].min, st["bbox.xmax"].max, st["bbox.ymax"].max])
            cache_dir.mkdir(parents=True, exist_ok=True)
            meta.write_text(json.dumps(bounds))
        out += [(path, g) for g, b in enumerate(bounds) if b[0] <= lon + d and b[2] >= lon - d and b[1] <= lat + d and b[3] >= lat - d]
    return out


def _within(x: float, y: float, poly: list) -> bool:
    inside = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def near(lat: float, lon: float, radius_m: float = 50, wait: float = 0.0) -> list:
    """Overture's buildings within radius_m of the place, as OpenStreetMap's (outline in metres east and north of it).
    Fetched in the background; waits at most `wait` seconds, else returns what is kept (maybe nothing) and the next
    call has it. Never raises."""
    key = f"{lat:.3f},{lon:.3f}"

    def work():
        try:
            for p, g in _groups_at(lat, lon, radius_m / 80000 + .0005):
                _group(p, g)
        except Exception:  # noqa: BLE001  a second source: the app goes on without it
            pass
        finally:
            _busy.discard(key)
    if key not in _busy:
        _busy.add(key)
        t = threading.Thread(target=work, daemon=True)
        t.start()
        t.join(max(0.0, wait))
    kx, ky = 111320 * math.cos(math.radians(lat)), 110540
    out = []
    for (p, g), rows in list(_groups.items()):
        for b in rows:
            r = b["ring"]
            if not (min(q[0] for q in r) <= lon + radius_m / kx and max(q[0] for q in r) >= lon - radius_m / kx
                    and min(q[1] for q in r) <= lat + radius_m / ky and max(q[1] for q in r) >= lat - radius_m / ky):
                continue
            xy = [[round((q[0] - lon) * kx, 2), round((q[1] - lat) * ky, 2)] for q in r]
            inside = _within(0.0, 0.0, xy)
            dist = 0.0 if inside else round(min(math.hypot(*q) for q in xy), 1)
            if dist > radius_m:
                continue
            out.append({"outline": xy, "contains": inside, "distance_m": dist, "storeys": b.get("storeys"),
                        "underground": None, "height_m": b.get("height_m"), "year_built": None,
                        "via": "overture", "overture_from": b.get("from") or []})
    out.sort(key=lambda b: b["distance_m"])
    return out


def merge(osm: list, ov: list) -> list:
    """OpenStreetMap first, as it is; Overture adds the buildings OpenStreetMap lacks (its middle in no OSM outline),
    and a height to an OSM building that has none (for the drawing and as a suggestion, marked)."""
    def mid(o):
        return [sum(p[0] for p in o) / len(o), sum(p[1] for p in o) / len(o)]
    out = [dict(b) for b in osm]
    for v in ov:
        m = mid(v["outline"])
        host = next((b for b in out if _within(m[0], m[1], b["outline"])), None)
        if host is None:
            if not any(_within(*mid(b["outline"]), v["outline"]) for b in out):
                out.append(v)
        elif host.get("height_m") is None and v.get("height_m") and host.get("via") != "overture":
            host["height_m"], host["height_from"] = v["height_m"], "overture"
    out.sort(key=lambda b: b["distance_m"])
    return out
