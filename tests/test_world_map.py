"""D196 to D198: the wall's map, one world, a globe or flat, a fly-in to the building."""

from app import world_map


def test_points_keep_only_what_the_map_needs():
    raw = [{"number": "3", "lat": "-1.29", "lon": 36.8, "colour": "#e5484d", "tip": "<b>#3</b>", "level": "x"}]
    assert world_map.points(raw) == [{"number": 3, "lat": -1.29, "lon": 36.8, "colour": "#e5484d",
                                      "tip": "<b>#3</b>", "floors": 0, "level": "x", "outline": []}]


def test_one_world_a_globe_or_flat_and_the_fly_in():
    js = world_map._JS
    assert "renderWorldCopies: false" in js            # never two Africas (D196)
    assert "'globe'" in js and "'mercator'" in js  # the 2D / 3D switch (D198)
    assert "fill-extrusion" in js and "pitch: 62" in js  # down into the buildings in 3D (D197)
    assert "_send('picked'" in js                         # the second click opens the crack card


def test_from_far_the_real_earth_in_black_and_white_and_close_in_the_street_map():
    js = world_map._JS
    assert "BlueMarble" in js and "'raster-saturation': -1" in js  # NASA's Earth, in grey (D199)
    assert "slshade" in js and "slrings" in js                      # lit from the top left, rings around
    assert "sl-grid" not in js and "sl-city" not in js   # no grid lines, no city lights: only the crack points glow
    assert "FAR(0, 1)" in js                             # names hidden from far, back close in


def test_the_place_the_map_is_down_at_goes_back_to_the_wall():
    js = world_map._JS
    assert "_keep('focus', p.number)" in js and "_keep('focus', 0)" in js  # D200: in on click, cleared on the way back


def test_the_stars_show_in_light_mode_too():
    """D205: the cosmos in both modes, white stars on a dark page, dark grey ones on a white page."""
    assert ".slmap-root.space .slstars { opacity: 1; }" in world_map.CSS and ":not(.light) .slstars" not in world_map.CSS
    assert "rgba(30,34,40," in world_map._JS and "c._light === light" in world_map._JS


def test_the_dots_are_small_from_far_and_grow_on_the_way_down():  # D256
    from pathlib import Path
    src = Path(world_map.__file__).read_text(encoding="utf-8")
    assert "width: var(--s, 7px)" in src and "(7 + 9 * k)" in src and "dots(root); });" in src


def test_the_map_shows_one_level_or_all_cases():  # D257
    js = world_map._JS
    assert "'All cases'" in js and "'Expert needed'" in js and "filter(root)" in js
    assert world_map.points([{"number": 1, "lat": 0, "lon": 0, "colour": "#fff", "tip": "", "level": "Category 3"}])[0]["level"] == "Category 3"
