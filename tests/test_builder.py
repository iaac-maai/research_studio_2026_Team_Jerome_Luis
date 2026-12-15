"""The building drawn by the resident (spec/features/building_builder.md). No network: the map is replaced."""

import math
import re
from pathlib import Path
from types import SimpleNamespace

from app import builder, building_view
from app.core import MeasuredResult
from app.questions import BY_KEY


def test_answers_are_only_what_was_said_and_are_known_options():
    a = builder.answers({"level": 1, "floors": 5, "added_said": "yes"})
    assert a.pop("building") == {"floors": 5, "added_said": "yes", "level": 1}  # D165, D168, D285: the facts the rules read
    assert a == {"floor": "middle", "floors_above": "3+", "added_floors": "yes"}
    for k, v in a.items():
        assert v in dict(BY_KEY[k]["options"])
    nothing = {"level": None, "floors": None, "added_said": "unknown"}
    assert builder.answers(nothing) == {} and builder.answers(None) == {}


def test_floor_words():
    def f(level, n):
        a = builder.answers({"level": level, "floors": n})
        a.pop("building", None)
        return a
    assert f(0, 3) == {"floor": "ground", "floors_above": "2"}
    assert f(2, 3) == {"floor": "top", "floors_above": "0"}
    assert f(-1, 2) == {"floor": "below", "floors_above": "2"}
    assert f(-3, 1) == {"floor": "below", "floors_above": "3+"}


def test_rooms_are_known_options_and_the_building_never_answers_for_the_rules():
    assert builder.answers({"room": "garage"}) == {"side": "inside"}
    assert builder.answers({"room": "outside"}) == {"side": "outside"}
    assert builder.answers({"room": "balc"}) == {}
    # what is around and how it is now are for the expert: no answer. Since D165 and D168 the use and what happened
    # reach the written rules as building facts (a consequence raise, the earthquake risk), never as an answer
    a = builder.answers({"near": ["river"], "past": ["quake"], "state": ["leans"], "soil": "clay", "use": "mall"})
    # D219: the score reads the soil and the state; "it leans" (A19) is the red flag D1
    assert a == {"red_flags": ["lean"], "building": {"use": "mall", "soil": "clay", "past": ["quake"], "state": ["leans"]}}


def test_the_element_and_the_crack_come_from_the_photos():
    js = builder.source()[len(builder.three()):]  # our own code, not the Three.js library (D211)
    assert "Which one looks like your crack" not in js and "S.shape" not in js
    # D169: "What is the crack on?" is asked in the drawing now, as it was after the photo: context only, it never
    # sets the element the rules read (that comes from photo 2)
    assert BY_KEY["on"]["sign"] is None
    r = MeasuredResult("Crack found", "x", 0.9, None)
    r.pixel_shape = {"angle_to_vertical_deg": 5.0, "straightness": 0.95, "n_loops": 0}
    none = builder.crack_card(r)
    assert none["part"] is None and none["key"] is None and "not known" in none["words"]
    r.element = SimpleNamespace(element="column", could_be_column=True, probability=0.95)
    col = builder.crack_card(r)
    assert (col["part"], col["key"]) == ("post", "p_along")
    assert builder.crack_card(MeasuredResult("No crack seen", "x", 0.9, None))["key"] is None


def test_every_drawing_the_card_can_ask_for_exists():
    art = (builder.HERE / "builder_art.js").read_text(encoding="utf-8")
    keys = re.findall(r"\[G[123], '(\w+)',", art)
    assert len(keys) == len(set(keys))
    for drawn in builder.DRAWN.values():
        assert set(drawn.values()) <= set(keys)


def test_reply_asks_the_map_and_survives_its_failure():
    calls = []

    def call(tool, **k):
        calls.append(tool)
        if tool == "find_place":
            return {"found": True, "lat": 1.0, "lon": 2.0}
        if tool == "country_at":
            return {"found": True, "country_code": "ES"}
        return {"found": True, "buildings": [{"outline": [], "storeys": None, "height_m": 9.4}, {"outline": [], "storeys": 4}]}
    photo = lambda lat, lon: {"src": "data:image/jpeg;base64,", "half_m": 80, "credit": "x"}  # noqa: E731
    r = builder.reply({"kind": "place", "text": "x street", "ticket": 7}, call, photo)
    assert calls == ["find_place", "buildings_near", "country_at"] and r["ticket"] == 7
    assert r["found"] and (r["lat"], r["lon"]) == (1.0, 2.0) and r["aerial"]["half_m"] == 80
    assert r["hh"]["code"] == "ES" and r["hh"]["size"] > 1  # D172: the UN table, not a guess
    assert [(b["floors"], b["floors_from"]) for b in r["buildings"]] == [(3, "height"), (4, "map")]
    calls.clear()
    down = builder.reply({"kind": "near", "lat": 1, "lon": 2}, lambda *a, **k: {"found": False, "reason": "unavailable"}, photo)
    assert not down["found"] and down["reason"] == "unavailable" and down["buildings"] == []
    assert down["aerial"] is None and down["hh"] is None  # no map: no photo, no country asked
    assert not builder.reply({"kind": "near", "lat": "x", "lon": float("nan")}, call, photo)["found"]


# ---------- D172: the people from the homes, the floors from the map, photos for drawings ----------

def test_people_come_from_the_homes_and_the_countrys_household_size():
    from app import household
    es = household.people(20, "ES")  # D174: the number of homes times Spain's average
    assert es["people"] == math.ceil(20 * household.household("ES")["size"]) and es["bucket"] == "many"
    assert household.people(60, "DE")["bucket"] == "crowd" and household.people(1, "ES")["bucket"] == "few"
    assert household.people(5, "XX") is None and household.people("some", "ES") is None  # nothing is guessed
    for bad in (0, -3, 2001, True, 2.5, None):
        assert household.people(bad, "ES") is None, bad
    assert household.people(1, None) is None


def test_the_estimate_only_raises_what_was_told():
    b = {"flats": 51, "hh": {"code": "ES", "size": 99}, "people": "few"}
    facts = builder.building_facts(b)
    assert facts["people"] == "crowd" and facts["people_est"] == math.ceil(51 * household_size("ES"))  # the table's size, not the phone's
    told = builder.building_facts({"flats": 1, "hh": {"code": "ES"}, "people": "crowd"})
    assert told["people"] == "crowd"  # a lower estimate never lowers what the resident said
    assert "people_est" not in builder.building_facts({"flats": 3, "hh": {"code": "<b>"}})


def household_size(code):
    from app import household
    return household.household(code)["size"]


def test_the_floors_from_the_map():
    assert builder.storeys({"storeys": 5, "height_m": 40}) == (5, "map")
    assert builder.storeys({"storeys": None, "height_m": 12}) == (4, "height")
    assert builder.storeys({"height_m": float("nan")}) == (None, None) and builder.storeys({}) == (None, None)


