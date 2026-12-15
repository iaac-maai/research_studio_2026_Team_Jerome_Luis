"""The resident's verdict card (D155): one card in the level's colour, a sign, a headline in plain words, the width
rounded, the rule's reason under "Why", and the one thing to do now. Wording only: the level comes from the written
rules in src/triage/ (rule 5) and nothing here changes it. Never "safe", never a clearance (rule 1).
Spec: spec/features/two_readers.md."""

from __future__ import annotations

import html
import math

from app.theme import ICONS, said, tone

# (headline, the line under it) for each answer the resident can get
PLAIN = {
    "Category 3": ("An expert must see this", "Your case goes to an expert now."),
    "Not sure yet": ("An expert will look at it", "Not a bad sign in itself: when the app is unsure, an expert "
                      "reviews your case first."),
    "Category 2": ("Check it again in a month", "Simple steps now, then a new photo in a month."),
    "Category 1": ("Keep an eye on it", "Photograph it again in about 6 months."),
    "Retake": ("Take the photo again", "The app could not read this photo."),
    "Crack found": ("Crack found: one more photo", "Photograph the whole column, beam or wall below."),
    "No crack found": ("No crack seen in this photo",
                       "This is not a safety check. If you see a crack, photograph it closer."),
}
CONFIRM = {"Category 3", "Not sure yet"}  # rule 4: an engineer confirms every Category 3 and every referral


def expert(text: str) -> str:
    """Luis, 14 Dec 2026: the resident reads "expert" where the rules say "engineer" (the person who confirms)."""
    import re
    if not text:
        return text
    t = re.sub(r"\bengineers\b", "experts", text)
    t = re.sub(r"\bEngineers\b", "Experts", t)
    t = re.sub(r"\bengineer\b", "expert", t)
    return re.sub(r"\bEngineer\b", "Expert", t)


# Luis, 14 Dec 2026: the answer in pictures, fewer words. Drawings only: the level and the width come from the rules
# and the measurement; nothing here changes them.
SCALE = (("Category 1", "1", "Watch"), ("Category 2", "2", "Act"), ("Category 3", "3", "Expert"))


def scale_html(key: str) -> str:
    """The three categories as one bar, this case's lit; "Not sure yet" lights none and says an expert decides."""
    if key not in ("Category 1", "Category 2", "Category 3", "Not sure yet"):
        return ""
    cells = "".join(f'<span class="vs-c vs-{n}{" on" if key == lv else ""}"><b>{n}</b><i>{w}</i></span>' for lv, n, w in SCALE)
    tag = '<span class="vs-q">? An expert decides</span>' if key == "Not sure yet" else ""
    return f'<div class="vscale{" vs-unsure" if key == "Not sure yet" else ""}" aria-hidden="true">{cells}{tag}</div>'


def gauge_html(mm: float | None, estimated: bool = False) -> str:
    """The width on a scale from 0.05 to 5 mm (log), ticks at 0.1, 0.3, 1 and 3 mm, the crack's mark on it."""
    if mm is None or not math.isfinite(mm) or mm <= 0:
        return ""
    x = lambda v: max(0.0, min(100.0, (math.log10(v) - math.log10(0.05)) / 2 * 100))
    ticks = "".join(f'<i style="left:{x(t):.1f}%"><em>{t:g}</em></i>' for t in (0.1, 0.3, 1, 3))
    w = width_words(mm).replace(" wide", "")
    return (f'<div class="vgauge{" est" if estimated else ""}"><span class="vg-lab">Width</span><div class="vg-bar">{ticks}'
            f'<b style="left:{x(mm):.1f}%"></b></div><span class="vg-val">{html.escape(w)}{" ?" if estimated else ""}</span>'
            '<span class="vg-mm">mm</span></div>')


def answer(statement: str, level: str | None) -> str:
    """The answer the card speaks for: the level once given, else the statement. A crack the model is unsure about
    stays Not sure yet (rule 2)."""
    if level in PLAIN and level != "Crack found":
        return level
    return statement if statement in PLAIN else "Not sure yet"


def width_words(mm: float | None) -> str:
    """'about 0.5 mm wide', one decimal at most; empty when not measured."""
    if mm is None or not math.isfinite(mm) or mm <= 0:
        return ""
    if mm < 0.1:
        return "under 0.1 mm wide"
    return f"about {round(mm, 1):g} mm wide"


ROLE_PLAIN = {"main": "it carries the building", "secondary": "it carries only itself"}


def element_line(element_name: str | None, role: str | None) -> str:
    """D164: the element first, big: 'On a column: it carries the building'; empty when not known."""
    if not element_name:
        return ""
    art = "an" if element_name[:1].lower() in "aeiou" else "a"
    return f"On {art} {element_name}" + (f": {ROLE_PLAIN[role]}" if role in ROLE_PLAIN else "")


MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _t(s: str, **v) -> str:
    """The resident's language when the page runs (result_blocks.tr); plain English elsewhere."""
    try:
        from app.result_blocks import tr
        return tr(s, **v)
    except Exception:  # noqa: BLE001 - outside the app, English
        return s.format(**v) if v else s


