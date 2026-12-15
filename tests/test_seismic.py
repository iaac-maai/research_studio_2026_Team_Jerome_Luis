"""D215: the earthquake at a place from its location and date (spec/features/seismic_context.md). No network: the GEM
grid is a small synthetic GeoTIFF in GEM's layout, and the USGS catalogue is replaced."""

import math
import struct
from datetime import datetime, timedelta, timezone

import pytest

from mcp_osm import seismic as s
from triage.two_risks import risks

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
LAT, LON = 18.54, -72.34


@pytest.fixture(autouse=True)
def fresh():
    s._cache.clear()
    s._grid.clear()
    yield
    s._cache.clear()
    s._grid.clear()


def write_grid(path, values, lon0=-180.0, lat0=90.0, step=1.0):
    """A little-endian TIFF like GEM's: float64, uncompressed, one strip per row, ModelPixelScale and ModelTiepoint."""
    h, w = len(values), len(values[0])
    rows = b"".join(struct.pack(f"<{w}d", *r) for r in values)
    n_tags = 11
    ifd_at = 8
    extra_at = ifd_at + 2 + 12 * n_tags + 4
    offsets_at, scale_at = extra_at, extra_at + 4 * h
    tie_at = scale_at + 24
    data_at = tie_at + 48
    strip = [data_at + i * 8 * w for i in range(h)]
    tags = [(256, 3, 1, w), (257, 3, 1, h), (258, 3, 1, 64), (259, 3, 1, 1), (262, 3, 1, 1),
            (273, 4, h, offsets_at), (277, 3, 1, 1), (279, 4, 1, 8 * w), (339, 3, 1, 3),
            (33550, 12, 3, scale_at), (33922, 12, 6, tie_at)]
    out = b"II*\x00" + struct.pack("<I", ifd_at) + struct.pack("<H", n_tags)
    out += b"".join(struct.pack("<HHII", *t) for t in tags) + struct.pack("<I", 0)
    out += struct.pack(f"<{h}I", *strip) + struct.pack("<3d", step, step, 0.0)
    out += struct.pack("<6d", 0, 0, 0, lon0, lat0, 0) + rows
    path.write_bytes(out)
    return path


def grid(tmp_path):
    # 180 x 360 one-degree cells; the cell holding LAT, LON: row 71, col 107
    v = [[0.05] * 360 for _ in range(180)]
    v[71][107] = 0.41
    v[0][0] = math.nan  # sea
    return write_grid(tmp_path / "g.tif", v)


# ---------- hazard ----------

def test_grid_value_and_band(tmp_path):
    p = grid(tmp_path)
    h = s.hazard_at(LAT, LON, p)
    assert h["found"] and h["pga_g"] == 0.41 and h["band"] == "very high" and h["raises"]
    low = s.hazard_at(41.39, 2.17, p)
    assert low["band"] == "low" and not low["raises"]


def test_sea_and_missing_grid(tmp_path):
    assert not s.hazard_at(89.5, -179.5, grid(tmp_path))["found"]
    assert not s.hazard_at(LAT, LON, tmp_path / "none.tif")["found"]


@pytest.mark.parametrize("pga,words", [(0.0, "low"), (0.0799, "low"), (0.08, "moderate"), (0.2399, "moderate"),
                                       (0.24, "high"), (0.3999, "high"), (0.40, "very high"), (1.5, "very high")])
def test_bands(pga, words):
    assert s.band(pga) == words


# ---------- earthquakes ----------

def feature(mag, when, lat, lon, depth=10.0, place="a town name that must not leave"):
    return {"properties": {"mag": mag, "time": int(when.timestamp() * 1000), "place": place, "title": place},
            "geometry": {"coordinates": [lon, lat, depth]}}


def km_north(km):
    return LAT + km / 111.195


@pytest.mark.parametrize("mag,km,strong", [(4.9, 5, False), (5.0, 30, True), (5.9, 30.5, False), (6.0, 80, True),
                                           (6.9, 81, False), (7.0, 200, True), (7.8, 201, False)])
def test_strong_near(mag, km, strong):
    assert s.strong_near(mag, km) is strong


def test_distance():
    assert s.distance_km(0, 0, 0, 1) == pytest.approx(111.19, abs=0.05)
    assert s.distance_km(LAT, LON, km_north(27), LON) == pytest.approx(27, abs=0.1)


def catalogue(events):
    """A fake USGS: returns the events inside the asked window, magnitude and radius."""
    def fetch(params):
        start = datetime.fromisoformat(params["starttime"]).replace(tzinfo=timezone.utc)
        end = datetime.fromisoformat(params["endtime"]).replace(tzinfo=timezone.utc)
        out = []
        for f in events:
            t = datetime.fromtimestamp(f["properties"]["time"] / 1000, timezone.utc)
            c = f["geometry"]["coordinates"]
            if (start <= t <= end and f["properties"]["mag"] >= params["minmagnitude"]
                    and s.distance_km(LAT, LON, c[1], c[0]) <= params["maxradiuskm"]):
                out.append(f)
        return {"features": out}
    return fetch


