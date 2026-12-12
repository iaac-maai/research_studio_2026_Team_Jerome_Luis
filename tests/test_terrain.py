"""Question 2 pre-filled from the elevation model and OpenStreetMap (D240): written rules, offline."""

from PIL import Image

from mcp_osm import osm, terrain


def test_how_the_land_lies():
    flat = [10.0] * 8
    assert terrain.lie(10, flat, flat)[0] == "flat"
    east_down = [10 - 4.5 * x for x in (1, .7, 0, -.7, -1, -.7, 0, .7)]  # rings east, then anticlockwise
    assert terrain.lie(10, [10 + (h - 10) * .45 for h in east_down], east_down)[0] == "slope"
    assert terrain.lie(10, [5, 7, 10, 10, 10, 10, 10, 8], flat)[0] == "top"  # a drop on one side only
    assert terrain.lie(10, [15, 13, 10, 10, 10, 10, 10, 12], flat)[0] == "cut"  # it rises steeply behind
    assert terrain.lie(10, [11] * 8, [12.5] * 8)[0] == "low"  # higher all round


def _tile(height):
    v = int(height + 32768)
    return Image.new("RGB", (256, 256), (v // 256, v % 256, 0))


def test_land_reads_tiles_and_soft_ground_from_the_map():
    terrain._tiles.clear()
    out = terrain.land(41.0, 2.0, [], fetch=lambda z, x, y: _tile(50))
    assert out["ground"] == "flat" and out["grade"] == 0 and out["elevation_m"] == 50 and out["from"] == ["elevation"]
    terrain._tiles.clear()
    wet = [{"kinds": ["wet"], "area": True, "points": [[30, 0], [40, 10]]}]
    out = terrain.land(41.0, 2.0, wet, fetch=lambda *a: (_ for _ in ()).throw(OSError("offline")))
    assert out == {"soil": "fill", "from": ["osm"]}  # no tiles: only what the map says
    assert terrain.land("x", 2.0) == {} and terrain.land(89.0, 0.0) == {}


def test_the_map_knows_wetland_landfill_and_cliffs():
    assert "wet" in osm.kinds_of({"natural": "wetland"})
    assert "fill" in osm.kinds_of({"landuse": "landfill"})
    assert "cliff" in osm.kinds_of({"natural": "cliff"}) and "cliff" in osm.kinds_of({"man_made": "embankment"})
    q = osm.build_around_query(41.0, 2.0, 120)
    assert "wetland" in q and "landfill" in q and "embankment" in q


def test_the_phone_ticks_it_and_the_resident_confirms():
    from app import builder
    js = builder.source()
    assert "landFrom(r.land)" in js and "S.landTouched = true;" in js
    assert "if (!S.landTouched) { S.ground = S.landMap.ground;" in js
    assert "land_said: S.landMap ? (S.landTouched ? 'changed' : 'map') : null" in js
    flow = js.split("const FLOW = [")[1].split("];")[0]
    assert "['ground']" not in flow  # D240: not asked, answered from the data


def test_what_the_map_gave_is_shown_to_the_resident_and_the_engineer():  # D241
    from app import builder, building_view
    js = builder.source()
    assert "From the map, not asked" in js and "row('Street side'" in js and "row('Next building'" in js and "row('Land'" in js
    b = {"outline": [[0, 0], [8, 0], [8, 6], [0, 6]], "lat": 41.0, "lon": 2.0, "street": 0, "touch": [1],
         "from_map": {"street": 0, "touch": [1], "near": ["river"], "street_m": 6.2, "close_m": 1.4},
         "land_map": {"ground": "slope", "soil": "fill", "grade": .18, "elevation_m": 1526.2, "from": ["elevation", "osm"], "said": "kept"}}
    out = building_view.for_engineers(b, True)
    assert out["from_map"]["street_m"] == 6.2 and out["from_map"]["close_m"] == 1.4
    assert out["land_map"] == {"ground": "slope", "soil": "fill", "grade": .18, "elevation_m": 1526.2, "from": ["elevation", "osm"], "said": "kept"}
    assert building_view.for_engineers(b, False)["land_map"]["elevation_m"] is None  # the height narrows down the place
    case = (builder.HERE / "builder_case.js").read_text(encoding="utf-8")
    assert "${mapWords}${landWords}" in case