def test_photos_replace_drawings_only_with_a_credit(tmp_path, monkeypatch):
    import json
    (tmp_path / "kind").mkdir()
    (tmp_path / "kind" / "tall.jpg").write_bytes(b"\xff\xd8x")
    (tmp_path / "kind" / "row.jpg").write_bytes(b"\xff\xd8x")
    (tmp_path / "credits.json").write_text(json.dumps({"kind": {"tall": {"author": "A", "licence": "CC BY 4.0"},
                                                                "row": {"author": "B"}, "house": {"author": "C", "licence": "CC0"}}}))
    monkeypatch.setattr(builder, "PHOTOS", tmp_path)
    got = builder.photos()
    assert list(got["kind"]) == ["tall"] and got["kind"]["tall"]["credit"] == "A, CC BY 4.0"
    assert "usePhotos(KINDS, PHOTOS.kind" in builder.source() and "/*PHOTOS*/" not in builder.source()


def test_the_short_path_of_3_december():
    js = builder.source()
    short = re.search(r"const SHORT = new Set\(\[([^\]]*)\]\)", js).group(1)
    assert [k.strip(" '") for k in short.split(",")] == ["where", "pick", "alarm", "floors", "flats", "frame", "stairsn",
                                                        "past", "state", "level", "end"]  # D174: made out; D180: kind out; D216: alarm; D219: short, shaking out
    assert "Hit by a car or truck" not in js and "Where is the crack?" in js
    assert "page('How many flats or homes are in the building?', set(FLATS" in js and "counter(" not in js  # D255: four pictures; D189: the stairs question deleted


def test_every_frame_answer_has_a_credited_photo():  # D174
    import json
    credits = json.loads((builder.PHOTOS / "credits.json").read_text(encoding="utf-8"))["frame"]
    js = builder.source()
    frames = re.search(r"const FRAMES = \{(.*?)\n\};", js, re.S).group(1)
    keys = re.findall(r"^  (\w+): \[", frames, re.M)
    # builder_art.js FRAME_PAIRS: one answer, two or three photos (steel, wood and sheet metal, 10 Dec 2026)
    pairs = {"stone": ["stone", "mud"], "wood": ["wood", "steel", "metal"]}
    assert "const FRAME_PAIRS = {stone: ['stone', 'mud'], wood: ['wood', 'steel', 'metal']};" in js
    shown = {k for key in keys for k in pairs.get(key, [key])}
    assert keys and len(keys) <= 6 and shown == set(credits) == set(builder.photos()["frame"])
    for c in credits.values():
        assert c["author"] and c["licence"].startswith(("CC BY", "CC0", "Public domain")) and "commons.wikimedia.org" in c["source"]
        assert "http" not in c["author"]


def test_every_builder_answer_has_a_credited_photo():
    """10 Dec 2026: who built it is answered by photos (an expert on a site, a builder alone, people building
    together, a town hall), not drawn figures; faces blurred where a photo shows them."""
    import json
    credits = json.loads((builder.PHOTOS / "credits.json").read_text(encoding="utf-8"))["built"]
    art = (builder.HERE / "builder_art.js").read_text(encoding="utf-8")
    keys = re.findall(r"^  (\w+): \[", art.split("const BUILDERS = {")[1].split("\n};")[0], re.M)
    assert builder.PHOTO_SETS["built"] == "BUILDERS" and set(keys) == set(credits) == set(builder.photos()["built"])
    for c in credits.values():
        assert c["author"] and c["licence"].startswith(("CC BY", "CC0", "Public domain")) and "commons.wikimedia.org" in c["source"]
    assert credits["firm"].get("note") == "faces blurred"


def test_the_people_and_stairs_reach_the_wall_as_numbers():  # D174
    o = building_view.for_engineers({"outline": [[0, 0], [10, 0], [10, 8], [0, 8]], "flats": 12, "stairsn": 2,
                                     "hh": {"code": "ES"}}, False)
    assert (o["flats"], o["stairsn"], o["people"]) == (12, None, "many") and o["people_est"] == math.ceil(12 * household_size("ES"))
    bad = building_view.for_engineers({"outline": [[0, 0], [10, 0], [10, 8], [0, 8]], "flats": "<b>", "stairsn": 99}, False)
    assert bad["flats"] is None and bad["stairsn"] is None and bad["people_est"] is None


def test_the_drawing_itself_calls_nobody():
    js = builder.source()[len(builder.three()):]  # our own code; Three.js is only used to draw (D211)
    import json
    logo = f"const SL_LOGO = {json.dumps(builder.logo_mark())};"  # D253: the word mark, put in as text
    maps = [(builder.HERE / f).read_text(encoding="utf-8").replace("/*LOGO*/", logo, 1) for f in ("builder_globe.js", "builder_stage.js")]
    assert "fetch(" not in js
    assert "http" not in js.replace(maps[0], "").replace(maps[1], "")  # D219, D229: only the maps load tiles
    assert "Loader(" not in js.replace(maps[1], "")  # none of Three.js's loaders, which would fetch; only the stage's
    # Google 3D tiles (Luis, 14 Dec 2026) load their Draco decoder, with the tiles
    assert js.count("I don't know") >= 1


# ---------- the expert's wall (building_view.py, D151) ----------

def _drawn(**k):
    return {"outline": [[0, 0], [10, 0], [10, 8], [0, 8]], "floors": 6, "under": 2, "level": -1, "use": "mall", "street": 0,
            "near": ["river", "site"], "near_at": {"river": 2}, "state": ["leans"], "past": None, "touch": [1], "tall": [0],
            "added": [5], "floor_use": {"-1": "park", "0": "shop"}, "posts": [{"x": 1, "y": 2}], "lat": 1.5, "lon": 2.5,
            "from": "phone", "around": [[[20, 0], [30, 0], [30, 8]]],
            "spot": {"x": 5, "y": 0, "kind": "outer wall", "street": True, "touch": False}, **k}


def test_the_place_reaches_the_engineer_only_when_shared():
    hidden = building_view.for_engineers(_drawn(), False)
    assert hidden["lat"] is None and hidden["lon"] is None and hidden["around"] == [] and hidden["from"] is None
    shown = building_view.for_engineers(_drawn(), True)
    assert (shown["lat"], shown["lon"], len(shown["around"])) == (1.5, 2.5, 1)
    assert shown["level"] == -1 and shown["floor_use"] == {"-1": "park", "0": "shop"} and shown["past"] is None


def test_what_comes_from_the_phone_is_not_trusted():
    bad = building_view.for_engineers(_drawn(use="<script>", state=["leans", "<b>", 3], level=99, street=7, touch=[1, 9, "x"],
                                             near_at={"<i>": 1, "site": 50}, floor_use={"0": "<b>", "77": "shop", "x": "home"},
                                             posts=[{"x": "a", "y": 1}, {"x": 1, "y": 2}], floors=10**9, lat=float("nan"),
                                             spot={"x": 1, "y": 1, "kind": "<b>"}, extra="<b>"), True)
    assert "<" not in str(bad) and "extra" not in bad
    assert bad["use"] is None and bad["state"] == ["leans"] and bad["level"] is None and bad["street"] is None
    assert bad["touch"] == [1] and bad["posts"] == [{"x": 1.0, "y": 2.0}] and bad["floors"] is None and bad["lat"] is None
    for b in (None, "x", {}, {"outline": [[0, 0]]}, {"outline": [["a", 0]] * 4}):
        assert building_view.for_engineers(b, True) is None


