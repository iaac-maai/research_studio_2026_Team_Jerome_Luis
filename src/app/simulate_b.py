"""Population B (D129, D139, D140): thirty-eight real cases for the meeting with the expert, each chosen for one question we need answered.
Sent alone: none of the other populations. The other residents stay in simulate.py.

Usage, from the repository root, with the app running (py src/app/launch.py):
    py src/app/simulate_b.py              # the thirty-eight cases, one every 3 seconds
    py src/app/simulate_b.py --delay 1
    py src/app/simulate_b.py --list       # print the thirty-eight cases and their questions, send nothing

The list is data/inbox_cases/population_b.json (local, never committed: it points to local photos, rule 9). Each case is
either a field pair of the team ({"field": "pair_1"}) or a survey photo with the close-up cut from it
({"photo": ..., "crop": [x0, y0, x1, y1]}), and carries "question": what we ask the expert about it.
"""

import argparse
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from app.simulate import FIELD, INBOX, _write  # noqa: E402

POPULATION_B = ROOT / "data" / "inbox_cases" / "population_b.json"


def _open(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def load(path: Path = POPULATION_B) -> list[dict]:
    if not path.exists():
        sys.exit(f"No population B yet ({path}).")
    return json.loads(path.read_text(encoding="utf-8"))["cases"]


def cases(spec: list[dict], root: Path = ROOT, field: Path = FIELD):
    """(photo 1, photo 2, case.json) for each case of population B, in its order; a missing photo is skipped, said so.
    The kind starts with REAL or FIELD: the app then guesses no width from photo 2 (D113, D135)."""
    for i, c in enumerate(spec, 1):
        tag = f"B{i}: {c['question']}"
        if c.get("field"):
            hits = sorted(field.glob(f"*/{c['field']}_crack.jpg"))
            if not hits:
                print(f"  skipped B{i}: no field photo {c['field']}", flush=True)
                continue
            element = hits[0].with_name(f"{c['field']}_element.jpg")
            yield (_open(hits[0]), _open(element) if element.exists() else None,
                   {"card_placed": True, "kind": f"FIELD: MEETING {tag} (field photo with a bank card, local only)"})
            continue
        photo = root / c["photo"]
        if not photo.exists():
            print(f"  skipped B{i}: no photo {c['photo']}", flush=True)
            continue
        full = _open(photo)
        close_up = full.crop(tuple(c["crop"]))
        whole = full.copy()
        whole.thumbnail((2400, 2400))  # under the app's 10 MB limit; the close-up keeps full resolution
        yield close_up, whole, {"card_placed": False,
                                "kind": f"REAL: MEETING {tag} ({c.get('element', 'element')} from a 2010 survey photo, "
                                        "same crack in both photos, local only)"}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--delay", type=float, default=3.0, help="seconds between residents")
    ap.add_argument("--list", action="store_true", help="print the cases and their questions, send nothing")
    args = ap.parse_args(argv)
    spec = load()
    if args.list:
        for i, c in enumerate(spec, 1):
            print(f"B{i}: {c['question']}")
        return
    INBOX.mkdir(parents=True, exist_ok=True)
    print(f"Population B: {len(spec)} cases for the expert, alone, into {INBOX}.")
    stamp = time.strftime("%H%M%S")
    for i, (crack, element, meta) in enumerate(cases(spec), 1):
        _write(INBOX / f"{stamp}_B{i:02d}", crack, element, meta)
        print(f"  resident {i}: {meta['kind']}", flush=True)
        time.sleep(args.delay)
    print("Done. Wall: http://localhost:8501/?wall")


if __name__ == "__main__":
    main()
