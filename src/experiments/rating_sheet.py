"""Rating sheet for the expert (D220): the questions and how they feed the risk matrix, then each case with its two
photos, our draft level, the app's output and empty fields for the expert's own level and reason.

Input (local, never committed: it points to photos, rule 9): a JSON file
    {"title": "...", "cases": [{"id": "C1", "title": "Column", "element": "path/to/whole_element.jpg",
                                "crack": "path/to/close_up.jpg" or null, "crop": [x0, y0, x1, y1] or null,
                                "card_placed": false, "note": "Measured with the bank card: ...",
                                "ours": {"level": "Category 3", "why": "One sentence."}}, ...]}
"crack" is the close-up; without it the close-up is cut from the element photo with "crop" (as on 30 Nov).

Usage, from the repository root:
    python src/experiments/rating_sheet.py data/enrique_50/cases.json            # run the app, then the PDF
    python src/experiments/rating_sheet.py data/enrique_50/cases.json --no-run   # the PDF from the stored results
The app's outputs are stored beside the input as app_results.json; the PDF as rating_sheet.pdf (both in data/).
"""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
LEVELS = ("Category 1", "Category 2", "Category 3", "Not sure yet", "Retake")


# ---------- the photos ----------

def _open(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def photos(case: dict, base: Path) -> tuple[Image.Image, Image.Image]:
    """(close-up, whole element) for one case."""
    element = _open(base / case["element"])
    if case.get("crack"):
        return _open(base / case["crack"]), element
    if not case.get("crop"):
        raise ValueError(f'{case["id"]}: neither "crack" nor "crop"')
    return element.crop(tuple(case["crop"])), element


def _jpeg(im: Image.Image, side: int = 900) -> bytes:
    im = im.copy()
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=85)  # a fresh JPEG: no metadata from the original (rule 9)
    return buf.getvalue()


# ---------- the app ----------

def run_app(cases: list[dict], base: Path) -> dict:
    """Each case through the app's own pipeline, as an upload from the phone page: photo 1, then photo 2."""
    import threading

    import torch

    from app.core import PhotoRejected, Wall, analyse, analyse_element
    from element.predict import load as load_element_model
    from element.spalling import load as load_spalling_model
    from quality.scene import load as load_scene_model
    from segmentation.learn import current_model
    from segmentation.train import load_checkpoint
    device = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    try:
        model = load_checkpoint(current_model(), device)
    except Exception:  # noqa: BLE001  some layers have no MPS kernel: fall back to the CPU
        device = "cpu"
        model = load_checkpoint(current_model(), device)
    element_model, scene_model = load_element_model(device=device), load_scene_model(device=device)
    spalling_model, gpu, wall = load_spalling_model(device=device), threading.Lock(), Wall()
    out = {}
    for c in cases:
        close, element = photos(c, base)
        r_out: dict = {"statement": None}
        try:
            r = analyse(_jpeg(close, 4000), True, True, wall, model, device, gpu, scene_model,
                        bool(c.get("card_placed")), test=False)
            r.real_photos = True  # D113: no width guessed from photo 2
            r_out["statement"] = r.statement
            if r.statement in ("Crack found", "Not sure yet"):
                try:
                    analyse_element(_jpeg(element, 4000), r, wall, element_model, device, gpu, scene_model,
                                    crack_model=model, spalling_model=spalling_model)
                except PhotoRejected as e:
                    r_out["element_refused"] = str(e)
            t = r.triage or {}
            d = r.to_dict()
            crack = d.get("crack") or {}
            r_out.update(level=t.get("level") or r.statement, reason=t.get("reason") or r.reason,
                         element=t.get("element_name"), pattern=t.get("pattern_name"),
                         width=(f'{crack["width_max_mm"]:.2f} mm' if d.get("measured")
                                and crack.get("width_max_mm") is not None else None),
                         risks=t.get("risks"))
        except PhotoRejected as e:
            r_out.update(level="Retake", reason=str(e))
        out[c["id"]] = r_out
        print(f'{c["id"]}: {r_out.get("level")} | {r_out.get("element")} | {r_out.get("pattern")} | '
              f'{r_out.get("width")}', flush=True)
    return out