def test_the_line_on_the_wall_and_the_crack_from_the_photos():
    assert building_view.line(building_view.for_engineers(_drawn(), False)) == \
        "Mall · 6 floors + 2 underground · crack on underground -1"
    assert building_view.line(None) == ""
    c = building_view.crack_words({"triage": {"element_name": "column", "pattern_name": "diagonal crack"}, "measured": True,
                                   "crack": {"width_max_mm": 0.5}})
    assert c == {"element": "Column", "type": "diagonal crack", "width": "0.50 mm"}
    assert "fetch(" not in building_view.source() and "http" not in building_view.source()
    for k in building_view.USE_WORDS:
        assert f"  {k}: ['" in building_view.source()


def test_the_end_is_one_model_with_every_answer():  # D176, D229: the scene beside the list is the one model
    js = builder.source()
    end = js.split("    end() {")[1].split("  function exportS()")[0]
    assert "<canvas" not in end and "c-all" not in end and "draw3d(" not in end
    assert 'class="pp-facts"' in end and 'class="pp-sec"' in end and 'data-k="shoot"' in end  # the passport, then the camera
    for gone in ("'.c1'", "'.c2'", "'.c3'", "'.c4'", "class=\"chain\""):
        assert gone not in end, gone
    # Luis, 15 Dec 2026: the answers are not listed again (the questions show them); only what the map adds unasked
    assert "From the map, not asked" in end and "all.map(" not in end


def test_every_question_is_asked_straight_away():  # D178
    js = builder.source()
    fresh = js.split("const fresh = () => ({")[1].split("});")[0]
    assert "full: true" in fresh and "full: false" not in fresh
    assert "S.full = true;  // D178" in js  # also for a building kept from before
    where = js.split("    where() {")[1].split("    pick() {")[0]
    assert 'data-k="full"' not in where and 'data-k="short"' not in where


def test_question_8_and_14_are_out():  # D180
    js = builder.source()
    flow = js.split("const FLOW = [")[1].split("];")[0]
    assert "['kind']" not in flow and "['deep']" not in flow
    assert "['use']" not in flow and "['blocks']" not in flow and "['front']" not in flow  # D182 to D184
    for title in ("What is this building?", "One building, or parts together?", "Which one looks most like your building?",
                  "Walk along the front", "Now walk along the side", "What is on each floor?", "Is a floor higher than the others?", "What is the ground made of?", "What is at the bottom?",
                  "What roof does it have?", "Tap where the stairs are", "What is around the stairs", "Where does the crack start?",
                  "What is the cracked part made of?", "How high is the building that touches?", "Which of these does your building have?",
                  "Was a floor built later, on top?", "How is the land?"):
        assert title not in js, title  # D184: deleted, not hidden


def test_the_map_floors_are_not_asked_and_the_open_floor_is_kept():  # D186
    js = builder.source()
    assert "const asked = (S, k) => !(k === 'floors' && S.mapFloors)" in js
    assert "openfloor: [" in js and "S.past.includes('openfloor') && !S.base ? {base: 'open'}" in js  # D188


def test_land_and_what_happened_are_merged():  # D188
    js = builder.source()
    assert "Is the building on a slope or a hill? What is the ground like?" in js
    assert "What happened to the building? Tap all" in js and "added: ['Floors added on top'" in js
    assert "S.past.includes('added') ? {added_said: 'yes'}" in js
    flow = js.split("const FLOW = [")[1].split("];")[0]
    assert "['has']" not in flow and "['added'" not in flow


def test_the_cracks_place_feeds_the_written_rules():  # D189
    a = builder.crack_answers({"nearby": ["joint", "damp"]})
    assert a["on"] == "column" and a["near_joint"] == "yes" and a["near_opening"] == "no" and a["water"] == "yes"
    a = builder.crack_answers({"nearby": ["opening", "beam_mid"]})
    assert a["on"] == "beam" and a["near_opening"] == "yes" and a["near_joint"] == "no"  # the main element first
    a = builder.crack_answers({"nearby": ["sticking"]})
    assert "on" not in a and a["sticking"] == "yes"  # signs only: the element stays unasked, asked after the photo


def test_d189_questions_deleted_and_more_cracks_first():
    js = builder.source()
    flow = js.split("const FLOW = [")[1].split("];")[0]
    assert "[['where'], ['pick']]" in flow  # D239: 'others' moved to the crack's floor (outside to inside)
    for k in ("['near']", "['nearside'", "['stairsn']", "['part']", "['since']", "['posts'"):
        assert k not in flow, k
    for t in ("What is around the building? Tap all", "How many stairs does the building have?", "What is the crack on?",
              "Since you first saw the crack", "Tap each post you can see"):
        assert t not in js, t
    assert "Are there more cracks? Where?" in js  # D213: "where exactly" deleted
    for k in ("col_end", "joint", "beam_mid", "beam_end", "slab", "wall_x", "opening", "wall_edge", "corner", "wall_mid"):
        assert f"  {k}: ['" in js, k


def test_the_film_uses_the_logo_crack_and_bracket_and_the_app_cyan():
    from app import logo
    js = builder.source()  # D209
    assert f"LOGO_FRAME = '{logo.FRAME}'" in js and f"LOGO_CRACK = '{logo.CRACK}'" in js
    assert "#ff4d00" not in js and "const CYAN = '#22d3ee'" in js
    assert "className = 'bb framed'" in js  # the questions sit inside the bracket


def test_the_street_side_is_not_asked_the_map_gives_it():
    """D212: no question for the street side; OpenStreetMap answers it."""
    js = (Path(builder.__file__).parent / "builder.js").read_text()
    assert "['street']" not in js and "Tap the side of the street" not in js
    assert "S.street = S.fromMap.street" in js  # D217


def test_inside_or_outside_replaces_the_room_and_where_exactly():
    """D213: the room and "where exactly is the crack" are not asked; inside or outside is, and reaches the answers."""
    js = builder.source()
    assert "['side', (S) => typeof S.level !== 'number']" in js and "['room']" not in js and "['nearby']" not in js
    assert "data-side=" in js  # UX round (14 Dec 2026): with the floor known, asked on the plan itself
    assert "Is the crack inside or outside?" in js and "const SIDES" in js
    for k in ("inside", "outside", "both"):
        assert builder.answers({"side": k})["side"] == k
    assert builder.answers({"side": "<x>"}) == {}
    a = builder.answers({"side": "inside"})  # where exactly stays unasked, so it is asked after the photo
    assert not {"on", "near_opening", "near_joint", "sticking", "water", "sagging"} & set(a)


