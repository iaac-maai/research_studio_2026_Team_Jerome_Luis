"""Risk matrix v3 and decision rules. Every value is illustrative until calibrated with the expert partners.

Spec: spec/features/risk_matrix.md (matrix) and spec/features/triage.md (decision order). Decisions: spec/decisions.md.
The numbers live in risk_matrix_v3.json; this module only applies them.
"""

import json
import math
from dataclasses import dataclass
from pathlib import Path

_DATA = json.loads((Path(__file__).with_name("risk_matrix_v3.json")).read_text(encoding="utf-8"))

VERSION = _DATA["version"]
LEVELS = _DATA["levels"]  # Category 1 < Category 2 < Category 3
BANDS = [b["key"] for b in _DATA["width_bands"]]
BAND_NAMES = {b["key"]: b["name"] for b in _DATA["width_bands"]}
_BAND_UPPER = [b["upper_mm"] for b in _DATA["width_bands"]]
PATTERNS = list(_DATA["patterns"])
PATTERN_NAMES = {k: v["name"] for k, v in _DATA["patterns"].items()}
MATRIX = {band: [_DATA["patterns"][p]["levels"][i] for p in PATTERNS] for i, band in enumerate(BANDS)}
ELEMENTS = {k: v["name"] for k, v in _DATA["elements"].items()}
ELEMENT_RAISE = {k: v["raise"] for k, v in _DATA["elements"].items()}
LOCATIONS = {k: v["name"] for k, v in _DATA["locations"].items()}
_LOCATION_RULE = {k: _DATA["locations"][v.get("same_as", k)] for k, v in _DATA["locations"].items()}
ESCALATORS = {k: v["name"] for k, v in _DATA["escalators"].items()}
BASIS = {k: v["basis"] for k, v in {**_DATA["locations"], **_DATA["escalators"]}.items()}
_ESCALATOR_EFFECT = {k: v["effect"] for k, v in _DATA["escalators"].items()}
NEXT_STEPS = _DATA["next_steps"]
ROLE = {k: v["role"] for k, v in _DATA["elements"].items()}  # D164: main carries the building, secondary only itself
ROLE_NAMES = {k: _DATA["element_roles"][r]["name"] for k, r in ROLE.items()}
MAIN_MIN = _DATA["element_roles"]["main"]["min_level"]
SECONDARY_STEP = _DATA["element_roles"]["secondary"]["step"]
MODES = {k: v["mode"] for k, v in _DATA["patterns"].items()}  # D167: ductile, brittle or unclear
BRITTLE_ON_MAIN = _DATA["brittle_on_main"]["level"]
MATERIAL_BANDS = _DATA["material_bands"]  # D166: concrete strict, masonry looser
CONSEQUENCES = {k: v["name"] for k, v in _DATA["consequence"]["items"].items()}  # D168
CONSEQUENCE_RAISE = _DATA["consequence"]["raise"]
THIN_WALL_ELEMENTS = set(_DATA["thin_wall_crack_elements"])
SUPPORTED_MATERIALS = set(MATERIAL_BANDS)  # concrete (D17); masonry only on walls, given by an expert (D166)

CONFIDENCE_THRESHOLD = 0.8  # illustrative; fixed here so callers cannot lower it
MATERIAL_THRESHOLD = 0.8  # illustrative; below it the material counts as unsure
NEEDS_ENGINEER = {"Category 3", "Expert needed"}


@dataclass(frozen=True)
class Result:
    level: str  # Category 1, Category 2, Category 3, Retake or Expert needed
    reason: str
    engineer_review: bool
    next_step: str


def width_band(width_mm: float, material: str = "concrete") -> str:
    """Lower bound inclusive: a crack on a boundary goes to the wider band. The band keys are concrete's; masonry
    reads the same four bands with its looser edges (D166), so the matrix's level per band stays one table."""
    edges = MATERIAL_BANDS[material]["bands"] + [None]
    for key, upper in zip(BANDS, edges):
        if upper is None or width_mm < upper:
            return key
    return BANDS[-1]


def band_name(band: str, material: str = "concrete") -> str:
    if material == "concrete":
        return BAND_NAMES[band]
    e = MATERIAL_BANDS[material]["bands"]
    i = BANDS.index(band)
    return (f"under {e[0]:g} mm" if i == 0 else f"over {e[-1]:g} mm" if i == len(e) else f"{e[i - 1]:g} to {e[i]:g} mm") \
        + f" ({material})"


def _allowed(pattern: str, element: str) -> bool:
    allowed = _DATA["patterns"][pattern]["elements"]
    return allowed == "all" or element in allowed


