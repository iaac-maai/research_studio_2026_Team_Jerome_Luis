"""A real building, and the resident's whole survey, for every demo place (D262).

A demo place was a city's centre, so a case could stand in the middle of a road. This reads the buildings near each
centre from the same map tiles the wall draws (src/app/osm_tiles.py, OpenStreetMap data), picks an ordinary one, puts the case in its middle,
and fills the drawing a resident would make: its outline, floors, street side, touching neighbours and surroundings from
the map; the rest (age, use, floor of the crack, the answers) filled by the team, an assumption, calm on purpose so the
photo leads the level. The photos were never taken there: the case stays marked as a demo.

Usage, from the repository root (needs the internet, a few seconds a place; run again to fill the gaps):
    py src/app/fill_buildings.py
Writes data/inbox_cases/demo_buildings.json, local and never committed (real buildings, rule 9);
src/app/simulate.py reads it (every case at a demo place, D299).
"""

from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

OUT = ROOT / "data" / "inbox_cases" / "demo_buildings.json"
LISTS = (Path(__file__).with_name("field_places.json"), Path(__file__).with_name("demo_places.json"))
AREA_M2 = (70.0, 700.0)  # an ordinary house or block of flats (assumption)
CORNERS = (4, 16)
VISIT_2 = 27  # the first places of field_places.json are the second field visit's, one old concrete building
AROUND_M = 60.0  # neighbours drawn this near
TRIES = [(0, 0)] + [(r * x, r * y) for r in (350, 700, 1200, 2000, 3000)  # metres: the centre may be a park or a square
                    for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, -.7), (.7, -.7), (-.7, .7))]


def key(place: dict) -> str:
    return f'{place["city"]}|{place["country"]}'


def _middle(xy: list) -> tuple[float, float]:
    """The middle of the area (not of the corners)."""
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1]):
        c = x0 * y1 - x1 * y0
        a, cx, cy = a + c, cx + (x0 + x1) * c, cy + (y0 + y1) * c
    if abs(a) < 1e-6:
        return sum(p[0] for p in xy) / len(xy), sum(p[1] for p in xy) / len(xy)
    return cx / (3 * a), cy / (3 * a)


def pick(buildings: list[dict]) -> dict | None:
    """An ordinary building near the centre: the right size, its middle inside its walls, with mapped floors if one is
    about as near. None when there is no such building."""
    from mcp_osm.osm import point_in_polygon
    best, least = None, math.inf
    for b in buildings:
        xy = [tuple(p) for p in b["outline"]]
        if len(xy) > 1 and xy[0] == xy[-1]:
            xy = xy[:-1]
        if b.get("holes"):
            continue
        if not CORNERS[0] <= len(xy) <= CORNERS[1] or not AREA_M2[0] <= (b.get("footprint_m2") or 0) <= AREA_M2[1]:
            continue
        mx, my = _middle(xy)
        if not point_in_polygon(mx, my, xy):
            continue
        storeys = b.get("storeys")
        cost = math.hypot(mx, my) + (0 if storeys and 2 <= storeys <= 5 else 80)
        if cost < least:
            best, least = {**b, "outline": xy, "middle": (mx, my)}, cost
    return best