def test_the_place_on_the_plan_follows_inside_or_outside():
    """D214: outside lands only on the outer walls (not a side that touches), inside only inside the building."""
    js = builder.source()
    assert "nearEdge(x, y, poly, only === 'outside' ? S.touch : [])" in js
    assert "if (only === 'inside' && !inBuilding)" in js
    assert "Inside, you said: tap inside the building." in js  # D255: the drawing says where; a wrong tap gets this message


def test_the_sides_that_touch_are_not_asked_the_map_gives_them():
    """D217: no question for the sides that touch another building, nor for the street side; OpenStreetMap answers."""
    js = builder.source()
    assert "['touch']" not in js and "Tap the sides that touch another building" not in js
    assert "S.street = S.fromMap.street;" in js and "S.touchSaid = true;" in js


def test_the_way_in_is_the_globe_with_a_location_button():
    """D219: the wall's globe, a white "Share my location" button with a moving arrow, a ring while the phone looks,
    then the flight down to the place; the globe gives way when the map answers."""
    js = builder.source()
    assert "function globeStart(el, h, o = {})" in js and "Share my location" in js and "gsnudge" in js
    assert "class=\"gsload\"" in js and ".gs.seeking .gsload{opacity:1}" in js
    assert "map.flyTo(Object.assign({duration: D1, curve: 1.5" in js and "setProjection({type: 'globe'})" in js
    assert "GS = globeStart(el," in js and "const g = GS; GS = null; if (g) g.stop();" in js
    assert "prefers-reduced-motion" in js


def test_a_typed_address_flies_in_from_the_globe_too():
    """D219: the address is typed on the globe; the ring turns while the map looks, then it flies there."""
    js = builder.source()
    assert 'class="gsaddr"' in js and "h.find(t)" in js and "find: (text) => ask('find', {text})" in js
    assert "GS.land(r.lat, r.lon, () => landed(r.lat, r.lon, 'address', null))" in js and "GS.say(t)" in js


def test_a_lean_is_asked_once():
    """D231: "It leans" left "How is it now?"; the red flag asks it; an older answer is read as before."""
    art = (builder.HERE / "builder_art.js").read_text(encoding="utf-8")
    states = art.split("const STATES = {")[1].split("\n};")[0]
    assert "leans:" not in states and "sinks: ['It leans, sinks or slides'" in art
    assert builder.answers({"state": ["leans"]})["red_flags"] == ["lean"]  # an older answer, read as before
    assert builder.answers({"alarm": ["sinks"]})["red_flags"] == ["sinks"]


def test_floors_can_be_taken_away_and_taps_work_on_a_phone():
    """The drawing alone: + adds a floor, a − on each floor takes it away; the crack's floor is only tapped; a tap in
    the scene read from the touch and the screen."""
    js = builder.source()
    assert 'data-f="x${i}"' in js and "Take this floor away" in js and "counters(" not in js
    assert "function setFloors(up, down)" in js and "page('How many floors does the building have?', `${facade(S, 'floors')}" in js
    assert "page('Where is the crack? Tap its floor', `${facade(S, 'level')}" in js and "plus = mode === 'floors'," in js
    assert "box.addEventListener('touchend'" in js and "e.pointerType !== 'touch'" in js
    tap = js.split("function stage3d(")[1].split("  function tap(")[1].split("\n  function ")[0]
    assert "within(x, y, hull2(pts))" in tap  # our drawing is tapped on the screen
    # Luis, 14 Dec 2026: in the choice, a tap on no drawn building gives its place on the ground
    assert "intersectPlane(" in tap and "onTap({at:" in tap and "ctx0.mode === 'pick'" in tap
    # Luis, 15 Dec 2026: over Google's 3D the tap is read on Google's buildings, then the map's outline that holds the point
    assert "rc.intersectObject(tiles.group, true)" in tap and "within(px, py, bb.outline)" in tap and "onTap({pick: i})" in tap


def test_the_page_speaks_five_languages_from_one_table():
    """D232: a language button on the globe and in the scene; English is the key; every language has every key."""
    import json
    t = json.loads((builder.HERE / "i18n.json").read_text(encoding="utf-8"))
    assert t["languages"] == {"en": "English", "es": "Español", "fr": "Français", "pt": "Português", "de": "Deutsch",
                              "ar": "العربية"}  # D247: Arabic, read from the right
    keys = set(t["es"])
    for code in ("fr", "pt", "de", "ar"):
        assert set(t[code]) == keys, code
        for k, v in t[code].items():  # the same {placeholders} in every translation
            assert sorted(__import__("re").findall(r"\{\w+\}", k)) == sorted(__import__("re").findall(r"\{\w+\}", v)), (code, k)
    raw = "\n".join((builder.HERE / f).read_text(encoding="utf-8") for f in builder.FILES)
    composed = {"+ floor", "+ underground", "Outer wall", "Corner", "Every crack", "has a place.", "Start with yours.", "Step"}
    unused = [k for k in keys if k not in raw and k not in composed]
    assert not unused, unused  # no key the page never shows
    js = builder.source()
    assert "const I18N = {" in js and "/*I18N*/" not in js
    assert "langButton()" in js.split("function globeStart(")[1] and "langButton()" in js.split("function stage3d(")[1]
    assert "langWatch(el);" in js and "u.lang = LANG" in js
    assert "Machine translations" in t["note"]
    assert "el.classList.toggle('rtl', LANG === 'ar')" in js and ".bb.rtl .qs" in js and "B.keep('lang'" in js
    for code in ("es", "fr", "pt", "de"):  # the questions after the photos, in every language
        assert set(t["after"][code]) == set(t["after"]["ar"]), code


def test_one_scene_from_the_globe_to_the_photo():
    """D229: the globe's map stays when it lands and becomes the scene; the building is drawn on it with Three.js (a
    custom layer over the aerial photo, its credit always shown) or on its own ground without the map."""
    js = builder.source()
    assert not (builder.HERE / "builder_geo.js").exists() and "geoStage(" not in js  # D221's two views are gone
    assert "h.adopt(box, map)" in js and "adopt: (box, map) => STAGE.adopt(box, map)" in js
    assert "type: 'custom', renderingMode: '3d'" in js and "MercatorCoordinate.fromLngLat" in js
    assert "World_Imagery" in js and "Aerial photo: Esri, Maxar, Earthstar Geographics" in js
    assert "function soloHost()" in js and "new T.WebGLRenderer({canvas: cv" in js  # without the map: its own ground
    assert "if (start) STAGE.hold(true);" in js  # the scene waits while the globe is up


def test_the_questions_run_beside_the_scene_and_close_into_lines():
    """D229: no new page; an answer closes into a line (number, question, answer, Change) and the next opens under it."""
    js = builder.source()
    assert "position:sticky" in js and "grid-template-columns:minmax(0,1.5fr) minmax(330px,1fr)" in js
    assert "@media (max-width:820px)" in js and "(phone ? el : now).scrollIntoView({block: 'start'" in js and "class=\"qc done" in js and "Change" in js
    assert "function frontier()" in js and "S.trail.filter(applies)" in js  # an answer changed above can add or drop one
    assert "scrollZoom.disable()" in js  # a wheel over the scene scrolls the questions


