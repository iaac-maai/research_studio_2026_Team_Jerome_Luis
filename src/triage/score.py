"""D219: the crack assessment matrix v1.1 (Jerome Eid and Luis Wulf, Dec 2026) as the app's category:
Score = E + M + S + C. E element importance, M mechanism, S severity (each 0 to 3), C the change modifiers
and the context modifiers (at most +3 together, D284), C from -1 to +3 in all (D278). 0 to 3 is Category 1, 4 to 5 Category 2, 6 or more Category 3;
then the overrides; last, E, M or S at 0 keeps it out of Category 3 (D237); C at 0 does not (D248: it often means
nothing is known about the building, and not knowing must never lower a level, rule 2). An answer the resident did not know is scored at its best and its worst: the same category is
shown, different categories give U, "Not sure yet". Red flags first: any one is Category 3.

Written rules (rule 5), merged from FEMA 306 [93], JBDPA [98], AeDES [100], ATC-20 [103], EMS-98 [119] and
BRE Digest 251 [122]. Every point value and threshold is our proposal, illustrative until calibrated on expert-rated
cases (rule 7). The gates stay before the score (rules 2 and 3): an unusable photo is Retake, an element the model is
unsure of or a low model confidence is Not sure yet, and a width estimated without a card never gives Category 1.
Spec: spec/features/score_matrix.md."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from triage.matrix import (CONFIDENCE_THRESHOLD, ELEMENTS, MATERIAL_BANDS, MATERIAL_THRESHOLD, NEXT_STEPS,
                           PATTERN_NAMES, STEEL_REASON)

VERSION = "v1.1"
DONT_KNOW = "dont_know"
BANDS = ((0, 3, "Category 1"), (4, 5, "Category 2"), (6, None, "Category 3"))  # score -> category
U = "Not sure yet"  # D284: was "Not sure yet" (Luis, 15 Dec 2026); an expert still decides
RISK_WORDS = {"Category 1": "Low", "Category 2": "Medium", "Category 3": "High"}
CONTEXT_CAP = 3  # D284 (Luis, 15 Dec 2026): the context gives at most +3 (was +2); D285: weighed, not added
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
    level: str  # Category 1, 2, 3, Not sure yet (U) or Retake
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

# D284 (Enrique, case C16): a balcony carries only itself: little risk for the building in the next earthquake, but it
# may come away and fall. E 1 (as a parapet or cladding), and the answer says to keep off it and from under it.
BALCONY_E = 1
BALCONY_WORDS = "balcony"
BALCONY_ADVICE = "A balcony: keep off it and do not stand under it until an expert has checked it."
# D284 (Enrique, cases C3 and C12): a hairline along a joint of a wall (to the floor, the ceiling or a column), measured,
# not diagonal: a crack in the finishing layer, E 0 (rule 3 of the overrides: at most Category 1)
FINISH_JOINT_PATTERNS = {None, "surface_map", "flexural"}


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


def mechanism_points(element: str, pattern: str | None, spalling: bool, near_opening: str | None = None) -> Range:
    """M. No pattern, or a pattern with no row for the element: "no match", best 0 and worst 3. D225: spalling on a
    column is never cosmetic, so M is at least 1 there (the spall's broken edge can also hide the crack's shape)."""
    m = _mechanism(element, pattern, spalling)
    if element == "column" and spalling:
        m = Range(max(m.lo, 1), max(m.hi, 1))
    if element == "column" and near_opening == "yes":  # D284 (Enrique, C18, C26): a window beside it may make it a
        m = Range(m.lo, 3)  # short column, where any crack is brittle (M 3): the worst case, the height decides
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


MANY_OTHERS = {"floor", "floors", "outside"}  # "many on this floor", "on other floors too", "on outside walls too"


def change_points(a: dict, growing: bool) -> tuple[Range, list[str]]:
    """C, change part (no cap): bigger since the earthquake or growing +1, doors stick +1,
    cracking sounds +1, there before the earthquake and unchanged -1."""
    b = a.get("building") or {}
    out, why = Range.of(0), []
    # D285: "more cracks?" is asked before the photos: it is weighed in the context (question_weights)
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


def code_year(country: str | None) -> tuple[int, str]:
    """D284 (Enrique): the year of the country's seismic code (triage/seismic_codes.json), else 1980 (assumption)."""
    import json
    from pathlib import Path
    t = json.loads((Path(__file__).with_name("seismic_codes.json")).read_text(encoding="utf-8"))
    row = t["countries"].get((country or "").upper()) if isinstance(country, str) else None
    return (row["year"], f"its seismic code ({row['year']})") if row else (t["default_year"], str(t["default_year"]))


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
    code, code_w = code_year(b.get("country"))
    # the resident answers "before or after 1980": against another code year an answer on the wrong side is "maybe"
    said = AGE_BEFORE_1980.get(b.get("age") or "", "no")
    if code > BEFORE and said == "no":
        said = "maybe"  # built after 1980, the code came later
    elif code < BEFORE and said == "yes" and b.get("age") in ("old", "parents"):
        said = "maybe"  # built before 1980, the code came earlier
    age = ("yes" if year < code else "no") if year is not None else said
    if b.get("age") is None and "age" in dunno:
        age = "yes"  # "built before the code / unknown"
    added = (b.get("added_said") == "yes" or a.get("added_floors") == "yes" or (past_known and "added" in past))
    added_maybe = past_maybe or a.get("added_floors") == DONT_KNOW
    soft = b.get("base") in {"open", "shop"} or b.get("kind") == "open" or (past_known and "openfloor" in past)
    built = b.get("built")
    return [
        (f"built before {code_w} or not known", age),
        ("floors added", _tri(added, added_maybe)),
        ("ground floor opened up (soft storey)", _tri(soft, past_maybe)),
        ("built without an expert", _tri(built in NO_ENGINEER, built is None and "built" in dunno)),
        ("overhang or tower on a base", _tri(b.get("upper") in IRREGULAR_UP, b.get("upper") is None and "upper" in dunno)),
        ("heavier use than built for", _tri(past_known and "heavier" in past, past_maybe)),
        ("a wall removed or cut", _tri(past_known and "opened" in past, past_maybe)),
    ]


