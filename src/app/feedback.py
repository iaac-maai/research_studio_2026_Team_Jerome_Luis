"""Luis, 14 Dec 2026: the way back from the expert to the resident, and what a case lacks.

The expert can ask the resident for more (a photo of the whole element, a closer photo with the card, the questions).
The resident's page shows each ask and, once the expert has confirmed the case (confirm.py), that it was looked at,
in plain words. What a case lacks is read from its numbers only. "Serious" uses what the app already has: the level,
the risk matrix's own width bands, exposed steel and the red flags (no new threshold). Kept on this laptop, one line per
ask, keyed by the case (engineer_reading.case_id), as the confirmations. Never a clearance, never "safe" (rule 1);
nothing here changes a level (rule 5)."""

from __future__ import annotations

import json
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "engineer_readings" / "asks.jsonl"
CRACK, UNSURE = "Crack found", "Not sure yet"
# what the expert can ask for: a short name for his button, the words the resident reads
ASKS = {
    "photo2": ("Photo of the whole element",
               "Please send a photo of the whole column, beam or wall: step back until it fits, floor to ceiling, "
               "phone upright."),
    "closer": ("A closer photo with the card",
               "Please photograph the crack again from within 1 m, the bank card flat beside it, its number covered."),
    "questions": ("The questions",
                  "Please answer the few questions about your building, below your result."),
}
# what a case lacks, in the expert's words; the ask that fills it
MISSING = {"photo2": "No photo of the whole element", "card": "No bank card: width not measured",
           "questions": "Few answers about the building"}
FILLS = {"photo2": "photo2", "card": "closer", "questions": "questions"}
SERIOUS_BANDS = ("1_to_3", "over_3")  # the matrix's two widest bands (risk_matrix_v3.json)
DONT_KNOW = ("dont_know", "Cannot tell", "not_sure", None, "", [])


def missing(d: dict) -> list[str]:
    """What a shared crack lacks, from its numbers: photo 2, a measured (or estimated) width, the answers."""
    if d.get("statement") not in (CRACK, UNSURE):
        return []
    out = []
    if not d.get("element"):
        out.append("photo2")
    if not d.get("measured") and ((d.get("scale_estimate") or {}).get("crack") or {}).get("width_max_mm") is None:
        out.append("card")
    said = [k for k, v in (d.get("answers") or {}).items() if v not in DONT_KNOW]
    if len(said) < 2:
        out.append("questions")
    return out


def serious(d: dict) -> bool:
    """Serious by what the app already read: Category 3, a red flag, exposed steel, or a width in the widest bands."""
    t = d.get("triage") or {}
    if t.get("level") == "Category 3" or t.get("red_flag_first") or t.get("steel_first"):
        return True
    if (d.get("exposed_steel") or {}).get("seen"):
        return True
    return d.get("width_band_of_upper_end") in ("1 to 3 mm", "over 3 mm") or (
        (d.get("crack") or {}).get("width_band") in SERIOUS_BANDS)


def thin(d: dict) -> bool:
    """Serious, but much is missing: the expert may ask before deciding."""
    return serious(d) and len(missing(d)) >= 2


def ask(case: str, number: int | None, kind: str, file: Path | None = None) -> dict:
    if kind not in ASKS:
        raise ValueError(f"Unknown ask: {kind}")
    row = {"case": case, "wall_number": number, "kind": kind, "at": time.strftime("%Y-%m-%d %H:%M"), "undone": False}
    _append(row, file or FILE)
    return row


def take_back(case: str, kind: str, file: Path | None = None) -> None:
    _append({"case": case, "kind": kind, "at": time.strftime("%Y-%m-%d %H:%M"), "undone": True}, file or FILE)


def _append(row: dict, file: Path) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def stamp(file: Path | None = None) -> float:
    file = file or FILE
    return file.stat().st_mtime if file.exists() else 0.0


def active(file: Path | None = None) -> dict[str, dict[str, dict]]:
    """case -> kind -> the newest ask of that kind, without the ones taken back."""
    out: dict[str, dict[str, dict]] = {}
    file = file or FILE
    if file.exists():
        for line in file.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict) or not row.get("case") or row.get("kind") not in ASKS:
                continue
            if row.get("undone"):
                out.get(row["case"], {}).pop(row["kind"], None)
            else:
                out.setdefault(row["case"], {})[row["kind"]] = row
    return {k: v for k, v in out.items() if v}


# the resident's status, in plain words: sent, asked for more, looked at
SEEN = {
    "Category 3": ("An expert has looked at it: it is serious",
                   "We will get in touch with you about a visit. Until then, follow the steps below."),
    "Category 2": ("An expert has looked at it",
                   "Follow the steps below, and photograph the crack again in about a month."),
    "Category 1": ("An expert has looked at it",
                   "Keep watching it: photograph the crack again in about 6 months."),
}


def status(d: dict, case: str | None, confirmed: dict | None, asks: dict | None, shared: bool = True) -> dict:
    """{stage, head, line, level, asks: [(kind, words, done)], steps: [(name, state)]} for the resident's page.
    stage: "private" (not sent), "sent" (waiting), "asked" (the expert asks for more), "seen" (confirmed)."""
    steps = [["Sent", "ok"], ["An expert looks", "now"], ["Answer", ""]]
    if not shared or not case:
        return {"stage": "private", "head": "Kept on your phone only",
                "line": "You chose not to share this photo, so no expert sees it. Save it below to keep it.",
                "level": None, "asks": [], "steps": []}
    row = (confirmed or {}).get(case)
    if row and row.get("level") in SEEN:
        head, line = SEEN[row["level"]]
        steps = [["Sent", "ok"], ["An expert looked", "ok"], ["Answer", "ok"]]
        return {"stage": "seen", "head": head, "line": line, "level": row["level"], "at": row.get("at"), "asks": [],
                "steps": steps}
    have = set(missing(d))
    open_ = [(k, ASKS[k][1], not any(FILLS[m] == k for m in have)) for k in (asks or {}).get(case, {})]
    if any(not done for _, _, done in open_):
        return {"stage": "asked", "head": "The expert asks for more",
                "line": "To decide, an expert needs a little more from you:", "level": None, "asks": open_,
                "steps": [["Sent", "ok"], ["The expert asks", "now"], ["Answer", ""]]}
    return {"stage": "sent", "head": "Sent to an expert",
            "line": "An expert will look at it. Their answer shows here, on this page, when it comes.",
            "level": None, "asks": open_, "steps": steps}
