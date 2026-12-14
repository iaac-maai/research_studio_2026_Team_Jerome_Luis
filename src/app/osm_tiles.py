"""Buildings and streets from the same map tiles the wall draws (OpenFreeMap, OpenStreetMap data, ODbL), for the demo
places (D262): one small file holds about 2 km of city, so it is quick and kind to the public map servers, and the
building chosen is exactly one the map shows. Numbers and kinds only: no names are read."""

from __future__ import annotations

import gzip
import json
import math
import struct
import urllib.request
from functools import lru_cache

TILES = "https://tiles.openfreemap.org/planet"
UA = {"User-Agent": "SecondLook-studio-prototype/0.1"}
Z = 14
FLOOR_M = 3.66  # the tiles' own rule: floors times 3.66 m
NO_HEIGHT_M = 5.0  # what the tiles give a building without floors or height
BIG = {"motorway", "trunk", "primary", "secondary"}
NOT_STREET = {"rail", "transit", "ferry", "aerialway", "pier", "bridge", "raceway"}


def _get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:  # noqa: S310  fixed https host
        b = r.read()
    return gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b


@lru_cache(maxsize=1)
def _template() -> str:
    return json.loads(_get(TILES))["tiles"][0]


def _varint(b: bytes, i: int) -> tuple[int, int]:
    out = shift = 0
    while True:
        c = b[i]
        i += 1
        out |= (c & 127) << shift
        if c < 128:
            return out, i
        shift += 7


def _fields(b: bytes):
    """(number, value) of one protobuf message: an int, or bytes."""
    i = 0
    while i < len(b):
        tag, i = _varint(b, i)
        kind = tag & 7
        if kind == 0:
            v, i = _varint(b, i)
        elif kind == 2:
            n, i = _varint(b, i)
            v, i = b[i:i + n], i + n
        elif kind in (1, 5):
            n = 8 if kind == 1 else 4
            v, i = b[i:i + n], i + n
        else:
            raise ValueError("not a vector tile")
        yield tag >> 3, v


def _ints(b: bytes) -> list[int]:
    out, i = [], 0
    while i < len(b):
        v, i = _varint(b, i)
        out.append(v)
    return out


def _value(b: bytes):
    for n, v in _fields(b):
        if n == 1:
            return v.decode("utf-8", "replace")
        if n == 2:
            return struct.unpack("<f", v)[0]
        if n == 3:
            return struct.unpack("<d", v)[0]
        if n == 6:
            return (v >> 1) ^ -(v & 1)
        return v
    return None


def _shape(cmds: list[int]) -> list[list[tuple[int, int]]]:
    """The lines or rings of one feature, in tile units."""
    out, x, y, i = [], 0, 0, 0
    while i < len(cmds):
        op, count = cmds[i] & 7, cmds[i] >> 3
        i += 1
        if op == 7:
            continue
        for _ in range(count):
            x += (cmds[i] >> 1) ^ -(cmds[i] & 1)
            y += (cmds[i + 1] >> 1) ^ -(cmds[i + 1] & 1)
            i += 2
            if op == 1:
                out.append([])
            out[-1].append((x, y))
    return out


def decode(tile: bytes, wanted: set[str]) -> dict[str, list[tuple[int, dict, list]]]:
    """{layer: [(kind 1 point, 2 line, 3 area; tags; lines or rings as shares of the tile)]}."""
    out: dict = {}
    for n, layer in _fields(tile):
        if n != 3:
            continue
        name, feats, keys, values, size = "", [], [], [], 4096
        for m, v in _fields(layer):
            if m == 1:
                name = v.decode("utf-8")
            elif m == 2:
                feats.append(v)
            elif m == 3:
                keys.append(v.decode("utf-8"))
            elif m == 4:
                values.append(_value(v))
            elif m == 5:
                size = v
        if name not in wanted:
            continue
        rows = out.setdefault(name, [])
        for f in feats:
            kind, tags, geom = 0, [], []
            for m, v in _fields(f):
                if m == 2:
                    tags = _ints(v)
                elif m == 3:
                    kind = v
                elif m == 4:
                    geom = _ints(v)
            rows.append((kind, {keys[a]: values[b] for a, b in zip(tags[::2], tags[1::2])},
                         [[(x / size, y / size) for x, y in line] for line in _shape(geom)]))
    return out