def many_people(a: dict) -> tuple[str, str]:
    """(yes|maybe|no, words): a school, hospital or other public use, more than 5 floors, more than 20 homes."""
    b = a.get("building") or {}
    dunno = set(b.get("dunno") or ())
    floors = b.get("floors") if _valid(b.get("floors")) else None
    under = b.get("under") if _valid(b.get("under")) else 0
    mapped = b.get("floors_map") if _valid(b.get("floors_map")) else None
    flats = b.get("flats") if _valid(b.get("flats")) else None
    if b.get("use") in GATHERING_USES:
        return "yes", "many people gather in it"
    total = (floors + under) if floors is not None else mapped  # the map may only raise (rule 8)
    if total is not None and total > MANY_FLOORS:
        return "yes", f"more than {MANY_FLOORS} floors"
    if flats is not None and flats > MANY_HOMES:
        return "yes", f"more than {MANY_HOMES} homes"
    maybe = (flats is None and "flats" in dunno) or (floors is None and "floors" in dunno)
    return _tri(False, maybe), ""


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


def tall(a: dict) -> tuple[bool, str]:
    """D284 (Enrique): more than 5 floors, above and under the ground (the map may only raise, rule 8), is C = 3 by
    itself; touching the next building makes it worse (pounding), said in the words."""
    b = a.get("building") or {}
    floors = b.get("floors") if _valid(b.get("floors")) else None
    under = b.get("under") if _valid(b.get("under")) else 0
    mapped = b.get("floors_map") if _valid(b.get("floors_map")) else None
    total = max(x for x in ((floors + under) if floors is not None else None, mapped) if x is not None) \
        if floors is not None or mapped is not None else None
    if total is None or total <= MANY_FLOORS:
        return False, ""
    return True, f"more than {MANY_FLOORS} floors" + (" and touching the next building" if b.get("touching") == "yes" else "")


