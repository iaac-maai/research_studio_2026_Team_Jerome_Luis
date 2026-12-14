"""D231: the expert's own points in the risk matrix, E, M, S and C, for one case. His level is computed from them by
the written rule (triage.score.level_of, rule 5) and shown as the case's main level; the app's level is kept beside
it, smaller, and is never changed. Kept in data/engineer_readings/ (never committed), one line per change; the last
line of a case counts, and an empty one takes his points back. Spec: spec/features/engineer_confirm.md."""

from __future__ import annotations

import json
import time
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "data" / "engineer_readings" / "matrix_edits.jsonl"
KEYS = ("E", "M", "S", "C")
SCALE = {"E": range(0, 4), "M": range(0, 4), "S": range(0, 4), "C": range(-1, 4)}  # D278: C from -1 to +3


def valid(points: dict) -> bool:
    return isinstance(points, dict) and all(isinstance(points.get(k), int) and not isinstance(points.get(k), bool)
                                            and points[k] in SCALE[k] for k in KEYS)


def level(points: dict) -> str:
    from triage.score import level_of
    return level_of(*(points[k] for k in KEYS))


def save(case: str, number: int, points: dict, app_level: str | None, file: Path | None = None) -> dict:
    """One change of his points; returns the line kept, with his level."""
    if not valid(points):
        raise ValueError(f"points must be whole numbers on the matrix's scales: {points}")
    row = {"case": case, "number": number, "points": {k: points[k] for k in KEYS}, "level": level(points),
           "app_level": app_level, "at": time.strftime("%Y-%m-%d %H:%M")}
    _write(row, file)
    return row


def undo(case: str, number: int, file: Path | None = None) -> None:
    """Back to the app's points: an empty line for the case."""
    _write({"case": case, "number": number, "points": None, "at": time.strftime("%Y-%m-%d %H:%M")}, file)


def _write(row: dict, file: Path | None) -> None:
    f = file or FILE
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as out:
        out.write(json.dumps(row) + "\n")


def active(file: Path | None = None) -> dict:
    """{case: his last line} for the cases he set and did not take back."""
    f = file or FILE
    out: dict = {}
    if not f.exists():
        return out
    for line in f.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(row.get("points"), dict) and isinstance(row["points"].get("C"), int):  # kept before D278: C over +3 counts as +3
            row["points"]["C"] = min(row["points"]["C"], SCALE["C"][-1])
            if valid(row["points"]):
                row["level"] = level(row["points"])
        if row.get("points") is None:
            out.pop(row.get("case"), None)
        elif valid(row.get("points")):
            out[row["case"]] = row
    return out


def stamp(file: Path | None = None) -> float:
    f = file or FILE
    return f.stat().st_mtime if f.exists() else 0.0


def changes(row: dict, score: dict | None) -> str:
    """His points against the app's, in a few words for the confirmation, e.g. "Matrix: E 3→1, S 2→1"."""
    if not row:
        return ""
    app = {k: (score or {}).get(k) for k in KEYS}
    out = []
    for k in KEYS:
        a, mine = app.get(k), row["points"][k]
        was = "?" if not a else str(a[0]) if a[0] == a[1] else f"{a[0]}–{a[1]}"
        if not a or a[0] != mine or a[1] != mine:
            out.append(f"{k} {was}→{mine}")
    return ("Matrix: " + ", ".join(out)) if out else ""