@lru_cache(maxsize=64)
def _tile(x: int, y: int) -> dict:
    return decode(_get(_template().format(z=Z, x=x, y=y)),
                  {"building", "transportation", "water", "waterway", "landuse", "landcover"})


def _where(lat: float, lon: float) -> tuple[float, float]:
    s = math.radians(lat)
    return (lon + 180) / 360 * 2 ** Z, (1 - math.asinh(math.tan(s)) / math.pi) / 2 * 2 ** Z


def _near(lat: float, lon: float, layer: str, radius_m: float):
    """(kind, tags, lines in metres east and north of the place) of every feature with a point that near."""
    px, py = _where(lat, lon)
    m = 40_075_016.7 * math.cos(math.radians(lat)) / 2 ** Z  # metres across one tile
    reach = radius_m / m
    for tx in range(int(px - reach), int(px + reach) + 1):
        for ty in range(int(py - reach), int(py + reach) + 1):
            for kind, tags, lines in _tile(tx, ty).get(layer, []):
                xy = [[((tx + a - px) * m, (py - ty - b) * m) for a, b in line] for line in lines]
                if any(math.hypot(*p) <= radius_m for line in xy for p in line):
                    yield kind, tags, xy


def _area(xy: list) -> float:
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(xy, xy[1:] + xy[:1])) / 2


def buildings(lat: float, lon: float, radius_m: float = 200) -> dict:
    """As mcp_osm.osm.buildings_near: the outlines around a place, nearest first, with their floors when mapped."""
    out = []
    for kind, tags, rings in _near(lat, lon, "building", radius_m):
        if kind != 3 or not rings:
            continue
        outer = outer_rings(rings)
        for r in outer:
            h = tags.get("render_height")
            known = isinstance(h, (int, float)) and h > 0 and abs(h - NO_HEIGHT_M) > 0.01
            out.append({"outline": [[round(x, 2), round(y, 2)] for x, y in r], "footprint_m2": round(abs(_area(r)), 1),
                        "distance_m": round(min(math.hypot(*p) for p in r), 1),
                        "storeys": max(1, round(h / FLOOR_M)) if known else None, "underground": None,
                        "year_built": None, "holes": len(rings) - len(outer)})
    out.sort(key=lambda b: b["distance_m"])
    return {"found": bool(out), "buildings": out}


def outer_rings(rings: list) -> list:
    """The outer rings only: they turn the same way as the first; holes turn the other way."""
    first = _area(rings[0]) >= 0
    return [r for r in rings if len(r) >= 3 and (_area(r) >= 0) == first]


def features(lat: float, lon: float, radius_m: float = 120) -> dict:
    """As mcp_osm.osm.around_features: streets, water, railways and land uses, with the drawing's kinds."""
    out = []

    def add(kinds, kind, lines):
        for line in lines:
            if len(line) >= 2:
                out.append({"kinds": kinds, "area": kind == 3, "points": [[round(x, 2), round(y, 2)] for x, y in line][:60]})
    for kind, tags, lines in _near(lat, lon, "transportation", radius_m):
        c = str(tags.get("class") or "")
        if tags.get("brunnel") == "tunnel":
            continue
        if c in ("rail", "transit"):
            add(["rail"], kind, lines)
        elif kind == 2 and c and c not in NOT_STREET and not c.endswith("_construction"):
            add(["street", "road"] if c in BIG else ["street"], kind, lines)
    for layer in ("water", "waterway"):
        for kind, tags, lines in _near(lat, lon, layer, radius_m):
            if str(tags.get("class")) != "swimming_pool" and tags.get("brunnel") != "tunnel":
                add(["river"], kind, lines)
    for kind, tags, lines in _near(lat, lon, "landuse", radius_m):
        if tags.get("class") == "industrial":
            add(["factory"], kind, lines)
    for kind, tags, lines in _near(lat, lon, "landcover", radius_m):
        if tags.get("class") == "wood":
            add(["trees"], kind, lines)
    return {"found": True, "features": out}