def floor_weight(a: dict) -> tuple[Range, str]:
    """D285 (Luis, 15 Dec 2026): the crack's floor. The ground or first floor, or under the ground: +1 (they carry the
    most); the top floor: -1 (only the roof above); the floors between: 0. A building of one or two floors: its ground
    and first floor count as such, never as the top (the cautious reading). "I don't know": 0 to +1. From the drawing (0 is
    the ground floor), else from the question after the photos."""
    b = a.get("building") or {}
    lv, n = b.get("level"), b.get("floors")
    if _valid(lv) and not isinstance(lv, float):
        if lv <= 1:
            return Range.of(1), "the crack is on the ground or first floor" if lv >= 0 else "the crack is under the ground"
        if _valid(n) and lv >= n - 1:
            return Range.of(-1), "the crack is on the top floor"
        return Range.of(0), ""
    f = a.get("floor")
    if f in ("ground", "below"):
        return Range.of(1), "the crack is on the ground floor" if f == "ground" else "the crack is under the ground"
    if f == "top":
        return Range.of(-1), "the crack is on the top floor"
    if f == DONT_KNOW or "level" in set(b.get("dunno") or ()):
        return Range(0, 1), ""  # "I don't know": best 0, worst +1
    return Range.of(0), ""  # not asked: no weight, as every other question


def question_weights(a: dict, seismic: dict | None) -> list[tuple[str, Range, str, bool]]:
    """D285: one weight per question asked before the photos: (question, weight at best and worst, words, next
    earthquake only). The answers of one question give the question one weight, its largest."""
    b = a.get("building") or {}
    tri = lambda v: Range.of(1) if v == "yes" else Range(0, 1) if v == "maybe" else Range.of(0)  # noqa: E731
    sign = dict(vulnerable_signs(a))
    age_w = next(w for w in sign if w.startswith("built before"))
    past = [w for w in ("floors added", "ground floor opened up (soft storey)", "heavier use than built for",
                        "a wall removed or cut")]
    pv = [sign[w] for w in past]
    past_v = "yes" if "yes" in pv else "maybe" if "maybe" in pv else "no"
    p, pw = many_people(a)
    others, dunno = b.get("others"), set(b.get("dunno") or ())
    if isinstance(others, list) and set(others) & MANY_OTHERS:  # D284 (Enrique): how the rest is doing
        oth, ow = Range.of(2), "cracks on many elements or on other floors"
    elif isinstance(others, list) and others:
        oth, ow = Range.of(1), "cracks on other elements"
    else:
        oth, ow = (Range(0, 1) if "others" in dunno else Range.of(0)), ""
    z, zw = hazard(a, seismic)
    fl, fw = floor_weight(a)
    return [
        ("place", tri(z), zw, True),
        ("age", tri(sign[age_w]), age_w, False),
        ("built", tri(sign["built without an expert"]), "built without an expert", False),
        ("upper", tri(sign["overhang or tower on a base"]), "overhang or tower on a base", False),
        ("flats", tri(p), pw, False),
        ("past", tri(past_v), ", ".join(w for w, v in zip(past, pv) if v == "yes"), False),
        ("others", oth, ow, False),
        ("level", fl, fw, False),
    ]


def weigh(ws: list[int]) -> int:
    """D285 (Luis): the questions' weights are weighed, not added: the weight most questions give is the context
    (a tie: the higher, rule 2); three or more questions at +3 give +3. Questions at 0 do not vote. -1 to +3."""
    ws = [w for w in ws if w]
    if not ws:
        return 0
    if sum(w >= 3 for w in ws) >= 3:
        return CONTEXT_CAP
    top = max(ws.count(w) for w in set(ws))
    return max(-1, min(CONTEXT_CAP, max(w for w in set(ws) if ws.count(w) == top)))


