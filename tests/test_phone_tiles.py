"""Luis, 14 Dec 2026: the resident's three tiles (element, type, where). A tile the app could not read opens on a tap
with why and what helps in the next photo; a tile it could read stays a plain picture."""
from types import SimpleNamespace as N

from app import second_look as sl


def _tiles(element, position):
    a = N(element=element, could_be_column=False)
    return sl.phone_tiles(N(triage={"position": position, "element_name": element}, element=a), a, None)


def test_tiles_the_app_could_not_read_open_with_why_and_the_next_photo():
    out = _tiles("unsure", "unknown")
    assert out.count('<details class="ph-tile ph-ask') == 2 and out.count("Next photo") == 2
    for k in ("On", "Where"):
        why, tip = sl.TILE_WHY[k]
        assert why.replace("'", "&#x27;") in out and tip in out
    assert "more serious case" in sl.TILE_WHY["Where"][0]  # an unknown place counts as an end (rule 2)
    assert sl.PLACE_ICONS["unknown"] in out and sl.UNSURE_ICON in out


def test_tiles_the_app_read_stay_plain_pictures():
    out = _tiles("column", "middle")
    assert "<details" not in out and sl.PLACE_ICONS["mid"] in out and sl.ELEMENT_ICONS["column"] in out
    assert sl.PLACE_ICONS["end"] in _tiles("beam", "end_zone")


def test_the_icons_are_drawn_whole():
    for svg in (sl.UNSURE_ICON, *sl.PLACE_ICONS.values(), *sl.ELEMENT_ICONS.values()):
        assert svg.startswith("<svg") and svg.endswith("</svg>") and svg.count("<svg") == 1


def test_a_crack_up_a_column_says_why_its_cause_is_open():  # Luis, 15 Dec 2026: a vertical crack along a column
    a = N(element="column", could_be_column=False)
    s = N(pattern="along_bar", clear=False)
    out = sl.phone_tiles(N(triage={"position": "unknown", "element_name": "column"}, element=a), a, s)
    assert "squeezed by its load" in out and "not clear enough to name its type" not in out
    assert "Not found in photo 2" in out and "Photo 2 shows the element" in out


def test_a_crack_found_on_photo_2_needs_no_not_found():  # Luis, 15 Dec 2026
    a = N(element="column", could_be_column=False)
    on = N(found=True)
    out = sl.phone_tiles(N(triage={"position": "unknown", "element_name": "column"}, element=a, on_element=on), a, None)
    assert "Not found in photo 2" not in out and "Near an end" in out and sl.PLACE_ICONS["end"] in out


def test_photo_2_alone_says_middle_with_the_elements_outline():
    from app.core import where_on_element
    from element import photo2
    on = N(found=True, frame_source="the column's outline from SAM 3.1", position=lambda e: "middle")
    assert where_on_element(N(location={}, on_element=on, test=False), "column")[0] == "middle"
    on.frame_source = photo2.WHOLE_PHOTO
    assert where_on_element(N(location={}, on_element=on, test=False), "column")[0] == "unknown"  # rule 2