# ---------- the page ----------

CSS = """
@page { size: A4; margin: 14mm 14mm 16mm 14mm; }
body { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; font-size: 9.5pt; color: #1d2125; }
h1 { font-size: 21pt; margin: 0 0 2mm; letter-spacing: .3px; }
h2 { font-size: 13pt; margin: 6mm 0 2mm; border-bottom: 1.5px solid #1d2125; padding-bottom: 1mm; }
h3 { font-size: 10.5pt; margin: 4mm 0 1.5mm; }
.sub { color: #6b747d; margin-bottom: 3mm; }
p { margin: 1.2mm 0; line-height: 1.38; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 3mm; }
th, td { border: 1px solid #b9c0c6; padding: 1.3mm 2mm; vertical-align: top; text-align: left; line-height: 1.3; }
th { background: #eef0f2; font-weight: 600; }
td.k { font-weight: 700; white-space: nowrap; width: 9mm; }
.src { white-space: nowrap; font-weight: 600; }
.r { color: #a3141f; font-weight: 700; }
.tagR { display: inline-block; padding: 0 1.5mm; border-radius: 2px; font-size: 8pt; font-weight: 700; color: #fff; }
.res { background: #2f6db5; } .loc { background: #2e8b57; } .mod { background: #8a4fbf; } .no { background: #8a939b; }
.small { font-size: 8.3pt; color: #4b535a; }
.box { border: 1px solid #b9c0c6; padding: 2mm 3mm; margin: 2mm 0; background: #fafbfb; }
.page { margin-top: 8mm; }
.case { display: grid; grid-template-columns: 10mm 44mm 44mm 1fr; gap: 3mm; padding: 2.2mm 0; font-size: 8.6pt; border-top: 1px solid #b9c0c6;
        page-break-inside: avoid; }
.case .id { font-weight: 800; font-size: 13pt; }
.case .ph { background: #f1f2f3; height: 44mm; display: flex; align-items: center; justify-content: center; }
.case .ph img { max-width: 44mm; max-height: 44mm; }
.case .t { font-weight: 700; font-size: 10.5pt; }
.case .note { color: #6b747d; }
.line { margin-top: 1.4mm; }
.lab { font-weight: 700; display: inline-block; min-width: 17mm; }
.lvl { font-weight: 700; }
.c1 { color: #2e7d32; } .c2 { color: #b26a00; } .c3 { color: #c62828; } .cu { color: #4b535a; }
.ask { margin-top: 2mm; padding-top: 1.5mm; border-top: 1px dashed #b9c0c6; }
.why { border-bottom: 1px solid #1d2125; height: 4.5mm; }
table.q td, table.q th { font-size: 8.4pt; padding: 1mm 1.6mm; }
"""