def quake_line(q: dict | None) -> str:
    """The last earthquake near the place (mcp_osm.seismic.last_quake), in one short line; empty when not known."""
    if not q:
        return ""
    if q.get("none"):
        return _t("No M{m}+ within {r} km since {y}", m=f'{q.get("min_mag", 5):g}', r=q.get("radius_km", 100),
                  y=q.get("since", "1900"))
    try:
        y, m, d = (int(x) for x in str(q["date"]).split("-"))
        day = f"{d} {_t(MONTHS[m - 1])} {y}"
    except (KeyError, ValueError, IndexError):
        return ""
    return _t("Last nearby: M{m} · {day} · {km} km away", m=f'{q["mag"]:.1f}', day=day, km=f'{q["km"]:.0f}')


def risks_html(r: dict | None, quake: dict | None = None) -> str:
    """D165: the two risks, side by side, as three bars each (low, medium, high); the why folds away (risks_why).
    Luis, 14 Dec 2026: under the earthquake risk, the last earthquake near the place (USGS, context only)."""
    if not r:
        return ""
    esc = html.escape
    fill = {"Low": 1, "Medium": 2, "High": 3}

    def cell(name, k, foot=""):
        v = r[k]
        n = fill.get(v, 0)
        bars = "".join(f'<i class="{"on" if j < n else ""}"></i>' for j in range(3))
        word = {"Low": "Low", "Medium": "Medium", "High": "High"}.get(v, "Expert decides")
        return (f'<div class="verdict-risk verdict-risk--{esc(v.lower().replace(" ", "-"))}"><span>{name}</span>'
                f'<div class="vr-bars">{bars}</div><b>{esc(word)}</b>'
                + (f'<small class="vr-quake">{esc(foot)}</small>' if foot else "") + '</div>')
    return ('<div class="verdict-risks">' + cell("Daily use", "now") + cell("Next earthquake", "quake", quake_line(quake))
            + "</div>")


def risks_why(r: dict | None) -> str:
    """The two risks' reasons, in words, inside the fold."""
    if not r:
        return ""
    from triage.two_risks import WORDS
    esc = html.escape
    return "".join(f'<p class="verdict-why"><b>{n}: {esc(expert(WORDS.get(r[k], r[k])))}.</b> {esc(expert(r[w]))}</p>'
                   for n, k, w in (("Risk now", "now", "why_now"), ("Risk in an earthquake", "quake", "why_quake")))


def type_html(pattern: str | None) -> str:
    """D167: the picture of the crack's type and its failure mode in one line."""
    if not pattern:
        return ""
    from triage.crack_types import PATTERNS, info
    if pattern not in PATTERNS:
        return ""
    t = info(pattern)
    return (f'<div class="verdict-type verdict-type--{t["mode"]}">{t["svg"]}<p><b>{html.escape(t["name"].capitalize())}'
            f'</b><br>{html.escape(t["mode_words"])}</p></div>')


def card_html(statement: str, level: str | None, reason: str = "", todo: list[str] | None = None,
              width_mm: float | None = None, estimated: bool = False, *, element_name: str | None = None,
              role: str | None = None, pattern: str | None = None, risks: dict | None = None,
              quake: dict | None = None) -> str:
    """The card itself, as HTML. `todo` is the advice, most important first (triage/advice.py). D164: the element
    first and big; D165: the two risks; D167: the type's picture."""
    key = answer(statement, level)
    head, line = PLAIN[key]
    kind = tone(key)
    esc = html.escape
    w = width_words(width_mm)
    if w and estimated:
        w = w.replace("about", "roughly") + " (estimated)"
    elif estimated and level:  # D220: no width at all, the level rests on an estimated severity
        w = "Width estimated, not measured: no bank card"
    parts = [f'<div class="verdict verdict--{kind}" role="status">',
             f'<div class="verdict-top"><span class="verdict-sign" aria-hidden="true">{ICONS.get(key, "●")}</span>'
             f'<span class="verdict-level">{esc(said(key))}</span></div>']
    el = element_line(element_name, role)
    if el:
        parts.append(f'<p class="verdict-element">{esc(el)}</p>')
    parts.append(f'<p class="verdict-head">{esc(head)}</p><p class="verdict-line">{esc(line)}</p>')
    graded = key in ("Category 1", "Category 2", "Category 3", "Not sure yet")
    parts.append(scale_html(key))  # the level as a picture (Luis, 14 Dec 2026)
    g = gauge_html(width_mm, estimated)
    if g:
        parts.append(g)
    elif w:
        parts.append(f'<p class="verdict-chip">{esc(w)}</p>')
    if graded:
        parts.append(risks_html(risks, quake))
    if key in CONFIRM:
        parts.append('<p class="verdict-confirm">An expert must confirm this result.</p>')
    todo = [expert(t) for t in (todo or []) if t]
    if todo:  # the one thing to do, right under the answer (UX round, 14 Dec 2026)
        parts.append(f'<div class="verdict-do"><span>Do this now</span><p>{esc(todo[0])}</p></div>')
    # the rest folds away: the answer and what to do stay big, the why and the numbers on a tap
    more = []
    if graded:
        more += [type_html(pattern), risks_why(risks)]
    if w and g:
        more.append(f'<p class="verdict-why"><b>Width:</b> {esc(w)}</p>')
    if reason:
        more.append(f'<p class="verdict-why"><b>Why:</b> {esc(expert(reason))}</p>')
    if len(todo) > 1:
        more.append(f'<p class="verdict-why"><b>More advice ({len(todo) - 1})</b></p><ul>' + "".join(f"<li>{esc(t)}</li>" for t in todo[1:])
                    + "</ul>")
    more = [m for m in more if m]
    if more:
        parts.append('<details class="verdict-more"><summary>Why, and more</summary>' + "".join(more) + "</details>")
    parts.append("</div>")
    return "".join(parts)