def _valid(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _result(level: str, reason: str) -> Result:
    return Result(level, reason, level in NEEDS_ENGINEER, NEXT_STEPS[level])


STEEL_REASON = ("Exposed steel bars are visible: the concrete cover is gone, which is critical whatever the crack looks "
                "like (D112).")


THIN_WALL = _DATA["thin_wall_crack"]
PLACE = _DATA["building_place"]
PLACE_KEYS = ("floor", "floors_above", "side")


def place_raise(place: dict | None, pattern: str) -> tuple[int, str | None]:
    """D190: the place in the building. +1 when the crack is low (ground floor or below, or 2 or more floors above it)
    or on the outside; +0 only when the answers say inside and high. Not answered counts as raised (rule 2).
    None: the place is not part of this call (the app always passes it)."""
    if place is None or pattern in PLACE["not_for_patterns"]:
        return 0, None
    floor, above, side = (place.get(k) for k in PLACE_KEYS)
    low = floor in PLACE["low_floors"] or above in PLACE["many_floors_above"]
    high = floor in PLACE["high_floors"] and above in PLACE["few_floors_above"]
    out, inside = side in PLACE["outside_sides"], side in PLACE["inside_sides"]
    if high and inside:
        return 0, None
    if low or out:
        words = [w for w, on in (("low in the building", low), ("on its outside", out)) if on]
        return PLACE["raise"], "it is " + " and ".join(words)
    return PLACE["raise"], "its place in the building is not known, so it counts as low and outside"


def location_with_answers(location: str, near_joint: str | None) -> str:
    """D191: the resident's tap "at a joint" (a column or beam end, the beam-column knot, a wall's edge, a building
    corner; builder.WHERE) makes a "middle" from photo 2 an end zone. Only raises: "unknown" already counts as an end
    zone, and "no" or "I don't know" leave the photo's reading as it is."""
    return "end_zone" if location == "middle" and near_joint == "yes" else location


def _thin_wall_crack(pattern, element, width_mm, unc, confidence, angle, escalators, place=None) -> Result | None:
    """D136: a single crack in a wall, measured with a card, thin and not diagonal: Category 2 (never 1), raised by
    every warning sign. None when any of it is missing: an expert decides, as before."""
    if pattern != "none" or element not in THIN_WALL_ELEMENTS or angle is None:
        return None
    if not (_valid(angle) and 0 <= angle < THIN_WALL["max_angle_deg"]):
        return None
    if not _valid(confidence) or not CONFIDENCE_THRESHOLD <= confidence <= 1:
        return None
    if not _valid(width_mm) or width_mm <= 0 or not _valid(unc) or unc < 0 or width_mm + unc >= THIN_WALL["max_upper_mm"]:
        return None
    rank, raised = LEVELS.index(THIN_WALL["level"]), []
    n, why = place_raise(place, "none")
    if n:
        rank += n
        raised.append(why)
    for e in dict.fromkeys(escalators):
        rank = len(LEVELS) - 1 if _ESCALATOR_EFFECT[e] == "Category 3" else rank + 1
        raised.append(ESCALATORS[e])
    level = LEVELS[min(rank, len(LEVELS) - 1)]
    return _result(level, f"{THIN_WALL['name']} ({angle:.0f} degrees from vertical), {width_mm:g} mm wide (up to "
                          f"{width_mm + unc:g} mm), under {THIN_WALL['max_upper_mm']:g} mm: {level}"
                          + (f"; raised because {', '.join(raised)}." if raised else "."))


def assess(pattern: str, element: str, width_mm: float, confidence: float, image_ok: bool, *,
           width_uncertainty_mm: float = 0.0, material: str = "concrete", material_confidence: float = 1.0,
           escalators: tuple[str, ...] = (), location: str = "unknown", exposed_steel: bool = False,
           wall_angle_deg: float | None = None, consequences: tuple[str, ...] = (),
           place: dict | None = None, red_flags: tuple[str, ...] = ()) -> Result:
    """Return level, one-sentence reason, expert-review flag and next step. Any doubt goes to an expert.
    Order: photo usable -> material -> element and pattern -> confidence -> width -> base level -> raises
    (element, then location on the element, then place in the building (D190), then warning signs) -> element first
    (D164: main at least Category 2; a brittle type on it Category 3, D167) -> consequence (D168). A secondary element
    goes one step down before the raises (D164). An unknown location counts as an end zone; an unanswered place counts
    as low and outside. Spec: spec/features/enrique_rules.md, spec/features/risk_matrix.md."""
    unknown = [e for e in escalators if e not in ESCALATORS]
    if unknown:
        raise ValueError(f"unknown escalators: {unknown}")
    bad = [c for c in consequences if c not in CONSEQUENCES]
    if bad:
        raise ValueError(f"unknown consequences: {bad}")
    if location not in LOCATIONS:
        raise ValueError(f"unknown location: {location!r}")
    if red_flags:  # D216: a red flag the resident saw is Category 3 whatever the photo, even an unusable one
        from triage.red_flags import reason
        return _result("Category 3", reason(tuple(red_flags)))
    if image_ok is not True:
        return _result("Retake", "Photo not usable (blur, light or scale card missing): retake it.")
    if exposed_steel is True:  # D112: visible bars are critical whatever the crack looks like; no crack reading needed
        return _result("Category 3", STEEL_REASON)
    if not _valid(material_confidence) or not MATERIAL_THRESHOLD <= material_confidence <= 1:
        return _result("Expert needed", "Material unclear from the photo: an expert decides.")
    if material not in SUPPORTED_MATERIALS:
        return _result("Expert needed", f"Material not supported ({material}): an expert decides.")
    if element not in ELEMENTS:
        return _result("Expert needed", "Structural element not recognised.")
    masonry_ok = MATERIAL_BANDS[material]["elements"]
    if masonry_ok != "all" and element not in masonry_ok:  # D166: masonry is read only on walls
        return _result("Expert needed", f"A {material} {ELEMENTS[element]} is not read by these rules: an expert "
                                        "decides.")
    if pattern not in PATTERNS:
        thin = None if material != "concrete" else _thin_wall_crack(pattern, element, width_mm, width_uncertainty_mm,
                                                                    confidence, wall_angle_deg, escalators, place)
        return thin or _result("Expert needed", "Crack pattern not recognised.")
    if not _allowed(pattern, element):
        return _result("Expert needed",
                       f"A {PATTERN_NAMES[pattern]} on a {ELEMENTS[element]} does not fit: an expert decides.")
    if not _valid(confidence) or not 0 <= confidence <= 1:
        return _result("Expert needed", "Model confidence missing or invalid.")
    if confidence < CONFIDENCE_THRESHOLD:
        return _result("Expert needed", f"Model not confident enough ({confidence:.2f}).")
    if not _valid(width_mm) or width_mm < 0 or not _valid(width_uncertainty_mm) or width_uncertainty_mm < 0:
        return _result("Expert needed", "Crack width could not be measured.")

    upper = width_mm + width_uncertainty_mm  # the safe end of the measurement
    band = width_band(upper, material)
    rank = LEVELS.index(MATRIX[band][PATTERNS.index(pattern)])
    raised_by, lowered_by = [], []
    if ROLE[element] == "secondary" and rank > 0:  # D164: before the raises, so every sign still counts in full
        rank = max(0, rank + SECONDARY_STEP)
        lowered_by.append(f"a {ELEMENTS[element]} carries only itself")
    if ELEMENT_RAISE[element]:
        rank += ELEMENT_RAISE[element]
        raised_by.append(f"it is a {ELEMENTS[element]}")
    rule = _LOCATION_RULE[location]
    if rule["raise"] and pattern in rule["patterns"]:
        rank += rule["raise"]
        raised_by.append("its location is unknown, so it counts as an end zone" if location == "unknown"
                         else "it is in an end zone, where bars are anchored")
    n, why = place_raise(place, pattern)
    if n:
        rank += n
        raised_by.append(why)
    for e in dict.fromkeys(escalators):  # each sign counts once
        rank = len(LEVELS) - 1 if _ESCALATOR_EFFECT[e] == "Category 3" else rank + 1
        raised_by.append(ESCALATORS[e])
    top = len(LEVELS) - 1
    rank = min(rank, top)
    if ROLE[element] == "main" and rank < LEVELS.index(MAIN_MIN):  # D164: the element first
        rank = LEVELS.index(MAIN_MIN)
        raised_by.append(f"a {ELEMENTS[element]} carries the building")
    if ROLE[element] == "main" and MODES[pattern] == "brittle" and rank < LEVELS.index(BRITTLE_ON_MAIN):  # D167
        rank = LEVELS.index(BRITTLE_ON_MAIN)
        raised_by.append("it is a brittle type, which can fail without warning")
    cons = list(dict.fromkeys(consequences))
    if cons and rank < top:  # D168: once, whatever the number of reasons
        rank = min(top, rank + CONSEQUENCE_RAISE)
        raised_by.append(CONSEQUENCES[cons[0]])
    level = LEVELS[min(rank, top)]

    width_text = f"{width_mm:g} mm wide" + (f" (up to {upper:g} mm)" if width_uncertainty_mm else "")
    article = "an" if ELEMENTS[element][:1] in "aeiou" else "a"
    reason = (f"{PATTERN_NAMES[pattern]} in {article} {ELEMENTS[element]}, {width_text}, "
              f"{band_name(band, material)} band: {level}")
    if lowered_by:
        reason += f"; one step lower because {', '.join(lowered_by)}"
    reason += f"; raised because {', '.join(raised_by)}." if raised_by else "."
    return _result(level, reason)


def triage(pattern: str, element: str, width_mm: float, confidence: float, image_ok: bool, **kwargs) -> str:
    """Return Category 1, Category 2, Category 3, 'Retake' or 'Expert needed'."""
    return assess(pattern, element, width_mm, confidence, image_ok, **kwargs).level