# The questions (Assessment Matrix v1.1 codes), who answers them in the app today, and what they give in the matrix.
# Source: R = the resident (drawn questions), P = the place and the date, M = our models, - = not asked.
QUESTIONS = [
    ("A · The building", [
        ("A1", "Floors above and under the ground", "R P", "Drawn floor by floor; the map (OpenStreetMap) suggests a number to confirm.", "C = 3 if more than 5 floors (D295)"),
        ("A2", "Structural system: what carries it", "R", "Pictures: concrete frame, frame with block infill, brick or block walls, concrete walls, stone, steel, wood, earth.", "No points; tells infill (E 1) from load-bearing (E 3)"),
        ("A3", "Year built", "R P", "Age in plain steps; the map's year where mapped.", "C +1 vulnerable if before 1980 or unknown"),
        ("A4", "Floors added on top later", "R", "“What happened?”, a picture.", "C +1 vulnerable"),
        ("A5", "Open ground floor (posts, cars, a shop)", "R", "“What happened?”, a picture.", "C +1 vulnerable (soft storey)"),
        ("A6", "Earlier damage", "R", "“What happened?”: earthquake, damaged before, repaired.", "No points; read with the crack"),
        ("A7", "Builder", "R", "Company with an expert, local builder, family, aid group.", "C +1 vulnerable if no expert"),
        ("A8", "Homes and people", "R", "Number of homes; the people estimated with the UN household size of the country.", "C +1 if more than 20 homes"),
        ("A9", "Shape upward", "R", "Same size, smaller at the top, overhang, tower on a base, steps.", "C +1 vulnerable if overhang or tower"),
        ("A10", "Touching neighbours", "P", "Read from the map (OpenStreetMap): which sides of the building touch a neighbour.", "No points"),
        ("A11", "Slope and soil", "R", "Flat, slope, cut into a hill, edge of a drop; rock, wet, filled.", "C +1, next-earthquake risk only"),
        ("A12–A14", "Fire, flood, explosion, repaired", "R", "“What happened?”, pictures.", "No points"),
        ("A15", "Heavier use than built for", "R", "“What happened?”, a picture.", "C +1 vulnerable"),
        ("A16", "A wall removed or cut", "R", "“What happened?”, a picture.", "C +1 vulnerable"),
    ]),
    ("B · The event (from the place and the date)", [
        ("B1", "The earthquake: magnitude, distance, depth, date", "P", "USGS catalogue at the shared place, before the photo's date.", "No points (read with the crack)"),
        ("B2", "Seismic hazard (zone)", "P", "GEM Global Seismic Hazard Map 2023: PGA on rock, 10% in 50 years; low, moderate, high, very high.", "C +1 if high or very high, next-earthquake risk only"),
        ("B3", "Aftershocks", "P", "USGS: M4 or more within 100 km, 30 days before to 30 days after the photo.", "C +1 if ongoing, next-earthquake risk only"),
    ]),
    ("C · The crack", [
        ("C1", "Element: column, beam, joint, wall, slab", "M", "Element model on photo 2 (the whole element); any doubt counts as a column.", "E 0–3"),
        ("C2", "Material: concrete or masonry", "R", "Knock test: the resident knocks on the element beside the crack and picks the sound (solid concrete, hollow block or brick, don\u2019t know).", "Width scale for S"),
        ("C3", "Floor, inside or outside, place on the plan", "R", "Tapped on the drawn building.", "No points"),
        ("C4", "Pattern: how the crack runs on the element", "M", "Written rules from the crack's direction against the element's edges (horizontal, vertical, diagonal, X, map).", "M 0–3"),
        ("C5", "Offset (the two sides slid)", "M", "Opening and sliding measured from the crack's two faces.", "S +1 or +2"),
        ("C6", "Width", "M", "Measured in mm with a bank card next to the crack. Without a card: estimated from the photo, less exact (part 4).", "S 0–3"),
        ("C7", "How many elements are cracked", "M", "The crack model counts every crack in the two photos.", "C +1"),
        ("C8", "Was the crack there before?", "R", "Asked after the photo.", "C −1 unchanged, +1 bigger"),
        ("C9", "Is it growing?", "M", "Measured against an earlier photo of the same crack, only beyond the error.", "C +1"),
        ("C10", "Other signs", "R M", "Doors stick, cracking sounds, sagging, damp (resident); rust stains, exposed steel (models).", "C +1 each; exposed steel is Category 3"),
    ]),
    ("D · Red flags (asked first, one question with pictures)", [
        ("D1–D8", "Leans, collapse or sagging, bent bars or crushed core, X crack in a column with pieces falling, stairs torn away, ground movement, loose parapet or panel, gas, live wires or flooding", "R", "One question, a picture for each, tap all.", "Any one: Category 3, with what to do now"),
    ]),
]

