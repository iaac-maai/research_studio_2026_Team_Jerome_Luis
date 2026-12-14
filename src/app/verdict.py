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
    "Expert needed": ("An expert will check it", "The app is not sure from this photo, so an expert must check it."),
    "Category 2": ("Check it again in a month", "Simple steps now, then a new photo in a month."),
    "Category 1": ("Keep an eye on it", "Photograph it again in about 6 months."),
    "Retake": ("Take the photo again", "The app could not read this photo."),
    "Crack found": ("Crack found: one more photo", "Photograph the whole column, beam or wall below."),
    "No crack found": ("No crack seen in this photo",
                       "This is not a safety check. If you see a crack, photograph it closer."),
}
CONFIRM = {"Category 3", "Expert needed"}  # rule 4: an expert confirms every Category 3 and every referral


def answer(statement: str, level: str | None) -> str:
    """The answer the card speaks for: the level once given, else the statement. A crack the model is unsure about
    stays Expert needed (rule 2)."""
    if level in PLAIN and level != "Crack found":
        return level
    return statement if statement in PLAIN else "Expert needed"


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


def risks_html(r: dict | None) -> str:
    """D165: the two risks, side by side, in words; never 'safe'."""
    if not r:
        return ""
    from triage.two_risks import WORDS
    esc = html.escape
    cell = lambda name, k, why: (f'<div class="verdict-risk verdict-risk--{esc(r[k].lower().replace(" ", "-"))}">'
                                 f'<span>{name}</span><b>{esc(WORDS.get(r[k], r[k]))}</b><small>{esc(r[why])}</small>'
                                 '</div>')
    return ('<div class="verdict-risks">' + cell("Risk now, in daily use", "now", "why_now")
            + cell("Risk in the next earthquake", "quake", "why_quake") + "</div>")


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
              role: str | None = None, pattern: str | None = None, risks: dict | None = None) -> str:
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
    if w:
        parts.append(f'<p class="verdict-chip">{esc(w)}</p>')
    if key in CONFIRM:
        parts.append('<p class="verdict-confirm">An expert must confirm this result.</p>')
    if key in ("Category 1", "Category 2", "Category 3", "Expert needed"):
        parts.append(risks_html(risks))
        parts.append(type_html(pattern))
    if reason:
        parts.append(f'<p class="verdict-why"><b>Why:</b> {esc(said(reason))}</p>')
    todo = [t for t in (todo or []) if t]
    if todo:
        parts.append(f'<div class="verdict-do"><span>Do this now</span><p>{esc(todo[0])}</p></div>')
        if len(todo) > 1:
            parts.append(f'<details class="verdict-more"><summary>More advice ({len(todo) - 1})</summary><ul>'
                         + "".join(f"<li>{esc(t)}</li>" for t in todo[1:]) + "</ul></details>")
    parts.append("</div>")
    return "".join(parts)
