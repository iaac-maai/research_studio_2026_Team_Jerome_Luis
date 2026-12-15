"""D219: the crack assessment matrix v1.1 (Jerome Eid and Luis Wulf, Dec 2026) as the app's category:
Score = E + M + S + C. E element importance, M mechanism, S severity (each 0 to 3), C the change modifiers
and the context modifiers (at most +2 together), C from -1 to +3 in all (D278). 0 to 3 is Category 1, 4 to 5 Category 2, 6 or more Category 3;
then the overrides; last, E, M or S at 0 keeps it out of Category 3 (D237); C at 0 does not (D248: it often means
nothing is known about the building, and not knowing must never lower a level, rule 2). An answer the resident did not know is scored at its best and its worst: the same category is
shown, different categories give U, "Expert needed". Red flags first: any one is Category 3.

Written rules (rule 5), merged from FEMA 306 [93], JBDPA [98], AeDES [100], ATC-20 [103], EMS-98 [119] and
BRE Digest 251 [122]. Every point value and threshold is our proposal, illustrative until calibrated on expert-rated
cases (rule 7). The gates stay before the score (rules 2 and 3): an unusable photo is Retake, an element the model is
unsure of or a low model confidence is Expert needed, and a width estimated without a card never gives Category 1.
Spec: spec/features/score_matrix.md."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from triage.matrix import (CONFIDENCE_THRESHOLD, ELEMENTS, MATERIAL_BANDS, MATERIAL_THRESHOLD, NEXT_STEPS,
                           PATTERN_NAMES, STEEL_REASON)

VERSION = "v1.1"
DONT_KNOW = "dont_know"
BANDS = ((0, 3, "Category 1"), (4, 5, "Category 2"), (6, None, "Category 3"))  # score -> category
U = "Expert needed"
RISK_WORDS = {"Category 1": "Low", "Category 2": "Medium", "Category 3": "High"}
CONTEXT_CAP = 2
C_MIN, C_MAX = -1, 3  # D278 (Jerome): C counts at most as much as E, M or S, so the context alone never makes a Category 3
# D235 (Jerome): missing paint or plaster with no crack is not critical: advice and a new photo, never Category 3.
# After the red flags and exposed steel, which still give Category 3. Category 2, not 1: the photo cannot tell paint
# or plaster from the concrete under it, so a new photo follows (rule 3: Category 1 is earned).
FINISH_LOSS_REASON = ("No crack: only missing paint or plaster. Advice and a new photo in a month; an expert raises "
                      "it if the wall under it is damaged.")

# D260 (Jerome): on a column, beam or ceiling the same loss may be the concrete cover, so it is never only advice.
WALLS = {"load_bearing_wall", "infill_wall", "partition_wall"}
LOSS_ON_MAIN_REASON = ("Pieces have broken off a column, beam or ceiling: the concrete under the plaster may be damaged, "
                       "so an expert must look.")
SMALL_LOSS_REASON = ("No crack and no steel: only a small patch of paint or plaster has come off, under 250 mm. Advice and a "
                     "new photo in a month; an expert raises it if the concrete below is damaged.")
LOSS_UNSURE_REASON = ("Paint or plaster is missing, and this may be a column, beam or ceiling: the photo cannot show "
                      "whether the concrete under it is damaged, so an expert decides.")

# ---- E: element importance (question C1, here the element model on photo 2) ----------------------------------------
E_POINTS = {"column": 3, "load_bearing_wall": 3, "beam": 2, "slab": 2, "infill_wall": 1, "partition_wall": 1}
# a wall from the model is "a wall": what carries the building (A3) says which; else best infill, worst load-bearing
WALL_LOAD_BEARING_FRAMES = {"brick", "stone", "mud", "shear"}  # walls carry it: load-bearing masonry, RC wall or core
WALL_INFILL_FRAMES = {"infill"}  # "concrete posts with blocks between": the wall is infill (assumption)
MASONRY_FRAMES = {"brick", "stone", "mud", "infill"}  # the wall is masonry: BRE scale for S

# ---- M: mechanism (question C4, here the written pattern rules) -----------------------------------------------------
# (element, pattern) -> M; "*" any element. A pattern with no row for its element is "no match": best 0, worst 3.
M_POINTS = {
    ("*", "surface_map"): 0,  # fine random network
    ("*", "along_bar"): 1,  # straight crack along a bar (rust)
    ("column", "along_bar"): 2,  # vertical along the column; with spalling 3 (lap zone), below
    ("column", "column_horizontal"): 1,  # horizontal at top or bottom, no crushing; with crushing 3, below
    ("column", "flexural"): 1,
    ("column", "diagonal_shear"): 3,
    ("column", "joint"): 3,  # diagonal or X in the joint
    ("beam", "joint"): 3,
    ("beam", "flexural"): 1,  # vertical, at support or mid-span
    ("beam", "diagonal_shear"): 3,  # diagonal near the support
    ("load_bearing_wall", "flexural"): 1,  # RC wall horizontal at base without offset; masonry thin vertical
    ("load_bearing_wall", "diagonal_shear"): 3,
    ("infill_wall", "flexural"): 1,  # gap to the frame
    ("infill_wall", "diagonal_shear"): 2,  # diagonal, stepped or X
    ("partition_wall", "flexural"): 1,
    ("partition_wall", "diagonal_shear"): 2,
    ("slab", "flexural"): 0,  # parallel fine cracks
    ("column", "spalling_exposed_bar"): 3,  # crushing
    ("load_bearing_wall", "spalling_exposed_bar"): 3,  # crushing at the end or the web
}
CRUSH_PATTERNS_COLUMN = {"column_horizontal", "along_bar"}  # with spalling: horizontal + crushing, lap zone: 3


@dataclass
class Range:
    """A value at the best and at the worst case; equal when nothing is unknown."""
    lo: int
    hi: int

    @classmethod
    def of(cls, v: int) -> "Range":
        return cls(v, v)

    def __add__(self, o: "Range") -> "Range":
        return Range(self.lo + o.lo, self.hi + o.hi)

    def text(self) -> str:
        return str(self.lo) if self.lo == self.hi else f"{self.lo} to {self.hi}"


@dataclass
class ScoreResult:
    level: str  # Category 1, 2, 3, Expert needed (U) or Retake
    reason: str  # one sentence
    engineer_review: bool
    next_step: str
    score: dict | None = None  # E, M, S, C and the totals, best and worst; None when a gate decided
    now: str | None = None  # risk now as a category, or None (not known)
    quake: str | None = None  # risk in the next earthquake as a category, or None
    why_now: str = ""
    why_quake: str = ""
    raised_by: list = field(default_factory=list)
    estimated: bool = False  # D220: the width, so S, is estimated (no bank card, or from a door), not measured

    def risks(self) -> dict:
        """The two risks in the words of src/triage/two_risks.py: Low, Medium, High or Not known."""
        w = lambda c: RISK_WORDS.get(c or "", "Not known")  # noqa: E731
        return {"now": w(self.now), "quake": w(self.quake), "why_now": self.why_now, "why_quake": self.why_quake}


def _result(level: str, reason: str, **kw) -> ScoreResult:
    return ScoreResult(level, reason, level in ("Category 3", U), NEXT_STEPS[level], **kw)


def category(score: int) -> str:
    for lo, hi, cat in BANDS:
        if score >= lo and (hi is None or score <= hi):
            return cat
    return "Category 1"  # a negative score (an old, unchanged crack): still only monitoring


def _rank(c: str) -> int:
    return ("Category 1", "Category 2", "Category 3").index(c)


def _valid(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


# ---- the parts ------------------------------------------------------------------------------------------------------

def element_points(element: str, frame: str | None, wall_from_model: bool) -> tuple[Range, str]:
    """E, and the element in words. A wall the model found is resolved by what carries the building (A3)."""
    if element == "load_bearing_wall" and wall_from_model:
        if frame in WALL_LOAD_BEARING_FRAMES:
            return Range.of(3), "load-bearing wall"
        if frame in WALL_INFILL_FRAMES:
            return Range.of(1), "infill wall"
        return Range(1, 3), "wall, infill or load-bearing not known"
    return Range.of(E_POINTS[element]), ELEMENTS[element]


def materials_for(element: str, frame: str | None, wall_from_model: bool) -> tuple[str, ...]:
    """The width scale(s) for S: concrete for columns, beams and slabs; masonry (BRE) for brick, block, stone or earth
    walls and infill; a wall of unknown make is read both ways (best masonry, worst concrete)."""
    if element in ("infill_wall", "partition_wall"):
        return ("masonry",)
    if element != "load_bearing_wall":
        return ("concrete",)
    if frame in MASONRY_FRAMES:
        return ("masonry",)
    if frame == "shear" or not wall_from_model:
        return ("concrete",)
    return ("masonry", "concrete")


def mechanism_points(element: str, pattern: str | None, spalling: bool) -> Range:
    """M. No pattern, or a pattern with no row for the element: "no match", best 0 and worst 3. D225: spalling on a
    column is never cosmetic, so M is at least 1 there (the spall's broken edge can also hide the crack's shape)."""
    m = _mechanism(element, pattern, spalling)
    if element == "column" and spalling:
        m = Range(max(m.lo, 1), max(m.hi, 1))
    return m


def _mechanism(element: str, pattern: str | None, spalling: bool) -> Range:
    if pattern is None:
        return Range(0, 3)
    if element == "column" and spalling and pattern in CRUSH_PATTERNS_COLUMN:
        return Range.of(3)
    for key in ((element, pattern), ("*", pattern)):
        if key in M_POINTS:
            return Range.of(M_POINTS[key])
    return Range(0, 3)


def severity_from_width(upper_mm: float, material: str) -> int:
    edges = MATERIAL_BANDS[material]["bands"]  # concrete 0.3, 1, 3 mm (JBDPA); masonry 1, 5, 15 mm (BRE 251)
    return sum(upper_mm >= e for e in edges)


def severity_points(upper_mm: float | None, materials: tuple[str, ...], offset: str | None, spalling: bool,
                    exposed_steel: bool) -> tuple[Range, bool]:
    """S, and whether it is estimated (no width: S = 1, "estimated"). Offset +1 a little, +2 clearly; spalling S >= 2;
    bars visible S = 3; capped at 3. Unknown material: best the looser masonry scale, worst concrete."""
    estimated = upper_mm is None
    if estimated:
        s = Range.of(1)
    else:
        vals = [severity_from_width(upper_mm, m) for m in materials]
        s = Range(min(vals), max(vals))
    add = {"little": Range.of(1), "clear": Range.of(2), DONT_KNOW: Range(0, 2)}.get(offset or "", Range.of(0))
    s = s + add
    if spalling:
        s = Range(max(s.lo, 2), max(s.hi, 2))
    if exposed_steel:
        s = Range.of(3)
    return Range(min(s.lo, 3), min(s.hi, 3)), estimated


def _yes(v) -> Range:
    """+1 for "yes", 0 for "no" or not asked, 0 to 1 for "I don't know"."""
    return Range.of(1) if v == "yes" else Range(0, 1) if v == DONT_KNOW else Range.of(0)


def change_points(a: dict, growing: bool) -> tuple[Range, list[str]]:
    """C, change part (no cap): more elements +1, bigger since the earthquake or growing +1, doors stick +1,
    cracking sounds +1, there before the earthquake and unchanged -1."""
    b = a.get("building") or {}
    out, why = Range.of(0), []
    others, dunno = b.get("others"), set(b.get("dunno") or ())
    if isinstance(others, list) and others:
        out, _ = out + Range.of(1), why.append("cracks on other elements or floors")
    elif "others" in dunno:
        out = out + Range(0, 1)
    quake, changed = a.get("earthquake"), a.get("changed")
    if changed == "yes":
        out, _ = out + Range.of(1), why.append("bigger since the earthquake" if quake == "yes" else "it grows")
    elif growing:
        out, _ = out + Range.of(1), why.append("it grew between two photos")
    elif changed == DONT_KNOW:
        out = out + (Range(-1, 1) if quake == "yes" else Range(0, 1))
    elif changed == "no" and quake == "yes":
        out, _ = out + Range.of(-1), why.append("there before the earthquake and unchanged (-1)")
    elif changed == "no" and quake == DONT_KNOW:
        out = out + Range(-1, 0)
    for k, words in (("sticking", "doors or windows stick"), ("sounds", "cracking sounds")):
        r = _yes(a.get(k))
        out = out + r
        if r.lo:
            why.append(words)
    return out, why


AGE_BEFORE_1980 = {"old": "yes", "parents": "yes", "me": "maybe", "fresh": "no", "unknown": "yes"}  # assumption
NO_ENGINEER = {"mason", "family"}
IRREGULAR_UP = {"out", "tower"}
GATHERING_USES = {"school", "clinic", "prayer", "hall", "market", "mall", "hotel"}
SOFT_GROUND = {"wetland", "fill"}
MANY_FLOORS, MANY_HOMES, BEFORE = 5, 20, 1980  # "> 5 floors", "> 20 homes", "built before 1980": proposal
TALL_C = 3  # D295 (Enrique, 15 Dec 2026): "C = 3 if more than 5 floors"; illustrative until calibrated
POUNDING = "it touches the next building: in an earthquake they can hit each other"  # D296 (Enrique, A8)


def _tri(yes: bool, maybe: bool = False) -> str:
    return "yes" if yes else "maybe" if maybe else "no"


def vulnerable_signs(a: dict) -> list[tuple[str, str]]:
    """(words, yes|maybe|no) for each vulnerability: built before 1980 or unknown, floors added, soft storey, no
    expert (A9), overhang or tower (A11), heavier use (A17), wall removed (A18). Short columns are not asked."""
    b = a.get("building") or {}
    dunno, past = set(b.get("dunno") or ()), b.get("past")
    past_known = isinstance(past, list)
    past_maybe = not past_known and "past" in dunno
    year = b.get("year_map") if _valid(b.get("year_map")) else None
    age = "yes" if year is not None and year < BEFORE else AGE_BEFORE_1980.get(b.get("age") or "", "no")
    if b.get("age") is None and "age" in dunno:
        age = "yes"  # "built before 1980 / unknown"
    added = (b.get("added_said") == "yes" or a.get("added_floors") == "yes" or (past_known and "added" in past))
    added_maybe = past_maybe or a.get("added_floors") == DONT_KNOW
    soft = b.get("base") in {"open", "shop"} or b.get("kind") == "open" or (past_known and "openfloor" in past)
    built = b.get("built")
    return [
        ("built before 1980 or not known", age),
        ("floors added", _tri(added, added_maybe)),
        ("ground floor opened up (soft storey)", _tri(soft, past_maybe)),
        ("built without an expert", _tri(built in NO_ENGINEER, built is None and "built" in dunno)),
        ("overhang or tower on a base", _tri(b.get("upper") in IRREGULAR_UP, b.get("upper") is None and "upper" in dunno)),
        ("heavier use than built for", _tri(past_known and "heavier" in past, past_maybe)),
        ("a wall removed or cut", _tri(past_known and "opened" in past, past_maybe)),
    ]


def tall(a: dict) -> tuple[str, str]:
    """D295: (yes|maybe|no, words): more than 5 floors, above and under the ground; the map may only raise (rule 8)."""
    b = a.get("building") or {}
    floors = b.get("floors") if _valid(b.get("floors")) else None
    under = b.get("under") if _valid(b.get("under")) else 0
    mapped = b.get("floors_map") if _valid(b.get("floors_map")) else None
    total = (floors + under) if floors is not None else mapped
    if total is not None and total > MANY_FLOORS:
        return "yes", f"more than {MANY_FLOORS} floors"
    return _tri(False, total is None and "floors" in set(b.get("dunno") or ())), ""


def many_people(a: dict) -> tuple[str, str]:
    """(yes|maybe|no, words): a school, hospital or other public use, more than 20 homes. More than 5 floors is
    its own rule since D295 (tall)."""
    b = a.get("building") or {}
    dunno = set(b.get("dunno") or ())
    flats = b.get("flats") if _valid(b.get("flats")) else None
    if b.get("use") in GATHERING_USES:
        return "yes", "many people gather in it"
    if flats is not None and flats > MANY_HOMES:
        return "yes", f"more than {MANY_HOMES} homes"
    return _tri(False, flats is None and "flats" in dunno), ""


def hazard(a: dict, seismic: dict | None) -> tuple[str, str]:
    """(yes|maybe|no, words), next-earthquake risk only: high seismic zone or aftershocks ongoing (from the place and
    the date, D215), or soft, wet, filled ground or the edge of a drop (A13)."""
    b = a.get("building") or {}
    from mcp_osm.seismic import high_hazard
    h = high_hazard(seismic)
    if h:
        return "yes", f'the seismic hazard here is {h["band"]}'
    after = (((seismic or {}).get("quakes") or {}).get("aftershocks") or {})
    if after.get("active"):
        return "yes", "aftershocks are ongoing"
    if b.get("soil") in SOFT_GROUND or b.get("ground") == "top":
        return "yes", "soft, wet or filled ground, or the edge of a drop"
    return _tri(False, "ground" in set(b.get("dunno") or ())), ""


def context_points(a: dict, seismic: dict | None, e: Range) -> tuple[Range, Range, list[str]]:
    """C, context part (at most +2): (without hazard, with hazard, words). Vulnerable +1 once; two or more
    vulnerabilities on a key element (E = 3) +1; many people +1; hazard +1 (next earthquake only). D295: more than 5
    floors makes the context 3 by itself; D296: touching the next building is named with it (pounding)."""
    vul = vulnerable_signs(a)
    yes = [w for w, v in vul if v == "yes"]
    maybe = [w for w, v in vul if v == "maybe"]
    lo = (1 if yes else 0) + (1 if len(yes) >= 2 and e.lo == 3 else 0)
    hi = (1 if yes or maybe else 0) + (1 if len(yes) + len(maybe) >= 2 and e.hi == 3 else 0)
    why = list(yes) + (["two or more of these on a key element"] if len(yes) >= 2 and e.lo == 3 else [])
    p, pw = many_people(a)
    lo, hi = lo + (p == "yes"), hi + (p != "no")
    why += [pw] if p == "yes" else []
    t, tw = tall(a)
    cap_lo = cap_hi = CONTEXT_CAP
    if t == "yes":
        lo, cap_lo = TALL_C, TALL_C
        why.append(tw)
        touching = (a.get("building") or {}).get("touching")
        if _valid(touching) and touching > 0:
            why.append(POUNDING)
    if t != "no":
        hi, cap_hi = TALL_C, TALL_C
    base = Range(min(lo, cap_lo), min(hi, cap_hi))
    z, zw = hazard(a, seismic)
    full = Range(min(lo + (z == "yes"), cap_lo), min(hi + (z != "no"), cap_hi))
    return base, full, why + ([zw] if z == "yes" else [])


# ---- the score ------------------------------------------------------------------------------------------------------

def zero_parts(e: int, m: int, s: int, c: int) -> list[str]:
    """The parts of the crack itself at 0 (E, M, S): any one keeps the matrix out of Category 3 (D237). C is not one of
    them (D248): it only adds to the score or, for an old unchanged crack, takes 1 away, and it is 0 whenever nothing
    was answered about the building, which says nothing about the danger."""
    return [n for n, v in (("E", e), ("M", m), ("S", s)) if v <= 0]


def _case(e: int, m: int, s: int, c: int, now: bool, red_ok: bool, corrosion: bool, cap: bool = True) -> str:
    """The category of one case (best or worst) after the overrides; for the risk now also its own caps. Last: a
    part at 0 gives at most Category 2, also after the E 3 + M 3 raise (red flags and bare steel are decided before)."""
    cat = category(e + m + s + c)
    if e == 3 and m == 3:
        cat = max(cat, "Category 3", key=_rank)
    if e == 3 and s >= 1:
        cat = max(cat, "Category 2", key=_rank)
    if e == 0:
        cat = min(cat, "Category 1", key=_rank)
    if now and not red_ok:  # risk now: red only if E = 3 and (S >= 2 or M = 3), or a red flag
        cat = min(cat, "Category 2", key=_rank)
    if now and corrosion:  # corrosion along a bar without spalling: risk now at most 2
        cat = min(cat, "Category 2", key=_rank)
    if cap and zero_parts(e, m, s, c):  # E, M and S must each count for Category 3
        cat = min(cat, "Category 2", key=_rank)
    return cat


def level_of(e: int, m: int, s: int, c: int) -> str:
    """D231: the category of one set of points, as the expert sets them in the matrix: the bands and the same
    overrides as the app's full score (E 3 and M 3 is Category 3, E 3 and S 1 or more at least Category 2, E 0 at most
    Category 1, E, M or S at 0 at most Category 2, D237, D248). No gate and no estimate: the expert has looked."""
    return _case(e, m, s, c, False, True, False)


def overridden(e: int, m: int, s: int, c: int) -> bool:
    """D231: True when an override, not the total's band, gave the category."""
    return level_of(e, m, s, c) != category(e + m + s + c)