SOURCE = {"R": ('res', "Resident"), "P": ('loc', "Place + date"), "M": ('mod', "Models"), "-": ('no', "Not asked")}


def _src(code: str) -> str:
    return " ".join(f'<span class="tagR {SOURCE[s][0]}">{SOURCE[s][1]}</span>' for s in code.split())


def intro_html() -> str:
    rows = []
    for group, qs in QUESTIONS:
        rows.append(f'<tr><th colspan="5">{html.escape(group)}</th></tr>')
        for code, q, src, how, gives in qs:
            rows.append(f'<tr><td class="k">{code}</td><td>{html.escape(q)}</td><td class="src">{_src(src)}</td>'
                        f'<td>{html.escape(how)}</td><td>{html.escape(gives)}</td></tr>')
    return f"""
<h2>1 · What we ask, and who answers it</h2>
<p>Every question has a code (A building, B event, C crack, D red flags). It is answered by the
<span class="tagR res">Resident</span> (questions with pictures, drawn on the phone before the photo), by the
<span class="tagR loc">Place + date</span> (looked up from where and when the photo was taken, only if the resident shares it) or by our
<span class="tagR mod">Models</span> (read from the two photos). The last column says what it gives in the risk matrix (section 2).
“Don’t know” is always allowed: it gives no points, and the matrix scores the best and the worst case instead.</p>
<table class="q"><tr><th>Code</th><th style="width:40mm">Question</th><th style="width:30mm">Answered by</th><th>How</th><th style="width:34mm">Gives in the matrix</th></tr>{''.join(rows)}</table>
"""


