"""The Second Look word mark, as on the cover of the midterm deck: the two O's of "Look" are scan frames, side by side
(D38). Since 12 Nov (D76): nothing moves. Since 18 Nov (D82): one O in white, one in the scan cyan, on the dark
concrete page. Since 3 Dec (D177): a still crack inside the second frame; since 7 Dec (D206) black, from top to bottom.
Since 6 Dec (D193): the frames are a small o's height, not a capital's; since 7 Dec (D208) larger again, the
name smaller. Spec: spec/features/class_demo.md."""

import html

FRAME = "M5 18 L5 5 L18 5 M32 5 L45 5 L45 18 M45 32 L45 45 L32 45 M18 45 L5 45 L5 32"  # four corners of a scan frame
GREY, INK = "#22d3ee", "#eef1f5"  # GREY is the second frame: the scan cyan since D82
CRACK = "M25 2 L22 10 L27 17 L23 25 L28 33 L24 40 L26 48"  # D206: top to bottom through the second frame, drawn
CRACK_INK = "#000000"  # D206: black (was the app's crack magenta, D177)

# Sizes in em of the title (264 x 136 px mark). D193 (6 Dec): the frames span a small o's height, no longer the
# capital height, so "Look" reads as a word; same proportions, on the baseline. D208 (7 Dec): the frames larger against
# the letters (1.1em to 1.35em wide), between a small o and a capital, while the whole name is set smaller.
LOGO_CSS = f"""
.logo-oo {{ display: inline-block; width: 1.35em; height: 0.695em; vertical-align: -0.03em; margin: 0 0.02em 0 0.03em; }}
.logo-oo .oo-frame {{ fill: none; stroke-width: 10; }}  /* the letters' own weight: one font across the name */
.logo-oo .oo-a {{ transform: translate(13px, 10px) scale(2.28); }}
.logo-oo .oo-b {{ transform: translate(139px, 10px) scale(2.28); }}
.logo-oo .oo-crack {{ fill: none; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round; }}
"""


def logo_oo() -> str:
    """The two O's: one in white, one in cyan, side by side; a crack in the second (D177)."""
    return (f'<svg class="logo-oo" viewBox="0 0 264 136" aria-hidden="true">'
            f'<g class="oo-b"><path class="oo-frame" stroke="{INK}" d="{FRAME}"/>'
            f'<path class="oo-crack" stroke="{CRACK_INK}" d="{CRACK}"/></g>'
            f'<g class="oo-a"><path class="oo-frame" stroke="{GREY}" d="{FRAME}"/></g></svg>')


def logo_title(name: str = "Second Look") -> str:
    """The name with its last "oo" replaced by the mark; screen readers get the plain name."""
    head, oo, tail = name.rpartition("oo")
    if not oo:
        return html.escape(name)
    return (f'<span class="logo" role="img" aria-label="{html.escape(name)}">'
            f'{html.escape(head)}{logo_oo()}{html.escape(tail)}</span>')


def favicon(size: int = 64):
    """D161: the browser tab's icon: one scan frame of the mark, cyan on the dark page, with the crack
    through it, light so it shows on the dark (D252), as a PIL image. Drawn large, then made small, for smooth lines."""
    from PIL import Image, ImageDraw
    out, size = size, size * 4
    k = size / 50
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, size - 1, size - 1), radius=int(12 * k), fill=(11, 13, 17, 255))
    w = max(2, int(5 * k))
    for path in FRAME.split("M")[1:]:  # each corner: three points
        pts = [tuple(float(v) * k for v in p.split()) for p in path.replace("L", ",").split(",")]
        d.line(pts, fill=(34, 211, 238, 255), width=w, joint="curve")
    crack = [tuple(float(v) * k for v in p.split()) for p in CRACK[1:].split("L")]
    d.line(crack, fill=(238, 241, 245, 255), width=int(4.5 * k), joint="curve")
    return im.resize((out, out), Image.LANCZOS)