def _both(e: Range, m: Range, s: Range, c: Range, now: bool, corrosion: bool, cap: bool = True) -> tuple[str, str]:
    best = _case(e.lo, m.lo, s.lo, c.lo, now, e.lo == 3 and (s.lo >= 2 or m.lo == 3), corrosion, cap)
    worst = _case(e.hi, m.hi, s.hi, c.hi, now, e.hi == 3 and (s.hi >= 2 or m.hi == 3), corrosion, cap)
    return best, worst


def assess(pattern: str | None, element: str | None, width_mm: float | None, confidence: float | None,
           image_ok: bool, *, width_uncertainty_mm: float = 0.0, width_estimated: bool = False,
           material_confidence: float = 1.0, exposed_steel: bool = False, spalling: bool = False,
           rust_stain: bool = False, growing: bool = False, red_flags: tuple[str, ...] = (),
           answers: dict | None = None, seismic: dict | None = None, wall_from_model: bool = True,
           finish_loss_only: bool = False, small_loss: bool = False) -> ScoreResult:
    """The category from E + M + S + C (matrix v1.1), after the gates. answers: the resident's answers, with the
    drawing's facts under "building" (app/builder.py). seismic: the place's earthquake context (D215)."""
    a = answers or {}
    if red_flags:  # D1 to D8 (D216), any one
        from triage.red_flags import reason
        return _result("Category 3", reason(tuple(red_flags)), now="Category 3", quake="Category 3",
                       why_now="A red flag.", why_quake="A red flag.")
    if image_ok is not True:
        return _result("Retake", "Photo not usable (blur, light or scale card missing): retake it.")
    if exposed_steel is True:  # D112: S = 3 and bars visible; kept as its own rule, never lower
        return _result("Category 3", STEEL_REASON, now="Category 3", quake="Category 3",
                       why_now="Exposed steel.", why_quake="Exposed steel.")
    if small_loss and element in E_POINTS:  # D277: no crack, only a small patch of lost coat, measured with a card
        return _result("Category 2", SMALL_LOSS_REASON, now="Category 2", quake="Category 2",
                       why_now="A small patch of lost coat, no crack.", why_quake="A small patch of lost coat, no crack.")
    if finish_loss_only and element not in WALLS:  # D260: only a wall's missing paint or plaster is a small matter
        if spalling and element in E_POINTS:
            return _result("Category 3", LOSS_ON_MAIN_REASON, now="Category 3", quake="Category 3",
                           why_now="Broken cover on an element that carries the building.",
                           why_quake="Broken cover on an element that carries the building.")
        return _result(U, LOSS_UNSURE_REASON)
    if finish_loss_only:  # D235: no crack, only the edges of missing paint or plaster: never Category 3
        return _result("Category 2", FINISH_LOSS_REASON, now="Category 2", quake="Category 2",
                       why_now="Missing paint or plaster, no crack.", why_quake="Missing paint or plaster, no crack.")
    if not _valid(material_confidence) or not MATERIAL_THRESHOLD <= material_confidence <= 1:
        return _result(U, "Material unclear from the photo: an expert decides.")
    if element not in E_POINTS:
        return _result(U, "Structural element not recognised: an expert decides.")
    if not _valid(confidence) or not CONFIDENCE_THRESHOLD <= confidence <= 1:
        return _result(U, f"Model not confident enough ({confidence:.2f}): an expert decides."
                       if _valid(confidence) else "Model confidence missing: an expert decides.")

    b = a.get("building") or {}
    frame = b.get("frame")
    e, element_words = element_points(element, frame, wall_from_model)
    materials = materials_for(element, frame, wall_from_model)
    m = mechanism_points(element, pattern, spalling)
    upper = width_mm + max(width_uncertainty_mm or 0.0, 0.0) if _valid(width_mm) and width_mm >= 0 else None
    s, s_estimated = severity_points(upper, materials, a.get("offset"), spalling, exposed_steel)
    ch, ch_why = change_points(a, growing)
    ctx_now, ctx_full, ctx_why = context_points(a, seismic, e)
    corrosion = pattern == "along_bar" and rust_stain and not spalling
    c_now, c_full = (Range(*(min(max(v, C_MIN), C_MAX) for v in (r.lo, r.hi))) for r in (ch + ctx_now, ch + ctx_full))

    best, worst = _both(e, m, s, c_full, False, corrosion)
    now_b, now_w = _both(e, m, s, c_now, True, corrosion)
    # the doubt is read before the rule of a part at 0: it lowers a sure Category 3 to 2, it never makes a doubt sure
    # (rule 2: an unclear crack type stays Expert needed)
    raw_b, raw_w = _both(e, m, s, c_full, False, corrosion, cap=False)
    raw_nb, raw_nw = _both(e, m, s, c_now, True, corrosion, cap=False)
    total = e + m + s + c_full
    score = {"version": VERSION, "E": [e.lo, e.hi], "M": [m.lo, m.hi], "S": [s.lo, s.hi], "C": [c_full.lo, c_full.hi],
             "C_change": [ch.lo, ch.hi], "C_context": [ctx_full.lo, ctx_full.hi], "total": [total.lo, total.hi],
             "best": best, "worst": worst, "S_estimated": s_estimated, "element": element_words,
             "materials": list(materials), "width_upper_mm": round(upper, 3) if upper is not None else None,
             "spalling": bool(spalling), "offset": a.get("offset"), "raised_by": ch_why + ctx_why}  # D231: the proof
    level = best if best == worst and raw_b == raw_w else U
    now = now_b if now_b == now_w and raw_nb == raw_nw else None
    # D220: a width not measured is scored as the matrix says (S = 1, no card) or from a door (D116), and always marked
    # "estimated"; Category 1 is earned, never from an estimated width (rule 3)
    estimated = s_estimated or bool(width_estimated)
    score["estimated"] = estimated
    if estimated and level == "Category 1":
        level = U
    if estimated and now == "Category 1":
        now = None
    s_text = f"{s.text()} (estimated)" if estimated else s.text()
    parts = f"E {e.text()} + M {m.text()} + S {s_text} + C {c_full.text()} = {total.text()}"
    kind = PATTERN_NAMES.get(pattern, "crack of unclear type")
    on = "" if element_words in kind else f" on {'an' if element_words[:1] in 'aeiou' else 'a'} {element_words}"
    width = (f"{width_mm:g} mm wide" if not estimated else f"about {width_mm:g} mm wide, estimated, not measured")\
        if upper is not None else "width not measured: no bank card, S estimated as 1"
    what = f"{kind}{on}, {width}"
    why = ch_why + ctx_why
    if level == U and (best != worst or raw_b != raw_w):
        lo_c, hi_c = (best, worst) if best != worst else (raw_b, raw_w)
        reason = f"{parts}: best case {lo_c}, worst case {hi_c}, so an expert decides ({what})."
    elif level == U:
        reason = f"{parts} would be Category 1, but the width is estimated, so an expert decides ({what})."
    else:
        zeros = zero_parts(e.lo, m.lo, s.lo, c_full.lo)
        held = level == "Category 2" and raw_b == "Category 3"
        reason = (f"{parts}: {level}" + (", estimated" if estimated else "")
                  + (f", not Category 3 because {' and '.join(zeros)} {'is' if len(zeros) == 1 else 'are'} 0" if held else "")
                  + f" ({what}" + (f"; raised by: {', '.join(why)})." if why else ")."))
    return _result(level, reason, score=score, now=now, quake=level if level != U else None,
                   why_now=f"Without the earthquake hazard: {now or 'not known'}.",
                   why_quake=f"The full score: {level}.", raised_by=why, estimated=estimated)