def test_each_answer_is_drawn_numbered_and_says_what_changed():
    """D229, after FRAME FIT: labels with the question's number and a line to their place, the change in one line."""
    js = builder.source()
    assert "function stModel(T, S, ctx)" in js and "function stLayout(" in js
    assert "STAGE.labels(labelItems(), hotK)" in js and "STAGE.say({k, n: noOf(k)" in js and "trf('Floors {a} → {b}', {a: f(b), b: f(S)})" in js
    model = js.split("function stModel(T, S, ctx) {")[1].split("\nfunction stLayout(")[0]
    assert "const crack = level === i" in model and "crack ? ST.red" in model  # the crack's floor in red
    for k in ("'level'", "'spot'", "'floors'", "'flats'", "'frame'", "'alarm'", "'state'", "'past'", "'ground'", "'others'"):
        assert f"mark(bld, {k}" in model or f"mark(g, {k}" in model, k
    assert "triage" not in model and "level(" not in model.replace("const level", "")  # it draws; it reads no level



def test_the_phone_fills_the_screen_with_the_scene_under_the_logo():
    """The phone: the logo's bar stays at the top, the scene fills the screen under it, the open question lies in the
    picture under the building as glass, the answers under it; the camera frames the building above the card."""
    js = builder.source()
    phone = js.split("@media (max-width:820px){\n.bb.staged:not(.globing):not(.playing)")[1].split("\n}")[0]
    assert "top:var(--slbar,52px)" in phone and "height:calc(100dvh - var(--slbar,52px))" in phone and "width:100vw" in phone
    assert "pointer-events:none" in phone and "backdrop-filter:blur(16px)" in phone
    assert "[data-testid=\"stElementContainer\"]:has(.gh-header)" in js and "el.style.setProperty('--slbar'" in js
    assert "h = open + (n ? `<details class=\"qall\"" in js  # the open question first, the answers under it, folded (15 Dec 2026)
    assert "padding: {top: tp, bottom: cv, left: 0, right: 0}" in js and "cam.setViewOffset(w, h + cv, 0, cv, w, h)" in js  # tp: a little lower, under the buttons (15 Dec 2026)
    assert "z-index:70" not in js  # the scene no longer covers the logo


def test_landed_the_building_is_tapped_in_3d_at_once():
    """No wait for our map server: landed, the map's own tiles give the buildings to tap; OpenStreetMap's buildings,
    with their floors, replace them when the server answers, and a building already chosen keeps its floors and year.
    The globe never falls back to the old question after a timeout."""
    js = builder.source()
    assert "function stTileBuildings(map, lat, lon, far = 90)" in js and "querySourceFeatures('gs-ofm', {sourceLayer: 'building'})" in js
    assert "STAGE.tiles(lat, lon, (L) =>" in js and "function landed(lat, lon, from, acc)" in js
    assert "place: (lat, lon, acc) => landed(lat, lon, 'phone', acc)" in js and "25000); }," not in js
    assert "Finding the buildings around you…" in js and "pending.has(r.ticket)" in js
    assert "draw_h" in js and "floors: null" in js.split("function stTileBuildings(")[1]  # the tiles' height draws, never counts


def test_a_typed_address_is_only_found_then_the_buildings_follow():
    calls = []

    def call(tool, **kw):
        calls.append(tool)
        return {"found": True, "lat": 41.38, "lon": 2.17} if tool == "find_place" else {}
    r = builder.reply({"kind": "find", "text": "Some street 1, Barcelona", "ticket": 5}, call=call)
    assert r == {"ticket": 5, "kind": "find", "found": True, "lat": 41.38, "lon": 2.17, "reason": None} and calls == ["find_place"]
    r = builder.reply({"kind": "find", "text": "nowhere", "ticket": 6}, call=lambda t, **k: {"found": False, "reason": "no_such_place"})
    assert r["found"] is False and r["reason"] == "no_such_place" and r["lat"] is None


def test_the_map_server_waits_only_briefly_for_overpass():
    from mcp_osm import osm
    assert osm.NEAR_TIMEOUT_S <= 10 and f"[timeout:{osm.NEAR_TIMEOUT_S}]" in osm.build_near_query(41.0, 2.0, 50)
    seen = {}

    def slow(q):
        seen["q"] = q
        raise TimeoutError("slow")
    r = osm.buildings_near(41.5, 2.5, 50, fetch=slow, fetch_fallback=lambda lat, lon, rad: {"elements": []})
    assert seen["q"] and r["found"] is False  # the fallback was asked, nothing found there


def test_no_question_shows_more_than_six_answers():
    """At most six pictures to tap; two red flag pictures stand for two flags each (red_flags.py); "How is it now?" is
    no longer asked (its older answers are still read)."""
    art = (builder.HERE / "builder_art.js").read_text(encoding="utf-8")
    js = builder.source()
    for name in ("ALARMS", "PAST", "AGES", "BUILDERS", "UPPERS", "FRAMES", "OTHERS", "SIDES"):
        body = art.split(f"const {name} = {{")[1].split("\n};")[0]
        assert 2 <= len(re.findall(r"^  (\w+): \[", body, re.M)) <= 6, name
    grounds = art.split("const GROUNDS = {")[1].split("\n};")[0]
    assert len(re.findall(r"^  (\w+): \[", grounds, re.M)) + 1 <= 6 and "Object.assign({}, GROUNDS, {fill: SOILS.fill})" in js
    forms = js.split("const FORMS = {")[1].split("};")[0]
    assert len(re.findall(r"^  (\w+): \[", forms, re.M)) <= 6
    assert "['past']]]," in js and "['state']" not in js.split("const FLOW = ")[1].split("const STEPS")[0]
    assert builder.answers({"alarm": ["falls", "danger"]})["red_flags"] == ["danger", "falls"]
    assert builder.answers({"state": ["sunk"], "alarm": ["xcol"]})["red_flags"] == ["xcol", "ground"]


def test_every_answer_has_its_scene_in_3d():
    """The answers' pictures are small 3D scenes (builder_pics.js), one renderer for all; the line drawing stays when
    there is no WebGL; a photo stays a photo."""
    js = builder.source()
    assert "builder_pics.js" in builder.FILES and "function p3kit()" in js and "preserveDrawingBuffer: true" in js
    assert "(!o[k].credit && name && p3img(name, k)) || pic0(o[k][1])" in js
    scenes = js.split("const P3_SCENES = {")[1]
    art = (builder.HERE / "builder_art.js").read_text(encoding="utf-8")
    for name, part in (("ALARMS", "alarm"), ("PAST", "past"), ("AGES", "age"), ("BUILDERS", "built"),
                       ("UPPERS", "upper"), ("OTHERS", "others"), ("SIDES", "side")):
        body = art.split(f"const {name} = {{")[1].split("\n};")[0]
        block = scenes.split(f"  {part}: {{")[1].split("\n  },")[0]
        for key in re.findall(r"^  (\w+): \[", body, re.M):
            assert re.search(rf"^    {key}\(k\)", block, re.M) or f"P3_SCENES.{part}.{key} = [" in js, (part, key)


