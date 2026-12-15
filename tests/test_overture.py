"""Overture as a second source of outlines beside OpenStreetMap (Luis, 14 Dec 2026): no network in these tests."""
from mcp_osm import overture
from app import builder

SQ = [[-5, -5], [5, -5], [5, 5], [-5, 5]]


def far(dx):
    return [[x + dx, y] for x, y in SQ]


def test_overture_adds_only_what_openstreetmap_lacks():
    osm = [{"outline": SQ, "distance_m": 0.0, "height_m": None, "storeys": 3}]
    ov = [{"outline": [[-4, -4], [4, -4], [4, 4], [-4, 4]], "distance_m": 0.0, "height_m": 12.0, "via": "overture"},  # the same building
          {"outline": far(30), "distance_m": 25.0, "height_m": 6.0, "via": "overture"}]  # one OSM lacks
    out = overture.merge(osm, ov)
    assert len(out) == 2 and out[0]["storeys"] == 3  # OpenStreetMap's stays as it is
    assert out[0]["height_m"] == 12.0 and out[0]["height_from"] == "overture"  # a height it lacked, marked
    assert out[1]["via"] == "overture"


def test_openstreetmaps_height_is_never_replaced():
    osm = [{"outline": SQ, "distance_m": 0.0, "height_m": 9.0}]
    out = overture.merge(osm, [{"outline": SQ, "distance_m": 0.0, "height_m": 30.0, "via": "overture"}])
    assert len(out) == 1 and out[0]["height_m"] == 9.0 and "height_from" not in out[0]


def test_the_reply_joins_both_and_survives_a_failing_overture():
    def call(tool, **kw):
        if tool == "buildings_near":
            return {"found": True, "buildings": [{"outline": SQ, "distance_m": 0.0, "contains": True, "storeys": 2}]}
        return {"found": False}

    def ov(lat, lon, r, wait):
        return [{"outline": far(30), "distance_m": 25.0, "contains": False, "storeys": None, "height_m": 7.0, "via": "overture"}]

    def broken(*a):
        raise OSError("down")
    ask = {"kind": "near", "lat": 41.4, "lon": 2.19, "ticket": 1}
    r = builder.reply(ask, call=call, aerial=lambda *a: None, overture=ov)
    assert len(r["buildings"]) == 2 and r["buildings"][1]["floors_from"] == "overture"
    r = builder.reply(ask, call=call, aerial=lambda *a: None, overture=broken)
    assert len(r["buildings"]) == 1  # OpenStreetMap's answer stands alone
    r = builder.reply(ask, call=call, aerial=lambda *a: None)
    assert len(r["buildings"]) == 1  # a fake map in tests: Overture is not asked


def test_overture_is_kept_out_of_git():
    assert overture.ROOT.parts[-2:] == ("data", "overture")
