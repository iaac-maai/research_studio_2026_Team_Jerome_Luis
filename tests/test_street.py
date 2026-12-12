"""D179: Google Street View near the chosen building, shown only, never read."""
import json

from app import builder, street

JPG = b"\xff\xd8\xff\xe0fakejpeg"


def _get(meta):
    calls = []

    def get(url, timeout=10):
        calls.append(url)
        return json.dumps(meta).encode() if "/metadata?" in url else JPG
    return get, calls


def test_no_key_no_picture_and_no_call():
    get, calls = _get({})
    assert street.view(41.39, 2.19, key="", get=get) is None and calls == []


def test_the_picture_turns_towards_the_building():
    street._cache.clear()
    get, calls = _get({"status": "OK", "pano_id": "abc", "location": {"lat": 41.0, "lng": 2.0}, "date": "2023-05",
                       "copyright": "© Google"})
    out = street.view(41.001, 2.0, key="k", get=get)  # the building is due north of the panorama
    assert out["src"].startswith("data:image/jpeg;base64,") and out["date"] == "2023-05" and out["credit"] == "© Google"
    assert abs(out["heading"]) < 1 or abs(out["heading"] - 360) < 1
    assert len(calls) == 2 and "pano=abc" in calls[1] and "source=outdoor" in calls[0]


def test_no_panorama_or_a_failing_google_gives_nothing():
    street._cache.clear()
    get, _ = _get({"status": "ZERO_RESULTS"})
    assert street.view(10.0, 10.0, key="k", get=get) is None

    def boom(url, timeout=10):
        raise OSError("down")
    assert street.view(10.1, 10.1, key="k", get=boom) is None
    assert street.view("x", None, key="k", get=boom) is None


def test_reply_for_the_street_asks_only_what_is_around():  # D181: no outlines, no country, no aerial again
    calls = []

    def call(tool, **kw):
        calls.append(tool)
        return {"found": False}

    def no(*a, **k):
        raise AssertionError("no aerial for the street picture")
    r = builder.reply({"kind": "street", "lat": 1.0, "lon": 2.0, "ticket": 7}, call=call, aerial=no, land=lambda *a, **k: {},
                      street=lambda la, lo: {"src": "data:image/jpeg;base64,AA", "credit": "© Google"})
    assert r["kind"] == "street" and r["ticket"] == 7 and r["street"]["credit"] == "© Google" and calls == ["around_features"]


def test_the_phone_shows_it_and_never_sends_it_on():
    js = builder.source()
    assert "kind: 'street'" in js and "SV_STEPS" in js and "Google Street View" in js
    keep = js.split("function exportS()")[1].split("function show(")[0]
    assert "streetPic" not in keep and "street_pic" not in keep  # not for the wall
