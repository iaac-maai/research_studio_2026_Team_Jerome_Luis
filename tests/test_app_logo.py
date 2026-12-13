import xml.etree.ElementTree as ET

from app.logo import LOGO_CSS, logo_oo, logo_title


def test_the_two_os_of_look_become_the_mark():
    out = logo_title()
    assert out.startswith('<span class="logo" role="img" aria-label="Second Look">Second L<svg')
    assert out.endswith("</svg>k</span>")  # "Second L" + mark + "k"; the page sets the capitals
    assert "<Look" not in logo_title("Second <Look>")  # escaped


def test_mark_is_valid_svg_with_two_frames_and_a_crack_in_the_second():
    root = ET.fromstring(logo_oo())
    groups = root.findall("{http://www.w3.org/2000/svg}g") or list(root)
    assert root.get("aria-hidden") == "true" and len(groups) == 2
    cracks = [p for p in root.iter() if p.get("class") == "oo-crack"]
    assert len(cracks) == 1  # D177: one crack, in the second frame
    second = [g for g in groups if g.get("class") == "oo-b"][0]
    assert cracks[0] in list(second)


def test_the_logo_stands_still():
    assert "animation" not in LOGO_CSS and "@keyframes" not in LOGO_CSS  # GitHub's look: nothing moves (D76)


def test_the_frames_are_larger_than_a_small_o_and_the_name_stays_on_top():
    import re
    from app.theme import phone_css
    w = float(re.search(r"\.logo-oo \{[^}]*width: ([\d.]+)em", LOGO_CSS).group(1))
    assert w > 1.1  # D208: larger than D193's small o
    assert "position: sticky" in phone_css() and ":has(.gh-header)" in phone_css()  # D208: top left, always


def test_the_tab_icon_is_a_bracket_with_the_crack():
    from app.logo import favicon
    im = favicon(64)
    assert im.size == (64, 64)
    r, g, b, _ = im.getpixel((30, 32))  # the crack's middle: light, on the dark tile
    assert min(r, g, b) > 180
