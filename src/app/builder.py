"""The building drawn tap by tap by the resident, before the photo: a first trial (spec/features/building_builder.md).

The drawing itself is src/app/builder.js. This module answers its questions about the map through our own MCP server
and turns the finished drawing into the short answers the app already has (questions.py). What the resident drew adds
context for the expert; it never lowers a level."""

from __future__ import annotations

import math
from pathlib import Path

HERE = Path(__file__).parent
OUTSIDE_ROOMS = ("outside", "rooft")
INSIDE_ROOMS = ("living", "kitchen", "bath", "corridor", "shopr", "hallr", "garage", "store", "work")


PHOTOS = HERE / "photos"
PHOTO_SETS = {"kind": "KINDS", "frame": "FRAMES", "built": "BUILDERS"}  # D172: answers shown by photos (who built it: 10 Dec 2026)
FLOOR_M = 3.0  # assumption: one floor is about 3 m, to read floors from a mapped height (illustrative until calibrated)


def photos() -> dict:
    """D172: {"kind": {key: data URL}, ...} from photos/credits.json and the files it names; a picture without a file
    or without its licence keeps its drawing. Inlined, so the page asks no other server."""
    import base64
    import json
    try:
        credits = json.loads((PHOTOS / "credits.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    out: dict = {}
    for group in PHOTO_SETS:
        for key, c in (credits.get(group) or {}).items():
            f = PHOTOS / group / f"{key}.jpg"
            if isinstance(c, dict) and c.get("licence") and c.get("author") and f.is_file():
                out.setdefault(group, {})[key] = {"src": "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode("ascii"),
                                                  "credit": f'{c["author"]}, {c["licence"]}'}
    return out


INTRO_LOCAL = HERE.parents[1] / "data" / "intro"  # local only, never committed: a photo whose licence is not recorded yet


def intro_photo() -> dict | None:
    """The way in's real crack (Luis, 14 Dec 2026): a concrete wall photo turned upright, the same wall with the crack
    retouched away, and the crack's centre line, so the real crack grows into the wall. From photos/intro/ when
    credits.json names its licence, else from data/intro/ (local, not committed); None keeps the drawn crack."""
    import base64
    import json
    try:
        credits = json.loads((PHOTOS / "credits.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        credits = {}
    c = (credits.get("intro") or {}).get("crack")
    licensed = isinstance(c, dict) and c.get("licence") and c.get("author")
    for folder in ([PHOTOS / "intro"] if licensed else []) + [INTRO_LOCAL]:
        files = [folder / n for n in ("crack.jpg", "clean.jpg", "line.json")]
        if all(f.is_file() for f in files):
            try:
                geo = json.loads(files[2].read_text(encoding="utf-8"))
            except ValueError:
                return None
            url = lambda f: "data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode("ascii")
            return {"crack": url(files[0]), "clean": url(files[1]), "w": int(geo["w"]), "h": int(geo["h"]),
                    "line": [[float(x), float(y)] for x, y in geo["line"]][:400], "spread": int(geo.get("spread", 60)),
                    "credit": f'{c["author"]}, {c["licence"]}' if licensed and folder != INTRO_LOCAL else None}
    return None


def three() -> str:
    """Three.js r170 (MIT, D211) with 3DTilesRendererJS 0.5.4 (NASA-AMMOS, Apache-2.0: TilesRenderer, the Google Cloud
    and glTF plugins, DRACOLoader), bundled once with esbuild into vendor/three_tiles.module.min.js (Luis, 14 Dec 2026:
    Google's photorealistic 3D tiles on the resident's page), as a function, `loadThree()`, that returns the library: the
    module's last `export{a as B,...}` becomes `return {B: a, ...}`, so it travels inside the component's one script,
    with no network and no static server. It runs only when the way in plays."""
    import re
    code = (HERE / "vendor" / "three_tiles.module.min.js").read_text(encoding="utf-8")
    i = code.rindex("export{")
    pairs = re.findall(r"([\w$]+) as ([\w$]+)", code[i:])
    return "let THREE_ = null;\nfunction loadThree() { if (!THREE_) THREE_ = (function () {\n" + code[:i] + "\nreturn {" + \
        ",".join(f"{b}:{a}" for a, b in pairs) + "};\n})(); return THREE_; }"


FILES = ("builder_lang.js", "builder_art.js", "builder_three.js", "builder_pics.js", "builder_intro.js", "builder_globe.js",
         "builder_stage.js", "builder_cam.js", "builder.js")  # joined in this order into the component's one script


def source() -> str:
    """The drawings (builder_art.js), the way in (builder_intro.js, D207, and the globe, D219), the 3D scene
    (builder_stage.js, D229) and the chain (builder.js) as one script, with the photos that replace drawings."""
    import json
    js = "\n".join([three()] + [(HERE / f).read_text(encoding="utf-8") for f in FILES])
    put = "".join(f"usePhotos({name}, PHOTOS.{group} || {{}});" for group, name in PHOTO_SETS.items())
    return js.replace("/*PHOTOS*/", f"const PHOTOS = {json.dumps(photos())};{put}", 1).replace(
        "/*I18N*/", f"const I18N = {json.dumps(languages(), ensure_ascii=False)};", 1).replace(
        "/*LOGO*/", f"const SL_LOGO = {json.dumps(logo_mark())};", 1).replace(
        "/*INTRO*/", f"const INTRO_PHOTO = {json.dumps(intro_photo())};", 1)


def logo_mark() -> dict:
    """The word mark (logo.py) for the bar at the top, as on the engineers' wall (wall_look.py, D252)."""
    from app.logo import LOGO_CSS, logo_title
    return {"html": logo_title(), "css": LOGO_CSS}


I18N = HERE / "i18n.json"  # D232: the resident's page in five languages, English as the key


def languages() -> dict:
    """{"languages": {code: name}, code: {English: translation}}; English alone when the table is missing."""
    import json
    try:
        t = json.loads(I18N.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"languages": {"en": "English"}}
    names = t.get("languages") if isinstance(t.get("languages"), dict) else {"en": "English"}
    return {"languages": names, **{c: t[c] for c in names if c != "en" and isinstance(t.get(c), dict)}}


def storeys(b: dict) -> tuple[int | None, str | None]:
    """The floors of a mapped building: its storeys, else its height over FLOOR_M; and where they came from."""
    if isinstance(b.get("storeys"), int) and not isinstance(b["storeys"], bool) and b["storeys"] >= 1:
        return b["storeys"], "map"
    h = b.get("height_m")
    if isinstance(h, (int, float)) and math.isfinite(h) and h >= 2:
        return max(1, round(h / FLOOR_M)), "height"
    return None, None


def merge_overture(osm: list, ov: list) -> list:
    from mcp_osm.overture import merge
    return merge(osm, ov)


def reply(ask: dict, call=None, aerial=None, street=None, land=None, overture=None) -> dict:
    """The map's answer to one question of the drawing: {"kind": "near", lat, lon} or {"kind": "place", text}.
    Only numbers come back; a failing map is {"found": False, "reason": ...}. D172: with the outlines come the photo
    from above, the country's average household size and, for each outline, its floors from the map.
    D179: {"kind": "street", lat, lon} (the chosen building's centre) gives Google's street picture of it, to show."""
    if ask.get("kind") == "street":  # D179, D181: the chosen building: its street picture and what is around it
        if street is None:
            from app.street import view as street
        if call is None:
            from mcp_osm.client import call
        from app import around
        out = {"ticket": ask.get("ticket"), "kind": "street", "street": street(ask.get("lat"), ask.get("lon")), "map": None, "land": None}
        try:
            lat, lon = float(ask.get("lat")), float(ask.get("lon"))
        except (TypeError, ValueError):
            return out
        f = call("around_features", timeout=90, lat=lat, lon=lon)  # D181: the public map server can be slow
        if land is None:
            from mcp_osm.terrain import land
        out["land"] = land(lat, lon, f.get("features") if f.get("found") else []) or None  # D240: question 2 pre-filled
        if f.get("found"):
            outline, others = ask.get("outline"), ask.get("around")
            m = around.read(outline if isinstance(outline, list) else None, others if isinstance(others, list) else [],
                            f.get("features"))
            out["map"] = m or None
        return out
    if overture is None and call is None:  # Luis, 14 Dec 2026: Overture beside OpenStreetMap (not in tests with a fake map)
        from mcp_osm.overture import near as overture
    if call is None:
        from mcp_osm.client import call
    if ask.get("kind") == "find":  # a typed address: only where it is, so the globe flies at once; the buildings next
        p = call("find_place", text=str(ask.get("text") or "")[:200])
        if not p.get("found"):
            return {"ticket": ask.get("ticket"), "kind": "find", "found": False, "lat": None, "lon": None,
                    "reason": "no_such_place" if p.get("reason") in ("no_such_place", "bad_input") else "unavailable"}
        if overture:  # the globe flies for some seconds: Overture's buildings there are fetched meanwhile
            overture(p["lat"], p["lon"], 50, 0)
        return {"ticket": ask.get("ticket"), "kind": "find", "found": True, "lat": p["lat"], "lon": p["lon"], "reason": None}
    if aerial is None:
        from app.aerial import image as aerial
    from app.household import household
    out = {"ticket": ask.get("ticket"), "found": False, "reason": "bad_input", "lat": None, "lon": None,
           "aerial": None, "hh": None}
    lat, lon = ask.get("lat"), ask.get("lon")
    if ask.get("kind") == "place":
        p = call("find_place", text=str(ask.get("text") or "")[:200])
        if not p.get("found"):
            return {**out, "reason": "no_such_place" if p.get("reason") in ("no_such_place", "bad_input") else "unavailable"}
        lat, lon = p["lat"], p["lon"]
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return out
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return out
    r = call("buildings_near", lat=lat, lon=lon, radius_m=50)
    buildings = [b for b in r.get("buildings") or [] if isinstance(b, dict)]
    if overture:  # what OpenStreetMap lacks, from Overture (waits a little; the next ask has the rest)
        try:
            buildings = merge_overture(buildings, overture(lat, lon, 50, 2.5))
        except Exception:  # noqa: BLE001  a second source: OpenStreetMap's answer stands alone
            pass
    for b in buildings:
        b["floors"], b["floors_from"] = storeys(b)
        if b.get("via") == "overture" and b["floors_from"]:
            b["floors_from"] = "overture"
    found = bool(r.get("found")) or bool(buildings)
    country = call("country_at", lat=lat, lon=lon) if found else {}
    return {**out, "found": found, "reason": r.get("reason"), "lat": lat, "lon": lon, "buildings": buildings,
            "aerial": aerial(lat, lon) if found else None,
            "hh": household(country.get("country_code")) if country.get("found") else None}


def answers(b: dict | None) -> dict:
    """The drawing as the app's own short answers (questions.py): only what the resident really said."""
    if not isinstance(b, dict):
        return {}
    out: dict = {}
    level, floors = b.get("level"), b.get("floors")
    if isinstance(level, int) and isinstance(floors, int) and floors >= 1:
        out["floor"] = "below" if level < 0 else "ground" if level == 0 else "top" if level >= floors - 1 else "middle"
        above = floors - 1 - level  # under the ground, the ground floor counts too
        out["floors_above"] = "3+" if above >= 3 else str(max(0, above))
    if b.get("added_said") in ("yes", "no"):
        out["added_floors"] = b["added_said"]
    if b.get("side") in ("inside", "outside", "both"):  # D213: asked straight
        out["side"] = b["side"]
    elif b.get("room") in OUTSIDE_ROOMS:  # older drawings
        out["side"] = "outside"
    elif b.get("room") in INSIDE_ROOMS:
        out["side"] = "inside"
    out.update(crack_answers(b))
    from triage.red_flags import FLAGS
    if isinstance(b.get("alarm"), list) or isinstance(b.get("state"), list):  # D216: none tapped says nothing
        said = set(b.get("alarm") or []) | {STATE_FLAGS[s] for s in b.get("state") or [] if s in STATE_FLAGS}  # D219
        flags = [k for k in FLAGS if k in said]
        if flags:
            out["red_flags"] = flags
    facts = building_facts(b)
    if facts:
        out["building"] = facts
    return out


PART_TO_ON = {"wall": "wall", "post": "column", "beam": "beam", "ceil": "ceiling"}
START_TO = {"opening": ("yes", "no"), "joint": ("no", "yes"), "middle": ("no", "no")}
NEARBY_TO = {"sticking": "sticking", "damp": "water", "sags": "sagging"}  # drawing key -> questions.py key
# D189: the crack's place (builder_art.js NEARBY) -> questions.py "on", "near_opening", "near_joint". The ends of a
# column or beam and the beam-column knot count as joints (FEMA 306 [93], EMS-98 [119] p. 16: shear and joint cracks
# are brittle); a building corner and a wall's edge too (assumption, to ask Enrique).
WHERE = {"col_end": ("column", None, "yes"), "col_mid": ("column", None, None), "joint": ("column", None, "yes"),
         "beam_mid": ("beam", None, None), "beam_end": ("beam", None, "yes"), "slab": ("ceiling", None, None),
         "wall_x": ("wall", None, None), "opening": ("wall", "yes", None), "wall_edge": ("wall", None, "yes"),
         "corner": ("wall", None, "yes"), "wall_mid": ("wall", None, None)}
ON_ORDER = ("column", "beam", "ceiling", "wall")  # several taps: the main element first, so it can only raise
SINCE_TO = {"grown": "changed", "quake": "earthquake"}


def crack_answers(b: dict) -> dict:
    """D169: the questions after the photo, answered by taps on drawings before it. "I don't know" stays "I don't
    know"; a step not reached stays unasked, so it is asked after the photo. Tap-all steps: a tapped picture is "yes",
    one not tapped "no" (the resident saw the list); "no" never lowers a level, only "yes" raises."""
    from app.questions import DONT_KNOW
    out: dict = {}
    part = b.get("part")
    if part in PART_TO_ON:
        out["on"] = PART_TO_ON[part]
    elif part == "unknown":
        out["on"] = DONT_KNOW
    start = b.get("start")
    if start in START_TO:
        out["near_opening"], out["near_joint"] = START_TO[start]
    elif start == "unknown":
        out["near_opening"] = out["near_joint"] = DONT_KNOW
    where = [k for k in b.get("nearby") or [] if k in WHERE] if isinstance(b.get("nearby"), list) else []
    if where:  # D189
        if "on" not in out or out["on"] == DONT_KNOW:
            out["on"] = min((WHERE[k][0] for k in where), key=ON_ORDER.index)
        for i, q in ((1, "near_opening"), (2, "near_joint")):
            if out.get(q) in (None, DONT_KNOW):
                out[q] = "yes" if any(WHERE[k][i] == "yes" for k in where) else "no"
    for key, table in (("nearby", NEARBY_TO), ("since", SINCE_TO)):
        said = b.get(key)
        if isinstance(said, list):
            for k, q in table.items():
                out[q] = "yes" if k in said else "no"
    return out


FACT_KEYS = ("use", "people", "floors", "under", "kind", "base", "built", "frame", "added_said", "flats",
             "stairsn", "age", "upper", "ground", "soil", "floors_map", "year_map", "level")  # D219, D285 (the crack's floor)
DUNNO_KEYS = ("age", "built", "upper", "frame", "flats", "floors", "ground", "past", "others", "state")  # D219
# D219: the state now (A19) that the matrix v1.1 reads as a red flag: leans D1, the ground or one side went down D6,
# pieces fall off D7; since the red flags show at most six pictures, the ground (D6) and gas, wires or flooding (D8) are
# asked in "How is it now?" and read here as the same red flags
STATE_FLAGS = {"leans": "lean", "sunk": "ground", "half": "ground", "pieces": "loose", "danger": "danger"}


def building_facts(b: dict | None) -> dict:
    """What the written rules read from the drawing (D165, D168): short known keys only, nothing about the place.
    Kept with the answers, so the level and the two risks see it when the element photo arrives."""
    if not isinstance(b, dict):
        return {}
    out = {k: b[k] for k in FACT_KEYS if isinstance(b.get(k), (str, int)) and not isinstance(b.get(k), bool)
           and (isinstance(b[k], int) or (len(b[k]) <= 12 and b[k] != "unknown"))}  # "I don't know" says nothing
    # D284 (Enrique): touching the next building (from the map, OpenStreetMap) and the country for its seismic code year
    if isinstance(b.get("touch"), list):
        out["touching"] = "yes" if b["touch"] else "no"
    hh = b.get("hh") if isinstance(b.get("hh"), dict) else {}
    if isinstance(hh.get("code"), str) and len(hh["code"]) == 2:
        out["country"] = hh["code"].upper()
    for k in ("past", "others", "state"):  # D219: tap-all answers; None when not said
        if isinstance(b.get(k), list):
            out[k] = [p for p in b[k] if isinstance(p, str) and len(p) <= 12][:10]
    # D219: "I don't know", by name: the score reads these at their best and their worst
    dunno = {k for k in (b.get("dunno") or []) if k in DUNNO_KEYS} if isinstance(b.get("dunno"), list) else set()
    dunno |= {k for k in DUNNO_KEYS if b.get(k) == "unknown"}
    if dunno:
        out["dunno"] = sorted(dunno)
    # D172: the people from the homes and the country's household size; the larger of this and what was told
    est = household_people(b)
    if est is not None:
        out["people_est"] = est["people"]
        told = out.get("people")
        order = ("few", "family", "many", "crowd")
        if told not in order or order.index(est["bucket"]) > order.index(told):
            out["people"] = est["bucket"]
    uses = b.get("floor_use")
    if isinstance(uses, dict):
        out["floor_use"] = {str(k)[:4]: v for k, v in list(uses.items())[:40] if isinstance(v, str) and len(v) <= 12}
    return out


def household_people(b: dict | None) -> dict | None:
    """D172: the estimate of the people in the building (household.py), or None."""
    from app.household import people
    if not isinstance(b, dict):
        return None
    hh = b.get("hh") if isinstance(b.get("hh"), dict) else {}
    return people(b.get("flats"), hh.get("code"))


# the rules' type (pattern_rules.py) -> the drawing of it on the element the photos show
DRAWN = {"wall": {"diagonal_shear": "w_slant", "surface_map": "w_net", "spalling_exposed_bar": "w_fallen"},
         "post": {"diagonal_shear": "p_slant", "column_horizontal": "p_flat", "along_bar": "p_along",
                  "surface_map": "p_net", "spalling_exposed_bar": "p_fallen"},
         "beam": {"diagonal_shear": "b_slant", "flexural": "b_mid", "along_bar": "b_along", "surface_map": "b_net",
                  "spalling_exposed_bar": "b_fallen"},
         "ceil": {"surface_map": "c_net", "spalling_exposed_bar": "c_fallen"}}
PART_OF = {"infill_wall": "wall", "load_bearing_wall": "wall", "column": "post", "beam": "beam", "slab": "ceil"}


def crack_card(result) -> dict:
    """What the photos showed, for the drawing's last card: {"words", "part", "key"}. The element is the app's own
    answer from the second photo and the type its written rules' suggestion: the resident is asked neither."""
    out = {"words": f"{result.statement}.", "part": None, "key": None}
    if result.statement not in ("Crack found", "Not sure yet"):
        return out
    from element.predict import matrix_element
    from triage.matrix import ELEMENTS, PATTERN_NAMES
    element = matrix_element(result.element) if result.element is not None else None
    part, s = PART_OF.get(element), result.suggested_pattern()
    words = [ELEMENTS[element].capitalize() if element else "Element not known: the second photo shows it"]
    key = None
    if s is not None and s.pattern is not None:
        words.append(PATTERN_NAMES[s.pattern].capitalize() + ("" if s.clear else ", unclear"))
        key = DRAWN.get(part, {}).get(s.pattern)
    elif s is not None and s.wall_angle_deg is not None and part == "wall":
        a = s.wall_angle_deg
        key, w = ("w_up", "Straight up") if a <= 25 else ("w_flat", "Flat") if a >= 65 else ("w_slant", "Slanted")
        words.append(w)
    return {"words": " ".join([out["words"]] + [w + "." for w in words]), "part": part, "key": key}


def component():
    import streamlit.components.v2 as components_v2
    return components_v2.component("sl_builder", js=source())
