"""D165: two risks beside the level, judged apart as Enrique Corres Sojo asked (call of 30 Nov 2026): for the normal
use of the building now, and in the next earthquake. Written rules (rule 5), never in place of the level and never
"safe" (rule 1): "Low" is said as "Low, not zero". Retake and Expert needed give "Not known": an expert decides.
The earthquake risk starts from the risk now and only goes up. Illustrative until calibrated on the rated cases.
Spec: spec/features/enrique_rules.md."""

from __future__ import annotations

from triage.matrix import MODES, ROLE

RISKS = ("Low", "Medium", "High")
NOT_KNOWN = "Not known"
FROM_LEVEL = {"Category 1": "Low", "Category 2": "Medium", "Category 3": "High"}
WORDS = {"Low": "Low, not zero", "Medium": "Medium", "High": "High", NOT_KNOWN: "Not known: an expert decides"}

# the building's own signs from the drawing (builder_art.js keys); any one raises the earthquake risk once
SOFT_STOREY_BASES = {"open", "shop"}  # open posts or big glass at the bottom: a soft storey [117]
NO_ENGINEER = {"mason", "family"}  # built without an expert or drawings [117] [119]
UNREINFORCED = {"brick"}  # brick or block walls and no posts: EMS-98 classes A to B [119]


def building_signs(b: dict | None) -> list[str]:
    """Why the building itself is weaker in an earthquake, in words; [] when nothing was said."""
    if not isinstance(b, dict):
        return []
    out = []
    if b.get("base") in SOFT_STOREY_BASES or b.get("kind") == "open":
        out.append("its ground floor is open or glass (a soft storey)")
    if b.get("built") in NO_ENGINEER:
        out.append("it was built without an expert")
    if b.get("frame") in UNREINFORCED:
        out.append("its walls are brick or block without posts")
    if b.get("added_said") == "yes" or b.get("kind") == "grown":
        out.append("floors were added")
    if isinstance(b.get("past"), list) and "quake" in b["past"]:
        out.append("an earthquake already hit it")
    if isinstance(b.get("past"), list) and "damaged" in b["past"]:  # D216: earlier damage, told by the resident
        out.append("it was damaged before")
    return out


def _up(r: str, n: int = 1) -> str:
    return RISKS[min(len(RISKS) - 1, RISKS.index(r) + n)]


def place_signs(seismic: dict | None) -> tuple[list[str], list[str]]:
    """D215: from the place and the date (mcp_osm.seismic.context), context only: (hazard words, building-sign words).
    A high hazard raises the earthquake risk once; a strong earthquake near the place before the photo counts as the
    building sign "an earthquake already hit it". Low hazard, no earthquake and not known add nothing."""
    from mcp_osm.seismic import high_hazard, strong_event
    h, e = high_hazard(seismic), strong_event(seismic)
    hazard = [f'the hazard at this place is {h["band"]} (PGA {h["pga_g"]:.2f} g, GEM 2023)'] if h else []
    sign = [f'an M{e["mag"]:.1f} earthquake struck {e["km"]:.0f} km away on {e["date"]}'] if e else []
    return hazard, sign


def risks(level: str | None, pattern: str | None = None, element: str | None = None,
          building: dict | None = None, seismic: dict | None = None) -> dict:
    """{"now": risk, "quake": risk, "why_now": words, "why_quake": words}; a risk is Low, Medium, High or Not known.
    seismic: the place's earthquake context (D215); it may only raise the risk in the next earthquake."""
    now = FROM_LEVEL.get(level or "")
    if now is None:
        why = "the photo must be taken again" if level == "Retake" else "the app is not sure"
        return {"now": NOT_KNOWN, "quake": NOT_KNOWN, "why_now": f"Not known: {why}.",
                "why_quake": f"Not known: {why}."}
    quake, why = now, []
    if pattern in MODES and MODES[pattern] == "brittle":
        quake = _up(quake)
        why.append("the crack is a brittle type")
    if element == "column":
        quake = _up(quake)
        why.append("it is on a column")
    hazard, quake_sign = place_signs(seismic)
    if hazard:
        quake = _up(quake)
        why += hazard
    signs = building_signs(building)
    if quake_sign and "an earthquake already hit it" not in signs:
        signs += quake_sign
    if signs:
        quake = _up(quake)
        why += signs
    if element in ROLE and ROLE[element] == "secondary" and RISKS.index(quake) < 1:
        quake = "Medium"
        why.append("a wall that carries only itself can fall out of its frame")
    return {"now": now, "quake": quake, "why_now": f"From the level, {level}.",
            "why_quake": ("Higher than now because " + ", ".join(why) + ".") if why and quake != now
            else ("Already high now; also " + ", ".join(why) + ".") if why
            else "As now: nothing known makes it worse in an earthquake."}
