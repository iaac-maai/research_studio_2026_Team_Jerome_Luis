"""The building the resident drew, on the expert's wall (spec/features/building_builder.md, D151).

The drawing comes from the sender's phone, so it is untrusted input (AGENTS.md rule 8): only known fields, numbers and
short keys get through, and it never moves a level. Without the sender's "share the place" tick, the place and the
outlines of the neighbours are left out (rule 9)."""

from __future__ import annotations

import math
import re

from app import builder

FILES = ("builder_lang.js", "builder_art.js", "builder_pics.js", "builder_case.js", "builder.js")  # D232, D233: builder.js uses tr and p3forms
KEY = re.compile(r"^[a-z]{2,12}$")
ONE = ("from", "ground", "soil", "use", "blocks", "age", "base", "upper", "roof", "frame", "room", "side", "nexts", "added_said",
       "outline_from", "kind", "built", "front", "deep", "people", "core", "made",  # D158
       "part", "start",  # D169
       "floors_from")  # D172
MANY = ("has", "past", "state", "alarm", "near", "others", "nearby", "since")  # nearby, since: D169; alarm: D216
LEVELS = ("tall", "added")
FLATS_BANDS = {"one": "1 home", "few": "2 to 5 homes", "some": "6 to 20 homes", "many": "more than 20 homes"}  # D255
USE_WORDS = {"house": "House", "flats": "Flats", "mixed": "Shops and homes", "market": "Market", "mall": "Mall",
             "office": "Offices", "school": "School", "clinic": "Hospital, clinic", "prayer": "Place of prayer",
             "hall": "Big hall", "factory": "Factory", "parking": "Parking", "hotel": "Hotel", "storage": "Storage",
             "building": "Not finished", "empty": "Empty"}


def stamp() -> tuple:
    return tuple((builder.HERE / f).stat().st_mtime for f in FILES)


def source() -> str:
    return "\n".join((builder.HERE / f).read_text(encoding="utf-8") for f in FILES)


def _num(v, lo: float, hi: float) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and lo <= v <= hi else None


def _int(v, lo: int, hi: int) -> int | None:
    n = _num(v, lo, hi)
    return int(n) if n is not None and n == int(n) else None


def _key(v) -> str | None:
    return v if isinstance(v, str) and KEY.match(v) else None


def _points(v, least: int = 0, most: int = 120) -> list | None:
    """[[x, y], ...] in metres, or None."""
    if not isinstance(v, list) or not least <= len(v) <= most:
        return None
    out = []
    for p in v:
        xy = [_num(c, -2000, 2000) for c in p] if isinstance(p, list) and len(p) == 2 else [None]
        if None in xy:
            return None
        out.append(xy)
    return out


def _stairs(v) -> dict | None:
    """The stairs: where, and (D156) how wide and long the resident drew them; a size out of range is dropped."""
    out = _spot(v)
    if out is not None:
        w, length = _num(v.get("w"), 0.01, 4000), _num(v.get("l"), 0.01, 4000)
        if w is not None and length is not None:
            out.update(w=w, l=length)
    return out


def _spot(v, flags: tuple = ()) -> dict | None:
    if not isinstance(v, dict):
        return None
    x, y = _num(v.get("x"), -2000, 2000), _num(v.get("y"), -2000, 2000)
    if x is None or y is None:
        return None
    out = {"x": x, "y": y}
    if flags:
        out["kind"] = v.get("kind") if v.get("kind") in ("inside", "corner", "outer wall") else "inside"
        out.update({f: v.get(f) is True for f in flags})
    return out


