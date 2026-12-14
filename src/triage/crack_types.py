"""D167: every crack type of the risk matrix with a small technical drawing, its failure mode and what it can mean.
The mode comes from the matrix itself (`risk_matrix_v3.json`, "mode"), so the words and the rule cannot part: shear and
joint cracks are brittle, and on a main element a brittle type is Category 3 (`matrix.assess`). Words and drawings
only; they never set a level. Sources by number from docs/sources.md. Spec: spec/features/enrique_rules.md."""

from __future__ import annotations

import html

from triage.matrix import MODES, PATTERN_NAMES, PATTERNS

CRACK = "#ff2d95"  # the crack's magenta on every photo (D161)
MODE_WORDS = {
    "ductile": "Ductile: it bends and warns before it fails.",
    "brittle": "Brittle: it can fail suddenly, without warning.",
    "unclear": "Not clear from a photo: it can be ductile or brittle.",
}

# what each type can mean, in plain words, with its basis
MEANS = {
    "surface_map": ("A net of fine cracks in the surface: drying of the concrete or plaster.",
                    "FEMA 306 [93] treats it outside earthquake damage; on a main element still Category 2 (D164)."),
    "flexural": ("Across the beam or slab, from bending: the element carries and shows it.",
                 "FEMA 306 [93]: flexural cracks run across the member."),
    "diagonal_shear": ("Slanted across the element, from shear: the concrete is torn at an angle.",
                       "FEMA 306 [93]: shear cracks diagonal; Enrique: shear counts as brittle (D167)."),
    "along_bar": ("Along a steel bar: the bar may rust and swell, or lose its grip.",
                  "Reference thesis [46], ch. 2 to 4: splitting along bars."),
    "column_horizontal": ("Flat across the column. A photo cannot tell which of three it is (below): an expert "
                          "looks.", "Enrique's question, 30 Nov 2026; EMS-98 [119] p. 16; FEMA 306 [93]."),
    "spalling_exposed_bar": ("Pieces of concrete have fallen and a bar shows: the cover is gone.",
                             "EMS-98 [119] p. 16, grade 3: spalling of concrete cover."),
    "joint": ("Where the beam meets the column: the knot of the frame.",
              "EMS-98 [119] p. 16, grade 3: cracks in beam-column joints; brittle (D167)."),
}

# Enrique's "flat crack across the column": the three readings (D167)
COLUMN_FLAT = [
    ("cold", "A construction joint",
     "Straight, at one height, all around the column, often at the floor or beam line, where one pour stopped. "
     "Mostly harmless.", "assumption, to ask Enrique"),
    ("bend", "A bending crack",
     "Fine, repeating up the column, mostly on one face: sideways load bent it. Ductile while thin.",
     "FEMA 306 [93]: flexural cracks run horizontally in wall piers"),
    ("crush", "Sliding or crushing",
     "Near the top or bottom, with an offset, spalling or bars showing. Brittle: an expert must see it.",
     "EMS-98 [119] p. 16, grades 3 and 4"),
]


def _svg(body: str, w: int = 120, h: int = 90) -> str:
    return (f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" xmlns="http://www.w3.org/2000/svg" '
            f'fill="none" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')


def _el(d: str) -> str:  # the element, thin as an architect draws it
    return f'<path d="{d}" stroke="currentColor" stroke-width="1.3" fill="rgba(127,127,127,.08)"/>'


def _c(d: str, w: float = 2) -> str:
    return f'<path d="{d}" stroke="{CRACK}" stroke-width="{w}"/>'


COLUMN = _el("M48 6H72V84H48Z")
BEAM = _el("M6 30H114V54H6Z")
WALL = _el("M14 10H106V80H14Z")
FRAME = _el("M10 8H34V84H10Z") + _el("M34 20H114V42H34Z")