def test_the_crack_is_photographed_twice_from_the_drawing():
    """A glowing camera on the last card: the phone's camera in the page with brackets around the card, blue when it fits
    (about 70 cm, then the whole element, a loupe on a small card); each photo sent at once; the answer only after both."""
    js = builder.source()
    assert "builder_cam.js" in builder.FILES and "function camShoot(steps, send, done, quit)" in js
    assert "getUserMedia" in js and 'capture="environment"' in js and "CARD_MM = [85.6, 53.98]" in js
    assert "function loupe(now)" in js and "sendWhenOnline({n, data, id" in js
    # Luis, 15 Dec 2026: the brackets find the card where it lies and close around it; the sizes where it fits come
    # from the team's field photos (photo 1 close, photo 2 the whole element with a loupe)
    assert "function cardFind(src, sw, sh, cv, sizes, near)" in js and "card: [.07, .11, .16]}" in js and "card: [.05, .10, .30], loupe: true}" in js
    assert "metres: 5}" not in js and "about 5 m away" not in js
    assert "animation:slglow" in js and "d.cam && d.cam.done" in js
    app = (builder.HERE / "second_look.py").read_text(encoding="utf-8")
    assert "on_photo_change=lambda: None" in app and "def camera_photo(photo)" in app and "Photo 2 is on its way" in app


def test_a_camera_photo_is_kept_only_as_a_jpeg(monkeypatch):
    import base64
    from app import second_look as sl
    state = {}
    monkeypatch.setattr(sl.st, "session_state", state)
    jpeg = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0rest").decode()
    assert sl.camera_photo({"n": 1, "data": jpeg, "id": "c1", "share": True, "where": True, "ticket": 1})
    assert state["cam"]["p1"].startswith(b"\xff\xd8") and state["cam"]["p2"] is None and state["cam"]["where"] is True
    assert not sl.camera_photo({"n": 1, "data": jpeg, "id": "c1", "ticket": 1})  # the same photo again
    assert not sl.camera_photo({"n": 2, "data": "data:image/png;base64,AAAA", "id": "c1", "ticket": 2})
    assert not sl.camera_photo({"n": 2, "data": jpeg, "id": "../x", "ticket": 3})
    assert sl.camera_photo({"n": 2, "data": jpeg, "id": "c1", "ticket": 4}) and state["cam"]["p2"]


def test_the_location_flight_always_lands():
    """The flight to the phone's place counts as done also when cut short or without motion, and at the latest after
    its time; GPS first, then the network's place."""
    js = builder.source()
    assert "if (!dur) { map.once('moveend', end);" in js and "t = setTimeout(end, D1 + D2 + 2500);" in js and "if (map.getZoom() < 16) map.jumpTo(at);" in js
    assert "locate(false)" in js and "enableHighAccuracy: false" in js


def test_questions_go_from_outside_to_inside_and_the_camera_follows():  # D239
    js = builder.source()
    flow = js.split("const FLOW = [")[1].split("];")[0]
    order = [k for k in re.findall(r"\['(\w+)'", flow) if k[0].islower()]
    assert order == ["where", "pick", "age", "built", "floors", "flats", "past", "frame", "alarm",
                     "others", "level", "upper", "side", "spot", "end"], order
    stage = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    shots = stage.split("const SHOTS = {")[1].split("};")[0]
    for k in order[2:]:
        assert f"{k}: [" in shots, k  # every question after the choice has its own view
    assert "frame: [26, 60, 'whole', 'xray']" in shots
    assert "function cutTo(c, jump)" in stage and "function stRoom(T, S, bld, k)" in stage  # the floors above lift off, the room shows
    assert "STAGE.focus(S.step === 'where' ? 'pick' : S.step)" in js
    assert "@keyframes qcup" in js  # the phone: the next question rises like a scroll


def test_the_camera_takes_photos_from_the_gallery_as_they_are():  # D243; Luis, 14 Dec 2026
    """The card may lie anywhere in a gallery photo, a little closer or farther: the photo is sent, the server finds the
    card. The brackets only guide the camera in the page; the shutter never asks first."""
    cam = (builder.HERE / "builder_cam.js").read_text(encoding="utf-8")
    assert 'class="galin" accept="image/*" multiple' in cam and 'class="gal"' in cam  # the gallery, right of the shutter
    assert "function cardIn(" not in cam and "for (const f of fs) taken(await asIs(f));" in cam
    assert "Take it anyway" not in cam and "!fits && !forced" not in cam


def test_q9_is_drawn_the_room_is_seen_whole_and_the_landing_flows():
    """Luis, 12 Dec 2026: what carries the building shows from outside (brick, stone, mud, board-marked concrete,
    sheets; a concrete frame standing out of the wall); the x-ray only when there is a frame; the room seen whole from
    above; the flight lands at the first question's view, the map's blocks kept until ours come; sharper pictures."""
    js = builder.source()
    assert "function stTex(T, kind)" in js and "const ST_SURF = {infill: 'brick', brick: 'brick', stone: 'stone', mud: 'mud', shear: 'board', wood: 'sheet'}" in js
    assert "if (cut === 'xray' && !model.postC) cut = null;" in js
    assert "pitch = 44; yaw = 0;" in js and "lifts ? {elevation: f.c[2]} : {}" in js
    assert "zoom: z, pitch: 52, bearing: -24}" in js and "fly(lat, lon, () => give(then));" in js
    assert "'fill-extrusion-opacity', blocksO()" in js and "el.classList.add('arrive')" in js
    assert "R.setPixelRatio(GL_PHONE ? 1.5 : 2)" in js and "new T.PMREMGenerator(R)" in js


