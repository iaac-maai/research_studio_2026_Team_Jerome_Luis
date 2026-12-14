"""D285: what is missing or not clear in a case, in a few words each, for the expert: one line under the category and a
count on the case's row. It reads the case's facts and writes words only; it changes no level (rule 5), and a missing
thing never makes a case look better (rule 2). Spec: spec/features/engineer_confirm.md."""

from __future__ import annotations

from html import escape


def missing(d: dict, whole_photo: bool = True, building: dict | None = None) -> list[tuple[str, str]]:
    """(what, why it matters) for everything the app did not get or could not read, the most useful first."""
    t, out = d.get("triage") or {}, []
    crack = d.get("statement") == "Crack found"
    if not whole_photo:
        out.append(("Photo of the whole element", "Without it the element and the crack's place on it are not known."))
    if not d.get("measured"):
        est = ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm") is not None
        out.append(("Width only estimated", "No readable bank card: the width comes from another object.") if est else
                   ("Crack width", "No readable bank card, so no width in mm.") if crack and not d.get("card") else
                   ("Crack width", "The app could not measure it.") if crack else None)
    if not t.get("element"):
        out.append(("Element not clear", "The app is not sure if it is a wall, a column or a beam."))
    if crack and not t.get("pattern"):
        out.append(("Crack type not clear", "No written rule fits the crack's shape clearly."))
    if (t.get("position_name") or "not known").startswith("not known"):
        out.append(("Place on the element", "Where the crack is on the element is not known."))
    if not any(k != "building" for k in d.get("answers") or {}):
        out.append(("Resident's answers", "The questions were not answered."))
    if not building:
        out.append(("Building", "The building was not drawn."))
    if not d.get("tap"):
        out.append(("Knock sound", "No knock on the element was recorded."))
    if not ((d.get("seismic") or {}).get("hazard") or {}).get("found"):
        out.append(("Earthquake hazard", "The hazard at this place is not known here."))
    return [x for x in out if x]


def line(items: list) -> str:
    """The line under the category; nothing when nothing is missing."""
    if not items:
        return ""
    return ('<div class="cc-miss" role="note"><b><i>!</i>' + f"{len(items)} missing or not clear</b><div>"
            + "".join(f'<span title="{escape(why)}">{escape(what)}</span>' for what, why in items) + "</div></div>")