DRAWINGS = {
    "surface_map": WALL + _c("M24 22l10 8 12-4 6 12 14-2 8 10M34 30l-2 14 10 8 12-4M52 38l4 14 16 6M66 36l10 14", 1.2),
    "flexural": BEAM + _c("M40 54V40M60 54V36M80 54V40"),
    "diagonal_shear": BEAM + _c("M20 54L36 30M96 54L84 30"),
    "along_bar": COLUMN + '<path d="M54 6V84" stroke="currentColor" stroke-width=".8" stroke-dasharray="3 3"/>'
                 + _c("M54 14V70", 1.8),
    "column_horizontal": COLUMN + _c("M48 46H72"),
    "spalling_exposed_bar": COLUMN + '<path d="M48 36l8-4 10 6 6-2v22l-8 4-10-4-6 2z" fill="rgba(127,127,127,.35)" '
                            'stroke="currentColor" stroke-width="1"/>' + '<path d="M54 30V66M66 30V66" stroke="#d29a4a" '
                            'stroke-width="2.4"/>',
    "joint": FRAME + _c("M18 20L34 40M24 18L34 30M34 22L46 40"),
    "cold": COLUMN + _c("M48 62H72", 1.6) + '<path d="M40 62H46M74 62H80" stroke="currentColor" stroke-width=".8" '
            'stroke-dasharray="2 2"/>',
    "bend": COLUMN + _c("M48 24H60M48 40H62M48 56H60", 1.4),
    "crush": COLUMN + _c("M48 70L60 74L72 70") + '<path d="M72 70l4 4-2 6" stroke="currentColor" stroke-width="1"/>'
             + '<path d="M56 74V84M64 74V84" stroke="#d29a4a" stroke-width="2"/>',
}


def info(pattern: str) -> dict:
    """{"key", "name", "mode", "mode_words", "means", "basis", "svg"} for one pattern of the matrix."""
    if pattern not in PATTERNS:
        raise ValueError(f"unknown pattern: {pattern!r}")
    mode = MODES[pattern]
    means, basis = MEANS[pattern]
    return {"key": pattern, "name": PATTERN_NAMES[pattern], "mode": mode, "mode_words": MODE_WORDS[mode],
            "means": means, "basis": basis, "svg": _svg(DRAWINGS[pattern])}


def gallery_html(mark: str | None = None) -> str:
    """Every type as a card, the case's own (`mark`) first and outlined; the flat crack with its three readings."""
    order = ([mark] if mark in PATTERNS else []) + [p for p in PATTERNS if p != mark]
    e = html.escape
    cards = []
    for p in order:
        t = info(p)
        extra = ""
        if p == "column_horizontal":
            extra = '<div class="ct-three">' + "".join(
                f'<div>{_svg(DRAWINGS[k]).replace('width="120" height="90"', 'width="72" height="54"')}'
                f'<b>{e(n)}</b><span>{e(w)}</span><i>{e(src)}</i></div>' for k, n, w, src in COLUMN_FLAT) + "</div>"
        cards.append(f'<div class="ct-card ct-{t["mode"]}{" ct-mine" if p == mark else ""}{" ct-wide" if extra else ""}">{t["svg"]}'
                     f'<div><b>{e(t["name"][0].upper() + t["name"][1:])}</b>'
                     f'{"<em>this case</em>" if p == mark else ""}'
                     f'<p class="ct-mode">{e(t["mode_words"])}</p><p>{e(t["means"])}</p>'
                     f'<p class="ct-basis">{e(t["basis"])}</p>{extra}</div></div>')
    return f'<style>{CSS}</style><div class="ct-grid">{"".join(cards)}</div>'


CSS = """
.ct-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:10px;margin:6px 0}
.ct-card{display:flex;gap:12px;align-items:flex-start;padding:12px;border:1px solid rgba(127,127,127,.25);border-radius:12px}
.ct-card>svg{flex:none}
.ct-card b{font-size:14px}
.ct-card em{display:block;width:fit-content;margin:4px 0 2px;font-size:11px;font-style:normal;padding:1px 8px;border-radius:999px;background:#22d3ee;color:#04222a}
.ct-mine,.ct-wide{grid-column:1/-1}
.ct-mine{border-color:#22d3ee;box-shadow:0 0 0 1px #22d3ee inset}
.ct-card p{margin:4px 0 0 !important;font-size:12.5px !important;line-height:1.4 !important}
.ct-card .ct-mode{font-weight:600}
.ct-brittle .ct-mode{color:#ff6b6b}
.ct-card .ct-basis{opacity:.65;font-size:11.5px !important}
.ct-three{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:8px}
.ct-three div{display:flex;flex-direction:column;gap:2px;font-size:11.5px;line-height:1.35}
.ct-three b{font-size:12px}
.ct-three i{opacity:.6;font-style:normal;font-size:10.5px}
"""