def test_the_way_in_is_short_and_still_the_logo_before_a_crack_then_the_globe():
    """D254 (Luis, 12 Dec 2026): a light concrete wall, the logo's crack drawn through it, the word mark in front; about
    two seconds, then it fades while the globe grows; no shaking, no flash. D256: three seconds, then the name
    glides to its place in the bar at the top left while the wall fades and the globe zooms in. Once a session; never with
    "reduce motion"; a touch, scroll or key goes on at once."""
    js = builder.source()
    assert "function intro(" in js and "globe(true); if (!intro(el, () => GS && GS.reveal())) GS && GS.reveal();" in js
    assert "prefers-reduced-motion" in js.split("function intro(")[1][:400] and "sessionStorage.setItem(INTRO_KEY" in js
    assert ".bb .intro{position:fixed;inset:0;" in js and "height:100dvh" in js
    t = {k: int(v) for k, v in re.findall(r"(T_\w+) = (\d+)", js.split("const T_CRACK")[0][-40:] + "T_CRACK" + js.split("const T_CRACK")[1].split(";")[0])}
    assert t["T_HAND"] + max(t["T_FADE"], t["T_FLY"]) <= 4600  # short (D256: a second longer, the name flies to the bar)
    assert "el.querySelector('.gs .gshead .gslogo .logo')" in js and "box.classList.add('gone')" in js  # the name lands where it stays
    assert "concreteCanvas(1024, 1024" in js and 'class="icrack"' in js and "SL_LOGO.html" in js.split("function intro(")[1]
    assert "[['pointerdown', box], ['wheel', window], ['touchstart', window], ['keydown', window]]" in js
    for gone in ("function film3d(", "hallScene", "navigator.vibrate(", "T_SHAKE", "T_WHITE", "function crackShape("):
        assert gone not in js, gone
    assert "duration: calm ? 1900 : 0" in js  # the globe zooms in under the fading wall
    assert js.startswith("let THREE_ = null;\nfunction loadThree()") and "export{" not in js
    assert "scramble(q.querySelector('h2'), 450)" in js and "prefers-reduced-motion" in js.split("function scramble(")[1][:200]
    assert (builder.HERE / "vendor" / "three.LICENSE").read_text().startswith("The MIT License")



def test_another_crack_in_the_same_building_keeps_the_building():  # UX round, 14 Dec 2026
    js = builder.source()
    assert "data-k=\"another\"" in js and "function anotherCrack()" in js
    body = js[js.index("function anotherCrack()"):js.index("function toAnswer()")]
    for k in ("'level'", "'side'", "'spot'"):
        assert k in body
    for k in ("S.age", "S.frame", "S.floors", "S.alarm", "S.outline"):
        assert k not in body  # the building's answers stay
    app = (builder.HERE / "second_look.py").read_text(encoding="utf-8")
    assert 'photo.get("reset") is True' in app


def test_photos_wait_for_the_connection_and_the_time_left_is_shown():
    js = builder.source()
    assert "addEventListener('online'" in js and "navigator.onLine === false" in js
    assert "function etaOf()" in js and "min left" not in js  # Luis, 14 Dec 2026: only "Question a of b"


def test_the_way_in_grows_a_real_crack_when_a_photo_is_there(tmp_path, monkeypatch):  # Luis, 14 Dec 2026
    import json as _j
    js = builder.source()
    assert "const INTRO_PHOTO = " in js and "/*INTRO*/" not in js and 'mask="url(#imk)"' in js
    monkeypatch.setattr(builder, "INTRO_LOCAL", tmp_path)
    monkeypatch.setattr(builder, "PHOTOS", tmp_path / "none")
    assert builder.intro_photo() is None  # no photo: the drawn crack stays
    for n in ("crack.jpg", "clean.jpg"):
        (tmp_path / n).write_bytes(b"\xff\xd8x")
    (tmp_path / "line.json").write_text(_j.dumps({"w": 6, "h": 10, "line": [[1, 0], [2, 10]], "spread": 3}))
    p = builder.intro_photo()
    assert p["crack"].startswith("data:image/jpeg;base64,") and p["line"] == [[1.0, 0.0], [2.0, 10.0]]
    assert p["credit"] is None  # local only: no licence recorded, never shown as credited


def test_google_3d_tiles_only_on_the_residents_page_and_shown_only():  # Luis, 14 Dec 2026
    js = builder.source()
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    assert "TilesRenderer:" in builder.three() and "GoogleCloudAuthPlugin:" in builder.three()
    assert "function tilesStart()" in st and "if (paused || !gk ||" in st  # without a key the aerial photo and blocks stay
    assert '<div class="stgoo">Google</div>' in st and "tiles.getAttributions(" in st  # Google's logo and credits
    assert "tiles.group.visible = false" in st  # never shown floating before it stands on the ground
    assert "STAGE.gkey(d.gkey)" in js
    app = (builder.HERE / "second_look.py").read_text(encoding="utf-8")
    assert app.count('"gkey": os.environ.get("GOOGLE_MAPS_API_KEY")') == 1  # the resident's page only
    assert "gkey" not in (builder.HERE / "builder_case.js").read_text(encoding="utf-8")  # not the engineer's wall
    assert (builder.HERE / "vendor" / "3d-tiles-renderer.LICENSE").read_text().find("Apache License") >= 0


def test_over_googles_tiles_the_building_is_a_blue_veil_at_the_real_height():  # Luis, 14 Dec 2026
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    assert "function roofOf(poly)" in st and "heights.set(" in st  # the roof's height read from the tiles, drawing only
    assert "const real = ctx.real || null" in st and "depthTest: false" in st  # the floors' lines show through
    assert "(real ? [] : S.around || [])" in st  # Google's own buildings stand in for the light blocks
    assert "g.scale.set(kx, kx, k)" in st and "Math.min(2.4, H / zTop)" in st  # scaled to the real height, bounded
    # the choice stays on the map's own shapes (Google's 3D only after it), every one of them can be tapped
    assert "tilesNow(lat, lon, far)" in st
    # of Google's 3D only the chosen building stays (its footprint cut in the shader); the others the map's shapes in grey
    assert "if (!slIn && slD < slFade) discard;" in st and "cutTo3d(cp)" in st and "grey: cp ? greyOf(cp) : []" in st
    assert "TilesFadePlugin" not in st
    js = builder.source()
    assert "function joinTiles(srv, tl)" in js and "STAGE.tilesNow(S.lat, S.lon, 400)" in js


def test_a_tap_that_answers_goes_on_by_itself():  # Luis, 14 Dec 2026
    js = builder.source()
    assert "const soon = (f) =>" in js and "taps((f) => { setLevel(+f); show(); soon(on_); });" in js  # the floor
    assert "if (S.step === 'spot' && S.spot && !msg) soon(on_);" in js  # the place on the plan
    assert ">This floor</button>" not in js and ">Here</button>" not in js
    assert 'data-n="${S[key].length}"' in js  # several answers: a button, with how many are ticked


def test_the_building_names_a_crack_type_only_when_the_card_does():  # D281
    from app import building_view
    d = {"triage": {"element_name": "column", "pattern_name": None},
         "pattern_suggestion": {"pattern_name": "crack along a bar", "clear": False}}
    assert building_view.crack_words(d)["type"] is None


