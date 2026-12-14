"""D168: who is hurt if the element fails, from the resident's own drawing of the building (`/?build`). Written rules
(rule 5): each answer that says "many people, or people who cannot leave alone" gives one key of the risk matrix's
"consequence"; `matrix.assess` raises the level once for any of them. An unanswered question gives nothing here (the
expert's page lists it on the worse side, D158). Only the resident's drawing counts, never web or map data (rule 8).
Every threshold is illustrative until calibrated. Spec: spec/features/enrique_rules.md."""

from __future__ import annotations

GATHERING_USES = {"school", "clinic", "prayer", "hall", "market", "mall", "hotel"}  # [128] [117]; the list: assumption
CROWD_FLOOR_USES = {"work", "crowd"}  # the drawing's floor colours "Work, school" and "Many people"
MANY_PEOPLE = {"many", "crowd"}  # 21 to 100, more than 100 (builder_art.js PEOPLE)
TALL_FLOORS = 5  # assumption


def _int(x) -> int | None:
    return x if isinstance(x, int) and not isinstance(x, bool) and 0 <= x < 300 else None


def consequences(b: dict | None) -> tuple[str, ...]:
    """The consequence keys the drawing sets, in the matrix's order; () for no drawing or nothing said."""
    if not isinstance(b, dict):
        return ()
    out = []
    if b.get("use") in GATHERING_USES:
        out.append("gathering")
    uses = b.get("floor_use") if isinstance(b.get("floor_use"), dict) else {}
    if any(v in CROWD_FLOOR_USES for v in uses.values()):
        out.append("floor_use")
    if b.get("people") in MANY_PEOPLE:
        out.append("many_people")
    floors, under = _int(b.get("floors")), _int(b.get("under")) or 0
    if (floors is not None and floors + under >= TALL_FLOORS) or b.get("kind") == "tall":
        out.append("tall")
    return tuple(out)