def context_points(a: dict, seismic: dict | None, e: Range) -> tuple[Range, Range, list[str]]:
    """C, context part (D285): (without the hazard, with it, words). Each question before the photos has one weight
    (-1 to +3); the context is the weight most of them give (weigh), at most +3. More than 5 floors: C = 3 at once
    (Enrique, D284). "I don't know": the context at its best and its worst."""
    big, big_w = tall(a)
    if big:
        return Range.of(CONTEXT_CAP), Range.of(CONTEXT_CAP), [big_w]
    qs = question_weights(a, seismic)

    def both(rows):
        lo, hi = weigh([r.lo for _, r, _, _ in rows]), weigh([r.hi for _, r, _, _ in rows])
        return Range(min(lo, hi), max(lo, hi))  # a "don't know" never lowers the worst case (rule 2)
    now = both([q for q in qs if not q[3]])
    full = both(qs)
    why = [f"{w} ({'+' if r.lo > 0 else ''}{r.lo})" for _, r, w, _ in qs if r.lo == r.hi and r.lo and w]
    return now, full, why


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
           finish_loss_only: bool = False, small_loss: bool = False, balcony: bool = False) -> ScoreResult:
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
    balcony = bool(balcony) and element not in ("column", "load_bearing_wall")  # a column under it stays a column
    if balcony:
        e, element_words = Range.of(BALCONY_E), BALCONY_WORDS
    m = mechanism_points(element, pattern, spalling, a.get("near_opening"))
    upper = width_mm + max(width_uncertainty_mm or 0.0, 0.0) if _valid(width_mm) and width_mm >= 0 else None
    s, s_estimated = severity_points(upper, materials, a.get("offset"), spalling, exposed_steel)
    if (element in WALLS and a.get("near_joint") == "yes" and pattern in FINISH_JOINT_PATTERNS and upper is not None
            and not width_estimated and s.hi == 0 and not spalling):
        e, element_words = Range.of(0), "finishing layer along a joint"
    ch, ch_why = change_points(a, growing)
    ctx_now, ctx_full, ctx_why = context_points(a, seismic, e)
    corrosion = bool(rust_stain) and (pattern == "along_bar" or spalling)  # D284 (Enrique, C2): spalling from rust is slow damage
    c_now, c_full = (Range(*(min(max(v, C_MIN), C_MAX) for v in (r.lo, r.hi))) for r in (ch + ctx_now, ch + ctx_full))

    best, worst = _both(e, m, s, c_full, False, corrosion)
    now_b, now_w = _both(e, m, s, c_now, True, corrosion)
    # the doubt is read before the rule of a part at 0: it lowers a sure Category 3 to 2, it never makes a doubt sure
    # (rule 2: an unclear crack type stays Not sure yet)
    raw_b, raw_w = _both(e, m, s, c_full, False, corrosion, cap=False)
    raw_nb, raw_nw = _both(e, m, s, c_now, True, corrosion, cap=False)
    total = e + m + s + c_full
    score = {"version": VERSION, "E": [e.lo, e.hi], "M": [m.lo, m.hi], "S": [s.lo, s.hi], "C": [c_full.lo, c_full.hi],
             "C_change": [ch.lo, ch.hi], "C_context": [ctx_full.lo, ctx_full.hi], "total": [total.lo, total.hi],
             "best": best, "worst": worst, "S_estimated": s_estimated, "element": element_words,
             "materials": list(materials), "width_upper_mm": round(upper, 3) if upper is not None else None,
             "spalling": bool(spalling), "offset": a.get("offset"), "raised_by": ch_why + ctx_why,
             "balcony": balcony}  # D231: the proof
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
    if balcony:
        reason = reason.rstrip(".") + ". " + BALCONY_ADVICE
    return _result(level, reason, score=score, now=now, quake=level if level != U else None,
                   why_now=f"Without the earthquake hazard: {now or 'not known'}.",
                   why_quake=f"The full score: {level}.", raised_by=why, estimated=estimated)