PHOTO = datetime(2010, 1, 20, tzinfo=timezone.utc)
MAIN = feature(7.0, datetime(2010, 1, 12, 21, 53, tzinfo=timezone.utc), km_north(27), LON, 13)
FAR_BIG = feature(7.5, datetime(2009, 6, 1, tzinfo=timezone.utc), km_north(280), LON)
AFTER1 = feature(5.9, datetime(2010, 1, 20, 11, 3, tzinfo=timezone.utc), km_north(50), LON)
AFTER2 = feature(4.4, datetime(2010, 2, 3, tzinfo=timezone.utc), km_north(60), LON)
LATE = feature(4.6, datetime(2011, 1, 1, tzinfo=timezone.utc), km_north(20), LON)
OLD = feature(6.1, datetime(1952, 3, 1, tzinfo=timezone.utc), km_north(90), LON)


def test_event_is_the_strong_near_one_not_the_far_larger():
    q = s.earthquakes_near(LAT, LON, "2010-01-20", catalogue([MAIN, FAR_BIG]), NOW)
    e = q["event"]
    assert (e["mag"], round(e["km"]), e["depth_km"], e["date"], e["days_before"], e["strong_here"]) == \
        (7.0, 27, 13.0, "2010-01-12", 8, True)  # the photo's day counts whole


def test_no_strong_event_shows_the_largest_as_not_strong():
    q = s.earthquakes_near(LAT, LON, "2010-01-20", catalogue([FAR_BIG]), NOW)
    assert q["event"]["mag"] == 7.5 and not q["event"]["strong_here"]
    assert s.strong_event({"quakes": q}) is None


def test_aftershocks_before_and_after_the_photo():
    q = s.earthquakes_near(LAT, LON, "2010-01-20", catalogue([MAIN, AFTER1, AFTER2, LATE]), NOW)
    a = q["aftershocks"]
    assert (a["before_photo"], a["after_photo"], a["active"]) == (2, 1, True)  # LATE is past the 30 days
    assert a["largest"]["mag"] == 7.0 and a["latest"]["date"] == "2010-02-03"


def test_history_counts_strong_ones_since_1900():
    q = s.earthquakes_near(LAT, LON, "2010-01-20", catalogue([MAIN, OLD, AFTER2, LATE, FAR_BIG]), NOW)
    assert q["history"]["count"] == 2 and q["history"]["largest"]["mag"] == 7.0


def test_quiet_place():
    q = s.earthquakes_near(LAT, LON, "2026-12-01", catalogue([]), NOW)
    assert q["event"] is None and not q["aftershocks"]["active"] and q["history"]["count"] == 0


def test_only_numbers_leave():
    q = s.earthquakes_near(LAT, LON, "2010-01-20", catalogue([MAIN, AFTER1, OLD]), NOW)
    assert "town" not in repr(q)


def test_failing_catalogue_is_not_known_and_not_cached():
    def down(params):
        raise OSError("no network")
    q = s.earthquakes_near(LAT, LON, "2010-01-20", down, NOW)
    assert q == {"found": False, "reason": "unavailable", "queried": "2026-12-08T12:00:00Z", "source": s.EVENT_SOURCE}
    assert not s._cache


def test_one_failing_part_keeps_the_others():
    good = catalogue([MAIN])

    def half(params):
        if params["minmagnitude"] == s.HISTORY_MIN_MAG:
            raise OSError
        return good(params)
    q = s.earthquakes_near(LAT, LON, "2010-01-20", half, NOW)
    assert q["found"] and q["event"]["mag"] == 7.0 and q["history"] == {"found": False, "reason": "unavailable"}


@pytest.mark.parametrize("lat,lon,date", [(91, 0, "2020-01-01"), (0, 181, "2020-01-01"), ("x", 0, "2020-01-01"),
                                          (0, 0, "yesterday")])
def test_bad_input(lat, lon, date):
    assert s.earthquakes_near(lat, lon, date, catalogue([]), NOW)["reason"] == "bad_input"


def test_future_date_is_today():
    q = s.earthquakes_near(LAT, LON, "2030-01-01", catalogue([]), NOW)
    assert q["date"] == "2026-12-08"


def test_no_place_no_lookup():
    assert s.context(None, None, "2020-01-01") == {"found": False, "reason": "no_place"}
    assert s.words(None) == [] and s.words({"found": False}) == []


def test_words_for_the_engineer(tmp_path):
    ctx = s.context(LAT, LON, "2010-01-20", catalogue([MAIN, AFTER1, OLD]), grid(tmp_path), NOW)
    text = " ".join(s.words(ctx))
    assert "very high, PGA 0.41 g" in text and "M7.0, 27 km away" in text and "strong at this place" in text
    assert "Aftershocks: active" in text and "at least 3 earthquakes" in text  # AFTER1 is M5.9 too