MATRIX = """
<h2 class="page">2 · How the answers become a level (Assessment Matrix v1.1, our proposal)</h2>
<div class="box"><b>Score = E + M + S + C</b> &nbsp;→&nbsp; 0–3: <b class="c1">Category 1</b> monitor (new photo in 6 months) ·
4–5: <b class="c2">Category 2</b> expert soon · 6 or more: <b class="c3">Category 3</b> expert now ·
best and worst case differ: <b class="cu">U, Not sure yet</b>.</div>
<h3>Decision order</h3>
<p>1. <span class="r">Red flags</span> (any yes) → Category 3, leave the building. 2. E element, M mechanism, S severity, each 0–3.
3. C: change modifiers (no cap) and context modifiers (together at most +3; more than 5 floors is +3 at once). 4. Score → category, then the overrides.
5. Unknown answers: best and worst case; same category → show it, different → U. 6. Risk now: without the hazard (B2, B3, A11);
next earthquake: the full score. 7. A building takes the highest category of its cracks.</p>
<h3>Overrides (always)</h3>
<p>E = 3 and M = 3 (brittle on a key element) → at least Category 3, whatever the width. E = 3 and S ≥ 1 → at least 2.
E = 0 (finish only) → at most 1. A corrosion crack along a bar without spalling → risk now at most 2.
Last: if E, M or S is 0 → at most Category 2, also after E = 3 and M = 3.</p>
<table><tr><th style="width:9mm">E</th><th>Element (C1)</th><th style="width:9mm">S</th><th>Concrete</th><th>Masonry (BRE 251)</th><th>Without a card</th></tr>
<tr><td class="k">3</td><td>Column, load-bearing wall, beam–column joint, foundation or wall base</td><td class="k">0</td><td>&lt; 0.3 mm</td><td>&lt; 1 mm</td><td>hair-thin, visible only up close</td></tr>
<tr><td class="k">2</td><td>Beam, slab, stairs, spandrel above a door</td><td class="k">1</td><td>0.3–1 mm</td><td>1–5 mm</td><td>visible from 2 m</td></tr>
<tr><td class="k">1</td><td>Infill wall in a frame, partition, parapet, cladding</td><td class="k">2</td><td>1–3 mm</td><td>5–15 mm</td><td>a coin edge fits</td></tr>
<tr><td class="k">0</td><td>Plaster or finishing layer only</td><td class="k">3</td><td>&gt; 3 mm, spalling, bars visible</td><td>&gt; 15 mm, loose bricks</td><td>you can see into it</td></tr></table>
<p class="small">S: offset +1 a little, +2 clearly; spalling → S ≥ 2; at most 3.</p>
<table><tr><th style="width:30mm">M · Element</th><th>Pattern → M (0 cosmetic · 1 bending · 2 moderate · 3 brittle)</th></tr>
<tr><td>Any</td><td>fine random network, plaster crack at a window corner → 0 · along a bar (rust) → 1</td></tr>
<tr><td>Column</td><td>horizontal at top or bottom → 1 · vertical along it → 2 · diagonal or X (shear), horizontal with crushing, any crack in a short column, along a bar at a lap with spalling → 3</td></tr>
<tr><td>Beam</td><td>vertical at support or mid-span (bending) → 1 · diagonal near the support (shear) → 3</td></tr>
<tr><td>Joint</td><td>along the beam–column interface → 2 · diagonal or X in the joint → 3</td></tr>
<tr><td>RC wall or core</td><td>horizontal at the base, no offset → 1 · with offset (sliding), diagonal or X, crushing → 3</td></tr>
<tr><td>Load-bearing masonry</td><td>vertical, thin, mid-wall → 1 · vertical at a corner → 2 · diagonal, stepped, X, horizontal with offset → 3</td></tr>
<tr><td>Infill wall</td><td>gap to the frame → 1 · diagonal, stepped or X → 2 · crushed corner next to a column → 2 (check the column)</td></tr>
<tr><td>Slab · stairs</td><td>map or parallel fine cracks → 0 · ring around a column (punching) → 3 · stairs at the landing → 2</td></tr></table>
<table><tr><th>C · Modifiers</th><th style="width:16mm">Points</th></tr>
<tr><td><b>Change</b> (no cap): 2–3 elements or several floors (C7); bigger since the earthquake, growing (C8, C9), doors stick or cracking sounds (C10)</td><td>+1 each</td></tr>
<tr><td>There before the earthquake, unchanged (C8)</td><td>−1</td></tr>
<tr><td><b>Context</b> (together at most +3): vulnerable (A3 before 1980, A4, A5, A7, A9, A15, A16; counts once)</td><td>+1</td></tr>
<tr><td>Two or more vulnerable answers and E = 3</td><td>+1</td></tr>
<tr><td>More than 5 floors (A1, D295)</td><td>C = 3</td></tr>
<tr><td>Many people: more than 20 homes or a public use (A8)</td><td>+1</td></tr>
<tr><td>High hazard or aftershocks (B2, B3), soft or wet ground, edge of a drop (A11): <i>next-earthquake risk only</i></td><td>+1</td></tr></table>
<p class="small">Example: a column (E 3) with a horizontal crack at the top (M 1), 0.5 mm in concrete (S 1), in a block of flats from 1975 with 6 floors
(A3 +1, A1 +1): 3 + 1 + 1 + 2 = 7 → Category 3. Without the building questions it would be 5, Category 2.</p>
<div class="box small"><b>What the app does today.</b> Since 8 December the app\u2019s category comes from this score (matrix v1.1).
Two gates come first: a red flag or exposed steel is Category 3 at once, and an unusable photo is a Retake. Most cases below have no bank card,
so the width is <b>estimated</b> from the photo, not measured. For these cases the sheet shows the category the score gives with the estimated
width, marked \u201cestimated\u201d; it is less exact than a measured one (see part 4). All points are illustrative until calibrated with your levels.
The app never issues a clearance; an expert confirms every Category 3.</div>
"""


def _lvl_class(level: str | None) -> str:
    return {"Category 1": "c1", "Category 2": "c2", "Category 3": "c3"}.get(level or "", "cu")


