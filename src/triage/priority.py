"""Priority inside a level: which case an expert opens first (D153). Spec: spec/features/priority.md.

Written rules, first match wins, like the levels; every value illustrative until calibrated. A priority never changes
the level: it only orders the cases of one tab, from the most to the least urgent. It reads the result's own numbers
(the photo, the answers that are warning signs, how long the case has waited), never the drawn building, never a
language model.
"""

from __future__ import annotations

import math

from triage.matrix import ESCALATORS

CAT3_SIGNS = {"offset", "sagging", "growing", "recent_earthquake", "sticking_openings"}  # an expert goes now
NEAR_CAT3_SIGNS = set(ESCALATORS)  # in Category 2, any warning sign may tip it into Category 3
STRUCTURAL = {"column", "beam"}
WIDE_MM = 1.0  # illustrative until calibrated: from here the risk matrix can reach Category 3 (dispatch.py)
VERY_WIDE_MM = 3.0  # illustrative until calibrated: the risk matrix's widest band
NEAR_EDGE = 0.85  # illustrative until calibrated: a crack this close to its band's upper edge may cross it
OVERDUE = {"Category 3": 7.0, "Expert needed": 7.0, "Category 2": 30.0, "Category 1": 183.0}  # days; as the wall's bands
SOON = {"Category 3": 3.0, "Expert needed": 3.0}

# per level, from the most to the least urgent: (key, name, one line under it)
TIERS = {
    "Category 3": (("immediate", "Immediate attention", "steel bars, danger signs, very wide on a column or beam, or overdue"),
                   ("high", "High priority", "spalling, a column or beam, over 1 mm, or waiting 3 days or more"),
                   ("standard", "Standard priority", "confirm in the normal order")),
    "Expert needed": (("first", "Review first", "it may be Category 3"),
                      ("standard", "Standard review", "the app was unsure: an expert decides")),
    "Category 2": (("watch", "Escalation watch", "may move to Category 3"),
                   ("routine", "Routine follow-up", "advice given, recheck in a month")),
    "Category 1": (("due", "Recheck due", "time for a new photo"),
                   ("routine", "Routine monitoring", "recheck in 6 months")),
}


def _num(x) -> float | None:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) else None


def _signs(stats: dict) -> set[str]:
    out = set()
    from app.questions import BY_KEY  # the resident's yes to a warning sign (D120)
    for k, v in (stats.get("answers") or {}).items():
        sign = (BY_KEY.get(k) or {}).get("sign")
        if v == "yes" and sign:
            out.add(sign)
    if (stats.get("growth") or {}).get("grown"):
        out.add("growing")
    return out


def _width(stats: dict) -> tuple[float | None, float]:
    c = stats.get("crack") or {}
    if stats.get("measured") and _num(c.get("width_max_mm")) is not None:
        return _num(c["width_max_mm"]), _num(c.get("width_uncertainty_mm")) or 0.0
    return None, 0.0


def _steel(stats: dict) -> bool:
    return bool((stats.get("exposed_steel") or {}).get("seen") or (stats.get("exposed_steel_on_element_photo") or {}).get("seen"))


def _spalling(stats: dict) -> bool:
    return bool(stats.get("spalling_on_element_photo") or (stats.get("spalling_on_close_up") or {}).get("seen")
                or (stats.get("photo2") or {}).get("spalling_seen"))


def _element(stats: dict) -> str | None:
    t, e = stats.get("triage") or {}, stats.get("element") or {}
    for x in (t.get("element"), e.get("matrix_element"), e.get("answer")):
        if x in STRUCTURAL:
            return x
    return "column" if e.get("could_be_column") else None


def priority(level: str, stats: dict, days: float) -> tuple[str, str]:
    """(tier key, the reason in a few words) for one case of `level` that has waited `days`."""
    signs, (w, u), steel, el = _signs(stats), _width(stats), _steel(stats), _element(stats)
    spall = _spalling(stats)
    if level == "Category 3":
        if steel:
            return "immediate", "exposed steel bars"
        if signs & CAT3_SIGNS:
            return "immediate", "warning sign: " + ESCALATORS[sorted(signs & CAT3_SIGNS)[0]]
        if w is not None and w >= VERY_WIDE_MM and el in STRUCTURAL:
            return "immediate", f"{w:.1f} mm on a {el}"
        if days > OVERDUE[level]:
            return "immediate", f"waiting {int(days)} days"
        if spall:
            return "high", "spalling" + (f" on a {el}" if el in STRUCTURAL else "")
        if el in STRUCTURAL:
            return "high", f"on a {el}"
        if w is not None and w >= WIDE_MM:
            return "high", f"{w:.1f} mm wide"
        if days >= SOON[level]:
            return "high", f"waiting {int(days)} days"
        return "standard", "no extra sign"
    if level == "Expert needed":
        if steel:
            return "first", "exposed steel bars"
        if signs & CAT3_SIGNS:
            return "first", "warning sign: " + ESCALATORS[sorted(signs & CAT3_SIGNS)[0]]
        if w is not None and w + u >= WIDE_MM:
            return "first", f"{w:.1f} mm wide"
        if el in STRUCTURAL:
            return "first", f"may be on a {el}"
        if spall:
            return "first", "spalling"
        if days > OVERDUE[level]:
            return "first", f"waiting {int(days)} days"
        return "standard", "the app was unsure"
    if level == "Category 2":
        if signs & NEAR_CAT3_SIGNS:
            return "watch", "warning sign: " + ESCALATORS[sorted(signs & NEAR_CAT3_SIGNS)[0]]
        if w is not None and _near_edge(w, u):
            return "watch", f"{w:.2f} mm, close to the next width band"
        if el in STRUCTURAL:
            return "watch", f"on a {el}"
        if days > OVERDUE[level]:
            return "watch", "recheck overdue"
        return "routine", "recheck in a month"
    if level == "Category 1":
        if signs or days > OVERDUE[level]:
            return "due", "warning sign" if signs else "recheck due"
        return "routine", "recheck in 6 months"
    return "standard", ""


def _near_edge(w: float, u: float) -> bool:
    from triage.matrix import _BAND_UPPER
    for upper in _BAND_UPPER:
        if upper is not None and w < upper:  # its band, from the width itself; the error may cross the edge
            return w + u >= NEAR_EDGE * upper
    return False


def tiers(level: str) -> tuple:
    return TIERS.get(level, (("standard", "All", ""),))