def test_d297_a_low_hazard_is_no_guarantee():
    for pga, said in ((0.05, True), (0.2, True), (0.3, False), (0.5, False)):
        c = {"found": True, "hazard": {"found": True, "pga_g": pga, "band": s.band(pga)}, "quakes": {"found": False}}
        line = s.words(c)[0]
        assert ("no guarantee" in line) == said, line
        assert "safe" not in line.lower()


# ---------- the two risks (rule 8: only up, never the level) ----------

def ctx(pga=None, event=None):
    h = ({"found": True, "pga_g": pga, "band": s.band(pga), "raises": s.band(pga) in s.RAISING_BANDS}
         if pga is not None else {"found": False})
    return {"found": True, "hazard": h, "quakes": {"found": True, "event": event}}


STRONG = {"mag": 7.0, "km": 27.0, "depth_km": 13.0, "date": "2010-01-12", "days_before": 8, "strong_here": True}
WEAK = {**STRONG, "km": 250.0, "strong_here": False}


def test_high_hazard_raises_the_earthquake_risk_once():
    base = risks("Category 1", None, "wall")
    r = risks("Category 1", None, "wall", None, ctx(0.41))
    assert base["quake"] == "Low" and r["quake"] == "Medium" and r["now"] == "Low"
    assert "very high" in r["why_quake"]


def test_strong_event_counts_as_the_building_sign_once():
    r = risks("Category 1", None, "wall", None, ctx(event=STRONG))
    assert r["quake"] == "Medium" and "M7.0 earthquake struck 27 km away" in r["why_quake"]
    both = risks("Category 1", None, "wall", {"past": ["quake"]}, ctx(event=STRONG))
    assert both["quake"] == "Medium"  # the same sign, counted once with the resident's answer


def test_hazard_and_event_together():
    r = risks("Category 1", None, "wall", None, ctx(0.5, STRONG))
    assert r["quake"] == "High" and r["now"] == "Low"


@pytest.mark.parametrize("c", [None, {"found": False}, ctx(0.05), ctx(0.2), ctx(event=WEAK), ctx()])
def test_low_or_unknown_changes_nothing(c):
    for level in ("Category 1", "Category 2", "Category 3", "Not sure yet", "Retake"):
        assert risks(level, None, "wall", None, c) == risks(level, None, "wall")


def test_never_lowers_and_not_known_stays():
    r = risks("Not sure yet", None, "column", None, ctx(0.9, STRONG))
    assert r["now"] == r["quake"] == "Not known"
    assert risks("Category 3", "diagonal_shear", "column", None, ctx(0.9, STRONG))["quake"] == "High"


def test_lookup_skipped_in_tests_and_without_place():
    from app.core import MeasuredResult, seismic_of
    r = MeasuredResult.__new__(MeasuredResult)
    r.seismic, r.place = None, {"lat": LAT, "lon": LON}
    assert seismic_of(r) is None  # SECOND_LOOK_NO_SEISMIC is set by conftest
    r.place = None
    assert seismic_of(r) is None


def test_the_last_earthquake_near_the_place_for_the_residents_card():  # Luis, 14 Dec 2026
    from mcp_osm.seismic import last_quake
    from app.verdict import quake_line, risks_html
    ctx = {"found": True, "quakes": {"found": True, "aftershocks": {"latest": None},
                                     "history": {"count": 1, "latest": {"mag": 5.1, "km": 90.0, "date": "1927-03-12"}}}}
    q = last_quake(ctx)
    assert q == {"mag": 5.1, "km": 90.0, "date": "1927-03-12"}
    assert quake_line(q) == "Last nearby: M5.1 · 12 Mar 1927 · 90 km away"
    newer = {"found": True, "quakes": {"found": True, "aftershocks": {"latest": {"mag": 4.2, "km": 30.0, "date": "2026-11-30"}},
                                       "history": {"count": 1, "latest": {"mag": 5.1, "km": 90.0, "date": "1927-03-12"}}}}
    assert last_quake(newer)["date"] == "2026-11-30"  # the latest of the two
    none = {"found": True, "quakes": {"found": True, "history": {"count": 0, "min_mag": 5.0, "radius_km": 100, "since": "1900"}}}
    assert quake_line(last_quake(none)) == "No M5+ within 100 km since 1900"
    assert last_quake(None) is None and last_quake({"found": True, "quakes": {"found": False}}) is None
    r = {"now": "Not known", "quake": "Not known", "why_now": "a", "why_quake": "b"}
    html = risks_html(r, q)
    assert "Daily use" in html and "Next earthquake" in html and "Expert decides" in html and "12 Mar 1927" in html