_CAT = re.compile(r"Category (\d)")


def estimate(a: dict) -> tuple[str | None, str | None, bool]:
    """The category the score gives when the app says Not sure yet: (worst, best, width estimated).
    Not sure yet comes from an estimated width or an unknown answer (best and worst case differ); the sheet shows the
    worst case, the cautious one, and names the best case beside it."""
    if a.get("level") != "Not sure yet":
        return a.get("level"), None, False
    reason = a.get("reason") or ""
    cats = _CAT.findall(a.get("would") or "") or _CAT.findall(reason.split("(")[0])
    if not cats:
        return None, None, "S estimated" in reason
    lo, hi = min(cats), max(cats)
    return f"Category {hi}", (f"Category {lo}" if lo != hi else None), "S estimated" in reason


def _why_range(reason: str) -> str:
    parts = []
    if "infill or load-bearing not known" in reason:
        parts.append("the wall carries no load")
    if "unclear type" in reason:
        parts.append("the crack is of a harmless type")
    return " and ".join(parts) or "the open answers are the better ones"


def case_html(c: dict, app: dict | None, base: Path) -> str:
    close, element = photos(c, base)
    img = lambda im: f'<img src="data:image/jpeg;base64,{base64.b64encode(_jpeg(im)).decode()}">'  # noqa: E731
    ours = c.get("ours") or {}
    a = app or {}
    bits = [a.get("element"), a.get("pattern"), a.get("width")]
    seen = " · ".join(html.escape(str(b)) for b in bits if b) or "nothing read"
    risks = a.get("risks") or {}
    risk = (f' · risk now {html.escape(risks["now"].lower())}, next earthquake {html.escape(risks["quake"].lower())}'
            if risks.get("now") else "")
    worst, best, est = estimate(a)
    extra = " · ".join(html.escape(x) for x in (a.get("model"), (f"Read: {seen}" if any(bits) else None)) if x) + risk
    if a.get("level") == "Not sure yet" and worst:
        tags = ["estimated: no bank card, the width is guessed from the photo"] if est else []
        if best:
            tags.append(f"{best} if {_why_range(a.get('reason') or '')}")
        shown = f'{html.escape(worst)} <span class="small">({html.escape("; ".join(tags))})</span>' if tags else html.escape(worst)
        reason = (a.get("reason") or "").replace(", so an expert decides", "").replace(
            ": the width needs a bank card next to the crack", "")
        app_line = (f'<span class="lvl {_lvl_class(worst)}">{shown}</span> — {html.escape(reason)}'
                    f'<br><span class="small">{extra} · (the app itself says Not sure yet until '
                    f'{"the width is measured" if est else "the open answers are known"})</span>')
    elif app:
        app_line = (f'<span class="lvl {_lvl_class(a.get("level"))}">{html.escape(a.get("level") or "not run")}</span>'
                    f' — {html.escape(a.get("reason") or "")}<br><span class="small">{extra}</span>')
    else:
        app_line = '<span class="small">not run yet</span>'
    return f"""<div class="case"><div class="id">{html.escape(c["id"])}</div>
<div class="ph">{img(close)}</div><div class="ph">{img(element)}</div>
<div><div class="t">{html.escape(c.get("title") or "")}</div>
{f'<div class="note">{html.escape(c["note"])}</div>' if c.get("note") else ''}
<div class="line"><span class="lab">Our draft</span><span class="lvl {_lvl_class(ours.get("level"))}">{html.escape(ours.get("level") or "—")}</span>
{(' — ' + html.escape(ours["why"])) if ours.get("why") else ''}</div>
<div class="line"><span class="lab">The app</span>{app_line}</div>
<div class="ask"><b>Your level:</b> ☐ 1 &nbsp; ☐ 2 &nbsp; ☐ 3 &nbsp; ☐ cannot tell
<div class="line">Why?</div><div class="why"></div></div></div></div>"""