def for_engineers(b: dict | None, share_location: bool) -> dict | None:
    """The drawing as the wall may show it; None when there is nothing usable."""
    if not isinstance(b, dict):
        return None
    outline = _points(b.get("outline"), 3)
    if outline is None:
        return None
    sides = len(outline)
    out: dict = {"outline": outline, "hole": _points(b.get("hole"), 3)}
    for k in ONE:
        out[k] = _key(b.get(k))
    for k in MANY:
        out[k] = [x for x in map(_key, b[k][:20]) if x] if isinstance(b.get(k), list) else None
    out["floors"], out["under"] = _int(b.get("floors"), 1, 30), _int(b.get("under"), 0, 6) or 0
    top, low = (out["floors"] or 1) - 1, -out["under"]
    out["level"] = _int(b.get("level"), low, top)
    for k in LEVELS:
        v = b.get(k)
        out[k] = [n for n in (_int(x, low, top) for x in v[:40]) if n is not None] if isinstance(v, list) else None
    out["touch"] = ([n for n in (_int(x, 0, sides - 1) for x in b["touch"][:40]) if n is not None]
                    if isinstance(b.get("touch"), list) else None)
    out["street"] = _int(b.get("street"), 0, sides - 1)
    at = b.get("near_at") if isinstance(b.get("near_at"), dict) else {}
    out["near_at"] = {k: _int(v, 0, sides - 1) for k, v in list(at.items())[:20] if _key(k)}
    fm = b.get("from_map") if isinstance(b.get("from_map"), dict) else None  # D181: what the map suggested, to compare
    out["from_map"] = ({"street": _int(fm.get("street"), 0, sides - 1),
                        "touch": [n for n in (_int(x, 0, sides - 1) for x in (fm.get("touch") or [])[:40]) if n is not None]
                        if isinstance(fm.get("touch"), list) else [],
                        "near": [x for x in map(_key, fm["near"][:20]) if x] if isinstance(fm.get("near"), list) else [],
                        "street_m": _num(fm.get("street_m"), 0, 500), "close_m": _num(fm.get("close_m"), 0, 50)}
                       if fm else None)
    # D240, D241: the land read from the elevation model and the map, and whether the resident kept it; the height above
    # the sea only with the place shared (it narrows down where the building is)
    lm = b.get("land_map") if isinstance(b.get("land_map"), dict) else None
    out["land_map"] = ({"ground": _key(lm.get("ground")), "soil": _key(lm.get("soil")), "grade": _num(lm.get("grade"), 0, 5),
                        "elevation_m": _num(lm.get("elevation_m"), -500, 9000) if share_location else None,
                        "from": [x for x in ("elevation", "osm") if x in (lm.get("from") or [])],
                        "said": lm.get("said") if lm.get("said") in ("kept", "changed", "map") else None}
                       if lm else None)
    use = b.get("floor_use") if isinstance(b.get("floor_use"), dict) else {}
    out["floor_use"] = {str(k): v for k, v in list(use.items())[:40]
                        if re.fullmatch(r"-?\d{1,2}", str(k)) and low <= int(k) <= top and _key(v)}
    # D194: the stairs (D186) and their number (D189) are no longer asked, so a building saved before is drawn without
    # them, as a new one is; the resident's drawing never shows what the questions no longer ask
    out["stairs"], out["spot"] = None, _spot(b.get("spot"), ("street", "touch"))
    out["posts"] = ([p for p in (_spot(x) for x in b["posts"][:80]) if p] if isinstance(b.get("posts"), list) else None)
    out["flats"], out["stairsn"] = _int(b.get("flats"), 1, 2000), None  # D174: numbers
    out["flats_band"] = b.get("flatsBand") if b.get("flatsBand") in FLATS_BANDS else None  # D255: the picture chosen
    est = builder.household_people(b)  # D172: from the homes and the country's household size, only the estimate
    out["people_est"] = est["people"] if est else None
    order = ("few", "family", "many", "crowd")
    if est and (out["people"] not in order or order.index(est["bucket"]) > order.index(out["people"])):
        out["people"] = est["bucket"]
    out["floors_map"], out["year_map"] = _int(b.get("floors_map"), 1, 200), _int(b.get("year_map"), 1000, 2100)
    out["lat"] = out["lon"] = None
    out["around"] = []
    if share_location:
        lat, lon = _num(b.get("lat"), -90, 90), _num(b.get("lon"), -180, 180)
        if lat is not None and lon is not None:
            out["lat"], out["lon"] = lat, lon
        if isinstance(b.get("around"), list):
            out["around"] = [p for p in (_points(o, 3) for o in b["around"][:60]) if p]
    else:
        out["from"] = None
    return out