def survey(place: dict, b: dict, others: list, around: dict, ground: dict, seed: str, seen: bool = False) -> dict:
    """The resident's drawing and answers (builder.py reads them as a phone's). Map facts first; the rest is the team's
    assumption: ordinary, calm answers, no alarm that the photo does not show. seen: the photos show an old concrete
    frame with walls between (the second field visit); for any other photo the resident "does not know" what carries the
    building, so a made-up answer never lowers a wall."""
    rng = random.Random(seed)
    outline = b["outline"]
    floors = b["storeys"] if b.get("storeys") and b["storeys"] <= 30 else rng.choice((2, 3, 3, 4, 5))
    level = rng.randrange(0, min(floors, 4))
    street = around.get("street")
    side = street if street is not None else next((k for k in range(len(outline)) if k not in (around.get("touch") or [])), 0)
    (x0, y0), (x1, y1) = outline[side], outline[(side + 1) % len(outline)]
    t = rng.uniform(0.3, 0.7)
    sx, sy = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    shop = floors >= 3 and rng.random() < 0.4
    use = {str(k): "home" for k in range(floors)}
    if shop:
        use["0"] = "shop"
    year = b.get("year_built")
    building = {"version": 4, "lat": place["lat"], "lon": place["lon"], "from": "demo",
                "outline": [[round(x, 2), round(y, 2)] for x, y in outline], "hole": None,
                "around": others, "outline_from": "map", "floors": floors, "floors_map": b.get("storeys"),
                "year_map": year, "under": min(b.get("underground") or 0, 3), "street": side,
                "touch": around.get("touch") or [], "near": around.get("near") or [],
                "near_at": around.get("near_at") or {}, "floor_use": use, "added": [], "added_said": "no",
                "level": level, "spot": {"x": round(sx * .94, 2), "y": round(sy * .94, 2), "kind": "outer wall",
                                         "street": street is not None, "touch": False},
                "age": ("old" if year < 1980 else "fresh") if year else rng.choice(("old", "fresh")),
                "use": "mixed" if shop else "flats" if floors > 2 else "house", "upper": "same", "base": "closed",
                "frame": "infill" if seen else None, "built": "firm", "flats": max(1, (floors - shop) * rng.choice((1, 2))),
                "has": ["balconies"] if rng.random() < .4 else [], "past": [], "state": [], "alarm": [], "others": [],
                "ground": ground.get("ground") or "flat", "room": rng.choice(("living", "corridor", "outside")),
                "since": []}
    if seen:
        building["age"] = "old"
    else:
        building["dunno"] = ["frame"]
    if ground.get("soil"):
        building["soil"] = ground["soil"]
    yes = rng.random()  # about one in six says the crack grew, one in eight that a door sticks
    answers = {"earthquake": "no", "changed": "yes" if yes < 1 / 6 else "no", "sticking": "yes" if yes > 7 / 8 else "no",
               "sounds": "no", "offset": "no"}
    return {"place": place, "building": building, "answers": answers, "knock": rng.choice(("solid", "hollow"))}


def fill(place: dict, seen: bool = False, near=None, around=None, land=None) -> dict | None:
    """One demo place: the building, then the survey; None when the map gave no ordinary building there."""
    from app import osm_tiles
    from app.around import read
    from mcp_osm import terrain
    near, around = near or osm_tiles.buildings, around or osm_tiles.features
    land = land or terrain.land
    for dx, dy in TRIES:
        lat = place["lat"] + dy / 111_320.0
        lon = place["lon"] + dx / (111_320.0 * math.cos(math.radians(place["lat"])))
        found = near(lat, lon)
        b = pick(found.get("buildings") or [])
        if b is None:
            continue
        mx, my = b["middle"]
        here = {**{k: place[k] for k in ("city", "country", "continent")}, "lat": round(lat + my / 111_320.0, 6),
                "lon": round(lon + mx / (111_320.0 * math.cos(math.radians(lat))), 6)}
        moved = lambda xy: [[round(x - mx, 2), round(y - my, 2)] for x, y in xy]  # noqa: E731, B023
        mine = moved(b["outline"])
        others = [moved(o["outline"]) for o in found["buildings"]
                  if [tuple(p) for p in o["outline"]][:3] != [tuple(p) for p in b["outline"]][:3]]
        others = [o for o in others if len(o) >= 3 and min(math.hypot(*p) for p in o) <= AROUND_M][:50]
        f = around(here["lat"], here["lon"])
        feats = f.get("features") if f.get("found") else []
        try:
            ground = land(here["lat"], here["lon"], feats) or {}
        except Exception:  # noqa: BLE001  the heights are optional
            ground = {}
        return survey(here, {**b, "outline": mine}, others, read(mine, others, feats) or {}, ground, key(place), seen)
    return None


def load(path: Path = OUT) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))["cases"] if path.exists() else {}


def main() -> None:
    done, places = load(), []
    first = [key(p) for p in json.loads(LISTS[0].read_text(encoding="utf-8"))["places"]][:VISIT_2]
    for f in LISTS:
        places += json.loads(f.read_text(encoding="utf-8"))["places"]
    missing = [p for p in {key(p): p for p in places}.values() if key(p) not in done]
    print(f"{len(done)} places have a building, {len(missing)} to fill.", flush=True)
    for n, p in enumerate(missing, 1):
        t = time.time()
        try:
            c = fill(p, key(p) in first)
        except Exception as e:  # noqa: BLE001  one place never stops the others
            c = None
            print(f"  {key(p)}: {type(e).__name__}: {e}", flush=True)
        if c is None:
            print(f"  {n}/{len(missing)} {key(p)}: no building", flush=True)
            continue
        done[key(p)] = c
        OUT.write_text(json.dumps({"note": "Real buildings from OpenStreetMap (ODbL 1.0) at demo places; the survey filled "
                                           "by the team (assumption). Local only, never committed.", "cases": done},
                                  ensure_ascii=False), encoding="utf-8")
        b = c["building"]
        print(f"  {n}/{len(missing)} {key(p)}: {b['floors']} floors, street side {b['street']}, {len(b['around'])} "
              f"neighbours, {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    main()
