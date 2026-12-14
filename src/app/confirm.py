"""The expert's confirmation of a case: his level beside the app's (D227). Spec: spec/features/engineer_confirm.md.

AGENTS.md rule 4: an expert confirms every Category 3 and every referral. A confirmed case leaves the wall's
"To review" and appears in "Confirmed" under his level. The app's level is never changed (rule 5). Kept on this laptop
only, one line per confirmation or undo, keyed by the photo (the id of the expert's reading, D158)."""

from __future__ import annotations

import json
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "engineer_readings" / "confirmed.jsonl"
LEVELS = ("Category 3", "Category 2", "Category 1")  # the expert's choices: never "safe" (rule 1)
REVIEW, CONFIRMED = "review", "confirmed"


def problem(app_level: str | None, level: str | None, why: str) -> str | None:
    """Why this confirmation cannot be saved, or None."""
    if level not in LEVELS:
        return "Choose Category 1, 2 or 3."
    if level != app_level and not (why or "").strip():
        return "Your level differs from the app's: say why in one sentence."
    return None


def save(case: str, number: int | None, app_level: str | None, level: str, why: str = "",
         file: Path | None = None, element: str | None = None) -> dict:
    err = problem(app_level, level, why)
    if err:
        raise ValueError(err)
    row = {"case": case, "wall_number": number, "app_level": app_level, "level": level,
           "changed": level != app_level, "why": str(why or "").strip()[:300], "at": time.strftime("%Y-%m-%d %H:%M"),
           "element": element, "undone": False}
    _append(row, file or FILE)
    return row


def undo(case: str, number: int | None = None, file: Path | None = None) -> None:
    _append({"case": case, "wall_number": number, "at": time.strftime("%Y-%m-%d %H:%M"), "undone": True}, file or FILE)


def _append(row: dict, file: Path) -> None:
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def stamp(file: Path | None = None) -> float:
    """When the confirmations last changed: the wall reads the file again only then."""
    file = file or FILE
    return file.stat().st_mtime if file.exists() else 0.0


def active(file: Path | None = None) -> dict[str, dict]:
    """The newest confirmation of each case, without the undone ones."""
    out: dict[str, dict] = {}
    file = file or FILE
    if file.exists():
        for line in file.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(row, dict) or not row.get("case"):
                continue
            if row.get("undone"):
                out.pop(row["case"], None)
            elif row.get("level") in LEVELS:
                out[row["case"]] = row
    return out


def split(entries: list, case_of, confirmed: dict[str, dict], view: str) -> list:
    """The entries of one view: To review the ones not confirmed, Confirmed the confirmed ones."""
    if view == CONFIRMED:
        return [e for e in entries if case_of(e) in confirmed]
    return [e for e in entries if case_of(e) not in confirmed]