# D158: what an answer left open is read as, for the expert only (Enrique Corres Sojo: "if the resident cannot answer,
# assume the safe side"). Words, not a score: none of it moves a level (rule 5). Assumption, to be checked with him.
WORSE = (
    ("kind", "kind of building: read as posts and beams, so the cracked part may carry the floors above"),
    ("made", "material: read as concrete, so the crack may be in a part that carries"),
    ("built", "builder: read as built without an expert, so not to an earthquake code"),
    ("people", "people: read as more than 20"),
    ("size", "size: read as large"),
    ("floors", "floors: read as many floors above the crack"),
    ("core", "stairs: read as without a solid concrete box around them"),
    ("others", "other cracks: read as there may be more"),
)


def worse_side(b: dict | None) -> list[str]:
    """The answers not given, each with the worse reading the expert should start from."""
    if not b:
        return []
    made = b.get("made") if b.get("made") != "plaster" else None  # plaster hides the material
    asked_core = (b.get("floors") or 1) + (b.get("under") or 0) > 1 or "lift" in (b.get("has") or [])
    open_ = {"kind": not b.get("kind"), "made": not made, "built": not b.get("built"), "people": not b.get("people"),
             "size": not b.get("front") and not b.get("deep"), "floors": not b.get("floors"),
             "core": asked_core and not b.get("core"), "others": b.get("others") is None}
    return [words for key, words in WORSE if open_[key]]


def code_note(b: dict | None) -> str:
    """Where the expert looks up the earthquake code of the country: we hold no table of codes (rule 7). The hazard
    at the place is read by the app since D215 (quake_lines); the map stays a link to check it."""
    if not b or b.get("lat") is None:
        return ""
    return ("Earthquake code of this country: IAEE World List (iisee.kenken.go.jp/worldlist) [123], looked up by the "
            "expert. The hazard map to check: GEM Global Seismic Hazard Map (maps.openquake.org) [124].")


def quake_lines(stats: dict | None) -> list[str]:
    """D215: the earthquake at the shared place and the photo's date, in lines for the expert; [] without a place."""
    from mcp_osm.seismic import words
    return words((stats or {}).get("seismic"))


def line(b: dict | None) -> str:
    """The building in one line, for the wall's rows and cards: 'Mall · 6 floors + 2 underground · crack on -1'."""
    if not b:
        return ""
    bits = [USE_WORDS.get(b.get("use"), "Building")]
    if b.get("floors"):
        bits.append(f'{b["floors"]} floor{"s" if b["floors"] > 1 else ""}'
                    + (f' + {b["under"]} underground' if b.get("under") else ""))
    if b.get("level") is not None:
        bits.append("crack on " + ("the ground floor" if b["level"] == 0 else f'floor {b["level"]}' if b["level"] > 0
                                   else f'underground {b["level"]}'))
    return " · ".join(bits)


def crack_words(d: dict) -> dict:
    """The photos' own answer for the last step: element, type, width."""
    t, e, s, c = d.get("triage") or {}, d.get("element") or {}, d.get("pattern_suggestion") or {}, d.get("crack") or {}
    return {"element": (t.get("element_name") or e.get("name") or "").capitalize() or None,
            "type": t.get("pattern_name") or (s.get("pattern_name") if s.get("clear", True) else None),  # D281: as on the card
            "width": f'{c["width_max_mm"]:.2f} mm' if d.get("measured") and c.get("width_max_mm") is not None else None}


def component():
    import streamlit.components.v2 as components_v2
    return components_v2.component("sl_building_case", js=source())