def test_googles_3d_comes_in_smoothly_and_the_others_go_only_after_a_tap():  # Luis, 14 Dec 2026 (the video)
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    # Google's 3D dissolves in while the map's blocks fade out over the same time; their shapes stay, unseen, to tap
    assert "if (slD > slShow) discard;" in st and "tween(CUT.slShow, 1, 1400)" in st
    assert "'fill-extrusion-opacity-transition', {duration: calm ? 0 : 1400, delay: 0}" in st
    # Luis, 15 Dec 2026: no grey blocks while Google's 3D is expected; it starts on the flight down, close in
    assert "ours() || shown3d || (gk && T && T.TilesRenderer && !late) ? 0 : .88" in st
    assert "prime(m, lat, lon)" in st and "map.getZoom() >= 12.5" in st
    # no footprint (nothing chosen): all of Google's 3D shows; a choice: the others dissolve, the grey shapes fade in
    assert "if (slN > 0) { bool inS = false;" in st and "tween(CUT.slFade, 1, 900)" in st and "greyMats.forEach" in st
    # the camera: tiles or a height coming in never move it; in the choice only a tap does, never further out
    assert "go(true); }  // no camera move" in st and "if (moved) {\n        go(true);" in st and "performance.now() - still > 4000) focus(focusK, false)" in st and "if (keep) return;" in st
    assert "Math.max(z0, Math.min(22.8, map.getZoom()))" in st
    # the street's height is kept when the tiles are anchored again (no frame at the ellipsoid's height)
    assert "premultiply(new T.Matrix4().makeTranslation(0, 0, -gz))" in st and "gz += z;" in st
    js = builder.source()
    assert "chosen = firstOf(list); show(); } }); }" not in js and "list = joinTiles(srvL, L); chosen = -1;" in js  # nothing chosen before a tap


def test_the_landing_glides_and_sent_is_a_green_tick():  # Luis, 15 Dec 2026
    g = (builder.HERE / "builder_globe.js").read_text(encoding="utf-8")
    assert "h.prime(map, lat, lon)" in g and "glide(r0)" in g and "box.classList.add('landing')" in g
    js = builder.source()
    assert "prime: (map, lat, lon) => STAGE.prime(map, lat, lon)" in js
    assert 'class="okmark"' in js and "'Both photos sent')}" in js and "@keyframes okdraw" in js


def test_the_phone_gets_googles_3d_its_location_and_a_report():  # Luis, 15 Dec 2026: the phone, opened from the QR
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    g = (builder.HERE / "builder_globe.js").read_text(encoding="utf-8")
    js = builder.source()
    # the street's height only from fine tiles (at most 40 m error) and only a possible one: the coarse first tiles
    # had lifted Google's 3D by 27 km, out of view, and the page showed the flat aerial photo
    assert "tileErr.set(e.scene, e.tile ? e.tile.geometricError : 1e9)" in st and "return g <= 40;" in st
    assert "if (h && fine(h.object)) hits.push(h.point.z);" in st and "if (gz + z < -600 || gz + z > 6000) return;" in st
    # a phone: the maps at most at twice its points, less of Google's 3D kept, its detail from its sharp screen
    assert "const GL_RATIO = Math.min(window.devicePixelRatio || 1, GL_PHONE ? 2 : 3);" in g and g.count("pixelRatio: GL_RATIO") == 1
    assert st.count("pixelRatio: GL_RATIO") == 1 and "tiles.lruCache.maxBytesSize = .15 * 2 ** 30" in st and "k = GL_PHONE ? GL_RATIO : 1" in st
    # the pictures wait on a phone until the building is chosen
    assert "if (GL_PHONE && (S.step === 'where' || S.step === 'pick')) return;" in js
    # no place from the phone: the address opens at once, the words stand above the button, the iPhone's way to allow it
    assert "toAddress(e.code !== 1 ?" in g and "Safari Websites › While Using the App" in g and "order:-1" in g
    # what goes wrong on a phone reaches the laptop: never the place or the answers
    assert "function slDiag(kind, info)" in js and "DIAG.send = (v) => setTriggerValue('diag', v);" in js and "slDiag('closed'" in js
    assert "h.diag('geo', {ok: true, acc})" in g and "diag: slDiag" in js and "la, lo" not in js[js.index("function slDiag"):js.index("function diagLive")]
    sl = (builder.HERE / "second_look.py").read_text(encoding="utf-8")
    assert "on_diag_change=lambda: None" in sl and 'phone_diag(getattr(out, "diag", None))' in sl
    i18n = (builder.HERE / "i18n.json").read_text(encoding="utf-8")
    assert i18n.count("Location is off for this page. On the iPhone") == 5  # es, fr, pt, de, ar


def test_the_phone_round_of_15_december():  # Luis, 15 Dec 2026: the iPhone screenshot at question 3
    js = (builder.HERE / "builder.js").read_text(encoding="utf-8")
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    lang = (builder.HERE / "builder_lang.js").read_text(encoding="utf-8")
    # how it goes up: only for a crack on the ground or the first floor, asked after the floor
    assert "['floors'], ['flats'], ['past']]]" in js
    assert "['level'], ['upper', (S) => S.floors > 1 && (S.level === 0 || S.level === 1)]" in js
    # the progress bar under "Question 5 of 13", not at the top of the scene
    assert '<div class="qbar" role="progressbar"' in js and ".bb .qbar{flex-basis:100%;order:4" in js
    assert ".gs .stbar{display:none" in st
    # the open question is see-through on the phone: the question's bar and the answers solid
    assert ".bb.staged .qc.now{background:none" in js and ".bb.staged.lite{--solid:#fff}" in js
    # the usual sign for language (Material Icons' translate)
    assert 'M12.87 15.07l-2.54-2.51' in lang and "circle cx=\"12\" cy=\"12\" r=\"9\"" not in lang
    # the whole building: the roof Google's tiles show counts, and the camera frames it again when it comes in
    assert "const zT = Math.max(zK(S, n), (shown3d && real.h(S.outline)) || 0);" in st
    assert "Math.abs(f.top - framedTop) > Math.max(2, framedTop * .15)" in st
    assert "padding: {top: tp, bottom: cv" in st


def test_the_resident_name_moves_as_on_the_wall():  # Luis, 15 Dec 2026
    from app import wall_look
    css = wall_look.resident()
    assert ".gh-header .logo .oo-frame { animation: sl-frame 2.8s" in css and "@keyframes sl-crack" in css
    assert ":is(:hover, :active) .oo-frame { animation: sl-frame-again" in css and "prefers-reduced-motion" in css


def test_the_scene_and_the_live_camera_rest_while_photos_are_chosen():  # Luis, 15 Dec 2026: the phone lagged
    js = (builder.HERE / "builder.js").read_text(encoding="utf-8")
    st = (builder.HERE / "builder_stage.js").read_text(encoding="utf-8")
    cam = (builder.HERE / "builder_cam.js").read_text(encoding="utf-8")
    assert "STAGE.pause(true);" in js and js.count("STAGE.pause(false);") == 2
    assert "scene.remove(tiles.group); tiles.dispose();" in st and "if (!ctx0.origin || paused) return;" in st
    assert "if (paused || !gk ||" in st and "if (!paused && !map.isMoving()" in st
    assert "stop(); gal.click();" in cam and "gal.addEventListener('cancel', () => live());" in cam
    # a gallery photo goes as it is (a JPEG read, not drawn again); the scene comes back with the answer
    assert "f.type === 'image/jpeg' && f.size <= 9.5e6" in cam and "r.readAsDataURL(f)" in cam
    assert "photoState = 'done'; STAGE.pause(false);" in js
