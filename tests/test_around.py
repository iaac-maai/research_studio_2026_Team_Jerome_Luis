"""D181: the "Around" answers read from OpenStreetMap, for the resident to confirm."""
from app import around, builder, building_view
from mcp_osm import osm

# a 10 x 10 m building centred on 0,0; walls: 0 south, 1 east, 2 north, 3 west
BOX = [[-5, -5], [5, -5], [5, 5], [-5, 5]]


def test_kinds_of_mapped_features():
    assert osm.kinds_of({"highway": "footway"}) == ["street"]  # informal lanes count as streets
    assert osm.kinds_of({"highway": "primary"}) == ["street", "road"]
    assert osm.kinds_of({"highway": "proposed"}) == []
    assert osm.kinds_of({"waterway": "river"}) == ["river"] and osm.kinds_of({"natural": "water"}) == ["river"]
    assert osm.kinds_of({"railway": "rail"}) == ["rail"] and osm.kinds_of({"railway": "rail", "tunnel": "yes"}) == []
    assert osm.kinds_of({"landuse": "industrial"}) == ["factory"] and osm.kinds_of({"natural": "tree"}) == ["trees"]
    assert osm.kinds_of({"name": "x", "shop": "y"}) == []


def test_around_features_numbers_and_kinds_only():
    osm._cache.clear()
    data = {"elements": [
        {"type": "way", "tags": {"highway": "residential", "name": "Some Street"},
         "geometry": [{"lat": 41.0, "lon": 2.0}, {"lat": 41.0, "lon": 2.001}]},
        {"type": "node", "lat": 41.0001, "lon": 2.0, "tags": {"natural": "tree"}},
        {"type": "way", "tags": {"amenity": "school"}, "geometry": [{"lat": 41.0, "lon": 2.0}]}]}
    r = osm.around_features(41.0, 2.0, fetch=lambda q: data)
    assert r["found"] and len(r["features"]) == 2 and "Some Street" not in str(r)
    assert r["features"][0]["kinds"] == ["street"] and len(r["features"][1]["points"]) == 1
    osm._cache.clear()

    def down(q):
        raise OSError
    r = osm.around_features(41.0, 2.0, fetch=down)
    assert not r["found"] and r["reason"] == "unavailable"
    assert not osm.around_features(999, 2.0, fetch=down)["found"]


def test_the_street_side_is_the_wall_facing_the_nearest_street():
    feats = [{"kinds": ["street"], "area": False, "points": [[-30, -12], [30, -12]]},   # 7 m south
             {"kinds": ["street"], "area": False, "points": [[-30, 30], [30, 30]]}]     # 25 m north
    m = around.read(BOX, [], feats)
    assert m["street"] == 0 and m["street_m"] == 7.0


def test_no_street_far_away():
    m = around.read(BOX, [], [{"kinds": ["street"], "area": False, "points": [[-30, 80], [30, 80]]}])
    assert m["street"] is None


def test_touching_and_very_close_neighbours():
    east = [[5.3, -5], [15, -5], [15, 5], [5.3, 5]]       # 0.3 m off the east wall: touches
    north = [[-5, 7], [5, 7], [5, 12], [-5, 12]]           # 2 m off the north wall: very close, not touching
    m = around.read(BOX, [east, north], [])
    assert m["touch"] == [1] and "lane" in m["near"] and m["close_m"] == 2.0


def test_what_is_around_with_its_side():
    feats = [{"kinds": ["river"], "area": False, "points": [[-60, 50], [60, 50]]},       # 45 m north
             {"kinds": ["rail"], "area": False, "points": [[300, -50], [300, 50]]},      # too far
             {"kinds": ["street", "road"], "area": False, "points": [[-40, -20], [40, -20]]},
             {"kinds": ["factory"], "area": True, "points": [[-50, -50], [50, -50], [50, 50], [-50, 50]]}]  # stands in it
    m = around.read(BOX, [], feats)
    assert m["near"] == ["river", "road", "factory"] and m["near_at"]["river"] == 2 and m["near_at"]["road"] == 0
    assert m["street"] == 0


def test_bad_outline_reads_nothing():
    assert around.read(None, [], []) == {} and around.read([[0, 0], [1, 1]], [], []) == {}
    assert around.read(BOX, ["x"], [{"points": "x"}, "y"])["street"] is None


def test_reply_reads_the_map_for_the_chosen_building():
    feats = {"found": True, "features": [{"kinds": ["street"], "area": False, "points": [[-30, -12], [30, -12]]}]}
    calls = []

    def call(tool, **kw):
        calls.append(tool)
        return feats
    r = builder.reply({"kind": "street", "lat": 41.0, "lon": 2.0, "outline": BOX, "around": [], "ticket": 3},
                      call=call, street=lambda la, lo: None, land=lambda *a, **k: {})
    assert calls == ["around_features"] and r["map"]["street"] == 0 and r["street"] is None and r["ticket"] == 3
    r = builder.reply({"kind": "street", "lat": 41.0, "lon": 2.0, "outline": BOX, "ticket": 4},
                      call=lambda t, **k: {"found": False}, street=lambda la, lo: None, land=lambda *a, **k: {})
    assert r["map"] is None


def test_the_phone_ticks_it_and_the_engineer_sees_who_said_it():
    js = builder.source()
    assert "function fromMap(m)" in js and "Already marked from the map" in js and "from_map: S.fromMap" in js
    assert "S.street = S.fromMap.street;" in js  # D217: the map answers, the resident is not asked
    case = (builder.HERE / "builder_case.js").read_text(encoding="utf-8")
    assert "From the map (OpenStreetMap)" in case


def test_the_engineer_side_keeps_only_clean_map_fields():
    b = {"outline": BOX, "from_map": {"street": 9, "touch": [1, "x", 7], "near": ["river", "<b>", 3]}}
    out = building_view.for_engineers(b, False)
    assert out["from_map"]["street"] is None and out["from_map"]["touch"] == [1] and out["from_map"]["near"] == ["river"]


def test_a_slow_overpass_falls_back_to_the_osm_api_box():
    osm._cache.clear()

    def slow(q):
        raise TimeoutError
    api = {"elements": [{"type": "node", "id": 1, "lat": 41.0, "lon": 2.0}, {"type": "node", "id": 2, "lat": 41.0, "lon": 2.001},
                        {"type": "way", "id": 3, "nodes": [1, 2], "tags": {"highway": "footway"}},
                        {"type": "node", "id": 4, "lat": 41.0001, "lon": 2.0, "tags": {"natural": "tree"}},
                        {"type": "way", "id": 5, "nodes": [1, 2], "tags": {"building": "yes"}}]}
    r = osm.around_features(41.0, 2.0, fetch=slow, fetch_fallback=lambda la, lo, rad: api)
    assert r["found"] and sorted(k for f in r["features"] for k in f["kinds"]) == ["street", "trees"]
    osm._cache.clear()