ESTIMATE = """<h2 class="page">4 · Estimated categories: why the app is less exact here</h2>
<p>The app measures the crack width in millimetres only when a bank card lies next to the crack: the card is 85.6 mm wide and gives the
scale. Without a card the width can only be <b>estimated</b> from the photo (S in the score), and a guess can be wrong by a whole step on the
width scale, e.g. 0.3 mm read as 1 mm. The app itself then does not give a category: it says <b>Not sure yet</b>, because any doubt goes to an
expert. Most photos in this sheet have no card, so to let you compare we show the category the score gives with the estimated width,
marked \u201cestimated\u201d. Where an answer is open (most often whether a wall carries load), the score has a best and a worst case; we show
the worst case, the cautious one, and name the best case beside it.</p>
<p><b>These estimated categories are less exact than the app with a card.</b> They show how our written rules read a crack, not a measurement.
Where your level differs from them, please tell us why: that is exactly what we need to correct the rules.</p>"""


def page_html(spec: dict, app: dict, base: Path) -> str:
    cases = spec["cases"]
    head = f"""<h1>{html.escape(spec.get("title") or f"{len(cases)} CRACKS: YOUR LEVEL")}</h1>
<div class="sub">Second Look · Jerome Eid and Luis Sebastian Wulf, IAAC Barcelona · {date.today().strftime("%d %B %Y").lstrip("0")}</div>
<p>Thank you for the call on 30 November. This sheet has three parts: <b>1</b> the questions the app asks and who answers them,
<b>2</b> how the answers become a level (our proposed matrix), <b>3</b> {len(cases)} cases. For each case please give the level you would give
from these photos alone, and one sentence why. “Cannot tell” is a good answer too. Beside each case we show our own draft level and what the
app gives, so you can see where we and the app differ. Your levels will correct our written rules; they are not a decision about any building.</p>
<table><tr><td class="k" style="width:26mm">Category 1</td><td>Routine: photograph it again in 6 months.</td></tr>
<tr><td class="k">Category 2</td><td>Simple advice now, photograph it again in 1 month.</td></tr>
<tr><td class="k">Category 3</td><td>An expert must look.</td></tr>
<tr><td class="k">Cannot tell</td><td>The photos are not enough: say what is missing.</td></tr></table>
<p>Name (optional): ____________________________ &nbsp; Date: ______________ &nbsp; May we use these answers in our student work, without your name? ☐ yes ☐ no</p>"""
    body = "".join(case_html(c, app.get(c["id"]), base) for c in cases)
    note = spec.get("photos_note") or "Photo 1: the crack. Photo 2: the element around it."
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Second Look rating sheet</title><style>{CSS}</style></head>
<body>
{head}{intro_html()}{MATRIX}<h2 class="page">3 · The cases</h2><p class="small">{html.escape(note)}</p>{body}{ESTIMATE}</body></html>"""


def to_pdf(html_path: Path, pdf_path: Path) -> None:
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}", html_path.as_uri()], check=True, capture_output=True, timeout=180)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cases", type=Path)
    ap.add_argument("--no-run", action="store_true", help="use the stored app results")
    args = ap.parse_args(argv)
    spec = json.loads(args.cases.read_text(encoding="utf-8"))
    base = args.cases.resolve().parent
    stored = base / "app_results.json"
    app = json.loads(stored.read_text(encoding="utf-8")) if stored.exists() else {}
    if not args.no_run:
        app.update(run_app(spec["cases"], base))
        stored.write_text(json.dumps(app, indent=1, ensure_ascii=False), encoding="utf-8")
    html_path = base / "rating_sheet.html"
    html_path.write_text(page_html(spec, app, base), encoding="utf-8")
    to_pdf(html_path, base / "rating_sheet.pdf")
    print(f"PDF: {base / 'rating_sheet.pdf'}")


if __name__ == "__main__":
    main()
