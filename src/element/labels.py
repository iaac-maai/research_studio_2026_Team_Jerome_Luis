"""The expert's element for a confirmed case, kept as a training label for the element model (D228).

Saved when the expert confirms a case and names its element (spec/features/engineer_confirm.md). The photo of the
whole element (photo 2) is saved with the label only for cases that may be used for training (test cases: a
resident's consent does not cover training, rule 9, as for the crack corrections, D133); otherwise the label alone.
The element model is retrained from these in a batch, by a command, once there are enough (MIN_TO_RETRAIN), behind a
gate; never one by one. Kept under data/ (never committed)."""

from __future__ import annotations

import json
import time
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "data" / "element_labels"
# the expert's words -> the element model's class (CLASSES in element/predict.py); None: not a label
CHOICES = {"Column": "column", "Beam": "beam", "Wall that carries the building": "wall",
           "Wall that carries only itself": "wall", "Slab": "others", "Not clear": None}
MIN_TO_RETRAIN = 30  # labels with a photo before a batch retraining is worth running (illustrative)


def save(case: str, choice: str, photo: bytes | None, folder: Path | None = None) -> dict | None:
    """One label; None when the choice gives no class ("Not clear"). The newest label of a case wins."""
    cls = CHOICES.get(choice)
    if cls is None:
        return None
    folder = folder or DIR
    folder.mkdir(parents=True, exist_ok=True)
    row = {"case": case, "choice": choice, "class": cls, "at": time.strftime("%Y-%m-%d %H:%M"), "photo": None}
    if photo:
        (folder / f"{case}.jpg").write_bytes(photo)
        row["photo"] = f"{case}.jpg"
    with (folder / "labels.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def latest(folder: Path | None = None) -> dict[str, dict]:
    f = (folder or DIR) / "labels.jsonl"
    out: dict[str, dict] = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("case") and row.get("class"):
                out[row["case"]] = row
    return out


def trainable(folder: Path | None = None) -> int:
    """Labels that carry a photo: what a retraining can use."""
    return sum(bool(r.get("photo")) for r in latest(folder).values())
